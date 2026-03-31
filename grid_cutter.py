"""
GridCutter — 漫畫 / 分鏡面板切割工具
Auto-detects grid lines and cuts images into individually-numbered panels.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import os

import cv2
import numpy as np
from PIL import Image, ImageTk


# ─────────────────────────────────────────────────────────────────────
#  i18n  (zh-TW default)
# ─────────────────────────────────────────────────────────────────────

STRINGS: dict[str, dict[str, str]] = {
    "zh-TW": {
        "title":            "GridCutter — 面板切割工具",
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
    },
    "en": {
        "title":            "GridCutter — Panel Splitter",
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
    },
}

LANG = "zh-TW"


def t(key: str, **kwargs) -> str:
    text = STRINGS[LANG].get(key, STRINGS["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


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
    3. Find contiguous bands where profile ≥ threshold (default 0.95 —
       true separators are nearly 100% dark across their full span).
    4. Merge bands closer than min_gap; take band centre as line position.
    5. Include image boundaries (0, W-1 / H-1).
    6. Post-process: repeatedly remove the smallest "panel" segment if
       it is shorter than min_panel, absorbing it into its neighbour.
       This eliminates the thin outer border strips that many images have.
    """

    DARK_CUTOFF = 80   # pixel values below this are "dark"
    COVERAGE    = 0.95  # fraction of dark pixels required to flag a band

    def detect(self, img_bgr: np.ndarray,
               min_gap: int = 50,
               min_panel: int = 100) -> tuple[list[int], list[int]]:
        """
        Parameters
        ----------
        min_gap   : minimum distance (px) between adjacent detected lines
        min_panel : minimum acceptable panel height/width (px);
                    segments smaller than this are merged away

        Returns
        -------
        (h_lines, v_lines) – sorted pixel positions including image edges
        """
        gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        dark = (gray < self.DARK_CUTOFF).astype(np.float32)

        row_profile = dark.sum(axis=1) / w
        col_profile = dark.sum(axis=0) / h

        h_raw = sorted({0, *self._find_centers(row_profile, min_gap), h - 1})
        v_raw = sorted({0, *self._find_centers(col_profile, min_gap), w - 1})

        return (self._remove_tiny(h_raw, min_panel),
                self._remove_tiny(v_raw, min_panel))

    # ------------------------------------------------------------------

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
        """Iteratively remove the shortest panel segment if < min_size."""
        result = list(lines)
        while len(result) > 2:
            sizes = [result[i + 1] - result[i] for i in range(len(result) - 1)]
            mi = min(range(len(sizes)), key=lambda i: sizes[i])
            if sizes[mi] >= min_size:
                break
            # Absorb the tiny segment: remove the interior line of the pair
            if mi == 0:
                result.pop(1)
            elif mi == len(sizes) - 1:
                result.pop(-2)
            else:
                left  = sizes[mi - 1]
                right = sizes[mi + 1]
                # Remove the boundary that separates the tiny segment
                # from its LARGER neighbour (merge tiny into larger)
                result.pop(mi if left <= right else mi + 1)
        return result


# ─────────────────────────────────────────────────────────────────────
#  Main application
# ─────────────────────────────────────────────────────────────────────

# Interaction modes
MODE_NORMAL = "normal"
MODE_ADD_H  = "add_h"
MODE_ADD_V  = "add_v"

# Colour palette (Catppuccin Mocha)
C = {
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
}


