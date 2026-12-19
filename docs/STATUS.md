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
| M5 | Sitzung und Apps / Session and apps | done |
| M6 | Arch-ISO / Arch ISO | partial |
| M7 | Installation und Snapshots / Installation and snapshots | partial |
| M8 | Lokale KI / Local AI | partial |
| M9 | Compliance und Veröffentlichung / Compliance and release | partial |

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
Mehrmonitorbetrieb, Hotplug, Tablet-Erkennung, Snap-Flyout und Übersicht bleiben offen.

M3 adds one connected DRM output, GBM/EGL, libseat, libinput and the session lock protocol.
Software tests cover gesture recognition, snapping, lock state, shaders and Super tap. Direct scanout, VT switching and physical touch devices remain unverified.
Multiple outputs, hotplug, tablet detection, snap flyout and overview remain open.

M4 erzeugt 91 Symbole in vier freedesktop-Themes (`robin-min`, `robin-win`, `robin-gin`, `robin-base`), mit regulären und symbolischen Varianten.
Die Tests prüfen SVG-Gültigkeit, Determinismus, Kontraste, Größenlimits und die Namensliste aus `robin-ui-kit`.
Branding erzeugt Logo-Varianten, 1920×1080-Wallpaper, Plymouth-Script-Theme mit 20 Einzelbildern, GRUB-Theme mit neunteiligem Auswahlbild und die `os-release`-Texte.
Nicht geprüft: Installation in ein Image, Boot von Plymouth und GRUB, `gtk-update-icon-cache` (in CI nicht installiert), Darstellung der Symbole in der Shell.

M4 generates 91 icons in four freedesktop themes (`robin-min`, `robin-win`, `robin-gin`, `robin-base`) with regular and symbolic variants.
Tests cover SVG validity, determinism, contrast, size limits and the name list from `robin-ui-kit`.
Branding generates logo variants, 1920×1080 wallpapers, a Plymouth script theme with 20 frames, a GRUB theme with nine-slice selection pixmaps and the `os-release` texts.
Not verified: installation into an image, Plymouth and GRUB boot, `gtk-update-icon-cache` (not installed in CI) and icon rendering in the shell.

M5 ergänzt `robin-session`, `robin-dock`, `robin-quick`, `robin-notify`, `robin-osd`, `robin-files`, `robin-settings`, `robin-lock`, `robin-greeter` und `robin-overlay`.
`robin-comp` startet mit `--client PROGRAMM` einen Greeter unter dem Compositor und kennt eine weiche Sperre über IPC (`lock`/`unlock`).
Unit-Tests und `make session-check` prüfen das Starten der Editionen und das Beenden der Kindprozesse in Winit.
Nicht geprüft: echtes Erscheinungsbild aller Apps unter dem Compositor, Hintergrundbild im Compositor, Mehrfachmonitore, Sortieren der Dock-Symbole per Ziehen, D-Bus-Anbindung des Overlays und die harte Sitzungssperre mit `ext-session-lock`.
`robin-lock` meldet sich über PAM (`/etc/pam.d/robin-lock`) an, lädt `libpam.so.0` aber zur Laufzeit; die Anmeldung ist ungeprüft. Bis dahin ist die Sperre keine Sicherheitssperre.

M5 adds `robin-session`, `robin-dock`, `robin-quick`, `robin-notify`, `robin-osd`, `robin-files`, `robin-settings`, `robin-lock`, `robin-greeter` and `robin-overlay`.
`robin-comp` gains `--client PROGRAM` to run a greeter under the compositor and a soft lock over IPC (`lock`/`unlock`).
Unit tests and `make session-check` cover starting each edition and stopping child processes in Winit.
Not verified: how all apps look under the compositor, compositor background image, multiple monitors, drag sorting in the dock, overlay D-Bus wiring and the hard `ext-session-lock` with authentication.
`robin-lock` authenticates through PAM (`/etc/pam.d/robin-lock`) but loads `libpam.so.0` at run time; login is unverified. Until then the lock is not a security lock.

