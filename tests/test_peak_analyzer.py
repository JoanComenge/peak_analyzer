from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import pytest
from openpyxl import Workbook

from peak_analyzer import (
    FitError,
    SpectrumParseError,
    fit_gaussian_peak,
    gaussian,
    read_spectra,
    read_spectrum,
)
from peak_analyzer.cli import main
from peak_analyzer.plot import plot_fit, plot_fits

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")

DATA_DIR = Path(__file__).parent / "data"


def _write_spectra_xlsx(path, blocks):
    """Crea un XLSX amb blocs de dues columnes: (nom, xs, ys)."""
    workbook = Workbook()
    worksheet = workbook.active
    for block_index, (name, xs, ys) in enumerate(blocks):
        first_col = block_index * 2
        worksheet.cell(row=1, column=first_col + 1, value=name)
        worksheet.cell(row=2, column=first_col + 1, value="Long.de onda (nm)")
        worksheet.cell(row=2, column=first_col + 2, value="Abs")
        for row_offset, (x, y) in enumerate(zip(xs, ys), start=3):
            worksheet.cell(row=row_offset, column=first_col + 1, value=float(x))
            worksheet.cell(row=row_offset, column=first_col + 2, value=float(y))
    workbook.save(path)


def _write_shared_x_xlsx(path, x, samples):
    """Crea un XLSX amb una columna x compartida i una columna y per mostra."""
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.cell(row=1, column=1, value="etiqueta")
    worksheet.cell(row=2, column=1, value="Long.de onda (nm)")
    for offset, (name, ys) in enumerate(samples, start=2):
        worksheet.cell(row=1, column=offset, value=name)
        worksheet.cell(row=2, column=offset, value="Abs")
        for row_offset, yi in enumerate(ys, start=3):
            worksheet.cell(row=row_offset, column=offset, value=float(yi))
    for row_offset, xi in enumerate(x, start=3):
        worksheet.cell(row=row_offset, column=1, value=float(xi))
    workbook.save(path)


def test_fit_recovers_exact_gaussian():
    x = np.linspace(200.0, 800.0, 601)
    y = gaussian(x, y0=0.05, amplitude=0.8, mu=500.0, sigma=35.0)

    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(500.0, abs=1e-3)
    assert result.peak_x == pytest.approx(500.0, abs=1e-3)
    assert result.amplitude == pytest.approx(0.8, rel=1e-3)
    assert result.sigma == pytest.approx(35.0, rel=1e-3)
    assert result.y0 == pytest.approx(0.05, abs=1e-3)
    assert result.peak_height == pytest.approx(0.85, abs=1e-3)
    assert result.fwhm == pytest.approx(35.0 * 2.354820045, rel=1e-3)
    assert result.r_squared == pytest.approx(1.0, abs=1e-6)
    assert result.baseline_slope == pytest.approx(0.0, abs=1e-6)


def test_fit_local_peak_with_sloped_baseline_and_uv_background():
    x = np.linspace(300.0, 800.0, 501)
    uv_background = 0.30 * np.exp(-(x - 300.0) / 45.0)
    linear_baseline = 0.16 - 0.0008 * (x - 525.0)
    peak = 0.23 * np.exp(-((x - 525.0) ** 2) / (2.0 * 28.0**2))
    y = uv_background + linear_baseline + peak

    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(525.0, abs=2.0)
    assert result.sigma == pytest.approx(28.0, rel=0.1)
    assert result.y0 == pytest.approx(0.16, abs=0.02)
    assert result.baseline_slope == pytest.approx(-8e-4, abs=3e-4)
    assert result.r_squared > 0.9999


def test_fit_recovers_linear_baseline():
    x = np.linspace(200.0, 800.0, 301)
    y = gaussian(x, 0.12, 0.25, 525.0, 30.0, slope=-6e-4)

    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(525.0, abs=1e-3)
    assert result.sigma == pytest.approx(30.0, rel=1e-3)
    assert result.y0 == pytest.approx(0.12, abs=1e-3)
    assert result.amplitude == pytest.approx(0.25, rel=1e-3)
    assert result.baseline_slope == pytest.approx(-6e-4, abs=1e-6)
    assert result.peak_height == pytest.approx(0.37, abs=1e-3)
    assert result.r_squared == pytest.approx(1.0, abs=1e-6)
    assert result.peak_x < result.mu
    assert result.peak_height > result.y0 + result.amplitude


