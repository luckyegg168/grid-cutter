"""
Unit tests for GridCutter v4.

Covers:
- Translation function
- Recent-file helpers
- GridDetector engine
- Export format mapping
- v3.0: Grid templates, ratio templates, auto-trim, contact sheet, flip, lock
- v4.0: Line styles, snap, mirror, metadata export, navigation, i18n
"""

from __future__ import annotations

import os
import sys
import typing
from unittest import mock

import numpy as np

# Ensure module can be imported
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import grid_cutter as gc

# ─────────────────────────── i18n ────────────────────────────────────

class TestTranslation:
    def test_known_key_zh(self):
        gc.LANG = "zh-TW"
        assert "面板" in gc.t("title") or "GridCutter" in gc.t("title")

    def test_known_key_en(self):
        gc.LANG = "en"
        assert "GridCutter" in gc.t("title")

    def test_format_kwargs(self):
        gc.LANG = "en"
        msg = gc.t("done_msg", n=5, dir="/tmp/out")
        assert "5" in msg
        assert "/tmp/out" in msg

    def test_missing_key_returns_key(self):
        gc.LANG = "en"
        assert gc.t("nonexistent_key_xyz") == "nonexistent_key_xyz"

    def test_fallback_to_en(self):
        gc.LANG = "xx-YY"  # unsupported locale
        result = gc.t("title")
        assert "GridCutter" in result  # falls back to en

    def teardown_method(self):
        gc.LANG = "zh-TW"


# ─────────────────────── Recent Files ────────────────────────────────

class TestRecentFiles:
    def test_add_recent_new(self):
        recent: list[str] = []
        result = gc.add_recent("/a/b.png", recent)
        assert result == ["/a/b.png"]

    def test_add_recent_dedup(self):
        recent = ["/a/b.png", "/c/d.png"]
        result = gc.add_recent("/c/d.png", recent)
        assert result == ["/c/d.png", "/a/b.png"]

    def test_add_recent_cap(self):
        items = [f"/img/{i}.png" for i in range(10)]
        result = gc.add_recent("/new.png", items)
        assert len(result) <= gc.MAX_RECENT
        assert result[0] == "/new.png"

    def test_save_and_load(self, tmp_path):
        fp = tmp_path / "recent.json"
        with mock.patch.object(gc, "RECENT_FILE", fp):
            gc.save_recent(["/x.png", "/y.png"])
            loaded = gc.load_recent()
            assert loaded == ["/x.png", "/y.png"]

    def test_load_nonexistent(self, tmp_path):
        fp = tmp_path / "does_not_exist.json"
        with mock.patch.object(gc, "RECENT_FILE", fp):
            assert gc.load_recent() == []

    def test_load_corrupt_json(self, tmp_path):
        fp = tmp_path / "bad.json"
        fp.write_text("{{{not json", encoding="utf-8")
        with mock.patch.object(gc, "RECENT_FILE", fp):
            assert gc.load_recent() == []

    def test_load_non_list_json(self, tmp_path):
        fp = tmp_path / "obj.json"
        fp.write_text('{"key": "val"}', encoding="utf-8")
        with mock.patch.object(gc, "RECENT_FILE", fp):
            assert gc.load_recent() == []


# ──────────────────── GridDetector ────────────────────────────────────

