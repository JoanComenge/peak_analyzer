"""PEAK_ANALYZER: anàlisi d'espectres UV-visible mitjançant l'ajust d'un pic gaussià."""

from .fitting import FitError, FitResult, fit_gaussian_peak, gaussian
from .io import Spectrum, SpectrumParseError, read_spectra, read_spectrum
from .service import AnalysisError, AnalysisRow, analyze_file, export_summary_csv

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "AnalysisError",
    "AnalysisRow",
    "FitError",
    "FitResult",
    "Spectrum",
    "SpectrumParseError",
    "analyze_file",
    "export_summary_csv",
    "fit_gaussian_peak",
    "gaussian",
    "read_spectra",
    "read_spectrum",
]
