"""Session analytics dashboard for KindSpace AI."""
from datetime import datetime
import streamlit as st

def record_activity(feature, risk=None, score=None, redactions=None, duration=None):
    """Store minimal, non-identifying activity in the current browser session."""
    history = st.session_state.setdefault("ks_activity", [])
    history.append({
        "time": datetime.now().astimezone().strftime("%d %b %H:%M"),
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
        "feature": feature,
        "risk": risk,
        "score": score,
        "redactions": len(redactions or []),
        "duration": round(float(duration or 0), 2),
    })
    # Keep the dashboard lightweight and avoid retaining submitted text.
    st.session_state["ks_activity"] = history[-100:]

def render_dashboard():
    history = st.session_state.get("ks_activity", [])
    st.title("📊 KindSpace AI Dashboard")
    st.caption("A live, session-based view of learning activity. Submitted messages are never shown here.")
    total = len(history)
    checks = sum(1 for x in history if x["risk"] is not None)
    rewrites = sum(1 for x in history if "Rewrite" in x["feature"])
    replies = sum(1 for x in history if "reply" in x["feature"].lower())
    stories = sum(1 for x in history if "story" in x["feature"].lower())
    avg_score_values = [x["score"] for x in history if isinstance(x["score"], (int, float))]
    avg_score = round(sum(avg_score_values) / len(avg_score_values)) if avg_score_values else None

    a, b, c, d = st.columns(4)
    a.metric("Total activities", total)
    b.metric("Message checks", checks)
    c.metric("Kind rewrites", rewrites)
    d.metric("Avg. kindness score", f"{avg_score}%" if avg_score is not None else "—")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.subheader("✨ Feature usage")
        if history:
            import pandas as pd
            counts = {}
            for item in history:
                counts[item["feature"]] = counts.get(item["feature"], 0) + 1
            st.bar_chart(pd.DataFrame({"Activities": counts}).sort_values("Activities", ascending=False))
        else:
            st.info("Your feature activity will appear here after you try KindSpace.")
    with right:
        st.subheader("🛡️ Safety overview")
        risks = {"Low": 0, "Medium": 0, "High": 0}
        for item in history:
            if item["risk"] in risks:
                risks[item["risk"]] += 1
        if sum(risks.values()):
            st.bar_chart({"Messages": risks})
        else:
            st.info("Risk-level insights appear after you use Check a message.")

    st.subheader("🌱 Learning and privacy")
    p, q, r = st.columns(3)
    p.metric("Safe reply activities", replies)
    q.metric("Stories created", stories)
    q2 = sum(x["redactions"] for x in history)
    r.metric("PII redaction events", q2)
    st.caption("Privacy by design: this dashboard stores only feature names, timestamps, aggregate scores/risk labels, response duration and redaction counts in the current session. It does not store message text or uploaded images.")

    st.subheader("🕒 Recent activity")
    if history:
        import pandas as pd
        rows = [{
            "Time": x["time"], "Feature": x["feature"],
            "Risk": x["risk"] or "—",
            "Kindness score": f'{x["score"]}%' if x["score"] is not None else "—",
            "Response time": f'{x["duration"]}s'
        } for x in reversed(history[-10:])]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No activity yet. Go to Home and try a demo scenario.")
