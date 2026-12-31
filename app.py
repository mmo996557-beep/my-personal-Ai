
import streamlit as st
import os
import uuid
from google import genai
from supabase import create_client
from streamlit_cookies_manager import EncryptedCookieManager

st.set_page_config(
    page_title="EIRA AI",
    page_icon="✨",
    layout="wide"
)

# -----------------------------
# Browser Cookie Setup
# -----------------------------
cookies = EncryptedCookieManager(
    prefix="eira/",
    password=st.secrets["COOKIE_PASSWORD"]
)

if not cookies.ready():
    st.stop()

# -----------------------------
# Styling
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
# API Connections
# -----------------------------
supabase = create_client(
    st.secrets["SUPABASE_URL"],
    st.secrets["SUPABASE_KEY"]
)

client = genai.Client(
    api_key=st.secrets["GEMINI_API_KEY"]
)

# -----------------------------
# Cookie Helpers
# -----------------------------
def save_login(session):
    cookies["access_token"] = session.access_token
    cookies["refresh_token"] = session.refresh_token
    cookies.save()

def clear_login():
    for key in ["access_token", "refresh_token"]:
        if key in cookies:
            del cookies[key]

    cookies.save()

# -----------------------------
# Restore Login
# -----------------------------
if "user" not in st.session_state:

    saved_access = cookies.get("access_token")
    saved_refresh = cookies.get("refresh_token")

    if saved_access and saved_refresh:
        try:
            supabase.auth.set_session(
                saved_access,
                saved_refresh
            )

            current_session = supabase.auth.get_session()
            current_user = supabase.auth.get_user()

            if current_session and current_user.user:
                st.session_state["user"] = current_user.user.id
                st.session_state["access_token"] = (
                    current_session.access_token
                )
                st.session_state["refresh_token"] = (
                    current_session.refresh_token
                )

                # Save refreshed tokens if Supabase renewed them
                save_login(current_session)

        except Exception:
            clear_login()
            st.session_state.pop("user", None)

# -----------------------------
# Login / Signup
# -----------------------------
if "user" not in st.session_state:

    st.title("✨ EIRA AI")
    st.caption("Your Intelligent Companion")

    login_tab, signup_tab = st.tabs(["Login", "Sign Up"])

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

                save_login(result.session)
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

                        save_login(result.session)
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
# Current User
# -----------------------------
user_id = st.session_state["user"]

# -----------------------------
# Load User Chat History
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

# -----------------------------
# New Chat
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
# Active Chat
# -----------------------------
def get_active_chat():
    return next(
        chat for chat in st.session_state.chats
        if chat["id"] == st.session_state.active_chat
    )

# -----------------------------
# Sidebar
# -----------------------------
with st.sidebar:

    logo_file = "803EBB8F-F639-4B7A-AF3A-53399214AB34.png"

    if os.path.exists(logo_file):
        st.image(logo_file, width=180)
    else:
        st.warning("EIRA logo file not found.")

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

        clear_login()

        for key in [
            "user",
            "access_token",
            "refresh_token",
            "chats",
            "active_chat"
        ]:
            st.session_state.pop(key, None)

        st.rerun()

# -----------------------------
# Main Chat
# -----------------------------
chat = get_active_chat()

st.title("✨ EIRA AI")
st.caption("Your Intelligent Companion")

if not chat["messages"]:
    st.markdown("### Welcome to EIRA! 👋")
    st.write("How can I help you today?")

for msg in chat["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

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
        # Save User Message
        supabase.table("chats").insert({
            "chat_id": chat["id"],
            "user_id": user_id,
            "title": chat["title"],
            "role": "user",
            "content": prompt
        }).execute()

        # Generate AI Response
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

                answer = (
                    response.text or "No response received."
                )
                st.markdown(answer)

        # Add AI Response
        chat["messages"].append({
            "role": "assistant",
            "content": answer
        })

        # Save AI Response
        supabase.table("chats").insert({
            "chat_id": chat["id"],
            "user_id": user_id,
            "title": chat["title"],
            "role": "assistant",
            "content": answer
        }).execute()

    except Exception as e:
        st.error(f"Error: {e}")
