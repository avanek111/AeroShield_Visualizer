import logging
import logging.config
import argparse
import queue
import time
import datetime
import os
import sys
import json

# Ensure our 'src' folder is reachable by Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), 'src')))

from core.mock_reader import MockSerialReader
from core.serial_reader import SerialReader
from core.processor import (
    ProcessorPipeline,
    PassThroughProcessor,
    MovingAverageProcessor,
    TareProcessor,
    DownsamplingProcessor
)
from core.pipeline import PipelineOrchestrator
from ui.console_visualizer import ConsoleVisualizer
from ui.gui_visualizer import GuiVisualizer
from ui.seven_segment_visualizer import SevenSegmentVisualizer
from ui.gauge_visualizer import GaugeVisualizer
import threading

def get_runtime_dir():
    """Returns the base runtime directory. In PyInstaller --onefile, this is the sys._MEIPASS temp dir."""
    if getattr(sys, 'frozen', False):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))

def get_user_dir():
    """Returns the user-facing directory for logs and user configs. If packaged, it's alongside the .exe."""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))

def manage_console(no_console=False):
    """Hides the console window on Windows if no_console is True."""
    if sys.platform == "win32" and no_console:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        user32 = ctypes.windll.user32
        hwnd = kernel32.GetConsoleWindow()
        if hwnd:
            user32.ShowWindow(hwnd, 0) # SW_HIDE

def setup_logging(debug_mode=False, no_console=False):
    """Configures the logging library via JSON config with a fallback to basic logging."""
    user_dir = get_user_dir()
    os.makedirs(os.path.join(user_dir, 'logs'), exist_ok=True)
    
    # Check for user-editable config next to the executable, fallback to the bundled default config
    user_config_path = os.path.join(user_dir, 'config', 'logging.json')
    bundled_config_path = os.path.join(get_runtime_dir(), 'config', 'logging.json')
    
    config_path = user_config_path if os.path.exists(user_config_path) else bundled_config_path

    if os.path.exists(config_path):
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
            
            # Make sure file handler saves exactly to the absolute logs folder
            if 'file' in config.get('handlers', {}):
                log_filename = config['handlers']['file'].get('filename', 'logs/visualizer.log')
                config['handlers']['file']['filename'] = os.path.normpath(os.path.join(user_dir, log_filename))
                
            # If --debug was passed, override root and all handlers to DEBUG
            if debug_mode:
                config['root']['level'] = 'DEBUG'
                for handler in config['handlers'].values():
                    handler['level'] = 'DEBUG'
                    
            # Disable console output if the console window is disabled
            if no_console and 'console' in config.get('root', {}).get('handlers', []):
                config['root']['handlers'].remove('console')
                    
            logging.config.dictConfig(config)
        except Exception as e:
            handlers = [logging.FileHandler(os.path.join(user_dir, 'logs', 'visualizer.log'), encoding='utf-8')]
            if not no_console:
                handlers.append(logging.StreamHandler(sys.stdout))
                
            logging.basicConfig(level=logging.DEBUG if debug_mode else logging.INFO, 
                                format='[%(threadName)-12s] %(levelname)-7s: %(message)s',
                                handlers=handlers)
            logging.error(f"Failed to load user logging config {config_path}: {e}")
    else:
        # Fallback if config is missing completely
        handlers = [logging.FileHandler(os.path.join(user_dir, 'logs', 'visualizer.log'), encoding='utf-8')]
        if not no_console:
            handlers.append(logging.StreamHandler(sys.stdout))
            
        logging.basicConfig(level=logging.DEBUG if debug_mode else logging.INFO, 
                            format='[%(threadName)-12s] %(levelname)-7s: %(message)s',
                            handlers=handlers)

def parse_processor_config(config_str: str):
    """
    Parses a sequence like 'avg:1500,tare,ds:500' into a struct:
    [('avg', ['1500']), ('tare', []), ('ds', ['500'])]
    """
    if not config_str or not config_str.strip():
        return []
        
    parsed = []
    for chunk in config_str.split(','):
        if not chunk.strip(): 
            continue
        parts = chunk.strip().split(':')
        proc_name = parts[0].strip()
        proc_params = [p.strip() for p in parts[1:]]
        parsed.append((proc_name, proc_params))
    return parsed

