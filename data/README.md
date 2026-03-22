# Data Format Guide

This folder contains the input data for the Spike Move Viewer export script.

## Required Folders

### `solves/` — Playlog JSON files

One `.json` file per session. Each file is an **array of action objects**, replayed in order.

**Action object fields:**

| Field        | Type         | Description                                               |
|--------------|--------------|-----------------------------------------------------------|
| `actionName` | string       | One of: `PEN_ENTRY`, `PENCIL_ENTRY`, `DELETE_ENTRY`, `UNDO`, `REDO`, `CLEAR`, `REVEAL`, `BLUR`, `ERROR_CHECK_MODE`, `AUTO_UPDATE_PENCIL_ENTRIES` |
| `cell`       | `[col, row]` | Cell coordinates (0-indexed), present for cell actions     |
| `alphabet`   | string       | The value entered (for `PEN_ENTRY` / `PENCIL_ENTRY`)      |
| `timeTaken`  | number       | Time in seconds for this action                           |

**Example entry:**
```json
{
  "action": 10,
  "actionName": "PEN_ENTRY",
  "cell": [3, 5],
  "alphabet": "7",
  "timeTaken": 4
}
```

### `puzzle/` — Puzzle definition

A single `.xword.json` (or `.json`) file containing the puzzle definition.

**Required fields:**

| Field           | Type                  | Description                              |
|-----------------|-----------------------|------------------------------------------|
| `box`           | `string[9][9]`        | Solution grid indexed as `[col][row]`     |
| `preRevealIdxs` | `boolean[9][9]`       | Given/pre-revealed cells `[col][row]`     |

**Notes:**
- Both `box` and `preRevealIdxs` are indexed as `[col][row]` (column-major).
- Values in `box` are single-character strings (e.g., `"7"`).

## Optional Folder

### `annotated/` — Annotated CSVs

One `.csv` per session, with the **same basename** as the corresponding playlog JSON.

For example: if the playlog is `abc123.json`, the CSV should be `abc123.csv`.

**Required columns:**

| Column           | Description                                    |
|------------------|------------------------------------------------|
| `step`           | 1-based step number (aligns to playlog entry)   |
| `time_taken`     | Time for this action (seconds)                  |
| `action_name`    | Action name (matches playlog `actionName`)      |
| `primary_tier`   | Difficulty tier (e.g., `1`, `2`, `3`)            |
| `all_strategies` | Strategy names, semicolon-separated             |

**If annotated CSVs are not provided**, the export script will still work — it will process sessions using only the playlog data, and tier/strategy fields will be left empty. The viewer will display these moves in a constant green color.

## Handling Unannotated Data

If you only have playlog JSONs and a puzzle file (no annotated CSVs):
1. Place files in `solves/` and `puzzle/`
2. Leave `annotated/` empty
3. Run `python export_spike_data.py` normally

The viewer will function fully — only tier/strategy breakdowns will be unavailable.
