from typing import Protocol, Tuple, Optional
import queue

class DataProducer(Protocol):
    """
    Python equivalent of a Java interface using structural subtyping (Duck Typing).
    In modern Python, `Protocol` defines the contract natively. Any class that 
    has these fields and methods is automatically considered a 'DataProducer' 
    without needing explicit inheritance.
    """
    
    data_queue: queue.Queue
    running: bool
    
    def start(self) -> None: ...
    def stop(self) -> None: ...

class DataProcessor(Protocol):
    def process(self, data: Tuple) -> Optional[Tuple]: ...

class DataConsumer(Protocol):
    def update(self, data: Tuple) -> None: ...
    def start(self) -> None: ...
    def stop(self) -> None: ...
