#!/usr/bin/env python3
"""Block designs: a region's Design.md laid out, accepted, and held to the tables.

  python3 tools/design.py solve CODE [BLOCK] [--seeds N] [--keep K] [--free]   # a plan's drawing; a settlement's seeds, scored
  python3 tools/design.py accept CODE [BLOCK] [--seed S]              # write the places into Design.md
  python3 tools/design.py apply CODE               # an approved design's places into the tables
  python3 tools/design.py check [CODE]             # a design and its tables, against one another

A design (`setting/region/[Code]/Design.md`, `patterns/Region_Schema.md`) states a block before its tables are
written. A DANGEROUS block's is a plan (`Layout`, `Room` and `Route` lines), solved by `tools/plan.py`, which `solve`,
`accept` and `apply` hand it to. A SAFE or WILD block is a settlement, laid out by `tools/settlement.py` seed by seed
and scored on the faults the engine reports and on what the design states that a layout does not hold.

`accept` writes the `Place` lines (a plan's `Link` and `Part` lines too), the seed and the score; it never writes
`approved`, which only the user's word sets, and takes away one the design had. `apply` writes an approved design's
places where its tables hold them: a DANGEROUS room's in Dressing.md, a SAFE or WILD
location's in Locations.md and its block's in Blocks.md.
`check` holds an approved design and the tables to one another.
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dungeon                  # noqa: E402
import kdl                      # noqa: E402
import mapfile                  # noqa: E402
import maps                     # noqa: E402
import plan                     # noqa: E402
import settlement               # noqa: E402
import space                    # noqa: E402
import tables                   # noqa: E402

def words(v) -> list[str]:
    return [w.strip() for w in str(v or "").split(",") if w.strip()]


SETTINGS = ("fill", "pad")


# -- accepting -------------------------------------------------------------------------

def write_places(region, bid: str, locations: list[str], lines: list[str], seed: int, score, hull: str | None, what: str):
    """A design's Place and Link lines for its block replaced by `lines`, its seed and score set, and its approval cleared."""
    path = region.dir / "Design.md"
    text, fence = path.read_text().split("\n"), False
    kept, mine, last, had = [], set(locations), None, False
    for line in text:
        if line.strip() == "```kdl":
            fence = True
        elif line.strip() == "```":
            fence, last = False, len(kept)
        elif fence and (m := re.match(r"(Place|Link) (\S+)", line)) and m[2] in mine:
            continue
        elif fence and line.startswith(f"Design {bid} "):
            had = "approved=" in line
            for k in ("approved", "seed", "score", "hull"):
                line = dungeon.without(line, k)
            line = dungeon.with_prop(line, "seed", str(seed))
            if score is not None:
                line = dungeon.with_prop(line, "score", f'"{score}"')
            if hull:
                line = dungeon.with_prop(line, "hull", hull)
        kept.append(line)
    kept[last:last] = lines
    path.write_text("\n".join(kept))
    print(f"{bid}: seed {seed}, score {score}: {what} written to {path.relative_to(tables.ROOT)}"
          + ("; its approval is cleared, for the user to give again" if had else "") + f"\nThe user approves it; then `python3 tools/design.py apply {region.code}` writes its places.")


# -- a SAFE or WILD block: a settlement, laid out by tools/settlement.py -----------------

def settle_accept(region, bid: str, seed: int) -> int:
    st = settlement.Settle(region, bid)
    for path, msg in st.problems:
        print(f"ERROR: {path.relative_to(tables.ROOT)}: {msg}", file=sys.stderr)
    if st.graph is None:
        return 1
    laid = st.run(seed)
    if isinstance(laid, str):
        print(f"{bid}: seed {seed}: {laid}")
        return 1
    lines = settlement.places(laid)
    write_places(region, bid, st.locations, lines, seed, laid.score(), None, f"{len(lines)} places")
    return 0