def test_peak_position_is_maximum_of_sloped_fit():
    x = np.linspace(200.0, 800.0, 1201)
    y = gaussian(x, y0=0.5, amplitude=1.0, mu=530.0, sigma=30.0, slope=-0.004)

    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(530.0, abs=1e-3)
    assert result.baseline_slope == pytest.approx(-0.004, abs=1e-5)
    assert result.peak_x < result.mu
    dense_x = np.linspace(result.window_min, result.window_max, 20001)
    dense_y = gaussian(
        dense_x,
        result.y0,
        result.amplitude,
        result.mu,
        result.sigma,
        slope=result.baseline_slope,
    )
    assert result.peak_x == pytest.approx(float(dense_x[np.argmax(dense_y)]), abs=0.05)
    assert result.peak_height == pytest.approx(float(np.max(dense_y)), abs=1e-4)


def test_fit_auto_ignores_second_peak():
    x = np.linspace(200.0, 800.0, 601)
    main_peak = gaussian(x, y0=0.03, amplitude=1.0, mu=350.0, sigma=20.0)
    second_peak = gaussian(x, y0=0.0, amplitude=0.7, mu=600.0, sigma=30.0)
    y = main_peak + second_peak

    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(350.0, abs=0.5)
    assert result.amplitude == pytest.approx(1.0, abs=0.02)
    assert result.sigma == pytest.approx(20.0, abs=1.0)
    assert result.r_squared > 0.9999
    assert result.window_min is not None and result.window_max is not None
    assert result.window_min < result.mu < result.window_max
    assert result.window_min > 200.0
    assert result.window_max < 500.0


def test_fit_returns_fitted_peak_not_raw_max_with_noise():
    rng = np.random.default_rng(1234)
    x = np.linspace(200.0, 800.0, 1201)
    y = gaussian(x, y0=0.02, amplitude=0.9, mu=420.0, sigma=25.0)
    y = y + rng.normal(0.0, 0.004, size=x.size)

    raw_peak_x = x[np.argmax(y)]
    result = fit_gaussian_peak(x, y)

    assert result.mu == pytest.approx(420.0, abs=0.5)
    assert result.peak_height == pytest.approx(0.92, abs=0.01)
    assert result.r_squared > 0.995
    # El resultat prové de la funció ajustada, no del punt més alt de les dades.
    assert result.peak_height < float(y.max())
    assert abs(result.mu - 420.0) <= abs(raw_peak_x - 420.0) + 0.5


def test_fit_with_window_isolates_main_peak():
    x = np.linspace(200.0, 800.0, 1201)
    main_peak = gaussian(x, y0=0.03, amplitude=1.0, mu=350.0, sigma=20.0)
    second_peak = gaussian(x, y0=0.0, amplitude=0.7, mu=600.0, sigma=30.0)
    y = main_peak + second_peak

    result = fit_gaussian_peak(x, y, window=150.0)

    assert result.mu == pytest.approx(350.0, abs=0.5)
    assert result.amplitude == pytest.approx(1.0, abs=0.02)
    assert result.sigma == pytest.approx(20.0, abs=1.0)
    assert result.r_squared > 0.999


def test_fit_rejects_bad_input():
    x = np.linspace(200.0, 800.0, 100)
    with pytest.raises(FitError):
        fit_gaussian_peak(x, np.full_like(x, 0.5))
    with pytest.raises(FitError):
        fit_gaussian_peak(x, np.ones(x.size), window=-1.0)
    with pytest.raises(FitError):
        fit_gaussian_peak(x, np.ones(x.size), window=0.1)
    with pytest.raises(FitError):
        fit_gaussian_peak(x[:3], np.ones(3))


def test_read_csv_comma_with_header(tmp_path):
    path = tmp_path / "espectre.csv"
    path.write_text(
        "Wavelength (nm),Absorbance\n"
        "500,0.4\n"
        "300,0.1\n"
        "400,0.8\n",
        encoding="utf-8",
    )

    x, y = read_spectrum(path)

    np.testing.assert_allclose(x, [300.0, 400.0, 500.0])
    np.testing.assert_allclose(y, [0.1, 0.8, 0.4])


