from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional


@dataclass
class Patient:
    patient_id: Optional[int]
    first_name: str
    last_name: str
    gender: str
    date_of_birth: date
    phone: str
    email: str
    address: Optional[str] = None
    created_at: Optional[datetime] = None
