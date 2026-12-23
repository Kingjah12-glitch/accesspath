from datetime import date
from decimal import Decimal
from typing import Optional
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


class Diagnostics(BaseModel):
    """Transparent reporting of extraction and validation issues."""
    skipped_rows: int = 0
    skipped_reasons: list[str] = []
    anomalies: list[str] = []


class ExtractionResponse(BaseModel):
    status: str
    filename: str
    user_message: str
    transactions: int = 0
    summary: Optional[Summary] = None
    balances_check: Optional[bool] = None
    diagnostics: Optional[Diagnostics] = None
    # The parsed transactions, so the app can send them back with each question (/query).
    items: list[Transaction] = []


class QueryRequest(BaseModel):
    question: str
    transactions: list[Transaction]


class QueryResponse(BaseModel):
    question: str
    operation_used: str
    user_message: str
    result: dict | list
    # For above/matching: exact totals of the matched rows, computed in code (never by the AI).
    totals: Optional[dict] = None

class ErrorResponse(BaseModel):
    """Standardized error format for the frontend."""
    status: str = "error"
    message: str
    details: Optional[list] = None