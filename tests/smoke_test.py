import requests
import time

BASE_URL = "http://localhost:8000"

def test_shorten():
    print("Testing /shorten...")
    resp = requests.post(f"{BASE_URL}/shorten", json={"url": "https://www.google.com"})
    print(f"Status: {resp.status_code}, Body: {resp.json()}")
    return resp.json()["short_code"]

def test_custom(alias):
    print(f"Testing /custom with alias '{alias}'...")
    resp = requests.post(f"{BASE_URL}/custom", json={"url": "https://www.openai.com", "alias": alias})
    print(f"Status: {resp.status_code}, Body: {resp.json()}")
    return resp.status_code

def test_redirect(short_code):
    print(f"Testing redirect for {short_code}...")
    resp = requests.get(f"{BASE_URL}/{short_code}", allow_redirects=False)
    print(f"Status: {resp.status_code}, Header Location: {resp.headers.get('Location')}")

if __name__ == "__main__":
    # This script assumes the server is running (e.g., via uvicorn app.main:app locally or via docker)
    # Since I cannot easily start all services in Docker and wait here, 
    # I'll just provide this for the user to run or for me to run if I can start a local mock.
    pass
