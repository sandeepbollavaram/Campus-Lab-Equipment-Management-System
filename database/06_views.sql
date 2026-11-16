-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 06: Views
-- A view is a stored, named SELECT query. It hides join logic from the
-- application and from report users, and always shows current data.
-- =====================================================================

USE campus_lab_db;

-- ---------------------------------------------------------------------
-- View 1: available_equipment_view
-- Equipment that can be issued right now: operational ('Active') and
-- at least one unit on the shelf.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW available_equipment_view AS
SELECT e.equipment_id,
       e.equipment_name,
       e.category,
       l.lab_name,
       l.room_number,
       e.available_quantity,
       e.total_quantity
FROM equipment e
INNER JOIN laboratories l ON l.lab_id = e.lab_id
WHERE e.equipment_status = 'Active'
  AND e.available_quantity > 0;

-- ---------------------------------------------------------------------
-- View 2: student_borrowing_history
-- Complete borrowing history with a derived, human-readable state.
-- 'Overdue' and 'Returned Late' are calculated, never stored.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW student_borrowing_history AS
SELECT b.borrow_id,
       s.student_id,
       s.roll_number,
       s.student_name,
       s.department,
       e.equipment_id,
       e.equipment_name,
       l.lab_name,
       b.quantity,
       b.issue_date,
       b.due_date,
       b.return_date,
       b.borrow_status,
       CASE
           WHEN b.borrow_status = 'Returned' AND b.return_date > b.due_date THEN 'Returned Late'
           WHEN b.borrow_status = 'Returned'                                THEN 'Returned'
           WHEN b.due_date < CURDATE()                                      THEN 'Overdue'
           ELSE 'On Loan'
       END AS current_state,
       CASE
           WHEN b.borrow_status = 'Borrowed' AND b.due_date < CURDATE()
               THEN DATEDIFF(CURDATE(), b.due_date)
           ELSE 0
       END AS days_overdue
FROM borrow_records b
INNER JOIN students     s ON s.student_id   = b.student_id
INNER JOIN equipment    e ON e.equipment_id = b.equipment_id
INNER JOIN laboratories l ON l.lab_id       = e.lab_id;

-- ---------------------------------------------------------------------
-- View 3: laboratory_inventory_summary
-- One row per laboratory with stock totals and staff strength.
-- A correlated sub-query is used for staff_count so that joining staff
-- does not multiply the equipment rows (avoids double counting).
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW laboratory_inventory_summary AS
SELECT l.lab_id,
       l.lab_name,
       l.department,
       l.room_number,
       COUNT(e.equipment_id)                                    AS equipment_types,
       COALESCE(SUM(e.total_quantity), 0)                       AS total_units,
       COALESCE(SUM(e.available_quantity), 0)                   AS available_units,
       COALESCE(SUM(e.total_quantity - e.available_quantity), 0) AS units_on_loan,
       (SELECT COUNT(*) FROM staff st WHERE st.lab_id = l.lab_id) AS staff_count
FROM laboratories l
LEFT JOIN equipment e ON e.lab_id = l.lab_id
GROUP BY l.lab_id, l.lab_name, l.department, l.room_number;

-- ---------------------------------------------------------------------
-- View 4: overdue_borrowings_view
-- Students who must be followed up: still holding equipment after the
-- due date. Includes contact details for the lab staff.
-- ---------------------------------------------------------------------
CREATE OR REPLACE VIEW overdue_borrowings_view AS
SELECT b.borrow_id,
       s.roll_number,
       s.student_name,
       s.email,
       s.phone,
       e.equipment_name,
       b.quantity,
       b.issue_date,
       b.due_date,
       DATEDIFF(CURDATE(), b.due_date) AS days_overdue
FROM borrow_records b
INNER JOIN students  s ON s.student_id   = b.student_id
INNER JOIN equipment e ON e.equipment_id = b.equipment_id
WHERE b.borrow_status = 'Borrowed'
  AND b.due_date < CURDATE();

-- ---------------------------------------------------------------------
-- Using the views
-- ---------------------------------------------------------------------
SELECT * FROM available_equipment_view ORDER BY lab_name, equipment_name;

SELECT borrow_id, roll_number, student_name, equipment_name, quantity,
       issue_date, due_date, return_date, current_state, days_overdue
FROM student_borrowing_history
ORDER BY borrow_id;

SELECT * FROM laboratory_inventory_summary ORDER BY lab_id;

SELECT * FROM overdue_borrowings_view ORDER BY days_overdue DESC;
