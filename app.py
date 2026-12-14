from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import date, datetime
from functools import wraps
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-demo-secret-key"
DB_NAME = Path(__file__).with_name("medication.db")


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS residents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            room_no TEXT,
            contact_person TEXT
        );

        CREATE TABLE IF NOT EXISTS medications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            resident_id INTEGER NOT NULL,
            medicine_name TEXT NOT NULL,
            prescribed_dose TEXT NOT NULL,
            schedule_time TEXT NOT NULL,
            instructions TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            FOREIGN KEY (resident_id) REFERENCES residents(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS administration_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            medication_id INTEGER NOT NULL,
            log_date TEXT NOT NULL,
            scheduled_time TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Given', 'Missed')),
            staff_name TEXT NOT NULL,
            note TEXT,
            recorded_at TEXT NOT NULL,
            FOREIGN KEY (medication_id) REFERENCES medications(id) ON DELETE CASCADE
        );
        """)
        user = db.execute("SELECT id FROM users WHERE username = 'admin'").fetchone()
        if user is None:
            db.execute(
                "INSERT INTO users(username, password_hash) VALUES (?, ?)",
                ("admin", generate_password_hash("admin123"))
            )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def home():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        with get_db() as db:
            user = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    today = date.today().isoformat()
    with get_db() as db:
        residents_count = db.execute("SELECT COUNT(*) FROM residents").fetchone()[0]
        medicines_count = db.execute(
            "SELECT COUNT(*) FROM medications WHERE active = 1"
        ).fetchone()[0]
        due = db.execute("""
            SELECT m.id AS medication_id, m.medicine_name, m.prescribed_dose,
                   m.schedule_time, r.name AS resident_name, r.room_no,
                   l.status AS today_status
            FROM medications m
            JOIN residents r ON r.id = m.resident_id
            LEFT JOIN administration_logs l
              ON l.medication_id = m.id
             AND l.log_date = ?
             AND l.scheduled_time = m.schedule_time
            WHERE m.active = 1
            ORDER BY m.schedule_time, r.name
        """, (today,)).fetchall()
        given_count = db.execute(
            "SELECT COUNT(*) FROM administration_logs WHERE log_date=? AND status='Given'",
            (today,)
        ).fetchone()[0]
        missed_count = db.execute(
            "SELECT COUNT(*) FROM administration_logs WHERE log_date=? AND status='Missed'",
            (today,)
        ).fetchone()[0]
    return render_template(
        "dashboard.html", residents_count=residents_count,
        medicines_count=medicines_count, due=due,
        given_count=given_count, missed_count=missed_count, today=today
    )


@app.route("/residents")
@login_required
def residents():
    with get_db() as db:
        rows = db.execute("SELECT * FROM residents ORDER BY name").fetchall()
    return render_template("residents.html", residents=rows)


@app.route("/residents/add", methods=["GET", "POST"])
@login_required
def add_resident():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        age = request.form.get("age") or None
        room_no = request.form.get("room_no", "").strip()
        contact_person = request.form.get("contact_person", "").strip()
        if not name:
            flash("Resident name is required.", "error")
        else:
            with get_db() as db:
                db.execute(
                    "INSERT INTO residents(name, age, room_no, contact_person) VALUES (?, ?, ?, ?)",
                    (name, age, room_no, contact_person)
                )
            flash("Resident added successfully.", "success")
            return redirect(url_for("residents"))
    return render_template("resident_form.html")


@app.route("/residents/delete/<int:resident_id>", methods=["POST"])
@login_required
def delete_resident(resident_id):
    with get_db() as db:
        db.execute("DELETE FROM residents WHERE id=?", (resident_id,))
    flash("Resident and their related records were deleted.", "success")
    return redirect(url_for("residents"))


@app.route("/medications")
@login_required
def medications():
    with get_db() as db:
        rows = db.execute("""
            SELECT m.*, r.name AS resident_name, r.room_no
            FROM medications m JOIN residents r ON r.id = m.resident_id
            ORDER BY r.name, m.schedule_time
        """).fetchall()
        resident_rows = db.execute("SELECT id, name FROM residents ORDER BY name").fetchall()
    return render_template("medications.html", medications=rows, residents=resident_rows)


@app.route("/medications/add", methods=["POST"])
@login_required
def add_medication():
    resident_id = request.form.get("resident_id")
    medicine_name = request.form.get("medicine_name", "").strip()
    dose = request.form.get("prescribed_dose", "").strip()
    schedule_time = request.form.get("schedule_time", "").strip()
    instructions = request.form.get("instructions", "").strip()

    if not all([resident_id, medicine_name, dose, schedule_time]):
        flash("Please fill in all required medicine details.", "error")
    else:
        with get_db() as db:
            db.execute("""
                INSERT INTO medications
                (resident_id, medicine_name, prescribed_dose, schedule_time, instructions)
                VALUES (?, ?, ?, ?, ?)
            """, (resident_id, medicine_name, dose, schedule_time, instructions))
        flash("Medicine schedule added.", "success")
    return redirect(url_for("medications"))


@app.route("/medications/toggle/<int:medication_id>", methods=["POST"])
@login_required
def toggle_medication(medication_id):
    with get_db() as db:
        db.execute("""
            UPDATE medications SET active = CASE WHEN active=1 THEN 0 ELSE 1 END
            WHERE id=?
        """, (medication_id,))
    flash("Medicine schedule status updated.", "success")
    return redirect(url_for("medications"))


@app.route("/record/<int:medication_id>", methods=["POST"])
@login_required
def record_administration(medication_id):
    status = request.form.get("status")
    note = request.form.get("note", "").strip()
    if status not in ("Given", "Missed"):
        flash("Choose a valid administration status.", "error")
        return redirect(url_for("dashboard"))

    today = date.today().isoformat()
    with get_db() as db:
        med = db.execute("""
            SELECT id, schedule_time FROM medications WHERE id=? AND active=1
        """, (medication_id,)).fetchone()
        if med is None:
            flash("Active medicine schedule not found.", "error")
            return redirect(url_for("dashboard"))

        existing = db.execute("""
            SELECT id FROM administration_logs
            WHERE medication_id=? AND log_date=? AND scheduled_time=?
        """, (medication_id, today, med["schedule_time"])).fetchone()

        if existing:
            flash("This dose already has a record for today.", "error")
        else:
            db.execute("""
                INSERT INTO administration_logs
                (medication_id, log_date, scheduled_time, status, staff_name, note, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                medication_id, today, med["schedule_time"], status,
                session.get("username", "staff"), note,
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ))
            flash("Administration record saved.", "success")
    return redirect(url_for("dashboard"))


@app.route("/history")
@login_required
def history():
    with get_db() as db:
        rows = db.execute("""
            SELECT l.*, m.medicine_name, m.prescribed_dose, r.name AS resident_name
            FROM administration_logs l
            JOIN medications m ON m.id = l.medication_id
            JOIN residents r ON r.id = m.resident_id
            ORDER BY l.log_date DESC, l.recorded_at DESC
        """).fetchall()
    return render_template("history.html", logs=rows)


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
