#!/usr/bin/env python3
"""
Export quartile-wise spike data for the interactive viewer.

IMPORTANT: Moves are aligned by CHRONOLOGICAL FILL ORDER, not by cell.
  Move #1 = the 1st correct fill of each session (may be different cells).
  Move #14 = the 14th correct fill of each session (different cells for different players).

This is what lets the viewer show WHERE different players placed their Nth move.

Produces: puzzle.json, q1_data.json, q2_data.json, q3_data.json, q4_data.json
"""
import os, sys, glob, json, copy
from collections import Counter
import pandas as pd
import numpy as np

# ── Paths ──────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(SCRIPT_DIR)

ANNOTATED_DIR = os.path.join(SCRIPT_DIR, 'data', 'annotated')
PLAYLOGS_DIR  = os.path.join(SCRIPT_DIR, 'data', 'solves')
PUZZLE_DIR    = os.path.join(SCRIPT_DIR, 'data', 'puzzle')
OUTPUT_DIR    = os.path.join(SCRIPT_DIR, 'formatted_data')

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Auto-detect puzzle file from data/puzzle/
puzzle_files = glob.glob(os.path.join(PUZZLE_DIR, '*.xword.json'))
if not puzzle_files:
    puzzle_files = glob.glob(os.path.join(PUZZLE_DIR, '*.json'))
if not puzzle_files:
    print('ERROR: No puzzle file found in data/puzzle/. Place a .xword.json or .json file there.')
    sys.exit(1)
XWORD_PATH = puzzle_files[0]
print(f'Using puzzle file: {XWORD_PATH}')

with open(XWORD_PATH, 'r', encoding='utf-8') as f:
    xword = json.load(f)
solution    = xword['box']
pre_reveal  = xword['preRevealIdxs']

NUM_EMPTY = sum(1 for c in range(9) for r in range(9) if not pre_reveal[c][r])

# ── Helpers ────────────────────────────────────────────────────────────

def normalize_tier(tier_str):
    s = str(tier_str).strip()
    try:
        v = float(s)
        if v == int(v):
            return str(int(v))
    except ValueError:
        pass
    return s


def is_completed_run(playlog_path):
    with open(playlog_path, 'r', encoding='utf-8') as f:
        playlog = json.load(f)
    board = [[None]*9 for _ in range(9)]
    for c in range(9):
        for r in range(9):
            if pre_reveal[c][r]:
                board[c][r] = solution[c][r]
    for entry in playlog:
        action = entry.get('actionName')
        if action == 'REVEAL':
            return False
        elif action == 'PEN_ENTRY':
            cell = entry.get('cell')
            if cell and not pre_reveal[cell[0]][cell[1]]:
                board[cell[0]][cell[1]] = entry.get('alphabet')
        elif action == 'DELETE_ENTRY':
            cell = entry.get('cell')
            if cell and not pre_reveal[cell[0]][cell[1]]:
                board[cell[0]][cell[1]] = None
        elif action == 'CLEAR':
            for cc in range(9):
                for rr in range(9):
                    if not pre_reveal[cc][rr]:
                        board[cc][rr] = None
    return all(board[c][r] == solution[c][r] for c in range(9) for r in range(9))


