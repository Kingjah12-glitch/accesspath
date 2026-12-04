from fastapi import FastAPI, File, HTTPException, UploadFile

from .calc import balances_consistent, summarise
from .extract import UnreadablePDF, extract_transactions

app = FastAPI(title="AccessPath API")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents")
async def upload_document(file: UploadFile = File(...)):
    data = await file.read()
    if not (file.filename or "").lower().endswith(".pdf"):
        # Photos/scans: OpenCV + OCR path comes next.
        return {"filename": file.filename, "bytes": len(data), "status": "received_not_parsed"}
    try:
        txs = extract_transactions(data)
    except UnreadablePDF as e:
        raise HTTPException(422, str(e))
    if not txs:
        raise HTTPException(422, "Could not read any transactions from this PDF.")
    opening = txs[0].balance - txs[0].credit + txs[0].debit
    return {
        "filename": file.filename,
        "transactions": len(txs),
        "summary": summarise(txs),
        "balances_check": balances_consistent(txs, opening),
    }
