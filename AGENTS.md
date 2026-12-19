<!-- SPDX-FileCopyrightText: 2026 ro.bin contributors -->
<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
# ro.bin development

- Work in milestone order. Implement real features only. Track done, in progress and planned work in docs/STATUS.md. Document alternatives in bilingual ADRs of 3–6 lines.
- Run reuse lint and, once available, make lint and make test. Add build and test commands here with each new component. Automate hardware checks in CI and disclose untested paths. Report files, commands, results, gaps, issue and PR links and next step. Stop before advancing until all gates pass.
- Verify enti-i identity and enti-i/robinos origin before writes. Use the GitHub skill or an explicitly approved fallback. Stop on missing access. Use milestone issues, m<N>/topic branches, Conventional Commits and PRs to protected main. Run the owner check in tools/ci/forbidden-terms.sh and recursive grep for the obsolete owner before pushing.
- Verify packages via pacman -Si or AUR, crates via cargo search or cargo add and APIs via cargo doc. Use Rust formatting and Clippy with warnings denied, strict Bash and Python 3.11+. Write English comments and bilingual German/English documentation. Use gettext with English source and German translations.
- Use original designs only. Include SPDX copyright and license metadata, GPL-3.0-or-later for code and CC-BY-SA-4.0 for original artwork. Preserve font licenses. Never commit secrets. Document live credentials and remove them during installation.

Run `make dev-run` for Winit, `cargo run --locked -p robin-comp -- --backend headless` for a virtual output and `cargo test --locked --test session -- --include-ignored` on X11 with EGL.

Run `make screenshots` for the M2 GTK4 layer shell checks in Xvfb.

Run `make check-software-rejection` and `ROBIN_TEST_BLUR=1 make screenshots` for CI graphics checks. Reserve `make gpu-test` for a display with a hardware EGL device.

Run `make icons` and `make branding` to generate icons and brand assets, `python3 -m pytest tools/icons -q` and `python3 -m pytest tools/branding -q` for their checks (pytest 9), and `make branding FONT=/path/font.ttf` for GRUB fonts when `grub-mkfont` exists.

M5–M9: `make session-check` starts each edition under Xvfb and dbus, `python3 -m pytest tools/tone -q`, `python3 -m pytest ai/robin-ai/tests -q`, `python3 -m pytest packages/tests -q` run the Python suites (one directory per pytest call, never combined).
Run `tools/ci/test.py` for links, translations, repo URLs, SVG provenance and SBOM checks, `make sbom` for the CycloneDX SBOM, `/tmp/bin/cargo-deny check` (cargo-deny 0.18.4 or later; 0.22.3 in CI) for dependency licences and advisories, `shellcheck` with `.shellcheckrc`, `shfmt -d -i 4 -ci` on shell files, `ruff check tools ai packages/tests` (config in `ruff.toml`), and `/usr/bin/msgfmt --check -o /dev/null po/de.po` if gettext is installed.
`cargo fmt --check` covers rustfmt 1.11 formatting; `build/build.sh` and `build/Dockerfile` build ISOs on Arch or in a privileged container; `docs/ISO.md`, `docs/INSTALL.md` and `docs/AI.md` describe the runtime flow.
