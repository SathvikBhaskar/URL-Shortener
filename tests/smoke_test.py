import requests

BASE_URL = "http://localhost:8000"


def test_shorten():
    print("Shortening https://www.google.com ...")
    resp = requests.post(f"{BASE_URL}/api/shorten", json={"url": "https://www.google.com"})
    print(f"  status={resp.status_code} body={resp.json()}")
    resp.raise_for_status()
    return resp.json()["short_code"]


def test_redirect(short_code):
    print(f"Following {short_code} ...")
    resp = requests.get(f"{BASE_URL}/{short_code}", allow_redirects=False)
    print(f"  status={resp.status_code} location={resp.headers.get('Location')}")
    assert resp.status_code == 302


def test_unknown_code():
    print("Requesting a code that does not exist ...")
    resp = requests.get(f"{BASE_URL}/zzzzzzzzzzzz", allow_redirects=False)
    print(f"  status={resp.status_code}")
    assert resp.status_code == 404


if __name__ == "__main__":
    code = test_shorten()
    test_redirect(code)
    test_unknown_code()
    print("\nSmoke test passed.")
