"""Private interaction history for the active KindSpace browser session."""
from datetime import datetime
from uuid import uuid4

import streamlit as st

MAX_HISTORY_ITEMS = 100


def add_history_entry(feature, submitted_text="", response="", image_attached=False, details=None):
    """Keep a bounded, session-only copy of the redacted prompt and AI response."""
    entries = st.session_state.setdefault("ks_history", [])
    entries.append({
        "id": uuid4().hex,
        "time": datetime.now().astimezone().strftime("%d %b %Y, %I:%M %p"),
        "feature": str(feature),
        "submitted_text": (submitted_text or "").strip()[:2500],
        "response": (response or "").strip()[:12000],
        "image_attached": bool(image_attached),
        "details": details or {},
    })
    st.session_state["ks_history"] = entries[-MAX_HISTORY_ITEMS:]


def render_history():
    """Render and manage only the current user's active-session history."""
    history = st.session_state.get("ks_history", [])
    st.title("🕘 Your KindSpace History")
    st.caption("Review your recent KindSpace activities and responses from this browser session.")

    st.info(
        "Privacy reminder: history is kept in this active session only and is not saved to a shared database. "
        "The message shown here has had detected emails, phone numbers and @usernames redacted. "
        "Avoid entering real names, school names or other identifying details. You can delete entries below."
    )

    if not history:
        st.info("No history yet. Go to Home, try a KindSpace feature, and your activity will appear here.")
        return

    feature_names = sorted({item["feature"] for item in history})
    filter_options = ["All features"] + feature_names
    selected_feature = st.selectbox("Filter history", filter_options)
    filtered = [
        item for item in reversed(history)
        if selected_feature == "All features" or item["feature"] == selected_feature
    ]

    st.caption(f"Showing {len(filtered)} entr{'y' if len(filtered) == 1 else 'ies'} · Up to {MAX_HISTORY_ITEMS} recent entries are kept in this session.")

    labels = [
        f'{index + 1}. {item["time"]} · {item["feature"]}'
        for index, item in enumerate(filtered)
    ]
    selected_label = st.selectbox("Choose an activity to view", labels)
    selected_index = labels.index(selected_label)
    entry = filtered[selected_index]

    st.subheader(entry["feature"])
    st.caption(entry["time"])
    details = entry.get("details", {})
    metric_cols = st.columns(3)
    metric_cols[0].metric("Risk level", details.get("risk") or "—")
    score = details.get("score")
    metric_cols[1].metric("Kindness score", f"{score}%" if score is not None else "—")
    metric_cols[2].metric("Image attached", "Yes" if entry.get("image_attached") else "No")

    with st.expander("Your message (after Privacy Shield)", expanded=True):
        if entry.get("submitted_text"):
            st.write(entry["submitted_text"])
        elif entry.get("image_attached"):
            st.caption("No text note was entered. The uploaded image itself is not stored in history.")
        else:
            st.caption("No message text was stored for this activity.")

    with st.expander("KindSpace response", expanded=True):
        if entry.get("response"):
            st.markdown(entry["response"])
        else:
            st.caption("No response was saved for this activity.")

    st.divider()
    delete_col, clear_col = st.columns(2)
    if delete_col.button("Delete this entry", use_container_width=True):
        st.session_state["ks_history"] = [
            item for item in st.session_state["ks_history"]
            if item["id"] != entry["id"]
        ]
        st.rerun()
    if clear_col.button("Clear all history", type="secondary", use_container_width=True):
        st.session_state["ks_history"] = []
        st.rerun()
