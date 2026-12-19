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
