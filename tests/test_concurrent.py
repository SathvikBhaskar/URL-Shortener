import requests
import threading

def hit():
    try:
        resp = requests.post("http://localhost:8000/shorten",
                             json={"original_url": "https://example.com"})
        if resp.status_code != 200:
            print(f"Error: {resp.status_code} - {resp.text}")
    except Exception as e:
        print(f"Connection failed: {e}")

threads = []
print("Starting 100 concurrent requests...")
for _ in range(100):
    t = threading.Thread(target=hit)
    threads.append(t)
    t.start()

for t in threads:
    t.join()

print("Done.")
