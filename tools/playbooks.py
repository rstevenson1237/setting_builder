#!/usr/bin/env python3
"""The class playbooks in class/: read, checked and drawn for the site as their printed booklet.

Usage:
  python3 tools/playbooks.py check    fail if a playbook is not written the way the site draws it

class/<Class>.md is what one class's booklet says and no other does:

  # The <Class>              its title, then its tagline and opening paragraphs
  ## Starting Action Dice …  one line naming Combat dN, Skill dN and Magic dN
  ## Class Features          its features, then optionally `### Roll d6 for each level gained`
                             and a list of the features rolled for
  ## Languages, ## Physical Characteristics, ## Background
  two more sections          the arms and gear to check, side by side

Playbook.md holds the sections every booklet shares, set on the same sheets, and
Players_Handbook.md the sheets every booklet ends with. Each is Markdown: `**bold**`,
`*italic*`, `-` lists and `|` tables. A tab advances to the next half-inch stop, and ① to ⑨,
Ⓛ, Ⓗ and Ⓢ are drawn as tick-boxes. A list in a class's own file is a list to tick.

In the handbook `---` starts a sheet and `***` rules off what follows at the sheet's foot. A
section whose lines run on without a blank line between is set close, as a run of short
rules; elsewhere a blank line is a paragraph's space, and `>` indents a line.
Nothing stops a sheet running over its foot, so look at the drawn sheets after a change.
"""
from __future__ import annotations

import html
import re
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ROOT / "class"
SHARED = CLASSES / "Playbook.md"
HANDBOOK = CLASSES / "Players_Handbook.md"

SECTIONS = ["Starting Action Dice", "Class Features", "Languages", "Physical Characteristics", "Background"]
SHARED_SECTIONS = ["Steps", "Starting Action Dice", "Starting Status", "Character Details", "Character Advancement",
                   "Starting Equipment"]
DICE = re.compile(r"Combat (d\d+), Skill (d\d+), Magic (d\d+)")
PIPS = {chr(0x2460 + i): str(i + 1) for i in range(9)} | {"Ⓛ": "L", "Ⓗ": "H", "Ⓢ": "S"}


# ---------------------------------------------------------------------------
# Reading: a file is sections, each a heading and its blocks, grouped by blank lines.
# ---------------------------------------------------------------------------

@dataclass
class Block:
    kind: str        # "p", "quote", "li", "row", "sheet" or "foot"
    text: str
    group: int       # blocks with no blank line between share a group


@dataclass
class Section:
    level: int       # 1 for the title, 2 or 3 for a heading, 0 before any
    name: str
    blocks: list[Block] = field(default_factory=list)


def read(path: Path) -> list[Section]:
    sections, group, blank = [Section(0, "")], 0, True
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.rstrip()
        if not line.strip():
            blank = True
            continue
        if blank:
            group += 1
        blank = False
        if m := re.match(r"(#{1,3}) (.*)", line):
            sections.append(Section(len(m[1]), m[2]))
        elif line in ("---", "***"):
            sections[-1].blocks.append(Block("sheet" if line == "---" else "foot", "", group))
            blank = True
        elif line.startswith("|"):
            if not re.fullmatch(r"[|\s:-]+", line):
                sections[-1].blocks.append(Block("row", line, group))
        elif m := re.match(r"- (.*)", line):
            sections[-1].blocks.append(Block("li", m[1], group))
        elif m := re.match(r"> (.*)", line):
            sections[-1].blocks.append(Block("quote", m[1], group))
        else:
            sections[-1].blocks.append(Block("p", line, group))
    return sections


def named(sections: list[Section]) -> dict[str, Section]:
    return {s.name: s for s in sections}


def playbooks() -> list[tuple[Path, str]]:
    """Each class playbook and its title."""
    out = []
    for path in sorted(CLASSES.glob("*.md")):
        if path not in (SHARED, HANDBOOK):
            title = next((s.name for s in read(path) if s.level == 1), path.stem)
            out.append((path, title))
    return out


# ---------------------------------------------------------------------------
# Drawing: blocks to HTML, then each class's sheets in the booklet's order.
# ---------------------------------------------------------------------------

def inline(text: str) -> str:
    text = html.escape(text, quote=False).replace("  ", " \u00a0")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return re.sub(r"\*(.+?)\*", r"<em>\1</em>", text)


