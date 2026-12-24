"""Lògica de negoci compartida entre la CLI i la interfície gràfica.

Aquest mòdul no depèn de cap biblioteca de GUI: s'hi reuneix l'anàlisi d'un
fitxer i l'exportació de la taula resum, de manera que la CLI i la GUI facin
servir exactament el mateix camí de codi.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .fitting import FitError, FitResult, fit_gaussian_peak
from .io import Spectrum, SpectrumParseError, read_spectra


class AnalysisError(RuntimeError):
    """Error de nivell d'aplicació en analitzar un fitxer."""


@dataclass(frozen=True)
class AnalysisRow:
    """Resultat de l'anàlisi d'una mostra."""

    name: str
    x: np.ndarray
    y: np.ndarray
    result: FitResult

    @property
    def peak_x(self) -> float:
        return self.result.peak_x

    @property
    def peak_height(self) -> float:
        return self.result.peak_height

    @property
    def fwhm(self) -> float:
        return self.result.fwhm

    @property
    def r_squared(self) -> float:
        return self.result.r_squared


def _selected_spectra(
    spectra: list[Spectrum], samples: list[str] | None
) -> list[Spectrum]:
    """Retorna els espectres a analitzar segons la selecció de mostres.

    ``samples`` és una llista de números (1-based) o noms exactes de mostra.
    Si és ``None``, es retornen totes les mostres.
    """
    if samples is None:
        return list(spectra)

    if len(spectra) == 1 and spectra[0].name is None:
        raise AnalysisError(
            "La selecció de mostres només es pot fer servir amb fitxers que "
            "continguin diverses mostres."
        )

    selected: list[Spectrum] = []
    for token in samples:
        token = token.strip()
        if not token:
            continue
        if token.isdigit():
            index = int(token)
            if not 1 <= index <= len(spectra):
                raise AnalysisError(
                    f"La mostra {token} no existeix; el fitxer en té "
                    f"{len(spectra)}."
                )
            chosen = spectra[index - 1]
        else:
            chosen = next(
                (spectrum for spectrum in spectra if spectrum.name == token), None
            )
            if chosen is None:
                raise AnalysisError(
                    f"No s'ha trobat cap mostra amb el nom '{token}'."
                )
        if all(chosen is not existing for existing in selected):
            selected.append(chosen)

    if not selected:
        raise AnalysisError("Cal indicar com a mínim una mostra.")
    return selected


def analyze_file(
    path: str | Path,
    samples: list[str] | None = None,
    window: float | None = None,
) -> list[AnalysisRow]:
    """Llegeix un fitxer i ajusta el pic gaussià de les mostres demanades.

    Llegeix el fitxer (CSV, XLS o XLSX) amb :func:`peak_analyzer.io.read_spectra`,
    selecciona les mostres indicades (o totes si ``samples`` és ``None``) i
    ajusta cada espectre amb :func:`peak_analyzer.fitting.fit_gaussian_peak`.

    Retorna una llista d'``AnalysisRow``, una per mostra analitzada. Les mostres
    que no es poden ajustar s'ometen i es recullen a ``errors``, perquè la
    persona que crida pugui informar-ne sense aturar la resta.
    """
    path = Path(path)
    try:
        spectra = read_spectra(path)
    except SpectrumParseError as exc:
        raise AnalysisError(str(exc)) from exc

    selected = _selected_spectra(spectra, samples)

    rows: list[AnalysisRow] = []
    for spectrum in selected:
        try:
            result = fit_gaussian_peak(spectrum.x, spectrum.y, window=window)
        except FitError as exc:
            name = spectrum.name if spectrum.name is not None else str(path)
            raise AnalysisError(f"Mostra '{name}': {exc}") from exc
        name = spectrum.name if spectrum.name is not None else path.name
        rows.append(AnalysisRow(name=name, x=spectrum.x, y=spectrum.y, result=result))

    return rows


def to_analysis_row(
    spectrum: Spectrum,
    result: FitResult,
    default_name: str = "espectre",
) -> AnalysisRow:
    """Converteix un parell ``(Spectrum, FitResult)`` de la CLI en ``AnalysisRow``."""
    name = spectrum.name if spectrum.name is not None else default_name
    return AnalysisRow(name=name, x=spectrum.x, y=spectrum.y, result=result)


def summary_rows(rows: list[AnalysisRow]) -> list[list[str]]:
    """Converteix els resultats en files de text per a la taula resum."""
    return [
        [
            row.name,
            f"{row.peak_x:.4f}",
            f"{row.peak_height:.6f}",
            f"{row.fwhm:.4f}",
            f"{row.r_squared:.6f}",
        ]
        for row in rows
    ]


def export_summary_csv(rows: list[AnalysisRow], path: str | Path) -> None:
    """Desa la taula resum dels pics en format CSV.

    Columnes: ``Mostra``, ``Pic (nm)``, ``Alçada``, ``FWHM``, ``R²``; separador
    coma i decimals amb punt, amb codificació UTF-8.
    """
    csv_path = Path(path)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Mostra", "Pic (nm)", "Alçada", "FWHM", "R²"])
        for row in summary_rows(rows):
            writer.writerow(row)
