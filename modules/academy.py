"""Digital Citizenship Quiz: curated micro-lessons and interactive quizzes.

Progress is session-local and stores only lesson IDs, attempts, and scores.
"""
from datetime import datetime

import streamlit as st
from uuid import uuid4
from modules.dashboard import record_activity
from modules.ui import aurelora_loader
from modules.feature_context import render_feature_checkboxes

LESSONS = [
    {
        "id": "kind_online",
        "title": "Be kind and respectful online",
        "category": "Relationships & communication",
        "duration": "5 minutes",
        "objective": "Recognise harmful online behaviour and choose a safe, respectful response.",
        "sections": [
            ("Think before you post", "Online messages can affect people beyond the moment they are sent. Sarcasm, jokes, and criticism can be misunderstood without tone or context. Pause and consider whether a message is respectful, necessary, and safe to share."),
            ("Conflict or cyberbullying?", "A disagreement or one unkind comment is not automatically cyberbullying. Look at the pattern: repetition, targeting, power imbalance, impact, and whether someone feels unsafe. A single threat or serious incident still deserves attention."),
            ("Be a safe upstander", "Do not join in, forward humiliating content, or confront someone in a way that could put you at risk. Offer private support to the person affected, save relevant evidence when safe, use platform reporting tools, and involve a trusted adult or appropriate support person."),
        ],
        "questions": [
            {
                "question": "A group chat repeatedly targets one person with humiliating comments. What is the safest helpful response?",
                "options": ["Forward the comments to more groups", "Join in so you are not targeted", "Support the person privately and tell a trusted adult", "Post the person's details publicly"],
                "correct_index": 2,
                "explanation": "Support the person without amplifying the harm. Preserve relevant evidence and involve trusted support."
            },
            {
                "question": "Does one rude comment always prove that cyberbullying is happening?",
                "options": ["Yes, every rude comment proves bullying", "No. Consider pattern, targeting, power and impact", "No online behaviour can be harmful", "Only likes and views matter"],
                "correct_index": 1,
                "explanation": "A single comment can still be harmful, but assessing a bullying pattern requires context. Serious threats need attention even when they happen once."
            },
            {
                "question": "What should you do before sharing a screenshot of a private conversation?",
                "options": ["Share it immediately", "Remove names but keep all private details", "Get consent and consider whether sharing is necessary and safe", "Add a funny caption"],
                "correct_index": 2,
                "explanation": "Private conversations should not be redistributed casually. Consent, privacy and potential harm matter."
            }
        ],
        "references": [
            ("UN guidance: We can prevent and stop cyberbullying", "https://violenceagainstchildren.un.org/sites/default/files/2026-02/Cyberbullying-en.pdf"),
            ("Common Sense Education: Digital literacy curriculum", "https://www.commonsense.org/education/digital-literacy"),
        ],
    },
    {
        "id": "emotion_online",
        "title": "Understand emotions in digital spaces",
        "category": "Emotional awareness",
        "duration": "5 minutes",
        "objective": "Notice feelings, pause before reacting, and choose a supportive next step.",
        "sections": [
            ("Name the feeling", "Online experiences can bring up frustration, embarrassment, excitement, worry, loneliness or relief. Naming a feeling can help you slow down and decide what you need. You do not need to be certain about the exact emotion."),
            ("Notice the trigger", "Ask yourself what happened just before the feeling: a message, an unexpected change, comparison, exclusion, or a misunderstanding. Separate what you know from what you are guessing about another person's intention."),
            ("Choose a helpful pause", "Try stepping away from the screen, taking a few slow breaths, writing a draft without sending it, or talking with someone you trust. If feelings are intense, persistent, or connected to safety concerns, seek appropriate human support."),
        ],
        "questions": [
            {
                "question": "You feel angry after reading a hurtful comment. What is a useful first step?",
                "options": ["Reply immediately with an insult", "Pause, name the feeling and choose whether to respond later", "Share the comment with everyone", "Assume you know the sender's intention"],
                "correct_index": 1,
                "explanation": "Pausing makes room for a safer decision. You can choose not to respond and seek support."
            },
            {
                "question": "A friend has not replied to your message. Which thought is most balanced?",
                "options": ["They definitely dislike me", "Something terrible must have happened", "I do not know why yet; there may be several explanations", "I should send many angry messages"],
                "correct_index": 2,
                "explanation": "Separating facts from assumptions can reduce unnecessary worry and help you respond calmly."
            },
            {
                "question": "When might it help to speak to a trusted person?",
                "options": ["Only when you have proof of a diagnosis", "When feelings are intense, continue, or affect your sense of safety", "Never; online problems should stay secret", "Only after arguing publicly"],
                "correct_index": 1,
                "explanation": "Support is appropriate whenever you need it. You do not need a diagnosis or proof to ask for help."
            }
        ],
        "references": [
            ("WHO: Adolescent mental health", "https://www.who.int/news-room/fact-sheets/detail/adolescent-mental-health"),
        ],
    },
    {
        "id": "check_information",
        "title": "Pause and verify before you share",
        "category": "Media and information literacy",
        "duration": "5 minutes",
        "objective": "Evaluate online claims before forwarding or acting on them.",
        "sections": [
            ("Stop before sharing", "Urgent language, emotional headlines, and requests to forward a message can pressure people into sharing quickly. Pause before liking, reposting, or forwarding."),
            ("Investigate the source", "Check who created the content, whether the source is known for reliable reporting, and whether the author has relevant expertise. Look for the original post or document rather than relying on a screenshot."),
            ("Look for corroboration", "Search for independent, trustworthy sources that confirm the same specific claim. Check dates and context. Images and videos can be old, edited, or generated by AI. If evidence is unclear, say you cannot verify it and do not amplify it."),
        ],
        "questions": [
            {
                "question": "A message says, 'Forward this urgent school rumour to everyone.' What should you do first?",
                "options": ["Forward it quickly", "Pause and check the original source", "Add more dramatic details", "Assume it is true because it is popular"],
                "correct_index": 1,
                "explanation": "Popularity and urgency are not proof. Find the original source and verify before sharing."
            },
            {
                "question": "Which is stronger evidence for a major claim?",
                "options": ["An anonymous screenshot", "A message with many emojis", "Several independent, reliable sources with matching details", "A post with a large number of likes"],
                "correct_index": 2,
                "explanation": "Independent corroboration is more useful than popularity or an unattributed screenshot."
            },
            {
                "question": "You cannot verify whether a viral image is genuine. What is the responsible choice?",
                "options": ["Share it with a warning that it might be fake", "Do not amplify it; explain that it is unverified", "Invent a source", "Edit the image to make it clearer"],
                "correct_index": 1,
                "explanation": "Avoid spreading uncertain content. Be transparent about what you do not know."
            }
        ],
        "references": [
            ("UNESCO: Media and Information Literacy curriculum", "https://www.unesco.org/mil4teachers/en/curriculum?hub=750"),
            ("UNESCO: Media and information literacy", "https://www.unesco.org/en/communication-information/priorities/media-information-literacy"),
        ],
    },
    {
        "id": "privacy_footprint",
        "title": "Protect privacy and your digital footprint",
        "category": "Privacy and safety",
        "duration": "5 minutes",
        "objective": "Make thoughtful choices about personal information, consent and account security.",
        "sections": [
            ("Keep personal information private", "Avoid posting addresses, phone numbers, passwords, live locations, school identifiers, private documents or information that could expose someone else. Use unique passwords and multi-factor authentication when available."),
            ("Think about the digital footprint", "Posts, comments, likes and shared images can be copied or saved. Before publishing, consider the audience, whether the information is accurate, and whether you would be comfortable with it being seen later."),
            ("Respect consent", "Ask before posting someone else's photo, voice recording or private message. If something private is shared without consent, do not forward it. Seek help from the platform and a trusted support person."),
        ],
        "questions": [
            {
                "question": "Someone asks you to share a one-time password to 'verify' your account. What should you do?",
                "options": ["Share it if they sound friendly", "Post it in a private group", "Never share it; use the official app or website directly", "Send it to check whether they are genuine"],
                "correct_index": 2,
                "explanation": "One-time codes are security credentials. Do not share them with another person."
            },
            {
                "question": "A friend sends you a private photo and asks you not to share it. What is respectful?",
                "options": ["Forward it to close friends", "Ask permission before any sharing and keep it private", "Post it without their name", "Use it as a meme"],
                "correct_index": 1,
                "explanation": "Privacy and consent apply even when content is shared in a small group."
            },
            {
                "question": "Which choice helps protect an online account?",
                "options": ["Reuse one simple password everywhere", "Share passwords with friends", "Use a unique strong password and multi-factor authentication", "Turn off security alerts"],
                "correct_index": 2,
                "explanation": "Unique passwords and multi-factor authentication can reduce account takeover risk."
            }
        ],
        "references": [
            ("UNESCO: Privacy, data protection and you", "https://www.unesco.org/mil4teachers/en/curriculum?hub=750"),
            ("Common Sense Education: Digital literacy curriculum", "https://www.commonsense.org/education/digital-literacy"),
        ],
    },
    {
        "id": "digital_responsibility",
        "title": "Be a responsible digital citizen",
        "category": "Digital citizenship",
        "duration": "5 minutes",
        "objective": "Contribute to online spaces that are safe, fair, inclusive and constructive.",
        "sections": [
            ("Respect people and communities", "Use language that is clear and respectful. Disagree with ideas without attacking people. Remember that text can lose tone and context, so ask a calm question when something is unclear."),
            ("Create and share responsibly", "Credit creators, respect copyright, check facts, and be transparent when content has been edited or generated by AI. Do not impersonate others or use AI to deceive, embarrass or target someone."),
            ("Take responsibility", "If you cause harm, stop, listen to the impact, correct misinformation where possible and make a sincere repair without demanding forgiveness. Help make online spaces more welcoming."),
        ],
        "questions": [
            {
                "question": "You disagree with someone's opinion in a group discussion. Which response is constructive?",
                "options": ["Attack the person", "Explain your view and ask a respectful question", "Share their private details", "Encourage others to exclude them"],
                "correct_index": 1,
                "explanation": "Responsible disagreement focuses on ideas, evidence and respectful conversation."
            },
            {
                "question": "You use an image created by another person in a project. What should you do?",
                "options": ["Claim you created it", "Remove the creator's name", "Check the permission or licence and give appropriate credit", "Assume everything online is free to reuse"],
                "correct_index": 2,
                "explanation": "Respect creators' rights. Check the licence and attribution requirements before reuse."
            },
            {
                "question": "You realise a post you shared was inaccurate and harmed someone. What is a responsible next step?",
                "options": ["Delete it silently and deny it happened", "Correct the post, acknowledge the error and avoid repeating the claim", "Blame the person who corrected you", "Share it again in another group"],
                "correct_index": 1,
                "explanation": "Correcting the record and acknowledging the mistake helps reduce ongoing harm."
            }
        ],
        "references": [
            ("UNESCO: Media and Information Literacy", "https://www.unesco.org/en/communication-information/priorities/media-information-literacy"),
            ("Common Sense Education: Digital literacy curriculum", "https://www.commonsense.org/education/digital-literacy"),
        ],
    },
]


