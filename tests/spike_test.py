import requests
import threading
import time

BASE_URL = "http://localhost:8000/shorten"

def hit():
    try:
        requests.post(BASE_URL, json={"original_url": "http://spike-test.com"}, timeout=5)
    except:
        pass

def run_spike(count):
    print(f"Starting {count} concurrent write requests...")
    threads = []
    start = time.time()
    for _ in range(count):
        t = threading.Thread(target=hit)
        threads.append(t)
        t.start()
    
    for t in threads:
        t.join()
    end = time.time()
    print(f"Spike finished in {end - start:.2f}s")

if __name__ == "__main__":
    run_spike(2000)
