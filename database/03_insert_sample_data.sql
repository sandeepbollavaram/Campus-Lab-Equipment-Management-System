-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 03: Insert realistic sample data
-- ---------------------------------------------------------------------
-- * Dates are written relative to CURDATE() so that the demonstration
--   always contains a realistic mix of active, overdue and returned
--   borrowings, no matter on which day the project is evaluated.
-- * This file runs BEFORE the triggers are created (07_triggers.sql),
--   so available_quantity is entered already reduced by the units that
--   are currently on loan. The consistency check at the end of this
--   file proves that the stock figures match the borrow records.
-- * Names, e-mail addresses and phone numbers are fictitious.
-- =====================================================================

USE campus_lab_db;

-- ---------------------------------------------------------------------
-- Laboratories (4)
-- ---------------------------------------------------------------------
INSERT INTO laboratories (lab_id, lab_name, department, room_number) VALUES
(1, 'Computer Networks Lab',              'CSE', 'CSE-204'),
(2, 'Electronics and Microprocessor Lab', 'ECE', 'ECE-112'),
(3, 'Basic Electrical Engineering Lab',   'EEE', 'EEE-008'),
(4, 'IoT and Embedded Systems Lab',       'CSE', 'CSE-310');

-- ---------------------------------------------------------------------
-- Students (16)
-- ---------------------------------------------------------------------
INSERT INTO students (student_id, roll_number, student_name, department, year_of_study, email, phone) VALUES
( 1, '23CSE001', 'Aarav Sharma',      'CSE',  3, 'aarav.sharma@student.campus.edu',      '9876500001'),
( 2, '23CSE014', 'Ananya Iyer',       'CSE',  3, 'ananya.iyer@student.campus.edu',       '9876500002'),
( 3, '24CSE027', 'Rohan Verma',       'CSE',  2, 'rohan.verma@student.campus.edu',       '9876500003'),
( 4, '24CSE033', 'Sneha Kulkarni',    'CSE',  2, 'sneha.kulkarni@student.campus.edu',    '9876500004'),
( 5, '22ECE005', 'Karthik Raghavan',  'ECE',  4, 'karthik.raghavan@student.campus.edu',  '9876500005'),
( 6, '23ECE019', 'Divya Menon',       'ECE',  3, 'divya.menon@student.campus.edu',       '9876500006'),
( 7, '24ECE041', 'Vikram Singh',      'ECE',  2, 'vikram.singh@student.campus.edu',      '9876500007'),
( 8, '25ECE007', 'Meera Joshi',       'ECE',  1, 'meera.joshi@student.campus.edu',       '9876500008'),
( 9, '22EEE011', 'Harish Patil',      'EEE',  4, 'harish.patil@student.campus.edu',      '9876500009'),
(10, '23EEE022', 'Pooja Hegde',       'EEE',  3, 'pooja.hegde@student.campus.edu',       '9876500010'),
(11, '24EEE030', 'Nikhil Das',        'EEE',  2, 'nikhil.das@student.campus.edu',        '9876500011'),
(12, '23IT008',  'Fatima Khan',       'IT',   3, 'fatima.khan@student.campus.edu',       '9876500012'),
(13, '24IT016',  'Rahul Gupta',       'IT',   2, 'rahul.gupta@student.campus.edu',       '9876500013'),
(14, '25IT021',  'Lakshmi Prasad',    'IT',   1, 'lakshmi.prasad@student.campus.edu',    '9876500014'),
(15, '22MEC003', 'Siddharth Rao',     'MECH', 4, 'siddharth.rao@student.campus.edu',     '9876500015'),
(16, '25CSE045', 'Tanvi Desai',       'CSE',  1, 'tanvi.desai@student.campus.edu',       '9876500016');

-- ---------------------------------------------------------------------
-- Staff (6)
-- ---------------------------------------------------------------------
INSERT INTO staff (staff_id, staff_name, email, lab_id) VALUES
(1, 'Dr. Ramesh Kumar', 'ramesh.kumar@campus.edu', 1),
(2, 'Ms. Priya Nair',   'priya.nair@campus.edu',   1),
(3, 'Mr. Suresh Reddy', 'suresh.reddy@campus.edu', 2),
(4, 'Ms. Kavitha Rao',  'kavitha.rao@campus.edu',  3),
(5, 'Mr. Arjun Menon',  'arjun.menon@campus.edu',  4),
(6, 'Mr. Imran Shaikh', 'imran.shaikh@campus.edu', 2);

