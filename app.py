import streamlit as st
from google import genai

st.set_page_config(
    page_title="My Personal AI",
    page_icon="🤖"
)

st.title("🤖 My Personal AI")
st.write("Your personal AI assistant")

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("Ask me anything...")

if prompt:
    st.session_state.messages.append(
        {"role": "user", "content": prompt}
    )

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                response = client.models.generate_content(
                   model="gemini-3.5-flash-lite",
                    contents=prompt
                )
                answer = response.text or "No response received."
            except Exception as e:
                answer = f"Error: {e}"

            st.write(answer)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer}
    )