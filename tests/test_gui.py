from __future__ import annotations

import sys
from pathlib import Path

import pytest

ctk = pytest.importorskip("customtkinter")
pytest.importorskip("matplotlib")

from peak_analyzer.gui import _ASSETS_DIR, PeakAnalyzerApp  # noqa: E402

DATA_DIR = Path(__file__).parent / "data"


def test_icon_assets_exist():
    for name in ("icon.ico", "icon_full.png", "icon_small.png", "icon_original.jpg"):
        assert (_ASSETS_DIR / name).is_file()


def test_ico_contains_expected_sizes():
    image = pytest.importorskip("PIL.Image")
    ico = image.open(_ASSETS_DIR / "icon.ico")
    assert set(ico.info["sizes"]) == {
        (16, 16),
        (32, 32),
        (48, 48),
        (64, 64),
        (128, 128),
        (256, 256),
    }


def test_window_icon_is_applied():
    ctk.set_appearance_mode("light")
    app = PeakAnalyzerApp()
    try:
        assert app._icon_photo is not None or sys.platform == "win32"
    finally:
        app.destroy()


def test_gui_loads_and_analyzes_multi_sample_xlsx():
    ctk.set_appearance_mode("dark")
    app = PeakAnalyzerApp()

    try:
        app._open_file(DATA_DIR / "cvt29_mpa-peg.xlsx")
        assert len(app._sample_vars) == 9

        app._on_analyze()
        app.after(5000, app.destroy)
        app.mainloop()

        names = [row.name for row in app._last_results]
        assert names[0] == "100peg"
        assert names[-1] == "AuNP29"
        assert app._last_results[0].peak_x == pytest.approx(524.2321, abs=0.01)
    finally:
        try:
            app.destroy()
        except Exception:
            pass
