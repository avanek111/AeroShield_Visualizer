# Installation & Setup Guide

This guide covers all deployment scenarios for the AeroPlan Desktop Visualizer, ranging from end-users who simply want to run the application, to developers setting up a full VS Code environment with AI assistants.

---

## 1. End-User Installation (No Python Required)

*Target: Teachers and students who want to run the pre-built visualizer out of the box.*

When the application is built using PyInstaller (via the `build_exe` scripts), it packages a standalone executable containing its own Python interpreter and all dependencies.

**Steps:**

1. Obtain the `AeroPlan_Visualizer.exe` release file (or the `AeroPlan_Visualizer` binary on Mac/Linux). *(If you are a developer tasked with creating this file, see the [Build Guide](build_guide.md) which automatically generates it via the provided build scripts).*
2. Copy the file to your preferred location (e.g., Desktop or Documents).
3. **On Windows:** Double-click `AeroPlan_Visualizer.exe` (or run it via Command Prompt to pass specific arguments).
4. **On macOS / Linux:** Open a terminal, navigate to the folder where the file is stored, and execute `./AeroPlan_Visualizer`.

*Note: For detailed instructions on how to use the dashboard and what arguments are available, please refer to the [User Guide](user_guide.md) and [Reference Guide](reference_guide.md).*

---

## 2. Source Installation (Python Required)

*Target: Users who want to run the raw Python source code natively via scripts.*

If you prefer not to use the packaged executable, you can run the raw Python code directly.

**Prerequisites:**

- Python 3.10 or newer installed and added to your system `PATH`.

**Steps:**

1. Download or clone this project repository to your computer.
2. Open a terminal and navigate to the `desktop_visualizer` directory.
3. Create a clean Python Virtual Environment:
   - **Windows:** `python -m venv .venv`
   - **macOS/Linux:** `python3 -m venv .venv`
4. Activate the virtual environment:
   - **Windows:** `.\.venv\Scripts\activate`
   - **macOS/Linux:** `source .venv/bin/activate`
5. Install the required external modules (`dearpygui`, `pyserial`, etc.):

   ```bash
   pip install -r requirements.txt
   ```

6. Run the application using the provided launch scripts, which automatically detect and use your `.venv`:
   - **Windows:** `.\run_app.bat`
   - **macOS/Linux:** `./run_app.sh`

*Note: For instructions on building your own standalone EXE from this source, refer to the [Build Guide](build_guide.md).*

---

## 3. Development Environment Setup

*Target: Software developers looking to modify the codebase, run unit tests, and contribute via GitHub.*

### Step 3.1: Cloning & Core Setup

1. Clone the repository from GitHub:

   ```bash
   git clone <your-github-repo-url>
   cd pomocka_aero_plan_gemini/desktop_visualizer
   ```

2. Follow the steps in **Section 2** above to create your `.venv` and install `requirements.txt`.
3. *(Optional)* Install testing frameworks (if not already handled):

   ```bash
   pip install pytest pytest-mock
   ```

### Step 3.2: VS Code Configuration

The primary IDE for this project is **Visual Studio Code**.

**Required VS Code Extensions:**
To ensure syntax highlighting, debugging, and AI-assisted workflows function correctly, install the following extensions from the VS Code Marketplace:

- **Python** (by Microsoft)
- **GitHub Copilot** (by GitHub)
- **GitHub Copilot Chat** (by GitHub)
- **Markdown All in One** (recommended, for documentation rendering)

### Step 3.3: Configuring GitHub Copilot & Gemini

This project relies heavily on rigorous AI automation memory rules (especially Copilot/Gemini). To ensure the AI assistant respects the project's strict guidelines (e.g., banning raw terminal file creation in favor of VS Code agent tools), you must hook up the context:

1. Ensure the `gemini_memory/` directory exists at the root of the cloned workspace. This directory contains history (`plan.md`) and strict operational rules (`preferences.md`).
2. When starting a fresh VS Code installation and initiating a new Chat session or opening the Copilot Agent, always **attach the `gemini_memory/preferences.md` file to the context**.
3. **Why this matters:** The files in `gemini_memory/` instruct the AI on the exact architectural boundaries, testing strategies, and VS Code native tools required to maintain this project safely avoiding regressions. Without this context, a fresh Copilot installation may blindly execute destructive GUI manipulation patterns or use banned raw terminal commands.

*Note: For details on how the system architecture actually works under the hood (e.g., thread decoupling), read the [System Description](system_description.md).*
