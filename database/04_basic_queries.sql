-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 04: Basic queries (Q1 - Q16)
-- =====================================================================

USE campus_lab_db;

-- Q1. Display all students
SELECT student_id, roll_number, student_name, department, year_of_study, email, phone
FROM students
ORDER BY student_id;

-- Q2. Display all laboratories
SELECT lab_id, lab_name, department, room_number
FROM laboratories
ORDER BY lab_id;

-- Q3. Display all equipment
SELECT equipment_id, equipment_name, category, lab_id,
       total_quantity, available_quantity, equipment_status
FROM equipment
ORDER BY equipment_id;

-- Q4. Find available equipment
--     (operational and at least one unit on the shelf)
SELECT equipment_id, equipment_name, category, available_quantity
FROM equipment
WHERE equipment_status = 'Active'
  AND available_quantity > 0
ORDER BY equipment_name;

-- Q5. Find unavailable equipment
--     (no units left on the shelf, or not operational)
SELECT equipment_id, equipment_name, available_quantity, equipment_status,
       CASE
           WHEN equipment_status <> 'Active' THEN equipment_status
           ELSE 'Out of stock (all units on loan)'
       END AS reason
FROM equipment
WHERE available_quantity = 0
   OR equipment_status <> 'Active';

-- Q6. Display students who have borrowed equipment (at least once)
SELECT DISTINCT s.roll_number, s.student_name, s.department
FROM students s
JOIN borrow_records b ON b.student_id = s.student_id
ORDER BY s.roll_number;

-- Q7. Display equipment borrowed by a particular student (roll 23CSE001)
SELECT s.student_name, e.equipment_name, b.quantity,
       b.issue_date, b.due_date, b.return_date, b.borrow_status
FROM borrow_records b
JOIN students  s ON s.student_id   = b.student_id
JOIN equipment e ON e.equipment_id = b.equipment_id
WHERE s.roll_number = '23CSE001'
ORDER BY b.issue_date;

-- Q8. Display overdue equipment
--     (still borrowed and the due date has passed)
SELECT b.borrow_id, s.roll_number, s.student_name, e.equipment_name,
       b.quantity, b.due_date,
       DATEDIFF(CURDATE(), b.due_date) AS days_overdue
FROM borrow_records b
JOIN students  s ON s.student_id   = b.student_id
JOIN equipment e ON e.equipment_id = b.equipment_id
WHERE b.borrow_status = 'Borrowed'
  AND b.due_date < CURDATE()
ORDER BY days_overdue DESC;

-- Q9. Count equipment by category
SELECT category,
       COUNT(*)            AS equipment_types,
       SUM(total_quantity) AS total_units
FROM equipment
GROUP BY category
ORDER BY equipment_types DESC, category;

-- Q10. Count students by department
SELECT department, COUNT(*) AS number_of_students
FROM students
GROUP BY department
ORDER BY number_of_students DESC;

-- Q11. Display borrowing history (all records, newest first)
SELECT b.borrow_id, s.student_name, e.equipment_name, b.quantity,
       b.issue_date, b.due_date, b.return_date, b.borrow_status
FROM borrow_records b
JOIN students  s ON s.student_id   = b.student_id
JOIN equipment e ON e.equipment_id = b.equipment_id
ORDER BY b.issue_date DESC, b.borrow_id DESC;

-- Q12. Display equipment maintenance history
SELECT m.maintenance_id, e.equipment_name, st.staff_name,
       m.maintenance_date, m.description, m.maintenance_status
FROM maintenance m
JOIN equipment e ON e.equipment_id = m.equipment_id
JOIN staff    st ON st.staff_id    = m.staff_id
ORDER BY m.maintenance_date DESC;

-- Q13. Find the most frequently borrowed equipment
SELECT e.equipment_name,
       COUNT(b.borrow_id) AS times_borrowed,
       SUM(b.quantity)    AS total_units_borrowed
FROM equipment e
JOIN borrow_records b ON b.equipment_id = e.equipment_id
GROUP BY e.equipment_id, e.equipment_name
ORDER BY times_borrowed DESC, total_units_borrowed DESC
LIMIT 5;

-- Q14. Display equipment available in each laboratory
SELECT l.lab_name, e.equipment_name, e.available_quantity, e.total_quantity
FROM laboratories l
JOIN equipment e ON e.lab_id = l.lab_id
WHERE e.equipment_status = 'Active'
  AND e.available_quantity > 0
ORDER BY l.lab_name, e.equipment_name;

-- Q15. Display the total number of active borrow records
SELECT COUNT(*)      AS active_borrow_records,
       SUM(quantity) AS units_on_loan
FROM borrow_records
WHERE borrow_status = 'Borrowed';

-- Q16. Staff members and the laboratory they manage
SELECT st.staff_id, st.staff_name, st.email, l.lab_name
FROM staff st
JOIN laboratories l ON l.lab_id = st.lab_id
ORDER BY l.lab_name, st.staff_name;