def settle_apply(region) -> list[str]:
    """An approved SAFE or WILD design's places into Locations.md: each location's `xyz`, its Place's, in place of
    any bearing and distance."""
    done, path = [], region.dir / "Locations.md"
    places = {c: p for g in groups(region).values() if g["design"].props.get("approved") for c, p in g["places"].items()}
    text = []
    for line in path.read_text().splitlines():
        m = re.match(r"Location (\S+) ", line)
        if m and (p := places.get(m[1])) and 'at="way in"' not in line:   # the way in is its place already
            had = space.point_of(re.search(r'xyz="([^"]*)"', line)[1]) if 'xyz="' in line else None
            z = had[2] if had and had[2] is not None else None if region.rating.upper() == "WILD" else 0.0
            up = "" if z is None else f",{z:g}"     # its height stays the tables'; a WILD one's is its ground's
            for k in ("bearing", "distance", "against"):
                line = dungeon.without(line, k)
            line = dungeon.with_prop(line, "xyz", f'"{p.props["xyz"]}{up}"')
            done.append(f"{m[1]}: placed")
        text.append(line)
    path.write_text("\n".join(text) + "\n")
    path = region.dir / "Blocks.md"                      # and each block's centre, where its design states it
    text = path.read_text().splitlines() if path.exists() else []
    for bid in maps.designed(region):
        if (at := settlement.place_of(region, region.files["Design"], bid)) is None:
            continue
        for i, line in enumerate(text):
            if line.startswith(f"Block {bid} "):
                text[i] = dungeon.with_prop(line, "xyz", f'"{round(at[0])},{round(at[1])},0"')
                done.append(f"{bid}: placed")
    if text:
        path.write_text("\n".join(text) + "\n")
    return done


# -- the design and its tables ---------------------------------------------------------

TOL = 0.5                       # feet two places may differ by and agree
SHARED = 5                      # feet of wall two rooms must share to hold a door


def groups(region) -> dict[str, dict]:
    """A region's Design.md by block: its Design line, and every other line stating that block, a Place and a Link by the
    block whose locations they name."""
    out = {str(n.args[0]): {"design": n, "lines": [], "places": {}, "links": []}
           for n in region.files.get("Design", []) if n.name == "Design" and n.args}
    owner = {c: bid for bid, g in out.items() for c in words(g["design"].props.get("locations"))}
    for n in region.files.get("Design", []):
        if not n.args or n.name == "Design":
            continue
        bid = owner.get(str(n.args[0])) if n.name in ("Place", "Link", "Part") else str(n.args[0])
        if bid in out:
            out[bid]["lines"].append(n)
            if n.name == "Place":
                out[bid]["places"][str(n.args[0])] = n
            elif n.name == "Link":
                out[bid]["links"].append(n)
    return out


def box(outline: tuple | None) -> tuple[float, float] | None:
    """The width and length of an outline's box."""
    if outline is None:
        return None
    if outline[0] == "circle":
        return 2 * outline[1], 2 * outline[1]
    if outline[0] == "rect":
        return outline[1], outline[2]
    xs, ys = [x for x, _ in outline[1]], [y for _, y in outline[1]]
    return max(xs) - min(xs), max(ys) - min(ys)


def touching(a: dict, b: dict) -> bool:
    """Whether two placed rooms share a wall: their boxes meet along one axis and overlap along the other."""
    d = [abs(a["at"][k] - b["at"][k]) for k in (0, 1)]
    reach = [((a["w"], a["l"])[k] + (b["w"], b["l"])[k]) / 2 for k in (0, 1)]
    return any(abs(d[k] - reach[k]) <= TOL * 5 and d[1 - k] < reach[1 - k] - SHARED for k in (0, 1))


def at(p: list | None) -> str:
    return f"{p[0]:g},{p[1]:g}" if p else "no xyz"


