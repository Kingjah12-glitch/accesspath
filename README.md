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
