# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class RepositoryTests(unittest.TestCase):
    def test_links(self):
        for doc in Path(".").rglob("*.md"):
            if "target" in doc.parts or ".venv" in doc.parts:
                continue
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

    def test_translations_cover_sources(self):
        msgids = set()
        for source in (ROOT / "crates").rglob("*.rs"):
            text = source.read_text()
            for pattern in (r'\b(?:tr|note)\(\s*"((?:[^"\\]|\\.)+)"\s*\)', r'\btile\(\s*"[^"]*"\s*,\s*"([^"]+)"\s*\)'):
                msgids.update(re.findall(pattern, text))
        catalog = (ROOT / "po/de.po").read_text()
        entries = re.findall(r'^msgid "((?:[^"\\]|\\.)*)"\nmsgstr "((?:[^"\\]|\\.)*)"', catalog, re.M)
        translated = {msgid: msgstr for msgid, msgstr in entries if msgid}
        self.assertEqual(len(translated), len(entries) - 1, "duplicate msgid in de.po")
        for msgid in sorted(msgids):
            self.assertIn(msgid, translated, msgid)
            self.assertTrue(translated[msgid], msgid)

    def test_repository_urls(self):
        pattern = re.compile(r"github\.com[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
        skip = {".git", "target", ".venv", "Cargo.lock", "LICENSES"}
        for path in ROOT.rglob("*"):
            if not path.is_file() or any(part in skip for part in path.parts):
                continue
            try:
                text = path.read_text()
            except (UnicodeDecodeError, OSError):
                continue
            for owner, repo in pattern.findall(text):
                repo = repo.removesuffix(".git")
                if repo in {"actions", "checkout"}:
                    continue
                # Upstream releases that CI downloads; everything else must point at ro.bin.
                if (owner, repo) in {("EmbarkStudios", "cargo-deny"), ("koalaman", "shellcheck")}:
                    continue
                self.assertEqual((owner, repo), ("enti-i", "robinos"), path)

    def test_svg_provenance(self):
        for svg in ROOT.rglob("*.svg"):
            if any(part in {".git", "target", ".venv"} for part in svg.parts):
                continue
            text = svg.read_text()
            self.assertIn("<metadata>", text, svg)
            self.assertIn("Generator:", text, svg)

    def test_sbom(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory, "sbom.cdx.json")
            subprocess.run(
                ["python3", "tools/ci/sbom.py", "--out", str(out)],
                cwd=ROOT,
                check=True,
                capture_output=True,
            )
            document = json.loads(out.read_text())
            self.assertEqual(document["bomFormat"], "CycloneDX")
            names = {c["name"] for c in document["components"]}
            self.assertTrue(
                {"robin-comp", "robin-session", "robin-overlay", "robintone"} <= names
            )


if __name__ == "__main__":
    unittest.main()
