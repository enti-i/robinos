<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Architektur / Architecture

Geplant ist eine gemeinsame Sitzung. `robin-session` liest `/etc/robin/edition`
und lädt Komponenten, Design und Tastenkürzel aus `/usr/share/robin/editions/<edition>/`.
Der Compositor verwaltet Fenster und Eingaben. Die Shell zeigt den Zustand der Systemdienste an.

The planned session uses shared binaries. `robin-session` reads `/etc/robin/edition`
and loads components, themes and bindings from `/usr/share/robin/editions/<edition>/`.
The compositor manages surfaces and input. Shell components display system service state.

[Entscheidungen / Decisions](DECISIONS.md)
