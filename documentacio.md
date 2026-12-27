# PEAK_ANALYZER — Analitzador d'espectres UV-visible

PEAK_ANALYZER llegeix un espectre UV-visible en format CSV, XLS o XLSX i troba el pic
principal **ajustant una funció gaussiana a les dades** i calculant el màxim
d'aquesta funció. No es limita a retornar el punt més alt de les dades, de
manera que el resultat no queda afectat pel soroll experimental puntual.

Els fitxers XLS i XLSX poden contenir diverses mostres en paral·lel dins d'una
mateixa fulla; el programa les detecta totes i permet analitzar-les totes o
triar-ne una o diverses.

## Instal·lació

El projecte requereix Python 3.9 o superior i les dependències `numpy`,
`scipy`, `matplotlib`, `openpyxl` (per llegir XLSX) i `xlrd` (per llegir XLS)
(declarades a `pyproject.toml`). La interfície gràfica, a més, requereix
`customtkinter` i que el sistema disposi de Tk (a Linux, el paquet
`python3-tk`).

```bash
# Dins del directori del projecte
pip install -e .
# o, amb uv:
uv pip install -e .
# amb la interfície gràfica (instal·la customtkinter):
pip install -e ".[gui]"
# per desenvolupar (proves i linter):
pip install -e ".[dev]"
```

Si no es vol instal·lar el paquet, també es pot executar directament amb
`python -m peak_analyzer` des de l'arrel del projecte (amb les dependències
disponibles).

### Instal·lació a Ubuntu

```bash
# Dependències del sistema (python3-tk és per a la interfície gràfica)
sudo apt update
sudo apt install -y python3 python3-venv python3-pip python3-tk

# Baixar el codi i crear l'entorn virtual
git clone https://github.com/JoanComenge/peak_analyzer.git
cd peak_analyzer
python3 -m venv .venv
source .venv/bin/activate

# Instal·lar el paquet amb la interfície gràfica
pip install -e ".[gui]"

# Llançar la interfície gràfica
peak_analyzer gui
```

### Accés directe al menú d'Ubuntu

