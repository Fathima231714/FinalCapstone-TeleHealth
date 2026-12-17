-- =============================================

-- TELEHEALTH APPOINTMENT AND E-PRESCRIPTION
-- DATABASE: TelehealthDB
-- SQL SERVER 2025 EXPRESS
-- =============================================

USE master;
GO

IF DB_ID('TelehealthDB') IS NULL
BEGIN
    CREATE DATABASE TelehealthDB;
END;
GO

USE TelehealthDB;
GO

-- =============================================
-- 1. PATIENT TABLE
-- =============================================

CREATE TABLE Patient (
    PatientID INT IDENTITY(1,1) PRIMARY KEY,
    FirstName NVARCHAR(50) NOT NULL,
    LastName NVARCHAR(50) NOT NULL,
    Gender NVARCHAR(20) NOT NULL,
    DateOfBirth DATE NOT NULL,
    Phone NVARCHAR(15) NOT NULL UNIQUE,
    Email NVARCHAR(100) NOT NULL UNIQUE,
    Address NVARCHAR(250),
    CreatedAt DATETIME2 DEFAULT SYSDATETIME(),

    CONSTRAINT CK_Patient_Gender
    CHECK (Gender IN ('Male', 'Female', 'Other'))
);
GO

-- =============================================
-- 2. DOCTOR TABLE
-- =============================================

CREATE TABLE Doctor (
    DoctorID INT IDENTITY(1,1) PRIMARY KEY,
    FirstName NVARCHAR(50) NOT NULL,
    LastName NVARCHAR(50) NOT NULL,
    Qualification NVARCHAR(100) NOT NULL,
    LicenseNumber NVARCHAR(50) NOT NULL UNIQUE,
    Phone NVARCHAR(15) NOT NULL UNIQUE,
    Email NVARCHAR(100) NOT NULL UNIQUE,
    ConsultationFee DECIMAL(10,2) NOT NULL,
    IsActive BIT NOT NULL DEFAULT 1,

    CONSTRAINT CK_Doctor_Fee
    CHECK (ConsultationFee >= 0)
);
GO

-- =============================================
-- 3. SPECIALITY TABLE
-- =============================================

CREATE TABLE Speciality (
    SpecialityID INT IDENTITY(1,1) PRIMARY KEY,
    SpecialityName NVARCHAR(100) NOT NULL UNIQUE,
    Description NVARCHAR(250)
);
GO

-- =============================================
-- 4. DOCTOR SPECIALITY JUNCTION TABLE
-- =============================================

CREATE TABLE DoctorSpeciality (
    DoctorID INT NOT NULL,
    SpecialityID INT NOT NULL,

    PRIMARY KEY (DoctorID, SpecialityID),

    FOREIGN KEY (DoctorID)
    REFERENCES Doctor(DoctorID),

    FOREIGN KEY (SpecialityID)
    REFERENCES Speciality(SpecialityID)
);
GO

-- =============================================
-- 5. MEDICINE TABLE
-- =============================================

CREATE TABLE Medicine (
    MedicineID INT IDENTITY(1,1) PRIMARY KEY,
    MedicineName NVARCHAR(150) NOT NULL UNIQUE,
    Manufacturer NVARCHAR(100),
    Description NVARCHAR(250),
    IsActive BIT NOT NULL DEFAULT 1
);
GO

-- =============================================
-- 6. PATIENT ALLERGY TABLE
-- =============================================

CREATE TABLE PatientAllergy (
    PatientID INT NOT NULL,
    MedicineID INT NOT NULL,
    AllergyDescription NVARCHAR(250),
    RecordedAt DATETIME2 DEFAULT SYSDATETIME(),

    PRIMARY KEY (PatientID, MedicineID),

    FOREIGN KEY (PatientID)
    REFERENCES Patient(PatientID),

    FOREIGN KEY (MedicineID)
    REFERENCES Medicine(MedicineID)
);
GO

-- =============================================
-- 7. APPOINTMENT TABLE
-- =============================================

