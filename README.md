# Campus Laboratory Equipment Management System

**Design and Implementation of a Campus Laboratory Equipment Management System Using DBMS**
DBMS Mini Project - B.E. Computer Science and Engineering (Artificial Intelligence and Data Science)
Department of Computer Science and Engineering, Sri Chandrasekharendra Saraswathi Viswa Mahavidyalaya, Kanchipuram

| Team member | Register number |
|-------------|-----------------|
| Bollavram Sandeep Kumar | 11249A040 |
| B. Manobhiram | 11249A046 |
| K. Naresh | 11249A150 |

**Project guide:** Ms. Hema Poorani J, Assistant Professor, Department of Computer Science and Engineering

**Report:** [PDF](docs/report/Campus_Lab_Equipment_Management_System_Report.pdf) ·
[DOCX](docs/report/Campus_Lab_Equipment_Management_System_Report.docx)

A relational database (MySQL 8.0) plus a small Flask web application that manages laboratory
equipment, student borrowing, returns, laboratory inventory and maintenance records. Stock levels
are kept correct **by the database itself** through constraints and triggers.

---

## 1. Objectives

- Model the laboratory-equipment domain with an ER diagram and convert it to a relational schema.
- Normalise the schema to 3NF (the final relations also satisfy BCNF) to remove update, insertion and deletion anomalies.
- Enforce integrity with primary keys, foreign keys, UNIQUE and CHECK constraints.
- Use triggers so that available quantities update automatically and can never go negative or exceed the stock.
- Demonstrate queries, joins, aggregates, views and transactions on realistic data.
- Provide a simple web interface that makes every database operation visible during a demonstration.

## 2. Features

| Page | What it does |
|------|--------------|
| Dashboard | Live counts, recent borrowing activity, overdue equipment, laboratory inventory summary |
| Students | Add, search, view and delete students (deletion blocked by FK if the student has history) |
| Laboratories | View laboratories with stock totals; add laboratories and staff |
| Equipment | View all / available / unavailable equipment, add equipment, change status |
| Borrow | Issue equipment inside a transaction; the trigger rejects over-issuing |
| Return | Mark loans returned (stock restored exactly once); full borrowing history |
| Maintenance | Record maintenance work and update its status |
| Reports | Shows each report's SQL next to its live result (views, joins, aggregates) |

After every borrow or return the page shows the stock change, e.g.
*"Available quantity changed 10 → 7 (updated by trigger)."*

There is **no login** in this project, so there are no demo credentials.

## 3. Technologies

| Layer | Technology |
|-------|------------|
| Database | MySQL 8.0.46 (official `mysql:8.0` Docker image; a normal MySQL 8.0 install also works) |
| Backend | Python 3.12, Flask 3.1.3 |
| Connectivity | mysql-connector-python 26.10.0 (parameterised queries only) |
| Frontend | HTML, Jinja2 templates, Bootstrap 5.3.3 (stored locally, works offline) |
| Diagrams | Mermaid (editable `.mmd` source + rendered SVG/PNG) |
| Testing | pytest 9.2.0 + SQL test script |
| Report | python-docx + Microsoft Word (DOCX and PDF) |

## 4. Database Design

Six tables in database `campus_lab_db`:

| Table | Primary key | Foreign keys | Notes |
|-------|-------------|--------------|-------|
| `laboratories` | lab_id | - | lab_name and room_number UNIQUE |
| `students` | student_id | - | roll_number, email, phone UNIQUE; year 1-4 CHECK |
| `staff` | staff_id | lab_id → laboratories | email UNIQUE |
| `equipment` | equipment_id | lab_id → laboratories | 0 ≤ available ≤ total (CHECK); UNIQUE(name, lab) |
| `borrow_records` | borrow_id | student_id → students, equipment_id → equipment | quantity > 0; due ≥ issue; status ↔ return_date |
| `maintenance` | maintenance_id | equipment_id → equipment, staff_id → staff | |

- **4 views:** `available_equipment_view`, `student_borrowing_history`, `laboratory_inventory_summary`, `overdue_borrowings_view`
- **7 triggers:** stock decrease on borrow, increase on return (only on *Borrowed → Returned*, so never twice), insufficient-stock and invalid-quantity rejection, negative-quantity prevention, stock restore on deleting an open loan
- **3 stored procedures** (in `08_transactions.sql`): transaction-safe borrow, return, and all-or-nothing two-item "lab kit" issue
- "Overdue" is **derived** (`status = 'Borrowed' AND due_date < CURDATE()`), never stored

