import os
import queue
import time
import pytest
import argparse

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from main import parse_arguments, setup_reader, setup_logging, parse_processor_config, build_pipeline
from core.processor import PassThroughProcessor, MovingAverageProcessor, TareProcessor, DownsamplingProcessor
from core.pipeline import PipelineOrchestrator
from main import MockSerialReader, SerialReader
from unittest.mock import patch, mock_open, MagicMock, ANY
import logging

class FakeReader:
    """A fake reader to decouple threading logic from the main loop tests."""
    def __init__(self, running=True):
        self.running = running

def test_parse_arguments_defaults():
    args = parse_arguments([])
    assert args.mock is None
    assert args.port is None
    assert args.timeout_ms is None
    assert args.sample_rate_ms == 200
    assert args.sample_count == 0  # Default for live hardware is 0 (infinite)
    assert args.debug is False
    assert args.processors == "pass"
    assert args.visualizer == "gui-7seg"
    assert args.data_column == 1

def test_parse_arguments_defaults_mock():
    args = parse_arguments(['--mock'])
    assert args.mock == '1col'
    assert args.sample_count == 0  # Default is now 0 (infinite) for mock too
    assert args.debug is False
    assert args.processors == "pass"
    assert args.visualizer == "gui-7seg"
    assert args.data_column == 1

def test_parse_arguments_custom():
    args = parse_arguments(['--mock', '3col', '--port', 'COM9', '--timeout-ms', '2500', '--sample-rate-ms', '1000', '--sample-count', '50', '--debug', '-p', 'avg:5000,tare,ds:200', '-v', 'gui-text', '-c', '3'])
    assert args.mock == '3col'
    assert args.port == 'COM9'
    assert args.timeout_ms == 2500
    assert args.sample_rate_ms == 1000
    assert args.sample_count == 50
    assert args.debug is True
    assert args.processors == 'avg:5000,tare,ds:200'
    assert args.visualizer == "gui-text"
    assert args.data_column == 3

def test_parse_processor_config():
    result = parse_processor_config("avg:1500,tare,ds:500")
    assert result == [('avg', ['1500']), ('tare', []), ('ds', ['500'])]

def test_parse_processor_config_single():
    result = parse_processor_config("pass")
    assert result == [('pass', [])]

def test_parse_processor_config_multi_params():
    result = parse_processor_config("hypo:50:True,tare")
    assert result == [('hypo', ['50', 'True']), ('tare', [])]

def test_parse_processor_config_empty_or_malformed():
    assert parse_processor_config("") == []
    assert parse_processor_config("   ") == []
    assert parse_processor_config("avg:1500, , tare") == [('avg', ['1500']), ('tare', [])]

def test_parse_processor_config_spaces():
    parsed = parse_processor_config("   avg  : 15 ,  tare ,ds : 100")
    assert parsed == [('avg', ['15']), ('tare', []), ('ds', ['100'])]

def test_build_pipeline_dynamic():
    parsed_config = [('avg', ['1500']), ('tare', []), ('ds', ['500']), ('unknown', []), ('pass', [])]
    pipeline = build_pipeline(parsed_config)
    
    assert len(pipeline.processors) == 4
    assert isinstance(pipeline.processors[0], MovingAverageProcessor)
    assert pipeline.processors[0].window_ms == 1500
    
    assert isinstance(pipeline.processors[1], TareProcessor)
    
    assert isinstance(pipeline.processors[2], DownsamplingProcessor)
    assert pipeline.processors[2].interval_ms == 500
    
    assert isinstance(pipeline.processors[3], PassThroughProcessor)

def test_build_pipeline_empty_defaults_to_passthrough():
    pipeline = build_pipeline([])
    assert len(pipeline.processors) == 1
    assert isinstance(pipeline.processors[0], PassThroughProcessor)

def test_setup_reader_mock():
    args = argparse.Namespace(mock='1col', port='COM3', sample_rate_ms=50, data_column=1)
    q = queue.Queue()
    reader = setup_reader(args, q)
    assert isinstance(reader, MockSerialReader)
    assert reader.sample_rate_ms == 50
    assert os.path.exists(reader.file_path), f"Mock data file should exist: {reader.file_path}"
    assert "sample_input_data.txt" in reader.file_path

def test_setup_reader_mock_3col():
    args = argparse.Namespace(mock='3col', port='COM3', sample_rate_ms=50, data_column=3)
    q = queue.Queue()
    reader = setup_reader(args, q)
    assert isinstance(reader, MockSerialReader)
    assert reader.sample_rate_ms == 50
    assert reader.data_column == 3
    assert os.path.exists(reader.file_path), f"Mock data file should exist: {reader.file_path}"
    assert "sample_3_col.txt" in reader.file_path

def test_setup_reader_live():
    args = argparse.Namespace(mock=None, port='COM9', data_column=2)
    q = queue.Queue()
    reader = setup_reader(args, q)
    assert isinstance(reader, SerialReader)
    assert reader.port == 'COM9'

def test_setup_reader_live_no_port_provided_by_input():
    args = argparse.Namespace(mock=None, port=None, data_column=1)
    q = queue.Queue()
    with patch('builtins.input', return_value='COM99'):
        reader = setup_reader(args, q)
        assert isinstance(reader, SerialReader)
        assert reader.port == 'COM99'

def test_setup_reader_live_no_port_empty_input():
    args = argparse.Namespace(mock=None, port=None, data_column=1)
    q = queue.Queue()
    with patch('builtins.input', return_value='   '), pytest.raises(SystemExit):
        setup_reader(args, q)

def test_setup_reader_live_no_port_keyboard_interrupt():
    args = argparse.Namespace(mock=None, port=None, data_column=1)
    q = queue.Queue()
    with patch('builtins.input', side_effect=KeyboardInterrupt), pytest.raises(SystemExit):
        setup_reader(args, q)

