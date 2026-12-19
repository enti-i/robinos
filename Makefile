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
