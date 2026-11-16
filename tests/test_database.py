"""Database-level tests: schema, constraints, triggers, views, joins, transactions."""

import mysql.connector
import pytest

from conftest import TEST_DB, available, run_sql_file, scalar

BORROW_SQL = """INSERT INTO borrow_records
                (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
                VALUES (%s, %s, CURDATE(), CURDATE() + INTERVAL 7 DAY, %s, 'Borrowed')"""


def execute(conn, sql, params=()):
    cur = conn.cursor()
    cur.execute(sql, params)
    last_id = cur.lastrowid
    cur.close()
    return last_id


def consistency_violations(conn):
    """Rows where available_quantity != total_quantity - units on loan."""
    cur = conn.cursor()
    cur.execute(
        """SELECT e.equipment_id
           FROM equipment e
           LEFT JOIN borrow_records b ON b.equipment_id = e.equipment_id AND b.borrow_status = 'Borrowed'
           GROUP BY e.equipment_id, e.total_quantity, e.available_quantity
           HAVING e.available_quantity <> e.total_quantity - COALESCE(SUM(b.quantity), 0)"""
    )
    rows = cur.fetchall()
    cur.close()
    return rows


# ----------------------------------------------------------------- creation
def test_database_and_tables_created(conn):
    tables = scalar(conn, """SELECT COUNT(*) FROM information_schema.tables
                             WHERE table_schema = %s AND table_type = 'BASE TABLE'""", (TEST_DB,))
    assert tables == 6


def test_views_and_triggers_created(conn):
    views = scalar(conn, "SELECT COUNT(*) FROM information_schema.views WHERE table_schema = %s", (TEST_DB,))
    triggers = scalar(conn, "SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema = %s", (TEST_DB,))
    assert views == 4
    assert triggers == 7


def test_sample_data_meets_minimums(conn):
    minimums = {"students": 15, "laboratories": 3, "staff": 5, "equipment": 15,
                "borrow_records": 10, "maintenance": 5}
    for table, minimum in minimums.items():
        assert scalar(conn, f"SELECT COUNT(*) FROM {table}") >= minimum, table


def test_sample_stock_is_consistent(conn):
    assert consistency_violations(conn) == []


# -------------------------------------------------------------- constraints
def test_primary_key_rejects_duplicate(conn):
    with pytest.raises(mysql.connector.IntegrityError) as err:
        execute(conn, "INSERT INTO laboratories (lab_id, lab_name, department, room_number) "
                      "VALUES (1, 'Duplicate Lab', 'CSE', 'X-1')")
    assert err.value.errno == 1062


def test_unique_rejects_duplicate_email(conn):
    with pytest.raises(mysql.connector.IntegrityError) as err:
        execute(conn, "INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone) "
                      "VALUES ('99CSE999', 'Copy', 'CSE', 1, 'aarav.sharma@student.campus.edu', '9000011111')")
    assert err.value.errno == 1062


def test_foreign_key_rejects_missing_parent(conn):
    with pytest.raises(mysql.connector.IntegrityError) as err:
        execute(conn, "INSERT INTO staff (staff_name, email, lab_id) VALUES ('Ghost', 'ghost@campus.edu', 999)")
    assert err.value.errno == 1452


def test_foreign_key_blocks_deleting_referenced_parent(conn):
    with pytest.raises(mysql.connector.IntegrityError) as err:
        execute(conn, "DELETE FROM students WHERE student_id = 1")  # has borrow records
    assert err.value.errno == 1451


def test_check_constraint_year_of_study(conn):
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, "INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone) "
                      "VALUES ('99CSE998', 'Year Five', 'CSE', 5, 'year.five@student.campus.edu', '9000011112')")
    assert "chk_students_year" in err.value.msg


# ----------------------------------------------------------------- triggers
def test_borrow_reduces_available_quantity(conn):
    before = available(conn, 3)
    execute(conn, BORROW_SQL, (4, 3, 2))
    assert available(conn, 3) == before - 2


def test_return_restores_available_quantity_once(conn):
    before = available(conn, 3)
    borrow_id = execute(conn, BORROW_SQL, (4, 3, 2))
    execute(conn, "UPDATE borrow_records SET borrow_status = 'Returned' WHERE borrow_id = %s", (borrow_id,))
    assert available(conn, 3) == before
    # Updating the returned record again must not add the units a second time.
    execute(conn, "UPDATE borrow_records SET borrow_status = 'Returned', return_date = CURDATE() "
                  "WHERE borrow_id = %s", (borrow_id,))
    assert available(conn, 3) == before
    assert scalar(conn, "SELECT return_date IS NOT NULL FROM borrow_records WHERE borrow_id = %s", (borrow_id,)) == 1


