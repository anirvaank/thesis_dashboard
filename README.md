# 🔍 Spike Move Viewer

An interactive HTML tool for exploring how Sudoku players' move timing, strategies, and mistakes vary by performance quartile. Designed to be portable — copy this folder to any machine and run.

---

## Requirements

### Python (for data export)

| Requirement | Version | Purpose |
|-------------|---------|---------|
| Python      | 3.8+    | Runs the export script |
| pandas      | any     | CSV processing and data aggregation |
| numpy       | any     | Statistical computations (median, mean) |

Install dependencies:
```bash
pip install -r requirements.txt
```

### Browser (for the viewer)

- Any modern browser (Chrome, Firefox, Edge, Safari)
- A local HTTP server — the included `start.bat` uses Python's built-in `http.server`

> **Note:** The viewer must be served via HTTP (not opened as a local file) because it fetches JSON data via `fetch()`.

---

## How to Run

### 1. Prepare your data

Place your input files in the `data/` folder:

```
data/
├── solves/       ← Playlog JSON files (one .json per session)
├── puzzle/       ← Your puzzle's .xword.json definition file
└── annotated/    ← (Optional) Annotated CSVs with tier/strategy info
```

See [`data/README.md`](data/README.md) for detailed format documentation.

### 2. Generate viewer data

```bash
pip install -r requirements.txt
python export_spike_data.py
```

This reads from `data/` and writes formatted JSON into `formatted_data/`:
- `puzzle.json` — puzzle grid and solution
- `q1_data.json` through `q4_data.json` — per-quartile session and move data

### 3. Launch the viewer

**Windows:** Double-click `start.bat`

**Any OS:**
```bash
python -m http.server 8765
```
Then open [http://localhost:8765/spike_viewer.html](http://localhost:8765/spike_viewer.html)

---

## What the Viewer Shows

### Quartile Tabs (Q1–Q4)
Sessions are sorted by total solve time and split into four quartiles. Q1 = fastest solvers, Q4 = slowest.

### Bar Chart
Each bar represents one **move number** (the Nth correct cell fill across sessions). Bar height = average time for that move.

- **Color** reflects the modal strategy (By Strategy mode) or tier (By Tier mode)
- **Mistake badges** show `👤N ✗M` — N players who erred, M total errors
- **Spike markers** highlight moves exceeding the threshold (adjustable via slider)
- **Graph Data dropdown** lets you switch between the quartile average and any individual session's graph

### Move Location Map
A 9×9 Sudoku grid heatmap showing *where* different players placed their Nth move:
- **Fills mode** — Color = average time, number = how many sessions filled that cell
- **Mistakes mode** — Shows mistake locations and wrong values attempted
- **Click any cell** to filter sessions to only those who filled/erred at that cell

### Session Inspector
Select a session to see the board state *before* the selected move, the value placed, strategy used, tier, and all intermediate events (mistakes, pencil marks, deletes, etc.).

When viewing an individual player's graph, **clicking a bar auto-selects** that session in the inspector.

---

## Folder Structure

```
move_viewer/
├── README.md                ← This file
├── requirements.txt         ← Python dependencies
├── export_spike_data.py     ← Data export script
├── spike_viewer.html        ← Interactive viewer (open in browser)
├── start.bat                ← One-click launcher (Windows)
├── SPECIFICATION.md         ← Detailed technical specification
├── data/                    ← Your input data
│   ├── README.md            ← Data format documentation
│   ├── solves/              ← Playlog JSON files
│   ├── puzzle/              ← Puzzle .xword.json file
│   └── annotated/           ← (Optional) Annotated CSVs
└── formatted_data/          ← Generated output (auto-created)
    ├── puzzle.json
    ├── q1_data.json
    ├── q2_data.json
    ├── q3_data.json
    └── q4_data.json
```

---

## Working Without Annotated CSVs

If you don't have annotated CSVs (with tier/strategy classifications):

1. Place only your playlog JSONs in `data/solves/` and puzzle file in `data/puzzle/`
2. Leave `data/annotated/` empty
3. Run `python export_spike_data.py` normally

The viewer will work fully — moves will show in green (no strategy/tier breakdown), and all timing, mistake, and spatial analysis features remain available.

---

## Key Concepts

| Term | Meaning |
|------|---------|
| **Move #N** | The Nth correct cell fill for a session (different cells for different players) |
| **Spike** | A move whose average time exceeds `median × threshold` (default 3×) |
| **Tier** | Difficulty classification: Tier 1 (Singles), Tier 2 (Subsets), Tier 3 (Intersections) |
| **Strategy** | The solving technique used (e.g., Naked Single, Hidden Single) |
| **Quartile** | Performance group by total solve time (Q1 = fastest, Q4 = slowest) |
