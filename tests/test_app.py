"""Application tests: every page loads and every form performs the right database operation."""

import pytest

from conftest import TEST_DB, available, scalar
from scripts.setup_database import connect

PAGES = ["/", "/students/", "/laboratories/", "/equipment/", "/equipment/?show=available",
         "/equipment/?show=unavailable", "/borrow", "/return", "/history", "/maintenance/",
         "/reports/", "/reports/inventory"]


def db():
    return connect(database=TEST_DB)


@pytest.mark.parametrize("url", PAGES)
def test_page_loads(client, url):
    response = client.get(url)
    assert response.status_code == 200
    assert b"Campus Lab Equipment Management" in response.data


def test_dashboard_shows_live_counts(client):
    html = client.get("/").get_data(as_text=True)
    assert "Overdue loans" in html
    assert "Computer Networks Lab" in html


def test_add_student(client):
    response = client.post("/students/add", data={
        "roll_number": "25cse050", "student_name": "Test Student", "department": "CSE",
        "year_of_study": "1", "email": "test.student@student.campus.edu", "phone": "9123456780",
    }, follow_redirects=True)
    assert b"added with student_id" in response.data
    conn = db()
    assert scalar(conn, "SELECT COUNT(*) FROM students WHERE roll_number = '25CSE050'") == 1
    conn.close()


@pytest.mark.parametrize("field,value,message", [
    ("phone", "12345", b"Phone is not valid"),
    ("email", "not-an-email", b"E-mail is not valid"),
    ("year_of_study", "7", b"Year of study must be at most 4"),
    ("roll_number", "", b"Roll number is required"),
])
def test_add_student_server_side_validation(client, field, value, message):
    data = {"roll_number": "25CSE051", "student_name": "Valid Name", "department": "CSE",
            "year_of_study": "1", "email": "valid.name@student.campus.edu", "phone": "9123456781"}
    data[field] = value
    response = client.post("/students/add", data=data)
    assert response.status_code == 400
    assert message in response.data
    conn = db()
    assert scalar(conn, "SELECT COUNT(*) FROM students WHERE email = 'valid.name@student.campus.edu'") == 0
    conn.close()


def test_duplicate_student_is_reported(client):
    response = client.post("/students/add", data={
        "roll_number": "23CSE001", "student_name": "Copy", "department": "CSE",
        "year_of_study": "1", "email": "copy@student.campus.edu", "phone": "9123456782",
    })
    assert b"roll number already exists" in response.data


def test_delete_student_with_history_is_blocked(client):
    response = client.post("/students/1/delete", follow_redirects=True)
    assert b"foreign key constraint" in response.data
    conn = db()
    assert scalar(conn, "SELECT COUNT(*) FROM students WHERE student_id = 1") == 1
    conn.close()


def test_borrow_through_app_reduces_stock(client):
    conn = db()
    before = available(conn, 3)
    response = client.post("/borrow", data={"student_id": "4", "equipment_id": "3",
                                            "quantity": "2", "loan_days": "7"}, follow_redirects=True)
    assert f"Available quantity changed {before} → {before - 2}".encode() in response.data
    assert available(conn, 3) == before - 2
    conn.close()


def test_borrow_more_than_available_is_rejected_by_trigger(client):
    conn = db()
    before = available(conn, 1)
    response = client.post("/borrow", data={"student_id": "4", "equipment_id": "1",
                                            "quantity": str(before + 5), "loan_days": "7"}, follow_redirects=True)
    assert b"Insufficient stock" in response.data
    assert b"transaction rolled back" in response.data
    assert available(conn, 1) == before
    conn.close()


def test_borrow_invalid_quantity_rejected(client):
    response = client.post("/borrow", data={"student_id": "4", "equipment_id": "3",
                                            "quantity": "abc", "loan_days": "7"}, follow_redirects=True)
    assert b"Quantity must be a whole number" in response.data


def test_return_through_app_restores_stock_once(client):
    conn = db()
    before = available(conn, 1)  # borrow #1 holds 2 Cisco switches
    response = client.post("/return/1", follow_redirects=True)
    assert f"Available quantity changed {before} → {before + 2}".encode() in response.data
    again = client.post("/return/1", follow_redirects=True)
    assert b"already been returned" in again.data
    assert available(conn, 1) == before + 2
    conn.close()


def test_add_equipment_and_maintenance(client):
    response = client.post("/equipment/add", data={"equipment_name": "Logic Analyzer", "category": "Testing Instruments",
                                                   "lab_id": "2", "total_quantity": "3"}, follow_redirects=True)
    assert b"Logic Analyzer" in response.data
    response = client.post("/maintenance/add", data={"equipment_id": "7", "staff_id": "3",
                                                     "maintenance_date": "2026-11-20",
                                                     "description": "Probe replacement",
                                                     "maintenance_status": "Scheduled"}, follow_redirects=True)
    assert b"Maintenance record #8 saved" in response.data
