import streamlit as st

st.set_page_config(
    page_title="My Personal AI",
    page_icon="🤖"
)

st.title("🤖 My Personal AI")

st.write("Welcome! I am your personal AI assistant.")

message = st.chat_input("Ask me anything...")

if message:
    st.write("You asked:", message)
    st.write("Hello! I am your AI assistant.")