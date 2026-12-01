import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.id_generator import Snowflake
import time

def test_overflow():
    print("--- 2B: Force Sequence Overflow Test ---")
    sf = Snowflake(machine_id=1)
    ids = []
    
    start = time.time()
    for i in range(5000):
        ids.append(sf.generate())
        if i % 1000 == 0:
            print(f"Generated {i} IDs...")
    end = time.time()
    
    unique_ids = len(set(ids))
    print(f"Generated 5,000 IDs in {end - start:.4f}s")
    print(f"Unique IDs: {unique_ids}")
    
    assert unique_ids == 5000, "Duplicate IDs found during overflow test!"
    print("PASS: snowflake overflow test passed")

if __name__ == "__main__":
    test_overflow()
