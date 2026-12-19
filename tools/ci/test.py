# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


class RepositoryTests(unittest.TestCase):
    def test_links(self):
        for doc in Path(".").rglob("*.md"):
            for target in re.findall(r"\]\(([^)#]+)", doc.read_text()):
                if "://" not in target:
                    self.assertTrue((doc.parent / target).exists(), (doc, target))

    def test_filter(self):
        script = Path("tools/ci/forbidden-terms.sh").resolve()
        with tempfile.TemporaryDirectory() as root:
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            sample = Path(root, "sample.txt")
            sample.touch()
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            for value, expected in [("ro.bin", 0), ("enti" + "14", 1), ("Mac" + "OS", 1)]:
                sample.write_text(value)
                result = subprocess.run(["bash", script], cwd=root, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                if expected:
                    self.assertIn(b"sample.txt", result.stdout)


if __name__ == "__main__":
    unittest.main()
