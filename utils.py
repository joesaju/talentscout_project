# utils.py
import re
import sqlite3
from typing import Dict

def sanitize_email(email: str) -> str:
    email = email.strip()
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return email if re.match(pattern, email) else ""

def sanitize_phone(phone: str) -> str:
    p = re.sub(r"[^\d\+]", "", phone)
    digits = re.sub(r"\D", "", p)
    return p if len(digits) >= 7 else ""

def init_db(path: str):
    conn = sqlite3.connect(path)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS candidates (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT,
        email TEXT UNIQUE,
        phone TEXT,
        years INTEGER,
        desired TEXT,
        location TEXT,
        tech_stack TEXT,
        preferred_lang TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    c.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT,
        status TEXT,
        notes TEXT,
        reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    conn.commit()
    conn.close()

def save_candidate(db_path: str, candidate: Dict):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    try:
        c.execute("""
        INSERT OR REPLACE INTO candidates (full_name, email, phone, years, desired, location, tech_stack, preferred_lang)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            candidate.get("full_name"),
            candidate.get("email"),
            candidate.get("phone"),
            candidate.get("years"),
            candidate.get("desired"),
            candidate.get("location"),
            candidate.get("tech_stack"),
            candidate.get("preferred_lang", "English")
        ))
        conn.commit()
    except Exception as e:
        print("DB save failed:", e)
    finally:
        conn.close()

def fetch_all_candidates(db_path: str):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT full_name, email, phone, years, desired, location, tech_stack, preferred_lang, created_at FROM candidates ORDER BY created_at DESC")
    rows = c.fetchall()
    conn.close()
    keys = ["full_name", "email", "phone", "years", "desired", "location", "tech_stack", "preferred_lang", "created_at"]
    return [dict(zip(keys, r)) for r in rows]

def save_review(db_path: str, email: str, status: str, notes: str):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("INSERT INTO reviews (email, status, notes) VALUES (?, ?, ?)", (email, status, notes))
    conn.commit()
    conn.close()

def fetch_all_reviews(db_path: str, email: str):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    c.execute("SELECT status, notes, reviewed_at FROM reviews WHERE email=? ORDER BY reviewed_at DESC", (email,))
    rows = c.fetchall()
    conn.close()
    keys = ["status", "notes", "reviewed_at"]
    return [dict(zip(keys, r)) for r in rows]
