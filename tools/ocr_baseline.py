import csv
import os
from pathlib import Path
from pdf2image import convert_from_path
import pytesseract

# Point to your Tesseract installation if it's not in the system PATH
# pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

def evaluate_ocr(pdf_path, csv_path):
    """Converts a PDF to images and runs Tesseract to compare against ground truth."""
    print(f"Evaluating: {pdf_path}")
    
    # 1. Convert PDF page to image (300 DPI for better accuracy)
    images = convert_from_path(pdf_path, dpi=300)
    if not images:
        print("Error: Could not convert PDF to image.")
        return

    # 2. Run OCR on the first page
    text = pytesseract.image_to_string(images[0])
    
    # 3. Load Ground Truth
    ground_truth = []
    with open(csv_path, newline='') as f:
        reader = csv.reader(f)
        next(reader) # Skip header
        for row in reader:
            ground_truth.append(row)

    # 4. Simple Evaluation: Check if dates from CSV appear in OCR text
    matches = 0
    total = len(ground_truth)
    
    for row in ground_truth:
        date_str = row[0] # e.g., "2026-10-03"
        # Simple check: does the date string exist in the raw OCR output?
        if date_str in text:
            matches += 1
            
    accuracy = (matches / total) * 100 if total > 0 else 0
    print(f"Results: {matches}/{total} dates found ({accuracy:.1f}% accuracy)")
    print("-" * 20)

if __name__ == "__main__":
    # Test against the first synthetic statement
    base_dir = Path(__file__).resolve().parents[1] / "data"
    pdf_file = base_dir / "statement_0_layoutA.pdf"
    csv_file = base_dir / "statement_0_layoutA.csv"
    
    if pdf_file.exists() and csv_file.exists():
        evaluate_ocr(str(pdf_file), str(csv_file))
    else:
        print("Synthetic data not found. Run 'python tools/make_synthetic.py 4' first.")