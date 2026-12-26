"""The finished maps, `setting/maps/[Map].json`: each designed in OSR VTT to what the setting asks of it, and handed back.

`tools/osr-map.mjs` draws one and reads it in words; it is built by OSR VTT (`npm run build:map` there) and never edited here.
A block or a floor with such a file is shown from it; any other is drawn from the tables.

    python3 tools/mapfile.py brief HB                          what a map must provide, for whoever designs it
    python3 tools/mapfile.py approve HB.json                   takes a map the user approved into setting/maps, once it meets its brief
    node tools/osr-map.mjs read setting/maps/HB.json HB.4      what a visitor finds at a place, for whoever writes it

A brief is KDL. Its places, ways and scale come from the tables, and the rest from `setting/maps/[Map].kdl`, which holds what no
table says: `map ID { why "..."; must ...; wish "..." }`, and a `place CODE size=...` where a room's size matters.
"""
from __future__ import annotations

import datetime
import functools
import hashlib
import json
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
    if m.get("carried"):
        out = ask("check", file)
    else:
        out = unmet(region, block, file) + ([] if m.get("approved") else ["nobody has approved it"])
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
    if not m.get("carried"):
        out += [f"the map joins {a} and {b}, which the tables do not" for a, b in doors if a < b and (a, b) not in told and (b, a) not in told]
    return out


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


def stood(m: dict, code: str, to: str) -> tuple[float, float] | None:
    """Where in the world a map has its way from a place to another map's, in feet east and north."""
    e = next((e for e in m["exits"] if e["from"] == code and e["to"] == to), None)
    if e is None or "at" not in m:
        return None
    per = m["scale"]["per"]
    return round(m["at"][0] + e["at"][0] * per, 1), round(m["at"][1] - e["at"][1] * per, 1)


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
        region, block = block_of(sys.argv[2])
        print(brief(region, sys.argv[2], block, maps.sc.parse_regions_gazetteer()[region.code]["name"]), end="")
        return 0
    file = Path(sys.argv[2])
    m = held(file)
    if wrong := unmet(*block_of(m["id"]), file):
        print("\n".join(wrong), file=sys.stderr)
        return 1
    kind = '"kind": "dungeon",'
    text = file.read_text(encoding="utf-8").replace(kind, f'{kind}\n "approved": "{datetime.date.today().isoformat()}",', 1)
    (tables.SETTING / "maps" / f"{m['id']}.json").write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
