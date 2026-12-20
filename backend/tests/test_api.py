from fastapi.testclient import TestClient
from app.main import app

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
    from make_synthetic import make_rows, pdf # type: ignore
    p = tmp_path / "s.pdf"
    pdf(make_rows(0), str(p), "A")
    r = c.post("/documents", files={"file": ("s.pdf", p.read_bytes(), "application/pdf")})
    body = r.json()
    assert body["transactions"] == 25 and body["balances_check"] is True