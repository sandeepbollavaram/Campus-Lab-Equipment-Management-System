"""
Borrow and return equipment.

Both operations run inside a database transaction. The application does
NOT change equipment.available_quantity itself: the triggers in
07_triggers.sql do it. The page reads the quantity before and after the
operation so the trigger's effect is visible to the user.
"""

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import friendly_error, query_all, transaction
from routes.validation import LOAN_PERIODS, ValidationError, integer

bp = Blueprint("borrowing", __name__)


def active_loans():
    return query_all(
        """SELECT borrow_id, roll_number, student_name, equipment_name, lab_name, quantity,
                  issue_date, due_date, current_state, days_overdue
           FROM student_borrowing_history
           WHERE borrow_status = 'Borrowed'
           ORDER BY due_date, borrow_id"""
    )


@bp.route("/borrow", methods=["GET"])
def borrow_form():
    students = query_all("SELECT student_id, roll_number, student_name FROM students ORDER BY roll_number")
    equipment = query_all(
        """SELECT e.equipment_id, e.equipment_name, l.lab_name, e.available_quantity, e.equipment_status
           FROM equipment e JOIN laboratories l ON l.lab_id = e.lab_id
           ORDER BY l.lab_name, e.equipment_name"""
    )
    return render_template("borrow.html", students=students, equipment=equipment,
                           loans=active_loans(), loan_periods=LOAN_PERIODS)


@bp.route("/borrow", methods=["POST"])
def borrow_equipment():
    form = request.form
    try:
        student_id = integer(form, "student_id", "Student", 1)
        equipment_id = integer(form, "equipment_id", "Equipment", 1)
        quantity = integer(form, "quantity", "Quantity", 1, 1000)
        days = integer(form, "loan_days", "Loan period", 1, 30)

        with transaction() as cur:
            # Lock the equipment row for the duration of the transaction.
            cur.execute(
                "SELECT equipment_name, available_quantity FROM equipment WHERE equipment_id = %s FOR UPDATE",
                (equipment_id,),
            )
            item = cur.fetchone()
            if item is None:
                raise ValidationError("Selected equipment does not exist.")
            cur.execute("SELECT student_name FROM students WHERE student_id = %s", (student_id,))
            student = cur.fetchone()
            if student is None:
                raise ValidationError("Selected student does not exist.")

            # The BEFORE INSERT trigger checks status and stock;
            # the AFTER INSERT trigger reduces available_quantity.
            cur.execute(
                """INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
                   VALUES (%s, %s, CURDATE(), CURDATE() + INTERVAL %s DAY, %s, 'Borrowed')""",
                (student_id, equipment_id, days, quantity),
            )
            borrow_id = cur.lastrowid
            cur.execute("SELECT available_quantity FROM equipment WHERE equipment_id = %s", (equipment_id,))
            after = cur.fetchone()["available_quantity"]

        flash(
            f"Borrow #{borrow_id} saved: {quantity} x {item['equipment_name']} issued to "
            f"{student['student_name']} for {days} day(s). "
            f"Available quantity changed {item['available_quantity']} → {after} (updated by trigger).",
            "success",
        )
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc) + " No changes were saved (transaction rolled back).", "danger")
    return redirect(url_for("borrowing.borrow_form"))


@bp.route("/return", methods=["GET"])
def return_list():
    return render_template("return.html", loans=active_loans())


@bp.route("/return/<int:borrow_id>", methods=["POST"])
def return_equipment(borrow_id: int):
    try:
        with transaction() as cur:
            cur.execute(
                """SELECT b.borrow_status, b.quantity, b.equipment_id, e.equipment_name,
                          e.available_quantity, s.student_name
                   FROM borrow_records b
                   JOIN equipment e ON e.equipment_id = b.equipment_id
                   JOIN students  s ON s.student_id   = b.student_id
                   WHERE b.borrow_id = %s
                   FOR UPDATE""",
                (borrow_id,),
            )
            loan = cur.fetchone()
            if loan is None:
                raise ValidationError(f"Borrow record #{borrow_id} does not exist.")
            if loan["borrow_status"] == "Returned":
                raise ValidationError(f"Borrow record #{borrow_id} has already been returned.")

            # AFTER UPDATE trigger adds the units back to available_quantity
            # and BEFORE UPDATE trigger fills in return_date = CURDATE().
            cur.execute(
                "UPDATE borrow_records SET borrow_status = 'Returned' WHERE borrow_id = %s",
                (borrow_id,),
            )
            cur.execute("SELECT available_quantity FROM equipment WHERE equipment_id = %s",
                        (loan["equipment_id"],))
            after = cur.fetchone()["available_quantity"]

        flash(
            f"Borrow #{borrow_id} returned: {loan['quantity']} x {loan['equipment_name']} "
            f"received from {loan['student_name']}. "
            f"Available quantity changed {loan['available_quantity']} → {after} (updated by trigger).",
            "success",
        )
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc) + " No changes were saved (transaction rolled back).", "danger")
    return redirect(url_for("borrowing.return_list"))


@bp.route("/history")
def history():
    rows = query_all("SELECT * FROM student_borrowing_history ORDER BY issue_date DESC, borrow_id DESC")
    return render_template("history.html", rows=rows)
