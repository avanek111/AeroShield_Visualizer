import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.processor import MovingAverageProcessor

def test_moving_average_initialization():
    processor = MovingAverageProcessor(window_ms=1000)
    assert processor.window_ms == 1000
    assert len(processor.history) == 0

def test_moving_average_single_point():
    processor = MovingAverageProcessor(window_ms=1000)
    
    # Input is a basic tuple: (timestamp_ms, raw_value)
    result = processor.process((1000, 50.0))
    
    # Output should append the smoothed value at the end of the tuple
    # Result: (timestamp_ms, raw_value, smoothed_value)
    assert result == (1000, 50.0, 50.0)

def test_moving_average_multiple_points_in_window():
    processor = MovingAverageProcessor(window_ms=1000)
    
    processor.process((1000, 10.0))  # Average so far: 10.0
    processor.process((1500, 20.0))  # Average so far: 15.0
    
    result = processor.process((2000, 30.0))  # All points fit inside [1000ms-2000ms] window
    assert result == (2000, 30.0, 20.0) # Average of 10, 20, 30 is 20.0

def test_moving_average_sliding_out_of_window():
    processor = MovingAverageProcessor(window_ms=1000)
    
    processor.process((1000, 10.0))
    processor.process((1500, 20.0))
    
    # Current timestamp is 2600. Window is 1000. 
    # We only keep points > 1600. 
    # Therefore, (1000, 10.0) and (1500, 20.0) MUST drop out.
    # The average will exclusively be the new point.
    result = processor.process((2600, 30.0))
    assert result == (2600, 30.0, 30.0)

def test_moving_average_partial_drop():
    processor = MovingAverageProcessor(window_ms=1000)
    
    processor.process((1000, 10.0))
    processor.process((1500, 20.0))
    
    # Timestamp 2200. Keeps points > 1200.
    # Drops (1000, 10.0). Keeps (1500, 20.0) and new point (2200, 30.0)
    result = processor.process((2200, 30.0)) 
    assert result == (2200, 30.0, 25.0) # Average of 20 and 30 is 25.0
