#!/usr/bin/env python3
"""The setting's maps, each drawn from its finished file (`tools/mapfile.py`) as setting/Maps.md has them shown, and what the
tables say of where things stand.

  python3 tools/maps.py draw --out DIR [--fit WxH[mm|px]]

draw     Renders to SVG in DIR every sheet, showing its regions alone or every place, each WILD region's stretch of it with its
         locations, and every block or floor. Prints what is wrong with each map, and each block and sheet that has none, and exits 1
         where there is any.
"""
from __future__ import annotations

import argparse
import functools
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402,F401
import mapfile                  # noqa: E402
import site_common as sc        # noqa: E402
import space                    # noqa: E402
import tables                   # noqa: E402

FEET = {"feet": 1, "yards": 3, "miles": 5280}
BEARING_SLACK = 15              # degrees either side of a compass point


def feet(text: str) -> float:
    """A `distance` value, "200 yards", in feet."""
    n, unit = str(text).split()
    return float(n) * FEET[unit]


class Sheet:
    """A `sheet` line of Maps.md."""

    def __init__(self, name: str, node: kdl.Node):
        self.name, self.node = name, node
        self.square = feet(node.props["square"])
        w, h, unit = str(node.props["extent"]).replace(" by ", " ").split()
        self.cols, self.rows = round(float(w) * FEET[unit] / self.square), round(float(h) * FEET[unit] / self.square)
        self.codes = str(node.props["regions"]).split()


def compass(dx: float, dy: float) -> str:
    """The Compass point of a displacement on a sheet, north being up."""
    points = list(tables.Schema().setting_enums["Compass"])
    return points[round((math.degrees(math.atan2(dx, -dy)) % 360) / 22.5) % 16]


def said(ft: float) -> str:
    """A length as a `distance` value, in the unit it reads best in."""
    if ft >= 4800:
        n, unit = round(ft / 5280 * 2) / 2, "miles"
    elif ft >= 600:
        n, unit = round(ft / 3 / 10) * 10, "yards"
    else:
        n, unit = max(10, round(ft / 10) * 10), "feet"
    return f"{n:g} {unit}"


def way(world, a: str, b: str) -> tuple[str, str] | None:
    """Where the way from location a to b runs, as (Compass point, distance): as their finished map has it, the wall it
    leaves a room by and its walk to the next room, else its Connection's bearing and distance."""
    region = world.regions.get(a.split(".")[0])
    if region is None:
        return None
    if (far := mapfile.leg(a, b)):
        return far
    if (w := walks(region.code).get((a, b))):
        return w[0], f"{w[1]} feet"
    n = next((n for n in region.files.get("Connections", []) if n.args and str(n.args[0]) == a
              and str(n.props.get("to")) == b and "bearing" in n.props and "distance" in n.props), None)
    return (str(n.props["bearing"]), str(n.props["distance"])) if n else None


def way_said(world, a: str, b: str) -> tuple[str | None, list[str]]:
    """Where the way from location a to b leaves a's room, as the referee reads it out, and what follows it: a
    walk to the next room of its map, else its Connection's bearing and distance."""
    code = a.split(".")[0]
    if code in world.regions and (w := walks(code).get((a, b))):
        return w[2], [f"{w[1]} feet"]
    return stairs(code).get((a, b)) if code in world.regions else None, list(way(world, a, b) or ())


def dungeons(code: str, setting: Path) -> list[Path]:
    """The finished maps of a DANGEROUS region."""
    region = world_for(setting).regions[code]
    return [f for bid in drawn_blocks(region) if (f := mapfile.file_of(bid, setting))] if region.rating.upper() == "DANGEROUS" else []


@functools.cache
def walks(code: str, setting: Path = tables.SETTING) -> dict[tuple[str, str], tuple[str, int, str]]:
    """Each way between two rooms of a region's maps, as `mapfile.walks` gives them."""
    return {k: v for f in dungeons(code, setting) for k, v in mapfile.walks(f).items()}


