<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# Installation und Snapshots / Installation and snapshots

## Deutsch

Der Installer ist Calamares mit eigener Konfiguration und eigener Marke (`robin-calamares-config`).
Die Live-Sitzung startet ihn über den Eintrag „ro.bin installieren“ im Startmenü.
Die Konfiguration liegt unter `/etc/calamares/` und ist in Paketform versioniert.

### Ablauf

1. **Willkommen** prüft mindestens 12 GB Speicherplatz, 2 GB Arbeitsspeicher und die Stromversorgung.
2. **Sprache und Tastatur** setzen Locale und XKB-Layout (Vorgabe `de_DE.UTF-8`, Layout `de`).
3. **Partitionen** schlagen Btrfs als Standard vor; ext4 und xfs sind wählbar, dazu Swap-Datei und LUKS-Verschlüsselung (LUKS2).
4. **Benutzer** legt das Konto an und trägt es in die Gruppe `wheel` ein.
5. **Zusammenfassung** zeigt die Auswahl, danach folgen die Installationsschritte (`partition`, `mount`, `unpackfs`, `users`, `bootloader`, `shellprocess-robin-postinstall`, `finished`).
6. **Abschluss** bietet den Neustart an.

### Btrfs-Layout

| Subvolume | Einhängepunkt |
| --- | --- |
| `@` | `/` |
| `@home` | `/home` |
| `@var_log` | `/var/log` |
| `@var_cache` | `/var/cache` |
| `@snapshots` | `/.snapshots` |

Einhängeoptionen: `noatime,compress=zstd:1,space_cache=v2,discard=async`.
Die Optionen und Subvolumes stehen in `etc/calamares/mount.conf` des Pakets `robin-calamares-config`.

### Nach der Installation

Calamares ruft im Zielsystem `/usr/lib/robin/postinstall.sh` auf (Paket `robin-base-config`).
Das Skript macht die Live-Konfiguration rückgängig (Autologin, Live-Sudoers, Installer-Verknüpfung, Benutzer `live`),
schreibt `/etc/robin/edition`, richtet greetd für den eigenen Greeter ein, legt die Snapper-Konfigurationen für `/` und `/home` an und aktiviert die Dienste:

- `snapper-timeline.timer`, `snapper-cleanup.timer`
- `grub-btrfsd.service` (Untermenü „ro.bin Snapshots“ in GRUB)
- `ollama.service`, `NetworkManager.service`, `firewalld.service`, `bluetooth.service`

Danach setzt es das Plymouth-Theme `robin`, baut die Initramfs neu (`mkinitcpio -P`), erzeugt `/boot/grub/grub.cfg` und legt den ersten Snapshot `Fresh install` an.
Ist ein Schritt wie die erste Snapshot-Erstellung nicht möglich, bricht die Installation mit Fehler ab.

### Snapper-Grenzen

| Einstellung | Wert |
| --- | --- |
| `NUMBER_LIMIT` | 10 |
| `TIMELINE_LIMIT_HOURLY` | 5 |
| `TIMELINE_LIMIT_DAILY` | 7 |
| `TIMELINE_LIMIT_WEEKLY` | 2 |
| `TIMELINE_LIMIT_MONTHLY` | 1 |
| `TIMELINE_LIMIT_YEARLY` | 0 |

`snap-pac` (empfohlenes Paket) legt vor und nach jedem Paketvorgang automatische Snapshots an.

### Snapshots zurücksetzen

`robin-rollback` ist das gemeinsame Werkzeug für Terminal und Einstellungen:

```bash
robin-rollback list                     # ID, Datum, Typ und Beschreibung, Tabulator-getrennt
robin-rollback rollback 3               # mit Rückfrage (j/N)
robin-rollback rollback 3 --yes         # ohne Rückfrage, z. B. aus robin-settings
```

Das Zurücksetzen ruft `snapper -c root rollback <ID>` auf. Danach startet der Rechner vom wiederhergestellten Stand.
Ohne interaktive Eingabe und ohne `--yes` verweigert das Werkzeug den Aufruf (Rückgabewert 2).

### Marke des Installers

`branding/robin` nutzt die Palette von `ro.min`; `branding/robin-min`, `branding/robin-win` und `branding/robin-gin` übernehmen Flächen- und Akzentfarbe aus `editions/<edition>/theme.toml`.
Die QML-Diaschau `show.qml` besteht nur aus eigenen Texten und Formen; sie lädt keine fremden Bilder.

