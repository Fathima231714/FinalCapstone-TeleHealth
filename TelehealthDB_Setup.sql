
USE TelehealthDB;
GO

-- Check all tables
SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;
GO

-- Check table count
SELECT COUNT(*) AS TotalTables
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE';
GO

USE TelehealthDB;
GO

SELECT 'Patient' AS TableName, COUNT(*) AS TotalRecords
FROM Patient

UNION ALL

SELECT 'Doctor', COUNT(*) FROM Doctor

UNION ALL

SELECT 'Speciality', COUNT(*) FROM Speciality

UNION ALL

SELECT 'DoctorSpeciality', COUNT(*) FROM DoctorSpeciality

UNION ALL

SELECT 'Medicine', COUNT(*) FROM Medicine

UNION ALL

SELECT 'PatientAllergy', COUNT(*) FROM PatientAllergy

UNION ALL

SELECT 'Appointment', COUNT(*) FROM Appointment

UNION ALL

SELECT 'Prescription', COUNT(*) FROM Prescription

UNION ALL

SELECT 'PrescriptionMedicine', COUNT(*) FROM PrescriptionMedicine

UNION ALL

SELECT 'Invoice', COUNT(*) FROM Invoice;
GO

USE TelehealthDB;
GO

SELECT
    TABLE_NAME
FROM INFORMATION_SCHEMA.VIEWS
WHERE TABLE_NAME = 'vw_AppointmentReport';
GO

SELECT *
FROM vw_AppointmentReport;
GO

USE TelehealthDB;
GO

-- Primary keys
SELECT
    TABLE_NAME,
    CONSTRAINT_NAME
FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
WHERE CONSTRAINT_TYPE = 'PRIMARY KEY'
ORDER BY TABLE_NAME;

-- Foreign keys
SELECT
    OBJECT_NAME(parent_object_id) AS TableName,
    name AS ForeignKeyName,
    is_disabled,
    is_not_trusted
FROM sys.foreign_keys
ORDER BY TableName;

-- Check constraints
SELECT
    OBJECT_NAME(parent_object_id) AS TableName,
    name AS CheckConstraintName,
    is_disabled
FROM sys.check_constraints
ORDER BY TableName;

-- Indexes
SELECT
    OBJECT_NAME(object_id) AS TableName,
    name AS IndexName
FROM sys.indexes
WHERE index_id > 0
AND name IS NOT NULL
ORDER BY TableName;
GO