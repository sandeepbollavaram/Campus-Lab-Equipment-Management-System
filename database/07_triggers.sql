-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 07: Triggers
-- ---------------------------------------------------------------------
-- The triggers keep equipment.available_quantity consistent with the
-- borrow_records table automatically, so neither the web application
-- nor a user typing SQL can forget to update the stock.
--
--  Trigger                          Event                 Purpose
--  -------------------------------  --------------------  -----------------------------------------
--  trg_equipment_before_insert      BEFORE INSERT equip.  quantities >= 0, available <= total
--  trg_equipment_before_update      BEFORE UPDATE equip.  quantities can never become negative
--  trg_borrow_before_insert         BEFORE INSERT borrow  quantity > 0, item Active, enough stock
--  trg_borrow_after_insert          AFTER  INSERT borrow  reduce available_quantity
--  trg_borrow_before_update         BEFORE UPDATE borrow  validate status changes, set return_date
--  trg_borrow_after_update          AFTER  UPDATE borrow  restore stock on return (exactly once)
--  trg_borrow_after_delete          AFTER  DELETE borrow  restore stock if an open loan is deleted
--
-- Rule that prevents duplicate stock updates:
--   stock changes ONLY on the transition 'Borrowed' -> 'Returned'.
--   'Returned' -> 'Returned' changes nothing, and 'Returned' ->
--   'Borrowed' (re-opening a closed record) is rejected.
--
-- SQLSTATE '45000' = user-defined error. The statement that fired the
-- trigger is cancelled and every change it made is undone.
-- =====================================================================

USE campus_lab_db;

DROP TRIGGER IF EXISTS trg_equipment_before_insert;
DROP TRIGGER IF EXISTS trg_equipment_before_update;
DROP TRIGGER IF EXISTS trg_borrow_before_insert;
DROP TRIGGER IF EXISTS trg_borrow_after_insert;
DROP TRIGGER IF EXISTS trg_borrow_before_update;
DROP TRIGGER IF EXISTS trg_borrow_after_update;
DROP TRIGGER IF EXISTS trg_borrow_after_delete;

DELIMITER $$

-- ---------------------------------------------------------------------
-- 1. Equipment quantities must be valid when a new item is added.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_equipment_before_insert
BEFORE INSERT ON equipment
FOR EACH ROW
BEGIN
    IF NEW.total_quantity < 0 OR NEW.available_quantity < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Equipment quantities cannot be negative.';
    END IF;

    IF NEW.available_quantity > NEW.total_quantity THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Available quantity cannot exceed total quantity.';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 2. Prevent equipment quantities from becoming negative (or larger
