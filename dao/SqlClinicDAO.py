"""Parameterized SQL Server implementation for the inspected TelehealthDB schema."""
from decimal import Decimal

from dao.IClinicDAO import IClinicDAO
from entity.Appointment import Appointment
from entity.Doctor import Doctor
from entity.Invoice import Invoice
from entity.Medicine import Medicine
from entity.Patient import Patient
from entity.PatientAllergy import PatientAllergy
from entity.Prescription import Prescription
from entity.Speciality import Speciality
from exception.Errors import DataAccessError, DoctorAppointmentOverlapError


class SqlClinicDAO(IClinicDAO):
    def __init__(self, database):
        self.database = database

    def _fetch_one(self, sql, *params):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, *params)
            row = cursor.fetchone()
            if row is None:
                return None
            names = [column[0] for column in cursor.description]
            return dict(zip(names, row))
        except Exception as error:
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def _fetch_all(self, sql, *params):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, *params)
            names = [column[0] for column in cursor.description]
            return [dict(zip(names, row)) for row in cursor.fetchall()]
        except Exception as error:
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def _insert(self, table, columns, values, identity):
        fields = ", ".join(columns)
        markers = ", ".join("?" for _ in columns)
        sql = f"INSERT dbo.{table} ({fields}) OUTPUT INSERTED.{identity} VALUES ({markers})"
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, *values)
            row = cursor.fetchone()
            connection.commit()
            return int(row[0])
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def _write(self, sql, *params):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute(sql, *params)
            count = cursor.rowcount
            connection.commit()
            return count
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    @staticmethod
    def _patient(row):
        return Patient(row["PatientID"], row["FirstName"], row["LastName"], row["Gender"], row["DateOfBirth"], row["Phone"], row["Email"], row.get("Address"), row.get("CreatedAt"))

    @staticmethod
    def _doctor(row):
        return Doctor(row["DoctorID"], row["FirstName"], row["LastName"], row["Qualification"], row["LicenseNumber"], row["Phone"], row["Email"], Decimal(str(row["ConsultationFee"])), bool(row["IsActive"]))

    @staticmethod
    def _speciality(row):
        return Speciality(row["SpecialityID"], row["SpecialityName"], row.get("Description"))

    @staticmethod
    def _medicine(row):
        return Medicine(row["MedicineID"], row["MedicineName"], row.get("Manufacturer"), row.get("Description"), bool(row["IsActive"]))

    @staticmethod
    def _appointment(row):
        return Appointment(row["AppointmentID"], row["PatientID"], row["DoctorID"], row["SpecialityID"], row["AppointmentDateTime"], row["EndDateTime"], row["Status"], row["AppointmentType"], row.get("FollowUpOfAppointmentID"), row.get("ConsultationNotes"), row.get("CreatedAt"))

    @staticmethod
    def _prescription(row):
        return Prescription(row["PrescriptionID"], row["AppointmentID"], row["DoctorID"], row["PatientID"], row["PrescriptionDate"], row.get("Notes"))

    @staticmethod
    def _invoice(row):
        return Invoice(row["InvoiceID"], row["AppointmentID"], Decimal(str(row["ConsultationFee"])), Decimal(str(row["CancellationFee"])), Decimal(str(row["TotalAmount"])), row["InvoiceDate"], row["PaymentStatus"])

    def register_patient(self, patient):
        patient_id = self._insert("Patient", ("FirstName", "LastName", "Gender", "DateOfBirth", "Phone", "Email", "Address"), (patient.first_name, patient.last_name, patient.gender, patient.date_of_birth, patient.phone, patient.email, patient.address), "PatientID")
        return self.get_patient(patient_id)

    def get_patient(self, patient_id):
        row = self._fetch_one("SELECT PatientID, FirstName, LastName, Gender, DateOfBirth, Phone, Email, Address, CreatedAt FROM dbo.Patient WHERE PatientID=?", patient_id)
        return self._patient(row) if row else None

    def patient_exists(self, patient_id):
        return self._fetch_one("SELECT PatientID FROM dbo.Patient WHERE PatientID=?", patient_id) is not None

    def list_patients(self):
        return [self._patient(r) for r in self._fetch_all("SELECT PatientID, FirstName, LastName, Gender, DateOfBirth, Phone, Email, Address, CreatedAt FROM dbo.Patient ORDER BY PatientID")]

    def register_doctor(self, doctor):
        doctor_id = self._insert("Doctor", ("FirstName", "LastName", "Qualification", "LicenseNumber", "Phone", "Email", "ConsultationFee", "IsActive"), (doctor.first_name, doctor.last_name, doctor.qualification, doctor.license_number, doctor.phone, doctor.email, doctor.consultation_fee, doctor.is_active), "DoctorID")
        return self.get_doctor(doctor_id)

    def get_doctor(self, doctor_id):
        row = self._fetch_one("SELECT DoctorID, FirstName, LastName, Qualification, LicenseNumber, Phone, Email, ConsultationFee, IsActive FROM dbo.Doctor WHERE DoctorID=?", doctor_id)
        return self._doctor(row) if row else None

    def doctor_exists(self, doctor_id):
        return self._fetch_one("SELECT DoctorID FROM dbo.Doctor WHERE DoctorID=? AND IsActive=1", doctor_id) is not None

    def list_doctors(self):
        return [self._doctor(r) for r in self._fetch_all("SELECT DoctorID, FirstName, LastName, Qualification, LicenseNumber, Phone, Email, ConsultationFee, IsActive FROM dbo.Doctor ORDER BY DoctorID")]

    def add_speciality(self, speciality):
        key = self._insert("Speciality", ("SpecialityName", "Description"), (speciality.speciality_name, speciality.description), "SpecialityID")
        return self.get_speciality(key)

    def get_speciality(self, speciality_id):
        row = self._fetch_one("SELECT SpecialityID, SpecialityName, Description FROM dbo.Speciality WHERE SpecialityID=?", speciality_id)
        return self._speciality(row) if row else None

    def speciality_exists(self, speciality_id):
        return self._fetch_one("SELECT SpecialityID FROM dbo.Speciality WHERE SpecialityID=?", speciality_id) is not None

    def list_specialities(self):
        return [self._speciality(r) for r in self._fetch_all("SELECT SpecialityID, SpecialityName, Description FROM dbo.Speciality ORDER BY SpecialityName")]

    def assign_doctor_speciality(self, doctor_id, speciality_id):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute("INSERT dbo.DoctorSpeciality(DoctorID, SpecialityID) VALUES(?,?)", doctor_id, speciality_id)
            connection.commit()
            return True
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def doctor_has_speciality(self, doctor_id, speciality_id):
        return self._fetch_one("SELECT DoctorID FROM dbo.DoctorSpeciality WHERE DoctorID=? AND SpecialityID=?", doctor_id, speciality_id) is not None

    def list_doctor_specialities(self, doctor_id):
        return self._fetch_all("SELECT S.SpecialityID, S.SpecialityName, S.Description FROM dbo.DoctorSpeciality DS JOIN dbo.Speciality S ON S.SpecialityID=DS.SpecialityID WHERE DS.DoctorID=? ORDER BY S.SpecialityName", doctor_id)

    def get_medicine(self, medicine_id):
        row = self._fetch_one("SELECT MedicineID, MedicineName, Manufacturer, Description, IsActive FROM dbo.Medicine WHERE MedicineID=?", medicine_id)
        return self._medicine(row) if row else None

    def list_medicines(self):
        return [self._medicine(r) for r in self._fetch_all("SELECT MedicineID, MedicineName, Manufacturer, Description, IsActive FROM dbo.Medicine WHERE IsActive=1 ORDER BY MedicineName")]

    def add_patient_allergy(self, allergy):
        self._write("INSERT dbo.PatientAllergy(PatientID, MedicineID, AllergyDescription) VALUES(?,?,?)", allergy.patient_id, allergy.medicine_id, allergy.allergy_description)
        return allergy

    def list_patient_allergies(self, patient_id):
        return self._fetch_all("SELECT PA.PatientID, PA.MedicineID, M.MedicineName, PA.AllergyDescription, PA.RecordedAt FROM dbo.PatientAllergy PA JOIN dbo.Medicine M ON M.MedicineID=PA.MedicineID WHERE PA.PatientID=? ORDER BY M.MedicineName", patient_id)

    def patient_has_allergy(self, patient_id, medicine_id):
        return self._fetch_one("SELECT PatientID FROM dbo.PatientAllergy WHERE PatientID=? AND MedicineID=?", patient_id, medicine_id) is not None

    def has_doctor_overlap(self, doctor_id, start, end, exclude_appointment_id=None):
        sql = "SELECT TOP 1 AppointmentID FROM dbo.Appointment WHERE DoctorID=? AND Status='Booked' AND AppointmentDateTime < ? AND EndDateTime > ?"
        params = [doctor_id, end, start]
        if exclude_appointment_id is not None:
            sql += " AND AppointmentID<>?"
            params.append(exclude_appointment_id)
        return self._fetch_one(sql, *params) is not None

    def create_appointment(self, appointment):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT TOP 1 AppointmentID FROM dbo.Appointment WITH (UPDLOCK,HOLDLOCK) WHERE DoctorID=? AND Status='Booked' AND AppointmentDateTime < ? AND EndDateTime > ?", appointment.doctor_id, appointment.end_datetime, appointment.appointment_datetime)
            if cursor.fetchone() is not None:
                connection.rollback()
                raise DoctorAppointmentOverlapError("This doctor already has a booked appointment during that time.")
            cursor.execute("INSERT dbo.Appointment(PatientID, DoctorID, SpecialityID, AppointmentDateTime, EndDateTime, Status, AppointmentType, FollowUpOfAppointmentID, ConsultationNotes) OUTPUT INSERTED.AppointmentID VALUES(?,?,?,?,?,?,?,?,?)", appointment.patient_id, appointment.doctor_id, appointment.speciality_id, appointment.appointment_datetime, appointment.end_datetime, appointment.status, appointment.appointment_type, appointment.follow_up_of_appointment_id, appointment.consultation_notes)
            appointment_id = int(cursor.fetchone()[0])
            connection.commit()
            return self.get_appointment(appointment_id)
        except DoctorAppointmentOverlapError:
            raise
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def get_appointment(self, appointment_id):
        row = self._fetch_one("SELECT AppointmentID, PatientID, DoctorID, SpecialityID, AppointmentDateTime, EndDateTime, Status, AppointmentType, FollowUpOfAppointmentID, ConsultationNotes, CreatedAt FROM dbo.Appointment WHERE AppointmentID=?", appointment_id)
        return self._appointment(row) if row else None

    def list_appointments(self):
        return [self._appointment(r) for r in self._fetch_all("SELECT AppointmentID, PatientID, DoctorID, SpecialityID, AppointmentDateTime, EndDateTime, Status, AppointmentType, FollowUpOfAppointmentID, ConsultationNotes, CreatedAt FROM dbo.Appointment ORDER BY AppointmentDateTime")]

    def reschedule_appointment(self, appointment_id, start, end):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT DoctorID FROM dbo.Appointment WITH (UPDLOCK,HOLDLOCK) WHERE AppointmentID=? AND Status='Booked'", appointment_id)
            current = cursor.fetchone()
            if current is None:
                connection.rollback()
                return None
            doctor_id = current[0]
            cursor.execute("SELECT TOP 1 AppointmentID FROM dbo.Appointment WITH (UPDLOCK,HOLDLOCK) WHERE DoctorID=? AND Status='Booked' AND AppointmentDateTime < ? AND EndDateTime > ? AND AppointmentID<>?", doctor_id, end, start, appointment_id)
            if cursor.fetchone() is not None:
                connection.rollback()
                raise DoctorAppointmentOverlapError("This doctor already has a booked appointment during that time.")
            cursor.execute("UPDATE dbo.Appointment SET AppointmentDateTime=?, EndDateTime=? WHERE AppointmentID=? AND Status='Booked'", start, end, appointment_id)
            if cursor.rowcount == 0:
                connection.rollback()
                return None
            connection.commit()
        except DoctorAppointmentOverlapError:
            raise
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()
        return self.get_appointment(appointment_id)

    def update_appointment_status(self, appointment_id, status, notes=None):
        count = self._write("UPDATE dbo.Appointment SET Status=?, ConsultationNotes=COALESCE(?,ConsultationNotes) WHERE AppointmentID=? AND Status='Booked'", status, notes, appointment_id)
        return self.get_appointment(appointment_id) if count else None

    def cancel_appointment_with_invoice(self, appointment_id, cancellation_fee, invoice_date):
        """Change appointment status and insert its invoice in one SQL transaction."""
        cancellation_fee = Decimal(str(cancellation_fee))
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute("SELECT AppointmentID FROM dbo.Appointment WITH (UPDLOCK,HOLDLOCK) WHERE AppointmentID=? AND Status='Booked'", appointment_id)
            if cursor.fetchone() is None:
                connection.rollback()
                return None
            cursor.execute("UPDATE dbo.Appointment SET Status='Cancelled' WHERE AppointmentID=? AND Status='Booked'", appointment_id)
            if cursor.rowcount == 0:
                connection.rollback()
                return None
            cursor.execute("INSERT dbo.Invoice(AppointmentID, ConsultationFee, CancellationFee, TotalAmount, InvoiceDate, PaymentStatus) OUTPUT INSERTED.InvoiceID VALUES(?,0,?,?,?,'Pending')", appointment_id, cancellation_fee, cancellation_fee, invoice_date)
            invoice_id = int(cursor.fetchone()[0])
            connection.commit()
            return self.get_invoice(invoice_id)
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def follow_up_parent(self, appointment_id):
        return self._fetch_one("SELECT AppointmentID, PatientID, DoctorID, SpecialityID, AppointmentDateTime, EndDateTime, Status FROM dbo.Appointment WHERE AppointmentID=?", appointment_id)

    def create_prescription(self, prescription, medicines):
        connection = self.database.connect()
        try:
            cursor = connection.cursor()
            cursor.execute("INSERT dbo.Prescription(AppointmentID, DoctorID, PatientID, PrescriptionDate, Notes) OUTPUT INSERTED.PrescriptionID VALUES(?,?,?,?,?)", prescription.appointment_id, prescription.doctor_id, prescription.patient_id, prescription.prescription_date, prescription.notes)
            prescription_id = int(cursor.fetchone()[0])
            for medicine in medicines:
                cursor.execute("INSERT dbo.PrescriptionMedicine(PrescriptionID, MedicineID, Dosage, Frequency, DurationDays, Instructions) VALUES(?,?,?,?,?,?)", prescription_id, medicine.medicine_id, medicine.dosage, medicine.frequency, medicine.duration_days, medicine.instructions)
            connection.commit()
            return self.get_prescription(prescription_id)
        except Exception as error:
            connection.rollback()
            raise DataAccessError(str(error)) from error
        finally:
            connection.close()

    def get_prescription(self, prescription_id):
        row = self._fetch_one("SELECT PrescriptionID, AppointmentID, DoctorID, PatientID, PrescriptionDate, Notes FROM dbo.Prescription WHERE PrescriptionID=?", prescription_id)
        return Prescription(row["PrescriptionID"], row["AppointmentID"], row["DoctorID"], row["PatientID"], row["PrescriptionDate"], row.get("Notes")) if row else None

    def list_prescription_medicines(self, prescription_id):
        return self._fetch_all("SELECT PM.PrescriptionID, PM.MedicineID, M.MedicineName, PM.Dosage, PM.Frequency, PM.DurationDays, PM.Instructions FROM dbo.PrescriptionMedicine PM JOIN dbo.Medicine M ON M.MedicineID=PM.MedicineID WHERE PM.PrescriptionID=? ORDER BY M.MedicineName", prescription_id)

    def patient_appointment_history(self, patient_id):
        return self._fetch_all("SELECT A.AppointmentID, A.AppointmentDateTime, A.EndDateTime, A.Status, A.AppointmentType, D.FirstName + N' ' + D.LastName AS DoctorName, S.SpecialityName FROM dbo.Appointment A JOIN dbo.Doctor D ON D.DoctorID=A.DoctorID JOIN dbo.Speciality S ON S.SpecialityID=A.SpecialityID WHERE A.PatientID=? ORDER BY A.AppointmentDateTime DESC", patient_id)

    def patient_prescription_history(self, patient_id):
        return self._fetch_all("SELECT P.PrescriptionID, P.AppointmentID, P.PrescriptionDate, P.Notes, D.FirstName + N' ' + D.LastName AS DoctorName, PM.MedicineID, M.MedicineName, PM.Dosage, PM.Frequency, PM.DurationDays, PM.Instructions FROM dbo.Prescription P JOIN dbo.Doctor D ON D.DoctorID=P.DoctorID LEFT JOIN dbo.PrescriptionMedicine PM ON PM.PrescriptionID=P.PrescriptionID LEFT JOIN dbo.Medicine M ON M.MedicineID=PM.MedicineID WHERE P.PatientID=? ORDER BY P.PrescriptionDate DESC,M.MedicineName", patient_id)

    def get_invoice(self, invoice_id):
        row = self._fetch_one("SELECT InvoiceID, AppointmentID, ConsultationFee, CancellationFee, TotalAmount, InvoiceDate, PaymentStatus FROM dbo.Invoice WHERE InvoiceID=?", invoice_id)
        return self._invoice(row) if row else None

    def invoice_for_appointment(self, appointment_id):
        row = self._fetch_one("SELECT InvoiceID, AppointmentID, ConsultationFee, CancellationFee, TotalAmount, InvoiceDate, PaymentStatus FROM dbo.Invoice WHERE AppointmentID=?", appointment_id)
        return self._invoice(row) if row else None

    def create_invoice(self, invoice):
        invoice_id = self._insert("Invoice", ("AppointmentID", "ConsultationFee", "CancellationFee", "TotalAmount", "InvoiceDate", "PaymentStatus"), (invoice.appointment_id, invoice.consultation_fee, invoice.cancellation_fee, invoice.total_amount, invoice.invoice_date, invoice.payment_status), "InvoiceID")
        return self.get_invoice(invoice_id)

    def list_invoices(self):
        return [self._invoice(r) for r in self._fetch_all("SELECT InvoiceID, AppointmentID, ConsultationFee, CancellationFee, TotalAmount, InvoiceDate, PaymentStatus FROM dbo.Invoice ORDER BY InvoiceDate DESC")]

    def mark_invoice_paid(self, invoice_id):
        count = self._write("UPDATE dbo.Invoice SET PaymentStatus='Paid' WHERE InvoiceID=? AND PaymentStatus='Pending'", invoice_id)
        return self.get_invoice(invoice_id) if count else None

    def report_appointments_per_doctor_week(self):
        return self._fetch_all("SELECT D.DoctorID, D.FirstName + N' ' + D.LastName AS DoctorName, YEAR(A.AppointmentDateTime) AS AppointmentYear, DATEPART(ISO_WEEK,A.AppointmentDateTime) AS WeekNumber, COUNT(A.AppointmentID) AS TotalAppointments FROM dbo.Doctor D JOIN dbo.Appointment A ON A.DoctorID=D.DoctorID GROUP BY D.DoctorID,D.FirstName,D.LastName,YEAR(A.AppointmentDateTime),DATEPART(ISO_WEEK,A.AppointmentDateTime) ORDER BY AppointmentYear,WeekNumber,DoctorName")

    def report_most_prescribed_medicines(self):
        return self._fetch_all("SELECT M.MedicineID,M.MedicineName,COUNT(PM.PrescriptionID) AS TimesPrescribed FROM dbo.Medicine M JOIN dbo.PrescriptionMedicine PM ON PM.MedicineID=M.MedicineID GROUP BY M.MedicineID,M.MedicineName ORDER BY TimesPrescribed DESC,M.MedicineName")

    def report_revenue_per_speciality(self):
        return self._fetch_all("SELECT S.SpecialityID,S.SpecialityName,SUM(I.TotalAmount) AS TotalRevenue FROM dbo.Speciality S JOIN dbo.Appointment A ON A.SpecialityID=S.SpecialityID JOIN dbo.Invoice I ON I.AppointmentID=A.AppointmentID GROUP BY S.SpecialityID,S.SpecialityName ORDER BY TotalRevenue DESC")
