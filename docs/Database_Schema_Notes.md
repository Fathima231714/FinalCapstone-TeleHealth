# TelehealthDB schema inspection notes

Inspected from the three SQL scripts in this project folder and the live `TelehealthDB` catalog. No DDL or sample-data scripts were executed or changed during inspection.

## Existing tables and relationships

| Table | Primary key | Other important columns and relationships |
|---|---|---|
| Patient | `PatientID` identity | First/last name, gender, date of birth, phone, email, optional address, created timestamp; gender check; phone/email unique |
| Doctor | `DoctorID` identity | Name, qualification, license, phone, email, consultation fee, active bit; fee nonnegative; license/phone/email unique |
| Speciality | `SpecialityID` identity | Name and optional description; name unique |
| DoctorSpeciality | (`DoctorID`, `SpecialityID`) | Junction table referencing Doctor and Speciality |
| Medicine | `MedicineID` identity | Name, manufacturer, description, active bit; name unique |
| PatientAllergy | (`PatientID`, `MedicineID`) | References Patient and Medicine; optional allergy description and recorded time |
| Appointment | `AppointmentID` identity | Patient, doctor, speciality, start/end, status, type, optional follow-up parent, consultation notes, created timestamp; FKs to patient/doctor/speciality/self; end must follow start; status/type checks |
| Prescription | `PrescriptionID` identity | Appointment, doctor, patient, date, notes; AppointmentID unique, so one prescription per appointment |
| PrescriptionMedicine | (`PrescriptionID`, `MedicineID`) | Junction table with dosage, frequency, duration (>0), optional instructions |
| Invoice | `InvoiceID` identity | Appointment (unique), consultation/cancellation fees, total, date, payment status; nonnegative fees and total must equal their sum |

## Reports from `TelehealthDB_Reports_Transactions.sql`

The console reports implement the script's three reports: appointments per doctor per ISO week, most prescribed medicines, and revenue per speciality. The script also defines `vw_AppointmentReport`.

## Important differences between the scripts and the live database

The live database has wider text columns than `TelehealthDB_Complete_Setup.sql` for several fields (for example patient name/email/address, doctor profile fields, speciality/medicine text, allergy description, and prescription medicine instructions). The Python validation uses the narrower limits from the supplied setup script so values remain compatible with a fresh database created from those files.

`TelehealthDB_Complete_Setup.sql` uses plain `CREATE TABLE` statements and inserts sample data. Do not rerun it against the existing database. `TelehealthDB_Reports_Transactions.sql` includes example updates/commit/rollback against sample appointment IDs; it is a demonstration script, not a startup script. WorkHub records and Telehealth data were not modified by this project setup.
