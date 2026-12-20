"""Benchmark OCR variants across layouts, with per-row mismatch details.

History:
- B) denoise + adaptive threshold: rejected (0/25 rows).
- C) upscale + default segmentation: column-by-column output; parser can't consume.
- D) upscale + psm6: 25/25 + balances_check True on layout A. Cross-validating on B.
"""
import csv
import sys
from decimal import Decimal
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from app.ocr_extract import _parse_ocr_text
from app.calc import balances_consistent

DATASETS = [
    ("statement_0_layoutA", "statement_0_layoutA_noisy_gray.png", "statement_0_layoutA.csv"),
    ("statement_1_layoutB", "statement_1_layoutB_noisy_gray.png", "statement_1_layoutB.csv"),
]


def load_ground_truth(csv_path):
    with open(csv_path, newline="") as f:
        reader = csv.reader(f)
        next(reader)
        return list(reader)


def upscale_2x(png_bytes):
    arr = np.frombuffer(png_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("Could not decode image")
    return cv2.resize(img, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)


def report(label, text, truth):
    total = len(truth)
    txs = _parse_ocr_text(text)
    exact = 0
    field_hits = {"date": 0, "debit": 0, "credit": 0, "balance": 0}
    mismatches = []
    for i, (tx, row) in enumerate(zip(txs, truth)):
        checks = {
            "date": tx.date.isoformat() == row[0],
            "debit": tx.debit == Decimal(row[2]),
            "credit": tx.credit == Decimal(row[3]),
            "balance": tx.balance == Decimal(row[4]),
        }
        for k, v in checks.items():
            field_hits[k] += int(v)
        if all(checks.values()):
            exact += 1
        else:
            mismatches.append((i, row, tx, [k for k, v in checks.items() if not v]))

    consistent = None
    if txs:
        opening = txs[0].balance - txs[0].credit + txs[0].debit
        consistent = balances_consistent(txs, opening)

    print(f"\n--- {label} ---")
    print(f"Rows parsed:        {len(txs)}/{total}")
    print(f"Fully correct rows: {exact}/{total}")
    print("Field accuracy:     " + ", ".join(f"{k} {v}/{total}" for k, v in field_hits.items()))
    print(f"balances_check:     {consistent}")
    for i, row, tx, bad in mismatches:
        print(f"  row {i} [{','.join(bad)}]: expected date={row[0]} debit={row[2]} credit={row[3]} balance={row[4]}")
        print(f"           got      date={tx.date} debit={tx.debit} credit={tx.credit} balance={tx.balance}")


def main():
    base = ROOT / "data"
    for name, img_name, csv_name in DATASETS:
        img_path = base / img_name
        csv_path = base / csv_name
        if not img_path.exists():
            print(f"Missing {img_path}. Run tools/simulate_scan.py first.")
            continue
        print(f"\n================ {name} ================")
        truth = load_ground_truth(csv_path)
        png_bytes = img_path.read_bytes()
        pil_img = Image.open(img_path)
        upscaled = upscale_2x(png_bytes)

        report("A) RAW default", pytesseract.image_to_string(pil_img), truth)
        report("E) RAW + psm6", pytesseract.image_to_string(pil_img, config="--psm 6"), truth)
        report("D) UPSCALED + psm6", pytesseract.image_to_string(upscaled, config="--psm 6"), truth)


if __name__ == "__main__":
    main()