CREATE TABLE Appointment (
    AppointmentID INT IDENTITY(1,1) PRIMARY KEY,
    PatientID INT NOT NULL,
    DoctorID INT NOT NULL,
    SpecialityID INT NOT NULL,
    AppointmentDateTime DATETIME2 NOT NULL,
    EndDateTime DATETIME2 NOT NULL,
    Status NVARCHAR(20) NOT NULL DEFAULT 'Booked',
    AppointmentType NVARCHAR(20) NOT NULL DEFAULT 'Regular',
    FollowUpOfAppointmentID INT NULL,
    ConsultationNotes NVARCHAR(MAX),
    CreatedAt DATETIME2 DEFAULT SYSDATETIME(),

    FOREIGN KEY (PatientID)
    REFERENCES Patient(PatientID),

    FOREIGN KEY (DoctorID)
    REFERENCES Doctor(DoctorID),

    FOREIGN KEY (SpecialityID)
    REFERENCES Speciality(SpecialityID),

    FOREIGN KEY (FollowUpOfAppointmentID)
    REFERENCES Appointment(AppointmentID),

    CONSTRAINT CK_Appointment_Status
    CHECK (Status IN ('Booked', 'Completed', 'Cancelled')),

    CONSTRAINT CK_Appointment_Type
    CHECK (AppointmentType IN ('Regular', 'FollowUp')),

    CONSTRAINT CK_Appointment_Time
    CHECK (EndDateTime > AppointmentDateTime),

    CONSTRAINT CK_Appointment_FollowUp
    CHECK (
        (AppointmentType = 'Regular'
            AND FollowUpOfAppointmentID IS NULL)
        OR
        (AppointmentType = 'FollowUp'
            AND FollowUpOfAppointmentID IS NOT NULL)
    )
);
GO

-- =============================================
-- 8. PRESCRIPTION TABLE
-- =============================================

CREATE TABLE Prescription (
    PrescriptionID INT IDENTITY(1,1) PRIMARY KEY,
    AppointmentID INT NOT NULL UNIQUE,
    DoctorID INT NOT NULL,
    PatientID INT NOT NULL,
    PrescriptionDate DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    Notes NVARCHAR(MAX),

    FOREIGN KEY (AppointmentID)
    REFERENCES Appointment(AppointmentID),

    FOREIGN KEY (DoctorID)
    REFERENCES Doctor(DoctorID),

    FOREIGN KEY (PatientID)
    REFERENCES Patient(PatientID)
);
GO

-- =============================================
-- 9. PRESCRIPTION MEDICINE JUNCTION TABLE
-- =============================================

CREATE TABLE PrescriptionMedicine (
    PrescriptionID INT NOT NULL,
    MedicineID INT NOT NULL,
    Dosage NVARCHAR(100) NOT NULL,
    Frequency NVARCHAR(100) NOT NULL,
    DurationDays INT NOT NULL,
    Instructions NVARCHAR(250),

    PRIMARY KEY (PrescriptionID, MedicineID),

    FOREIGN KEY (PrescriptionID)
    REFERENCES Prescription(PrescriptionID),

    FOREIGN KEY (MedicineID)
    REFERENCES Medicine(MedicineID),

    CONSTRAINT CK_PrescriptionMedicine_Duration
    CHECK (DurationDays > 0)
);
GO

-- =============================================
-- 10. INVOICE TABLE
-- =============================================

CREATE TABLE Invoice (
    InvoiceID INT IDENTITY(1,1) PRIMARY KEY,
    AppointmentID INT NOT NULL UNIQUE,
    ConsultationFee DECIMAL(10,2) NOT NULL DEFAULT 0,
    CancellationFee DECIMAL(10,2) NOT NULL DEFAULT 0,
    TotalAmount DECIMAL(10,2) NOT NULL,
    InvoiceDate DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    PaymentStatus NVARCHAR(20) NOT NULL DEFAULT 'Pending',

    FOREIGN KEY (AppointmentID)
    REFERENCES Appointment(AppointmentID),

    CONSTRAINT CK_Invoice_ConsultationFee
    CHECK (ConsultationFee >= 0),

    CONSTRAINT CK_Invoice_CancellationFee
    CHECK (CancellationFee >= 0),

    CONSTRAINT CK_Invoice_Total
    CHECK (TotalAmount = ConsultationFee + CancellationFee),

    CONSTRAINT CK_Invoice_PaymentStatus
    CHECK (PaymentStatus IN ('Pending', 'Paid', 'Cancelled'))
);
GO

-- =============================================
-- INDEXES FOR COMMON SEARCHES
-- =============================================

CREATE INDEX IX_Appointment_Doctor_Date
ON Appointment(DoctorID, AppointmentDateTime);

CREATE INDEX IX_Appointment_Patient
ON Appointment(PatientID);

CREATE INDEX IX_Prescription_Patient
ON Prescription(PatientID);

CREATE INDEX IX_Invoice_Date
ON Invoice(InvoiceDate);
GO

PRINT 'TelehealthDB database and all 10 tables created successfully!';
GO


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

