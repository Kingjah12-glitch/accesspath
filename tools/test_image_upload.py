import httpx
import json
from pathlib import Path


def test_upload():
    url = "http://127.0.0.1:8000/documents"
    file_path = Path("data/statement_0_layoutA_noisy_gray.png")

    if not file_path.exists():
        print(f"Error: {file_path} not found. Run tools/simulate_scan.py first.")
        return

    print(f"Uploading {file_path.name} to {url}...")

    with open(file_path, "rb") as f:
        files = {"file": (file_path.name, f, "image/png")}
        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, files=files)

    print(f"\nStatus Code: {response.status_code}")
    print("Response JSON:")
    print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    test_upload()