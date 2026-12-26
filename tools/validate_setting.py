#!/usr/bin/env python3
"""Structural validator for the framework's read-set and setting/ content.

Two independent checks: that every step, template and schema STEPS.md names
resolves (runs unconditionally, regardless of what setting/ holds), and the
generated content against patterns/*_Schema.md and the formats in templates/,
the location graphs in Connections.md files, and the cross-file registry
constraints (Lore/Keys/NamedCreatures/UniqueTreasures).

This is a structural linter, not a genre/content reviewer - it cannot judge
whether a Feature reads as "situations not authored plots" or whether magic
stays rare per Genre.md. That judgment still belongs to whoever (or
whichever model) drafts and reviews the content by hand.

A file that is simply missing - a region, a location, a setting-level
document not built yet - is a warning, not an error: this validator is meant
to run against a build in progress, not just a finished one. Errors are
reserved for content that exists but is wrong (malformed, inconsistent with
something else that exists, or an unresolved/malformed citation).

Usage: python3 tools/validate_setting.py [--pending [REGION] | --location CODE | --read-set [STEP]
                                         | --skeleton STEP [REGION] | --brief setting|REGION]
Exits 1 if any error is found, 0 otherwise (warnings never fail the run).
"""
from __future__ import annotations

import json
import math
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import atlas  # noqa: E402
import campaign  # noqa: E402
import playbooks  # noqa: E402
import kdl  # noqa: E402
import site_common as sc  # noqa: E402  - the two generic readers live there
import mapfile
import tables  # noqa: E402
import templates as tp  # noqa: E402

SETTING = ROOT / "setting"
PATTERNS = ROOT / "patterns"
STEPS_MD = ROOT / "STEPS.md"

ARTICLES = ("the ", "a ", "an ")


class Diagnostics:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, path, msg):
        self.errors.append(f"{rel(path)}: {msg}")

    def warn(self, path, msg):
        self.warnings.append(f"{rel(path)}: {msg}")


def rel(p):
    try:
        return str(Path(p).relative_to(ROOT))
    except ValueError:
        return str(p)


def strip_article(name: str) -> str:
    n = name.strip()
    low = n.lower()
    for a in ARTICLES:
        if low.startswith(a):
            return n[len(a):].strip()
    return n


def names_match(a: str, b: str) -> bool:
    return strip_article(a).lower() == strip_article(b).lower()


# ---------------------------------------------------------------------------
# The read-set: STEPS.md -> templates/ -> patterns/*_Schema.md
#
# A step names its template(s), and a template's fence (tools/templates.py) names what it
# reads; each is recorded once, so every name must resolve. A review step (phase 6)
# reads what it judges rather than what it generates from, and its Context stays prose.
# ---------------------------------------------------------------------------

TEMPLATES = ROOT / "templates"
# A template is cited by its path under templates/, folder included.
TEMPLATE_CITE_RE = re.compile(r'\btemplates/((?:[a-z]+/)?[A-Za-z_]+\.md)\b')
SCHEMA_CITE_RE = re.compile(r'\bpatterns/([A-Za-z_\[\]]+\.md)\b')
TEMPLATE_STEP_CITE_RE = re.compile(r'\b[Ss]tep\s+([0-9]+[a-z])\b')
STEP_BODY_RE = re.compile(r'^\s*-\s+([0-9]+[a-z])\.(.*?)(?=\n\s*-\s+[0-9]+[a-z]\.|\n[0-9]\.|\Z)',
                          re.S | re.M)


def step_bodies() -> dict[str, str]:
    """Every STEPS.md step id mapped to its own text."""
    if not STEPS_MD.exists():
        return {}
    return {m.group(1): m.group(2) for m in STEP_BODY_RE.finditer(STEPS_MD.read_text())}


def is_review(sid: str) -> bool:
    return sid[0] == "5"


def read_set() -> dict[str, tuple[set, set]]:
    """Per step, the templates it names and the schemas those templates read."""
    out = {}
    for sid, body in step_bodies().items():
        names = set(TEMPLATE_CITE_RE.findall(body))
        schemas = set()
        for n in names:
            path = TEMPLATES / n
            if not path.exists():
                continue
            t = tp.load(path)
            schemas |= tp.schemas(t) if t else set(SCHEMA_CITE_RE.findall(path.read_text()))
        out[sid] = (names, schemas)
    return out


STANDING_CONTEXT = ("setting/Genre.md", "STYLE.md", "setting/Brief.md")   # what a review template's prose Context names


def context_section(text: str) -> str:
    """A template's Context section."""
    m = re.search(r'^## Context\n(.*?)(?=^## )', text, re.S | re.M)
    return m.group(1) if m else ""


def check_designs(diag: Diagnostics, setting, brief):
    """Every region's block designs against its tables: step 3e owes a DANGEROUS region, and any whose Brief.md node asks for one."""
    import design
    for level, path, msg in design.check(setting, brief):
        (diag.error if level == "error" else diag.warn)(path, msg)


def check_plan_examples(diag: Diagnostics):
    """Every example plan and pattern of the block-plan skill solves with every way routed: what the skill shows, the solver does."""
    import plan
    for f in sorted(plan.EXAMPLES.glob("*.md")) + sorted(plan.PATTERNS.glob("*.md")):
        lines = plan.lines_of(f)
        for bid in plan.planned(lines):
            s, said = plan.solve(lines, bid, seeds=3, others=plan.others_of(lines))   # that it routes, not its best seed
            for m in said + (s.failed if s else ["no solve"]):
                diag.error(f, f"{bid}: {m}")


def check_settlement_layouts(diag: Diagnostics):
    """Every ready layout of the block-design skill lays out whole, alone, at one seed of three."""
    import settlement
    for path, msg in settlement.try_layouts():
        diag.error(path, msg)


def check_read_set(diag: Diagnostics, schema):
    if not STEPS_MD.exists():
        return
    bodies, steps = step_bodies(), read_set()
    for sid, (names, _) in sorted(steps.items()):
        body = bodies.get(sid, "").strip()
        if not names and "python3 tools/" not in body and not body.startswith("Retired"):
            diag.warn(STEPS_MD, f"step {sid} names no template")
        for name in sorted(names):
            if not (TEMPLATES / name).exists():
                diag.error(STEPS_MD, f"step {sid} names templates/{name}, which does not exist")
    for name in sorted({n for ns, _ in steps.values() for n in ns}):
        path = TEMPLATES / name
        if not path.exists():
            continue
        text = path.read_text()
        for sid in sorted(set(TEMPLATE_STEP_CITE_RE.findall(text)) - set(steps)):
            diag.error(path, f"cites step {sid}, which STEPS.md does not define")
        for f in sorted(set(SCHEMA_CITE_RE.findall(text))):
            if "[" not in f and not (PATTERNS / f).exists():
                diag.error(path, f"cites patterns/{f}, which does not exist")
        context = context_section(text)
        citing = {sid for sid, (ns, _) in steps.items() if name in ns}
        if all(is_review(sid) for sid in citing):
            for need in STANDING_CONTEXT:
                if f"`{need}`" not in context:
                    diag.error(path, f"Context does not name {need}, which every step reads")
            continue
        t = tp.load(path)
        if t is None:
            diag.error(path, "Context is prose - a generation template's Context is a ```kdl fence")
            continue
        for problem in tp.problems(t, schema, set(steps)):
            diag.error(path, problem)
        for sid in sorted({str(n.args[0]) for n in t.nodes if n.name == "step" and n.args} - citing):
            diag.error(path, f"has a step {sid} line, but STEPS.md {sid} does not cite it")
        if TEMPLATE_STEP_CITE_RE.search(re.sub(r"```kdl.*?```", "", context, flags=re.S)):
            diag.error(path, "Context is conditional on a step outside its step lines")


CHECKS = SETTING / "checks"
OWED_HEAD = "## Owed to a tool"
CONFIRMED_RE = re.compile(r"^- [^:\n]+: Confirmed\b", re.M)


def check_check_templates(diag: Diagnostics):
    """Every judgement check's Template closes by naming the findings a tool could make."""
    for path in sorted((TEMPLATES / "checks").glob("*_Judgement_Check.md")):
        if OWED_HEAD not in path.read_text().partition("## Template")[2]:
            diag.error(path, f"its Template has no {OWED_HEAD!r} section")


GENRE_RE = re.compile(r"^- \*\*(.+?)\*\* - ", re.M)


def check_configuration(diag: Diagnostics, schema):
    """The templates a setting is configured from: each Template a brief and maps with nothing wrong, every key of
    Maps.md stated there at its default and explained; and Genre.md answering each question once, in order."""
    text = {n: tables.template_part(n, "Template") for n in tables.CONFIG}
    where = {n: TEMPLATES / "setting" / n for n in tables.CONFIG}
    with tempfile.TemporaryDirectory() as tmp:
        for n in tables.CONFIG:
            (Path(tmp) / n).write_text(text[n])
        start = Path(tmp) / tables.BRIEF.name
        brief = tables.Brief(tables.Schema(brief=start), start)
        for path, problem in brief.problems:
            diag.error(where[path.name], f"its Template: {problem}")
        stated = tables.Maps(tables.maps_file(start))
    told = tables.template_part(tables.MAPS, "Instructions")
    keys = {c.name: {k for m in stated.nodes if m.name == c.name for k in m.props} for c in stated.nodes}
    for line, takes, held in (("scale", tables.SCALE, stated.scale), ("show", tables.SHOW, stated.show), ("climate", tables.CLIMATE, stated.climate)):
        for k in takes:
            if k not in keys.get(line, ()) or held[k] != takes[k][0]:
                diag.error(where[tables.MAPS], f"its Template does not state {line} {k} at its default, {takes[k][0]}")
    for k in {*tables.SHEET, *tables.SCALE, *tables.SHOW, *tables.CLIMATE, *(k for look in tables.LOOKS.values() for k in look)}:
        if f"`{k}`" not in told:
            diag.error(where[tables.MAPS], f"its Instructions do not explain `{k}`, which a line of Maps.md takes")
    for n in (n for n in tables.CONFIG if not is_fresh_start() and not (SETTING / n).exists()):
        diag.error(SETTING / n, "missing - owed to step 0")
    asked = GENRE_RE.findall(tables.template_part("Genre.md", "Instructions"))
    answers = [(where["Genre.md"], text["Genre.md"])] + [(p, p.read_text()) for p in [SETTING / "Genre.md"] if p.exists()]
    for path, said in answers:
        if GENRE_RE.findall(said) != asked:
            diag.error(path, f"answers {', '.join(GENRE_RE.findall(said)) or 'nothing'}, where the questions are {', '.join(asked)}")


def walks_asked() -> int | None:
    """How many times step 5e walks Brief.md's `test` line."""
    test = next((c for n in tables.brief_nodes() if n.name == "setting" for c in n.children if c.name == "test"), None)
    v = test.props.get("walks") if test else None
    return int(v) if v is not None and re.fullmatch(r"[1-9][0-9]*", str(v)) else None


def check_quest_truths(diag: Diagnostics, schema):
    """A quest whose object is misdescribed or misplaced states what is so."""
    for title, line, f in tables.setting_entries(schema, "Quests") or []:
        if f.get("Obstacle", "").strip() in ("misdescribed", "misplaced") and not f.get("Truth", "").strip():
            diag.warn(SETTING / "Quests.md", f"line {line}: {title} is {f['Obstacle'].strip()}, and its Truth does not say "
                                             f"what is so - owed to step 4d")


def check_walls(diag: Diagnostics, brief, codes: set[str]):
    """A Brief.md wall is at locations the tables hold."""
    for code, region in brief.regions.items():
        for n in region.children:
            if n.name == "wall" and n.args:
                for c in str(n.args[0]).split():
                    if c not in codes:
                        diag.error(tables.BRIEF, f"line {n.line}: region {code} wall names {c}, which no Locations.md holds - step 3d")


