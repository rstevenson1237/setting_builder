#!/usr/bin/env python3
"""Settlements: a SAFE or WILD block laid out from what its design states - its ground, its layouts, its streets and who
watches what.

A design's lines (`patterns/Region_Schema.md`, the `block-design` skill) become artgen's settlement graph, laid out by
`settlement layout` seed by seed. Only the first location and a `Fill` with an `xyz` are pinned; the ground, the streets,
the ties and the wall decide the rest. Each layout is then held to the design: nothing stands in its water, every gate
lies on a street, and each `Watch` is an open line. `tools/design.py` solves, accepts and applies a design through this.
All places are feet from the block's centre, x east and y north; an artgen file's run south.
"""
from __future__ import annotations

import functools
import hashlib
import json
import math
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402
import maps                     # noqa: E402
import space                    # noqa: E402
import tables                   # noqa: E402
import terrain                  # noqa: E402

LAYOUTS = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "block-design" / "layouts"
SIDE = 20                       # feet: a building's side, where its Fill states none
CELLS = (5, 10, 20)             # feet to a cell, the finest that keeps the settlement within the engine's sheet
MOST = 200                      # cells across the engine draws a settlement in, with room for its margin
HOME = (20, 25)                 # feet: a counted Fabric building's front and depth
FACING = {"north": 0, "north-east": 45, "east": 90, "south-east": 135, "south": 180, "south-west": 225, "west": 270, "north-west": 315}
WATER = ("sea", "lake", "pond", "river", "stream")
FLOWS = ("river", "stream")     # drawn along a line, the rest filling an outline
SHAPES = {"round": "circle", "octagon": "octagon"}   # a Room_Shape the engine draws a building in, else a rect
BLOCK_RE, CODE_RE = re.compile(r"[A-Z]{1,2}\.[a-z]"), re.compile(r"[A-Z]{1,2}\.\d+")
Point = tuple[float, float]


def words(v) -> list[str]:
    return [w.strip() for w in str(v or "").split(",") if w.strip()]


def points(v) -> list[Point]:
    """A Plot's `line`, "x,y x,y ..."."""
    return [tuple(float(c) for c in p.split(",")) for p in str(v).split()]


def line_of(name: str, args: list, props: dict, line: int) -> kdl.Node:
    n = kdl.Node(name, line)
    n.args, n.props = list(args), dict(props)
    return n


# -- geometry ---------------------------------------------------------------------------

def inside(p: Point, poly: list[Point]) -> bool:
    return maps.within(poly, *p)


def off(p: Point, a: Point, b: Point) -> float:
    """How far a point lies from a line between two others."""
    if a == b:
        return math.dist(p, a)
    t = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / math.dist(a, b) ** 2
    t = max(0.0, min(1.0, t))
    return math.dist(p, (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))


def crosses(a: Point, b: Point, c: Point, d: Point) -> bool:
    turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def edges(poly: list[Point]) -> list[tuple[Point, Point]]:
    return list(zip(poly, poly[1:] + poly[:1]))


# -- the design's lines -------------------------------------------------------------------

def ready() -> list[str]:
    return sorted(f.stem for f in LAYOUTS.glob("*.md"))


