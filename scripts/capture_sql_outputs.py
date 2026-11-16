"""
Capture genuine MySQL console output for the report.

Each demo below is executed by the real `mysql` command-line client inside
the Docker container (MySQL 8.0). The exact console text is saved to
docs/screenshots/sql_output/<name>.txt and the same text is rendered as a
terminal-style image docs/screenshots/<name>.png (nothing is edited).

    python scripts/capture_sql_outputs.py
"""

import html
import os
import subprocess
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
RAW = OUT / "sql_output"
CONTAINER = "campus-lab-mysql"

DEMOS = [
    ("10_sql_join_output", "INNER JOIN of four tables (05_joins_and_aggregates.sql, J1)", """
SELECT b.borrow_id, s.student_name, e.equipment_name, l.lab_name, b.quantity, b.borrow_status
FROM borrow_records b
INNER JOIN students     s ON s.student_id   = b.student_id
INNER JOIN equipment    e ON e.equipment_id = b.equipment_id
INNER JOIN laboratories l ON l.lab_id       = e.lab_id
ORDER BY b.borrow_id;
"""),
    ("11_sql_aggregate_output", "GROUP BY, SUM, COUNT and HAVING (05_joins_and_aggregates.sql, J4 and J6)", """
SELECT l.lab_name, COUNT(e.equipment_id) AS equipment_types, SUM(e.total_quantity) AS total_units,
       SUM(e.available_quantity) AS available_units,
       SUM(e.total_quantity - e.available_quantity) AS units_on_loan
FROM laboratories l LEFT JOIN equipment e ON e.lab_id = l.lab_id
GROUP BY l.lab_id, l.lab_name ORDER BY total_units DESC;

SELECT s.roll_number, s.student_name, COUNT(*) AS times_borrowed
FROM borrow_records b INNER JOIN students s ON s.student_id = b.student_id
GROUP BY s.student_id, s.roll_number, s.student_name
HAVING COUNT(*) > 1 ORDER BY times_borrowed DESC;
"""),
    ("12_sql_view_output", "Querying the views (06_views.sql)", """
SELECT * FROM laboratory_inventory_summary ORDER BY lab_id;

SELECT borrow_id, roll_number, student_name, equipment_name, due_date, current_state, days_overdue
FROM student_borrowing_history WHERE borrow_status = 'Borrowed' ORDER BY due_date;
"""),
    ("13_trigger_execution_output", "Triggers changing and protecting the stock (07_triggers.sql)", """
SELECT equipment_id, equipment_name, total_quantity, available_quantity FROM equipment WHERE equipment_id = 3;

INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
VALUES (16, 3, CURDATE(), CURDATE() + INTERVAL 7 DAY, 4, 'Borrowed');
SET @new_borrow = LAST_INSERT_ID();

SELECT equipment_id, equipment_name, total_quantity, available_quantity FROM equipment WHERE equipment_id = 3;

INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
VALUES (16, 3, CURDATE(), CURDATE() + INTERVAL 7 DAY, 50, 'Borrowed');

UPDATE equipment SET available_quantity = -1 WHERE equipment_id = 3;

UPDATE borrow_records SET borrow_status = 'Returned' WHERE borrow_id = @new_borrow;

SELECT borrow_id, quantity, return_date, borrow_status FROM borrow_records WHERE borrow_id = @new_borrow;

UPDATE borrow_records SET borrow_status = 'Returned' WHERE borrow_id = @new_borrow;

SELECT equipment_id, equipment_name, total_quantity, available_quantity FROM equipment WHERE equipment_id = 3;
"""),
    ("15_transaction_rollback_output", "START TRANSACTION, ROLLBACK and COMMIT (08_transactions.sql)", """
SELECT available_quantity AS before_tx FROM equipment WHERE equipment_id = 15;

START TRANSACTION;
INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
VALUES (4, 15, CURDATE(), CURDATE() + INTERVAL 7 DAY, 5, 'Borrowed');
SELECT available_quantity AS inside_tx FROM equipment WHERE equipment_id = 15;
ROLLBACK;

SELECT available_quantity AS after_rollback FROM equipment WHERE equipment_id = 15;
"""),
]

PAGE = """<!doctype html><html><head><meta charset="utf-8"><style>
body {{ margin:0; background:#ffffff; }}
.term {{ display:inline-block; background:#0c0c0c; color:#d4d4d4; border-radius:8px; overflow:hidden;
        font-family:Consolas,'Cascadia Mono',monospace; font-size:14px; line-height:1.35; min-width:900px; }}
.bar {{ background:#2d2d30; color:#cccccc; font-family:'Segoe UI',Arial,sans-serif; font-size:13px; padding:7px 14px; }}
pre {{ margin:0; padding:12px 16px 16px 16px; white-space:pre; }}
.cmd {{ color:#4ec9b0; }} .err {{ color:#f48771; font-weight:bold; }}
</style></head><body><div class="term" id="term"><div class="bar">{title}</div><pre>{body}</pre></div></body></html>"""


# Whole-file runs: only the result tables are shown (no statement echo).
FILE_DEMOS = [
    ("16_sql_test_cases_output", "Automated database test cases (09_test_cases.sql)", "09_test_cases.sql"),
]


def run_mysql(sql: str, echo: bool = True) -> str:
    """Execute SQL with the real mysql client; return stdout+stderr in order."""
    load_dotenv(ROOT / ".env")
    password = os.getenv("DB_PASSWORD", "")
    verbosity = "-vvv" if echo else ""
    command = (f"mysql -uroot -p'{password}' -t {verbosity} --unbuffered --force "
               f"--default-character-set=utf8mb4 campus_lab_db 2>&1")
    result = subprocess.run(["docker", "exec", "-i", CONTAINER, "sh", "-c", command],
                            input=sql.strip() + "\n", capture_output=True, text=True, encoding="utf-8")
    lines = [ln for ln in result.stdout.splitlines()
             if "Using a password on the command line" not in ln and ln.strip() != "Bye"]
    return "\n".join(lines).rstrip() + "\n"


def to_html(text: str) -> str:
    out = []
    for line in html.escape(text).splitlines():
        if line.startswith("ERROR"):
            out.append(f'<span class="err">{line}</span>')
        else:
            out.append(line)
    return "\n".join(out)


def main():
    RAW.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")
        page = browser.new_page(device_scale_factor=1.5, viewport={"width": 1400, "height": 900})
        jobs = [(n, t, s, True) for n, t, s in DEMOS]
        jobs += [(n, t, (ROOT / "database" / f).read_text(encoding="utf-8"), False) for n, t, f in FILE_DEMOS]
        for name, title, sql, echo in jobs:
            console = run_mysql(sql, echo)
            if not echo:
                header_cmd = f"mysql> source database/{FILE_DEMOS[0][2]}\n"
                console = header_cmd + console
            header = "mysql> -- " + title + "\n"
            (RAW / f"{name}.txt").write_text(header + console, encoding="utf-8")
            body = f'<span class="cmd">{html.escape(header)}</span>' + to_html(console)
            bar = "MySQL 8.0 command-line client  -  docker exec -i campus-lab-mysql mysql campus_lab_db"
            page.set_content(PAGE.format(title=html.escape(bar), body=body))
            page.locator("#term").screenshot(path=str(OUT / f"{name}.png"))
            print(f"captured {name}")
        browser.close()


if __name__ == "__main__":
    main()