def check_terrain(diag: Diagnostics, schema, brief):
    """Terrain.md's design against its schema, the ground it lays out and what must be seen from where; and every ready
    landform of the terrain-design skill, its slots on the ground they say."""
    import maps
    import terrain
    for path, msg in terrain.landform_problems(schema):
        diag.error(path, msg)
    path = SETTING / terrain.FILE
    if not path.exists():
        if any("land" in n.props and not mapfile.file_of(name) for name, n in brief.sheets.items()):
            diag.warn(path, "missing - not built yet, owed to step 3b")
        return
    found = terrain.problems(SETTING, brief)
    for level, msg in found:
        if level != "note":
            (diag.error if level == "error" else diag.warn)(path, msg)
    if any(level == "error" for level, _ in found):
        return
    drawn = {(d["Sheet"], d["Region"]): d["Way in"] for d in sc.read_tables(SETTING / "Sheets.md")[0].dicts()} \
        if (SETTING / "Sheets.md").exists() else {}
    for name in brief.sheets:
        file = SETTING / f"{name}.json"
        if mapfile.file_of(name) or (t := terrain.load(name)) is None or not file.exists():
            continue
        held = [r for r in json.loads(file.read_text()).get("require", []) if r["id"] in {q["id"] for q in t.requirements()}]
        if held != t.requirements() or any(drawn.get((name, c)) != str(n.props["in"]) for c, n in t.areas.items()):
            diag.warn(file, "is not the ground Terrain.md lays out now: run `python3 tools/maps.py place` - owed to step 3b")
            continue
        for _, msg in terrain.seen(t, file):
            diag.error(path, msg)


def check_judgement_outputs(diag: Diagnostics, codes: set[str]):
    """A judgement check records findings and nothing else; the walk's routes and findings name real places and steps."""
    if not CHECKS.is_dir():
        return
    bodies = step_bodies()
    for path in sorted(CHECKS.glob("*.md")):
        owner = next((s for s, b in bodies.items() if f"setting/checks/{path.name}" in b), "5")
        if n := len(CONFIRMED_RE.findall(path.read_text())):
            diag.warn(path, f"{n} item line(s) read Confirmed - a check records findings only; owed to step {owner}")
    walk = CHECKS / "WalkJudgementCheck.md"
    if not walk.exists():
        return
    text = walk.read_text()
    section = lambda h: (re.search(rf"^## {h}\n(.*?)(?=^## |\Z)", text, re.S | re.M) or [None, ""])[1]
    routes = re.findall(r"^\d+\.\s+(.+)$", section("Routes"), re.M)
    want = walks_asked()
    if want is None:
        diag.error(tables.BRIEF, "the setting's test line has no walks=N, the times step 5e walks it")
    elif len(routes) != want:
        diag.error(walk, f"holds {len(routes)} route(s); Brief.md's test line asks for walks={want}")
    for i, route in enumerate(routes, 1):
        for c in sorted({c for c in re.findall(r"[A-Z]+\.\d+", route)} - codes):
            diag.error(walk, f"route {i} names {c}, which no Locations.md holds")
    for line in re.findall(r"^- (.+)$", section("Findings"), re.M):
        code = re.match(r"([A-Z]+\.\d+)\b", line)
        if not code or code.group(1) not in codes:
            diag.error(walk, f"finding opens with no known location code: {line[:60]}")
        if not set(re.findall(r"\b([1-9][0-9]*[a-z])\b", line)) & set(bodies):
            diag.error(walk, f"finding names no STEPS.md step that owes it: {line[:60]}")


def check_brief_slices(diag: Diagnostics):
    """Each slice --brief prints holds its nodes as Brief.md does, `setting` cut to the
    lines a region's slice keeps."""
    nodes = tables.brief_nodes()
    whole = {(n.name, n.args[0] if n.name == "region" and n.args else None): n for n in nodes}
    for scope in ["setting"] + [str(n.args[0]) for n in nodes if n.name == "region" and n.args]:
        for n in kdl.fenced(tables.brief_slice(scope)):
            if n.name == "maps":                    # the sheets, Maps.md's
                continue
            want = whole.get((n.name, n.args[0] if n.name == "region" and n.args else None))
            kids = want and [c for c in want.children
                             if scope == "setting" or n.name != "setting" or tables.slice_keeps(c, scope)]
            if not want or repr((n.args, n.props, n.children)) != repr((want.args, want.props, kids)):
                diag.error(tables.BRIEF, f"--brief {scope} misreads its {n.name} node")


def report_brief(scope: str) -> int:
    """Brief.md as a step of that scope reads it."""
    text = tables.brief_slice(scope)
    if text is None:
        codes = [str(n.args[0]) for n in tables.brief_nodes() if n.name == "region" and n.args]
        print(f"Brief.md has no slice {scope!r}: one of setting, {', '.join(codes)}")
        return 1
    print(text, end="")
    return 0


def report_skeleton(step: str, code: str | None) -> int:
    """What a step writes, as its template's shape and the schema draw it."""
    names = read_set().get(step, (set(), set()))[0]
    if not names:
        print(f"STEPS.md has no step {step!r} citing a template")
        return 1
    schema = tables.Schema()
    setting = None
    if code:
        regions = {c: g["rating"] for c, g in sc.parse_regions_gazetteer().items()}
        setting = tables.Setting(regions, schema) if code in regions else None
    for n in sorted(names):
        t = tp.load(TEMPLATES / n)
        drawn = tables.template_part(Path(n).name, "Template") if t and Path(n).name in tables.CONFIG else \
            tp.skeleton(t, schema, step, code, setting) if t else None
        print(f"templates/{n}" + ("" if drawn else ": its own ## Template is the shape" if t is None
                                  else ": no schema or format gives its shape"))
        if drawn:
            print(drawn)
    return 0


def report_read_set(step_filter: str | None) -> int:
    """The templates and schemas each step reads."""
    schema = tables.Schema()
    steps = read_set()
    if not steps:
        print("STEPS.md defines no steps - nothing to report.")
        return 0
    for sid, (names, schemas) in sorted(steps.items()):
        if step_filter and sid != step_filter:
            continue
        print(f"{sid}{'  (review pass)' if is_review(sid) else ''}")
        print(f"  templates : {', '.join(sorted(names)) or '(none)'}")
        print(f"  schemas   : {', '.join(sorted(schemas)) or '(none)'}")
        reads = list(dict.fromkeys(line for n in sorted(names) if (TEMPLATES / n).exists()
                                   and (t := tp.load(TEMPLATES / n)) for line in tp.read_lines(t, schema, sid)))
        if reads:
            print(f"  standing  : {', '.join(tp.STANDING)}")
            print("  reads     : " + "\n              ".join(reads))
        print()
    return 0


# ---------------------------------------------------------------------------
# Regions.md
# ---------------------------------------------------------------------------

def parse_regions(diag: Diagnostics):
    path = SETTING / "region" / "Regions.md"
    if not path.exists():
        diag.warn(path, "missing - not built yet")
        return {}
    try:
        nodes = tables.gazetteer(path)
    except SyntaxError as e:
        diag.error(path, str(e))
        return {}
    if not nodes:
        diag.error(path, "holds no Region node - templates/region/Region_Gazetteer.md writes one a region")
        return {}
    for line, msg in tables.gazetteer_problems(tables.Schema(), nodes):
        diag.error(path, f"line {line}: {msg}")
    return {str(n.args[0]): {"name": str(n.props.get("name", "")), "rating": str(n.props.get("rating", "")),
                             "die": str(n.props.get("die", "")),
                             "joins": [j.strip() for j in str(n.props.get("joins", "")).split(",") if j.strip()]}
            for n in nodes if len(n.args) == 1}


# ---------------------------------------------------------------------------
# Per-region Locations.md + Connections.md
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Location files
# ---------------------------------------------------------------------------

LOC_HEADER_RE, FEATURE_RE, EXITS_HEAD = sc.LOC_HEADER_RE, sc.FEATURE_RE, sc.EXITS_HEAD
EXIT_PAIR_RE = re.compile(r'->\s*([A-Z]+\.\d+)\s+([^,]+)')
EXIT_DEST_RE = re.compile(r'->\s*[A-Z]+\.\d+\s+[^,]+')
POSITION_RE = re.compile(r"\b(north|south|east|west)(-(north|south|east|west))*,\s*\d+(\.\d+)? (feet|yards|miles)\s*$"
                         r"|\b(in|against) the ((north|south|east|west) end of the )?(north|south|east|west)(-(east|west))? wall\s*$")

def cite_labels(schema) -> dict[str, str]:
    """Each citable setting table's label: its cite= in Setting_Schema.md."""
    return {name: str(p["cite"]) for name, p in schema.table_props.items() if "cite" in p}
TREASURE_CITE_RE = re.compile(r'\(Treasure\s+([IVX]+),\s*d\d+\)')
ROMAN_TABLES = {"I", "II", "III", "IV", "V"}


# ---------------------------------------------------------------------------
# A parenthesised group is a citation, not prose.
CITATION_RE = re.compile(r'\s*\([^()]*\)')
# feature_segments() below is used by tools/metrics.py's corpus report.
SEG_SPLIT_RE = re.compile(r'\s*(?:,|->)\s*')
LIST_ITEM_WORDS = 3


def feature_segments(body: str) -> list[str]:
    """Body split on ',' and '->', with a short-item list collapsed to one segment."""
    text = CITATION_RE.sub("", body).strip().rstrip(".")
    merged: list[str] = []
    run: list[str] = []
    for seg in (s.strip() for s in SEG_SPLIT_RE.split(text)):
        if not seg:
            continue
        if len(seg.split()) <= LIST_ITEM_WORDS:
            run.append(seg)
            continue
        if run:
            merged.append(" ".join(run))
            run = []
        merged.append(seg)
    if run:
        merged.append(" ".join(run))
    return merged


# ---------------------------------------------------------------------------
# templates/region/Location.md - every bolded noun in a Player Summary appears below it
# as a Feature
#
# The summary is a promise about what the room contains, and an unkept one sends
# the referee improvising the thing the entry was supposed to hand them. Matching a summary's phrasing to a Feature is not:
# a summary bolding "the pale residue" is kept by a Feature named "Warded
# Shelving" whose line describes that residue. So this warns rather than errors,
# and matches generously - against whole Feature lines rather than their labels
# alone, and on any one significant word - because a false positive here trains a
# reader to skim the warning list. A possessive is stripped from both sides, so
# "Stone Ward's" is kept by "Stone Ward", and the stopword list carries the words
# whose sharing proves nothing - "stone" and "old", and the qualifiers a bolded
# phrase picks up around its noun.
# ---------------------------------------------------------------------------

BOLD_RE = re.compile(r'\*\*([^*]+)\*\*')
# Words too common to make a match meaningful - a summary and a label sharing
# only "stone" or "old" have not been shown to be about the same thing.
SUMMARY_STOPWORDS = frozenset("""
the a an of to in on at by for with from that which it its is are was were be and or but as
into onto over under up down out off no not this these those their them they there here has
have had do does did than then so if when where while one two three four five six seven
eight nine ten old new great small long short high low own same other first last still
stone wall floor room place thing work water ground side end part
itself themselves except another rather only more most some each every any all both
anything nothing someone somebody anyone everything much many few little lot kind sort
""".split())


def _summary_tokens(phrase: str) -> set[str]:
    words = (re.sub(r"'s$", "", w) for w in re.findall(r"[a-z][a-z'-]+", phrase.lower()))
    return {w for w in words if len(w) > 2 and w not in SUMMARY_STOPWORDS}


