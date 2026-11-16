-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 09: Database test cases with expected outcomes
-- ---------------------------------------------------------------------
-- How it works
--  * Three helper procedures run a SQL statement and record whether the
--    outcome matched the EXPECTED outcome (PASS / FAIL):
--        tc_expect_success(id, description, sql)
--        tc_expect_error  (id, description, sql, expected_error_text)
--        tc_check         (id, description, expected_value, actual_value)
--  * Test fixtures (a test lab, student and equipment) are created inside
--    a transaction, all tests run, the results are displayed and then
--    everything is ROLLED BACK, so the sample data is left unchanged.
--
--  ID    Test case                                       Expected outcome
--  ----  ----------------------------------------------  ---------------------------------------
--  TC01  Normal borrowing (2 of 5 units)                 Succeeds
--  TC02  Stock after borrowing                           available_quantity = 3
--  TC03  Borrow more than available (4 > 3)              Error: Insufficient stock
--  TC04  Stock after rejected borrowing                  available_quantity still 3
--  TC05  Borrow quantity 0                               Error: must be greater than zero
--  TC06  Borrow quantity -2                              Error: must be greater than zero
--  TC07  Borrow equipment that is Under Maintenance      Error: cannot be borrowed
--  TC08  Return the borrowed equipment                   Succeeds
--  TC09  Stock after returning                           available_quantity = 5
--  TC10  return_date filled automatically                return_date = CURDATE()
--  TC11  Update an already-returned record again         Succeeds
--  TC12  Stock after second update (no double count)     available_quantity still 5
--  TC13  Re-open a returned record                       Error: cannot be reopened
--  TC14  Borrow with a non-existent student (FK)         Error: foreign key constraint fails
--  TC15  Borrow a non-existent equipment id              Error: Equipment does not exist
--  TC16  Due date earlier than issue date                Error: chk_borrow_dates
--  TC17  Duplicate student e-mail (UNIQUE)               Error: Duplicate entry
--  TC18  Duplicate primary key (lab_id = 1)              Error: Duplicate entry
--  TC19  Year of study = 5 (CHECK)                       Error: chk_students_year
--  TC20  Delete a lab that still owns equipment (FK)     Error: foreign key constraint fails
--  TC21  Borrow exactly the remaining stock (5 of 5)     Succeeds, available_quantity = 0
--  TC22  Direct update making stock negative             Error: cannot be negative
--  TC23  Direct update making available > total          Error: cannot exceed total quantity
--  TC24  Increase an open loan beyond stock              Error: Insufficient stock
--  TC25  Delete an open loan                             Stock restored to 5
-- =====================================================================

USE campus_lab_db;

DROP PROCEDURE IF EXISTS tc_expect_success;
DROP PROCEDURE IF EXISTS tc_expect_error;
DROP PROCEDURE IF EXISTS tc_check;

DELIMITER $$

CREATE PROCEDURE tc_expect_success(IN p_id VARCHAR(5), IN p_case VARCHAR(120), IN p_sql TEXT)
BEGIN
    DECLARE v_error TEXT DEFAULT NULL;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error = MESSAGE_TEXT;
    END;

    SET @tc_sql = p_sql;
    PREPARE tc_stmt FROM @tc_sql;
    EXECUTE tc_stmt;
    DEALLOCATE PREPARE tc_stmt;

    INSERT INTO tc_results (test_id, test_case, expected, actual, result)
    VALUES (p_id, p_case, 'Succeeds',
            IFNULL(CONCAT('Error: ', v_error), 'Succeeded'),
            IF(v_error IS NULL, 'PASS', 'FAIL'));
END$$

CREATE PROCEDURE tc_expect_error(IN p_id VARCHAR(5), IN p_case VARCHAR(120),
                                 IN p_sql TEXT, IN p_expected VARCHAR(100))
BEGIN
    DECLARE v_error TEXT DEFAULT NULL;
    DECLARE CONTINUE HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error = MESSAGE_TEXT;
    END;

    SET @tc_sql = p_sql;
    PREPARE tc_stmt FROM @tc_sql;
    EXECUTE tc_stmt;
    DEALLOCATE PREPARE tc_stmt;

    INSERT INTO tc_results (test_id, test_case, expected, actual, result)
    VALUES (p_id, p_case, CONCAT('Error: ', p_expected),
            IFNULL(v_error, 'No error raised'),
            IF(v_error LIKE CONCAT('%', p_expected, '%'), 'PASS', 'FAIL'));
