#!/usr/bin/env python3
"""Render the icon sources in assets/ to the PNG files Home Assistant and the README use.

Usage: python3 scripts/render_icons.py  (needs resvg-py and Pillow)
"""

import io
import pathlib

import resvg_py
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
BRAND = "custom_components/migraine_diary/brand"
TARGETS = [
    ("icon-light.svg", f"{BRAND}/icon.png", 256),
    ("icon-light.svg", f"{BRAND}/icon@2x.png", 512),
    ("icon-dark.svg", f"{BRAND}/dark_icon.png", 256),
    ("icon-dark.svg", f"{BRAND}/dark_icon@2x.png", 512),
    ("icon-light.svg", "docs/images/icon-light.png", 192),
    ("icon-dark.svg", "docs/images/icon-dark.png", 192),
]


def render(svg: pathlib.Path, size: int) -> bytes:
    png = bytes(resvg_py.svg_to_bytes(svg_path=str(svg), width=size, height=size))
    out = io.BytesIO()
    Image.open(io.BytesIO(png)).convert("RGBA").save(out, "PNG", optimize=True)
    return out.getvalue()


def main() -> None:
    for source, target, size in TARGETS:
        path = ROOT / target
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(render(ASSETS / source, size))
        print(target)


if __name__ == "__main__":
    main()
