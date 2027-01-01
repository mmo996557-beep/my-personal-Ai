
import streamlit as st
import os
import uuid
import hashlib
from io import BytesIO
from pypdf import PdfReader
from google import genai
from supabase import create_client

# -----------------------------
# PAGE CONFIG
# -----------------------------
st.set_page_config(
    page_title="EIRA AI",
    page_icon="✨",
    layout="wide"
)

# -----------------------------
# CUSTOM DESIGN
# -----------------------------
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

# -----------------------------
# API CONNECTIONS
# -----------------------------
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

# -----------------------------
# SESSION RESTORE
# -----------------------------
if "access_token" in st.session_state:

    try:
        supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )

        current_user = supabase.auth.get_user()

        if current_user.user:
            st.session_state["user"] = current_user.user.id

    except Exception:
        for key in [
            "user",
            "access_token",
            "refresh_token",
            "chats",
            "active_chat"
        ]:
            st.session_state.pop(key, None)

# -----------------------------
# LOGIN / SIGNUP
# -----------------------------
if "user" not in st.session_state:

    st.title("✨ EIRA AI")
    st.caption("Your Intelligent Companion")

    login_tab, signup_tab = st.tabs([
        "Login",
        "Sign Up"
    ])

    with login_tab:

        with st.form("login_form"):

            email = st.text_input("Email")

            password = st.text_input(
                "Password",
                type="password"
            )

            login = st.form_submit_button("Login")

        if login:

            try:
                result = supabase.auth.sign_in_with_password({
                    "email": email,
                    "password": password
                })

                st.session_state["user"] = result.user.id

                st.session_state["access_token"] = (
                    result.session.access_token
                )

                st.session_state["refresh_token"] = (
                    result.session.refresh_token
                )

                st.rerun()

            except Exception:
                st.error(
                    "Login failed. Check your email and password."
                )

    with signup_tab:

        with st.form("signup_form"):

            new_email = st.text_input(
                "Email",
                key="signup_email"
            )

            new_password = st.text_input(
                "Create password",
                type="password",
                key="signup_password"
            )

            signup = st.form_submit_button("Create Account")

        if signup:

            if len(new_password) < 6:

                st.warning(
                    "Password must be at least 6 characters."
                )

            else:

                try:
                    result = supabase.auth.sign_up({
                        "email": new_email,
                        "password": new_password
                    })

                    if result.session:

                        st.session_state["user"] = result.user.id

                        st.session_state["access_token"] = (
                            result.session.access_token
                        )

                        st.session_state["refresh_token"] = (
                            result.session.refresh_token
                        )

                        st.rerun()

                    else:
                        st.success(
                            "Account created! Check your email, "
                            "confirm your account, then log in."
                        )

                except Exception as e:
                    st.error(f"Signup failed: {e}")

    st.stop()

# -----------------------------
# CURRENT USER
# -----------------------------
user_id = st.session_state["user"]

# -----------------------------
# LOAD CHAT HISTORY
# -----------------------------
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

        st.session_state.chats = list(
            saved_chats.values()
        )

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

# -----------------------------
# NEW CHAT
# -----------------------------
def new_chat():

    chat_id = str(uuid.uuid4())

    st.session_state.chats.insert(0, {
        "id": chat_id,
        "title": "New Chat",
        "messages": []
    })

    st.session_state.active_chat = chat_id

# -----------------------------
# ACTIVE CHAT
# -----------------------------
def get_active_chat():

    return next(
        chat
        for chat in st.session_state.chats
        if chat["id"] == st.session_state.active_chat
    )