def agree(region, bid: str, g: dict) -> list[tuple[str, str]]:
    """What an approved design and the region's tables disagree on, as (level, message), each naming the step that fixes
    it: a missing entry is a warning, a different one an error."""
    out = []
    node, path = g["design"], f"{bid}"
    members = set(words(node.props.get("locations")))
    danger = region.rating.upper() == "DANGEROUS"
    locs, dress = region.locations(), {str(n.args[0]): n for n in region.files.get("Dressing", []) if n.args}
    ways = [n for n in region.files.get("Connections", []) if n.args and "to" in n.props]
    block = tables_blocks(region).get(bid)
    if block is None:
        out.append(("warning", f"{bid} is no block in Blocks.md yet, and the design places {len(members)} locations in it - owed to step 3f"))
    elif set(words(block.props.get("locations"))) != members:
        out.append(("error", f"{bid} holds {', '.join(sorted(words(block.props.get('locations')), key=dungeon.number))} in Blocks.md and "
                             f"{', '.join(sorted(members, key=dungeon.number))} in its design - owed to step 3f, or 3e if the design is wrong"))
    if not danger and block is not None and (stated := settlement.place_of(region, region.files["Design"], bid)):
        got = space.point_of(block.props.get("xyz"))
        if got is None or math.dist(got[:2], stated) > 1:
            out.append(("error", f"{bid} stands at {at(got)} in Blocks.md and at {at(stated)} in its design: run `python3 tools/design.py apply {region.code}` (step 3f), or 3e if the design is wrong"))
    mine = {}
    for c in sorted(members, key=dungeon.number):
        p = g["places"].get(c)
        if p is None:
            out.append(("error", f"the design approves {bid} and places no {c}: solve and accept it - owed to step 3e"))
            continue
        want = space.point_of(p.props.get("xyz"))
        size = box(space.outline_value(p.props.get("outline")))
        mine[c] = {"at": want[:2], "w": size[0], "l": size[1]}
        have, owes = (dress.get(c), "4a") if danger else (locs.get(c), "3e")        # a DANGEROUS room's place is its Dressing's
        if c not in locs or have is None:
            out.append(("warning", f"{c} is not in {'Locations.md' if c not in locs else 'Dressing.md'} yet, and the design places it - "
                                   f"owed to step {'3d' if c not in locs else '4a'}"))
            continue
        t = space.settled().things.get(c)                # a place in its block's frame, as the design states it
        got = space.point_of(have.props.get("xyz")) if danger else (t.at[:2] if t is not None and None not in t.at[:2] else None)
        if got is None or math.dist(got[:2], want[:2]) > TOL:
            out.append(("error", f"{c} lies at {at(got)} in the tables and at {at(want)} in the design: run `python3 tools/design.py apply {region.code}` (step {owes}), or 3e if the design is wrong"))
        d = dress.get(c)
        if d is not None and "width" in d.props and "length" in d.props:
            if abs(float(d.props["width"]) - size[0]) > TOL or abs(float(d.props["length"]) - size[1]) > TOL:
                out.append(("error", f"{c} is {d.props['width']} by {d.props['length']} in Dressing.md and {size[0]:g} by {size[1]:g} in the design - owed to step 4a, or 3e if the design is wrong"))
        if str(d.props.get("shape", "rect") if d is not None else "rect") != str(p.props.get("shape", "rect")):
            out.append(("error", f"{c} is shape {d.props.get('shape', 'rect') if d is not None else 'rect'} in Dressing.md and {p.props.get('shape', 'rect')} in the design - owed to step 4a, or 3e if the design is wrong"))
    wanted = {}
    for n in g["links"]:
        a, b = str(n.args[0]), str(n.props.get("to"))
        wanted[frozenset((a, b))] = (a, b, str(n.props.get("kind")))
        if str(n.props.get("kind")) == "door" and a in mine and b in mine and not touching(mine[a], mine[b]):
            out.append(("error", f"the design joins {a} and {b} by a door, and they share no wall - owed to step 3e"))
    stated = {(str(n.args[0]), str(n.props["to"])) for n in ways if str(n.args[0]) in members and str(n.props["to"]) in members}
    said = {(str(n.args[0]), str(n.props["to"])) for n in ways}      # a way to another block of the region included
    for k, (a, b, _) in wanted.items():
        for x, y in ((a, b), (b, a)):
            if (x, y) not in said:
                unwritten = not any(c in q for q in stated for c in (x, y))     # neither end has a way yet: owed, not wrong
                out.append(("warning" if unwritten else "error",
                            f"the design joins {a} and {b}, and Connections.md lacks {x} to {y} - owed to step 3f"))
    for x, y in sorted(stated) if danger else []:          # only a plan states its ways, as Links
        if frozenset((x, y)) not in wanted:
            out.append(("error", f"Connections.md joins {x} and {y}, which the design does not - owed to step 3f, or 3e if the design lacks it"))
    voids = {(space.outline_value(n.props.get("outline")), tuple(space.point_of(n.props.get("xyz")) or [0.0, 0.0])[:2]) for n in g["lines"] if n.name == "Void"}
    held = {(space.outline_value(n.props.get("outline")), tuple(space.point_of(n.props.get("xyz")) or [0.0, 0.0])[:2])
            for n in region.files.get("Blocks", []) if n.args and str(n.args[0]) == bid and n.name == ("Rock" if danger else "Void")}
    atp = lambda p: f"{p[0]:g},{p[1]:g}"
    for kind, a, b in (("Void", voids, held), (("Rock" if danger else "Void"), held, voids)):
        for o, xy in sorted(a - b, key=str):
            out.append(("error", f"{bid} has a {kind} {space.said(o)} at {atp(list(xy))} in {'its design' if a is voids else 'Blocks.md'} and none in {'Blocks.md' if a is voids else 'its design'} - owed to step 3f"))
    return out


