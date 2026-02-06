import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "leads.db"

def get_connection():
    return sqlite3.connect(DB_PATH)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS Leads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        text TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
        """)
    conn.commit()
    conn.close()

def save_lead(chat_id: int, text: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO leads (chat_id, text) VALUES (?, ?)",
                   (chat_id, text))
    conn.commit()
    conn.close()

def get_last_leads(limit: int = 5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, text, created_at FROM leads ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_all_leads(limit: int = 200):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id, text, created_at FROM leads ORDER BY id DESC LIMIT ?",
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()
    return rows