def score_quiz(questions, selected_answers):
    """Return score, number correct, and per-question feedback."""
    total = len(questions)
    feedback = []
    correct = 0
    for index, question in enumerate(questions):
        selected = selected_answers[index] if index < len(selected_answers) else None
        options = question.get("options", [])
        correct_index = question.get("correct_index")
        is_correct = selected == correct_index
        if is_correct:
            correct += 1
        feedback.append({
            "question": question.get("question", ""),
            "selected": options[selected] if isinstance(selected, int) and 0 <= selected < len(options) else "Not answered",
            "correct": options[correct_index] if isinstance(correct_index, int) and 0 <= correct_index < len(options) else "",
            "is_correct": is_correct,
            "explanation": question.get("explanation", ""),
        })
    percentage = round((correct / total) * 100) if total else 0
    return {"correct": correct, "total": total, "score": percentage, "feedback": feedback}


def validate_generated_quiz(payload):
    """Validate model-created quiz data before presenting answers or storing progress."""
    if not isinstance(payload, dict):
        raise ValueError("Quiz response must be an object.")
    questions = payload.get("questions")
    if not isinstance(questions, list) or len(questions) != 5:
        raise ValueError("The generated quiz must contain exactly five questions.")
    cleaned = []
    for item in questions:
        if not isinstance(item, dict):
            raise ValueError("A quiz question has an invalid format.")
        question = str(item.get("question", "")).strip()
        options = item.get("options")
        correct_index = item.get("correct_index")
        explanation = str(item.get("explanation", "")).strip()
        if not question or not isinstance(options, list) or len(options) != 4:
            raise ValueError("Each generated question must have four answer options.")
        options = [str(option).strip() for option in options]
        if any(not option for option in options) or len(set(options)) != 4:
            raise ValueError("Generated answer options must be four distinct non-empty choices.")
        if not isinstance(correct_index, int) or isinstance(correct_index, bool) or not 0 <= correct_index < 4:
            raise ValueError("Generated answer key is invalid.")
        if not explanation:
            raise ValueError("Each generated answer needs an explanation.")
        cleaned.append({
            "question": question[:400],
            "options": [option[:200] for option in options],
            "correct_index": correct_index,
            "explanation": explanation[:500],
        })
    return {"title": str(payload.get("title", "Practice quiz"))[:100], "questions": cleaned}


