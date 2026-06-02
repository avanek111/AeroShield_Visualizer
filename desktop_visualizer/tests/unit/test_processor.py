import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from core.processor import PassThroughProcessor, ProcessorPipeline

def test_pass_through_processor_returns_same_data():
    """
    Test that the PassThroughProcessor returns the exact same data it receives.
    """
    processor = PassThroughProcessor()
    
    input_packet = (1680000000000, 233.79)
    output_packet = processor.process(input_packet)
    
    assert output_packet == input_packet

def test_empty_processor_pipeline_acts_as_passthrough():
    """
    Test that an empty pipeline natively returns the data unmodified.
    """
    pipeline = ProcessorPipeline()
    
    input_packet = (1680000000000, 233.79)
    output_packet = pipeline.process(input_packet)
    
    assert output_packet == input_packet

def test_pipeline_with_multiple_passthroughs():
    """
    Test that passing data through multiple trivial processors in sequence 
    still yields the correct structure.
    """
    pipeline = ProcessorPipeline([PassThroughProcessor(), PassThroughProcessor()])
    
    input_packet = (1680000000000, 233.79)
    output_packet = pipeline.process(input_packet)
    
    assert output_packet == input_packet


from unittest.mock import patch

def test_pass_through_processor_logs_debug():
    """
    Test that the PassThroughProcessor logs the IN and OUT DEBUG messages correctly.
    """
    processor = PassThroughProcessor()
    
    input_packet = (1680000000000, 233.79)
    
    with patch.object(processor.logger, 'debug') as mock_logger:
        processor.process(input_packet)
        
        # It should log exactly two times (IN and OUT)
        assert mock_logger.call_count == 2
        
        # Verify the formatting correlation
        first_call = mock_logger.call_args_list[0][0][0]
        second_call = mock_logger.call_args_list[1][0][0]
        
        assert "IN:   id=1680000000000 | val=233.79" in first_call
        assert "OUT:  id=1680000000000 | val=233.79" in second_call
