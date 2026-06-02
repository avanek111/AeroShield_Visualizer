## Plan: Decoupled Arduino Visualizer (Monorepo)

A single-repository project containing a modular Python desktop application (MVC architecture via Dear PyGui), the Arduino firmware, and upload utilities. This ensures versions of the hardware protocol and Python parser always stay in sync.

**Development Environment: VS Code + Arduino IDE Coexistence**
The Arduino firmware is structured to natively support the standard Arduino IDE while allowing advanced development in VS Code. This is achieved by adhering to the strict Arduino IDE folder rule (the `.ino` file must exactly match the parent folder name) and utilizing the Microsoft Arduino extension in VS Code to provide IntelliSense without breaking the standard sketch format.

**Monorepo Folder & File Structure Plan**
```text
/ (Root)
├── .gitignore                 # Excludes plan_*, __pycache__/, venv/, dist/, build/ (both Python & Arduino)
├── README.md                  # Quick start guide pointing to sub-components
│
├── arduino_firmware/          # 1. THE ARDUINO PROJECT
│   ├── .vscode/               # VS Code specific settings (arduino.json, c_cpp_properties.json)
│   ├── arduino_firmware.ino   # Main sketch (MUST match folder name for Arduino IDE)
│   └── sensor_reader.h        # Additional C++ headers/source files
│
├── desktop_visualizer/        # 2. THE PYTHON DESKTOP APP
│   ├── requirements.txt       # Python dependencies (dearpygui, pyserial, pytest)
│   ├── main.py                # Main entry point to launch the application
│   ├── assets/
│   │   └── data/
│   │       └── sample_input_data.txt  # Used for mock reader
│   ├── docs/
│   │   ├── system_description.md
│   │   ├── build_guide.md
│   │   ├── installation_guide.md
│   │   ├── user_guide.md
│   │   └── reference_guide.md
│   ├── src/
│   │   ├── core/              # MVC Model: Hardware logic, timestamping, processor
│   │   └── ui/                # MVC View: Dear PyGui implementation
│   └── tests/                 # Unit tests
│
└── upload_tools/              # 3. UPLOAD UTILITIES
    ├── flash_firmware.bat     # Windows batch script for 1-click upload (avrdude/arduino-cli)
    └── flash_firmware.sh      # Mac/Linux bash script
```

**Implementation Steps**
1. **Repository Setup**: Create the monorepo directory structure above.
2. **Core: Mock Interface** — Implement Python `mock_reader.py` using `sample_input_data.txt` with timestamps. *Sync docs.*
3. **Core: Hardware Layer** — Implement Python `serial_reader.py` alongside `test_serial.py` to ensure robust stream parsing.
4. **Core: Processor Logic** — Implement Python mathematical transformations and `test_processor.py` to verify time-based math (TDD approach).
5. **UI: Dear PyGui View** — Build specific views (Text-logger, Oscilloscope, Dials).
6. **UI: Config Controls** — Add GUI to switch USB/Mock and sample rates.
7. **Arduino Firmware** — Implement the `.ino` firmware that mirrors the mock data structure output.
8. **Upload Tooling** — Create the 1-click batch scripts utilizing `arduino-cli` or `avrdude` for teachers to easily flash boards.
9. **Packaging** — Build the standalone Python `.exe`. *Sync docs.*