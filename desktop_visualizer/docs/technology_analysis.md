# Plan: Arduino Serial Data Visualizer — Technology Analysis

## Status: Analysis phase (step 1 of N)

## Project Context
- Educational app for teachers, used with 10-12 year old pupils
- Reads decimal numbers from USB/serial (Arduino)
- Multiple visualization types: dials, oscilloscope, graphs, geometry, digital/analog meters
- Custom backgrounds/images, preprocessing (avg, log scale, multiply by constant)
- Single-command start, no technical user background
- Target: Windows primary, Linux/Mac secondary
- Preferred: Python or similar (no compile step)
- Optional: compile to EXE (PyInstaller)
- Development: stepwise with Copilot

## Technology Options Evaluated

### Option A: Python + Dash (Plotly)
- Web-based, opens in browser automatically
- Plotly charts are polished and attractive
- Background images on plots natively supported
- Callbacks handle real-time serial data
- pyserial + threading for serial integration
- PyInstaller packaging feasible
- Good cross-platform support

### Option B: Python + Dear PyGui
- Desktop app, GPU-accelerated via OpenGL
- Very modern look, smooth real-time rendering
- Custom textures/images as widget backgrounds
- Excellent for real-time continuous data
- PyInstaller easy
- Smaller ecosystem than Dash

### Option C: Python + PyQt6/PySide6 + Pyqtgraph
- Mature desktop GUI framework
- Pyqtgraph excellent for real-time charts
- QWebEngineView can embed full web visualizations
- Most powerful but most complex to develop
- Good PyInstaller support

### Option D: Python + Streamlit
- Fastest prototyping, minimal code
- Real-time serial data is architecturally awkward (stateless model)
- Less suited for custom graphics (dials, backgrounds)
- Not ideal for this use case

### Option E: Python + Flask/FastAPI + HTML/JS (Plotly.js / D3.js)
- Maximum visual flexibility
- Two-component architecture (server + browser)
- Serial via WebSockets
- HTML/JS for frontend = most custom graphics possible
- More complex to develop and maintain

### Option F: Python + Tkinter / CustomTkinter + Matplotlib
- Built-in, zero dependencies
- Too dated-looking for kids
- Not recommended

## Recommendation
**Primary: Option A (Python + Dash)**
**Runner-up: Option B (Dear PyGui)** for if a pure desktop app is preferred

## Next Steps
- User reviews analysis
- User picks technology stack
- Begin stepwise implementation


## Refinement: Option A vs E for Geodetic Visualization
- Use case: incoming angle in degrees, known distance; compute hill height and render triangle/scene
- Result: Option A (Dash + Plotly) is sufficient for this use case without writing raw HTML from scratch
- Option E is only necessary when highly custom canvas/SVG interactions or game-like visuals exceed Plotly/Dash component limits
- Key formula to illustrate in UI: height = distance * tan(angle) (+ instrument offset if needed)
- Recommendation remains: start with A, escalate to E only for specialized custom visuals


## Refinement: Dash vs Dear PyGui vs Flask+JS
- Scope narrowed to three candidates for deeper comparison
- Updated 2026-04-25


## Refinement: Choosing Dear PyGui With Future Framework Switch
- Yes, switching the whole framework later is possible if architecture is layered from day one
- Critical rule: keep domain logic independent of UI framework
- Split into modules: serial adapters, preprocessing pipeline, state model, visualization spec, UI renderer
- Lock behavior with regression tests before migration: parser tests, transformation tests, golden-data snapshot tests, and E2E smoke tests
- Migration should be incremental, not big-bang rewrite
- Run old and new UIs in parallel over identical recorded input streams and compare outputs/derived values
- Copilot can generate most migration scaffolding and tests, but human review is required for behavior parity and UX details
- Lowest-risk target switch path from Dear PyGui: Flask+JS for richer custom interactions or Dash for faster chart-centric UI