-- ---------------------------------------------------------------------
-- Equipment (19)
-- available_quantity = total_quantity - units currently on loan
-- ---------------------------------------------------------------------
INSERT INTO equipment (equipment_id, equipment_name, category, lab_id, total_quantity, available_quantity, equipment_status) VALUES
-- Computer Networks Lab
( 1, 'Cisco Catalyst 2960 Switch',      'Networking',             1,  6,  4, 'Active'),
( 2, 'Cisco 1941 Router',               'Networking',             1,  4,  4, 'Active'),
( 3, 'RJ45 Crimping Tool',              'Tools',                  1, 10, 10, 'Active'),
( 4, 'LAN Cable Tester',                'Testing Instruments',    1,  8,  8, 'Active'),
-- Electronics and Microprocessor Lab
( 5, 'Digital Storage Oscilloscope',    'Measuring Instruments',  2,  5,  4, 'Active'),
( 6, 'Function Generator',              'Signal Sources',         2,  6,  6, 'Active'),
( 7, 'Digital Multimeter',              'Measuring Instruments',  2, 15, 13, 'Active'),
( 8, '8085 Microprocessor Trainer Kit', 'Trainer Kits',           2,  8,  8, 'Active'),
( 9, 'Regulated DC Power Supply',       'Power Supplies',         2, 10, 10, 'Active'),
-- Basic Electrical Engineering Lab
(10, 'Analog Ammeter (0-10 A)',         'Measuring Instruments',  3, 12, 12, 'Active'),
(11, 'Analog Voltmeter (0-300 V)',      'Measuring Instruments',  3, 12, 12, 'Active'),
(12, 'Clamp Meter',                     'Measuring Instruments',  3,  4,  0, 'Active'),
(13, 'Rheostat (100 Ohm, 5 A)',         'Electrical Components',  3,  6,  6, 'Active'),
(14, 'Single Phase Variac',             'Power Supplies',         3,  3,  3, 'Under Maintenance'),
-- IoT and Embedded Systems Lab
(15, 'Arduino Uno R3',                  'Microcontroller Boards', 4, 20, 17, 'Active'),
(16, 'Raspberry Pi 4 Model B',          'Single Board Computers', 4, 10,  8, 'Active'),
(17, 'ESP32 Development Board',         'Microcontroller Boards', 4, 15, 13, 'Active'),
(18, 'Ultrasonic Sensor HC-SR04',       'Sensors',                4, 25, 25, 'Active'),
(19, 'Soldering Station',               'Tools',                  4,  5,  5, 'Active');

