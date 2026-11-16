"""
Database helper functions for the Flask application.

* One MySQL connection is opened per web request and closed afterwards.
* Every query uses parameter placeholders (%s), never string formatting,
  so user input can never change the SQL statement (prevents SQL injection).
* transaction() groups several statements into one atomic unit of work.
"""

import os
from contextlib import contextmanager
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from flask import g

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def db_config() -> dict:
    """Connection settings taken from the .env file."""
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": os.getenv("DB_PASSWORD", ""),
        "database": os.getenv("DB_NAME", "campus_lab_db"),
    }


def get_db():
    """Return the connection for the current request (opened on first use)."""
    if "db" not in g:
        g.db = mysql.connector.connect(**db_config(), autocommit=True)
    return g.db


def close_db(_exc=None):
    """Close the request's connection. Registered with app.teardown_appcontext."""
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def query_all(sql: str, params: tuple = ()) -> list[dict]:
    """Run a SELECT and return all rows as dictionaries."""
    cur = get_db().cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        cur.close()


def query_one(sql: str, params: tuple = ()) -> dict | None:
    """Run a SELECT and return the first row (or None)."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: tuple = ()) -> int:
    """Run a single INSERT / UPDATE / DELETE. Returns the new AUTO_INCREMENT id."""
    cur = get_db().cursor()
    try:
        cur.execute(sql, params)
        return cur.lastrowid
    finally:
        cur.close()


@contextmanager
def transaction():
    """
    START TRANSACTION ... COMMIT, or ROLLBACK if anything fails.

    Usage:
        with transaction() as cur:
            cur.execute(...)
            cur.execute(...)
    """
    conn = get_db()
    conn.start_transaction()
    cur = conn.cursor(dictionary=True)
    try:
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()


# MySQL error numbers used to build friendly messages
ER_DUP_ENTRY = 1062            # UNIQUE / PRIMARY KEY violation
ER_ROW_IS_REFERENCED = 1451    # deleting a parent row that has children
ER_NO_REFERENCED_ROW = 1452    # child row points to a missing parent
ER_SIGNAL_EXCEPTION = 1644     # SIGNAL SQLSTATE '45000' raised by a trigger
ER_CHECK_CONSTRAINT = 3819     # CHECK constraint violated (MySQL 8.0)

CONSTRAINT_MESSAGES = {
    "uq_students_roll": "a student with this roll number already exists",
    "uq_students_email": "a student with this e-mail address already exists",
    "uq_students_phone": "a student with this phone number already exists",
    "uq_laboratories_name": "a laboratory with this name already exists",
    "uq_laboratories_room": "another laboratory already uses this room number",
    "uq_staff_email": "a staff member with this e-mail address already exists",
    "uq_equipment_name_lab": "this laboratory already has equipment with the same name",
    "chk_borrow_dates": "the due date cannot be earlier than the issue date",
    "chk_students_year": "year of study must be between 1 and 4",
}


def friendly_error(exc: mysql.connector.Error) -> str:
    """Turn a MySQL error into a message suitable for the user interface."""
    msg = getattr(exc, "msg", str(exc))
    for name, text in CONSTRAINT_MESSAGES.items():
        if name in msg:
            return f"Database rejected the operation: {text}."
    if exc.errno == ER_SIGNAL_EXCEPTION:
        return f"Database trigger rejected the operation: {msg}"
    if exc.errno == ER_DUP_ENTRY:
        return f"Database rejected the operation (duplicate value): {msg}"
    if exc.errno == ER_ROW_IS_REFERENCED:
        return ("Database rejected the delete: other records still refer to this row "
                "(foreign key constraint).")
    if exc.errno == ER_NO_REFERENCED_ROW:
        return "Database rejected the operation: a referenced record does not exist (foreign key constraint)."
    if exc.errno == ER_CHECK_CONSTRAINT:
        return f"Database rejected the operation (CHECK constraint): {msg}"
    return f"Database error {exc.errno}: {msg}"
