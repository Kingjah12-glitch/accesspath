from decimal import Decimal

from fastapi.testclient import TestClient

from app.main import app

c = TestClient(app)

TXS = [
    {"date": "2026-10-01", "description": "Salary",
     "debit": "0.00", "credit": "50000.00", "balance": "50000.00"},
    {"date": "2026-10-02", "description": "POS Purchase",
     "debit": "15000.00", "credit": "0.00", "balance": "35000.00"},
    {"date": "2026-10-03", "description": "Airtime",
     "debit": "1000.00", "credit": "0.00", "balance": "34000.00"},
]


def _mock_llm(monkeypatch, command):
    async def fake(question):
        return command
    monkeypatch.setattr("app.main.get_llm_command", fake)


def test_query_above(monkeypatch):
    # amount as float exercises the float -> str -> Decimal conversion path
    _mock_llm(monkeypatch, {"operation": "above", "parameters": {"amount": 10000.0}})
    r = c.post("/query", json={"question": "above 10000?", "transactions": TXS})
    assert r.status_code == 200
    body = r.json()
    assert body["operation_used"] == "above"
    assert {t["description"] for t in body["result"]} == {"Salary", "POS Purchase"}
    assert "2" in body["user_message"]


def test_query_summarise(monkeypatch):
    _mock_llm(monkeypatch, {"operation": "summarise", "parameters": {}})
    r = c.post("/query", json={"question": "summary please", "transactions": TXS})
    assert r.status_code == 200
    body = r.json()
    assert body["operation_used"] == "summarise"
    assert body["result"]["count"] == 3
    assert Decimal(body["result"]["total_in"]) == Decimal("50000")
    assert Decimal(body["result"]["total_out"]) == Decimal("16000")


def test_query_matching(monkeypatch):
    # Lowercase description keeps this independent of matching()'s case handling.
    # calc.py's own tests cover its semantics; here we test endpoint wiring.
    txs = [{"date": "2026-10-01", "description": "salary payment",
            "debit": "0.00", "credit": "50000.00", "balance": "50000.00"}]
    _mock_llm(monkeypatch, {"operation": "matching", "parameters": {"keyword": "salary"}})
    r = c.post("/query", json={"question": "find salary", "transactions": txs})
    assert r.status_code == 200
    body = r.json()
    assert body["operation_used"] == "matching"
    assert len(body["result"]) == 1


def test_query_unknown_operation(monkeypatch):
    _mock_llm(monkeypatch, {"operation": "delete_everything", "parameters": {}})
    r = c.post("/query", json={"question": "delete all", "transactions": TXS})
    assert r.status_code == 500
    assert "Unknown operation" in r.json()["detail"]


def test_query_llm_failure(monkeypatch):
    async def broken(question):
        raise ValueError("LLM returned invalid JSON")
    monkeypatch.setattr("app.main.get_llm_command", broken)
    r = c.post("/query", json={"question": "anything", "transactions": TXS})
    assert r.status_code == 500
    assert "Query processing failed" in r.json()["detail"]