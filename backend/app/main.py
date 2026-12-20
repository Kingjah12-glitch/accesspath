from fastapi import FastAPI, File, HTTPException, UploadFile

from .schemas import ExtractionResponse
from .calc import balances_consistent, summarise
from .extract import UnreadablePDF, extract_transactions
from .ocr_extract import extract_from_image

app = FastAPI(title="AccessPath API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", response_model=ExtractionResponse)
async def upload_document(file: UploadFile = File(...)):
    data = await file.read()
    filename = file.filename or "unknown_file"
    filename_lower = filename.lower()
    
    # 1. Handle image files with OCR
    if filename_lower.endswith(('.jpg', '.jpeg', '.png', '.bmp', '.tiff')):
        try:
            txs = extract_from_image(data)
        except UnreadablePDF as e:
            raise HTTPException(422, str(e))
        
        if not txs:
            raise HTTPException(422, "Could not read any transactions from this image.")
        
        opening = txs[0].balance - txs[0].credit + txs[0].debit
        is_consistent = balances_consistent(txs, opening)
        
        return ExtractionResponse(
            status="success",
            filename=filename,
            user_message=f"Successfully processed {len(txs)} transactions from image.",
            transactions=len(txs),
            summary=summarise(txs),
            balances_check=is_consistent
        )
    
    # 2. Handle PDF files
    if not filename_lower.endswith(".pdf"):
        return ExtractionResponse(
            status="received_not_parsed",
            filename=filename,
            user_message="Unsupported file type. Please upload a PDF or image.",
            transactions=0
        )
    
    # 3. Existing PDF extraction logic
    try:
        txs = extract_transactions(data)
    except UnreadablePDF as e:
        raise HTTPException(422, f"Unreadable PDF: {str(e)}. Please ensure the file is a valid, text-based PDF.")
    
    if not txs:
        raise HTTPException(422, "No transactions found. The PDF may be a scanned image or have an unsupported layout.")
    
    opening = txs[0].balance - txs[0].credit + txs[0].debit
    is_consistent = balances_consistent(txs, opening)
    
    return ExtractionResponse(
        status="success",
        filename=filename,
        user_message=f"Successfully processed {len(txs)} transactions.",
        transactions=len(txs),
        summary=summarise(txs),
        balances_check=is_consistent
    )