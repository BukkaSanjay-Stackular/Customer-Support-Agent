from __future__ import annotations

import os
import uuid

import requests
import streamlit as st


def _backend_url() -> str:
    return os.getenv("BACKEND_URL", "http://127.0.0.1:8000")


st.set_page_config(page_title="Customer Support Agent", layout="centered")
st.title("Autonomous Customer Support Agent")

if "conversation_id" not in st.session_state:
    st.session_state["conversation_id"] = str(uuid.uuid4())

if "messages" not in st.session_state:
    st.session_state["messages"] = []

for role, content in st.session_state["messages"]:
    with st.chat_message(role):
        st.write(content)

user_msg = st.chat_input("Ask a support question...")

if user_msg:
    st.session_state["messages"].append(("user", user_msg))

    payload = {
        "message": user_msg,
        "conversation_id": st.session_state["conversation_id"],
    }

    try:
        resp = requests.post(f"{_backend_url()}/chat", json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()

        if data.get("escalate"):
            st.warning("Escalation recommended: handing off to a human agent.")

        if data.get("trace_id"):
            st.caption(f"Trace ID: {data['trace_id']}")

        if data.get("handoff_note"):
            with st.expander("Handoff note (for human agent)"):
                st.code(str(data["handoff_note"]), language="text")

        st.session_state["conversation_id"] = data["conversation_id"]
        st.session_state["messages"].append(("assistant", data["response"]))
        st.rerun()
    except Exception as e:  # noqa: BLE001
        st.error(f"Backend error: {e}")
