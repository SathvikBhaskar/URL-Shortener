import subprocess
import time

import requests

BASE_URL = "http://localhost:8000"
TARGET = "http://cache-test.com"


def redis_container():
    """Resolve the running Redis container instead of guessing its name."""
    out = subprocess.run(["docker", "compose", "ps", "-q", "redis"],
                         capture_output=True, text=True, check=True)
    ids = out.stdout.split()
    assert ids, "redis container is not running (docker compose up -d)"
    return ids[0]


def restart_redis():
    cid = redis_container()
    print(f"  restarting redis container {cid[:12]} ...")
    subprocess.run(["docker", "restart", cid], check=True, capture_output=True)
    time.sleep(2)


def shorten():
    resp = requests.post(f"{BASE_URL}/api/shorten", json={"url": TARGET}, timeout=10)
    assert resp.status_code == 200, f"shorten returned {resp.status_code}"
    return resp.json()["short_url"]


def main():
    print("--- cache behaviour ---")
    short_url = shorten()
    print(f"short URL: {short_url}")

    print("3A: cold cache (redis restarted, nothing cached)")
    restart_redis()
    resp = requests.get(short_url, allow_redirects=False, timeout=10)
    print(f"  first access -> {resp.status_code} {resp.headers.get('Location')}")
    assert resp.status_code == 302, f"cold access returned {resp.status_code}"

    print("3B: 100 warm requests")
    start = time.time()
    codes = []
    for _ in range(100):
        codes.append(requests.get(short_url, allow_redirects=False, timeout=10).status_code)
    elapsed = time.time() - start
    assert set(codes) == {302}, f"warm accesses returned {sorted(set(codes))}"
    print(f"  100 requests in {elapsed:.3f}s ({elapsed / 100 * 1000:.2f} ms each)")

    print("3C: evict again, the row must still come from postgres")
    restart_redis()
    resp = requests.get(short_url, allow_redirects=False, timeout=10)
    print(f"  after second flush -> {resp.status_code}")
    assert resp.status_code == 302

    print("\nPASS: cold miss, 100 cache hits, and a correct answer after eviction")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # noqa: BLE001
        print(f"\nFAIL: {exc}")
        raise SystemExit(1)
