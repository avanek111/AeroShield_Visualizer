# System Description

## Concept

A modular Python desktop application utilizing a formal Pipeline architecture. This strictly separates the USB hardware logic and mathematical processing from the data rendering, allowing the entire UI framework (Consumer) to be seamlessly swapped or replaced entirely without affecting the core application logic (Producers and Processors).

Currently targeting Dear PyGui based on requirements, but architected for flexibility. Data points are timestamped strictly upon arrival at the hardware/mock layer to ensure accurate temporal plotting (like an Oscilloscope) and time-aware floating averages.

## Monorepo Architecture

This project is a Monorepo containing three co-dependent projects:

1. `arduino_firmware/`: The C++ microcontroller codebase.
2. `desktop_visualizer/`: The Python interface running on the teacher's PC.
3. `upload_tools/`: Batch scripts to compile and flash the firmware.

## Hardware Abstraction Layer

To ensure testability and allow developers to design UI components without needing physical Arduino hardware, the project utilizes an interface layer (`queue.Queue`) fed by abstract readers:

- `serial_reader.py`: The live PySerial implementation reading from physical COM ports.
- `mock_reader.py`: Reads pre-recorded test files (e.g., `sample_input_data.txt`), simulating timing delays, and emits identical data structures.

## Desktop Visualizer Component

### Intent & Use-Cases

The Desktop Visualizer is the core Python application running on a teacher's PC. Its primary intent is to provide an attractive, easy-to-understand graphical interface for young students to interact with real-time hardware sensor data (such as barometric altitude).

**Primary Use Cases:**

- **Geodetic Measurement (Hill Height):** Students can connect the sensor at the bottom of a hill, "tare" or zero the measurement, and then observe as the sensor is moved up the hill to see the relative height visually calculated and displayed in real-time.
- **Signal Processing Education:** Visually demonstrating the difference between raw, noisy hardware signals and clean, mathematically smoothed data.

### Architecture & Building Blocks

The application is strictly organized around a formal explicit **Pipeline Architecture** composed of flexible Python components. It replaces a generic "MVC" loop with three clean `typing.Protocol` interfaces managed by a central `PipelineOrchestrator`. This architecture ensures the consumer rendering endpoints cannot interfere with the USB hardware logic. The main building blocks include:

#### 1. Data Producers (The Readers)

As described in the Hardware Abstraction Layer, this layer implements the `DataProducer` protocol. It consists of the `MockSerialReader` or `SerialReader`. A Producer continuously reads USB (or file) streams, applies a precise millisecond timestamp, and safely pushes the raw `(timestamp_ms, raw_value)` tuple into a thread-safe Queue.
Producers feature integrated fault tolerance: they dynamically track expected data column lengths securely locking them on the first line received, safely log and discard malformed partial strings to prevent crashing, and have awareness of stream interruptions (pauses/resumes) seamlessly logging recovery notifications.

#### 2. Data Processors (The "Brain")

This component implements the `DataProcessor` protocol and acts as the math/logic layer between the raw hardware data and the User Interface. Multiple processors can be hooked together sequentially using the `ProcessorPipeline` object. Their roles include:

- **Data Smoothing (Noise Filtering):** Hardware sensors (like barometric altimeters) inherently produce fluctuating, noisy data. The processor implements a Moving Average (sliding window) to calculate a stable, smooth line, allowing students to clearly see trends without jitter.
- **Baseline / Tare Logic (Geodetic Measurement):** To measure the height of a hill, students need *relative* altitude, not absolute above-sea-level altitude. The processor accepts a "Tare" command to save the current smoothed average as a `baseline_altitude`. Subsequent readings dynamically calculate `relative_height = current_smoothed_altitude - baseline_altitude`.
- **Output Structure / Data Packaging:** The pipeline combines all calculated metrics into a single enriched packet (e.g., `(timestamp_ms, raw_value, smoothed_value, relative_height)`) and returns it to the orchestrator.

#### 3. Data Consumers (User Interface)

This component implements the `DataConsumer` protocol as the presentation endpoint. It listens for the enriched data packets from the `PipelineOrchestrator` via an `update()` method and draws/renders them.

The system utilizes threading to safely detach this layer from the hardware logic. The backend `PipelineOrchestrator` runs entirely in a daemon thread, allowing high-performance graphic libraries (such as Dear PyGui) to safely freeze and block the absolute "Main" thread without choking the hardware polling logic underneath.

Developers can physically swap out the visualization framework at launch time via the `-v <consumer_type>` command flag. Currently supported concepts include the default `console` layout (`ConsoleVisualizer`) for simple terminal data parsing, alongside graphical rendering frameworks built upon the `dearpygui` engine, such as the `GuiVisualizer` (rendered as `gui-text`), a custom hardware mock-up `SevenSegmentVisualizer` (rendered as `gui-7seg`), and a custom analog hardware mockup `GaugeVisualizer` (`gui-gauge`).

## Threading Architecture

