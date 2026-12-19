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