def blocks_html(blocks: list[Block], lists: str = "dash") -> str:
    """Paragraphs, lines and lists; the first block of each group after the first marked `next`,
    for the space a blank line leaves."""
    out, first_group = [], blocks[0].group if blocks else 0
    i = 0
    while i < len(blocks):
        b = blocks[i]
        nxt = ' class="next"' if b.group != first_group and (i == 0 or blocks[i - 1].group != b.group) else ""
        if b.kind == "li":
            j = i
            while j < len(blocks) and blocks[j].kind == "li" and blocks[j].group == b.group:
                j += 1
            items = "".join(f"<li>{inline(x.text)}</li>" for x in blocks[i:j])
            cls = f"{lists} next" if nxt else lists
            out.append(f'<ul class="{cls}">{items}</ul>')
            i = j
            continue
        if b.kind == "row":
            j = i
            while j < len(blocks) and blocks[j].kind == "row":
                j += 1
            rows = [[c.strip() for c in r.text.strip("|").split("|")] for r in blocks[i:j]]
            head = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f"<table><tr>{head}</tr>{body}</table>")
            i = j
            continue
        if b.kind == "quote":
            nxt = ' class="indent next"' if nxt else ' class="indent"'
        out.append(f"<p{nxt}>{inline(b.text)}</p>")
        i += 1
    return "".join(out)


def is_close(blocks: list[Block]) -> bool:
    """A section set close: one of its groups runs two lines of text together."""
    groups: dict[int, int] = {}
    for b in blocks:
        if b.kind in ("p", "quote"):
            groups[b.group] = groups.get(b.group, 0) + 1
    return any(n > 1 for n in groups.values())


def sheet(body: str, cls: str = "") -> str:
    return f'<section class="sheet{" " + cls if cls else ""}">{body}</section>'


def column(sections: list[Section], gear: bool = False) -> str:
    out = []
    for s in sections:
        head = f"<p><b>{inline(s.name)}</b></p>" if gear else f"<h3>{inline(s.name)}</h3>"
        out.append(head + blocks_html(s.blocks, "check"))
    return f"<div>{''.join(out)}</div>"


def record(dice: tuple[str, str, str]) -> str:
    """The character record: a form, the same for every class but its Action Dice."""
    blank = lambda n: f'<span class="big">{"_" * n}</span>'
    tab = '<span class="big">\t</span>'
    nine, six = " ".join("①②③④⑤⑥⑦⑧⑨"), " ".join("①②③④⑤⑥")
    lines = lambda n: "".join(f'<p class="big">{"_" * 28}</p>' for _ in range(n))
    return sheet(
        "<h2>Character Record</h2>"
        '<div class="columns flush"><div>'
        f"<p>NAME: \t{blank(22)}</p><p>ANCESTRY: {blank(19)}</p><p>LEVEL: {nine}</p>"
        f"</div><div><p>TITLE: \t{blank(22)}</p><p>TRAIT:\t{blank(22)}</p>"
        f'<p>XP: \t<span class="big">__________ /___________</span></p></div></div>'
        '<h3 class="flush"></h3><h3 class="flush">ACTION DICE</h3>'
        f"<p>COMBAT:\t{six}{tab}____ <em>{dice[0]}</em></p>"
        f"<p>SKILL:\t\t{six}{tab}____ <em>{dice[1]}</em></p>"
        f"<p>MAGIC: {tab}{six}{tab}____ <em>{dice[2]}</em></p>"
        '<h3 class="flush"></h3><h3 class="flush">ARMAMENT</h3>'
        f"<p>WEAPONS</p>{lines(3)}<p>ARMOR</p>{lines(1)}"
        '<p>\t\tⓁ 4+\tⒽ 6+\t Ⓢ<span class="big"> </span></p><p></p>'
        '<h3 class="flush">STATUS</h3>'
        f"<p>WOUNDS: {tab}{nine}</p><p>MADNESS:{tab}{nine}</p><p>LUCK Used: {tab}{nine}</p>"
        '<h3 class="flush"></h3><div class="columns flush"><div><h3>FEATURES</h3><ol class="big">'
        + f"<li>{'_' * 25}</li>" * 6 + f"</ol></div><div><h3>CONDITIONS</h3>{lines(6)}</div></div>")