def test_insufficient_stock_is_rejected(conn):
    before = available(conn, 1)  # Cisco switch: 4 available
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, BORROW_SQL, (2, 1, before + 1))
    assert err.value.errno == 1644
    assert "Insufficient stock" in err.value.msg
    assert available(conn, 1) == before


@pytest.mark.parametrize("bad_quantity", [0, -3])
def test_invalid_quantity_is_rejected(conn, bad_quantity):
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, BORROW_SQL, (2, 3, bad_quantity))
    assert "greater than zero" in err.value.msg


def test_out_of_stock_item_cannot_be_borrowed(conn):
    assert available(conn, 12) == 0  # Clamp meter: all units on loan
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, BORROW_SQL, (2, 12, 1))
    assert "Insufficient stock" in err.value.msg


def test_under_maintenance_item_cannot_be_borrowed(conn):
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, BORROW_SQL, (2, 14, 1))  # Single Phase Variac
    assert "Under Maintenance" in err.value.msg


def test_quantity_cannot_become_negative(conn):
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, "UPDATE equipment SET available_quantity = -1 WHERE equipment_id = 3")
    assert "cannot be negative" in err.value.msg


def test_returned_record_cannot_be_reopened(conn):
    with pytest.raises(mysql.connector.Error) as err:
        execute(conn, "UPDATE borrow_records SET borrow_status = 'Borrowed', return_date = NULL WHERE borrow_id = 9")
    assert "cannot be reopened" in err.value.msg


# -------------------------------------------------------------- transactions
def test_transaction_rollback_restores_record_and_stock(conn):
    before_stock = available(conn, 3)
    before_rows = scalar(conn, "SELECT COUNT(*) FROM borrow_records")
    conn.start_transaction()
    execute(conn, BORROW_SQL, (4, 3, 3))
    assert available(conn, 3) == before_stock - 3
    conn.rollback()
    assert available(conn, 3) == before_stock
    assert scalar(conn, "SELECT COUNT(*) FROM borrow_records") == before_rows


def test_transactions_script_is_net_neutral(conn):
    before = {r: available(conn, r) for r in (3, 12, 15)}
    results = run_sql_file(conn, "08_transactions.sql")
    messages = [rows[0][0] for cols, rows in results if cols == ["procedure_result"]]
    assert messages[0].startswith("COMMITTED")
    assert messages[1].startswith("ROLLED BACK: Insufficient stock")
    assert messages[2].startswith("ROLLED BACK (no item issued)")
    assert {r: available(conn, r) for r in (3, 12, 15)} == before
    assert consistency_violations(conn) == []


def test_sql_test_case_script_all_pass(conn):
    results = run_sql_file(conn, "09_test_cases.sql")
    summary = next(rows[0] for cols, rows in results if cols == ["total_tests", "passed", "failed"])
    assert int(summary[0]) == 27
    assert int(summary[2]) == 0
    assert consistency_violations(conn) == []


# ------------------------------------------------------- views / joins / sql
def test_views_return_expected_rows(conn):
    assert scalar(conn, "SELECT COUNT(*) FROM laboratory_inventory_summary") == 4
    assert scalar(conn, "SELECT COUNT(*) FROM student_borrowing_history") == 16
    assert scalar(conn, "SELECT COUNT(*) FROM overdue_borrowings_view") == 3
    # Clamp Meter (0 left) and Variac (Under Maintenance) are excluded.
    assert scalar(conn, "SELECT COUNT(*) FROM available_equipment_view") == 17


def test_query_files_execute_without_error(conn):
    for name in ("04_basic_queries.sql", "05_joins_and_aggregates.sql", "06_views.sql"):
        results = run_sql_file(conn, name)
        assert results, name


def test_inner_join_most_borrowed_equipment(conn):
    cur = conn.cursor()
    cur.execute("""SELECT e.equipment_name, COUNT(*) AS n
                   FROM borrow_records b INNER JOIN equipment e ON e.equipment_id = b.equipment_id
                   GROUP BY e.equipment_id, e.equipment_name ORDER BY n DESC LIMIT 1""")
    assert cur.fetchone() == ("Arduino Uno R3", 4)
    cur.close()


def test_left_join_keeps_students_without_borrowings(conn):
    never = scalar(conn, """SELECT COUNT(*) FROM students s
                            LEFT JOIN borrow_records b ON b.student_id = s.student_id
                            WHERE b.borrow_id IS NULL""")
    assert never == 2  # Siddharth Rao and Tanvi Desai
