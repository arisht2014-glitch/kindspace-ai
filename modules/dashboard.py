"""Privacy-conscious local and optional platform-wide analytics for Aurelora."""
from datetime import datetime, timezone
from uuid import uuid4

import streamlit as st

try:
    import requests
except ImportError:  # requests is normally installed with Streamlit
    requests = None


def _supabase_config():
    try:
        url = st.secrets.get("SUPABASE_URL") or ""
        key = st.secrets.get("SUPABASE_ANON_KEY") or ""
    except Exception:
        url, key = "", ""
    return url.rstrip("/"), key


def _headers():
    url, key = _supabase_config()
    if not url or not key:
        return None
    return {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }


def _post(table, payload, upsert=False):
    url, _ = _supabase_config()
    headers = _headers()
    if not headers or requests is None:
        return False
    if upsert:
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
    try:
        response = requests.post(
            f"{url}/rest/v1/{table}",
            json=payload,
            headers=headers,
            params={"on_conflict": "session_id"} if upsert else None,
            timeout=5,
        )
        return response.status_code in (200, 201, 204)
    except requests.RequestException:
        return False


def get_visitor_session_id():
    return st.session_state.setdefault("aurelora_analytics_session_id", uuid4().hex)


def record_session_start():
    """Record one anonymous app session; no names, messages, or account details."""
    if st.session_state.get("aurelora_session_recorded"):
        return
    session_id = get_visitor_session_id()
    now = datetime.now(timezone.utc).isoformat()
    if _post("aurelora_sessions", {
        "session_id": session_id,
        "first_seen": now,
        "last_seen": now,
    }, upsert=True):
        st.session_state["aurelora_session_recorded"] = True


def record_activity(feature, risk=None, score=None, redactions=None, duration=None):
    """Keep session-local insights and send minimal aggregate metadata if configured."""
    now = datetime.now().astimezone()
    history = st.session_state.setdefault("ks_activity", [])
    event = {
        "time": now.strftime("%d %b %H:%M"),
        "timestamp": now.isoformat(timespec="seconds"),
        "feature": str(feature)[:100],
        "risk": risk if risk in ("Low", "Medium", "High") else None,
        "score": score,
        "redactions": len(redactions or []),
        "duration": round(float(duration or 0), 2),
    }
    history.append(event)
    st.session_state["ks_activity"] = history[-100:]

    # Never send user prompts, AI responses, names, images, or other message content.
    session_id = get_visitor_session_id()
    _post("aurelora_activities", {
        "session_id": session_id,
        "occurred_at": now.astimezone(timezone.utc).isoformat(),
        "feature": event["feature"],
        "risk": event["risk"],
        "score": event["score"],
        "redaction_count": event["redactions"],
        "duration_seconds": event["duration"],
    })


def get_platform_analytics():
    """Read shared anonymous session and activity aggregates from Supabase."""
    url, _ = _supabase_config()
    headers = _headers()
    if not headers or requests is None:
        return {"configured": False, "error": None}
    try:
        sessions = requests.get(
            f"{url}/rest/v1/aurelora_sessions",
            params={"select": "session_id", "limit": "1"},
            headers={**headers, "Prefer": "count=exact"},
            timeout=6,
        )
        activities = requests.get(
            f"{url}/rest/v1/aurelora_activities",
            params={"select": "occurred_at,feature,risk,score", "order": "occurred_at.desc", "limit": "5000"},
            headers={**headers, "Prefer": "count=exact"},
            timeout=6,
        )
        if sessions.status_code >= 400 or activities.status_code >= 400:
            return {"configured": True, "error": "Analytics database is not ready. Check the Supabase table and read policies."}
        def count_from(response):
            content_range = response.headers.get("Content-Range", "")
            try:
                return int(content_range.rsplit("/", 1)[1])
            except (ValueError, IndexError):
                return len(response.json())
        return {
            "configured": True,
            "error": None,
            "sessions": count_from(sessions),
            "activity_total": count_from(activities),
            "activities": activities.json() if activities.content else [],
        }
    except Exception:
        return {"configured": True, "error": "Could not reach the analytics database right now."}


def render_dashboard():
    history = st.session_state.get("ks_activity", [])
    st.title("📊 Aurelora AI Dashboard")
    st.caption("Anonymous platform usage and activity insights.")
    total = len(history)
    checks = sum(1 for x in history if x["risk"] is not None)
    rewrites = sum(1 for x in history if "Rewrite" in x["feature"])
    replies = sum(1 for x in history if "reply" in x["feature"].lower())
    stories = sum(1 for x in history if "story" in x["feature"].lower())
    scores = [x["score"] for x in history if isinstance(x["score"], (int, float))]
    avg_score = round(sum(scores) / len(scores)) if scores else None
    a, b, c, d = st.columns(4)
    a.metric("Session activities", total)
    b.metric("Message checks", checks)
    c.metric("Kind rewrites", rewrites)
    d.metric("Avg. kindness score", f"{avg_score}%" if avg_score is not None else "—")
    st.info("These figures are for this browser session. Configure the shared analytics database to show platform-wide usage.")
