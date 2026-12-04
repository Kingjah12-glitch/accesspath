from datetime import date
from decimal import Decimal as D
from app.calc import summarise, above, matching, balances_consistent
from app.schemas import Transaction

TXS = [
    Transaction(date=date(2026, 11, 1), description="Salary", credit=D("150000.00"), balance=D("160000.00")),
    Transaction(date=date(2026, 11, 2), description="Transfer to Ada", debit=D("20000.10"), balance=D("139999.90")),
    Transaction(date=date(2026, 11, 3), description="Airtime", debit=D("500.00"), balance=D("139499.90")),
]


def test_summary_exact():
    s = summarise(TXS)
    assert s.total_in == D("150000.00") and s.total_out == D("20500.10")
    assert s.count == 3 and s.largest_out == D("20000.10")


def test_above_and_match():
    assert len(above(TXS, D("10000"))) == 2
    assert matching(TXS, "transfer")[0].description == "Transfer to Ada"


def test_balances():
    assert balances_consistent(TXS, D("10000.00"))
    assert not balances_consistent(TXS, D("9999.00"))
