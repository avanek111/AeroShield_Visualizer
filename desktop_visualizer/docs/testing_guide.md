# Testing Guide

## Philosophy & Strategy

This application is built using Test-Driven Development (TDD). TDD ensures that logic is structurally sound before any user interface or hardware is connected. Because graphical user interfaces (GUIs) are notoriously difficult to test, we mandate a strict separation of concerns via the `DataConsumer` protocol.

The testing strategy is divided into two main layers:

### 1. Unit Tests

Located in `desktop_visualizer/tests/unit/`, these tests check the logic of isolated components in milliseconds.

* **Processors:** We feed mathematical tuples into components like `MovingAverageProcessor` and assert the output tuple matches handwritten calculations.
* **Visualizers (PyGui Constraints):** You cannot traditionally unit-test a GUI without crashing automated CI/CD servers because they lack a physical screen/GPU. To solve this, our tests utilize Python's `unittest.mock.patch` to entirely fake the `dearpygui` engine. We push data into our `GuiVisualizer`, skip the screen rendering, and mathematically assert that our text lists and internal arrays properly format the text without overflowing.

### 2. End-to-End (E2E) Tests

Located in `desktop_visualizer/tests/e2e/`, these tests prove that the entire system strings together cleanly without hard-crashing. E2E tests actually spin up the threaded `PipelineOrchestrator`, pump data out of `sample_input_data.txt`, process it, and deliver it to the endpoints.

**How E2E handles multiple Visualizers (`-v console` vs Graphical `-v gui-text` / `gui-7seg`):**
To ensure both our endpoints work, `test_app_e2e.py` uses `@pytest.mark.parametrize` to loop over the visualizers.
When the test hits the `-v gui-text` or `gui-7seg` layout, it uses a deep `@patch` override exclusively to intercept `dpg.start_dearpygui()`. This permits the entire GUI architecture to physically spin up in memory and process data streams perfectly, *except* it skips the specific line of code that freezes the OS frame buffers. This allows the E2E test to natively exit and pass smoothly.

---

## How to Execute the Tests

You do not need to modify any source code to run the test suite. All mocks and hooks to suppress infinite loops are already built specifically into the test files.

### Option 1: Visual Studio Code (Recommended)

VS Code has a native "Testing" panel (the laboratory beaker icon on the left toolbar).
If you click **"Run Tests"** inside the IDE, it will automatically discover all 50+ rules and execute them cleanly, placing green checkmarks next to your codebase.

### Option 2: The Command Line (Pytest)

If you are inside a terminal prompt with the virtual environment activated, you can execute the entire test suite directly natively:

```bash
# Run all tests (Unit + E2E)
pytest desktop_visualizer/tests/

# Run tests with verbose output to see exactly which visualizer parameter is scaling
pytest -v desktop_visualizer/tests/
```

### Option 3: Standard Launcher Scripts

If you are setting this up in a classroom without IDE extensions and want to quickly verify the installation:

* On **Windows**: Double-click `run_tests.bat`.
* On **Mac/Linux**: Execute `./run_tests.sh` in the terminal.
