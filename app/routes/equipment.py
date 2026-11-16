"""Equipment inventory: view (all / available / unavailable), add, change status."""

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from database import execute, friendly_error, query_all
from routes.validation import EQUIPMENT_STATUSES, ValidationError, choice, integer, text

bp = Blueprint("equipment", __name__, url_prefix="/equipment")

FILTERS = {
    "all": "",
    "available": " WHERE e.equipment_status = 'Active' AND e.available_quantity > 0",
    "unavailable": " WHERE e.equipment_status <> 'Active' OR e.available_quantity = 0",
}


@bp.route("/")
def list_equipment():
    show = request.args.get("show", "all")
    if show not in FILTERS:
        show = "all"
    equipment = query_all(
        """SELECT e.*, l.lab_name
           FROM equipment e JOIN laboratories l ON l.lab_id = e.lab_id"""
        + FILTERS[show]
        + " ORDER BY e.equipment_id"
    )
    labs = query_all("SELECT lab_id, lab_name FROM laboratories ORDER BY lab_name")
    categories = [r["category"] for r in query_all("SELECT DISTINCT category FROM equipment ORDER BY category")]
    return render_template("equipment.html", equipment=equipment, labs=labs, show=show,
                           categories=categories, statuses=EQUIPMENT_STATUSES)


@bp.route("/add", methods=["POST"])
def add_equipment():
    form = request.form
    try:
        name = text(form, "equipment_name", "Equipment name", 100)
        category = text(form, "category", "Category", 50)
        lab_id = integer(form, "lab_id", "Laboratory", 1)
        total = integer(form, "total_quantity", "Total quantity", 1, 10000)
        # A newly purchased item starts with every unit available.
        new_id = execute(
            """INSERT INTO equipment (equipment_name, category, lab_id, total_quantity,
                                      available_quantity, equipment_status)
               VALUES (%s, %s, %s, %s, %s, 'Active')""",
            (name, category, lab_id, total, total),
        )
        flash(f"Equipment '{name}' added with equipment_id {new_id} ({total} units available).", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("equipment.list_equipment"))


@bp.route("/<int:equipment_id>/status", methods=["POST"])
def change_status(equipment_id: int):
    try:
        status = choice(request.form, "equipment_status", "status", EQUIPMENT_STATUSES)
        execute("UPDATE equipment SET equipment_status = %s WHERE equipment_id = %s", (status, equipment_id))
        flash(f"Status of equipment {equipment_id} changed to '{status}'.", "success")
    except ValidationError as exc:
        flash(str(exc), "danger")
    except mysql.connector.Error as exc:
        flash(friendly_error(exc), "danger")
    return redirect(url_for("equipment.list_equipment", show=request.form.get("show", "all")))
