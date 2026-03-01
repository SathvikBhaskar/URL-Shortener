import time
import threading

class SnowflakeGenerator:
    """
    Snowflake ID Generator.
    Structure: [1-bit unused][41-bit timestamp][10-bit machine ID][12-bit sequence]
    """
    EPOCH = 1704067200000  # 2024-01-01 00:00:00 UTC in milliseconds
    
    TIMESTAMP_BITS = 41
    MACHINE_ID_BITS = 10
    SEQUENCE_BITS = 12
    
    MAX_MACHINE_ID = (1 << MACHINE_ID_BITS) - 1
    MAX_SEQUENCE = (1 << SEQUENCE_BITS) - 1
    
    MACHINE_ID_SHIFT = SEQUENCE_BITS
    TIMESTAMP_SHIFT = SEQUENCE_BITS + MACHINE_ID_BITS
    
    def __init__(self, machine_id: int):
        if machine_id < 0 or machine_id > self.MAX_MACHINE_ID:
            raise ValueError(f"Machine ID must be between 0 and {self.MAX_MACHINE_ID}")
        
        self.machine_id = machine_id
        self.last_timestamp = -1
        self.sequence = 0
        self.lock = threading.Lock()

    def _get_timestamp(self) -> int:
        return int(time.time() * 1000)

    def generate(self) -> int:
        with self.lock:
            timestamp = self._get_timestamp()
            
            if timestamp < self.last_timestamp:
                # System clock drifted backwards
                timestamp = self.last_timestamp
            
            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.MAX_SEQUENCE
                if self.sequence == 0:
                    # Sequence exhausted, wait for next millisecond
                    while timestamp <= self.last_timestamp:
                        timestamp = self._get_timestamp()
            else:
                self.sequence = 0
            
            self.last_timestamp = timestamp
            
            return ((timestamp - self.EPOCH) << self.TIMESTAMP_SHIFT) | \
                   (self.machine_id << self.MACHINE_ID_SHIFT) | \
                   self.sequence

# Thread-safe singleton-ish instance fetcher could be needed per process
# For this app, we'll initialize it in the FastAPI app state based on environment vars
