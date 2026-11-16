-- =====================================================================
-- Campus Laboratory Equipment Management System
-- File 01: Create the database
-- ---------------------------------------------------------------------
-- WARNING: this script DROPS and recreates campus_lab_db so that the
-- project can always be rebuilt from a clean state. Run it only on a
-- development / demonstration server.
-- Target: MySQL 8.0 (tested on MySQL 8.0.46)
-- =====================================================================

DROP DATABASE IF EXISTS campus_lab_db;

CREATE DATABASE campus_lab_db
    CHARACTER SET utf8mb4;

USE campus_lab_db;

SELECT 'Database campus_lab_db created successfully' AS status;
