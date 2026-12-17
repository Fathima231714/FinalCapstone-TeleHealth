
-- =====================================================
-- TELEHEALTH APPOINTMENT AND E-PRESCRIPTION PLATFORM
-- REPORTS, VIEW AND TRANSACTION
-- File: TelehealthDB_Reports_Transactions.sql
-- =====================================================

USE TelehealthDB;
GO

-- =====================================================
-- 1. CREATE APPOINTMENT REPORT VIEW
-- =====================================================

CREATE OR ALTER VIEW vw_AppointmentReport
AS
SELECT
    A.AppointmentID,
    P.FirstName + ' ' + P.LastName AS PatientName,
    D.FirstName + ' ' + D.LastName AS DoctorName,
    S.SpecialityName,
    A.AppointmentDateTime,
    A.Status,
    A.AppointmentType
FROM Appointment A
INNER JOIN Patient P
    ON A.PatientID = P.PatientID
INNER JOIN Doctor D
    ON A.DoctorID = D.DoctorID
INNER JOIN Speciality S
    ON A.SpecialityID = S.SpecialityID;
GO

-- Verify View
SELECT * FROM vw_AppointmentReport;
GO

-- =====================================================
-- 2. REPORT 1: APPOINTMENTS PER DOCTOR PER WEEK
-- =====================================================

SELECT
    D.DoctorID,
    D.FirstName + ' ' + D.LastName AS DoctorName,
    YEAR(A.AppointmentDateTime) AS AppointmentYear,
    DATEPART(ISO_WEEK, A.AppointmentDateTime) AS WeekNumber,
    COUNT(A.AppointmentID) AS TotalAppointments
FROM Doctor D
INNER JOIN Appointment A
    ON D.DoctorID = A.DoctorID
GROUP BY
    D.DoctorID,
    D.FirstName,
    D.LastName,
    YEAR(A.AppointmentDateTime),
    DATEPART(ISO_WEEK, A.AppointmentDateTime)
ORDER BY
    AppointmentYear,
    WeekNumber,
    DoctorName;
GO

-- =====================================================
-- 3. REPORT 2: MOST PRESCRIBED MEDICINES
-- =====================================================

SELECT
    M.MedicineID,
    M.MedicineName,
    COUNT(PM.PrescriptionID) AS TimesPrescribed
FROM Medicine M
INNER JOIN PrescriptionMedicine PM
    ON M.MedicineID = PM.MedicineID
GROUP BY
    M.MedicineID,
    M.MedicineName
ORDER BY
    TimesPrescribed DESC,
    M.MedicineName;
GO

-- =====================================================
-- 4. REPORT 3: REVENUE PER SPECIALITY
-- =====================================================

SELECT
    S.SpecialityID,
    S.SpecialityName,
    SUM(I.TotalAmount) AS TotalRevenue
FROM Speciality S
INNER JOIN Appointment A
    ON S.SpecialityID = A.SpecialityID
INNER JOIN Invoice I
    ON A.AppointmentID = I.AppointmentID
GROUP BY
    S.SpecialityID,
    S.SpecialityName
ORDER BY
    TotalRevenue DESC;
GO

-- =====================================================
-- 5. TRANSACTION WITH COMMIT
-- Update appointment and invoice together
-- =====================================================

BEGIN TRY
    BEGIN TRANSACTION;

    UPDATE Appointment
    SET ConsultationNotes = 'Cancellation fee payment updated'
    WHERE AppointmentID = 11;

    UPDATE Invoice
    SET PaymentStatus = 'Paid'
    WHERE AppointmentID = 11;

    COMMIT TRANSACTION;

    PRINT 'Transaction committed successfully.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT ERROR_MESSAGE();
END CATCH;
GO

-- Verify COMMIT
SELECT
    A.AppointmentID,
    A.ConsultationNotes,
    I.TotalAmount,
    I.PaymentStatus
FROM Appointment A
INNER JOIN Invoice I
    ON A.AppointmentID = I.AppointmentID
WHERE A.AppointmentID = 11;
GO

-- =====================================================
-- 6. TRANSACTION WITH ROLLBACK
-- Temporary changes will be reversed
-- =====================================================

BEGIN TRY
    BEGIN TRANSACTION;

    UPDATE Appointment
    SET ConsultationNotes = 'Temporary test update'
    WHERE AppointmentID = 12;

    UPDATE Invoice
    SET PaymentStatus = 'Paid'
    WHERE AppointmentID = 12;

    ROLLBACK TRANSACTION;

    PRINT 'Transaction rolled back successfully.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0
        ROLLBACK TRANSACTION;

    PRINT ERROR_MESSAGE();
END CATCH;
GO

-- Verify ROLLBACK
SELECT
    A.AppointmentID,
    A.ConsultationNotes,
    I.PaymentStatus
FROM Appointment A
INNER JOIN Invoice I
    ON A.AppointmentID = I.AppointmentID
WHERE A.AppointmentID = 12;
GO

-- =====================================================
-- 7. FINAL VERIFICATION
-- =====================================================

SELECT * FROM vw_AppointmentReport;

SELECT COUNT(*) AS TotalAppointments
FROM Appointment;

SELECT COUNT(*) AS TotalPrescriptions
FROM Prescription;

SELECT COUNT(*) AS TotalInvoices
FROM Invoice;
GO

PRINT 'ALL REPORTS AND TRANSACTION QUERIES COMPLETED';
GO
