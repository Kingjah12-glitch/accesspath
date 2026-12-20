from fastapi import FastAPI, File, HTTPException, UploadFile

from .schemas import ExtractionResponse
from .calc import balances_consistent, summarise
from .extract import UnreadablePDF, extract_transactions

app = FastAPI(title="AccessPath API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents", response_model=ExtractionResponse)
async def upload_document(file: UploadFile = File(...)):
    data = await file.read()
    filename = file.filename or "unknown_file"
    
    # 1. Handle non-PDF files (future OCR path)
    if not filename.lower().endswith(".pdf"):
        return ExtractionResponse(
            status="received_not_parsed",
            filename=filename,
            user_message="File received. Image and scanned document processing is coming soon.",
            transactions=0
        )
    
    # 2. Attempt extraction
    try:
        txs = extract_transactions(data)
    except UnreadablePDF as e:
        raise HTTPException(
            status_code=422, 
            detail=f"Unreadable PDF: {str(e)}. Please ensure the file is a valid, text-based PDF."
        )
    
    # 3. Handle empty extraction
    if not txs:
        raise HTTPException(
            status_code=422, 
            detail="No transactions found. The PDF may be a scanned image or have an unsupported layout."
        )
    
    # 4. Calculate deterministic metrics
    opening = txs[0].balance - txs[0].credit + txs[0].debit
    is_consistent = balances_consistent(txs, opening)
    
    # 5. Return structured, frontend-friendly response
    return ExtractionResponse(
        status="success",
        filename=filename,
        user_message=f"Successfully processed {len(txs)} transactions.",
        transactions=len(txs),
        summary=summarise(txs),
        balances_check=is_consistent
    )