import streamlit as st

st.set_page_config(
    page_title="KindSpace AI",
    page_icon="💚",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Theme ----------
st.markdown("""
<style>
:root { --ks-green: #16865b; --ks-dark: #173b35; --ks-soft: #eaf6f0; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1180px; }
[data-testid="stSidebar"] { background: #f4faf6; }
.hero {
    background: linear-gradient(115deg, #153d35 0%, #1d6a53 65%, #2d8b6c 100%);
    padding: 2.2rem 2rem; border-radius: 22px; color: white; margin-bottom: 1.2rem;
}
.hero h1 { color: white; font-size: 2.6rem; margin-bottom: .35rem; }
.hero p { color: #e2f4eb; font-size: 1.08rem; margin-bottom: 0; }
.small-muted { color: #62736b; font-size: .9rem; }
.feature-card {
    border: 1px solid #dcebe2; border-radius: 16px; padding: 1rem 1.1rem;
    min-height: 145px; background: white;
}
.pill {
    display: inline-block; background: #e6f5ed; color: #176747;
    padding: .22rem .65rem; border-radius: 99px; font-size: .78rem; font-weight: 600;
}
div.stButton > button { border-radius: 10px; }
</style>
""", unsafe_allow_html=True)

PAGES = [
    "Home",
    "SmartShield",
    "KindRewrite",
    "EmpathyBot",
    "TruthLens",
    "StorySpace",
    "About & Safety",
]

if "page" not in st.session_state:
    st.session_state.page = "Home"

def go(page):
    st.session_state.page = page

with st.sidebar:
    st.markdown("## 💚 KindSpace AI")
    st.caption("A kinder internet starts with you.")
    st.divider()
    st.markdown("**Navigate**")
    for page in PAGES:
        if st.button(
            ("🏠  " if page == "Home" else
             "🛡️  " if page == "SmartShield" else
             "💬  " if page == "KindRewrite" else
             "💗  " if page == "EmpathyBot" else
             "🔎  " if page == "TruthLens" else
             "📚  " if page == "StorySpace" else "🌱  ") + page,
            key=f"nav_{page}",
            use_container_width=True,
            type="primary" if st.session_state.page == page else "secondary",
        ):
            go(page)
            st.rerun()
    st.divider()
    st.caption("Stage 2 • Interface foundation")
    st.caption("No accounts, tracking or external AI calls are used in this stage.")

page = st.session_state.page

def feature_card(icon, title, description, status="Interface ready"):
    st.markdown(
        f"""<div class="feature-card">
        <div style="font-size:1.7rem">{icon}</div>
        <h3 style="margin:.35rem 0">{title}</h3>
        <p style="color:#62736b;margin-bottom:.7rem">{description}</p>
        <span class="pill">{status}</span>
        </div>""",
        unsafe_allow_html=True,
    )

if page == "Home":
    st.markdown("""
    <div class="hero">
      <div class="pill">DIGITAL SAFETY • EMPATHY • WELLBEING</div>
      <h1>Make the internet a kinder place.</h1>
      <p>KindSpace AI helps people pause, understand, verify and choose more thoughtful ways to communicate.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Welcome to your safe digital space")
    st.write("Explore the tools below. Each feature will be connected to its AI capabilities in the next development stages.")

    cols = st.columns(2)
    cards = [
        ("🛡️", "SmartShield", "Review text for potentially harmful language and risky patterns.", "SmartShield"),
        ("💬", "KindRewrite", "Turn an upsetting message into a clearer, kinder alternative.", "KindRewrite"),
        ("💗", "EmpathyBot", "Find supportive next steps when an online interaction feels difficult.", "EmpathyBot"),
        ("🔎", "TruthLens", "Examine claims carefully and identify what still needs verification.", "TruthLens"),
    ]
    for i, (icon, title, desc, target) in enumerate(cards):
        with cols[i % 2]:
            feature_card(icon, title, desc)
            if st.button(f"Open {title}", key=f"open_{target}", use_container_width=True):
                go(target)
                st.rerun()

    st.markdown(" ")
    feature_card("📚", "StorySpace", "Learn digital citizenship through short stories, choices and kindness challenges.")
    if st.button("Explore StorySpace", use_container_width=True):
        go("StorySpace")
        st.rerun()

    st.divider()
    st.subheader("Our guiding principles")
    p1, p2, p3 = st.columns(3)
    p1.markdown("**🔐 Privacy first**")
    p1.caption("Only analyse content a user deliberately submits.")
    p2.markdown("**🤝 Human judgement**")
    p2.caption("AI suggestions are not proof or automatic punishment.")
    p3.markdown("**💚 Kindness by design**")
    p3.caption("Encourage reflection, respect and constructive choices.")

elif page == "SmartShield":
    st.title("🛡️ SmartShield")
    st.write("A space to review text that concerns you. The actual detection model will be added in Stage 3.")
    st.text_area("Paste a message for review", placeholder="Paste text here...", height=150, key="shield_text")
    st.info("Stage 2 preview: detection is not active yet. Do not use this page to assess a real safety emergency.")
    st.markdown("**Planned results**")
    a, b, c = st.columns(3)
    a.metric("Risk category", "To be added")
    b.metric("Confidence", "To be added")
    c.metric("Suggested next step", "To be added")
    st.caption("When activated, SmartShield will use cautious labels and explain uncertainty. It will not identify a person as a bully.")

elif page == "KindRewrite":
    st.title("💬 KindRewrite")
    st.write("A preview of the message-rewriting experience. AI rewriting will be connected in a later stage.")
    st.text_area("What would you like to say?", placeholder="Write your draft message...", height=130, key="rewrite_text")
    st.selectbox("Preferred tone", ["Kind and respectful", "Calm and clear", "Friendly and encouraging", "Firm but respectful"])
    st.info("Stage 2 preview: rewriting is not active yet.")
    st.caption("The goal is to preserve the user's meaning while removing unnecessary hostility.")

elif page == "EmpathyBot":
    st.title("💗 EmpathyBot")
    st.write("A supportive space for thinking through difficult online experiences.")
    st.chat_message("assistant").write("Hi. I'm here to listen. What happened online, and what would feel helpful right now?")
    st.text_input("Your message", placeholder="Share only what you feel comfortable sharing...", key="empathy_input")
    st.info("Stage 2 preview: conversational AI is not connected yet.")
    st.warning("This tool will not diagnose or replace a counsellor. If someone is in immediate danger, contact local emergency services or a trusted person now.")

elif page == "TruthLens":
    st.title("🔎 TruthLens")
    st.write("A careful fact-checking workspace. It will help separate claims, evidence and uncertainty.")
    st.text_area("Paste a claim or message to examine", placeholder="Example: A message making a surprising factual claim...", height=130, key="truth_text")
    st.info("Stage 2 preview: source lookup and claim assessment are not active yet.")
    st.markdown("**Planned assessment labels**")
    st.markdown("- Supported by the sources checked\n- Contradicted by the sources checked\n- Not enough evidence found\n- Opinion or prediction (not directly fact-checkable)")
    st.caption("A lack of evidence is not proof that a claim is false.")

elif page == "StorySpace":
    st.title("📚 StorySpace")
    st.write("Practice empathy and digital citizenship through short interactive scenarios.")
    st.subheader("Preview: The group chat")
    st.write("A classmate shares an embarrassing photo of another student in a group chat. Several people begin making jokes.")
    choice = st.radio(
        "What could you do?",
        [
            "Join in and add another joke",
            "Avoid sharing it and ask the group to stop",
            "Check privately with the student and offer support",
            "I am not sure what to do",
        ],
        key="story_choice",
    )
    if st.button("Reflect on my choice"):
        if choice in [
            "Avoid sharing it and ask the group to stop",
            "Check privately with the student and offer support",
        ]:
            st.success("That choice can help reduce further harm. Supporting the person privately and not spreading the image are thoughtful steps.")
        elif choice == "I am not sure what to do":
            st.info("It is okay to be unsure. A safe first step is not to forward the image and to seek help from a trusted adult.")
        else:
            st.warning("Joining in can increase the harm. Consider how the student might feel and choose not to spread the image.")
    st.caption("This is a fixed educational preview, not an AI-generated story yet.")

elif page == "About & Safety":
    st.title("🌱 About KindSpace AI")
    st.write("KindSpace AI is a digital wellbeing concept designed to encourage safer, more thoughtful online communication.")
    st.subheader("Privacy commitments")
    st.markdown("""
    - No covert monitoring of social media, chats or private accounts.
    - Users choose what content to submit.
    - This Stage 2 prototype does not send submitted text to an AI provider.
    - Avoid entering real names, contact details, school details or other sensitive information.
    """)
    st.subheader("Responsible-use commitments")
    st.markdown("""
    - AI classifications are signals for review, not proof.
    - Users should be able to question or correct a result.
    - The application will not automatically punish, expose or publicly label anyone.
    - Emotional support features will not claim to provide medical diagnosis or therapy.
    """)
    st.subheader("Project status")
    st.success("Stage 2: Navigation and interface foundation.")
    st.write("Next: connect SmartShield to a free, pretrained text moderation model and test its limitations.")

st.divider()
st.caption("KindSpace AI • Student innovation prototype • Built for safer, kinder digital communities")

