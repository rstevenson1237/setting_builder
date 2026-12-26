#!/usr/bin/env python3
"""Carries each dungeon drawn from the tables over into a map file, setting/maps/[Map].json, drawn as it is today.

Run once a setting; it goes when every map is carried over or designed anew.

    python3 tools/carry.py [REGION ...]
"""
from __future__ import annotations

import json
import subprocess
import sys

import maps
import space
import tables

HERE = maps.atlas.HERE.parent


def colours(said: dict) -> dict:
    """Maps.md's `look dungeon` as a map file's look."""
    ink = said.get("ink", "#000000")
    hatch, rock = said.get("hatch", "band"), said.get("rock", "none" if said.get("hatch") == "none" else "hatch")
    out = {"paper": "#ffffff", "rock": said.get("rock-color", "#ffffff") if rock == "solid" else "#ffffff",
           "hatch": ink if rock == "hatch" else "", "floor": said.get("floor", "#ffffff"), "ink": ink,
           "wall": said.get("wall-color", ink), "grid": said.get("grid", "#b5b5b5"), "thick": round(float(said.get("wall", 1)) * 0.7, 2), "fine": True}
    return out | ({"full": True} if hatch == "full" else {}) | ({"squares": True} if said.get("squares") == "sheet" else {})


def carried(region, bid: str, block, name: str) -> str | None:
    file = maps.built(region.code, bid)[0]
    if file is None:
        return None
    m = json.loads(file.read_text())
    done = subprocess.run(["node", "--disable-warning=ExperimentalWarning", HERE / "carry.ts", file], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{bid}: {done.stderr.strip()}")
    drawing, locs, dress = json.loads(done.stdout), region.locations(), {str(n.args[0]): n.props for n in region.files.get("Dressing", []) if n.args}
    per, cell, at = m["grid"]["size"], m["scale"]["perCell"], None
    for k in (i for i in drawing if i["t"] == "key"):
        k["name"] = str(locs[k["n"]].props.get("name", ""))
        said = dress.get(k["n"], {})
        if said.get("height"):
            k["high"] = said["height"]
        p = space.point_of(said.get("xyz"))
        if p and at is None:                               # its own middle, whatever its name's place on the map
            r = next(r for r in m["rooms"] if r.get("label") == k["n"])
            at = [round(p[0] - (r["x"] + r["w"] / 2) * cell), round(p[1] + (r["y"] + r["h"] / 2) * cell), p[2] or 0]
    raw = {"format": "osr-map", "version": 1, "id": bid, "kind": "dungeon", "name": str(block.props.get("name") or name),
           "scale": {"per": per * cell, "unit": "feet"}, **({"at": at} if at else {}), "look": colours(maps.look("dungeon")),
           **({"around": "sea"} if m["style"].get("rock") == "water" else {}), "carried": True, "drawing": drawing, "answers": []}
    done = subprocess.run(["node", HERE / "osr-map.mjs", "write", "-"], input=json.dumps(raw), capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{bid}: {done.stderr.strip()}")
    return done.stdout


def main() -> int:
    world, out = maps.world_for(tables.SETTING), tables.SETTING / "maps"
    out.mkdir(exist_ok=True)
    named = {c: g["name"] for c, g in maps.sc.parse_regions_gazetteer().items()}
    for code, region in world.regions.items():
        if region.rating.upper() != "DANGEROUS" or (sys.argv[1:] and code not in sys.argv[1:]):
            continue
        for bid, block in maps.drawn_blocks(region).items():
            if text := carried(region, bid, block, named[code]):
                (out / f"{bid}.json").write_text(text)
                print(f"{bid}: {len(text) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
