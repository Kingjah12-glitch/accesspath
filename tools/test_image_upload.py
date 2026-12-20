import httpx
from pathlib import Path

def test_upload():
    url = "http://127.0.0.1:8000/documents"
    # Use the noisy image we generated earlier
    file_path = Path("data/statement_0_noisy.png")
    
    if not file_path.exists():
        print(f"Error: {file_path} not found. Run simulate_scan.py first.")
        return

    print(f"Uploading {file_path.name} to {url}...")
    
    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f, "image/png")}
        with httpx.Client() as client:
            response = client.post(url, files=files)
    
    print(f"\nStatus Code: {response.status_code}")
    print("Response JSON:")
    
    # Pretty print the JSON response
    import json
    print(json.dumps(response.json(), indent=2))

if __name__ == "__main__":
    test_upload()