ER diagram: [docs/diagrams/er_diagram.png](docs/diagrams/er_diagram.png) (source: [er_diagram.mmd](docs/diagrams/er_diagram.mmd))

![ER diagram](docs/diagrams/er_diagram.png)

## 5. Folder Structure

```
Campus-Lab-Equipment-Management-System/
├── app/
│   ├── app.py                  Flask application (entry point)
│   ├── database.py             connection, queries, transactions, friendly errors
│   ├── routes/                 one blueprint per page + validation.py
│   ├── templates/              Jinja2 + Bootstrap pages
│   └── static/                 style.css, local Bootstrap files
├── database/                   01 … 09 SQL scripts (run in order)
├── docs/
│   ├── diagrams/               ER, architecture and flow diagrams (.mmd, .svg, .png)
│   ├── screenshots/            application and MySQL output screenshots
│   │   └── sql_output/         raw MySQL console text behind each SQL screenshot
│   └── report/                 DOCX + PDF report and build_report.py
├── scripts/
│   ├── setup_database.py       runs the SQL scripts from Python (handles DELIMITER)
│   ├── render_diagrams.py      Mermaid → SVG/PNG
│   ├── capture_sql_outputs.py  MySQL console screenshots
│   └── capture_app_screenshots.py  application screenshots
├── tests/                      pytest tests (use a separate campus_lab_test database)
├── requirements.txt            application + test packages
├── requirements-docs.txt       extra packages for screenshots / report
├── .env.example                database settings template
└── README.md
```

## 6. Installation (Windows 11, PowerShell)

Prerequisites: **Python 3.12** and either **Docker Desktop** or a local **MySQL 8.0** server.

```powershell
cd D:\Campus-Lab-Equipment-Management-System
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell refuses to run `Activate.ps1`, run this once in the same window and try again:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

### 6.1 Start MySQL 8.0

**Option A - Docker (used during development).** First time only:

```powershell
docker run -d --name campus-lab-mysql -p 127.0.0.1:3307:3306 `
  -e MYSQL_ROOT_PASSWORD=LabRoot@2026 `
  -v campus-lab-mysql-data:/var/lib/mysql `
  --restart unless-stopped mysql:8.0 --character-set-server=utf8mb4
```

On later days just make sure Docker Desktop is running, then: `docker start campus-lab-mysql`

**Option B - MySQL 8.0 installed on Windows.** Edit `.env` and set `DB_PORT=3306` and
`DB_PASSWORD=<your root password>`.

## 7. Database Setup

### SQL execution order

| Order | File | Purpose |
|-------|------|---------|
| 1 | `01_create_database.sql` | **Drops** and recreates `campus_lab_db` |
| 2 | `02_create_tables.sql` | Tables, keys, constraints |
| 3 | `03_insert_sample_data.sql` | 16 students, 4 labs, 6 staff, 19 equipment, 16 borrow records, 7 maintenance records |
| 4 | `04_basic_queries.sql` | 16 basic queries |
| 5 | `05_joins_and_aggregates.sql` | JOIN / GROUP BY / HAVING examples |
| 6 | `06_views.sql` | 4 views |
| 7 | `07_triggers.sql` | 7 triggers |
| 8 | `08_transactions.sql` | COMMIT / ROLLBACK / SAVEPOINT demos + procedures (leaves stock unchanged) |
| 9 | `09_test_cases.sql` | 25 test cases with expected outcomes (rolled back afterwards) |

**Easiest way (any MySQL server, uses `.env`):**

```powershell
python scripts\setup_database.py          # runs 01-07 and prints all results
python scripts\setup_database.py --all    # 01-07, then the 08 and 09 demonstrations
python scripts\setup_database.py --file database\05_joins_and_aggregates.sql
```

**With the MySQL command-line client in Docker:**

```powershell
Get-ChildItem database\0*.sql | Sort-Object Name | ForEach-Object {
    Write-Host "== $($_.Name)"
    Get-Content $_.FullName -Raw | docker exec -i campus-lab-mysql mysql -uroot -pLabRoot@2026 -t
}
```

**With a locally installed MySQL client:**

```powershell
mysql -u root -p -e "source database/01_create_database.sql"
mysql -u root -p -e "source database/02_create_tables.sql"
# ... continue in numerical order up to 09_test_cases.sql
```

