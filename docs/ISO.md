<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# ISO-Bau / ISO build

## Deutsch

`build/build.sh` baut Live-ISOs für x86_64 aus den archiso-Profilen in `profiles/`.
Der Bau braucht Arch Linux oder den Container `build/Dockerfile`, Root-Rechte
(`mkarchiso` bindet Loop-Geräte ein) sowie `archiso`, `rsync`, `git`, `cargo`,
`makepkg` und `repo-add` aus `base-devel`.

```bash
sudo bash build/build.sh --edition min --out out
sudo bash build/build.sh --edition all --version 0.1.0
sudo bash build/build.sh --edition win --no-localrepo
```

Optionen: `--edition min|win|gin|all`, `--out DIR`, `--no-localrepo`,
`--keep-work`, `--version X.Y.Z`, `--help`.

Ablauf: `profiles/base` und `profiles/<edition>` werden nach
`build/work/profile-<edition>` kopiert. Die Paketlisten
`packages.base.x86_64` und `packages.edition.x86_64` werden ohne Kommentare
und Duplikate sortiert zusammengeführt. `profiledef.sh.in` und
`etc/greetd/config.toml.in` werden mit `@EDITION@`, `@VERSION@` und
`@LABEL_VERSION@` gefüllt. `build/lib/units.sh` legt die
systemd-Verknüpfungen im Live-System an. `build/lib/localrepo.sh` baut alle
Pakete aus `packages/` als Nicht-Root-Benutzer mit `makepkg` und indiziert sie
mit `repo-add` als `robin-local`. `--no-localrepo` überspringt diesen Schritt
und entfernt den Abschnitt `[robin-local]` aus der `pacman.conf`.

Ausgabe: `out/robin-<edition>-<YYYY.MM.DD>-x86_64.iso`, `out/SHA256SUMS` und
mit `ROBIN_SIGN_KEY` zusätzlich `out/SHA256SUMS.sig`. Jede ISO muss unter
2 GiB bleiben; der Bau bricht sonst ab.

Im Container:

```bash
docker build -f build/Dockerfile -t robin-iso .
docker run --rm --privileged -v "$PWD/out:/src/out" robin-iso --edition min
```

Das Live-System meldet sich als Benutzer `live` direkt in der Edition an
(`greetd` mit `[initial_session]`). Die Einheit `robin-boot-smoke.service`
schreibt `ROBIN-BOOT-OK <edition>` auf `ttyS0`, sobald `robin-comp` und
`robin-panel` laufen. `build/qemu-test.sh ISO EDITION` startet die ISO in
QEMU im BIOS- und UEFI-Modus (KVM, sonst TCG), liest die serielle Konsole und
bricht ohne diesen Marker nach `ROBIN_QEMU_TIMEOUT` Sekunden (Standard 180)
mit Fehlercode ab.

## English

`build/build.sh` builds x86_64 live ISOs from the archiso profiles in `profiles/`.
It needs Arch Linux or the container in `build/Dockerfile`, root privileges
(`mkarchiso` mounts loop devices), and `archiso`, `rsync`, `git`, `cargo`,
`makepkg` and `repo-add` from `base-devel`.

```bash
sudo bash build/build.sh --edition min --out out
sudo bash build/build.sh --edition all --version 0.1.0
sudo bash build/build.sh --edition win --no-localrepo
```

Flags: `--edition min|win|gin|all`, `--out DIR`, `--no-localrepo`,
`--keep-work`, `--version X.Y.Z`, `--help`.

Flow: `profiles/base` and `profiles/<edition>` are copied into
`build/work/profile-<edition>`. The lists `packages.base.x86_64` and
`packages.edition.x86_64` are merged without comments and duplicates and sorted.
`profiledef.sh.in` and `etc/greetd/config.toml.in` are rendered with
`@EDITION@`, `@VERSION@` and `@LABEL_VERSION@`. `build/lib/units.sh` creates the
systemd wants symlinks in the live tree. `build/lib/localrepo.sh` builds every
package in `packages/` as a non-root user with `makepkg` and indexes it with
`repo-add` as `robin-local`. `--no-localrepo` skips that step and removes the
`[robin-local]` section from `pacman.conf`.

Output: `out/robin-<edition>-<YYYY.MM.DD>-x86_64.iso`, `out/SHA256SUMS` and,
with `ROBIN_SIGN_KEY`, also `out/SHA256SUMS.sig`. Every ISO must stay below
2 GiB; the build stops otherwise.

Container:

```bash
docker build -f build/Dockerfile -t robin-iso .
docker run --rm --privileged -v "$PWD/out:/src/out" robin-iso --edition min
```

The live system logs in as user `live` directly into the edition (`greetd` with
`[initial_session]`). The unit `robin-boot-smoke.service` writes
`ROBIN-BOOT-OK <edition>` to `ttyS0` once `robin-comp` and `robin-panel` run.
`build/qemu-test.sh ISO EDITION` boots the ISO in QEMU in BIOS and UEFI mode
(KVM when available, otherwise TCG), reads the serial console and exits with a
failure when the marker is missing after `ROBIN_QEMU_TIMEOUT` seconds (default 180).

## Geprüft / Verified

Automatisiert (pytest): Syntax aller Skripte, Zusammenführen der Paketlisten,
Rendern von `profiledef.sh` und `pacman.conf`, Anlegen der systemd-Verknüpfungen,
Marker- und Timeout-Verhalten von `boot-smoke.sh`, CLI-Prüfungen von
`build.sh` und `qemu-test.sh` sowie die Felder der PKGBUILDs.
Automated (pytest): syntax of all scripts, package list merging, rendering of
`profiledef.sh` and `pacman.conf`, creation of the systemd symlinks, marker and
timeout behavior of `boot-smoke.sh`, CLI guards of `build.sh` and
`qemu-test.sh`, and the PKGBUILD fields.

## Lücken / Gaps

- Der ISO-Bau wurde hier nicht ausgeführt: Es gibt keinen Arch-Host, kein
  `archiso` und keine Root-Rechte. `mkarchiso`, `makepkg` und `qemu-test.sh`
  sind daher ungeprüft.
- Die Paketnamen wurden nicht mit `pacman -Si` geprüft (kein Arch verfügbar).
  `ttf-inter`, `memtest86+-efi`, `loupe`, `papers`, `gtk4-layer-shell` und
  `calamares` müssen vor dem ersten echten Bau bestätigt werden.
- `qemu-test.sh` braucht QEMU und OVMF; beides fehlt in dieser Umgebung.
- Der Live-Autologin über `greetd` (`[initial_session]`) und die
  `XDG_RUNTIME_DIR`-Umgebung des Benutzers `live` sind auf echter Hardware
  ungeprüft.
- Ein ISO-Signaturlauf braucht `ROBIN_SIGN_KEY` und einen passenden GPG-Schlüssel.
- `build/` steht in `.gitignore`; vor dem Commit müssen die Build-Skripte
  versioniert und nur Arbeitsverzeichnisse ignoriert werden.
