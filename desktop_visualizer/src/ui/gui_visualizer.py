import logging
import datetime
from typing import Tuple
from core.interfaces import DataConsumer
import dearpygui.dearpygui as dpg
import threading

class GuiVisualizer(DataConsumer):
    """
    A foundational graphics endpoint utilizing Dear PyGui.
    This first iteration displays incoming mathematical data similarly to the
    ConsoleVisualizer but inside a physical window frame.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.logger.debug("Initializing GuiVisualizer endpoint.")
        self.text_lines = []
        self.max_lines = 15
        self._is_ready = False
        self.render_lock = threading.Lock()

    def update(self, data: Tuple) -> None:
        """
        Consumes the processed data packet and pushes it to the DPG text queue.
        Because this is called from the Orchestrator thread, we safely update
        the string state and then set the DPG value.
        """
        timestamp = data[0]
        value = data[1]
        
        self.logger.debug(f"[GuiVis]       RECV: id={timestamp} | val={value}")
        
        time_str = datetime.datetime.fromtimestamp(timestamp / 1000.0).strftime('%H:%M:%S.%f')[:-3]
        new_line = f"VISUALIZER Output -> Time: {time_str} | Altitude: {value}"
        
        self.text_lines.insert(0, new_line)
        if len(self.text_lines) > self.max_lines:
            self.text_lines.pop()
            
        # Push the concatenated string safely back to the Dear PyGui UI Thread
        # We must explicitly check if the UI engine is fully initialized to avoid a C++ hard crash
        if self._is_ready and dpg.is_dearpygui_running():
            with self.render_lock:
                try:
                    dpg.set_value("gui_output_text", "\n".join(self.text_lines))
                except Exception as e:
                    self.logger.error(f"Failed to push data to GUI: {e}")

    def _exit_callback(self, sender, app_data):
        self.logger.info("GUI Exit button clicked. Exiting Application.")
        self._is_ready = False
        dpg.stop_dearpygui()

    def start(self) -> None:
        """
        Spins up the Dear PyGui context window, viewport, and blocking execution loop.
        """
        self.logger.info("Starting Dear PyGui UI loop.")
        
        dpg.create_context()
        
        # Primary Window Configuration
        with dpg.window(label="Arduino Visualizer - Text Output", tag="main_window"):
            dpg.add_text("Awaiting telemetry...", tag="gui_output_text")
            dpg.add_separator()
            dpg.add_button(label="Exit Application", callback=self._exit_callback, width=200)

        # Scale elements comfortably
        with dpg.theme() as global_theme:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 10, 10)
        dpg.bind_theme(global_theme)
        
        dpg.create_viewport(title='Arduino Custom Data Visualizer', width=600, height=400, always_on_top=True)
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        # Ensures the window scales correctly inside the OS Viewport
        dpg.set_primary_window("main_window", True)
        
        # UI is physically fully constructed and safe to receive multi-threaded value updates
        self._is_ready = True

        # Block the thread until exit
        dpg.start_dearpygui()
        
        # Cleanup
        self._is_ready = False
        dpg.destroy_context()

    def stop(self) -> None:
        """
        Graceful teardown hook called natively upon pipeline exit.
        """
        self._is_ready = False
        if dpg.is_dearpygui_running():
            self.logger.info("Stopping Dear PyGui UI loop from backend.")
            dpg.stop_dearpygui()