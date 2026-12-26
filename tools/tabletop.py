"""Each region's maps as one file a virtual tabletop opens, with its locations keyed: `tabletop/[Code].json` on the site.
https://github.com/rstevenson1237/osr-vtt reads it, in src/lib/region.ts there; a change to the format is a change to both.

A file holds `format`, `version`, `setting` (the setting's slug), `title`, `region`, `name`, `rating`, `die`, `scales`, `creatures` and `maps`. Each map holds an `id`
of its own, a `name`, its `cols` and `rows` in squares, `scale` (what a square measures, by Maps.md's
`scale` line, so that a square of the table is a square of the site's map), `keys`, and its ground as one of
- `map`: a finished map file (`tools/mapfile.py`), which has its own scale and size, so its map states no `cols`, `rows` or `scale`;
- `dungeon`: the dungeon module's map file, for a DANGEROUS block with no finished map, in cells of its own `scale`;
- `hexes`: for a region's stretch of its sheet drawn in hexes, each by its axial `q,r` (flat top) with its terrain, an id of osr-vtt's
  `content/terrain.kdl`, with `rivers`, `roads` and the region's `border` as lists of points. It has no `cols` or `rows`: a square is a
  hex, and `x`, `y` run from the middle of hex 0,0 in lengths of a hex's side;
- `picture`: an SVG of the whole map with no label, mark, legend or grid on it, for any other.
A key holds a `code`, a `name`, a `note` (its write-up), its place `x`, `y` in squares, and `to`: each map or location
beyond its own map that it leads to. A key where creatures are met has them in `creatures`, each a `name` and a `count`
(a number, or a range such as 3-6).
A file's `scales` are what a map drawn on the table starts from: a `square`, and a `hex` where the setting's sheets are in hexes.
A file's `rows` are the d6 table its rating rolls (Events, Encounter or Danger) by number, and `weather` and `distance` the Playbook's.
Its `creatures` are all the setting has: a `name`, its `ad` and `ma`, `special`, `numbers`, a `note`, and `named` for a Named Creature.
"""
from __future__ import annotations

import json
import math
import re

import atlas
import mapfile
import maps
import site_common as sc
import space
import tables

FORMAT, VERSION = "setting-tabletop", 3
MOST_PIXELS = 4000              # along a picture's longer side
SHEET_PIXELS = 60               # to a sheet's square
UNIT = {"ft": "feet", "yd": "yards", "mi": "miles"}


def note(loc: sc.Location) -> str:
    """A location's write-up below its name, each line a paragraph."""
    path = sc.SETTING / "region" / loc.region / f"{loc.num}.md"
    body = [line for line in path.read_text(encoding="utf-8").splitlines()[1:] if line.strip()]
    return "\n\n".join([f"{f'({loc.weight}) ' if loc.weight else ''}*{loc.tags}*", *body])


def fields(entry: sc.Entry) -> dict[str, str]:
    return {k: v.strip() for k, v in entry.fields if v.strip().lower() not in ("", "none")}


def creatures(setting: sc.Setting) -> list[dict]:
    """The setting's Bestiary and its Named Creatures, as a table sheet holds them."""
    out = []
    for table, told in (("Bestiary", ()), ("Named Creatures", ("Reacts", "Wants", "Asks", "Knows"))):
        for e in (t.entries if (t := setting.table(table)) else []):
            f = fields(e)
            out.append({"name": e.title, "ad": f["AD"], "ma": int(f.get("MA", 1)), "special": f.get("Special", ""), "numbers": f.get("Numbers", "1"),
                        "note": "\n\n".join([f"*{f['Type']}*", f["Description"], *(f"**{k}:** {f[k]}" for k in told if k in f)]),
                        **({"named": True} if told else {})})
    return out


