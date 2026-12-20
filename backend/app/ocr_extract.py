import io
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from PIL import Image
import pytesseract

from .schemas import Transaction
from .extract import UnreadablePDF


def extract_from_image(image_bytes: bytes) -> list[Transaction]:
    """
    Extracts transactions from an image using Tesseract OCR.
    Returns a list of Transaction objects or raises UnreadablePDF if parsing fails.
    """
    try:
        image = Image.open(io.BytesIO(image_bytes))
        text = pytesseract.image_to_string(image)
        transactions = _parse_ocr_text(text)
        
        if not transactions:
            raise UnreadablePDF("No transactions could be parsed from this image.")
        
        return transactions
    except Exception as e:
        raise UnreadablePDF(f"OCR processing failed: {str(e)}")


def _parse_ocr_text(text: str) -> list[Transaction]:
    """
    Parses raw OCR text into Transaction objects by looking for the 
    Date at the start of the line, and the last 3 numbers as Debit, Credit, Balance.
    """
    transactions = []
    lines = text.split('\n')
    
    # Match date at the very beginning of a line (e.g., 2026-10-02)
    date_pattern = re.compile(r'^(\d{4}-\d{2}-\d{2})')
    # Match currency-like numbers (digits, optional commas, optional decimal)
    number_pattern = re.compile(r'[\d,]+\.?\d*')
    
    for line in lines:
        date_match = date_pattern.search(line)
        if date_match:
            date_str = date_match.group(1)
            try:
                parsed_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                continue
            
            # Get everything after the date
            rest_of_line = line[date_match.end():].strip()
            
            # Find all number-like strings in the rest of the line
            raw_numbers = number_pattern.findall(rest_of_line)
            
            amounts = []
            for num in raw_numbers:
                # Strip common OCR artifacts attached to numbers
                clean_num = num.strip('“”"\'`*—-=;:')
                try:
                    # Remove commas for Decimal conversion
                    val = Decimal(clean_num.replace(',', ''))
                    amounts.append(val)
                except (InvalidOperation, ValueError):
                    continue
            
            # We expect at least 3 amounts: Debit, Credit, Balance
            if len(amounts) >= 3:
                debit = amounts[-3]
                credit = amounts[-2]
                balance = amounts[-1]
                
                # Extract description: everything before the first number
                first_num_match = number_pattern.search(rest_of_line)
                if first_num_match:
                    description = rest_of_line[:first_num_match.start()].strip()
                else:
                    description = "OCR Extracted"
                
                # Clean up stray punctuation from the description
                description = description.strip('“”"\'`*—-=;:')
                
                transactions.append(Transaction(
                    date=parsed_date,
                    description=description or "Unknown Transaction",
                    debit=debit,
                    credit=credit,
                    balance=balance
                ))
    
    return transactions