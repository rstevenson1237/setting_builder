"""The finished maps, `setting/maps/[Map].json`: each designed in OSR VTT to what the setting asks of it, and handed back.

`tools/osr-map.mjs` draws one and reads it in words; it is built by OSR VTT (`npm run build:map` there) and never edited here.
Every map the site, the PDF and the table show is one of them.

    python3 tools/mapfile.py brief HB                          what a map must provide, for whoever designs it
    python3 tools/mapfile.py brief A.a                         the same for a village, a castle or a quarter: a SAFE or WILD block
    python3 tools/mapfile.py brief Island                      the same for an outdoor sheet
    python3 tools/mapfile.py approve HB.json                   takes a map the user approved into setting/maps, once it meets its brief
    node tools/osr-map.mjs read setting/maps/HB.json HB.4      what a visitor finds at a place, for whoever writes it

A brief is KDL. Its places, ways and scale come from the tables, and the rest from `setting/maps/[Map].kdl`, which holds what no
table says: `map ID { why "..."; must ...; wish "..." }`, and a `place CODE size=...` where a room's size matters.
A sheet's file may also say what ground a `region` or a `place` needs, and a `way` that must go by road or water.
"""
from __future__ import annotations

import datetime
import functools
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import kdl
import tables

DISPLAY = Path(__file__).resolve().parent / "osr-map.mjs"
CACHE = DISPLAY.parent.parent / ".maps-cache"
OPENING = {"Open", "Archway", "Broken", "Crude", "Ladder", "Rope", "Chute", "Lift"}     # a way of these has no door to shut
SHUT = {"door", "double", "locked", "barred", "portcullis"}


class Unanswered(Exception):
    """An ask the display cannot answer, and why."""


def file_of(bid: str, setting: Path = tables.SETTING) -> Path | None:
    """A block's or floor's finished map, where it has one."""
    file = setting / "maps" / f"{bid}.json"
    return file if file.exists() else None


def mapped(region, setting: Path = tables.SETTING) -> set[str]:
    """The locations of a region that its finished block maps hold."""
    codes = [region.code, *(str(n.args[0]) for n in region.files.get("Blocks", []) if n.name == "Block" and n.args)]
    return {p["code"] for c in codes if (f := file_of(c, setting)) for p in held(f)["places"]}


@functools.cache
def held(file: Path) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


