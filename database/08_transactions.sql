-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 08: Transactions (START TRANSACTION, COMMIT, ROLLBACK, SAVEPOINT)
-- ---------------------------------------------------------------------
-- A transaction groups several SQL statements into ONE logical unit of
-- work that either completes entirely (COMMIT) or has no effect at all
-- (ROLLBACK). InnoDB also rolls back the changes made by triggers, so
-- the equipment stock is always restored together with the record.
--
-- This script is net-neutral: everything it borrows is returned again,
-- so the stock figures at the end equal those at the start.
-- =====================================================================

USE campus_lab_db;

-- Example data used below
SET @student_id   = (SELECT student_id FROM students WHERE roll_number = '24CSE033'); -- Sneha Kulkarni
SET @crimp_tool   = 3;   -- RJ45 Crimping Tool
SET @arduino      = 15;  -- Arduino Uno R3
SET @clamp_meter  = 12;  -- Clamp Meter (0 units available in sample data)

-- =====================================================================
-- Example 1: SAFE BORROWING TRANSACTION ending with COMMIT
-- =====================================================================
START TRANSACTION;

    -- Step 1: lock the equipment row and read the current stock.
    SELECT equipment_id, equipment_name, available_quantity AS available_before
    FROM equipment
    WHERE equipment_id = @crimp_tool
    FOR UPDATE;

    -- Step 2: create the borrow record (trigger validates and reduces stock).
    INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
    VALUES (@student_id, @crimp_tool, CURDATE(), CURDATE() + INTERVAL 7 DAY, 2, 'Borrowed');

    SET @example_borrow_id = LAST_INSERT_ID();

    -- Step 3: confirm the new stock inside the same transaction.
    SELECT equipment_name, available_quantity AS available_after
    FROM equipment
    WHERE equipment_id = @crimp_tool;

COMMIT;   -- make both changes (record + stock) permanent together

SELECT 'Example 1 committed' AS result, @example_borrow_id AS new_borrow_id;

-- =====================================================================
-- Example 2: ROLLBACK - the lab assistant cancels the issue
-- =====================================================================
START TRANSACTION;

    INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
    VALUES (@student_id, @crimp_tool, CURDATE(), CURDATE() + INTERVAL 7 DAY, 3, 'Borrowed');

    SELECT 'Inside transaction' AS moment, available_quantity
    FROM equipment WHERE equipment_id = @crimp_tool;          -- reduced by 3

ROLLBACK; -- undo the INSERT and the trigger's stock update

SELECT 'After ROLLBACK' AS moment, available_quantity
FROM equipment WHERE equipment_id = @crimp_tool;              -- back to previous value

-- =====================================================================
-- Example 3: SAVEPOINT - keep part of the work, undo the rest
-- =====================================================================
START TRANSACTION;

    -- Return the equipment borrowed in Example 1.
    UPDATE borrow_records
       SET borrow_status = 'Returned', return_date = CURDATE()
     WHERE borrow_id = @example_borrow_id;

    SAVEPOINT after_return;

    -- A second borrowing that we decide to undo.
    INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
    VALUES (@student_id, @crimp_tool, CURDATE(), CURDATE() + INTERVAL 7 DAY, 4, 'Borrowed');

    SELECT 'Before ROLLBACK TO SAVEPOINT' AS moment, available_quantity
    FROM equipment WHERE equipment_id = @crimp_tool;

    ROLLBACK TO SAVEPOINT after_return;  -- only the second borrowing is undone

    SELECT 'After ROLLBACK TO SAVEPOINT' AS moment, available_quantity
    FROM equipment WHERE equipment_id = @crimp_tool;

COMMIT;  -- the return is kept

-- =====================================================================
-- Example 4: Stored procedures with automatic ROLLBACK on error
-- =====================================================================
DROP PROCEDURE IF EXISTS sp_borrow_equipment;
DROP PROCEDURE IF EXISTS sp_return_equipment;
DROP PROCEDURE IF EXISTS sp_issue_lab_kit;

DELIMITER $$

-- Borrow one equipment item safely.
CREATE PROCEDURE sp_borrow_equipment(
    IN  p_student_id   INT,
    IN  p_equipment_id INT,
    IN  p_quantity     INT,
    IN  p_days         INT,
    OUT p_result       VARCHAR(255))
