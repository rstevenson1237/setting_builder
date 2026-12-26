"""The finished maps, `setting/maps/[Map].json`: each designed in OSR VTT to what the setting asks of it, and handed back.

`tools/osr-map.mjs` draws one and reads it in words; it is built by OSR VTT (`npm run build:map` there) and never edited here.
A block or a floor with such a file is shown from it; any other is drawn from the tables.

    python3 tools/mapfile.py brief HB                          what a map must provide, for whoever designs it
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

import atlas
import kdl
import tables

DISPLAY = Path(__file__).resolve().parent / "osr-map.mjs"
OPENING = {"Open", "Archway", "Broken", "Crude", "Ladder", "Rope", "Chute", "Lift"}     # a way of these has no door to shut
SHUT = {"door", "double", "locked", "barred", "portcullis"}


def file_of(bid: str, setting: Path = tables.SETTING) -> Path | None:
    """A block's or floor's finished map, where it has one."""
    file = setting / "maps" / f"{bid}.json"
    return file if file.exists() else None


def mapped(region, setting: Path = tables.SETTING) -> set[str]:
    """The locations of a region that its finished designed maps hold: no design of their blocks is written."""
    codes = [region.code, *(str(n.args[0]) for n in region.files.get("Blocks", []) if n.name == "Block" and n.args)]
    done = [m for c in codes if (f := file_of(c, setting)) and not (m := held(f)).get("carried")]
    return {p["code"] for m in done for p in m["places"]}


@functools.cache
def held(file: Path) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


def ask(command: str, file: Path, *flags):
    """What the display answers of a map file, kept under .maps-cache by the file and the display as they stand."""
    told = "\0".join([hashlib.sha256(DISPLAY.read_bytes()).hexdigest(), command, file.read_text(encoding="utf-8"), *map(str, flags)])
    kept = atlas.CACHE / hashlib.sha256(told.encode()).hexdigest()
    if not kept.exists():
        try:
            done = subprocess.run(["node", DISPLAY, command, file, "--json", *map(str, flags)], capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            raise atlas.Unanswered("the maps need node, 22.18 or later") from None
        if not done.stdout:
            raise atlas.Unanswered(done.stderr.strip())
        atlas.CACHE.mkdir(exist_ok=True)
        kept.write_text(done.stdout, encoding="utf-8")
    return json.loads(kept.read_text(encoding="utf-8"))


def draw(file: Path, fit: str) -> str:
    return ask("draw", file, "--fit", fit)["svg"]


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


def problems(region, block, file: Path) -> list[str]:
    """What is wrong with a finished map: what its own check finds, then its places, ways and doors held to the tables'."""
    m, codes = held(file), {c.strip() for c in str(block.props["locations"]).split(",")}
    if not m.get("carried"):                               # its brief holds the tables' places, ways and doors
        return unmet(region, block, file) + ([] if m.get("approved") else ["nobody has approved it"])
    out = ask("check", file)
    drawn = {p["code"] for p in m["places"]}
    out += [f"{c} is not on it" for c in sorted(codes - drawn)] + [f"it shows {c}, which is not one of its locations" for c in sorted(drawn - codes)]
    doors: dict[tuple[str, str], list] = {}
    for w in m["ways"]:
        if w["b"]:
            doors.setdefault((w["a"], w["b"]), []).append(w["doors"][0])
            doors.setdefault((w["b"], w["a"]), []).append(w["doors"][-1])
    told = {(str(n.args[0]), str(n.props.get("to"))): n for n in region.files.get("Connections", []) if n.args}
    leaves = {e["from"] for e in m["exits"]} | {w["a"] for w in m["ways"] if not w["b"]}
    for (a, b), n in told.items():
        if a not in drawn:
            continue
        if b not in codes:
            out += [] if a in leaves else [f"{a} leads to {b}, but no way on the map leaves it there"]
        elif (a, b) not in doors:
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
    text = brief(region, held(file)["id"], block, maps.sc.parse_regions_gazetteer()[region.code]["name"])
    kept = atlas.CACHE / f"{hashlib.sha256(text.encode()).hexdigest()}.kdl"
    atlas.CACHE.mkdir(exist_ok=True)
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


