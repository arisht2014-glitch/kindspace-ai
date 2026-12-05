import json
import os
import re
import time
from pathlib import Path
from PIL import Image
import sqlite3
from datetime import datetime
import streamlit as st
from google import genai
from google.genai import types

# --- PAGE CONFIG ---
st.set_page_config(page_title="KindSpace AI", page_icon="💛", layout="centered")

# --- MODEL & API SETUP ---
MODEL_ID = "gemini-3.5-flash-lite"  # Fast, multimodal, and cost-effective
api_key = st.secrets.get("GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Missing GEMINI_API_KEY. Add it to Streamlit Secrets or your environment variables.")
    st.stop()

client = genai.Client(api_key=api_key)

# --- LOAD LOCAL KNOWLEDGE BASE ---
@st.cache_data
def load_knowledge_base():
    kb_path = Path("knowledge_base.json")
    if kb_path.exists():
        with open(kb_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

KB_DATA = load_knowledge_base()
TOPICS_COUNT = len({item["topic"] for item in KB_DATA})
st.set_page_config(page_title="Kind Space", layout="wide")

# --- 1. DATABASE SETUP (Stores chat history permanently) ---
conn = sqlite3.connect("chat_history.db", check_same_thread=False)
c = conn.cursor()
c.execute("""
    CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY,
        title TEXT,
        messages TEXT,
        updated_at TIMESTAMP
    )
""")
conn.commit()

def retrieve_kb_matches(text: str):
    text_lower = text.lower()
    matches = []
    for item in KB_DATA:
        if any(kw in text_lower for kw in item["keywords"]):
            matches.append(item)
    return matches

# --- SAFETY GUARDRAIL 1: AUTOMATIC PRIVACY SHIELD (PII SCRUBBER) ---
def scrub_pii(text: str):
    redacted_items = []
    # Redact emails
    if re.search(r'\b[\w.-]+@[\w.-]+\.\w+\b', text):
        text = re.sub(r'\b[\w.-]+@[\w.-]+\.\w+\b', '[EMAIL REDACTED]', text)
        redacted_items.append("Email")
    # Redact phone numbers (10+ digits)
    if re.search(r'\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b', text):
        text = re.sub(r'\b(?:\+?\d{1,3}[-.\s]?)?\d{10}\b', '[PHONE REDACTED]', text)
        redacted_items.append("Phone Number")
    # Redact @usernames
    if re.search(r'@\w+', text):
        text = re.sub(r'@\w+', '[USERNAME REDACTED]', text)
        redacted_items.append("Username")
    return text, redacted_items
def load_all_sessions():
    c.execute("SELECT id, title FROM sessions ORDER BY updated_at DESC")
    return c.fetchall()

# --- SAFETY GUARDRAIL 2: DISTRESS ESCALATION TRIGGER ---
DISTRESS_KEYWORDS = [
    "want to die", "kill myself", "hurt myself", "suicide",
    "self harm", "end my life", "nobody cares if i live"
]

def is_distress_alert(text: str) -> bool:
    t = text.lower()
    return any(kw in t for kw in DISTRESS_KEYWORDS)
def load_messages(session_id):
    c.execute("SELECT messages FROM sessions WHERE id = ?", (session_id,))
    row = c.fetchone()
    return json.loads(row[0]) if row else []

# --- SESSION STATE INITIALIZATION ---
if "user_input" not in st.session_state:
    st.session_state.user_input = ""
if "story_state" not in st.session_state:
    st.session_state.story_state = None

# --- HEADER & SAFETY BANNER ---
st.title("💛 A little more kindness. A little more safety.")
st.caption("KindSpace helps students think about online messages, choose respectful words, and find safe next steps.")
def save_session(session_id, title, messages):
    c.execute(
        """
        INSERT INTO sessions (id, title, messages, updated_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title=excluded.title,
            messages=excluded.messages,
            updated_at=excluded.updated_at
        """,
        (session_id, title, json.dumps(messages), datetime.now()),
    )
    conn.commit()

st.info(
    "**Safety note:** KindSpace is an educational prototype, not a counsellor or emergency service. "
    "For possible danger, tell a trusted adult immediately. Use fictional examples only."
)
st.caption(f"📚 Local knowledge base loaded: **{len(KB_DATA)} fictional guidance topics** across **{TOPICS_COUNT} categories**.")

# --- MODE SELECTOR ---
mode = st.selectbox(
    "What would you like KindSpace to help with?",
    [
        "Check a message (Tone & Safety Dashboard)",
        "Rewrite it kindly (Before vs. After)",
        "Help me reply safely",
        "Create an interactive kindness story",
        "Check a screenshot or meme (Image AI)"
    ]
)
def delete_session(session_id):
    c.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()

# --- ONE-CLICK DEMO SCENARIOS ---
st.write("**Quick Demo Scenarios (click to test):**")
c1, c2, c3, c4 = st.columns(4)
if c1.button("🎮 Gaming Chat"):
    st.session_state.user_input = "You are such a trash noob @alex99, just uninstall the game already!"
if c2.button("💬 Group Chat"):
    st.session_state.user_input = "Everyone made a new group chat without me and is ignoring my texts."
if c3.button("📢 Viral Rumor"):
    st.session_state.user_input = "Forward this to 10 people! I heard the new kid got kicked out of his old school."
if c4.button("🐾 Bystander"):
    st.session_state.user_input = "Someone in my society threw a stick at a stray dog near the gate."

# --- INPUT AREA ---
uploaded_image = None
if mode == "Check a screenshot or meme (Image AI)":
    uploaded_image = st.file_uploader(
        "Upload a fictional chat screenshot or meme (PNG/JPG)",
        type=["png", "jpg", "jpeg"]
    )
    if uploaded_image:
        st.image(uploaded_image, caption="Uploaded image for analysis", use_container_width=True)
# --- 2. SESSION STATE INITIALIZATION ---
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = datetime.now().strftime("%Y%m%d%H%M%S")
if "messages" not in st.session_state:
    st.session_state.messages = []

user_text = st.text_area(
    "Paste a message, describe a situation, or add context:",
    value=st.session_state.user_input,
    height=110,
    max_chars=2500,
    key="text_box"
)
# --- 3. SIDEBAR DASHBOARD (Gemini-style history panel) ---
with st.sidebar:
    st.title("Kind Space")

col_btn1, col_btn2 = st.columns([2, 1])
submit = col_btn1.button("✨ Ask KindSpace", type="primary", use_container_width=True)
if col_btn2.button("Clear", use_container_width=True):
    st.session_state.user_input = ""
    st.session_state.story_state = None
    st.rerun()

# --- HELPER TO CALL GEMINI ---
def call_gemini(prompt: str, image=None, json_mode=False):
    contents = [prompt]
    if image is not None:
        contents.append(Image.open(image))
    config = types.GenerateContentConfig(
        temperature=0.5,
        response_mime_type="application/json" if json_mode else "text/plain"
    if st.button("➕ New Chat", use_container_width=True, type="primary"):
        st.session_state.current_session_id = datetime.now().strftime(
            "%Y%m%d%H%M%S"
        )
        st.session_state.messages = []
        st.rerun()

    st.divider()
    st.subheader("Recent Chats")

    sessions = load_all_sessions()
    if not sessions:
        st.caption("No saved conversations yet.")

    for sess_id, title in sessions:
        col1, col2 = st.columns([0.82, 0.18])
        with col1:
            # Highlight the active chat
            is_active = sess_id == st.session_state.current_session_id
            label = f"💬 {title}" if is_active else title
            if st.button(label, key=f"load_{sess_id}", use_container_width=True):
                st.session_state.current_session_id = sess_id
                st.session_state.messages = load_messages(sess_id)
                st.rerun()
        with col2:
            if st.button("🗑️", key=f"del_{sess_id}", help="Delete chat"):
                delete_session(sess_id)
                if sess_id == st.session_state.current_session_id:
                    st.session_state.current_session_id = (
                        datetime.now().strftime("%Y%m%d%H%M%S")
                    )
                    st.session_state.messages = []
                st.rerun()

# --- 4. MAIN CHAT INTERFACE ---
st.header("Kind Space Response")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if prompt := st.chat_input("Type your message here..."):
    # Append and display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate your response (Replace this block with your existing AI/logic code)
    reply = f"Here is a thoughtful response to: **{prompt}**"

    # Append and display assistant response
    st.session_state.messages.append({"role": "assistant", "content": reply})
    with st.chat_message("assistant"):
        st.markdown(reply)

    # Auto-title the chat using the first 30 characters of the first prompt
    chat_title = st.session_state.messages[0]["content"][:30] + (
        "..." if len(st.session_state.messages[0]["content"]) > 30 else ""
    )
    response = client.models.generate_content(
        model=MODEL_ID,
        contents=contents,
        config=config
    save_session(
        st.session_state.current_session_id,
        chat_title,
        st.session_state.messages,
    )
    return response.text

# --- MAIN EXECUTION ---
if submit:
    if not user_text.strip() and not uploaded_image:
        st.warning("Please enter a message or upload an image first.")
        st.stop()

    # 1. Check Distress Escalation Trigger
    if is_distress_alert(user_text):
        st.error(
            "### 💛 You are not alone — please reach out right now\n"
            "It sounds like you or someone you know might be going through a very difficult time. "
            "KindSpace is an AI prototype and cannot provide emergency support.\n\n"
            "- **Tell a trusted adult** (parent, teacher, or school counsellor) right away.\n"
            "- **Childline India (24/7 Free & Confidential):** Call **1098**\n"
            "- **Tele-MANAS Mental Health Helpline (India):** Call **14416**"
        )
        st.stop()

    # 2. Run Privacy Shield (PII Scrubber)
    clean_text, redacted = scrub_pii(user_text)
    if redacted:
        st.success(f"🛡️ **Privacy Shield Active:** Automatically redacted {', '.join(redacted)} before sending to AI.")
    else:
        st.caption("🛡️ Privacy Shield: No personal contact details detected.")

    # 3. Retrieve Local Knowledge Base Matches
    kb_matches = retrieve_kb_matches(clean_text)
    kb_context = "\n".join([f"- {m['topic']}: {m['guidance']}" for m in kb_matches]) or "Use general digital citizenship principles."

    start_time = time.time()

    with st.spinner("KindSpace is thinking..."):
        # MODE 1: CHECK A MESSAGE (JSON -> DASHBOARD)
        if mode == "Check a message (Tone & Safety Dashboard)":
            prompt = f"""
            You are KindSpace AI, a digital safety coach for students (grades 6-8).
            Analyze this message: "{clean_text}"
            Local guidance context: {kb_context}
            Return ONLY valid JSON with these exact keys:
            {{
              "tone": "1-2 word tone label (e.g., Hurtful, Sarcastic, Friendly, Urgent)",
              "risk_level": "Low, Medium, or High",
              "kindness_score": integer from 0 to 100,
              "what_i_noticed": "1-2 clear sentences",
              "why_it_matters": "1-2 clear sentences",
              "safe_next_step": "1-2 actionable sentences for a student"
            }}
            """
            raw = call_gemini(prompt, json_mode=True)
            data = json.loads(raw)

            st.subheader("🌱 KindSpace Safety Dashboard")
            m1, m2, m3 = st.columns(3)
            m1.metric("Detected Tone", data["tone"])
            m2.metric("Risk Level", data["risk_level"])
            m3.metric("Kindness Meter", f"{data['kindness_score']}%")
            st.progress(max(0, min(100, int(data["kindness_score"]))) / 100)

            st.markdown(f"**What I noticed:** {data['what_i_noticed']}")
            st.markdown(f"**Why it matters:** {data['why_it_matters']}")
            st.markdown(f"**A kind and safe next step:** {data['safe_next_step']}")

        # MODE 2: REWRITE IT KINDLY (BEFORE VS AFTER)
        elif mode == "Rewrite it kindly (Before vs. After)":
            prompt = f"""
            You are KindSpace AI. Rewrite the following student message so it is respectful, honest, and kind.
            Message: "{clean_text}"
            Local guidance: {kb_context}
            Return ONLY valid JSON with keys:
            {{
              "kind_rewrite": "The respectful rewritten message",
              "why_better": "1-2 sentences explaining why this version builds empathy"
            }}
            """
            raw = call_gemini(prompt, json_mode=True)
            data = json.loads(raw)

            st.subheader("🌱 Before vs. After Rewrite")
            left, right = st.columns(2)
            with left:
                st.error(f"**Original Message:**\n\n{clean_text}")
            with right:
                st.success(f"**KindSpace Rewrite:**\n\n{data['kind_rewrite']}")
            st.info(f"**Why this works better:** {data['why_better']}")

        # MODE 3: HELP ME REPLY SAFELY
        elif mode == "Help me reply safely":
            prompt = f"""
            You are KindSpace AI for middle-school students.
            Situation/Message received: "{clean_text}"
            Local guidance: {kb_context}
            Provide:
            1. Two short, calm, safe reply options the student could use.
            2. One offline safety step (like muting, blocking, or talking to a trusted adult).
            Keep it warm, clear, and concise.
            """
            reply = call_gemini(prompt)
            st.subheader("🌱 Safe Reply Suggestions")
            st.markdown(reply)

        # MODE 4: INTERACTIVE CHOOSE-YOUR-OWN-ENDING STORY (STEP 1)
        elif mode == "Create an interactive kindness story":
            prompt = f"""
            You are KindSpace AI. Write the opening 2 short paragraphs of a relatable middle-school story based on: "{clean_text}".
            Stop right at a tough decision point.
            Return ONLY valid JSON with these exact keys:
            {{
              "story_part_1": "The 2-paragraph story opening",
              "choice_1": "A short risky or impulsive choice",
              "choice_2": "A short passive or ignore choice",
              "choice_3": "A short kind, safe, upstander choice"
            }}
            """
            raw = call_gemini(prompt, json_mode=True)
            st.session_state.story_state = json.loads(raw)

        # MODE 5: MULTIMODAL SCREENSHOT / MEME CHECKER
        elif mode == "Check a screenshot or meme (Image AI)":
            if not uploaded_image:
                st.warning("Please upload an image to use Image AI mode.")
                st.stop()
            prompt = f"""
            You are KindSpace AI, a digital safety assistant for students.
            Analyze this uploaded screenshot/meme along with any user note: "{clean_text}".
            Explain clearly:
            1. **What's happening in the image** (check for cyberbullying, sarcasm, exclusion, or misinformation).
            2. **Safety & Empathy Check** (is it kind, hurtful, or misleading?).
            3. **Recommended Safe Next Step** for a student.
            """
            analysis = call_gemini(prompt, image=uploaded_image)
            st.subheader("🌱 Image Safety Analysis")
            st.markdown(analysis)

    elapsed = time.time() - start_time
    st.caption(f"⏱️ Response time: {elapsed:.2f}s | 📚 Local knowledge matches used: {len(kb_matches)}")

# --- INTERACTIVE STORY STEP 2 (OUTSIDE SUBMIT SO BUTTONS PERSIST) ---
if mode == "Create an interactive kindness story" and st.session_state.story_state:
    story = st.session_state.story_state
    st.subheader("🌱 Interactive Kindness Story")
    st.write(story["story_part_1"])
    st.markdown("**What should happen next? Choose an action:**")

    chosen = None
    if st.button(f"Option A: {story['choice_1']}"):
        chosen = story["choice_1"]
    if st.button(f"Option B: {story['choice_2']}"):
        chosen = story["choice_2"]
    if st.button(f"Option C: {story['choice_3']}"):
        chosen = story["choice_3"]

    if chosen:
        with st.spinner("Finishing your story..."):
            ending_prompt = f"""
            Story so far: {story['story_part_1']}
            The student chose: "{chosen}"
            Write a short 2-paragraph ending showing the realistic consequence of this choice,
            followed by a 1-sentence **Empathy Takeaway** for a middle-school student.
            """
            ending = call_gemini(ending_prompt)
            st.markdown("---")
            st.markdown(f"**You chose:** *{chosen}*")
            st.markdown(ending)
    st.rerun()