def extract_ordered_fills(csv_path, playlog_path):
    """
    Replay the session and produce a list of correct fills in
    CHRONOLOGICAL ORDER. Each fill has the board state before the move
    and all intermediate events since the previous correct fill.

    csv_path can be None if no annotated CSV is available.
    Returns a list of dicts (ordered by fill sequence), one per correct fill.
    """
    df = pd.read_csv(csv_path) if csv_path else None
    with open(playlog_path, 'r', encoding='utf-8') as f:
        playlog = json.load(f)

    # Initialise board with pre-revealed
    board = [[None]*9 for _ in range(9)]
    for c in range(9):
        for r in range(9):
            if pre_reveal[c][r]:
                board[c][r] = solution[c][r]

    # CSV lookup for annotations (only if annotated CSV exists)
    csv_lookup = {}
    if df is not None:
        pen_rows = df[df['action_name'] == 'PEN_ENTRY'].copy()
        for _, row in pen_rows.iterrows():
            csv_lookup[int(row['step'])] = row

    ordered_fills = []      # list of move dicts in chronological order
    filled_cells = set()    # track which cells are correctly filled
    intermediate = []       # events between correct fills

    step = 0
    for entry in playlog:
        step += 1
        action = entry.get('actionName')
        cell = entry.get('cell')
        time_taken = entry.get('timeTaken', 0)

        if action == 'PEN_ENTRY' and cell:
            col, row = cell[0], cell[1]
            value = entry.get('alphabet', '')

            if not pre_reveal[col][row]:
                csv_row = csv_lookup.get(step)
                tier = ''
                strategies = ''
                if csv_row is not None:
                    tier = normalize_tier(csv_row['primary_tier'])
                    strategies = str(csv_row.get('all_strategies', ''))
                    if strategies == 'nan':
                        strategies = ''

                if value == solution[col][row] and (col, row) not in filled_cells:
                    # NEW correct fill
                    board_snapshot = [
                        [board[c][r] if board[c][r] is not None else ''
                         for r in range(9)]
                        for c in range(9)
                    ]
                    move_dict = {
                        'col': col,
                        'row': row,
                        'value': value,
                        'time_taken': time_taken,
                        'tier': tier,
                        'strategies': strategies,
                        'board_before': board_snapshot,
                        'intermediate_events': intermediate,
                    }
                    ordered_fills.append(move_dict)
                    filled_cells.add((col, row))
                    intermediate = []
                elif value == solution[col][row] and (col, row) in filled_cells:
                    # Re-entering correct value (was erased, then re-entered)
                    # Find and update the existing fill
                    pass  # keep old entry
                else:
                    # Wrong entry (mistake)
                    intermediate.append({
                        'action': 'MISTAKE',
                        'col': col,
                        'row': row,
                        'value': value,
                        'correct_value': solution[col][row],
                        'time_taken': time_taken,
                    })
                    # If this overwrites a correct fill, remove it
                    if (col, row) in filled_cells:
                        filled_cells.discard((col, row))
                        # Find and remove from ordered_fills
                        ordered_fills = [f for f in ordered_fills if not (f['col'] == col and f['row'] == row)]

                board[col][row] = value

        elif action == 'PENCIL_ENTRY' and cell:
            col, row = cell[0], cell[1]
            intermediate.append({
                'action': 'PENCIL_ENTRY',
                'col': col, 'row': row,
                'value': entry.get('alphabet', ''),
                'time_taken': time_taken,
            })

        elif action == 'DELETE_ENTRY' and cell:
            col, row = cell[0], cell[1]
            if not pre_reveal[col][row]:
                # If deleting a correct fill, remove from filled_cells
                if (col, row) in filled_cells:
                    filled_cells.discard((col, row))
                    ordered_fills = [f for f in ordered_fills if not (f['col'] == col and f['row'] == row)]
                intermediate.append({
                    'action': 'DELETE_ENTRY',
                    'col': col, 'row': row,
                    'time_taken': time_taken,
                })
                board[col][row] = None

        elif action == 'BLUR':
            intermediate.append({ 'action': 'BLUR', 'time_taken': time_taken })

        elif action == 'UNDO':
            intermediate.append({ 'action': 'UNDO', 'time_taken': time_taken })

        elif action == 'REDO':
            intermediate.append({ 'action': 'REDO', 'time_taken': time_taken })

        elif action == 'CLEAR':
            intermediate.append({ 'action': 'CLEAR', 'time_taken': time_taken })
            for cc in range(9):
                for rr in range(9):
                    if not pre_reveal[cc][rr]:
                        board[cc][rr] = None
            filled_cells.clear()
            ordered_fills.clear()

    return ordered_fills


# ── Load completed sessions ───────────────────────────────────────────
print('Scanning playlogs...')
playlog_files = sorted(glob.glob(os.path.join(PLAYLOGS_DIR, '*.json')))
completed = [f for f in playlog_files if is_completed_run(f)]
print(f'  Found {len(completed)} completed sessions out of {len(playlog_files)} total')

