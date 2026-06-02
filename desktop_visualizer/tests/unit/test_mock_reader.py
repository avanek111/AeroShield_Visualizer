import os
import queue
import time
import pytest
import tempfile
import logging
from typing import Generator

# Adjust import path
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.mock_reader import MockSerialReader

@pytest.fixture
def valid_mock_file() -> Generator[str, None, None]:
    """Provides a temporary file with valid mock data."""
    fd, path = tempfile.mkstemp(text=True)
    with os.fdopen(fd, 'w') as f:
        f.write("123.45\n")
        f.write("678.90\n")
    yield path
    os.remove(path)

@pytest.fixture
def noisy_mock_file() -> Generator[str, None, None]:
    """Provides a temporary file with invalid data mixed in."""
    fd, path = tempfile.mkstemp(text=True)
    with os.fdopen(fd, 'w') as f:
        f.write("11.11\n")
        f.write("garbage_data\n")
        f.write("\n") # Empty line
        f.write("22.22\n")
    yield path
    os.remove(path)

def test_mock_reader_valid_data(valid_mock_file):
    q = queue.Queue()
    # Fast sample rate for testing
    reader = MockSerialReader(file_path=valid_mock_file, data_queue=q, sample_rate_ms=1)
    
    reader.start()
    
    # Wait for the two lines to be processed
    try:
        ts1, val1 = q.get(timeout=1.0)
        ts2, val2 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out waiting for values.")
    finally:
        reader.stop()

    assert val1 == 123.45
    assert val2 == 678.90
    assert ts1 > 0
    assert ts2 >= ts1

def test_mock_reader_noisy_data(noisy_mock_file):
    q = queue.Queue()
    reader = MockSerialReader(file_path=noisy_mock_file, data_queue=q, sample_rate_ms=1)
    
    reader.start()
    
    # Should only get the two valid floats, ignoring 'garbage_data' and the empty line
    try:
        ts1, val1 = q.get(timeout=1.0)
        ts2, val2 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out waiting for values.")
    finally:
        reader.stop()

    assert val1 == 11.11
    assert val2 == 22.22

def test_mock_reader_info_logging(valid_mock_file, caplog):
    caplog.set_level(logging.INFO)
    q = queue.Queue()
    reader = MockSerialReader(file_path=valid_mock_file, data_queue=q, sample_rate_ms=1)
    reader.start()
    reader.stop()
    assert f"Using mock data file: {valid_mock_file}" in caplog.text

def test_mock_reader_multi_column(valid_mock_file):
    # Overwrite the valid mock file to have 3 columns
    with open(valid_mock_file, 'w') as f:
        f.write("10.0 20.0 30.0\n")
    
    q = queue.Queue()
    reader = MockSerialReader(file_path=valid_mock_file, data_queue=q, sample_rate_ms=1, data_column=3)
    reader.start()
    
    try:
        ts1, val1 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out waiting for values.")
    finally:
        reader.stop()

    assert val1 == 30.0

def test_mock_reader_out_of_bounds_column(valid_mock_file, caplog):
    # File has 1 col, but we request column 3
    with open(valid_mock_file, 'w') as f:
        f.write("15.5\n")
    
    q = queue.Queue()
    reader = MockSerialReader(file_path=valid_mock_file, data_queue=q, sample_rate_ms=1, data_column=3)
    reader.start()
    
    try:
        ts1, val1 = q.get(timeout=1.0)
    except queue.Empty:
        pytest.fail("Queue timed out waiting for values.")
    finally:
        reader.stop()

    assert val1 == 15.5  # falls back to the last column (which is the only column)
    assert "Requested column 3 not available. Max columns: 1. Falling back to column 1 for this session." in caplog.text

def test_mock_reader_file_not_found():
    q = queue.Queue()
    reader = MockSerialReader(file_path="non_existent_file_xyz123.txt", data_queue=q, sample_rate_ms=1)
    
    reader.start()
    time.sleep(0.1) # Give thread time to fail
    
    # It should log an error and shut down without crashing the main thread
    assert not reader.running
    assert q.empty()

