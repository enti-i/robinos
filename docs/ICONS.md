<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Symbole und Marke / Icons and brand

Alle Symbole, Logos, Wallpaper sowie Plymouth- und GRUB-Designs werden von eigenen Generatoren erzeugt.
Die Quellen liegen in `tools/icons/` und `tools/branding/`. Beide Generatoren nutzen nur die Python-Standardbibliothek (mindestens 3.11) und erzeugen bei gleicher Eingabe dieselben Bytes.
Die erzeugten Dateien tragen die Lizenz CC-BY-SA-4.0 und liegen nie im Repository, sondern nur im Build-Verzeichnis `target/`.

All icons, logos, wallpapers and Plymouth/GRUB designs come from our own generators.
The sources live in `tools/icons/` and `tools/branding/`. Both generators use only the Python standard library (3.11 or newer) and produce the same bytes for the same input.
Generated files use the CC-BY-SA-4.0 license and are never committed; they live in the build directory `target/` only.

## Symbole / Icons

```bash
make icons
# Gleich / same as
PYTHONPATH=tools/icons python3 -m robinicons build --edition all --out target/icons
python3 -m pytest tools/icons -q
```

`robinicons build` schreibt vier freedesktop-Themes: `robin-min`, `robin-win`, `robin-gin` und das Fallback `robin-base`.
Jedes Theme enthält `index.theme` und `scalable/{apps,actions,status,places,mimetypes}/*.svg` mit einer 128er-Ansicht.
Ist `gtk-update-icon-cache` installiert, wird der Cache erzeugt; mit `--no-cache` entfällt dieser Schritt.

`robinicons build` writes four freedesktop themes: `robin-min`, `robin-win`, `robin-gin` and the fallback `robin-base`.
Each theme holds `index.theme` and `scalable/{apps,actions,status,places,mimetypes}/*.svg` in a 128 unit view box.
When `gtk-update-icon-cache` is installed the cache is refreshed; pass `--no-cache` to skip it.

| Gruppe / Group | Inhalt / Content | Symbolisch / Symbolic |
| --- | --- | --- |
| `apps` | Programme und Edition-Symbole / applications and edition icons | nein / no |
| `actions` | Fenster-, Datei- und Medienaktionen / window, file and media actions | ja / yes |
| `status` | Netz, Batterie, Ton, Helligkeit, Benachrichtigungen / network, battery, volume, brightness, notifications | ja / yes |
| `places` | Orte und Ordner / places and folders | ja / yes |
| `mimetypes` | Dateitypen / file types | nein / no |

Symbolische Varianten heißen `<name>-symbolic.svg`, setzen nur `currentColor`, haben keine Kachel, keinen Verlauf, keine Deckkraft und keine Farbwerte.
GTK färbt sie mit der Vordergrundfarbe der Oberfläche ein. Reguläre Symbole nutzen die Palette des Themes.
Die Liste der benötigten Namen steht in `crates/robin-ui-kit/src/icons.rs` (`REQUIRED_ICONS`, `theme_name`). Die Tests vergleichen diese Liste mit dem Katalog, damit beide nicht auseinanderlaufen.

Symbolic variants are named `<name>-symbolic.svg` and use only `currentColor`. They have no tile, gradient, opacity or fixed colors.
GTK recolors them with the foreground color of the surface. Regular icons use the theme palette.
The required names live in `crates/robin-ui-kit/src/icons.rs` (`REQUIRED_ICONS`, `theme_name`). The tests compare that list with the catalog so both stay in sync.

### Stil-Presets / Style presets

Jede Edition hat `editions/<edition>/icon-style.toml`, das Fallback liegt in `tools/icons/robinicons/presets/base.toml`.
Das Schema steht in `editions/icon-style.schema.json`. Unbekannte Schlüssel und ungültige Werte brechen den Lauf mit einer klaren Meldung ab.

Each edition has `editions/<edition>/icon-style.toml`; the fallback lives in `tools/icons/robinicons/presets/base.toml`.
The schema is `editions/icon-style.schema.json`. Unknown keys and invalid values stop the run with a clear message.

