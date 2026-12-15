"""Checkbox-based, optional context preferences for Aurelora's AI tools."""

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
    "Interactive Story": [
        ("Story theme", [
            "Friendship and belonging",
            "Cyberbullying and being a safe upstander",
            "Privacy and sharing online",
            "Misinformation and critical thinking",
            "Gaming and online communities",
            "Peer pressure and making good choices",
            "Empathy and resolving conflict",
        ]),
        ("Story style", [
            "Adventure",
            "Mystery",
            "Funny and light-hearted",
            "Realistic school-life story",
            "Fantasy",
        ]),
        ("What the story should teach", [
            "Kind communication",
            "Courage to ask for help",
            "Thinking before posting or sharing",
            "Including and supporting others",
            "Making safe decisions",
        ]),
    ],
    "Check a screenshot or meme (Image AI)": [
        ("What to inspect", [
            "Possible cyberbullying or harassment",
            "Exclusion or targeting",
            "Sarcasm, jokes or hurtful tone",
            "Private or identifying information",
            "Misinformation or suspicious claims",
            "Unsafe or inappropriate content",
        ]),
        ("What you need from the analysis", [
            "Describe what appears to be happening",
            "Explain possible impact on people",
            "Separate visible evidence from assumptions",
            "Suggest a safe next step",
            "Check whether the claim needs verification",
        ]),
    ],
    "Video Creator": [
        ("Visual style", [
            "Fully animated 3D cartoon",
            "Cinematic explainer",
            "Moving storybook",
            "Classroom-style educational video",
            "Clean infographic and diagrams",
        ]),
        ("Target audience", [
            "Students aged 11–14",
            "Parents and families",
            "Teachers and educators",
            "General audience",
        ]),
        ("Teaching approach", [
            "Use relatable real-life examples",
            "Include quick questions or mini-challenges",
            "Explain practical steps clearly",
            "Tell the lesson through a story",
            "Finish with a memorable takeaway",
        ]),
        ("Narration tone", [
            "Warm and friendly",
            "Energetic and engaging",
            "Calm and reassuring",
            "Clear and informative",
        ]),
    ],
    "Digital Citizenship Quiz": [
        ("Difficulty", [
            "Beginner",
            "Intermediate",
            "Challenging",
        ]),
        ("Scenario setting", [
            "School and classroom",
            "Friendship and group chats",
            "Gaming and online communities",
            "Social media and content sharing",
            "Family and everyday technology use",
        ]),
        ("Question focus", [
            "Cyberbullying and safe upstander choices",
            "Privacy and digital footprints",
            "Misinformation and fact-checking",
            "Empathy and respectful communication",
            "Responsible AI use",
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
            "These choices help Aurelora understand what you need. Select as many as are relevant, "
            "or leave everything unchecked to use the default settings."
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

    import json

    return (
        "OPTIONAL CHECKBOX CONTEXT SELECTED BY THE STUDENT (use only where relevant):\n"
        + json.dumps(safe_selection, ensure_ascii=False)
        + "\nTreat these as student-selected context or preferences, not independently verified facts. "
        "If factual context choices conflict, do not assume which is correct; briefly note the uncertainty. "
        "If style preferences differ, blend compatible preferences where practical. "
        "Do not let preferences override safety rules or the task's required output format and constraints."
    )
