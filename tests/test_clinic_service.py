import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

from entity.Appointment import Appointment
from entity.Doctor import Doctor
from entity.Invoice import Invoice
from entity.Medicine import Medicine
from entity.Patient import Patient
from entity.PrescriptionMedicine import PrescriptionMedicine
from entity.Speciality import Speciality
from exception.Errors import (
    AppointmentNotFoundError, CancellationFeeConfigurationError, DoctorAppointmentOverlapError, DoctorNotFoundError,
    InactiveMedicineError, InvoiceNotFoundError,
    InvalidAppointmentError, InvalidPrescriptionError, InvoiceAlreadyExistsError,
    MedicineNotFoundError, PatientMedicineAllergyError, PatientNotFoundError,
    SpecialityNotFoundError, ValidationError,
)
from service.ClinicService import ClinicService


NOW = datetime(2026, 12, 7, 8, 0)


class TestClinicService(unittest.TestCase):
    def setUp(self):
        self.dao = Mock()
        self.service = ClinicService(self.dao, Decimal("300.00"), clock=lambda: NOW)
        self.patient = Patient(None, "Arun", "Kumar", "Male", date(1998, 5, 12), "9876500001", "arun@example.com", "Chennai")
        self.doctor = Doctor(None, "Ramesh", "Kumar", "MD", "DOC1001", "9000000001", "doctor@example.com", Decimal("500.00"))
        self.appointment = Appointment(13, 1, 1, 1, NOW + timedelta(days=1), NOW + timedelta(days=1, minutes=30))
        self.dao.patient_exists.return_value = True
        self.dao.doctor_exists.return_value = True
        self.dao.speciality_exists.return_value = True
        self.dao.doctor_has_speciality.return_value = True
        self.dao.has_doctor_overlap.return_value = False
        self.dao.get_medicine.return_value = Medicine(1, "Paracetamol")
        self.dao.patient_has_allergy.return_value = False

    def test_register_patient_passes_valid_entity_to_dao(self):
        self.dao.register_patient.return_value = self.patient
        self.assertIs(self.service.register_patient(self.patient), self.patient)
        self.dao.register_patient.assert_called_once_with(self.patient)

    def test_invalid_patient_gender_is_rejected_without_dao_write(self):
        patient = Patient(None, "A", "B", "Unknown", date(2000, 1, 1), "9876500001", "a@example.com")
        with self.assertRaises(ValidationError):
            self.service.register_patient(patient)
        self.dao.register_patient.assert_not_called()

    def test_invalid_patient_email_is_rejected(self):
        patient = Patient(None, "A", "B", "Other", date(2000, 1, 1), "9876500001", "invalid")
        with self.assertRaises(ValidationError):
            self.service.register_patient(patient)

    def test_register_doctor_rejects_negative_fee(self):
        doctor = Doctor(None, "A", "B", "MD", "LIC1", "9000000001", "a@example.com", Decimal("-1"))
        with self.assertRaises(ValidationError):
            self.service.register_doctor(doctor)
        self.dao.register_doctor.assert_not_called()

    def test_register_doctor_valid(self):
        self.dao.register_doctor.return_value = self.doctor
        self.assertEqual(self.service.register_doctor(self.doctor).doctor_id, None)

    def test_create_speciality_validates_name(self):
        with self.assertRaises(ValidationError):
            self.service.create_speciality(Speciality(None, " "))
        self.dao.add_speciality.assert_not_called()

    def test_assign_speciality_rejects_missing_doctor(self):
        self.dao.doctor_exists.return_value = False
        with self.assertRaises(DoctorNotFoundError):
            self.service.assign_speciality(99, 1)
        self.dao.assign_doctor_speciality.assert_not_called()

    def test_assign_speciality_rejects_missing_speciality(self):
        self.dao.speciality_exists.return_value = False
        with self.assertRaises(SpecialityNotFoundError):
            self.service.assign_speciality(1, 99)

    def test_assign_duplicate_speciality_rejected(self):
        self.dao.doctor_has_speciality.return_value = True
        with self.assertRaises(ValidationError):
            self.service.assign_speciality(1, 1)
        self.dao.assign_doctor_speciality.assert_not_called()

    def test_record_allergy_requires_patient(self):
        from entity.PatientAllergy import PatientAllergy
        self.dao.patient_exists.return_value = False
        with self.assertRaises(PatientNotFoundError):
            self.service.record_patient_allergy(PatientAllergy(9, 1))

    def test_record_allergy_requires_medicine(self):
        from entity.PatientAllergy import PatientAllergy
        self.dao.get_medicine.return_value = None
        with self.assertRaises(MedicineNotFoundError):
            self.service.record_patient_allergy(PatientAllergy(1, 99))

    def test_book_appointment_success(self):
        self.dao.create_appointment.return_value = self.appointment
        self.assertIs(self.service.book_appointment(self.appointment), self.appointment)
        self.dao.create_appointment.assert_called_once_with(self.appointment)

    def test_book_appointment_rejects_invalid_time_range(self):
        invalid = Appointment(None, 1, 1, 1, NOW + timedelta(days=1), NOW + timedelta(days=1))
        with self.assertRaises(InvalidAppointmentError):
            self.service.book_appointment(invalid)
        self.dao.create_appointment.assert_not_called()

    def test_book_appointment_rejects_past_start(self):
        invalid = Appointment(None, 1, 1, 1, NOW - timedelta(minutes=1), NOW + timedelta(minutes=1))
        with self.assertRaises(InvalidAppointmentError):
            self.service.book_appointment(invalid)

    def test_book_appointment_rejects_unknown_patient(self):
        self.dao.patient_exists.return_value = False
        with self.assertRaises(PatientNotFoundError):
            self.service.book_appointment(self.appointment)

    def test_book_appointment_rejects_unknown_doctor(self):
        self.dao.doctor_exists.return_value = False
        with self.assertRaises(DoctorNotFoundError):
            self.service.book_appointment(self.appointment)

    def test_book_appointment_requires_doctor_speciality(self):
        self.dao.doctor_has_speciality.return_value = False
        with self.assertRaises(ValidationError):
            self.service.book_appointment(self.appointment)
        self.dao.create_appointment.assert_not_called()

    def test_doctor_appointment_overlap_rejected(self):
        self.dao.has_doctor_overlap.return_value = True
        with self.assertRaises(DoctorAppointmentOverlapError):
            self.service.book_appointment(self.appointment)
        self.dao.create_appointment.assert_not_called()

    def test_reschedule_rejects_non_booked_appointment(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        with self.assertRaises(InvalidAppointmentError):
            self.service.reschedule_appointment(13, NOW + timedelta(days=2), NOW + timedelta(days=2, minutes=30))

    def test_reschedule_rejects_overlapping_doctor_time(self):
        self.dao.get_appointment.return_value = self.appointment
        self.dao.has_doctor_overlap.return_value = True
        with self.assertRaises(DoctorAppointmentOverlapError):
            self.service.reschedule_appointment(13, NOW + timedelta(days=2), NOW + timedelta(days=2, minutes=30))

    def test_cancel_within_two_hours_uses_sample_fee(self):
        appointment = Appointment(13, 1, 1, 1, NOW + timedelta(hours=1), NOW + timedelta(hours=2))
        invoice = Invoice(1, 13, Decimal("0"), Decimal("300"), Decimal("300"), NOW)
        self.dao.get_appointment.return_value = appointment
        self.dao.cancel_appointment_with_invoice.return_value = invoice
        self.assertEqual(self.service.cancel_appointment(13).cancellation_fee, Decimal("300"))
        self.dao.cancel_appointment_with_invoice.assert_called_once_with(13, Decimal("300.00"), NOW)

    def test_cancel_more_than_two_hours_before_is_free(self):
        appointment = Appointment(13, 1, 1, 1, NOW + timedelta(hours=3), NOW + timedelta(hours=4))
        self.dao.get_appointment.return_value = appointment
        self.service.cancel_appointment(13)
        self.dao.cancel_appointment_with_invoice.assert_called_once_with(13, Decimal("0.00"), NOW)

    def test_cancel_missing_appointment_raises_not_found(self):
        self.dao.get_appointment.return_value = None
        with self.assertRaises(AppointmentNotFoundError):
            self.service.cancel_appointment(99)

    def test_cancel_near_appointment_requires_configured_positive_fee(self):
        near = Appointment(13, 1, 1, 1, NOW + timedelta(hours=1), NOW + timedelta(hours=2))
        self.dao.get_appointment.return_value = near
        self.service.cancellation_fee = Decimal("0")
        with self.assertRaises(CancellationFeeConfigurationError):
            self.service.cancel_appointment(13)
        self.dao.cancel_appointment_with_invoice.assert_not_called()

    def test_cancel_rejects_appointment_that_is_not_booked(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        with self.assertRaises(InvalidAppointmentError):
            self.service.cancel_appointment(13)

    def test_complete_consultation_updates_status(self):
        completed = Appointment(13, 1, 1, 1, NOW, NOW + timedelta(minutes=30), status="Completed")
        self.dao.get_appointment.return_value = self.appointment
        self.dao.update_appointment_status.return_value = completed
        self.assertEqual(self.service.complete_consultation(13, "Notes").status, "Completed")

    def test_prescription_requires_completed_appointment(self):
        self.appointment.status = "Booked"
        self.dao.get_appointment.return_value = self.appointment
        with self.assertRaises(InvalidPrescriptionError):
            self.service.create_prescription(13, None, [PrescriptionMedicine(0, 1, "1", "daily", 3)])

    def test_prescription_rejects_allergic_medicine(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        self.dao.patient_has_allergy.return_value = True
        with self.assertRaises(PatientMedicineAllergyError):
            self.service.create_prescription(13, None, [PrescriptionMedicine(0, 1, "1", "daily", 3)])
        self.dao.create_prescription.assert_not_called()

    def test_prescription_rejects_invalid_duration(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        with self.assertRaises(InvalidPrescriptionError):
            self.service.create_prescription(13, None, [PrescriptionMedicine(0, 1, "1", "daily", 0)])
        self.dao.create_prescription.assert_not_called()

    def test_prescription_requires_at_least_one_medicine(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        with self.assertRaises(InvalidPrescriptionError):
            self.service.create_prescription(13, None, [])
        self.dao.create_prescription.assert_not_called()

    def test_prescription_rejects_duplicate_medicine(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        items = [PrescriptionMedicine(0, 1, "1", "daily", 3), PrescriptionMedicine(0, 1, "2", "daily", 3)]
        with self.assertRaises(InvalidPrescriptionError):
            self.service.create_prescription(13, None, items)
        self.dao.create_prescription.assert_not_called()

    def test_prescription_rejects_unknown_medicine(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        self.dao.get_medicine.return_value = None
        with self.assertRaises(MedicineNotFoundError):
            self.service.create_prescription(13, None, [PrescriptionMedicine(0, 404, "1", "daily", 3)])
        self.dao.create_prescription.assert_not_called()

    def test_prescription_rejects_inactive_medicine(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        self.dao.get_medicine.return_value = Medicine(1, "Old medicine", is_active=False)
        with self.assertRaises(InactiveMedicineError):
            self.service.create_prescription(13, None, [PrescriptionMedicine(0, 1, "1", "daily", 3)])
        self.dao.create_prescription.assert_not_called()

    def test_valid_prescription_passes_all_items_to_dao(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        medicine = PrescriptionMedicine(0, 1, "500 mg", "Twice daily", 5, "After food")
        expected = SimpleNamespace(prescription_id=4)
        self.dao.create_prescription.return_value = expected
        self.assertIs(self.service.create_prescription(13, "Notes", [medicine]), expected)
        self.dao.create_prescription.assert_called_once()

    def test_invoice_generation_uses_doctor_fee(self):
        self.appointment.status = "Completed"
        self.dao.get_appointment.return_value = self.appointment
        self.dao.invoice_for_appointment.return_value = None
        self.dao.get_doctor.return_value = self.doctor
        self.dao.create_invoice.return_value = SimpleNamespace(total_amount=Decimal("500"))
        invoice = self.service.generate_invoice(13)
        self.assertEqual(invoice.total_amount, Decimal("500.00"))

    def test_follow_up_within_seven_days_is_free(self):
        parent = SimpleNamespace(status="Completed", appointment_datetime=NOW)
        followup = Appointment(14, 1, 1, 1, NOW + timedelta(days=7), NOW + timedelta(days=7, minutes=30), status="Completed", appointment_type="FollowUp", follow_up_of_appointment_id=13)
        self.dao.get_appointment.return_value = followup
        self.dao.invoice_for_appointment.return_value = None
        self.dao.get_doctor.return_value = self.doctor
        self.dao.follow_up_parent.return_value = {"Status": "Completed", "AppointmentDateTime": NOW}
        self.dao.create_invoice.return_value = SimpleNamespace(total_amount=Decimal("0.00"))
        invoice = self.service.generate_invoice(14)
        self.assertEqual(invoice.total_amount, Decimal("0.00"))

    def test_existing_invoice_is_not_duplicated(self):
        self.dao.get_appointment.return_value = self.appointment
        self.dao.invoice_for_appointment.return_value = SimpleNamespace(invoice_id=8)
        with self.assertRaises(InvoiceAlreadyExistsError):
            self.service.generate_invoice(13)
        self.dao.create_invoice.assert_not_called()

    def test_marking_unknown_invoice_paid_raises_not_found(self):
        self.dao.mark_invoice_paid.return_value = None
        self.dao.get_invoice.return_value = None
        with self.assertRaises(InvoiceNotFoundError):
            self.service.mark_invoice_paid(404)

    def test_invoice_cannot_be_generated_for_booked_appointment(self):
        self.appointment.status = "Booked"
        self.dao.get_appointment.return_value = self.appointment
        self.dao.invoice_for_appointment.return_value = None
        with self.assertRaises(ValidationError):
            self.service.generate_invoice(13)
        self.dao.create_invoice.assert_not_called()

    def test_patient_history_rejects_unknown_patient(self):
        self.dao.patient_exists.return_value = False
        with self.assertRaises(PatientNotFoundError):
            self.service.patient_history(99)

    def test_report_name_dispatches_to_dao(self):
        self.dao.report_most_prescribed_medicines.return_value = []
        self.assertEqual(self.service.run_report("most_prescribed_medicines"), [])
        self.dao.report_most_prescribed_medicines.assert_called_once_with()

    def test_unknown_report_name_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            self.service.run_report("not_a_report")


if __name__ == "__main__":
    unittest.main()
