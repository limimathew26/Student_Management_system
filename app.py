from flask import Flask, render_template, request, redirect, url_for,session,flash
from werkzeug.security import generate_password_hash, check_password_hash

import mysql.connector
import os
from dotenv import load_dotenv
load_dotenv()

app = Flask(__name__)
app.secret_key = "change-this-to-a-long-random-secret"

db = mysql.connector.connect(
host="localhost",
user="root",
password=os.getenv("DB_PASSWORD"),
database="student_management"
)

@app.route("/login", methods=["GET", "POST"])
def login():
    error = ""

    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "admin123":
            session["admin_logged_in"] = True
            return redirect(url_for("dashboard"))
        else:
            error = "Invalid username or password"

    return render_template("login.html", error=error)

@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    message = ""

    if request.method == "POST":
        email = request.form["email"].strip()

        cursor = db.cursor()
        cursor.execute(
            "SELECT admin_id FROM admin_profile WHERE email = %s",
            (email,)
        )
        result = cursor.fetchone()
        cursor.close()

        if result:
            message = "Email verified successfully!"
        else:
            message = "Email address not found."

    return render_template("forgot_password.html", message=message)


@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect(url_for("login"))



@app.route("/admin_profile", methods=["GET", "POST"])
def admin_profile():
    if "admin_logged_in" not in session:
        return redirect(url_for("login"))
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        admin_name = request.form["admin_name"]
        email = request.form["email"]
        phone = request.form["phone"]

        cursor.execute(
            "UPDATE admin_profile SET admin_name=%s, email=%s, phone=%s WHERE admin_id=1",
            (admin_name, email, phone)
        )
        db.commit()
        cursor.close()

        return redirect(url_for("admin_profile"))

    cursor.execute("SELECT * FROM admin_profile WHERE admin_id=1")
    admin = cursor.fetchone()
    cursor.close()

    return render_template("admin_profile.html", admin=admin)


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/view_students")
def view_students():
    if "admin_logged_in" not in session:
            return redirect(url_for("login"))
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT students.student_id,
               students.student_name,
               students.age,
               students.email,
               courses.course_name
        FROM students
        LEFT JOIN courses
        ON students.course_id = courses.course_id
    """)

    students = cursor.fetchall()
    cursor.close()

    return render_template("view_students.html", students=students)

@app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    if "admin_logged_in" not in session:
            return redirect(url_for("login"))
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        student_name = request.form["student_name"]
        age = request.form["age"]
        email = request.form["email"]
        course_id = request.form["course_id"]

        cursor.execute(
            "UPDATE students SET student_name=%s, age=%s, email=%s, course_id=%s WHERE student_id=%s",
             (student_name, age, email, course_id, student_id)
        )

        db.commit()
        cursor.close()
        return redirect(url_for("dashboard"))

    cursor.execute(
        "SELECT * FROM students WHERE student_id=%s",
         (student_id,)
    )
    student = cursor.fetchone()
    cursor.close()

    return render_template("edit_student.html", student=student)




@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if "admin_logged_in" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        student_name = request.form["student_name"]
        age = request.form["age"]
        email = request.form["email"]
        course_id = request.form["course_id"]
        cursor = db.cursor()
        cursor.execute(
             "SELECT COALESCE(MAX(student_id), 100) + 1 FROM students"
        )
        student_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO students (student_id, student_name, age, email, course_id) VALUES (%s, %s, %s, %s, %s)",
            (student_id, student_name, age, email, course_id)
        )


        db.commit()
        cursor.close()
        flash("Student registered successfully!","success")
        return redirect(url_for("dashboard"))
    return render_template("add_student.html")



@app.route("/dashboard")
def dashboard():
    if "admin_logged_in" not in session:
        return redirect(url_for("login"))
    search_query = request.args.get("search","").strip()

    cursor = db.cursor()
    cursor.execute("SELECT admin_name FROM admin_profile WHERE admin_id = 1")
    admin_name = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM courses")
    total_courses = cursor.fetchone()[0]
    cursor.execute("""
        SELECT students.student_id,
               students.student_name,
               students.age,
               students.email,
               courses.course_name
        FROM students
        LEFT JOIN courses
        ON students.course_id = courses.course_id
        WHERE students.student_name LIKE %s
           OR CAST(students.student_id AS CHAR) LIKE %s
        ORDER BY students.student_id
    """, (f"%{search_query}%", f"%{search_query}%"))

    recent_students = cursor.fetchall()
    cursor.execute("""
        SELECT courses.course_name,
               COUNT(students.student_id) AS student_count
        FROM courses
        LEFT JOIN students
        ON courses.course_id = students.course_id
        GROUP BY courses.course_id, courses.course_name
        ORDER BY courses.course_id
    """)

    course_data = cursor.fetchall()

    cursor.close()

    return render_template(
        "dashboard.html",
        total_students=total_students,
        total_courses=total_courses,
        recent_students=recent_students,
        course_data=course_data,
        admin_name=admin_name
    )





@app.route("/enroll_student", methods=["GET", "POST"])
def enroll_student():
    if "admin_logged_in" not in session:
            return redirect(url_for("login"))
    
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        student_id = request.form["student_id"]
        course_id = request.form["course_id"]

        cursor.execute(
            "UPDATE students SET course_id = %s WHERE student_id = %s",
             (course_id, student_id)
        )

        db.commit()
        cursor.close()

        return redirect(url_for("dashboard"))

    cursor.execute("SELECT student_id, student_name FROM students")
    students = cursor.fetchall()

    cursor.execute("SELECT course_id, course_name FROM courses")
    courses = cursor.fetchall()

    cursor.close()

    return render_template(
        "enroll_student.html",
        students=students,
        courses=courses
    )


@app.route("/delete_student/<int:student_id>")
def delete_student(student_id):
    if "admin_logged_in" not in session:
            return redirect(url_for("login"))
    cursor = db.cursor()
    cursor.execute(
        "DELETE FROM students WHERE student_id = %s",
         (student_id,)
    )
    db.commit()
    cursor.close()

    return redirect(url_for("dashboard"))
if __name__ == "__main__":
    app.run(debug=True)
    


