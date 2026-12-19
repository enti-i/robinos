<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Rechtliches / Legal

## Lizenzen / Licenses

Code und Dokumentation stehen unter GPL-3.0-or-later. Eigene Grafiken (Logo, Symbole, Wallpaper, Plymouth- und GRUB-Themes) stehen unter CC-BY-SA-4.0. Jede Datei trägt SPDX-Kennungen; `make lint` prüft die REUSE-Konformität. Fremde Schriften und Abhängigkeiten behalten ihre eigenen Lizenzen.

Code and documentation are licensed under GPL-3.0-or-later. Original artwork (logo, icons, wallpapers, Plymouth and GRUB themes) is licensed under CC-BY-SA-4.0. Every file carries SPDX tags; `make lint` verifies REUSE compliance. Third-party fonts and dependencies keep their own licenses.

## Abhängigkeiten / Dependencies

`cargo deny check` prüft die Rust-Abhängigkeiten gegen `deny.toml`: erlaubte Lizenzen, Sicherheitslücken aus der RustSec-Datenbank, Quellen und doppelte Versionen. Python-Teilprojekte nutzen nur die Standardbibliothek. `make sbom` erzeugt eine CycloneDX-Stückliste aus `Cargo.lock` und den Python-Paketen.

`cargo deny check` checks Rust dependencies against `deny.toml`: allowed licenses, RustSec advisories, sources and duplicate versions. Python subprojects use the standard library only. `make sbom` generates a CycloneDX bill of materials from `Cargo.lock` and the Python packages.

## Marken / Trademarks

Für Forks gelten eigene Namen und Logos; siehe [TRADEMARKS.md](../TRADEMARKS.md). Die Namen "Arch Linux" und "Calamares" gehören ihren jeweiligen Inhabern und werden nur beschreibend genannt.

Forks need their own names and logos; see [TRADEMARKS.md](../TRADEMARKS.md). The names "Arch Linux" and "Calamares" belong to their owners and are used descriptively only.

## KI-Dienst / AI service

`robin-ai` sendet keine Daten an einen Cloud-Dienst. Anfragen gehen an einen lokal konfigurierten Ollama-Dienst, sofern einer läuft. Ohne ausdrückliche Bestätigung führt der Dienst keine privilegierten Befehle aus; jede Aktion steht im Audit-Protokoll unter `~/.local/state/robin-ai/audit.log`. Modelle sind nicht Teil des Images und haben eigene Lizenzen; prüfe die Modellkarte vor dem Laden. Siehe [AI.md](AI.md).

`robin-ai` sends no data to a cloud service. Requests go to a locally configured Ollama service when one is running. The service runs no privileged command without explicit confirmation; every action is recorded in the audit log at `~/.local/state/robin-ai/audit.log`. Models are not part of the image and have their own licenses; check the model card before pulling. See [AI.md](AI.md).

## Gewährleistung / Warranty

Die Software wird ohne Gewährleistung bereitgestellt, wie in GPL-3.0-or-later und CC-BY-SA-4.0 beschrieben. Vor einem Produktiveinsatz prüfe die offenen Punkte in [STATUS.md](STATUS.md), besonders die Sitzungssperre.

The software comes with no warranty, as stated in GPL-3.0-or-later and CC-BY-SA-4.0. Before production use, review the open items in [STATUS.md](STATUS.md), especially the session lock.
