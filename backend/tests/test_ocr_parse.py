from decimal import Decimal

from app.ocr_extract import _parse_ocr_text


CLEAN_SAMPLE = """Date Description Debit Credit Balance
2026-10-02 Transfer to Norma Fisher 17,018.25 0.00 103,970.75
2026-10-04 Salary 0.00 38,282.00 90,835.25
"""

JUNK_SAMPLE = """Date Description | Debit | Credit Balance
| 2026-10-03 Data Bundle 51,417.50 0.00 52,553.25 |
"2026-10-06 POS Purchase 48,520.00 0.00 72,315.25
2026-10-02 Transfer to Norma Fisher 17,018.25 0.00 _- 103,970.75.
"""


def test_clean_lines_still_parse():
    # Unpack the tuple: transactions list and skipped reasons list
    txs, skipped = _parse_ocr_text(CLEAN_SAMPLE)
    assert len(txs) == 2
    assert len(skipped) == 0
    assert txs[0].debit == Decimal("17018.25")
    assert txs[1].credit == Decimal("38282.00")


def test_junk_prefixed_lines_parse():
    txs, skipped = _parse_ocr_text(JUNK_SAMPLE)
    assert len(txs) == 3
    assert len(skipped) == 0
    assert txs[0].date.isoformat() == "2026-10-03"
    assert txs[0].balance == Decimal("52553.25")
    assert txs[1].debit == Decimal("48520.00")
    assert txs[2].balance == Decimal("103970.75")