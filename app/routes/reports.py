"""
Reports: each report is a SQL query (mostly on the views) whose text is
shown on the page next to its live result, so the examiner can see exactly
which SQL produced which output.
"""

from flask import Blueprint, abort, render_template

from database import query_all

bp = Blueprint("reports", __name__, url_prefix="/reports")

REPORTS = {
    "available": {
        "title": "Available equipment (view)",
        "sql": "SELECT equipment_name, category, lab_name, room_number,\n"
               "       available_quantity, total_quantity\n"
               "FROM available_equipment_view\n"
               "ORDER BY lab_name, equipment_name;",
    },
    "inventory": {
        "title": "Laboratory inventory summary (view)",
        "sql": "SELECT lab_name, department, room_number, equipment_types,\n"
               "       total_units, available_units, units_on_loan, staff_count\n"
               "FROM laboratory_inventory_summary\n"
               "ORDER BY lab_id;",
    },
    "history": {
        "title": "Student borrowing history (view)",
        "sql": "SELECT borrow_id, roll_number, student_name, equipment_name, quantity,\n"
               "       issue_date, due_date, return_date, current_state\n"
               "FROM student_borrowing_history\n"
               "ORDER BY borrow_id;",
    },
    "overdue": {
        "title": "Overdue equipment (view)",
        "sql": "SELECT roll_number, student_name, phone, equipment_name,\n"
               "       quantity, due_date, days_overdue\n"
               "FROM overdue_borrowings_view\n"
               "ORDER BY days_overdue DESC;",
    },
    "popular": {
        "title": "Most frequently borrowed equipment (JOIN + GROUP BY)",
        "sql": "SELECT e.equipment_name,\n"
               "       COUNT(b.borrow_id) AS times_borrowed,\n"
               "       SUM(b.quantity)    AS total_units_borrowed\n"
               "FROM equipment e\n"
               "INNER JOIN borrow_records b ON b.equipment_id = e.equipment_id\n"
               "GROUP BY e.equipment_id, e.equipment_name\n"
               "ORDER BY times_borrowed DESC, total_units_borrowed DESC\n"
               "LIMIT 5;",
    },
    "category": {
        "title": "Equipment count by category (GROUP BY + HAVING)",
        "sql": "SELECT category, COUNT(*) AS equipment_types,\n"
               "       SUM(total_quantity) AS total_units,\n"
               "       SUM(available_quantity) AS available_units\n"
               "FROM equipment\n"
               "GROUP BY category\n"
               "HAVING COUNT(*) >= 1\n"
               "ORDER BY total_units DESC;",
    },
    "department": {
        "title": "Department-wise borrowing activity (LEFT JOIN + aggregates)",
        "sql": "SELECT s.department,\n"
               "       COUNT(DISTINCT s.student_id) AS students,\n"
               "       COUNT(b.borrow_id)           AS borrow_transactions,\n"
               "       COALESCE(SUM(b.quantity), 0) AS units_borrowed\n"
               "FROM students s\n"
               "LEFT JOIN borrow_records b ON b.student_id = s.student_id\n"
               "GROUP BY s.department\n"
               "ORDER BY units_borrowed DESC;",
    },
}


@bp.route("/")
def index():
    results = {key: query_all(r["sql"]) for key, r in REPORTS.items()}
    return render_template("reports.html", reports=REPORTS, results=results, only=None)


@bp.route("/<key>")
def single(key: str):
    if key not in REPORTS:
        abort(404)
    return render_template("reports.html", reports={key: REPORTS[key]},
                           results={key: query_all(REPORTS[key]["sql"])}, only=key)