# ── Gather per-session data ───────────────────────────────────────────
print('Processing sessions...')
session_data = []
for i, pf in enumerate(completed):
    basename = os.path.basename(pf).replace('.json', '')
    csv_path = os.path.join(ANNOTATED_DIR, basename + '.csv')
    if not os.path.exists(csv_path):
        csv_path = None  # No annotation available — process without tier/strategy

    if csv_path:
        df = pd.read_csv(csv_path)
        total_time = int(df['time_taken'].sum())
    else:
        # Compute total time from playlog directly
        with open(pf, 'r', encoding='utf-8') as f:
            plog = json.load(f)
        total_time = int(sum(entry.get('timeTaken', 0) for entry in plog))

    ordered_fills = extract_ordered_fills(csv_path, pf)

    if len(ordered_fills) < NUM_EMPTY:
        print(f'  Warning: {basename} has {len(ordered_fills)} fills instead of {NUM_EMPTY}, skipping')
        continue

    session_data.append({
        'name': basename,
        'total_time': total_time,
        'ordered_fills': ordered_fills[:NUM_EMPTY],  # exactly 57 fills
    })
    if (i + 1) % 10 == 0:
        print(f'  Processed {i+1}/{len(completed)}')

print(f'  Done: {len(session_data)} sessions with annotations')

# ── Sort & split into quartiles ───────────────────────────────────────
session_data.sort(key=lambda x: x['total_time'])
n = len(session_data)
q_size = n // 4

quartile_defs = [
    ('Q1 — Fastest',  session_data[:q_size]),
    ('Q2 — Fast-Mid', session_data[q_size:2*q_size]),
    ('Q3 — Slow-Mid', session_data[2*q_size:3*q_size]),
    ('Q4 — Slowest',  session_data[3*q_size:]),
]

empty_cells = [{'col': c, 'row': r} for c in range(9) for r in range(9) if not pre_reveal[c][r]]

# ── Export puzzle.json ────────────────────────────────────────────────
puzzle_out = {
    'solution': solution,
    'pre_reveal': pre_reveal,
    'empty_cells': empty_cells,
    'num_empty': NUM_EMPTY,
}
puzzle_path = os.path.join(OUTPUT_DIR, 'puzzle.json')
with open(puzzle_path, 'w', encoding='utf-8') as f:
    json.dump(puzzle_out, f, indent=2, ensure_ascii=False)
print(f'Saved: {puzzle_path}')

