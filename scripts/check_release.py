#!/usr/bin/env python3
"""Release checks for the integration and its cards.

Usage: python3 scripts/check_release.py [--tag vX.Y.Z]
  - versions in manifest.json, const.py, pyproject.toml and the cards are the same
    (and match the tag, when given), and CHANGELOG.md has a section for it;
  - the cards make no network requests and guard against a second definition;
  - no private network addresses in the shipped files.
"""

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
COMPONENT = ROOT / "custom_components" / "migraine_diary"
CARD = COMPONENT / "www" / "migraine-diary-card.js"
fail = []

manifest = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))
card = CARD.read_text(encoding="utf-8")


def find(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.M)
    return m.group(1) if m else None


versions = {
    "manifest.json": manifest.get("version"),
    "const.py": find(
        r'^VERSION: Final = "([^"]+)"', (COMPONENT / "const.py").read_text()
    ),
    "pyproject.toml": find(
        r'^version = "([^"]+)"', (ROOT / "pyproject.toml").read_text()
    ),
    "card": find(r'const MDC_VERSION = "(\d+\.\d+\.\d+)";', card),
}
if len(set(versions.values())) != 1:
    fail.append(f"versions differ: {versions}")
if "--tag" in sys.argv:
    tag = sys.argv[sys.argv.index("--tag") + 1]
    if tag.lstrip("v") != versions["manifest.json"]:
        fail.append(f"tag {tag} does not match version {versions['manifest.json']}")
if f"## {versions['manifest.json']} " not in (ROOT / "CHANGELOG.md").read_text():
    fail.append("CHANGELOG.md has no section for this version")
if "fetch(" in card or "XMLHttpRequest" in card or "WebSocket(" in card:
    fail.append("the cards must not make network requests of their own")
if "if (!customElements.get(tag))" not in card:
    fail.append("the cards must not define their elements twice")
private_ip = re.compile(
    r"\b(?:10|127|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?:\.\d{1,3})?\b"
)
for path in [
    *COMPONENT.rglob("*.py"),
    *COMPONENT.rglob("*.json"),
    CARD,
    ROOT / "README.md",
]:
    if private_ip.search(path.read_text(encoding="utf-8")):
        fail.append(f"private network address in {path.relative_to(ROOT)}")
for f in fail:
    print("FAIL:", f)
sys.exit(1 if fail else 0)