def met(setting: sc.Setting, loc: sc.Location) -> list[dict]:
    """The creatures a location's write-up cites with a count, and each Named Creature that appears there."""
    known, out = setting.entry_titles("Bestiary"), []
    for m in sc.BESTIARY_CITE_RE.finditer(note(loc)):
        count, name = m.group(1).rsplit(",", 1)[-1].strip(), m.group(2).strip()
        if name in known and re.fullmatch(r"\d+(-\d+)?", count):
            out.append({"name": name, "count": count})
    named = setting.table("Named Creatures")
    return out + [{"name": e.title, "count": "1"} for e in (named.entries if named else [])
                  if loc.code in re.split(r"[,\s]+", fields(e).get("Appears at", ""))]


def key(loc: sc.Location, at: tuple[float, float], here: set[str]) -> dict:
    return {"code": loc.code, "name": loc.name, "note": note(loc), "x": round(at[0], 2), "y": round(at[1], 2),
            "to": [code for _, code, _ in loc.exits if code not in here]}


def centre(shape: dict) -> tuple[float, float]:
    """The middle of a room, building or area."""
    if points := shape.get("points"):
        xs, ys = points[::2], points[1::2]
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    return shape["x"] + shape["w"] / 2, shape["y"] + shape["h"] / 2


def spots(region: sc.Region, held: list[str], m: dict) -> dict[str, tuple[float, float]]:
    """Where each location a block holds stands on its map: where the map names it, and one it leaves out (a secret)
    from a location it leads to, by their places in the block."""
    shapes = [s for k in ("rooms", "buildings", "areas", "roads") for s in m.get(k, []) if s.get("label") in held]
    out = {s["label"]: centre(s) for s in shapes}
    out |= {lb["text"]: (lb["x"], lb["y"]) for lb in m["overlay"].get("labels", []) if lb["text"] in held}
    nodes = maps.world_for(sc.SETTING).regions[region.code].locations()
    for code in (c for c in held if c not in out):
        by = next((to for _, to, _ in region.locations[int(code.split(".")[1])].exits if to in out), None)
        a, b = (space.point_of(nodes[c].props.get("xyz")) if c else None for c in (code, by))
        if a and b:
            out[code] = tuple(min(max(v, 0.5), most - 0.5) for v, most in
                              ((out[by][0] + (a[0] - b[0]) / m["scale"]["perCell"], m["cols"]),
                               (out[by][1] - (a[1] - b[1]) / m["scale"]["perCell"], m["rows"])))
    return out


def picture(kind: str, file, pixels: int, *extra) -> str:
    """A map's ground alone, each square `pixels` across."""
    return maps.shown(atlas.ask(kind, "draw", file, "--ppu", pixels, *maps.themed(kind), *extra)["svg"], file.stem)