Per instal·lar-ho tot en un sol pas (dependències del sistema, entorn virtual i
accés directe al menú d'aplicacions):

```bash
bash scripts/install_ubuntu.sh
```

L'script és idempotent i fa el següent:

- instal·la `python3`, `python3-venv`, `python3-pip` i `python3-tk` amb `apt`;
- crea l'entorn virtual `.venv` dins el directori del projecte i hi instal·la el
  paquet amb la interfície gràfica (`.[gui]`);
- crea el llançador `~/.local/bin/peak-analyzer` i l'entrada de menú
  `~/.local/share/applications/peak-analyzer.desktop`.

Després pots obrir **«Peak Analyzer»** des del menú d'aplicacions o executar
`~/.local/bin/peak-analyzer` des del terminal.

### Instal·lació a Windows

L'instal·lador de Windows és un fitxer `PeakAnalyzer-Setup-<versió>.exe` que
inclou Python i totes les dependències de la interfície gràfica. No cal instal·lar
res més ni ser administrador.

1. Descarrega l'instal·lador de la pàgina de **Releases** del projecte a GitHub
   (o de l'execució més recent de la pestanya **Actions**, workflow «Instal·lador
   de Windows»).
2. Executa el fitxer. Com que l'instal·lador no està signat digitalment,
   Windows pot mostrar «Windows ha protegit el vostre PC». Fes clic a **Més
   informació** i després a **Executar igualment**.
3. Segueix l'assistent. Pots triar l'idioma (català o anglès) i desmarcar
   **«Crea una icona a l'escriptori»** si no la vols.
4. Obre **Peak Analyzer** des del menú Inici o des de l'escriptori.

L'aplicació s'instal·la a `%LOCALAPPDATA%\Programs\Peak Analyzer`. Per
desinstal·lar-la, ves a **Configuració → Aplicacions**, selecciona **Peak
Analyzer** i fes clic a **Desinstal·la**.

L'instal·lador només conté la **interfície gràfica**. La línia d'ordres
(`peak_analyzer fit ...`) es pot fer servir instal·lant el codi amb `pip`, tal com
s'indica a l'apartat d'instal·lació general.

L'instal·lador es genera automàticament amb GitHub Actions
(`.github/workflows/windows-installer.yml`) quan es crea una etiqueta de versió
(`v*`, per exemple `v0.1.0`), o bé manualment des de la pestanya **Actions**.

### Icona

L'aplicació fa servir una icona pròpia, guardada a `peak_analyzer/assets/`:

- `icon.ico`: icona de Windows (mides 16, 32, 48, 64, 128 i 256 px). És la que
  veu l'instal·lador, els accessos directes i la finestra a Windows.
- `icon_full.png`: versió de 512 px amb el text «PEAK ANALYZER». S'usa a la
  finestra i a l'entrada del menú d'Ubuntu.
- `icon_small.png`: versió de 512 px només amb la gràfica, sense text. Es fa
  servir per a les mides petites de `icon.ico`, on el text no es llegiria.
- `icon_original.jpg`: imatge original, per referència.

Els fitxers de la icona formen part del paquet instal·lat (`pyproject.toml`,
`[tool.setuptools.package-data]`).

## Exemple

Resultat del gràfic combinat per a `tests/data/cvt29_mpa-peg.xlsx` (9 mostres),
amb els pics trobats marcats:

![Ajust gaussià de les 9 mostres de cvt29_mpa-peg.xlsx](docs/cvt29_mpa-peg.png)

## Origen

Aquest projecte parteix del repositori independent
[`papersvells/xami`](https://github.com/papersvells/xami), adaptat i renombrat
com a `peak_analyzer`.

## Ús

```bash
peak_analyzer fit espectre.csv
peak_analyzer fit espectre.csv --no-plot
peak_analyzer fit espectre.csv --window 40
peak_analyzer fit espectre.csv --window 150 -o resultat.png --no-show
peak_analyzer fit espectres.xlsx
peak_analyzer fit espectres.xlsx --sample 3 --no-plot
peak_analyzer fit espectres.xlsx --sample 1 3 5 -o combinat.png --no-show
peak_analyzer fit espectres.xlsx --sample "1_dil1:4"
peak_analyzer fit espectres.xlsx --csv resum.csv --no-plot
peak_analyzer fit espectres.xlsx -o combinat.png --csv resum.csv --no-show
peak_analyzer fit espectres.xls --sample 2 --window 80
python -m peak_analyzer fit espectre.csv
```

### Interfície gràfica

El programa també té una interfície gràfica moderna amb CustomTkinter, que es
llança amb:

```bash
peak_analyzer gui
# o, per obrir-la amb un fitxer ja carregat:
peak_analyzer gui --spectrum espectres.xlsx
# o bé:
python -m peak_analyzer gui
```

La finestra es divideix en una columna lateral i una àrea principal:

- **Columna lateral**: botó «Obrir fitxer» (admet CSV, XLS i XLSX), llista de
  mostres del fitxer amb caselles de selecció (totes marcades per defecte),
  botó d'accent «Analitzar» i els botons «Desar CSV» i «Desar gràfic».
- **Àrea principal**: el gràfic de l'espectre i l'ajust gaussià incrustat a la
  mateixa finestra i, a sota, la taula resum amb `Pic (nm)`, `Alçada`, `FWHM` i
  `R²` de cada mostra.

La lectura i l'ajust s'executen en un fil a part, de manera que la finestra no
es congela, i la barra de progrés i l'estat s'actualitzen en acabar. Els errors
es mostren en un diàleg sense tancar l'aplicació. El gràfic s'adapta al tema
fosc o clar de la finestra.

### Taula resum

Després del resultat detallat de cada mostra, el programa mostra una taula
resum amb el valor del pic ajustat per a cada mostra (columna de l'Excel):

```text
Resum dels pics
Mostra   Pic (nm)   Alçada    R²
100peg    524.2321  1.637260  0.999941
80peg     526.3288  1.899652  0.999925
```

Les columnes són el nom de la mostra, la posició del màxim de la funció
ajustada completa, l'alçada d'aquest màxim i el coeficient de determinació
(`R²`).

Amb l'opció `--csv FITXER` es desa aquesta mateixa taula en format CSV (UTF-8,
separador coma i decimals amb punt), afegint-hi també la columna `FWHM`:

```csv
Mostra,Pic (nm),Alçada,FWHM,R²
100peg,524.2321,1.637260,59.2053,0.999941
80peg,526.3288,1.899652,65.3208,0.999925
```

En un espectre sense nom (fitxer CSV), la columna `Mostra` conté el nom del
fitxer d'entrada. L'opció `--csv` és independent del gràfic i es pot fer servir
amb `--no-plot`.

### Opcions de `peak_analyzer fit`

| Opció | Descripció |
| --- | --- |
| `spectrum` | Fitxer de l'espectre (CSV, TXT, XLS o XLSX; posicional i obligatori). |
| `--sample MOSTRA...` | Mostra o mostres a analitzar, per número (1, 2, …) o pel nom exacte. Per defecte s'analitzen totes les mostres del fitxer. S'admeten diversos valors i repetir l'opció. Només s'aplica a fitxers amb diverses mostres. |
| `--window AMPLADA` | Amplada total de la finestra d'ajust centrada al pic detectat, en les mateixes unitats que la longitud d'ona. Per defecte la finestra es determina automàticament a partir de la regió del pic. |
| `--no-plot` | No genera ni mostra el gràfic. |
| `-o`, `--output FITXER` | Desa el gràfic al fitxer indicat (PNG, PDF, SVG… segons l'extensió). Amb diverses mostres es desa un únic gràfic combinat. No es pot combinar amb `--no-plot`. |
| `--csv FITXER` | Desa la taula resum dels pics en format CSV (columnes `Mostra`, `Pic (nm)`, `Alçada`, `FWHM`, `R²`; separador coma i decimals amb punt). És independent del gràfic i es pot combinar amb `--no-plot`. |
| `--no-show` | No obre la finestra del gràfic; útil juntament amb `--output`. |
| `--version` | Mostra la versió del programa. |

### Format d'entrada

#### Fitxers de text (CSV/TSV)

- El fitxer ha de contenir **longitud d'ona** i **absorbància**. S'admeten dos
  formats:
  - un format **compartit**: una columna de longitud d'ona seguida de diverses
    columnes d'absorbància, una per mostra;
  - un únic parell de columnes `x,y` (una sola mostra).
- El separador es detecta automàticament entre coma (`,`), punt i coma (`;`)
  i tabulador.
- S'admeten capçaleres, línies de comentari que comencin per `#`, línies
  buides i fitxers amb BOM o codificació llatina.
- Si el separador no és la coma, s'admeten decimals amb coma (p. ex.
  `300,5;0,250`).
- Els punts s'ordenen per longitud d'ona abans de l'ajust.
- Calen com a mínim 3 punts numèrics.

Exemple de CSV amb un sol parell `x,y`:

```csv
Wavelength (nm),Absorbance
300,0.05
400,0.42
500,0.88
600,0.35
700,0.03
```

Exemple de CSV amb una columna `x` compartida i diverses `y`:

```csv
Wavelength (nm),mostra A,mostra B
300,0.05,0.08
400,0.42,0.39
500,0.88,0.85
600,0.35,0.33
700,0.03,0.04
```

#### Fulls de càlcul (XLS/XLSX)

- Es llegeix la **primera fulla** del llibre.
- El format es detecta automàticament i pot ser de dos tipus:
  - **Columna `x` compartida**: la primera columna és la longitud d'ona i les
    columnes següents són l'absorbància de cada mostra (`A`, `B`, `C`, …). El
    nom de cada mostra es pren de la cel·la situada sobre de les seves dades
    (normalment la fila 1); si no n'hi ha, s'usa la lletra de la columna.
  - **Parells de columnes**: cada espectre ocupa un bloc de dues columnes
    consecutives (`A:B`, `C:D`, `E:F`, …), amb la longitud d'ona a la primera
    i l'absorbància a la segona. El nom es pren de la cel·la de text situada a
    la primera columna del bloc, per sobre de les dades; si no n'hi ha, s'usa el
    parell de columnes (p. ex. `A:B`).
- La detecció es basa en els valors: una columna és de longitud d'ona si la
  mediana dels seus valors és gran (unes 190–900 nm) i d'absorbància si és
  petita. Si només la primera columna és de longitud d'ona, s'aplica el format
  compartit; en cas contrari, es tracta com a parells.
- S'admeten files de capçalera i files no numèriques, que es descarten. Els
  punts s'ordenen per longitud d'ona i calen com a mínim 3 punts per mostra.
- Les cel·les amb fórmules es llegeixen amb el valor desat pel full de càlcul.

Exemple d'estructura amb parells de columnes (6 mostres en una fulla):

| | A | B | C | D | … | K | L |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `1_dil1:4` | | `2_dil1:4` | | … | `6_dil1:6` | |
| 2 | `Long.de onda (nm)` | `Abs` | `Long.de onda (nm)` | `Abs` | … | `Long.de onda (nm)` | `Abs` |
| 3 | 799.99 | 0.0114 | 799.99 | 0.0114 | … | 799.99 | 0.0143 |
| … | … | … | … | … | … | … | … |

En aquest exemple, `peak_analyzer fit fitxer.xlsx` analitza les 6 mostres,
`--sample 3` analitza només `3_dil1:4` i `--sample 1 "6_dil1:6"` analitza la
primera i la sisena.

Exemple d'estructura amb una columna `x` compartida (6 mostres):

| | A | B | C | … | G |
| --- | --- | --- | --- | --- | --- |
| 1 | `1_dil1:4` | `1` | `2` | … | `6` |
| 2 | `Long.de onda (nm)` | `Abs` | `Abs` | … | `Abs` |
| 3 | 799.99 | 0.0114 | 0.0114 | … | 0.0143 |
| … | … | … | … | … | … |

Aquí `--sample 3` analitza la mostra de nom `3` i `--sample 1 6` les mostres
`1` i `6`.

## Metodologia

1. **Lectura i preprocessament**: es llegeix el CSV/TSV o la primera fulla del
   fitxer XLS/XLSX, es descarten files no numèriques i valors no finits, i es
   ordenen els punts per longitud d'ona de cada espectre.
2. **Localització del pic**: la corba se suavitza lleugerament (Savitzky–Golay)
   i es busca el pic local més prominent amb `scipy.signal.find_peaks`. Així
   s'evita que el fons UV o el soroll arrosseguin l'ajust fora del pic. A partir
   de l'amplada del pic a mitja prominència es proven diverses amplades de
   finestra al seu voltant (de 0.3 a 2 vegades l'amplada a mitja prominència).
   Per a cada amplada s'ajusta el model i es tria la finestra amb el `R²` més
   alt; l'objectiu és assolir `R² ≥ 0.9999`, i si cap finestra hi arriba es
   queda igualment amb la de millor `R²`. Cada mostra té el seu propi pic
   detectat i la seva finestra. Si s'indica `--window`, aquesta finestra manual
   substitueix la automàtica i es centra al pic detectat.
3. **Ajust**: dins la finestra s'ajusta per mínims quadrats no lineals
   (`scipy.optimize.curve_fit`) el model gaussià amb línia base lineal:

   ```text
   y(x) = y0 + b · (x − μ) + A · exp(-(x - μ)² / (2σ²))
   ```

   on `b` és el pendent de la línia base, que permet absorbir el fons inclinat
   de l'espectre. Les restriccions són `A ≥ 0`, `σ > 0` i `μ` dins el rang de
   la finestra. Els valors inicials s'estimen a partir del màxim de la finestra,
   d'una recta de base ajustada a les dades del voltant del pic i de l'amplada
   del pic.
4. **Resultat**: es calcula el màxim de la funció ajustada completa (gaussiana
   més línia base lineal) i la seva qualitat:
   - `peak_x`: posició del màxim de la funció ajustada completa. Quan la línia
     base té pendent, pot diferir lleugerament del centre `μ` de la gaussiana.
   - `peak_height`: alçada del màxim de la funció ajustada completa.
   - `μ`: centre de la gaussiana ajustada.
   - `y0`: valor de la línia base a la longitud d'ona `μ`.
   - `b`: pendent de la línia base (canvi de la base per unitat de longitud d'ona).
   - `A`: amplitud del pic.
   - `σ`: desviació estàndard de la gaussiana.
   - `FWHM`: amplada a mitja alçada, `2·sqrt(2·ln 2)·σ ≈ 2.3548·σ`.
   - `R²`: coeficient de determinació de l'ajust dins la finestra.

## Sortida

Amb un únic espectre (CSV o full amb una sola mostra sense nom), la sortida
per consola és:

```text
Resultat de l'ajust gaussià
  Longitud d'ona del pic:      524.2321
  Alçada del pic:              1.637260
  Centre gaussià (mu):         526.8293
  Línia base al pic (y0):      0.842189
  Pendent de la base (b):      -0.003232
  Amplitud (A):                0.790885
  Sigma:                       25.1422
  FWHM:                        59.2053
  R²:                          0.999941
```

Amb diverses mostres, s'imprimeix un bloc de resultat individual per cada
mostra seleccionada, encapçalat amb el seu nom:

```text
Mostra: 100peg
Resultat de l'ajust gaussià
  Longitud d'ona del pic:      524.2321
  ...

Mostra: 80peg
Resultat de l'ajust gaussià
  Longitud d'ona del pic:      526.3288
  ...
```

El gràfic mostra l'espectre experimental, la corba gaussiana ajustada (amb la
seva línia base lineal) i un marcador al màxim de la funció ajustada amb la
seva longitud d'ona i alçada. La corba ajustada es dibuixa només dins la
finestra local utilitzada per a l'ajust al voltant del pic detectat, no sobre
tot el rang de l'espectre.
Amb diverses mostres es genera un **únic gràfic combinat**: cada mostra té un
color propi, la corba experimental es dibuixa més fina i translúcida,
l'ajust gaussià discontinu i més gruixut, i la llegenda identifica cada mostra.

Si una mostra no es pot ajustar, s'informa de l'error i es continua amb la
resta; el programa retorna un codi de sortida diferent de zero.

## Estructura del projecte

```text
peak_analyzer/
├── .github/
│   └── workflows/
│       ├── ci.yml                 # CI: ruff + pytest
│       └── windows-installer.yml  # genera l'instal·lador de Windows
├── AGENTS.md
├── documentacio.md
├── docs/
│   ├── cvt11+15_func_7-10-25.csv  # resultat d'exemple
│   ├── cvt11+15_func_7-10-25.png  # gràfic d'exemple
│   └── cvt29_mpa-peg.png          # gràfic d'exemple amb els pics trobats
├── pyproject.toml
├── installer/
│   ├── launcher.py                # punt d'entrada de l'executable de Windows
│   └── peak_analyzer.iss          # script d'Inno Setup (instal·lador de Windows)
├── scripts/
│   └── install_ubuntu.sh        # instal·lador per a Ubuntu (apt + venv + menú)
├── exemples/                    # fitxers de mostra (CSV, XLS i XLSX)
├── peak_analyzer/
│   ├── __init__.py
│   ├── __main__.py     # execució amb python -m peak_analyzer
│   ├── io.py           # lectura i validació de CSV, XLS i XLSX
│   ├── fitting.py      # model gaussià i ajust
│   ├── plot.py         # gràfic d'un o diversos espectres i ajustos
│   ├── service.py      # lògica de negoci compartida per CLI i GUI
│   ├── gui.py          # interfície gràfica (CustomTkinter)
│   ├── cli.py          # interfície de línia d'ordres
│   └── assets/         # icona de l'aplicació (veure «Icona»)
└── tests/
    ├── data/
    │   ├── espectre.xls           # fitxer XLS petit per a les proves
    │   └── cvt29_mpa-peg.xlsx     # exemple real amb 9 mostres
    ├── test_peak_analyzer.py      # proves automatitzades
    ├── test_service.py            # proves de la lògica de negoci
    └── test_gui.py                # proves de la interfície gràfica
```

## Ús com a llibreria

Amb un espectre:

```python
from peak_analyzer import fit_gaussian_peak, read_spectrum

x, y = read_spectrum("espectre.csv")
result = fit_gaussian_peak(x, y, window=None)
print(result.peak_x, result.peak_height, result.r_squared)
```

Amb tots els espectres d'un fitxer XLS/XLSX:

```python
from peak_analyzer import fit_gaussian_peak, read_spectra

spectra = read_spectra("espectres.xlsx")
for spectrum in spectra:
    x, y = spectrum.x, spectrum.y
    result = fit_gaussian_peak(x, y)
    print(spectrum.name, result.peak_x, result.peak_height, result.r_squared)
```

`read_spectrum` també funciona amb XLS/XLSX i retorna el primer espectre del
fitxer.

## Proves

```bash
# Amb les dependències de desenvolupament instal·lades (pip install -e ".[dev]")
pytest
ruff check .
```

Les proves inclouen espectres sintètics (gaussiana exacta, gaussiana amb
soroll i espectre amb dos pics), lectura de diferents formats CSV, lectura de
fitxers XLSX i XLS amb diverses mostres, selecció de mostres, errors
d'entrada, gràfic individual i combinat i execució de la CLI.

Hi ha un flux de treball de GitHub Actions (`.github/workflows/ci.yml`) que
executa `ruff check .` i `pytest` automàticament a cada push i pull request.

## Limitacions

- Només es llegeix la primera fulla dels llibres XLS/XLSX.
- En XLS/XLSX i CSV els espectres han d'estar bé en blocs de dues columnes
  consecutives (longitud d'ona i absorbància, format de parells), bé en una
  columna de longitud d'ona seguida de columnes d'absorbància (format
  compartit); no s'admeten mostres en files ni columnes disperses. En CSV el
  format de parells múltiple no es llegeix sencer: se n'agafa només el primer
  parell.
- Pel que fa a l'ajust, se selecciona automàticament el pic local més
  prominent de cada espectre; `--window` només canvia l'amplada de la regió
  d'ajust al voltant d'aquest pic, no permet triar-ne un altre.
- S'ajusta un únic pic gaussià amb línia base lineal.
- La qualitat de l'ajust es pot valorar amb `R²`; valors baixos indiquen que
  el model gaussià o la finestra no descriuen bé el pic.
