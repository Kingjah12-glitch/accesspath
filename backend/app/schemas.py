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


class ExtractionResponse(BaseModel):
    """
    Unified response model for document uploads.
    Maintains backward compatibility with existing tests while adding 
    a predictable structure and a dedicated message for frontend Text-to-Speech.
    """
    status: str  # "success" or "received_not_parsed"
    filename: str
    user_message: str  # Clear, concise message for the frontend TTS engine
    transactions: int = 0
    summary: Optional[Summary] = None
    balances_check: Optional[bool] = None

class QueryRequest(BaseModel):
    question: str
    transactions: list[Transaction]


class QueryResponse(BaseModel):
    question: str
    operation_used: str
    user_message: str  # Friendly message for TTS
    result: dict | list 