def expand(lines: list[kdl.Node], faults: list[tuple[int, str]]) -> list[kdl.Node]:
    """One block's lines with each Layout's `pattern` written out over its locations. The pattern's street `main` takes the
    layout's id and its `from` and `to`; a line of the block's own for a location changes only what it states."""
    own = {c: n for n in lines if n.name == "Fill" for c in words(n.props.get("locations"))}
    out = [n for n in lines if n.name not in ("Layout", "Fill")]
    fills: dict[str, kdl.Node] = {}
    first = next((words(n.props.get("locations"))[:1] for n in lines if n.name == "Design"), [])
    for lay in (n for n in lines if n.name == "Layout"):
        q, bid, name, i = lay.props, lay.args[0], str(lay.props.get("pattern")), str(lay.props.get("id"))
        if name not in ready():
            faults.append((lay.line, f"pattern {name} is none of a settlement's layouts: {', '.join(ready())}"))
            continue
        got, codes = kdl.fenced((LAYOUTS / f"{name}.md").read_text()), words(q.get("locations"))
        roles = sorted(words(next(n for n in got if n.name == "Design").props.get("locations")), key=lambda r: int(r.split(".")[1]))
        if len(codes) > len(roles):
            faults.append((lay.line, f"pattern {name} holds up to {len(roles)} locations, not {len(codes)}"))
        code = dict(zip(roles, codes))
        street = lambda s: i if s == "main" else f"{i}-{s}"
        named = {str(n.props.get("id")) for n in got if n.name == "Street"}
        for n in (n for n in got if n.name not in ("Design", "Location")):
            p = dict(n.props)
            if n.name == "Fill":
                for r in (r for r in words(p.pop("locations")) if r in code):
                    fills[code[r]] = line_of("Fill", [bid], {**p, "locations": code[r]}, lay.line)
                continue
            if n.name in ("Tie", "Watch"):
                ends = [r for k in ("from", "to") if k in p for r in words(p[k])]
                left = [r for r in ends if r not in code]
                if left and (n.name == "Tie" or str(p["from"]) in left or len(left) == len(ends) - 1):
                    continue
                p.update({k: ", ".join(code[r] for r in words(p[k]) if r in code) for k in ("from", "to")})
            if n.name == "Street":
                p["past"] = ", ".join(code[r.split(":")[0]] + r[len(r.split(":")[0]):] for r in words(p.get("past")) if r.split(":")[0] in code)
                p.update({k: code.get(str(p[k]), street(p[k]) if p[k] in named else p[k]) for k in ("from", "to") if k in p})
                if p["id"] == "main":
                    p.update({k: q[k] for k in ("from", "to") if k in q})
                p["id"] = street(p["id"])
            if n.name == "Fabric":
                p["street"] = street(p.get("street", "main"))
                p["count"] = q.get("homes", p.get("count"))
            out.append(line_of(n.name, [bid], p, lay.line))
        if "facing" in q and codes and first and codes[0] != first[0]:
            out.append(line_of("Tie", [bid], {"from": first[0], "to": codes[0], "bearing": q["facing"]}, lay.line))
    for c, n in own.items():
        fills[c] = line_of("Fill", n.args, {**(fills[c].props if c in fills else {}), **n.props, "locations": c}, n.line)
    return out + list(fills.values())


def place_of(region, lines: list[kdl.Node], bid: str) -> tuple[float, float] | None:
    """Where a design puts its block, from the region's way in: its `slot`'s place, moved by its `xyz`; None where it states neither."""
    node = next((n for n in lines if n.name == "Design" and str(n.args[0]) == bid), None)
    if node is None or not {"slot", "xyz"} & set(node.props):
        return None
    x, y = (space.point_of(node.props.get("xyz")) or [0.0, 0.0])[:2]
    if "slot" not in node.props:
        return x, y
    at = terrain.slot_place(region.code, str(node.props["slot"]))
    return (at[0] + x, at[1] + y) if at else None