To guarantee that a slow-rendering graphical dial (or a user dragging a window around the screen) never blocks or corrupts the incoming flow of hardware data, the application constantly utilizes **exactly three independent threads** simultaneously. The number of threads **does not change** based on whether you are using the `console` or `gui` visualizer.

Here is exactly who controls what, and how they interact:

### 1. The Hardware Thread (Thread 1 - Data Producer)

- **Controlled By**: The `SerialReader` (or `MockSerialReader`).
- **Started By**: The main file calling `producer.start()`.
- **Purpose**: This thread runs an infinite `while` loop that does absolutely nothing except listen to the USB port (or the text file). The microsecond a new line of data arrives, it tags it with a timestamp `(16000021, 25.1)` and pushes it into a thread-safe pipe (`queue.Queue()`). It then immediately goes back to listening.
- **Teardown**: Killed gracefully when the orchestrator calls `producer.stop()`.

### 2. The Math/Logic Thread (Thread 2 - Pipeline Orchestrator)

- **Controlled By**: The `PipelineOrchestrator` looping the `orchestrator.run()` method.
- **Started By**: The main file spinning up a Python `threading.Thread()`.
- **Data Protection/Starvation Prevention**: To prevent ultra-high-speed hardware streams from starving the OS CPU locks while the consumer UI builds itself, this thread *intentionally yields natively on boot* until the Consumer specifically flags itself dynamically as `_is_ready = True`. Only then does this thread call `producer.start()` to open physical port polling.
- **Purpose**: This thread strictly acts as the "Brain". It waits at the end of the `queue.Queue()`. Once a raw value drops out of the pipe from the Hardware Thread, it instantly pushes that value through all configured filters (Moving Average, Tare, Downsampling). Finally, it directly calls `consumer.update()` to hand the computed data to the UI.
- **Teardown**: Stops itself automatically if it hits a specified `--timeout-ms`, reaches `--sample-count`, or detects the Producer shutting down.

### 3. The Presentation Thread (Thread 3 - Main Execution / Consumer)

- **Controlled By**: The core operating system natively running the `main.py` entry point.
- **Purpose**: High-end OS graphics systems (Windows, macOS) aggressively require that graphical windows *must* monopolize the absolute primary "Main" execution thread.
  - **When using a Graphical Visualizer (`GuiVisualizer`, `SevenSegmentVisualizer`, or `GaugeVisualizer`)**: The main thread hits `consumer.start()`, spins up the Dear PyGui context, and continuously polls `dpg.render_dearpygui_frame()` in a blocking loop at native framerates lock-synced to the OS.
  - **Concurrency Decoupling (The "Why"):** Dear PyGui fundamentally restricts internal graph mutations so that **only one thread (the main thread) can create, modify, or delete UI objects**. If a background thread attempts to change a GUI element while the main thread is simultaneously drawing it, a severe C++ race condition occurs (often crashing with an `Alias already exists` exception or physical screen flickering). Because direct background updates are forbidden by DPG's architecture, a **polling** approach was chosen. When Thread 2 invokes `consumer.update()`, it *never* manipulates visual elements directly. Instead, it strictly overwrites an internal `self.current_value` state and pushes a boolean `needs_redraw = True` flag. The Main Thread (Thread 3) polls this flag safely between each of its frame renderings. When true, it safely modifies the GUI objects itself and clears the flag, ensuring thread-safe data visualization.
  - **When using `ConsoleVisualizer`**: The main thread does not need to render a GUI, so it simply hits an empty `consumer.start()` function and falls into a lightweight holding pattern (`while orchestrator_thread.is_alive(): wait(0.5)`). When Thread 2 triggers an `update()`, it utilizes Python's built-in thread safety to safely push text directly to the native `stdout` console screen.

## Testing Strategy

To ensure a robust, future-proof classroom experience, this architecture adheres to strict Test-Driven Development (TDD) principles dividing the logic from the hardware dependencies entirely. For explicit guides on running tests from the GUI, IDE, or terminal scripts, see the [testing_guide.md](testing_guide.md).

### 1. Isolated Unit Tests

Each `DataProcessor` logic block is mathematically tested inside `tests/unit/` using `pytest`. By injecting raw floats and executing assertions (e.g., `MovingAverageProcessor`), we guarantee math accuracy.

### 2. GUI Constraints & Virtual Rendering

TDD against high-performance graphical engines (like Dear PyGui) traditionally fails in automated CI/CD pipelines because those servers lack physical GPUs and monitors to render pixels onto.

- **The Solution:** Our architecture tests `GuiVisualizer` components using Python's `unittest.mock.patch` library. We inject fake data directly into our View components, completely suppressing the physical drawing calls (`dpg.set_value` or `dpg.start_dearpygui`), and mathematically assert that our internal structures format text dynamically without crashing.

### 3. Comprehensive End-to-End (E2E) Testing

The `test_app_e2e.py` file proves that the actual `PipelineOrchestrator` successfully maps the Producer to the Processor, right out to the actual graphical Consumer, dynamically utilizing the live `sample_input_data.txt` file.

