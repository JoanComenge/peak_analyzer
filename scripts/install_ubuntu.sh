#!/usr/bin/env bash
# Instal·la PEAK_ANALYZER a Ubuntu: dependències del sistema, entorn virtual
# i accés directe al menú d'aplicacions.
#
# Ús:
#   bash scripts/install_ubuntu.sh
#
# L'script és idempotent: es pot tornar a executar sense fer malbé res.

set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"
BIN_DIR="$HOME/.local/bin"
APPS_DIR="$HOME/.local/share/applications"

echo "==> 1/4. Dependències del sistema (sudo apt)"
sudo apt update
sudo apt install -y python3 python3-venv python3-pip python3-tk

echo "==> 2/4. Entorn virtual a $VENV_DIR"
if [ ! -x "$VENV_DIR/bin/python" ]; then
    python3 -m venv "$VENV_DIR"
fi

echo "==> 3/4. Instal·lant el paquet amb la interfície gràfica"
"$VENV_DIR/bin/python" -m pip install --upgrade pip
(
    cd "$PROJECT_DIR"
    "$VENV_DIR/bin/python" -m pip install -e ".[gui]"
)

echo "==> 4/4. Accés directe al menú d'aplicacions"
mkdir -p "$BIN_DIR" "$APPS_DIR"

# Llançador a ~/.local/bin (per poder executar 'peak-analyzer' des del terminal).
cat > "$BIN_DIR/peak-analyzer" <<EOF
#!/usr/bin/env bash
exec "$VENV_DIR/bin/peak_analyzer" gui "\$@"
EOF
chmod +x "$BIN_DIR/peak-analyzer"

# Icona del paquet instal·lat (la mateixa que fa servir la finestra).
ICON_PATH="$("$VENV_DIR/bin/python" -c 'import os, peak_analyzer; print(os.path.join(os.path.dirname(peak_analyzer.__file__), "assets", "icon_full.png"))')"

# Entrada .desktop al menú d'aplicacions (GNOME, KDE, etc.).
cat > "$APPS_DIR/peak-analyzer.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Peak Analyzer
GenericName=Analitzador d'espectres UV-vis
Comment=Analitza espectres UV-visible ajustant una gaussiana al pic principal
Exec="$VENV_DIR/bin/peak_analyzer" gui
Terminal=false
Categories=Science;Education;DataVisualization;
Icon=$ICON_PATH
EOF

echo ""
echo "Fet."
echo "  - Menú d'aplicacions: cerca «Peak Analyzer»."
echo "  - Terminal:           $BIN_DIR/peak-analyzer"
echo "  - Projecte:           $PROJECT_DIR"
