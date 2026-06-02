import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.processor import TareProcessor

def test_tare_initialization():
    processor = TareProcessor()
    # Without a tare, the baseline is 0.0. Thus relative_height == smoothed_value.
    # Input from MovingAverage is (timestamp_ms, raw_value, smoothed_value)
    result = processor.process((1000, 10.0, 10.0))
    # Output should be (timestamp_ms, raw_value, smoothed_value, relative_height)
    assert result == (1000, 10.0, 10.0, 10.0)

def test_tare_sets_baseline():
    processor = TareProcessor()
    processor.process((1000, 10.0, 15.0)) # baseline is 0.0, relative is 15.0
    
    processor.tare() # Request a tare. Next data packet will set the baseline.
    
    # Send new packet. Smoothed is 16.0. Baseline becomes 16.0. Relative becomes 0.0.
    result = processor.process((1100, 12.0, 16.0)) 
    assert result == (1100, 12.0, 16.0, 0.0)
    assert processor.baseline == 16.0

def test_tare_relative_calculations():
    processor = TareProcessor()
    processor.tare()
    processor.process((1000, 100.0, 100.0)) # Establishes baseline at 100.0
    
    # Move up the hill
    result_up = processor.process((1100, 110.0, 110.0))
    assert result_up == (1100, 110.0, 110.0, 10.0)
    
    # Move down into a valley
    result_down = processor.process((1200, 90.0, 90.0))
    assert result_down == (1200, 90.0, 90.0, -10.0)
