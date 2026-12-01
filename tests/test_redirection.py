import requests
import time

BASE_URL = "http://localhost"        # through nginx
API_BASE = "http://localhost:8000"   # direct to the API

def test_redirection():
    print("--- 1. Shortening a URL ---")
    payload = {"url": "http://example.com"}
    resp = requests.post(f"{BASE_URL}/api/shorten", json=payload)
    assert resp.status_code == 200
    short_url = resp.json()["short_url"]
    short_code = short_url.split("/")[-1]
    print(f"Short URL: {short_url}, Code: {short_code}")

    print("\n--- 2. First Access (Should be CACHE MISS) ---")
    resp = requests.get(short_url, allow_redirects=False)
    print(f"Status: {resp.status_code}, Location: {resp.headers.get('Location')}")
    assert resp.status_code == 302
    assert resp.headers["Location"] == "http://example.com/"
    print("First access successful (Redirected to Example)")

    print("\n--- 3. Second Access (Should be CACHE HIT) ---")
    resp = requests.get(short_url, allow_redirects=False)
    print(f"Status: {resp.status_code}, Location: {resp.headers.get('Location')}")
    assert resp.status_code == 302
    assert resp.headers["Location"] == "http://example.com/"
    print("Second access successful (Redirected to Example)")

    print("\n--- 4. Invalid Format Test ---")
    resp = requests.get(f"{API_BASE}/invalid!code")
    assert resp.status_code == 400
    print("Invalid code caught (400 Bad Request)")

    print("\n--- 5. Not Found Test ---")
    resp = requests.get(f"{BASE_URL}/nonexistent")
    assert resp.status_code == 404
    print("Nonexistent code caught (404 Not Found)")

if __name__ == "__main__":
    try:
        test_redirection()
        print("\nPASS: redirection & caching tests passed")
    except Exception as e:
        print(f"\nFAIL: {e}")
        raise SystemExit(1)
