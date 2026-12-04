from datetime import date
from decimal import Decimal
from pydantic import BaseModel


class Transaction(BaseModel):
    date: date
    description: str
    debit: Decimal = Decimal("0")
    credit: Decimal = Decimal("0")
    balance: Decimal


class Summary(BaseModel):
    count: int
    total_in: Decimal
    total_out: Decimal
    largest_in: Decimal
    largest_out: Decimal