def _record_progress(lesson_id, title, result, progress_key):
    progress = st.session_state.setdefault(progress_key, {})
    existing = progress.get(lesson_id, {})
    progress[lesson_id] = {
        "title": title,
        "attempts": existing.get("attempts", 0) + 1,
        "last_score": result["score"],
        "best_score": max(existing.get("best_score", 0), result["score"]),
        "completed": True,
        "updated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    record_activity(
        feature=f"Digital Citizenship Quiz: {title}",
        score=result["score"],
    )
    events = st.session_state.setdefault("ks_learning_events", [])
    events.append({
        "lesson_id": lesson_id,
        "title": title,
        "score": result["score"],
        "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
    })
    st.session_state["ks_learning_events"] = events[-100:]


def _render_quiz(lesson_id, title, questions, key_prefix, progress_key="ks_quiz_progress"):
    form_key = f"{key_prefix}_form"
    with st.form(form_key):
        selected_answers = []
        for index, question in enumerate(questions):
            labels = question["options"]
            selected_label = st.radio(
                f"{index + 1}. {question['question']}",
                labels,
                index=None,
                key=f"{key_prefix}_answer_{index}",
            )
            selected_answers.append(labels.index(selected_label) if selected_label in labels else None)
        submitted = st.form_submit_button("Submit answers", type="primary", use_container_width=True)

    result_key = f"{key_prefix}_result"
    if submitted:
        if any(answer is None for answer in selected_answers):
            st.warning("Please answer every question before submitting.")
        else:
            result = score_quiz(questions, selected_answers)
            _record_progress(lesson_id, title, result, progress_key)
            st.session_state[result_key] = result

    result = st.session_state.get(result_key)
    if result:
        st.success(f"You scored {result['correct']} out of {result['total']} ({result['score']}%).")
        for index, item in enumerate(result["feedback"], start=1):
            if item["is_correct"]:
                st.markdown(f"**{index}. Correct** — {item['explanation']}")
            else:
                st.markdown(
                    f"**{index}. Review this one.** Correct answer: {item['correct']}  \n"
                    f"{item['explanation']}"
                )


