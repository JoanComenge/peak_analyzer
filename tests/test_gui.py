from __future__ import annotations

from pathlib import Path

import pytest

ctk = pytest.importorskip("customtkinter")
pytest.importorskip("matplotlib")

from peak_analyzer.gui import PeakAnalyzerApp  # noqa: E402

DATA_DIR = Path(__file__).parent / "data"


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
