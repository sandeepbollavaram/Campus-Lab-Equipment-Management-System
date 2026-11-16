"""Maintenance records: record service work and update its status."""

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import execute, friendly_error, query_all
from routes.validation import MAINTENANCE_STATUSES, ValidationError, choice, date_value, integer, text

bp = Blueprint("maintenance", __name__, url_prefix="/maintenance")


@bp.route("/")
def list_maintenance():
    records = query_all(
        """SELECT m.maintenance_id, m.maintenance_date, m.description, m.maintenance_status,
                  e.equipment_id, e.equipment_name, l.lab_name, st.staff_name
           FROM maintenance m
           JOIN equipment    e ON e.equipment_id = m.equipment_id
           JOIN laboratories l ON l.lab_id       = e.lab_id
           JOIN staff       st ON st.staff_id    = m.staff_id
           ORDER BY m.maintenance_date DESC, m.maintenance_id DESC"""
    )
    equipment = query_all(
        """SELECT e.equipment_id, e.equipment_name, l.lab_name
           FROM equipment e JOIN laboratories l ON l.lab_id = e.lab_id
           ORDER BY l.lab_name, e.equipment_name"""
    )
    staff = query_all(
        """SELECT st.staff_id, st.staff_name, l.lab_name
           FROM staff st JOIN laboratories l ON l.lab_id = st.lab_id
           ORDER BY st.staff_name"""
    )
    return render_template("maintenance.html", records=records, equipment=equipment,
                           staff=staff, statuses=MAINTENANCE_STATUSES)


@bp.route("/add", methods=["POST"])
def add_maintenance():
    form = request.form
    try:
        equipment_id = integer(form, "equipment_id", "Equipment", 1)
        staff_id = integer(form, "staff_id", "Staff member", 1)
        when = date_value(form, "maintenance_date", "Maintenance date")
        description = text(form, "description", "Description", 255)
        status = choice(form, "maintenance_status", "status", MAINTENANCE_STATUSES)
        new_id = execute(
            """INSERT INTO maintenance (equipment_id, staff_id, maintenance_date, description, maintenance_status)
               VALUES (%s, %s, %s, %s, %s)""",
            (equipment_id, staff_id, when, description, status),
        )
        flash(f"Maintenance record #{new_id} saved.", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("maintenance.list_maintenance"))


@bp.route("/<int:maintenance_id>/status", methods=["POST"])
def change_status(maintenance_id: int):
    try:
        status = choice(request.form, "maintenance_status", "status", MAINTENANCE_STATUSES)
        execute("UPDATE maintenance SET maintenance_status = %s WHERE maintenance_id = %s",
                (status, maintenance_id))
        flash(f"Maintenance record #{maintenance_id} marked as '{status}'.", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("maintenance.list_maintenance"))