## English

The installer is Calamares with an own configuration and brand (`robin-calamares-config`).
The live session opens it through the "ro.bin installieren" entry in the start menu.
The configuration lives in `/etc/calamares/` and is packaged.

### Flow

1. **Welcome** checks at least 12 GB disk space, 2 GB RAM and a power source.
2. **Locale and keyboard** set language and XKB layout (default `de_DE.UTF-8`, layout `de`).
3. **Partitioning** proposes Btrfs; ext4 and xfs are available, together with a swap file and LUKS2 encryption.
4. **Users** creates the account and adds it to the `wheel` group.
5. **Summary** shows the selection; installation then runs `partition`, `mount`, `unpackfs`, `users`, `bootloader`, `shellprocess-robin-postinstall` and `finished`.
6. **Finish** offers a restart.

### Btrfs layout

| Subvolume | Mount point |
| --- | --- |
| `@` | `/` |
| `@home` | `/home` |
| `@var_log` | `/var/log` |
| `@var_cache` | `/var/cache` |
| `@snapshots` | `/.snapshots` |

Mount options: `noatime,compress=zstd:1,space_cache=v2,discard=async`.
Options and subvolumes are defined in `etc/calamares/mount.conf` of the `robin-calamares-config` package.

### After installation

Calamares runs `/usr/lib/robin/postinstall.sh` inside the target system (package `robin-base-config`).
The script removes live-only configuration (autologin, live sudoers, installer entry, user `live`), writes `/etc/robin/edition`, configures greetd for the own greeter, creates the Snapper configurations for `/` and `/home` and enables:

- `snapper-timeline.timer`, `snapper-cleanup.timer`
- `grub-btrfsd.service` (submenu "ro.bin Snapshots" in GRUB)
- `ollama.service`, `NetworkManager.service`, `firewalld.service`, `bluetooth.service`

It then sets the Plymouth theme `robin`, rebuilds the initramfs (`mkinitcpio -P`), writes `/boot/grub/grub.cfg` and creates the first snapshot `Fresh install`.
If a step such as the first snapshot fails, the installation aborts with an error.

### Snapper limits

| Setting | Value |
| --- | --- |
| `NUMBER_LIMIT` | 10 |
| `TIMELINE_LIMIT_HOURLY` | 5 |
| `TIMELINE_LIMIT_DAILY` | 7 |
| `TIMELINE_LIMIT_WEEKLY` | 2 |
| `TIMELINE_LIMIT_MONTHLY` | 1 |
| `TIMELINE_LIMIT_YEARLY` | 0 |

`snap-pac` (recommended package) creates automatic snapshots before and after package transactions.

### Rolling back snapshots

`robin-rollback` is the shared tool for the terminal and the settings app:

```bash
robin-rollback list                     # ID, date, type and description, tab-separated
robin-rollback rollback 3               # with prompt (j/N)
robin-rollback rollback 3 --yes         # without prompt, e.g. from robin-settings
```

A rollback calls `snapper -c root rollback <ID>`. After that the machine boots the restored state.
Without interactive input and without `--yes` the tool refuses the call (exit code 2).

### Installer brand

`branding/robin` uses the `ro.min` palette; `branding/robin-min`, `branding/robin-win` and `branding/robin-gin` take surface and accent colours from `editions/<edition>/theme.toml`.
The QML slideshow `show.qml` contains only own texts and shapes; it loads no third-party images.

## Geprüft / Checked

- `python3 -m pytest packages/tests/test_install.py -q` prüft Syntax, `robin-rollback`, `postinstall.sh` gegen ein temporäres Wurzelverzeichnis mit Attrappen-Befehlen, die Calamares-Konfiguration und die Paketstruktur.
- `bash -n` prüft alle Skripte.

## Lücken / Gaps

- Die Konfiguration wurde nicht mit einem echten Calamares und nicht in QEMU geprüft.
- Die Schlüsselnamen der Calamares-Module (z. B. `enableLuksAutomatedPartitioning`, `installEFIFallback`, `userSwapChoices`) sind nicht gegen die installierte Calamares-Version getestet.
- Das Branding enthält keine generierten Bitmap-Logos; die Diaschau nutzt nur Text und Formen.
- `postinstall.sh` wurde nur gegen ein temporäres Wurzelverzeichnis getestet, nicht in einem echten Chroot mit systemd.

Siehe [STATUS.md](STATUS.md) für den Gesamtstand.
