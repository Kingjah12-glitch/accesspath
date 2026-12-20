import re
from datetime import datetime
from decimal import Decimal, InvalidOperation

import cv2
import numpy as np
import pytesseract

from .schemas import Transaction, Diagnostics
from .extract import UnreadablePDF

_MIN_WIDTH_FOR_OCR = 2000

def preprocess_image(image_bytes: bytes) -> np.ndarray:
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise UnreadablePDF("Could not decode image file.")
    h, w = img.shape[:2]
    if w < _MIN_WIDTH_FOR_OCR:
        img = cv2.resize(img, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    return img

def extract_from_image(image_bytes: bytes) -> tuple[list[Transaction], Diagnostics]:
    try:
        processed_img = preprocess_image(image_bytes)
        text = pytesseract.image_to_string(processed_img, config="--psm 6")
        transactions, skipped = _parse_ocr_text(text)
        
        if not transactions:
            raise UnreadablePDF("No transactions could be parsed from this image.")
            
        diag = Diagnostics(skipped_rows=len(skipped), skipped_reasons=skipped)
        return transactions, diag
    except UnreadablePDF:
        raise
    except Exception as e:
        raise UnreadablePDF(f"OCR processing failed: {str(e)}")

def _parse_ocr_text(text: str) -> tuple[list[Transaction], list[str]]:
    transactions = []
    skipped = []
    lines = text.split('\n')
    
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
            else:
                skipped.append(f"Row missing amounts: {line[:40]}")
    
    return transactions, skipped