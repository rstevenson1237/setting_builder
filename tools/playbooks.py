#!/usr/bin/env python3
"""The class playbooks in class/: read, checked and drawn for the site as their printed booklet.

Usage:
  python3 tools/playbooks.py check    fail if a playbook is not written the way the site draws it

class/<Class>.md is what one class's booklet says and no other does:

  # The <Class>              its title, then its tagline and opening paragraphs
  ## Starting Action Dice …  one line naming Combat dN, Skill dN and Magic dN
  ## Class Features          its features, then optionally `### Roll for each level gained`
                             and a list of the features rolled for
  ## Languages, ## Physical Characteristics, ## Background
  two more sections          the arms and gear to check, side by side

Playbook.md holds the sections every booklet shares, set on the same sheets, and
Players_Handbook.md the sheets every booklet ends with. Gear.md, which no booklet prints, says
how the web character sheet packs their gear. Each is Markdown: `**bold**`, `*italic*`, `-` lists and `|` tables. A tab advances to the next half-inch stop, and ① to ⑨,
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
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import campaign

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ROOT / "class"
SHARED = CLASSES / "Playbook.md"
HANDBOOK = CLASSES / "Players_Handbook.md"
GEAR = CLASSES / "Gear.md"

SECTIONS = ["Starting Action Dice", "Class Features", "Languages", "Physical Characteristics", "Background"]
SHARED_SECTIONS = ["Starting Action Dice", "Starting Status", "Character Details", "Starting Equipment"]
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
        if path not in (SHARED, HANDBOOK, GEAR):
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
    gear = arms_and_gear(sections)

    sheets = [
        sheet(f"<h1>{inline(title)}</h1><p>Class Playbook</p>", "cover"),
        sheet(f"<h1>{inline(title)}</h1>"
              f'<div class="intro">{blocks_html(intro.blocks)}</div>'
              "<h2>Creating Your Character</h2>"
              f'<h3 class="flush">{inline(dice_name)}</h3>{blocks_html(own[dice_name].blocks)}'
              f'<div class="lead">{blocks_html(shared["Starting Action Dice"].blocks)}</div>'
              + "".join(f"<h3>{inline(n)}</h3>" + blocks_html(shared[n].blocks, "dash tabbed")
                        for n in ("Starting Status", "Character Details"))),
        sheet(f"<h3>Class Features</h3><div class=\"spaced\">{blocks_html(features.blocks)}</div>"
              + (f'<div class="box"><p class="caption">{inline(rolled.name)}</p>'
                 f'{blocks_html(rolled.blocks, "check")}</div>' if rolled else "")),
        sheet('<div class="columns">' + column([own["Languages"], own["Physical Characteristics"]])
              + column([own["Background"]]) + "</div>"
              + f'<h3>Starting Equipment</h3>{blocks_html(shared["Starting Equipment"].blocks)}'
              + '<div class="columns">' + column(gear[:1], True) + column(gear[1:2], True) + "</div>"),
        record(dice_of(sections)),
        equipment(),
        notes(),
    ] + handbook()
    return finish(sheets)


def finish(sheets: list[str]) -> str:
    text = "".join(sheets).replace("\t", '<span class="tab">\t</span>')
    return re.sub("|".join(PIPS), lambda m: f'<span class="pip">{PIPS[m.group(0)]}</span>', text)


# ---------------------------------------------------------------------------
# A class as data, for the site's character creation screen and web character sheet
# ---------------------------------------------------------------------------

FEATURE = re.compile(r"\*\*(.+?)\*\*\s*\*\((.+?)\)\*:?\s*(.*)")
BACKGROUND = re.compile(r"\*\*(.+?):?\*\*:?\s*(.*?)\s*\*Start with (.+?)\.?\*")
MARKS = "ⓁⒽⓈ"
GEAR_ROWS = ["0 wt", "1 wt", "2 wt", "Not a weapon", "Also a weapon", "Not an item"]


def plain(text: str) -> str:
    return re.sub(r"\*+|_{3,}", lambda m: "" if m[0].startswith("*") else "___", text).strip()


def feature(text: str) -> dict:
    """A feature, and what its player settles on gaining it: `pick` a number `from` a list,
    `write` one thing in, or create the feature as their `own`."""
    m = FEATURE.match(text)
    if not m:
        return {"name": plain(text), "kind": "", "text": ""}
    out = {"name": m[1], "kind": m[2], "text": plain(m[3])}
    if some := re.search(r"Choose (\d+) \w+ from the following list", m[3]):
        out |= {"pick": int(some[1]), "from": [o.strip() for o in m[3].split("•")[1:]]}
    elif one := re.search(r"(?:Choose a single specific|Choose one|holding one) (\w+(?: type)?)", m[3]):
        out["write"] = one[1]
    elif "create your own" in m[3]:
        out["own"] = True
    return out


@cache
def gear_rows() -> dict[str, list[str]]:
    """Gear.md's table: how an item is packed, to the names packed so."""
    rows = campaign.tables(campaign.parse(GEAR.read_text(encoding="utf-8")))[0][1:]
    return {packed: [n.strip() for n in names.split(",")] for packed, names in rows}


