import os
from werkzeug.utils import secure_filename
from flask import send_from_directory

from flask import Flask, render_template, request, redirect, url_for, session

from flask import Flask, render_template, request, redirect, url_for
import sqlite3
from datetime import datetime
app = Flask(__name__)
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

app.secret_key = "super_secret_key"


# ---------- DATABASE ----------
def get_db():
    return sqlite3.connect("database.db")

def create_tables():
    con = get_db()
    cur = con.cursor()

    # Users table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        password TEXT,
        role TEXT
    )
    """)

    # Doubts table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS doubts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_username TEXT,
        question TEXT,
        reply TEXT
    )
    """)
    # Vocabulary table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS vocabulary (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kannada TEXT,
        english TEXT
    )
    """)
    # Quiz table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quiz (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT,
        correct_option TEXT
    )
    """)
    # Quiz scores table
    cur.execute("""
    CREATE TABLE IF NOT EXISTS quiz_scores (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_username TEXT,
        score INTEGER,
        total INTEGER,
        date TEXT
    )
    """)



    # Create default admin if not exists
    cur.execute("SELECT * FROM users WHERE role='admin'")
    if not cur.fetchone():
        cur.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            ("admin", "admin123", "admin")
        )

    con.commit()
    con.close()


create_tables()


# ---------- ROUTES ----------
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/admin_login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        con = get_db()
        cur = con.cursor()
        cur.execute(
            "SELECT * FROM users WHERE username=? AND password=? AND role='admin'",
            (username, password)
        )
        admin = cur.fetchone()
        con.close()

        if admin:
    	    session["role"] = "admin"
    	    return redirect(url_for("admin_dashboard"))

        else:
            return "Invalid Admin Credentials"

    return render_template("admin_login.html")

@app.route("/student_login", methods=["GET", "POST"])
def student_login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        con = get_db()
        cur = con.cursor()
        cur.execute(
            "SELECT * FROM users WHERE username=? AND password=? AND role='student'",
            (username, password)
        )
        student = cur.fetchone()
        con.close()

        if student:
    	    session["role"] = "student"
    	    session["username"] = username
    	    return redirect(url_for("student_dashboard"))

        else:
            return "Invalid Student Credentials"

    return render_template("student_login.html")

@app.route("/admin_dashboard")
def admin_dashboard():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM doubts")
    doubts = cur.fetchall()
    con.close()

    return render_template("admin_dashboard.html", doubts=doubts)


@app.route("/student_dashboard")
def student_dashboard():
    if session.get("role") != "student":
        return redirect(url_for("student_login"))

    username = session.get("username")

    con = get_db()
    cur = con.cursor()

    # Fetch doubts
    cur.execute(
        "SELECT question, reply FROM doubts WHERE student_username=?",
        (username,)
    )
    doubts = cur.fetchall()

    # Fetch vocabulary
    cur.execute("SELECT kannada, english FROM vocabulary")
    words = cur.fetchall()

    con.close()

    return render_template(
        "student_dashboard.html",
        doubts=doubts,
        words=words
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))
@app.route("/create_student", methods=["POST"])
def create_student():
    # Only admin can create students
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    student_name = request.form["student_name"]
    username = request.form["username"]
    password = request.form["password"]

    con = get_db()
    cur = con.cursor()

    # Check if username already exists
    cur.execute("SELECT * FROM users WHERE username=?", (username,))
    if cur.fetchone():
        con.close()
        return "Student username already exists"

    # Insert student
    cur.execute(
        "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
        (username, password, "student")
    )

    con.commit()
    con.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/ask_doubt", methods=["POST"])
def ask_doubt():
    if session.get("role") != "student":
        return redirect(url_for("student_login"))

    question = request.form["question"]
    student_username = session.get("username", "student")

    con = get_db()
    cur = con.cursor()

    cur.execute(
        "INSERT INTO doubts (student_username, question, reply) VALUES (?, ?, ?)",
        (student_username, question, "")
    )

    con.commit()
    con.close()

    return redirect(url_for("student_dashboard"))