def equipment() -> str:
    empty = "<tr><td></td><td></td><td></td><td></td></tr>"
    return sheet(
        '<h3 class="flush">EQUIPMENT (5 worn / 10 carried)</h3><table class="equipment">'
        "<tr><th>Qty</th><th>Item - Worn</th><th>Qty</th><th>Item - Carried</th></tr>" + empty * 5
        + "<tr><th>Qty</th><th>Item - Non Encumbering</th><td></td><td></td></tr>" + empty * 6
        + '</table><p></p><p>Coins: <span class="big">__________</span> <em>1 Slot per 100 carried</em></p>')


def notes() -> str:
    return sheet('<h3 class="flush">Ref\t\tNotes</h3>' + f"<p>{'_' * 8}\t{'_' * 40}</p>" * 29, "notes")


def handbook() -> list[str]:
    """The handbook's sheets: its title alone, then each run of sections between `---`s."""
    sections = read(HANDBOOK)
    title = next(s.name for s in sections if s.level == 1)
    sheets, body = [sheet(f"<h2>{inline(title)}</h2>", "title")], []

    def close() -> None:
        if body:
            sheets.append(sheet("".join(body)))
            body.clear()

    for s in sections:
        parts, cur = [[]], []
        for b in s.blocks:          # a section's blocks split at each sheet break and foot rule
            if b.kind in ("sheet", "foot"):
                parts.append([b])
            else:
                parts[-1].append(b)
        for n, part in enumerate(parts):
            mark = part[0].kind if part and part[0].kind in ("sheet", "foot") else None
            blocks = [b for b in part if b.kind not in ("sheet", "foot")]
            if mark == "sheet":
                close()
            head = f"<h3>{inline(s.name)}</h3>" if s.level >= 2 and n == 0 else ""
            if not blocks and not head:
                continue
            content = blocks_html(blocks).replace("<table>", '<table class="rules">')
            if mark == "foot":
                body.append(f'<div class="closing"><hr>{content}</div>')
            else:
                body.append(head + f'<div class="{"small" if is_close(blocks) else "spaced"}">{content}</div>')
    close()
    return sheets


def dice_of(sections: list[Section]) -> tuple[str, str, str]:
    """A class's Combat, Skill and Magic die."""
    dice = DICE.search(" ".join(b.text for s in sections if s.name.startswith(SECTIONS[0]) for b in s.blocks))
    return dice.groups() if dice else ("d6", "d6", "d6")


def render(path: Path) -> str:
    """A class's booklet: its cover and sheets, the shared ones among them, then the handbook's."""
    sections = read(path)
    own, shared = named(sections), named(read(SHARED))
    title = next(s.name for s in sections if s.level == 1)
    intro = next(s for s in sections if s.level == 1)
    dice_name = next(s.name for s in sections if s.name.startswith("Starting Action Dice"))
    features = own["Class Features"]
    rolled = next((s for s in sections if s.level == 3), None)
    numbered = [replace(b, text=f"{n}. {b.text}") for n, b in enumerate(rolled.blocks, 1)] if rolled else []
    gear = sections[sections.index(own["Background"]) + 1:]
    gear = [s for s in gear if s.level == 2]

    sheets = [
        sheet(f"<h1>{inline(title)}</h1><p>Class Playbook</p>", "cover"),
        sheet(f"<h1>{inline(title)}</h1>"
              f'<div class="intro">{blocks_html(intro.blocks)}</div>'
              "<h2>Creating Your Character</h2>"
              f'{blocks_html(shared["Steps"].blocks)}'
              f'<h3>{inline(dice_name)}</h3>{blocks_html(own[dice_name].blocks)}'
              f'<div class="lead">{blocks_html(shared["Starting Action Dice"].blocks)}</div>'
              + "".join(f"<h3>{inline(n)}</h3>" + blocks_html(shared[n].blocks, "dash tabbed")
                        for n in ("Starting Status", "Character Details"))),
        sheet(f"<h3>Class Features</h3><div class=\"spaced\">{blocks_html(features.blocks)}</div>"
              + (f'<div class="box"><p class="caption">{inline(rolled.name)}</p>'
                 f'{blocks_html(numbered, "check")}</div>' if rolled else "")),
        sheet('<div class="columns">' + column([own["Languages"], own["Physical Characteristics"]])
              + column([own["Background"]]) + "</div>"
              + f'<h3>Starting Equipment</h3>{blocks_html(shared["Starting Equipment"].blocks)}'
              + '<div class="columns">' + column(gear[:1], True) + column(gear[1:2], True) + "</div>"),
        record(dice_of(sections)),
        equipment(),
        notes(),
        sheet(f'<h2 class="light">Character Advancement</h2>'
              f'<div class="advancement">{blocks_html(shared["Character Advancement"].blocks)}</div>'),
    ] + handbook()
    return finish(sheets)