def tables_blocks(region) -> dict[str, kdl.Node]:
    return maps.blocks_of(region)


def check(world, brief) -> list[tuple[str, Path, str]]:
    """Every region's designs and tables against one another: (level, file, message). A DANGEROUS region, or one whose
    Brief.md node asks for a design, that has its locations and no approved design is owed to step 3e; each approved
    design is held to the tables."""
    out = []
    for code, region in world.regions.items():
        if region.rating.upper() == "WILD" and region.locations() and set(region.locations()) <= set(mapfile.lands()):
            continue                                       # its sheet's finished map is its design
        path = region.dir / "Design.md"
        made = groups(region)
        danger = region.rating.upper() == "DANGEROUS"
        if (danger or code in brief.designs) and (region.dir / "Locations.md").exists() \
                and not mapfile.mapped(region) and not any(g["design"].props.get("approved") for g in made.values()):
            why = "a DANGEROUS region's blocks are planned" if danger else f"Brief.md asks region {code} for a design"
            out.append(("warning", path if path.exists() else region.dir, f"{why}, and none is approved - owed to step 3e"))
        for bid, g in made.items():
            node, approved = g["design"], bool(g["design"].props.get("approved"))
            for k in SETTINGS:
                if k in node.props and (bad := tables.design_setting(k, str(node.props[k]))):
                    out.append(("error", path, f"line {node.line}: Design {bid} {bad}"))
            for n in (n for n in g["lines"] if n.name == "Fabric"):
                if str(n.props.get("kind")) not in maps.BUILDING_KINDS:
                    out.append(("error", path, f"line {n.line}: Fabric {bid} kind is a building kind: {' | '.join(maps.BUILDING_KINDS)} - step 3e"))
                if not any(m.name == "Street" for m in g["lines"]):
                    out.append(("warning", path, f"line {n.line}: Fabric {bid} lines the design's streets, and it has none - step 3e"))
            if not danger:                                   # a settlement: its lines, and what its layout misses
                out += [(level, path, f"{m} - step 3e") for level, m in settlement.faults(region, bid)]
            if region.rating.upper() == "DANGEROUS" and bid in plan.plans_of(region):   # a plan: its faults, and ways it leaves unrouted
                said, unrouted = plan.problems_of(region, bid)
                out += [("error" if approved else "warning", path, f"Design {bid}: {m} - owed to step 3e") for m in said + unrouted]
            elif region.rating.upper() == "DANGEROUS":
                out.append(("error", path, f"line {node.line}: Design {bid} holds no Room: a DANGEROUS block is designed as a plan - owed to step 3e"))
            if approved:
                out += [(level, path, msg) for level, msg in agree(region, bid, g)]
            if danger and bid in plan.plans_of(region):
                out += [("error" if approved else "warning", path, msg) for msg in stairs_meet(region, bid, g)]
            if approved and region.rating.upper() == "DANGEROUS" and bid in plan.plans_of(region):
                out += [("warning", path, f"Design {bid}: {m}, the nearest a coherent layout allows - step 3e") for m in plan.goals_missed(region, bid)]
        for bid, node in maps.drawn_blocks(region).items() if danger else ():
            if bid in maps.designed(region) or bid not in made:
                out += sized(region, brief, bid, node)
    return out


def stairs_meet(region, bid: str, g: dict) -> list[str]:
    """Each room a plan places with a stair to an approved level, and the room it meets there, not over one another."""
    pins, sp, out = plan.pins_of(region.files.get("Design", []), bid), space.settled(), []
    for c in pins:
        place, got = g["places"].get(c), sp.pin(c)
        size = box(space.outline_value(place.props.get("outline"))) if place is not None else None
        at = space.point_of(place.props.get("xyz")) if place is not None else None
        if not (size and at and got):
            continue
        x, y, w, l = got
        if abs(at[0] - x) >= (size[0] + w) / 2 or abs(at[1] - y) >= (size[1] + l) / 2:
            far = ", ".join(sp.stairs_from(c))
            out.append(f"Design {bid}: {c} stands at {at[0]:g},{at[1]:g}, not over {far} at {x:g},{y:g}, which its stair "
                       f"meets: solve the level again, held over it - owed to step 3e")
    return out


