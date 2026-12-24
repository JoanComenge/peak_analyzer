"""Interfície gràfica (CustomTkinter) de PEAK_ANALYZER.

Aquest mòdul només s'encarrega de la presentació: tota la lògica d'anàlisi
viu a :mod:`peak_analyzer.service`. La lectura i l'ajust s'executen en un fil
a part per no congelar la finestra, i el fil no toca mai els widgets: els
resultats es tornen al fil principal amb ``after()``.
"""

from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any

import customtkinter as ctk
import matplotlib
import numpy as np

matplotlib.use("Agg")

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .fitting import gaussian
from .service import AnalysisError, AnalysisRow, analyze_file, export_summary_csv

# Amplada de la columna lateral, en píxels.
_SIDEBAR_WIDTH = 300
# Extensions admeses pel selector de fitxers.
_FILE_TYPES = [
    ("Espectres (CSV, XLS, XLSX)", "*.csv *.xls *.xlsx"),
    ("Fulls de càlcul", "*.xls *.xlsx"),
    ("Text (CSV)", "*.csv"),
    ("Tots els fitxers", "*.*"),
]
# Sumari: capçaleres de les columnes.
_SUMMARY_HEADERS = ("Mostra", "Pic (nm)", "Alçada", "FWHM", "R²")


def _plot_colors(appearance_mode: str) -> dict[str, Any]:
    """Colors del gràfic adaptats al mode d'aparença de la finestra."""
    if appearance_mode == "dark":
        return {
            "figure_bg": "#2b2b2b",
            "axes_bg": "#333333",
            "text": "#dce4ee",
            "grid": "#5a5a5a",
            "accent": "#1f6aa5",
        }
    return {
        "figure_bg": "#f2f2f2",
        "axes_bg": "#ffffff",
        "text": "#1a1a1a",
        "grid": "#cccccc",
        "accent": "#1f6aa5",
    }


