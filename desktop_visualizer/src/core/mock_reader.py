import time
import threading
import queue
import logging
import os
from core.interfaces import DataProducer

class MockSerialReader(DataProducer):
    """
    Simulates reading from a USB serial port by reading data from a text file.
    Runs in a background thread and pushes (timestamp_ms, value) tuples to a provided queue.
    Automatically loops the file when it reaches the end to provide a continuous data stream.
    """
    def __init__(self, file_path: str, data_queue: queue.Queue, sample_rate_ms: int = 5, data_column: int = 1):
        self.file_path = file_path
        self.data_queue = data_queue
        self.sample_rate_ms = sample_rate_ms
        self.data_column = data_column
        self.running = False
        self._thread = None
        self._actual_column = None
        self.logger = logging.getLogger(__name__)

    def start(self):
        if not self.running:
            self.running = True
            self.logger.info(f"Using mock data file: {self.file_path}")
            self._thread = threading.Thread(target=self._read_loop, daemon=True, name="MockReader")
            self._thread.start()
            self.logger.debug(f"Started MockSerialReader reading from {self.file_path} at {self.sample_rate_ms}ms intervals.")

    def stop(self):
        self.running = False
        if self._thread:
            self._thread.join(timeout=1.0)
            self.logger.info("Stopped MockSerialReader.")

    def _read_loop(self):
        while self.running:
            try:
                with open(self.file_path, 'r') as f:
                    for line in f:
                        if not self.running:
                            break
                        
                        line = line.strip()
                        if line:
                            try:
                                # Extract the specified column
                                parts = line.replace(',', ' ').split()
                                
                                if self._actual_column is None:
                                    requested_idx = self.data_column - 1
                                    if requested_idx >= len(parts):
                                        self._actual_column = len(parts) - 1
                                        self.logger.warning(f"Requested column {self.data_column} not available. Max columns: {len(parts)}. Falling back to column {self._actual_column + 1} for this session.")
                                    else:
                                        self._actual_column = requested_idx
                                
                                if len(parts) <= self._actual_column:
                                    self.logger.warning(f"Invalid data line received (expected at least {self._actual_column + 1} columns): '{line}'")
                                    # Simulate the hardware delay then continue
                                    time.sleep(self.sample_rate_ms / 1000.0)
                                    continue
                                    
                                # Parse the decimal number from the targeted column
                                value = float(parts[self._actual_column])
                                # Generate the absolute millisecond timestamp of arrival
                                timestamp_ms = int(time.time() * 1000)
                                
                                self.logger.debug(f"[MockReader]   EMIT: id={timestamp_ms} | raw={value}")
                                # Send to the core Interface Layer queue
                                self.data_queue.put((timestamp_ms, value))
                            except ValueError:
                                self.logger.warning(f"Failed to parse line: {line}")
                        
                        # Simulate the hardware delay between samples
                        time.sleep(self.sample_rate_ms / 1000.0)
            except FileNotFoundError:
                self.logger.error(f"Mock data file not found: {self.file_path}")
                self.running = False
                break

if __name__ == "__main__":
    # Standalone test for the Mock Interface
    logging.basicConfig(level=logging.INFO)
    test_queue = queue.Queue()
    
    # Path resolution relative to this file's location to reach assets/data
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    sample_file = os.path.join(base_dir, 'assets', 'data', 'sample_input_data.txt')
    
    reader = MockSerialReader(sample_file, test_queue, sample_rate_ms=5)
    reader.start()
    
    try:
        # Read a few samples to verify logic
        for _ in range(10):
            ts, val = test_queue.get(timeout=1)
            print(f"Received at {ts}ms -> {val}")
    except queue.Empty:
        print("Timeout waiting for mock data.")
    finally:
        reader.stop()
