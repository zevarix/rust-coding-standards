#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Peder Klockmann (Zevarix)
# SPDX-License-Identifier: MIT OR Apache-2.0
"""Finish the discovery files that Zensical does not generate on its own."""

from datetime import datetime, timezone
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
from urllib.parse import urlsplit
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parent.parent
NAMESPACE = "http://www.sitemaps.org/schemas/sitemap/0.9"
SITEMAP = f"{{{NAMESPACE}}}"
CARD_PATH = Path(".well-known/mcp/server-card.json")


def page_lastmod(source: Path) -> str:
    date = subprocess.check_output(
        ["git", "log", "-1", "--format=%cs", "HEAD", "--", source.as_posix()],
        cwd=ROOT,
        text=True,
    ).strip()
    if date:
        return date
    # An uncommitted new page can still be previewed locally.
    modified = (ROOT / source).stat().st_mtime
    return datetime.fromtimestamp(modified, timezone.utc).date().isoformat()


def add_sitemap_dates(path: Path) -> None:
    sitemap = ElementTree.parse(path)
    for page in sitemap.findall(f"{SITEMAP}url"):
        url = page.findtext(f"{SITEMAP}loc")
        if not url:
            raise ValueError("Sitemap contains a URL without loc")
        relative = urlsplit(url).path.strip("/")
        source = Path("docs") / (relative + ".md" if relative else "index.md")
        if not (ROOT / source).is_file():
            raise FileNotFoundError(f"No source page for {url}: {source}")
        lastmod = page.find(f"{SITEMAP}lastmod")
        if lastmod is None:
            lastmod = ElementTree.SubElement(page, f"{SITEMAP}lastmod")
        lastmod.text = page_lastmod(source)

    ElementTree.register_namespace("", NAMESPACE)
    ElementTree.indent(sitemap)
    sitemap.write(path, encoding="utf-8", xml_declaration=True)


def finalize(site: Path) -> None:
    add_sitemap_dates(site / "sitemap.xml")

    # Keep Zensical's generated index and page exports. Plain link destinations
    # are easier for simple llms.txt parsers to recognize.
    index = site / "llms.txt"
    content = index.read_text(encoding="utf-8")
    content = re.sub(
        r"^(- \[[^\]\n]+\]\()<((?:https://rcs\.zevarix\.com/)[a-z0-9/._-]+\.md)>(\))",
        r"\1\2\3",
        content,
        flags=re.MULTILINE,
    )
    index.write_text(content, encoding="utf-8", newline="\n")

    # Zensical ignores dot directories under docs/.
    card = site / CARD_PATH
    card.parent.mkdir(parents=True, exist_ok=True)
    copyfile(ROOT / "docs" / CARD_PATH, card)


if __name__ == "__main__":
    finalize(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site")
