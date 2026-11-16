"""Laboratory management: laboratories, their staff and inventory summary."""

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import execute, friendly_error, query_all
from routes.validation import DEPARTMENTS, EMAIL_RE, NAME_RE, ValidationError, choice, integer, text

bp = Blueprint("laboratories", __name__, url_prefix="/laboratories")


@bp.route("/")
def list_labs():
    labs = query_all("SELECT * FROM laboratory_inventory_summary ORDER BY lab_id")
    staff = query_all(
        """SELECT st.staff_id, st.staff_name, st.email, l.lab_name
           FROM staff st JOIN laboratories l ON l.lab_id = st.lab_id
           ORDER BY l.lab_id, st.staff_name"""
    )
    return render_template("laboratories.html", labs=labs, staff=staff, departments=DEPARTMENTS)


@bp.route("/add", methods=["POST"])
def add_lab():
    form = request.form
    try:
        name = text(form, "lab_name", "Laboratory name", 100)
        dept = choice(form, "department", "department", DEPARTMENTS)
        room = text(form, "room_number", "Room number", 10).upper()
        new_id = execute(
            "INSERT INTO laboratories (lab_name, department, room_number) VALUES (%s, %s, %s)",
            (name, dept, room),
        )
        flash(f"Laboratory '{name}' added with lab_id {new_id}.", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("laboratories.list_labs"))


@bp.route("/staff/add", methods=["POST"])
def add_staff():
    form = request.form
    try:
        name = text(form, "staff_name", "Staff name", 100, NAME_RE, "Use letters, spaces and dots only.")
        email = text(form, "email", "E-mail", 100, EMAIL_RE).lower()
        lab_id = integer(form, "lab_id", "Laboratory", 1)
        new_id = execute(
            "INSERT INTO staff (staff_name, email, lab_id) VALUES (%s, %s, %s)",
            (name, email, lab_id),
        )
        flash(f"Staff member {name} added with staff_id {new_id}.", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("laboratories.list_labs"))
