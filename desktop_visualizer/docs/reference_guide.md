# Reference Guide

## Data Protocol

The Core logic communicates with the UI (and downstream processors) via a standard thread-safe `queue.Queue`.

### Standard Data Packet

Data is emitted from the `mock_reader` or `serial_reader` immediately upon receipt in the following tuple format:
`packet = (timestamp_ms: int, value: float)`

- **`timestamp_ms`**: an integer universally representing absolute time since epoch in milliseconds (`int(time.time() * 1000)`).
- **`value`**: The parsed decimal value sent by the Arduino (or read from the test file).

## Command-Line Arguments

The application is executed via `desktop_visualizer/main.py` (or through the `run_app` scripts). It accepts the following arguments to control its behavior:

- **`--mock [{1col,3col,interrupted}]`**
    *Type: Optional String Flag*
    Use mock data files instead of connecting to physical hardware. If provided without a value, defaults to `1col` which reads from `sample_input_data.txt`. Providing `3col` reads from the multi-column `sample_3_col.txt`. Providing `interrupted` reads from `sample_int_res.txt` to test streams with broken lines and interruptions.
- **`-c, --data-column <int>`**
    *Default: `1`*
    Specifies which column (1-indexed) of the data stream or mock file to read from. Commas in incoming streams are dynamically treated as spaces. The application detects the actual available column dynamically on the first valid line. If a requested column does not exist, it securely falls back to the max available column and locks that index for the rest of the session. Subsequent malformed lines missing this locked column are safely ignored as logged warnings. Streams that pause their transmission trigger a "broken or paused" warning, followed by a "resumed" info when they recover.
- **`--port <string>`**
    *Default: None*
    The physical serial port where the Arduino is connected. On macOS/Linux, this is usually something like `/dev/ttyUSB0` or `/dev/ttyACM0`. If not in `--mock` mode, failing to provide this will throw an error (or prompt for it if using `run_app` scripts).
- **`--sample-rate-ms <int>`**
    *Default: `200`*
    The rate in milliseconds at which the mock reader emits data lines from the sample file. Useful for slowing down simulation. Ignored if `--mock` is not set.
- **`--sample-count <int>`**
    *Default: `0` (infinite) for both mock and live hardware*
    The maximum number of samples the application should read from the hardware or mock stream before it completes its run loop and safely exits. If this value is less than or equal to 0, the application will loop infinitely until forcefully closed or timed out.
- **`--timeout-ms <int>`**
    *Default: `None`*
    How many milliseconds to wait for a line before shutting down safely.
  
    An inactivity timeout in milliseconds. If no valid data is received from the active reader for this duration, the application will forcefully exit.
- **`-p, --processors <string>`**
    *Default: `pass`*
    A comma-separated chain of processing blocks to execute sequentially. Syntax allows parameters separated by colons (e.g., `avg:1500,tare,ds:500`). Detailed below.
- **`-v, --visualizer <string>`**
    *Default: `console`*
    The UI endpoint consumer to display the processed data. Options are `console` (prints directly to standard output), `gui-text` (simple text-based GUI), `gui-7seg` (realistic 7-segment display), or `gui-gauge` (analog dial display).
    You can customize the `gui-7seg` display style via colon-separated flags. Colors: `red`, `green`, `amber`, `white`, `blue`, `black`. Styles: `led` or `lcd`.
    Examples: `gui-7seg:amber`, `gui-7seg:black:lcd`, `gui-7seg:blue:led`, `gui-gauge`.
- **`--debug`**
    *Type: Flag*
    Overrides the default logging configurations and forces the application into `DEBUG` mode, outputting highly detailed diagnostic information to both the console and the log file.
- **`--no-console`**
    *Type: Flag (Windows Only)*
    Hides the background command terminal upon startup when running the standalone `.exe` instead of keeping it visible by default. Standard `sys.stdout` will be dynamically disabled.
The application architecture utilizes a dynamic processor pipeline, transforming the incoming data packets before they reach the visualization consumer.

### Syntax

Processors are chained together sequentially using commas. Parameters for individual processors are appended using colons.
Format: `--processors name:param1:param2,name:param,name`

### Available Processors

| Alias | Full Class Name | Parameters | Default Params | Description | Output Payload |
| --- | --- | --- | --- | --- | --- |
| `pass` | `PassThroughProcessor` | 0 | N/A | Bypasses all math and forwards data unmodified. | `(time, raw)` |
| `avg` | `MovingAverageProcessor` | 1 (`window_ms`) | `1000` | Smooths jittery hardware data using a sliding time-elapsed window. | `(time, raw, smoothed)` |
| `tare` | `TareProcessor` | 0 | N/A | Calculates relative height by establishing a zero-baseline mathematically on command. | `(time, raw, smoothed, relative)` |
| `ds` | `DownsamplingProcessor` | 1 (`interval_ms`) | `5000` | Rate-limits the output stream, dropping any packets that arrive before the interval elapses. | *(Depends on previous blocks)* |

### Example Pipelines

- **`avg:20,avg:5000`**: Chains two moving averages consecutively. Applies a tight 20ms hardware debounce filter, followed by a heavy 5-second smoothing filter.
- **`avg:1500,tare,ds:500`**: The typical classroom setup. Smooths noisy data over 1.5 seconds, computes hill-height relativity, and limits UI updates to 500ms (2 FPS) for readability.

## Logging Extensibility

The application natively supports advanced Python logging through standard library conventions.

- **Configuration File (`desktop_visualizer/config/logging.json`)**: Allows teachers/users to modify log output destinations, formats, and levels manually without touching application code.
- **Output Types**: By default, logs are sent to to both the standard Console output AND write systematically to `desktop_visualizer/logs/visualizer.log`, creating archived crash evidence.
- **Processing Chain Logging**: On startup, an `INFO` level log maps out the complete instantiated pipeline. For instance, `INFO   : Processing Chain: LIVE reader (COM4, col 1) > avg:1000 > ds:500 > gui-7seg` transparently confirms the selected hardware port, the specific column parsed, any processors attached, and the ending visualizer.
- **Missing File Safeties**: If the configuration file gets accidentally deleted, the application has built-in code definitions to safely fallback to basic console logging formats without crashing.

## Concept
