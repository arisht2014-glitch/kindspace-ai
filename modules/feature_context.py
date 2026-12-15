"""Checkbox-based, optional context preferences for Aurelora's AI tools."""

import json

import streamlit as st


FEATURE_CHECKBOX_OPTIONS = {
    "Ask Aurelora anything": [
        ("Answer style", [
            "Explain in simple words",
            "Give a step-by-step explanation",
            "Use a practical example",
            "Keep the answer short",
            "Give a detailed answer",
        ]),
        ("What to focus on", [
            "Online safety",
            "Friendships and communication",
            "Privacy and personal information",
            "Misinformation and fact-checking",
            "Responsible AI and technology",
            "Digital citizenship",
        ]),
    ],
    "Cyberbullying Detector": [
        ("Relationship to the person", [
            "Friend or classmate",
            "Group member or teammate",
            "Someone I do not know",
            "Online-only contact",
            "Adult or authority figure",
        ]),
        ("How often it happened", [
            "It happened once",
            "It happened more than once",
            "It happens often or is ongoing",
            "I am not sure",
        ]),
        ("How the message seemed", [
            "Possibly friendly joking",
            "An inside joke",
            "Sarcastic or difficult to interpret",
            "It seemed meant to hurt",
            "I cannot tell the intention",
        ]),
        ("How the recipient was affected", [
            "Embarrassed or upset",
            "Scared or unsafe",
            "Left out or targeted",
            "No clear impact noticed",
            "I am not sure",
        ]),
        ("Previous behaviour or pattern", [
            "This is the first time",
            "Similar things happened before",
            "It continued after someone asked them to stop",
            "Several people were involved",
            "There may be a power imbalance",
        ]),
    ],
    "Emotional Awareness AI": [
        ("Feelings you identify with (optional)", [
            "Sad or disappointed",
            "Worried or nervous",
            "Angry or frustrated",
            "Left out or lonely",
            "Embarrassed",
            "Confused or overwhelmed",
            "Happy or excited",
            "I am not sure how I feel",
        ]),
        ("What would help right now", [
            "Help me name or understand my feelings",
            "Help me understand what may have triggered them",
            "Suggest a calming activity",
            "Help me decide what to do next",
            "Help me talk to someone I trust",
            "Just listen and respond supportively",
        ]),
        ("Situation context", [
            "Something happened with a friend",
            "Something happened at school",
            "Something happened in a group chat or online",
            "Family or home situation",
            "A change, mistake or disappointment",
        ]),
    ],
    "Check a message (Tone & Safety)": [
        ("What should be checked", [
            "Tone (friendly, rude, angry, sarcastic, etc.)",
            "Kindness and respect",
            "Possible bullying or exclusion",
            "Threatening or unsafe language",
            "Privacy or personal information",
            "Possible misinformation or misleading claims",
        ]),
        ("How to explain the result", [
            "Explain why the wording may affect someone",
            "Suggest a safer alternative",
            "Point out phrases that need attention",
            "Keep the explanation brief",
            "Give a detailed breakdown",
        ]),
    ],
    "Rewrite it kindly": [
        ("Preferred tone", [
            "Warm and friendly",
            "Calm and respectful",
            "Firm but kind",
            "Gentle and reassuring",
            "Apologetic and sincere",
            "Confident and assertive",
        ]),
        ("Who it is for", [
            "A friend or classmate",
            "A group chat",
            "A teacher or adult",
            "A family member",
            "A public post or comment",
        ]),
        ("Writing preferences", [
            "Keep it close to the original length",
            "Make it clearer and easier to understand",
            "Keep the boundary or request strong",
            "Use natural everyday language",
            "Avoid adding an apology",
        ]),
    ],
    "Help me reply safely": [
        ("Your goal", [
            "Set a clear boundary",
            "Calm down a misunderstanding",
            "Disagree respectfully",
            "Ask someone to stop",
            "End the conversation safely",
            "Ask for help from a trusted adult",
        ]),
        ("Relationship", [
            "Friend or classmate",
            "Group chat or online acquaintance",
            "Someone I do not know",
            "Teacher or another adult",
        ]),
        ("Reply style", [
            "Short and simple",
            "Friendly and calm",
            "Firm and confident",
            "Respectful but not apologetic",
            "Avoid continuing the conversation",
        ]),
    ],
}


def render_feature_checkboxes(feature: str, key_prefix: str, expanded: bool = False) -> dict:
    """Render relevant multi-select checkboxes for one feature and return selections."""
    groups = FEATURE_CHECKBOX_OPTIONS.get(feature, [])
    if not groups:
        return {}

    selected = {}
    st.markdown("#### Optional custom context")
    with st.expander("Tick all details that apply", expanded=expanded):
        st.caption(
            "Optional — select any details that may help Aurelora. You can leave every box unchecked "
            "and send your message or request normally; Aurelora will use its default settings."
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
