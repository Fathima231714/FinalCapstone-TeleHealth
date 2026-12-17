from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Appointment:
    appointment_id: Optional[int]
    patient_id: int
    doctor_id: int
    speciality_id: int
    appointment_datetime: datetime
    end_datetime: datetime
    status: str = "Booked"
    appointment_type: str = "Regular"
    follow_up_of_appointment_id: Optional[int] = None
    consultation_notes: Optional[str] = None
    created_at: Optional[datetime] = None
