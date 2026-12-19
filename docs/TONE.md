<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Dynamische Farben / Dynamic colors

`robin-tone` leitet aus einem Wallpaper eine Seed-Farbe und tonale Paletten ab.
Die Berechnung nutzt nur die Python-Standardbibliothek: sRGB, Linearlicht und
OKLab/OKLCH, deterministisches k-means auf höchstens 64×64 Bildpunkten.
Die Paletten Primary, Secondary, Tertiary, Neutral und Error liefern Tonstufen
0–100; die Rollen für Hell- und Dunkelmodus halten Textkontraste von 4,5:1 ein.
Die Ausgabe ist CSS für GTK4 mit `@define-color`-Tokens und Regeln für die
Shell-Klassen. Gleiche Eingabe erzeugt gleiche Bytes. Im UI heißt das Feature
nur „Dynamische Farben“.

`robin-tone` derives a seed color and tonal palettes from a wallpaper.
The math uses only the Python standard library: sRGB, linear light and
OKLab/OKLCH, plus deterministic k-means on at most 64×64 sampled pixels.
The Primary, Secondary, Tertiary, Neutral and Error palettes provide tones
0–100; light and dark role sets keep text contrast at 4.5:1 or higher.
Output is GTK4 CSS with `@define-color` tokens and shell class rules.
The same input yields the same bytes. The UI only calls the feature
"Dynamic colors".

## Benutzung / Usage

```bash
PYTHONPATH=tools/tone python3 -m robintone extract --wallpaper bild.ppm
PYTHONPATH=tools/tone python3 -m robintone build --wallpaper bild.ppm --out ~/.config/robin/colors.css --mode auto
python3 -m pytest tools/tone -q
```

- `--mode dark|light|auto` wählt den Modus; `auto` nimmt Dunkel bei dunklen Bildern.
  `--mode dark|light|auto` selects the mode; `auto` picks dark for dark images.
- `--seed '#rrggbb'` überschreibt die extrahierte Farbe.
  `--seed '#rrggbb'` overrides the extracted color.
- PPM (P3/P6) braucht keine Zusatzpakete. PNG und JPEG brauchen Pillow.
  PPM (P3/P6) needs no extra packages. PNG and JPEG need Pillow.

## Einbindung / Integration

`robin-ui-kit` lädt `$XDG_CONFIG_HOME/robin/colors.css` (meist
`~/.config/robin/colors.css`) nach dem Edition-Theme, wenn die Datei existiert.
`robin-settings` stößt die Erzeugung beim Wallpaperwechsel an und meldet einen
fehlenden Wallpaper als Fehler.

`robin-ui-kit` loads `$XDG_CONFIG_HOME/robin/colors.css` (usually
`~/.config/robin/colors.css`) after the edition theme when the file exists.
`robin-settings` regenerates it on wallpaper changes and reports a missing
wallpaper as an error.

## Lücken / Gaps

- Pillow ist optional; ohne Pillow funktionieren nur PPM-Dateien.
  Pillow is optional; without Pillow only PPM files work.
- Die Farben werden aus abgetasteten Bildpunkten berechnet, nicht aus allen Pixeln.
  Colors are computed from sampled pixels, not from every pixel.
- Die Einbindung in `robin-settings` und das Laden in `robin-ui-kit` sind nicht
  in dieser Umgebung getestet.
  The hook in `robin-settings` and the loading in `robin-ui-kit` are not tested
  in this environment.
