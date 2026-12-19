<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Entwicklung / Development

Im Projektverzeichnis prüft `make lint` Lizenzangaben und verbotene Begriffe.
`make test` prüft die lokalen Dokumentationslinks und den Filter mit gültigen und ungültigen Eingaben.
Die [README](../README.md) beschreibt die Einrichtung. ISO-Builds folgen in M6.

From the project root, run `make lint` for licensing and terminology checks.
Run `make test` to validate local documentation links and exercise both acceptance and rejection by the filter.
See the [README](../README.md) for setup. ISO builds are planned for M6.

## M1 · Wayland

Unter Linux werden libxkbcommon mit Entwicklungsdateien und für Winit ein Grafikserver mit EGL benötigt.
Mit `make dev-run` startet eine leere Sitzung. Starte Clients in einem zweiten Terminal mit dem ausgegebenen Wert für `WAYLAND_DISPLAY`.
Ein Klick setzt den Fokus. Alt und die linke Maustaste bewegen das Fenster.
Der Headless-Modus benötigt ein privates `XDG_RUNTIME_DIR` und keine Anzeige.

Linux requires the libxkbcommon development files. Winit also requires a display with EGL.
Run `make dev-run` to open an empty session. In another terminal, launch clients using the printed `WAYLAND_DISPLAY`.
Click to focus. Alt and left drag move the surface.
Headless mode needs a private `XDG_RUNTIME_DIR` and runs without a display.

```bash
cargo run --locked -p robin-comp -- --backend headless
# In another terminal with the same XDG_RUNTIME_DIR
printf '%s\n' '{"command":"list-windows"}' | socat - UNIX-CONNECT:"$XDG_RUNTIME_DIR/robin-comp.sock"
```

`make test` startet einen privaten Compositor mit zwei SHM-Fenstern.
Für beide Backends mit X11 und EGL gilt der folgende Befehl.

`make test` starts a private compositor with two SHM surfaces.
With X11 and EGL, run both backends using the following command.

```bash
cargo test --locked --test session -- --include-ignored
```

## M2 · GTK4

Installiere die Entwicklungsdateien für GTK4 und gtk4-layer-shell, Xvfb, xauth sowie Pillow und jsonschema für Python ab 3.11.
Baue alle Programme mit `cargo build --workspace --locked`. Nach `make dev-run` den ausgegebenen Socket im zweiten Terminal verwenden.
Ein Klick auf die linke Schaltfläche öffnet die Suche. Eingabe startet den ersten Treffer, Escape schließt das Fenster.

Install GTK4 and gtk4-layer-shell development packages, Xvfb, xauth, Pillow and jsonschema for Python 3.11 or later.
Build with `cargo build --workspace --locked`. Run `make dev-run` and use the printed socket in another terminal.
Click the panel button to search. Enter launches the first match and Escape closes the overlay.

```bash
# Example when the compositor printed wayland-1
export WAYLAND_DISPLAY=wayland-1 GDK_BACKEND=wayland GSK_RENDERER=cairo
target/debug/robin-panel min
```

`make screenshots` prüft alle Editionen in Xvfb. Die sechs Aufnahmen liegen in `target/screens`.
`make screenshots` tests all editions under Xvfb and writes six captures to `target/screens`.

## M3 · DRM und GPU / DRM and GPU

Zusätzlich nötig sind die Entwicklungsdateien für libseat, libinput, GBM, libudev und libdrm.
`make gpu-test` erfordert einen vorhandenen Grafikserver mit Hardware-EGL.
`ROBIN_REQUIRE_GPU=1` lehnt bekannte Software-Renderer und nicht nachweisbare Geräte ab.
Auf einer freien lokalen TTY mit aktivem Sitz, angeschlossenem Monitor und privatem Laufzeitverzeichnis startet
`ROBIN_REQUIRE_GPU=1 target/debug/robin-comp --backend drm` den ersten geeigneten Ausgang.
Der DRM-Test kann den Bildschirm übernehmen. Führe ihn auf einer Testmaschine aus.

Install development packages for libseat, libinput, GBM, libudev and libdrm.
`make gpu-test` requires a running display server with hardware EGL.
`ROBIN_REQUIRE_GPU=1` rejects known software renderers and unverified devices.
From a dedicated TTY with an active seat, private runtime directory and attached monitor, use
`ROBIN_REQUIRE_GPU=1 target/debug/robin-comp --backend drm` for direct scanout.
Use a test machine since this command can take over the screen.

| Taste / Key | Funktion / Action |
| --- | --- |
| Super | Suche umschalten / Toggle search |
| Super + ← / → / ↑ | Links, rechts oder maximiert / Left, right or full |
| Super + Page Up / Page Down | Arbeitsfläche wechseln / Switch workspace |
| Alt + Tab | Fokus wechseln / Cycle focus |
| Alt + Ziehen / Drag | Fenster verschieben oder am Rand einrasten / Move or snap to edge |

## M4 · Symbole und Marke / Icons and brand

Für die Python-Tests werden `pytest` (getestet mit 9.2) und Python 3.11 oder neuer benötigt; sonst sind keine Fremdbibliotheken nötig.
`make icons` erzeugt die Themes `robin-min`, `robin-win`, `robin-gin` und `robin-base` in `target/icons`.
`make branding` erzeugt Logos, Wallpaper, Plymouth- und GRUB-Themes sowie die `os-release`-Texte in `target/branding`.
Für GRUB-Schriften optional `make branding FONT=/pfad/Inter-Regular.ttf`; das verlangt `grub-mkfont` aus dem Paket `grub`.
Die Tests prüfen SVG-Gültigkeit, Determinismus, Kontraste, Größenlimits, PNG-Strukturen und den GRUB-Schriftnamen.
Details stehen in [ICONS.md](ICONS.md).

The Python tests need `pytest` (tested with 9.2) and Python 3.11 or newer; no other third-party modules are required.
`make icons` writes the themes `robin-min`, `robin-win`, `robin-gin` and `robin-base` to `target/icons`.
`make branding` writes logos, wallpapers, Plymouth and GRUB themes and the `os-release` texts to `target/branding`.
For GRUB fonts, optionally run `make branding FONT=/path/Inter-Regular.ttf`; this needs `grub-mkfont` from the `grub` package.
The tests cover SVG validity, determinism, contrast, size limits, PNG structure and the GRUB font name.
See [ICONS.md](ICONS.md) for details.