class GridCutterApp:

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title(t("title"))
        self.root.geometry("1200x780")
        self.root.minsize(900, 600)
        self.root.configure(bg=C["bg"])

        self.img_cv:    np.ndarray | None = None
        self.img_pil:   Image.Image | None = None
        self.current_path: str | None = None
        self.file_paths:   list[str] = []

        self.h_lines: list[int] = []
        self.v_lines: list[int] = []

        self.scale:     float = 1.0
        self.drag_info: tuple[str, int] | None = None   # ("h"|"v", index)
        self.mode:      str = MODE_NORMAL

        self.detector  = GridDetector()
        self._tk_img   = None

        self._apply_style()
        self._build_ui()

    # ── Tk style ───────────────────────────────────────────────────────

    def _apply_style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TFrame",      background=C["bg"])
        s.configure("TLabel",      background=C["bg"],     foreground=C["text"],
                                   font=("Segoe UI", 10))
        s.configure("TButton",     background=C["surface"], foreground=C["text"],
                                   font=("Segoe UI", 10),  padding=5, relief="flat")
        s.map("TButton",           background=[("active", C["border"])])
        s.configure("Accent.TButton", background=C["blue"], foreground=C["bg"],
                                      font=("Segoe UI", 10, "bold"), padding=5)
        s.map("Accent.TButton",    background=[("active", "#74c7ec")])
        s.configure("Red.TButton", background=C["red"],    foreground=C["bg"],
                                   font=("Segoe UI", 10, "bold"), padding=5)
        s.map("Red.TButton",       background=[("active", "#eba0ac")])
        s.configure("HLine.TButton", background="#313244", foreground=C["red"],
                                     font=("Segoe UI", 10, "bold"), padding=5)
        s.map("HLine.TButton",     background=[("active", C["border"]),
                                               ("pressed", C["red"])])
        s.configure("VLine.TButton", background="#313244", foreground=C["cyan"],
                                     font=("Segoe UI", 10, "bold"), padding=5)
        s.map("VLine.TButton",     background=[("active", C["border"]),
                                               ("pressed", C["cyan"])])
        s.configure("TRadiobutton", background=C["sidebar"], foreground=C["text"],
                                    font=("Segoe UI", 9))
        s.configure("TScale",      background=C["bg"])

    # ── UI construction ────────────────────────────────────────────────

    def _build_ui(self):
        # ── Toolbar ──────────────────────────────────────────────────
        bar = tk.Frame(self.root, bg=C["surface"], height=50)
        bar.pack(fill=tk.X)
        bar.pack_propagate(False)

        def tb(text, cmd, style="TButton"):
            b = ttk.Button(bar, text=text, command=cmd, style=style)
            b.pack(side=tk.LEFT, padx=3, pady=8)
            return b

        def divider():
            tk.Frame(bar, bg=C["border"], width=1).pack(
                side=tk.LEFT, fill=tk.Y, pady=8, padx=4)

        tb(t("open_image"),  self._open_image)
        tb(t("open_folder"), self._open_folder)
        divider()
        tb(t("auto_detect"), self._detect, "Accent.TButton")
        tb(t("clear_grid"),  self._clear_grid)
        divider()
        self._btn_add_h = tb(t("add_h_line"), self._toggle_add_h, "HLine.TButton")
        self._btn_add_v = tb(t("add_v_line"), self._toggle_add_v, "VLine.TButton")
        divider()
        tb(t("cut_save"),    self._cut_and_save, "Red.TButton")
        tb(t("batch_cut"),   self._batch_cut,    "Red.TButton")

        # Mode indicator
        self.mode_var = tk.StringVar(value=t("mode_normal"))
        tk.Label(bar, textvariable=self.mode_var, bg=C["surface"],
                 fg=C["yellow"], font=("Segoe UI", 9, "bold")).pack(
                     side=tk.LEFT, padx=8)

        # Status (right)
        self.info_var = tk.StringVar(value=t("init_hint"))
        tk.Label(bar, textvariable=self.info_var, bg=C["surface"],
                 fg=C["sub"], font=("Segoe UI", 9)).pack(side=tk.RIGHT, padx=12)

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

    def _lbl(self, parent, key, size=10, fg=None, bold=False):
        font = ("Segoe UI", size, "bold") if bold else ("Segoe UI", size)
        tk.Label(parent, text=t(key), bg=C["sidebar"],
                 fg=fg or C["text"], font=font).pack(
                     anchor=tk.W, padx=12, pady=(6, 1))

    def _sep(self, parent):
        tk.Frame(parent, bg=C["border"], height=1).pack(
            fill=tk.X, padx=8, pady=5)

    def _slider_row(self, parent, var, frm, to, cmd=None):
        row = tk.Frame(parent, bg=C["sidebar"])
        row.pack(fill=tk.X, padx=12)
        scale = ttk.Scale(row, from_=frm, to=to, variable=var,
                          orient=tk.HORIZONTAL, command=cmd)
        scale.pack(side=tk.LEFT, fill=tk.X, expand=True)
        return row

    def _build_sidebar(self, sb: tk.Frame):
        # ── Settings ──
        tk.Label(sb, text=t("settings"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(10, 2))

        # Min panel size
        self._lbl(sb, "min_panel")
        self.gap_var = tk.IntVar(value=100)
        row = self._slider_row(sb, self.gap_var, 10, 400)
        self.gap_lbl = tk.Label(row, text="100px", bg=C["sidebar"],
                                 fg=C["blue"], font=("Segoe UI", 9), width=6)
        self.gap_lbl.pack(side=tk.LEFT)
        self.gap_var.trace_add("write",
            lambda *_: self.gap_lbl.config(text=f"{self.gap_var.get()}px"))

        # Zoom
        self._lbl(sb, "zoom")
        self.zoom_var = tk.DoubleVar(value=1.0)
        zrow = self._slider_row(sb, self.zoom_var, 0.1, 3.0,
                                cmd=self._on_zoom)
        self.zoom_lbl = tk.Label(zrow, text="100%", bg=C["sidebar"],
                                  fg=C["blue"], font=("Segoe UI", 9), width=6)
        self.zoom_lbl.pack(side=tk.LEFT)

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

        # ── Hints ──
        tk.Label(sb, text=t("hint"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 8), justify=tk.LEFT).pack(
                     anchor=tk.W, padx=12)

        self._sep(sb)

        # ── File list ──
        tk.Label(sb, text=t("files"), bg=C["sidebar"], fg=C["sub"],
                 font=("Segoe UI", 9, "bold")).pack(
                     anchor=tk.W, padx=12, pady=(2, 2))
        lf = tk.Frame(sb, bg=C["sidebar"])
        lf.pack(fill=tk.BOTH, expand=True, padx=8, pady=(0, 6))
        vscr = ttk.Scrollbar(lf)
        vscr.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox = tk.Listbox(
            lf, bg="#11111b", fg=C["text"],
            selectbackground=C["border"],
            font=("Segoe UI", 9), yscrollcommand=vscr.set,
            borderwidth=0, highlightthickness=0, activestyle="none")
        self.file_listbox.pack(fill=tk.BOTH, expand=True)
        vscr.config(command=self.file_listbox.yview)
        self.file_listbox.bind("<<ListboxSelect>>", self._on_file_select)

    # ── Canvas ────────────────────────────────────────────────────────

    def _build_canvas(self, parent):
        self.canvas = tk.Canvas(parent, bg="#11111b", cursor="crosshair",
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

        self.canvas.bind("<ButtonPress-1>",   self._canvas_press)
        self.canvas.bind("<B1-Motion>",        self._canvas_drag)
        self.canvas.bind("<ButtonRelease-1>",  self._canvas_release)
        self.canvas.bind("<ButtonPress-3>",    self._canvas_right)
        self.canvas.bind("<MouseWheel>",        self._mousewheel)
        self.canvas.bind("<Configure>",         lambda _: self._fit_to_canvas())

        # ESC cancels add mode
        self.root.bind("<Escape>",
                       lambda _: self._set_mode(MODE_NORMAL))

    # ── File handling ─────────────────────────────────────────────────

    def _open_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tiff *.webp"),
                       ("All files", "*.*")])
        if not path:
            return
        self.file_paths = [path]
        self.file_listbox.delete(0, tk.END)
        self.file_listbox.insert(tk.END, Path(path).name)
        self._load_image(path)

    def _open_folder(self):
        folder = filedialog.askdirectory()
        if not folder:
            return
        exts = {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
        self.file_paths = sorted(
            str(p) for p in Path(folder).iterdir()
            if p.suffix.lower() in exts)
        self.file_listbox.delete(0, tk.END)
        for p in self.file_paths:
            self.file_listbox.insert(tk.END, Path(p).name)
        if self.file_paths:
            self.file_listbox.selection_set(0)
            self._load_image(self.file_paths[0])

    def _on_file_select(self, _event=None):
        sel = self.file_listbox.curselection()
        if sel:
            self._load_image(self.file_paths[sel[0]])

    def _load_image(self, path: str):
        img = cv2.imread(path)
        if img is None:
            messagebox.showerror("Error", t("load_error") + path)
            return
        self.current_path = path
        self.img_cv  = img
        self.img_pil = Image.open(path)
        self.h_lines = []
        self.v_lines = []
        h, w = img.shape[:2]
        self.info_var.set(t("status_loaded", name=Path(path).name, w=w, h=h))
        self._update_grid_info()
        self._set_mode(MODE_NORMAL)
        self._fit_to_canvas()

    # ── Detection ─────────────────────────────────────────────────────

    def _detect(self):
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        min_panel = self.gap_var.get()
        self.h_lines, self.v_lines = self.detector.detect(
            self.img_cv, min_gap=50, min_panel=min_panel)
        self._update_grid_info()
        self._set_mode(MODE_NORMAL)
        self._render()

    def _clear_grid(self):
        self.h_lines = []
        self.v_lines = []
        self._update_grid_info()
        self._render()

    def _update_grid_info(self):
        rows = max(0, len(self.h_lines) - 1)
        cols = max(0, len(self.v_lines) - 1)
        if rows == 0 or cols == 0:
            self.grid_info_var.set(t("no_grid"))
        else:
            self.grid_info_var.set(
                t("grid_size", r=rows, c=cols, n=rows * cols))

    # ── Mode management ───────────────────────────────────────────────

    def _set_mode(self, mode: str):
        self.mode = mode
        labels = {
            MODE_NORMAL: t("mode_normal"),
            MODE_ADD_H:  t("mode_add_h"),
            MODE_ADD_V:  t("mode_add_v"),
        }
        self.mode_var.set(labels.get(mode, mode))
        # Update button visual state
        normal_bg  = "#313244"
        active_h   = C["red"]
        active_v   = C["cyan"]
        h_bg = active_h   if mode == MODE_ADD_H  else normal_bg
        v_bg = active_v   if mode == MODE_ADD_V  else normal_bg
        try:
            self._btn_add_h.configure(style=(
                "ActiveH.TButton" if mode == MODE_ADD_H else "HLine.TButton"))
            self._btn_add_v.configure(style=(
                "ActiveV.TButton" if mode == MODE_ADD_V else "VLine.TButton"))
        except Exception:
            pass
        cursor = "crosshair" if mode != MODE_NORMAL else "crosshair"
        self.canvas.config(cursor=cursor)

    def _toggle_add_h(self):
        self._set_mode(MODE_NORMAL if self.mode == MODE_ADD_H else MODE_ADD_H)

    def _toggle_add_v(self):
        self._set_mode(MODE_NORMAL if self.mode == MODE_ADD_V else MODE_ADD_V)

    # ── Zoom / render ─────────────────────────────────────────────────

    def _fit_to_canvas(self):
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

    def _on_zoom(self, val):
        self.scale = float(val)
        self.zoom_lbl.config(text=f"{self.scale * 100:.0f}%")
        self._render()

    def _mousewheel(self, event):
        delta = 0.1 if event.delta > 0 else -0.1
        self.zoom_var.set(max(0.1, min(3.0, self.scale + delta)))

    def _render(self):
        if self.img_cv is None:
            return
        ih, iw = self.img_cv.shape[:2]
        nw = max(1, int(iw * self.scale))
        nh = max(1, int(ih * self.scale))

        img_resized  = self.img_pil.resize((nw, nh), Image.LANCZOS)
        self._tk_img = ImageTk.PhotoImage(img_resized)

        self.canvas.delete("all")
        self.canvas.config(scrollregion=(0, 0, nw, nh))
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self._tk_img)

        # Draw H lines
        for hy in self.h_lines:
            y = int(hy * self.scale)
            self.canvas.create_line(0, y, nw, y,
                                    fill=C["red"], width=2,
                                    dash=(8, 3), tags="hgrid")
        # Draw V lines
        for vx in self.v_lines:
            x = int(vx * self.scale)
            self.canvas.create_line(x, 0, x, nh,
                                    fill=C["cyan"], width=2,
                                    dash=(8, 3), tags="vgrid")

        # Panel index labels
        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        if rows > 0 and cols > 0:
            fsz = max(8, int(13 * self.scale))
            for r in range(rows):
                for c in range(cols):
                    x1 = int(self.v_lines[c]     * self.scale)
                    x2 = int(self.v_lines[c + 1] * self.scale)
                    y1 = int(self.h_lines[r]     * self.scale)
                    y2 = int(self.h_lines[r + 1] * self.scale)
                    cx = (x1 + x2) // 2
                    cy = (y1 + y2) // 2
                    idx = r * cols + c + 1
                    self.canvas.create_text(cx + 1, cy + 1, text=str(idx),
                                             fill="#000000",
                                             font=("Segoe UI", fsz, "bold"))
                    self.canvas.create_text(cx, cy, text=str(idx),
                                             fill=C["yellow"],
                                             font=("Segoe UI", fsz, "bold"))

        # Mode hint overlay (top-left corner)
        if self.mode != MODE_NORMAL:
            colour  = C["red"] if self.mode == MODE_ADD_H else C["cyan"]
            label   = t("mode_add_h") if self.mode == MODE_ADD_H else t("mode_add_v")
            self.canvas.create_rectangle(4, 4, 200, 28, fill="#000000aa",
                                          outline="", tags="hint_bg")
            self.canvas.create_text(8, 8, anchor=tk.NW, text=f"● {label}",
                                     fill=colour,
                                     font=("Segoe UI", 10, "bold"), tags="hint")

    # ── Canvas interaction ────────────────────────────────────────────

    def _img_xy(self, cx: int, cy: int) -> tuple[int, int]:
        return int(cx / self.scale), int(cy / self.scale)

    def _nearest_line(self, ix: int, iy: int,
                      px: float = 12) -> tuple[str, int] | None:
        threshold = px / self.scale
        best_d, best = threshold, None
        for i, hy in enumerate(self.h_lines):
            d = abs(iy - hy)
            if d < best_d:
                best_d, best = d, ("h", i)
        for i, vx in enumerate(self.v_lines):
            d = abs(ix - vx)
            if d < best_d:
                best_d, best = d, ("v", i)
        return best

    def _canvas_press(self, event):
        if self.img_cv is None:
            return
        ix, iy = self._img_xy(event.x, event.y)
        ih, iw = self.img_cv.shape[:2]

        if self.mode == MODE_ADD_H:
            # Add horizontal line at click position
            pos = max(0, min(ih - 1, iy))
            self.h_lines.append(pos)
            self.h_lines.sort()
            self._update_grid_info()
            self._render()
            # Stay in mode so user can add multiple lines
            return

        if self.mode == MODE_ADD_V:
            pos = max(0, min(iw - 1, ix))
            self.v_lines.append(pos)
            self.v_lines.sort()
            self._update_grid_info()
            self._render()
            return

        # Normal mode: start drag if near a line
        hit = self._nearest_line(ix, iy)
        self.drag_info = hit

    def _canvas_drag(self, event):
        if self.drag_info is None or self.img_cv is None:
            return
        ih, iw = self.img_cv.shape[:2]
        ix, iy = self._img_xy(event.x, event.y)
        axis, idx = self.drag_info
        if axis == "h":
            self.h_lines[idx] = max(0, min(ih - 1, iy))
            self.h_lines.sort()
        else:
            self.v_lines[idx] = max(0, min(iw - 1, ix))
            self.v_lines.sort()
        self._update_grid_info()
        self._render()

    def _canvas_release(self, _event):
        self.drag_info = None

    def _canvas_right(self, event):
        """Right-click: remove nearest line."""
        if self.img_cv is None:
            return
        ix, iy = self._img_xy(event.x, event.y)
        hit = self._nearest_line(ix, iy, px=16)
        if hit:
            axis, idx = hit
            (self.h_lines if axis == "h" else self.v_lines).pop(idx)
            self._update_grid_info()
            self._render()

    # ── Cutting ───────────────────────────────────────────────────────

    def _cut_image(self, img_bgr: np.ndarray, stem: str,
                   out_dir: str, naming: str) -> int:
        rows = len(self.h_lines) - 1
        cols = len(self.v_lines) - 1
        saved = 0
        for r in range(rows):
            for c in range(cols):
                y1, y2 = self.h_lines[r],     self.h_lines[r + 1]
                x1, x2 = self.v_lines[c],     self.v_lines[c + 1]
                panel = img_bgr[y1:y2, x1:x2]
                if panel.size == 0:
                    continue
                idx = r * cols + c + 1
                fname = (f"{stem}_{idx:03d}.png"
                         if naming == "sequential"
                         else f"{stem}_r{r + 1:02d}_c{c + 1:02d}.png")
                cv2.imwrite(os.path.join(out_dir, fname), panel)
                saved += 1
        return saved

    def _cut_and_save(self):
        if self.img_cv is None:
            messagebox.showwarning("", t("no_image_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_warn"))
            return
        out_dir = filedialog.askdirectory(title=t("select_out_dir"))
        if not out_dir:
            return
        naming = self.naming_var.get()
        stem   = Path(self.current_path).stem
        n = self._cut_image(self.img_cv, stem, out_dir, naming)
        msg = t("done_msg", n=n, dir=out_dir)
        messagebox.showinfo(t("done_title"), msg)
        self.info_var.set(t("status_saved", n=n,
                            dir=Path(out_dir).name))

    def _batch_cut(self):
        if not self.file_paths:
            messagebox.showwarning("", t("no_files_warn"))
            return
        if len(self.h_lines) < 2 or len(self.v_lines) < 2:
            messagebox.showwarning("", t("no_grid_batch"))
            return
        out_dir = filedialog.askdirectory(title=t("select_out_dir"))
        if not out_dir:
            return
        naming = self.naming_var.get()
        total, errors = 0, 0
        for fpath in self.file_paths:
            img = cv2.imread(fpath)
            if img is None:
                errors += 1
                continue
            total += self._cut_image(img, Path(fpath).stem, out_dir, naming)
        msg = t("batch_done", n=total)
        if errors:
            msg += t("batch_skip", n=errors)
        messagebox.showinfo(t("done_title"), msg)
        self.info_var.set(msg)


# ─────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    try:
        root.iconbitmap(default="")
    except Exception:
        pass
    GridCutterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
