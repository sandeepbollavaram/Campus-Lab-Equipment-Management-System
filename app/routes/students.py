"""Student management: add, view, search and delete students."""

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import execute, friendly_error, query_all
from routes.validation import (DEPARTMENTS, EMAIL_RE, NAME_RE, PHONE_RE, ROLL_RE,
                               ValidationError, choice, integer, text)

bp = Blueprint("students", __name__, url_prefix="/students")


@bp.route("/")
def list_students():
    search = request.args.get("q", "").strip()
    sql = """
        SELECT s.*,
               (SELECT COUNT(*) FROM borrow_records b
                 WHERE b.student_id = s.student_id AND b.borrow_status = 'Borrowed') AS active_loans
        FROM students s
    """
    params: tuple = ()
    if search:
        sql += " WHERE s.student_name LIKE %s OR s.roll_number LIKE %s OR s.department = %s"
        like = f"%{search}%"
        params = (like, like, search.upper())
    sql += " ORDER BY s.student_id"
    students = query_all(sql, params)
    return render_template("students.html", students=students, search=search,
                           departments=DEPARTMENTS, form={})


@bp.route("/add", methods=["POST"])
def add_student():
    form = request.form
    try:
        roll = text(form, "roll_number", "Roll number", 15, ROLL_RE,
                    "Use the format 23CSE001 (year, department, number).", upper=True)
        name = text(form, "student_name", "Student name", 100, NAME_RE,
                    "Use letters, spaces and dots only.")
        dept = choice(form, "department", "department", DEPARTMENTS)
        year = integer(form, "year_of_study", "Year of study", 1, 4)
        email = text(form, "email", "E-mail", 100, EMAIL_RE).lower()
        phone = text(form, "phone", "Phone", 10, PHONE_RE, "Enter exactly 10 digits.")

        new_id = execute(
            """INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (roll, name, dept, year, email, phone),
        )
        flash(f"Student {name} ({roll}) added with student_id {new_id}.", "success")
        return redirect(url_for("students.list_students"))
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")

    students = query_all("SELECT s.*, 0 AS active_loans FROM students s ORDER BY s.student_id")
    return render_template("students.html", students=students, search="",
                           departments=DEPARTMENTS, form=form), 400


@bp.route("/<int:student_id>/delete", methods=["POST"])
def delete_student(student_id: int):
    try:
        execute("DELETE FROM students WHERE student_id = %s", (student_id,))
        flash(f"Student {student_id} deleted.", "success")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc) + " This student has borrowing history, so the record is kept.", "danger")
    return redirect(url_for("students.list_students"))
