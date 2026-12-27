"""Punt d'entrada de l'executable de Windows (només interfície gràfica)."""

from peak_analyzer.gui import run_gui

if __name__ == "__main__":
    raise SystemExit(run_gui())