- **Visualizer Flexibility:** The E2E tests are parameterized by default to explicitly test *every* visualizer (e.g., `-v console`, `-v gui-text`, `-v gui-7seg`, `-v gui-gauge`).
- **PyGui E2E Interception:** To test the GUI architecture end-to-end without users needing to manually modify source code or close windows physically, the E2E test internally patches exclusively the `dpg.start_dearpygui()` blocking loop. It allows the pipeline to physically spin up the UI in memory, stream data into its internal buffers automatically, and inherently shut down the Python process with a "Pass" without halting automated workflows.

## Logging Concept

To ensure the application remains stable and easy to troubleshoot when deployed in a classroom environment, it features an industry-standard Python logging architecture designed around flexibility and persistence.

### Architecture

The logging core operates simultaneously on two fronts across the application components (Core, Math Processors, UI):

- **Console Feed:** Real-time visibility into application behaviors directly on the terminal. Uses a compressed, column-aligned output structure: `[ThreadName] LEVEL: [Module] ACTION: Context`.
- **Persistent Files (`logs/visualizer.log`):** It runs a `RotatingFileHandler` writing logs under the hood. Even if the application crashes or the console is hidden (like in an `.exe` package), the logs are archived safely without swelling up the teacher's hard drive indefinitely. (The `logs/` directory contains `.gitignore` rules to keep the empty folder intact without polluting the repository with actual log output texts.)
  The file log uses a highly detailed `standard` format: `[ThreadName] YYYY-MM-DD HH:MM:SS,ms - LoggerName - LEVEL - Message`.

### Data Tracing & Lineage

To make debugging mathematics and data streams effortless, the `DEBUG` logs across the entire application utilize a strict **Data Lineage Format**.
Every component the data passes through logs what it receives and what it outputs, using the original immutable millisecond timestamp as a **Correlation ID**.
By grepping the `visualizer.log` for a specific timestamp, developers can instantly trace a single physical USB reading through every step of the processing pipeline:

```text
[MockReader  ] DEBUG  : [SerialReader] EMIT: id=1680000000000 | raw=233.79
[Orchestrator] DEBUG  : [PassThruProc] IN:   id=1680000000000 | val=233.79
[Orchestrator] DEBUG  : [PassThruProc] OUT:  id=1680000000000 | val=233.79
[Orchestrator] DEBUG  : [GuiVis]       RECV: id=1680000000000 | val=233.79
```

### Configuration Hierarchy

The logging rules obey the following priority hierarchy (highest to lowest):

1. **Command Line Override (`--debug`):** When launched, if the user or a batch script appends `--debug` to the execution command, the application forces extreme verbosity globallyâ€”instantly overwriting all other rules to hunt down a bug.
2. **External File (`config/logging.json`):** If no command-line flags exist, the application relies on an external configuration JSON file. This allows users to alter handlers, formatting rules, or set class-specific logging levels without touching the core Python codebase or recompiling the application.
3. **Hardcoded Fallbacks:** If the `.json` configuration file is missing, the application defaults natively back to basic logging at an `INFO` level.

### Deployment Targets

Based on these configurations:

- **VS Code:** The `.vscode/launch.json` commands inject `--debug` by default to empower developers.
  - **Standalone Executables:** Will default to the `config/logging.json` rules (`INFO` level), writing `visualizer.log` archives safely in the background. The PyInstaller build keeps the console terminal window visible by default unless the `--no-console` switch is provided during execution to hide it.

To ensure the `desktop_visualizer` runs seamlessly for end-users (teachers, students) without requiring them to install Python, manage dependencies, or interact with virtual environments, the project relies on **PyInstaller**.

### Architectural Decisions

1. **`--onefile` over `--onedir`:** To guarantee the absolute simplest deployment experience for teachers, the application is intentionally compiled directly into a singular, unified binary (`AeroPlan_Visualizer.exe`). This prevents visual clutter (hidden `_internal/` dependencies) and guarantees no extraction is required. PyInstaller automatically unpacks read-only assets seamlessly into a temporary `sys._MEIPASS` folder at launch, while our dual-pathing logic ensures mutables (like `logs/`) are safely redirected natively next to wherever the executable is physically run.
2. **`--console` over `--windowed`:** Because the application is a hybrid system offering dual CLI flags (like `-v console`) and graphical capabilities, the console sub-system is permanently retained. Banning `--windowed` ensures that `--help` arguments and print statements output successfully to standard terminals, while standard GUI execution works effortlessly in parallel.
3. **Environment Isolation:** The builders (`build_exe.bat` and `build_exe.sh`) are engineered to automatically sink their hooks into `.venv` before triggering PyInstaller. This ensures the static code analyzers bundle physical dependencies (like `pyserial` and `dearpygui`) appropriately across Windows, Mac, and Linux outputs.

For strict commands on how to run these builder scripts, consult the [build_guide.md](build_guide.md).
