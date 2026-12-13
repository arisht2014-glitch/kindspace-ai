"""Privacy-preserving, session-local SafeSpace insights."""
from datetime import datetime, date, timedelta

import streamlit as st

from modules.dashboard import get_platform_analytics
from modules.ui import aurelora_loader


def render_safespace_dashboard():
    activities = st.session_state.get("ks_activity", [])
    lesson_progress = st.session_state.get("ks_quiz_progress", {})
    generated_progress = st.session_state.get("ks_generated_quiz_progress", {})
    learning_events = st.session_state.get("ks_learning_events", [])

    st.title("🛡️ SafeSpace Dashboard")
    st.caption("A privacy-preserving view of safety learning and quiz progress.")

    st.subheader("🌍 Platform-wide usage")
    with aurelora_loader(
        "Aurelora is loading your SafeSpace insights…",
        "Retrieving anonymous platform activity and preparing the dashboard",
    ):
        platform = get_platform_analytics()
    if not platform.get("configured"):
        st.caption("Platform-wide visitor counts are not connected yet. Add SUPABASE_URL and SUPABASE_ANON_KEY to Streamlit Secrets, then create the two analytics tables using the setup SQL provided with this update.")
    elif platform.get("error"):
        st.caption(platform["error"])
    else:
        global_a, global_b = st.columns(2)
        global_a.metric("Anonymous visits / sessions", platform.get("sessions", 0))
        global_b.metric("Platform activities", platform.get("activity_total", 0))
        global_events = platform.get("activities", [])
        if global_events:
            import pandas as pd
            feature_totals = {}
            risk_totals = {"Low": 0, "Medium": 0, "High": 0}
            for event in global_events:
                feature = event.get("feature", "Other")
                feature_totals[feature] = feature_totals.get(feature, 0) + 1
                risk = event.get("risk")
                if risk in risk_totals:
                    risk_totals[risk] += 1
            global_left, global_right = st.columns(2)
            with global_left:
                st.markdown("**Feature usage across visitors**")
                st.bar_chart(pd.DataFrame({"Activities": feature_totals}).sort_values("Activities", ascending=False))
            with global_right:
                st.markdown("**Safety indicators across visitors**")
                st.bar_chart({"Checks": risk_totals})
        st.caption("Platform-wide figures combine anonymous sessions and activity metadata from visitors who used the app after analytics was enabled. They are not verified unique people.")

    st.divider()
    st.subheader("This browser session")
    st.caption("The detailed learning progress and activity below belong only to this current browser session.")

    st.caption(
        "These insights are aggregated from this active browser session only. "
        "They are not school-wide or all-user statistics. The dashboard does not display "
        "chat messages, transcripts, uploaded images, names or account identifiers."
    )

    cyber_checks = sum(
        1 for item in activities
        if "cyberbullying" in str(item.get("feature", "")).lower()
    )
    emotion_checks = sum(
        1 for item in activities
        if "emotional awareness" in str(item.get("feature", "")).lower()
    )
    message_checks = sum(
        1 for item in activities
        if "message" in str(item.get("feature", "")).lower()
        or "tone & safety" in str(item.get("feature", "")).lower()
    )

    completed_lessons = sum(
        1 for item in lesson_progress.values() if item.get("completed")
    )
    total_lessons = 5
    quiz_attempts = sum(int(item.get("attempts", 0)) for item in lesson_progress.values())
    generated_attempts = sum(int(item.get("attempts", 0)) for item in generated_progress.values())
    scores = [
        int(item.get("last_score", 0))
        for item in lesson_progress.values()
        if item.get("completed")
    ]
    scores += [
        int(item.get("last_score", 0))
        for item in generated_progress.values()
        if item.get("completed")
    ]
    average_score = round(sum(scores) / len(scores)) if scores else None
    high_flags = sum(
        1 for item in activities
        if str(item.get("risk", "")).lower() == "high"
    )

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Total activities", len(activities))
    m2.metric("Cyberbullying checks", cyber_checks)
    m3.metric("Emotional check-ins", emotion_checks)
    m4.metric("Message tone checks", message_checks)
    m5.metric("High-priority flags", high_flags)

    st.divider()
    st.subheader("📚 Digital Citizenship Academy progress")
    p1, p2, p3 = st.columns(3)
    p1.metric("Lessons completed", f"{completed_lessons}/{total_lessons}")
    p2.metric("Quiz attempts", quiz_attempts + generated_attempts)
    p3.metric("Average quiz score", f"{average_score}%" if average_score is not None else "—")
    st.progress(min(completed_lessons / total_lessons, 1.0) if total_lessons else 0)

    all_progress = list(lesson_progress.items()) + list(generated_progress.items())
    if all_progress:
        rows = []
        for progress_id, item in all_progress:
            rows.append({
                "Learning module": item.get("title", progress_id),
                "Attempts": item.get("attempts", 0),
                "Latest score": f'{item.get("last_score", 0)}%',
                "Best score": f'{item.get("best_score", 0)}%',
                "Status": "Completed" if item.get("completed") else "In progress",
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.caption("Complete a lesson quiz to start building your learning progress.")

    st.divider()
    st.subheader("📈 Session activity trends")
    daily_counts = {}
    today = date.today()
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        daily_counts[day.strftime("%d %b")] = 0

    feature_counts = {}
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    for item in activities:
        feature = str(item.get("feature", "Other"))
        feature_counts[feature] = feature_counts.get(feature, 0) + 1
        risk = str(item.get("risk", "")).title()
        if risk in risk_counts:
            risk_counts[risk] += 1
        timestamp = item.get("timestamp")
        if timestamp:
            try:
                day_key = datetime.fromisoformat(timestamp).date().strftime("%d %b")
                if day_key in daily_counts:
                    daily_counts[day_key] += 1
            except (TypeError, ValueError):
                pass

    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        st.markdown("**Activity over the last seven days**")
        if activities:
            st.bar_chart({"Activities": daily_counts})
        else:
            st.caption("Activity trends will appear after using Aurelora tools.")
    with chart_col2:
        st.markdown("**Risk indicators from message checks**")
        if sum(risk_counts.values()):
            st.bar_chart({"Checks": risk_counts})
        else:
            st.caption("No risk indicators have been recorded in this session.")

    if feature_counts:
        st.markdown("**Feature usage**")
        st.bar_chart({"Activities": feature_counts})

    if learning_events:
        st.markdown("**Recent quiz results**")
        recent = [
            {
                "Date": event.get("timestamp", "")[:16].replace("T", " "),
                "Quiz": event.get("title", "Practice quiz"),
                "Score": f'{event.get("score", 0)}%',
            }
            for event in reversed(learning_events[-10:])
        ]
        st.dataframe(recent, use_container_width=True, hide_index=True)

    st.divider()
    st.caption(
        "Privacy by design: this page uses session-level counts, risk labels and quiz scores only. "
        "A risk indicator is a prompt to review context, not a diagnosis or a verified incident."
    )
    if st.button("Clear SafeSpace insights for this session", type="secondary"):
        st.session_state["ks_activity"] = []
        st.session_state["ks_quiz_progress"] = {}
        st.session_state["ks_generated_quiz_progress"] = {}
        st.session_state["ks_learning_events"] = []
        st.session_state.pop("ks_generated_quiz", None)
        # Remove prior quiz selections and score displays so reset progress is reflected in the Academy.
        for key in list(st.session_state.keys()):
            if key.startswith("lesson_") and ("_answer_" in key or key.endswith("_result")):
                st.session_state.pop(key, None)
            elif key.startswith("generated_practice_") and ("_answer_" in key or key.endswith("_result")):
                st.session_state.pop(key, None)
        st.rerun()
