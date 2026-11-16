-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 02: Create tables, keys and integrity constraints
-- ---------------------------------------------------------------------
-- Creation order follows the foreign-key dependencies:
--   laboratories -> students -> staff -> equipment
--   -> borrow_records -> maintenance
-- All tables use the InnoDB engine (transactions + foreign keys).
-- =====================================================================

USE campus_lab_db;

-- ---------------------------------------------------------------------
-- Table 1: laboratories
-- One row per physical laboratory on campus.
-- Candidate keys: lab_id (primary), lab_name, room_number
-- ---------------------------------------------------------------------
CREATE TABLE laboratories (
    lab_id       INT          NOT NULL AUTO_INCREMENT,
    lab_name     VARCHAR(100) NOT NULL,
    department   VARCHAR(10)  NOT NULL,
    room_number  VARCHAR(10)  NOT NULL,
    CONSTRAINT pk_laboratories      PRIMARY KEY (lab_id),
    CONSTRAINT uq_laboratories_name UNIQUE (lab_name),
    CONSTRAINT uq_laboratories_room UNIQUE (room_number)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Table 2: students
-- student_id is a surrogate key; roll_number, email and phone are
-- alternate (candidate) keys enforced with UNIQUE constraints.
-- ---------------------------------------------------------------------
CREATE TABLE students (
    student_id     INT          NOT NULL AUTO_INCREMENT,
    roll_number    VARCHAR(15)  NOT NULL,
    student_name   VARCHAR(100) NOT NULL,
    department     VARCHAR(10)  NOT NULL,
    year_of_study  TINYINT      NOT NULL,
    email          VARCHAR(100) NOT NULL,
    phone          CHAR(10)     NOT NULL,
    CONSTRAINT pk_students        PRIMARY KEY (student_id),
    CONSTRAINT uq_students_roll   UNIQUE (roll_number),
    CONSTRAINT uq_students_email  UNIQUE (email),
    CONSTRAINT uq_students_phone  UNIQUE (phone),
    CONSTRAINT chk_students_year  CHECK (year_of_study BETWEEN 1 AND 4),
    CONSTRAINT chk_students_phone CHECK (phone REGEXP '^[0-9]{10}$'),
    CONSTRAINT chk_students_email CHECK (email LIKE '%_@_%._%')
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Table 3: staff
-- Each staff member is in charge of exactly one laboratory.
-- A laboratory may have many staff members (1 : N).
-- ---------------------------------------------------------------------
CREATE TABLE staff (
    staff_id    INT          NOT NULL AUTO_INCREMENT,
    staff_name  VARCHAR(100) NOT NULL,
    email       VARCHAR(100) NOT NULL,
    lab_id      INT          NOT NULL,
    CONSTRAINT pk_staff        PRIMARY KEY (staff_id),
    CONSTRAINT uq_staff_email  UNIQUE (email),
    CONSTRAINT fk_staff_lab    FOREIGN KEY (lab_id)
        REFERENCES laboratories (lab_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Table 4: equipment
-- One row per equipment *type* held by a laboratory, with its stock.
--   total_quantity     : units owned by the laboratory
--   available_quantity : units currently on the shelf (not on loan)
--   equipment_status   : operational condition of the item type
-- available_quantity is maintained automatically by the triggers in
-- 07_triggers.sql whenever a borrow record is inserted or returned.
-- ---------------------------------------------------------------------
CREATE TABLE equipment (
    equipment_id        INT          NOT NULL AUTO_INCREMENT,
    equipment_name      VARCHAR(100) NOT NULL,
    category            VARCHAR(50)  NOT NULL,
    lab_id              INT          NOT NULL,
    total_quantity      INT          NOT NULL,
    available_quantity  INT          NOT NULL,
    equipment_status    ENUM('Active', 'Under Maintenance', 'Retired')
                                     NOT NULL DEFAULT 'Active',
    CONSTRAINT pk_equipment            PRIMARY KEY (equipment_id),
    CONSTRAINT uq_equipment_name_lab   UNIQUE (equipment_name, lab_id),
    CONSTRAINT fk_equipment_lab        FOREIGN KEY (lab_id)
        REFERENCES laboratories (lab_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_equipment_total     CHECK (total_quantity >= 0),
    CONSTRAINT chk_equipment_available CHECK (available_quantity >= 0),
    CONSTRAINT chk_equipment_stock     CHECK (available_quantity <= total_quantity)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------
-- Table 5: borrow_records
-- Associative entity between students and equipment (M : N).
-- borrow_status stores only facts that cannot be derived:
--   'Borrowed' (units still with the student) or 'Returned'.
-- "Overdue" is NOT stored: it is derived as
--   borrow_status = 'Borrowed' AND due_date < CURRENT_DATE
-- ---------------------------------------------------------------------
CREATE TABLE borrow_records (
    borrow_id      INT  NOT NULL AUTO_INCREMENT,
    student_id     INT  NOT NULL,
    equipment_id   INT  NOT NULL,
    issue_date     DATE NOT NULL,
    due_date       DATE NOT NULL,
    return_date    DATE NULL,
    quantity       INT  NOT NULL,
    borrow_status  ENUM('Borrowed', 'Returned') NOT NULL DEFAULT 'Borrowed',
    CONSTRAINT pk_borrow_records   PRIMARY KEY (borrow_id),
    CONSTRAINT fk_borrow_student   FOREIGN KEY (student_id)
        REFERENCES students (student_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_borrow_equipment FOREIGN KEY (equipment_id)
        REFERENCES equipment (equipment_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_borrow_quantity CHECK (quantity > 0),
    CONSTRAINT chk_borrow_dates    CHECK (due_date >= issue_date),
    CONSTRAINT chk_borrow_return   CHECK (return_date IS NULL OR return_date >= issue_date),
    CONSTRAINT chk_borrow_status   CHECK (
        (borrow_status = 'Borrowed' AND return_date IS NULL) OR
        (borrow_status = 'Returned' AND return_date IS NOT NULL)
    )
) ENGINE = InnoDB;

CREATE INDEX idx_borrow_status_due ON borrow_records (borrow_status, due_date);

-- ---------------------------------------------------------------------
-- Table 6: maintenance
-- Service / repair history. One equipment item has many maintenance
-- records; one staff member performs many maintenance records.
-- ---------------------------------------------------------------------
CREATE TABLE maintenance (
    maintenance_id      INT          NOT NULL AUTO_INCREMENT,
    equipment_id        INT          NOT NULL,
    staff_id            INT          NOT NULL,
    maintenance_date    DATE         NOT NULL,
    description         VARCHAR(255) NOT NULL,
    maintenance_status  ENUM('Scheduled', 'In Progress', 'Completed')
                                     NOT NULL DEFAULT 'Scheduled',
    CONSTRAINT pk_maintenance           PRIMARY KEY (maintenance_id),
    CONSTRAINT fk_maintenance_equipment FOREIGN KEY (equipment_id)
        REFERENCES equipment (equipment_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_maintenance_staff     FOREIGN KEY (staff_id)
        REFERENCES staff (staff_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
) ENGINE = InnoDB;

SHOW TABLES;
