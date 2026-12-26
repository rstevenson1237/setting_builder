#!/usr/bin/env python3
"""A level designed on the virtual tabletop (https://github.com/rstevenson1237/osr-vtt, its `level-design` skill), and this setting's tables.

  python3 tools/level.py ask CODE [--out F.json]   # what the level must hold, from the region's tables: its rooms, ways and stairs
  python3 tools/level.py check CODE                # the level handed back, against what the tables ask today
  python3 tools/level.py take CODE                 # its rooms' places, sizes and shapes into Dressing.md, and each way's bearing and distance

The level is `setting/region/[Code]/Level.json`, as the table hands it over: `rooms` and `ways` in feet from the region's place, `svg` its
drawing, `faults` what the table found wrong with it, `asked` what it was asked for, and `map` to open it there again.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import maps                     # noqa: E402
import tables                   # noqa: E402

CELL = 5                        # feet to a cell of the dungeon module's file
EDGE = 4                        # cells of rock round the level
DOOR = {"Open": None, "Broken": None, "Crude": None, "Ladder": None, "Rope": None, "Chute": None, "Lift": None, "Archway": "arch", "Iron": "portcullis"}
STAIR = ("Rope", "Ladder", "Chute", "Lift")     # each a shaft on the map


def file_of(code: str) -> Path:
    return tables.SETTING / "region" / code / "Level.json"


def held(code: str) -> dict | None:
    return json.loads(file_of(code).read_text()) if file_of(code).exists() else None


def ask(region) -> dict:
    """What the region's tables ask of its level."""
    ways, exits = {}, []
    for n in region.files.get("Connections", []):
        a, b, kids, kind = str(n.args[0]), str(n.props["to"]), {k.name for k in n.children}, str(n.props.get("type"))
        door = "locked" if "Lock" in kids else "secret" if "Secret" in kids else DOOR.get(kind, "door")
        if "climb" in n.props:
            exits.append({"room": a, "to": b, "kind": f"{'shaft' if kind in STAIR else 'stairs'}-{'up' if float(n.props['climb']) > 0 else 'down'}"})
        elif (b, a) in ways:
            ways[b, a]["doors"][1] = door
        else:
            ways[a, b] = {"a": a, "b": b, "doors": [door, door]}
    return {"rooms": [{"code": c, "name": str(n.props["name"])} for c, n in region.locations().items()], "ways": list(ways.values()), "exits": exits}


def problems(region) -> list[str]:
    """What keeps a level from being this region's."""
    lv = held(region.code)
    return ["no level has been handed back"] if lv is None else \
        lv["faults"] + (["the tables have changed since it was designed: open it on the table again"] if lv.get("asked") != ask(region) else [])


