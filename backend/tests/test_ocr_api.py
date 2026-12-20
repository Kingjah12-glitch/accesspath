from datetime import date
from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app
from app.extract import UnreadablePDF
from app.schemas import Transaction, Diagnostics

c = TestClient(app)


def _fake_transactions():
    return [
        Transaction(date=date(2026, 10, 1), description="Salary",
                    debit=Decimal("0"), credit=Decimal("50000.00"), balance=Decimal("50000.00")),
        Transaction(date=date(2026, 10, 2), description="POS Purchase",
                    debit=Decimal("15000.00"), credit=Decimal("0"), balance=Decimal("35000.00")),
        Transaction(date=date(2026, 10, 3), description="Airtime",
                    debit=Decimal("1000.00"), credit=Decimal("0"), balance=Decimal("34000.00")),
    ]


def test_image_upload_success(monkeypatch):
    # OCR engine mocked: we test endpoint wiring, not Tesseract itself.
    # Now returns a tuple: (transactions, diagnostics)
    monkeypatch.setattr("app.main.extract_from_image", lambda data: (_fake_transactions(), Diagnostics()))
    r = c.post("/documents", files={"file": ("scan.png", b"fake-image-bytes", "image/png")})
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "success"
    assert body["transactions"] == 3
    assert body["balances_check"] is True
    assert "image" in body["user_message"]
    assert body["summary"]["count"] == 3


def test_image_upload_unreadable(monkeypatch):
    def boom(data):
        raise UnreadablePDF("Image is too blurry to read.")
    monkeypatch.setattr("app.main.extract_from_image", boom)
    r = c.post("/documents", files={"file": ("scan.png", b"fake", "image/png")})
    assert r.status_code == 422


def test_image_upload_empty(monkeypatch):
    monkeypatch.setattr("app.main.extract_from_image", lambda data: ([], Diagnostics()))
    r = c.post("/documents", files={"file": ("scan.png", b"fake", "image/png")})
    assert r.status_code == 422