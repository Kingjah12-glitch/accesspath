from fastapi import FastAPI, File, HTTPException, UploadFile

from .schemas import ExtractionResponse
from .calc import balances_consistent, summarise
from .extract import UnreadablePDF, extract_transactions
from .query import get_llm_command, execute_command
from .schemas import QueryRequest, QueryResponse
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

@app.post("/query", response_model=QueryResponse)
async def query_documents(request: QueryRequest):
    try:
        # 1. Get structured intent from LLM (LLM sees ONLY the question)
        command = await get_llm_command(request.question)
        
        # 2. Execute deterministically (LLM never touches the data or math)
        result = execute_command(command, request.transactions)
        
        if result["status"] == "error":
            raise ValueError(result["message"])
        
        # 3. Generate a friendly, TTS-ready message based on the operation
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
            question=request.question,
            operation_used=op,
            user_message=msg,
            result=result["data"]
        )
    except Exception as e:
        from fastapi import HTTPException
        raise HTTPException(status_code=500, detail=f"Query processing failed: {str(e)}")