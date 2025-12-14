# database.py
import sqlite3
import json

DB_PATH = "raids.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS raids (
            message_id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            datetime_str TEXT NOT NULL,
            roles TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def save_raid(message_id: int, title: str, datetime_str: str, roles: dict):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    roles_json = json.dumps({role: list(user_ids) for role, user_ids in roles.items()})
    cursor.execute('''
        INSERT OR REPLACE INTO raids (message_id, title, datetime_str, roles)
        VALUES (?, ?, ?, ?)
    ''', (message_id, title, datetime_str, roles_json))
    conn.commit()
    conn.close()

def load_raids() -> dict:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT message_id, title, datetime_str, roles FROM raids")
    rows = cursor.fetchall()
    raids = {}
    for row in rows:
        message_id, title, datetime_str, roles_json = row
        roles = json.loads(roles_json)
        roles = {role: set(user_ids) for role, user_ids in roles.items()}
        raids[message_id] = {
            'title': title,
            'datetime_str': datetime_str,
            'roles': roles
        }
    conn.close()
    return raids