def ask(command: str, file: Path, *flags):
    """What the display answers of a map file, kept under .maps-cache by the file and the display as they stand."""
    told = "\0".join([hashlib.sha256(DISPLAY.read_bytes()).hexdigest(), command, file.read_text(encoding="utf-8"), *map(str, flags)])
    kept = CACHE / hashlib.sha256(told.encode()).hexdigest()
    if not kept.exists():
        try:
            done = subprocess.run(["node", DISPLAY, command, file, "--json", *map(str, flags)], capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            raise Unanswered("the maps need node, 22.18 or later") from None
        if not done.stdout:
            raise Unanswered(done.stderr.strip())
        CACHE.mkdir(exist_ok=True)
        kept.write_text(done.stdout, encoding="utf-8")
    return json.loads(kept.read_text(encoding="utf-8"))


def draw(file: Path, fit: str, *flags) -> str:
    return ask("draw", file, "--fit", fit, *flags)["svg"]


@functools.cache
def lands(setting: Path = tables.SETTING, kind: str = "terrain") -> dict[str, tuple[Path, dict, dict]]:
    """Each region and place on a finished outdoor map: the map's file, what it holds, and the place's own entry."""
    return {p["code"]: (f, m, p) for f in sorted((setting / "maps").glob("*.json")) if (m := held(f))["kind"] == kind for p in m["places"]}


def border(code: str, setting: Path = tables.SETTING) -> list[tuple[float, float]] | None:
    """The corners of a region's border on its finished sheet, in squares, or None where the map draws it none."""
    m = lands(setting)[code][1]
    return next(([tuple(q) for q in i["pts"]] for i in m["drawing"] if i["t"] == "border" and i.get("of") == code), None)


def towns(setting: Path = tables.SETTING) -> dict[str, tuple[Path, dict, dict]]:
    """Each place on a finished map of a settlement, as `lands` gives those of open country."""
    return lands(setting, "town")


def standing(code: str, setting: Path = tables.SETTING) -> tuple[float, float, float] | None:
    """Where a place of a settlement stands on its finished map: feet east and north of the map's middle, and how high."""
    return middled(*towns(setting)[code][1:]) if code in towns(setting) else None


def middled(m: dict, p: dict) -> tuple[float, float, float]:
    """A settlement's place from the middle of its map."""
    (wide, deep), per = m["land"]["size"], square(m)
    return round((p["at"][0] - wide / 2) * per, 1), round((deep / 2 - p["at"][1]) * per, 1), float(p.get("high", 0))


def shared(a: str, b: str, setting: Path = tables.SETTING) -> bool:
    """Whether one finished map holds both places."""
    return any({a, b} <= {p["code"] for p in held(f)["places"]} for f in (setting / "maps").glob("*.json"))


def codes_of(block) -> list[str]:
    """The locations a Block holds."""
    return [c.strip() for c in str(block.props.get("locations", "")).split(",") if c.strip()]


def square(m: dict) -> float:
    """How many feet a square of a map covers."""
    import maps
    return maps.feet(f"{m['scale']['per']} {m['scale']['unit']}")


def leg(a: str, b: str, setting: Path = tables.SETTING) -> tuple[str, str] | None:
    """The way from one place of an outdoor map or a settlement's to another, as (Compass point, distance): by road where one joins them, else straight."""
    import maps
    on = lands(setting) if a in lands(setting) else towns(setting)
    if a not in on or b not in on or on[a][0] != on[b][0]:
        return None
    (_, m, p), (_, _, q) = on[a], on[b]
    long = next((w["long"] for w in m["ways"] if {w["a"], w["b"]} == {a, b} and w["long"]), math.dist(p["at"], q["at"]) * m["scale"]["per"])
    return maps.compass(q["at"][0] - p["at"][0], q["at"][1] - p["at"][1]), maps.said(long / m["scale"]["per"] * square(m))


def fits(way, back, door: str | None) -> bool:
    """Whether a door as a map draws it is the one a Connection states, by its own side or, where one door serves both, by either."""
    own = {k.name for k in way.children}
    for kids in (own, own | {k.name for k in back.children} if back is not None else own):
        if "Secret" in kids:
            hit = door == "secret"
        elif "Lock" in kids:
            hit = door in SHUT
        else:
            hit = door in (None, "arch") if str(way.props.get("type")) in OPENING else door in SHUT
        if hit:
            return True
    return False


def fresh(file: Path) -> list[str]:
    """What a carried map's check finds that it did not come over with."""
    return [f for f in ask("check", file) if f not in held(file)["faults"]]


def problems(region, block, file: Path) -> list[str]:
    """What is wrong with a finished map: what its own check finds, then its places, ways and doors held to the tables'."""
    m, codes = held(file), set(codes_of(block))
    if not m.get("carried"):                               # its brief holds the tables' places, ways and doors
        return unmet(region, block, file) + ([] if m.get("approved") else ["nobody has approved it"])
    out = fresh(file)
    drawn = {p["code"] for p in m["places"]}
    out += [f"{c} is not on it" for c in sorted(codes - drawn)] + [f"it shows {c}, which is not one of its locations" for c in sorted(drawn - codes)]
    doors: dict[tuple[str, str], list] = {}
    for w in m["ways"]:
        if w["b"]:
            doors.setdefault((w["a"], w["b"]), []).append(w["doors"][0])
            doors.setdefault((w["b"], w["a"]), []).append(w["doors"][-1])
    told = {(str(n.args[0]), str(n.props.get("to"))): n for n in region.files.get("Connections", []) if n.args}
    leaves, off = {e["from"] for e in m["exits"]}, {e["to"] for e in m["exits"] if not e["from"]}      # a settlement's way out is a street's end
    leaves |= {w["a"] for w in m["ways"] if not w["b"]}
    for (a, b), n in told.items():
        if a not in drawn:
            continue
        if b not in codes:
            out += [] if a in leaves or b in off else [f"{a} leads to {b}, but no way on the map leaves it there"]
        elif (a, b) not in doors:
            if m["kind"] == "town" and any(k.name == "Secret" for k in n.children):
                continue                                   # a settlement's map tells no secret
            out.append(f"{a} leads to {b}, but the map draws no way between them")
        elif not any(fits(n, told.get((b, a)), d) for d in doors[a, b]):
            kids = " and ".join(k.name for k in n.children if k.name in ("Lock", "Secret"))
            out.append(f"{a} to {b} is {n.props.get('type')}{f' with a {kids}' if kids else ''}, but the map draws {' and '.join(d or 'an opening' for d in doors[a, b])}")
    return out


def stands(said: str) -> str:
    """Where a thing stands, as a reader needs it: by the end of a wall, not by the foot."""
    said = re.sub(r"(in|against) the ([\w-]+) wall, [\d.]+ feet from its ([\w-]+) end", r"\1 the \3 end of the \2 wall", said)
    said = re.sub(r"the middle of the ([\w-]+) wall", r"the \1 wall", said)
    return re.sub(r"the wall to the ([\w-]+)", r"the \1 wall", said)


@functools.cache
def walks(file: Path) -> dict[tuple[str, str], tuple[str, int, str]]:
    """Each way between two places of a map, both ways round: the wall it leaves by, the walk from the middle of one
    place to the middle of the other, to the nearest 5 feet, and where its door stands."""
    m, out = held(file), {}
    at, says = {p["code"]: p["at"] for p in m["places"]}, {p["code"]: p["says"] for p in m["places"]}
    for w in m["ways"]:
        a, b = w["a"], w["b"]
        if not b:
            continue
        how = w["long"] + (math.dist(at[a], w["line"][0]) + math.dist(w["line"][-1], at[b])) * m["scale"]["per"]
        for here, there in ((a, b), (b, a)):
            door = next((d for s in says[here] if (d := re.match(rf"[\w -]+? (in the .*?wall.*?), (?:[\d.]+ feet wide, )?to (?:a passage to )?{re.escape(there)}\b", s))), None)
            if door:
                said = stands(door[1])
                out[here, there] = (re.search(r"([\w-]+) wall", said)[1], round(how / 5) * 5, said)
    return out


@functools.cache
def stairs(file: Path) -> dict[tuple[str, str], str]:
    """Each stair, shaft or other way off a map, from its place to where it leads: where it stands."""
    m = held(file)
    return {(p["code"], e["to"]): stands(said[1]) for e in m["exits"] for p in m["places"] if p["code"] == e["from"]
            for s in p["says"] if (said := re.match(rf"[\w -]+? ((?:in|against|toward) .*?), to {re.escape(e['to'])}\b", s))}


def unmet(region, block, file: Path) -> list[str]:
    """Where a designed map misses its brief."""
    import maps
    return missed(brief(region, held(file)["id"], block, maps.sc.parse_regions_gazetteer()[region.code]["name"]), file)


def amiss(sheet: str, file: Path) -> list[str]:
    """What is wrong with an outdoor sheet's finished map."""
    m = held(file)
    return fresh(file) if m.get("carried") else missed(country(sheet), file) + ([] if m.get("approved") else ["nobody has approved it"])


def missed(text: str, file: Path) -> list[str]:
    """Where a map misses a brief."""
    kept = CACHE / f"{hashlib.sha256(text.encode()).hexdigest()}.kdl"
    CACHE.mkdir(exist_ok=True)
    kept.write_text(text, encoding="utf-8")
    return ask("check", file, "--brief", kept)


# -- the brief ------------------------------------------------------------------------

def quoted(v) -> str:
    return json.dumps(str(v), ensure_ascii=False)


def said(n) -> str:
    """A line of the hand-written brief again, as KDL."""
    value = lambda v: ("#true" if v else "#false") if isinstance(v, bool) else f"{v:g}" if isinstance(v, (int, float)) else quoted(v)
    return " ".join([n.name, *map(value, n.args), *(f"{k}={value(v)}" for k, v in n.props.items())])


def colours(said: dict) -> dict:
    """Maps.md's `look dungeon` as a map file's look."""
    ink = said.get("ink", "#000000")
    hatch, rock = said.get("hatch", "band"), said.get("rock", "none" if said.get("hatch") == "none" else "hatch")
    out = {"paper": "#ffffff", "rock": said.get("rock-color", "#ffffff") if rock == "solid" else "#ffffff",
           "hatch": ink if rock == "hatch" else "", "floor": said.get("floor", "#ffffff"), "ink": ink,
           "wall": said.get("wall-color", ink), "grid": said.get("grid", "#b5b5b5"), "thick": round(float(said.get("wall", 1)) * 0.7, 2), "fine": True}
    return out | ({"full": True} if hatch == "full" else {}) | ({"squares": True} if said.get("squares") == "sheet" else {})


def door_of(way) -> str:
    kids, kind = {k.name for k in way.children}, str(way.props.get("type"))
    return "secret" if "Secret" in kids else "locked" if "Lock" in kids else "bars" if kind == "Iron" else "archway" if kind == "Archway" \
        else "open" if kind in OPENING else "door"


def by_hand(bid: str, setting: Path = tables.SETTING):
    """What `setting/maps/[Map].kdl` asks of a map, or None."""
    file = setting / "maps" / f"{bid}.kdl"
    return next((n for n in kdl.parse(file.read_text(encoding="utf-8")) if n.name == "map"), None) if file.exists() else None


def brief(region, bid: str, block, name: str, setting: Path = tables.SETTING) -> str:
    """What a block's or floor's map must provide."""
    import maps
    if region.rating.upper() != "DANGEROUS":
        return settlement(region, bid, block, name, setting)
    own = by_hand(bid, setting)
    extra = {str(n.args[0]): n.props for n in own.children if n.name == "place"} if own else {}
    codes = codes_of(block)
    ways = {(str(n.args[0]), str(n.props["to"])): n for n in region.files.get("Connections", []) if n.args and "to" in n.props}
    dress = {str(n.args[0]): n.props for n in region.files.get("Dressing", []) if n.args}
    out = [f"map {quoted(bid)} kind=dungeon name={quoted(block.props.get('name') or name)} square={quoted(tables.Maps(tables.maps_file()).scale['dungeon'].replace('ft', 'feet'))} {{"]
    out += [f"  {said(n)}" for n in own.children if n.name == "why"] if own else []
    out.append("  " + " ".join(["look", *(f"{k}={'#true' if v is True else v if isinstance(v, float) else quoted(v)}" for k, v in colours(maps.look("dungeon")).items())]))
    things = maps.held(region)
    for code in codes:
        d = dress.get(code, {})
        seen = f"{region.locations()[code].props.get('name', '')}. {d.get('obvious', '')}"
        more = "".join(f" {k}={quoted(v)}" for k, v in {**extra.get(code, {}), **{w: "yes" for t, w in (("flooded", "water"), ("open", "sky")) if t in d}, **({"high": d["height"]} if d.get("height") else {})}.items())
        layout = f"{d.get('obvious', '')} {d.get('layout', '')}".lower()
        marks = [(m, str(n.props.get("container") or n.props.get("type"))) for n in things.get(code, []) if (m := maps.mark_of(n, layout))]
        marks += [("trap", f"on the way to {b}") for (a, b), n in ways.items() if a == code and any(k.name == "Hazard" for k in n.children)]
        out.append(f"  place {quoted(code)} {quoted(seen)}{more}" + (" { " + "; ".join(f"holds {m} {quoted(t)}" for m, t in marks) + " }" if marks else ""))
    for (a, b), n in ways.items():
        if a not in codes:
            continue
        if b in codes:
            if a < b or (b, a) not in ways:
                ends = list(dict.fromkeys([door_of(n), door_of(ways.get((b, a), n))]))
                out.append(f"  way {quoted(a)} {quoted(b)} by={quoted(', '.join(ends))}")
            continue
        climb = float(str(n.props.get("climb", 0)) or 0)
        by = "passage" if not climb else "up" if climb > 0 else "down"
        there = next((f"{at[0]:g},{at[1]:g}" for f in sorted((setting / "maps").glob("*.json")) if f.stem != bid and (at := stood(held(f), b, a))), None)
        out.append(f"  way {quoted(a)} by={quoted(by)} out={quoted(b if climb else n.props.get('orientation', b))}" + (f" at={quoted(there)}" if there else ""))
    out += [f"  {said(n)}" for n in own.children if n.name in ("must", "wish")] if own else []
    return "\n".join([*out, "}"]) + "\n"


def settlement(region, bid: str, block, name: str, setting: Path = tables.SETTING) -> str:
    """What the map of a SAFE or WILD block, or of a region's blocks together, must provide. A line by hand for a place
    adds to the tables', and one for a way stands in for theirs."""
    import maps
    own, codes = by_hand(bid, setting), codes_of(block)
    lines = own.children if own else []
    more = {str(n.args[0]): n.props for n in lines if n.name == "place"}
    told = {frozenset(map(str, n.args)) if len(n.args) > 1 else (str(n.args[0]), str(n.props.get("out"))) for n in lines if n.name == "way"}
    dress = {str(n.args[0]): n.props for n in region.files.get("Dressing", []) if n.args}
    walls = dict.fromkeys(str(b.props["wall"]) for b in maps.blocks_of(region).values() if "wall" in b.props and set(codes) & set(codes_of(b)))
    square = tables.Maps(tables.maps_file()).scale["settlement"]
    out = [f"map {quoted(bid)} kind=town name={quoted(block.props.get('name') or name)} square={quoted(square)} {{"]
    out += [f"  {said(n)}" for n in lines if n.name == "why"] + [f"  wall {quoted(w)}" for w in walls]
    for code in codes:
        d, p = dress.get(code, {}), region.locations()[code].props
        seen = f"{p.get('name', '')}, {p.get('type', '')}. {d.get('obvious', '')}" + (f" ({d['layout']})" if d.get("layout") else "")
        size = {"size": f"{d['width']}x{d['length']}"} if {"width", "length"} <= set(d) else {}
        out.append(f"  place {quoted(code)} {quoted(seen)}" + "".join(f" {k}={quoted(v)}" for k, v in {**size, **more.get(code, {})}.items()))
    for n in region.files.get("Connections", []):
        a, b = (str(n.args[0]), str(n.props.get("to"))) if n.args else ("", "")
        way = frozenset((a, b)) if b in codes else (a, b)
        if a not in codes or way in told:
            continue
        told.add(way)
        by = "secret" if any(k.name == "Secret" for k in n.children) else "street"
        out.append(f"  way {quoted(a)} {quoted(b)} by={by}" if b in codes else f"  way {quoted(a)} out={quoted(b)}")
    return "\n".join([*out, *(f"  {said(n)}" for n in lines if n.name in ("must", "wish", "way")), "}"]) + "\n"


def country(sheet: str, setting: Path = tables.SETTING) -> str:
    """What a sheet's map must provide: its regions, how they join, and the places of its wild ones."""
    import maps
    world, names = maps.world_for(setting), maps.sc.parse_regions_gazetteer()
    page = maps.Sheet(sheet, tables.Brief(tables.Schema()).sheets[sheet])
    here = [code for code in page.codes if maps.home_of(code).name == sheet]
    own = by_hand(sheet, setting)
    more = {(n.name, str(n.args[0])): n for n in own.children if n.name in ("region", "place")} if own else {}

    def line(kind: str, code: str, seen: str, **props) -> str:
        n = more.get((kind, code))
        told = "".join(f" {k}={quoted(v)}" for k, v in {**props, **(n.props if n else {})}.items())
        return f"  {kind} {quoted(code)} {quoted(seen)}{told}" + (" { " + "; ".join(map(said, n.children)) + " }" if n and n.children else "")

    title = (setting / "region" / "Regions.md").read_text(encoding="utf-8").split("\n", 1)[0].split(" of ", 1)[1]
    out = [f"map {quoted(sheet)} kind=terrain name={quoted(title)} square={quoted(page.node.props['square'])} land={quoted(f'{page.cols}x{page.rows}')} {{"]
    out += [f"  {said(n)}" for n in own.children if n.name == "why"] if own else []
    out += ["  look hexes=#true"] if maps.look("terrain").get("hexes") == "yes" else []
    out += [line("region", c, f"{names[c]['name']}. {names[c]['blurb']}") for c in here]
    joins = {c: str(names[c]["joins"]).replace(",", " ").split() for c in names}
    out += [f"  way {quoted(a)} {quoted(b)} by=open" for a in here for b in joins[a] if b in here and a < b]
    for c in (c for c in here if world.regions[c].rating.upper() == "WILD"):
        dress = {str(n.args[0]): n.props for n in world.regions[c].files.get("Dressing", []) if n.args}
        out += [line("place", code, f"{n.props['name']}. {dress.get(code, {}).get('obvious', '')}", **{"in": c})
                for code, n in world.regions[c].locations().items()]
        for n in world.regions[c].files.get("Connections", []):
            to = str(n.props.get("to", "")).split(".")[0]
            if to in names and to not in here:
                out.append(f"  way {quoted(n.args[0])} out={quoted(to)}")
    told = {x for c in here if world.regions[c].rating.upper() == "WILD" for x in world.regions[c].locations()}
    out += [line("place", c, world.regions[c.split(".")[0]].locations()[c].props["name"], **{"in": c.split(".")[0]})     # a place of a settled region that the country turns on
            for kind, c in more if kind == "place" and c not in told]
    out += [f"  {said(n)}" for n in own.children if n.name in ("must", "wish", "way")] if own else []
    return "\n".join([*out, "}"]) + "\n"


def stood(m: dict, code: str, to: str) -> tuple[float, float] | None:
    """Where in the world a map has its way from a place to another map's, in feet east and north."""
    e = next((e for e in m["exits"] if e["from"] == code and e["to"] == to), None)
    if e is None or "at" not in m:
        return None
    per = m["scale"]["per"]
    return round(m["at"][0] + e["at"][0] * per, 1), round(m["at"][1] - e["at"][1] * per, 1)


def settle(region, m: dict) -> None:
    """Writes each place's size and middle, as an approved map draws them, into the region's Dressing. A map that says
    nothing of where it lies is hung from its first way off it, whose place stays where it stood, or stands with its middle at the
    region's own point where the tables place none."""
    import space
    path, per, boxes = region.dir / "Dressing.md", m["scale"]["per"], {p["code"]: p["box"] for p in m["places"]}
    middle = {c: ((x + x2) / 2 * per, (y + y2) / 2 * per) for c, (x, y, x2, y2) in boxes.items()}
    if "at" in m:
        east, north = m["at"][:2]
    else:
        stood_at = {str(n.args[0]): space.point_of(n.props["xyz"]) for n in region.files.get("Dressing", []) if "xyz" in n.props}
        code = next((e["from"] for e in m["exits"] if e["from"] in stood_at), None)
        if code:
            east, north = stood_at[code][0] - middle[code][0], stood_at[code][1] + middle[code][1]
        else:
            wide, deep = ([v[i] for v in middle.values()] for i in (0, 1))
            east, north = -(min(wide) + max(wide)) / 2, (min(deep) + max(deep)) / 2
    text = path.read_text(encoding="utf-8")
    for code, (x, y, x2, y2) in boxes.items():
        at = f'"{east + middle[code][0]:.0f},{north - middle[code][1]:.0f},0"'
        said = (("width", round((x2 - x) * per)), ("length", round((y2 - y) * per)), ("xyz", at))
        if (line := re.search(rf"^Dressing {re.escape(code)} .*$", text, re.M)):
            new = line[0]
            for k, v in said:
                new = with_prop(new, k, str(v))
            text = text.replace(line[0], new)
    path.write_text(text, encoding="utf-8")


PLACED = ("xyz", "bearing", "distance", "against", "at")     # what says where a location stands


def rewrite(path: Path, change) -> None:
    """Changes a table line by line, by the line and its words."""
    if path.exists():
        path.write_text("\n".join(change(line, line.split(" ")) for line in path.read_text(encoding="utf-8").split("\n")), encoding="utf-8")


def with_prop(line: str, key: str, value: str) -> str:
    """A KDL entry line with `key` set to `value`, in place or, where it is new, last."""
    if re.search(rf"\b{key}=(\"[^\"]*\"|\S+)", line):
        return re.sub(rf"\b{key}=(\"[^\"]*\"|\S+)", f"{key}={value}", line, count=1)
    return line.rstrip() + f" {key}={value}"


def without(line: str, *keys: str) -> str:
    """A KDL entry line with each of `keys` taken off."""
    for k in keys:
        line = re.sub(rf"\s+{k}=(\"[^\"]*\"|\S+)", "", line)
    return line


def settle_town(region, m: dict) -> None:
    """Drops from the tables what an approved map of a settlement says in their place: where its places stand, the way and
    the distance between two of them. Its blocks move so that the first way off
    the map stays where it was, and at the height most of its places had."""
    import space
    places = {p["code"]: p for p in m["places"]}
    codes, hung = set(places), next((e["from"] for e in m["exits"] if e["from"]), m["places"][0]["code"])
    was, now = ({c: at(c) for c in codes} for at in (lambda c: space.settled().within(space.settled().things[c]), lambda c: middled(m, places[c])))
    floors = [was[c][2] - now[c][2] for c in codes if was[c][2] is not None]
    rewrite(region.dir / "Locations.md", lambda s, w: without(s, *PLACED) if w[0] == "Location" and w[1] in codes else s)
    rewrite(region.dir / "Connections.md", lambda s, w: without(s, "bearing", "distance") if w[0] in ("Connection", "Way") and w[1] in codes
            and (to := re.search(r' to="([^"]+)"', s)) and to[1] in codes else s)
    blocks = {str(n.args[0]) for n in region.files.get("Blocks", []) if n.name == "Block" and codes & set(codes_of(n))}
    if None not in was[hung][:2]:
        xyz = f'"{was[hung][0] - now[hung][0]:.0f},{was[hung][1] - now[hung][1]:.0f},{max(set(floors), key=floors.count) if floors else 0:.0f}"'
        rewrite(region.dir / "Blocks.md", lambda s, w: with_prop(s, "xyz", xyz) if w[0] == "Block" and w[1] in blocks else s)


def settle_sheet(m: dict) -> None:
    """Drops from the tables what an approved outdoor map says in their place - where its wild regions' places and stops
    stand, the way and the distance between two of them, each region's outline and heights - and moves each dungeon along with
    the place it opens from. A region new to the sheet takes the place of its code there as its way in, in Sheets.md."""
    import maps
    import space
    world, places = maps.world_for(tables.SETTING), {p["code"]: p for p in m["places"]}
    path = tables.SETTING / "Sheets.md"
    rows = {d["Region"]: dict(zip("xy", map(float, d["Way in"].split(",")))) for d in (maps.sc.read_tables(path)[0].dicts() if path.exists() else ()) if d["Sheet"] == m["id"]}
    if new := [c for c in world.regions if c in places and c not in rows]:
        text = path.read_text(encoding="utf-8").rstrip("\n") if path.exists() else f"Sheets of {m['name']}\n\n| Name | Sheet | Region | Way in |\n|---|---|---|---|"
        path.write_text("\n".join([text, *(f"| {m['id']} {c} | {m['id']} | {c} | {places[c]['at'][0]:g},{places[c]['at'][1]:g} |" for c in new)]) + "\n", encoding="utf-8")
    moved: dict[str, tuple[float, float, float]] = {}
    for code, region in world.regions.items():
        if code not in places or code not in rows:
            continue
        for loc, n in region.locations().items():
            if loc in places and (o := space.offset(region, n)) is not None:
                x, y = places[loc]["at"]
                ways = [(c, w) for c, r in world.regions.items() if r.rating.upper() == "DANGEROUS"
                        for w in r.files.get("Connections", []) if str(w.props.get("to")) == loc]
                stood_at = space.settled().within(space.settled().things[loc])[2]
                by = ((x - rows[code]["x"]) * square(m) - o[0], (rows[code]["y"] - y) * square(m) - o[1],     # a way that climbs keeps its climb
                      places[loc]["high"] - stood_at if stood_at is not None and any(w.props.get("climb") for _, w in ways) else 0.0)
                far = [c for c, _ in ways]
                while far:                                  # and all that is reached through it
                    if (c := far.pop()) not in moved:
                        moved[c] = by
                        far += [t for n2 in world.regions[c].files.get("Connections", [])
                                if (t := str(n2.props.get("to", "")).split(".")[0]) in world.regions and t not in places]
    for code, region in world.regions.items():
        if code not in places:
            continue
        if region.rating.upper() == "WILD":
            if set(region.locations()) <= set(places):      # no block of its own is drawn beside the sheet
                (region.dir / "Blocks.md").unlink(missing_ok=True)
            rewrite(region.dir / "Locations.md", lambda s, w: without(s, *PLACED) if w[0] == "Location" and w[1] in places else s)
            kept, seen = {}, set()                          # a stop is where it leads, and a route's first is the route's own place
            for n in region.files.get("Stops", []):
                there = region.locations().get(str(n.props.get("to"))) if str(n.props.get("to")) in places else None
                if "bearing" in n.props and "to" not in n.props or there is not None and {"bearing", "xyz"} & set(n.props) and (
                        (o := space.offset(region, n)) and (t := space.offset(region, there)) and math.dist(o[:2], t[:2]) > square(m)):
                    kept[n.line] = None                    # a spot along its route, or where a path leaves it: it stays as it is
                elif str(n.props.get("to")) not in places and ("to" in n.props or str(n.args[0]) in seen) and (o := space.offset(region, n)):
                    kept[n.line] = f'"{o[0]:.0f},{o[1]:.0f}"'
                seen.add(str(n.args[0]))
            lines = iter(range(1, 10 ** 6))
            def stop_line(s: str, w: list[str]) -> str:
                i = next(lines)
                if w[0] != "Stop" or i in kept and kept[i] is None:
                    return s
                s = without(s.replace(' at="way in"', ""), "xyz", "bearing", "distance", "against")
                return with_prop(s, "xyz", kept[i]) if i in kept else s
            rewrite(region.dir / "Stops.md", stop_line)
        rewrite(region.dir / "Connections.md", lambda s, w: without(s, "bearing", "distance") if w[0] in ("Connection", "Way") and w[1] in places
                and (to := re.search(r' to="([^"]+)"', s)) and to[1] in places else s)

    def region_line(s: str, w: list[str]) -> str:
        if w[0] != "Region":
            return s
        s = without(s, "outline", "elevation") if w[1] in places else s
        if w[1] in moved and (xyz := re.search(r' xyz="([^"]+)"', s)):
            s = with_prop(s, "xyz", '"' + ",".join(f"{float(v) + by:.0f}" for v, by in zip(xyz[1].split(","), moved[w[1]])) + '"')
        return s
    rewrite(tables.GAZETTEER, region_line)


def block_of(bid: str):
    """The region and the block a map is of. A region's code stands for its blocks on one map together."""
    import maps
    for region in maps.world_for(tables.SETTING).regions.values():
        own = maps.blocks_of(region)
        blocks = ({region.code: maps.together(region.code, own.values())} if own else {}) | own | maps.drawn_blocks(region)
        if bid in blocks:
            return region, blocks[bid]
    raise SystemExit(f"no block or floor is {bid}")


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in ("brief", "approve"):
        print(__doc__, file=sys.stderr)
        return 2
    if sys.argv[1] == "brief":
        import maps
        if sys.argv[2] in tables.Brief(tables.Schema()).sheets:
            print(country(sys.argv[2]), end="")
            return 0
        region, block = block_of(sys.argv[2])
        print(brief(region, sys.argv[2], block, maps.sc.parse_regions_gazetteer()[region.code]["name"]), end="")
        return 0
    file = Path(sys.argv[2])
    m = held(file)
    land = m["kind"] == "terrain"
    region, block = (None, None) if land else block_of(m["id"])
    if wrong := missed(country(m["id"]), file) if land else unmet(region, block, file):
        print("\n".join(wrong), file=sys.stderr)
        return 1
    kind = f'"kind": "{m["kind"]}",'
    text = file.read_text(encoding="utf-8").replace(kind, f'{kind}\n "approved": "{datetime.date.today().isoformat()}",', 1)
    settle_sheet(m) if land else settle_town(region, m) if m["kind"] == "town" else settle(region, m)     # from the tables as they stand without it
    (tables.SETTING / "maps" / f"{m['id']}.json").write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
