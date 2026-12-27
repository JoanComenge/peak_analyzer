"""Interfície gràfica (CustomTkinter) de PEAK_ANALYZER.

Aquest mòdul només s'encarrega de la presentació: tota la lògica d'anàlisi
viu a :mod:`peak_analyzer.service`. La lectura i l'ajust s'executen en un fil
a part per no congelar la finestra, i el fil no toca mai els widgets: els
resultats es tornen al fil principal amb ``after()``.

L'estètica imita el llenguatge visual de libadwaita (GNOME) amb CustomTkinter:
tema clar per defecte, targetes arrodonides amb vora subtil, una barra
superior amb el títol i un únic color d'accent blau.
"""

from __future__ import annotations

import sys
import threading
import tkinter.font as tkfont
from pathlib import Path
from tkinter import PhotoImage, TclError, filedialog, messagebox, ttk
from typing import Any

import customtkinter as ctk
import matplotlib
import numpy as np

matplotlib.use("Agg")

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from .fitting import gaussian
from .service import AnalysisError, AnalysisRow, analyze_file, export_summary_csv

_ASSETS_DIR = Path(__file__).parent / "assets"
# Amplada de la columna lateral, en píxels.
_SIDEBAR_WIDTH = 260
# Extensions admeses pel selector de fitxers.
_FILE_TYPES = [
    ("Espectres (CSV, XLS, XLSX)", "*.csv *.xls *.xlsx"),
    ("Fulls de càlcul", "*.xls *.xlsx"),
    ("Text (CSV)", "*.csv"),
    ("Tots els fitxers", "*.*"),
]
# Sumari: capçaleres de les columnes.
_SUMMARY_HEADERS = ("Mostra", "Pic (nm)", "Alçada", "FWHM", "R²")

# Paleta inspirada en libadwaita. Cada clau té (clar, fosc).
_PALETTE: dict[str, tuple[str, str]] = {
    "window_bg": ("#fafafb", "#222226"),
    "card_bg": ("#ffffff", "#343438"),
    "card_alt": ("#f1f1f4", "#3b3b40"),
    "text": ("#26262c", "#ffffff"),
    "muted": ("#5e5e64", "#9a9a9a"),
    "accent": ("#3584e4", "#3584e4"),
    "accent_hover": ("#2f74bd", "#2f74bd"),
    "accent_fg": ("#ffffff", "#ffffff"),
    "accent_light": ("#0461be", "#81d0ff"),
    "separator": ("#e4e4e8", "#3c3c40"),
    "selection": ("#e6effb", "#30363e"),
}

# Famílies tipogràfiques preferides, en ordre de prioritat (semblants a Arial).
_FONT_FAMILIES = (
    "Arial",
    "Liberation Sans",
    "Arimo",
    "Helvetica",
    "DejaVu Sans",
)


def _resolve_font_family(root: Any) -> str:
    """Retorna la primera família tipogràfica disponible de la llista.

    No es confia en ``families()``, perquè alguns Tk no llisten les famílies
    reals; es demana la font i es comprova el nom real que hi assigna el Tk.
    """
    for family in _FONT_FAMILIES:
        try:
            actual = tkfont.Font(root=root, family=family, size=12).actual("family")
            if actual == family:
                return family
        except Exception:
            continue
    return "TkDefaultFont"


def _plot_colors(appearance_mode: str) -> dict[str, str]:
    """Colors del gràfic adaptats al mode d'aparença de la finestra."""
    dark = appearance_mode == "dark"
    return {
        "figure_bg": _PALETTE["card_bg"][1 if dark else 0],
        "axes_bg": _PALETTE["window_bg"][1 if dark else 0],
        "text": _PALETTE["text"][1 if dark else 0],
        "muted": _PALETTE["muted"][1 if dark else 0],
        "grid": _PALETTE["separator"][1 if dark else 0],
        "accent": _PALETTE["accent"][1 if dark else 0],
        "accent_light": _PALETTE["accent_light"][1 if dark else 0],
    }


