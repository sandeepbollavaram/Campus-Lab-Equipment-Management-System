-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 05: JOINs and aggregate queries
-- Demonstrates INNER JOIN, LEFT JOIN, GROUP BY, HAVING, ORDER BY,
-- COUNT, SUM, AVG, MAX and a sub-query.
-- =====================================================================

USE campus_lab_db;

-- J1. INNER JOIN (4 tables): every borrow record with student,
--     equipment and laboratory details.
SELECT b.borrow_id, s.student_name, e.equipment_name, l.lab_name,
       b.quantity, b.issue_date, b.borrow_status
FROM borrow_records b
INNER JOIN students     s ON s.student_id   = b.student_id
INNER JOIN equipment    e ON e.equipment_id = b.equipment_id
INNER JOIN laboratories l ON l.lab_id       = e.lab_id
ORDER BY b.borrow_id;

-- J2. LEFT JOIN: all students, including those who have NEVER borrowed
--     anything (their borrow columns are NULL / zero).
SELECT s.roll_number, s.student_name,
       COUNT(b.borrow_id)          AS borrow_count,
       COALESCE(SUM(b.quantity),0) AS units_borrowed
FROM students s
LEFT JOIN borrow_records b ON b.student_id = s.student_id
GROUP BY s.student_id, s.roll_number, s.student_name
ORDER BY borrow_count DESC, s.roll_number;

-- J3. LEFT JOIN + IS NULL: equipment that has never been borrowed.
SELECT e.equipment_id, e.equipment_name, e.category
FROM equipment e
LEFT JOIN borrow_records b ON b.equipment_id = e.equipment_id
WHERE b.borrow_id IS NULL
ORDER BY e.equipment_id;

-- J4. GROUP BY + SUM: stock position of each laboratory.
SELECT l.lab_name,
       COUNT(e.equipment_id)                        AS equipment_types,
       SUM(e.total_quantity)                        AS total_units,
       SUM(e.available_quantity)                    AS available_units,
       SUM(e.total_quantity - e.available_quantity) AS units_on_loan
FROM laboratories l
LEFT JOIN equipment e ON e.lab_id = l.lab_id
GROUP BY l.lab_id, l.lab_name
ORDER BY total_units DESC;

-- J5. GROUP BY + HAVING: categories that hold more than 20 units.
SELECT category, COUNT(*) AS equipment_types, SUM(total_quantity) AS total_units
FROM equipment
GROUP BY category
HAVING SUM(total_quantity) > 20
ORDER BY total_units DESC;

-- J6. GROUP BY + HAVING: students who have borrowed more than once.
SELECT s.roll_number, s.student_name, COUNT(*) AS times_borrowed
FROM borrow_records b
INNER JOIN students s ON s.student_id = b.student_id
GROUP BY s.student_id, s.roll_number, s.student_name
HAVING COUNT(*) > 1
ORDER BY times_borrowed DESC;

-- J7. Department-wise borrowing activity (COUNT, SUM, AVG).
SELECT s.department,
       COUNT(b.borrow_id)        AS borrow_transactions,
       SUM(b.quantity)           AS units_borrowed,
       ROUND(AVG(b.quantity), 2) AS avg_units_per_borrow
FROM students s
INNER JOIN borrow_records b ON b.student_id = s.student_id
GROUP BY s.department
ORDER BY units_borrowed DESC;

-- J8. Maintenance workload per staff member (LEFT JOIN keeps staff
--     who have no maintenance records).
SELECT st.staff_name, l.lab_name,
       COUNT(m.maintenance_id) AS maintenance_jobs,
       SUM(CASE WHEN m.maintenance_status = 'Completed' THEN 1 ELSE 0 END) AS completed_jobs
FROM staff st
INNER JOIN laboratories l ON l.lab_id = st.lab_id
LEFT JOIN maintenance m   ON m.staff_id = st.staff_id
GROUP BY st.staff_id, st.staff_name, l.lab_name
ORDER BY maintenance_jobs DESC, st.staff_name;

-- J9. Utilisation percentage of each equipment item currently on loan.
SELECT e.equipment_name, e.total_quantity, e.available_quantity,
       ROUND(100 * (e.total_quantity - e.available_quantity) / e.total_quantity, 1)
           AS utilisation_percent
FROM equipment e
WHERE e.total_quantity > e.available_quantity
ORDER BY utilisation_percent DESC;

-- J10. Sub-query: equipment whose stock is below the average
--      available quantity of all equipment.
SELECT equipment_name, available_quantity
FROM equipment
WHERE available_quantity < (SELECT AVG(available_quantity) FROM equipment)
ORDER BY available_quantity;

-- J11. MAX with GROUP BY: most recent borrowing date per laboratory.
SELECT l.lab_name, MAX(b.issue_date) AS last_borrowed_on, COUNT(b.borrow_id) AS borrow_count
FROM laboratories l
LEFT JOIN equipment e      ON e.lab_id       = l.lab_id
LEFT JOIN borrow_records b ON b.equipment_id = e.equipment_id
GROUP BY l.lab_id, l.lab_name
ORDER BY borrow_count DESC;
