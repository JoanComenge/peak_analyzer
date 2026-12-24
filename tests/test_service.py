from __future__ import annotations

import csv

import numpy as np
import pytest
from test_peak_analyzer import _write_spectra_xlsx

from peak_analyzer import AnalysisError, analyze_file, export_summary_csv, gaussian
from peak_analyzer.service import to_analysis_row


def test_analyze_file_csv_single_spectrum(tmp_path):
    x = np.linspace(200.0, 800.0, 601)
    y = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    path = tmp_path / "espectre.csv"
    np.savetxt(path, np.column_stack([x, y]), delimiter=",", header="x,y", comments="")

    rows = analyze_file(path)

    assert len(rows) == 1
    assert rows[0].name == "espectre.csv"
    assert rows[0].peak_x == pytest.approx(480.0, abs=1e-3)
    assert rows[0].peak_height == pytest.approx(0.79, abs=0.01)
    assert rows[0].r_squared > 0.999


def test_analyze_file_xlsx_all_and_selected(tmp_path):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    y2 = gaussian(x, y0=0.03, amplitude=0.60, mu=520.0, sigma=25.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [("primera", x[::-1], y1[::-1]), ("segona", x[::-1], y2[::-1])],
    )

    rows = analyze_file(path)
    assert [row.name for row in rows] == ["primera", "segona"]
    assert rows[0].peak_x == pytest.approx(480.0, abs=1e-3)
    assert rows[1].peak_x == pytest.approx(520.0, abs=1e-3)

    subset = analyze_file(path, samples=["2"])
    assert [row.name for row in subset] == ["segona"]

    named = analyze_file(path, samples=["primera"])
    assert [row.name for row in named] == ["primera"]


def test_analyze_file_rejects_invalid_selection(tmp_path):
    x = np.linspace(200.0, 800.0, 121)
    y = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(path, [("primera", x, y), ("segona", x, y)])

    with pytest.raises(AnalysisError):
        analyze_file(path, samples=["3"])

    with pytest.raises(AnalysisError):
        analyze_file(path, samples=["inexistent"])


def test_analyze_file_reports_missing_file(tmp_path):
    with pytest.raises(AnalysisError):
        analyze_file(tmp_path / "no-existeix.csv")


def test_export_summary_csv(tmp_path):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    y2 = gaussian(x, 0.03, 0.60, 520.0, 25.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [("primera", x, y1), ("segona", x, y2)],
    )

    rows = analyze_file(path)
    output = tmp_path / "resum.csv"
    export_summary_csv(rows, output)

    assert output.exists()
    with output.open(newline="", encoding="utf-8") as handle:
        data = list(csv.reader(handle))
    assert data[0] == ["Mostra", "Pic (nm)", "Alçada", "FWHM", "R²"]
    assert [row[0] for row in data[1:]] == ["primera", "segona"]
    assert data[1][1] == "480.0000"
    assert data[2][1] == "520.0000"
    assert all("." in row[1] for row in data[1:])


def test_to_analysis_row_uses_default_name():
    from peak_analyzer import Spectrum, fit_gaussian_peak

    x = np.linspace(200.0, 800.0, 121)
    y = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    result = fit_gaussian_peak(x, y)
    spectrum = Spectrum(name=None, x=x, y=y)

    row = to_analysis_row(spectrum, result, default_name="espectre.csv")

    assert row.name == "espectre.csv"
    assert row.peak_x == result.peak_x
