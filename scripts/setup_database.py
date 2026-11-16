"""
Run the project's SQL scripts against MySQL using Python only.

This is an alternative to the `mysql` command-line client. It understands
the DELIMITER command used in 07_triggers.sql, 08_transactions.sql and
09_test_cases.sql, so every script runs exactly as in the MySQL client.

Usage (from the project folder, with the virtual environment active):

    python scripts/setup_database.py            # build database: files 01-07
    python scripts/setup_database.py --all      # 01-07 + run 08 and 09 demos
    python scripts/setup_database.py --file database/04_basic_queries.sql

Connection settings are read from the .env file (see .env.example).
"""

import argparse
import os
import sys
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "database"
DEFAULT_DB_NAME = "campus_lab_db"

BUILD_FILES = [
    "01_create_database.sql",
    "02_create_tables.sql",
    "03_insert_sample_data.sql",
    "04_basic_queries.sql",
    "05_joins_and_aggregates.sql",
    "06_views.sql",
    "07_triggers.sql",
]
DEMO_FILES = ["08_transactions.sql", "09_test_cases.sql"]


def split_sql(script: str) -> list[str]:
    """Split a SQL script into statements, honouring DELIMITER, quotes and comments."""
    statements: list[str] = []
    delimiter = ";"
    buf: list[str] = []
    i, n = 0, len(script)
    at_line_start = True

    while i < n:
        # DELIMITER command (only valid at the start of a line)
        if at_line_start:
            j = i
            while j < n and script[j] in " \t":
                j += 1
            if script[j:j + 10].upper() == "DELIMITER ":
                end = script.find("\n", j)
                end = n if end == -1 else end
                delimiter = script[j + 10:end].strip()
                i = end + 1
                continue

        ch = script[i]
        at_line_start = False

        # -- line comment / # comment
        if script.startswith("--", i) and (i + 2 >= n or script[i + 2] in " \t\r\n"):
            end = script.find("\n", i)
            i = n if end == -1 else end
            continue
        if ch == "#":
            end = script.find("\n", i)
            i = n if end == -1 else end
            continue
        # /* block comment */
        if script.startswith("/*", i):
            end = script.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        # quoted string or identifier
        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
            i += 1
            while i < n:
                c = script[i]
                buf.append(c)
                if c == "\\" and quote != "`" and i + 1 < n:
                    buf.append(script[i + 1])
                    i += 2
                    continue
                if c == quote:
                    if i + 1 < n and script[i + 1] == quote:  # doubled quote ''
                        buf.append(quote)
                        i += 2
                        continue
                    i += 1
                    break
                i += 1
            continue
        # end of statement
        if script.startswith(delimiter, i):
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += len(delimiter)
            continue

        buf.append(ch)
        if ch == "\n":
            at_line_start = True
        i += 1

    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def connect(database: str | None = None):
    """Open a MySQL connection using the settings in .env."""
    load_dotenv(PROJECT_ROOT / ".env")
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=database,
        autocommit=True,  # behave like the mysql command-line client
    )


def format_table(columns, rows) -> str:
    """Return rows formatted like the mysql client's table output."""
    text_rows = [["NULL" if v is None else str(v) for v in row] for row in rows]
    widths = [len(c) for c in columns]
    for row in text_rows:
        widths = [max(w, len(v)) for w, v in zip(widths, row)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    out = [line, "| " + " | ".join(c.ljust(w) for c, w in zip(columns, widths)) + " |", line]
    for row in text_rows:
        out.append("| " + " | ".join(v.ljust(w) for v, w in zip(row, widths)) + " |")
    out.append(line)
    return "\n".join(out)


def run_file(conn, path: Path, db_name: str = DEFAULT_DB_NAME, verbose: bool = False):
    """Execute every statement in a .sql file. Returns a list of (columns, rows)."""
    script = path.read_text(encoding="utf-8")
    if db_name != DEFAULT_DB_NAME:
        script = script.replace(DEFAULT_DB_NAME, db_name)
    results = []
    cur = conn.cursor()
    try:
        for stmt in split_sql(script):
            cur.execute(stmt)
            if cur.with_rows:
                columns = list(cur.column_names)
                rows = cur.fetchall()
                results.append((columns, rows))
                if verbose:
                    print(format_table(columns, rows) if rows else "Empty set")
            # CALL statements may return extra result sets; consume them.
            while cur.nextset():
                if cur.with_rows:
                    cur.fetchall()
    finally:
        cur.close()
    return results


def build_database(db_name: str = DEFAULT_DB_NAME, include_demos: bool = False, verbose: bool = False):
    """Create the database from scratch by running the scripts in order."""
    conn = connect()
    try:
        files = BUILD_FILES + (DEMO_FILES if include_demos else [])
        for name in files:
            if verbose:
                print(f"\n===== {name} =====")
            run_file(conn, SQL_DIR / name, db_name=db_name, verbose=verbose)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true", help="also run 08_transactions.sql and 09_test_cases.sql")
    parser.add_argument("--file", help="run a single SQL file and print its results")
    parser.add_argument("--quiet", action="store_true", help="do not print query results")
    args = parser.parse_args()

    try:
        if args.file:
            conn = connect()
            try:
                run_file(conn, Path(args.file), verbose=True)
            finally:
                conn.close()
        else:
            build_database(include_demos=args.all, verbose=not args.quiet)
            print("\nDatabase campus_lab_db is ready.")
    except mysql.connector.Error as exc:
        print(f"MySQL error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
