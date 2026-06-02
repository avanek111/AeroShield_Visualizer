# AeroShield Visualizer

![Python](https://img.shields.io/badge/Python-3.x-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

A desktop application for **real-time visualization of data from the AeroShield educational device**.

The application reads live data from the device via USB and displays it using multiple visualization modes 
designed for teaching control and measurement engineering concepts in technical high schools.

---

## 📚 About

[AeroShield](https://github.com/gergelytakacs/AutomationShield/wiki/AeroShield) is a control engineering educational device.

This project extends its usage in **high school education**, focusing on:

- measurement interpretation
- signal behavior
- interdisciplinary thinking

The application reads real-time data from the device via USB and 
displays it using multiple visualization modes.

---

## 🎓 Educational Use

This tool is designed for classroom environments.

### Key learning topics

- Measurement noise and instability  
- Real-time signal interpretation (rapidly changing values) 
- Data preprocessing (sampling, averaging)  
- Calibrate a gauge display  
- Sensor vs actuator behavior (reference, measured, and actuator signals) 

### Interdisciplinary topics

Examples:

- Estimating the height of a hill using distance and angle
- Determining geographical latitude based on the angle of the North Star
- Using the device as a simple stereoscopic distance meter 

---

## ⚡ Quick Start

### 1. Connect device

Connect the AeroShield device via USB.

### 2. Identify COM port (Windows)

- Press `Win + I`
- Go to **Bluetooth & devices → Devices**
- Locate device (e.g., `USB Serial Device (COM4)`)

### 3. Run application

```shell
python main.py -v gui-7seg -c 2
```

### 4. Select port

Enter the detected COM port (e.g., COM4) when prompted.

> 💡 On Linux/macOS, the device appears as `/dev/ttyUSB*` or `/dev/ttyACM*`

---

## 📊 Data Flow Diagram

```
+------------------+
| AeroShield HW    |
| (Sensor + Motor) |
+--------+---------+
         |
         | USB (Serial data)
         v
+-----------------------+
| Python Application    |
| (Data Receiver)       |
+-----------------------+
         |
         | Raw data stream
         v
+-----------------------+
| Preprocessing Layer   |
| - Sampling            |
| - Moving average      |
+-----------------------+
         |
         v
+-----------------------+
| Visualization Layer   |
| - 7-segment display   |
| - Gauge               |
| - Console             |
+-----------------------+
         |
         v
+-----------------------+
| User / Student        |
| Interpretation        |
+-----------------------+
```

---

## 🖥️ Visualization Modes

### 7-segment display

```shell
-v gui-7seg
```

Variants:

```shell
-v gui-7seg:black:lcd
-v gui-7seg:amber
-v gui-7seg:green
-v gui-7seg:blue
-v gui-7seg:white
```

Designed to mimic real devices (thermometers, meters, appliances).

### Console output

```bash
-v console
```

### Gauge view

```shell
-v gui-gauge
```

Simulates a physical gauge (RPM-style display).

---

## 📡 Incoming Data Behavior

* Data is generated every **5 ms**
* USB transmission batches multiple lines together
* behavior visible in Arduino Serial Monitor

👉 Teaching opportunity:

* explain buffering
* show real vs perceived sampling rate

---

## 🧠 Data Processing

The application supports preprocessing:

* `ds:<ms>`  down-sampling
* `avg:<ms>` moving (rolling) average

These processors can be chained when multiple `-p` options specified.

Enable with multiple options (example):

```shell
-p avg:100,ds:500
```

👉 Teaching opportunity:

* measured data interpretation
* make displayed data useful (e.g. able to read rapidly changing digits)
* add calculation according to application

## ⚙️ Command-Line Options

| Option | Description                                            |
| ------ | ------------------------------------------------------ |
| `-v`   | Viewer type (e.g., `gui-7seg`, `console`, `gui-gauge`) |
| `-c`   | Select data column (1–3)                               |
| `-p`   | Enable preprocessing (e.g., moving average: `avg:100`) |

---

## 🔧 AeroShield Firmware Notes

The original AeroShield firmware:

* implements a PID controller
* outputs 3 values per line:
  * reference value
  * measured value
  * actuator value

Example:

```bash
-c 2
```

→ displays measured angle

---

### Modify behavior

Unplug the 12V power adapter from Arduino board: keep only USB cable connection.

Effect:

* disables motor control
* converts device into **angle measurement tool**

---

## 📁 Project Structure

```
desktop_visualizer/   # Main Python application (Dear PyGui)
gemini_memory/        # AI prompt/history storage
arduino_firmware/     # Arduino firmware (planned)
upload_tools/         # Flashing tools (planned)
```

---

## 🛠️ Development

Tools used:

* Visual Studio Code
* Copilot / Gemini
* Python

Documentation:

```
desktop_visualizer/docs/
```

---

## 🚧 Future Improvements

* Additional visualization types (graphs, overlays)
* Expanded preprocessing options
* Integrated classroom scenarios
* Full teacher methodology guide

---

## 🤝 Contributing

Feel free to:

* extend visualization modules
* improve preprocessing
* add educational scenarios

---

## 📜 License

This project is licensed under the MIT License.

```
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software... (standard MIT text)
```

---

## 🙋 Teacher's Guide (planned)

This section will include:

* teaching scenarios
* lesson structures
* expected student outcomes
* troubleshooting tips

---

## ⭐ Related Project

* <https://github.com/gergelytakacs/AutomationShield/wiki/AeroShield>

```



================


## Teacher's guide

This section provides practical guidance for teachers using the AeroShield educational device in classroom environments.

---

## Quick Start
1. Connect the AeroShield device via USB

- Open Windows Settings (WIN + I shortcut)
- Navigate to **Bluetooth & devices → Devices**
- Connect AeroShield via USB
- Locate the device (e.g., "USB Serial Device (COM4)")

2. Run:

```shell
python main.py -v gui-7seg -c 2
```

3. Enter the detected COM port when prompted

Note: On Linux or macOS, the device will appear as /dev/ttyUSB* or /dev/ttyACM*.

---

## AeroShield sketch adaptations

Incoming data depends on the AeroShield firmware.

The original AeroShield implements a PID regulator with predefined angles,
delivering three columns of data per line over the USB port:

- reference value  
- measured value  
- actuator value 

AeroShield Visualizer shows only one selected column (e.g., `-c 2` displays the second column – the angle).

If the line `AeroShield.actuatorWrite` is commented out in the `AeroShield_PID.ino` sketch, 
the device changes into a pendulum angle measuring tool (without motor control).

---

### Incoming data

The AeroShield device generates one line of data every 5 milliseconds.  
However, data does not arrive over USB at the same pace – multiple lines are often grouped together.

This behavior can also be observed in the Arduino IDE Serial Monitor, which timestamps incoming data.


The data generation rate can be modified in the AeroShield sketch.  
Encourage students to experiment and discover the effects.

---

### Display

The data can be displayed on a simulated LED display (`-v gui-7seg`).  
You can also modify its appearance (e.g., `-v gui-7seg:black:lcd` or `-v gui-7seg:amber`).

The goal is to mimic real displays found in everyday devices such as thermometers, blood pressure monitors, or washing machines.

When data is updated every 5 milliseconds, students can observe the difficulty of reading rapidly changing values.  
This creates an opportunity to explain interpretation of fast-changing measurements.

It is also useful to introduce data preprocessing concepts such as:
- sampling  
- moving (rolling) average  

Use the `-p` flag to enable preprocessing.

All incoming data can also be displayed in the command line (`-v console`).

Another visualization option is a gauge (`-v gui-gauge`): the application displays an RPM meter
(e.g., from a Harley-Davidson instrument).  
Although it shows the measured angle, the scale differs from the actual values.

Suggested student exercises:
- Display actuator data as RPM (`-c 3`)
- Then switch to angle data (`-c 2`)
- Calibrate the scale to match real angle values  

---

### Future: interdisciplinary areas (for pupils aged 11-12)


Possible activities include:
- Estimating the height of a hill using distance and angle  
- Determining geographical latitude based on the angle of the North Star  
- Using the device as a simple stereoscopic distance meter  

---

## Use


The application reads real-time data from the AeroShield device and visualizes it using multiple display modes.

The application can be compiled into a standalone executable, so Python does not need to be installed on the target computer.

See the desktop_visualizer/docs/ for detailed setup and usage instructions.  

Feel free to:
- use the project
- extend visualization components (e.g., time graphs, educational overlays)
- extend data preprocessing methods  

---

# Programmer: Project Structure

- **desktop_visualizer/** - The Python desktop application using Dear PyGui (main project)
- **gemini_memory/** - AI memory and prompts history.
- **arduino_firmware/** - Arduino firmware for AeroShield applications (C/C++; compatible with Arduino IDE and VS Code; planned for future use)
- **upload_tools/** - Utilities for one-click flashing to the Arduino board (planned)

Development tools used:
- Visual Studio Code  
- Copilot / Gemini  
- Python  

See the desktop_visualizer/docs/ for detailed setup, execution, and system description.

