import csv, io, sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from make_synthetic import make_rows, pdf  # noqa: E402
from app.extract import extract_transactions  # noqa: E402
from app.calc import balances_consistent  # noqa: E402

import pytest


@pytest.mark.parametrize("seed,layout", [(0, "A"), (1, "B"), (2, "A"), (3, "B"), (7, "B")])
def test_extraction_matches_ground_truth(tmp_path, seed, layout):
    rows = make_rows(seed)
    p = tmp_path / "s.pdf"
    pdf(rows, str(p), layout)
    got = extract_transactions(p.read_bytes())
    assert len(got) == len(rows)
    for t, r in zip(got, rows):
        assert t.date.isoformat() == r[0]
        assert t.description == r[1]
        assert (t.debit, t.credit, t.balance) == (Decimal(r[2]), Decimal(r[3]), Decimal(r[4]))
    opening = got[0].balance - got[0].credit + got[0].debit
    assert balances_consistent(got, opening)
