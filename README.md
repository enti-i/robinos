<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<img src="assets/robin.svg" width="112" height="112" alt="ro.bin Logo">

# ro.bin

[Deutsch](#deutsch) · [English](#english) · [Status](docs/STATUS.md) · [M0](https://github.com/enti-i/robinos/issues/1)

## Deutsch

ro.bin ist eine geplante Arch-basierte Linux-Distribution für x86_64.
Drei Desktops sollen denselben Wayland-Compositor nutzen. Je nach Edition
ändern sich die Anordnung der Bedienelemente, die Gesten und die Tastenkürzel.

**Stand M9 (v0.1.0 vorbereitet)** · Der Rust-Kern verwaltet Fensterpositionen, Fokus und Eingabe.
`robin-session` startet Compositor und Apps je Edition: Panel, Dock, Schnelleinstellungen, Benachrichtigungen, Dateien, Einstellungen, Sperre, Anmeldung und Overlay.
Skripte bauen eine Arch-Live-ISO mit Calamares-Installation, Btrfs-Snapshots und Rollback.
Ein lokaler KI-Dienst (`robin-ai`) nutzt Ollama, nur auf Wunsch und ohne Cloud.
Es gibt noch kein veröffentlichtes ISO: ISO-Bau, Installation und KI-Lauf sind ungeprüft; offene Punkte stehen in [STATUS](docs/STATUS.md).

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

**M9 (v0.1.0 prepared)** · The Rust core handles window placement, focus and input.
`robin-session` starts the compositor and per-edition apps: panel, dock, quick settings, notifications, files, settings, lock, greeter and overlay.
Scripts build an Arch live ISO with Calamares installation, Btrfs snapshots and rollback.
A local AI service (`robin-ai`) uses Ollama, on request only and without a cloud.
No ISO is published yet: ISO build, installation and AI runs are unverified; open items are in [STATUS](docs/STATUS.md).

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

[Entwicklung / Development](docs/BUILDING.md) · [Architektur / Architecture](docs/ARCHITECTURE.md) · [ISO](docs/ISO.md) · [Installation](docs/INSTALL.md) · [KI / AI](docs/AI.md) · [Symbole / Icons](docs/ICONS.md) · [Rechtliches / Legal](docs/LEGAL.md) · [Mitmachen / Contributing](CONTRIBUTING.md) · [Sicherheit / Security](SECURITY.md)

Code & Dokumentation / Code & documentation · [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt)

Logo, Icons und Startdesigns / Logo, icons and boot designs · [CC-BY-SA-4.0](LICENSES/CC-BY-SA-4.0.txt) · ro.bin contributors
