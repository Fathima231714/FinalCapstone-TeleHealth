from dataclasses import dataclass
from typing import Optional


@dataclass
class Speciality:
    speciality_id: Optional[int]
    speciality_name: str
    description: Optional[str] = None
