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
| M2 | Layer Shell, GTK4-Panel, Suche / Layer shell, GTK4 panel and search | done |
| M3 | Eingabe und Grafik / Input and rendering | in progress |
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

M2 prüft drei Panelpositionen und das Suchfenster. Das Panel zeigt die Uhr, Netzwerkstatus und verfügbare Akkudaten.
Die vollständigen Applets und der Sitzungsstart fehlen. Die Docks folgen in M5.

M2 verifies three panel positions and the search overlay. The panel shows time, network availability and battery capacity when present.
Full applets and session startup remain open. Docks are planned for M5.

M3 stellt den ersten verbundenen DRM-Ausgang, GBM/EGL, libseat, libinput und die Protokollseite der Sitzungssperre bereit.
Softwaretests prüfen Gesten, Fensterzonen, Sperren, Shader und Super-Tap. Der direkte Bildaufbau, VT-Wechsel und physische Touchgeräte sind ungeprüft.
Die Sperre enthält noch keine Anmeldung. Nicht als Sicherheitssperre einsetzen. Mehrmonitorbetrieb, Hotplug, Tablet-Erkennung, Snap-Flyout und Übersicht bleiben offen.

M3 adds a single connected DRM output, GBM/EGL, libseat, libinput and the session lock protocol.
Software tests cover gesture recognition, snapping, lock state, shaders and Super tap. Direct scanout, VT switching and physical touch devices remain unverified.
The lock protocol does not authenticate users. Do not rely on it for secure locking. Multiple outputs, hotplug, tablet detection, snap flyout and overview remain open.
