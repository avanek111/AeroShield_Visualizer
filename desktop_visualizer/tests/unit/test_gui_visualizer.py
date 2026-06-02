import pytest
import datetime
from unittest.mock import patch, MagicMock
from ui.gui_visualizer import GuiVisualizer

@patch('ui.gui_visualizer.dpg')
def test_gui_visualizer_update_logic(mock_dpg):
    """
    Tests the logic of the GUI Visualizer independently of the rendering engine.
    Ensures data lineage, text formatting, and ring buffer limits operate correctly.
    """
    mock_dpg.is_dearpygui_running.return_value = True
    
    gui = GuiVisualizer()
    gui.max_lines = 3  # Force a smaller max_lines limit for easier testing
    gui._is_ready = True # Override security flag during headless test
    
    base_time_ms = 1680000000000 # fixed time for deterministic output
    
    # 1. Update with first value
    gui.update((base_time_ms, 25.5))
    assert len(gui.text_lines) == 1
    assert "25.5" in gui.text_lines[0]
    
    # 2. Update with second value
    gui.update((base_time_ms + 1000, 26.0))
    assert len(gui.text_lines) == 2
    assert "26.0" in gui.text_lines[0] # Insert at top (index 0)
    assert "25.5" in gui.text_lines[1]
    
    # 3. Update with third value
    gui.update((base_time_ms + 2000, 27.5))
    assert len(gui.text_lines) == 3
    
    # 4. Overflow the ring buffer
    gui.update((base_time_ms + 3000, 28.0))
    assert len(gui.text_lines) == 3 # Should not exceed max_lines
    assert "28.0" in gui.text_lines[0] # Newest at top
    assert "25.5" not in gui.text_lines # Oldest should be popped off the bottom
    
    # Verify the Dear PyGui backend was actually commanded to update the text value
    expected_output = "\n".join(gui.text_lines)
    mock_dpg.set_value.assert_called_with("gui_output_text", expected_output)

@patch('ui.gui_visualizer.dpg')
def test_gui_visualizer_start_stop(mock_dpg):
    """
    Tests that the GUI lifecycle methods correctly call the underlying DPG framework.
    """
    gui = GuiVisualizer()
    
    # Start
    gui.start()
    mock_dpg.create_context.assert_called_once()
    mock_dpg.setup_dearpygui.assert_called_once()
    mock_dpg.show_viewport.assert_called_once()
    mock_dpg.start_dearpygui.assert_called_once() # This is the blocking call
    mock_dpg.destroy_context.assert_called_once()
    
    # Stop
    mock_dpg.is_dearpygui_running.return_value = True
    gui.stop()
    mock_dpg.stop_dearpygui.assert_called_once()