def check_summary_promises(diag: Diagnostics, path: Path, summary: str, lines: list[str]):
    """A bolded noun in the Player Summary is a Feature below it."""
    joined = re.sub(r"'s\b", "", " ".join(lines).lower())
    for raw in BOLD_RE.findall(summary):
        phrase = raw.strip()
        tokens = _summary_tokens(phrase)
        if not tokens:
            continue
        if any(tok in joined for tok in tokens):
            continue
        diag.warn(path, f"Player Summary promises **{phrase}** but no Feature below it "
                        f"carries that name - the summary is a promise about "
                        f"what the room contains, and the referee improvises an unkept one")


COMPASS_RE = re.compile(r"\b(?:north|south|east|west)(?:-(?:north|south|east|west))*\b|\b[A-Z]+\.\d+\b", re.I)
CLAUSE_RE = re.compile(r"[,;:]|\.(?=\s|$)")


def check_directions(diag, path, src: str, lines: list[str]):
    """The one compass word of a clause, where it is not what something faces, names the
    direction of each way from here whose code follows it, as the site's Exits give it, to
    within 45 degrees."""
    import maps
    world = maps.world_for(SETTING)
    points = list(world.schema.setting_enums["Compass"])
    angle = lambda word: points.index(word) * 22.5
    for line in lines:
        for clause in CLAUSE_RE.split(line):
            found = list(COMPASS_RE.finditer(clause))
            words = [m for m in found if m[0].lower() in points]
            if len(words) != 1 or re.search(r"\bfac(e|es|ing)\s+$", clause[:words[0].start()]):
                continue
            word = words[0][0].lower()
            for m in found:
                if m.start() > words[0].start() and m[0].lower() not in points and (at := maps.way(world, src, m[0])):
                    if abs((angle(word) - angle(at[0]) + 180) % 360 - 180) > 45:
                        diag.warn(path, f"says {word} toward {m[0]}, but the way there runs {at[0]} - follow the map (step 4b)")


FACTION_OCCUPANT_RE = re.compile(r"\((?:Hostile|Wary|Fearful|Neutral|Friendly), [^,()]+, Faction ?: [^)]+\)")


def stems(text: str) -> set[str]:
    """A text's words of four letters or more, each cut to its first five: "lifted" meets "lifts"."""
    return {w[:5] for w in re.findall(r"[a-z]{4,}", text.lower())}


def check_location_file(diag, path, region_code, num, stub, connected, all_locations,
                         mundane_edges, hidden_edges, conditions=None):
    """connected: the location has Connections entries, so its write-up carries Exits."""
    text = path.read_text()
    lines = text.splitlines()
    if not lines or not lines[0].strip():
        diag.error(path, "file is empty or missing its header line")
        return

    m = LOC_HEADER_RE.match(lines[0].strip())
    if not m:
        diag.error(path, f"header line does not match Location.md format: {lines[0]!r}")
        return
    code = sc.LOC_CODE_FULL_RE.fullmatch(m["location_code"])
    if not code:
        diag.error(path, f"header opens with {m['location_code']!r}, which is no location code")
        return
    check_treasure_citation_prose(diag, path, text)
    check_forced_damage(diag, path, text, conditions)
    (hcode, hnum_s), hname, hweight, htags = code.groups(), m["location_name"], m["type"], m["tags"]
    if hcode != region_code or int(hnum_s) != num:
        diag.error(path, f"header code {hcode}.{hnum_s} does not match this file's location {region_code}.{num}")
    if not names_match(hname, stub["name"]):
        diag.error(path, f"header name {hname!r} does not match its Locations.md stub name {stub['name']!r}")
    if (hweight or "").lower() != (stub["weight"] or ""):
        diag.error(path, f"header type {hweight!r} does not match its Location entry's {stub['weight']!r}")
    if len([t for t in htags.split(",") if t.strip()]) != 3:
        diag.warn(path, f"header carries {htags.strip()!r} - expected exactly three tags")
    elif htags.strip().strip("*") != stub.get("tags", "").strip().strip("*"):
        diag.warn(path, f"header tags {htags.strip()!r} do not match its Locations.md stub's "
                        f"{stub.get('tags', '').strip()!r}")

    body = [l for l in lines[1:]]
    idx = 0
    while idx < len(body) and not body[idx].strip():
        idx += 1
    if idx >= len(body):
        diag.error(path, "missing Player Summary")
        return
    summary = body[idx].strip()
    if summary.startswith("*") and not summary.startswith("**"):
        diag.error(path, "Player Summary appears to be wrapped in italics - it should be plain text")
    idx += 1

    while idx < len(body) and not body[idx].strip():
        idx += 1
    if idx >= len(body):
        diag.error(path, "missing Referee Notes")
        return
    notes = body[idx].strip()
    if not (notes.startswith("*") and not notes.startswith("**") and notes.endswith("*") and not notes.endswith("**")):
        diag.error(path, "Referee Notes line is not wrapped in single-asterisk italics")
    idx += 1

    features = []
    feature_lines = []
    exits_line = None
    for raw in body[idx:]:
        s = raw.strip()
        if not s:
            continue
        if s.startswith(EXITS_HEAD):
            exits_line = s
            continue
        fm = FEATURE_RE.match(s)
        if fm:
            label = fm.group(1)
            features.append(label)
            feature_lines.append(s)

    check_summary_promises(diag, path, summary, feature_lines)
    if re.search(r"\b(?:you|your|yours|yourself)\b", summary, re.I):
        diag.error(path, "the Player Summary speaks to the players as 'you' - it is read aloud in the third person")
    for s in feature_lines:
        if (occ := FACTION_OCCUPANT_RE.search(s)):
            diag.error(path, f"{s.split(':**')[0].strip('*')} cites its faction's members as {occ.group(0)!r} - "
                             f"members cite the first of the faction's Fields, as (Reaction, N, Bestiary : Entry)")
        fm = FEATURE_RE.match(s)
        head = re.sub(r"^(?:the|a|an)\s+", "", fm.group(1), flags=re.I).split()[-1].lower().rstrip("s") if fm else ""
        opening = s.split(":**", 1)[-1].split()[:4]
        if head and len(head) > 2 and any(w.lower().strip(",.;").rstrip("s") == head for w in opening):
            diag.warn(path, f"{fm.group(1)}: opens by repeating its name - a Feature's body says what it is, "
                            f"never its name again; owed to step 4b")
    check_directions(diag, path, f"{region_code}.{num}", [summary, notes] + feature_lines)

    if not features:
        diag.error(path, "no Feature lines found (expected at least one **Name:** line)")
    if exits_line is not None and not connected:
        diag.error(path, f"has an {EXITS_HEAD} line, but no Connections entry - it is reached "
                         "from the region itself")
    elif exits_line is None and connected:
        diag.error(path, f"missing {EXITS_HEAD} line")
    elif exits_line is not None:
        src = f"{region_code}.{num}"
        body = exits_line[len(EXITS_HEAD):].strip()
        descs = [d.strip(" ,") for d in EXIT_DEST_RE.split(body)]
        targets = EXIT_PAIR_RE.findall(body)
        seen_desc: dict[str, str] = {}
        for i, (code, name) in enumerate(targets):
            name = name.strip()
            desc = descs[i] if i < len(descs) else ""
            if code not in all_locations:
                diag.error(path, f"Exits cites unknown location code {code}")
                continue
            actual_name = all_locations[code]["name"]
            if not names_match(name, actual_name):
                diag.error(path, f"Exits names {code} as {name!r}, but its actual name is {actual_name!r}")
            in_mundane = (src, code) in mundane_edges
            in_hidden = (src, code) in hidden_edges
            if in_hidden:
                if not stems(desc) & hidden_edges[(src, code)]:
                    # An exit that names neither its Secret's trigger nor its tell reads as a plain opening:
                    # right only for the far side of a secret already sprung.
                    diag.warn(path, f"Exits lists {src} -> {code} as a plain opening, but its Connection entry carries a Secret - "
                                    f"name its trigger or tell, unless this is the far side of one already sprung")
            elif not in_mundane:
                diag.error(path, f"Exits lists {src} -> {code}, but no Connection entry runs that way")
            if POSITION_RE.search(desc):
                diag.error(path, f"Exits states where -> {code} runs ({desc!r}): the map holds it and the site "
                                 "and PDF add it - drop it (step 4b)")
            key = sc.exit_text(src, desc, code).lower()
            if desc:
                if key in seen_desc and seen_desc[key] != code:
                    diag.warn(path, f"Exits describes both -> {seen_desc[key]} and -> {code} identically ({key!r}) - say which is which (a corner, a make) so they read as distinct")
                else:
                    seen_desc.setdefault(key, code)

    for roman in TREASURE_CITE_RE.findall(text):
        if roman not in ROMAN_TABLES:
            diag.error(path, f"Treasure citation uses unrecognized numeral {roman!r} (expected I-V)")




def check_region_edge_realization(diag: Diagnostics, regions: dict, all_loc_edges: list, all_locations: dict):
    """Both directions of the claim Regions.md's Joins column makes at 3a."""
    path = SETTING / "region" / "Regions.md"
    crossings = set()
    for a, _typ, _l, b in all_loc_edges:
        ra = all_locations.get(a, {}).get("region")
        rb = all_locations.get(b, {}).get("region")
        if ra and rb and ra != rb:
            crossings.add(frozenset((ra, rb)))
    licensed = {frozenset((a, b)) for a, r in regions.items() for b in r["joins"] if a != b}
    for pair in sorted(crossings - licensed, key=sorted):
        x, y = sorted(pair)
        diag.error(path, f"locations connect {x} to {y}, but neither region Joins the other")
    for pair in sorted(licensed - crossings, key=sorted):
        x, y = sorted(pair)
        diag.warn(path, f"{x} Joins {y}, but no location-to-location connection realizes it")


# ---------------------------------------------------------------------------
# A write-up carries the setting entries its tables place
#
# Whether an entry is placed is the tables' to say, checked against the setting files
# by tables.Setting. A write-up only follows: once fresh, it cites exactly the entries
# placed at its location, so one left out or one the tables do not hold is an error. A
# stale write-up is owed to 4b and reported by --pending instead.
# ---------------------------------------------------------------------------

def check_writeup_citations(diag: Diagnostics, setting, history, schema):
    placed: dict[str, set] = {}
    # the citable tables whose entries the tables place, through a place field's from=
    cites = {t: label for t, label in cite_labels(schema).items()
             if any(m.type == "place" and "from" in m.props for m in schema.fields.get(t, []))}
    for (table, title, _), codes in setting.placements().items():
        if table in cites:
            for c in codes:
                placed.setdefault(c, set()).add((cites[table], title))
    labels = "|".join(cites.values())
    for r in setting.regions.values():
        for code in r.locations():
            path = r.dir / f"{code.split('.')[1]}.md"
            if not path.exists() or tables.stale(setting, code, history):
                continue
            cited = {(m.group(1), m.group(2).strip())
                     for m in re.finditer(rf"\(({labels}):\s*([^)]+)\)", path.read_text())}
            for label, title in sorted(placed.get(code, set()) - cited):
                diag.error(path, f"its tables place ({label}: {title}), which the write-up does not cite")
            for label, title in sorted(cited - placed.get(code, set())):
                diag.error(path, f"cites ({label}: {title}), which its tables do not place here")


# ---------------------------------------------------------------------------
# Table and record files - the to-do list
#
# Every setting-level table-like file is a pipe table or a record file, so one pair of checks covers all of them. A malformed
# row or an unknown reference is an error. A stub - an empty cell, or a record
# missing a field its template writes - is the build's own to-do list, so it is
# a warning naming the step the gap is owed to.
# ---------------------------------------------------------------------------

