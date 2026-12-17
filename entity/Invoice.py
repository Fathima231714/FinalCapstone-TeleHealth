from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional


@dataclass
class Invoice:
    invoice_id: Optional[int]
    appointment_id: int
    consultation_fee: Decimal
    cancellation_fee: Decimal
    total_amount: Decimal
    invoice_date: datetime
    payment_status: str = "Pending"