def test_read_csv_semicolon_and_decimal_comma(tmp_path):
    path = tmp_path / "espectre.csv"
    path.write_text(
        "Longitud;Absorbància\n"
        "# comentari\n"
        "200,5;0,010\n"
        "250,0;0,250\n"
        "300,5;0,900\n"
        "350,0;0,100\n",
        encoding="utf-8",
    )

    x, y = read_spectrum(path)

    np.testing.assert_allclose(x, [200.5, 250.0, 300.5, 350.0])
    np.testing.assert_allclose(y, [0.01, 0.25, 0.9, 0.1])


def test_read_csv_tab_and_errors(tmp_path):
    path = tmp_path / "espectre.txt"
    path.write_text("400\t0.2\n500\t0.8\n600\t0.3\n", encoding="utf-8")
    x, y = read_spectrum(path)
    np.testing.assert_allclose(x, [400.0, 500.0, 600.0])
    np.testing.assert_allclose(y, [0.2, 0.8, 0.3])

    too_short = tmp_path / "curt.csv"
    too_short.write_text("x,y\n400,0.2\n", encoding="utf-8")
    with pytest.raises(SpectrumParseError):
        read_spectrum(too_short)

    with pytest.raises(SpectrumParseError):
        read_spectrum(tmp_path / "no-existeix.csv")


