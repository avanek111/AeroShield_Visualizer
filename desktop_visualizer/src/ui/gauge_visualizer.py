import logging
import math
import os
from typing import Tuple
from core.interfaces import DataConsumer
import dearpygui.dearpygui as dpg
import threading

class GaugeVisualizer(DataConsumer):
    """
    A graphics endpoint utilizing Dear PyGui.
    This visualizer draws an analog dial using a background image and an overlaid dynamic needle.
    """
    
    def __init__(self, image_path: str, min_val: float = -50.0, max_val: float = 250.0):
        self.logger = logging.getLogger(__name__)
        self.logger.debug("Initializing GaugeVisualizer endpoint.")
        self._is_ready = False
        self.current_value = min_val
        self.min_val = min_val
        self.max_val = max_val
        self.image_path = image_path
        self.render_lock = threading.Lock()
        
        # Pivot point (Center) and needle length relative to image size
        # We will dynamically calculate these once the image loads
        self.texture_id = "gauge_texture"
        self.img_w = 100
        self.img_h = 100
        
        # Angles in radians (Standard math: 0 is Right (3 o'clock), moving clockwise)
        # 135 degrees = Bottom Left 
        # 405 degrees = 45 degrees = Bottom Right
        self.angle_min = math.radians(135)
        self.angle_max = math.radians(405)

    def load_texture(self):
        """Loads the PNG into Dear PyGui's texture registry."""
        if not os.path.exists(self.image_path):
            self.logger.error(f"Image not found: {self.image_path}")
            return
            
        try:
            width, height, channels, data = dpg.load_image(self.image_path)
            self.img_w = width
            self.img_h = height
            with dpg.texture_registry(show=False):
                dpg.add_static_texture(width=width, height=height, default_value=data, tag=self.texture_id)
        except Exception as e:
            self.logger.error(f"Failed to load image texture: {e}")

    def update(self, data: Tuple) -> None:
        """ Consumes the processed data packet and pushes it to UI. """
        timestamp = data[0]
        value = data[1]
        
        # Constrain value strictly to the limits of the dial
        value = max(self.min_val, min(self.max_val, value))
        self.current_value = value
        
        if self._is_ready and dpg.is_dearpygui_running():
            self.needs_redraw = True

    def start(self) -> None:
        """ Spins up the Dear PyGui context window, viewport, and blocking execution loop. """
        self.logger.info("Starting Dear PyGui UI Gauge loop.")
        
        dpg.create_context()
        
        # Try loading texture
        self.load_texture()
        
        # Calculate dynamic pivot based on loaded image
        center_x = self.img_w / 2
        center_y = self.img_h / 2
        
        with dpg.window(label="Arduino Visualizer - Gauge", tag="main_window", no_scrollbar=True, no_scroll_with_mouse=True):
            dpg.add_drawlist(tag="drawlist", width=self.img_w, height=self.img_h)

        with dpg.theme() as global_theme:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (20, 20, 20, 255), category=dpg.mvThemeCat_Core)
                dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 0, 0)
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
                dpg.add_theme_style(dpg.mvStyleVar_WindowBorderSize, 0)
        dpg.bind_theme(global_theme)
        
        # Add slight buffer to window size to fit exact image size 
        win_w = max(400, self.img_w + 15)
        win_h = max(450, self.img_h + 35)
        
        dpg.create_viewport(title='Arduino Custom Data Visualizer (Gauge)', width=win_w, height=win_h, always_on_top=True)
        dpg.set_viewport_resize_callback(lambda: self._schedule_redraw())
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.set_primary_window("main_window", True)
        
        self._is_ready = True
        self.needs_redraw = True
        
        while dpg.is_dearpygui_running():
            try:
                if getattr(self, 'needs_redraw', False):
                    self._schedule_redraw_unsafe()
                    self.needs_redraw = False
                dpg.render_dearpygui_frame()
            except Exception as e:
                self.logger.error(f"Failed to push data to Gauge GUI: {e}")

    def stop(self) -> None:
        self.logger.info("Stopping Gauge Visualizer.")
        self._is_ready = False
        if dpg.is_dearpygui_running():
            dpg.stop_dearpygui()
            dpg.destroy_context()

    def _schedule_redraw(self):
        """Thread-safe entry point for resize callbacks."""
        self.needs_redraw = True

    def _schedule_redraw_unsafe(self):
        """Internal logic. Must be called from inside a render_lock."""
        if not dpg.does_item_exist("main_window"): return
        
        w = max(10, dpg.get_viewport_client_width())
        h = max(10, dpg.get_viewport_client_height())
        
        if dpg.does_item_exist("drawlist"):
            dpg.delete_item("drawlist", children_only=True)
            dpg.configure_item("drawlist", width=w, height=h)
        else:
            dpg.add_drawlist(tag="drawlist", parent="main_window", width=w, height=h, pos=[0, 0])
        
        if dpg.does_alias_exist(self.texture_id):
            # Center the image in the current window
            img_x = (w - self.img_w) / 2
            img_y = (h - self.img_h) / 2
            dpg.draw_image(self.texture_id, pmin=[img_x, img_y], pmax=[img_x + self.img_w, img_y + self.img_h], parent="drawlist")
            
            # Gauge Mathematics
            # Assuming pivot is at horizontal center and lower half vertically
            pivot_x = img_x + (self.img_w / 2) + 3
            # Moved higher by 3 widths of the grey circle (radius 12, width 24. 3 * 24 = 72 pixels)
            pivot_y = img_y + (self.img_h * 0.55) - 44 
            needle_length = self.img_w * 0.250 # Needle length
            
            # Map value to angle
            val_percent = (self.current_value - self.min_val) / (max(1.0, self.max_val - self.min_val))
            angle = self.angle_min + (val_percent * (self.angle_max - self.angle_min))
            
            # Tip coordinates (Trig)
            tip_x = pivot_x + math.cos(angle) * needle_length
            tip_y = pivot_y + math.sin(angle) * needle_length
            
            # Draw Needle
            dpg.draw_line([pivot_x, pivot_y], [tip_x, tip_y], color=(255, 50, 20, 255), thickness=4, parent="drawlist")
            # Draw central pin
            dpg.draw_circle([pivot_x, pivot_y], 12, color=(50, 50, 50, 255), fill=(100, 100, 100, 255), parent="drawlist")
