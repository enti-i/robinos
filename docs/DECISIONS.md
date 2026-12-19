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