To open an interactive MySQL prompt in Docker:
`docker exec -it campus-lab-mysql mysql -uroot -pLabRoot@2026 campus_lab_db`

## 8. Start the Application

```powershell
.\.venv\Scripts\Activate.ps1
python app\app.py
```

Open **http://127.0.0.1:5000** in a browser. Stop the server with `Ctrl + C`.

Suggested demonstration: Dashboard → Equipment (note RJ45 Crimping Tool 10/10) → Borrow 3 units
(message shows 10 → 7) → try to borrow 20 (trigger rejects it) → Equipment (7/10) → Return the loan
(7 → 10) → Students: try deleting student 23CSE001 (foreign key blocks it) → Reports.
Rebuild fresh data at any time with `python scripts\setup_database.py --quiet`.

## 9. Screenshots

All screenshots are genuine. Application screenshots were captured from the running app with
Chrome; SQL screenshots are the exact console text of the MySQL 8.0 client (saved in
`docs/screenshots/sql_output/*.txt`) rendered as images.

| # | File | Shows |
|---|------|-------|
| 1 | `01_dashboard.png` | Dashboard |
| 2 | `02_student_records.png` | Student records |
| 3 | `03_laboratory_records.png` | Laboratory records |
| 4 | `04_equipment_inventory.png` | Equipment inventory |
| 5 | `05_available_equipment.png` | Available equipment |
| 6 | `06a_borrow_form_filled.png`, `06b_borrow_success.png` | Borrowing operation (10 → 7) |
| 6c | `06c_borrow_rejected_by_trigger.png` | Over-issue rejected by trigger |
| 7 | `07a_return_list.png`, `07b_return_success.png` | Return operation (7 → 10) |
| 8 | `08_quantity_after_borrow.png` | Quantity after borrowing (7 / 10) |
| 9 | `09_quantity_after_return.png` | Quantity after returning (10 / 10) |
| 10 | `10_sql_join_output.png` | SQL JOIN output |
| 11 | `11_sql_aggregate_output.png` | Aggregate output |
| 12 | `12_sql_view_output.png`, `12b_view_output_in_app.png` | View output |
| 13 | `13_trigger_execution_output.png` | Trigger execution |
| 14 | `14_maintenance_records.png` | Maintenance records |
| 15 | `15_transaction_rollback_output.png` | Transaction rollback |
| 16 | `16_sql_test_cases_output.png` | SQL test cases (27/27 pass) |
| 17 | `17_borrowing_history.png` | Borrowing history |

## 10. Testing

```powershell
.\.venv\Scripts\Activate.ps1
python -m pytest
```

The tests build a **separate** database `campus_lab_test` from the same SQL scripts before every test,
so they never change the demonstration data. They cover database/table creation, sample data,
PK / FK / UNIQUE / CHECK constraints, borrowing, returning, insufficient stock, invalid quantities,
triggers, views, joins, transaction rollback, every application page and form validation
(50 tests; last run: 50 passed).

SQL-level tests: run `database\09_test_cases.sql` (e.g. `python scripts\setup_database.py --file database\09_test_cases.sql`).
It prints a PASS/FAIL table for 27 checks and rolls everything back.

## 11. Regenerating Diagrams, Screenshots and the Report (optional)

```powershell
python -m pip install -r requirements-docs.txt
python scripts\render_diagrams.py                 # needs internet (Mermaid from CDN) and Google Chrome
python scripts\setup_database.py --quiet
python scripts\capture_sql_outputs.py             # needs the Docker container
python scripts\setup_database.py --quiet
# start the app in a second window:  python app\app.py
python scripts\capture_app_screenshots.py
python docs\report\build_report.py                # needs Microsoft Word for the TOC and PDF export
```

Team, guide and university details are constants at the top of `docs/report/build_report.py`.
The title-page QR code (`docs/report/assets/github_qr.png`) points to this repository.

The password in `.env.example` is only for the local demonstration container, which listens on
`127.0.0.1` only. Use your own password for any other MySQL server.

## 12. Troubleshooting

| Problem | Fix |
|---------|-----|
| `Can't connect to MySQL server on '127.0.0.1:3307'` | Start Docker Desktop, then `docker start campus-lab-mysql` |
| Port 5000 already in use | Close the other program, or change the port at the bottom of `app/app.py` |
| `Access denied for user 'root'` | Check `DB_PASSWORD` / `DB_PORT` in `.env` |
| Pages load but show old data | Rebuild: `python scripts\setup_database.py --quiet` |
