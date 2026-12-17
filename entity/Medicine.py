from dataclasses import dataclass
from typing import Optional


@dataclass
class Medicine:
    medicine_id: Optional[int]
    medicine_name: str
    manufacturer: Optional[str] = None
    description: Optional[str] = None
    is_active: bool = True
