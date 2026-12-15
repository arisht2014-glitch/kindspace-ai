"""Minimal, feature-specific optional context for Aurelora's AI tools."""

import json

import streamlit as st


# Keep only choices that materially change the advice or wording.
# General question and message-analysis tools rely on the user's submitted text.
FEATURE_CHECKBOX_OPTIONS = {
    "Cyberbullying Detector": [
        ("How often has this happened?", [
            "It happened once",
            "It happened more than once",
            "It is ongoing",
            "I am not sure",
        ]),
        ("How did it affect the recipient?", [
            "Upset or embarrassed",
            "Scared or unsafe",
            "Excluded or targeted",
            "No clear impact noticed",
            "I am not sure",
        ]),
        ("Has there been a repeated pattern?", [
            "This is the first time",
            "Similar behaviour happened before",
            "It continued after someone asked them to stop",
            "Several people were involved",
            "There may be a power imbalance",
        ]),
    ],
    "Emotional Awareness AI": [
        ("How might you be feeling?", [
            "Sad or disappointed",
            "Worried or nervous",
            "Angry or frustrated",
            "Left out or lonely",
            "Embarrassed",
            "Confused or overwhelmed",
            "Happy or excited",
            "I am not sure how I feel",
        ]),
        ("What would help right now?", [
            "Help me understand my feelings",
            "Help me work out what may have triggered them",
            "Suggest a calming activity",
            "Help me decide what to do next",
            "Help me talk to someone I trust",
            "Just listen and respond supportively",
        ]),
    ],
    "Rewrite it kindly": [
        ("Who is the message for?", [
            "A friend or classmate",
            "A group chat",
            "A teacher or another adult",
            "A family member",
            "A public post or comment",
        ]),
        ("What tone would you prefer?", [
            "Warm and friendly",
            "Calm and respectful",
            "Firm but kind",
        ]),
    ],
    "Help me reply safely": [
        ("What would you like your reply to do?", [
            "Set a boundary or ask them to stop",
            "Clear up a misunderstanding or disagree",
            "End the conversation safely",
            "Ask a trusted adult for help",
        ]),
        ("Who are you replying to?", [
            "A friend or classmate",
            "A group chat or online acquaintance",
            "Someone I do not know",
            "A teacher or another adult",
        ]),
    ],
}


def render_feature_checkboxes(feature: str, key_prefix: str) -> dict:
    """Show only high-value optional questions for the selected feature."""
    groups = FEATURE_CHECKBOX_OPTIONS.get(feature, [])
    if not groups:
        return {}

    selected = {}
    st.markdown("#### Optional questions")
    st.caption(
        "Optional: select any details that help Aurelora understand your situation. "
        "You can leave every box unchecked and send your message normally."
    )
    for group_index, (group_label, options) in enumerate(groups):
        st.markdown(f"**{group_label}**")
        group_selected = []
        columns = st.columns(2)
        for option_index, option in enumerate(options):
            with columns[option_index % 2]:
                checked = st.checkbox(
                    option,
                    key=f"{key_prefix}_{group_index}_{option_index}",
                )
            if checked:
                group_selected.append(option)
        if group_selected:
            selected[group_label] = group_selected
    return selected


def build_checkbox_context_block(selected: dict) -> str:
    """Format selected checkbox details for model prompts without inventing context."""
    if not isinstance(selected, dict) or not selected:
        return ""

    safe_selection = {
        str(group): [str(value) for value in values if str(value).strip()]
        for group, values in selected.items()
        if isinstance(values, list) and values
    }
    if not safe_selection:
        return ""

    return (
        "OPTIONAL CHECKBOX CONTEXT SELECTED BY THE STUDENT (use only where relevant):\n"
        + json.dumps(safe_selection, ensure_ascii=False)
        + "\nTreat these as student-selected context or preferences, not independently verified facts. "
        "If factual context choices conflict, do not assume which is correct; briefly note the uncertainty. "
        "If style preferences differ, blend compatible preferences where practical. "
        "Do not let preferences override safety rules or the task's required output format and constraints."
    )
