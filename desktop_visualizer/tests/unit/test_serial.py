import os
import queue
import time
import pytest

# Adjust import path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.serial_reader import SerialReader

class DummySerial:
    """A fake pySerial object that returns predefined bytes."""
    def __init__(self, data_list):
        # Allow passing a list of byte strings ending in \n
        self.data_list = data_list
        self.index = 0
        self.is_open = True

    def readline(self):
        if self.index < len(self.data_list):
            data = self.data_list[self.index]
            self.index += 1
            return data
        time.sleep(0.01) # Simulate waiting for bytes when empty
        return b''

    def close(self):
        self.is_open = False

def test_serial_reader_valid_data():
    dummy_port = DummySerial([b"10.5\r\n", b"20.75\r\n"])
    q = queue.Queue()
    
    # We pass the dummy_port injected directly into the reader
    reader = SerialReader(port="COM_FAKE", baudrate=115200, data_queue=q, _serial_instance=dummy_port)
    reader.start()
    
    try:
        ts1, val1 = q.get(timeout=1.0)
        ts2, val2 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out")
    finally:
        reader.stop()

    assert val1 == 10.5
    assert val2 == 20.75
    assert ts2 >= ts1

def test_serial_reader_garbaged_data():
    # Hardware noise, partial lines, and non-floats
    dummy_port = DummySerial([b"garbage\r\n", b"15.0\r\n", b"1\x002.3\r\n", b"99.9\r\n"])
    q = queue.Queue()
    
    reader = SerialReader(port="COM_FAKE", baudrate=115200, data_queue=q, _serial_instance=dummy_port)
    reader.start()
    
    try:
        ts1, val1 = q.get(timeout=1.0)
        ts2, val2 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out")
    finally:
        reader.stop()

    # The reader should have gracefully ignored the garbage and corrupt bytes
    assert val1 == 15.0
    assert val2 == 99.9