def render_academy(generate_quiz_callback=None):
    st.title("🎓 Digital Citizenship Quiz")
    st.caption("Short lessons and practical quizzes to help build safer, kinder and more responsible digital habits.")
    progress = st.session_state.setdefault("ks_quiz_progress", {})

    completed = sum(1 for lesson in LESSONS if progress.get(lesson["id"], {}).get("completed"))
    total = len(LESSONS)
    c1, c2, c3 = st.columns(3)
    c1.metric("Learning modules", total)
    c2.metric("Modules completed", f"{completed}/{total}")
    c3.metric("Learning progress", f"{round(completed / total * 100)}%" if total else "0%")
    st.progress(completed / total if total else 0)

    lesson_titles = [lesson["title"] for lesson in LESSONS]
    selected_title = st.selectbox("Choose a lesson", lesson_titles)
    lesson = next(item for item in LESSONS if item["title"] == selected_title)

    st.markdown(f"### {lesson['title']}")
    st.caption(f"{lesson['category']} · {lesson['duration']}")
    st.markdown(f"**Learning objective:** {lesson['objective']}")
    for heading, body in lesson["sections"]:
        with st.expander(heading, expanded=True):
            st.write(body)

    prior = progress.get(lesson["id"])
    if prior:
        st.caption(
            f"Your progress: {prior['attempts']} attempt(s) · "
            f"Last score {prior['last_score']}% · Best score {prior['best_score']}%"
        )

    st.divider()
    st.subheader("🧠 Knowledge check")
    st.write("Answer all three questions to check your understanding.")
    _render_quiz(
        lesson["id"],
        lesson["title"],
        lesson["questions"],
        f"lesson_{lesson['id']}",
    )

    st.divider()
    st.subheader("✨ Generate a fresh AI practice quiz")
    st.write("Create five new scenario-based questions for the selected lesson.")
    selected_quiz_context = render_feature_checkboxes(
        "Digital Citizenship Quiz",
        key_prefix=f"ks_quiz_custom_{lesson['id']}",
        expanded=False,
    )
    if generate_quiz_callback is None:
        st.info("AI quiz generation is not available right now.")
    elif st.button("Generate a new practice quiz", type="secondary", use_container_width=True):
        try:
            with aurelora_loader(
                "Aurelora is creating your practice quiz…",
                "Writing five scenarios · Checking answers · Preparing explanations",
            ):
                quiz = validate_generated_quiz(generate_quiz_callback(lesson, selected_quiz_context))
            st.session_state["ks_generated_quiz"] = {
                "id": uuid4().hex[:10],
                "lesson_id": lesson["id"],
                "title": quiz["title"],
                "questions": quiz["questions"],
            }
            st.session_state.pop("generated_practice_result", None)
        except Exception:
            st.error("The practice quiz could not be created. Please try again.")

    generated = st.session_state.get("ks_generated_quiz")
    if generated and generated["lesson_id"] == lesson["id"]:
        st.markdown(f"**{generated['title']}**")
        _render_quiz(
            f"generated_{lesson['id']}",
            f"{lesson['title']} — AI practice quiz",
            generated["questions"],
            f"generated_practice_{lesson['id']}_{generated['id']}",
            progress_key="ks_generated_quiz_progress",
        )

    st.divider()
    st.subheader("📚 Learning references")
    for label, url in lesson["references"]:
        st.markdown(f"- [{label}]({url})")
