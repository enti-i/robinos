<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<img src="assets/robin.svg" width="112" height="112" alt="ro.bin Logo">

# ro.bin

[Deutsch](#deutsch) · [English](#english) · [Status](docs/STATUS.md) · [M0](https://github.com/enti-i/robinos/issues/1)

## Deutsch

ro.bin ist eine geplante Arch-basierte Linux-Distribution für x86_64.
Drei Desktops sollen denselben Wayland-Compositor nutzen. Je nach Edition
ändern sich die Anordnung der Bedienelemente, die Gesten und die Tastenkürzel.

**Stand M4** · Der Rust-Kern verwaltet Fensterpositionen, Stapelreihenfolge und Fokus.
GTK4-Panels für drei Editionen und eine Anwendungssuche laufen in einer Winit-Sitzung.
Icon-Themes, Logos, Wallpaper und Startdesigns werden aus eigenen Generatoren gebaut.
Es gibt noch kein installierbares ISO und keine vollständige Desktop-Sitzung.

| Edition | Bedienung | Geplantes Layout |
| --- | --- | --- |
| **ro.min** | Tastatur und Touchpad | Obere Leiste, zentriertes Dock und Suche |
| **ro.win** | Maus und Tastatur | Untere Taskleiste, Startmenü und Fensterzonen |
| **ro.gin** | Touch und Tablet | Große Karten, Schnellzugriff und Bildschirmtastatur |

Für alle Editionen sind Btrfs-Snapshots und ein lokaler KI-Assistent vorgesehen.
Modelle sollen erst auf Wunsch nach der Installation geladen werden.

## English

ro.bin is a planned Arch-based Linux distribution for x86_64.
Three desktops will share a Wayland compositor. Each edition will define
its own layout, gestures and keyboard shortcuts.

**M4** · The Rust core handles window placement, stacking and focus.
GTK4 panels for three editions and an application search run in a Winit session.
Icon themes, logos, wallpapers and boot designs come from our own generators.
There is no installable ISO or complete desktop session yet.

| Edition | Input | Planned layout |
| --- | --- | --- |
| **ro.min** | Keyboard and touchpad | Top bar, centered dock and search |
| **ro.win** | Mouse and keyboard | Bottom taskbar, start menu and snap zones |
| **ro.gin** | Touch and tablet | Large cards, quick controls and on-screen keyboard |

All editions will support Btrfs snapshots and a local AI assistant.
Model downloads will be optional after installation.

## Lokal prüfen / Run checks

Voraussetzungen / Requirements · Git, Bash, GNU Make, Python 3.11+, pytest, uv, Rust stable (Cargo, rustfmt, Clippy), libxkbcommon-dev, EGL, libgtk-4-dev, libgtk4-layer-shell-dev, libinput-dev, libseat-dev, libdrm-dev, libgbm-dev, libudev-dev

```bash
git clone https://github.com/enti-i/robinos.git
cd robinos
uv tool install reuse==6.3.0
export PATH="$(uv tool dir --bin):$PATH"
cargo build --workspace --locked
make lint
make test
```

[Entwicklung / Development](docs/BUILDING.md) · [Architektur / Architecture](docs/ARCHITECTURE.md) · [Symbole / Icons](docs/ICONS.md) · [Mitmachen / Contributing](CONTRIBUTING.md) · [Sicherheit / Security](SECURITY.md)

Code & Dokumentation / Code & documentation · [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt)

Logo, Icons und Startdesigns / Logo, icons and boot designs · [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) · ro.bin contributors