@functools.cache
def stairs(code: str, setting: Path = tables.SETTING) -> dict[tuple[str, str], str]:
    """Each stair off a region's maps, as `mapfile.stairs` gives them."""
    return {k: v for f in dungeons(code, setting) for k, v in mapfile.stairs(f).items()}


# -- blocks ---------------------------------------------------------------------

def blocks_of(region) -> dict[str, kdl.Node]:
    return {str(n.args[0]): n for n in region.files.get("Blocks", []) if n.args and n.name == "Block"}


def together(name: str, blocks) -> kdl.Node:
    """Several blocks as one Block, of the locations they hold between them."""
    node = kdl.Node("Block", min(b.line for b in blocks))
    node.args, node.props = [name], {"name": "", "locations": ", ".join(str(b.props["locations"]) for b in blocks)}
    return node


def drawn_blocks(region) -> dict[str, kdl.Node]:
    """The maps a region has or is owed, each as a Block of the locations it holds: a map named for the region where one holds all
    its blocks; a DANGEROUS region's blocks of one floor together, unless one has a map of its own; else each block."""
    blocks = blocks_of(region)
    if len(blocks) > 1 and (whole := mapfile.file_of(region.code)) and {c for b in blocks.values() for c in mapfile.codes_of(b)} <= {p["code"] for p in mapfile.held(whole)["places"]}:
        return {region.code: together(region.code, blocks.values())}
    if region.rating.upper() != "DANGEROUS":
        return blocks
    floors: dict = {}
    for bid, b in blocks.items():
        z = (space.point_of(b.props.get("xyz")) or [0.0, 0.0, 0.0])[2] or 0.0
        floors.setdefault(bid if mapfile.file_of(bid) else z, {})[bid] = b
    out, several = {}, sum(len(f) > 1 for f in floors.values()) > 1
    for i, floor in enumerate(floors.values(), 1):
        out |= floor if len(floor) < 2 else {(name := f"{region.code}-{i}" if several else region.code): together(name, floor.values())}
    return out


MYSTERY_MARK = {"Altar": "altar", "Statue": "statue", "Fountain": "fountain", "Throne": "throne"}   # a type with none draws none
LAYOUT_MARK = {"altar": "altar", "statue": "statue", "fountain": "fountain", "throne": "throne", "bier": "coffin",
               "coffin": "coffin", "sarcophag": "coffin", "tomb": "coffin"}   # a thing a Dressing names, by its mark
HAZARD_MARK = {"Pit": "pit", "Water": "pool", "Fire/Lava": "fire", "Broken/Weak Floor": "rubble", "Ravine/Climb": "pit",
               **dict.fromkeys(("Mechanical", "Spike", "Dart", "Hammer", "Gas", "Runes", "Field", "Attack"), "trap")}
CONTAINER_MARK = {"coffin": "coffin", "sarcophag": "coffin", "tomb": "coffin", "barrel": "barrel", "crate": "crate",
                  "bones": "bones", "skull": "bones"}   # a word in a Reward's container, else a chest
ROUND = ("round", "oval", "cave", "organic")     # a room with no straight walls, so no wall ends
CORNERED = ("rect", "hall")


def place_said(at: str | None, against: str | None, shape: str = "rect") -> str:
    """A stated place in a room, as the referee reads it out."""
    if against and at:
        return f"against the {at} end of the {against} wall"
    if against:
        return f"in the {against} corner" if "-" in against and shape in CORNERED else f"against the {against} wall"
    return "in the centre of the room" if at == "centre" else f"in the {at} part of the room"


def place_fault(at: str | None, against: str | None, shape: str = "rect") -> str | None:
    """Why a stated place has no single spelling, or None: with `against`, `at` is a point along that wall, and a
    corner or a curved room has no ends."""
    if not (at and against):
        return None
    if "-" in against or shape in ROUND:
        what = "corner" if "-" in against and shape in CORNERED else "wall"
        return f"the {against} {what} of {'an' if shape[0] in 'aeiou' else 'a'} {shape} room has no ends: state `against` alone"
    ends = ("west", "east") if against in ("north", "south") else ("north", "south")
    return None if at in ends else f"the {against} wall's ends are {' and '.join(ends)}"