END$$

CREATE PROCEDURE tc_check(IN p_id VARCHAR(5), IN p_case VARCHAR(120),
                          IN p_expected VARCHAR(50), IN p_actual VARCHAR(50))
BEGIN
    INSERT INTO tc_results (test_id, test_case, expected, actual, result)
    VALUES (p_id, p_case, p_expected, IFNULL(p_actual, 'NULL'),
            IF(p_expected <=> p_actual, 'PASS', 'FAIL'));
END$$

DELIMITER ;

DROP TEMPORARY TABLE IF EXISTS tc_results;
CREATE TEMPORARY TABLE tc_results (
    test_id   VARCHAR(5),
    test_case VARCHAR(120),
    expected  VARCHAR(160),
    actual    VARCHAR(255),
    result    VARCHAR(4)
);

-- =====================================================================
START TRANSACTION;
-- =====================================================================

-- ----- Fixtures (rolled back at the end) ------------------------------
INSERT INTO laboratories (lab_name, department, room_number)
VALUES ('TEST Lab (rolled back)', 'CSE', 'TEST-01');
SET @t_lab = LAST_INSERT_ID();

INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone)
VALUES ('TEST001', 'Test Student', 'CSE', 2, 'test.student@student.campus.edu', '9000000000');
SET @t_student = LAST_INSERT_ID();

INSERT INTO equipment (equipment_name, category, lab_id, total_quantity, available_quantity, equipment_status)
VALUES ('Test Multimeter', 'Measuring Instruments', @t_lab, 5, 5, 'Active');
SET @t_eq = LAST_INSERT_ID();

INSERT INTO equipment (equipment_name, category, lab_id, total_quantity, available_quantity, equipment_status)
VALUES ('Test Variac', 'Power Supplies', @t_lab, 2, 2, 'Under Maintenance');
SET @t_eq_maint = LAST_INSERT_ID();

-- ----- Normal borrowing ------------------------------------------------
CALL tc_expect_success('TC01', 'Normal borrowing (2 of 5 units)',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, 2, ''Borrowed'')');
SET @t_borrow = (SELECT MAX(borrow_id) FROM borrow_records WHERE student_id = @t_student);

SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC02', 'Stock after borrowing (trigger reduced it)', '3', @v);

-- ----- Insufficient stock ----------------------------------------------
CALL tc_expect_error('TC03', 'Borrow more than available (4 > 3)',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, 4, ''Borrowed'')',
  'Insufficient stock');

SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC04', 'Stock unchanged after rejected borrowing', '3', @v);

-- ----- Invalid quantities ----------------------------------------------
CALL tc_expect_error('TC05', 'Borrow quantity 0',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, 0, ''Borrowed'')',
  'must be greater than zero');

CALL tc_expect_error('TC06', 'Borrow quantity -2',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, -2, ''Borrowed'')',
  'must be greater than zero');

CALL tc_expect_error('TC07', 'Borrow equipment that is Under Maintenance',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq_maint, CURDATE(), CURDATE() + INTERVAL 7 DAY, 1, ''Borrowed'')',
  'cannot be borrowed');

-- ----- Returning -------------------------------------------------------
CALL tc_expect_success('TC08', 'Return the borrowed equipment',
  'UPDATE borrow_records SET borrow_status = ''Returned'' WHERE borrow_id = @t_borrow');

SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC09', 'Stock after returning (trigger restored it)', '5', @v);

SET @v = (SELECT return_date FROM borrow_records WHERE borrow_id = @t_borrow);
SET @today = CAST(CURDATE() AS CHAR);
CALL tc_check('TC10', 'return_date filled automatically', @today, @v);

CALL tc_expect_success('TC11', 'Update an already-returned record again',
  'UPDATE borrow_records SET borrow_status = ''Returned'', return_date = CURDATE() WHERE borrow_id = @t_borrow');

SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC12', 'No duplicate stock increase on 2nd update', '5', @v);

CALL tc_expect_error('TC13', 'Re-open a returned record',
  'UPDATE borrow_records SET borrow_status = ''Borrowed'', return_date = NULL WHERE borrow_id = @t_borrow',
  'cannot be reopened');

-- ----- Keys and constraints --------------------------------------------
CALL tc_expect_error('TC14', 'Borrow with a non-existent student (FK)',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (999999, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, 1, ''Borrowed'')',
  'foreign key constraint fails');

