"""Headless Chrome, for what only a browser sets: a page as a PDF, a drawing as a picture. `CHROME` names its binary where the PATH does not."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def found() -> str | None:
    return os.environ.get("CHROME") or next((p for p in map(shutil.which, ("google-chrome", "chromium", "chromium-browser")) if p), None)


def run(page: Path, *flags: str) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run([found(), "--headless", "--no-sandbox", "--disable-gpu", f"--user-data-dir={profile}", *flags, page.as_uri()],
                       check=True, capture_output=True)


def png(svg: Path) -> Path | None:
    """An SVG's picture, beside it, or None where there is no Chrome."""
    if not found():
        return None
    w, h = (round(float(v)) for v in re.search(r'width="([\d.]+)" height="([\d.]+)"', svg.read_text()).groups())
    out = svg.with_suffix(".png")
    run(svg, f"--screenshot={out}", f"--window-size={w},{h}", "--hide-scrollbars")
    return out
