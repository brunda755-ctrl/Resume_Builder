from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
import sqlite3
import os
import uuid

app = Flask(__name__)

app.config["UPLOAD_FOLDER"] = "static/uploads"

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


# Database connection
def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


# Create database table
def create_table():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            college TEXT,
            qualification TEXT,
            year TEXT,
            skills TEXT,
            projects TEXT
        )
    """)

    columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(resumes)"
        ).fetchall()
    ]

    if "photo" not in columns:
        conn.execute(
            "ALTER TABLE resumes ADD COLUMN photo TEXT"
        )

    conn.commit()
    conn.close()


# Save uploaded photo
def save_photo(photo):
    if not photo or not photo.filename:
        return None

    allowed = {"jpg", "jpeg", "png", "webp"}
    extension = photo.filename.rsplit(".", 1)[-1].lower()

    if extension not in allowed:
        raise ValueError("Invalid photo format")

    filename = secure_filename(photo.filename)

    unique_name = f"{uuid.uuid4().hex}_{filename}"

    photo.save(
        os.path.join(
            app.config["UPLOAD_FOLDER"],
            unique_name
        )
    )

    return unique_name


# Homepage
@app.route("/")
def home():
    return render_template("index.html")


# Create resume
@app.route("/create")
def create_resume():
    return render_template("form.html", resume=None)


# Generate resume
@app.route("/generate", methods=["POST"])
def generate_resume():

    data = request.form

    try:
        photo_filename = save_photo(
            request.files.get("photo")
        )
    except ValueError as error:
        return str(error), 400

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO resumes
        (name, email, phone, address, college,
         qualification, year, skills, projects, photo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("name"),
        data.get("email"),
        data.get("phone"),
        data.get("address"),
        data.get("college"),
        data.get("qualification"),
        data.get("year"),
        data.get("skills"),
        data.get("projects"),
        photo_filename
    ))

    resume_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return redirect(
        url_for("view_resume", resume_id=resume_id)
    )


# Display resume
@app.route("/resume/<int:resume_id>")
def view_resume(resume_id):

    conn = get_db()

    resume = conn.execute(
        "SELECT * FROM resumes WHERE id = ?",
        (resume_id,)
    ).fetchone()

    conn.close()

    if resume is None:
        return "Resume not found", 404

    return render_template("resume.html", resume=resume)


# Edit resume
@app.route("/edit/<int:resume_id>")
def edit_resume(resume_id):

    conn = get_db()

    resume = conn.execute(
        "SELECT * FROM resumes WHERE id = ?",
        (resume_id,)
    ).fetchone()

    conn.close()

    if resume is None:
        return "Resume not found", 404

    return render_template("form.html", resume=resume)


# Update resume
@app.route("/update/<int:resume_id>", methods=["POST"])
def update_resume(resume_id):

    data = request.form

    conn = get_db()

    existing = conn.execute(
        "SELECT photo FROM resumes WHERE id = ?",
        (resume_id,)
    ).fetchone()

    if existing is None:
        conn.close()
        return "Resume not found", 404

    try:
        new_photo = save_photo(
            request.files.get("photo")
        )
    except ValueError as error:
        conn.close()
        return str(error), 400

    photo_filename = new_photo or existing["photo"]

    conn.execute("""
        UPDATE resumes SET
        name = ?, email = ?, phone = ?, address = ?,
        college = ?, qualification = ?, year = ?,
        skills = ?, projects = ?, photo = ?
        WHERE id = ?
    """, (
        data.get("name"),
        data.get("email"),
        data.get("phone"),
        data.get("address"),
        data.get("college"),
        data.get("qualification"),
        data.get("year"),
        data.get("skills"),
        data.get("projects"),
        photo_filename,
        resume_id
    ))

    conn.commit()
    conn.close()

    return redirect(
        url_for("view_resume", resume_id=resume_id)
    )


if __name__ == "__main__":
    create_table()
    app.run(debug=True)