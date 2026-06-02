import unittest
import queue
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))

from unittest.mock import patch, call
from ui.console_visualizer import ConsoleVisualizer

class TestConsoleVisualizer(unittest.TestCase):
    @patch('builtins.print')
    def test_update_prints_correctly(self, mock_print):
        visualizer = ConsoleVisualizer()
        
        # Mock timestamp corresponding to '1970-01-01 00:00:01.000' UTC 
        # Note: Local time formatting might vary, so we mock the datetime formatting indirectly or check the suffix.
        # But we can just check if 'Altitude: 42.5' is in the print.
        
        visualizer.update((1000, 42.5))
        
        # Check that it printed
        self.assertTrue(mock_print.called)
        print_call_args = mock_print.call_args[0][0]
        self.assertIn("Altitude: 42.5", print_call_args)
        
    @patch('ui.console_visualizer.logging.getLogger')
    def test_update_logs_debug_lineage(self, mock_get_logger):
        visualizer = ConsoleVisualizer()
        visualizer.update((1680000000000, 233.79))
        
        # Check data lineage logging output
        mock_logger = visualizer.logger
        mock_logger.debug.assert_called_with("[ConsoleVis]   RECV: id=1680000000000 | val=233.79")

if __name__ == '__main__':
    unittest.main()
