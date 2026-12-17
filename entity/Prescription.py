from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Prescription:
    prescription_id: Optional[int]
    appointment_id: int
    doctor_id: int
    patient_id: int
    prescription_date: datetime
    notes: Optional[str] = None