def held(region) -> dict[str, list[kdl.Node]]:
    """Each location's Mysteries, Hazards and Rewards, as its tables give them."""
    out: dict[str, list[kdl.Node]] = {}
    for n in region.files.get("Challenges", []) + region.files.get("Rewards", []):
        if n.args and n.name in ("Mystery", "Hazard", "Reward"):
            out.setdefault(str(n.args[0]), []).append(n)
    return out


def mark_of(n: kdl.Node, layout: str = "") -> str | None:
    """The symbol of a Mystery, Hazard or Reward. A Mystery whose type its room's Dressing never names is drawn as
    the first thing that Dressing does name which has a mark: a Throne mystery on a bier is a bier."""
    if n.name == "Mystery":
        kind = str(n.props.get("type"))
        named = [(layout.find(w), v) for w, v in LAYOUT_MARK.items() if w in layout]
        return MYSTERY_MARK.get(kind) if kind.lower() in layout or not named else min(named)[1]
    if n.name == "Hazard":
        return HAZARD_MARK.get(str(n.props.get("type")))
    words = str(n.props.get("container", "")).lower()
    return next((v for k, v in CONTAINER_MARK.items() if k in words), "chest")


@functools.cache
def world_for(setting: Path) -> tables.Setting:
    gazetteer = sc.parse_regions_gazetteer()
    return tables.Setting({c: g["rating"] for c, g in gazetteer.items()})


# -- renders --------------------------------------------------------------------

SITE_FIT = "720x560px"
BLOCK_FIT = "880x680px"         # a block's map on the site: the page's width, room for its codes and its legend
PDF_FIT = "110x150mm"


def own_ids(svg: str, prefix: str) -> str:
    """The svg with its ids made its own, so several can share one page."""
    ids = set(re.findall(r'\bid="([^"]+)"', svg))
    for i in ids:
        svg = svg.replace(f'id="{i}"', f'id="{prefix}-{i}"').replace(f"url(#{i})", f"url(#{prefix}-{i})") \
                 .replace(f'href="#{i}"', f'href="#{prefix}-{i}"')
    return svg


def shown(svg: str, name: str, label: str = "") -> str:
    """A drawing with ids of its own, and what a screen reader calls it."""
    svg = own_ids(svg, re.sub(r"[^\w-]", "-", name))
    return svg.replace("<svg ", f'<svg role="img" aria-label="{label}" ', 1) if label else svg


def look(kind: str) -> dict[str, str]:
    """What Maps.md's `look` line says of how every map of a kind is drawn - dungeon,
    settlement or terrain - and nothing for a key it leaves out."""
    return tables.Maps(tables.maps_file()).looks.get(kind, {})


def show(key: str) -> str:
    """What Maps.md's `show` line says of the maps the site and PDF hold, or its default."""
    return tables.Maps(tables.maps_file()).show[key]


def home_of(code: str) -> Sheet | None:
    """The finest sheet that lists a region."""
    return min((s for n, node in tables.Brief(tables.Schema()).sheets.items() if code in (s := Sheet(n, node)).codes), key=lambda s: s.square, default=None)


def sheet_rows(setting: Path = tables.SETTING) -> dict[str, dict]:
    """Per region on a finished sheet, its row of Sheets.md: its way in there and its border's corners, in squares, where it has one."""
    path, on, out = setting / "Sheets.md", mapfile.lands(setting), {}
    for d in sc.read_tables(path)[0].dicts() if path.exists() else ():
        code, sheet = d["Region"], d["Sheet"]
        if code in on and on[code][1]["id"] == sheet:
            x, y = (float(v) for v in d["Way in"].split(","))
            area = mapfile.border(code, setting)
            out[code] = {"sheet": sheet, "x": x, "y": y, **({"area": area} if area else {})}
    return out


def within(poly: list[tuple[float, float]], x: float, y: float) -> bool:
    """Whether a point lies inside a polygon."""
    edges = zip(poly, poly[1:] + poly[:1])
    return bool(sum((y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1) for (x1, y1), (x2, y2) in edges) % 2)