def named_in(packed: str, item: str) -> str:
    """The longest name in a row of Gear.md that the item contains, or nothing."""
    found = [n for n in gear_rows()[packed] if re.search(rf"\b{re.escape(n)}", item, re.IGNORECASE)]
    return max(found, key=len, default="")


def pack(item: str, wt: int = 1, wear: bool = False) -> dict:
    """An item as a line of the sheet's equipment. A count in its text becomes the line's
    quantity: `Throwing knives (3)`, `Holy water, 5 vials`, `Twin daggers`."""
    name, qty = max(((named_in(w, item), int(w[0])) for w in GEAR_ROWS[:3]), key=lambda found: len(found[0]))
    if name:
        wt = qty
    item = item[0].upper() + item[1:]
    line = {"qty": 1, "item": item, "wt": wt, "wear": wear}
    if m := re.fullmatch(r"(.+?)(?: \(|, )(\d+)(?:,[^)]*| (\w+))?\)?", item):
        line |= {"qty": int(m[2]), "item": m[1] + (f" ({m[3]})" if m[3] else "")}
    elif m := re.fullmatch(r"Twin (.+)", item):
        line |= {"qty": 2, "item": m[1][0].upper() + m[1][1:], "wt": wt * 2}
    return line


def gear_option(text: str, armament: bool) -> dict:
    """One line of a playbook's arms or gear, as printed, with the equipment lines, weapons and
    armor it gives. An armament names several items; anything else is one, but for ammunition."""
    marks = [m for m in MARKS if m in text]
    name = plain(re.sub(f"[{MARKS}]", "", text))
    out = {"name": name, "items": [], "weapons": [], "armor": "", "marks": [PIPS[m] for m in marks]}
    for part in name.split(" and ") if armament else [name]:
        part = part[0].upper() + part[1:]
        base, *extra = re.split(r" with (?=\d)", part)
        armor = bool(marks) and (not armament or "shield" in part.lower())
        weapon = not armor and (not named_in("Not a weapon", part) if armament else bool(named_in("Also a weapon", part)))
        out["items"].append(pack(base, wear=armor or weapon))
        for more in extra:
            n, what = more.split(" ", 1)
            out["items"].append({"qty": int(n), "item": what[0].upper() + what[1:], "wt": 1, "wear": False})
        if armor:
            out["armor"] = part
        elif weapon:
            out["weapons"].append(part)
    return out


def background(text: str) -> dict:
    """A background: its name, its story, and the trinket it starts with, as an item where it is one."""
    m = BACKGROUND.fullmatch(text)
    if not m:
        return {"name": plain(text), "text": "", "trinket": "", "items": []}
    trinket = m[3][0].upper() + m[3][1:]
    return {"name": m[1], "text": plain(m[2]), "trinket": trinket,
            "items": [] if named_in("Not an item", trinket) else [pack(re.sub(r"^An? ", "", trinket), wt=0)]}


