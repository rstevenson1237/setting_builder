"""Each region's maps as one file a virtual tabletop opens, with its locations keyed: `tabletop/[Code].json` on the site.
https://github.com/rstevenson1237/osr-vtt reads it, in src/lib/region.ts there; a change to the format is a change to both.

A file holds `format`, `version`, `setting` (the setting's slug), `title`, `region`, `name`, `rating`, `die`, `scales`, `creatures` and `maps`. Each map holds an `id`
of its own, a `name`, its finished map file (`tools/mapfile.py`) as `map`, with the mark of each secret way off it `hid`, `keys` and, for open country, `scale`: what a square of the
table measures there, by MAPS.md's `scale` line.
A key holds a `code`, a `name`, a `note` (its write-up), its place `x`, `y` in squares, and `to`: each map or location
beyond its own map that it leads to. A key where creatures are met has them in `creatures`, each a `name` and a `count`
(a number, or a range such as 3-6).
A file's `scales` are what a map drawn on the table starts from: a `square`, and a `hex` where MAPS.md's terrain look has them.
A file's `rows` are the d6 table its rating rolls (Events, Encounter or Danger) by number, and `weather` and `distance` the Playbook's.
Its `creatures` are all the setting has: a `name`, its `ad` and `ma`, `special`, `numbers`, a `note`, and `named` for a Named Creature.
"""
from __future__ import annotations

import copy
import re

import mapfile
import maps
import site_common as sc
import tables

FORMAT, VERSION = "setting-tabletop", 3
# A Named Creature's fields its note leaves out: set elsewhere in its record, or a pointer.
PLACED = {"Form", "Type", "AD", "MA", "Special", "Description", "Appears at", "Member", "Quest"}


# The kinds of place that players do not know of on a map of a town or of open country until the referee shows them.
UNKNOWN = {"Lair", "Ruin", "Hidden", "Secret"}


def note(loc: sc.Location) -> str:
    """A location's write-up below its name, each line a paragraph."""
    path = sc.SETTING / "region" / loc.region / f"{loc.num}.md"
    kinds = {f"**{name}:**": p["bestiary"] for (at, name), p in sc.inhabitants(loc.region).items() if at == loc.code and p.get("bestiary")}
    body = []
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        if line.strip():
            body.append(re.sub(r"^- ([^:]+:)", r"**\1**", line))
            body += [f"**Fights as:** {kind}" for label, kind in kinds.items() if line.startswith(label)]
    return "\n\n".join([f"{f'({loc.weight}) ' if loc.weight else ''}*{loc.tags}*", *body])


def fields(entry: sc.Entry) -> dict[str, str]:
    return {k: v.strip() for k, v in entry.fields if v.strip().lower() not in ("", "none")}


def creatures(setting: sc.Setting) -> list[dict]:
    """The setting's Bestiary and its Named Creatures, as a table sheet holds them."""
    out = []
    for table, named in (("Bestiary", False), ("Named Creatures", True)):
        for e in (t.entries if (t := setting.table(table)) else []):
            f = fields(e)
            out.append({"name": e.title, "ad": f["AD"], "ma": int(f.get("MA", 1)), "special": f.get("Special", ""), "numbers": f.get("Numbers", "1"),
                        "note": "\n\n".join([f"*{f['Type']}*", *([f["Description"]] if "Description" in f else []),
                                             *(f"**{k}:** {v}" for k, v in f.items() if named and k not in PLACED)]),
                        **({"named": True} if named else {})})
    return out


def met(setting: sc.Setting, loc: sc.Location) -> list[dict]:
    """The creatures a location's write-up cites with a count, each Person there who fights as a
    creature no count holds, and each Named Creature that appears there."""
    known, out = setting.entry_titles("Bestiary"), []
    for m in sc.BESTIARY_CITE_RE.finditer(note(loc)):
        count, name = m.group(1).rsplit(",", 1)[-1].strip(), m.group(2).strip()
        if name in known and re.fullmatch(r"\d+(-\d+)?", count):
            out.append({"name": name, "count": count})
    cited = {c["name"] for c in out}
    out += [{"name": p["bestiary"], "count": "1"} for (at, _), p in sc.inhabitants(loc.region).items()
            if at == loc.code and p.get("bestiary") in known - cited]
    named = setting.table("Named Creatures")
    return out + [{"name": e.title, "count": "1"} for e in (named.entries if named else [])
                  if loc.code in re.split(r"[,\s]+", fields(e).get("Appears at", ""))]


