from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class PatientAllergy:
    patient_id: int
    medicine_id: int
    allergy_description: Optional[str] = None
    recorded_at: Optional[datetime] = None