# ── Export per-quartile JSON ──────────────────────────────────────────
for q_idx, (q_label, sessions) in enumerate(quartile_defs):
    q_name = f'q{q_idx+1}'
    print(f'\nProcessing {q_label} ({len(sessions)} sessions)...')

    # For each MOVE NUMBER (0..56), aggregate across sessions
    move_summaries = []
    for move_idx in range(NUM_EMPTY):
        cells = []         # (col, row) for each session at this move number
        times = []         # time_taken for each session
        tiers = []
        strategies_list = []
        all_mistakes = []  # mistake details for this move number
        event_counts = {'mistakes': 0, 'pencils': 0, 'blurs': 0, 'deletes': 0, 'undos': 0}
        session_at_cell = {}  # key: "col,row" -> list of session indices

        for s_idx, s in enumerate(sessions):
            if move_idx < len(s['ordered_fills']):
                fill = s['ordered_fills'][move_idx]
                cells.append((fill['col'], fill['row']))
                times.append(fill['time_taken'])
                tiers.append(fill['tier'])
                strategies_list.append(fill['strategies'])

                key = f"{fill['col']},{fill['row']}"
                if key not in session_at_cell:
                    session_at_cell[key] = []
                session_at_cell[key].append(s_idx)

                # Count intermediate events
                events = fill.get('intermediate_events', [])
                for e in events:
                    if e['action'] == 'MISTAKE':
                        event_counts['mistakes'] += 1
                        all_mistakes.append({
                            'col': e['col'], 'row': e['row'],
                            'value': e['value'], 'correct_value': e['correct_value'],
                            'session_idx': s_idx,
                        })
                    elif e['action'] == 'PENCIL_ENTRY':
                        event_counts['pencils'] += 1
                    elif e['action'] == 'BLUR':
                        event_counts['blurs'] += 1
                    elif e['action'] == 'DELETE_ENTRY':
                        event_counts['deletes'] += 1
                    elif e['action'] == 'UNDO':
                        event_counts['undos'] += 1

        if not cells:
            continue

        # Modal cell
        cell_counts = Counter(cells)
        modal_cell = cell_counts.most_common(1)[0][0]
        modal_tier = Counter(tiers).most_common(1)[0][0]
        modal_strategy = Counter(strategies_list).most_common(1)[0][0]

        # Per-cell breakdown for the map
        cell_breakdown = []
        for key, s_indices in session_at_cell.items():
            col, row = [int(x) for x in key.split(',')]
            cell_times = [sessions[si]['ordered_fills'][move_idx]['time_taken'] for si in s_indices]
            cell_breakdown.append({
                'col': col, 'row': row,
                'count': len(s_indices),
                'session_indices': s_indices,
                'avg_time': round(float(np.mean(cell_times)), 2),
            })

        # Mistake breakdown by cell
        mistake_by_cell = {}
        for m in all_mistakes:
            mk = f"{m['col']},{m['row']}"
            if mk not in mistake_by_cell:
                mistake_by_cell[mk] = {'col': m['col'], 'row': m['row'], 'count': 0, 'attempts': [], 'session_indices': []}
            mistake_by_cell[mk]['count'] += 1
            if m['value'] not in mistake_by_cell[mk]['attempts']:
                mistake_by_cell[mk]['attempts'].append(m['value'])
            s_idx = m['session_idx']
            if s_idx not in mistake_by_cell[mk]['session_indices']:
                mistake_by_cell[mk]['session_indices'].append(s_idx)

        move_summaries.append({
            'move_num': move_idx + 1,
            'modal_col': modal_cell[0],
            'modal_row': modal_cell[1],
            'modal_tier': modal_tier,
            'modal_strategy': modal_strategy,
            'avg_time': round(float(np.mean(times)), 2),
            'median_time': round(float(np.median(times)), 2),
            'all_times': times,
            'cell_breakdown': cell_breakdown,
            'total_mistakes': event_counts['mistakes'],
            'event_counts': event_counts,
            'mistake_locations': list(mistake_by_cell.values()),
        })

    # Compute spike threshold
    if move_summaries:
        overall_median = float(np.median([m['avg_time'] for m in move_summaries]))
        spike_threshold = overall_median * 3
        for m in move_summaries:
            m['is_spike'] = m['avg_time'] > spike_threshold
    else:
        spike_threshold = 0

    # Build per-session move arrays (in chronological order)
    session_exports = []
    for s in sessions:
        moves = []
        for move_idx in range(NUM_EMPTY):
            if move_idx < len(s['ordered_fills']):
                info = s['ordered_fills'][move_idx]
                events = info.get('intermediate_events', [])
                mistakes = [e for e in events if e['action'] == 'MISTAKE']
                event_summary = {
                    'mistakes': len(mistakes),
                    'pencils': sum(1 for e in events if e['action'] == 'PENCIL_ENTRY'),
                    'blurs': sum(1 for e in events if e['action'] == 'BLUR'),
                    'deletes': sum(1 for e in events if e['action'] == 'DELETE_ENTRY'),
                    'undos': sum(1 for e in events if e['action'] == 'UNDO'),
                    'mistake_details': [{
                        'col': m['col'], 'row': m['row'],
                        'value': m['value'], 'correct_value': m['correct_value'],
                    } for m in mistakes],
                }
                moves.append({
                    'col': info['col'],
                    'row': info['row'],
                    'value': info['value'],
                    'time_taken': info['time_taken'],
                    'tier': info['tier'],
                    'strategies': info['strategies'],
                    'board_before': info['board_before'],
                    'events': event_summary,
                })
            else:
                moves.append(None)

        session_exports.append({
            'name': s['name'],
            'total_time': s['total_time'],
            'moves': moves,
        })

    time_range = [s['total_time'] for s in sessions]
    quartile_out = {
        'label': q_label,
        'session_count': len(sessions),
        'avg_total_time': round(float(np.mean(time_range)), 1),
        'min_total_time': min(time_range),
        'max_total_time': max(time_range),
        'spike_threshold': round(spike_threshold, 2),
        'move_summaries': move_summaries,
        'sessions': session_exports,
    }

    out_path = os.path.join(OUTPUT_DIR, f'{q_name}_data.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(quartile_out, f, indent=2, ensure_ascii=False)
    print(f'  Saved: {out_path} ({os.path.getsize(out_path) / 1024 / 1024:.1f} MB)')

print('\n=== EXPORT COMPLETE ===')
