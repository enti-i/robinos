# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
.PHONY: lint test
lint:
	reuse lint
	bash tools/ci/forbidden-terms.sh

test:
	python3 tools/ci/test.py -v
