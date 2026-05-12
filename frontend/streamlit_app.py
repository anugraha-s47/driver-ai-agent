import os

import requests
import streamlit as st
from dotenv import load_dotenv


load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="TailorTalk Drive Search", page_icon="🔎", layout="centered")
st.title("TailorTalk Drive Search")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": "Tell me what file you want to find in Google Drive.",
        }
    ]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input("Search by name, type, date, or document content")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Searching Drive..."):
            try:
                response = requests.post(
                    f"{BACKEND_URL}/chat",
                    json={
                        "message": prompt,
                        "history": st.session_state.messages[:-1],
                    },
                    timeout=60,
                )
                if not response.ok:
                    try:
                        detail = response.json().get("detail", response.text)
                    except ValueError:
                        detail = response.text
                    raise RuntimeError(detail)

                data = response.json()
                answer = data["answer"]
                st.markdown(answer)
                with st.expander("Drive query"):
                    st.code(data["query"], language="text")
            except requests.RequestException as exc:
                answer = f"I could not reach the backend at `{BACKEND_URL}`. Details: {exc}"
                st.error(answer)
            except RuntimeError as exc:
                answer = f"Backend setup issue: {exc}"
                st.error(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer})
