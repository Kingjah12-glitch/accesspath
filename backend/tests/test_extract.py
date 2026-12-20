import csv
from decimal import Decimal
from pathlib import Path

import pytest

from app.extract import extract_transactions
from app.schemas import Transaction

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _load_ground_truth(csv_path):
    with open(csv_path, newline="") as f:
        reader = csv.reader(f)
        next(reader)  # skip header
        return list(reader)


@pytest.mark.parametrize("idx,layout", [
    (0, "A"),
    (1, "B"),
    (2, "A"),
    (3, "B"),
    (7, "B"),
])
def test_extraction_matches_ground_truth(idx, layout):
    pdf_path = DATA_DIR / f"statement_{idx}_layout{layout}.pdf"
    csv_path = DATA_DIR / f"statement_{idx}_layout{layout}.csv"
    
    if not pdf_path.exists():
        pytest.skip(f"Synthetic data {pdf_path.name} not found.")
    
    truth = _load_ground_truth(csv_path)
    pdf_bytes = pdf_path.read_bytes()
    
    # Unpack the tuple: transactions list and diagnostics object
    txs, diag = extract_transactions(pdf_bytes)
    
    assert len(txs) == len(truth), f"Expected {len(truth)} rows, got {len(txs)}"
    
    for tx, row in zip(txs, truth):
        assert tx.date.isoformat() == row[0]
        assert tx.debit == Decimal(row[2])
        assert tx.credit == Decimal(row[3])
        assert tx.balance == Decimal(row[4])