import streamlit as st
import os
import uuid
from io import BytesIO
from pypdf import PdfReader
from google import genai
from supabase import create_client

# PAGE CONFIG
st.set_page_config(
    page_title="EIRA AI",
    page_icon="✨",
    layout="wide"
)

# DESIGN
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

# API CONNECTIONS
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

# SESSION RESTORE
if "access_token" in st.session_state:
    try:
        res = supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )

        # keep the newest tokens
        st.session_state["access_token"] = res.session.access_token
        st.session_state["refresh_token"] = res.session.refresh_token

        current_user = supabase.auth.get_user()

        if current_user.user:
            st.session_state["user"] = current_user.user.id

    except Exception:
        for key in [
            "user", "access_token", "refresh_token",
            "chats", "active_chat"
        ]:
            st.session_state.pop(key, None)

# LOGIN / SIGNUP
if "user" not in st.session_state:

    st.title("✨ EIRA AI")
    st.caption("Your Intelligent Companion")

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            login = st.form_submit_button("Login")

        if login:
            try:
                result = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })

                st.session_state["user"] = result.user.id
                st.session_state["access_token"] = result.session.access_token
                st.session_state["refresh_token"] = result.session.refresh_token
                st.rerun()

            except Exception:
                st.error("Login failed. Check your email and password.")

    with signup_tab:
        with st.form("signup_form"):
            new_email = st.text_input("Email", key="signup_email")
            new_password = st.text_input(
                "Create password",
                type="password",
                key="signup_password"
            )
            signup = st.form_submit_button("Create Account")

        if signup:
            if len(new_password) < 6:
                st.warning("Password must be at least 6 characters.")
            else:
                try:
                    result = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password
                    })

                    if result.session:
                        st.session_state["user"] = result.user.id
                        st.session_state["access_token"] = result.session.access_token
                        st.session_state["refresh_token"] = result.session.refresh_token
                        st.rerun()
                    else:
                        st.success(
                            "Account created! Check your email, "
                            "confirm your account, then log in."
                        )

                except Exception as e:
                    st.error(f"Signup failed: {e}")

    st.stop()

# CURRENT USER
user_id = st.session_state["user"]

# LOAD CHAT HISTORY
if "chats" not in st.session_state:
    try:
        result = (
            supabase.table("chats")
            .select("*")
            .eq("user_id", user_id)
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

        # newest chat first
        st.session_state.chats = list(saved_chats.values())[::-1]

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

    st.session_state.active_chat = st.session_state.chats[0]["id"]

# PDF CONTEXT FOR CURRENT SESSION
if "pdf_context" not in st.session_state:
    st.session_state.pdf_context = {}

# NEW CHAT
def new_chat():
    chat_id = str(uuid.uuid4())

    st.session_state.chats.insert(0, {
        "id": chat_id,
        "title": "New Chat",
        "messages": []
    })

    st.session_state.active_chat = chat_id

# ACTIVE CHAT
def get_active_chat():
    return next(
        chat for chat in st.session_state.chats
        if chat["id"] == st.session_state.active_chat
    )

# SIDEBAR
with st.sidebar:

    logo_file = "803EBB8F-F639-4B7A-AF3A-53399214AB34.png"

    if os.path.exists(logo_file):
        st.image(logo_file, width=180)

    st.title("✨ EIRA AI")
    st.caption("Your Intelligent Companion")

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

    if st.button("Log out", use_container_width=True):
        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        for key in list(st.session_state.keys()):
            del st.session_state[key]

        st.rerun()

# MAIN CHAT
chat = get_active_chat()
chat_id = chat["id"]

st.title("✨ EIRA AI")
st.caption("Your Intelligent Companion")

if not chat["messages"]:
    st.markdown("### Welcome to EIRA! 👋")
    st.write("How can I help you today?")

# DISPLAY CHAT MESSAGES
for msg in chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# CHAT INPUT WITH PDF ATTACHMENT
chat_input = st.chat_input(
    "Message EIRA...",
    accept_file="multiple",
    file_type=["pdf"]
)

if chat_input:

    prompt = chat_input.text.strip()
    uploaded_files = chat_input.files

    pdf_texts = []
    attachment_names = []

    # READ ATTACHED PDF FILES
    for uploaded_file in uploaded_files:

        attachment_names.append(uploaded_file.name)

        try:
            reader = PdfReader(BytesIO(uploaded_file.getvalue()))

            if reader.is_encrypted:
                decrypt_result = reader.decrypt("")

                if not decrypt_result:
                    st.error(
                        f"{uploaded_file.name} is password protected. "
                        "Please upload an unlocked PDF."
                    )
                    continue

            extracted_text = "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

            if extracted_text.strip():
                pdf_texts.append(
                    "PDF FILE: " + uploaded_file.name +
                    "\n" + extracted_text
                )
            else:
                st.warning(
                    uploaded_file.name +
                    ": No readable text found. OCR may be required."
                )

        except Exception as e:
            st.error(f"Could not read {uploaded_file.name}: {e}")

    # ALLOW PDF-ONLY MESSAGE
    if not prompt and pdf_texts:
        prompt = "Please analyse the attached PDF and explain its contents."

    if prompt or pdf_texts:

        # SAVE PDF CONTEXT FOR FOLLOW-UP QUESTIONS
        if pdf_texts:
            old_context = st.session_state.pdf_context.get(chat_id, "")
            new_context = "\n\n".join(pdf_texts)

            st.session_state.pdf_context[chat_id] = (
                old_context + "\n\n" + new_context
            )[-100000:]

        # DISPLAY MESSAGE
        display_message = prompt

        if attachment_names:
            display_message += "\n\n📎 Attached: " + ", ".join(attachment_names)

        if not display_message.strip():
            display_message = "📎 PDF attached"

        if chat["title"] == "New Chat":
            chat["title"] = prompt[:28] or "PDF Chat"

        chat["messages"].append({
            "role": "user",
            "content": display_message
        })

        with st.chat_message("user"):
            st.markdown(display_message)

        try:

            # SAVE USER MESSAGE
            supabase.table("chats").insert({
                "chat_id": chat_id,
                "user_id": user_id,
                "title": chat["title"],
                "role": "user",
                "content": display_message
            }).execute()

            # BUILD AI CONVERSATION
            conversation = []

            for message in chat["messages"][-20:]:
                conversation.append({
                    "role": (
                        "user"
                        if message["role"] == "user"
                        else "model"
                    ),
                    "parts": [
                        {"text": message["content"]}
                    ]
                })

            # ADD PDF CONTENT TO CURRENT REQUEST
            pdf_context = st.session_state.pdf_context.get(chat_id, "")

            if pdf_context:
                conversation.append({
                    "role": "user",
                    "parts": [{
                        "text": (
                            "Use this attached PDF content when answering "
                            "the user's questions. If the answer is not "
                            "available in the PDF, say so clearly.\n\n"
                            + pdf_context[:100000]
                        )
                    }]
                })

            with st.chat_message("assistant"):
                with st.spinner("EIRA is thinking..."):

                    response = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=conversation
                    )

                    answer = response.text or "No response received."

                    st.markdown(answer)

            chat["messages"].append({
                "role": "assistant",
                "content": answer
            })

            # SAVE AI RESPONSE
            supabase.table("chats").insert({
                "chat_id": chat_id,
                "user_id": user_id,
                "title": chat["title"],
                "role": "assistant",
                "content": answer
            }).execute()

        except Exception as e:
            st.error(f"Error: {e}")