class Settle:
    """One block's design as artgen's settlement graph, and what is wrong with its lines."""

    def __init__(self, region, bid: str, lines: list[kdl.Node] | None = None, kinds: dict[str, str] | None = None, wild: bool = False,
                 ground: tuple | None = None):
        """A region's block, or, with `lines` and `kinds` (each location's type), a design of no region."""
        self.bid, self.problems, self.graph, self.pinned = bid, [], None, {}
        every = lines if lines is not None else [n for n in region.files.get("Design", []) if n.args]
        path = region.dir / "Design.md" if region else None
        said: list[tuple[int, str]] = []
        self.node = next((n for n in every if n.name == "Design" and str(n.args[0]) == bid), None)
        if self.node is None:
            self.problems.append((path, f"no Design for {bid}"))
            return
        self.kinds = kinds or {c: str(n.props.get("type")) for c, n in region.locations().items()}
        self.wild = region.rating.upper() == "WILD" if region else wild
        self.locations = words(self.node.props.get("locations"))
        self.lines = expand([n for n in every if n.args and str(n.args[0]) == bid], said)
        mine = lambda name: [n for n in self.lines if n.name == name]
        self.size, self.fill = {}, {}
        for n in mine("Fill"):
            for c in words(n.props["locations"]):
                if c not in self.locations or c not in self.kinds:
                    said.append((n.line, f"{c} is not one of the design's locations in Locations.md"))
                    continue
                self.fill[c], self.size[c] = n.props, (float(n.props.get("width", SIDE)), float(n.props.get("length", SIDE)))
        if unfilled := [c for c in self.locations if c not in self.fill]:
            said.append((self.node.line, f"{', '.join(unfilled)} of {bid} are in no Fill or Layout"))
        self.gates = {c: str(p["facing"]) for c, p in self.fill.items() if "facing" in p}
        self.secret = {c: space.point_of(p.get("xyz")) for c, p in self.fill.items() if self.kinds[c] == "Secret"}   # under the ground: placed, never laid out
        if lost := [c for c, at in self.secret.items() if at is None]:
            said.append((self.node.line, f"{', '.join(lost)}, a Secret, states no xyz in its Fill"))
        self.watches = [(n.line, str(n.props.get("from")), words(n.props.get("to"))) for n in mine("Watch")]
        self.plots = mine("Plot")
        for n in self.plots:
            flows = str(n.props.get("kind")) in FLOWS
            if ("line" if flows else "outline") not in n.props:
                said.append((n.line, f"a {n.props.get('kind')} is drawn along a `line`" if flows else f"a {n.props.get('kind')} fills an `outline`"))
        placed = {str(n.args[0]): place_of(region, every, str(n.args[0])) for n in every if n.name == "Design"} if region else {}
        streets, homes = {}, []
        for k, n in enumerate(mine("Street"), 1):
            streets[str(n.props.get("id", f"s{k}"))] = n
        ways, extra = [], {}
        counted = [n for n in mine("Fabric") if "count" in n.props]
        for n in counted:
            if str(n.props.get("street")) not in streets:
                said.append((n.line, f"Fabric counts its buildings along a street of the design: {', '.join(streets) or 'it has none'}"))

        def end(n, v: str):
            """Where a street starts or ends, as the graph says it."""
            if v in self.gates:
                return {"gate": v}
            if v in streets:
                return {"street": v}
            if v in FACING:
                extra[v] = FACING[v]
                return {"gate": v}
            if v in self.locations:
                return {"building": v}
            if placed.get(v) and placed.get(bid):
                (ax, ay), (bx, by) = placed[bid], placed[v]
                extra[v] = round(math.degrees(math.atan2(bx - ax, by - ay)) % 360, 1)
                return {"gate": v}
            said.append((n.line, f"{v} is no Gate, street, side or location of {bid}, nor another block whose design states its place"))
            return None

        for i, n in streets.items():
            past = []
            for w in words(n.props.get("past")):
                c, _, side = w.partition(":")
                if c not in self.size or c in self.gates or c in self.secret or side not in ("", "left", "right"):
                    said.append((n.line, f"a street runs past the design's buildings, each `code` or `code:left` or `code:right`, not {w}"))
                    continue
                past.append({"id": c, "side": side} if side else c)
            for f in (f for f in counted if str(f.props.get("street")) == i):
                for _ in range(int(f.props["count"])):   # the homes come after the places, along what is left of it
                    homes.append({"id": f"home-{len(homes) + 1}", "w": HOME[0], "h": HOME[1], "kind": str(f.props["kind"])})
                    past.append(homes[-1]["id"])
            ways.append({"id": i, "past": past, **({"kind": str(n.props["kind"])} if "kind" in n.props else {}),
                         **{k: e for k in ("from", "to") if k in n.props and (e := end(n, str(n.props[k])))}})
        ties = []
        for n in mine("Tie"):
            a, b = str(n.props.get("from")), str(n.props.get("to"))
            if a not in self.size or b not in self.size or not {"bearing", "distance"} & set(n.props):
                said.append((n.line, "a Tie joins two of the design's locations, by a bearing, a distance or both"))
            elif a not in self.gates and b not in self.gates:
                ties.append((a, b, space.compass().index(str(n.props["bearing"])) * 22.5 if "bearing" in n.props else None,
                             maps.feet(str(n.props["distance"])) if "distance" in n.props else None))
        for line, a, over in self.watches:
            if bad := [c for c in [a, *over] if c not in self.size]:
                said.append((line, f"a Watch is between the design's locations, not {', '.join(bad)}"))
        if self.locations[0] in {**self.gates, **self.secret}:
            said.append((self.node.line, f"the first location stands at the block's centre, and {self.locations[0]} is a gate or a Secret"))
        self.problems += [(path, f"line {line}: {msg}") for line, msg in said]
        if self.problems:
            return
        for c in (c for c in self.locations if c not in self.secret):   # each place it states
            if (xyz := space.point_of(self.fill[c].get("xyz"))) or c == self.locations[0]:
                self.pinned[c] = tuple((xyz or [0.0, 0.0])[:2])
        held = self.node.props.get("outline")
        ground = space.outline_value(held) if held else ground or (tables.Brief(tables.Schema()).footprint(region.code, bid) if region else None)
        self.ground = space.polygon(ground, 0, 0) if ground else []
        stands = {c: (v, self.size[c]) for c, v in self.pinned.items()}
        way = space.offset(region, region.locations()[self.locations[0]]) or (0.0, 0.0) if region else (0.0, 0.0)
        for b, poly in maps.breaking(region.code) if region else ():   # each block of another region through its ground
            xs, ys = zip(*poly)
            stands[b] = (((min(xs) + max(xs)) / 2 - way[0], (min(ys) + max(ys)) / 2 - way[1]), (max(xs) - min(xs), max(ys) - min(ys)))
        reach = [(v[0] + i * w / 2, v[1] + j * h / 2) for v, (w, h) in stands.values() for i in (-1, 1) for j in (-1, 1)] + self.ground
        west, north = min(x for x, _ in reach), max(y for _, y in reach)
        span = max(max(x for x, _ in reach) - west, north - min(y for _, y in reach), *[2 * d for *_, d in ties if d], *[2 * s for v in self.size.values() for s in v])
        self.cell = k = next((c for c in CELLS if span / c <= MOST), CELLS[-1])
        cells = lambda v: max(1, round(v / k, 1))

        def kind(c: str) -> str:
            t = self.kinds[c]
            if t == "Market" or t == "Gate":
                return "market" if t == "Market" else "yard"
            return "ruin" if self.wild and t == "Ruin" else maps.BUILDING.get(t, "house")

        def building(c: str, size, what: str) -> dict:
            (w, h), at = size, stands.get(c, (None,))[0]
            return {"id": c, "w": cells(w), "h": cells(h), "kind": what,
                    **({"at": {"x": round((at[0] - w / 2 - west) / k, 1), "y": round((north - at[1] - h / 2) / k, 1)}} if at else {})}

        self.graph = {
            "id": bid.replace(".", "-"), "kind": "village", "ground": "sand" if self.wild else "grass", "scale": {"perCell": k, "unit": "ft"}, "margin": 0,
            "buildings": [{**building(c, self.size[c], kind(c)), **({"outside": True} if str(self.fill[c].get("outside")) == "yes" else {}),
                           **({"shape": s} if (s := SHAPES.get(str(self.fill[c].get("shape")))) and kind(c) not in ("market", "yard") else {})}
                          for c in self.locations if c not in self.gates and c not in self.secret]
            + [building(b, size, "square") for b, (_, size) in stands.items() if b not in self.size]
            + [{**h, "w": cells(h["w"]), "h": cells(h["h"])} for h in homes]}
        self.openings = {**{c: FACING[f] for c, f in self.gates.items()}, **extra}
        self.graph["wall"] = {"kind": "palisade", "shape": "hull"} if not self.wild or self.openings else False
        if self.openings:
            self.graph["gates"] = [{"id": g, "bearing": b, "road": False} for g, b in self.openings.items()]
        if ties:
            self.graph["ties"] = [{"a": a, "b": b, "hold": True, **({"bearing": br} if br is not None else {}), **({"distance": round(d / k, 1)} if d else {})}
                                  for a, b, br, d in ties]
        if ways:
            self.graph["streets"] = ways
        if self.ground:
            self.graph["footprint"] = [round(v, 1) for x, y in self.ground for v in ((x - west) / k, (north - y) / k)]

    def run(self, seed: int) -> "Laid | str":
        """The design laid out at a seed, kept under .maps-cache, or why it failed."""
        kept = maps.CACHE / (hashlib.sha256((json.dumps(self.graph, sort_keys=True) + maps.BUILD + str(seed)).encode()).hexdigest() + ".layout.json")
        if not kept.exists():
            with tempfile.TemporaryDirectory() as tmp:
                graph, out = Path(tmp) / "graph.json", Path(tmp) / "out.json"
                graph.write_text(json.dumps(dict(self.graph, seed=seed)))
                done = maps.artgen("settlement", "layout", "--file", out, "--graph", graph, "--seed", seed, "--json", "--force")
                if done.returncode or not done.stdout.startswith("{"):
                    return (done.stderr or done.stdout).strip()
                maps.CACHE.mkdir(exist_ok=True)
                kept.write_text(json.dumps({"map": json.loads(out.read_text()), "report": json.loads(done.stdout)["report"]}))
        return Laid(self, json.loads(kept.read_text()))


