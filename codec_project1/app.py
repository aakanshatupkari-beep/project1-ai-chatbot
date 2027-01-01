import re
import sqlite3
from datetime import datetime
from pathlib import Path
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = str(BASE_DIR / "chatbot.db")

FAQ_RESPONSES = [
    (r"\b(hi|hello|hey|namaskar)\b", "Namaskar! Mi tumchi kashi madat karu shakto?"),
    (r"\b(price|pricing|cost|fees)\b", "Amche plans starter pasun enterprise paryant ahet. Tumhala konta plan hava ahe?"),
    (r"\b(refund|cancel|return)\b", "7 divsanmadhye tumhi full refund sathi request karu shakta."),
    (r"\b(support|contact|email|help)\b", "Tumhi support@example.com var contact karu shakta (Mon-Sat, 9 AM - 6 PM)."),
    (r"\b(bye|goodbye|exit)\b", "Dhanyawad! Ajun kahi vicharaycha asel tar nakki sanga."),
]


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                user_message TEXT NOT NULL,
                bot_reply TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


init_db()


def generate_reply(session_id: str, message: str) -> str:
    cleaned = message.lower().strip()
    for pattern, reply in FAQ_RESPONSES:
        if re.search(pattern, cleaned):
            return reply

    # Contextual fallback using last user message in the same session
    with sqlite3.connect(DB_PATH) as conn:
        row = conn.execute(
            """
            SELECT user_message FROM chat_logs
            WHERE session_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (session_id,),
        ).fetchone()

    if row:
        return f"Tumhi adhi '{row[0]}' baddal bolla hota. '{message}' sathi mi exact FAQ match karu shaklo nahi—krupa karun thoda detail sanga."
    return "Ha prashna mazya FAQ madhe nahiye. Krupa karun support team shi sampark sadha."


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    session_id = (data.get("session_id") or "default").strip()
    message = (data.get("message") or "").strip()

    if not message:
        return jsonify({"error": "Message required"}), 400

    reply = generate_reply(session_id, message)
    timestamp = datetime.utcnow().isoformat()

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO chat_logs (session_id, user_message, bot_reply, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (session_id, message, reply, timestamp),
        )
        conn.commit()

    return jsonify({"reply": reply, "timestamp": timestamp})


@app.route("/logs", methods=["GET"])
def logs():
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(
            """
            SELECT id, session_id, user_message, bot_reply, created_at
            FROM chat_logs ORDER BY id DESC LIMIT 50
            """
        ).fetchall()

    return jsonify(
        [
            {
                "id": r[0],
                "session_id": r[1],
                "user_message": r[2],
                "bot_reply": r[3],
                "created_at": r[4],
            }
            for r in rows
        ]
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5001)