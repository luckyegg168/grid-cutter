"""
GridCutter — 漫畫 / 分鏡面板切割工具
Auto-detects grid lines and cuts images into individually-numbered panels.

Features (v4.0):
  F1  Image Loading (file / folder / drag-drop)
  F2  Auto Grid Detection
  F3  Interactive Grid Editor
  F4  Cut & Save (PNG / JPEG / WebP)
  F5  Batch Processing
  F6  Undo / Redo
  F7  Image Rotation (90° / 180° / 270°)
  F8  Export Format Selector (PNG / JPEG / WebP)
  F9  Panel Preview before cutting
  F10 Keyboard Shortcuts
  F11 Dark / Light Theme Toggle
  F12 Auto-output to sibling output/ folder
  F13 Drag & Drop image file support (tkinterdnd2 optional)
  F14 Panel Padding / Margin Trim
  F15 Recent-Files History
  F16 Grid Templates (1×1 ~ 6×6 presets)
  F17 Custom NxM Grid
  F18 Image Flip (Horizontal / Vertical)
  F19 Grid Lock (prevent accidental edits)
  F20 Panel Number Toggle (show/hide indices)
  F21 Contact Sheet Export
  F22 Grid Opacity Control
  F23 Panel Size Display
  F24 Auto-Trim Whitespace
  F25 Quick Ratio Templates (16:9, 4:3, 3:2)
  F26 Cursor Hover Feedback (hand icon on grid lines)
  F27 Grid Line Style Customisation (solid / dashed / dotted / dash-dot)
  F28 Grid Line Color Picker
  F29 Keyboard Arrow Nudge (±1 px fine-tune)
  F30 Batch Progress Bar
  F31 Image Info Display (dimensions, file size, depth)
  F32 Mirror Grid Mode (symmetric line placement)
  F33 Grid Snap to Center / Thirds
  F34 Export with JSON Metadata Manifest
  F35 Quick File Navigation (first / prev / next / last)
"""

from __future__ import annotations

import json
import os
import tkinter as tk
from collections import deque
from pathlib import Path
from tkinter import colorchooser, filedialog, messagebox, simpledialog, ttk

import cv2
import numpy as np
from PIL import Image, ImageTk

# ─────────────────────────────────────────────────────────────────────
#  i18n  (zh-TW default)
# ─────────────────────────────────────────────────────────────────────

STRINGS: dict[str, dict[str, str]] = {
    "zh-TW": {
        "title":            "GridCutter — 面板切割工具 v4",
        "open_image":       "📂 開啟圖片",
        "open_folder":      "📁 開啟資料夾",
        "auto_detect":      "🔍 自動偵測",
        "clear_grid":       "✕ 清除格線",
        "add_h_line":       "＋ 水平線",
        "add_v_line":       "＋ 垂直線",
        "cut_save":         "✂ 切割儲存",
        "batch_cut":        "⚡ 批次切割",
        "settings":         "設定",
        "sensitivity":      "偵測靈敏度",
        "min_panel":        "最小面板 (px)",
        "zoom":             "縮放",
        "output":           "輸出",
        "naming_fmt":       "命名格式",
        "sequential":       "循序  001, 002 …",
        "rowcol":           "行列  r01_c01",
        "grid_info":        "格線資訊",
        "no_grid":          "尚未偵測到格線",
        "files":            "檔案",
        "hint":             "左鍵拖曳: 移動格線\n右鍵: 刪除格線\n點空白: 以模式新增",
        "mode_normal":      "一般",
        "mode_add_h":       "新增水平線",
        "mode_add_v":       "新增垂直線",
        "mode_label":       "模式：",
        "no_image_warn":    "請先開啟一張圖片。",
        "no_grid_warn":     "請先偵測或設定格線。",
        "no_files_warn":    "請先開啟資料夾。",
        "no_grid_batch":    "請先在一張圖片上偵測格線，\n再執行批次切割。",
        "load_error":       "無法讀取圖片：\n",
        "select_out_dir":   "選擇輸出資料夾",
        "done_title":       "完成",
        "done_msg":         "已儲存 {n} 個面板 → {dir}",
        "batch_done":       "批次完成：共儲存 {n} 個面板",
        "batch_skip":       "（{n} 個檔案略過）",
        "grid_size":        "格線：{r} 行 × {c} 欄\n→ {n} 個面板",
        "status_loaded":    "{name}  ·  {w} × {h} px",
        "status_saved":     "已儲存 {n} 個面板至 {dir}/",
        "init_hint":        "開啟圖片開始使用",
        "undo":             "↩ 復原",
        "redo":             "↪ 重做",
        "rotate_cw":        "🔄 旋轉 90°",
        "export_fmt":       "輸出格式",
        "preview":          "👁 面板預覽",
        "theme_toggle":     "🌗 主題",
        "padding":          "面板邊距 (px)",
        "recent_files":     "最近開啟",
        "no_recent":        "（無紀錄）",
        "rotate_done":      "已旋轉 {deg}°",
        "preview_title":    "面板預覽",
        "shortcuts_hint":   "快捷鍵：Ctrl+O 開圖 · Ctrl+Z 復原 · Ctrl+Y 重做\n"
                            "Ctrl+D 偵測 · R 旋轉 · Ctrl+S 切割儲存",
        "drag_drop_hint":   "拖曳圖片到視窗即可開啟",
        "grid_template":    "格線模板",
        "template_1x1":     "1×1（不切割）",
        "template_2x2":     "2×2",
        "template_3x3":     "3×3",
        "template_4x4":     "4×4",
        "template_5x5":     "5×5",
        "template_6x6":     "6×6",
        "custom_grid":      "自訂 N×M …",
        "custom_rows":      "列數 (rows)",
        "custom_cols":      "欄數 (cols)",
        "flip_h":           "↔ 水平翻轉",
        "flip_v":           "↕ 垂直翻轉",
        "grid_lock":        "🔒 鎖定格線",
        "grid_unlock":      "🔓 解鎖格線",
        "locked_warn":      "格線已鎖定，請先解鎖。",
        "show_numbers":     "顯示編號",
        "hide_numbers":     "隱藏編號",
        "contact_sheet":    "📋 合併總覽",
        "contact_done":     "已匯出總覽圖 → {path}",
        "grid_opacity":     "格線透明度",
        "show_panel_size":  "顯示面板尺寸",
        "auto_trim":        "✂ 自動裁邊",
        "trim_done":        "已裁除空白邊界 ({t}px 上 / {b}px 下 / {l}px 左 / {r}px 右)",
        "ratio_template":   "比例模板",
        "ratio_16_9":       "16:9 (3行)",
        "ratio_4_3":        "4:3 (3行)",
        "ratio_3_2":        "3:2 (3行)",
        # v4.0
        "line_style":       "格線樣式",
        "style_solid":      "實線",
        "style_dashed":     "虛線",
        "style_dotted":     "點線",
        "style_dashdot":    "點劃線",
        "line_width":       "格線寬度",
        "line_color_h":     "水平線顏色",
        "line_color_v":     "垂直線顏色",
        "nudge_hint":       "方向鍵微調格線 ±1px",
        "batch_progress":   "批次進度",
        "image_info":       "圖片資訊",
        "img_info_fmt":     "{w}×{h} px · {depth} · {size}",
        "mirror_mode":      "鏡像模式",
        "mirror_on":        "🪞 鏡像 ON",
        "mirror_off":       "🪞 鏡像 OFF",
        "snap_center":      "吸附中心/三分線",
        "snap_on":          "📐 吸附 ON",
        "snap_off":         "📐 吸附 OFF",
        "export_metadata":  "匯出 JSON 中繼資料",
        "metadata_done":    "已匯出中繼資料 → {path}",
        "nav_first":        "⏮ 首張",
        "nav_prev":         "◀ 上一張",
        "nav_next":         "▶ 下一張",
        "nav_last":         "⏭ 末張",
    },
    "en": {
        "title":            "GridCutter — Panel Splitter v4",
        "open_image":       "📂 Open Image",
        "open_folder":      "📁 Open Folder",
        "auto_detect":      "🔍 Auto-Detect",
        "clear_grid":       "✕ Clear Grid",
        "add_h_line":       "＋ H-Line",
        "add_v_line":       "＋ V-Line",
        "cut_save":         "✂ Cut & Save",
        "batch_cut":        "⚡ Batch Cut",
        "settings":         "SETTINGS",
        "sensitivity":      "Detection Sensitivity",
        "min_panel":        "Min Panel Size (px)",
        "zoom":             "Zoom",
        "output":           "OUTPUT",
        "naming_fmt":       "Naming Format",
        "sequential":       "Sequential  001, 002 …",
        "rowcol":           "Row_Col  r01_c01",
        "grid_info":        "GRID INFO",
        "no_grid":          "No grid detected",
        "files":            "FILES",
        "hint":             "Left-drag: move line\nRight-click: remove\nClick empty: add by mode",
        "mode_normal":      "Normal",
        "mode_add_h":       "Add H-Line",
        "mode_add_v":       "Add V-Line",
        "mode_label":       "Mode: ",
        "no_image_warn":    "Open an image first.",
        "no_grid_warn":     "Detect or set a grid before cutting.",
        "no_files_warn":    "Open a folder first.",
        "no_grid_batch":    "Detect grid on one image first,\nthen run Batch Cut.",
        "load_error":       "Cannot read image:\n",
        "select_out_dir":   "Select output directory",
        "done_title":       "Done",
        "done_msg":         "Saved {n} panels → {dir}",
        "batch_done":       "Batch done: {n} panels saved",
        "batch_skip":       " ({n} files skipped)",
        "grid_size":        "Grid: {r} rows × {c} cols\n→ {n} panels",
        "status_loaded":    "{name}  ·  {w} × {h} px",
        "status_saved":     "Saved {n} panels to {dir}/",
        "init_hint":        "Open an image to begin",
        "undo":             "↩ Undo",
        "redo":             "↪ Redo",
        "rotate_cw":        "🔄 Rotate 90°",
        "export_fmt":       "Export Format",
        "preview":          "👁 Preview",
        "theme_toggle":     "🌗 Theme",
        "padding":          "Panel Padding (px)",
        "recent_files":     "RECENT FILES",
        "no_recent":        "(none)",
        "rotate_done":      "Rotated {deg}°",
        "preview_title":    "Panel Preview",
        "shortcuts_hint":   "Shortcuts: Ctrl+O open · Ctrl+Z undo · Ctrl+Y redo\n"
                            "Ctrl+D detect · R rotate · Ctrl+S cut",
        "drag_drop_hint":   "Drag-and-drop image here to open",
        "grid_template":    "Grid Template",
        "template_1x1":     "1×1 (no cut)",
        "template_2x2":     "2×2",
        "template_3x3":     "3×3",
        "template_4x4":     "4×4",
        "template_5x5":     "5×5",
        "template_6x6":     "6×6",
        "custom_grid":      "Custom N×M …",
        "custom_rows":       "Rows",
        "custom_cols":       "Cols",
        "flip_h":           "↔ Flip H",
        "flip_v":           "↕ Flip V",
        "grid_lock":        "🔒 Lock Grid",
        "grid_unlock":      "🔓 Unlock Grid",
        "locked_warn":      "Grid is locked. Unlock first.",
        "show_numbers":     "Show Numbers",
        "hide_numbers":     "Hide Numbers",
        "contact_sheet":    "📋 Contact Sheet",
        "contact_done":     "Contact sheet saved → {path}",
        "grid_opacity":     "Grid Opacity",
        "show_panel_size":  "Show Panel Size",
        "auto_trim":        "✂ Auto-Trim",
        "trim_done":        "Trimmed whitespace ({t}px top / {b}px bottom / {l}px left / {r}px right)",
        "ratio_template":   "Ratio Template",
        "ratio_16_9":       "16:9 (3 rows)",
        "ratio_4_3":        "4:3 (3 rows)",
        "ratio_3_2":        "3:2 (3 rows)",
        # v4.0
        "line_style":       "Line Style",
        "style_solid":      "Solid",
        "style_dashed":     "Dashed",
        "style_dotted":     "Dotted",
        "style_dashdot":    "Dash-Dot",
        "line_width":       "Line Width",
        "line_color_h":     "H-Line Color",
        "line_color_v":     "V-Line Color",
        "nudge_hint":       "Arrow keys nudge line ±1px",
        "batch_progress":   "Batch Progress",
        "image_info":       "Image Info",
        "img_info_fmt":     "{w}×{h} px · {depth} · {size}",
        "mirror_mode":      "Mirror Mode",
        "mirror_on":        "🪞 Mirror ON",
        "mirror_off":       "🪞 Mirror OFF",
        "snap_center":      "Snap to Center/Thirds",
        "snap_on":          "📐 Snap ON",
        "snap_off":         "📐 Snap OFF",
        "export_metadata":  "Export JSON Metadata",
        "metadata_done":    "Metadata saved → {path}",
        "nav_first":        "⏮ First",
        "nav_prev":         "◀ Prev",
        "nav_next":         "▶ Next",
        "nav_last":         "⏭ Last",
    },
}

