import os
import streamlit as st
from google import genai
from kindspace_core import MAX_INPUT_CHARS, SYSTEM_INSTRUCTION, TASKS, build_prompt, extract_output_text

st.set_page_config(page_title="KindSpace AI", page_icon="💛", layout="centered")
MODEL_NAME = "gemini-3.8-flash"
MAX_REQUESTS_PER_SESSION = 8
REQUEST_TIMEOUT_SECONDS = 45

def clear_text():
    st.session_state.message_input = ""

def get_api_key():
    try:
        key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        key = ""
    return key or os.getenv("GEMINI_API_KEY", "")

@st.cache_resource(show_spinner=False)
def get_gemini_client(api_key: str):
    return genai.Client(\n        api_key=api_key,\n        http_options=genai.types.HttpOptions(timeout=REQUEST_TIMEOUT_SECONDS * 1000),\n    )

def generate_kindspace_response(client, task: str, user_text: str) -> str:
    interaction = client.interactions.create(
        model=MODEL_NAME,
        system_instruction=SYSTEM_INSTRUCTION,
        input=build_prompt(task, user_text),
        store=False,
        generation_config={"temperature": 0.35, "max_output_tokens": 850},
        timeout=REQUEST_TIMEOUT_SECONDS,
    )
    answer = extract_output_text(interaction)
    if not answer:
        raise ValueError("The AI returned an empty response.")
    return answer

st.title("💛 KindSpace AI")
st.subheader("A little more kindness. A little more safety. A better digital world.")
st.write("KindSpace helps students think about online messages, choose respectful words, and find safe next steps.")
st.info("**Important:** KindSpace is a learning prototype, not a counsellor or emergency service. If a message suggests someone may be in danger, tell a trusted adult immediately. Do not enter names, phone numbers, addresses, school names, passwords, or other private details.")
with st.expander("What can KindSpace do?"):
    st.markdown(
        "- **Check a message:** spot possible bullying, hurtful language, distress signals, or claims that need checking.\n"
        "- **Rewrite it kindly:** turn an unkind message into a respectful one.\n"
        "- **Help me reply safely:** practise a calm response and learn when to block, report, or ask for help.\n"
        "- **Create a kindness mini-story:** learn digital citizenship through a short story."
    )
api_key = get_api_key()
if not api_key:
    st.warning("The app is set up, but it still needs a Gemini API key. Add GEMINI_API_KEY in Streamlit secrets before using the AI features.")
st.divider()
selected_task = st.selectbox("What would you like KindSpace to help with?", list(TASKS.keys()))
user_text = st.text_area("Paste a message or describe a situation (remove names and personal details first)", height=160, max_chars=MAX_INPUT_CHARS, placeholder="Example: Someone in our class group chat keeps making fun of another student. What could I do?", key="message_input")
st.caption(f"Please keep it under {MAX_INPUT_CHARS} characters. KindSpace does not create student profiles or save a chat history in this app.")
st.warning("**Free-tier privacy note:** prompts sent to the Gemini API may be used by Google to improve its products. Use invented examples only—never paste a real student’s private conversation or personal information.")
if "request_count" not in st.session_state:
    st.session_state.request_count = 0
col1, col2 = st.columns([1, 1])
with col1:
    run_button = st.button("✨ Ask KindSpace", type="primary", use_container_width=True)
with col2:
    st.button("Clear text", on_click=clear_text, use_container_width=True)
if run_button:
    cleaned_text = st.session_state.get("message_input", "").strip()
    if not cleaned_text:
        st.error("Please enter a message or situation first.")
    elif not api_key:
        st.error("The Gemini API key is missing. Add it in Streamlit secrets, then reload the app.")
    elif st.session_state.request_count >= MAX_REQUESTS_PER_SESSION:
        st.warning("This demo has reached its per-session request limit. Refresh the page to start a new demo session.")
    else:
        try:
            client = get_gemini_client(api_key)
            with st.spinner("KindSpace is thinking about a kind and safe response…"):
                answer = generate_kindspace_response(client, selected_task, cleaned_text)
            st.session_state.request_count += 1
            st.markdown("## 🌱 KindSpace response")
            st.markdown(answer)
            st.caption("AI can make mistakes. For serious situations, speak to a trusted adult.")
        except Exception as exc:
            st.error("KindSpace couldn't complete that request. Please try again in a moment. If the problem continues, ask an adult to check the app configuration.")
            st.caption(f"Technical detail: {type(exc).__name__}")
st.divider()
st.markdown("**Our promise:** Be kind. Protect privacy. Think before sharing. Ask a trusted adult when something feels unsafe.")
st.caption("KindSpace AI — student learning prototype")
