class TelehealthError(Exception):
    """Base class for expected Telehealth application errors."""


class ValidationError(TelehealthError, ValueError):
    pass


class DataAccessError(TelehealthError):
    pass


class PatientNotFoundError(TelehealthError):
    pass


class DoctorNotFoundError(TelehealthError):
    pass


class SpecialityNotFoundError(TelehealthError):
    pass


class MedicineNotFoundError(TelehealthError):
    pass


class InactiveMedicineError(TelehealthError):
    """Raised when a prescription includes a medicine unavailable for use."""
    pass


class AppointmentNotFoundError(TelehealthError):
    pass


class PrescriptionNotFoundError(TelehealthError):
    pass


class InvoiceNotFoundError(TelehealthError):
    pass


class DoctorAppointmentOverlapError(TelehealthError):
    pass


class PatientMedicineAllergyError(TelehealthError):
    pass


class InvalidAppointmentError(TelehealthError, ValueError):
    pass


class InvalidPrescriptionError(TelehealthError, ValueError):
    pass


class InvoiceAlreadyExistsError(TelehealthError):
    pass


class CancellationFeeConfigurationError(TelehealthError):
    pass


class MongoLoggingError(TelehealthError):
    pass