def _corner() -> int:
    """Radi d'arrodoniment de les targetes (estil Adwaita)."""
    return 12


def _apply_window_icon(window: ctk.CTk) -> PhotoImage | None:
    """Posa la icona de l'aplicació a la finestra.

    Retorna la imatge de Tk (cal conservar-la mentre la finestra existeixi) o
    ``None`` si no s'ha pogut aplicar. Mai no interromp l'arrencada.
    """
    try:
        if sys.platform == "win32":
            window.iconbitmap(str(_ASSETS_DIR / "icon.ico"))
            return None
        photo = PhotoImage(file=str(_ASSETS_DIR / "icon_full.png"))
        window.iconphoto(True, photo)
        return photo
    except (TclError, OSError):
        return None


class PeakAnalyzerApp(ctk.CTk):
    """Finestra principal de l'aplicació."""

    def __init__(self, spectrum: str | Path | None = None) -> None:
        super().__init__()
        ctk.set_appearance_mode("light")

        self.title("PEAK_ANALYZER — Analitzador d'espectres UV-visible")
        self.geometry("1180x760")
        self.minsize(1000, 640)
        self._icon_photo = _apply_window_icon(self)

        self._font_family = _resolve_font_family(self)
        self._current_path: Path | None = None
        self._sample_vars: dict[str, ctk.BooleanVar] = {}
        self._last_results: list[AnalysisRow] = []
        self._busy = False
        self._worker: threading.Thread | None = None

        self._build_layout()
        self._apply_theme_colors()

        if spectrum is not None:
            self._open_file(Path(spectrum))

    # ---------------------------------------------------------------- tema

    def _appearance_mode(self) -> str:
        return ctk.get_appearance_mode().lower()

    def _is_dark(self) -> bool:
        return self._appearance_mode() == "dark"

    def _color(self, key: str) -> str:
        return _PALETTE[key][1 if self._is_dark() else 0]

    def _font(self, size: int, weight: str = "normal") -> ctk.CTkFont:
        return ctk.CTkFont(family=self._font_family, size=size, weight=weight)

    def _apply_theme_colors(self) -> None:
        window_bg = self._color("window_bg")
        card_bg = self._color("card_bg")
        text = self._color("text")
        muted = self._color("muted")

        self.configure(fg_color=window_bg)
        self.header_bar.configure(fg_color=window_bg)
        self.header_title.configure(text_color=text)
        self.sidebar.configure(fg_color="transparent")
        self.main_area.configure(fg_color="transparent")

        self.plot_card.configure(
            fg_color=card_bg, border_color=self._color("separator")
        )
        self.summary_card.configure(
            fg_color=card_bg, border_color=self._color("separator")
        )
        self.samples_frame.configure(fg_color="transparent")

        self.file_label.configure(text_color=muted)

        self.open_button.configure(
            fg_color=self._color("accent"),
            hover_color=self._color("accent_hover"),
            text_color=self._color("accent_fg"),
        )
        self.analyze_button.configure(
            fg_color=self._color("accent"),
            hover_color=self._color("accent_hover"),
            text_color=self._color("accent_fg"),
        )
        for button in (self.export_csv_button, self.export_plot_button):
            button.configure(
                fg_color="transparent",
                hover_color=self._color("card_alt"),
                text_color=text,
                border_color=self._color("separator"),
            )

        self.theme_switch.configure(progress_color=self._color("accent"))
        self.progress.configure(progress_color=self._color("accent"))
        self.status_label.configure(text_color=muted)

        # Les dues barres de desplaçament (mostres i taula) amb el mateix estil.
        self.samples_frame._scrollbar.configure(
            button_color=self._color("separator"),
            button_hover_color=self._color("muted"),
        )

        self._style_treeview()

    def _style_treeview(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(
            "Summary.Treeview",
            background=self._color("card_bg"),
            fieldbackground=self._color("card_bg"),
            foreground=self._color("text"),
            borderwidth=0,
            rowheight=30,
            font=(self._font_family, 13),
        )
        style.configure(
            "Summary.Treeview.Heading",
            background=self._color("card_bg"),
            foreground=self._color("muted"),
            borderwidth=0,
            relief="flat",
            anchor="center",
            font=(self._font_family, 12, "bold"),
        )
        style.map(
            "Summary.Treeview",
            background=[("selected", self._color("selection"))],
            foreground=[("selected", self._color("text"))],
        )

    def _on_toggle_theme(self) -> None:
        ctk.set_appearance_mode("dark" if not self._is_dark() else "light")
        self._apply_theme_colors()
        if self._last_results:
            self._build_plot(self._last_results)
            self._build_summary(self._last_results)
        else:
            self._show_empty_plot()

    # ------------------------------------------------------------------ layout

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=0)  # barra superior
        self.grid_rowconfigure(1, weight=1)  # contingut
        self.grid_rowconfigure(2, weight=0)  # barra d'estat

        self._build_header()
        self._build_body()
        self._build_statusbar()

    def _build_header(self) -> None:
        self.header_bar = ctk.CTkFrame(self, corner_radius=0, height=56)
        self.header_bar.grid(row=0, column=0, sticky="ew")
        self.header_bar.grid_columnconfigure(0, weight=1)

        self.header_title = ctk.CTkLabel(
            self.header_bar,
            text="PEAK_ANALYZER",
            font=self._font(17, weight="bold"),
        )
        self.header_title.grid(row=0, column=0, padx=16, pady=12)

    def _build_body(self) -> None:
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=0, minsize=_SIDEBAR_WIDTH)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        self._build_sidebar(body)
        self._build_main(body)

    def _build_sidebar(self, body: ctk.CTkFrame) -> None:
        self.sidebar = ctk.CTkFrame(body, fg_color="transparent", width=_SIDEBAR_WIDTH)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(4, weight=1)

        self.open_button = ctk.CTkButton(
            self.sidebar,
            text="Obrir fitxer",
            command=self._on_open,
            height=38,
            corner_radius=_corner(),
            font=self._font(14, weight="bold"),
        )
        self.open_button.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="ew")

        self.file_label = ctk.CTkLabel(
            self.sidebar,
            text="Cap fitxer obert",
            font=self._font(12),
            anchor="w",
            justify="left",
            wraplength=_SIDEBAR_WIDTH - 32,
        )
        self.file_label.grid(row=1, column=0, padx=16, pady=(0, 12), sticky="ew")

        ctk.CTkLabel(
            self.sidebar,
            text="Mostres",
            font=self._font(13, weight="bold"),
            anchor="w",
        ).grid(row=2, column=0, padx=16, pady=(0, 6), sticky="w")

        self.samples_frame = ctk.CTkScrollableFrame(
            self.sidebar,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_fg_color="transparent",
            scrollbar_button_color=self._color("separator"),
            scrollbar_button_hover_color=self._color("muted"),
        )
        self.samples_frame.grid(row=3, column=0, padx=8, pady=(0, 8), sticky="nsew")
        self.samples_frame.grid_columnconfigure(0, weight=1)
        self._samples_hint = ctk.CTkLabel(
            self.samples_frame,
            text="Obre un fitxer per veure\nles mostres disponibles.",
            font=self._font(13),
            text_color=self._color("muted"),
            justify="left",
            anchor="w",
        )
        self._samples_hint.grid(row=0, column=0, padx=8, pady=6, sticky="w")

        self.analyze_button = ctk.CTkButton(
            self.sidebar,
            text="Analitzar",
            command=self._on_analyze,
            height=44,
            corner_radius=_corner(),
            font=self._font(15, weight="bold"),
        )
        self.analyze_button.grid(row=5, column=0, padx=16, pady=(8, 8), sticky="ew")

        self.export_csv_button = ctk.CTkButton(
            self.sidebar,
            text="Desar CSV",
            command=self._on_export_csv,
            height=34,
            corner_radius=_corner(),
            font=self._font(13),
            border_width=1,
            fg_color="transparent",
        )
        self.export_csv_button.grid(row=6, column=0, padx=16, pady=(0, 6), sticky="ew")

        self.export_plot_button = ctk.CTkButton(
            self.sidebar,
            text="Desar gràfic",
            command=self._on_export_plot,
            height=34,
            corner_radius=_corner(),
            font=self._font(13),
            border_width=1,
            fg_color="transparent",
        )
        self.export_plot_button.grid(
            row=7, column=0, padx=16, pady=(0, 12), sticky="ew"
        )

        self.theme_switch = ctk.CTkSwitch(
            self.sidebar,
            text="Mode fosc",
            command=self._on_toggle_theme,
            font=self._font(13),
        )
        self.theme_switch.grid(row=8, column=0, padx=16, pady=(0, 12), sticky="w")

        self.progress = ctk.CTkProgressBar(
            self.sidebar, mode="indeterminate", height=6, corner_radius=3
        )
        self.progress.grid(row=9, column=0, padx=16, pady=(0, 14), sticky="ew")
        self.progress.set(0)

    def _build_main(self, body: ctk.CTkFrame) -> None:
        self.main_area = ctk.CTkFrame(body, fg_color="transparent")
        self.main_area.grid(row=0, column=1, sticky="nsew")
        self.main_area.grid_columnconfigure(0, weight=1)
        self.main_area.grid_rowconfigure(0, weight=3)
        self.main_area.grid_rowconfigure(1, weight=2)

        self.plot_card = ctk.CTkFrame(
            self.main_area, corner_radius=_corner(), border_width=1
        )
        self.plot_card.grid(row=0, column=0, padx=16, pady=(16, 8), sticky="nsew")
        self.plot_card.grid_columnconfigure(0, weight=1)
        self.plot_card.grid_rowconfigure(0, weight=1)

        self.figure = Figure(figsize=(7, 4), dpi=100)
        self.canvas = FigureCanvasTkAgg(self.figure, master=self.plot_card)
        self.canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self._show_empty_plot()

        self.summary_card = ctk.CTkFrame(
            self.main_area, corner_radius=_corner(), border_width=1
        )
        self.summary_card.grid(row=1, column=0, padx=16, pady=(8, 16), sticky="nsew")
        self.summary_card.grid_columnconfigure(0, weight=1)
        self.summary_card.grid_rowconfigure(0, weight=1)
        self._show_empty_summary()

    def _build_statusbar(self) -> None:
        self.status_bar = ctk.CTkFrame(self, corner_radius=0, height=32)
        self.status_bar.grid(row=2, column=0, sticky="ew")
        self.status_bar.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            self.status_bar,
            text="Preparat.",
            font=self._font(12),
            anchor="w",
        )
        self.status_label.grid(row=0, column=0, padx=16, pady=4, sticky="w")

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
        self.file_label.configure(text=path.name)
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
                font=self._font(13),
                text_color=self._color("muted"),
                justify="left",
                anchor="w",
            )
            self._samples_hint.grid(row=0, column=0, padx=8, pady=6, sticky="w")
            return

        for index, (name, _, _) in enumerate(spectra):
            label = name if name is not None else f"Mostra {index + 1}"
            var = ctk.BooleanVar(value=True)
            self._sample_vars[label] = var
            ctk.CTkCheckBox(
                self.samples_frame,
                text=label,
                variable=var,
                font=self._font(13),
                text_color=self._color("text"),
                fg_color=self._color("accent"),
                hover_color=self._color("accent_hover"),
                border_color=self._color("separator"),
                checkmark_color=self._color("accent_fg"),
            ).grid(row=index, column=0, padx=8, pady=5, sticky="w")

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
        for button in (
            self.analyze_button,
            self.open_button,
            self.export_csv_button,
            self.export_plot_button,
        ):
            button.configure(state=state)

    # --------------------------------------------------------------- gràfic

    def _show_empty_plot(self) -> None:
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        colors = _plot_colors(self._appearance_mode())
        self.figure.set_facecolor(colors["figure_bg"])
        ax.set_facecolor(colors["axes_bg"])
        ax.text(
            0.5,
            0.5,
            "Obre un fitxer i prem «Analitzar»\nper veure l'espectre i l'ajust.",
            ha="center",
            va="center",
            transform=ax.transAxes,
            color=colors["muted"],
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
        colors = _plot_colors(self._appearance_mode())
        self.figure.set_facecolor(colors["figure_bg"])
        ax.set_facecolor(colors["axes_bg"])

        palette = [
            "#3584e4",
            "#2ca02c",
            "#d62728",
            "#ff7f0e",
            "#9467bd",
            "#8c564b",
        ]
        multiple = len(rows) > 1

        for index, row in enumerate(rows):
            color = colors["accent"] if not multiple else palette[index % len(palette)]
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

        legend = ax.legend(loc="upper right", fontsize=9)
        for text in legend.get_texts():
            text.set_color(colors["text"])
        legend.get_frame().set_facecolor(colors["figure_bg"])
        legend.get_frame().set_edgecolor(colors["grid"])
        legend.get_frame().set_alpha(0.9)

        for spine in ax.spines.values():
            spine.set_color(colors["grid"])
        self.figure.tight_layout()
        self.canvas.draw_idle()

    # --------------------------------------------------------------- sumari

    def _show_empty_summary(self) -> None:
        for child in self.summary_card.winfo_children():
            child.destroy()
        label = ctk.CTkLabel(
            self.summary_card,
            text="Els resultats apareixeran aquí.",
            font=self._font(14),
            text_color=self._color("muted"),
        )
        label.place(relx=0.5, rely=0.5, anchor="center")
        self._summary_placeholder = label

    def _clear_results(self) -> None:
        self._last_results = []
        self._show_empty_summary()

    def _build_summary(self, rows: list[AnalysisRow]) -> None:
        for child in self.summary_card.winfo_children():
            child.destroy()

        columns = [f"c{i}" for i in range(len(_SUMMARY_HEADERS))]
        tree = ttk.Treeview(
            self.summary_card,
            columns=columns,
            show="headings",
            style="Summary.Treeview",
        )
        for column, header in zip(columns, _SUMMARY_HEADERS):
            anchor = "w" if header == "Mostra" else "center"
            tree.heading(column, text=header, anchor=anchor)
            width = 220 if header == "Mostra" else 110
            tree.column(column, width=width, minwidth=80, anchor=anchor, stretch=True)

        scrollbar = ctk.CTkScrollbar(
            self.summary_card,
            orientation="vertical",
            command=tree.yview,
            width=16,
            fg_color="transparent",
            button_color=self._color("separator"),
            button_hover_color=self._color("muted"),
        )
        tree.configure(yscrollcommand=scrollbar.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, padx=(0, 4), pady=6, sticky="ns")
        self.summary_card.grid_columnconfigure(0, weight=1)
        self.summary_card.grid_rowconfigure(0, weight=1)

        for index, row in enumerate(rows):
            values = (
                row.name,
                f"{row.peak_x:.4f}",
                f"{row.peak_height:.6f}",
                f"{row.fwhm:.4f}",
                f"{row.r_squared:.6f}",
            )
            tags = ("alt",) if index % 2 == 1 else ()
            tree.insert("", "end", values=values, tags=tags)

        tree.tag_configure("alt", background=self._color("card_alt"))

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
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")
    app = PeakAnalyzerApp(spectrum=spectrum)
    app.mainloop()
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(run_gui())
