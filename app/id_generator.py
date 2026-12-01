import time
import threading

class Snowflake:
    def __init__(self, machine_id: int):
        # Guard against machine_id overflow (10 bits)
        if machine_id < 0 or machine_id > 1023:
            raise ValueError("machine_id must be between 0 and 1023 (10 bits)")
            
        self.machine_id = machine_id
        self.sequence = 0
        self.last_timestamp = -1
        self.lock = threading.Lock()

        self.machine_id_bits = 10
        self.sequence_bits = 12

        self.max_sequence = (1 << self.sequence_bits) - 1

        self.machine_id_shift = self.sequence_bits
        self.timestamp_shift = self.sequence_bits + self.machine_id_bits

        self.epoch = 1700000000000  # custom epoch

    def _current_millis(self):
        return int(time.time() * 1000)

    def generate(self):
        with self.lock:
            timestamp = self._current_millis()

            if timestamp < self.last_timestamp:
                raise Exception("Clock moved backwards.")

            if timestamp == self.last_timestamp:
                self.sequence = (self.sequence + 1) & self.max_sequence
                if self.sequence == 0:
                    # Sequence exhausted for this millisecond: wait for the next one
                    while timestamp <= self.last_timestamp:
                        time.sleep(0.0001)
                        timestamp = self._current_millis()
            else:
                self.sequence = 0

            self.last_timestamp = timestamp

            return (
                ((timestamp - self.epoch) << self.timestamp_shift)
                | (self.machine_id << self.machine_id_shift)
                | self.sequence
            )