--    than the total) through ANY update - manual or trigger-driven.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_equipment_before_update
BEFORE UPDATE ON equipment
FOR EACH ROW
BEGIN
    IF NEW.total_quantity < 0 OR NEW.available_quantity < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Equipment quantities cannot be negative.';
    END IF;

    IF NEW.available_quantity > NEW.total_quantity THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Available quantity cannot exceed total quantity.';
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 3. Prevent borrowing more equipment than is available.
--    The equipment row is locked (FOR UPDATE) so that two users cannot
--    borrow the last unit at the same moment.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_borrow_before_insert
BEFORE INSERT ON borrow_records
FOR EACH ROW
BEGIN
    DECLARE v_available INT DEFAULT NULL;
    DECLARE v_status    VARCHAR(20) DEFAULT NULL;
    DECLARE v_message   VARCHAR(255);

    IF NEW.quantity IS NULL OR NEW.quantity <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Borrow quantity must be greater than zero.';
    END IF;

    -- Only an open loan takes units off the shelf. Historical records
    -- inserted with status 'Returned' do not affect the stock.
    IF NEW.borrow_status = 'Borrowed' THEN
        SELECT available_quantity, equipment_status
          INTO v_available, v_status
          FROM equipment
         WHERE equipment_id = NEW.equipment_id
           FOR UPDATE;

        IF v_available IS NULL THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Equipment does not exist.';
        END IF;

        IF v_status <> 'Active' THEN
            SET v_message = CONCAT('Equipment cannot be borrowed because its status is ''', v_status, '''.');
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;
        END IF;

        IF NEW.quantity > v_available THEN
            SET v_message = CONCAT('Insufficient stock: requested ', NEW.quantity,
                                   ', available ', v_available, '.');
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;
        END IF;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 4. Reduce available quantity after a successful borrowing record.
--    AFTER INSERT runs only if the row passed every check/constraint.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_borrow_after_insert
AFTER INSERT ON borrow_records
FOR EACH ROW
BEGIN
    IF NEW.borrow_status = 'Borrowed' THEN
        UPDATE equipment
           SET available_quantity = available_quantity - NEW.quantity
         WHERE equipment_id = NEW.equipment_id;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 5. Validate changes to an existing borrow record.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_borrow_before_update
BEFORE UPDATE ON borrow_records
FOR EACH ROW
BEGIN
    DECLARE v_available INT DEFAULT NULL;
    DECLARE v_message   VARCHAR(255);

    IF NEW.student_id <> OLD.student_id OR NEW.equipment_id <> OLD.equipment_id THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Student or equipment of an existing borrow record cannot be changed.';
    END IF;

    IF NEW.quantity IS NULL OR NEW.quantity <= 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Borrow quantity must be greater than zero.';
    END IF;

    -- A closed record cannot be opened again (would double-count stock).
    IF OLD.borrow_status = 'Returned' AND NEW.borrow_status = 'Borrowed' THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'A returned record cannot be reopened. Create a new borrow record instead.';
    END IF;

    -- Quantity is frozen once the record is being / has been returned.
    IF NEW.borrow_status = 'Returned' AND NEW.quantity <> OLD.quantity THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Quantity cannot be changed on a returned record.';
    END IF;

    -- Returning: use the current date if the caller did not supply one.
    IF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Returned'
       AND NEW.return_date IS NULL THEN
        SET NEW.return_date = CURDATE();
    END IF;

    -- Increasing the quantity of an open loan needs extra stock.
    IF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Borrowed'
       AND NEW.quantity > OLD.quantity THEN
        SELECT available_quantity INTO v_available
          FROM equipment
         WHERE equipment_id = NEW.equipment_id
           FOR UPDATE;

        IF NEW.quantity - OLD.quantity > v_available THEN
            SET v_message = CONCAT('Insufficient stock: requested ', NEW.quantity - OLD.quantity,
                                   ' more, available ', v_available, '.');
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;
        END IF;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 6. Increase available quantity when equipment is returned.
--    Fires only on the Borrowed -> Returned transition, so updating an
--    already-returned record never adds the units back a second time.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_borrow_after_update
AFTER UPDATE ON borrow_records
FOR EACH ROW
BEGIN
    IF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Returned' THEN
        UPDATE equipment
           SET available_quantity = available_quantity + OLD.quantity
         WHERE equipment_id = NEW.equipment_id;
    ELSEIF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Borrowed'
           AND NEW.quantity <> OLD.quantity THEN
        UPDATE equipment
           SET available_quantity = available_quantity - (NEW.quantity - OLD.quantity)
         WHERE equipment_id = NEW.equipment_id;
    END IF;
END$$

-- ---------------------------------------------------------------------
-- 7. If an open loan is deleted (e.g. entered by mistake), put the
--    units back on the shelf.
-- ---------------------------------------------------------------------
CREATE TRIGGER trg_borrow_after_delete
AFTER DELETE ON borrow_records
FOR EACH ROW
BEGIN
    IF OLD.borrow_status = 'Borrowed' THEN
        UPDATE equipment
           SET available_quantity = available_quantity + OLD.quantity
         WHERE equipment_id = OLD.equipment_id;
    END IF;
END$$

DELIMITER ;

SELECT trigger_name, event_manipulation AS event, action_timing AS timing,
       event_object_table AS table_name
FROM information_schema.triggers
WHERE trigger_schema = 'campus_lab_db'
ORDER BY event_object_table, action_timing, event_manipulation;
