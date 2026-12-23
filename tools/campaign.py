#!/usr/bin/env python3
"""The campaign rules in campaign/: read, checked and imported.

Usage:
  python3 tools/campaign.py import <file.md>     rewrite campaign/Designer_Notes.md from a Markdown file
  python3 tools/campaign.py check                fail if a campaign file is not in its stored form

A campaign file is headings, paragraphs, bullets tiered by two spaces a level, numbered steps
and pipe tables; a paragraph in italics straight under a heading is that section's box text. It is stored
in one form: `-` bullets, no Markdown escapes, no bold in headings, no trailing spaces, one blank
line between blocks. `import` writes that form and refuses to if the words or the tiers of any
line would change, so the stored text is always the text imported.
"""
from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGN = ROOT / "campaign"
NOTES = CAMPAIGN / "Designer_Notes.md"

_ESCAPE = re.compile(r"\\([!-/:-@\[-`{-~])")


@dataclass(frozen=True)
class Line:
    kind: str    # "heading", "bullet", "step", "row" (of a table) or "para"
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
        elif raw.lstrip().startswith("|"):
            lines.append(Line("row", 0, raw.strip()))
        elif m := re.match(r"^(\d+\.)\s+(.*)$", raw.rstrip()):
            lines.append(Line("step", 0, f"{m.group(1)} {_clean(m.group(2))}"))
        elif m := re.match(r"^( *)[*-](?:\s+(.*))?$", raw.rstrip()):
            lines.append(Line("bullet", len(m.group(1)) // 2, _clean(m.group(2) or "")))
        else:
            lines.append(Line("para", 0, _clean(raw)))
    return lines


_RULE = re.compile(r"\|?(\s*:?-+:?\s*\|)*\s*:?-+:?\s*\|?")


def is_rule(line: Line | None) -> bool:
    """The rule row under a table's header."""
    return bool(line) and line.kind == "row" and bool(_RULE.fullmatch(line.text))


def starts_table(lines: list[Line], i: int) -> bool:
    """A table's header row: the row a rule row follows."""
    return lines[i].kind == "row" and i + 1 < len(lines) and is_rule(lines[i + 1])


def render(lines: list[Line]) -> str:
    """The stored form: a blank line around each heading and paragraph, none inside a list,
    a run of steps or a table."""
    out: list[str] = []
    for i, line in enumerate(lines):
        if line.kind == "heading":
            text = f"{'#' * line.level} {line.text}"
        elif line.kind == "bullet":
            text = f"{'  ' * line.level}- {line.text}".rstrip()
        else:
            text = line.text
        if out and not (line.kind in ("bullet", "step", "row") and lines[i - 1].kind == line.kind
                        and not starts_table(lines, i)):
            out.append("")
        out.append(text)
    return "\n".join(out) + "\n"


def is_box(line: Line) -> bool:
    """A section's box text: one italic paragraph, the Referee's reason for the section."""
    return line.kind == "para" and len(line.text) > 2 and line.text.startswith("*") and line.text.endswith("*")


def cells(row: str) -> list[str]:
    """A table row's cells, without the outer pipes."""
    return [c.strip() for c in row.strip().strip("|").split("|")]


def tables(lines: list[Line]) -> list[list[list[str]]]:
    """Each run of rows as a table: its header row, then its body rows, the rule under the header left out."""
    out: list[list[list[str]]] = []
    for i, line in enumerate(lines):
        if line.kind == "row":
            if not out or i == 0 or lines[i - 1].kind != "row" or starts_table(lines, i):
                out.append([])
            if not is_rule(line):
                out[-1].append(cells(line.text))
    return out


def check() -> list[tuple[Path, str]]:
    """Each campaign file in its stored form, its bullets tiered one level at a time, and box text
    straight under its section's heading."""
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
            if is_box(line) and (not prev or prev.kind != "heading"):
                problems.append((path, f"box text '{line.text[:40]}' is not straight under a heading"))
            prev = line
        for rows in tables(lines):
            if any(len(r) != len(rows[0]) for r in rows):
                problems.append((path, f"table '{' | '.join(rows[0])[:40]}' has rows of different widths"))
        for i, line in enumerate(lines):
            if line.kind == "row" and (i == 0 or lines[i - 1].kind != "row") and not starts_table(lines, i):
                problems.append((path, f"table '{line.text[:40]}' has no rule under its header"))
    return problems


def named(path: Path = NOTES) -> list[tuple[Line, str]]:
    """Each line with the name a citation `(Rule: Name)` gives it, empty for any but a heading
    below a chapter. A heading's trailing colon is not part of its name, and a name two
    headings share takes the first word of each one's parent: `Safe Rest`, `Wild Rest`."""
    lines = parse(path.read_text(encoding="utf-8")) if path.exists() else []
    out: list[tuple[Line, str]] = []
    stack: list[Line] = []
    for line in lines:
        name = ""
        if line.kind == "heading":
            stack = [h for h in stack if h.level < line.level] + [line]
            if line.level > 2:
                name = line.text.rstrip(":")
                if sum(1 for l in lines if l.kind == "heading" and l.text.rstrip(":") == name) > 1:
                    name = f"{stack[-2].text.split()[0]} {name}"
        out.append((line, name))
    return out


def chapters(path: Path = NOTES) -> list[tuple[str, list[tuple[Line, str]]]]:
    """Each `##` chapter's heading and the named lines under it."""
    out: list[tuple[str, list[tuple[Line, str]]]] = []
    for line, name in named(path):
        if line.kind == "heading" and line.level == 2:
            out.append((line.text, []))
        elif out:
            out[-1][1].append((line, name))
    return out


@cache
def rules(path: Path = NOTES) -> dict[str, tuple[str, str]]:
    """Each rule a setting file can cite, to its chapter and its anchor on that chapter's page."""
    return {name: (chapter, anchor(name)) for chapter, lines in chapters(path) for _, name in lines if name}


def anchor(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("’", "").replace("'", "")).strip("-")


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
