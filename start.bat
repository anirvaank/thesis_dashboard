@echo off
echo === Spike Move Viewer ===
echo.
echo Make sure you have:
echo   1. Installed dependencies:  pip install -r requirements.txt
echo   2. Placed data in data/ folder (see data/README.md)
echo   3. Run the export script:   python export_spike_data.py
echo.
echo Starting on http://localhost:8765/spike_viewer.html
echo Press Ctrl+C to stop.
start http://localhost:8765/spike_viewer.html
python -m http.server 8765
