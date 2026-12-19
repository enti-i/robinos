<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Lokale KI / Local AI

## Deutsch

`robin-ai` ist der lokale KI-Dienst der Sitzung. Er läuft als Benutzerdienst
(`robin-ai.service`) und stellt `org.robin.AI` auf dem Session-Bus bereit.
Die Oberfläche (`robin-overlay`) ruft nur diese Schnittstelle auf.
Der Dienst spricht ausschließlich mit Ollama auf `127.0.0.1:11434`
(`ROBIN_OLLAMA_URL` nur für Tests). Modelle sind nicht im ISO enthalten.

### D-Bus-Schnittstelle

Bus `org.robin.AI`, Objekt `/org/robin/AI`, Schnittstelle `org.robin.AI`:

| Element | Signatur | Zweck |
| --- | --- | --- |
| `Ask` | `(ss) -> s` | Frage und Kontext senden, liefert `request_id` |
| `Cancel` | `(s)` | Laufende Anfrage abbrechen |
| `ListModels` | `() -> as` | Installierte Modelle |
| `SetModel` | `(s)` | Modell in `~/.config/robin/ai.toml` speichern |
| `ConfirmAction` | `(sb)` | Vorgeschlagene Aktion bestätigen oder ablehnen |
| Signal `Token` | `(ss)` | Antwortstück `request_id`, `token` |
| Signal `Done` | `(ss)` | Ende mit Status `ok`, `cancelled` oder `error` |
| Signal `ActionProposed` | `(sssss)` | Aktion mit Zusammenfassung und JSON-Argumenten |
| Signal `ActionResult` | `(sbs)` | Ergebnis der Ausführung |

### Werkzeuge und Bestätigung

Das Modell darf höchstens einen Werkzeugaufruf als JSON-Objekt
`{"tool": "<name>", "arguments": {...}}` ausgeben. Unbekannte Werkzeuge und
ungültige Argumente werden abgelehnt.

| Werkzeug | Bestätigung |
| --- | --- |
| `open_app`, `open_file`, `search_files`, `web_search_url` | nein |
| `set_volume`, `set_brightness`, `toggle_wifi`, `toggle_bluetooth`, `set_dark_mode`, `set_wallpaper` | nein, mit Rückgängig-Hinweis |
| `snapshot_create`, `snapshot_list` | nein |
| `snapshot_rollback`, `package_install`, `package_remove`, `service_control` | immer, über Polkit |
| `run_shell` | immer, Klartextbefehl, Zeitlimit 10 s, `bwrap`-Sandbox wenn vorhanden |

Bestätigungspflichtige Aktionen werden nie automatisch ausgeführt. Der
Policy-Engine gibt nur ein `ActionProposed`-Signal aus und wartet auf
`ConfirmAction(approved=True)`. Jede Aktion wird in
`~/.local/state/robin-ai/audit.log` protokolliert (Zeit, Eingabe, Werkzeug,
Argumente, Ergebnis).

### Prompt-Injection und Daten

Inhalte aus Dateien, Kontext und Webseiten stehen in `<data>...</data>`-Blöcken.
Der Systemprompt kennzeichnet sie als nicht vertrauenswürdige Daten. Der
Werkzeugparser entfernt diese Blöcke vor der Auswertung, damit Text in Daten
nie einen Werkzeugaufruf auslöst.

### Modellwahl und Lizenz

`robin-ai` schlägt anhand von RAM und VRAM ein Modell vor:
`qwen2.5:1.5b` unter 8 GiB, `qwen2.5:3b` unter 16 GiB, sonst `qwen2.5:7b`.
Die Qwen2.5-Modelle stehen laut Modellkarte unter Apache-2.0. Die Lizenz ist
vor jedem Download erneut auf der Modellkarte zu prüfen. Das Modell wird nur
auf ausdrückliche Anfrage geladen (`robin-ai pull [modell]`, mit Rückfrage).

### Befehle und Dateien