-- =====================================================
-- INSERT SAMPLE DATA
-- =====================================================

-- 1. PATIENT

INSERT INTO Patient
(FirstName, LastName, Gender, DateOfBirth, Phone, Email, Address)
VALUES
('Arun','Kumar','Male','1998-05-12','9876500001','arun@gmail.com','Chennai'),
('Priya','Sharma','Female','2000-08-20','9876500002','priya@gmail.com','Madurai'),
('Rahul','Raj','Male','1995-02-15','9876500003','rahul@gmail.com','Coimbatore'),
('Divya','Devi','Female','1999-11-10','9876500004','divya@gmail.com','Trichy'),
('Karthik','Suresh','Male','1997-07-25','9876500005','karthik@gmail.com','Dindigul');
GO

-- 2. DOCTOR

INSERT INTO Doctor
(FirstName, LastName, Qualification, LicenseNumber,
 Phone, Email, ConsultationFee)
VALUES
('Ramesh','Kumar','MD Cardiology','DOC1001','9000000001','ramesh@clinic.com',500.00),
('Anitha','Devi','MD Dermatology','DOC1002','9000000002','anitha@clinic.com',600.00),
('Suresh','Raj','MD Pediatrics','DOC1003','9000000003','suresh@clinic.com',700.00),
('Meena','Lakshmi','MBBS MD General Medicine','DOC1004','9000000004','meena@clinic.com',400.00),
('Vijay','Kumar','MS Orthopedics','DOC1005','9000000005','vijay@clinic.com',550.00);
GO

-- 3. SPECIALITY

INSERT INTO Speciality (SpecialityName, Description)
VALUES
('Cardiology','Heart and cardiovascular treatment'),
('Dermatology','Skin and hair treatment'),
('Pediatrics','Healthcare for children'),
('General Medicine','General medical consultation'),
('Orthopedics','Bone and joint treatment');
GO

-- 4. DOCTOR SPECIALITY

INSERT INTO DoctorSpeciality (DoctorID, SpecialityID)
VALUES
(1,1),(1,4),(2,2),(2,4),
(3,3),(4,4),(5,5),(5,4);
GO

-- 5. MEDICINE

INSERT INTO Medicine (MedicineName, Manufacturer, Description)
VALUES
('Paracetamol','ABC Pharma','Used for fever and pain'),
('Cetirizine','Health Pharma','Used for allergy symptoms'),
('Azithromycin','MediCare','Antibiotic medicine'),
('Omeprazole','Wellness Pharma','Used for acid reflux'),
('Amoxicillin','ABC Pharma','Antibiotic medicine'),
('Ibuprofen','Health Pharma','Used for pain and inflammation'),
('Aspirin','MediCare','Used for pain and other conditions'),
('Metformin','Wellness Pharma','Used to manage blood sugar'),
('Diclofenac','ABC Pharma','Used for pain and inflammation'),
('Vitamin D3','Health Pharma','Vitamin supplement');
GO

-- 6. PATIENT ALLERGY

INSERT INTO PatientAllergy
(PatientID, MedicineID, AllergyDescription)
VALUES
(1,5,'Allergic reaction to Amoxicillin'),
(2,6,'Allergic reaction to Ibuprofen'),
(3,7,'Aspirin allergy'),
(4,8,'Metformin allergy'),
(5,9,'Diclofenac allergy');
GO

-- 7. APPOINTMENT

INSERT INTO Appointment
(PatientID, DoctorID, SpecialityID, AppointmentDateTime,
 EndDateTime, Status, AppointmentType,
 FollowUpOfAppointmentID, ConsultationNotes)
