import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

import cv2
import numpy as np
import pytesseract

from .schemas import Transaction
from .extract import UnreadablePDF


# Evidence: tools/compare_preprocessing.py (fixed-seed degraded photos, both layouts)
# - denoise + adaptive threshold: HARMFUL (0/25 rows parsed) -> removed
# - 2x upscale + --psm 6: 25/25 rows, balances_check True on layouts A and B
_MIN_WIDTH_FOR_OCR = 2000  # ~300 DPI equivalent for A4; below this we upscale


def preprocess_image(image_bytes: bytes) -> np.ndarray:
    """Decode to grayscale and upscale low-resolution images toward ~300 DPI.

    The width guard is a pragmatic latency/memory safety for high-res phone
    photos; the benchmark itself covered 150 DPI inputs.
    """
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise UnreadablePDF("Could not decode image file.")
    h, w = img.shape[:2]
    if w < _MIN_WIDTH_FOR_OCR:
        img = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    return img


def extract_from_image(image_bytes: bytes) -> list[Transaction]:
    """Extracts transactions from an image using the validated OCR configuration."""
    try:
        processed_img = preprocess_image(image_bytes)
        # psm 6: treat page as a uniform text block -> row-wise table output
        text = pytesseract.image_to_string(processed_img, config="--psm 6")
        transactions = _parse_ocr_text(text)

        if not transactions:
            raise UnreadablePDF("No transactions could be parsed from this image.")

        return transactions
    except UnreadablePDF:
        raise
    except Exception as e:
        raise UnreadablePDF(f"OCR processing failed: {str(e)}")


def _parse_ocr_text(text: str) -> list[Transaction]:
    """Parses raw OCR text into Transaction objects using column-aware heuristics."""
    transactions = []
    lines = text.split('\n')

    # Tolerate leading grid-line artifacts (|, quotes, whitespace) before the date
    date_pattern = re.compile(r"""^[\s|"'“”]*(\d{4}-\d{2}-\d{2})""")
    number_pattern = re.compile(r'[\d,]+\.?\d*')

    for line in lines:
        date_match = date_pattern.search(line)
        if date_match:
            date_str = date_match.group(1)
            try:
                parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                continue

            rest_of_line = line[date_match.end():].strip()
            raw_numbers = number_pattern.findall(rest_of_line)

            amounts = []
            for num in raw_numbers:
                clean_num = num.strip('“”"\'`*—-=;:')
                try:
                    val = Decimal(clean_num.replace(',', ''))
                    amounts.append(val)
                except (InvalidOperation, ValueError):
                    continue

            if len(amounts) >= 3:
                debit = amounts[-3]
                credit = amounts[-2]
                balance = amounts[-1]

                first_num_match = number_pattern.search(rest_of_line)
                if first_num_match:
                    description = rest_of_line[:first_num_match.start()].strip()
                else:
                    description = "OCR Extracted"

                description = description.strip('“”"\'`*—-=;:')

                transactions.append(Transaction(
                    date=parsed_date,
                    description=description or "Unknown Transaction",
                    debit=debit,
                    credit=credit,
                    balance=balance
                ))

    return transactions