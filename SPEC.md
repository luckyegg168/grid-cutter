# GridCutter — Specification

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
- **Sensitivity** (1–40%, default 15%): fraction of dark pixels required to flag a line
- **Min Panel Size** (10–200 px, default 50): minimum gap between adjacent lines

### F3 — Interactive Grid Editor
- Grid lines drawn as colored overlays on canvas (red = horizontal, cyan = vertical)
- Panel indices shown as numbers in each cell
- **Left-click near a line** → drag to reposition
- **Left-click empty space** → popup asks H or V → adds new line
- **Right-click near a line** → removes it
- **Mouse wheel** → zoom in/out
- Zoom slider (10–300%)

### F4 — Cut & Save
- Output directory chosen via dialog
- Panels sliced left-to-right, top-to-bottom
- Two naming modes:
  - **Sequential**: `{stem}_001.png`, `{stem}_002.png`, …
  - **Row_Col**: `{stem}_r01_c01.png`, `{stem}_r01_c02.png`, …
- Saves as PNG (lossless)
- Reports count of saved panels

### F5 — Batch Processing
- After detecting grid on one image, apply same grid lines to all files in list
- One-click "Batch Cut All" saves panels from every loaded image

---

## UI Layout
```
┌──────────────────────────────────────────────────────────┐
│  [Open Image] [Open Folder] | [Auto-Detect] [Clear] | [Cut & Save] [Batch Cut]  │
├──────────────┬───────────────────────────────────────────┤
│ SETTINGS     │                                           │
│ Sensitivity  │         Canvas (image + grid overlay)     │
│ Min Gap      │                                           │
│ Zoom         │                                           │
│──────────────│                                           │
│ OUTPUT       │                                           │
│ ○ Sequential │                                           │
│ ○ Row_Col    │                                           │
│──────────────│                                           │
│ GRID INFO    │                                           │
│ 3 rows×4 cols│                                           │
│ = 12 panels  │                                           │
│──────────────│                                           │
│ FILES        │                                           │
│ image1.png   │                                           │
│ image2.png ▶ │                                           │
└──────────────┴───────────────────────────────────────────┘
```

---

## Tech Stack
- **Python 3.10+**
- `tkinter` — GUI (stdlib, no extra install)
- `opencv-python` — image processing and grid detection
- `Pillow` — image display in canvas
- `numpy` — array operations

## File Structure
```
D:\cutter\
├── grid_cutter.py     # single-file application
├── requirements.txt
├── SPEC.md
└── images\            # sample input images
```

## Output Naming Example
For `storyboard.png` with 3×4 grid:
```
Sequential:   storyboard_001.png … storyboard_012.png
Row_Col:      storyboard_r01_c01.png … storyboard_r03_c04.png
```
