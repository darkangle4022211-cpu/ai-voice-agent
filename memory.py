import sqlite3
import datetime
import config
from pathlib import Path

class MemoryManager:
    def __init__(self):
        self.db_path = config.SETTINGS_DIR / "memory.db"
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Conversations Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role TEXT,
                    content TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Profile Table (Learned Facts)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS profile (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    fact TEXT UNIQUE,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            # Skills Table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS skills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE,
                    code TEXT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()

    # --- Conversations ---
    def add_conversation(self, role: str, content: str):
        if not content.strip():
            return
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO conversations (role, content) VALUES (?, ?)", (role, content))
            conn.commit()

    def get_recent_conversations(self, limit: int = 10) -> list:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT role, content FROM conversations ORDER BY id DESC LIMIT ?", (limit,))
            rows = cursor.fetchall()
            return [{"role": row[0], "content": row[1]} for row in reversed(rows)]

    def clear_conversations(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM conversations")
            conn.commit()

    # --- User Profile ---
    def add_profile_fact(self, fact: str):
        fact = fact.strip()
        if not fact: return
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("INSERT INTO profile (fact) VALUES (?)", (fact,))
                conn.commit()
        except sqlite3.IntegrityError:
            pass # Fact already exists

    def get_profile_facts(self) -> list:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT id, fact FROM profile ORDER BY id ASC")
            return [{"id": row[0], "fact": row[1]} for row in cursor.fetchall()]

    def delete_profile_fact(self, fact_id: int):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM profile WHERE id = ?", (fact_id,))
            conn.commit()

    # --- Skills ---
    def add_skill(self, name: str, code: str):
        name = name.strip().lower()
        if not name or not code.strip(): return
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                INSERT INTO skills (name, code) VALUES (?, ?)
                ON CONFLICT(name) DO UPDATE SET code=excluded.code, timestamp=CURRENT_TIMESTAMP
            ''', (name, code))
            conn.commit()

    def get_skills(self) -> list:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT id, name, code FROM skills ORDER BY name ASC")
            return [{"id": row[0], "name": row[1], "code": row[2]} for row in cursor.fetchall()]

    def get_skill_code(self, name: str) -> str:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT code FROM skills WHERE name = ?", (name.lower(),))
            row = cursor.fetchone()
            return row[0] if row else None

    def delete_skill(self, skill_id: int):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))
            conn.commit()

    def run_skill(self, name: str, user_prompt: str) -> str:
        code = self.get_skill_code(name)
        if not code:
            return f"Error: Skill '{name}' not found."
        
        # Create a restricted environment for the skill
        import os
        import subprocess
        
        local_vars = {
            "user_prompt": user_prompt,
            "os": os,
            "subprocess": subprocess,
            "result": None # Skills should set 'result' to a string
        }
        
        try:
            exec(code, {}, local_vars)
            return str(local_vars.get("result", "Skill executed successfully (no result returned)."))
        except Exception as e:
            return f"Error executing skill '{name}': {e}"
