"""All money maths lives here, in plain code. The AI never does arithmetic."""
from decimal import Decimal
from .schemas import Summary, Transaction


def summarise(txs: list[Transaction]) -> Summary:
    return Summary(
        count=len(txs),
        total_in=sum((t.credit for t in txs), Decimal("0")),
        total_out=sum((t.debit for t in txs), Decimal("0")),
        largest_in=max((t.credit for t in txs), default=Decimal("0")),
        largest_out=max((t.debit for t in txs), default=Decimal("0")),
    )


def above(txs: list[Transaction], amount: Decimal) -> list[Transaction]:
    """'Read everything above N' (either direction)."""
    return [t for t in txs if t.debit > amount or t.credit > amount]


def matching(txs: list[Transaction], word: str) -> list[Transaction]:
    w = word.lower()
    return [t for t in txs if w in t.description.lower()]


def balances_consistent(txs: list[Transaction], opening: Decimal) -> bool:
    """Sanity check: each balance must equal previous balance + credit - debit."""
    bal = opening
    for t in txs:
        bal = bal + t.credit - t.debit
        if bal != t.balance:
            return False
    return True
