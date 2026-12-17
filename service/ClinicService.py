"""Telehealth business rules, independent of SQL and MongoDB connections."""
from datetime import datetime, timedelta
from decimal import Decimal
import re

from entity.Invoice import Invoice
from entity.Prescription import Prescription
from exception.Errors import (
    AppointmentNotFoundError, CancellationFeeConfigurationError,
    DoctorAppointmentOverlapError, DoctorNotFoundError, InvalidAppointmentError,
    InvalidPrescriptionError, InvoiceAlreadyExistsError, InvoiceNotFoundError,
    InactiveMedicineError, MedicineNotFoundError, PatientMedicineAllergyError, PatientNotFoundError,
    SpecialityNotFoundError, ValidationError,
)
from service.IClinicService import IClinicService


class ClinicService(IClinicService):
    def __init__(self, dao, cancellation_fee, clock=None):
        self.dao = dao
        self.cancellation_fee = Decimal(str(cancellation_fee)) if cancellation_fee is not None else None
        self.clock = clock or datetime.now

    @staticmethod
    def _required(value, field):
        if not isinstance(value, str) or not value.strip():
            raise ValidationError(f"{field} is required.")
        return value.strip()

    def register_patient(self, patient):
        for field in ("first_name", "last_name", "phone", "email"):
            self._required(getattr(patient, field), field.replace("_", " ").title())
        if patient.gender not in {"Male", "Female", "Other"}:
            raise ValidationError("Gender must be Male, Female, or Other.")
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", patient.email):
            raise ValidationError("Enter a valid patient email address.")
        # The supplied SQL setup limits phone/email to 15/100 chars; live DB may be wider.
        if len(patient.phone) > 15 or len(patient.email) > 100:
            raise ValidationError("Patient phone or email exceeds the supplied schema length.")
        return self.dao.register_patient(patient)

    def register_doctor(self, doctor):
        for field in ("first_name", "last_name", "qualification", "license_number", "phone", "email"):
            self._required(getattr(doctor, field), field.replace("_", " ").title())
        if doctor.consultation_fee < 0:
            raise ValidationError("Consultation fee cannot be negative.")
        if len(doctor.phone) > 15 or len(doctor.email) > 100:
            raise ValidationError("Doctor phone or email exceeds the supplied schema length.")
        if len(doctor.license_number) > 50:
            raise ValidationError("License number exceeds 50 characters.")
        return self.dao.register_doctor(doctor)

    def create_speciality(self, speciality):
        self._required(speciality.speciality_name, "Speciality name")
        if len(speciality.speciality_name) > 100:
            raise ValidationError("Speciality name exceeds 100 characters.")
        return self.dao.add_speciality(speciality)

    def assign_speciality(self, doctor_id, speciality_id):
        if not self.dao.doctor_exists(doctor_id):
            raise DoctorNotFoundError(f"Active doctor {doctor_id} was not found.")
        if not self.dao.speciality_exists(speciality_id):
            raise SpecialityNotFoundError(f"Speciality {speciality_id} was not found.")
        if self.dao.doctor_has_speciality(doctor_id, speciality_id):
            raise ValidationError("This doctor is already assigned to that speciality.")
        return self.dao.assign_doctor_speciality(doctor_id, speciality_id)

    def record_patient_allergy(self, allergy):
        if not self.dao.patient_exists(allergy.patient_id):
            raise PatientNotFoundError(f"Patient {allergy.patient_id} was not found.")
        if self.dao.get_medicine(allergy.medicine_id) is None:
            raise MedicineNotFoundError(f"Medicine {allergy.medicine_id} was not found.")
        return self.dao.add_patient_allergy(allergy)

    def book_appointment(self, appointment):
        if appointment.appointment_datetime >= appointment.end_datetime:
            raise InvalidAppointmentError("Appointment end must be after its start.")
        if appointment.appointment_datetime < self.clock():
            raise InvalidAppointmentError("An appointment cannot be booked in the past.")
        if appointment.status != "Booked":
            raise InvalidAppointmentError("New appointments must have Booked status.")
        if appointment.appointment_type not in {"Regular", "FollowUp"}:
            raise InvalidAppointmentError("Appointment type must be Regular or FollowUp.")
        if not self.dao.patient_exists(appointment.patient_id):
            raise PatientNotFoundError(f"Patient {appointment.patient_id} was not found.")
        if not self.dao.doctor_exists(appointment.doctor_id):
            raise DoctorNotFoundError(f"Active doctor {appointment.doctor_id} was not found.")
        if not self.dao.speciality_exists(appointment.speciality_id):
            raise SpecialityNotFoundError(f"Speciality {appointment.speciality_id} was not found.")
        if not self.dao.doctor_has_speciality(appointment.doctor_id, appointment.speciality_id):
            raise ValidationError("The selected doctor is not assigned to that speciality.")
        if appointment.appointment_type == "Regular" and appointment.follow_up_of_appointment_id is not None:
            raise InvalidAppointmentError("A regular appointment cannot reference a follow-up appointment.")
        if appointment.appointment_type == "FollowUp":
            if appointment.follow_up_of_appointment_id is None:
                raise InvalidAppointmentError("A follow-up must reference the completed appointment.")
            parent = self.dao.get_appointment(appointment.follow_up_of_appointment_id)
            if parent is None or parent.status != "Completed" or parent.patient_id != appointment.patient_id:
                raise InvalidAppointmentError("Follow-up must belong to the same patient as a completed appointment.")
            if appointment.appointment_datetime <= parent.end_datetime:
                raise InvalidAppointmentError("A follow-up must be scheduled after the original consultation.")
        if self.dao.has_doctor_overlap(appointment.doctor_id, appointment.appointment_datetime, appointment.end_datetime):
            raise DoctorAppointmentOverlapError("This doctor already has an appointment during that time.")
        return self.dao.create_appointment(appointment)

    def reschedule_appointment(self, appointment_id, start, end):
        appointment = self.dao.get_appointment(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found.")
        if appointment.status != "Booked":
            raise InvalidAppointmentError("Only booked appointments can be rescheduled.")
        if start < self.clock() or end <= start:
            raise InvalidAppointmentError("Choose a future start and an end after the start.")
        if self.dao.has_doctor_overlap(appointment.doctor_id, start, end, appointment_id):
            raise DoctorAppointmentOverlapError("This doctor already has an appointment during that time.")
        result = self.dao.reschedule_appointment(appointment_id, start, end)
        if result is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found or is no longer booked.")
        return result

    def cancel_appointment(self, appointment_id):
        appointment = self.dao.get_appointment(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found.")
        if appointment.status != "Booked":
            raise InvalidAppointmentError("Only booked appointments can be cancelled.")
        remaining = appointment.appointment_datetime - self.clock()
        fee = Decimal("0.00")
        if timedelta(0) <= remaining <= timedelta(hours=2):
            if self.cancellation_fee is None or self.cancellation_fee <= 0:
                raise CancellationFeeConfigurationError("Set a positive cancellation_fee_amount in config.ini.")
            fee = self.cancellation_fee
        return self.dao.cancel_appointment_with_invoice(appointment_id, fee, self.clock())

    def complete_consultation(self, appointment_id, notes):
        appointment = self.dao.get_appointment(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found.")
        if appointment.status != "Booked":
            raise InvalidAppointmentError("Only booked appointments can be completed.")
        updated = self.dao.update_appointment_status(appointment_id, "Completed", notes)
        if updated is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found or changed.")
        return updated

    def create_prescription(self, appointment_id, notes, medicines):
        appointment = self.dao.get_appointment(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found.")
        if appointment.status != "Completed":
            raise InvalidPrescriptionError("A prescription can only be created for a completed consultation.")
        if not medicines:
            raise InvalidPrescriptionError("Add at least one medicine to the prescription.")
        seen = set()
        for medicine in medicines:
            if medicine.medicine_id in seen:
                raise InvalidPrescriptionError("A medicine can appear only once per prescription.")
            seen.add(medicine.medicine_id)
            medicine_record = self.dao.get_medicine(medicine.medicine_id)
            if medicine_record is None:
                raise MedicineNotFoundError(f"Medicine {medicine.medicine_id} was not found.")
            if not medicine_record.is_active:
                raise InactiveMedicineError(f"Medicine {medicine.medicine_id} is inactive and cannot be prescribed.")
            if self.dao.patient_has_allergy(appointment.patient_id, medicine.medicine_id):
                raise PatientMedicineAllergyError(f"Patient {appointment.patient_id} is allergic to medicine {medicine.medicine_id}.")
            if not medicine.dosage.strip() or not medicine.frequency.strip() or medicine.duration_days <= 0:
                raise InvalidPrescriptionError("Each medicine needs dosage, frequency, and a positive duration.")
        prescription = Prescription(None, appointment_id, appointment.doctor_id, appointment.patient_id, self.clock(), notes)
        return self.dao.create_prescription(prescription, medicines)

    def generate_invoice(self, appointment_id):
        appointment = self.dao.get_appointment(appointment_id)
        if appointment is None:
            raise AppointmentNotFoundError(f"Appointment {appointment_id} was not found.")
        existing = self.dao.invoice_for_appointment(appointment_id)
        if existing is not None:
            raise InvoiceAlreadyExistsError(f"Appointment {appointment_id} already has invoice {existing.invoice_id}.")
        cancellation_fee = Decimal("0.00")
        consultation_fee = Decimal("0.00")
        if appointment.status == "Completed":
            doctor = self.dao.get_doctor(appointment.doctor_id)
            if doctor is None:
                raise DoctorNotFoundError(f"Doctor {appointment.doctor_id} was not found.")
            consultation_fee = doctor.consultation_fee
            if appointment.appointment_type == "FollowUp":
                parent = self.dao.follow_up_parent(appointment.follow_up_of_appointment_id)
                if parent and parent["Status"] == "Completed":
                    if parent["AppointmentDateTime"] <= appointment.appointment_datetime <= parent["AppointmentDateTime"] + timedelta(days=7):
                        consultation_fee = Decimal("0.00")
        elif appointment.status == "Cancelled":
            raise ValidationError("A cancelled appointment receives its invoice during cancellation.")
        else:
            raise ValidationError("Invoice generation requires a completed consultation.")
        invoice = Invoice(None, appointment_id, consultation_fee, cancellation_fee, consultation_fee + cancellation_fee, self.clock(), "Pending")
        return self.dao.create_invoice(invoice)

    def mark_invoice_paid(self, invoice_id):
        invoice = self.dao.mark_invoice_paid(invoice_id)
        if invoice is None:
            existing = self.dao.get_invoice(invoice_id)
            if existing is None:
                raise InvoiceNotFoundError(f"Invoice {invoice_id} was not found.")
            return existing
        return invoice

    def patient_history(self, patient_id):
        if not self.dao.patient_exists(patient_id):
            raise PatientNotFoundError(f"Patient {patient_id} was not found.")
        return {
            "appointments": self.dao.patient_appointment_history(patient_id),
            "prescriptions": self.dao.patient_prescription_history(patient_id),
        }

    def run_report(self, report_name):
        reports = {
            "appointments_per_doctor_week": self.dao.report_appointments_per_doctor_week,
            "most_prescribed_medicines": self.dao.report_most_prescribed_medicines,
            "revenue_per_speciality": self.dao.report_revenue_per_speciality,
        }
        if report_name not in reports:
            raise ValidationError(f"Unknown report: {report_name}")
        return reports[report_name]()
