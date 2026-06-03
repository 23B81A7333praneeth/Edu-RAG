import streamlit as st
import os
import tempfile
from dotenv import load_dotenv

import database
import auth
import rag

load_dotenv()

st.set_page_config(page_title="EduRAG", page_icon="🎓", layout="wide")

# Initialize database
database.init_db()

# Session State for Authentication
if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

# Session State for memory
if "messages" not in st.session_state:
    st.session_state["messages"] = []

def login_page():
    st.title("🎓 EduRAG ")
    menu = ["Login", "Register"]
    choice = st.sidebar.selectbox("Menu", menu)

    if choice == "Register":
        st.subheader("Create a New Account")
        with st.form("register_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            role = st.selectbox("Role", ["student", "teacher", "admin"])
            submit = st.form_submit_button("Register")

            if submit:
                if name and email and password:
                    success, msg = auth.register_user(name, email, password, role)
                    if success:
                        st.success(msg)
                    else:
                        st.error(msg)
                else:
                    st.warning("Please fill all fields")

    elif choice == "Login":
        st.subheader("Login to your Account")
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Login")

            if submit:
                if email and password:
                    success, msg = auth.login_user(email, password)
                    if success:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Please enter email and password")

def dashboard():
    st.sidebar.title(f"Welcome, {st.session_state['user_name']}")
    st.sidebar.write(f"**Role:** {st.session_state['user_role'].capitalize()}")
    if st.sidebar.button("Logout"):
        auth.logout_user()
        st.rerun()

    # RBAC logic
    role = st.session_state["user_role"]
    
    st.title("🎓 EduRAG Assistant")
    
    if role == "admin":
        st.subheader("Admin Controls")
        with st.expander("Upload & Manage Documents"):
            uploaded_file = st.file_uploader("Upload PDF Document", type=["pdf"])
            if st.button("Process Document"):
                if uploaded_file is not None:
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_path = tmp_file.name
                    
                    with st.spinner("Processing Document..."):
                        if rag.process_pdf(tmp_path):
                            st.success(f"Successfully processed {uploaded_file.name}")
                        else:
                            st.error("Failed to process document")
                    os.unlink(tmp_path)
                else:
                    st.warning("Please upload a file.")
                    
            if st.button("Clear Database"):
                if rag.clear_database():
                    st.success("Database cleared successfully!")
                else:
                    st.info("No database to clear.")
                    
    st.divider()

    # Chat Interface
    st.subheader("Chat Interface")
    
    # Render last 6 messages to simulate 'last 2-3 memory turns'
    for msg in st.session_state.messages[-6:]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if "sources" in msg and msg["sources"]:
                with st.expander("Sources & Confidence"):
                    for s in msg["sources"]:
                        st.write(f"- {s['name']} (Score: {s['score']:.4f})")

    if prompt := st.chat_input("Ask a question..."):
        # Display user message in chat
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        # Generate response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    if not os.getenv("XAI_API_KEY") and not os.getenv("GROK_API_KEY"):
                        st.error("XAI_API_KEY (or GROK_API_KEY) is missing from environment variables.")
                        return
                        
                    answer, sources, smart_query = rag.query_rag(prompt)
                    st.markdown(answer)
                    
                    if smart_query.lower() != prompt.lower():
                        st.caption(f"*Rewritten Query:* {smart_query}")
                        
                    with st.expander("Sources & Confidence"):
                        if not sources:
                            st.write("No relevant sources found.")
                        for s in sources:
                            st.write(f"- **{s['name']}** (Score: {s['score']:.4f})")
                            
                    # Add to memory
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": answer,
                        "sources": sources
                    })
                except Exception as e:
                    st.error(f"Error querying AI: {str(e)}")

if __name__ == "__main__":
    if not st.session_state["logged_in"]:
        login_page()
    else:
        dashboard()
