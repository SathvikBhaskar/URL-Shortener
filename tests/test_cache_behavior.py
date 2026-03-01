import requests
import time
import subprocess

BASE_URL = "http://localhost:8000"

def test_cache_groups():
    print("\n--- TEST GROUP 3: Cache Behavior ---")
    
    # Prep: Shorten a URL
    resp = requests.post(f"{BASE_URL}/shorten", json={"original_url": "http://cache-test.com"})
    short_url = resp.json()["short_url"]
    short_code = short_url.split("/")[-1]
    
    print(f"Testing with: {short_url}")

    # 3A: Cold Cache
    print("3A: Cold Cache (Restarting Redis...)")
    subprocess.run(["docker", "restart", "shorturl-redis-1"], check=True)
    time.sleep(2) # Give it a moment
    
    resp = requests.get(short_url, allow_redirects=False)
    print(f"First access (Cold) Code: {resp.status_code}")
    
    # 3B: Cache Hit
    print("3B: Testing 100 Cache Hits...")
    start = time.time()
    for _ in range(100):
        requests.get(short_url, allow_redirects=False)
    end = time.time()
    print(f"100 cached requests took {end - start:.4f}s")

if __name__ == "__main__":
    test_cache_groups()