| Schlüssel / Key | Bedeutung / Meaning |
| --- | --- |
| `theme` | Name des Icon-Themes / icon theme name |
| `tile` | Kachelform der Apps: `squircle`, `rounded`, `circle` / app tile shape |
| `tile_radius` | Eckenradius bei `rounded` / corner radius for `rounded` |
| `gradient` | Verlauf über die Kachel / vertical tile gradient |
| `shadow` | `soft` zeichnet zwei weiche Schattenflächen, `flat` keinen / `soft` draws two shadow layers, `flat` none |
| `start_motif` | Startsymbol: `loop` (ro.min), `pinwheel` (ro.win), `sprout` (ro.gin) |
| `folder_motif` | Dateimanager-Form: `curve` (ro.min), `tab` (ro.win), `pill` (ro.gin) |
| `palette` | `tile_top`, `tile_bottom`, `ink`, `accent`, `secondary` |
| `symbolic.light` / `symbolic.dark` | Symbolfarbe auf heller bzw. dunkler Fläche / symbolic color on light and dark surfaces |

Die Tests prüfen den Kontrast: Symbolfarben erreichen mindestens 4.5:1 gegen die Flächen aus `theme.toml`, Palettenfarben mindestens 3.0:1 gegen die Kachel.
Die Startsymbole sind eigenständige Entwürfe: eine Schleife mit Akzentpunkt (ro.min), ein vierblättriges Rad aus versetzten Blattformen (ro.win) und ein Keim aus zwei Blättern (ro.gin).
Das Dateimanager-Symbol von ro.min ist ein geschwungener Ordner ohne Gesicht.

The tests check contrast: symbolic colors reach at least 4.5:1 against the surfaces in `theme.toml`; palette colors reach at least 3.0:1 against the tile.
The start icons are original designs: a loop with an accent dot (ro.min), a four blade wheel of rotated leaf shapes (ro.win) and a sprout with two leaves (ro.gin).
The ro.min file manager icon is a curved folder without a face.

### Ein Symbol hinzufügen / Add an icon

1. Motif in `tools/icons/robinicons/catalog.py` zeichnen. Lokale Koordinaten 0..100, Rollen `ink`, `accent`, `secondary`, `cut`.
2. Eintrag in `_entries()` ergänzen (`app(...)` oder `symbolic(...)`).
3. Namen in `REQUIRED_ICONS` in `crates/robin-ui-kit/src/icons.rs` nachtragen.
4. `python3 -m pytest tools/icons -q` ausführen.

1. Draw a motif in `tools/icons/robinicons/catalog.py`. Local coordinates 0..100 with roles `ink`, `accent`, `secondary`, `cut`.
2. Add an entry in `_entries()` (`app(...)` or `symbolic(...)`).
3. Add the name to `REQUIRED_ICONS` in `crates/robin-ui-kit/src/icons.rs`.
4. Run `python3 -m pytest tools/icons -q`.

Handgepflegte SVGs sind nicht erlaubt; jedes erzeugte SVG trägt `<metadata>` mit Generator, Version, Edition, Theme, Name und Lizenz.

Hand-written SVGs are not allowed; every generated SVG carries `<metadata>` with generator, version, edition, theme, name and license.

## Marke und Startmedien / Brand and boot media

```bash
make branding
# Gleich / same as
PYTHONPATH=tools/branding python3 -m robinbranding build --edition all --out target/branding
python3 -m pytest tools/branding -q
```

Ausgabe je Edition unter `target/branding/<edition>/`:

Output per edition below `target/branding/<edition>/`:

