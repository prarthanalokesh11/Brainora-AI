from pathlib import Path
import sqlite3
from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent / "brainora.db"

sample_students = [
    ("Arun Demo", "DEMO101", "arun.demo@example.com", "DemoPass123", "IT", 3),
    ("Priya Demo", "DEMO102", "priya.demo@example.com", "DemoPass123", "CSE", 2),
    ("Kavin Demo", "DEMO103", "kavin.demo@example.com", "DemoPass123", "ECE", 3),
    ("Meena Demo", "DEMO104", "meena.demo@example.com", "DemoPass123", "IT", 2),
    ("Rahul Demo", "DEMO105", "rahul.demo@example.com", "DemoPass123", "AIML", 3),
]

with sqlite3.connect(DB_PATH) as db:
    for name, regno, email, password, department, year in sample_students:
        db.execute(
            """INSERT OR IGNORE INTO users
               (name, regno, email, password_hash, department, year)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, regno, email, generate_password_hash(password), department, year)
        )

print("Sample demo students inserted.")
print("Demo password for each account: DemoPass123")
