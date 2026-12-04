"""Digital-PDF statement extraction: PDF bytes -> list[Transaction].
Handles different bank layouts by matching header names, not column positions."""
import io
import re
from datetime import date
from decimal import Decimal, InvalidOperation

import pdfplumber

from .schemas import Transaction

HEADERS = {
    "date": ("date", "txn date", "transaction date", "value date", "posted"),
    "description": ("description", "narration", "details", "particulars", "remarks"),
    "debit": ("debit", "withdrawals", "withdrawal", "money out", "dr"),
    "credit": ("credit", "deposits", "deposit", "money in", "cr"),
    "balance": ("balance", "running balance", "closing balance"),
}


def _norm(s) -> str:
    return " ".join((s or "").lower().split())


def _column_map(header_row):
    """Map our field names to column indexes using this table's header text."""
    cols = {}
    for i, cell in enumerate(header_row):
        for field, names in HEADERS.items():
            if _norm(cell) in names and field not in cols:
                cols[field] = i
    return cols if len(cols) == 5 else None


def _money(text) -> Decimal:
    t = (text or "").replace(",", "").replace("\u20a6", "").replace("NGN", "").strip()
    if t in ("", "-"):
        return Decimal("0")
    try:
        return Decimal(t)
    except InvalidOperation:
        raise ValueError(f"unreadable amount: {text!r}")


def _date(text) -> date:
    t = (text or "").strip()
    try:
        return date.fromisoformat(t)
    except ValueError:
        d, m, y = t.replace("-", "/").split("/")  # DD/MM/YYYY
        return date(int(y), int(m), int(d))


def _parse(tables, cols):
    txs = []
    for table in tables:
        for row in table:
            found = _column_map(row)
            if found:  # header row (repeats on each page)
                cols = found
                continue
            if not cols or not row or len(row) <= max(cols.values()):
                continue
            try:
                txs.append(Transaction(
                    date=_date(row[cols["date"]]),
                    description=(row[cols["description"]] or "").strip(),
                    debit=_money(row[cols["debit"]]),
                    credit=_money(row[cols["credit"]]),
                    balance=_money(row[cols["balance"]])))
            except (ValueError, TypeError):
                continue  # not a transaction row; never guess
    return txs, cols


_LINE = re.compile(r"^(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})\s+(.*?)\s+((?:-|[\d,]+\.\d{2})(?:\s+(?:-|[\d,]+\.\d{2})){1,2})$")
_CREDIT_WORDS = ("from", "salary", "deposit", "credit", "reversal", "refund", "interest")


def _parse_text_lines(text, prev_balance):
    """Borderless layouts: date, description, then 2-3 amounts at the end of each line.
    With 3 amounts: debit, credit, balance. With 2: one amount + balance, and the direction
    comes from how the balance moved (never from guessing)."""
    txs = []
    for line in (text or "").splitlines():
        m = _LINE.match(line.strip())
        if not m:
            continue
        try:
            amts = [_money(x) for x in m.group(3).split()]
            if len(amts) == 3:
                debit, credit, bal = amts
            else:
                amt, bal = amts
                if prev_balance is not None:
                    is_credit = bal > prev_balance
                else:
                    is_credit = any(w in m.group(2).lower() for w in _CREDIT_WORDS)
                debit, credit = (Decimal("0"), amt) if is_credit else (amt, Decimal("0"))
            txs.append(Transaction(date=_date(m.group(1)), description=m.group(2).strip(),
                                   debit=debit, credit=credit, balance=bal))
            prev_balance = bal
        except (ValueError, TypeError):
            continue
    return txs


class UnreadablePDF(Exception):
    pass


def extract_transactions(pdf_bytes: bytes) -> list[Transaction]:
    txs, cols = [], None
    try:
        pdf = pdfplumber.open(io.BytesIO(pdf_bytes))
    except Exception as e:
        raise UnreadablePDF("This file is not a readable PDF.") from e
    with pdf:
        for page in pdf.pages:
            # Bordered tables first; if that finds no rows (borderless layout), use text alignment.
            got, new_cols = _parse(page.extract_tables(), cols)
            if not got:
                got = _parse_text_lines(page.extract_text(), txs[-1].balance if txs else None)
            txs += got
            cols = new_cols
    return txs
