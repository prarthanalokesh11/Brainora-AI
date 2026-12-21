from pathlib import Path
import os
import sqlite3
from functools import wraps

from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
DB_PATH = Path(__file__).resolve().parent / "brainora.db"

load_dotenv(Path(__file__).resolve().parent / ".env")

app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-development-secret")
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
CORS(app, supports_credentials=True)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            regno TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            department TEXT DEFAULT '',
            year INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            activity_name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS quiz_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_questions INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
        );
        """)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return jsonify({"error": "Please login first"}), 401
        return fn(*args, **kwargs)
    return wrapper

def ai_text(prompt):
    """Gemini AI helper."""

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip()

    if not api_key or not model:
        raise RuntimeError(
            "Gemini AI is not configured. Check GEMINI_API_KEY "
            "and GEMINI_MODEL in backend/.env"
        )

    from google import genai

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=model,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text

@app.route("/")
def home():
    return send_from_directory(FRONTEND, "index.html")

@app.route("/<path:filename>")
def frontend_files(filename):
    # Serve frontend pages, CSS and JavaScript from the same Flask origin.
    target = FRONTEND / filename
    if target.is_file():
        return send_from_directory(FRONTEND, filename)
    return jsonify({"error": "Page not found"}), 404

@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "database": DB_PATH.name})

@app.post("/api/signup")
def signup():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    regno = str(data.get("regno", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    department = str(data.get("department", "")).strip()
    year = data.get("year")

    if not all([name, regno, email, password]):
        return jsonify({"error": "Name, register number, email and password are required"}), 400
    if len(password) < 8:
        return jsonify({"error": "Password must contain at least 8 characters"}), 400
    try:
        year_value = int(year) if year not in (None, "") else None
        if year_value is not None and year_value not in (1, 2, 3, 4):
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Year must be 1, 2, 3 or 4"}), 400

    try:
        with get_db() as db:
            db.execute(
                """INSERT INTO users(name, regno, email, password_hash, department, year)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, regno, email, generate_password_hash(password), department, year_value)
            )
        return jsonify({"message": "Registration successful. Please login."}), 201
    except sqlite3.IntegrityError:
        return jsonify({"error": "Register number or email already exists"}), 409

@app.post("/api/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    with get_db() as db:
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password"}), 401
    session.clear()
    session["user_id"] = user["id"]
    return jsonify({"message": "Login successful", "name": user["name"]})

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully"})

@app.get("/api/me")
@login_required
def me():
    with get_db() as db:
        user = db.execute(
            "SELECT id, name, regno, email, department, year, created_at FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()
    if not user:
        session.clear()
        return jsonify({"error": "Student account not found"}), 404
    return jsonify(dict(user))

@app.post("/api/activity")
@login_required
def save_activity():
    data = request.get_json(silent=True) or {}
    activity_name = str(data.get("activity_name", "")).strip()
    if not activity_name:
        return jsonify({"error": "Activity name is required"}), 400
    with get_db() as db:
        db.execute("INSERT INTO activities(user_id, activity_name) VALUES (?, ?)",
                   (session["user_id"], activity_name))
    return jsonify({"message": "Activity saved"})

@app.post("/api/quiz-result")
@login_required
def save_quiz_result():
    data = request.get_json(silent=True) or {}
    subject = str(data.get("subject", "")).strip()
    try:
        score = int(data.get("score"))
        total = int(data.get("total_questions"))
        if not subject or total < 1 or score < 0 or score > total:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Enter a valid subject, score and total"}), 400
    with get_db() as db:
        db.execute(
            "INSERT INTO quiz_results(user_id, subject, score, total_questions) VALUES (?, ?, ?, ?)",
            (session["user_id"], subject, score, total)
        )
    return jsonify({"message": "Quiz result saved"})

@app.get("/api/quiz-history")
@login_required
def quiz_history():
    with get_db() as db:
        rows = db.execute(
            """SELECT subject, score, total_questions, created_at
               FROM quiz_results WHERE user_id = ? ORDER BY id DESC""",
            (session["user_id"],)
        ).fetchall()
    return jsonify([dict(row) for row in rows])

@app.get("/api/activities")
@login_required
def activities():
    with get_db() as db:
        rows = db.execute(
            """SELECT activity_name, created_at FROM activities
               WHERE user_id = ? ORDER BY id DESC LIMIT 30""",
            (session["user_id"],)
        ).fetchall()
    return jsonify([dict(row) for row in rows])

@app.post("/api/ai/tutor")
@login_required
def ai_tutor():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    question = str(data.get("question", "")).strip()
    if not topic or not question:
        return jsonify({"error": "Enter a topic and a question"}), 400
    try:
        answer = ai_text(
            f"You are Brainora AI, a supportive educational tutor. Explain in simple English.\n"
            f"Topic: {topic}\nStudent question: {question}\n"
            "Give a clear explanation, numbered steps and one simple example."
        )
        save_activity_internal("AI Personal Tutor")
        return jsonify({"answer": answer})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

@app.post("/api/ai/notes")
@login_required
def ai_notes():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    if not topic:
        return jsonify({"error": "Enter a topic"}), 400
    try:
        answer = ai_text(
            f"Create student-friendly revision notes about {topic}. Use headings, short bullet points, "
            "important definitions and a short summary. Use simple English."
        )
        save_activity_internal("AI Notes Generator")
        return jsonify({"notes": answer})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

@app.post("/api/ai/quiz")
@login_required
def ai_quiz():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    count = data.get("count", 5)
    try:
        count = max(1, min(10, int(count)))
    except (ValueError, TypeError):
        count = 5
    if not topic:
        return jsonify({"error": "Enter a topic"}), 400
    try:
        answer = ai_text(
            f"Create {count} multiple-choice practice questions about {topic}. "
            "For each question give options A-D and clearly show the correct answer with a short explanation. "
            "Use simple English."
        )
        save_activity_internal("AI Quiz Generator")
        return jsonify({"quiz": answer})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

@app.post("/api/ai/study-plan")
@login_required
def ai_study_plan():
    data = request.get_json(silent=True) or {}
    subject = str(data.get("subject", "")).strip()
    exam_date = str(data.get("exam_date", "")).strip()
    hours = data.get("hours", "")
    if not subject or not exam_date or not hours:
        return jsonify({"error": "Fill subject, exam date and study hours"}), 400
    try:
        hours = float(hours)
        if hours <= 0 or hours > 8:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "Study hours must be between 0 and 8"}), 400
    try:
        answer = ai_text(
            f"Create a realistic student study plan. Subject: {subject}. Exam date: {exam_date}. "
            f"Available study time per day: {hours} hours. Include daily topics, breaks, revision and practice."
        )
        save_activity_internal("Smart Study Planner")
        return jsonify({"plan": answer})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503

def save_activity_internal(name):
    with get_db() as db:
        db.execute("INSERT INTO activities(user_id, activity_name) VALUES (?, ?)",
                   (session["user_id"], name))


@app.post("/api/pdf/extract")
@login_required
def extract_pdf():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Please upload a PDF file"}), 400
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(uploaded.read()))
        extracted = "\n".join((page.extract_text() or "") for page in reader.pages)
        if not extracted.strip():
            return jsonify({"error": "No readable text found. This may be a scanned PDF."}), 400
        save_activity_internal("Smart PDF Analyzer")
        return jsonify({"text": extracted[:30000]})
    except Exception as exc:
        return jsonify({"error": f"Could not read this PDF: {exc}"}), 400

# Initialize database when the application starts
init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)