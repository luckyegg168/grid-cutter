"""
Unit tests for GridCutter v2.

Covers:
- Translation function
- Recent-file helpers
- GridDetector engine
- Export format mapping
"""

from __future__ import annotations

import os
import sys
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
