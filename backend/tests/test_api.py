from decimal import Decimal
from datetime import date

from fastapi.testclient import TestClient
from app.main import app
from app.schemas import Transaction, Diagnostics

c = TestClient(app)


def test_health():
    assert c.get("/health").json() == {"status": "ok"}


def test_bad_pdf_is_rejected_clearly():
    r = c.post("/documents", files={"file": ("s.pdf", b"abc", "application/pdf")})
    assert r.status_code == 422


def test_unsupported_type_is_received_not_parsed():
    r = c.post("/documents", files={"file": ("notes.txt", b"abc", "text/plain")})
    assert r.status_code == 200
    assert r.json()["status"] == "received_not_parsed"


def test_invalid_image_is_rejected_clearly():
    # .jpg now routes to OCR; garbage bytes must fail cleanly, not crash.
    r = c.post("/documents", files={"file": ("s.jpg", b"abc", "image/jpeg")})
    assert r.status_code == 422


def test_real_pdf_returns_summary(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from make_synthetic import make_rows, pdf
    p = tmp_path / "s.pdf"
    pdf(make_rows(0), str(p), "A")
    r = c.post("/documents", files={"file": ("s.pdf", p.read_bytes(), "application/pdf")})
    body = r.json()
    assert body["transactions"] == 25 and body["balances_check"] is True


def test_scanned_pdf_falls_back_to_ocr(monkeypatch):
    # 1. Simulate pdfplumber finding nothing (scanned PDF)
    monkeypatch.setattr("app.main.extract_transactions", lambda data: ([], Diagnostics()))
    
    # 2. Simulate pdf2image succeeding with a dummy image
    from PIL import Image
    monkeypatch.setattr("app.main.convert_from_bytes", lambda data: [Image.new('RGB', (10, 10))])
    
    # 3. Simulate OCR finding a transaction (returns tuple)
    def mock_ocr(data):
        return [Transaction(date=date(2026,1,1), description="Scanned Tx", debit=Decimal("10"), credit=Decimal("0"), balance=Decimal("10"))], Diagnostics()
    monkeypatch.setattr("app.main.extract_from_image", mock_ocr)
    
    # 4. Upload any dummy PDF bytes
    r = c.post("/documents", files={"file": ("scan.pdf", b"%PDF-1.4 dummy", "application/pdf")})
    
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "success"
    assert body["transactions"] == 1
    assert "Successfully processed 1 transactions" in body["user_message"]


def test_upload_returns_items_for_the_app(tmp_path):
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
    from make_synthetic import make_rows, pdf
    p = tmp_path / "s.pdf"
    pdf(make_rows(0), str(p), "A")
    body = c.post("/documents", files={"file": ("s.pdf", p.read_bytes(), "application/pdf")}).json()
    assert len(body["items"]) == body["transactions"] == 25
    # the app can send these straight back to /query
    r = c.post("/query", json={"question": "above 10,000", "transactions": body["items"]})
    assert r.status_code == 200
