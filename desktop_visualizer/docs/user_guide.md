# User Guide

## Running the Application

The project comes with convenient launcher scripts depending on your operating system. These scripts automatically handle setting up the virtual environment so you don't have to fiddle with Python directly.

### On Windows

To run the visualizer normally, simply double-click the following file, or run it from the Command Prompt:
`desktop_visualizer\run_app.bat`

If you need to run automated tests to check the math engine:
`desktop_visualizer\run_tests.bat`

### On Mac / Linux

Before the very first run, you may need to grant execution permissions to the scripts if you cloned them without Git's native tags:
`chmod +x desktop_visualizer/run_app.sh desktop_visualizer/run_tests.sh`

Then you can execute them:
`./desktop_visualizer/run_app.sh`
`./desktop_visualizer/run_tests.sh`

## Using VS Code (Recommended for Developers)

If you are developing this tool inside Visual Studio Code, you can dramatically speed up your workflow using the built-in "Run and Debug" panel (the Play icon on the left sidebar).

At the top of the Run panel, you will see a dropdown menu with pre-configured development profiles:

1. **1. Run Visualizer (Mock Data)** - Runs the app using the testing file.
2. **2. Run Visualizer (Prompt for Port)** - Prompts you to type the specific `COM` port (e.g. `COM9`) before launching.
3. **3. Run Visualizer (Mock with Options)** - Prompts you to type a custom simulation playback speed (in milliseconds) and an inactivity timeout before launching.
4. **4. Run Visualizer (Custom Dynamic Pipeline)** - Prompts you to type a custom processor sequence (like `avg:1500,tare,ds:500`) to test the processing logic on dummy data before the full hardware is available.

## Advanced Command Line (The Processor Pipeline)

If you are running the `main.py` directly from a terminal or modifying the `.bat`/`.sh` scripts for a classroom environment, you can dynamically control the mathematical "Brain" of the application using the `--processors` (or `-p`) flag.

This flag accepts a comma-separated list of processors. The order you type them is the exact order the data flows through them. You can pass parameters to a processor by adding colons `:`.

**Example:**

```bash
python main.py --mock 1col -c1 --processors avg:1500,tare,ds:500
```

This tells the visualizer to:

- `--mock 1col` -> Read testing data rather than waiting for physical hardware.
- `-c1` -> Pick the first column of numbers from the data file.

1. `avg:1500` -> Take the jittery hardware data and calculate a moving average over 1.5 seconds.
2. `tare` -> Allow the user to "zero" the altitude relative to the student's current height.
3. `ds:500` -> Downsample (rate-limit) the output to update the screen exactly 2 times per second (500ms) so text doesn't flicker too fast.

**Graphical vs Console Execution (-v):**
By default, directly launching `main.py` routes the payload purely to your console standard output (for raw data analysis). To launch a graphical user interface, you must include the `-v` argument. The available visualizers are `console` (default), `gui-text` (simple text-based GUI), `gui-7seg` (realistic 7-segment display), and `gui-gauge` (analog dial with a dynamic needle).

```bash
python main.py --mock -v gui-7seg
```

**Using Multi-Column Mock Files:**
You can explicitly request multi-column data testing from the embedded mock datasets by providing a switch to `--mock` and specifying your targeted `-c` (column):

```bash
python main.py --mock 3col -c3 -v gui-7seg
```

**Testing Interrupted Data Streams:**
You can load a specific testing dataset explicitly engineered to test the program's crash-resistance against paused streams and corrupted lines by using the `interrupted` mock flag. The stream will automatically heal itself in real time:

```bash
python main.py --mock interrupted -c3 -v gui-gauge
```

**Customizing the 7-Segment Display:**
When using the `gui-7seg` visualizer, you can customize the appearance by appending colon-separated arguments specifying the color and display style.

- **Colors**: `red`, `green`, `amber`, `white`, `blue`, or `black`.
- **Styles**: `led` (default self-illuminated display) or `lcd` (liquid crystal display, pale background with dark characters).

**Using the Analog Gauge:**
The `gui-gauge` visualizer uses a custom background image (`harley_gauge.png`) and dynamically draws a sweeping needle based on the telemetry data.

**Command-Line Examples:**

```bash
# Analog Gauge
python main.py --mock -v gui-gauge

# Default red LED digits on black background
python main.py --mock -v gui-7seg

# Amber LED digits
python main.py --mock -v gui-7seg:amber

# Blue LED digits
python main.py --mock -v gui-7seg:blue:led

# Classic 90s LCD style (black/dark digits on a pale green/grey backlight)
python main.py --mock -v gui-7seg:black:lcd
```

**Running the Standalone Executable (Visible Console):**
When running the compiled `AeroPlan_Visualizer.exe` bundled for teachers, the application will display the console and the GUI by default. All background operational outputs (errors, warnings, diagnostics) are tracked inside a `logs/visualizer.log` file generated directly next to the executable.

If you *need* to hide the live console window alongside the graphical interface (e.g., to prevent screen clutter), you can run the executable from the command line using the `--no-console` switch:

```powershell
.\AeroPlan_Visualizer.exe --no-console
```

For a full list of all available processors and their aliases, see the `reference_guide.md`.

## Application Interface Concept

A robust PyGui implementation safely separating thread flows handles the window rendering. Currently available are rich implementations for a 7-segment digital layout and an analog hardware dial. Oscilloscope graphic components are planned for upcoming updates.
