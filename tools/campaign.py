#!/usr/bin/env python3
"""The campaign rules in campaign/: read, checked and imported.

Usage:
  python3 tools/campaign.py import <export.md>   rewrite campaign/Designer_Notes.md from a document export
  python3 tools/campaign.py check                fail if a campaign file is not in its stored form

A campaign file is headings, paragraphs and bullets tiered by two spaces a level. It is stored
in one form: `-` bullets, no Markdown escapes, no bold in headings, no trailing spaces, one blank
line between blocks. `import` writes that form and refuses to if the words or the tiers of any
line would change, so the stored text is always the text of the export.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "campaign"
NOTES = CAMPAIGN / "Designer_Notes.md"

_ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")


@dataclass(frozen=True)
class Line:
    kind: str    # "heading", "bullet" or "para"
    level: int   # a heading's #s, a bullet's tier from 0
    text: str


def _clean(text: str) -> str:
    return _ESCAPE.sub(r"\1", text).strip()


def parse(text: str) -> list[Line]:
    """Every heading, bullet and paragraph line, in order. Blank lines carry nothing."""
    lines = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        if m := re.match(r"^(#{1,6})\s+(.*)$", raw):
            lines.append(Line("heading", len(m.group(1)), _clean(re.sub(r"\*\*(.*?)\*\*", r"\1", m.group(2)))))
        elif m := re.match(r"^( *)[*-](?:\s+(.*))?$", raw.rstrip()):
            lines.append(Line("bullet", len(m.group(1)) // 2, _clean(m.group(2) or "")))
        else:
            lines.append(Line("para", 0, _clean(raw)))
    return lines


def render(lines: list[Line]) -> str:
    """The stored form: a blank line around each heading and paragraph, none inside a list."""
    out: list[str] = []
    for i, line in enumerate(lines):
        if line.kind == "heading":
            text = f"{'#' * line.level} {line.text}"
        elif line.kind == "bullet":
            text = f"{'  ' * line.level}- {line.text}".rstrip()
        else:
            text = line.text
        if out and not (line.kind == "bullet" and lines[i - 1].kind == "bullet"):
            out.append("")
        out.append(text)
    return "\n".join(out) + "\n"


def check() -> list[tuple[Path, str]]:
    """Each campaign file in its stored form, its bullets tiered one level at a time."""
    problems = []
    for path in sorted(CAMPAIGN.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        lines = parse(text)
        if render(lines) != text:
            problems.append((path, "not in its stored form; run tools/campaign.py import on it"))
        prev = None
        for line in lines:
            if line.kind == "bullet" and line.level > (prev.level + 1 if prev and prev.kind == "bullet" else 0):
                problems.append((path, f"'{line.text[:40]}' is tiered under no bullet"))
            prev = line
    return problems


def chapters(path: Path = NOTES) -> list[tuple[str, list[Line]]]:
    """Each `##` chapter's heading and the lines under it."""
    out: list[tuple[str, list[Line]]] = []
    for line in parse(path.read_text(encoding="utf-8")):
        if line.kind == "heading" and line.level == 2:
            out.append((line.text, []))
        elif out:
            out[-1][1].append(line)
    return out


def import_(source: Path) -> int:
    lines = parse(source.read_text(encoding="utf-8"))
    stored = render(lines)
    if parse(stored) != lines:
        print("campaign: the stored form would change the text; nothing written", file=sys.stderr)
        return 1
    CAMPAIGN.mkdir(exist_ok=True)
    NOTES.write_text(stored, encoding="utf-8")
    print(f"Wrote {NOTES.relative_to(ROOT)}: {len(lines)} lines")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[0] == "import":
        return import_(Path(argv[1]))
    if argv == ["check"]:
        problems = check()
        for path, msg in problems:
            print(f"{path.relative_to(ROOT)}: {msg}")
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