SIZE_SLACK = (10.0, 0.10)       # feet, and a share of the target: how far a level may span from Brief.md's footprint unremarked


def sized(region, brief, bid: str, node) -> list[tuple[str, Path, str]]:
    """A planned level's drawn span against Brief.md's `footprint` for its region: a target the design meets as nearly
    as a readable layout allows, so a miss is a warning."""
    want = box(brief.footprint(region.code, bid))
    m = plan.block_map(region, node)[0] if want else None
    if m is None:
        return []
    w, h = plan.span(m)
    if all(abs(got - asked) <= max(SIZE_SLACK[0], SIZE_SLACK[1] * asked) for got, asked in ((w, want[0]), (h, want[1]))):
        return []
    return [("warning", region.dir / "Design.md", f"{bid} spans {w:g} by {h:g} feet, where Brief.md's footprint asks "
             f"about {want[0]:g} by {want[1]:g}: shape the plan nearer it where the layout stays readable - step 3e")]


# -- the commands ----------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    free = dict(action="store_true", help="a plan: ignore the places of the levels a stair joins, which are placed after this one")
    v = sub.add_parser("solve", help="a plan drawn; a settlement's N seeds laid out and scored, the best K on a contact sheet")
    v.add_argument("code")
    v.add_argument("block", nargs="?", help="a block id, where the region has designs for several")
    v.add_argument("--seeds", type=int, default=12)
    v.add_argument("--keep", type=int, default=3)
    v.add_argument("--out", type=Path, help="where the drawings go; default a folder of the system's temporary directory")
    v.add_argument("--free", **free)
    a = sub.add_parser("accept", help="write the places into Design.md")
    a.add_argument("code")
    a.add_argument("block", nargs="?")
    a.add_argument("--seed", type=int, help="a settlement's seed to accept; a plan takes none")
    a.add_argument("--free", **free)
    y = sub.add_parser("apply", help="an approved design's places into the tables")
    y.add_argument("code")
    c = sub.add_parser("check", help="every approved design against its tables")
    c.add_argument("code", nargs="?")
    args = ap.parse_args()
    world = maps.world_for(tables.SETTING)
    if args.command == "check":
        found = [f for f in check(world, tables.Brief(world.schema)) if not args.code or f"/region/{args.code}/" in str(f[1])]
        for level, path, msg in found:
            print(f"{level.upper()}: {Path(path).relative_to(tables.ROOT)}: {msg}")
        print(f"{sum(f[0] == 'error' for f in found)} error(s), {sum(f[0] == 'warning' for f in found)} warning(s)")
        return 1 if any(f[0] == "error" for f in found) else 0
    region = world.regions.get(args.code)
    if region is None:
        print(f"ERROR: {args.code} is no region of this setting", file=sys.stderr)
        return 1
    danger = region.rating.upper() == "DANGEROUS"
    if args.command == "apply":
        done = plan.apply(args.code) if danger else settle_apply(region)
        print("\n".join(done) or f"{args.code} holds no approved design")
        return 0
    blocks = [str(n.args[0]) for n in region.files.get("Design", []) if n.name == "Design" and n.args]
    bid = args.block or (blocks[0] if len(blocks) == 1 else None)
    if bid is None and not (danger and blocks):          # a DANGEROUS region's plans are laid out together
        print(f"ERROR: {args.code} holds {'no design' if not blocks else 'designs for ' + ', '.join(blocks) + ': name one'}", file=sys.stderr)
        return 1
    if danger:                                           # a plan is solved by tools/plan.py
        if (bid not in plan.plans_of(region)) if bid else (not plan.plans_of(region)):
            print(f"ERROR: Design {bid or args.code} holds no Room: a DANGEROUS block is designed as a plan (the block-plan skill)", file=sys.stderr)
            return 1
        return plan.main([args.command, args.code] + ([bid] if bid else []) + (["--out", str(args.out)] if getattr(args, "out", None) else [])
                         + (["--free"] if args.free else []))
    if args.command == "solve":
        return settlement.solve(region, bid, args.seeds, args.keep, args.out)
    if args.seed is None:
        print("ERROR: accept takes --seed N", file=sys.stderr)
        return 1
    return settle_accept(region, bid, args.seed)


if __name__ == "__main__":
    sys.exit(main())