def key(loc: sc.Location, at: tuple[float, float], here: set[str]) -> dict:
    return {"code": loc.code, "name": loc.name, "note": note(loc), "x": round(at[0], 2), "y": round(at[1], 2),
            "to": [code for _, code, _ in loc.exits if code not in here], **({"hidden": True} if loc.weight in UNKNOWN else {})}


def veiled(m: dict, nodes: list) -> dict:
    """A map with the marks of its secret ways hidden: a stair or a shaft whose Connection, from either end, holds a Secret of its own."""
    secret = {(str(n.args[0]), str(n.props["to"])) for n in nodes if n.args and "to" in n.props and any(c.name == "Secret" for c in n.children)}
    m = copy.deepcopy(m)
    for i in m["drawing"]:
        if i["t"] == "symbol" and i.get("to") and ((i.get("of"), i["to"]) in secret or (i["to"], i.get("of")) in secret):
            i["hid"] = True
    return m


def block_map(region: sc.Region, bid: str, nodes: list) -> dict | None:
    """A block's or floor's map."""
    if not (done := mapfile.file_of(bid)):
        return None
    m = veiled(mapfile.held(done), nodes)
    at = {p["code"]: p["at"] for p in m["places"]}
    return {"id": bid, "name": m["name"], "map": m, "keys": [key(region.locations[int(c.split(".")[1])], xy, set(at)) for c, xy in at.items()]}


def scales() -> dict:
    """What a map drawn on the table starts from: MAPS.md's dungeon scale and, where the terrain look has one, its hexes."""
    square = {"square": tables.Maps(tables.maps_file()).scale["dungeon"]}
    sheets = tables.Brief(tables.Schema()).sheets
    hexes = {"hex": str(next(iter(sheets.values())).props["square"])} if sheets and maps.look("terrain").get("hexes") == "yes" else {}
    return {k: {"per": float(v.split()[0]), "unit": v.split()[1]} for k, v in {**square, **hexes}.items()}


def on_hexes(m: dict) -> bool:
    """Whether a finished map is open country drawn in hexes, as osr-vtt's `inHexes` (src/lib/geo.ts) has it."""
    return bool(m.get("land")) and not m["land"].get("town") and bool(m.get("look", {}).get("hexes"))


def country_map(region: sc.Region, blocks: dict) -> dict | None:
    """The whole sheet a SAFE or WILD region is on, with its locations that stand in no block: the table shows them alone, and
    opens on them. None where every location stands in a block."""
    inside = {c for b in blocks.values() for c in mapfile.codes_of(b)}
    if region.rating.upper() == "DANGEROUS" or region.code not in (on := mapfile.lands()) or all(loc.code in inside for loc in region.locations.values()):
        return None
    _, m, _ = on[region.code]
    own, scale = {loc.code for loc in region.locations.values()}, tables.Maps(tables.maps_file()).scale["region"]
    per, unit = scale.split() if scale != "sheet" else (m["scale"]["per"], m["scale"]["unit"])
    at = lambda code: on[code if code in on else region.code][2]["at"]     # a place the sheet does not hold is keyed at its region's name
    return {"id": region.code, "name": region.name, "map": m, "scale": {"per": float(per), "unit": unit},
            "keys": [key(loc, at(loc.code), own) for loc in region.locations.values() if loc.code not in inside]}


def region_file(setting: sc.Setting, code: str, passing: dict) -> dict | None:
    """A region's file, with what `passing` time rolls there (build_site.time_data), or None where none of its maps can be drawn."""
    region, world = setting.regions[code], maps.world_for(sc.SETTING)
    if code not in world.regions:
        return None
    blocks = maps.drawn_blocks(world.regions[code])
    held = [country_map(region, blocks), *(block_map(region, bid, world.regions[code].files.get("Connections", [])) for bid in blocks)]
    held = [m for m in held if m]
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


def problems(region: sc.Region, file: dict) -> list[str]:
    """What a region's file leaves off its maps."""
    keyed = [k for m in file["maps"] for k in m["keys"]]
    out = [f"{loc.code} is keyed on no map" for loc in region.locations.values() if loc.code not in {k["code"] for k in keyed}]
    known = {c["name"] for c in file["creatures"]}
    out += [f"{k['code']} holds {c['name']}, a creature the file does not describe" for k in keyed for c in k.get("creatures", []) if c["name"] not in known]
    return out
