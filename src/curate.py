#!/usr/bin/env python3
"""Curate Ubuntu wallpapers from the upstream source tree.

Usage:
    $ SOURCE=~/labs/forks/ubuntu-wallpapers-upstream python3 src/curate.py
"""

import os
import shutil
import tomllib
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path
from typing import NotRequired, TypedDict, cast

SCRIPT_DIR = Path(__file__).resolve().parent
CURATED = SCRIPT_DIR.parent / "curated"
PREVIEW_BASE = "https://raw.githubusercontent.com/azzamsa/ubuntu-wallpapers/refs/heads/master/curated"
WALL_TAGS = frozenset({"filename", "filename-dark"})
LICENSE_FILES = ("AUTHORS", "COPYING")


class Release(TypedDict):
    """One entry of `releases.toml`."""

    codename: str
    version: str
    release_date: date
    duplicates: NotRequired[list[str]]


def main() -> None:
    """Curate every release listed in `releases.toml`."""
    source = Path(os.environ["SOURCE"]).expanduser()

    with (SCRIPT_DIR / "releases.toml").open("rb") as f:
        # TOML is untyped at runtime; trust the schema of our own data file
        releases = cast("list[Release]", tomllib.load(f)["releases"])

    for release in releases:
        codename = release["codename"]
        duplicates = release.get("duplicates", [])
        # Wallpaper filenames for this release
        walls = extract_walls(source, codename, duplicates)

        curate(source, codename, walls)
        preview(codename, walls)

    keep_license_files(source)


def extract_walls(source: Path, codename: str, duplicates: list[str]) -> list[str]:
    """Read `<codename>-wallpapers.xml.in` and extract wallpaper filenames, skipping duplicates."""
    root = ET.parse(source / f"{codename}-wallpapers.xml.in").getroot()

    paths = [
        node.text
        for wallpaper in root.findall("wallpaper")
        for node in wallpaper
        if node.tag in WALL_TAGS and node.text is not None
    ]
    names = (Path(p).name for p in paths)
    return [n for n in names if not n.endswith(".xml") and n not in duplicates]


def curate(source: Path, codename: str, walls: list[str]) -> None:
    """Copy wallpapers to the curated directory."""
    dest = CURATED / codename
    dest.mkdir(parents=True, exist_ok=True)

    for wall in walls:
        shutil.copy(source / wall, dest / wall)


def preview(codename: str, walls: list[str]) -> None:
    """Generate a README.md preview for the curated wallpapers."""
    body = "\n".join(f'<img src="{PREVIEW_BASE}/{codename}/{f}">\n' for f in walls)
    (CURATED / codename / "README.md").write_text(f"# {codename}\n\n{body}")


def keep_license_files(source: Path) -> None:
    """Copy meta files (AUTHORS, COPYING) to the curated directory to comply with the license."""
    for f in LICENSE_FILES:
        shutil.copy(source / f, CURATED / f)


if __name__ == "__main__":
    main()