`robin-ai status`, `robin-ai models`, `robin-ai set-model <name>`,
`robin-ai pull [modell] [--yes]`, `robin-ai clear-history`, `robin-ai serve`,
`robin-ai ask <text>` (ohne D-Bus).

Konfiguration: `~/.config/robin/ai.toml` (Modell, Berechtigungen für
Fenstertitel und ausgewählte Dateien, Standard aus).
Zustand: `~/.local/state/robin-ai/audit.log` und `history.jsonl`.
Einheiten: `robin-ai.service` (Benutzer), Drop-in
`ollama.service.d/10-robin.conf` (`Nice=5`).

### Prüfen und Lücken

`python3 -m pytest ai/robin-ai/tests -q` prüft Werkzeugparser, Policy-Engine,
Audit-Log, Verlauf und einen lokalen Mock-Ollama-Server.
Nicht geprüft: echter Ollama-Betrieb mit einem Modell, D-Bus-Anbindung mit
PyGObject (in der Entwicklungsumgebung nicht installiert), Wirkung der
Systemwerkzeuge (nur über eingeschleusten Runner getestet), `robin-overlay`
als Oberfläche.

## English

`robin-ai` is the session's local AI service. It runs as a user service
(`robin-ai.service`) and provides `org.robin.AI` on the session bus.
The overlay (`robin-overlay`) only calls this interface.
The service talks only to Ollama on `127.0.0.1:11434` (`ROBIN_OLLAMA_URL`
for tests only). Models are not included in the ISO.

### D-Bus interface

Bus `org.robin.AI`, object `/org/robin/AI`, interface `org.robin.AI`
(methods and signals as in the table above).

### Tools and confirmation

The model emits at most one tool call as a JSON object
`{"tool": "<name>", "arguments": {...}}`. Unknown tools and invalid arguments
are rejected. Tools without confirmation: `open_app`, `open_file`,
`search_files`, `web_search_url`, `set_volume`, `set_brightness`,
`toggle_wifi`, `toggle_bluetooth`, `set_dark_mode`, `set_wallpaper`,
`snapshot_create`, `snapshot_list`. Always confirmed: `snapshot_rollback`,
`package_install`, `package_remove`, `service_control` (via Polkit) and
`run_shell` (plaintext command, 10 s timeout, `bwrap` sandbox when present).
Confirmed actions never run automatically: the engine emits `ActionProposed`
and waits for `ConfirmAction(approved=True)`. Every action is written to
`~/.local/state/robin-ai/audit.log` (time, input, tool, arguments, result).

### Prompt injection and data

File, context and web content is wrapped in `<data>...</data>` blocks. The
system prompt marks it as untrusted data. The tool parser removes these blocks
before parsing, so text inside data can never trigger a tool call.

### Model choice and license

`robin-ai` suggests a model from RAM and VRAM: `qwen2.5:1.5b` below 8 GiB,
`qwen2.5:3b` below 16 GiB, otherwise `qwen2.5:7b`. The Qwen2.5 model cards
list Apache-2.0. Re-check the license on the model card before each download.
Models are only fetched on explicit request (`robin-ai pull [model]`, asks
first).

### Commands and files

`robin-ai status`, `models`, `set-model <name>`, `pull [model] [--yes]`,
`clear-history`, `serve`, `ask <text>` (no D-Bus).
Configuration: `~/.config/robin/ai.toml` (model, permissions for window title
and selected files, both off by default). State: `~/.local/state/robin-ai/`
(`audit.log`, `history.jsonl`). Units: `robin-ai.service` (user) and the
drop-in `ollama.service.d/10-robin.conf` (`Nice=5`).

### Checks and gaps

`python3 -m pytest ai/robin-ai/tests -q` covers the tool parser, policy
engine, audit log, history and a local mock Ollama server.
Not verified: a real Ollama run with a model, the D-Bus adapter with PyGObject
(not installed in the development environment), real effects of system tools
(only tested through an injected runner) and `robin-overlay` as the UI.
