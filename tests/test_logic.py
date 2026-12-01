import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.id_generator import Snowflake
from app.base62 import encode

def run_tests():
    print("--- Test Case 1: No Duplicate IDs ---")
    ids = set()
    sf = Snowflake(machine_id=1)
    test_count = 100000
    for _ in range(test_count):
        ids.add(sf.generate())
    print(f"Total Unique IDs generated: {len(ids)}")
    assert len(ids) == test_count, "Duplicate IDs found!"

    print("\n--- Test Case 2: Ordering Check ---")
    sf = Snowflake(machine_id=1)
    id1 = sf.generate()
    id2 = sf.generate()
    print(f"ID1: {id1}")
    print(f"ID2: {id2}")
    print(f"id2 > id1: {id2 > id1}")
    assert id2 > id1, "IDs are not monotonic!"

    print("\n--- Test Case 3: Encoding Check ---")
    test_val1 = 125
    encoded1 = encode(test_val1)
    print(f"encode({test_val1}) -> {encoded1} (Expected: 21)")
    assert encoded1 == "21"

    test_val2 = 999999
    encoded2 = encode(test_val2)
    print(f"encode({test_val2}) -> {encoded2}")

if __name__ == "__main__":
    try:
        run_tests()
        print("\nPASS: all logic tests passed")
    except Exception as e:
        print(f"\nFAIL: {e}")
        raise SystemExit(1)