def block_map(region) -> dict:
    """The level as the dungeon module's file, for the tools that read one."""
    import dungeon
    lv, rid = held(region.code), lambda c: c.replace(".", "-")
    pts = [q for r in lv["rooms"] for q in r["outline"]] + [q for p in lv["passages"] for q in p["line"]]
    x0, y0, x1, y1 = min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts)
    at = lambda q: [round((q[0] - x0) / CELL + EDGE, 2), round((y1 - q[1]) / CELL + EDGE, 2)]
    flat = lambda qs: [v for q in qs for v in at(q)]
    out = {"id": rid(region.code), "cols": math.ceil((x1 - x0) / CELL) + 2 * EDGE, "rows": math.ceil((y1 - y0) / CELL) + 2 * EDGE, "scale": {"perCell": CELL, "unit": "ft"},
           "grid": {"size": 2, "clip": "floor"}, "style": {}, "rooms": [], "corridors": [], "connections": [], "overlay": {"symbols": []}}
    for r in lv["rooms"]:
        p = flat(r["outline"])
        room = {"id": rid(r["code"]), "label": r["code"], "shape": "poly", "points": p, "x": min(p[::2]), "y": min(p[1::2]), "w": max(p[::2]) - min(p[::2]), "h": max(p[1::2]) - min(p[1::2]),
                "exits": [{"kind": e["kind"], "at": at(e["at"]), "text": f"{e['kind'].split('-')[-1]} to {e['to']}"} for e in lv["exits"] if e["room"] == r["code"]]}
        for e in room["exits"]:                          # against its nearest wall
            (x, y), far = e["at"], lambda side: {"w": x - room["x"], "n": y - room["y"], "e": room["x"] + room["w"] - x, "s": room["y"] + room["h"] - y}[side]
            e["side"] = min("nesw", key=far)
        out["rooms"].append(room)
    for i, p in enumerate(lv["passages"]):
        line = p["line"]
        out["corridors"].append({"id": f"way-{i}", "from": {"room": rid(p["a"]), "port": at(line[0])}, "to": {"room": rid(p["b"]), "port": at(line[-1])} if p["b"] else {"at": at(line[-1]), "exit": {"text": "Out"}},
                                 "via": flat(line[1:-1] or [[(line[0][k] + line[-1][k]) / 2 for k in (0, 1)]]), "width": p["width"] / CELL, "doors": p["doors"], **({"style": "natural"} if p["rough"] else {})})
    out["connections"] = [{"a": rid(d["a"]), "b": rid(d["b"]), "at": at(d["at"]), "kind": d["kind"]} for d in lv["doors"]]
    dungeon.look_over(out, {"hatch": "full", "wall": dungeon.ROUTED_WALL})
    return out


def take(region) -> list[str]:
    """The level's places into the tables."""
    import dungeon
    lv, done = held(region.code), []
    rooms = {r["code"]: r for r in lv["rooms"]}
    path = region.dir / "Dressing.md"
    text = path.read_text().split("\n")
    for i, line in enumerate(text):
        if (hit := re.match(r"Dressing (\S+) ", line)) and (r := rooms.get(hit[1])):
            w, l = round(r["width"]), round(r["length"])
            for k, v in (("width", f"{w}"), ("length", f"{l}"), ("xyz", f'"{round(r["at"][0])},{round(r["at"][1])},0"')):
                line = dungeon.with_prop(line, k, v)
            narrow, long = sorted((w, l))
            shape = "hall" if narrow <= 10 and long >= 2 * narrow else {"round": "round", "cave": "cave"}.get(r["form"])
            text[i] = dungeon.with_prop(line, "shape", shape) if shape else dungeon.without(line, "shape")
            done.append(f"{hit[1]}: placed")
    path.write_text("\n".join(text))
    path = region.dir / "Connections.md"                 # a way's bearing and distance, where the tables state one
    text = path.read_text().split("\n")
    for i, line in enumerate(text):
        if (hit := re.match(r'Connection (\S+) to="(\S+)"', line)) and "bearing=" in line and hit[1] in rooms and hit[2] in rooms:
            (ax, ay), (bx, by) = rooms[hit[1]]["at"], rooms[hit[2]]["at"]
            line = dungeon.with_prop(line, "bearing", f'"{maps.compass(bx - ax, ay - by)}"')
            text[i] = dungeon.with_prop(line, "distance", f'"{round(math.hypot(bx - ax, by - ay) / 5) * 5} feet"')
    path.write_text("\n".join(text))
    path = region.dir / "Blocks.md"                      # the level is the outline now
    path.write_text("\n".join(dungeon.without(line, "outline") if line.startswith("Block ") else line for line in path.read_text().split("\n")))
    return done


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("command", choices=("ask", "check", "take"))
    ap.add_argument("code")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    region = maps.world_for(tables.SETTING).regions[args.code]
    if args.command == "ask":
        said = json.dumps(ask(region), indent=1)
        args.out.write_text(said) if args.out else print(said)
        return 0
    wrong = problems(region)
    print("\n".join(wrong) or f"{args.code}: the level holds what its tables ask")
    if args.command == "take" and not wrong:
        print("\n".join(take(region)))
    return bool(wrong)


if __name__ == "__main__":
    sys.exit(main())
