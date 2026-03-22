# Spike Move Viewer Specification

## Purpose
The Spike Move Viewer is a single-file HTML app for exploring how Sudoku players? move timing and locations vary by performance quartile. It visualizes per-move timing spikes, mistake activity, and the spatial distribution of the Nth correct fill across sessions.

## Location
`analysis/move_viewer/spike_viewer.html`

## How To Run
1. Install Python dependencies: `pip install -r requirements.txt`.
1. Place data in `data/` folder (see `data/README.md` for format).
1. Generate data by running `python export_spike_data.py`.
1. Launch the static server via `start.bat`.
1. Open `http://localhost:8765/spike_viewer.html`.

## Data Generation: `export_spike_data.py`

### Purpose
Reads annotated CSVs and playlog JSONs, replays each session, and exports:
- `puzzle.json`
- `q1_data.json`
- `q2_data.json`
- `q3_data.json`
- `q4_data.json`

All move alignment is by chronological correct fill order (Move #N is the Nth correct fill).

### Inputs
Paths are relative to the `move_viewer/` directory:
- `data/annotated/*.csv` (optional)
- `data/solves/*.json`
- `data/puzzle/*.xword.json` (auto-detected)

#### CSV Contract (minimum required columns)
Read from each `data/annotated/<session>.csv` (when available):
- `action_name` (used to filter `PEN_ENTRY` rows)
- `step` (used to align CSV rows to playlog steps)
- `primary_tier` (used to normalize tiers)
- `all_strategies` (used to annotate moves; may be `nan`)
- `time_taken` (used to compute total solve time)

### Completed-Play Check (How It Filters Sessions)
The script does **not** infer completion from the CSVs. It checks the **playlog JSON** for completion via `is_completed_run(playlog_path)`:
1. Reconstructs the board with all `pre_reveal` givens from the xword file.
2. Replays the playlog actions:
   - `PEN_ENTRY` fills cells (only for non-given cells).
   - `DELETE_ENTRY` clears cells.
   - `CLEAR` clears all non-given cells.
   - If any `REVEAL` action appears, the session is rejected.
3. A session is considered completed only if **every cell** matches the solution at the end of replay.

Only playlogs that pass this completion check are considered. For each completed playlog, the script looks for a matching annotated CSV (`analysis/annotated/<same-basename>.csv`). If the CSV is missing, that session is skipped.

### Outputs
All outputs are written into `formatted_data/`.

#### `puzzle.json`
See **Data Contract** above.

#### `q1_data.json` / `q2_data.json` / `q3_data.json` / `q4_data.json`
See **Data Contract** above.

### Export Rules and Notes
- Sessions are sorted by total time and split into quartiles.
- Sessions with fewer correct fills than `num_empty` are skipped.
- `spike_threshold` is computed during export (median of move average times × 3), but the UI recomputes spikes using its own slider-based multiplier.

## Inputs
The viewer loads data from `formatted_data/`:
- `formatted_data/puzzle.json`
- `formatted_data/q1_data.json`
- `formatted_data/q2_data.json`
- `formatted_data/q3_data.json`
- `formatted_data/q4_data.json`

If `formatted_data/puzzle.json` is missing, the app shows an error message instructing the user to run the export script.

## Data Contract

### `puzzle.json`
- `solution`: 9x9 array of solution values indexed as `[col][row]`.
- `pre_reveal`: 9x9 boolean array of given cells indexed as `[col][row]`.
- `empty_cells`: list of `{ col, row }` for non-given cells.
- `num_empty`: number of non-given cells.

### `q*_data.json`
Top-level fields:
- `label`: display label for the quartile tab (example: `Q1 ? Fastest`).
- `session_count`: number of sessions in the quartile.
- `avg_total_time`: average total solve time (seconds).
- `min_total_time`: minimum total solve time (seconds).
- `max_total_time`: maximum total solve time (seconds).
- `spike_threshold`: baseline spike threshold computed during export (median move avg time ? 3). The UI does not use this value directly.
- `move_summaries`: array of per-move aggregates in chronological fill order.
- `sessions`: array of per-session move arrays.

#### `move_summaries[]`
- `move_num`: 1-based move index.
- `modal_col`, `modal_row`: most common filled cell for this move across sessions.
- `modal_tier`: most common tier for this move across sessions.
- `modal_strategy`: most common strategy string for this move across sessions.
- `avg_time`: average time for this move (seconds).
- `median_time`: median time for this move (seconds).
- `all_times`: list of per-session times for this move.
- `cell_breakdown`: list of per-cell aggregate records.
- `total_mistakes`: total mistake count between the previous correct fill and this one.
- `event_counts`: `{ mistakes, pencils, blurs, deletes, undos }`.
- `mistake_locations`: list of per-cell mistake records.
- `is_spike`: boolean computed during export (not used by the UI).

#### `cell_breakdown[]`
- `col`, `row`: cell location.
- `count`: number of sessions that filled this cell at this move index.
- `session_indices`: list of session indices that filled this cell.
- `avg_time`: average time for the sessions that filled this cell.

#### `mistake_locations[]`
- `col`, `row`: cell location.
- `count`: total mistakes at that cell for this move index.
- `attempts`: distinct wrong values attempted.
- `session_indices`: session indices that made a mistake at that cell.

#### `sessions[]`
- `name`: session id.
- `total_time`: total solve time (seconds).
- `moves`: array of length `num_empty`, each element is either a move object or `null`.

##### `moves[]` (move object)
- `col`, `row`: cell filled by this move.
- `value`: value entered.
- `time_taken`: time for this move (seconds).
- `tier`: normalized tier label.
- `strategies`: strategy string.
- `board_before`: 9x9 array of values before the move, indexed as `[col][row]`.
- `events`:
  - `mistakes`, `pencils`, `blurs`, `deletes`, `undos`: counts between correct fills.
  - `mistake_details`: list of `{ col, row, value, correct_value }`.

## UI Structure
- **Header**: App title plus note that Move #N means the Nth correct fill across sessions.
- **Quartile Tabs**: Q1?Q4.
- **Stats Bar**: session count, average total time, total time range, total mistakes.
- **Controls**:
  - Graph session select: either quartile average or a specific session.
  - Show spikes toggle.
  - Spike threshold slider (multiplier on median move time).
  - Show mistakes toggle.
  - Color mode toggle: By Strategy or By Tier.
- **Chart**: bar chart of move times with optional spike filtering and mistake markers.
- **Move Location Map**: 9x9 grid heatmap for the selected move.
- **Session Inspector**: 9x9 board snapshot and details for a selected session and move.

## Behavior Details

### Move Alignment
All data is aligned by the chronological order of correct fills. Move #N is the Nth correct fill for a session, not a fixed cell.

### Chart
- Bars represent either quartile average move times or a single session?s move times.
- Bar color is driven by:
  - Strategy (modal strategy per move) when in Strategy mode.
  - Tier (modal tier per move) when in Tier mode.
- Mistakes are shown as a dot on the bar; a numeric badge appears when mistakes > 1.
- Clicking a bar selects the move, updates the map, and updates the inspector.
- Arrow keys Left and Right move between selected moves.

#### Spike Threshold
- Threshold is computed at runtime as `median(move_summaries[].avg_time) ? thresholdMultiplier`.
- `thresholdMultiplier` is controlled by the slider (default `3`).
- ?Show spikes? filters the chart to only bars above the threshold.
- When viewing a single session, the spike threshold still uses the quartile?s median-based value.

### Move Location Map
- **Fills mode**: heatmap by count, colored by average time for that cell subset. The modal cell is outlined.
- **Mistakes mode**: heatmap by mistake count with wrong value attempts.
- Clicking a heatmap cell filters sessions to only those that filled or made a mistake in that cell at the selected move.

### Session Inspector
- Selecting a session shows the board state before the selected move.
- The selected move cell is highlighted and colored by its strategy color.
- Mistake locations on the board can be outlined (toggle: Show mistakes).
- Prev and Next buttons move the selected move index.
- ?View Graph? syncs the chart to the selected session.

## Error Handling
- If `puzzle.json` is missing or fails to load, the page shows an error message and stops.
- If a quartile file fails to load, its tab is omitted.
- If a session lacks a move at the selected index, the inspector shows ?not available? and the board is left empty.

## Non-Goals
- No backend; the app is static and reads local JSON via a simple HTTP server.
- No persistence of UI state across reloads.