class Laid:
    """A design as one seed laid it: every place in feet from the block's centre, x east and y north."""

    def __init__(self, st: Settle, got: dict):
        self.st, m, k = st, got["map"], st.cell
        pin = lambda c: next(e for e in m["buildings"] + m["areas"] if e.get("id") == c.replace(".", "-"))
        first = pin(st.locations[0])
        xs, ys = (first["points"][::2], first["points"][1::2]) if "points" in first else \
            ((first["x"], first["x"] + first["w"]), (first["y"], first["y"] + first["h"]))
        ox, oy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        px, py = st.pinned[st.locations[0]]
        here = lambda x, y: (px + (x - ox) * k, py - (y - oy) * k)
        line = lambda v: [here(x, y) for x, y in zip(v[::2], v[1::2])]
        self.faults = [f for f in got["report"].get("faults", [])]
        code = {c.replace(".", "-"): c for c in st.locations}
        self.boxes, self.angle, self.at, self.homes = {}, {}, {}, []
        for b in m["buildings"]:
            c, w, h, a = here(b["x"] + b["w"] / 2, b["y"] + b["h"] / 2), b["w"] * k, b["h"] * k, b.get("angle", 0)
            r = math.radians(-a)
            box = [(c[0] + x * w / 2 * math.cos(r) - y * h / 2 * math.sin(r), c[1] + x * w / 2 * math.sin(r) + y * h / 2 * math.cos(r))
                   for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            i = code.get(b["id"], b["id"])
            self.boxes[i] = box
            if i in st.size:
                self.at[i], self.angle[i] = c, a
            elif i.startswith("home-"):
                self.homes.append({"kind": b["kind"], "at": c, "w": w, "h": h, "angle": a})
        self.areas = {}
        for a in m["areas"]:
            if (i := code.get(a["id"])) is not None:
                poly = line(a["points"])
                self.areas[i], self.at[i] = poly, (sum(x for x, _ in poly) / len(poly), sum(y for _, y in poly) / len(poly))
        wall = next(iter(m["walls"]), None)
        self.wall = line(wall["points"]) if wall else []
        self.gate = {g: here(*w["at"]) for g, w in zip(st.openings, wall["gates"] if wall else [])}
        self.at.update({c: tuple(at[:2]) for c, at in st.secret.items()})
        self.at.update({c: self.gate[c] for c in st.gates if c in self.gate})
        self.streets = [(r.get("kind", "street"), line(r["points"])) for r in m["roads"] if r.get("origin") == "graph"]

    def missed(self) -> list[str]:
        """What the design states that this layout does not hold."""
        return wet(self.st.plots, self) + self.astray() + [f"line {line}: {a} has no open line to {b}: {' and '.join(hid)} between"
                                           for line, a, over in self.st.watches for b in over if (hid := self.hides(a, b))]

    def astray(self) -> list[str]:
        """Each place on the wrong side of the wall, or across it."""
        if not self.wall:
            return []
        out = []
        for c, poly in {**self.boxes, **self.areas}.items():
            beyond = c in self.st.fill and str(self.st.fill[c].get("outside")) == "yes"
            across = any(crosses(*e, *f) for e in edges(poly) for f in edges(self.wall))
            if across or inside(poly[0], self.wall) == beyond:
                out.append(f"{c} stands {'across' if across else 'inside' if beyond else 'outside'} the wall")
        for _, line in self.streets:
            if any(crosses(*e, *f) and min(math.dist(p, g) for p in e for g in self.gate.values() or [(math.inf, 0)]) > 2 * SIDE
                   for e in zip(line, line[1:]) for f in edges(self.wall)):
                out.append("a street runs through the wall where no gate is")
        return out

    def hides(self, a: str, b: str) -> list[str]:
        """The buildings that stand between two places."""
        p, q = self.at[a], self.at[b]
        return [("a home" if i.startswith("home-") else i) for i, box in self.boxes.items()
                if i not in (a, b) and any(crosses(p, q, *e) for e in edges(box))]

    def score(self) -> int:
        """Out of 100: ten off for each fault the engine reports, and for each thing the design states and this lacks."""
        return max(0, 100 - 10 * (len(self.faults) + len(self.missed())))


def wet(plots: list[kdl.Node], laid: Laid, shift: Point = (0.0, 0.0)) -> list[str]:
    """What of a layout stands in the water its design, or a neighbour's `shift` away, states."""
    along = lambda a, b: [(a[0] + (b[0] - a[0]) * t / 8, a[1] + (b[1] - a[1]) * t / 8) for t in range(8)]
    out = []
    for n in (n for n in plots if str(n.props.get("kind")) in WATER):
        flows = str(n.props["kind"]) in FLOWS
        pts = [(x + shift[0], y + shift[1]) for x, y in (points(n.props["line"]) if flows else shape_of(n))]
        half = float(n.props.get("width", 20)) / 2
        inn = (lambda p: min(off(p, a, b) for a, b in zip(pts, pts[1:])) < half) if flows else (lambda p: inside(p, pts))
        things = {**laid.boxes, **laid.areas, **({"the wall": laid.wall} if laid.wall else {})}
        under = [i for i, poly in things.items() if any(inn(p) for e in edges(poly) for p in along(*e))]
        if under:
            out.append(f"line {n.line}: the {n.props['kind']} runs under {', '.join(under)}")
    return out


def shape_of(n: kdl.Node) -> list[Point]:
    """A Plot's or Void's outline as it lies, round its `xyz`."""
    x, y = (space.point_of(n.props.get("xyz")) or [0.0, 0.0])[:2]
    return space.polygon(space.outline_value(n.props["outline"]), x, y)


# -- a region's designs ---------------------------------------------------------------------

def approved(region, bid: str) -> Laid | None:
    """An approved design as its seed laid it."""
    node = next((n for n in region.files.get("Design", []) if n.name == "Design" and n.args and str(n.args[0]) == bid), None)
    if node is None or not node.props.get("approved") or "seed" not in node.props:
        return None
    st = Settle(region, bid)
    got = st.run(int(node.props["seed"])) if st.graph else None
    return got if isinstance(got, Laid) else None


def faults(region, bid: str) -> list[tuple[str, str]]:
    """What is wrong with one block's design, as (level, message): its lines, and, where it is approved, what its layout misses."""
    st = Settle(region, bid)
    if st.problems:
        return [("error", m) for _, m in st.problems]
    laid = approved(region, bid)
    if laid is None:
        return []
    out = [("warning", f"{bid}: {m}") for m in laid.missed()]
    every, here = region.files.get("Design", []), place_of(region, region.files.get("Design", []), bid)
    for n in (n for n in every if n.name == "Design" and str(n.args[0]) != bid):   # and in a neighbour's water
        there = place_of(region, every, str(n.args[0]))
        if here and there:
            theirs = [p for p in every if p.name == "Plot" and p.args[0] == n.args[0]]
            out += [("warning", f"{bid}: {m}") for m in wet(theirs, laid, (there[0] - here[0], there[1] - here[1]))]
    return out


def solve(region, bid: str, seeds: int, keep: int, folder: Path | None) -> int:
    from concurrent.futures import ThreadPoolExecutor
    st = Settle(region, bid)
    for path, msg in st.problems:
        print(f"ERROR: {path.relative_to(tables.ROOT)}: {msg}", file=sys.stderr)
    if st.graph is None:
        return 1
    folder = folder or Path(tempfile.gettempdir()) / f"design-{bid}"
    folder.mkdir(parents=True, exist_ok=True)
    found = {}
    print("seed  score")
    with ThreadPoolExecutor(4) as pool:
        tried = list(pool.map(st.run, range(1, seeds + 1)))
    for seed, laid in enumerate(tried, 1):
        if isinstance(laid, str):
            print(f"{seed:<4}  -      {laid.splitlines()[0]}")
            continue
        found[seed] = laid
        print(f"{seed:<4}  {laid.score():<5}  {'; '.join(laid.faults + laid.missed()) or 'holds all the design states'}")
    if not found:
        return 1
    body = ""
    kept = sorted(found, key=lambda s: (-found[s].score(), s))[:keep]
    for i, s in enumerate(kept):
        f = folder / f"seed-{s}.json"
        f.write_text(json.dumps(maps.settlement_draft(region, bid, found[s])))
        maps.artgen("settlement", "render", "--file", f, "--format", "svg", "--fit", "800x800px", "--theme", "color", "--out", folder)
        svg = maps.own_ids((folder / f"seed-{s}.color.svg").read_text(), f"s{s}")
        head, rest = svg[:svg.index(">", svg.index("<svg"))], svg[svg.index(">", svg.index("<svg")):]
        svg = re.sub(r'\s(width|height)="[^"]*"', "", head).replace("<svg ", f'<svg x="{i * 820 + 10}" y="40" width="800" height="800" ', 1) + rest
        body += svg[svg.index("<svg"):] + f'<text x="{i * 820 + 10}" y="26" font-family="sans-serif" font-size="20">seed {s} - score {found[s].score()}</text>'
    sheet = folder / "contact.svg"
    sheet.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{len(kept) * 820 + 10}" height="860" style="background:#fff">{body}</svg>')
    print(f"\n{len(found)} of {seeds} seeds laid out. Contact sheet: {sheet}\nThen: python3 tools/design.py accept {region.code} {bid} --seed N")
    return 0


def places(laid: Laid) -> list[str]:
    """The Place lines of a layout."""
    out = []
    for c in laid.st.locations:
        (x, y), (w, h), shape = laid.at[c], laid.st.size[c], str(laid.st.fill[c].get("shape", "rect"))
        turned = laid.angle.get(c, 0) % 360
        out.append(f'Place {c} xyz="{round(x)},{round(y)}" outline="{f"circle {w / 2:g}" if shape == "round" else f"rect {w:g} {h:g}"}" shape={shape}'
                   + (f" angle={round(turned)}" if round(turned) else ""))
    return out


@functools.cache
def try_layouts() -> list[tuple[Path, str]]:
    """What is wrong with the ready layouts: a line that does not read, or a design of its own no seed lays out whole."""
    out = []
    for f in sorted(LAYOUTS.glob("*.md")):
        lines = kdl.fenced(f.read_text())
        kinds = {c: str(n.props["type"]) for n in lines if n.name == "Location" for c in [str(n.args[0])]}
        lines = [n for n in lines if n.name != "Location"]
        for s in [n for n in lines if n.name == "Street"]:      # as a layout's street runs through a block
            s.props.setdefault("from", "north")
            s.props.setdefault("to", "south")
        st = Settle(None, "P.a", lines, kinds)
        if st.problems:
            out += [(f, m) for _, m in st.problems]
            continue
        tried = []
        for s in (1, 2, 3):
            tried.append(st.run(s))
            if isinstance(tried[-1], Laid) and tried[-1].score() == 100:
                break
        else:
            out.append((f, "no seed of three lays it out whole: " + "; ".join(t.splitlines()[0] if isinstance(t, str) else ", ".join(t.faults + t.missed())
                                                                             for t in tried)))
    return out