VALUES
(1,1,1,'2026-12-08 09:00','2026-12-08 09:30','Completed','Regular',NULL,'Heart health consultation'),
(2,2,2,'2026-12-08 10:00','2026-12-08 10:30','Completed','Regular',NULL,'Skin examination'),
(3,3,3,'2026-12-08 11:00','2026-12-08 11:30','Completed','Regular',NULL,'Child health consultation'),
(4,4,4,'2026-12-08 12:00','2026-12-08 12:30','Completed','Regular',NULL,'General health checkup'),
(5,5,5,'2026-12-08 13:00','2026-12-08 13:30','Completed','Regular',NULL,'Joint pain consultation'),
(1,1,1,'2026-12-09 09:00','2026-12-09 09:30','Completed','Regular',NULL,'Follow-up health assessment'),
(2,2,2,'2026-12-09 10:00','2026-12-09 10:30','Completed','Regular',NULL,'Skin treatment review'),
(3,3,3,'2026-12-09 11:00','2026-12-09 11:30','Completed','Regular',NULL,'Pediatric consultation'),
(4,4,4,'2026-12-09 12:00','2026-12-09 12:30','Completed','Regular',NULL,'General medical review'),
(5,5,5,'2026-12-09 13:00','2026-12-09 13:30','Completed','Regular',NULL,'Orthopedic consultation'),
(1,1,1,'2026-12-10 09:00','2026-12-10 09:30','Cancelled','Regular',NULL,'Appointment cancelled'),
(2,2,2,'2026-12-10 10:00','2026-12-10 10:30','Cancelled','Regular',NULL,'Appointment cancelled'),
(3,3,3,'2026-12-15 09:00','2026-12-15 09:30','Booked','Regular',NULL,NULL),
(4,4,4,'2026-12-15 10:00','2026-12-15 10:30','Booked','Regular',NULL,NULL),
(1,1,1,'2026-12-11 09:00','2026-12-11 09:30','Completed','FollowUp',1,'Free follow-up consultation');
GO

-- 8. PRESCRIPTION

INSERT INTO Prescription
(AppointmentID, DoctorID, PatientID, Notes)
VALUES
(1,1,1,'Prescription for heart health'),
(2,2,2,'Prescription for skin treatment'),
(3,3,3,'Prescription for child health'),
(4,4,4,'Prescription for general health'),
(5,5,5,'Prescription for joint pain'),
(6,1,1,'Prescription after review'),
(7,2,2,'Prescription after skin review'),
(8,3,3,'Prescription after consultation'),
(9,4,4,'Prescription after medical review'),
(10,5,5,'Prescription after orthopedic review'),
(15,1,1,'Follow-up prescription');
GO

-- 9. PRESCRIPTION MEDICINE

INSERT INTO PrescriptionMedicine
(PrescriptionID, MedicineID, Dosage, Frequency,
 DurationDays, Instructions)
VALUES
(1,1,'500 mg','Twice daily',5,'After food'),
(2,2,'10 mg','Once daily',5,'At night'),
(3,3,'250 mg','Once daily',3,'As prescribed'),
(4,4,'20 mg','Once daily',7,'Before food'),
(5,10,'1000 IU','Once daily',30,'After food'),
(6,1,'500 mg','Twice daily',3,'After food'),
(7,2,'10 mg','Once daily',5,'At night'),
(8,3,'250 mg','Once daily',3,'As prescribed'),
(9,4,'20 mg','Once daily',7,'Before food'),
(10,10,'1000 IU','Once daily',30,'After food'),
(11,1,'500 mg','Once daily',3,'After food');
GO

-- 10. INVOICE

INSERT INTO Invoice
(AppointmentID, ConsultationFee, CancellationFee,
 TotalAmount, PaymentStatus)
VALUES
(1,500.00,0.00,500.00,'Paid'),
(2,600.00,0.00,600.00,'Paid'),
(3,700.00,0.00,700.00,'Paid'),
(4,400.00,0.00,400.00,'Paid'),
(5,550.00,0.00,550.00,'Paid'),
(6,500.00,0.00,500.00,'Paid'),
(7,600.00,0.00,600.00,'Paid'),
(8,700.00,0.00,700.00,'Paid'),
(9,400.00,0.00,400.00,'Paid'),
(10,550.00,0.00,550.00,'Paid'),
(11,0.00,300.00,300.00,'Pending'),
(12,0.00,300.00,300.00,'Pending'),
(15,0.00,0.00,0.00,'Paid');
GO

-- =====================================================
-- VERIFY INSERTED RECORDS
-- =====================================================

SELECT 'Patient' AS TableName, COUNT(*) AS TotalRecords FROM Patient
UNION ALL SELECT 'Doctor', COUNT(*) FROM Doctor
UNION ALL SELECT 'Speciality', COUNT(*) FROM Speciality
UNION ALL SELECT 'DoctorSpeciality', COUNT(*) FROM DoctorSpeciality
UNION ALL SELECT 'Medicine', COUNT(*) FROM Medicine
UNION ALL SELECT 'PatientAllergy', COUNT(*) FROM PatientAllergy
UNION ALL SELECT 'Appointment', COUNT(*) FROM Appointment
UNION ALL SELECT 'Prescription', COUNT(*) FROM Prescription
UNION ALL SELECT 'PrescriptionMedicine', COUNT(*) FROM PrescriptionMedicine
UNION ALL SELECT 'Invoice', COUNT(*) FROM Invoice;
GO

