# GridCutter — Specification (v2)

## Overview
A Python desktop GUI app that auto-detects grid/border lines in comic panels,
storyboards, and character-sheet images, then slices them into individually
numbered files.

---

## Target Image Types
| Type | Example layout | Detection challenge |
|------|---------------|---------------------|
| Storyboard | 3 rows × 4 cols | Uniform dark borders |
| Character sheet | Large centre + surrounding cells | Irregular layout |
| Vertical strip | 1 col × N rows | Only horizontal dividers |

---

## Core Features

### F1 — Image Loading
- Open single image via file dialog
- Open entire folder (loads all PNG/JPG/BMP/TIFF/WEBP)
- File list sidebar for navigating multiple images

### F2 — Auto Grid Detection
Algorithm:
1. Convert to grayscale
2. Binary-threshold to isolate dark pixels (< 80 brightness)
3. Compute row-projection (fraction of dark pixels per row) → horizontal lines
4. Compute col-projection (fraction of dark pixels per col) → vertical lines
5. Find contiguous "dark bands" above `sensitivity` threshold
6. Take center of each band as a grid line
7. Merge lines closer than `min_gap` pixels
8. Always include image boundaries (0 and W-1 / H-1)

Parameters exposed in UI:
- **Min Panel Size** (10–400 px, default 100): minimum gap between adjacent lines

### F3 — Interactive Grid Editor
- Grid lines drawn as colored overlays on canvas (red = horizontal, cyan = vertical)
- Panel indices shown as numbers in each cell
- **Left-click near a line** → drag to reposition
- **Left-click empty space in add mode** → adds new line
- **Right-click near a line** → removes it
- **Mouse wheel** → zoom in/out
- Zoom slider (10–300%)
- Mode buttons: Normal / Add H-Line / Add V-Line

### F4 — Cut & Save
- Output directory chosen via dialog (defaults to sibling `output/` folder)
- Panels sliced left-to-right, top-to-bottom
- Two naming modes:
  - **Sequential**: `{stem}_001.ext`, `{stem}_002.ext`, …
  - **Row_Col**: `{stem}_r01_c01.ext`, `{stem}_r01_c02.ext`, …
- Supports PNG, JPEG, WebP output formats (F8)
- Reports count of saved panels

### F5 — Batch Processing
- After detecting grid on one image, apply same grid lines to all files in list
- One-click "Batch Cut All" saves panels from every loaded image

---

## New Features (v2)

### F6 — Undo / Redo
- Ctrl+Z to undo, Ctrl+Y to redo grid line changes
- Deque-based stacks with 50-level history limit
- Tracks all grid modifications: detect, clear, add, move, delete, rotate

### F7 — Image Rotation
- 90° clockwise rotation via toolbar button or `R` key
- Grid lines are automatically transformed after rotation
- Cumulative rotation tracking (0° → 90° → 180° → 270° → 0°)

### F8 — Export Format Selector
- Choose output format: PNG (lossless), JPEG (quality 95), WebP (quality 90)
- Radio buttons in sidebar OUTPUT section
- Applied to both single-cut and batch-cut operations

### F9 — Panel Preview
- Opens a preview window showing thumbnail grid of all panels before cutting
- Thumbnails capped at 150px for performance
- Scrollable grid layout matching row/column structure
- Respects current padding setting (F14)

### F10 — Keyboard Shortcuts
| Shortcut | Action |
|----------|--------|
| Ctrl+O | Open image |
| Ctrl+Z | Undo |
| Ctrl+Y | Redo |
| Ctrl+D | Auto-detect grid |
| R | Rotate 90° CW |
| Ctrl+S | Cut & save |
| Ctrl+T | Toggle theme |
| Escape | Return to normal mode |

### F11 — Dark / Light Theme Toggle
- Two built-in themes: Catppuccin Mocha (dark) and Catppuccin Latte (light)
- Toggle via toolbar button or Ctrl+T
- Full UI rebuild on theme switch — all widgets re-themed
- Each theme defines 12 semantic color keys (bg, sidebar, surface, text, etc.)

### F12 — Auto-Output Directory
- When saving panels, the dialog defaults to a sibling `output/` folder
- Auto-creates the `output/` directory if it doesn't exist
- Falls back to normal dialog if no image is loaded

### F13 — Drag & Drop Support
- Optional `tkinterdnd2` integration for native drag-and-drop
- Drop an image file onto the canvas to load it immediately
- Gracefully degrades if tkinterdnd2 is not installed

### F14 — Panel Padding / Margin Trim
- Sidebar slider (0–50 px) to inset each panel's crop rectangle
- Removes dark borders or bleeding edges from cut panels
- Applied to both preview and actual cut operations

### F15 — Recent Files History
- Persisted to `~/.gridcutter_recent.json` (max 8 entries)
- Clickable list in sidebar for quick re-opening
- Auto-updates on every image load; dead entries purged on click

---

## UI Layout (v2)
```
┌──────────────────────────────────────────────────────────────────────────┐
│ [Open Image] [Open Folder] | [Detect] [Clear] | [+H] [+V] |           │
│ [Undo] [Redo] | [Rotate] [Preview] | [Cut&Save] [Batch] | [Theme]     │
├──────────────┬───────────────────────────────────────────────────────────┤
│ SETTINGS     │                                                           │
│ Min Panel    │         Canvas (image + grid overlay)                     │
│ Zoom         │                                                           │
│ Padding      │                                                           │
│──────────────│                                                           │
│ OUTPUT       │                                                           │
│ ○ Sequential │                                                           │
│ ○ Row_Col    │                                                           │
│ Format: PNG  │                                                           │
│──────────────│                                                           │
│ GRID INFO    │                                                           │
│ 3 rows×4 cols│                                                           │
│ = 12 panels  │                                                           │
│──────────────│                                                           │
│ Shortcuts    │                                                           │
│──────────────│                                                           │
│ RECENT FILES │                                                           │
│ · image1.png │                                                           │
│──────────────│                                                           │
│ FILES        │                                                           │
│ image1.png   │                                                           │
│ image2.png ▶ │                                                           │
└──────────────┴───────────────────────────────────────────────────────────┘
```

---

## Tech Stack
- **Python 3.10+**
- `tkinter` — GUI (stdlib, no extra install)
- `opencv-python` — image processing and grid detection
- `Pillow` — image display in canvas
- `numpy` — array operations
- `tkinterdnd2` (optional) — native drag-and-drop support

## Dev Tools
- `ruff` — linting and import sorting
- `pytest` — unit testing (23 tests covering detector, i18n, recent files, themes)

## File Structure
```
D:\cutter\
├── grid_cutter.py         # single-file application (~900 lines)
├── pyproject.toml          # project metadata + ruff + pytest config
├── requirements.txt        # runtime dependencies
├── SPEC.md                 # this file
├── readme.md               # user-facing documentation
├── tests/
│   ├── __init__.py
│   └── test_grid_cutter.py # 23 unit tests
└── images/                 # sample input images
    ├── dd1/
    ├── dinosaug/
    └── output/
```

## Output Naming Example
For `storyboard.png` with 3×4 grid:
```
Sequential:   storyboard_001.png … storyboard_012.png
Row_Col:      storyboard_r01_c01.png … storyboard_r03_c04.png
```