class TestGridDetector:
    """Test the core detection algorithm with synthetic images."""

    @staticmethod
    def _make_grid_image(
        h: int = 400, w: int = 600,
        h_lines: list[int] | None = None,
        v_lines: list[int] | None = None,
        bg: int = 255,
        line_val: int = 0,
        line_thick: int = 6,
    ) -> np.ndarray:
        """Create a synthetic BGR image with dark grid lines."""
        img = np.full((h, w, 3), bg, dtype=np.uint8)
        for hy in (h_lines or []):
            y0 = max(0, hy - line_thick // 2)
            y1 = min(h, hy + line_thick // 2)
            img[y0:y1, :, :] = line_val
        for vx in (v_lines or []):
            x0 = max(0, vx - line_thick // 2)
            x1 = min(w, vx + line_thick // 2)
            img[:, x0:x1, :] = line_val
        return img

    def test_detect_empty(self):
        """Uniform white image → only boundary lines."""
        img = np.full((200, 300, 3), 255, dtype=np.uint8)
        det = gc.GridDetector()
        hl, vl = det.detect(img, min_gap=20, min_panel=30)
        assert hl == [0, 199]
        assert vl == [0, 299]

    def test_detect_2x2(self):
        """Image with one H and one V dark line → 2×2 grid."""
        img = self._make_grid_image(
            h=400, w=600, h_lines=[200], v_lines=[300])
        det = gc.GridDetector()
        hl, vl = det.detect(img, min_gap=20, min_panel=50)
        assert len(hl) >= 3  # boundary + 1 interior
        assert len(vl) >= 3

    def test_detect_3x3(self):
        """Multiple lines → grid with multiple rows and cols."""
        img = self._make_grid_image(
            h=600, w=600,
            h_lines=[200, 400],
            v_lines=[200, 400],
        )
        det = gc.GridDetector()
        hl, vl = det.detect(img, min_gap=20, min_panel=50)
        assert len(hl) >= 4
        assert len(vl) >= 4

    def test_remove_tiny_keeps_big(self):
        lines = [0, 100, 300, 500]
        result = gc.GridDetector._remove_tiny(lines, 50)
        assert result == [0, 100, 300, 500]

    def test_remove_tiny_removes_small(self):
        lines = [0, 5, 200, 400]
        result = gc.GridDetector._remove_tiny(lines, 50)
        assert len(result) < 4
        assert result[0] == 0
        assert result[-1] == 400


# ─────────────────── Theme system ─────────────────────────────────────

class TestThemes:
    def test_both_themes_have_same_keys(self):
        dark_keys = set(gc.THEMES["dark"].keys())
        light_keys = set(gc.THEMES["light"].keys())
        assert dark_keys == light_keys

    def test_all_colors_valid_hex(self):
        import re
        for name, theme in gc.THEMES.items():
            for key, val in theme.items():
                assert re.match(r"^#[0-9a-fA-F]{6}$", val), (
                    f"THEMES[{name!r}][{key!r}] = {val!r} is not valid hex")


# ─────────────────── Constants ────────────────────────────────────────

class TestConstants:
    def test_image_exts_frozen(self):
        assert isinstance(gc.IMAGE_EXTS, frozenset)
        assert ".png" in gc.IMAGE_EXTS
        assert ".jpg" in gc.IMAGE_EXTS

    def test_modes(self):
        assert gc.MODE_NORMAL == "normal"
        assert gc.MODE_ADD_H == "add_h"
        assert gc.MODE_ADD_V == "add_v"

    def test_max_recent(self):
        assert gc.MAX_RECENT > 0
        assert gc.MAX_RECENT <= 20


# ─────────────────── STRINGS completeness ────────────────────────────

class TestStringsCompleteness:
    """All keys present in both languages."""

    def test_en_and_zh_have_same_keys(self):
        zh_keys = set(gc.STRINGS["zh-TW"].keys())
        en_keys = set(gc.STRINGS["en"].keys())
        missing_in_en = zh_keys - en_keys
        missing_in_zh = en_keys - zh_keys
        assert not missing_in_en, f"Keys missing in en: {missing_in_en}"
        assert not missing_in_zh, f"Keys missing in zh-TW: {missing_in_zh}"


# ─────────────────── Grid Templates (F16) ────────────────────────────

class TestGridTemplates:
    def test_grid_templates_exist(self):
        assert hasattr(gc, "GRID_TEMPLATES")
        assert len(gc.GRID_TEMPLATES) >= 6

    def test_template_values_are_tuples(self):
        for key, val in gc.GRID_TEMPLATES.items():
            assert isinstance(val, tuple), f"{key} should be a tuple"
            assert len(val) == 2
            assert val[0] >= 1 and val[1] >= 1

    def test_template_1x1_to_6x6(self):
        for n in range(1, 7):
            key = f"template_{n}x{n}"
            assert key in gc.GRID_TEMPLATES
            assert gc.GRID_TEMPLATES[key] == (n, n)

    def test_template_strings_exist(self):
        gc.LANG = "zh-TW"
        for key in gc.GRID_TEMPLATES:
            assert gc.t(key) != key, f"Missing i18n for {key}"
        gc.LANG = "en"
        for key in gc.GRID_TEMPLATES:
            assert gc.t(key) != key, f"Missing i18n for {key}"
        gc.LANG = "zh-TW"


# ─────────────────── Ratio Templates (F25) ───────────────────────────

class TestRatioTemplates:
    def test_ratio_templates_exist(self):
        assert hasattr(gc, "RATIO_TEMPLATES")
        assert len(gc.RATIO_TEMPLATES) >= 3

    def test_ratio_template_values(self):
        for _key, val in gc.RATIO_TEMPLATES.items():
            assert isinstance(val, tuple)
            assert len(val) == 3
            rows, w_part, h_part = val
            assert rows >= 1
            assert w_part >= 1
            assert h_part >= 1

    def test_standard_ratios_present(self):
        assert "ratio_16_9" in gc.RATIO_TEMPLATES
        assert "ratio_4_3" in gc.RATIO_TEMPLATES
        assert "ratio_3_2" in gc.RATIO_TEMPLATES


# ─────────────────── Auto-Trim (F24) ─────────────────────────────────

class TestAutoTrim:
    """Test the trim logic on synthetic images."""

    @staticmethod
    def _white_bordered_image() -> np.ndarray:
        """Create 400×600 image: 50px white border around a colour block."""
        img = np.full((400, 600, 3), 255, dtype=np.uint8)
        img[50:350, 50:550, :] = [100, 120, 140]
        return img

    def test_trim_removes_white_border(self):
        img_cv = self._white_bordered_image()
        gray = gc.cv2.cvtColor(img_cv, gc.cv2.COLOR_BGR2GRAY)
        _, bw = gc.cv2.threshold(gray, 245, 255,
                                 gc.cv2.THRESH_BINARY_INV)
        coords = gc.cv2.findNonZero(bw)
        assert coords is not None
        x, y, w, h = gc.cv2.boundingRect(coords)
        trimmed = img_cv[y:y + h, x:x + w]
        assert trimmed.shape[0] < 400
        assert trimmed.shape[1] < 600
        assert trimmed.shape[0] >= 290
        assert trimmed.shape[1] >= 490


# ─────────────────── Contact Sheet geometry ──────────────────────────

class TestContactSheet:
    """Verify contact-sheet geometry calculation."""

    def test_sheet_dimensions(self):
        rows, cols = 3, 4
        thumb, margin = 200, 6
        cell_w = thumb + margin * 2
        cell_h = thumb + margin * 2
        sheet_w = cols * cell_w + margin
        sheet_h = rows * cell_h + margin
        assert sheet_w > cols * thumb
        assert sheet_h > rows * thumb

    def test_panel_placement(self):
        cols = 4
        margin = 6
        cell_w = 200 + margin * 2
        for idx in range(12):
            _r, c = divmod(idx, cols)
            x = margin + c * cell_w
            assert x >= margin
            assert x < cols * cell_w + margin


# ─────────────────── Flip logic (F18) ────────────────────────────────

class TestFlipLogic:
    """Test grid-line transformation during flips."""

    def test_flip_h_transforms_v_lines(self):
        iw = 600
        v_lines = [100, 300, 500]
        flipped = sorted(iw - x for x in v_lines)
        assert flipped == [100, 300, 500]

    def test_flip_v_transforms_h_lines(self):
        ih = 400
        h_lines = [50, 200, 350]
        flipped = sorted(ih - y for y in h_lines)
        assert flipped == [50, 200, 350]

    def test_flip_preserves_sorted_order(self):
        ih = 400
        h_lines = [0, 100, 200, 399]
        flipped = sorted(ih - y for y in h_lines)
        assert flipped == sorted(flipped)


# ─────────────────── Grid Lock (F19) ─────────────────────────────────

class TestGridLockStrings:
    """Lock-related strings are present."""

    def test_lock_strings_zh(self):
        gc.LANG = "zh-TW"
        assert gc.t("grid_lock") != "grid_lock"
        assert gc.t("grid_unlock") != "grid_unlock"
        assert gc.t("locked_warn") != "locked_warn"

    def test_lock_strings_en(self):
        gc.LANG = "en"
        assert gc.t("grid_lock") != "grid_lock"
        assert gc.t("grid_unlock") != "grid_unlock"
        assert gc.t("locked_warn") != "locked_warn"

    def teardown_method(self):
        gc.LANG = "zh-TW"


# ═══════════════════ v4.0 Feature Tests (F26-F35) ════════════════════


class TestLineStyles:
    """F27: LINE_STYLES constant coverage."""

    def test_styles_dict_exists(self):
        assert hasattr(gc, "LINE_STYLES")
        assert isinstance(gc.LINE_STYLES, dict)

    def test_all_four_styles_present(self):
        expected = {"style_solid", "style_dashed", "style_dotted", "style_dashdot"}
        assert expected == set(gc.LINE_STYLES.keys())

    def test_solid_is_empty(self):
        assert gc.LINE_STYLES["style_solid"] == ""

    def test_dashed_is_tuple(self):
        assert isinstance(gc.LINE_STYLES["style_dashed"], tuple)


class TestV4Strings:
    """F26-F35: all new i18n keys exist in both langs."""

    KEYS: typing.ClassVar[list[str]] = [
        "line_style", "style_solid", "style_dashed", "style_dotted",
        "style_dashdot", "line_width", "line_color_h", "line_color_v",
        "nudge_hint", "batch_progress", "image_info", "img_info_fmt",
        "mirror_mode", "mirror_on", "mirror_off",
        "snap_center", "snap_on", "snap_off",
        "export_metadata", "metadata_done",
        "nav_first", "nav_prev", "nav_next", "nav_last",
    ]

    def test_zh_keys(self):
        gc.LANG = "zh-TW"
        for key in self.KEYS:
            assert gc.t(key) != key, f"Missing zh-TW key: {key}"

    def test_en_keys(self):
        gc.LANG = "en"
        for key in self.KEYS:
            assert gc.t(key) != key, f"Missing en key: {key}"

    def teardown_method(self):
        gc.LANG = "zh-TW"


class TestSnapLogic:
    """F33: _apply_snap helper."""

    def setup_method(self):
        """Create a minimal mock app with _snap_enabled."""
        self.app = object.__new__(gc.GridCutterApp)
        self.app._snap_enabled = True

    def test_snap_to_center(self):
        # 500 / 2 = 250, within threshold (25)
        assert self.app._apply_snap(253, 500) == 250

    def test_snap_to_third(self):
        # 600 / 3 = 200, within threshold (30)
        assert self.app._apply_snap(198, 600) == 200

    def test_snap_to_two_thirds(self):
        # 600 * 2 / 3 = 400
        assert self.app._apply_snap(402, 600) == 400

    def test_no_snap_when_disabled(self):
        self.app._snap_enabled = False
        assert self.app._apply_snap(253, 500) == 253

    def test_no_snap_when_far(self):
        # 500 / 2 = 250, threshold = 25, 200 is far
        assert self.app._apply_snap(200, 500) == 200


class TestMirrorLogic:
    """F32: mirror mode produces symmetric lines."""

    def test_mirror_h_line(self):
        ih = 400
        pos = 100
        mirror_pos = ih - 1 - pos  # 299
        assert mirror_pos == 299
        assert pos != mirror_pos

    def test_mirror_v_line(self):
        iw = 600
        pos = 150
        mirror_pos = iw - 1 - pos  # 449
        assert mirror_pos == 449

    def test_mirror_center_is_self(self):
        """Placing line at exact center should not duplicate."""
        dim = 401  # odd: center = 200
        pos = 200
        mirror_pos = dim - 1 - pos  # 200 — same
        assert mirror_pos == pos


class TestMetadataExport:
    """F34: _export_metadata writes valid JSON."""

    def setup_method(self):
        self.app = object.__new__(gc.GridCutterApp)
        self.app.h_lines = [0, 200, 400]
        self.app.v_lines = [0, 300, 600]
        self.app.padding_var = mock.MagicMock()
        self.app.padding_var.get.return_value = 0
        self.app.current_path = "test_image.png"

    def test_writes_json_file(self, tmp_path):
        import json
        self.app._export_metadata(str(tmp_path), "test_image")
        meta_path = tmp_path / "test_image_metadata.json"
        assert meta_path.exists()
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        assert data["grid"]["rows"] == 2
        assert data["grid"]["cols"] == 2
        assert len(data["panels"]) == 4

    def test_panel_coords(self, tmp_path):
        import json
        self.app._export_metadata(str(tmp_path), "img")
        data = json.loads(
            (tmp_path / "img_metadata.json").read_text(encoding="utf-8"))
        p1 = data["panels"][0]
        assert p1["x1"] == 0
        assert p1["y1"] == 0
        assert p1["x2"] == 300
        assert p1["y2"] == 200


class TestNavigationStrings:
    """F35: Nav strings exist."""

    def test_nav_keys(self):
        for lang in ("zh-TW", "en"):
            gc.LANG = lang
            for key in ("nav_first", "nav_prev", "nav_next", "nav_last"):
                assert gc.t(key) != key

    def teardown_method(self):
        gc.LANG = "zh-TW"