class PeakAnalyzerApp(ctk.CTk):
    """Finestra principal de l'aplicació."""

    def __init__(self, spectrum: str | Path | None = None) -> None:
        super().__init__()

        self.title("PEAK_ANALYZER — Analitzador d'espectres UV-visible")
        self.geometry("1180x760")
        self.minsize(860, 560)

        self._appearance_mode = ctk.get_appearance_mode()
        self._current_path: Path | None = None
        self._sample_vars: dict[str, ctk.BooleanVar] = {}
        self._last_results: list[AnalysisRow] = []
        self._busy = False
        self._worker: threading.Thread | None = None

        self._build_layout()

        if spectrum is not None:
            self._open_file(Path(spectrum))

    # ------------------------------------------------------------------ layout

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=_SIDEBAR_WIDTH)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=_SIDEBAR_WIDTH, corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="PEAK_ANALYZER",
            font=ctk.CTkFont(size=20, weight="bold"),
        ).grid(row=0, column=0, padx=15, pady=(20, 0), sticky="w")

        ctk.CTkLabel(
            sidebar,
            text="Anàlisi d'espectres UV-visible",
            font=ctk.CTkFont(size=13),
            text_color=("gray40", "gray60"),
        ).grid(row=1, column=0, padx=15, pady=(2, 16), sticky="w")

        self.open_button = ctk.CTkButton(
            sidebar,
            text="Obrir fitxer",
            command=self._on_open,
            height=36,
        )
        self.open_button.grid(row=2, column=0, padx=15, pady=(0, 8), sticky="ew")

        self.file_label = ctk.CTkLabel(
            sidebar,
            text="Cap fitxer obert",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
            wraplength=_SIDEBAR_WIDTH - 30,
            justify="left",
            anchor="w",
        )
        self.file_label.grid(row=3, column=0, padx=15, pady=(0, 16), sticky="ew")

        self.samples_label = ctk.CTkLabel(
            sidebar,
            text="Mostres",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.samples_label.grid(row=4, column=0, padx=15, pady=(0, 6), sticky="w")

        self.samples_frame = ctk.CTkScrollableFrame(sidebar, height=220)
        self.samples_frame.grid(row=5, column=0, padx=15, pady=(0, 16), sticky="nsew")
        self.samples_frame.grid_columnconfigure(0, weight=1)
        self._samples_hint = ctk.CTkLabel(
            self.samples_frame,
            text="Obre un fitxer per veure\nles mostres disponibles.",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
            justify="left",
            anchor="w",
        )
        self._samples_hint.grid(row=0, column=0, padx=6, pady=6, sticky="w")

        self.analyze_button = ctk.CTkButton(
            sidebar,
            text="Analitzar",
            command=self._on_analyze,
            height=40,
            fg_color="#1f6aa5",
            hover_color="#1a5b8c",
        )
        self.analyze_button.grid(row=7, column=0, padx=15, pady=(0, 8), sticky="ew")

        export_row = ctk.CTkFrame(sidebar, fg_color="transparent")
        export_row.grid(row=8, column=0, padx=15, pady=(0, 12), sticky="ew")
        export_row.grid_columnconfigure((0, 1), weight=1)
        self.export_csv_button = ctk.CTkButton(
            export_row,
            text="Desar CSV",
            command=self._on_export_csv,
            height=32,
        )
        self.export_csv_button.grid(row=0, column=0, padx=(0, 4), sticky="ew")
        self.export_plot_button = ctk.CTkButton(
            export_row,
            text="Desar gràfic",
            command=self._on_export_plot,
            height=32,
        )
        self.export_plot_button.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        self.progress = ctk.CTkProgressBar(sidebar, mode="indeterminate", height=6)
        self.progress.grid(row=9, column=0, padx=15, pady=(0, 8), sticky="ew")
        self.progress.set(0)

        self.status_label = ctk.CTkLabel(
            sidebar,
            text="Preparat.",
            font=ctk.CTkFont(size=12),
            text_color=("gray40", "gray60"),
            anchor="w",
            justify="left",
        )
        self.status_label.grid(row=10, column=0, padx=15, pady=(0, 14), sticky="ew")

    def _build_main(self) -> None:
        main = ctk.CTkFrame(self, corner_radius=0)
        main.grid(row=0, column=1, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(0, weight=3)
        main.grid_rowconfigure(1, weight=2)

        self.plot_frame = ctk.CTkFrame(main, corner_radius=8)
        self.plot_frame.grid(row=0, column=0, padx=15, pady=(15, 8), sticky="nsew")
        self.plot_frame.grid_columnconfigure(0, weight=1)
        self.plot_frame.grid_rowconfigure(0, weight=1)

        self.figure = Figure(figsize=(7, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.plot_frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self._show_empty_plot()

        self.summary_frame = ctk.CTkFrame(main, corner_radius=8)
        self.summary_frame.grid(row=1, column=0, padx=15, pady=(8, 15), sticky="nsew")
        self.summary_frame.grid_columnconfigure(0, weight=1)
        self.summary_frame.grid_rowconfigure(0, weight=1)
        self._show_empty_summary()

    # ------------------------------------------------------------ gestió d'arxius

    def _on_open(self) -> None:
        selected = filedialog.askopenfilename(
            title="Selecciona un espectre",
            filetypes=_FILE_TYPES,
        )
        if not selected:
            return
        self._open_file(Path(selected))

    def _open_file(self, path: Path) -> None:
        try:
            spectra = self._read_spectra_for_ui(path)
        except AnalysisError as exc:
            messagebox.showerror("Error en obrir el fitxer", str(exc))
            return

        self._current_path = path
        self.file_label.configure(text=str(path))
        self._populate_samples(spectra)
        self._clear_results()
        self._show_empty_plot()
        self.status_label.configure(text="Fitxer carregat. Prem «Analitzar».")
        self._set_busy(False)

    def _read_spectra_for_ui(self, path: Path) -> list[tuple[str | None, Any, Any]]:
        from .io import SpectrumParseError, read_spectra

        try:
            spectra = read_spectra(path)
        except SpectrumParseError as exc:
            raise AnalysisError(str(exc)) from exc
        # Mostrem totes les mostres disponibles, sense seleccionar-ne cap encara.
        return [(s.name, s.x, s.y) for s in spectra]

    # ------------------------------------------------------------- selecció

    def _populate_samples(self, spectra: list[tuple[str | None, Any, Any]]) -> None:
        for child in self.samples_frame.winfo_children():
            child.destroy()
        self._sample_vars.clear()

        has_named = any(name is not None for name, _, _ in spectra)
        if len(spectra) == 1 and not has_named:
            self._samples_hint = ctk.CTkLabel(
                self.samples_frame,
                text="Espectre únic (sense nom).\nS'analitzarà sencer.",
                font=ctk.CTkFont(size=12),
                text_color=("gray40", "gray60"),
                justify="left",
                anchor="w",
            )
            self._samples_hint.grid(row=0, column=0, padx=6, pady=6, sticky="w")
            return

        for index, (name, _, _) in enumerate(spectra):
            label = name if name is not None else f"Mostra {index + 1}"
            var = ctk.BooleanVar(value=True)
            self._sample_vars[label] = var
            ctk.CTkCheckBox(
                self.samples_frame,
                text=label,
                variable=var,
                font=ctk.CTkFont(size=13),
            ).grid(row=index, column=0, padx=6, pady=4, sticky="w")

    def _selected_samples(self) -> list[str] | None:
        """Noms de les mostres marcades, o ``None`` si es vol analitzar tot."""
        if not self._sample_vars:
            return None
        selected = [name for name, var in self._sample_vars.items() if var.get()]
        if not selected:
            return None  # el caller decideix com tractar la selecció buida
        return selected

    # -------------------------------------------------------------- anàlisi

    def _on_analyze(self) -> None:
        if self._current_path is None:
            messagebox.showinfo("Cap fitxer", "Obre primer un fitxer d'espectre.")
            return
        if self._busy:
            return

        samples = self._selected_samples()
        if self._sample_vars and samples is None:
            messagebox.showinfo("Cap mostra", "Marca com a mínim una mostra.")
            return

        self._set_busy(True)
        self.status_label.configure(text="Analitzant…")
        self.progress.start()

        path = self._current_path
        self._worker = threading.Thread(
            target=self._run_analysis,
            args=(path, samples),
            daemon=True,
        )
        self._worker.start()

    def _run_analysis(self, path: Path, samples: list[str] | None) -> None:
        try:
            rows = analyze_file(path, samples=samples)
        except AnalysisError as exc:
            self.after(0, self._on_analysis_error, str(exc))
            return
        self.after(0, self._on_analysis_done, rows)

    def _on_analysis_done(self, rows: list[AnalysisRow]) -> None:
        self._set_busy(False)
        self.progress.stop()
        self._last_results = rows
        self._build_plot(rows)
        self._build_summary(rows)
        self.status_label.configure(text=f"Anàlisi completada ({len(rows)} mostres).")

    def _on_analysis_error(self, message: str) -> None:
        self._set_busy(False)
        self.progress.stop()
        self.status_label.configure(text="Hi ha hagut un error.")
        messagebox.showerror("Error en l'anàlisi", message)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        state = "disabled" if busy else "normal"
        self.analyze_button.configure(state=state)
        self.open_button.configure(state=state)

    # --------------------------------------------------------------- gràfic

    def _show_empty_plot(self) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        colors = _plot_colors(self._appearance_mode)
        self.figure.set_facecolor(colors["figure_bg"])
        ax.set_facecolor(colors["axes_bg"])
        ax.text(
            0.5,
            0.5,
            "Obre un fitxer i prem «Analitzar»\nper veure l'espectre i l'ajust.",
            ha="center",
            va="center",
            transform=ax.transAxes,
            color=colors["text"],
            fontsize=12,
        )
        ax.set_xticks([])
        ax.set_yticks([])
        for spine in ax.spines.values():
            spine.set_color(colors["grid"])
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def _build_plot(self, rows: list[AnalysisRow]) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        colors = _plot_colors(self._appearance_mode)
        self.figure.set_facecolor(colors["figure_bg"])
        ax.set_facecolor(colors["axes_bg"])

        palette = ["#1f77b4", "#2ca02c", "#d62728", "#ff7f0e", "#9467bd", "#8c564b"]
        multiple = len(rows) > 1

        for index, row in enumerate(rows):
            color = palette[index % len(palette)]
            x, y = row.x, row.y
            result = row.result

            x_min = float(x.min())
            x_max = float(x.max())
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

            if multiple:
                label = row.name
                ax.plot(x, y, color=color, linewidth=1.2, alpha=0.55, label=label)
                ax.plot(grid, fitted, color=color, linewidth=2.0, linestyle="--")
            else:
                ax.plot(
                    x, y, color=colors["accent"], linewidth=1.4, label="Espectre"
                )
                ax.plot(
                    grid,
                    fitted,
                    color=colors["accent"],
                    linewidth=2.0,
                    linestyle="--",
                    label="Ajust gaussià",
                )
            ax.scatter(
                [result.peak_x],
                [result.peak_height],
                color=color,
                edgecolor=colors["text"],
                zorder=5,
                s=55,
            )
            ax.axvline(
                result.peak_x,
                color=color,
                linestyle=":",
                linewidth=0.8,
                alpha=0.5,
            )

        ax.set_xlabel("Longitud d'ona (nm)", color=colors["text"])
        ax.set_ylabel("Absorbància", color=colors["text"])
        if multiple:
            ax.set_title(
                f"Ajust gaussià de {len(rows)} espectres",
                color=colors["text"],
            )
        else:
            result = rows[0].result
            ax.set_title(
                f"Pic ajustat: x = {result.peak_x:.3f}  |  R² = {result.r_squared:.4f}",
                color=colors["text"],
            )
        ax.tick_params(colors=colors["text"])
        ax.grid(True, linestyle=":", alpha=0.5, color=colors["grid"])
        legend = ax.legend(loc="best", fontsize=9)
        for text in legend.get_texts():
            text.set_color(colors["text"])
        legend.get_frame().set_facecolor(colors["axes_bg"])
        legend.get_frame().set_edgecolor(colors["grid"])
        for spine in ax.spines.values():
            spine.set_color(colors["grid"])
        self.figure.tight_layout()
        self.canvas.draw_idle()

    # --------------------------------------------------------------- sumari

    def _show_empty_summary(self) -> None:
        self._clear_results()
        label = ctk.CTkLabel(
            self.summary_frame,
            text="Els resultats apareixeran aquí.",
            font=ctk.CTkFont(size=14),
            text_color=("gray40", "gray60"),
        )
        label.place(relx=0.5, rely=0.5, anchor="center")
        self._summary_placeholder = label

    def _clear_results(self) -> None:
        for child in self.summary_frame.winfo_children():
            child.destroy()
        self._last_results = []

    def _build_summary(self, rows: list[AnalysisRow]) -> None:
        for child in self.summary_frame.winfo_children():
            child.destroy()

        for column, header in enumerate(_SUMMARY_HEADERS):
            ctk.CTkLabel(
                self.summary_frame,
                text=header,
                font=ctk.CTkFont(size=13, weight="bold"),
                anchor="w",
            ).grid(row=0, column=column, padx=12, pady=(10, 4), sticky="w")

        for row_index, row in enumerate(rows, start=1):
            values = (
                row.name,
                f"{row.peak_x:.4f}",
                f"{row.peak_height:.6f}",
                f"{row.fwhm:.4f}",
                f"{row.r_squared:.6f}",
            )
            for column, value in enumerate(values):
                ctk.CTkLabel(
                    self.summary_frame,
                    text=value,
                    font=ctk.CTkFont(size=13),
                    anchor="w",
                ).grid(
                    row=row_index,
                    column=column,
                    padx=12,
                    pady=2,
                    sticky="w",
                )

        for column in range(len(_SUMMARY_HEADERS)):
            self.summary_frame.grid_columnconfigure(column, weight=1)

    # ------------------------------------------------------------- exportació

    def _on_export_csv(self) -> None:
        if not self._last_results:
            messagebox.showinfo("Res a desar", "Analitza primer un fitxer.")
            return
        path = filedialog.asksaveasfilename(
            title="Desa la taula resum",
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile="resum_pics.csv",
        )
        if not path:
            return
        try:
            export_summary_csv(self._last_results, path)
        except OSError as exc:
            messagebox.showerror("Error en desar", str(exc))
            return
        self.status_label.configure(text=f"Taula desada a {path}.")
        messagebox.showinfo("Desat", f"Taula CSV desada a:\n{path}")

    def _on_export_plot(self) -> None:
        if not self._last_results:
            messagebox.showinfo("Res a desar", "Analitza primer un fitxer.")
            return
        path = filedialog.asksaveasfilename(
            title="Desa el gràfic",
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("PDF", "*.pdf")],
            initialfile="grafic.png",
        )
        if not path:
            return
        try:
            self.figure.savefig(path, dpi=150, bbox_inches="tight")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Error en desar", str(exc))
            return
        self.status_label.configure(text=f"Gràfic desat a {path}.")
        messagebox.showinfo("Desat", f"Gràfic desat a:\n{path}")


def run_gui(spectrum: str | Path | None = None) -> int:
    """Obre la interfície gràfica i n'inicia el bucle d'esdeveniments."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")
    app = PeakAnalyzerApp(spectrum=spectrum)
    app.mainloop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(run_gui())
