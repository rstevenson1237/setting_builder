"""Each region's maps as one file a virtual tabletop opens, with its locations keyed: `tabletop/[Code].json` on the site.
https://github.com/rstevenson1237/solo_vtt reads it, in src/lib/region.ts there; a change to the format is a change to both.

A file holds `format`, `version`, `setting` (the setting's slug), `title`, `region`, `name`, `rating`, `die` and `maps`. Each map holds an `id`
of its own, a `name`, its `cols` and `rows` in squares, `scale` (what a square measures), `keys`, and its ground as one of
- `dungeon`: artgen's dungeon file, for a DANGEROUS block;
- `picture`: an SVG of the whole map with no label, mark, legend or grid on it, for any other.
A key holds a `code`, a `name`, a `note` (its write-up), its place `x`, `y` in squares, and `to`: each map or location
beyond its own map that it leads to.
"""
from __future__ import annotations

import json

import maps
import site_common as sc
import space

FORMAT, VERSION = "setting-tabletop", 1
SPLIT = 4                       # squares on the table to a sheet's square: locations a sheet's square holds stand apart
MOST_PIXELS = 4000              # along a picture's longer side
SHEET_PIXELS = 60               # to a sheet's square
UNIT = {"ft": "feet", "yd": "yards", "mi": "miles"}
UNMARKED = ("grid", "symbols", "labels", "legend", "title", "scale", "compass")   # the table draws its own


def note(loc: sc.Location) -> str:
    """A location's write-up below its name, each line a paragraph."""
    path = sc.SETTING / "region" / loc.region / f"{loc.num}.md"
    body = [line for line in path.read_text(encoding="utf-8").splitlines()[1:] if line.strip()]
    return "\n\n".join([f"{f'({loc.weight}) ' if loc.weight else ''}*{loc.tags}*", *body])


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
    out |= {lb["text"]: (lb["x"], lb["y"]) for lb in m["overlay"]["labels"] if lb["text"] in held}
    nodes = maps.world_for(sc.SETTING).regions[region.code].locations()
    for code in (c for c in held if c not in out):
        by = next((to for _, to, _ in region.locations[int(code.split(".")[1])].exits if to in out), None)
        a, b = (space.point_of(nodes[c].props.get("xyz")) if c else None for c in (code, by))
        if a and b:
            out[code] = tuple(min(max(v, 0.5), most - 0.5) for v, most in
                              ((out[by][0] + (a[0] - b[0]) / m["scale"]["perCell"], m["cols"]),
                               (out[by][1] - (a[1] - b[1]) / m["scale"]["perCell"], m["rows"])))
    return out


def picture(kind: str, file, pixels: int, *extra) -> str | None:
    """A map's ground alone, each square `pixels` across."""
    return maps.render(kind, file, "", "--ppu", str(pixels), "--layers", ",".join(f"{layer}=off" for layer in UNMARKED), *extra)


def block_map(region: sc.Region, bid: str, block) -> dict | None:
    """A drawn block's map."""
    file = maps.built(region.code, bid)[0]
    if file is None:
        return None
    m = json.loads(file.read_text())
    held = [c.strip() for c in str(block.props["locations"]).split(",")]
    at = spots(region, held, m)
    engine = maps.ENGINE[region.rating.upper()]
    if engine == "dungeon":
        ground = {"dungeon": m}
    else:
        ground = {"picture": picture(engine, file, min(40, MOST_PIXELS // max(m["cols"], m["rows"])))}
    return {"id": bid, "name": str(block.props.get("name") or region.name), "cols": m["cols"], "rows": m["rows"],
            "scale": {"per": m["scale"]["perCell"], "unit": UNIT[m["scale"]["unit"]]}, **ground,
            "keys": [key(region.locations[int(c.split(".")[1])], at[c], set(held)) for c in held if c in at]}


def country_map(region: sc.Region, blocks: dict) -> dict | None:
    """The stretch of its sheet a SAFE or WILD region covers: its locations that stand in no drawn block, and each
    drawn block as one key leading to that block's map. None where every location stands in a block."""
    inside = {c.strip(): bid for bid, b in blocks.items() for c in str(b.props["locations"]).split(",")}
    if region.rating.upper() == "DANGEROUS" or all(loc.code in inside for loc in region.locations.values()):
        return None
    if not (cut := maps.region_window(region.code)):
        return None
    file, areas, (x0, y0, w, h) = cut
    m = json.loads(file.read_text())
    marks = {lb["text"].split()[0]: ((lb["x"] - maps.KEY_GAP - x0) * SPLIT, (lb["y"] - y0) * SPLIT)
             for lb in m["overlay"]["labels"] if lb.get("kind") == "place"}
    own = {loc.code for loc in region.locations.values()}
    keys = [key(loc, marks[loc.code], own) for loc in region.locations.values() if loc.code in marks and loc.code not in inside]
    for bid, b in blocks.items():
        if at := [marks[c] for c, in_block in inside.items() if in_block == bid and c in marks]:
            x, y = (sum(v) / len(at) for v in zip(*at))
            keys.append({"code": bid, "name": str(b.props.get("name") or region.name), "note": "", "x": round(x, 2), "y": round(y, 2), "to": [bid]})
    svg = picture("map", file, SHEET_PIXELS, "--crop", f"{x0},{y0},{w},{h}cells")
    return {"id": region.code, "name": region.name, "cols": w * SPLIT, "rows": h * SPLIT,
            "scale": {"per": m["scale"]["perCell"] / SPLIT, "unit": UNIT[m["scale"]["unit"]]},
            "picture": svg and maps.with_borders(svg, areas, w), "keys": keys}


def region_file(setting: sc.Setting, code: str) -> dict | None:
    """A region's file, or None where none of its maps can be drawn."""
    region, world = setting.regions[code], maps.world_for(sc.SETTING)
    if code not in world.regions:
        return None
    blocks = maps.drawn_blocks(world.regions[code])
    held = [country_map(region, blocks), *(block_map(region, bid, b) for bid, b in blocks.items())]
    held = [m for m in held if m and (m.get("dungeon") or m.get("picture"))]
    if held and held[0]["id"] == code and len(held) > 1:   # each block leads back out, by its gate where it has one
        for m in (m for m in held[1:] if m["keys"]):
            gate = next((k for k in m["keys"] if region.locations[int(k["code"].split(".")[1])].weight == "Gate"), m["keys"][0])
            gate["to"].append(code)
    return {"format": FORMAT, "version": VERSION, "setting": sc.slugify(setting.name), "title": setting.name, "region": code, "name": region.name,
            "rating": region.rating.upper(), "die": region.die, "maps": held} if held else None


def problems(region: sc.Region, file: dict) -> list[str]:
    """What a region's file leaves off its maps."""
    keyed = [k for m in file["maps"] for k in m["keys"]]
    out = [f"{loc.code} is keyed on no map" for loc in region.locations.values() if loc.code not in {k["code"] for k in keyed}]
    return out + [f"{k['code']} stands off its map" for m in file["maps"] for k in m["keys"]
                  if not (0 <= k["x"] <= m["cols"] and 0 <= k["y"] <= m["rows"])]
