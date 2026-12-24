Aquest és un projecte per fer un programa d'analitzar espectres de UV-visible.

# Objectius
 - Llegir arxius CSV del espectre i trobar el valor del pic ajustant-lo a una funció.

# Coses a evitar
 - No volem el valor màxim, s'ha d'ajustar a una funció i trobar el màxim de la funció.

# Documentació
 - Cal fer una documentació del programa i guardar-la a `documentacio.md`.

# Regles de disseny per a la GUI (CustomTkinter)
- Separa sempre la lògica de negoci de la interfície en fitxers diferents.
- Fes servir `grid()` amb `columnconfigure` i `rowconfigure` perquè la finestra sigui responsive (evita `place()` amb coordenades fixes).
- Mantén marges generosos i coherents (`padx=15, pady=10`) entre els elements.
- Executa sempre les tasques pesades en un fil separat (`threading.Thread`) perquè la finestra no es congeli.
- Aplica una jerarquia visual clara: títols en negreta, subtítols en gris suau i un únic color d'accent per al botó principal.

