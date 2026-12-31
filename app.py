import streamlit as st
from google import genai
from supabase import create_client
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
    color: white;
}
[data-testid="stSidebar"] {
    background: #17181d;
}
.stChatMessage {
    background: #202127;
    border-radius: 14px;
    padding: 12px;
}
h1, h2, h3, p, label {
    color: white;
}
</style>
""", unsafe_allow_html=True)

# Connect APIs
client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

# Load saved chats
if "chats" not in st.session_state:
    try:
        result = (
            supabase.table("chats")
            .select("*")
            .order("created_at")
            .execute()
        )

        saved_chats = {}

        for row in result.data:
            chat_id = row["chat_id"]

            if chat_id not in saved_chats:
                saved_chats[chat_id] = {
                    "id": chat_id,
                    "title": row["title"] or "New Chat",
                    "messages": []
                }

            saved_chats[chat_id]["messages"].append({
                "role": row["role"],
                "content": row["content"]
            })

        st.session_state.chats = list(saved_chats.values())

    except Exception as e:
        st.error(f"Database error: {e}")
        st.stop()

    if not st.session_state.chats:
        first_id = str(uuid.uuid4())
        st.session_state.chats = [{
            "id": first_id,
            "title": "New Chat",
            "messages": []
        }]

    st.session_state.active_chat = (
        st.session_state.chats[0]["id"]
    )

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

# Sidebar
with st.sidebar:
    st.title("🤖 My Personal AI")
    st.caption("Your personal AI assistant")

    if st.button("＋ New Chat", use_container_width=True):
        new_chat()
        st.rerun()

    st.divider()
    st.subheader("Chat History")

    for chat_item in st.session_state.chats:
        if st.button(
            "💬 " + chat_item["title"][:28],
            key=chat_item["id"],
            use_container_width=True
        ):
            st.session_state.active_chat = chat_item["id"]
            st.rerun()

    st.divider()
    st.caption("Powered by Gemini AI")

# Main chat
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
    if chat["title"] == "New Chat":
        chat["title"] = prompt[:28]

    chat["messages"].append({
        "role": "user",
        "content": prompt
    })

    with st.chat_message("user"):
        st.markdown(prompt)

    try:
        supabase.table("chats").insert({
            "chat_id": chat["id"],
            "title": chat["title"],
            "role": "user",
            "content": prompt
        }).execute()

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

                answer = response.text or "No response received."

                st.markdown(answer)

        chat["messages"].append({
            "role": "assistant",
            "content": answer
        })

        supabase.table("chats").insert({
            "chat_id": chat["id"],
            "title": chat["title"],
            "role": "assistant",
            "content": answer
        }).execute()

    except Exception as e:
        st.error(f"Error: {e}")