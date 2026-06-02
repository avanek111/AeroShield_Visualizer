# Build Guide

## Concept

The Python `desktop_visualizer` project must be packaged into a standalone application to allow end-users (like teachers) to run the software without needing to install Python, configure virtual environments, or manage dependencies.

We utilize **PyInstaller** to freeze the Python application alongside all necessary dependencies, images, and config layouts into a single, easy-to-distribute executable file.

## Architecture Choice (`--onefile`)

The builds intentionally utilize `--onefile` mode to distribute a single standalone executable (`.exe` or binary).
This was specifically chosen so that:

1. Zero extraction or installation is required; end-users merely copy and double-click the file.
2. Visual clutter is eliminated (no runtime libraries or raw `.dll` files surrounding the executable).
3. The application cleanly parses read-only assets in a temporary memory folder during execution, while directing mutable outputs like log files natively to the directory where the executable resides.

## How to Build

We have provided 1-click batch scripts spanning Windows, macOS, and Linux that handle dependency verification, cleanup, and compilation automatically.

### Windows

1. Open a terminal to the `desktop_visualizer` folder.
2. Ensure you have activated your Python environment if you use one (e.g. `.venv\Scripts\activate`).
3. Run the batch script:

   ```cmd
   build_exe.bat
   ```

### macOS / Linux

1. Open a terminal to the `desktop_visualizer` folder.
2. Execute the bash script:

   ```bash
   chmod +x build_exe.sh
   ./build_exe.sh
   ```

## Output & Distribution

Once the build successfully completes, a single `AeroPlan_Visualizer.exe` (or Linux/Mac equivalent binary) will be exported natively into the `dist/` directory.

- Deploy the `AeroPlan_Visualizer.exe` directly to the end user.
- The end-user will simply copy the file to their Desktop, a USB drive, or any folder, and double-click `AeroPlan_Visualizer.exe` to launch the dashboard.