BEGIN
    DECLARE v_error VARCHAR(255);

    -- Any error inside the transaction jumps here: undo and report.
    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error = MESSAGE_TEXT;
        ROLLBACK;
        SET p_result = CONCAT('ROLLED BACK: ', v_error);
    END;

    START TRANSACTION;
        INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
        VALUES (p_student_id, p_equipment_id, CURDATE(), CURDATE() + INTERVAL p_days DAY, p_quantity, 'Borrowed');
    COMMIT;

    SET p_result = CONCAT('COMMITTED: borrow_id ', LAST_INSERT_ID());
END$$

-- Return one borrow record safely.
CREATE PROCEDURE sp_return_equipment(
    IN  p_borrow_id INT,
    OUT p_result    VARCHAR(255))
BEGIN
    DECLARE v_error  VARCHAR(255);
    DECLARE v_status VARCHAR(20) DEFAULT NULL;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error = MESSAGE_TEXT;
        ROLLBACK;
        SET p_result = CONCAT('ROLLED BACK: ', v_error);
    END;

    START TRANSACTION;
        SELECT borrow_status INTO v_status
          FROM borrow_records
         WHERE borrow_id = p_borrow_id
           FOR UPDATE;

        IF v_status IS NULL THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Borrow record not found.';
        ELSEIF v_status = 'Returned' THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'This equipment has already been returned.';
        END IF;

        UPDATE borrow_records
           SET borrow_status = 'Returned', return_date = CURDATE()
         WHERE borrow_id = p_borrow_id;
    COMMIT;

    SET p_result = CONCAT('COMMITTED: borrow_id ', p_borrow_id, ' returned');
END$$

-- Issue a two-item kit for a practical session: ALL OR NOTHING.
-- If the second item is not available, the first one is rolled back.
CREATE PROCEDURE sp_issue_lab_kit(
    IN  p_student_id INT,
    IN  p_item1      INT,
    IN  p_qty1       INT,
    IN  p_item2      INT,
    IN  p_qty2       INT,
    OUT p_result     VARCHAR(255))
BEGIN
    DECLARE v_error VARCHAR(255);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        GET DIAGNOSTICS CONDITION 1 v_error = MESSAGE_TEXT;
        ROLLBACK;
        SET p_result = CONCAT('ROLLED BACK (no item issued): ', v_error);
    END;

    START TRANSACTION;
        INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
        VALUES (p_student_id, p_item1, CURDATE(), CURDATE() + INTERVAL 7 DAY, p_qty1, 'Borrowed');

        INSERT INTO borrow_records (student_id, equipment_id, issue_date, due_date, quantity, borrow_status)
        VALUES (p_student_id, p_item2, CURDATE(), CURDATE() + INTERVAL 7 DAY, p_qty2, 'Borrowed');
    COMMIT;

    SET p_result = 'COMMITTED: both kit items issued';
END$$

DELIMITER ;

-- 4a. Successful borrowing through the procedure
SELECT available_quantity AS arduino_before FROM equipment WHERE equipment_id = @arduino;
CALL sp_borrow_equipment(@student_id, @arduino, 2, 7, @result);
SELECT @result AS procedure_result;
SELECT available_quantity AS arduino_after_borrow FROM equipment WHERE equipment_id = @arduino;

-- 4b. Failing borrowing (insufficient stock) - automatically rolled back
CALL sp_borrow_equipment(@student_id, @arduino, 500, 7, @result);
SELECT @result AS procedure_result;
SELECT available_quantity AS arduino_unchanged FROM equipment WHERE equipment_id = @arduino;

-- 4c. Atomic kit issue: Arduino is available, Clamp Meter is not.
--     The Arduino insert is rolled back together with the failed one.
SELECT COUNT(*) AS borrow_records_before FROM borrow_records;
CALL sp_issue_lab_kit(@student_id, @arduino, 1, @clamp_meter, 1, @result);
SELECT @result AS procedure_result;
SELECT COUNT(*) AS borrow_records_after FROM borrow_records;
SELECT available_quantity AS arduino_still FROM equipment WHERE equipment_id = @arduino;

-- 4d. Return through the procedure, then try returning it twice
SET @proc_borrow_id = (SELECT MAX(borrow_id) FROM borrow_records
                       WHERE student_id = @student_id AND equipment_id = @arduino
                         AND borrow_status = 'Borrowed');
CALL sp_return_equipment(@proc_borrow_id, @result);
SELECT @result AS procedure_result;
CALL sp_return_equipment(@proc_borrow_id, @result);
SELECT @result AS procedure_result;
SELECT available_quantity AS arduino_restored FROM equipment WHERE equipment_id = @arduino;