def block_map(region: sc.Region, bid: str, block) -> dict | None:
    """A drawn block's map."""
    if done := mapfile.file_of(bid):
        m = mapfile.held(done)
        at = {p["code"]: p["at"] for p in m["places"]}
        return {"id": bid, "name": m["name"], "map": m, "keys": [key(region.locations[int(c.split(".")[1])], xy, set(at)) for c, xy in at.items()]}
    file = maps.built(region.code, bid)[0]
    if file is None:
        return None
    m = json.loads(file.read_text())
    held = [c.strip() for c in str(block.props["locations"]).split(",")]
    at, across = spots(region, held, m), m["grid"]["size"]
    engine = maps.ENGINE[region.rating.upper()]
    if engine == "dungeon":
        ground = {"dungeon": m}
    else:
        ground = {"picture": picture(engine, file, min(40, MOST_PIXELS // max(m["cols"], m["rows"])))}
    return {"id": bid, "name": str(block.props.get("name") or region.name), "cols": m["cols"] / across, "rows": m["rows"] / across,
            "scale": measure(m), **ground,
            "keys": [key(region.locations[int(c.split(".")[1])], [v / across for v in at[c]], set(held)) for c in held if c in at]}


def measure(m: dict) -> dict:
    """What a grid square or hex of a map file covers."""
    return {"per": round(m["grid"]["size"] * m["scale"]["perCell"], 3), "unit": UNIT[m["scale"]["unit"]]}


def scales() -> dict:
    """What a map drawn on the table starts from: Maps.md's dungeon scale and, where the terrain look has one, its hexes."""
    said = {"square": tables.Maps(tables.maps_file()).scale["dungeon"], "hex": maps.look("terrain").get("hexes", "no")}
    return {k: {"per": float(v.split()[0]), "unit": v.split()[1]} for k, v in said.items() if v != "no"}


def hex_ground(file, m: dict, cut) -> dict:
    """The hexes of a region's window on a sheet drawn in them, its rivers, roads and border, the measure of a hex, and what
    turns a point of the sheet into the table's."""
    _, areas, (x0, y0, w, h) = cut
    across = m["grid"]["size"]
    side = across / math.sqrt(3)                            # the sheet's hex 0,0 fits the sheet's corner; the table's is centred on 0,0
    at = lambda x, y: (round((x - side) / side, 2), round((y - across / 2) / side, 2))
    inside = lambda x, y: x0 <= x <= x0 + w and y0 <= y <= y0 + h
    hexes = {f"{t['q']},{t['r']}": t["tile"] for t in atlas.ask("terrain", "hexes", file)["hexes"]
             if inside(side * (1 + 1.5 * t["q"]), across * (0.5 + t["r"] + t["q"] / 2))}

    def runs(pts: list) -> list:
        """The stretches of a line within the window."""
        out, run = [], []
        for a, b in zip(pts, pts[1:]):
            n = max(1, math.ceil(math.dist(a, b) * 4))
            for i in range(n + (b is pts[-1])):
                p = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                if inside(*p):
                    run.append((p, i in (0, n)))
                elif run:
                    out, run = [*out, run], []
        return [[at(*p) for i, (p, bend) in enumerate(r) if bend or i in (0, len(r) - 1)] for r in [*out, run] if len(r) > 1]

    seen = maps.facts(file)["features"]
    lines = lambda kind: [r for line in seen[kind] for r in runs(line["points"])]
    border = []
    for area in (a["area"] for a in areas.values()):
        for (ax, ay), (bx, by) in zip(area, [*area[1:], area[0]]):   # a point every hex side: the table rounds a line off between its points
            n = max(1, math.ceil(math.dist((ax, ay), (bx, by)) / side))
            border += [at(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(n)]
    border += border[:1]
    return {"at": at, "scale": measure(m),
            "ground": {"hexes": hexes, "rivers": lines("rivers"), "roads": lines("roads"), "border": border}}


def country_map(region: sc.Region, blocks: dict) -> dict | None:
    """The stretch of its sheet a SAFE or WILD region covers: its locations that stand in no drawn block, and each
    drawn block as one key leading to that block's map. None where every location stands in a block."""
    inside = {c.strip(): bid for bid, b in blocks.items() for c in str(b.props["locations"]).split(",")}
    if region.rating.upper() == "DANGEROUS" or all(loc.code in inside for loc in region.locations.values()):
        return None
    if region.code in (on := mapfile.lands()):               # the whole sheet: the table shows this region's places, and opens on it
        _, m, _ = on[region.code]
        own, scale = {loc.code for loc in region.locations.values()}, tables.Maps(tables.maps_file()).scale["region"]
        per, unit = scale.split() if scale != "sheet" else (m["scale"]["per"], m["scale"]["unit"])
        row, held = maps.sheet_rows()[region.code], maps.world_for(sc.SETTING).regions[region.code]
        def at(code: str) -> list[float]:
            if code in on:
                return on[code][2]["at"]
            east, north = maps.space.offset(held, held.locations()[code])
            return [row["x"] + east / mapfile.square(m), row["y"] - north / mapfile.square(m)]
        return {"id": region.code, "name": region.name, "map": m, "scale": {"per": float(per), "unit": unit},
                "keys": [key(loc, at(loc.code), own) for loc in region.locations.values() if loc.code not in inside]}
    if not (cut := maps.region_window(region.code)):
        return None
    file, areas, (x0, y0, w, h) = cut
    m = json.loads((drawn := maps.region_drawn(file)).read_text())
    held = hex_ground(drawn, m, cut) if m["grid"]["type"] == "hex" else None
    across = m["grid"]["size"]
    at = held["at"] if held else lambda x, y: ((x - x0) / across, (y - y0) / across)
    marks = {lb["text"].split()[0]: at(lb["x"] - maps.KEY_GAP, lb["y"])
             for lb in m["overlay"]["labels"] if lb.get("kind") == "place"}
    own = {loc.code for loc in region.locations.values()}
    keys = [key(loc, marks[loc.code], own) for loc in region.locations.values() if loc.code in marks and loc.code not in inside]
    for bid, b in blocks.items():
        if spots := [marks[c] for c, in_block in inside.items() if in_block == bid and c in marks]:
            x, y = (sum(v) / len(spots) for v in zip(*spots))
            keys.append({"code": bid, "name": str(b.props.get("name") or region.name), "note": "", "x": round(x, 2), "y": round(y, 2), "to": [bid]})
    if held:
        return {"id": region.code, "name": region.name, "scale": held["scale"], **held["ground"], "keys": keys}
    svg = picture("terrain", file, SHEET_PIXELS, "--crop", f"{x0},{y0},{w},{h}")
    return {"id": region.code, "name": region.name, "cols": w / across, "rows": h / across, "scale": measure(m),
            "picture": maps.with_borders(svg, areas, w), "keys": keys}


def region_file(setting: sc.Setting, code: str, passing: dict) -> dict | None:
    """A region's file, with what `passing` time rolls there (build_site.time_data), or None where none of its maps can be drawn."""
    region, world = setting.regions[code], maps.world_for(sc.SETTING)
    if code not in world.regions:
        return None
    blocks = maps.drawn_blocks(world.regions[code])
    held = [country_map(region, blocks), *(block_map(region, bid, b) for bid, b in blocks.items())]
    held = [m for m in held if m and (m.get("map") or m.get("dungeon") or m.get("hexes") or m.get("picture"))]
    if held and held[0]["id"] == code and len(held) > 1:   # each block leads back out, by its gate where it has one
        for m in (m for m in held[1:] if m["keys"]):
            gate = next((k for k in m["keys"] if region.locations[int(k["code"].split(".")[1])].weight == "Gate"), m["keys"][0])
            gate["to"].append(code)
    for k in (k for m in held for k in m["keys"]):
        if (loc := setting.all_locations.get(k["code"])) and (who := met(setting, loc)):
            k["creatures"] = who
    return {"format": FORMAT, "version": VERSION, "setting": sc.slugify(setting.name), "title": setting.name, "region": code, "name": region.name,
            "rating": region.rating.upper(), "die": region.die, "scales": scales(),
            "rows": passing["regions"][code]["rows"], "weather": passing["weather"], "distance": passing["distance"],
            "creatures": creatures(setting), "maps": held} if held else None


def stands(m: dict, k: dict) -> bool:
    """Whether a key is on its map: within its squares, or on one of its hexes."""
    if "map" in m:
        return True
    if "hexes" not in m:
        return 0 <= k["x"] <= m["cols"] and 0 <= k["y"] <= m["rows"]
    q = round(k["x"] / 1.5)
    near = [(math.dist((k["x"], k["y"]), (1.5 * a, math.sqrt(3) * (b + a / 2))), f"{a},{b}")
            for a in (q - 1, q, q + 1) for b in [round(k["y"] / math.sqrt(3) - a / 2)]]
    return min(near)[1] in m["hexes"]


def problems(region: sc.Region, file: dict) -> list[str]:
    """What a region's file leaves off its maps."""
    keyed = [k for m in file["maps"] for k in m["keys"]]
    out = [f"{loc.code} is keyed on no map" for loc in region.locations.values() if loc.code not in {k["code"] for k in keyed}]
    known = {c["name"] for c in file["creatures"]}
    out += [f"{k['code']} holds {c['name']}, a creature the file does not describe" for k in keyed for c in k.get("creatures", []) if c["name"] not in known]
    return out + [f"{k['code']} stands off its map" for m in file["maps"] for k in m["keys"]
                  if not stands(m, k)]
