import bcrypt
import streamlit as st
import database

def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')

def check_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))

def register_user(name, email, password, role):
    if database.get_user_by_email(email):
        return False, "Email already exists."
    
    hashed_pwd = hash_password(password)
    success = database.create_user(name, email, hashed_pwd, role)
    if success:
        return True, "Registration successful."
    return False, "Error during registration."

def login_user(email, password):
    user = database.get_user_by_email(email)
    if user and check_password(password, user["password_hash"]):
        st.session_state["logged_in"] = True
        st.session_state["user_id"] = user["id"]
        st.session_state["user_name"] = user["name"]
        st.session_state["user_role"] = user["role"]
        return True, "Login successful."
    return False, "Invalid email or password."

def logout_user():
    for key in ["logged_in", "user_id", "user_name", "user_role"]:
        if key in st.session_state:
            del st.session_state[key]
