<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Entscheidungen / Decisions

## 001 · Desktop
Rust und Smithay erlauben eigene Fensterregeln und GLES-Effekte. GTK4 mit Layer Shell trennt Panels vom Compositor.
Rust and Smithay support custom window policies and GLES effects. GTK4 with Layer Shell keeps panels separate from the compositor.

## 002 · IPC
D-Bus bindet bestehende Dienste ein. JSON Lines auf einem Unix-Socket vereinfacht lokale Tests der Fenstersteuerung.
D-Bus integrates existing services. JSON Lines over a Unix socket simplifies local window control tests.

## 003 · Sitzung / Session
greetd übernimmt die Anmeldung. Ein eigener Greeter teilt das Design der GTK4-Shell. Python 3.11 isoliert den KI-Dienst vom UI-Prozess.
greetd handles login. A custom greeter shares the GTK4 theme. Python 3.11 keeps the AI service separate from the UI process.

## 004 · Symbole und Marke / Icons and brand
SVG-Symbole entstehen parametrisch aus einem Katalog und vier Stil-Presets; so bleiben Editionen konsistent und deterministisch.
Symbolische Varianten nutzen `currentColor` und werden von GTK eingefärbt. PNG-Assets für Favicon, Plymouth und GRUB erzeugt ein eigener Rasterer ohne Fremdbibliotheken.
Die erzeugten Dateien sind nicht versioniert; Pakete und ISO bauen sie in M6 aus den Quellen.
SVG icons come from a parametric catalog and four style presets, which keeps editions consistent and deterministic.
Symbolic variants use `currentColor` so GTK can recolor them. A small in-house rasterizer makes PNG assets for favicon, Plymouth and GRUB without third-party modules.
Generated files are not versioned; packages and the ISO will build them from source in M6.

## 005 · Sitzung und Apps / Session and apps
Ein gemeinsamer Satz GTK4-Programme dient allen Editionen; `edition.toml` legt Komponenten und Kürzel fest. `robin-session` startet zuerst `robin-comp` und liest `WAYLAND_DISPLAY` aus dessen Ausgabe, danach die Komponenten. Die weiche Sperre läuft über IPC und PAM, weil das Protokoll `ext-session-lock` noch keine Anmeldung kennt.
One shared set of GTK4 programs serves all editions; `edition.toml` selects components and bindings. `robin-session` starts `robin-comp` first, reads `WAYLAND_DISPLAY` from its output, then starts the components. The soft lock uses IPC and PAM because the `ext-session-lock` protocol still lacks an authentication path.

## 006 · ISO-Bau / ISO build
`build/build.sh` setzt die Profile aus `profiles/base` und `profiles/<edition>` zusammen und baut eigene Pakete vorher mit `makepkg` in ein lokales Repository `robin-local`. Das hält den Build reproduzierbar und ohne AUR-Abhängigkeit hoch; der Container braucht `--privileged` für Loop-Geräte. Eigenständige Pakete müssen unter 2 GiB bleiben, weil GitHub größere Release-Anhänge ablehnt.
`build/build.sh` assembles profiles from `profiles/base` and `profiles/<edition>` and builds own packages first with `makepkg` into a local `robin-local` repository. This keeps the build reproducible and free of AUR dependencies; the container needs `--privileged` for loop devices. Release assets must stay below 2 GiB because GitHub rejects larger uploads.

## 007 · Installation und Snapshots / Installation and snapshots
Calamares übernimmt die Installation mit eigenem Branding je Edition. Snapper verwaltet Btrfs-Snapshots; `robin-rollback` listet und wählt sie und schreibt GRUB-Einträge statt das laufende System umzuschalten. So bleibt der Rollback auch bei defektem Startmenü erreichbar.
Calamares installs the system with per-edition branding. Snapper manages Btrfs snapshots; `robin-rollback` lists and selects them and writes GRUB entries instead of switching the running system. Rollback therefore stays reachable even when the desktop fails to start.

## 008 · Lokale KI / Local AI
Der Dienst läuft als eigener Python-Prozess mit D-Bus-Schnittstelle und nutzt Ollama über HTTP auf der lokalen Adresse. Werkzeuge sind eine feste Liste mit Richtlinienprüfung und Bestätigung für privilegierte Aktionen; jede Aktion landet im Audit-Protokoll. Kein Modell ist im Image, damit die Mitlieferung fremder Gewichte und Lizenzen entfällt.
The service runs as a separate Python process with a D-Bus interface and talks to Ollama over HTTP on the local address. Tools are a fixed list with policy checks and confirmation for privileged actions; every action goes into the audit log. No model ships in the image, which avoids redistributing third-party weights and licenses.

## 009 · CI und Prüfwerkzeuge / CI and checks
Alle Prüfwerkzeuge sind in den Workflows auf feste Versionen gesetzt. `cargo deny` braucht mindestens 0.18.4, weil frühere Versionen `GPL-3.0-or-later` in `deny.toml` nicht lesen. `build-iso.yml` dient als wiederverwendbarer Workflow für `release.yml`, damit Tags nur einmal bauen.
All check tools are pinned to fixed versions in the workflows. `cargo deny` needs at least 0.18.4 because earlier versions cannot parse `GPL-3.0-or-later` in `deny.toml`. `build-iso.yml` is a reusable workflow called by `release.yml`, so tags build only once.