CALL tc_expect_error('TC15', 'Borrow a non-existent equipment id',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, 999999, CURDATE(), CURDATE() + INTERVAL 7 DAY, 1, ''Borrowed'')',
  'Equipment does not exist');

CALL tc_expect_error('TC16', 'Due date earlier than issue date (CHECK)',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() - INTERVAL 1 DAY, 1, ''Borrowed'')',
  'chk_borrow_dates');

CALL tc_expect_error('TC17', 'Duplicate student e-mail (UNIQUE)',
  'INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone)
   VALUES (''TEST002'', ''Duplicate Email'', ''CSE'', 1, ''aarav.sharma@student.campus.edu'', ''9000000001'')',
  'Duplicate entry');

CALL tc_expect_error('TC18', 'Duplicate primary key (lab_id = 1)',
  'INSERT INTO laboratories (lab_id, lab_name, department, room_number)
   VALUES (1, ''Another Lab'', ''CSE'', ''TEST-02'')',
  'Duplicate entry');

CALL tc_expect_error('TC19', 'Year of study = 5 (CHECK)',
  'INSERT INTO students (roll_number, student_name, department, year_of_study, email, phone)
   VALUES (''TEST003'', ''Invalid Year'', ''CSE'', 5, ''invalid.year@student.campus.edu'', ''9000000002'')',
  'chk_students_year');

CALL tc_expect_error('TC20', 'Delete a lab that still owns equipment (FK)',
  'DELETE FROM laboratories WHERE lab_id = @t_lab',
  'foreign key constraint fails');

-- ----- Boundary and quantity protection ---------------------------------
CALL tc_expect_success('TC21', 'Borrow exactly the remaining stock (5 of 5)',
  'INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
   VALUES (@t_student, @t_eq, CURDATE(), CURDATE() + INTERVAL 7 DAY, 5, ''Borrowed'')');
SET @t_borrow2 = (SELECT MAX(borrow_id) FROM borrow_records WHERE student_id = @t_student);
SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC21b', 'Stock after borrowing all units', '0', @v);

CALL tc_expect_error('TC22', 'Direct update making stock negative',
  'UPDATE equipment SET available_quantity = available_quantity - 1 WHERE equipment_id = @t_eq',
  'cannot be negative');

CALL tc_expect_error('TC23', 'Direct update making available > total',
  'UPDATE equipment SET available_quantity = total_quantity + 1 WHERE equipment_id = @t_eq',
  'cannot exceed total quantity');

CALL tc_expect_error('TC24', 'Increase an open loan beyond stock (5 -> 6)',
  'UPDATE borrow_records SET quantity = 6 WHERE borrow_id = @t_borrow2',
  'Insufficient stock');

CALL tc_expect_success('TC25', 'Delete an open loan',
  'DELETE FROM borrow_records WHERE borrow_id = @t_borrow2');
SET @v = (SELECT available_quantity FROM equipment WHERE equipment_id = @t_eq);
CALL tc_check('TC25b', 'Stock restored after deleting open loan', '5', @v);

-- ----- Results ---------------------------------------------------------
-- (actual messages are shortened to 75 characters for readability)
SELECT test_id, test_case, expected, LEFT(actual, 75) AS actual, result FROM tc_results;

SELECT COUNT(*)                AS total_tests,
       SUM(result = 'PASS')    AS passed,
       SUM(result = 'FAIL')    AS failed
FROM tc_results;

-- =====================================================================
ROLLBACK;   -- remove every fixture and every change made by the tests
-- =====================================================================

SELECT COUNT(*) AS test_rows_left_after_rollback
FROM students WHERE roll_number = 'TEST001';

-- Stock consistency over the whole database: must return ZERO rows.
SELECT e.equipment_id, e.equipment_name, e.total_quantity, e.available_quantity,
       COALESCE(SUM(b.quantity), 0) AS units_on_loan
FROM equipment e
LEFT JOIN borrow_records b
       ON b.equipment_id = e.equipment_id AND b.borrow_status = 'Borrowed'
GROUP BY e.equipment_id, e.equipment_name, e.total_quantity, e.available_quantity
HAVING e.available_quantity <> e.total_quantity - COALESCE(SUM(b.quantity), 0);

DROP TEMPORARY TABLE IF EXISTS tc_results;
DROP PROCEDURE IF EXISTS tc_expect_success;
DROP PROCEDURE IF EXISTS tc_expect_error;
DROP PROCEDURE IF EXISTS tc_check;