LANG = "zh-TW"


def t(key: str, **kwargs: object) -> str:
    """Translate key to current language, with optional format kwargs."""
    text = STRINGS.get(LANG, STRINGS["en"]).get(key, STRINGS["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


# ─────────────────────────────────────────────────────────────────────
#  Recent files persistence
# ─────────────────────────────────────────────────────────────────────

RECENT_FILE = Path.home() / ".gridcutter_recent.json"
MAX_RECENT = 8


def load_recent() -> list[str]:
    """Load recent file list from disk."""
    if not RECENT_FILE.exists():
        return []
    try:
        data = json.loads(RECENT_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [p for p in data if isinstance(p, str)]
    except (json.JSONDecodeError, OSError):
        pass
    return []


def save_recent(paths: list[str]) -> None:
    """Persist recent file list (max MAX_RECENT)."""
    try:
        RECENT_FILE.write_text(
            json.dumps(paths[:MAX_RECENT], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        pass


def add_recent(path: str, recent: list[str]) -> list[str]:
    """Return a new list with path at the front, deduped, capped."""
    new = [path] + [p for p in recent if p != path]
    return new[:MAX_RECENT]


# ─────────────────────────────────────────────────────────────────────
#  Detection engine
# ─────────────────────────────────────────────────────────────────────

class GridDetector:
    """
    Robust grid line detection for comic panels and storyboards.

    Algorithm
    ---------
    1. Convert to grayscale; threshold at 80 to create dark-pixel mask.
    2. Compute row/column projection profiles (fraction of dark pixels).
    3. Find contiguous bands where profile >= threshold (default 0.95).
    4. Merge bands closer than min_gap; take band centre as line position.
    5. Include image boundaries (0, W-1 / H-1).
    6. Post-process: repeatedly remove the smallest segment if < min_panel.
    """

    DARK_CUTOFF = 80
    COVERAGE = 0.95

    def detect(
        self,
        img_bgr: np.ndarray,
        min_gap: int = 50,
        min_panel: int = 100,
    ) -> tuple[list[int], list[int]]:
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        dark = (gray < self.DARK_CUTOFF).astype(np.float32)

        row_profile = dark.sum(axis=1) / w
        col_profile = dark.sum(axis=0) / h

        h_raw = sorted({0, *self._find_centers(row_profile, min_gap), h - 1})
        v_raw = sorted({0, *self._find_centers(col_profile, min_gap), w - 1})

        return (self._remove_tiny(h_raw, min_panel),
                self._remove_tiny(v_raw, min_panel))

    def _find_centers(self, profile: np.ndarray, min_gap: int) -> list[int]:
        above = profile >= self.COVERAGE
        centers: list[int] = []
        in_band = False
        start = 0
        for i, flag in enumerate(above):
            if flag and not in_band:
                in_band, start = True, i
            elif not flag and in_band:
                in_band = False
                centers.append((start + i) // 2)
        if in_band:
            centers.append((start + len(above)) // 2)

        merged: list[int] = []
        for c in centers:
            if not merged or c - merged[-1] >= min_gap:
                merged.append(c)
            else:
                merged[-1] = (merged[-1] + c) // 2
        return merged

    @staticmethod
    def _remove_tiny(lines: list[int], min_size: int) -> list[int]:
        result = list(lines)
        while len(result) > 2:
            sizes = [result[i + 1] - result[i] for i in range(len(result) - 1)]
            mi = min(range(len(sizes)), key=lambda j: sizes[j])
            if sizes[mi] >= min_size:
                break
            if mi == 0:
                result.pop(1)
            elif mi == len(sizes) - 1:
                result.pop(-2)
            else:
                left = sizes[mi - 1]
                right = sizes[mi + 1]
                result.pop(mi if left <= right else mi + 1)
        return result


# ─────────────────────────────────────────────────────────────────────
#  Theme system
# ─────────────────────────────────────────────────────────────────────

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg":      "#1e1e2e",
        "sidebar": "#181825",
        "surface": "#313244",
        "text":    "#cdd6f4",
        "sub":     "#6c7086",
        "blue":    "#89b4fa",
        "red":     "#f38ba8",
        "cyan":    "#89dceb",
        "green":   "#a6e3a1",
        "yellow":  "#f9e2af",
        "border":  "#45475a",
        "canvas":  "#11111b",
    },
    "light": {
        "bg":      "#eff1f5",
        "sidebar": "#e6e9ef",
        "surface": "#ccd0da",
        "text":    "#4c4f69",
        "sub":     "#6c6f85",
        "blue":    "#1e66f5",
        "red":     "#d20f39",
        "cyan":    "#179299",
        "green":   "#40a02b",
        "yellow":  "#df8e1d",
        "border":  "#9ca0b0",
        "canvas":  "#dce0e8",
    },
}

# ─────────────────────────────────────────────────────────────────────
#  Supported image extensions
# ─────────────────────────────────────────────────────────────────────

IMAGE_EXTS = frozenset({".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"})

# ─────────────────────────────────────────────────────────────────────
#  Interaction modes
# ─────────────────────────────────────────────────────────────────────

MODE_NORMAL = "normal"
MODE_ADD_H = "add_h"
MODE_ADD_V = "add_v"

# ─────────────────────────────────────────────────────────────────────
#  Grid line style presets  (F27)
# ─────────────────────────────────────────────────────────────────────

LINE_STYLES: dict[str, tuple[int, ...] | str] = {
    "style_solid":   "",          # no dash → solid
    "style_dashed":  (8, 3),
    "style_dotted":  (2, 3),
    "style_dashdot": (8, 3, 2, 3),
}

# ─────────────────────────────────────────────────────────────────────
#  Grid template presets  (F16)
# ─────────────────────────────────────────────────────────────────────

GRID_TEMPLATES: dict[str, tuple[int, int]] = {
    "template_1x1": (1, 1),
    "template_2x2": (2, 2),
    "template_3x3": (3, 3),
    "template_4x4": (4, 4),
    "template_5x5": (5, 5),
    "template_6x6": (6, 6),
}

# ─────────────────────────────────────────────────────────────────────
#  Quick ratio templates  (F25)
# ─────────────────────────────────────────────────────────────────────

RATIO_TEMPLATES: dict[str, tuple[int, int, int]] = {
    # (rows, w_parts, h_parts)  — cols calculated from image aspect vs ratio
    "ratio_16_9": (3, 16, 9),
    "ratio_4_3":  (3, 4, 3),
    "ratio_3_2":  (3, 3, 2),
}


# ─────────────────────────────────────────────────────────────────────
#  Main application
# ─────────────────────────────────────────────────────────────────────

class GridCutterApp:

    UNDO_LIMIT = 50

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(t("title"))
        self.root.geometry("1200x780")
        self.root.minsize(900, 600)

        # ── State ──
        self.img_cv: np.ndarray | None = None
        self.img_pil: Image.Image | None = None
        self.current_path: str | None = None
        self.file_paths: list[str] = []

        self.h_lines: list[int] = []
        self.v_lines: list[int] = []

        self.scale: float = 1.0
        self.drag_info: tuple[str, int] | None = None
        self.mode: str = MODE_NORMAL
        self.rotation_deg: int = 0

        self.detector = GridDetector()
        self._tk_img: ImageTk.PhotoImage | None = None

        # Undo / Redo stacks (F6)
        self._undo_stack: deque[tuple[list[int], list[int]]] = deque(
            maxlen=self.UNDO_LIMIT)
        self._redo_stack: deque[tuple[list[int], list[int]]] = deque(
            maxlen=self.UNDO_LIMIT)

        # Recent files (F15)
        self._recent: list[str] = load_recent()

        # Theme (F11)
        self._theme_name = "dark"
        self.C: dict[str, str] = dict(THEMES["dark"])

        # v3.0 state
        self._grid_locked: bool = False        # F19
        self._show_numbers: bool = True        # F20
        self._grid_opacity: float = 1.0        # F22
        self._show_panel_size: bool = False    # F23

        # v4.0 state
        self._line_style: str = "style_dashed"   # F27
        self._line_width: int = 2                 # F27
        self._color_h: str = ""                   # F28 (empty = theme)
        self._color_v: str = ""                   # F28 (empty = theme)
        self._mirror_mode: bool = False           # F32
        self._snap_enabled: bool = False          # F33
        self._last_hit: tuple[str, int] | None = None  # F29 (arrow nudge)

        self.root.configure(bg=self.C["bg"])
        self._apply_style()
        self._build_ui()
        self._bind_shortcuts()

    # ── Undo / Redo helpers (F6) ──────────────────────────────────────

    def _push_undo(self) -> None:
        self._undo_stack.append((list(self.h_lines), list(self.v_lines)))
        self._redo_stack.clear()

    def _undo(self, _event: object = None) -> None:
        if not self._undo_stack:
            return
        self._redo_stack.append((list(self.h_lines), list(self.v_lines)))
        h, v = self._undo_stack.pop()
        self.h_lines, self.v_lines = list(h), list(v)
        self._update_grid_info()
        self._render()

    def _redo(self, _event: object = None) -> None:
        if not self._redo_stack:
            return
        self._undo_stack.append((list(self.h_lines), list(self.v_lines)))
        h, v = self._redo_stack.pop()
        self.h_lines, self.v_lines = list(h), list(v)
        self._update_grid_info()
        self._render()

    # ── Keyboard shortcuts (F10) ──────────────────────────────────────

    def _bind_shortcuts(self) -> None:
        bind = self.root.bind
        bind("<Control-o>", lambda _: self._open_image())
        bind("<Control-O>", lambda _: self._open_image())
        bind("<Control-z>", self._undo)
        bind("<Control-Z>", self._undo)
        bind("<Control-y>", self._redo)
        bind("<Control-Y>", self._redo)
        bind("<Control-d>", lambda _: self._detect())
        bind("<Control-D>", lambda _: self._detect())
        bind("<Control-s>", lambda _: self._cut_and_save())
        bind("<Control-S>", lambda _: self._cut_and_save())
        bind("<r>", lambda _: self._rotate_cw())
        bind("<R>", lambda _: self._rotate_cw())
        bind("<Escape>", lambda _: self._set_mode(MODE_NORMAL))
        bind("<Control-t>", lambda _: self._toggle_theme())
        bind("<Control-T>", lambda _: self._toggle_theme())
        bind("<Control-l>", lambda _: self._toggle_grid_lock())
        bind("<Control-L>", lambda _: self._toggle_grid_lock())
        bind("<Control-n>", lambda _: self._toggle_numbers())
        bind("<Control-N>", lambda _: self._toggle_numbers())
        # v4.0 shortcuts
        bind("<Left>", lambda _: self._nudge_line(-1))
        bind("<Right>", lambda _: self._nudge_line(1))
        bind("<Up>", lambda _: self._nudge_line(-1))
        bind("<Down>", lambda _: self._nudge_line(1))
        bind("<m>", lambda _: self._toggle_mirror())
        bind("<M>", lambda _: self._toggle_mirror())
        bind("<g>", lambda _: self._toggle_snap())
        bind("<G>", lambda _: self._toggle_snap())

    # ── Tk style ──────────────────────────────────────────────────────

    def _apply_style(self) -> None:
        C = self.C
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame", background=C["bg"])
        s.configure("TLabel", background=C["bg"], foreground=C["text"],
                    font=("Segoe UI", 10))
        s.configure("TButton", background=C["surface"], foreground=C["text"],
                    font=("Segoe UI", 10), padding=5, relief="flat")
        s.map("TButton", background=[("active", C["border"])])
        s.configure("Accent.TButton", background=C["blue"], foreground=C["bg"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("Accent.TButton", background=[("active", "#74c7ec")])
        s.configure("Red.TButton", background=C["red"], foreground=C["bg"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("Red.TButton", background=[("active", "#eba0ac")])
        s.configure("HLine.TButton", background=C["surface"],
                    foreground=C["red"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("HLine.TButton", background=[("active", C["border"]),
                                           ("pressed", C["red"])])
        s.configure("ActiveH.TButton", background=C["red"],
                    foreground=C["bg"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("ActiveH.TButton", background=[("active", C["red"])])
        s.configure("VLine.TButton", background=C["surface"],
                    foreground=C["cyan"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("VLine.TButton", background=[("active", C["border"]),
                                           ("pressed", C["cyan"])])
        s.configure("ActiveV.TButton", background=C["cyan"],
                    foreground=C["bg"],
                    font=("Segoe UI", 10, "bold"), padding=5)
        s.map("ActiveV.TButton", background=[("active", C["cyan"])])
        s.configure("TRadiobutton", background=C["sidebar"],
                    foreground=C["text"], font=("Segoe UI", 9))
        s.configure("TScale", background=C["bg"])

    # ── Theme toggle (F11) ────────────────────────────────────────────

    def _toggle_theme(self) -> None:
        self._theme_name = "light" if self._theme_name == "dark" else "dark"
        self.C = dict(THEMES[self._theme_name])
        self.root.configure(bg=self.C["bg"])
        self._apply_style()
        for child in self.root.winfo_children():
            child.destroy()
        self._build_ui()
        if self.img_cv is not None:
            self._render()

    # ── UI construction ───────────────────────────────────────────────

    def _build_ui(self) -> None:
        C = self.C

        # ── Toolbar ──────────────────────────────────────────────────
        bar = tk.Frame(self.root, bg=C["surface"], height=50)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        def tb(text: str, cmd: object,
               style: str = "TButton") -> ttk.Button:
            b = ttk.Button(bar, text=text, command=cmd, style=style)
            b.pack(side=tk.LEFT, padx=3, pady=8)
            return b

        def divider() -> None:
            tk.Frame(bar, bg=C["border"], width=1).pack(
                side=tk.LEFT, fill=tk.Y, pady=8, padx=4)

        tb(t("open_image"), self._open_image)
        tb(t("open_folder"), self._open_folder)
        divider()
        tb(t("auto_detect"), self._detect, "Accent.TButton")
        tb(t("clear_grid"), self._clear_grid)
        divider()
        self._btn_add_h = tb(t("add_h_line"), self._toggle_add_h,
                             "HLine.TButton")
        self._btn_add_v = tb(t("add_v_line"), self._toggle_add_v,
                             "VLine.TButton")
        divider()
        tb(t("undo"), self._undo)
        tb(t("redo"), self._redo)
        divider()
        tb(t("rotate_cw"), self._rotate_cw)
        tb(t("preview"), self._show_preview)
        divider()
        tb(t("cut_save"), self._cut_and_save, "Red.TButton")
        tb(t("batch_cut"), self._batch_cut, "Red.TButton")
        divider()
        tb(t("flip_h"), self._flip_h)
        tb(t("flip_v"), self._flip_v)
        divider()
        self._btn_lock = tb(t("grid_lock"), self._toggle_grid_lock)
        self._btn_numbers = tb(
            t("hide_numbers") if self._show_numbers
            else t("show_numbers"), self._toggle_numbers)
        divider()
        tb(t("contact_sheet"), self._export_contact_sheet)
        tb(t("auto_trim"), self._auto_trim)
        divider()
        self._btn_mirror = tb(t("mirror_off"), self._toggle_mirror)
        self._btn_snap = tb(t("snap_off"), self._toggle_snap)
        divider()
        tb(t("theme_toggle"), self._toggle_theme)

        # Mode indicator
        self.mode_var = tk.StringVar(value=t("mode_normal"))
        tk.Label(bar, textvariable=self.mode_var, bg=C["surface"],
                 fg=C["yellow"], font=("Segoe UI", 9, "bold")).pack(
                     side=tk.LEFT, padx=8)

        # Status (right)
        self.info_var = tk.StringVar(value=t("init_hint"))
        tk.Label(bar, textvariable=self.info_var, bg=C["surface"],
                 fg=C["sub"], font=("Segoe UI", 9)).pack(
                     side=tk.RIGHT, padx=12)

        # ── Body ─────────────────────────────────────────────────────
        paned = tk.PanedWindow(self.root, orient=tk.HORIZONTAL,
                               sashwidth=4, bg=C["border"])
        paned.pack(fill=tk.BOTH, expand=True)

        sidebar = tk.Frame(paned, bg=C["sidebar"], width=230)
        sidebar.pack_propagate(False)
        paned.add(sidebar, minsize=180)

        canvas_container = tk.Frame(paned, bg=C["surface"])
        paned.add(canvas_container, minsize=500)

        self._build_sidebar(sidebar)
        self._build_canvas(canvas_container)

    # ── Sidebar ───────────────────────────────────────────────────────

    def _lbl(self, parent: tk.Widget, key: str,
             size: int = 10, fg: str | None = None,
             bold: bool = False) -> None:
        C = self.C
        font = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
        tk.Label(parent, text=t(key), bg=C["sidebar"],
                 fg=fg or C["text"], font=font).pack(
                     anchor=tk.W, padx=12, pady=(6, 1))

    def _sep(self, parent: tk.Widget) -> None:
        tk.Frame(parent, bg=self.C["border"], height=1).pack(
            fill=tk.X, padx=8, pady=5)

    def _slider_row(self, parent: tk.Widget, var: tk.Variable,
                    frm: float, to: float,
                    cmd: object = None) -> tk.Frame:
        C = self.C
        row = tk.Frame(parent, bg=C["sidebar"])
        row.pack(fill=tk.X, padx=12)
        ttk.Scale(row, from_=frm, to=to, variable=var,
                  orient=tk.HORIZONTAL, command=cmd).pack(
                      side=tk.LEFT, fill=tk.X, expand=True)
        return row

    def _build_sidebar(self, sb: tk.Frame) -> None:
        C = self.C

        # ── Settings ──
        tk.Label(sb, text=t("settings"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(10, 2))

        self._lbl(sb, "min_panel")
        self.gap_var = tk.IntVar(value=100)
        row = self._slider_row(sb, self.gap_var, 10, 400)
        self.gap_lbl = tk.Label(row, text="100px", bg=C["sidebar"],
                                fg=C["blue"], font=("Segoe UI", 9), width=6)
        self.gap_lbl.pack(side=tk.LEFT)
        self.gap_var.trace_add(
            "write",
            lambda *_: self.gap_lbl.config(text=f"{self.gap_var.get()}px"))

        self._lbl(sb, "zoom")
        self.zoom_var = tk.DoubleVar(value=1.0)
        zrow = self._slider_row(sb, self.zoom_var, 0.1, 3.0,
                                cmd=self._on_zoom)
        self.zoom_lbl = tk.Label(zrow, text="100%", bg=C["sidebar"],
                                 fg=C["blue"], font=("Segoe UI", 9), width=6)
        self.zoom_lbl.pack(side=tk.LEFT)

        # Panel padding (F14)
        self._lbl(sb, "padding")
        self.padding_var = tk.IntVar(value=0)
        pad_row = self._slider_row(sb, self.padding_var, 0, 50)
        self.pad_lbl = tk.Label(pad_row, text="0px", bg=C["sidebar"],
                                fg=C["blue"], font=("Segoe UI", 9), width=6)
        self.pad_lbl.pack(side=tk.LEFT)
        self.padding_var.trace_add(
            "write",
            lambda *_: self.pad_lbl.config(
                text=f"{self.padding_var.get()}px"))

        self._sep(sb)

        # ── Grid Templates (F16) ──
        tk.Label(sb, text=t("grid_template"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        tpl_values = [k for k in GRID_TEMPLATES]
        self._tpl_combo_var = tk.StringVar()
        self._tpl_combo = ttk.Combobox(
            sb, textvariable=self._tpl_combo_var, values=tpl_values,
            state="readonly", width=14)
        self._tpl_combo.pack(anchor=tk.W, padx=12, pady=2)
        self._tpl_combo.bind("<<ComboboxSelected>>",
                             self._on_template_select)
        ttk.Button(sb, text=t("custom_grid"), command=self._custom_grid,
                   style="TButton").pack(anchor=tk.W, padx=12, pady=2)

        # ── Quick Ratio Templates (F25) ──
        tk.Label(sb, text=t("ratio_template"), bg=C["sidebar"],
                 fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(6, 2))
        ratio_values = [k for k in RATIO_TEMPLATES]
        self._ratio_combo_var = tk.StringVar()
        self._ratio_combo = ttk.Combobox(
            sb, textvariable=self._ratio_combo_var, values=ratio_values,
            state="readonly", width=14)
        self._ratio_combo.pack(anchor=tk.W, padx=12, pady=2)
        self._ratio_combo.bind("<<ComboboxSelected>>",
                               self._on_ratio_select)

        # ── Grid Opacity (F22) ──
        self._lbl(sb, "grid_opacity")
        self._opacity_var = tk.DoubleVar(value=self._grid_opacity)
        orow = self._slider_row(sb, self._opacity_var, 0.1, 1.0,
                                cmd=self._on_opacity)
        self._opacity_lbl = tk.Label(
            orow, text="100%", bg=C["sidebar"], fg=C["blue"],
            font=("Segoe UI", 9), width=6)
        self._opacity_lbl.pack(side=tk.LEFT)

        # ── Panel Size Display (F23) ──
        self._panel_size_var = tk.BooleanVar(value=self._show_panel_size)
        tk.Checkbutton(
            sb, text=t("show_panel_size"),
            variable=self._panel_size_var,
            bg=C["sidebar"], fg=C["text"],
            selectcolor=C["surface"],
            activebackground=C["sidebar"],
            activeforeground=C["text"],
            command=self._toggle_panel_size,
        ).pack(anchor=tk.W, padx=12, pady=2)

        self._sep(sb)

        # ── Grid Line Style (F27) ──
        tk.Label(sb, text=t("line_style"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        style_values = list(LINE_STYLES.keys())
        self._line_style_var = tk.StringVar(value=self._line_style)
        self._style_combo = ttk.Combobox(
            sb, textvariable=self._line_style_var, values=style_values,
            state="readonly", width=14)
        self._style_combo.pack(anchor=tk.W, padx=12, pady=2)
        self._style_combo.bind("<<ComboboxSelected>>",
                               self._on_line_style_change)

        # Line Width (F27)
        self._lbl(sb, "line_width")
        self._line_width_var = tk.IntVar(value=self._line_width)
        lw_row = self._slider_row(sb, self._line_width_var, 1, 5,
                                  cmd=self._on_line_width_change)
        self._lw_lbl = tk.Label(lw_row, text=f"{self._line_width}px",
                                bg=C["sidebar"], fg=C["blue"],
                                font=("Segoe UI", 9), width=6)
        self._lw_lbl.pack(side=tk.LEFT)

        # Line Color (F28)
        color_row = tk.Frame(sb, bg=C["sidebar"])
        color_row.pack(fill=tk.X, padx=12, pady=2)
        self._btn_color_h = tk.Button(
            color_row, text=t("line_color_h"), bg=C["red"], fg="#ffffff",
            font=("Segoe UI", 8), relief="flat", padx=4,
            command=self._pick_color_h)
        self._btn_color_h.pack(side=tk.LEFT, padx=(0, 4))
        self._btn_color_v = tk.Button(
            color_row, text=t("line_color_v"), bg=C["cyan"], fg="#000000",
            font=("Segoe UI", 8), relief="flat", padx=4,
            command=self._pick_color_v)
        self._btn_color_v.pack(side=tk.LEFT)

        self._sep(sb)

        # ── Output ──
        tk.Label(sb, text=t("output"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        self._lbl(sb, "naming_fmt")
        self.naming_var = tk.StringVar(value="sequential")
        ttk.Radiobutton(sb, text=t("sequential"), variable=self.naming_var,
                        value="sequential").pack(anchor=tk.W, padx=18)
        ttk.Radiobutton(sb, text=t("rowcol"), variable=self.naming_var,
                        value="rowcol").pack(anchor=tk.W, padx=18)

        # Export format (F8)
        self._lbl(sb, "export_fmt")
        self.export_fmt_var = tk.StringVar(value="png")
        for fmt_label, fmt_val in [("PNG", "png"), ("JPEG", "jpeg"),
                                   ("WebP", "webp")]:
            ttk.Radiobutton(sb, text=fmt_label,
                            variable=self.export_fmt_var,
                            value=fmt_val).pack(anchor=tk.W, padx=18)

        self._sep(sb)

        # ── Grid info ──
        tk.Label(sb, text=t("grid_info"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        self.grid_info_var = tk.StringVar(value=t("no_grid"))
        tk.Label(sb, textvariable=self.grid_info_var, bg=C["sidebar"],
                 fg=C["green"], font=("Segoe UI", 10), justify=tk.LEFT,
                 wraplength=200).pack(anchor=tk.W, padx=12)

        self._sep(sb)

        # ── Image Info (F31) ──
        tk.Label(sb, text=t("image_info"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        self._img_info_var = tk.StringVar(value="—")
        tk.Label(sb, textvariable=self._img_info_var, bg=C["sidebar"],
                 fg=C["text"], font=("Segoe UI", 9), justify=tk.LEFT,
                 wraplength=200).pack(anchor=tk.W, padx=12)

        self._sep(sb)

        # ── Hints (F10) ──
        tk.Label(sb, text=t("shortcuts_hint"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 8), justify=tk.LEFT).pack(
                     anchor=tk.W, padx=12)

        self._sep(sb)

        # ── Recent Files (F15) ──
        tk.Label(sb, text=t("recent_files"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        self._recent_frame = tk.Frame(sb, bg=C["sidebar"])
        self._recent_frame.pack(fill=tk.X, padx=12)
        self._refresh_recent_ui()

        self._sep(sb)

        # ── File list ──
        tk.Label(sb, text=t("files"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))

        # Navigation buttons (F35)
        nav_row = tk.Frame(sb, bg=C["sidebar"])
        nav_row.pack(fill=tk.X, padx=8, pady=2)
        for nav_key, nav_cmd in [
            ("nav_first", self._nav_first),
            ("nav_prev", self._nav_prev),
            ("nav_next", self._nav_next),
            ("nav_last", self._nav_last),
        ]:
            tk.Button(nav_row, text=t(nav_key), bg=C["surface"],
                      fg=C["text"], font=("Segoe UI", 7), relief="flat",
                      padx=2, command=nav_cmd).pack(
                          side=tk.LEFT, padx=1)

        lf = tk.Frame(sb, bg=C["sidebar"])
        lf.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 6))
        vscr = ttk.Scrollbar(lf)
        vscr.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox = tk.Listbox(
            lf, bg=C["canvas"], fg=C["text"],
            selectbackground=C["border"],
            font=("Segoe UI", 9), yscrollcommand=vscr.set,
            borderwidth=0, highlightthickness=0, activestyle="none")
        self.file_listbox.pack(fill=tk.BOTH, expand=True)
        vscr.config(command=self.file_listbox.yview)
        self.file_listbox.bind("<<ListboxSelect>>", self._on_file_select)

    def _refresh_recent_ui(self) -> None:
        C = self.C
        for w in self._recent_frame.winfo_children():
            w.destroy()
        if not self._recent:
            tk.Label(self._recent_frame, text=t("no_recent"),
                     bg=C["sidebar"], fg=C["sub"],
                     font=("Segoe UI", 8)).pack(anchor=tk.W)
            return
        for fpath in self._recent:
            name = Path(fpath).name
            lbl = tk.Label(self._recent_frame, text=f"· {name}",
                           bg=C["sidebar"], fg=C["blue"],
                           font=("Segoe UI", 8), cursor="hand2")
            lbl.pack(anchor=tk.W)
            lbl.bind("<Button-1>",
                     lambda _e, p=fpath: self._open_recent(p))

    def _open_recent(self, path: str) -> None:
        if Path(path).exists():
            self.file_paths = [path]
            self.file_listbox.delete(0, tk.END)
            self.file_listbox.insert(tk.END, Path(path).name)
            self._load_image(path)
        else:
            self._recent = [p for p in self._recent if p != path]
            save_recent(self._recent)
            self._refresh_recent_ui()

    # ── Canvas ────────────────────────────────────────────────────────

    def _build_canvas(self, parent: tk.Widget) -> None:
        C = self.C
        self.canvas = tk.Canvas(parent, bg=C["canvas"], cursor="crosshair",
                                highlightthickness=0)
        hbar = ttk.Scrollbar(parent, orient=tk.HORIZONTAL,
                             command=self.canvas.xview)
        vbar = ttk.Scrollbar(parent, orient=tk.VERTICAL,
                             command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=hbar.set,
                              yscrollcommand=vbar.set)
        hbar.pack(side=tk.BOTTOM, fill=tk.X)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(fill=tk.BOTH, expand=True)

        self.canvas.bind("<ButtonPress-1>", self._canvas_press)
        self.canvas.bind("<B1-Motion>", self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self._canvas_release)
        self.canvas.bind("<ButtonPress-3>", self._canvas_right)
        self.canvas.bind("<MouseWheel>", self._mousewheel)
        self.canvas.bind("<Motion>", self._canvas_motion)        # F26
        self.canvas.bind("<Configure>", lambda _: self._fit_to_canvas())

        # Drag-and-drop (F13)
        self._setup_dnd()

    def _setup_dnd(self) -> None:
        """Register drag-and-drop via tkinterdnd2 if available."""
        try:
            # tkinterdnd2 monkey-patches Tk widgets
            self.canvas.drop_target_register(  # type: ignore[attr-defined]
                "DND_Files")
            self.canvas.dnd_bind(  # type: ignore[attr-defined]
                "<<Drop>>", self._on_dnd_drop)
        except (AttributeError, tk.TclError):
            pass

    def _on_dnd_drop(self, event: object) -> None:
        data = getattr(event, "data", "")
        if not data:
            return
        path = data.strip().strip("{}")
        if Path(path).suffix.lower() in IMAGE_EXTS and Path(path).exists():
            self.file_paths = [path]
            self.file_listbox.delete(0, tk.END)
            self.file_listbox.insert(tk.END, Path(path).name)
            self._load_image(path)

    # ── File handling ─────────────────────────────────────────────────

    def _open_image(self) -> None:
        path = filedialog.askopenfilename(
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.bmp *.tiff *.webp"),
                ("All files", "*.*"),
            ])
        if not path:
            return
        self.file_paths = [path]
        self.file_listbox.delete(0, tk.END)
        self.file_listbox.insert(tk.END, Path(path).name)
        self._load_image(path)

    def _open_folder(self) -> None:
        folder = filedialog.askdirectory()
        if not folder:
            return
        self.file_paths = sorted(
            str(p) for p in Path(folder).iterdir()
            if p.suffix.lower() in IMAGE_EXTS)
        self.file_listbox.delete(0, tk.END)
        for p in self.file_paths:
            self.file_listbox.insert(tk.END, Path(p).name)
        if self.file_paths:
            self.file_listbox.selection_set(0)
            self._load_image(self.file_paths[0])

    def _on_file_select(self, _event: object = None) -> None:
        sel = self.file_listbox.curselection()
        if sel:
            self._load_image(self.file_paths[sel[0]])

    def _load_image(self, path: str) -> None:
        img = cv2.imread(path)
        if img is None:
            messagebox.showerror("Error", t("load_error") + path)
            return
        self.current_path = path
        self.img_cv = img
        self.img_pil = Image.open(path)
        self.h_lines = []
        self.v_lines = []
        self.rotation_deg = 0
        self._undo_stack.clear()
        self._redo_stack.clear()
        h, w = img.shape[:2]
        self.info_var.set(
            t("status_loaded", name=Path(path).name, w=w, h=h))
        self._update_grid_info()
        self._set_mode(MODE_NORMAL)
        self._fit_to_canvas()

        # Update recent files (F15)
        self._recent = add_recent(path, self._recent)
        save_recent(self._recent)
        self._refresh_recent_ui()

        # F31: Update image info display
        self._update_image_info()

    # ── Image rotation (F7) ───────────────────────────────────────────

    def _rotate_cw(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return

        self._push_undo()
        self.rotation_deg = (self.rotation_deg + 90) % 360

        self.img_cv = cv2.rotate(self.img_cv, cv2.ROTATE_90_CLOCKWISE)
        self.img_pil = self.img_pil.transpose(
            Image.Transpose.ROTATE_270)

        # Transform grid lines: h->v, v->h(mirrored)
        h_img = self.img_cv.shape[0]
        old_h, old_v = self.h_lines, self.v_lines
        self.v_lines = sorted(old_h)
        self.h_lines = sorted(h_img - x for x in old_v)

        self._update_grid_info()
        self.info_var.set(t("rotate_done", deg=self.rotation_deg))
        self._fit_to_canvas()

    # ── Detection ─────────────────────────────────────────────────────

    def _detect(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if self._grid_locked:
            messagebox.showinfo("", t("locked_warn"))
            return
        self._push_undo()
        min_panel = self.gap_var.get()
        self.h_lines, self.v_lines = self.detector.detect(
            self.img_cv, min_gap=50, min_panel=min_panel)
        self._update_grid_info()
        self._set_mode(MODE_NORMAL)
        self._render()

    def _clear_grid(self) -> None:
        if self._grid_locked:
            messagebox.showinfo("", t("locked_warn"))
            return
        self._push_undo()
        self.h_lines = []
        self.v_lines = []
        self._update_grid_info()
        self._render()

    def _update_grid_info(self) -> None:
        rows = max(0, len(self.h_lines) - 1)
        cols = max(0, len(self.v_lines) - 1)
        if rows == 0 or cols == 0:
            self.grid_info_var.set(t("no_grid"))
        else:
            self.grid_info_var.set(
                t("grid_size", r=rows, c=cols, n=rows * cols))

    # ── Mode management ───────────────────────────────────────────────

    def _set_mode(self, mode: str) -> None:
        self.mode = mode
        labels = {
            MODE_NORMAL: t("mode_normal"),
            MODE_ADD_H: t("mode_add_h"),
            MODE_ADD_V: t("mode_add_v"),
        }
        self.mode_var.set(labels.get(mode, mode))
        try:
            self._btn_add_h.configure(style=(
                "ActiveH.TButton" if mode == MODE_ADD_H
                else "HLine.TButton"))
            self._btn_add_v.configure(style=(
                "ActiveV.TButton" if mode == MODE_ADD_V
                else "VLine.TButton"))
        except (AttributeError, tk.TclError):
            pass

    def _toggle_add_h(self) -> None:
        self._set_mode(
            MODE_NORMAL if self.mode == MODE_ADD_H else MODE_ADD_H)

    def _toggle_add_v(self) -> None:
        self._set_mode(
            MODE_NORMAL if self.mode == MODE_ADD_V else MODE_ADD_V)

    # ── Zoom / render ─────────────────────────────────────────────────

    def _fit_to_canvas(self) -> None:
        if self.img_cv is None:
            return
        cw = max(1, self.canvas.winfo_width())
        ch = max(1, self.canvas.winfo_height())
        ih, iw = self.img_cv.shape[:2]
        scale = min(cw / iw, ch / ih, 1.0)
        self.scale = scale
        self.zoom_var.set(scale)
        self.zoom_lbl.config(text=f"{scale * 100:.0f}%")
        self._render()

    def _on_zoom(self, val: str) -> None:
        self.scale = float(val)
        self.zoom_lbl.config(text=f"{self.scale * 100:.0f}%")
        self._render()

    def _mousewheel(self, event: tk.Event) -> None:
        delta = 0.1 if event.delta > 0 else -0.1
        new_val = max(0.1, min(3.0, self.scale + delta))
        self.zoom_var.set(new_val)
        self._on_zoom(str(new_val))

    def _render(self) -> None:
        if self.img_cv is None:
            return
        C = self.C
        ih, iw = self.img_cv.shape[:2]
        nw = max(1, int(iw * self.scale))
        nh = max(1, int(ih * self.scale))

        img_resized = self.img_pil.resize((nw, nh), Image.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(img_resized)

        self.canvas.delete("all")
        self.canvas.config(scrollregion=(0, 0, nw, nh))
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self._tk_img)

        # H lines (with opacity via stipple)
        h_stipple = "" if self._grid_opacity >= 0.9 else "gray50"
        dash_val = LINE_STYLES.get(self._line_style, (8, 3))
        lw = self._line_width
        color_h = self._color_h or C["red"]
        color_v = self._color_v or C["cyan"]
        for hy in self.h_lines:
            y = int(hy * self.scale)
            kw: dict[str, object] = dict(
                fill=color_h, width=lw, stipple=h_stipple, tags="hgrid")
            if dash_val:
                kw["dash"] = dash_val
            self.canvas.create_line(0, y, nw, y, **kw)
        # V lines
        for vx in self.v_lines:
            x = int(vx * self.scale)
            kw2: dict[str, object] = dict(
                fill=color_v, width=lw, stipple=h_stipple, tags="vgrid")
            if dash_val:
                kw2["dash"] = dash_val
            self.canvas.create_line(x, 0, x, nh, **kw2)

        # Panel index labels + size display
        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        if rows > 0 and cols > 0:
            fsz = max(8, int(13 * self.scale))
            fsz_sm = max(7, int(9 * self.scale))
            for r in range(rows):
                for ci in range(cols):
                    x1 = int(self.v_lines[ci] * self.scale)
                    x2 = int(self.v_lines[ci + 1] * self.scale)
                    y1 = int(self.h_lines[r] * self.scale)
                    y2 = int(self.h_lines[r + 1] * self.scale)
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2

                    if self._show_numbers:
                        idx = r * cols + ci + 1
                        self.canvas.create_text(
                            cx + 1, cy + 1, text=str(idx),
                            fill="#000000",
                            font=("Segoe UI", fsz, "bold"))
                        self.canvas.create_text(
                            cx, cy, text=str(idx),
                            fill=C["yellow"],
                            font=("Segoe UI", fsz, "bold"))

                    if self._show_panel_size:
                        pw = self.v_lines[ci + 1] - self.v_lines[ci]
                        ph = self.h_lines[r + 1] - self.h_lines[r]
                        size_text = f"{pw}×{ph}"
                        offset_y = fsz + 4 if self._show_numbers else 0
                        self.canvas.create_text(
                            cx + 1, cy + offset_y + 1,
                            text=size_text, fill="#000000",
                            font=("Segoe UI", fsz_sm))
                        self.canvas.create_text(
                            cx, cy + offset_y,
                            text=size_text, fill=C["green"],
                            font=("Segoe UI", fsz_sm))

        # Grid lock indicator
        if self._grid_locked:
            self.canvas.create_text(
                nw - 8, 8, anchor=tk.NE, text="🔒",
                fill=C["yellow"],
                font=("Segoe UI", 12, "bold"), tags="lock_icon")

        # Mode hint overlay
        if self.mode != MODE_NORMAL:
            colour = C["red"] if self.mode == MODE_ADD_H else C["cyan"]
            label = (t("mode_add_h") if self.mode == MODE_ADD_H
                     else t("mode_add_v"))
            self.canvas.create_rectangle(
                4, 4, 200, 28, fill="#000000", outline="",
                stipple="gray50", tags="hint_bg")
            self.canvas.create_text(
                8, 8, anchor=tk.NW, text=f"● {label}",
                fill=colour, font=("Segoe UI", 10, "bold"), tags="hint")

    # ── Canvas interaction ────────────────────────────────────────────

    def _img_xy(self, cx: int, cy: int) -> tuple[int, int]:
        return int(cx / self.scale), int(cy / self.scale)

    def _nearest_line(self, ix: int, iy: int,
                      px: float = 12) -> tuple[str, int] | None:
        threshold = px / self.scale
        best_d: float = threshold
        best: tuple[str, int] | None = None
        for i, hy in enumerate(self.h_lines):
            d = abs(iy - hy)
            if d < best_d:
                best_d, best = d, ("h", i)
        for i, vx in enumerate(self.v_lines):
            d = abs(ix - vx)
            if d < best_d:
                best_d, best = d, ("v", i)
        return best

    def _canvas_press(self, event: tk.Event) -> None:
        if self.img_cv is None:
            return
        if self._grid_locked:
            return
        ix, iy = self._img_xy(event.x, event.y)
        ih, iw = self.img_cv.shape[:2]

        if self.mode == MODE_ADD_H:
            self._push_undo()
            pos = max(0, min(ih - 1, iy))
            self.h_lines.append(pos)
            # F32: mirror mode — add symmetric partner
            if self._mirror_mode:
                mirror_pos = ih - 1 - pos
                if mirror_pos not in self.h_lines:
                    self.h_lines.append(mirror_pos)
            self.h_lines.sort()
            self._update_grid_info()
            self._render()
            return

        if self.mode == MODE_ADD_V:
            self._push_undo()
            pos = max(0, min(iw - 1, ix))
            self.v_lines.append(pos)
            # F32: mirror mode — add symmetric partner
            if self._mirror_mode:
                mirror_pos = iw - 1 - pos
                if mirror_pos not in self.v_lines:
                    self.v_lines.append(mirror_pos)
            self.v_lines.sort()
            self._update_grid_info()
            self._render()
            return

        hit = self._nearest_line(ix, iy)
        if hit:
            self._push_undo()
        self.drag_info = hit
        self._last_hit = hit  # F29: remember for arrow nudge

    def _canvas_drag(self, event: tk.Event) -> None:
        if self.drag_info is None or self.img_cv is None:
            return
        ih, iw = self.img_cv.shape[:2]
        ix, iy = self._img_xy(event.x, event.y)
        axis, idx = self.drag_info
        if axis == "h":
            pos = max(0, min(ih - 1, iy))
            pos = self._apply_snap(pos, ih)  # F33
            self.h_lines[idx] = pos
            self.h_lines.sort()
        else:
            pos = max(0, min(iw - 1, ix))
            pos = self._apply_snap(pos, iw)  # F33
            self.v_lines[idx] = pos
            self.v_lines.sort()
        self._update_grid_info()
        self._render()

    def _canvas_release(self, _event: tk.Event) -> None:
        self.drag_info = None

    def _canvas_motion(self, event: tk.Event) -> None:
        """F26: Change cursor to hand when hovering near a grid line."""
        if self.img_cv is None or self._grid_locked:
            return
        if self.mode != MODE_NORMAL:
            return
        ix, iy = self._img_xy(event.x, event.y)
        hit = self._nearest_line(ix, iy)
        self.canvas.config(cursor="fleur" if hit else "crosshair")

    # ── Arrow Nudge (F29) ─────────────────────────────────────────────

    def _nudge_line(self, delta: int) -> None:
        """Nudge the last-interacted grid line by delta pixels."""
        if self.img_cv is None or self._grid_locked:
            return
        hit = self._last_hit
        if hit is None:
            return
        axis, idx = hit
        self._push_undo()
        ih, iw = self.img_cv.shape[:2]
        if axis == "h" and 0 <= idx < len(self.h_lines):
            self.h_lines[idx] = max(0, min(ih - 1, self.h_lines[idx] + delta))
            self.h_lines.sort()
        elif axis == "v" and 0 <= idx < len(self.v_lines):
            self.v_lines[idx] = max(0, min(iw - 1, self.v_lines[idx] + delta))
            self.v_lines.sort()
        self._update_grid_info()
        self._render()

    def _canvas_right(self, event: tk.Event) -> None:
        if self.img_cv is None:
            return
        if self._grid_locked:
            return
        ix, iy = self._img_xy(event.x, event.y)
        hit = self._nearest_line(ix, iy, px=16)
        if hit:
            self._push_undo()
            axis, idx = hit
            (self.h_lines if axis == "h" else self.v_lines).pop(idx)
            self._update_grid_info()
            self._render()

    # ── Panel Preview (F9) ────────────────────────────────────────────

    # ── Grid Templates (F16) ──────────────────────────────────────────

    def _apply_template(self, rows: int, cols: int) -> None:
        """Apply an even NxM grid template over the current image."""
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if self._grid_locked:
            messagebox.showinfo("", t("locked_warn"))
            return
        self._push_undo()
        ih, iw = self.img_cv.shape[:2]
        self.h_lines = [int(ih * i / rows) for i in range(rows + 1)]
        self.v_lines = [int(iw * i / cols) for i in range(cols + 1)]
        self._update_grid_info()
        self._render()
        self.info_var.set(t("grid_template") + f" {rows}×{cols}")

    def _on_template_select(self, _event: object = None) -> None:
        """Handle grid template combobox selection."""
        key = self._tpl_combo_var.get()
        if key in GRID_TEMPLATES:
            rows, cols = GRID_TEMPLATES[key]
            self._apply_template(rows, cols)

    # ── Custom NxM Grid (F17) ─────────────────────────────────────────

    def _custom_grid(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if self._grid_locked:
            messagebox.showinfo("", t("locked_warn"))
            return
        rows = simpledialog.askinteger(
            t("custom_grid"), t("custom_rows"),
            parent=self.root, minvalue=1, maxvalue=20)
        if rows is None:
            return
        cols = simpledialog.askinteger(
            t("custom_grid"), t("custom_cols"),
            parent=self.root, minvalue=1, maxvalue=20)
        if cols is None:
            return
        self._apply_template(rows, cols)

    # ── Image Flip (F18) ──────────────────────────────────────────────

    def _flip_h(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        self._push_undo()
        self.img_cv = cv2.flip(self.img_cv, 1)
        self.img_pil = self.img_pil.transpose(
            Image.Transpose.FLIP_LEFT_RIGHT)
        # Mirror vertical lines
        iw = self.img_cv.shape[1]
        self.v_lines = sorted(iw - x for x in self.v_lines)
        self._render()
        self.info_var.set(t("flip_h"))

    def _flip_v(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        self._push_undo()
        self.img_cv = cv2.flip(self.img_cv, 0)
        self.img_pil = self.img_pil.transpose(
            Image.Transpose.FLIP_TOP_BOTTOM)
        # Mirror horizontal lines
        ih = self.img_cv.shape[0]
        self.h_lines = sorted(ih - y for y in self.h_lines)
        self._render()
        self.info_var.set(t("flip_v"))

    # ── Grid Lock (F19) ───────────────────────────────────────────────

    def _toggle_grid_lock(self) -> None:
        self._grid_locked = not self._grid_locked
        label = t("grid_unlock") if self._grid_locked else t("grid_lock")
        try:
            self._btn_lock.configure(text=label)
        except (AttributeError, tk.TclError):
            pass
        self._render()

    # ── Panel Number Toggle (F20) ─────────────────────────────────────

    def _toggle_numbers(self) -> None:
        self._show_numbers = not self._show_numbers
        try:
            self._btn_numbers.configure(
                text=t("hide_numbers") if self._show_numbers
                else t("show_numbers"))
        except (AttributeError, tk.TclError):
            pass
        self._render()

    # ── Panel Size Display Toggle (F23) ───────────────────────────────

    def _toggle_panel_size(self) -> None:
        self._show_panel_size = self._panel_size_var.get()
        self._render()

    # ── Contact Sheet Export (F21) ────────────────────────────────────

    def _export_contact_sheet(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_warn"))
            return

        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        padding = self.padding_var.get()
        thumb = 200
        margin = 6

        panels: list[Image.Image] = []
        for r in range(rows):
            for ci in range(cols):
                y1 = max(0, self.h_lines[r] + padding)
                y2 = max(y1 + 1, self.h_lines[r + 1] - padding)
                x1 = max(0, self.v_lines[ci] + padding)
                x2 = max(x1 + 1, self.v_lines[ci + 1] - padding)
                bgr = self.img_cv[y1:y2, x1:x2]
                if bgr.size == 0:
                    continue
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                pil = Image.fromarray(rgb)
                pil.thumbnail((thumb, thumb), Image.LANCZOS)
                panels.append(pil)

        if not panels:
            return

        cell_w = thumb + margin * 2
        cell_h = thumb + margin * 2
        sheet_w = cols * cell_w + margin
        sheet_h = rows * cell_h + margin
        sheet = Image.new("RGB", (sheet_w, sheet_h), color=(30, 30, 46))

        for idx, pil in enumerate(panels):
            r_idx, c_idx = divmod(idx, cols)
            x = margin + c_idx * cell_w + (cell_w - pil.width) // 2
            y = margin + r_idx * cell_h + (cell_h - pil.height) // 2
            sheet.paste(pil, (x, y))

        default = self._default_output_dir()
        path = filedialog.asksaveasfilename(
            title=t("contact_sheet"),
            initialdir=default,
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("JPEG", "*.jpg")])
        if not path:
            return
        sheet.save(path)
        messagebox.showinfo("", t("contact_done"))
        self.info_var.set(t("contact_done"))

    # ── Grid Opacity Control (F22) ────────────────────────────────────

    def _on_opacity(self, val: str) -> None:
        self._grid_opacity = float(val)
        try:
            self._opacity_lbl.config(
                text=f"{self._grid_opacity * 100:.0f}%")
        except (AttributeError, tk.TclError):
            pass
        self._render()

    # ── Auto-Trim Whitespace (F24) ────────────────────────────────────

    def _auto_trim(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        gray = cv2.cvtColor(self.img_cv, cv2.COLOR_BGR2GRAY)
        _, bw = cv2.threshold(gray, 245, 255, cv2.THRESH_BINARY_INV)
        coords = cv2.findNonZero(bw)
        if coords is None:
            return
        x, y, w, h = cv2.boundingRect(coords)
        if w < 10 or h < 10:
            return
        self._push_undo()
        self.img_cv = self.img_cv[y:y + h, x:x + w].copy()
        rgb = cv2.cvtColor(self.img_cv, cv2.COLOR_BGR2RGB)
        self.img_pil = Image.fromarray(rgb)
        # Recalculate grid lines that still fall within bounds
        self.h_lines = [
            hy - y for hy in self.h_lines if y < hy < y + h]
        self.v_lines = [
            vx - x for vx in self.v_lines if x < vx < x + w]
        self._update_grid_info()
        self._fit_to_canvas()
        self.info_var.set(t("trim_done"))

    # ── Quick Ratio Templates (F25) ───────────────────────────────────

    def _on_ratio_select(self, _event: object = None) -> None:
        """Apply a ratio-based grid template."""
        key = self._ratio_combo_var.get()
        if key not in RATIO_TEMPLATES or self.img_cv is None:
            return
        if self._grid_locked:
            messagebox.showinfo("", t("locked_warn"))
            return
        rows, w_part, h_part = RATIO_TEMPLATES[key]
        ih, iw = self.img_cv.shape[:2]
        # cols chosen so each panel ≈ w_part:h_part
        panel_h = ih / rows
        ideal_pw = panel_h * (w_part / h_part)
        cols = max(1, round(iw / ideal_pw))
        self._apply_template(rows, cols)

    # ── (end v3.0 feature methods) ────────────────────────────────────

    # ── Grid Line Style (F27) ─────────────────────────────────────────

    def _on_line_style_change(self, _event: object = None) -> None:
        self._line_style = self._line_style_var.get()
        self._render()

    def _on_line_width_change(self, val: str) -> None:
        self._line_width = int(float(val))
        try:
            self._lw_lbl.config(text=f"{self._line_width}px")
        except (AttributeError, tk.TclError):
            pass
        self._render()

    # ── Grid Line Color Picker (F28) ──────────────────────────────────

    def _pick_color_h(self) -> None:
        color = colorchooser.askcolor(
            initialcolor=self._color_h or self.C["red"],
            title=t("line_color_h"))
        if color[1]:
            self._color_h = color[1]
            try:
                self._btn_color_h.config(bg=self._color_h)
            except (AttributeError, tk.TclError):
                pass
            self._render()

    def _pick_color_v(self) -> None:
        color = colorchooser.askcolor(
            initialcolor=self._color_v or self.C["cyan"],
            title=t("line_color_v"))
        if color[1]:
            self._color_v = color[1]
            try:
                self._btn_color_v.config(bg=self._color_v)
            except (AttributeError, tk.TclError):
                pass
            self._render()

    # ── Mirror Grid Mode (F32) ────────────────────────────────────────

    def _toggle_mirror(self) -> None:
        self._mirror_mode = not self._mirror_mode
        label = t("mirror_on") if self._mirror_mode else t("mirror_off")
        try:
            self._btn_mirror.configure(text=label)
        except (AttributeError, tk.TclError):
            pass

    # ── Grid Snap (F33) ───────────────────────────────────────────────

    def _toggle_snap(self) -> None:
        self._snap_enabled = not self._snap_enabled
        label = t("snap_on") if self._snap_enabled else t("snap_off")
        try:
            self._btn_snap.configure(text=label)
        except (AttributeError, tk.TclError):
            pass

    def _apply_snap(self, pos: int, dimension: int) -> int:
        """Snap pos to center or thirds if within threshold (5% of dim)."""
        if not self._snap_enabled:
            return pos
        threshold = max(5, dimension // 20)
        snap_points = [dimension // 3, dimension // 2,
                       dimension * 2 // 3]
        for sp in snap_points:
            if abs(pos - sp) < threshold:
                return sp
        return pos

    # ── Image Info (F31) ──────────────────────────────────────────────

    def _update_image_info(self) -> None:
        """Update image info display in sidebar."""
        if self.img_cv is None or self.current_path is None:
            try:
                self._img_info_var.set("—")
            except (AttributeError, tk.TclError):
                pass
            return
        h, w = self.img_cv.shape[:2]
        depth = f"{self.img_cv.shape[2]}ch" if len(self.img_cv.shape) == 3 else "gray"
        try:
            fsize = os.path.getsize(self.current_path)
            if fsize >= 1_048_576:
                size_str = f"{fsize / 1_048_576:.1f} MB"
            else:
                size_str = f"{fsize / 1024:.0f} KB"
        except OSError:
            size_str = "?"
        text = t("img_info_fmt", w=w, h=h, depth=depth, size=size_str)
        try:
            self._img_info_var.set(text)
        except (AttributeError, tk.TclError):
            pass

    # ── Export Metadata (F34) ─────────────────────────────────────────

    def _export_metadata(self, out_dir: str, stem: str) -> None:
        """Save a JSON manifest alongside cut panels."""
        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        padding = self.padding_var.get()
        panels = []
        for r in range(rows):
            for ci in range(cols):
                y1 = max(0, self.h_lines[r] + padding)
                y2 = self.h_lines[r + 1] - padding
                x1 = max(0, self.v_lines[ci] + padding)
                x2 = self.v_lines[ci + 1] - padding
                idx = r * cols + ci + 1
                panels.append({
                    "index": idx,
                    "row": r + 1,
                    "col": ci + 1,
                    "x1": x1, "y1": y1,
                    "x2": x2, "y2": y2,
                    "width": x2 - x1,
                    "height": y2 - y1,
                })
        manifest = {
            "source": self.current_path,
            "grid": {"rows": rows, "cols": cols},
            "padding": padding,
            "panels": panels,
        }
        meta_path = os.path.join(out_dir, f"{stem}_metadata.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)

    # ── Quick Navigation (F35) ────────────────────────────────────────

    def _nav_first(self) -> None:
        if self.file_paths:
            self.file_listbox.selection_clear(0, tk.END)
            self.file_listbox.selection_set(0)
            self.file_listbox.see(0)
            self._load_image(self.file_paths[0])

    def _nav_prev(self) -> None:
        if not self.file_paths:
            return
        sel = self.file_listbox.curselection()
        idx = (sel[0] - 1) if sel else 0
        idx = max(0, idx)
        self.file_listbox.selection_clear(0, tk.END)
        self.file_listbox.selection_set(idx)
        self.file_listbox.see(idx)
        self._load_image(self.file_paths[idx])

    def _nav_next(self) -> None:
        if not self.file_paths:
            return
        sel = self.file_listbox.curselection()
        idx = (sel[0] + 1) if sel else 0
        idx = min(len(self.file_paths) - 1, idx)
        self.file_listbox.selection_clear(0, tk.END)
        self.file_listbox.selection_set(idx)
        self.file_listbox.see(idx)
        self._load_image(self.file_paths[idx])

    def _nav_last(self) -> None:
        if not self.file_paths:
            return
        idx = len(self.file_paths) - 1
        self.file_listbox.selection_clear(0, tk.END)
        self.file_listbox.selection_set(idx)
        self.file_listbox.see(idx)
        self._load_image(self.file_paths[idx])

    def _show_preview(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_warn"))
            return

        C = self.C
        win = tk.Toplevel(self.root)
        win.title(t("preview_title"))
        win.configure(bg=C["bg"])

        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        padding = self.padding_var.get()

        preview_imgs: list[ImageTk.PhotoImage] = []
        # Store on window to prevent GC
        win._preview_imgs = preview_imgs  # type: ignore[attr-defined]

        thumb_max = 150
        canvas = tk.Canvas(win, bg=C["bg"], highlightthickness=0)
        vbar = ttk.Scrollbar(win, orient=tk.VERTICAL,
                             command=canvas.yview)
        canvas.configure(yscrollcommand=vbar.set)
        vbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.pack(fill=tk.BOTH, expand=True)

        inner = tk.Frame(canvas, bg=C["bg"])
        canvas.create_window((0, 0), window=inner, anchor=tk.NW)

        for r in range(rows):
            for ci in range(cols):
                y1 = max(0, self.h_lines[r] + padding)
                y2 = max(y1 + 1, self.h_lines[r + 1] - padding)
                x1 = max(0, self.v_lines[ci] + padding)
                x2 = max(x1 + 1, self.v_lines[ci + 1] - padding)
                panel_bgr = self.img_cv[y1:y2, x1:x2]
                if panel_bgr.size == 0:
                    continue
                panel_rgb = cv2.cvtColor(panel_bgr, cv2.COLOR_BGR2RGB)
                pil_img = Image.fromarray(panel_rgb)
                pil_img.thumbnail((thumb_max, thumb_max), Image.LANCZOS)
                tk_img = ImageTk.PhotoImage(pil_img)
                preview_imgs.append(tk_img)

                idx = r * cols + ci + 1
                frm = tk.Frame(inner, bg=C["surface"], padx=4, pady=4)
                frm.grid(row=r, column=ci, padx=5, pady=5)
                tk.Label(frm, image=tk_img, bg=C["surface"]).pack()
                tk.Label(frm, text=f"#{idx}", bg=C["surface"],
                         fg=C["text"],
                         font=("Segoe UI", 9, "bold")).pack()

        inner.update_idletasks()
        canvas.config(scrollregion=canvas.bbox("all"))
        win.geometry(
            f"{min(900, cols * (thumb_max + 20) + 40)}x"
            f"{min(700, rows * (thumb_max + 40) + 20)}")

    # ── Cutting ───────────────────────────────────────────────────────

    def _get_export_ext(self) -> str:
        fmt = self.export_fmt_var.get()
        return {"png": ".png", "jpeg": ".jpg", "webp": ".webp"}.get(
            fmt, ".png")

    def _get_imwrite_params(self) -> list[int]:
        fmt = self.export_fmt_var.get()
        if fmt == "jpeg":
            return [cv2.IMWRITE_JPEG_QUALITY, 95]
        if fmt == "webp":
            return [cv2.IMWRITE_WEBP_QUALITY, 90]
        return []

    def _cut_image(self, img_bgr: np.ndarray, stem: str,
                   out_dir: str, naming: str) -> int:
        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        saved = 0
        ext = self._get_export_ext()
        params = self._get_imwrite_params()
        padding = self.padding_var.get()

        h_img, w_img = img_bgr.shape[:2]
        for r in range(rows):
            for ci in range(cols):
                y1 = max(0, self.h_lines[r] + padding)
                y2 = min(h_img, max(y1 + 1, self.h_lines[r + 1] - padding))
                x1 = max(0, self.v_lines[ci] + padding)
                x2 = min(w_img, max(x1 + 1, self.v_lines[ci + 1] - padding))
                panel = img_bgr[y1:y2, x1:x2]
                if panel.size == 0:
                    continue
                idx = r * cols + ci + 1
                fname = (
                    f"{stem}_{idx:03d}{ext}"
                    if naming == "sequential"
                    else f"{stem}_r{r + 1:02d}_c{ci + 1:02d}{ext}")
                cv2.imwrite(os.path.join(out_dir, fname), panel, params)
                saved += 1
        return saved

    def _default_output_dir(self) -> str | None:
        """F12: auto-output to sibling output/ folder."""
        if self.current_path:
            out = Path(self.current_path).parent / "output"
            out.mkdir(exist_ok=True)
            return str(out)
        return None

    def _cut_and_save(self) -> None:
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_warn"))
            return
        default = self._default_output_dir()
        out_dir = filedialog.askdirectory(
            title=t("select_out_dir"), initialdir=default)
        if not out_dir:
            return
        naming = self.naming_var.get()
        stem = Path(self.current_path).stem  # type: ignore[arg-type]
        n = self._cut_image(self.img_cv, stem, out_dir, naming)
        msg = t("done_msg", n=n, dir=out_dir)
        messagebox.showinfo(t("done_title"), msg)
        self.info_var.set(t("status_saved", n=n,
                            dir=Path(out_dir).name))

    def _batch_cut(self) -> None:
        if not self.file_paths:
            messagebox.showwarning("", t("no_files_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_batch"))
            return
        default = self._default_output_dir()
        out_dir = filedialog.askdirectory(
            title=t("select_out_dir"), initialdir=default)
        if not out_dir:
            return
        naming = self.naming_var.get()
        total_files = len(self.file_paths)
        # F30: progress bar
        prog_win = tk.Toplevel(self.root)
        prog_win.title(t("batch_progress"))
        prog_win.geometry("360x80")
        prog_win.resizable(False, False)
        prog_lbl = ttk.Label(prog_win, text=f"0 / {total_files}")
        prog_lbl.pack(pady=(10, 2))
        prog_bar = ttk.Progressbar(
            prog_win, maximum=total_files, mode="determinate")
        prog_bar.pack(fill=tk.X, padx=20, pady=5)
        prog_win.update()

        total, errors = 0, 0
        for i, fpath in enumerate(self.file_paths):
            img = cv2.imread(fpath)
            if img is None:
                errors += 1
            else:
                stem = Path(fpath).stem
                total += self._cut_image(img, stem, out_dir, naming)
                # F34: export metadata per image
                self._export_metadata(out_dir, stem)
            prog_bar["value"] = i + 1
            prog_lbl.config(text=f"{i + 1} / {total_files}")
            prog_win.update()
        prog_win.destroy()

        msg = t("batch_done", n=total)
        if errors:
            msg += t("batch_skip", n=errors)
        messagebox.showinfo(t("done_title"), msg)
        self.info_var.set(msg)


# ─────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────

def main() -> None:
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except tk.TclError:
        pass
    GridCutterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
