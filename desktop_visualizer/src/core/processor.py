import logging
from collections import deque
from typing import Tuple, Optional
from core.interfaces import DataProcessor

class MovingAverageProcessor(DataProcessor):
    """
    Calculates a continuous moving average across a time-based window.
    Appends the smoothed value incrementally to the output payload.
    """
    
    def __init__(self, window_ms: int = 1000):
        self.logger = logging.getLogger(__name__)
        self.window_ms = window_ms
        
        # A fast deque containing historical (timestamp, value) tuples
        self.history = deque()

    def process(self, data: Tuple) -> Tuple:
        """
        Consumes (...args) and returns (args..., smoothed_value).
        Ensures trailing data floats mathematically out of the sliding time window.
        """
        timestamp = float(data[0]) # Extract timestamp_ms
        value = float(data[1])     # Extract raw_value
        
        # 1. Enqueue Current Point
        self.history.append((timestamp, value))
        
        # 2. Dequeue Stale Points exceeding `self.window_ms` length
        # STRICT COMPARISON: > window_ms (not >= ) because a window spanning 1000 -> 2000 is precisely 1000ms duration
        while self.history and (timestamp - self.history[0][0]) > self.window_ms:
            self.history.popleft()
            
        # 3. Calculate Math
        if len(self.history) == 0:
            smoothed_value = value
        else:
            smoothed_value = sum(v for t, v in self.history) / len(self.history)
        
        # Log Lineage
        self.logger.debug(f"[MovAvgProc]   IN:   id={int(timestamp)} | raw={value:.2f}")
        self.logger.debug(f"[MovAvgProc]   OUT:  id={int(timestamp)} | smth={smoothed_value:.2f}")
        
        # Emits the identical inbound Tuple enriched with our mathematical footprint
        return data + (smoothed_value,)

class TareProcessor(DataProcessor):
    """
    Calculates Geodetic/relative measurement by subtracting a captured 'baseline' 
    from the current 'smoothed' value. This fulfills the primary education use case
    for hill-height calculation.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.baseline = 0.0
        self._needs_tare = False
        
    def tare(self) -> None:
        """
        Signals the processor that the next incoming data packet should become 
        the new baseline altitude for relative calculations.
        """
        self.logger.info("Tare requested. Next data point will establish baseline.")
        self._needs_tare = True
        
    def process(self, data: Tuple) -> Tuple:
        """
        Expects: (timestamp_ms, raw_value, smoothed_value)
        Returns: (timestamp_ms, raw_value, smoothed_value, relative_height)
        """
        timestamp = float(data[0])
        raw_value = float(data[1])
        smoothed_value = float(data[2])
        
        # Determine baseline dynamically if a Tare was requested
        if self._needs_tare:
            self.baseline = smoothed_value
            self._needs_tare = False
            self.logger.info(f"Baseline established at {self.baseline:.2f} units.")
            
        relative_height = smoothed_value - self.baseline
        
        # Log Lineage
        self.logger.debug(f"[TareProc]     IN:   id={int(timestamp)} | smth={smoothed_value:.2f}")
        self.logger.debug(f"[TareProc]     OUT:  id={int(timestamp)} | rel={relative_height:.2f}")
        
        return data + (relative_height,)

class DownsamplingProcessor(DataProcessor):
    """
    Subsamples the incoming data stream by emitting only one sample per time interval.
    Any intermediate samples arriving within the `interval_ms` window of the last 
    emitted sample are intentionally dropped (returning None).
    """
    def __init__(self, interval_ms: int = 5000):
        self.logger = logging.getLogger(__name__)
        self.interval_ms = interval_ms
        self.last_emitted_time = None
        
    def process(self, data: Tuple) -> Optional[Tuple]:
        timestamp = float(data[0])
        
        # Pass the first sample instantly, or if the time interval has elapsed
        if self.last_emitted_time is None or (timestamp - self.last_emitted_time) >= self.interval_ms:
            self.last_emitted_time = timestamp
            self.logger.debug(f"[Downsample]   PASS: id={int(timestamp)}")
            return data
            
        # Time hasn't elapsed: explicitly drop the packet from the pipeline
        self.logger.debug(f"[Downsample]   DROP: id={int(timestamp)}")
        return None

class PassThroughProcessor(DataProcessor):
    """
    A foundational processor that simply passes the incoming data exactly as-is.
    Useful as a baseline or starting point in a processing pipeline.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def process(self, data: Tuple) -> Tuple:
        """
        Takes in a data packet and returns it unmodified.
        
        :param data: The incoming data, typically a tuple of (timestamp_ms, value)
        :return: The exact same unmodified data
        """
        # Data is currently a simple tuple
        timestamp = data[0]
        value = data[1]
        
        self.logger.debug(f"[PassThruProc] IN:   id={timestamp} | val={value}")
        self.logger.debug(f"[PassThruProc] OUT:  id={timestamp} | val={value}")
        
        return data

class ProcessorPipeline(DataProcessor):
    """
    Executes multiple processors sequentially. Output from the first processor 
    becomes the input for the next. If no processors are defined, returns the 
    data unmodified, mimicking the PassThrough behavior.
    """
    
    def __init__(self, processors=None):
        self.processors = processors if processors is not None else []
        
    def add_processor(self, processor: DataProcessor):
        self.processors.append(processor)
        
    def process(self, data: Tuple) -> Optional[Tuple]:
        # Passes the data through every processor in the chain sequentially
        current_data = data
        for p in self.processors:
            current_data = p.process(current_data)
            # If any processor intentionally drops the packet (returns None), short-circuit the pipeline
            if current_data is None:
                return None
                
        return current_data