@app.route("/reply_doubt/<int:doubt_id>", methods=["POST"])
def reply_doubt(doubt_id):
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    reply = request.form["reply"]

    con = get_db()
    cur = con.cursor()
    cur.execute(
        "UPDATE doubts SET reply=? WHERE id=?",
        (reply, doubt_id)
    )
    con.commit()
    con.close()

    return redirect(url_for("admin_dashboard"))

@app.route("/add_vocabulary", methods=["POST"])
def add_vocabulary():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    kannada = request.form["kannada"]
    english = request.form["english"]

    con = get_db()
    cur = con.cursor()
    cur.execute(
        "INSERT INTO vocabulary (kannada, english) VALUES (?, ?)",
        (kannada, english)
    )
    con.commit()
    con.close()

    return redirect(url_for("admin_dashboard"))
@app.route("/add_quiz", methods=["POST"])
def add_quiz():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    question = request.form["question"]
    option1 = request.form["option1"]
    option2 = request.form["option2"]
    option3 = request.form["option3"]
    option4 = request.form["option4"]
    correct = request.form["correct"]

    con = get_db()
    cur = con.cursor()
    cur.execute("""
        INSERT INTO quiz (question, option1, option2, option3, option4, correct_option)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (question, option1, option2, option3, option4, correct))

    con.commit()
    con.close()

    return redirect(url_for("admin_dashboard"))


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    if session.get("role") != "student":
        return redirect(url_for("student_login"))

    username = session.get("username")

    con = get_db()
    cur = con.cursor()
    cur.execute("SELECT * FROM quiz")
    questions = cur.fetchall()

    score = None

    if request.method == "POST":
        score = 0
        for q in questions:
            qid = str(q[0])
            correct = q[6]
            answer = request.form.get(qid)
            if answer == correct:
                score += 1

        # SAVE SCORE
        cur.execute(
            "INSERT INTO quiz_scores (student_username, score, total, date) VALUES (?, ?, ?, ?)",
            (username, score, len(questions), datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        con.commit()

    con.close()
    return render_template("quiz.html", questions=questions, score=score)
@app.route("/upload", methods=["POST"])
def upload_file():
    if session.get("role") != "admin":
        return redirect(url_for("admin_login"))

    file = request.files["file"]
    if file.filename == "":
        return redirect(url_for("admin_dashboard"))

    filename = secure_filename(file.filename)
    ext = filename.split(".")[-1].lower()

    if ext in ["pdf"]:
        path = os.path.join(app.config["UPLOAD_FOLDER"], "pdfs", filename)
    elif ext in ["jpg", "jpeg", "png"]:
        path = os.path.join(app.config["UPLOAD_FOLDER"], "images", filename)
    elif ext in ["mp4"]:
        path = os.path.join(app.config["UPLOAD_FOLDER"], "videos", filename)
    else:
        return "File type not allowed"

    file.save(path)
    return redirect(url_for("admin_dashboard"))
@app.route("/materials")
def materials():
    if session.get("role") != "student":
        return redirect(url_for("student_login"))

    pdfs = os.listdir("uploads/pdfs")
    images = os.listdir("uploads/images")
    videos = os.listdir("uploads/videos")

    return render_template(
        "materials.html",
        pdfs=pdfs,
        images=images,
        videos=videos
    )
@app.route("/uploads/<path:filename>")
def uploaded_files(filename):
    return send_from_directory("uploads", filename)
@app.route("/my_scores")
def my_scores():
    if session.get("role") != "student":
        return redirect(url_for("student_login"))

    username = session.get("username")

    con = get_db()
    cur = con.cursor()
    cur.execute(
        "SELECT score, total, date FROM quiz_scores WHERE student_username=?",
        (username,)
    )
    scores = cur.fetchall()
    con.close()

    return render_template("scores.html", scores=scores)


# ---------- RUN ----------
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