def shown_sheets(setting: Path = tables.SETTING) -> list[Path]:
    """The sheets the site and PDF show whole."""
    return [] if show("sheets") == "none" else sorted({f for f, _, _ in mapfile.lands(setting).values()}, key=lambda f: f.name)


def shown_wild(region) -> bool:
    """Whether a region has a map of its own cut from its sheet."""
    return region.rating.upper() == "WILD" and show("wild") == "yes"


def section_svg(setting: Path = tables.SETTING) -> str | None:
    """The setting from the side (`space.section`), where Maps.md shows its elevation."""
    if show("elevation") == "no":
        return None
    world = world_for(setting)
    return space.section(space.Space(world, tables.Brief(world.schema))) or None


def sheet_svg(name: str, fit: str = SITE_FIT, setting: Path = tables.SETTING) -> str:
    """A sheet whole, showing its regions alone or, where Maps.md shows sheets=locations, every place."""
    return shown(mapfile.draw(mapfile.file_of(name, setting), fit, *([] if show("sheets") == "locations" else ["--regions"])), f"Sheet {name}", f"Sheet {name}")


def region_svg(code: str, fit: str = SITE_FIT, setting: Path = tables.SETTING) -> str | None:
    """A region's map: the stretch of its sheet its border holds, or its places where it has none, with its locations keyed."""
    if code not in (on := mapfile.lands(setting)):
        return None
    file, m, _ = on[code]
    scale = tables.Maps(tables.maps_file()).scale["region"]
    finer = ["--square", f"{feet(scale) / mapfile.square(m):g}"] if scale != "sheet" else []
    return shown(mapfile.draw(file, fit, "--part", code if mapfile.border(code, setting) else ",".join(c for c in on if c.split(".")[0] == code), *finer), f"Map of region {code}", f"Map of region {code}")


def block_svg(bid: str, fit: str = BLOCK_FIT, setting: Path = tables.SETTING) -> str | None:
    """A block's or floor's map."""
    done = mapfile.file_of(bid, setting)
    return shown(mapfile.draw(done, fit), f"Map of {bid}", f"Map of {bid}") if done else None


def wrong(world: tables.Setting, brief: tables.Brief) -> list[tuple[str, Path, str]]:
    """What is wrong with each finished map, and each map still to be designed, as (level, file, message)."""
    out = []
    for name in brief.sheets:
        done = mapfile.file_of(name)
        out += [("error", done, p) for p in mapfile.amiss(name, done)] if done else [
            ("warning", tables.SETTING / "maps" / f"{name}.json", "missing - not designed yet, owed to step 3f")]
    for region in world.regions.values():
        for bid, block in drawn_blocks(region).items():
            done = mapfile.file_of(bid)
            out += [("error", done, p) for p in mapfile.problems(region, block, done)] if done else [
                ("warning", region.dir / "Blocks.md", f"{bid} has no finished map - owed to step 4a")]
    return out


def draw(out: Path, fit: str | None) -> int:
    world = world_for(tables.SETTING)
    out.mkdir(parents=True, exist_ok=True)
    put = lambda name, svg: svg and (out / name).write_text(svg)
    for f in shown_sheets():
        put(f"{f.stem}.svg", sheet_svg(f.stem, fit or SITE_FIT))
    for code, region in world.regions.items():
        if shown_wild(region):
            put(f"{code}.svg", region_svg(code, fit or BLOCK_FIT))
        for bid in drawn_blocks(region):
            put(f"{bid}.svg", block_svg(bid, fit or BLOCK_FIT))
    put("section.svg", section_svg())
    said = wrong(world, tables.Brief(world.schema))
    for _, file, p in said:
        print(f"{file.name}: {p}")
    return 1 if said else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["draw"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--fit", help=f"default {SITE_FIT} a sheet, {BLOCK_FIT} a block")
    a = ap.parse_args()
    return draw(a.out, a.fit)


if __name__ == "__main__":
    sys.exit(main())
