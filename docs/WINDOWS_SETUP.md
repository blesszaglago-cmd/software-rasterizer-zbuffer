# Run the project on your group's Windows laptop

## Prepare before the presentation

1. Download the repository ZIP from GitHub and extract it completely. Running scripts inside the compressed ZIP will fail to find their files.
2. Install Python 3.10 or newer if needed. The Python launcher (`py`) or the Python executable (`python`) must be available from Command Prompt.
3. Double-click `run_demo.bat`. First setup downloads NumPy and Pillow and runs the tests. This can take a few minutes depending on the connection.
4. Check that the browser shows the teapot, then try all three shading methods, the depth view, and the checkerboard correction toggle.
5. Open `outputs/turntable.gif` and the comparison PNGs directly from the project folder as well.

Keep the extracted folder together when moving it. The relative paths locate the model, interface, and outputs. Create the virtual environment on each laptop; a virtual environment copied from another computer is not portable.

## Manual setup in VS Code

Open the extracted project folder, then open **Terminal > New Terminal**. In PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe main.py
```

These commands call the environment's interpreter directly. They do not require PowerShell activation scripts or changes to the execution policy.

If your computer has `python` instead of `py`, use `python -m venv .venv` for the first command.

## PyCharm

Open the project folder in PyCharm. Choose the existing interpreter `.venv\Scripts\python.exe`, or create a new virtual environment in the project folder and install `requirements.txt`. Run `main.py` with the project folder as the working directory. The browser interface and rendering code are the same whichever editor you use.

## Presentation day

1. Open `run_demo.bat`.
2. Use the browser at `http://127.0.0.1:8000` and keep the terminal open.
3. Demonstrate one control at a time. Wait for rendering to finish before changing another control.
4. Use **Depth buffer** to show visibility and **Perspective checkerboard** to show the interpolation difference.
5. Use the saved outputs when you need a fixed comparison or the complete rotation.
6. Press Ctrl+C in the terminal when finished.

The demo runs on that laptop. A public repository makes the files downloadable; it does not execute the renderer on GitHub. Internet is unnecessary after installing the packages and downloading the full project.

## Fix common setup problems

| Problem | Action |
|---|---|
| `py` or `python` is not recognised | Install Python, enable its launcher or PATH option, then reopen the terminal. |
| A double-clicked setup window closes | Run `.\run_demo.bat` from the VS Code terminal to keep errors visible. |
| `No module named numpy` or `PIL` | Run `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. Run the project with that interpreter. |
| The browser did not open automatically | Enter `http://127.0.0.1:8000` in the browser while the terminal is running. |
| Port 8000 is in use | Run `.\.venv\Scripts\python.exe main.py serve --port 8001`, then use `http://127.0.0.1:8001`. |
| Downloaded ZIP has been renamed with spaces | Extract it normally. The launch scripts quote the project path. |
| A model appears empty with culling enabled | The OBJ may have inward face winding. Turn culling off to inspect it; correct the winding in the source model. |
| A custom OBJ reports invalid indices | Export a valid OBJ with triangles or convex faces. Re-export or triangulate concave geometry. |
| Rotation is slower on another laptop | Rendering speed depends on the CPU and mesh. Use the NumPy backend and the included saved GIF for constant playback. |
| Saved comparison images are missing | Run `.\.venv\Scripts\python.exe main.py demos`. |

Run a benchmark on the presenting computer:

```powershell
.\.venv\Scripts\python.exe main.py benchmark --repeats 3
```

Read `outputs/benchmark.md` for that machine's measured results.