def arms_and_gear(sections: list[Section]) -> list[Section]:
    """A playbook's last two sections, its armament and its other gear."""
    return [s for s in sections[sections.index(named(sections)["Background"]) + 1:] if s.level == 2]


def sheet_data(path: Path) -> dict:
    """What the web offers for a class: all its playbook has a player choose, and what each choice gives."""
    sections = read(path)
    own = named(sections)
    intro = next(s for s in sections if s.level == 1)
    dice = next(s for s in sections if s.name.startswith(SECTIONS[0]))
    rolled = next((s for s in sections if s.level == 3), None)
    looks = []
    for b in own["Physical Characteristics"].blocks:
        if b.kind == "li":
            looks[-1]["options"].append(plain(b.text))
        else:
            looks.append({"name": plain(b.text).rstrip(":"), "options": []})
    prompt = next(plain(b.text) for b in own["Background"].blocks if b.kind == "p")
    gear = []
    for n, s in enumerate(arms_and_gear(sections)):
        title, count = re.fullmatch(r"(.+?) \(check (\w+)\):", s.name).groups()
        gear.append({"name": title, "check": ["one", "two", "three"].index(count) + 1,
                     "options": [gear_option(b.text, n == 0) for b in s.blocks if b.kind == "li"]})
    features = [feature(b.text) for b in own["Class Features"].blocks if b.kind == "p"]
    # A feature may hand its class an item too: "Start with a Magical Tome holding one spell".
    given = [m[1] for f in features if (m := re.match(r"Start with an? ((?:[A-Z]\w+ ?)+)", f["text"]))]
    return {
        "class": path.stem,
        "title": intro.name,
        "tagline": plain(intro.blocks[0].text),
        "intro": [plain(b.text) for b in intro.blocks[1:]],
        "dice": dict(zip(("combat", "skill", "magic"), dice_of(sections))),
        "swap": "swap" in " ".join(b.text for b in dice.blocks),
        "features": features,
        "rolled": [feature(b.text) for b in rolled.blocks] if rolled else [],
        "languages": [plain(b.text) for b in own["Languages"].blocks],
        "looks": looks,
        "backgroundPrompt": prompt,
        "backgrounds": [background(b.text) for b in own["Background"].blocks if b.kind == "li"],
        "gear": gear,
        "given": [pack(g.strip()) for g in given],
    }


def starting_equipment() -> dict:
    """What every character starts with, from the shared playbook: its items, each with its note, and its coins."""
    items, coins = [], 0
    for text in re.split(r"\s*•\s*", named(read(SHARED))["Starting Equipment"].blocks[0].text)[1:]:
        if m := re.fullmatch(r"(\d+) silver pieces", text):
            coins = int(m[1])
            continue
        m = re.fullmatch(r"(.+?)(?: \((.+)\))?", text)
        items.append({"name": m[1], "note": m[2] or "", "items": [pack(m[1])]})
    return {"items": items, "coins": coins}


def rule(name: str) -> list[campaign.Line]:
    """The lines straight under a rule's heading in the design notes."""
    lines = campaign.named()
    start = next((i for i, (_, n) in enumerate(lines) if n == name), None)
    if start is None:
        raise KeyError(f"the web character sheet explains a rule the design notes no longer name: {name}")
    out = []
    for line, _ in lines[start + 1:]:
        if line.kind == "heading":
            break
        out.append(line)
    return out


def rule_text(name: str, bullets: int = 9) -> str:
    """A rule's box text and bullets, a line each, down to its examples."""
    lines = [l.text.strip("*") for l in rule(name) if l.kind in ("para", "bullet")]
    return "\n".join(l for l in lines[:bullets] if not l.startswith("Examples"))


