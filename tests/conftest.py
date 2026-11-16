"""
Shared pytest fixtures.

The tests never touch the demonstration database (campus_lab_db). They
build a separate database called campus_lab_test from the SAME SQL scripts
(01-07) and rebuild it before every test, so each test starts from the
known sample data.
"""

import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TEST_DB = "campus_lab_test"

# Point the Flask application at the test database BEFORE it is imported.
os.environ["DB_NAME"] = TEST_DB
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "app"))

from scripts.setup_database import SQL_DIR, build_database, connect, run_file  # noqa: E402


@pytest.fixture()
def fresh_db():
    """Rebuild campus_lab_test from scratch (files 01-07)."""
    build_database(db_name=TEST_DB)
    yield TEST_DB


@pytest.fixture()
def conn(fresh_db):
    """Autocommit connection to the freshly built test database."""
    connection = connect(database=fresh_db)
    yield connection
    connection.close()


@pytest.fixture()
def client(fresh_db):
    """Flask test client wired to the freshly built test database."""
    from app import create_app

    flask_app = create_app()
    flask_app.config["TESTING"] = True
    with flask_app.test_client() as test_client:
        yield test_client


def scalar(connection, sql, params=()):
    cur = connection.cursor()
    cur.execute(sql, params)
    value = cur.fetchone()[0]
    cur.close()
    return value


def available(connection, equipment_id):
    return scalar(connection, "SELECT available_quantity FROM equipment WHERE equipment_id = %s", (equipment_id,))


def run_sql_file(connection, name):
    return run_file(connection, SQL_DIR / name, db_name=TEST_DB)
