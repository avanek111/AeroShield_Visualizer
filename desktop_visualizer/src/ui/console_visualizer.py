import logging
import datetime
from typing import Tuple
from core.interfaces import DataConsumer

class ConsoleVisualizer(DataConsumer):
    """
    A simple visualization endpoint component that outputs incoming data to stdout.
    Serves as the temporary UI layer until the actual graphical UI is built.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.debug("Initializing ConsoleVisualizer endpoint.")

    def update(self, data: Tuple) -> None:
        """
        Consumes the processed data packet and outputs to stdout.
        
        :param data: The incoming data, expected to be (timestamp_ms, value, ...)
        """
        timestamp = data[0]
        value = data[1]
        
        # Strict Data Lineage logging for tracking points in the log file
        self.logger.debug(f"[ConsoleVis]   RECV: id={timestamp} | val={value}")
        
        time_str = datetime.datetime.fromtimestamp(timestamp / 1000.0).strftime('%H:%M:%S.%f')[:-3]
        
        # The visual endpoint rendering (using stdout as requested)
        print(f"VISUALIZER Output -> Time: {time_str} | Altitude: {value}")

    def start(self) -> None:
        """Called when the application begins execution. No-op for console."""
        pass

    def stop(self) -> None:
        """Called when the application shuts down. No-op for console."""
        pass
