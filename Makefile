# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
.PHONY: lint test
lint:
	reuse lint
	bash tools/ci/forbidden-terms.sh
	python3 -m compileall -q tools/ci tools/icons/robinicons tools/branding/robinbranding tools/tone/robintone ai/robin-ai/robin_ai packages/tests

test:
	cargo test --workspace --locked
	python3 tools/ci/test.py -v
	python3 -m pytest tools/icons -q
	python3 -m pytest tools/branding -q
	python3 -m pytest tools/tone -q
	python3 -m pytest ai/robin-ai/tests -q
	python3 -m pytest packages/tests -q

.PHONY: icons branding
icons:
	PYTHONPATH=tools/icons python3 -m robinicons build --out target/icons

branding:
	PYTHONPATH=tools/branding python3 -m robinbranding build --out target/branding $(if $(FONT),--font $(FONT))

.PHONY: dev-run
dev-run:
	cargo run --locked -p robin-comp -- --backend winit

.PHONY: session-check
session-check:
	cargo build --workspace --locked
	dbus-run-session -- xvfb-run -a python3 tools/ci/session_check.py

.PHONY: screenshots
screenshots:
	cargo build --workspace --locked
	xvfb-run -a /usr/bin/python3 tools/ci/screens.py

.PHONY: gpu-test check-software-rejection
gpu-test:
	ROBIN_REQUIRE_GPU=1 cargo test --locked --test session nested_two_surfaces -- --ignored --nocapture

check-software-rejection:
	cargo build --workspace --locked
	@if LIBGL_ALWAYS_SOFTWARE=1 ROBIN_REQUIRE_GPU=1 xvfb-run -a timeout 15 target/debug/robin-comp --backend winit >target/gpu-check.log 2>&1; then exit 1; fi
	grep -F 'software=true' target/gpu-check.log
	grep -F 'hardware GPU required' target/gpu-check.log

.PHONY: sbom
sbom:
	python3 tools/ci/sbom.py --out target/sbom.cdx.json
