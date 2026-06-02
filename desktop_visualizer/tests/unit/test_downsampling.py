import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.processor import DownsamplingProcessor

def test_downsampling_processor_initial_pass():
    processor = DownsamplingProcessor(interval_ms=5000)
    
    # The very first packet should always pass to establish the baseline timer
    result = processor.process((1000, 15.0))
    assert result == (1000, 15.0)

def test_downsampling_processor_drops_intermediate_points():
    processor = DownsamplingProcessor(interval_ms=5000)
    
    processor.process((1000, 15.0))        # baseline t=1000 (Pass)
    
    result2 = processor.process((2000, 16.0)) # +1000ms (Drop)
    result3 = processor.process((5999, 17.0)) # +4999ms (Drop)
    
    assert result2 is None
    assert result3 is None

def test_downsampling_processor_passes_after_interval():
    processor = DownsamplingProcessor(interval_ms=5000)
    
    processor.process((1000, 15.0))        # baseline t=1000 (Pass)
    processor.process((5000, 16.0))        # +4000ms (Drop)
    
    result = processor.process((6000, 17.0)) # +5000ms (Pass)
    
    assert result == (6000, 17.0)

def test_downsampling_processor_updates_timer():
    processor = DownsamplingProcessor(interval_ms=5000)
    
    processor.process((1000, 10.0)) # Pass
    processor.process((6000, 20.0)) # Pass (new baseline is 6000)
    
    result1 = processor.process((10500, 30.0)) # Drop (only 4500ms since 6000)
    result2 = processor.process((11000, 40.0)) # Pass (5000ms since 6000)
    
    assert result1 is None
    assert result2 == (11000, 40.0)
