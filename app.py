
import streamlit as st
from google import genai
import uuid

st.set_page_config(
    page_title="My Personal AI",
    page_icon="🤖",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #101114;
    color: #ffffff;
}
[data-testid="stSidebar"] {
    background: #17181d;
}
.stChatMessage {
    background: #202127;
    border-radius: 14px;
    padding: 12px;
}
.stChatInput textarea {
    background: #202127;
    color: white;
}
h1, h2, h3, p, label {
    color: #ffffff;
}
</style>
""", unsafe_allow_html=True)

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

if "chats" not in st.session_state:
    first_id = str(uuid.uuid4())
    st.session_state.chats = [{
        "id": first_id,
        "title": "New Chat",
        "messages": []
    }]
    st.session_state.active_chat = first_id

def new_chat():
    chat_id = str(uuid.uuid4())
    st.session_state.chats.insert(0, {
        "id": chat_id,
        "title": "New Chat",
        "messages": []
    })
    st.session_state.active_chat = chat_id

def get_active_chat():
    return next(
        chat for chat in st.session_state.chats
        if chat["id"] == st.session_state.active_chat
    )

with st.sidebar:
    st.title("🤖 My Personal AI")
    st.caption("Your personal AI assistant")

    if st.button("＋ New Chat", use_container_width=True):
        new_chat()
        st.rerun()

    st.divider()
    st.subheader("Chat History")

    for chat in st.session_state.chats:
        if st.button(
            "💬 " + chat["title"][:28],
            key=chat["id"],
            use_container_width=True
        ):
            st.session_state.active_chat = chat["id"]
            st.rerun()

    st.divider()
    st.caption("Powered by Gemini AI")

chat = get_active_chat()

st.title("🤖 My Personal AI")
st.caption("Ask anything. Let's explore together.")

if not chat["messages"]:
    st.markdown("### Welcome! 👋")
    st.write("How can I help you today?")

for msg in chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Message My Personal AI...")

if prompt:
    chat["messages"].append({
        "role": "user",
        "content": prompt
    })

    if chat["title"] == "New Chat":
        chat["title"] = prompt[:28]

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            try:
                history = [
                    {
                        "role": "user" if m["role"] == "user"
                        else "model",
                        "parts": [{"text": m["content"]}]
                    }
                    for m in chat["messages"]
                ]

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=history
                )

                answer = response.text or "No response received."

            except Exception as e:
                answer = f"Error: {e}"

            st.markdown(answer)

    chat["messages"].append({
        "role": "assistant",
        "content": answer
    })
