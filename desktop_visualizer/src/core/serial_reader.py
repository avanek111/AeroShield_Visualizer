import time
import threading
import queue
import logging
import serial
from core.interfaces import DataProducer

class SerialReader(DataProducer):
    """
    Reads data from a physical USB serial port.
    Runs in a background thread and pushes (timestamp_ms, value) tuples to a provided queue.
    Gracefully handles corrupted USB packets and disconnects.
    """
    def __init__(self, port: str, baudrate: int, data_queue: queue.Queue, data_column: int = 1, _serial_instance=None):
        self.port = port
        self.baudrate = baudrate
        self.data_queue = data_queue
        self.data_column = data_column
        self.running = False
        self._thread = None
        self._actual_column = None
        self._is_paused = False
        self.logger = logging.getLogger(__name__)
        
        # Hardware abstraction injection for unit tests
        self.serial_port = _serial_instance

    def start(self):
        if not self.running:
            self.running = True
            self._thread = threading.Thread(target=self._read_loop, daemon=True, name="SerialReader")
            self._thread.start()
            self.logger.info(f"Started SerialReader on {self.port} at {self.baudrate} baud.")

    def stop(self):
        self.running = False
        if self._thread:
            self._thread.join(timeout=1.0)
            self.logger.info("Stopped SerialReader.")

    def _read_loop(self):
        try:
            # If a dummy instance wasn't injected, open the real hardware port
            if self.serial_port is None:
                self.serial_port = serial.Serial(self.port, self.baudrate, timeout=1.0)
            
            while self.running:
                if self.serial_port:
                    # Read until newline (\n)
                    raw_bytes = self.serial_port.readline()
                    
                    if raw_bytes and self.running:
                        if self._is_paused:
                            self.logger.warning("Data stream resumed.")
                            self._is_paused = False

                        try:
                            # Decode bytes to string, ignoring strict/corrupt unicode hardware errors
                            line = raw_bytes.decode('ascii', errors='ignore').strip()
                            if line:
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
                                    continue

                                value = float(parts[self._actual_column])
                                timestamp_ms = int(time.time() * 1000)
                                self.logger.debug(f"[SerialReader] EMIT: id={timestamp_ms} | raw={value}")
                                self.data_queue.put((timestamp_ms, value))
                        except ValueError:
                            # Ignore lines that cannot be parsed into floats (e.g. startup noise)
                            pass
                    else:
                        if self.running and not self._is_paused:
                            self.logger.warning("Data stream broken or paused. Waiting for data...")
                            self._is_paused = True

        except serial.SerialException as e:
            self.logger.error(f"Serial port error on {self.port}: {e}")
        finally:
            if self.serial_port and hasattr(self.serial_port, 'close'):
                self.serial_port.close()
            self.running = False

# =====================================================================
# LIVE HARDWARE TEST
# Run this script directly to test against a REAL physical Arduino
# =====================================================================
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # Change "COM3" to match wherever your Arduino is plugged in!
    # (On Mac/Linux, it looks like "/dev/ttyUSB0" or "/dev/ttyACM0")
    TEST_PORT = "COM3" 
    
    test_queue = queue.Queue()
    reader = SerialReader(port=TEST_PORT, baudrate=115200, data_queue=test_queue)
    
    print(f"Attempting to connect to REAL hardware on {TEST_PORT}...")
    reader.start()
    
    try:
        if reader.running:
            print("Listening! Press Ctrl+C to stop.")
            # Print the first 10 hardware readings
            count = 0
            while count < 10:
                try:
                    ts, val = test_queue.get(timeout=2.0)
                    print(f"[{ts} ms] LIVE ARDUINO VALUE -> {val}")
                    count += 1
                except queue.Empty:
                    pass
    except KeyboardInterrupt:
        print("\nHardware test manually cancelled.")
    finally:
        reader.stop()
