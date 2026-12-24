"""Gràfic de l'espectre i de l'ajust gaussià."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np

from .fitting import FitResult, gaussian

# Una columna es considera de longitud d'ona (nm) si la mediana dels seus valors
# és gran; així es pot mostrar l'unitat a l'eix X només quan té sentit.
_WAVELENGTH_MEDIAN_THRESHOLD = 10.0


def _wavelength_label(x: np.ndarray) -> str:
    """Etiqueta de l'eix X, amb unitats si les dades semblen longituds d'ona (nm)."""
    if float(np.median(x)) > _WAVELENGTH_MEDIAN_THRESHOLD:
        return "Longitud d'ona (nm)"
    return "Longitud d'ona"


def plot_fit(
    x: np.ndarray,
    y: np.ndarray,
    result: FitResult,
    *,
    output: str | Path | None = None,
    show: bool = True,
):
    """Dibuixa les dades originals, la corba ajustada i el pic de la funció.

    Retorna la figura de matplotlib. Si ``output`` no és ``None``, desa la
    imatge (el format es dedueix de l'extensió). Si ``show`` és cert, obre la
    finestra del gràfic.
    """
    import matplotlib.pyplot as plt

    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    x_min, x_max = float(x.min()), float(x.max())
    if result.window_min is not None and result.window_max is not None:
        x_min = max(x_min, float(result.window_min))
        x_max = min(x_max, float(result.window_max))
    if x_max <= x_min:
        x_min, x_max = float(x.min()), float(x.max())
    grid = np.linspace(x_min, x_max, max(500, x.size * 2))
    fitted = gaussian(
        grid,
        result.y0,
        result.amplitude,
        result.mu,
        result.sigma,
        slope=result.baseline_slope,
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.plot(x, y, color="#1f77b4", linewidth=1.4, label="Espectre experimental")
    ax.plot(grid, fitted, color="#d62728", linewidth=2.0, label="Ajust gaussià")
    ax.scatter(
        [result.peak_x],
        [result.peak_height],
        color="#d62728",
        edgecolor="black",
        zorder=5,
        s=55,
        label=f"Pic ajustat (x = {result.peak_x:.3f}, y = {result.peak_height:.4f})",
    )
    ax.axvline(result.peak_x, color="#d62728", linestyle="--", linewidth=0.8, alpha=0.6)
    ax.set_xlabel(_wavelength_label(x))
    ax.set_ylabel("Absorbància")
    ax.set_title(
        f"Pic ajustat: x = {result.peak_x:.3f}  |  R² = {result.r_squared:.4f}"
    )
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(loc="best", fontsize=9)
    fig.tight_layout()

    if output is not None:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig


def plot_fits(
    series: Sequence[tuple[str | None, np.ndarray, np.ndarray, FitResult]],
    *,
    output: str | Path | None = None,
    show: bool = True,
):
    """Dibuixa diverses mostres i els seus ajustos en un sol gràfic.

    ``series`` és una seqüència de tuples ``(nom, x, y, resultat)``. Cada
    mostra es dibuixa amb un color propi: la corba experimental més fina i
    translúcida, i l'ajust gaussià discontinu i més gruixut, amb un marcador al
    pic ajustat. Retorna la figura de matplotlib.
    """
    import matplotlib.pyplot as plt

    if not series:
        raise ValueError("Cal com a mínim una sèrie per dibuixar.")

    color_cycle = (
        plt.rcParams["axes.prop_cycle"].by_key().get("color") or ["#1f77b4"]
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for index, (name, x, y, result) in enumerate(series):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        color = color_cycle[index % len(color_cycle)]
        x_min, x_max = float(x.min()), float(x.max())
        if result.window_min is not None and result.window_max is not None:
            x_min = max(x_min, float(result.window_min))
            x_max = min(x_max, float(result.window_max))
        if x_max <= x_min:
            x_min, x_max = float(x.min()), float(x.max())
        grid = np.linspace(x_min, x_max, max(500, x.size * 2))
        fitted = gaussian(
            grid,
            result.y0,
            result.amplitude,
            result.mu,
            result.sigma,
            slope=result.baseline_slope,
        )
        if name is not None:
            label = name
        elif len(series) == 1:
            label = "Espectre experimental"
        else:
            label = f"Mostra {index + 1}"

        ax.plot(x, y, color=color, linewidth=1.2, alpha=0.55, label=label)
        ax.plot(grid, fitted, color=color, linewidth=2.0, linestyle="--")
        ax.scatter(
            [result.peak_x],
            [result.peak_height],
            color=color,
            edgecolor="black",
            zorder=5,
            s=55,
        )
        ax.axvline(
            result.peak_x, color=color, linestyle="--", linewidth=0.8, alpha=0.35
        )

    ax.set_xlabel(_wavelength_label(np.asarray(series[0][1], dtype=float)))
    ax.set_ylabel("Absorbància")
    if len(series) == 1:
        result = series[0][3]
        ax.set_title(
            f"Pic ajustat: x = {result.peak_x:.3f}  |  R² = {result.r_squared:.4f}"
        )
    else:
        ax.set_title(f"Ajust gaussià de {len(series)} espectres")
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(loc="best", fontsize=9)
    fig.tight_layout()

    if output is not None:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(output_path, dpi=150, bbox_inches="tight")

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
