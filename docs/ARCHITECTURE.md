<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Architektur / Architecture

Geplant ist eine gemeinsame Sitzung. `robin-session` liest `/etc/robin/edition`
und lädt Komponenten, Design und Tastenkürzel aus `/usr/share/robin/editions/<edition>/`.
Der Compositor verwaltet Fenster und Eingaben. Die Shell zeigt den Zustand der Systemdienste an.

The planned session uses shared binaries. `robin-session` reads `/etc/robin/edition`
and loads components, themes and bindings from `/usr/share/robin/editions/<edition>/`.
The compositor manages surfaces and input. Shell components display system service state.

## Sitzung / Session
`robin-session <edition>` startet `robin-comp --backend winit|drm` (Auswahl über `ROBIN_BACKEND`), wartet auf `robin-comp.sock`, liest `WAYLAND_DISPLAY` und startet dann die Komponenten aus `/usr/share/robin/editions/<edition>/edition.toml` mit `ROBIN_EDITION` und `ROBIN_ICON_THEME`. Beim Ende des Compositors beendet sie alle Kindprozesse. Unter greetd startet `robin-comp --client robin-greeter`; der Greeter reicht Anmeldungen an greetd weiter.

`robin-session <edition>` starts `robin-comp --backend winit|drm` (selected by `ROBIN_BACKEND`), waits for `robin-comp.sock`, reads `WAYLAND_DISPLAY` and then starts the components from `/usr/share/robin/editions/<edition>/edition.toml` with `ROBIN_EDITION` and `ROBIN_ICON_THEME`. When the compositor exits it stops all child processes. Under greetd, `robin-comp --client robin-greeter` runs the greeter, which forwards logins to greetd.

## Schichten / Layers
- `crates/robin-comp`: Wayland-Compositor (Smithay), Eingabe, Sitzungssperre, IPC.
- `crates/robin-ui-kit`: gemeinsame GTK4-Hilfen, Design, Icon-Auflösung, Einstellungen.
- `crates/robin-{panel,dock,quick,notify,osd,files,settings,lock,greeter,overlay}`: GTK4-Anwendungen.
- `crates/robin-{session,edition,ctl}`: Start, Editionen und Steuerung.
- `ai/robin-ai`: KI-Dienst (D-Bus `org.robin.AI`, CLI, Ollama, Werkzeuge, Audit).
- `tools/{icons,branding,tone,ci}`: Generatoren, Farbwerkzeug und Prüfskripte.
- `packages/`, `profiles/`, `build/`: Arch-Pakete, archiso-Profile und ISO-Bau.

- `crates/robin-comp`: Wayland compositor (Smithay), input, session lock, IPC.
- `crates/robin-ui-kit`: shared GTK4 helpers, theme, icon lookup, settings.
- `crates/robin-{panel,dock,quick,notify,osd,files,settings,lock,greeter,overlay}`: GTK4 applications.
- `crates/robin-{session,edition,ctl}`: start-up, editions and control.
- `ai/robin-ai`: AI service (D-Bus `org.robin.AI`, CLI, Ollama, tools, audit).
- `tools/{icons,branding,tone,ci}`: generators, colour tool and check scripts.
- `packages/`, `profiles/`, `build/`: Arch packages, archiso profiles and ISO build.

## Installation / Installation
Calamares installiert von der Live-ISO, Snapper legt Btrfs-Snapshots an, `robin-rollback` listet sie und trägt sie in den GRUB-Start ein.

Calamares installs from the live ISO, Snapper creates Btrfs snapshots, `robin-rollback` lists them and adds them to the GRUB boot menu.

[Entscheidungen / Decisions](DECISIONS.md)
