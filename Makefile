# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
.PHONY: lint test
lint:
	reuse lint
	bash tools/ci/forbidden-terms.sh

test:
	cargo test --workspace --locked
	python3 tools/ci/test.py -v

.PHONY: dev-run
dev-run:
	cargo run --locked -p robin-comp -- --backend winit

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
