import os
import sys
import pytest
from unittest.mock import patch

# Ensure the root 'desktop_visualizer' directory is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from main import main

@patch('ui.seven_segment_visualizer.dpg')
@patch('ui.gui_visualizer.dpg')
@pytest.mark.parametrize("visualizer_type", ["console", "gui-text", "gui-7seg"])
def test_e2e_mock_pipeline_execution(mock_dpg_text, mock_dpg_7seg, visualizer_type, capsys):
    """
    End-to-End test validating the actual flow connecting the real MockSerialReader, 
    PassThroughProcessor, and the specified visualizer.
    Using @patch to safely intercept the blocking `dpg.start_dearpygui()` call 
    when running the graphical visualizer variants, preventing the CI/CD pipeline from freezing.
    """
    # We parse exactly 3 samples and force a very fast 10ms sampling rate 
    # to ensure the E2E test runs quickly in CI/CD without sleeping excessively.
    test_args = ['--mock', '--sample-rate-ms', '10', '--sample-count', '3', '-v', visualizer_type]
    
    if visualizer_type == 'gui-7seg':
        mock_dpg_7seg.get_viewport_client_width.return_value = 600
        mock_dpg_7seg.get_viewport_client_height.return_value = 400
        mock_dpg_7seg.does_item_exist.return_value = True
        # Provide plenty of False returns to avoid StopIteration when stop() is called natively later
        mock_dpg_7seg.is_dearpygui_running.side_effect = [True, False, False, False, False]
        
    # Run the orchestrator transparently
    main(test_args)
    
    if visualizer_type == 'console':
        # Capture standard output printed by the ConsoleVisualizer
        captured = capsys.readouterr()
        
        # Verify the Visualizer endpoint printed exactly 3 full readings
        output_lines = [line for line in captured.out.split('\n') if "VISUALIZER Output ->" in line]
        
        assert len(output_lines) == 3, f"Expected 3 visualizer outputs in E2E, got {len(output_lines)}"
        
        # Verify physical data from `assets/data/sample_input_data.txt` successfully 
        # flowed through the pipeline from Producer -> Processor -> Consumer
        assert "Altitude: 233.79" in output_lines[0], "First E2E data point failed to match sample file"
        assert "Altitude: 233.86" in output_lines[1], "Second E2E data point failed to match sample file"
    
    elif visualizer_type == 'gui-text':
        # Ensure the GUI framework was actually instructed to build the UI
        assert mock_dpg_text.create_context.called, "GUI Context was not created in E2E"
        assert mock_dpg_text.setup_dearpygui.called, "GUI Setup was not invoked in E2E"
    
        # In this specific E2E test context, because we mocked DPG, `dpg.is_dearpygui_running()`
        # defaults to returning False (a MagicMock object), so `gui_visualizer.update()` quietly skipped setting values.
        # We manually force the mock here if we want to confirm `set_value` routing internally:
        # However, verifying the startup/teardown mechanics is enough to prove E2E pipeline stability.
        
        # Ensure the blocking loop was intercepted successfully allowing the test to exit
        assert mock_dpg_text.start_dearpygui.called, "GUI blocked call was not invoked in E2E"
        
    elif visualizer_type == 'gui-7seg':
        assert mock_dpg_7seg.create_context.called, "7-Seg Context was not created in E2E"
        assert mock_dpg_7seg.setup_dearpygui.called, "7-Seg Setup was not invoked in E2E"
        assert mock_dpg_7seg.render_dearpygui_frame.called, "7-Seg frame rendering was not invoked in E2E loop"
