from abc import ABC, abstractmethod


class IClinicService(ABC):
    """Business-operation interface; services receive an injectable DAO."""

    @abstractmethod
    def register_patient(self, patient): ...

    @abstractmethod
    def register_doctor(self, doctor): ...

    @abstractmethod
    def create_speciality(self, speciality): ...

    @abstractmethod
    def assign_speciality(self, doctor_id, speciality_id): ...

    @abstractmethod
    def record_patient_allergy(self, allergy): ...

    @abstractmethod
    def book_appointment(self, appointment): ...

    @abstractmethod
    def reschedule_appointment(self, appointment_id, start, end): ...

    @abstractmethod
    def cancel_appointment(self, appointment_id): ...

    @abstractmethod
    def complete_consultation(self, appointment_id, notes): ...

    @abstractmethod
    def create_prescription(self, appointment_id, notes, medicines): ...

    @abstractmethod
    def generate_invoice(self, appointment_id): ...

    @abstractmethod
    def mark_invoice_paid(self, invoice_id): ...

    @abstractmethod
    def patient_history(self, patient_id): ...

    @abstractmethod
    def run_report(self, report_name): ...