| Pfad / Path | Inhalt / Content |
| --- | --- |
| `etc/os-release`, `etc/issue`, `etc/motd`, `etc/lsb-release` | Texte mit Variante `ro.min`, `ro.win` oder `ro.gin` / texts with the edition variant |
| `usr/share/robin/branding/logos/` | `logo-full.svg` (gleich `assets/robin.svg`), `logo-mono.svg`, `logo-inverted.svg`, `favicon.svg`, `favicon-16.png`, `favicon-32.png`, `app-icon.svg`, `app-icon-512.png`, `logo-wordmark.svg` |
| `usr/share/backgrounds/robin/wallpaper-<edition>.png` | prozedurales Wallpaper, 1920×1080 / procedural wallpaper |
| `usr/share/plymouth/themes/robin-<edition>/` | `.plymouth`, `.script`, 20 PNG-Einzelbilder mit pulsierendem Symbol / 20 PNG frames with a pulsing mark |
| `boot/grub/themes/robin-<edition>/` | `theme.txt`, `background.png`, neun `select_*.png` für die Menüauswahl, optional `.pf2`-Schriften / nine selection pixmaps and optional `.pf2` fonts |

Die PNG-Dateien erzeugt ein eigener Rasterer (`robinbranding/raster.py`) ohne Fremdbibliotheken; er nutzt Abstandsfunktionen für Kreis, Ring, Rechteck und Superellipse.
Das Plymouth-Theme ist ein Script-Theme: Der Hintergrund ist eine Vollfarbe, die Einzelbilder sind undurchsichtig und werden in der Mitte gewechselt.
Die Menüauswahl in GRUB besteht aus einem neunteiligen Bildsatz; die beiden Endstücke `select_w.png` und `select_e.png` runden die Pille ab.

The PNG files come from our own rasterizer (`robinbranding/raster.py`) with no third-party modules; it uses signed distance shapes for circle, ring, box and superellipse.
The Plymouth theme is a script theme: the background is a solid color, the frames are opaque and switch in the center.
The GRUB selection uses a nine-slice pixmap set; the two caps `select_w.png` and `select_e.png` round the pill.

### GRUB-Schriften / GRUB fonts

GRUB lädt jede `.pf2`-Datei, die neben `theme.txt` liegt, und findet Schriften über den Namen im Kopf der Datei.
Mit `--font /pfad/Inter-Regular.ttf` ruft der Generator `grub-mkfont` auf, liest den Namen aus dem PCH-Header (`NAME`-Block) und schreibt ihn in `theme.txt`.
Ohne `grub-mkfont` oder ohne `--font` bleiben die Schriftangaben leer und GRUB nutzt seine Standardschrift.

GRUB loads every `.pf2` file next to `theme.txt` and resolves fonts by the name in the file header.
With `--font /path/Inter-Regular.ttf` the generator calls `grub-mkfont`, reads the name from the `NAME` chunk and writes it into `theme.txt`.
Without `grub-mkfont` or without `--font`, the font settings stay empty and GRUB uses its default font.

## Rechtliches / Legal

Alle Formen in diesem Projekt sind von Grund auf parametrisch entworfen. Es gibt kein Tracing und keine fremden Pfade.
Das Bluetooth-Statuszeichen besteht aus zwei verbundenen Ringen und ist nicht die geschützte Bluetooth-Rune.
Die Wortmarke nutzt die Schrift Inter (SIL OFL 1.1); für die SVG-Wortmarke muss Inter installiert sein.
Die Symbole ersetzen keine Dritt-App-Symbole; Firefox und andere Programme behalten ihre eigenen Symbole.

All shapes in this project are parametric designs from scratch. There is no tracing and no third-party path.
The Bluetooth status icon uses two linked rings and is not the protected Bluetooth rune.
The wordmark uses the Inter typeface (SIL OFL 1.1); rendering the SVG wordmark needs Inter installed.
The icon themes do not replace third-party app icons; Firefox and other programs keep their own icons.

## Noch offen / Still open

- Die Themes sind noch nicht in ein ISO eingebaut; Paketierung und Installation folgen in M6.
- Die Plymouth- und GRUB-Themes wurden noch nicht auf echter Hardware oder in QEMU gebootet.
- `gtk-update-icon-cache` läuft nur, wenn das Werkzeug vorhanden ist; in CI fehlt es.
- Die Shell verwendet die Symbole ab M5.

- The themes are not yet part of an ISO; packaging and installation follow in M6.
- The Plymouth and GRUB themes have not been booted on real hardware or in QEMU yet.
- `gtk-update-icon-cache` runs only when the tool is present; CI lacks it.
- The shell uses the icons starting in M5.