def test_cli_fit_and_plot_output(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 601)
    y = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    csv_path = tmp_path / "espectre.csv"
    np.savetxt(
        csv_path,
        np.column_stack([x, y]),
        delimiter=",",
        header="x,y",
        comments="",
    )

    exit_code = main(["fit", str(csv_path), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Longitud d'ona del pic:      480.0000" in captured.out
    assert "Centre gaussià (mu):         480.0000" in captured.out
    assert "R²:" in captured.out
    assert "Resum dels pics" in captured.out
    assert any(
        line.startswith("espectre.csv") and "480.0000" in line
        for line in captured.out.splitlines()
    )

    png_path = tmp_path / "plots" / "ajust.png"
    exit_code = main(
        ["fit", str(csv_path), "-o", str(png_path), "--no-show"]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    assert png_path.exists() and png_path.stat().st_size > 0
    assert "Gràfic desat a:" in captured.out


def test_cli_reports_errors(tmp_path, capsys):
    bad = tmp_path / "dolent.csv"
    bad.write_text("x,y\n", encoding="utf-8")

    exit_code = main(["fit", str(bad), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Error:" in captured.err


def test_plot_fit_returns_figure(tmp_path):
    x = np.linspace(200.0, 800.0, 301)
    y = gaussian(x, 0.1, 0.8, 500.0, 40.0)
    result = fit_gaussian_peak(x, y)

    output = tmp_path / "figura.png"
    fig = plot_fit(x, y, result, output=output, show=False)

    assert output.exists() and output.stat().st_size > 0
    assert fig.axes
    assert result.window_min is not None and result.window_max is not None
    fitted_line = next(
        line for line in fig.axes[0].lines if line.get_label() == "Ajust gaussià"
    )
    fitted_x = fitted_line.get_xdata()
    assert fitted_x.min() == pytest.approx(result.window_min)
    assert fitted_x.max() == pytest.approx(result.window_max)
    assert fitted_x.max() - fitted_x.min() < x.max() - x.min()
    assert f"x = {result.peak_x:.3f}" in fig.axes[0].get_title()


def test_read_xlsx_multiple_samples(tmp_path):
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [
            ("mostra 1", [500.0, 300.0, 400.0], [0.4, 0.1, 0.8]),
            ("mostra 2", [600.0, 400.0, 500.0], [0.2, 0.5, 0.9]),
        ],
    )

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["mostra 1", "mostra 2"]
    np.testing.assert_allclose(spectra[0].x, [300.0, 400.0, 500.0])
    np.testing.assert_allclose(spectra[0].y, [0.1, 0.8, 0.4])
    np.testing.assert_allclose(spectra[1].x, [400.0, 500.0, 600.0])
    np.testing.assert_allclose(spectra[1].y, [0.5, 0.9, 0.2])

    # read_spectrum es manté compatible i retorna el primer espectre.
    x, y = read_spectrum(path)
    np.testing.assert_allclose(x, [300.0, 400.0, 500.0])
    np.testing.assert_allclose(y, [0.1, 0.8, 0.4])


def test_read_xlsx_changes_dimensions(tmp_path):
    path = tmp_path / "espectres.xlsx"
    xs = np.linspace(200.0, 800.0, 101)
    ys = gaussian(xs, 0.04, 0.75, 480.0, 30.0)
    _write_spectra_xlsx(
        path,
        [
            ("1_dil1:4", xs[::-1], ys[::-1]),
            ("2_dil1:4", xs[::-1], ys[::-1]),
        ],
    )

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["1_dil1:4", "2_dil1:4"]
    for spectrum in spectra:
        np.testing.assert_allclose(spectrum.x, xs)
        np.testing.assert_allclose(spectrum.y, ys)


def test_read_xlsx_shared_x_format(tmp_path):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    y2 = gaussian(x, 0.03, 0.60, 520.0, 25.0)
    path = tmp_path / "compartit.xlsx"
    _write_shared_x_xlsx(path, x[::-1], [("1", y1[::-1]), ("2", y2[::-1])])

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["1", "2"]
    for spectrum in spectra:
        np.testing.assert_allclose(spectrum.x, x)
    np.testing.assert_allclose(spectra[0].y, y1)
    np.testing.assert_allclose(spectra[1].y, y2)


def test_cli_shared_x_xlsx_report_all_samples(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    y2 = gaussian(x, 0.03, 0.60, 520.0, 25.0)
    path = tmp_path / "compartit.xlsx"
    _write_shared_x_xlsx(path, x[::-1], [("1", y1[::-1]), ("2", y2[::-1])])

    exit_code = main(["fit", str(path), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.count("Resultat de l'ajust gaussià") == 2
    summary = captured.out.split("Resum dels pics", 1)[1]
    lines = summary.splitlines()
    assert any(line.startswith("1") and "480.0000" in line for line in lines)
    assert any(line.startswith("2") and "520.0000" in line for line in lines)


def test_read_csv_shared_x_format(tmp_path):
    x = np.linspace(200.0, 800.0, 21)
    y1 = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    y2 = gaussian(x, 0.03, 0.60, 520.0, 25.0)
    path = tmp_path / "compartit.csv"
    lines = ["Long.de onda (nm),mostra A,mostra B"]
    for xi, a, b in zip(x, y1, y2):
        lines.append(f"{xi:.10f},{a:.10f},{b:.10f}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["mostra A", "mostra B"]
    for spectrum in spectra:
        np.testing.assert_allclose(spectrum.x, x)
    np.testing.assert_allclose(spectra[0].y, y1)
    np.testing.assert_allclose(spectra[1].y, y2)


def test_read_csv_shared_x_semicolon_decimal_comma(tmp_path):
    x = np.linspace(200.0, 800.0, 21)
    y1 = gaussian(x, 0.04, 0.75, 480.0, 30.0)
    y2 = gaussian(x, 0.03, 0.60, 520.0, 25.0)
    path = tmp_path / "compartit.csv"
    lines = ["Long.de onda (nm);mostra A;mostra B"]
    for xi, a, b in zip(x, y1, y2):
        lines.append(
            f"{xi:.10f}".replace(".", ",")
            + ";"
            + f"{a:.10f}".replace(".", ",")
            + ";"
            + f"{b:.10f}".replace(".", ",")
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["mostra A", "mostra B"]
    np.testing.assert_allclose(spectra[0].y, y1)
    np.testing.assert_allclose(spectra[1].y, y2)


def test_read_xlsx_fallback_name_and_errors(tmp_path):
    path = tmp_path / "sense_nom.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    for row, (x, y) in enumerate([(500, 0.4), (400, 0.8), (300, 0.1)], start=1):
        worksheet.cell(row=row, column=1, value=x)
        worksheet.cell(row=row, column=2, value=y)
    workbook.save(path)

    spectra = read_spectra(path)
    assert len(spectra) == 1
    assert spectra[0].name == "A:B"

    too_short = tmp_path / "curt.xlsx"
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.cell(row=1, column=1, value=400)
    worksheet.cell(row=1, column=2, value=0.2)
    workbook.save(too_short)
    with pytest.raises(SpectrumParseError):
        read_spectra(too_short)

    corrupt = tmp_path / "corrupte.xlsx"
    corrupt.write_text("això no és un Excel", encoding="utf-8")
    with pytest.raises(SpectrumParseError):
        read_spectra(corrupt)

    with pytest.raises(SpectrumParseError):
        read_spectra(tmp_path / "no-existeix.xlsx")


def test_read_xls_multiple_samples():
    path = DATA_DIR / "espectre.xls"

    spectra = read_spectra(path)

    assert [spectrum.name for spectrum in spectra] == ["mostra A", "mostra B"]
    np.testing.assert_allclose(
        spectra[0].x, [300.0, 350.0, 400.0, 450.0, 500.0, 550.0]
    )
    np.testing.assert_allclose(
        spectra[0].y, [0.04, 0.10, 0.30, 0.62, 0.25, 0.06]
    )
    np.testing.assert_allclose(
        spectra[1].y, [0.05, 0.22, 0.72, 0.45, 0.18, 0.05]
    )


def test_cli_xlsx_all_samples_and_selection(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    y2 = gaussian(x, y0=0.03, amplitude=0.60, mu=520.0, sigma=25.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [("primera", x[::-1], y1[::-1]), ("segona", x[::-1], y2[::-1])],
    )

    exit_code = main(["fit", str(path), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Mostra: primera" in captured.out
    assert "Mostra: segona" in captured.out
    assert captured.out.count("Resultat de l'ajust gaussià") == 2
    assert "Longitud d'ona del pic:      480.0000" in captured.out
    assert "Longitud d'ona del pic:      520.0000" in captured.out
    assert "Pendent de la base (b):" in captured.out

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "2"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Mostra: segona" in captured.out
    assert "Mostra: primera" not in captured.out

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "primera"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Mostra: primera" in captured.out
    assert "Mostra: segona" not in captured.out

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "1", "segona"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.count("Resultat de l'ajust gaussià") == 2

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "3"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "La mostra 3 no existeix" in captured.err
    assert "primera" in captured.err

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "inexistent"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "No s'ha trobat cap mostra amb el nom 'inexistent'" in captured.err

    png_path = tmp_path / "plots" / "combinat.png"
    exit_code = main(
        [
            "fit",
            str(path),
            "--sample",
            "primera",
            "segona",
            "-o",
            str(png_path),
            "--no-show",
        ]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    assert png_path.exists() and png_path.stat().st_size > 0
    assert "Gràfic desat a:" in captured.out


def test_cli_summary_table_lists_each_sample(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    y2 = gaussian(x, y0=0.03, amplitude=0.60, mu=520.0, sigma=25.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [("primera", x[::-1], y1[::-1]), ("segona", x[::-1], y2[::-1])],
    )

    exit_code = main(["fit", str(path), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 0
    summary = captured.out.split("Resum dels pics", 1)[1]
    row1 = next(line for line in summary.splitlines() if line.startswith("primera"))
    row2 = next(line for line in summary.splitlines() if line.startswith("segona"))
    assert "480.0000" in row1
    assert "520.0000" in row2
    assert "Pic (nm)" in summary and "Alçada" in summary and "R²" in summary

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "2"])
    captured = capsys.readouterr()
    assert exit_code == 0
    summary = captured.out.split("Resum dels pics", 1)[1]
    assert "segona" in summary
    assert "primera" not in summary


def test_cli_csv_output(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 121)
    y1 = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    y2 = gaussian(x, y0=0.03, amplitude=0.60, mu=520.0, sigma=25.0)
    path = tmp_path / "espectres.xlsx"
    _write_spectra_xlsx(
        path,
        [("primera", x[::-1], y1[::-1]), ("segona", x[::-1], y2[::-1])],
    )
    csv_path = tmp_path / "resum.csv"

    exit_code = main(["fit", str(path), "--no-plot", "--csv", str(csv_path)])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert csv_path.exists()
    assert "Taula CSV desada a:" in captured.out

    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows[0] == ["Mostra", "Pic (nm)", "Alçada", "FWHM", "R²"]
    assert len(rows) == 3
    assert [row[0] for row in rows[1:]] == ["primera", "segona"]
    assert rows[1][1] == "480.0000"
    assert rows[2][1] == "520.0000"
    assert all(len(row) == 5 for row in rows)
    assert all("." in row[1] for row in rows[1:])

    # La selecció de mostres també s'aplica al CSV.
    subset_path = tmp_path / "subconjunt.csv"
    exit_code = main(
        [
            "fit",
            str(path),
            "--no-plot",
            "--sample",
            "2",
            "--csv",
            str(subset_path),
        ]
    )
    assert exit_code == 0
    with subset_path.open(newline="", encoding="utf-8") as handle:
        subset_rows = list(csv.reader(handle))
    assert [row[0] for row in subset_rows[1:]] == ["segona"]


def test_cli_csv_output_single_spectrum_uses_filename(tmp_path, capsys):
    x = np.linspace(200.0, 800.0, 121)
    y = gaussian(x, y0=0.04, amplitude=0.75, mu=480.0, sigma=30.0)
    spectrum_path = tmp_path / "espectre.csv"
    np.savetxt(
        spectrum_path,
        np.column_stack([x, y]),
        delimiter=",",
        header="x,y",
        comments="",
    )
    csv_path = tmp_path / "resum.csv"

    exit_code = main(
        ["fit", str(spectrum_path), "--no-plot", "--csv", str(csv_path)]
    )
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Taula CSV desada a:" in captured.out

    with csv_path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.reader(handle))
    assert rows[1][0] == "espectre.csv"
    assert rows[1][1] == "480.0000"


def test_example_xlsx_all_samples_and_summary(capsys):
    path = DATA_DIR / "cvt29_mpa-peg.xlsx"
    spectra = read_spectra(path)
    assert [spectrum.name for spectrum in spectra] == [
        "100peg",
        "80peg",
        "50peg",
        "0peg",
        "100peg_conc_1:50",
        "80peg_conc_1:50",
        "50peg_conc_1:50",
        "0peg_conc_1:50",
        "AuNP29",
    ]

    exit_code = main(["fit", str(path), "--no-plot"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert captured.out.count("Resultat de l'ajust gaussià") == 9
    summary = captured.out.split("Resum dels pics", 1)[1]
    lines = summary.splitlines()
    assert any(line.startswith("100peg") and "524.2321" in line for line in lines)
    assert any(line.startswith("AuNP29") and "521.1103" in line for line in lines)


def test_cli_sample_option_rejected_on_csv(tmp_path, capsys):
    path = tmp_path / "espectre.csv"
    path.write_text("400,0.2\n500,0.8\n600,0.3\n", encoding="utf-8")

    exit_code = main(["fit", str(path), "--no-plot", "--sample", "1"])
    captured = capsys.readouterr()
    assert exit_code == 1
    assert "--sample" in captured.err


def test_plot_fits_combined(tmp_path):
    x = np.linspace(200.0, 800.0, 301)
    y1 = gaussian(x, 0.1, 0.8, 500.0, 40.0)
    y2 = gaussian(x, 0.05, 0.6, 350.0, 25.0)
    r1 = fit_gaussian_peak(x, y1)
    r2 = fit_gaussian_peak(x, y2)

    output = tmp_path / "combinat.png"
    fig = plot_fits(
        [("mostra 1", x, y1, r1), ("mostra 2", x, y2, r2)],
        output=output,
        show=False,
    )

    assert output.exists() and output.stat().st_size > 0
    assert fig.axes
    legend_texts = [text.get_text() for text in fig.axes[0].get_legend().get_texts()]
    assert legend_texts == ["mostra 1", "mostra 2"]
    fitted_lines = [
        line
        for line in fig.axes[0].lines
        if line.get_linestyle() == "--" and line.get_linewidth() == 2.0
    ]
    assert len(fitted_lines) == 2
    for line, result in zip(fitted_lines, (r1, r2)):
        fitted_x = line.get_xdata()
        assert fitted_x.min() == pytest.approx(result.window_min)
        assert fitted_x.max() == pytest.approx(result.window_max)
