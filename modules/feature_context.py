"""Feature-specific optional context to help Aurelora give accurate, tailored answers."""

import json

import streamlit as st


# Optional selections add meaningful context without replacing the student's own message.
FEATURE_CHECKBOX_OPTIONS = {
    "Ask Aurelora anything": [
        ("What kind of help would be most useful?", [
            "Explain it in simple words",
            "Walk me through it step by step",
            "Give a realistic example",
            "Help me compare choices and decide",
            "Give me practical actions I can take",
        ]),
        ("Which area is closest to your question?", [
            "Friendships, feelings or school",
            "Online messages, group chats or social media",
            "Privacy, accounts or digital safety",
            "Misinformation or checking online claims",
            "AI, technology or digital citizenship",
        ]),
    ],
    "Cyberbullying Detector": [
        ("What behaviour happened?", [
            "Insults, name-calling or repeated mocking",
            "Exclusion or being deliberately left out",
            "Rumours, impersonation or spreading stories",
            "Sharing private information or images",
            "Threats, blackmail, pressure or intimidation",
            "Repeated unwanted messages or contact",
        ]),
        ("Who was involved?", [
            "A friend or classmate",
            "A group targeting one person",
            "Someone known only online",
            "An older or more influential person",
            "Several people",
        ]),
        ("How often has it happened?", [
            "It happened once",
            "It happened more than once",
            "It is ongoing",
            "I am not sure",
        ]),
        ("How has it affected the person?", [
            "Upset, embarrassed or humiliated",
            "Scared or unsafe",
            "Excluded or isolated",
            "It is affecting school, sleep or daily life",
            "No clear impact noticed",
            "I am not sure",
        ]),
        ("Was a boundary or request to stop ignored?", [
            "They were asked to stop and continued",
            "They were asked to stop and it stopped",
            "No one has asked them to stop yet",
            "I am not sure",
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
        ("What happened around the time you felt this way?", [
            "Something with a friend or classmate",
            "Something at school",
            "Something in a group chat or online",
            "Something at home or with family",
            "A change, mistake or disappointment",
            "I would rather not say",
        ]),
        ("How long has this been affecting you?", [
            "It started just now or today",
            "For a few days",
            "For a week or longer",
            "It comes and goes",
        ]),
        ("What would help most right now?", [
            "Understand my feelings",
            "Work out what triggered them",
            "Try a calming activity",
            "Decide what to do next",
            "Find words to talk to someone",
            "Just listen and support me",
        ]),
    ],
    "Check a message (Tone & Safety)": [
        ("What should Aurelora focus on?", [
            "Tone and attitude",
            "Kindness, respect and empathy",
            "Bullying, mocking or exclusion",
            "Threats, pressure or intimidation",
            "Privacy and personal information",
            "Claims that may be misleading",
        ]),
        ("What feedback would help most?", [
            "Point out the exact words that need attention",
            "Explain how the message may affect someone",
            "Suggest a more respectful version",
            "Give a safe next step",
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
        ("What is the message trying to do?", [
            "Make a request or reminder",
            "Set a boundary or ask someone to stop",
            "Disagree or share an opinion",
            "Explain that something hurt me",
            "Apologise or take responsibility",
            "Say no or decline",
        ]),
        ("What tone would you prefer?", [
            "Warm and friendly",
            "Calm and respectful",
            "Firm but kind",
            "Confident and assertive",
            "Gentle and reassuring",
        ]),
        ("What matters most in the rewrite?", [
            "Keep the original meaning and key details",
            "Make it clearer and easier to understand",
            "Keep my boundary or request strong",
            "Keep it short and natural",
        ]),
    ],
    "Help me reply safely": [
        ("What would you like your reply to achieve?", [
            "Set a boundary or ask them to stop",
            "Clear up a misunderstanding",
            "Disagree without an argument",
            "End the conversation safely",
            "Ask a trusted adult for help",
        ]),
        ("Who are you replying to?", [
            "A friend or classmate",
            "A group chat or online acquaintance",
            "Someone I do not know",
            "A teacher or another adult",
        ]),
        ("What tone should the reply have?", [
            "Friendly and calm",
            "Short and direct",
            "Firm and confident",
            "Respectful but not apologetic",
        ]),
        ("How safe do you feel responding?", [
            "I feel safe replying",
            "I feel uneasy or pressured",
            "I feel threatened or unsafe",
            "I am not sure",
        ]),
    ],
    "Check a screenshot or meme (Image AI)": [
        ("What should Aurelora look for?", [
            "Bullying, mocking or exclusion",
            "Tone, sarcasm or hidden meaning",
            "Threats, pressure or intimidation",
            "Private information or unsafe sharing",
            "Scams or suspicious requests",
            "Misinformation or misleading claims",
        ]),
        ("Where is this content from?", [
            "A chat or group conversation",
            "A social media post or comment",
            "A meme or shared image",
            "A game or online community",
            "I am not sure",
        ]),
    ],
}


def render_feature_checkboxes(feature: str, key_prefix: str) -> dict:
    """Show relevant optional questions as soon as a supported feature is selected."""
    groups = FEATURE_CHECKBOX_OPTIONS.get(feature, [])
    if not groups:
        return {}

    selected = {}
    st.markdown("#### Optional questions")
    st.caption(
        "Select any details that apply. These choices help Aurelora tailor its answer, "
        "but you can leave them all unchecked and send your message normally."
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
        + "\nThese are student-selected details or preferences, not independently verified facts. "
        "Use compatible selections to make the answer more specific. If selections conflict, do not silently "
        "choose one; rely on the message's clearest evidence and express any important nuance naturally in the "
        "relevant sentence. Never create a separate unknowns or limitations section. "
        "Do not let preferences override safety or required task constraints."
    )
