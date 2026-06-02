import logging
from typing import Tuple
from core.interfaces import DataConsumer
import dearpygui.dearpygui as dpg
import threading

class SevenSegmentVisualizer(DataConsumer):
    """
    A graphics endpoint utilizing Dear PyGui.
    This visualizer displays the telemetry numeric values using 
    large, dynamically scaling simulated 7-segment digital LEDs.
    """
    
    def __init__(self, color=(255, 0, 0, 255), style="led"):
        self.logger = logging.getLogger(__name__)
        self.logger.debug(f"Initializing SevenSegmentVisualizer endpoint (style={style}).")
        self._is_ready = False
        self.current_value = 0.0
        self.color = color
        self.style = style
        self.render_lock = threading.Lock()
        
        if self.style == "lcd":
            # Typical dull pale grey/green LCD backlight
            self.bg_color = (158, 171, 136, 255)
        else:
            self.bg_color = (0, 0, 0, 255)

    def update(self, data: Tuple) -> None:
        """
        Consumes the processed data packet and pushes it to the DPG UI rendering pipeline.
        """
        timestamp = data[0]
        value = data[1]
        
        self.logger.debug(f"[7SegVis]      RECV: id={timestamp} | val={value}")
        self.current_value = value
        
        if self._is_ready and dpg.is_dearpygui_running():
            try:
                # Instead of redrawing from a background thread, we raise a flag for the main thread
                self.needs_redraw = True
            except Exception as e:
                self.logger.error(f"Failed to push data to 7-segment GUI: {e}")

    def _exit_callback(self, sender, app_data):
        self.logger.info("GUI Exit button clicked. Exiting Application.")
        self._is_ready = False
        dpg.stop_dearpygui()

    def _schedule_redraw(self):
        """Thread-safe entry-point for resize callbacks."""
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
        
        margin = 35
        # Account for margin
        usable_w = max(10, w - margin * 2)
        usable_h = max(10, h - margin * 2)
        
        # 5 characters + 1 dot
        num_chars = 5 
        spacing = usable_w * 0.08  # Make the gap much physically wider between characters
        digit_w = (usable_w - (num_chars - 1) * spacing) / max(1, num_chars)
        digit_h = usable_h
        
        if digit_h > digit_w * 2.0:
            digit_h = digit_w * 2.0
        if digit_w > digit_h * 0.7:
            digit_w = digit_h * 0.7
            
        total_w = num_chars * digit_w + (num_chars - 1) * spacing
        start_x = margin + (usable_w - total_w) / 2
        start_y = margin + (usable_h - digit_h) / 2
        
        # Enforce exact length of 6: 5 digits + 1 dot (ex: ' 12.34', '-12.34', '123.45')
        val_str = f"{self.current_value:6.2f}"
        if len(val_str) > 6: 
            val_str = val_str[-6:]
            
        thickness = max(2, digit_w * 0.15)
        
        # Redraw
        for char in val_str:
            if char == '.':
                # Map dot just behind the previous digit
                dot_x = start_x - spacing/2
                dot_y = start_y + digit_h
                dot_r = thickness * 0.8
                dpg.draw_circle([dot_x, dot_y], dot_r, color=self.color, fill=self.color, parent="drawlist")
            else:
                self._draw_digit(char, start_x, start_y, digit_w, digit_h, thickness, self.color)
                start_x += digit_w + spacing

    def _draw_digit(self, char, x, y, w, h, t, color):
        DIGITS = {
            '0': (1,1,1,1,1,1,0), '1': (0,1,1,0,0,0,0), '2': (1,1,0,1,1,0,1),
            '3': (1,1,1,1,0,0,1), '4': (0,1,1,0,0,1,1), '5': (1,0,1,1,0,1,1),
            '6': (1,0,1,1,1,1,1), '7': (1,1,1,0,0,0,0), '8': (1,1,1,1,1,1,1),
            '9': (1,1,1,1,0,1,1), '-': (0,0,0,0,0,0,1), ' ': (0,0,0,0,0,0,0)
        }
        segs = DIGITS.get(char, (0,0,0,0,0,0,0))
        
        # Dim color for off segments
        if self.style == "lcd":
            # For LCD, "off" segments are slightly darker than the pale green background
            # Active ones are typically dark (black, blue)
            bg_r, bg_g, bg_b, _ = self.bg_color
            dim_color = [max(0, int(bg_r * 0.90)), max(0, int(bg_g * 0.90)), max(0, int(bg_b * 0.90)), 255]
        else:
            # For LED, "off" segments are very faint versions of the active glow
            dim_color = [int(c * 0.15) for c in color[:3]] + [255]
            
        gap = t * 0.1 
        
        # Add realistic slant
        slant_offset = w * 0.15
        
        def slant_x(y_pos):
            # Calculate x offset based on y position to sheer the digit (y=0 moves right, y=h stays)
            return (1 - ((y_pos - y) / h)) * slant_offset

        def draw_poly(pts, on):
            c = color if on else dim_color
            slanted_pts = [[px + slant_x(py), py] for px, py in pts]
            dpg.draw_polygon(slanted_pts, color=c, fill=c, parent="drawlist")

        # A (Top)
        draw_poly([[x+t+gap, y], [x+w-t-gap, y], [x+w-t-gap*2, y+t], [x+t+gap*2, y+t]], segs[0])
        # B (Top Right)
        draw_poly([[x+w, y+t+gap], [x+w, y+h/2-gap/2], [x+w-t, y+h/2-t-gap], [x+w-t, y+t+gap*2]], segs[1])
        # C (Bottom Right)
        draw_poly([[x+w, y+h/2+gap/2], [x+w, y+h-t-gap], [x+w-t, y+h-t-gap*2], [x+w-t, y+h/2+t+gap]], segs[2])
        # D (Bottom)
        draw_poly([[x+t+gap, y+h], [x+w-t-gap, y+h], [x+w-t-gap*2, y+h-t], [x+t+gap*2, y+h-t]], segs[3])
        # E (Bottom Left)
        draw_poly([[x, y+h/2+gap/2], [x, y+h-t-gap], [x+t, y+h-t-gap*2], [x+t, y+h/2+t+gap]], segs[4])
        # F (Top Left)
        draw_poly([[x, y+t+gap], [x, y+h/2-gap/2], [x+t, y+h/2-t-gap], [x+t, y+t+gap*2]], segs[5])
        # G (Middle)
        draw_poly([[x+t+gap, y+h/2], [x+t*1.5+gap, y+h/2-t/2], [x+w-t*1.5-gap, y+h/2-t/2], 
                   [x+w-t-gap, y+h/2], [x+w-t*1.5-gap, y+h/2+t/2], [x+t*1.5+gap, y+h/2+t/2]], segs[6])

    def start(self) -> None:
        """
        Spins up the Dear PyGui context window, viewport, and blocking execution loop.
        """
        self.logger.info("Starting Dear PyGui UI 7-Segment loop.")
        
        dpg.create_context()
        
        with dpg.window(label="Arduino Visualizer - 7-Segment", tag="main_window", no_scrollbar=True, no_scroll_with_mouse=True):
            dpg.add_drawlist(tag="drawlist", width=0, height=0)  # Recreated immediately on draw

        with dpg.theme() as global_theme:
            with dpg.theme_component(dpg.mvAll):
                # Set background to black
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, self.bg_color, category=dpg.mvThemeCat_Core)
                dpg.add_theme_style(dpg.mvStyleVar_ItemSpacing, 10, 10)
                dpg.add_theme_style(dpg.mvStyleVar_WindowPadding, 0, 0)
                dpg.add_theme_style(dpg.mvStyleVar_WindowBorderSize, 0)
        dpg.bind_theme(global_theme)
        
        dpg.create_viewport(title='Arduino Custom Data Visualizer (7-Segment)', width=600, height=350, always_on_top=True)
        
        # Tie the resize event to re-render the GUI
        dpg.set_viewport_resize_callback(lambda: self._schedule_redraw())
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        dpg.set_primary_window("main_window", True)
        
        # UI is safe to receive value updates
        self._is_ready = True
        
        # Build initial blank display before data arrives
        self.needs_redraw = True
        
        # Manually loop over frames so we sync DPG drawing perfectly to the framerate without screen tearing
        while dpg.is_dearpygui_running():
            try:
                if getattr(self, 'needs_redraw', False):
                    self._schedule_redraw_unsafe()
                    self.needs_redraw = False
                dpg.render_dearpygui_frame()
            except Exception as e:
                self.logger.error(f"Failed to manually render GUI: {e}")
                
        dpg.destroy_context()

    def stop(self) -> None:
        """
        Signals the Dear PyGui context to shut down cleanly from a background script.
        """
        self._is_ready = False
        if dpg.is_dearpygui_running():
            self.logger.info("Stopping PyGui 7-Segment loop from backend.")
            dpg.stop_dearpygui()