from unittest.mock import patch, MagicMock

class FakeReader:
    def __init__(self, running):
        self.running = running
        self.data_queue = queue.Queue()        
    def start(self):
        pass
    def stop(self):
        self.running = False
def test_run_main_loop_success():
    reader = FakeReader(running=True)
    reader.data_queue.put((1000, 15.5))
    reader.data_queue.put((1005, 16.0))
    
    pipeline = MagicMock()
    pipeline.process.side_effect = lambda x: x
    visualizer = MagicMock()
    
    orchestrator = PipelineOrchestrator(reader, pipeline, visualizer)
    
    # Should process 2 items and exit immediately
    orchestrator.run(timeout_ms=None, max_readings=2)
    assert reader.data_queue.empty()
    assert visualizer.update.call_count == 2

def test_run_main_loop_reader_stopped_abruptly():
    reader = FakeReader(running=False)
    pipeline = MagicMock()
    visualizer = MagicMock()
    
    orchestrator = PipelineOrchestrator(reader, pipeline, visualizer)
    
    # Even if max_readings is 10, it should exit instantly because reader is dead
    orchestrator.run(timeout_ms=None, max_readings=10)
    assert reader.data_queue.empty() # Queue untouched

def test_run_main_loop_timeout():
    reader = FakeReader(running=True)
    pipeline = MagicMock()
    visualizer = MagicMock()
    
    orchestrator = PipelineOrchestrator(reader, pipeline, visualizer)
    
    start_time = time.time()
    # Extremely short timeout to test the exit condition (200ms)
    orchestrator.run(timeout_ms=200, max_readings=5)
    duration = time.time() - start_time
    assert duration > 0.1 and duration < 1.0

def test_run_main_loop_infinite():
    reader = FakeReader(running=True)
    pipeline = MagicMock()
    visualizer = MagicMock()
    
    orchestrator = PipelineOrchestrator(reader, pipeline, visualizer)
    
    # max_readings=0 (infinite mode). We will use a fast timeout to break the loop naturally.
    start_time = time.time()
    orchestrator.run(timeout_ms=100, max_readings=0)
    duration = time.time() - start_time
    
    assert duration >= 0.05
    assert duration < 0.5


def test_run_main_loop_timeout_after_first_sample():
    """Proves that a timeout triggers even if the mock stream initially works but then hangs."""
    reader = FakeReader(running=True)
    pipeline = MagicMock()
    pipeline.process.side_effect = lambda x: x
    visualizer = MagicMock()
    
    orchestrator = PipelineOrchestrator(reader, pipeline, visualizer)
    
    # Successfully process the first piece of data immediately
    reader.data_queue.put((1000, 42.0))
    # The queue is now empty. The NEXT piece of data will never arrive.
    
    start_time = time.time()
    orchestrator.run(timeout_ms=300, max_readings=5)
    duration = time.time() - start_time
    
    # The orchestrator should wait ~0.3s AFTER processing the first sample, then timeout
    assert reader.data_queue.empty() # The queue should have been cleanly emptied first
    assert visualizer.update.call_count == 1
    assert duration >= 0.3
    assert duration < 0.6

def test_setup_logging_fallback_no_config():
    with patch('os.path.exists', return_value=False), \
         patch('logging.basicConfig') as mock_basic_config:
        setup_logging(debug_mode=False)
        mock_basic_config.assert_called_once_with(level=logging.INFO, format='[%(threadName)-12s] %(levelname)-7s: %(message)s', handlers=ANY)

def test_setup_logging_fallback_no_config_debug():
    with patch('os.path.exists', return_value=False), \
         patch('logging.basicConfig') as mock_basic_config:
        setup_logging(debug_mode=True)
        mock_basic_config.assert_called_once_with(level=logging.DEBUG, format='[%(threadName)-12s] %(levelname)-7s: %(message)s', handlers=ANY)

def test_setup_logging_with_config():
    fake_config = {
        "handlers": { "file": { "filename": "logs/test.log" } },
        "root": { "level": "INFO" }
    }
    with patch('os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data='{}')), \
         patch('json.load', return_value=fake_config), \
         patch('logging.config.dictConfig') as mock_dict_config:
         
        setup_logging(debug_mode=False)
        
        # It should adjust filename path
        mock_dict_config.assert_called_once()
        called_config = mock_dict_config.call_args[0][0]
        assert 'logs/test.log' in called_config['handlers']['file']['filename'].replace('\\', '/')
        assert called_config['root']['level'] == 'INFO'

def test_setup_logging_with_config_debug_override():
    fake_config = {
        "handlers": { "file": { "filename": "logs/test.log", "level": "INFO" } },
        "root": { "level": "INFO" }
    }
    with patch('os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data='{}')), \
         patch('json.load', return_value=fake_config), \
         patch('logging.config.dictConfig') as mock_dict_config:
         
        setup_logging(debug_mode=True)
        
        mock_dict_config.assert_called_once()
        called_config = mock_dict_config.call_args[0][0]
        # Should override everything to DEBUG
        assert called_config['handlers']['file']['level'] == 'DEBUG'
        assert called_config['root']['level'] == 'DEBUG'

def test_setup_logging_invalid_json():
    with patch('os.path.exists', return_value=True), \
         patch('builtins.open', mock_open(read_data='{invalid_json}')), \
         patch('logging.basicConfig') as mock_basic_config, \
         patch('logging.error') as mock_logging_error:
        setup_logging(debug_mode=False)
        mock_basic_config.assert_called_once_with(level=logging.INFO, format='[%(threadName)-12s] %(levelname)-7s: %(message)s', handlers=ANY)
        mock_logging_error.assert_called_once()