# -----------------------------
# SIDEBAR
# -----------------------------
with st.sidebar:

    logo_file = (
        "803EBB8F-F639-4B7A-AF3A-53399214AB34.png"
    )

    if os.path.exists(logo_file):
        st.image(logo_file, width=180)
    else:
        st.warning("EIRA logo file not found.")

    st.title("✨ EIRA AI")
    st.caption("Your Intelligent Companion")

    if st.button(
        "＋ New Chat",
        use_container_width=True
    ):
        new_chat()
        st.rerun()

    # CHAT HISTORY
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

    # -----------------------------
    # EIRA PDF ASSISTANT
    # -----------------------------
    st.divider()
    st.subheader("📄 EIRA PDF Assistant")

    uploaded_pdf = st.file_uploader(
        "Upload your PDF",
        type=["pdf"],
        key="eira_pdf"
    )

    if uploaded_pdf:

        pdf_data = uploaded_pdf.getvalue()

        pdf_hash = hashlib.sha256(pdf_data).hexdigest()

        # Reset when a different PDF is uploaded
        if st.session_state.get("eira_pdf_hash") != pdf_hash:

            for key in [
                "eira_pdf_text",
                "eira_pdf_answer",
                "eira_pdf_question",
                "eira_pdf_needs_password",
                "eira_pdf_pages",
                "eira_pdf_password"
            ]:
                st.session_state.pop(key, None)

            st.session_state["eira_pdf_hash"] = pdf_hash

        
        # OPEN PDF
        if st.button(
            "📖 Open PDF",
            key="eira_read_pdf",
            use_container_width=True
        ):

            try:
                reader = PdfReader(BytesIO(pdf_data))

                if reader.is_encrypted:
                    # First try opening without a password
                    decrypt_result = reader.decrypt("")

                    if not decrypt_result:
                        st.session_state["eira_pdf_needs_password"] = True
                        st.warning(
                            "This PDF requires a password. "
                            "Please enter the password to unlock it."
                        )

                    else:
                        pdf_text = "\n".join(
                            page.extract_text() or ""
                            for page in reader.pages
                        )

                        if pdf_text.strip():
                            st.session_state["eira_pdf_text"] = pdf_text
                            st.session_state["eira_pdf_pages"] = len(reader.pages)
                            st.session_state.pop("eira_pdf_answer", None)
                            st.session_state.pop("eira_pdf_needs_password", None)
                            st.success("PDF opened successfully!")
                        else:
                            st.warning(
                                "No readable text found. "
                                "This PDF may be scanned."
                            )

                else:
                    pdf_text = "\n".join(
                        page.extract_text() or ""
                        for page in reader.pages
                    )

                    if pdf_text.strip():
                        st.session_state["eira_pdf_text"] = pdf_text
                        st.session_state["eira_pdf_pages"] = len(reader.pages)
                        st.session_state.pop("eira_pdf_answer", None)
                        st.success("PDF opened successfully!")
                    else:
                        st.warning(
                            "No readable text found. "
                            "This PDF may be scanned."
                        )

            except Exception as e:
                st.error(f"PDF reading error: {e}")


        # PASSWORD INPUT ONLY FOR ENCRYPTED PDF
        if st.session_state.get("eira_pdf_needs_password"):

            pdf_password = st.text_input(
                "Enter PDF password",
                type="password",
                key="eira_pdf_password"
            )

            if st.button(
                "🔓 Unlock PDF",
                key="eira_unlock_pdf",
                use_container_width=True
            ):

                if not pdf_password:

                    st.warning("Please enter the PDF password.")

                else:

                    try:
                        reader = PdfReader(BytesIO(pdf_data))

                        decrypt_result = reader.decrypt(pdf_password)

                        if decrypt_result:

                            pdf_text = "\n".join(
                                page.extract_text() or ""
                                for page in reader.pages
                            )

                            if pdf_text.strip():

                                st.session_state["eira_pdf_text"] = pdf_text

                                st.session_state["eira_pdf_pages"] = (
                                    len(reader.pages)
                                )

                                st.session_state.pop(
                                    "eira_pdf_answer", None
                                )

                                st.session_state.pop(
                                    "eira_pdf_needs_password", None
                                )

                                st.success("PDF unlocked successfully!")

                            else:

                                st.warning(
                                    "No readable text found. "
                                    "This PDF may be scanned."
                                )

                        else:
                            st.error("Incorrect PDF password.")

                    except Exception as e:
                        st.error(f"PDF error: {e}")

    # -----------------------------
    # ASK EIRA ABOUT PDF
    # -----------------------------
    if st.session_state.get("eira_pdf_text"):

        st.success(
            "✨ PDF Ready! Pages: "
            + str(st.session_state.get("eira_pdf_pages", 0))
        )

        pdf_question = st.text_input(
            "Ask anything about your PDF",
            key="eira_pdf_question"
        )

        if st.button(
            "✨ Ask EIRA",
            key="eira_ask_pdf",
            use_container_width=True
        ):

            if pdf_question.strip():

                try:
                    with st.spinner(
                        "EIRA is analysing your PDF..."
                    ):

                        response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=[
                                "You are EIRA AI, an intelligent PDF assistant. "
                                "Answer using the supplied PDF content. "
                                "Give clear and accurate answers. "
                                "If the information is missing, say so clearly. "
                                "Explain in simple language.\n\n"
                                "PDF CONTENT:\n"
                                + st.session_state["eira_pdf_text"][:100000],

                                "USER QUESTION: " + pdf_question
                            ]
                        )

                        st.session_state["eira_pdf_answer"] = (
                            response.text or "No response received."
                        )

                except Exception as e:
                    st.error(f"AI error: {e}")

            else:
                st.warning("Please enter your question.")

    # DISPLAY PDF ANSWER
    if st.session_state.get("eira_pdf_answer"):

        st.markdown("### ✨ EIRA's Answer")

        st.write(st.session_state["eira_pdf_answer"])

    # -----------------------------
    # LOGOUT
    # -----------------------------
    st.divider()

    if st.button(
        "Log out",
        use_container_width=True
    ):

        try:
            supabase.auth.sign_out()
        except Exception:
            pass

        for key in [
            "user",
            "access_token",
            "refresh_token",
            "chats",
            "active_chat",
            "eira_pdf_answer",
            "eira_pdf_text",
            "eira_pdf_hash",
            "eira_pdf_pages",
            "eira_pdf_question",
            "eira_pdf_password",
            "eira_pdf_needs_password"
        ]:
            st.session_state.pop(key, None)

        st.rerun()

# -----------------------------
# MAIN CHAT
# -----------------------------
chat = get_active_chat()

st.title("✨ EIRA AI")
st.caption("Your Intelligent Companion")

if not chat["messages"]:

    st.markdown("### Welcome to EIRA! 👋")

    st.write("How can I help you today?")

# DISPLAY MESSAGES
for msg in chat["messages"]:

    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# CHAT INPUT
prompt = st.chat_input("Message EIRA...")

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

        # SAVE USER MESSAGE
        supabase.table("chats").insert({
            "chat_id": chat["id"],
            "user_id": user_id,
            "title": chat["title"],
            "role": "user",
            "content": prompt
        }).execute()

        with st.chat_message("assistant"):

            with st.spinner("EIRA is thinking..."):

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
            "chat_id": chat["id"],
            "user_id": user_id,
            "title": chat["title"],
            "role": "assistant",
            "content": answer
        }).execute()

    except Exception as e:
        st.error(f"Error: {e}")