def rule_table(name: str) -> dict[str, str]:
    """A rule's first table: each row's name to its other cells."""
    return {r[0]: " - ".join(r[1:]) for r in campaign.tables(rule(name))[0][1:]}


def rules_data() -> dict:
    """What the sheet explains in its tooltips, read from the files that say it."""
    shared, book = named(read(SHARED)), named(read(HANDBOOK))
    status = {m[1]: plain(b.text) for b in book["Wounds, Madness and Luck"].blocks
              if (m := re.match(r"\*\*(\w+)\*\*", b.text))}
    advance = book["Character Advancement"].blocks
    armor = {name: f"{name} armor. {penalty}. Opponents need {roll} to make you lose a die."
             for name, penalty, roll in campaign.tables(rule("Armor Types"))[0][1:]}
    details = {}
    for b in shared["Character Details"].blocks:
        name, ask = b.text.split(":", 1)
        details[name.lower()] = plain(ask)
    return {
        "details": details,
        "start": starting_equipment(),
        "xp": [int(r.text.strip("|").split("|")[1].replace(",", "")) for r in advance
               if r.kind == "row" and r.text.strip("|").split("|")[1].strip().replace(",", "").isdigit()],
        "tips": {
            "Action Dice": plain(shared["Starting Action Dice"].blocks[0].text),
            **rule_table("Action Dice"),
            **status,
            "Level": plain(advance[0].text),
            "Features": rule_text("Features", 2),
            "Minor": rule_text("Minor Features"),
            "Stance": rule_text("Fighting Stances"),
            "Skills": rule_text("Skills"),
            "Talent": rule_text("Magical Talents"),
            "Background": rule_table("How to Create")["Background"],
            "Ancestry": rule_table("How to Create")["Ancestry"],
            "Equipment": rule_text("Encumbrance"),
            "L": armor["Light"],
            "H": armor["Heavy"],
            "S": next(l.text for l in rule("Armor Types") if l.kind == "bullet"),
        },
        "cantrips": rule_table("Cantrip"),
        "creatures": rule_table("Creature Types"),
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
        if [s.name for s in sections if s.level == 3] not in ([], ["Roll for each level gained"]):
            problems.append((path, "its only ### is 'Roll for each level gained', under Class Features"))
    for path, needs in ((SHARED, SHARED_SECTIONS), (HANDBOOK, ["Character Advancement"])):
        if not path.exists():
            problems.append((path, "missing"))
            continue
        heads = [s.name for s in read(path) if s.level == 2]
        problems += [(path, f"has no ## {n}") for n in needs if n not in heads]
    if not problems:
        problems += check_web()
    return problems


def check_web() -> list[tuple[Path, str]]:
    """What the web character sheet reads: every choice in the form it is parsed from, and every
    name in Gear.md covering something a playbook hands out."""
    if not GEAR.exists() or list(gear_rows()) != GEAR_ROWS:
        return [(GEAR, f"its table's rows are not {GEAR_ROWS}")]
    problems, given = [], [i["name"] for i in starting_equipment()["items"]]
    for path, _ in playbooks():
        sections = read(path)
        heads = [s.name for s in arms_and_gear(sections)]
        if bad := [h for h in heads if not re.fullmatch(r".+ \(check (one|two|three)\):", h)]:
            problems.append((path, f"{bad} does not end '(check one):' or '(check two):'"))
            continue
        data = sheet_data(path)
        problems += [(path, f"background '{b['name']}' is not '**Name:** story. *Start with trinket*'")
                     for b in data["backgrounds"] if not b["trinket"]]
        given += [o["name"] for g in data["gear"] for o in g["options"]] + [b["trinket"] for b in data["backgrounds"]]
    problems += [(GEAR, f"'{name}' ({packed}) covers no item in class/") for packed, names in gear_rows().items()
                 for name in names if not any(name.lower() in g.lower() for g in given)]
    try:
        rules_data()
    except (KeyError, IndexError, StopIteration) as e:
        problems.append((campaign.NOTES, f"the web character sheet's tooltips: {e}"))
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
