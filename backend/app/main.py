import io
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pdf2image import convert_from_bytes

from .schemas import ExtractionResponse, QueryRequest, QueryResponse, Diagnostics
from .calc import balances_consistent, summarise, find_anomalies
from .extract import UnreadablePDF, extract_transactions
from .query import get_llm_command, execute_command
from .ocr_extract import extract_from_image

app = FastAPI(title="AccessPath API")

# --- CORS & Error Handling Middleware ---
# Allow all origins for local development. In production, restrict to frontend URL.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    """Standardize all HTTP errors into a predictable JSON format for the frontend."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "message": str(exc.detail)},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    """Simplify Pydantic validation errors into a clean message."""
    return JSONResponse(
        status_code=422,
        content={
            "status": "error", 
            "message": "Invalid request format.", 
            "details": exc.errors()
        },
    )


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
            txs, diag = extract_from_image(data)
        except UnreadablePDF as e:
            raise HTTPException(422, str(e))
        
        if not txs:
            raise HTTPException(422, "Could not read any transactions from this image.")
        
        diag.anomalies = find_anomalies(txs)
        opening = txs[0].balance - txs[0].credit + txs[0].debit
        is_consistent = balances_consistent(txs, opening)
        
        return ExtractionResponse(
            status="success", filename=filename,
            user_message=f"Successfully processed {len(txs)} transactions from image.",
            transactions=len(txs), summary=summarise(txs),
            balances_check=is_consistent, diagnostics=diag
        )
    
    # 2. Handle unsupported file types
    if not filename_lower.endswith(".pdf"):
        return ExtractionResponse(
            status="received_not_parsed", filename=filename,
            user_message="Unsupported file type. Please upload a PDF or image.",
            transactions=0
        )
    
    # 3. Attempt digital PDF extraction (pdfplumber)
    txs = []
    diag = Diagnostics()
    try:
        txs, diag = extract_transactions(data)
    except UnreadablePDF:
        pass
        
    # 4. Fallback: treat as scanned PDF and run through OCR
    if not txs:
        try:
            images = convert_from_bytes(data)
            for img in images:
                img_bytes = io.BytesIO()
                img.save(img_bytes, format='PNG')
                try:
                    page_txs, page_diag = extract_from_image(img_bytes.getvalue())
                    txs.extend(page_txs)
                    diag.skipped_rows += page_diag.skipped_rows
                    diag.skipped_reasons.extend(page_diag.skipped_reasons)
                except UnreadablePDF:
                    continue
        except Exception:
            raise HTTPException(422, "No transactions found. The PDF may be a scanned image with an unsupported layout.")
            
    if not txs:
        raise HTTPException(422, "No transactions found in this PDF.")
    
    diag.anomalies = find_anomalies(txs)
    opening = txs[0].balance - txs[0].credit + txs[0].debit
    is_consistent = balances_consistent(txs, opening)
    
    return ExtractionResponse(
        status="success", filename=filename,
        user_message=f"Successfully processed {len(txs)} transactions.",
        transactions=len(txs), summary=summarise(txs),
        balances_check=is_consistent, diagnostics=diag
    )

@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    try:
        command = await get_llm_command(request.question)
        result = execute_command(command, request.transactions)
        
        if result["status"] == "error":
            raise ValueError(result["message"])
        
        op = command["operation"]
        if op == "summarise":
            data = result["data"]
            msg = f"Summary complete. {data['count']} transactions. Total money in is {data['total_in']}, and total money out is {data['total_out']}."
        elif op == "above":
            amt = command["parameters"].get("amount", 0)
            msg = f"Found {len(result['data'])} transactions greater than {amt}."
        elif op == "matching":
            kw = command["parameters"].get("keyword", "")
            msg = f"Found {len(result['data'])} transactions matching '{kw}'."
        else:
            msg = "Query processed successfully."

        return QueryResponse(
            question=request.question, operation_used=op,
            user_message=msg, result=result["data"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")