def brief(region, bid: str, block, name: str, setting: Path = tables.SETTING) -> str:
    """What a block's or floor's map must provide."""
    import maps
    by_hand = setting / "maps" / f"{bid}.kdl"
    own = next((n for n in kdl.parse(by_hand.read_text(encoding="utf-8")) if n.name == "map"), None) if by_hand.exists() else None
    extra = {str(n.args[0]): n.props for n in own.children if n.name == "place"} if own else {}
    codes = [c.strip() for c in str(block.props["locations"]).split(",")]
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


def country(sheet: str, setting: Path = tables.SETTING) -> str:
    """What a sheet's map must provide: its regions, how they join, and the places of its wild ones."""
    import maps
    world, names = maps.world_for(setting), maps.sc.parse_regions_gazetteer()
    here = [code for code, row in maps.sheet_rows(setting).items() if row["sheet"] == sheet]
    page = maps.Sheet(sheet, tables.Brief(tables.Schema()).sheets[sheet])
    own = next((n for n in kdl.parse((setting / "maps" / f"{sheet}.kdl").read_text(encoding="utf-8")) if n.name == "map"), None) \
        if (setting / "maps" / f"{sheet}.kdl").exists() else None
    more = {(n.name, str(n.args[0])): n for n in own.children if n.name in ("region", "place")} if own else {}

    def line(kind: str, code: str, seen: str, **props) -> str:
        n = more.get((kind, code))
        told = "".join(f" {k}={quoted(v)}" for k, v in {**props, **(n.props if n else {})}.items())
        return f"  {kind} {quoted(code)} {quoted(seen)}{told}" + (" { " + "; ".join(map(said, n.children)) + " }" if n and n.children else "")

    title = (setting / "region" / "Regions.md").read_text(encoding="utf-8").split("\n", 1)[0].split(" of ", 1)[1]
    out = [f"map {quoted(sheet)} kind=terrain name={quoted(title)} square={quoted(page.node.props['square'])} land={quoted(f'{page.cols}x{page.rows}')} {{"]
    out += [f"  {said(n)}" for n in own.children if n.name == "why"] if own else []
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
    nothing of where it lies is hung from its first way off it, whose place stays where it stood."""
    import dungeon
    import space
    path, per, boxes = region.dir / "Dressing.md", m["scale"]["per"], {p["code"]: p["box"] for p in m["places"]}
    middle = {c: ((x + x2) / 2 * per, (y + y2) / 2 * per) for c, (x, y, x2, y2) in boxes.items()}
    if "at" in m:
        east, north = m["at"][:2]
    else:
        code = m["exits"][0]["from"]
        old = next(space.point_of(n.props["xyz"]) for n in region.files["Dressing"] if str(n.args[0]) == code)
        east, north = old[0] - middle[code][0], old[1] + middle[code][1]
    text = path.read_text(encoding="utf-8")
    for code, (x, y, x2, y2) in boxes.items():
        at = f'"{east + middle[code][0]:.0f},{north - middle[code][1]:.0f},0"'
        said = (("width", round((x2 - x) * per)), ("length", round((y2 - y) * per)), ("xyz", at))
        if (line := re.search(rf"^Dressing {re.escape(code)} .*$", text, re.M)):
            new = line[0]
            for k, v in said:
                new = dungeon.with_prop(new, k, str(v))
            text = text.replace(line[0], new)
    path.write_text(text, encoding="utf-8")


def block_of(bid: str):
    """The region and the block a dungeon's map is of."""
    import maps
    for region in maps.world_for(tables.SETTING).regions.values():
        if region.rating.upper() == "DANGEROUS" and (block := maps.drawn_blocks(region).get(bid)) is not None:
            return region, block
    raise SystemExit(f"no dungeon block or floor is {bid}")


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
    region, block = block_of(m["id"])
    if wrong := unmet(region, block, file):
        print("\n".join(wrong), file=sys.stderr)
        return 1
    kind = '"kind": "dungeon",'
    text = file.read_text(encoding="utf-8").replace(kind, f'{kind}\n "approved": "{datetime.date.today().isoformat()}",', 1)
    (tables.SETTING / "maps" / f"{m['id']}.json").write_text(text, encoding="utf-8")
    settle(region, m)
    return 0


if __name__ == "__main__":
    sys.exit(main())
