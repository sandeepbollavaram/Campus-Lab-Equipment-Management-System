"""Dashboard: key figures and the most important lists on one page."""

from flask import Blueprint, render_template

from database import query_all, query_one

bp = Blueprint("dashboard", __name__)


@bp.route("/")
def index():
    stats = query_one(
        """
        SELECT
            (SELECT COUNT(*) FROM students)                                   AS students,
            (SELECT COUNT(*) FROM laboratories)                               AS laboratories,
            (SELECT COUNT(*) FROM staff)                                      AS staff,
            (SELECT COUNT(*) FROM equipment)                                  AS equipment_types,
            (SELECT COALESCE(SUM(total_quantity), 0) FROM equipment)          AS total_units,
            (SELECT COALESCE(SUM(available_quantity), 0) FROM equipment)      AS available_units,
            (SELECT COUNT(*) FROM borrow_records WHERE borrow_status = 'Borrowed') AS active_loans,
            (SELECT COUNT(*) FROM overdue_borrowings_view)                    AS overdue_loans,
            (SELECT COUNT(*) FROM maintenance
              WHERE maintenance_status <> 'Completed')                        AS open_maintenance
        """
    )
    overdue = query_all(
        "SELECT * FROM overdue_borrowings_view ORDER BY days_overdue DESC"
    )
    recent = query_all(
        """
        SELECT borrow_id, student_name, roll_number, equipment_name, quantity,
               issue_date, due_date, current_state
        FROM student_borrowing_history
        ORDER BY issue_date DESC, borrow_id DESC
        LIMIT 6
        """
    )
    labs = query_all("SELECT * FROM laboratory_inventory_summary ORDER BY lab_id")
    return render_template("dashboard.html", stats=stats, overdue=overdue, recent=recent, labs=labs)
