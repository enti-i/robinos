# SPDX-FileCopyrightText: 2026 ro.bin contributors
# SPDX-License-Identifier: GPL-3.0-or-later
"""Write a CycloneDX JSON software bill of materials for the workspace.

Rust crates come from Cargo.lock, Python packages from the repository tree.
No third-party modules are needed.
"""
import argparse
import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VERSION = "0.1.0"


def rust_components() -> list[dict]:
    lock = tomllib.loads((ROOT / "Cargo.lock").read_text())
    components = []
    for package in lock.get("package", []):
        name = package["name"]
        version = package["version"]
        if package.get("source") is None:
            license_id = "GPL-3.0-or-later"
        else:
            license_id = "NOASSERTION"
        component = {
            "type": "library",
            "name": name,
            "version": version,
            "bom-ref": f"cargo:{name}@{version}",
            "purl": f"pkg:cargo/{name}@{version}",
            "properties": [
                {"name": "ecosystem", "value": "cargo"},
                {"name": "source", "value": package.get("source", "workspace")},
            ],
        }
        if license_id != "NOASSERTION":
            component["licenses"] = [{"license": {"id": license_id}}]
        components.append(component)
    return components


def python_components() -> list[dict]:
    packages = {
        "tools/icons/robinicons": ("robinicons", "GPL-3.0-or-later"),
        "tools/branding/robinbranding": ("robinbranding", "GPL-3.0-or-later"),
        "tools/tone/robintone": ("robintone", "GPL-3.0-or-later"),
        "ai/robin-ai/robin_ai": ("robin_ai", "GPL-3.0-or-later"),
    }
    components = []
    for path, (name, license_id) in packages.items():
        directory = ROOT / path
        if not directory.is_dir():
            continue
        components.append(
            {
                "type": "application",
                "name": name,
                "version": VERSION,
                "bom-ref": f"python:{name}@{VERSION}",
                "licenses": [{"license": {"id": license_id}}],
                "properties": [
                    {"name": "ecosystem", "value": "python"},
                    {"name": "path", "value": path},
                ],
            }
        )
    return components


def build() -> dict:
    components = sorted(
        rust_components() + python_components(), key=lambda item: item["bom-ref"]
    )
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "component": {
                "type": "application",
                "name": "ro.bin",
                "version": VERSION,
                "licenses": [{"license": {"id": "GPL-3.0-or-later"}}],
            },
            "tools": {"components": [{"type": "application", "name": "tools/ci/sbom.py"}]},
        },
        "components": components,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    document = build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(f"SBOM: {len(document['components'])} components -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
