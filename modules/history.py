"""Conversation storage helpers for the ChatGPT-style KindSpace workspace.

Conversation data is held in Streamlit session state only. It is not a durable
account history and is not shared between users.
"""
from datetime import datetime
from uuid import uuid4

import streamlit as st

MAX_CONVERSATIONS = 40
MAX_MESSAGES_PER_CONVERSATION = 120


def initialise_conversations():
    st.session_state.setdefault("ks_conversations", {})
    st.session_state.setdefault("ks_active_conversation", None)


def new_conversation():
    initialise_conversations()
    conversation_id = uuid4().hex
    now = datetime.now().astimezone()
    st.session_state["ks_conversations"][conversation_id] = {
        "id": conversation_id,
        "title": "New chat",
        "created_at": now.strftime("%d %b %Y, %I:%M %p"),
        "updated_at": now.strftime("%d %b %Y, %I:%M %p"),
        "updated_sort": now.timestamp(),
        "messages": [],
        "pending_story": None,
    }
    st.session_state["ks_active_conversation"] = conversation_id

    conversations = st.session_state["ks_conversations"]
    if len(conversations) > MAX_CONVERSATIONS:
        ordered = sorted(
            conversations.values(),
            key=lambda item: item.get("updated_sort", 0),
        )
        for old in ordered:
            if len(conversations) <= MAX_CONVERSATIONS:
                break
            if old["id"] != conversation_id:
                conversations.pop(old["id"], None)
    return conversation_id


def get_active_conversation():
    initialise_conversations()
    conversation_id = st.session_state.get("ks_active_conversation")
    conversations = st.session_state["ks_conversations"]
    if conversation_id not in conversations:
        conversation_id = new_conversation()
    return conversations[conversation_id]


def add_message(role, content, image_attached=False):
    conversation = get_active_conversation()
    conversation["messages"].append({
        "role": role,
        "content": str(content),
        "image_attached": bool(image_attached),
    })
    conversation["messages"] = conversation["messages"][-MAX_MESSAGES_PER_CONVERSATION:]
    now = datetime.now().astimezone()
    conversation["updated_at"] = now.strftime("%d %b %Y, %I:%M %p")
    conversation["updated_sort"] = now.timestamp()

    if conversation["title"] == "New chat" and role == "user":
        clean_title = " ".join(str(content).split())
        conversation["title"] = (clean_title[:42] + "…") if len(clean_title) > 42 else (clean_title or "New chat")


def list_conversations():
    initialise_conversations()
    return sorted(
        st.session_state["ks_conversations"].values(),
        key=lambda item: item.get("updated_sort", 0),
        reverse=True,
    )


def select_conversation(conversation_id):
    if conversation_id in st.session_state.get("ks_conversations", {}):
        st.session_state["ks_active_conversation"] = conversation_id


def delete_conversation(conversation_id):
    conversations = st.session_state.get("ks_conversations", {})
    conversations.pop(conversation_id, None)
    if st.session_state.get("ks_active_conversation") == conversation_id:
        if conversations:
            most_recent = max(
                conversations.values(),
                key=lambda item: item.get("updated_sort", 0),
            )
            st.session_state["ks_active_conversation"] = most_recent["id"]
        else:
            st.session_state["ks_active_conversation"] = None
            new_conversation()


def clear_conversations():
    st.session_state["ks_conversations"] = {}
    st.session_state["ks_active_conversation"] = None
    new_conversation()
