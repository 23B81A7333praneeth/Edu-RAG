import sqlite3
import os

DB_PATH = "edurag.db"

def get_connection():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_connection()
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('student', 'teacher', 'admin'))
        )
    ''')
    conn.commit()
    conn.close()

def get_user_by_email(email):
    conn = get_connection()
    c = conn.cursor()
    c.execute("SELECT id, name, email, password_hash, role FROM users WHERE email = ?", (email,))
    user = c.fetchone()
    conn.close()
    if user:
        return {"id": user[0], "name": user[1], "email": user[2], "password_hash": user[3], "role": user[4]}
    return None

def create_user(name, email, password_hash, role):
    try:
        conn = get_connection()
        c = conn.cursor()
        c.execute("INSERT INTO users (name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                  (name, email, password_hash, role))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False
