import requests
import threading
import time
import string

BASE_URL = "http://localhost:8000"

def run_group_1():
    print("\n--- TEST GROUP 1: Input Validation ---")
    
    # 1A: Invalid URL
    resp = requests.post(f"{BASE_URL}/shorten", json={"original_url": "not-a-url"})
    print(f"1A (Invalid URL) -> Code: {resp.status_code}") # Expected 422
    
    # 1B: Long URL
    long_url = "https://example.com/" + "a"*10000
    resp = requests.post(f"{BASE_URL}/shorten", json={"original_url": long_url})
    print(f"1B (Long URL - 10k chars) -> Code: {resp.status_code}")

def run_group_2():
    print("\n--- TEST GROUP 2: Concurrency & ID Safety ---")
    
    print("2A: 1,000 Concurrent Writes...")
    def hit():
        requests.post(f"{BASE_URL}/shorten", json={"original_url": "https://example.com"})

    threads = []
    for _ in range(1000):
        t = threading.Thread(target=hit)
        threads.append(t)
        t.start()
    for t in threads:
        t.join()
    print("Done 2A.")

def run_group_5():
    print("\n--- TEST GROUP 5: Path Abuse ---")
    # 5A: Invalid Short Code
    resp = requests.get(f"{BASE_URL}/abc$%^")
    print(f"5A (Special Chars) -> Code: {resp.status_code}") # Expected 400

    # 5B: Path Traversal
    resp = requests.get(f"{BASE_URL}/../../etc/passwd")
    print(f"5B (Path Traversal) -> Code: {resp.status_code}") # Predicted 404 or 400

def run_group_8_mini():
    print("\n--- TEST GROUP 8 (Mini): Latency Simulation ---")
    start = time.time()
    def hit():
        requests.post(f"{BASE_URL}/shorten", json={"original_url": "https://example.com"})
    
    threads = []
    for _ in range(100):
        t = threading.Thread(target=hit)
        threads.append(t)
        t.start()
    for t in threads:
        t.join()
    end = time.time()
    print(f"100 requests took {end - start:.2f}s (Avg: {(end-start)/100:.4f}s per request)")

if __name__ == "__main__":
    run_group_1()
    run_group_2()
    run_group_5()
    run_group_8_mini()
