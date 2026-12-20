import httpx
import json
from pathlib import Path

def test_query():
    url = "http://127.0.0.1:8000/query"
    
    mock_transactions = [
        {"date": "2026-10-02", "description": "Salary", "debit": "0.00", "credit": "50000.00", "balance": "50000.00"},
        {"date": "2026-10-04", "description": "POS Purchase", "debit": "15000.00", "credit": "0.00", "balance": "35000.00"},
        {"date": "2026-10-06", "description": "Airtime", "debit": "1000.00", "credit": "0.00", "balance": "34000.00"}
    ]
    
    payload = {
        "question": "Show me all transactions above 10000",
        "transactions": mock_transactions
    }
    
    print(f"Sending query: '{payload['question']}'")
    print("Waiting for LLM response (free models can take 10-20 seconds)...")
    
    # Increased timeout to 30 seconds to accommodate free model latency
    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, json=payload)
    
    print(f"\nStatus Code: {response.status_code}")
    
    if response.status_code == 200:
        print("Response JSON:")
        print(json.dumps(response.json(), indent=2))
    else:
        print("Error Response:")
        print(response.text)

if __name__ == "__main__":
    test_query()