def parse_arguments(args_list=None):
    """Extracts command line parsing wrapper for testability."""
    parser = argparse.ArgumentParser(
        description="Arduino Visualizer Desktop App",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument('--mock', nargs='?', const='1col', choices=['1col', '3col', 'interrupted'], default=None, help="Use mock data instead of real hardware. Optionally specify '1col' (default when flag is present), '3col', or 'interrupted' to test corrupted stream recovery")
    parser.add_argument('-c', '--data-column', type=int, default=1, help="Which column of the data to read (1-indexed). Defaults to 1. If higher than available, reads the last column.")
    parser.add_argument('--port', type=str, default=None, help="Serial port for the Arduino (e.g., COM3 or /dev/ttyUSB0)")
    parser.add_argument('--timeout-ms', type=int, dest='timeout_ms', default=None, help="Exit application if no data arrives within this many milliseconds")
    parser.add_argument('--sample-rate-ms', type=int, dest='sample_rate_ms', default=200, help="Sample rate in milliseconds for the mock reader")
    parser.add_argument('--sample-count', type=int, dest='sample_count', default=None, help="Number of samples to read before exiting (<=0 means infinite). Defaults to 0 (infinite)")
    parser.add_argument('--debug', action='store_true', help="Run the application in DEBUG logging mode, capturing detailed diagnostic output")
    parser.add_argument('--no-console', action='store_true', help="Hide the background console window on startup and write logs to file only (Windows only)")
    parser.add_argument('-p', '--processors', type=str, dest='processors', default="pass", help="""Comma-separated chain of processing logic blocks.
Available processors:
  pass      (Bypass all math, forward unmodified data)
  avg:<ms>  (Moving average filter over window of <ms> milliseconds. Default: 1000)
  tare      (Sets a zero-baseline mathematically)
  ds:<ms>   (Downsample/rate-limit output to <ms> interval. Default: 5000)
Example: -p avg:1500,tare,ds:500""")
    parser.add_argument('-v', '--visualizer', type=str, dest='visualizer', default="gui-7seg", help="""The UI endpoint consumer to display the data. Options:
  console   (Prints directly to standard output)
  gui-text  (Text-based graphical representation)
  gui-7seg  (Realistic 7-segment display)
     Customizable via colon syntax: gui-7seg:<color>:<style>
  gui-gauge (Analog gauge display with needle)""")
    
    args = parser.parse_args(args_list)
    if args.sample_count is None:
        args.sample_count = 0
        
    return args

def setup_reader(args, data_queue):
    """Instantiates the correct reader object based on parsed arguments."""
    if args.mock:
        if args.mock == '3col':
            filename = 'sample_3_col.txt'
        elif args.mock == 'interrupted':
            filename = 'sample_int_res.txt'
        else:
            filename = 'sample_input_data.txt'
            
        sample_file = os.path.join(get_runtime_dir(), 'assets', 'data', filename)
        logging.debug(f"Mode: MOCK -> Reading from {sample_file} (Rate: {args.sample_rate_ms}ms)")
        return MockSerialReader(file_path=sample_file, data_queue=data_queue, sample_rate_ms=args.sample_rate_ms, data_column=args.data_column)
    else:
        if not args.port:
            try:
                # Prompt dynamically via terminal if the port wasn't provided in the launch command
                args.port = input("Enter the Arduino COM port (e.g., COM3 or /dev/ttyUSB0): ").strip()
                if not args.port:
                    logging.error("No port provided. A --port must be specified when starting a LIVE hardware session.")
                    sys.exit(1)
            except (EOFError, KeyboardInterrupt):
                sys.exit(1)
                
        logging.debug(f"Mode: LIVE -> Connecting to physical port {args.port}")
        return SerialReader(port=args.port, baudrate=115200, data_queue=data_queue, data_column=args.data_column)

def build_pipeline(parsed_config) -> ProcessorPipeline:
    """Instantiates processors based on the parsed configuration and adds them to a pipeline."""
    pipeline = ProcessorPipeline()
    for proc_name, params in parsed_config:
        if proc_name == 'pass':
            pipeline.add_processor(PassThroughProcessor())
        elif proc_name == 'avg':
            window_ms = int(params[0]) if params else 1000
            pipeline.add_processor(MovingAverageProcessor(window_ms=window_ms))
        elif proc_name == 'tare':
            pipeline.add_processor(TareProcessor())
        elif proc_name == 'ds':
            interval_ms = int(params[0]) if params else 5000
            pipeline.add_processor(DownsamplingProcessor(interval_ms=interval_ms))
        else:
            logging.warning(f"Unknown processor alias: '{proc_name}'. Skipping.")
    
    if not pipeline.processors:
        logging.warning("No valid processors found in config. Defaulting to PassThroughProcessor.")
        pipeline.add_processor(PassThroughProcessor())
        
    return pipeline

def setup_consumer(args):
    """Instantiates the correct visualizer endpoint based on arguments."""
    vis_parts = args.visualizer.split(':')
    base_vis = vis_parts[0]

    if base_vis == 'gui-text':
        return GuiVisualizer()
    elif base_vis == 'gui-gauge':
        # Path to the image you just selected
        img_path = os.path.join(get_runtime_dir(), 'assets', 'pictures', 'harley_gauge.png')
        
        # Hardcoding the exact extents found in the sample file
        return GaugeVisualizer(image_path=img_path, min_val=-36.25, max_val=233.94)
    elif base_vis == 'gui-7seg':
        colors = {
            "red":   (255, 30, 30, 255),
            "green": (50, 255, 50, 255),
            "amber": (255, 191, 0, 255),
            "white": (240, 240, 255, 255),
            "blue":  (30, 144, 255, 255),
            "black": (30, 30, 30, 255)
        }
        
        # Default LED style
        color_name = "red"
        style = "led"
        
        # Parse params
        for part in vis_parts[1:]:
            part_lower = part.lower()
            if part_lower in colors:
                color_name = part_lower
            elif part_lower in ["led", "lcd"]:
                style = part_lower
                
        color_tuple = colors.get(color_name, (255, 30, 30, 255))
        return SevenSegmentVisualizer(color=color_tuple, style=style)
        
    return ConsoleVisualizer()

def global_exception_handler(exc_type, exc_value, exc_traceback):
    """Intercepts unhandled exceptions and routes them to the logging framework instead of just stderr."""
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    logging.critical("Uncaught Exception Detected", exc_info=(exc_type, exc_value, exc_traceback))

def global_thread_exception_handler(args):
    """Intercepts unhandled exceptions from background threads."""
    if issubclass(args.exc_type, KeyboardInterrupt):
        return
    logging.critical(f"Uncaught Exception in thread {args.thread.name if args.thread else 'Unknown'}", 
                     exc_info=(args.exc_type, args.exc_value, args.exc_traceback))

def main(args_list=None):
    args = parse_arguments(args_list)
    
    # Hide console if requested, but force it to stay visible if the user chose the console visualizer explicitly
    effectively_hide_console = args.no_console and args.visualizer != 'console'
    
    manage_console(effectively_hide_console)
    setup_logging(args.debug, effectively_hide_console)
    
    # Hook all unhandled exceptions to the standard logging framework
    sys.excepthook = global_exception_handler
    threading.excepthook = global_thread_exception_handler
    
    # 1. Setup Data Source (Producer)
    data_queue = queue.Queue()
    producer = setup_reader(args, data_queue)

    # 2. Setup Logic Layer (Processor)
    parsed_config = parse_processor_config(args.processors)
    pipeline = build_pipeline(parsed_config)
    logging.debug(f"Processor Pipeline configured with {len(pipeline.processors)} processors.")

    # 3. Setup Visualization (Consumer)
    consumer = setup_consumer(args)

    # Log the complete processing chain
    if args.mock:
        reader_desc = f"MOCK reader ({args.mock}, col {args.data_column})"
    else:
        reader_desc = f"LIVE reader ({args.port}, col {args.data_column})"
    chain_parts = []
    for proc_name, params in parsed_config:
        if params:
            chain_parts.append(f"{proc_name}:{':'.join(params)}")
        else:
            chain_parts.append(proc_name)
            
    chain_str = " > ".join(chain_parts) if chain_parts else "pass"
    logging.info(f"Processing Chain: {reader_desc} > {chain_str} > {args.visualizer}")

    # 4. Bind the formal pipeline architecture
    orchestrator = PipelineOrchestrator(producer, pipeline, consumer)
    
    # 5. Start Execution
    # The background orchestrator thread to poll the sensor independently of the GUI
    # The orchestrator will internally start the producer ONLY when the consumer is ready.
    orchestrator_thread = threading.Thread(
        target=orchestrator.run, 
        kwargs={'timeout_ms': args.timeout_ms, 'max_readings': args.sample_count},
        daemon=True,
        name="Orchestrator"
    )
    orchestrator_thread.start()

    try:
        vis_parts = args.visualizer.split(':')
        if vis_parts[0].startswith('gui'):
            # Block the main thread with the PyGui renderer window
            consumer.start()
        else:
            # When rendering strictly over console, just wait for backend to finish
            while orchestrator_thread.is_alive():
                orchestrator_thread.join(0.5)
    except KeyboardInterrupt:
        logging.info("Shutting down via KeyboardInterrupt...")
    finally:
        if producer:
            producer.stop()
        if consumer:
            consumer.stop()
        
        # Give the orchestrator thread a moment to shut down gracefully
        # to prevent background threads from outliving testing boundaries
        if orchestrator_thread and orchestrator_thread.is_alive():
            orchestrator_thread.join(1.0)
            
if __name__ == "__main__":
    main()