-- ---------------------------------------------------------------------
-- Borrow records (16): 8 currently borrowed (3 of them overdue)
-- and 8 returned (1 returned late).
-- ---------------------------------------------------------------------
INSERT INTO borrow_records (borrow_id, student_id, equipment_id, issue_date, due_date, return_date, quantity, borrow_status) VALUES
-- Currently borrowed
( 1,  1,  1, CURDATE() - INTERVAL  5 DAY, CURDATE() + INTERVAL 2 DAY, NULL, 2, 'Borrowed'),
( 2,  3, 15, CURDATE() - INTERVAL  3 DAY, CURDATE() + INTERVAL 4 DAY, NULL, 3, 'Borrowed'),
( 3,  5,  5, CURDATE() - INTERVAL 12 DAY, CURDATE() - INTERVAL 5 DAY, NULL, 1, 'Borrowed'),
( 4, 12, 16, CURDATE() - INTERVAL 10 DAY, CURDATE() - INTERVAL 3 DAY, NULL, 2, 'Borrowed'),
( 5, 10, 12, CURDATE() - INTERVAL  2 DAY, CURDATE() + INTERVAL 5 DAY, NULL, 2, 'Borrowed'),
( 6,  9, 12, CURDATE() - INTERVAL  1 DAY, CURDATE() + INTERVAL 6 DAY, NULL, 2, 'Borrowed'),
( 7,  7,  7, CURDATE() - INTERVAL  4 DAY, CURDATE() + INTERVAL 3 DAY, NULL, 2, 'Borrowed'),
( 8, 13, 17, CURDATE() - INTERVAL  8 DAY, CURDATE() - INTERVAL 1 DAY, NULL, 2, 'Borrowed'),
-- Returned
( 9,  2, 15, CURDATE() - INTERVAL 30 DAY, CURDATE() - INTERVAL 23 DAY, CURDATE() - INTERVAL 24 DAY, 2, 'Returned'),
(10,  4,  3, CURDATE() - INTERVAL 25 DAY, CURDATE() - INTERVAL 18 DAY, CURDATE() - INTERVAL 18 DAY, 1, 'Returned'),
(11,  6,  6, CURDATE() - INTERVAL 20 DAY, CURDATE() - INTERVAL 13 DAY, CURDATE() - INTERVAL 12 DAY, 1, 'Returned'),
(12,  1, 15, CURDATE() - INTERVAL 18 DAY, CURDATE() - INTERVAL 11 DAY, CURDATE() - INTERVAL 12 DAY, 1, 'Returned'),
(13, 11, 10, CURDATE() - INTERVAL 15 DAY, CURDATE() - INTERVAL  8 DAY, CURDATE() - INTERVAL  9 DAY, 3, 'Returned'),
(14, 14, 16, CURDATE() - INTERVAL 14 DAY, CURDATE() - INTERVAL  7 DAY, CURDATE() - INTERVAL  7 DAY, 1, 'Returned'),
(15,  3, 15, CURDATE() - INTERVAL 40 DAY, CURDATE() - INTERVAL 33 DAY, CURDATE() - INTERVAL 34 DAY, 2, 'Returned'),
(16,  8,  8, CURDATE() - INTERVAL  9 DAY, CURDATE() - INTERVAL  2 DAY, CURDATE() - INTERVAL  3 DAY, 1, 'Returned');

-- ---------------------------------------------------------------------
-- Maintenance records (7)
-- ---------------------------------------------------------------------
INSERT INTO maintenance (maintenance_id, equipment_id, staff_id, maintenance_date, description, maintenance_status) VALUES
(1, 14, 4, CURDATE() - INTERVAL  6 DAY, 'Carbon brush worn out - replacement part ordered',            'In Progress'),
(2,  5, 3, CURDATE() - INTERVAL 45 DAY, 'Annual calibration of vertical gain and timebase',            'Completed'),
(3,  1, 1, CURDATE() - INTERVAL 30 DAY, 'Firmware upgrade and port diagnostics on all units',          'Completed'),
(4, 19, 5, CURDATE() + INTERVAL  3 DAY, 'Replace worn soldering tips on two stations',                 'Scheduled'),
(5,  9, 6, CURDATE() - INTERVAL 20 DAY, 'Output voltage drift check and recalibration',                'Completed'),
(6, 16, 5, CURDATE() - INTERVAL 12 DAY, 'Re-imaged all SD cards with the latest Raspberry Pi OS',      'Completed'),
(7,  2, 2, CURDATE() - INTERVAL  1 DAY, 'Console port not responding on one router unit',             'In Progress');

-- ---------------------------------------------------------------------
-- Row counts
-- ---------------------------------------------------------------------
SELECT 'laboratories' AS table_name, COUNT(*) AS row_count FROM laboratories
UNION ALL SELECT 'students',       COUNT(*) FROM students
UNION ALL SELECT 'staff',          COUNT(*) FROM staff
UNION ALL SELECT 'equipment',      COUNT(*) FROM equipment
UNION ALL SELECT 'borrow_records', COUNT(*) FROM borrow_records
UNION ALL SELECT 'maintenance',    COUNT(*) FROM maintenance;

-- ---------------------------------------------------------------------
-- Consistency check: must return ZERO rows.
-- available_quantity must equal total_quantity minus the units that
-- are still on loan according to borrow_records.
-- ---------------------------------------------------------------------
SELECT e.equipment_id, e.equipment_name, e.total_quantity, e.available_quantity,
       COALESCE(SUM(b.quantity), 0) AS units_on_loan
FROM equipment e
LEFT JOIN borrow_records b
       ON b.equipment_id = e.equipment_id AND b.borrow_status = 'Borrowed'
GROUP BY e.equipment_id, e.equipment_name, e.total_quantity, e.available_quantity
HAVING e.available_quantity <> e.total_quantity - COALESCE(SUM(b.quantity), 0);
