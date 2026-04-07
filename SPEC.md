# GridCutter — Specification (v4)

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

## New Features (v3)

### F16 — Grid Templates
- Predefined 1×1, 2×2, 3×3, 4×4, 5×5, 6×6 even-grid presets
- Combobox dropdown in sidebar for quick application
- Evenly divides image width and height
- Respects grid lock state (F19)

### F17 — Custom NxM Grid
- Dialog to enter arbitrary rows × columns (1–20 each)
- Calls the same template engine as F16
- Button in sidebar below template dropdown

### F18 — Image Flip (Horizontal / Vertical)
- Toolbar buttons for horizontal and vertical flip
- Grid lines are mirrored along the relevant axis after flip
- Both OpenCV array and PIL Image are transformed together

### F19 — Grid Line Lock / Unlock
- Toggle button in toolbar + Ctrl+L shortcut
- When locked: auto-detect, clear, add, drag, and right-click delete are blocked
- Visual 🔒 indicator on the canvas when locked
- Prevents accidental grid edits during review

### F20 — Panel Number Toggle
- Toolbar button + Ctrl+N shortcut to show/hide panel index labels
- When hidden, only grid lines and size overlays are drawn
- Useful for cleaner screenshots or when overlays are distracting

### F21 — Contact Sheet Export
- Generates a single overview image of all panels thumbnailed in grid layout
- 200px thumbnails with margins, dark background
- Save dialog for PNG / JPEG output
- Great for quick reference or client review

### F22 — Grid Opacity Control
- Sidebar slider (10–100%) controlling grid line visibility
- Low opacity uses stipple pattern for translucent lines
- Default: 100% (fully opaque)

### F23 — Panel Size Display
- Checkbox in sidebar to toggle pixel-dimensions overlay per panel
- Shows "{W}×{H}" text below the panel number
- Displayed in green with shadow for readability

### F24 — Auto-Trim Whitespace
- One-click toolbar button to remove surrounding white/empty borders
- Uses 245 brightness threshold for near-white detection
- Grid lines are repositioned to match the trimmed image
- Lines falling outside the new bounds are removed

### F25 — Quick Ratio Templates (16:9, 4:3, 3:2)
- Sidebar combobox with common aspect-ratio presets
- Calculates optimal rows/cols to fit selected ratio in the image
- Uses the same template engine as F16/F17

---

## New Features (v4)

### F26 — Cursor Hover Feedback
- Cursor changes to hand (fleur) icon when hovering near a grid line
- Returns to crosshair when moving away from lines
- Only active in Normal mode; disabled when grid is locked
- Provides intuitive visual feedback for draggable lines

### F27 — Grid Line Style
- Four line styles: Solid, Dashed, Dotted, Dash-Dot
- Combobox selector in sidebar for switching styles
- Line width slider (1–10 px) for custom thickness
- All styles applied to both horizontal and vertical lines

### F28 — Grid Line Color Picker
- Independent color pickers for horizontal and vertical lines
- Color buttons in sidebar showing current color preview
- Default: red for horizontal, cyan for vertical
- Uses system color-chooser dialog

### F29 — Keyboard Arrow Nudge
- Arrow keys (Up/Down/Left/Right) nudge the last-interacted grid line ±1 px
- Fine-grained positioning for pixel-perfect grid alignment
- Respects grid lock state and image bounds

### F30 — Batch Progress Bar
- Popup progress bar window during batch cut operations
- Shows current file progress (e.g., "3 / 12")
- Visual progress bar with determinate mode
- Auto-closes when batch is complete

### F31 — Image Info Display
- Sidebar info panel showing loaded image details
- Displays: width × height, color depth, file size
- Auto-updates when switching between images
- Shows "—" when no image is loaded

### F32 — Mirror Grid Mode
- Toggle button in toolbar + `M` key shortcut
- When enabled, adding a grid line automatically places a mirror-symmetric partner
- Horizontal lines mirror across image vertical center
- Vertical lines mirror across image horizontal center
- Useful for symmetrical layouts (character sheets, storyboards)

### F33 — Grid Snap to Center/Thirds
- Toggle button in toolbar + `G` key shortcut
- When dragging a grid line, snaps to 1/3, 1/2, 2/3 positions
- Snap threshold: 5% of dimension
- Follows compositional guides (rule of thirds, center)

### F34 — Export with JSON Metadata
- Generates `{stem}_metadata.json` alongside cut panels during batch export
- Contains: source path, grid dimensions, panel coordinates and sizes
- Machine-readable manifest for downstream automation
- Exported automatically during batch cut

### F35 — Quick File Navigation
- First / Prev / Next / Last navigation buttons in sidebar
- Enables rapid cycling through loaded files
- Updates file list selection and loads corresponding image

---

## Keyboard Shortcuts (v4 additions)
| Shortcut | Action |
|----------|--------|
| ↑ ↓ ← → | Nudge last-touched grid line ±1 px |
| M | Toggle mirror mode |
| G | Toggle grid snap |

---

## UI Layout (v4)
```
┌────────────────────────────────────────────────────────────────────────────────────┐
│ [Open] [Folder] | [Detect] [Clear] | [+H] [+V] | [Undo] [Redo] | [Rotate]       │
│ [Preview] | [Cut] [Batch] | [FlipH] [FlipV] | [Lock] [Numbers] |                 │
│ [ContactSheet] [Trim] | [Mirror] [Snap] | [Theme]        ● Mode   Status →       │
├──────────────┬─────────────────────────────────────────────────────────────────────┤
│ SETTINGS     │                                                                     │
│ Min Panel    │         Canvas (image + grid + numbers + sizes)                     │
│ Zoom         │           Cursor → hand when near grid line (F26)                   │
│ Padding      │                                             🔒 (if locked)          │
│──────────────│                                                                     │
│ LINE STYLE   │                                                                     │
│ [▼ Dashed  ]│                                                                     │
│ Width: ═══ 2 │                                                                     │
│ [H Color][V] │                                                                     │
│──────────────│                                                                     │
│ TEMPLATES    │                                                                     │
│ [▼ 3×3     ]│                                                                     │
│ [Custom NxM] │                                                                     │
│──────────────│                                                                     │
│ RATIOS       │                                                                     │
│ [▼ 16:9    ]│                                                                     │
│──────────────│                                                                     │
│ Grid Opacity │                                                                     │
│ ☑ Panel Size │                                                                     │
│──────────────│                                                                     │
│ IMAGE INFO   │                                                                     │
│ 1920×1080 …  │                                                                     │
│──────────────│                                                                     │
│ OUTPUT       │                                                                     │
│ ○ Sequential │                                                                     │
│ ○ Row_Col    │                                                                     │
│ Format: PNG  │                                                                     │
│──────────────│                                                                     │
│ GRID INFO    │                                                                     │
│ SHORTCUTS    │                                                                     │
│ RECENT FILES │                                                                     │
│ [|< < > >|]  │   ← F35 Navigation                                                 │
│ FILES        │                                                                     │
└──────────────┴─────────────────────────────────────────────────────────────────────┘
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
- `pytest` — unit testing (55 tests covering detector, i18n, recent files, themes, templates, flip, trim, contact sheet, line styles, snap, mirror, metadata export, navigation)

## File Structure
```
D:\cutter\
├── grid_cutter.py         # single-file application (~2100 lines)
├── pyproject.toml          # project metadata + ruff + pytest config
├── requirements.txt        # runtime dependencies
├── SPEC.md                 # this file
├── readme.md               # user-facing documentation
├── tests/
│   ├── __init__.py
│   └── test_grid_cutter.py # 55 unit tests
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
