<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Stand / Status

| Phase | Funktion / Feature | Status |
| --- | --- | --- |
| M0 | Öffentliches Repository / Public repository | done |
| M0 | Lizenzen, CI, GitHub-Einstellungen / Licensing, CI, GitHub settings | in progress |
| M1 | Fensterpositionen und Fokus / Window placement and focus | done |
| M1 | Zwei Fenster im Headless-Test / Two surfaces in a headless test | done |
| M1 | Winit, GLES, XDG-Toplevel, list-windows | done |
| M2–M3 | Panel, Eingabe und Grafik / Panel, input and rendering | planned |
| M4–M5 | Symbole, Sitzung und Apps / Icons, session and apps | planned |
| M6–M7 | ISO, Installation und Snapshots / ISO, installation and snapshots | planned |
| M8–M9 | Lokale KI und Veröffentlichung / Local AI and release | planned |

GitHub verweigert der Integration die Verwaltung der Einstellungen (HTTP 403).
Branch-Schutz und Sicherheitsoptionen sind ungeprüft.

GitHub denies settings administration to the integration (HTTP 403).
Branch protection and security options remain unverified.

M1 unterstützt einen virtuellen Ausgang und SHM-Puffer. Popups werden abgewiesen.
Der Headless-Test prüft Geometrie, Fokus und Frame-Rückmeldungen. Er liest keine Pixel aus.

M1 supports one virtual output and SHM buffers. Popups are dismissed.
The headless test checks geometry, focus and frame callbacks. It does not sample pixels.