M6 enthält `build/build.sh`, Hilfsbibliotheken, ein Arch-Build-Container (`build/Dockerfile`), Profile in `profiles/` für `min`, `win` und `gin`, Paketdefinitionen in `packages/` sowie den QEMU-Rauchtests `build/qemu-test.sh`.
Die Python-Tests prüfen Paketlisten, Template-Ersetzung, Profilaufbau und Paketmetadaten.
Nicht geprüft: ein echter ISO-Build mit `mkarchiso`, der QEMU-Start, UEFI- und BIOS-Boot, das 2-GiB-Limit und der Workflow `build-iso.yml`.

M6 contains `build/build.sh`, helper libraries, an Arch build container (`build/Dockerfile`), profiles in `profiles/` for `min`, `win` and `gin`, package definitions in `packages/` and the QEMU smoke test `build/qemu-test.sh`.
Python tests cover package lists, template rendering, profile assembly and package metadata.
Unverified: a real ISO build with `mkarchiso`, the QEMU run, UEFI and BIOS boot, the 2 GiB size limit and the `build-iso.yml` workflow.

M7 enthält die Pakete `robin-base-config` und `robin-calamares-config`, `robin-rollback` (Btrfs-Snapshots über Snapper), die PAM-Datei, Calamares-Branding für drei Editionen und `docs/INSTALL.md`.
Die Tests prüfen Konfigurationsdateien, Branding und die Listenausgabe von `robin-rollback`.
Nicht geprüft: Calamares-Lauf im Live-System, Snapshot-Erstellung und Zurücksetzen auf einem Btrfs-System, Paketinstallation per `pacman` und Autostart in der neuen Installation.

M7 contains the packages `robin-base-config` and `robin-calamares-config`, `robin-rollback` (Btrfs snapshots via Snapper), the PAM file, Calamares branding for three editions and `docs/INSTALL.md`.
Tests cover configuration files, branding and `robin-rollback` list output.
Unverified: Calamares in the live system, snapshot creation and rollback on a Btrfs system, `pacman` install and autostart in the installed system.

M8 enthält den Dienst `robin-ai` (Python 3.11, nur Standardbibliothek) mit Befehlszeile, D-Bus-Schnittstelle `org.robin.AI`, Richtlinienprüfung, Audit-Protokoll und Anbindung an einen lokalen Ollama-Dienst sowie `robin-tone` für Farbanalyse.
Die Python-Tests (88 und 25 Tests) laufen ohne Netzwerk und ohne echten Ollama-Dienst.
Nicht geprüft: echte Modellausführung, D-Bus-Aufrufe mit PyGObject, die Oberfläche des KI-Panels in `robin-settings`, Sprachausgabe und Mikrofon.
Es ist kein Sprachmodell im Image enthalten; Modelle werden nur auf ausdrückliche Anfrage geladen.

M8 contains the `robin-ai` service (Python 3.11, standard library only) with CLI, D-Bus interface `org.robin.AI`, policy checks, audit log and an optional local Ollama backend, plus `robin-tone` for colour analysis.
Python tests (88 and 25 tests) run without network or a real Ollama service.
Unverified: actual model runs, D-Bus calls with PyGObject, the AI panel UI in `robin-settings`, speech output and microphone.
No language model ships in the image; models download only on explicit request.

M9 ergänzt REUSE-Prüfung, CI-Workflows für Lint, Test, ISO-Bau und Veröffentlichung, ein SBOM-Skript (`tools/ci/sbom.py`), Übersetzungsprüfung für `po/de.po`, Prüfungen für Shell-Skripte und Python, `deny.toml` für `cargo deny` und `docs/LEGAL.md`.
Nicht geprüft: die Workflows `build-iso.yml` und `release.yml`, ein Release mit ISO-Dateien, GPG-Signaturen und die GitHub-Pages-Seite.
Es gibt noch kein veröffentlichtes Release; `v0.1.0` ist vorbereitet.

M9 adds REUSE checks, CI workflows for lint, tests, ISO builds and release, an SBOM script (`tools/ci/sbom.py`), translation coverage for `po/de.po`, shell and Python checks, `deny.toml` for `cargo deny` and `docs/LEGAL.md`.
Unverified: the `build-iso.yml` and `release.yml` workflows, a release with ISO files, GPG signatures and the GitHub Pages site.
No release has been published yet; `v0.1.0` is prepared.
