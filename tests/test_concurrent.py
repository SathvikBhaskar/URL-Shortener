import threading

import requests

URL = "http://localhost:8000/api/shorten"
THREADS = 100


def hit():
    try:
        resp = requests.post(URL, json={"url": "https://example.com"}, timeout=10)
        if resp.status_code != 200:
            print(f"  error: {resp.status_code} - {resp.text[:120]}")
    except Exception as exc:  # noqa: BLE001
        print(f"  connection failed: {exc}")


if __name__ == "__main__":
    print(f"Firing {THREADS} concurrent writes at {URL} ...")
    threads = [threading.Thread(target=hit) for _ in range(THREADS)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("Done.")
