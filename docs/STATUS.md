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
| M3 | Eingabe und Grafik / Input and rendering | done |
| M4 | Icon-Generator und Icon-Themes / Icon generator and icon themes | done |
| M4 | Logos, Wallpaper, Plymouth und GRUB / Logos, wallpapers, Plymouth and GRUB | done |
| M5 | Sitzung und Apps / Session and apps | planned |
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

M3 stellt einen verbundenen DRM-Ausgang, GBM/EGL, libseat, libinput und die Protokollseite der Sitzungssperre bereit.
Softwaretests decken Gesten, Fensterzonen, Sperren, Shader und Super-Tap ab. Direkter Bildaufbau, VT-Wechsel und physische Touchgeräte sind ungeprüft.
Die Sperre enthält keine Anmeldung. Nicht als Sicherheitssperre einsetzen. Mehrmonitorbetrieb, Hotplug, Tablet-Erkennung, Snap-Flyout und Übersicht bleiben offen.

M3 adds one connected DRM output, GBM/EGL, libseat, libinput and the session lock protocol.
Software tests cover gesture recognition, snapping, lock state, shaders and Super tap. Direct scanout, VT switching and physical touch devices remain unverified.
Session lock has no authentication UI. Do not rely on it for secure locking. Multiple outputs, hotplug, tablet detection, snap flyout and overview remain open.

M4 erzeugt 91 Symbole in vier freedesktop-Themes (`robin-min`, `robin-win`, `robin-gin`, `robin-base`), mit regulären und symbolischen Varianten.
Die Tests prüfen SVG-Gültigkeit, Determinismus, Kontraste, Größenlimits und die Namensliste aus `robin-ui-kit`.
Branding erzeugt Logo-Varianten, 1920×1080-Wallpaper, Plymouth-Script-Theme mit 20 Einzelbildern, GRUB-Theme mit neunteiligem Auswahlbild und die `os-release`-Texte.
Nicht geprüft: Installation in ein Image, Boot von Plymouth und GRUB, `gtk-update-icon-cache` (in CI nicht installiert), Darstellung der Symbole in der Shell.
Die Wortmarke braucht die Schrift Inter; die GRUB-Schriften brauchen `grub-mkfont` zur Bauzeit. Paketierung folgt in M6, die Shell nutzt die Symbole ab M5.

M4 generates 91 icons in four freedesktop themes (`robin-min`, `robin-win`, `robin-gin`, `robin-base`) with regular and symbolic variants.
Tests cover SVG validity, determinism, contrast, size limits and the name list from `robin-ui-kit`.
Branding generates logo variants, 1920×1080 wallpapers, a Plymouth script theme with 20 frames, a GRUB theme with nine-slice selection pixmaps and the `os-release` texts.
Not verified: installation into an image, Plymouth and GRUB boot, `gtk-update-icon-cache` (not installed in CI) and icon rendering in the shell.
The wordmark needs the Inter font; GRUB fonts need `grub-mkfont` at build time. Packaging follows in M6; the shell uses the icons from M5.
