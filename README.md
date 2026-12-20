# AccessPath (Team Pathfinders)

Voice-first assistant for blind and low-vision Nigerians: Statement Reader + Form Guide.
Synthetic data only. All money maths is plain Python (Decimal), never the AI.

## Run
    cp .env.example .env        # fill in values, never commit .env
    docker compose up --build   # API at http://localhost:8000/docs

## Without Docker
    python -m venv .venv && source .venv/bin/activate
    pip install -r backend/requirements.txt
    cd backend && pytest -q && uvicorn app.main:app --reload

## Make fake statements (PDF + ground-truth CSV)
    python tools/make_synthetic.py 4

## Next steps
1. (done) PDF extraction in backend/app/extract.py; tested against synthetic ground truth
2. Photo path: OpenCV clean-up -> Tesseract / PaddleOCR
3. Question -> structured query via OpenRouter; run it with calc.py
4. Flutter app: upload screen, TalkBack labels, flutter_tts


## Frontend Integration Guide

The AccessPath backend provides a REST API for document extraction, validation, and natural language querying. 

### Base URL
`http://127.0.0.1:8000` (Local development)

### 1. Document Upload: `POST /documents`
Upload a digital PDF, scanned PDF, or image (JPG, PNG).

**Response (Success):**
```json
{
  "status": "success",
  "filename": "statement.pdf",
  "user_message": "Successfully processed 25 transactions.",
  "transactions": 25,
  "summary": {
    "count": 25,
    "total_in": "196004.00",
    "total_out": "316993.00",
    "largest_in": "47880.00",
    "largest_out": "52439.50"
  },
  "balances_check": true,
  "diagnostics": {
    "skipped_rows": 2,
    "skipped_reasons": ["Unreadable table row: missing date"],
    "anomalies": []
  }
}