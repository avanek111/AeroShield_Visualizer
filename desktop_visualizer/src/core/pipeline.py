import queue
import time
import logging
from core.interfaces import DataProducer, DataProcessor, DataConsumer

class PipelineOrchestrator:
    """
    Connects the independent interfaces: Producer -> Processors -> Consumer.
    Replaces the previous 'main_loop' orchestration logic to strictly encapsulate the pipeline.
    """
    def __init__(self, 
                 producer: DataProducer, 
                 processor: DataProcessor, 
                 consumer: DataConsumer):
        self.producer = producer
        self.processor = processor
        self.consumer = consumer
        self.logger = logging.getLogger(__name__)

    def run(self, timeout_ms: int = None, max_readings: int = 10) -> None:
        """
        The central extraction loop that spins indefinitely passing data forward.
        """
        # Block data generation until the consumer/UI backend guarantees it is instantiated.
        # This prevents hardware starvation/deadlocks when the hardware generates packets instantly.
        if hasattr(self.consumer, "_is_ready"):
            while not getattr(self.consumer, "_is_ready", True):
                time.sleep(0.01)

        # UI is verified to be ready (or doesn't require a ready flag). Start raw hardware reading.
        self.producer.start()

        if max_readings <= 0:
            self.logger.info("Waiting for data... (Infinite mode - press Ctrl+C to stop)")
        else:
            self.logger.info(f"Waiting for data... (Printing first {max_readings} readings)")
        
        count = 0
        last_data_time = time.time()
        
        while max_readings <= 0 or count < max_readings:
            if not self.producer.running:
                self.logger.info("Producer has stopped gracefully. Exiting main loop.")
                break
            
            try:
                # 1. Block and poll from the Producer's thread-safe queue
                raw_data = self.producer.data_queue.get(timeout=0.1)
                
                self.logger.debug(f"[MainLoop]     RECV: id={raw_data[0]} | val={raw_data[1]}")
                
                # 2. Mathematical/Logic layer
                processed_data = self.processor.process(raw_data)
                
                # 3. Presentation layer (only if the processor pipeline didn't drop the packet)
                if processed_data is not None:
                    self.consumer.update(processed_data)
                    count += 1
                
                last_data_time = time.time()
                
            except queue.Empty:
                if timeout_ms is not None:
                    if ((time.time() - last_data_time) * 1000) > timeout_ms:
                        self.logger.error(f"Inactivity timeout of {timeout_ms} ms exceeded. No data arriving. Exiting.")
                        break

        # Cleanup: Check if the Orchestrator loop ended due to sample count and shutdown the producer
        if max_readings > 0 and count >= max_readings and self.producer.running:
            self.logger.info(f"Target sample count of {max_readings} reached. Shutting down producer.")
            self.producer.stop()
