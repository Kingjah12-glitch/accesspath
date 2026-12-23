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
    # Updated to check the new standardized error format
    assert "Unknown operation" in r.json()["message"]


def test_query_llm_failure(monkeypatch):
    async def broken(question):
        raise ValueError("LLM returned invalid JSON")
    monkeypatch.setattr("app.main.get_llm_command", broken)
    r = c.post("/query", json={"question": "anything", "transactions": TXS})
    assert r.status_code == 500
    # Updated to check the new standardized error format
    assert "Query processing failed" in r.json()["message"]


def test_query_matching_returns_exact_totals(monkeypatch):
    _mock_llm(monkeypatch, {"operation": "matching", "parameters": {"keyword": "pos"}})
    body = c.post("/query", json={"question": "pos?", "transactions": TXS}).json()
    assert body["totals"] == {"in": "0.00", "out": "15000.00"}
    assert "\u20a615,000.00" in body["user_message"]


def test_query_matching_nothing_says_so(monkeypatch):
    _mock_llm(monkeypatch, {"operation": "matching", "parameters": {"keyword": "zzz"}})
    body = c.post("/query", json={"question": "zzz?", "transactions": TXS}).json()
    assert body["result"] == [] and "no transactions" in body["user_message"]


def test_offline_fallback_without_key(monkeypatch):
    import app.query as q
    monkeypatch.setattr(q, "OPENROUTER_API_KEY", "")
    r = c.post("/query", json={"question": "Show everything above 10,000", "transactions": TXS})
    assert r.status_code == 200 and r.json()["operation_used"] == "above"
    r = c.post("/query", json={"question": "How much on airtime?", "transactions": TXS})
    assert r.json()["operation_used"] == "matching"



def test_airtime_also_finds_mobile_recharge(monkeypatch):
    txs = [
        {"date": "2026-10-01", "description": "Mobile Recharge MTN", "debit": "1000.00", "credit": "0.00", "balance": "9000.00"},
        {"date": "2026-10-02", "description": "Airtime Purchase", "debit": "500.00", "credit": "0.00", "balance": "8500.00"},
        {"date": "2026-10-03", "description": "POS Purchase", "debit": "2000.00", "credit": "0.00", "balance": "6500.00"},
    ]
    _mock_llm(monkeypatch, {"operation": "matching", "parameters": {"keyword": "airtime"}})
    body = c.post("/query", json={"question": "airtime?", "transactions": txs}).json()
    assert len(body["result"]) == 2 and body["totals"]["out"] == "1500.00"


def test_rule_fallback_understands_recharge_and_topup():
    from app.query import rule_based_command
    assert rule_based_command("how much did I spend on mobile recharge")["parameters"]["keyword"] == "airtime"
    assert rule_based_command("show my top-up")["parameters"]["keyword"] == "airtime"
