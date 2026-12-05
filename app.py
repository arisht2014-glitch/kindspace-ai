import json
import sqlite3
from datetime import datetime
import streamlit as st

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


def load_all_sessions():
    c.execute("SELECT id, title FROM sessions ORDER BY updated_at DESC")
    return c.fetchall()


def load_messages(session_id):
    c.execute("SELECT messages FROM sessions WHERE id = ?", (session_id,))
    row = c.fetchone()
    return json.loads(row[0]) if row else []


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


def delete_session(session_id):
    c.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()


# --- 2. SESSION STATE INITIALIZATION ---
if "current_session_id" not in st.session_state:
    st.session_state.current_session_id = datetime.now().strftime("%Y%m%d%H%M%S")
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- 3. SIDEBAR DASHBOARD (Gemini-style history panel) ---
with st.sidebar:
    st.title("Kind Space")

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
    save_session(
        st.session_state.current_session_id,
        chat_title,
        st.session_state.messages,
    )
    st.rerun()