def check_setting_files(diag: Diagnostics, schema, codes: set):
    """Every setting file against its fields in patterns/Setting_Schema.md; a stub is a
    warning."""
    for sev, path, line, msg in tables.check_setting_files(schema, codes):
        (diag.warn if sev == "stub" else diag.error)(path, f"line {line}: {msg}")


# ---------------------------------------------------------------------------
# Lightweight structural checks: treasure tables, rumours, setting docs
# ---------------------------------------------------------------------------

def check_treasure_tables(diag: Diagnostics, brief):
    """Each roll table numbered 1 to the rolls Brief.md's files node sets."""
    paths = [(SETTING / f"Treasure{i}.md", "Treasure") for i in range(1, 6)] + [(SETTING / "Magic.md", "Magic")]
    for path, lever in paths:
        if not path.exists():
            continue                    # check_top_level_files reports it
        n = brief.lever(lever)
        rolls = n.props.get("rolls") if n else None
        rownums = [int(x) for x in re.findall(r"^\|\s*(\d+)\s*\|", path.read_text(), re.M)]
        if isinstance(rolls, int) and rownums != list(range(1, rolls + 1)):
            diag.error(path, f"expected {rolls} rows numbered 1-{rolls}, per Brief.md, found {rownums}")


def check_rumours(diag: Diagnostics):
    path = SETTING / "Rumours.md"
    if not path.exists():
        diag.warn(path, "missing - not built yet")
        return
    text = path.read_text()
    rownums = [int(x) for x in re.findall(r"^\|\s*(\d+)\s*\|", text, re.M)]
    if rownums != list(range(1, len(rownums) + 1)):
        diag.error(path, f"rows are not numbered 1-{len(rownums)}: {rownums}")
    # templates/setting/Rumours.md puts Settled at after the mark, so T/P/F is no longer
    # the last cell - match it as its own cell wherever it sits in the row.
    tpf = [l for l in text.splitlines()
           if re.match(r"^\|\s*\d+\s*\|", l) and re.search(r"\|\s*[TPFU]\s*\|", l)]
    if len(tpf) != len(rownums):
        diag.warn(path, "not every rumour row carries a T/P/F/U mark")
    for line in tpf:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        mark = next((i for i, c in enumerate(cells) if c in "TPFU" and len(c) == 1), None)
        if mark is not None and cells[mark] == "U" and mark + 1 < len(cells) \
                and not cells[mark + 1].lower().startswith("none"):
            diag.error(path, f"rumour {cells[0]} is U but settled at {cells[mark + 1][:30]!r} - a U is one the "
                             f"build neither confirms nor denies, settled at none")


def check_faction_glosses(diag: Diagnostics, schema):
    """A faction whose title is coined carries a Gloss, what the common tongue calls it; a
    plain title carries none."""
    for title, _line, v in tables.setting_entries(schema, "Factions") or []:
        coined, gloss = v.get("Form", "").split(" ")[0] == "tongue", v.get("Gloss", "").strip()
        if coined and not gloss:
            diag.error(SETTING / "Factions.md", f"{title} is a tongue title with no Gloss - what the common tongue calls it")
        elif gloss and not coined:
            diag.error(SETTING / "Factions.md", f"{title} is a plain title with a Gloss - only a coined title takes one")


# A stat line's AD field is "Xd6+N" per patterns/Setting_Schema.md; its Type and MA
# are fields of their own, and an MA left out is 1. A bonus left out is none.
AD_RE = re.compile(r"^(?P<ad>\d+)d6\s*(?P<mod>[+-]\s*\d+)?$")


def parse_statblocks(path: Path):
    """Every creature record in a Bestiary or NamedCreatures file."""
    out = []
    for r in sc.read_records(path):
        ad_raw = r.get("AD").strip()
        m = AD_RE.match(ad_raw)
        ma = r.get("MA").strip()
        mod = m.group("mod") if m else None
        out.append({
            "name": r.name, "type": r.get("Type").strip(), "ad_raw": ad_raw,
            "ad": int(m.group("ad")) if m else None,
            "mod": int(mod.replace(" ", "")) if mod else None,
            "ma": int(ma) if ma.isdigit() else None if ma else 1,
            "special": "Special" in r.labels(),
        })
    return out


