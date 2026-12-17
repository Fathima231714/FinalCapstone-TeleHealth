from dataclasses import dataclass
from typing import Optional


@dataclass
class PrescriptionMedicine:
    prescription_id: int
    medicine_id: int
    dosage: str
    frequency: str
    duration_days: int
    instructions: Optional[str] = None