def finish(sheets: list[str]) -> str:
    text = "".join(sheets).replace("\t", '<span class="tab">\t</span>')
    return re.sub("|".join(PIPS), lambda m: f'<span class="pip">{PIPS[m.group(0)]}</span>', text)


# ---------------------------------------------------------------------------
# A class as data, for the site's web character sheet
# ---------------------------------------------------------------------------

FEATURE = re.compile(r"\*\*(.+?)\*\*\s*\*\((.+?)\)\*:?\s*(.*)")


def plain(text: str) -> str:
    return re.sub(r"\*+|_{3,}", lambda m: "" if m[0].startswith("*") else "___", text).strip()


def feature(text: str) -> dict:
    m = FEATURE.match(text)
    return {"name": m[1], "kind": m[2], "text": plain(m[3])} if m else {"name": plain(text), "kind": "", "text": ""}


def sheet_data(path: Path) -> dict:
    """What a web sheet offers for a class: its Action Dice, features, gear and the XP table."""
    sections = read(path)
    own = named(sections)
    rolled = next((s for s in sections if s.level == 3), None)
    gear = [s for s in sections[sections.index(own["Background"]) + 1:] if s.level == 2]
    xp = [int(r.text.strip("|").split("|")[1].replace(",", "")) for r in named(read(SHARED))["Character Advancement"].blocks
          if r.kind == "row" and r.text.strip("|").split("|")[1].strip().replace(",", "").isdigit()]
    return {
        "class": path.stem,
        "title": next(s.name for s in sections if s.level == 1),
        "dice": dict(zip(("combat", "skill", "magic"), dice_of(sections))),
        "features": [feature(b.text) for b in own["Class Features"].blocks if b.kind == "p"],
        "rolled": [feature(b.text) for b in rolled.blocks] if rolled else [],
        "backgrounds": [plain(b.text) for b in own["Background"].blocks if b.kind == "li"],
        "gear": [{"name": plain(s.name).rstrip(":"), "options": [plain(b.text) for b in s.blocks if b.kind == "li"]}
                 for s in gear],
        "xp": xp,
    }


# ---------------------------------------------------------------------------
# Checking
# ---------------------------------------------------------------------------

def check() -> list[tuple[Path, str]]:
    """Each class's sections in the booklet's order, its Action Dice named, and the shared files
    holding what every booklet takes from them."""
    problems = []
    for path, _ in playbooks():
        sections = read(path)
        heads = [s.name for s in sections if s.level == 2]
        want = SECTIONS + ["two sections of arms and gear"]
        if not (len(heads) == 7 and heads[0].startswith(SECTIONS[0]) and heads[1:5] == SECTIONS[1:]):
            problems.append((path, f"its ## sections are {heads}; a playbook's are {want}"))
            continue
        if sum(1 for s in sections if s.level == 1) != 1 or not sections[1].blocks:
            problems.append((path, "a playbook opens with one # title, then its tagline"))
        if not DICE.search(" ".join(b.text for b in named(sections)[heads[0]].blocks)):
            problems.append((path, f"'{heads[0]}' names no 'Combat dN, Skill dN, Magic dN'"))
        if [s.name for s in sections if s.level == 3] not in ([], ["Roll d6 for each level gained"]):
            problems.append((path, "its only ### is 'Roll d6 for each level gained', under Class Features"))
    for path, needs in ((SHARED, SHARED_SECTIONS), (HANDBOOK, [])):
        if not path.exists():
            problems.append((path, "missing"))
            continue
        heads = [s.name for s in read(path) if s.level == 2]
        problems += [(path, f"has no ## {n}") for n in needs if n not in heads]
    return problems


def main(argv: list[str]) -> int:
    if argv == ["check"]:
        problems = check()
        for path, msg in problems:
            print(f"{path.relative_to(ROOT)}: {msg}")
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