def check_statblocks(diag: Diagnostics, path: Path, label: str, expect_special: bool):
    """The bonus and MA against their baselines. patterns/Setting_Schema.md bounds each
    value; this warns only on a *systematic* absence of deviation - a file where nothing
    carries a bonus, or every MA sits on its average, has not decided anything."""
    if not path.exists():
        diag.warn(path, "missing - not built yet")
        return
    blocks = [b for b in parse_statblocks(path) if b["ad"] is not None]
    if not blocks:
        return
    no_special = sum(1 for b in blocks if expect_special and not b["special"])
    # No bonus is the baseline; a bonus or penalty is what tells one creature from another.
    if len(blocks) >= 4 and not any(b["mod"] for b in blocks):
        diag.warn(path, "no entry carries a bonus or penalty - the baseline is none, and "
                        "deviation from it is the information the field carries")
    rated = [b for b in blocks if b["ma"] is not None]
    if len(rated) >= 4 and all(b["ma"] == -(-b["ad"] // 4) for b in rated):
        diag.warn(path, "every MA sits exactly on its average - deviation is the "
                        "information the field carries")
    if no_special:
        diag.warn(path, f"{no_special} entries carry no Special: line - `none` is a "
                        f"decision, silence is not")


# ---------------------------------------------------------------------------
# A region's seed, setting/region/[Code]/Seed.md, is a table file and checked with the
# tables. Its brief, setting/region/[Code].md, is its rating's brief in Region_Schema.md,
# in its order. A field from another rating's set, or one retired, is an error because the
# site renders only the labels it knows and would drop it.
# ---------------------------------------------------------------------------

REGION_LABEL_RE = re.compile(r'^([A-Z][a-z]+):(?:\s|$)')
ITEM_CODES_RE = re.compile(r'^- ((?:[A-Z]+\.\d+)(?:(?:, | and )[A-Z]+\.\d+)*)\b')


def check_region_overview(diag: Diagnostics, setting, code: str):
    """A region's seed names no location; its brief holds its rating's fields."""
    r = setting.regions[code]
    if r.folder is None or r.folder.region_path is None:
        return
    seed = r.dir / "Seed.md"
    if seed.exists():
        codes = sorted(set(re.findall(rf"\b{code}\.\d+\b", seed.read_text())))
        if codes:
            diag.warn(seed, f"names {', '.join(codes)} - a seed is written before any location "
                            f"exists, and where a thing lies is the tables' and the brief's")
    check_region_fields(diag, SETTING / "region" / f"{code}.md", r, tables.brief_holds(setting, r))


def check_sheets(diag: Diagnostics, brief):
    """The sheets Brief.md asks for exist as Sheets.md rows and as map files, each `place`
    and `ground` request is met, and Ground.md is what `maps.py ground` would write now."""
    import maps
    if not brief.sheets:
        return
    sheets_md, held = SETTING / "Sheets.md", {}
    if not sheets_md.exists():
        diag.warn(sheets_md, "missing - not built yet, owed to step 3b")
        return
    for d in sc.read_tables(sheets_md)[0].dicts():
        held[d["Sheet"], d["Region"]] = d
    sheets = {n: maps.Sheet(n, node) for n, node in brief.sheets.items()}
    for name, sheet in list(sheets.items()):
        file = SETTING / f"{name}.json"
        if done := mapfile.file_of(name):                    # its finished map is held to its brief, and to nothing else here
            for p in mapfile.amiss(name, done):
                diag.error(done, p)
            del sheets[name]
            continue
        missing = [c for c in sheet.codes if (name, c) not in held]
        if missing:
            diag.warn(sheets_md, f"sheet {name} holds no row for {', '.join(missing)} - owed to step 3b")
            continue
        if not file.exists():
            diag.warn(file, "missing - not built yet, owed to step 3b")
            continue
        for c in sheet.codes:
            sheet.at[c] = tuple(float(v) for v in held[name, c]["Way in"].split(","))
        for c in sheet.codes:
            for n in brief.regions[c].children:
                if n.name == "place" and str(n.args[0]) in sheet.codes:
                    q = maps.Request(c, n, sheet.square)
                    if q.miss(sheet.at[c], sheet.at[q.of]) > 0.5:
                        diag.error(tables.BRIEF, f"line {n.line}: region {c} place {q.of} {n.args[1]} {n.args[2]!r} "
                                                 f"is unmet on {name}: {q.said(sheet.at[c], sheet.at[q.of])}")
        report = atlas.ask("terrain", "check", file)
        for e in report["errors"]:
            diag.error(file, f"{e['path']}: {e['message']}")
        for r in report["requirements"]:
            if not r["met"]:
                node = next((c for c in brief.regions.get(r["id"].split("-")[0], kdl.Node("", 0)).children
                             if c.name == "ground"), None)
                diag.error(tables.BRIEF, f"{'line ' + str(node.line) + ': ' if node else ''}{r['text']}")
    for name, sheet in sheets.items():
        held = json.loads(f.read_text()).get("gen") if (f := SETTING / f"{name}.json").exists() else None
        want = maps.generated(sheet.land, sheet.climate)
        if held and (off := [k for k in ("moisture", "roughness", "relief", "rivers") if k in held and held[k] != want[k]]):
            diag.warn(f, f"is not in the climate Maps.md gives now ({', '.join(off)}): run `python3 tools/maps.py place` - owed to step 3b")
    made = maps.ground_texts(brief.path, SETTING)
    if isinstance(made, str):
        diag.warn(sheets_md, made)
        return
    for code, text in made[0].items():
        path = SETTING / "region" / code / "Ground.md"
        if not path.exists():
            diag.warn(path, "missing - not built yet, owed to step 3b")
        elif path.read_text() != text:
            diag.warn(path, "is not what `python3 tools/maps.py ground` writes now - owed to step 3g")


def check_places(diag: Diagnostics, setting, brief):
    """A WILD or SAFE location on a sheet lies on that sheet, inside its region's border; and the dry fire, `tools/space.py`:
    every region, block and location at its place in one space, and what does not fit."""
    import maps
    import space
    for code, row in maps.sheet_rows().items():
        region = setting.regions.get(code)
        sheet = brief.sheets.get(row["sheet"])
        if region is None or sheet is None:
            continue
        cell = maps.feet(sheet.props["square"])
        cols, rows = maps.Sheet(row["sheet"], sheet).cols, maps.Sheet(row["sheet"], sheet).rows
        for loc, n in region.locations().items():
            if (o := space.offset(region, n)) is not None:
                x, y = row["x"] + o[0] / cell, row["y"] - o[1] / cell
                if not (0 <= x < cols and 0 <= y < rows):
                    diag.error(region.dir / "Locations.md", f"{loc} lies off the {row['sheet']} sheet")
                elif "area" in row and not maps.within(row["area"], x, y):
                    diag.warn(region.dir / "Locations.md", f"{loc} lies outside {code}'s border on the {row['sheet']} sheet")
    for level, file, msg, _ in space.Space(setting, brief).problems:
        (diag.error if level == "error" else diag.warn)(file, msg)


def check_hazards(diag: Diagnostics, setting, brief):
    """A Hazard's Test and cost follow its damage, and so do a Mystery's that asks one: Nuisance a
    Test of Fate, Damaging one of Constitution or Sanity, each for a `condition` Procedures.md
    names; Lethal 1-3 `tests` of Constitution for a `wound` the setting rolls, or of Sanity for a
    Madness. Its write-up cites that cost, and cites no Test that no Hazard or Mystery of its
    location asks."""
    lever = brief.lever("Procedures")
    wounds = str(lever.props.get("wounds", "")).split() if lever else []
    conditions = procedures_conditions()
    tests = {"Nuisance": ("Fate",), "Damaging": ("Constitution", "Sanity"), "Lethal": ("Constitution", "Sanity")}
    asked: dict[Path, set[str]] = {}
    for code, region in setting.regions.items():
        for stem, entries in region.files.items():
            path = region.dir / f"{stem}.md"
            for entry in entries:
                for h in (n for n in kdl.walk([entry]) if n.name == "Hazard" or n.name == "Mystery" and "test" in n.props):
                    where, what = entry.args[0], h.name
                    test, damage, wound, cond, count = (h.props.get(k) for k in ("test", "damage", "wound", "condition", "tests"))
                    cite = None
                    if test not in tests.get(damage, (test,)):
                        diag.error(path, f"{what} {where}: a {damage} hazard asks a Test of {' or '.join(tests[damage])}, not {test}")
                    elif damage == "Lethal":
                        if cond:
                            diag.error(path, f"{what} {where}: a Lethal Test costs a Wound or a Madness, not a condition")
                        elif not count:
                            diag.error(path, f"{what} {where}: a Lethal Test states its count, tests=1 to 3")
                        elif test == "Sanity":
                            if wound:
                                diag.error(path, f"{what} {where}: a Test of Sanity costs a Madness, not a wound")
                            cite = f"(Test of Sanity, {count}d)"
                        elif not wound:
                            diag.error(path, f"{what} {where}: a Lethal Test of Constitution costs a wound")
                        elif wound not in wounds:
                            diag.error(path, f"{what} {where}: wound {wound!r} is not among Brief.md's Procedures wounds, {' '.join(wounds)}")
                        else:
                            cite = f"(Test of Constitution, {count}d, {wound})"
                    elif wound or count:
                        diag.error(path, f"{what} {where}: a {damage} Test costs one condition, with no wound or count")
                    elif not cond:
                        diag.error(path, f"{what} {where}: a {damage} Test costs a condition")
                    elif conditions is not None and cond not in conditions:
                        diag.error(path, f"{what} {where}: condition {cond!r} is not named in Procedures.md's Conditions")
                    else:
                        cite = f"(Test of {test}, {cond})"
                    writeup = region.dir / f"{entry.args[0].split('.')[1]}.md"
                    if cite:
                        asked.setdefault(writeup, set()).add(cite)
                    if cite and writeup.exists() and cite not in writeup.read_text():
                        diag.error(writeup, f"does not cite {cite}, which {where}'s {what} states")
        for code in region.locations():
            writeup = region.dir / f"{code.split('.')[1]}.md"
            if writeup.exists():
                for cite in sorted({m.group(0) for m in TEST_CITE_RE.finditer(writeup.read_text())} - asked.get(writeup, set())):
                    diag.error(writeup, f"cites {cite}, which no Hazard or Mystery of {code} asks")


def check_room_ground(diag: Diagnostics, setting):
    """A DANGEROUS room its tags or its condition call flooded or roofless is drawn so: its Dressing states `flooded` or `open`."""
    for region in setting.regions.values():
        if region.rating.upper() != "DANGEROUS":
            continue
        locs = region.locations()
        for n in (n for n in region.files.get("Dressing", []) if n.args and str(n.args[0]) in locs):
            called = f"{locs[str(n.args[0])].props.get('tags', '')} {n.props.get('condition', '')}"
            for word, prop in (("flooded", "flooded"), ("roofless", "open")):
                if word in called and prop not in n.props:
                    diag.error(region.dir / "Dressing.md", f"{n.args[0]} is called {word} and its Dressing states no `{prop}`, which its map draws (step 4a)")


def check_room_places(diag: Diagnostics, setting):
    """A Mystery, Hazard or Reward that states where it stands - `at`, `against` - is an entry of its location, has
    one spelling for the place, and its write-up reads it out as `maps.place_said` gives it."""
    import maps
    import plan
    for code, region in setting.regions.items():
        dress = {str(n.args[0]): n for n in region.files.get("Dressing", []) if n.args}
        for stem, entries in region.files.items():
            path = region.dir / f"{stem}.md"
            for entry in entries:
                for n in kdl.walk([entry]):
                    if n.name not in ("Mystery", "Hazard", "Reward") or not ("at" in n.props or "against" in n.props):
                        continue
                    where, at, against = str(entry.args[0]), n.props.get("at"), n.props.get("against")
                    if n is not entry:
                        diag.error(path, f"{n.name} in {entry.name} {where} states where it stands: only an entry of "
                                         "Challenges or Rewards stands in its room")
                        continue
                    d = dress.get(where)
                    shape = plan.SHAPES.get(str(d.props.get("shape", "rect")) if d else "rect", "rect")
                    if fault := maps.place_fault(at, against, shape):
                        diag.error(path, f"{n.name} {where}: {fault}")
                        continue
                    writeup = region.dir / f"{where.split('.')[1]}.md"
                    said = maps.place_said(at, against, shape)
                    if writeup.exists() and said not in writeup.read_text().lower():
                        diag.error(writeup, f"its {n.name}'s place, stated in {stem}.md, is read out as {said!r} (step 4b)")


def check_listed_prices(diag: Diagnostics, setting):
    """A Purchase priced `listed` sells something Procedures.md's Coin and Prices lists: a
    word of its item is a word of a listed good."""
    path = SETTING / "Procedures.md"
    m = re.search(r'\n## Coin and Prices\n(.*?)(?=\n## |\Z)', path.read_text(), re.S) if path.exists() else None
    if not m:
        return
    stem = lambda text: {w.rstrip("s") for w in re.findall(r"[a-z]+", text.lower()) if len(w) > 3}
    goods = set().union(*(stem(c) for c in re.findall(r"^\| ([^|]+) \|", m.group(1), re.M)))
    for code, region in setting.regions.items():
        for n in region.files.get("Purchases", []):
            if n.props.get("price") == "listed" and not stem(str(n.props.get("item", ""))) & goods:
                diag.warn(region.dir / "Purchases.md",
                          f"Purchase {n.args[0]}: {n.props.get('item')!r} is priced listed, and Procedures.md's Coin and Prices lists nothing like it")


def check_outdoor_lore(diag: Diagnostics, setting, schema):
    """Lore found at a WILD location is cut, never written: nothing on paper lasts outdoors."""
    wild = {c for r in setting.regions.values() if r.rating.upper() == "WILD" for c in r.locations()}
    for title, line, v in tables.setting_entries(schema, "Lore") or []:
        at = [c for c in re.findall(r"[A-Z]+\.\d+", v.get("Found at", "")) if c in wild]
        if at and v.get("Form", "").split(" - ")[0].strip() == "written":
            diag.warn(SETTING / "Lore.md", f"line {line}: {title!r} is found at {', '.join(at)}, a WILD location, and is written - lore outdoors is cut")


def check_numbers(diag: Diagnostics, setting, schema):
    """In a single holding, the count of a creature - its Encounters' `count`, and the `present`
    of each Faction whose Fields name it alone - lies within the Bestiary's Numbers. A faction
    naming several creatures states no split, so its `present` counts toward none."""
    path = SETTING / "Bestiary.md"
    numbers = {t: tables.bounds(v["Numbers"]) for t, _, v in tables.setting_entries(schema, "Bestiary") or []
               if v.get("Numbers")}
    fields = {t: [x.strip() for x in v.get("Fields", "").split(",")]
              for t, _, v in tables.setting_entries(schema, "Factions") or []}
    for code, region in setting.regions.items():
        kind = region.seed("Seed")
        if region.rating.upper() != "DANGEROUS" or kind is None or kind.props.get("kind") != "single holding":
            continue
        held: dict[str, list[int]] = {}
        for entries in region.files.values():
            for top in entries:
                for n in kdl.walk([top]):
                    if n.name == "Creature":
                        names, num = [str(n.props.get("bestiary"))], n.props.get("count")
                    elif n.name in ("Faction", "Garrison"):
                        names = fields.get(str(n.props.get("faction")), [])
                        names = names if len(names) == 1 else []
                        num = n.props.get("present")
                    else:
                        continue
                    b = tables.bounds(str(num)) if num is not None else None
                    for name in (names if b else []):
                        got = held.setdefault(name, [0, 0])
                        got[0] += b[0]
                        got[1] += b[1]
        for name, (lo, hi) in sorted(held.items()):
            want = numbers.get(name)
            if want and (hi < want[0] or lo > want[1]):
                diag.warn(region.dir / "Challenges.md",
                          f"{code} holds {lo if lo == hi else f'{lo}-{hi}'} {name}, outside the Bestiary's Numbers "
                          f"{want[0] if want[0] == want[1] else f'{want[0]}-{want[1]}'}")


def check_member_cites(diag: Diagnostics, setting, schema):
    """Each Bestiary cite in a write-up names a creature its location's entries place there: a
    Creature's entry, or one of the Fields of a faction whose members or garrison are met there."""
    fields = {t: [x.strip() for x in v.get("Fields", "").split(",")]
              for t, _, v in tables.setting_entries(schema, "Factions") or []}
    for code, region in setting.regions.items():
        placed: dict[str, set[str]] = {}
        for entries in region.files.values():
            for top in entries:
                loc = str(top.args[0]) if top.args else ""
                for n in kdl.walk([top]):
                    if n.name == "Creature":
                        placed.setdefault(loc, set()).add(str(n.props.get("bestiary")))
                    elif n.name in ("Faction", "Garrison"):
                        placed.setdefault(loc, set()).update(fields.get(str(n.props.get("faction")), []))
        for loc, names in placed.items():
            path = region.dir / f"{loc.partition('.')[2]}.md"
            if not loc.startswith(f"{code}.") or not path.exists():
                continue
            for m in sc.BESTIARY_CITE_RE.finditer(path.read_text()):
                if (entry := m.group(2).strip()) not in names:
                    diag.warn(path, f"cites Bestiary : {entry}, which no entry of {loc} places there - "
                                    f"a faction's members cite each kind among them by its own Field; owed to step 4b")


def check_lengths(diag: Diagnostics, schema):
    """Each setting entry's field against the length its template's `field` line states."""
    for path in sorted(TEMPLATES.glob("*/*.md")):
        t = tp.load(path)
        for ref, unit, (lo, hi) in tp.limits(t) if t else []:
            table, _, field = ref.partition(".")
            if table not in schema.tables:
                continue
            for title, _, values in tables.setting_entries(schema, table) or []:
                if field in values and values[field] not in ("", "none"):
                    n = tp.count(values[field], unit)
                    if n < lo or (hi is not None and n > hi):
                        diag.warn(ROOT / schema.tables[table][1],
                                  f"{title}: {field} runs {n} {unit} - {path.relative_to(ROOT)} asks for "
                                  f"{lo}{'+' if hi is None else '' if hi == lo else f'-{hi}'}")


def check_history_order(diag: Diagnostics, schema):
    """History runs oldest first: each entry's Age is no younger than the one before."""
    ages = list(schema.setting_enums.get("Age", []))
    last = None
    for title, line, values in tables.setting_entries(schema, "History") or []:
        age = next((a for a in ages if values.get("When", "").startswith(a)), None)
        if age and last and ages.index(age) > ages.index(last[1]):
            diag.error(SETTING / "History.md", f"line {line}: {title} is {age} and follows {last[0]}, which is {last[1]} - oldest first")
        if age:
            last = (title, age)


def check_blocks(diag: Diagnostics, setting):
    """Every location of a region with Blocks.md is in one block at most - a DANGEROUS region's in exactly one, a SAFE
    or WILD one's otherwise on its region's ground - with a route from its entrance, and no way within a block climbs."""
    import maps
    drawn = {bid for region in setting.regions.values() for bid in maps.drawn_blocks(region)}
    for f in sorted((SETTING / "maps").glob("*.json")):
        if f.stem not in drawn and f.stem not in tables.Brief(setting.schema).sheets:
            diag.error(f, "no block, floor or sheet has this map")
    for code, region in setting.regions.items():
        blocks = maps.blocks_of(region)
        if not blocks:
            continue
        path = region.dir / "Blocks.md"
        owner: dict[str, str] = {}
        for bid, block in blocks.items():
            for c in (m.strip() for m in str(block.props.get("locations", "")).split(",") if m.strip()):
                if c not in region.locations():
                    diag.error(path, f"{bid} names {c}, which Locations.md does not hold")
                elif c in owner:
                    diag.error(path, f"{c} is in blocks {owner[c]} and {bid}")
                owner[c] = bid
        for bid, block in maps.drawn_blocks(region).items():
            for p in maps.block_file(region, block)[1]:
                diag.error(path, f"{bid}: {p}")
        for n in region.files.get("Blocks", []):
            if n.name == "Rock" and n.args and str(n.args[0]) not in blocks:
                diag.error(path, f"line {n.line}: a Rock in {n.args[0]}, which is no block")
        dress = {str(n.args[0]): n for n in region.files.get("Dressing", []) if n.args}
        if region.rating.upper() == "DANGEROUS":
            import dungeon
            for level, where, msg in [x for block in blocks.values() for x in dungeon.problems(region, block)] + dungeon.map_problems(region):
                (diag.error if level == "error" else diag.warn)(where, msg)
        for n in region.files.get("Connections", []):
            for k in ("width", "height"):
                for end in (str(n.args[0]), str(n.props.get("to"))) if k in n.props else ():
                    d = dress.get(end)
                    room = 0 if d is None else min(float(d.props.get("width", 0)), float(d.props.get("length", 0))) \
                        if k == "width" else float(d.props.get("height", 0))
                    if room and float(n.props[k]) > room:
                        diag.error(region.dir / "Connections.md",
                                   f"{n.args[0]} to {n.props.get('to')}: its {k} {n.props[k]} exceeds {end}'s {room:g}")
        for c in sorted(set(region.locations()) - set(owner), key=lambda c: int(c.split(".")[1])) \
                if region.rating.upper() == "DANGEROUS" else ():
            diag.error(path, f"{c} is in no block")
        for n in region.files.get("Connections", []):
            a, b = str(n.args[0]), str(n.props.get("to"))
            if owner.get(a) and owner.get(a) == owner.get(b) and str(n.props.get("climb", "0")).lstrip("-") not in ("", "0"):
                diag.error(region.dir / "Connections.md", f"{a} to {b} climbs within block {owner[a]}; a way that climbs joins two blocks")


def check_reversals(diag: Diagnostics, setting):
    """The far side of a way reverses its bearing, at the same distance and the opposite climb."""
    import maps
    points = list(setting.schema.setting_enums["Compass"])
    ways = {}
    for region in setting.regions.values():
        for n in region.files.get("Connections", []):
            if n.args and "to" in n.props and "bearing" in n.props and str(n.props["bearing"]) in points:
                ways[str(n.args[0]), str(n.props["to"])] = (region, n)
    for (a, b), (region, n) in sorted(ways.items()):
        if (b, a) not in ways or a > b:
            continue
        m = ways[b, a][1]
        flip = points[(points.index(str(n.props["bearing"])) + 8) % 16]
        far = (str(m.props["bearing"]), maps.feet(str(m.props.get("distance", "0 feet"))))
        if far != (flip, maps.feet(str(n.props.get("distance", "0 feet")))):
            diag.error(region.dir / "Connections.md", f"line {n.line}: {a} to {b} is {n.props['bearing']}, "
                       f"{n.props.get('distance')}; its far side should read {flip}, {n.props.get('distance')}")
        if "climb" in n.props and "climb" in m.props and int(n.props["climb"]) != -int(m.props["climb"]):
            diag.error(region.dir / "Connections.md", f"line {n.line}: {a} to {b} climbs {n.props['climb']}, "
                       f"its far side {m.props['climb']}")


def check_marks(diag: Diagnostics, setting):
    """Every faction's Identity is shown by a Dressing `mark` in some location - the claim
    Factions.md makes upward, kept downward. Only once a region's Dressing is written."""
    path = SETTING / "Factions.md"
    names = tables.titles(path)
    dressed = [r for r in setting.regions.values() if r.files.get("Dressing")]
    if not names or not dressed:
        return
    marked = {x.strip() for r in dressed for n in r.files["Dressing"]
              for x in str(n.props.get("mark", "")).split(",") if x.strip()}
    for name in sorted(names - marked):
        diag.warn(path, f"{name}: its Identity is marked in no Dressing")


def check_region_fields(diag: Diagnostics, path: Path, r, holds: dict[str, list[str]]):
    """The brief's fields against its rating's: each present, in order and within its words;
    each list field's items opening with exactly the locations its holds= gives it."""
    folder, fields = r.folder, r.folder.brief
    if not path.exists():
        diag.warn(path, "missing - not built yet, owed to step 4e")
        return
    lines = path.read_text().splitlines()[1:]
    expected = [m.name for m in fields]
    labels = [m.group(1) for l in lines if (m := REGION_LABEL_RE.match(l))]
    for label in labels:
        if label not in expected:
            diag.error(path, f"field {label!r} is not one of {', '.join(expected)}, "
                             f"per {folder.region_path.name}")
    missing = [f for f in expected if f not in labels and holds.get(f, True)]
    if missing:
        diag.error(path, f"missing field(s): {', '.join(missing)}")
    present = [l for l in labels if l in expected]
    if present != [f for f in expected if f in present]:
        diag.warn(path, f"fields out of {folder.region_path.name}'s order: {', '.join(present)}")
    for m in fields:
        if m.name not in labels or m.name == "Tables":
            continue
        text = sc.parse_field(lines, m.name)
        items = [l for l in text.split("\n") if l.startswith("- ")] if m.is_list else [text]
        if m.is_list and not items:
            diag.error(path, f"{m.name} holds nothing - a list field that holds no location is left out")
        cap = folder.words.get(m.name)
        for item in items if cap else ():
            n = len(re.sub(r"^- [A-Z., and0-9]*?- ", "", item).split())
            if n > cap:
                diag.warn(path, f"{m.name}: {item[:40]!r}... runs {n} words - Brief.md's words cap it at {cap}")
        if m.name in holds:
            named = []
            for item in items:
                got = ITEM_CODES_RE.match(item)
                if not got:
                    diag.error(path, f"{m.name}: {item[:40]!r} opens with no location code")
                    continue
                named += re.split(r", | and ", got.group(1))
            for c in sorted(set(named) - set(holds[m.name]), key=named.index):
                diag.error(path, f"{m.name} names {c}, which {_holder(holds, c)}")
            for c in holds[m.name]:
                if named.count(c) != 1:
                    diag.error(path, f"{m.name} opens {named.count(c)} items with {c} - it holds {c} once")
    if "Tables" in labels:
        start = next(i for i, l in enumerate(lines) if l.startswith("Tables:"))
        found_tables, rows = 0, []
        prev = None
        for raw in lines[start + 1:]:
            line = raw.strip()
            if not line:
                continue
            head = sc.is_table_head(line, prev)
            prev = line
            if head:
                if found_tables:
                    rows.append(count)
                found_tables, count = found_tables + 1, 0
            elif re.match(r'^\d+[.)]\s', line) and found_tables:
                count += 1
        if found_tables:
            rows.append(count)
        numbers = [int(x) for x in re.findall(r"^\s*(\d+)[.)]\s", "\n".join(lines[start + 1:]), re.M)]
        if r.rating == "DANGEROUS" and numbers and numbers != [6, 5, 4, 3, 2, 1]:
            diag.error(path, f"the Danger table runs {', '.join(map(str, numbers))} - it runs 6 (noticing) "
                             f"down to 1 (acting), as Procedures.md's Danger bands do")
        if found_tables != 1:
            diag.error(path, f"Tables holds {found_tables} table(s) - "
                             f"{folder.region_path.name} asks for one")
        for n in rows:
            if n != 6:
                diag.error(path, f"the table has {n} rows - a d6 table has six")
        for die in re.findall(r"^\s*d(\d+)\s", "\n".join(lines[start + 1:]), re.M):
            if die != "6":
                diag.error(path, f"the table is headed d{die} - a brief's table is a d6 - step 4e")
        cap = folder.words.get("Tables")
        for raw in lines[start + 1:] if cap else ():
            if re.match(r'^\d+[.)]\s', raw.strip()) and len(raw.split()) > cap + 1:
                diag.warn(path, f"Tables: row {raw.strip()[:30]!r}... runs {len(raw.split()) - 1} words - Brief.md's words cap it at {cap}")


def _holder(holds: dict[str, list[str]], code: str) -> str:
    return next((f"{f} holds" for f, cs in holds.items() if code in cs), "is no location of this region")


def check_repeated_features(diag: Diagnostics, region_code: str):
    """The same Feature sentence in two rooms of one region.

    A room written with its siblings in view converges on them, and the first
    sign is a sentence copied whole. Judged at STEPS.md step 5b, which also
    reads for the near-repeats a string match cannot see.
    """
    rdir = SETTING / "region" / region_code
    seen: dict[str, list[str]] = {}
    for path in sorted(rdir.glob("[0-9]*.md"), key=lambda p: int(p.stem)):
        for line in path.read_text().splitlines():
            m = FEATURE_RE.match(line.strip())
            if not m or m.group(1).strip() == "Exits":
                continue
            body = " ".join(m.group(2).split())
            if len(body.split()) >= 8:
                seen.setdefault(body, []).append(f"{region_code}.{path.stem}")
    for body, codes in seen.items():
        if len(codes) > 1:
            diag.warn(rdir, f"the same Feature sentence in {len(codes)} rooms "
                            f"({', '.join(codes)}): {body[:70]!r}... - a room written "
                            f"from its siblings; judged at STEPS.md step 5b")


# A Feature citing a treasure table must not also say what comes up on it.
# templates/region/Location.md states this outright;
# it is a prose rule, so this is a heuristic and a warning - it flags a stated
# price, a stated count, or a value judgement sitting in the same Feature as
# the citation, and a human decides.
# "a single coping stone" is the container and legal; "a single old coin" is the
# contents and is not. Nothing in the text distinguishes them except the noun,
# so the container vocabulary is excluded by name rather than guessed at.
_CONTAINER_NOUNS = (r"stone|slab|panel|block|course|case|chest|coffer|niche|cavity"
                    r"|alcove|jar|urn|pot|sack|pack|bag|crack|seam|socket|shelf|drawer")
TREASURE_TELL_RE = re.compile(
    r"\b(?:worth (?:little|its|a|nothing|stooping)|nothing more|barely worth"
    r"|a single (?!(?:\w+\s+){0,2}(?:" + _CONTAINER_NOUNS + r")\b)\w+"
    r"|a handful of|a scatter of|odds and ends"
    r"|\d+\s*cn\b)", re.I)


# A hazard states what it forces in one of the expressions, per
# setting/Procedures.md and templates/region/Location.md's cite lines. The
# grammar is fixed, so a malformed one is a format error like any other
# citation. Which Conditions exist is content and varies per setting, so an
# unrecognised Condition name only warns - Procedures.md is where a missing one
# is added, and a partial build may not have that section yet.
#
# There is deliberately no check that a hazard HAS an expression. Nothing in a
# location file marks a Feature as a hazard - secrets, containers and hidden
# exits all carry the same trigger arrow - so the only available test would
# guess from the prose, and a warning that fires on every legitimate secret is
# a warning nobody reads. A hazard written with no stated cost is caught at
# STEPS.md step 5b, per templates/checks/Setting_Judgement_Check.md.
DAMAGE_TYPES = tuple(tables.Schema().setting_enums.get("Wound_Type", {}))
ANY_TEST_CITE_RE = re.compile(r'\(Test of [^)]*\)?')
TEST_CITE_RE = re.compile(r'\(Test of (Constitution|Sanity|Fate),\s*([^()]+)\)')
XD_RE = re.compile(r'^(\d+)d$')
CONDITION_NAME_RE = re.compile(r'^- \*\*([^*]+)\*\* - ', re.M)


def procedures_conditions() -> set[str] | None:
    """Condition names from setting/Procedures.md, or None if unreadable."""
    path = SETTING / "Procedures.md"
    if not path.exists():
        return None
    m = re.search(r'\n## Conditions\n(.*?)(?=\n## |\Z)', path.read_text(), re.S)
    if not m:
        return None
    return {n.strip() for n in CONDITION_NAME_RE.findall(m.group(1))}


def check_forced_damage(diag: Diagnostics, path: Path, text: str, conditions):
    """A Test cited as Location.md's forms give it: a Condition, or a Lethal count and its cost."""
    for raw in text.splitlines():
        for loose in ANY_TEST_CITE_RE.finditer(raw):
            cite = loose.group(0)
            m = TEST_CITE_RE.match(cite)
            if not m:
                diag.error(path, f"{cite!r} is not a forced-damage expression - "
                                 f"templates/region/Location.md allows only "
                                 + ", ".join(str(n.props["form"]) for n in sc.LOCATION.cites
                                             if str(n.args[0]).startswith("Test of")))
                continue
            test, args = m.group(1), [a.strip() for a in m.group(2).split(",")]
            if XD_RE.match(args[0]):
                _check_xd(diag, path, cite, args[0])
                if test == "Fate":
                    diag.error(path, f"{cite!r} - a Test of Fate is never Lethal, so it takes no Xd; use a Condition")
                elif test == "Constitution" and (len(args) != 2 or args[1] not in DAMAGE_TYPES):
                    diag.error(path, f"{cite!r} - a Lethal Test of Constitution takes Xd and a Wound Type, "
                                     f"one of {', '.join(DAMAGE_TYPES)}")
                elif test == "Sanity" and len(args) != 1:
                    diag.error(path, f"{cite!r} - a Lethal Test of Sanity takes Xd and nothing else; a Madness has no Type")
            elif len(args) != 1:
                diag.error(path, f"{cite!r} - a Nuisance or Damaging Test takes one Condition")
            elif conditions is not None and args[0] not in conditions:
                diag.warn(path, f"{cite!r} - {args[0]!r} is not a Condition named in "
                                f"setting/Procedures.md; add it there rather than describing it in place")


def check_procedures(diag: Diagnostics, brief):
    """Brief.md's Procedures wounds names Wound_Types; the file's sections and tables are
    its format's (check_formats)."""
    lever = brief.lever("Procedures")
    for t in (str(lever.props.get("wounds", "")).split() if lever else []):
        if t not in DAMAGE_TYPES:
            diag.error(tables.BRIEF, f"Procedures wounds names {t!r}, which is no Wound_Type")


def check_formats(diag: Diagnostics, schema):
    """Each setting file a template's format shapes, against that format; the location
    write-up's format names the fields the tools read from it."""
    for path in sorted(TEMPLATES.glob("*/*.md")):
        t = tp.load(path)
        if not t or not t.format or t.prop("scope") != "setting":
            continue
        for w in t.writes():
            if (SETTING.parent / w).exists():
                for sev, msg in tp.format_problems(t, (SETTING.parent / w).read_text(), schema):
                    (diag.warn if sev == "warn" else diag.error)(SETTING.parent / w, msg)
    for t in (t for t in map(tp.load, sorted(TEMPLATES.glob("*/*.md"))) if t):
        for c in (c for n in t.format if n.name == "section" for c in n.children
                  if c.name == "line" and str(c.args[0]) == "tracker"):
            if missing := set(sc.TRACKER_FIELDS) - set(tp.pattern_re(str(c.props["pattern"])).groupindex):
                diag.error(t.path, f"its tracker pattern lacks {sorted(missing)}, which the turn tracker reads")
    loc = sc.LOCATION
    for line, want in (("header", {"location_code", "location_name", "type", "tags"}), ("feature", None), ("exits", None)):
        if loc.line(line) is None:
            diag.error(loc.path, f"its format has no {line} line, which the tools read")
        elif want and not want <= set(loc.pattern(line).groupindex):
            diag.error(loc.path, f"its {line} pattern lacks {sorted(want - set(loc.pattern(line).groupindex))}")
    check_cites(diag, schema)
    check_rule_cites(diag)


RULE_CITE_RE = re.compile(r"\(Rule:\s*([^()]+)\)")


def check_rule_cites(diag: Diagnostics):
    """Each `(Rule: Name)` in a setting file names a heading of campaign/'s rules."""
    rules = campaign.rules()
    for path in sorted(SETTING.rglob("*.md")):
        if "checks" in path.relative_to(SETTING).parts:
            continue
        for m in RULE_CITE_RE.finditer(path.read_text(encoding="utf-8")):
            if m.group(1).strip() not in rules:
                diag.error(path, f"{m.group(0)!r} names no rule of campaign/")


def check_cites(diag: Diagnostics, schema):
    """Each citation form against the tool that reads it: a table's cite= as the site links
    it, and each cite line's example against its form and its reader's regex."""
    for name, label in cite_labels(schema).items():
        if label.lower() not in {name.lower(), name.lower().removesuffix("s")}:
            diag.error(PATTERNS / "Setting_Schema.md", f"{name} cite={label!r} - the site links a citation "
                                                        f"by the table's name, or that name less a final s")
    readers = {"Bestiary": sc.BESTIARY_CITE_RE, "Roll": sc.ROLL_CITE_RE, "Rule": RULE_CITE_RE, "Test of Constitution": TEST_CITE_RE,
               "Test of Sanity": TEST_CITE_RE, "Test of Fate": TEST_CITE_RE}
    for path in sorted(TEMPLATES.glob("*/*.md")):
        for n in (t.cites if (t := tp.load(path)) else []):
            name, form, example = str(n.args[0]), str(n.props["form"]), str(n.props["example"])
            if not tp.pattern_re(form).match(example):
                diag.error(path, f"cite {name}: its example {example!r} is not its form {form!r}")
            if name not in readers:
                diag.error(path, f"cite {name}: no tool reads it - a cite is one of {', '.join(readers)}")
            elif not readers[name].fullmatch(example):
                diag.error(path, f"cite {name}: {example!r} is not what the tool reading it matches")


def _check_xd(diag: Diagnostics, path: Path, cite: str, xd: str):
    m = XD_RE.match(xd)
    if not m:
        diag.error(path, f"{cite!r} - {xd!r} is not a count of Tests; write 1d, 2d or 3d")
        return
    if not 1 <= int(m.group(1)) <= 3:
        diag.error(path, f"{cite!r} - {xd!r} is outside 1d-3d, the counts a Lethal hazard's tests= allows")


def check_treasure_citation_prose(diag: Diagnostics, path: Path, text: str):
    for line in text.splitlines():
        if not TREASURE_CITE_RE.search(line):
            continue
        m = TREASURE_TELL_RE.search(line)
        if m:
            diag.warn(path, f"a Feature citing a treasure table also describes or prices "
                            f"what is found ({m.group(0)!r}) - the roll decides the "
                            f"contents, and naming them contradicts whatever comes up")


def check_rumour_settling(diag: Diagnostics):
    """templates/setting/Rumours.md's Settled at column, filled as each rumour is
    written at 4d."""
    path = SETTING / "Rumours.md"
    if not path.exists():
        return
    text = path.read_text()
    rows = [l for l in text.splitlines()
            if re.match(r"^\|\s*\d+\s*\|", l)]
    if not rows:
        return
    if not re.search(r"\|\s*Settled at\s*\|", text, re.I):
        diag.warn(path, "no 'Settled at' column - every rumour records where it is "
                        "confirmed, denied or corrected, per templates/setting/Rumours.md")
        return
    unsettled = [l for l in rows if re.search(r"pending", l, re.I)
                 or l.rstrip().endswith("||") or re.search(r"\|\s*\|\s*$", l)]
    if unsettled:
        diag.warn(path, f"{len(unsettled)}/{len(rows)} rumours are unsettled - each is written "
                        f"at 4d from the location settling it, and a rumour pointing off "
                        f"the map says none rather than being left blank")


def check_top_level_files(diag: Diagnostics):
    """Every file the setting's first steps write: what they cite templates for."""
    built = {w for sid, (names, _) in read_set().items() if sid[0] in "012"
             for n in names if (t := tp.load(TEMPLATES / n)) for w in t.writes(sid)}
    for path in sorted(SETTING.parent / w for w in built):
        if not path.exists():
            diag.warn(path, "missing - not built yet")
        elif not path.read_text().strip():
            diag.warn(path, "file is empty - not filled in yet")


# ---------------------------------------------------------------------------
# Topology report
#
# Not a check. The validator stays strict on format and relaxed on content and
# ratios, and graph shape is a design decision
# rather than a rule - SAFE wants a shallow hub, WILD a forest of trees,
# DANGEROUS a dense graph with loops and at least one divide. Reporting the shape
# gives setting/checks/SettingJudgementCheck.md something factual to judge against.
# ---------------------------------------------------------------------------

def report_topology(regions: dict, region_locs: dict, region_edges: dict, top: set) -> list[str]:
    out = []
    for code, info in regions.items():
        locs = region_locs.get(code, {})
        nodes = {f"{code}.{n}" for n in locs}
        joined = {x for a, _t, _l, b in region_edges.get(code, []) if {a, b} <= nodes for x in (a, b)}
        nodes -= top - joined
        if not nodes:
            continue
        adj = {n: set() for n in nodes}
        undirected = set()
        for a, typ, _lbl, b in region_edges.get(code, []):
            if a in nodes and b in nodes:
                adj[a].add(b)
                adj[b].add(a)
                undirected.add(frozenset((a, b)))
        E, V = len(undirected), len(nodes)

        seen, comps = set(), 0
        for n in nodes:
            if n in seen:
                continue
            comps += 1
            stack = [n]
            while stack:
                cur = stack.pop()
                if cur in seen:
                    continue
                seen.add(cur)
                stack.extend(adj[cur] - seen)

        cycles = E - V + comps
        dead_ends = sorted(n for n in nodes if len(adj[n]) == 1)
        isolated = sorted(n for n in nodes if not adj[n])

        shape = "tree" if cycles == 0 else f"{cycles} independent loop(s)"
        if comps > 1:
            shape += f", {comps} disconnected components"
        out.append(
            f"{code} ({info['rating']}, {info.get('die', '?')}): {V} locations, {E} edges, "
            f"{shape}; {len(dead_ends)} dead end(s)"
            + (f"; ISOLATED: {', '.join(isolated)}" if isolated else "")
        )
    return out


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# Written at STEPS.md steps 0 and 1, before any setting content exists. Their presence does
# not mean a setting has been generated.
SEED_FILES = {"Procedures.md", "Language.md", *tables.CONFIG}


def is_fresh_start() -> bool:
    """True when setting/ holds no generated content yet - seeds and .gitkeep don't count."""
    if not SETTING.exists():
        return True
    return not any(
        p.is_file() and p.name != ".gitkeep" and p.name not in SEED_FILES
        for p in SETTING.rglob("*")
    )


def report_pending(region_filter: str | None) -> int:
    """Every gap still owed: each region's table warnings, then every setting-level stub."""
    regions = parse_regions(Diagnostics())
    setting = tables.Setting({c: i["rating"] for c, i in regions.items()})
    scope = SETTING / "region" / region_filter if region_filter else SETTING
    owed: dict[str, list[str]] = {}
    for sev, path, msg in setting.check():
        if (sev == "warning" or "Coined here" in msg) and (Path(path) == scope or scope in Path(path).parents):
            owed.setdefault(rel(path), []).append(msg)
    import design
    for sev, path, msg in design.check(setting, tables.Brief(setting.schema)):
        if sev == "warning" and (Path(path) == scope or scope in Path(path).parents):
            owed.setdefault(rel(path), []).append(msg)
    history = tables.History()
    for r in setting.regions.values():
        for code in r.locations():
            path = r.dir / f"{code.split('.')[1]}.md"
            if not (Path(path) == scope or scope in Path(path).parents):
                continue
            if not path.exists():
                owed.setdefault(rel(r.dir), []).append(f"{code} has no write-up yet")
            elif changed := tables.stale(setting, code, history):
                owed.setdefault(rel(r.dir), []).append(
                    f"{code}'s write-up is stale, owed to step 4b - changed since: {'; '.join(changed)}")
        brief = SETTING / "region" / f"{r.code}.md"
        if Path(brief) == scope or scope in Path(brief).parents or scope in Path(r.dir).parents:
            if changed := tables.stale_brief(r, history):
                owed.setdefault(rel(brief), []).append(
                    f"the brief is stale, owed to step 4e - changed since: {'; '.join(changed)}")
    stubs = [] if region_filter else tables.check_setting_files(setting.schema, setting.codes)
    for sev, path, line, msg in stubs:
        if sev == "stub":
            owed.setdefault(rel(path), []).append(f"line {line}: {msg}")
    for path in sorted(owed):
        print(path)
        for msg in owed[path]:
            print(f"  {msg}")
    if not owed:
        print("Nothing pending.")
    elif any("is stale" in m for ms in owed.values() for m in ms):
        print("\nA stale file read again and still true needs no edit: commit with a `Checked: <its path>` trailer.")
    return 0


def stops_along(code: str) -> list[tuple[str, str]]:
    """A Route's stops in order, each with how far along the route it lies from the first,
    each leg measured straight between their places."""
    import maps
    import space
    region = maps.world_for(SETTING).regions.get(code.split(".")[0])
    stops = [n for n in (region.files.get("Stops", []) if region else []) if n.args and str(n.args[0]) == code]
    at = [space.offset(region, n) for n in stops]
    if len(stops) < 2 or None in at:
        return []
    out, run = [], 0.0
    for k, n in enumerate(stops):
        run += math.dist(at[k - 1], at[k]) if k else 0.0
        miles = run / 5280
        out.append((str(n.props.get("feature")), "at the start" if k == 0 else f"{miles:.1f} miles" if miles >= 0.1 else f"{round(run / 3)} yards"))
    return out


def check_stops_along(diag: Diagnostics, setting):
    """Each Stop's Feature says how far along its route it lies, as `stops_along` measures it."""
    for r in setting.regions.values():
        for code in sorted({str(n.args[0]) for n in r.files.get("Stops", []) if n.args}):
            path = r.dir / f"{code.split('.')[1]}.md"
            if not path.exists():
                continue
            text = path.read_text()
            for feature, said in stops_along(code):
                m = re.search(rf"^\*\*(?:The )?{re.escape(feature.removeprefix('the '))}:\*\* ([^,;]*)", text, re.M | re.I)
                if not m:
                    continue
                if said == "at the start":
                    ok = "begins" in m[1] or "start" in m[1]
                else:
                    got = re.match(r"([\d.]+) (miles?|yards) along", m[1])
                    want = float(said.split()[0]) * (1 if "mile" in said else 1 / 1760)
                    ok = got is not None and abs(float(got[1]) * (1 if "mile" in got[2] else 1 / 1760) - want) <= 0.15
                if not ok:
                    diag.warn(path, f"{feature} lies {said} along the route, where the write-up says {m[1]!r} - owed to step 4b")


def report_location(code: str) -> int:
    """Every entry the location holds, then every entry naming it."""
    regions = parse_regions(Diagnostics())
    setting = tables.Setting({c: i["rating"] for c, i in regions.items()})
    if code not in setting.codes:
        print(f"{code} is not a location")
        return 1
    own, named = setting.entries_at(code)
    for where, n in own:
        print(f"{where}: {kdl.dump(n)}")
    if along := stops_along(code):
        print("\nAlong the route, from its first stop: " + "; ".join(f"{f} {d}" for f, d in along))
    if named:
        print("\nNamed by:")
        for where, n in named:
            print(f"{where}: {kdl.dump(n)}")
    return 0


def main() -> int:
    if why := atlas.fault():
        print(f"ERROR: tools/atlas: {why}")
        return 1
    diag = Diagnostics()
    schema = tables.Schema()
    check_read_set(diag, schema)
    check_check_templates(diag)
    check_configuration(diag, schema)
    for path, problem in campaign.check() + playbooks.check():
        diag.error(path, problem)
    for path, problem in schema.problems:
        diag.error(path, problem)
    brief = tables.Brief(schema)
    for path, problem in brief.problems:
        diag.error(path, problem)
    if brief.path.exists() and not brief.problems:
        check_brief_slices(diag)

    if is_fresh_start():
        seeded = sorted(n for n in SEED_FILES if (SETTING / n).exists())
        if seeded:
            print(f"setting/ holds only its seeds ({', '.join(seeded)}) - nothing to validate yet. "
                  f"Ready for the next step of STEPS.md.")
        else:
            print("setting/ has no generated content yet - nothing to validate yet. "
                  "Ready for STEPS.md step 0.")
        for w in diag.warnings:
            print(f"WARNING: {w}")
        for e in diag.errors:
            print(f"ERROR: {e}")
        if diag.errors or diag.warnings:
            print(f"\n{len(diag.errors)} error(s), {len(diag.warnings)} warning(s) (patterns/ only - "
                  f"setting/ itself is a fresh start)")
        return 1 if diag.errors else 0

    regions = parse_regions(diag)
    setting = tables.Setting({c: i["rating"] for c, i in regions.items()})
    for sev, path, msg in setting.check():
        (diag.error if sev == "error" else diag.warn)(path, msg)
    region_locs: dict[str, dict] = {}
    all_locations: dict[str, dict] = {}
    for region_code, r in setting.regions.items():
        region_locs[region_code] = {}
        for code, n in r.locations().items():
            m = tables.CODE_RE.fullmatch(code)
            if m and m.group(1) == region_code:
                stub = {"name": n.props.get("name", ""), "tags": n.props.get("tags", ""),
                        "weight": str(n.props.get("type", "")).lower() or None}
                region_locs[region_code][int(m.group(2))] = stub
                all_locations[code] = {**stub, "region": region_code}
    region_edges = {rc: [(a, "---", "", b) for a, b in r.edges] for rc, r in setting.regions.items()}
    all_loc_edges = [e for edges in region_edges.values() for e in edges]
    sides = [n for r in setting.regions.values() for n in r.files.get("Connections", [])
             if n.args and "to" in n.props]
    hidden_edges = {(n.args[0], n.props["to"]): stems(" ".join(str(c.props.get(k, "")) for k in ("trigger", "tell")))
                    for n in sides for c in n.children if c.name == "Secret"}     # each secret way: its trigger's and tell's words
    mundane_edges = {(n.args[0], n.props["to"]) for n in sides} - hidden_edges.keys()
    stated = {n.args[0] for n in sides}

    check_region_edge_realization(diag, regions, all_loc_edges, all_locations)

    conditions = procedures_conditions()
    for region_code, locs in region_locs.items():
        rdir = SETTING / "region" / region_code
        # A location file is numbered; the region's table files sit beside them.
        existing_files = {p.stem for p in rdir.glob("[0-9]*.md")}
        expected_files = {str(num) for num in locs}
        for missing in sorted(expected_files - existing_files, key=lambda x: int(x)):
            diag.warn(rdir, f"missing location file {missing}.md for gazetteer entry {region_code}.{missing} - not written yet")
        for extra in sorted(existing_files - expected_files):
            diag.error(rdir, f"location file {extra}.md has no matching Locations.md entry")
        for num, stub in locs.items():
            fpath = rdir / f"{num}.md"
            if fpath.exists():
                check_location_file(diag, fpath, region_code, num, stub,
                                     f"{region_code}.{num}" in stated,
                                     all_locations, mundane_edges, hidden_edges, conditions)
        for n in setting.regions[region_code].files.get("Design", []) if region_code in setting.regions else []:
            if n.name == "Part" and n.args:                 # a location's part is a Feature of its write-up
                label = f"{n.args[0]}{n.props.get('id', '')}"
                fpath = rdir / f"{str(n.args[0]).split('.')[1]}.md"
                if fpath.exists() and not re.search(rf"\b{re.escape(label)}\b", fpath.read_text()):
                    diag.warn(fpath, f"holds no Feature for its part {label}, a room of it the map draws - owed to step 4b")

    check_writeup_citations(diag, setting, tables.History(), schema)
    check_setting_files(diag, schema, setting.codes)
    check_treasure_tables(diag, brief)
    check_procedures(diag, brief)
    check_formats(diag, schema)
    for problem in brief.region_problems(regions):
        diag.error(tables.BRIEF, problem)
    for problem in brief.procedure_problems(setting):
        diag.warn(tables.BRIEF, problem)
    check_rumours(diag)
    check_faction_glosses(diag, schema)
    check_top_level_files(diag)
    check_statblocks(diag, SETTING / "Bestiary.md", "Bestiary", expect_special=True)
    check_statblocks(diag, SETTING / "NamedCreatures.md", "Named Creature", expect_special=True)
    for region_code, info in regions.items():
        check_region_overview(diag, setting, region_code)
        check_repeated_features(diag, region_code)
    check_rumour_settling(diag)
    check_marks(diag, setting)
    check_sheets(diag, brief)
    check_places(diag, setting, brief)
    check_blocks(diag, setting)
    check_designs(diag, setting, brief)
    check_plan_examples(diag)
    check_settlement_layouts(diag)
    check_hazards(diag, setting, brief)
    check_room_places(diag, setting)
    check_room_ground(diag, setting)
    check_listed_prices(diag, setting)
    check_outdoor_lore(diag, setting, schema)
    check_numbers(diag, setting, schema)
    check_member_cites(diag, setting, schema)
    check_history_order(diag, schema)
    check_lengths(diag, schema)
    check_reversals(diag, setting)
    check_judgement_outputs(diag, setting.codes)
    check_walls(diag, brief, setting.codes)
    check_terrain(diag, schema, brief)
    check_quest_truths(diag, schema)
    check_stops_along(diag, setting)

    # A location reached from the region itself is no part of the stated graph.
    top = {c for r in setting.regions.values() for c, n in r.locations().items()
           if r.folder is None or "Connections" not in r.folder.files
           or n.props.get("type") in r.folder.top}
    for line in report_topology(regions, region_locs, region_edges, top):
        print(f"TOPOLOGY: {line}")
    if regions:
        print()

    for w in diag.warnings:
        print(f"WARNING: {w}")
    for e in diag.errors:
        print(f"ERROR: {e}")

    print(f"\n{len(diag.errors)} error(s), {len(diag.warnings)} warning(s)")
    return 1 if diag.errors else 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--pending":
        sys.exit(report_pending(sys.argv[2] if len(sys.argv) > 2 else None))
    if len(sys.argv) > 2 and sys.argv[1] == "--location":
        sys.exit(report_location(sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == "--brief":
        sys.exit(report_brief(sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == "--skeleton":
        sys.exit(report_skeleton(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None))
    if len(sys.argv) > 1 and sys.argv[1] == "--read-set":
        sys.exit(report_read_set(sys.argv[2] if len(sys.argv) > 2 else None))
    sys.exit(main())
