from dataclasses import dataclass
from decimal import Decimal
from typing import Optional


@dataclass
class Doctor:
    doctor_id: Optional[int]
    first_name: str
    last_name: str
    qualification: str
    license_number: str
    phone: str
    email: str
    consultation_fee: Decimal
    is_active: bool = True
