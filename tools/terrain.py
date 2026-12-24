#!/usr/bin/env python3
"""The design of a sheet's ground, `setting/Terrain.md`, laid out before any location is written.

  python3 tools/terrain.py solve [--again REGION[.landform] ...] [--out DIR]
  python3 tools/terrain.py check
  python3 tools/terrain.py slots [REGION]

solve    Gives each Landform that states none its `at` and `turn`, as near its region's and its own preferences as the
         ground allows, and writes them into its line, which holds it there from then on; says what gave, how the
         regions are joined, and what each Sight sees. --again places one landform, or a region's, afresh. --out draws
         the design as `[Sheet]-design.svg`: the regions, the landforms with their slots, and the ways between them.
check    What is wrong with the design, without writing.
slots    Each landform's slots, where they lie and what suits them.

A place in this file is in squares of the sheet, "column,row" from its north-west corner, as Sheets.md's way ins. A
landform's own lines, in the `terrain-design` skill's landforms/, are in squares from its middle: across, then out -
to sea, over the border, or the way it faces. `maps.py place` turns the design into the ground artgen draws.
"""
from __future__ import annotations

import argparse
import functools
import math
import re
import sys
from collections import deque
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402
import tables                   # noqa: E402

LANDFORMS = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "terrain-design" / "landforms"
FILE = "Terrain.md"
FINE = 4                        # cells to a square the ground is laid out in
WANDER = 0.45                   # squares a stated coast or border strays from its line, so none runs straight
SHELF = 3                       # squares from land the sea stays shallow
SIZES = (1.0, 0.9, 0.8, 0.7)    # what a landform is tried at where it does not fit
KEEP = ("side", "near", "size", "pack")   # what a region holds to longest, first to last
WEIGHT = (8, 4, 2, 1)           # what each is worth, by its place in that order
LEAST = 4                       # cells: a scrap of ground smaller is given to what lies round it
WET = ("water", "deep")
SPREAD = 1.0                    # squares kept between two landforms' middles and each other's ground
PAIR = re.compile(r"-?\d+(?:\.\d+)?,-?\d+(?:\.\d+)?")
SLOT = re.compile(r"([A-Z]+)\.([a-z][\w-]*)\.([a-z][\w-]*)")
ALSO = re.compile(r"(\w+) (\d+)%(?: (centre|edges|even))?")
SIDE = ((1, 0), (-1, 0), (0, 1), (0, -1))


def pairs(text) -> list[tuple[float, float]]:
    return [tuple(float(v) for v in p.split(",")) for p in PAIR.findall(str(text))]


def spans(text) -> tuple[float, float] | None:
    """A height's low and high, in feet."""
    import maps
    m = tables.SPAN_RE.fullmatch(str(text or ""))
    return tuple(maps.feet(f"{v} {m.group(3)}") for v in (m.group(1), m.group(2) or m.group(1))) if m else None


@dataclass
class Piece:
    ground: str | None
    height: tuple[float, float] | None
    over: str | None
    ring: list[tuple[float, float]]


@dataclass
class Pattern:
    on: str
    pieces: list[Piece]
    slots: dict[str, kdl.Node]


@dataclass
class Form:
    """One landform of the design, and where it lies."""
    region: str
    id: str
    node: kdl.Node
    pattern: Pattern
    at: tuple[float, float] | None = None
    turn: float = 0.0
    size: float = 1.0
    said: list[str] = field(default_factory=list)

    def to_sheet(self, u: float, v: float, at=None, turn=None, size=None) -> tuple[float, float]:
        """A point of the landform, across and out, on the sheet."""
        x, y = at or self.at
        a, k = math.radians(self.turn if turn is None else turn), size or self.size
        return x + k * (u * math.cos(a) + v * math.sin(a)), y + k * (u * math.sin(a) - v * math.cos(a))


@functools.cache
def pattern(name: str) -> Pattern | None:
    path = LANDFORMS / f"{name}.md"
    return read_pattern(kdl.fenced(path.read_text())) if path.exists() else None


def read_pattern(nodes: list[kdl.Node]) -> Pattern:
    head = next(n for n in nodes if n.name == "Landform")
    pieces = []
    for n in (n for n in nodes if n.name == "Piece"):
        shape, (ox, oy) = str(n.props["outline"]), (pairs(n.props.get("at", "0,0")) or [(0, 0)])[0]
        if shape.startswith("circle"):
            r = float(shape.split()[1])
            ring = [(r * math.cos(k * math.pi / 12), r * math.sin(k * math.pi / 12)) for k in range(24)]
        else:
            ring = pairs(shape)
        pieces.append(Piece(n.props.get("ground"), spans(n.props.get("height")), n.props.get("over"),
                            [(x + ox, y + oy) for x, y in ring]))
    return Pattern(str(head.props["on"]), pieces, {str(n.props["id"]): n for n in nodes if n.name == "Slot"})


def inside(ring: list[tuple[float, float]], x: float, y: float) -> bool:
    odd, (ax, ay) = False, ring[-1]
    for bx, by in ring:
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            odd = not odd
        ax, ay = bx, by
    return odd


class Terrain:
    """One sheet's design, read from Terrain.md, and the ground it lays out."""

    def __init__(self, sheet, nodes: list[kdl.Node], brief: tables.Brief):
        self.sheet, self.nodes, self.brief = sheet, nodes, brief
        self.w, self.h = sheet.cols * FINE, sheet.rows * FINE
        self.problems: list[tuple[int, str]] = []
        self.gave: list[str] = []
        named = lambda kind: [n for n in nodes if n.name == kind]
        self.lands = [n for n in named("Land") if n.args and str(n.args[0]) == sheet.name]
        self.areas = {str(n.args[0]): n for n in named("Area") if n.args and str(n.args[0]) in sheet.codes}
        self.rivers = [n for n in named("River") if n.args and str(n.args[0]) in self.areas]
        self.crossings = [n for n in named("Crossing") if n.args and str(n.args[0]) in self.areas]
        self.sights = [n for n in named("Sight") if n.args and str(n.args[0]) in self.areas]
        self.forms: dict[tuple[str, str], Form] = {}
        for n in named("Landform"):
            code = str(n.args[0]) if n.args else ""
            if code not in self.areas:
                self.problems.append((n.line, f"Landform opens with a region that holds an Area on {sheet.name}, not {code!r}"))
                continue
            p, key = pattern(str(n.props.get("pattern", ""))), (code, str(n.props.get("id", "")))
            if p is None:
                self.problems.append((n.line, f"no landform {n.props.get('pattern')!r}: {', '.join(sorted(f.stem for f in LANDFORMS.glob('*.md')))}"))
            elif key in self.forms:
                self.problems.append((n.line, f"{code} has two landforms {key[1]!r}"))
            else:
                f = self.forms[key] = Form(code, key[1], n, p, size=float(n.props.get("size", 1)))
                if "at" in n.props and "turn" in n.props:
                    f.at, f.turn = pairs(n.props["at"])[0], float(n.props["turn"])
        for c in sheet.codes:
            if c not in self.areas:
                self.problems.append((0, f"region {c} is on {sheet.name} and has no Area"))
        if not self.lands:
            self.problems.append((0, f"no Land line for {sheet.name}"))
        if not self.problems:
            self._check_links()
        if not self.problems:
            self._land()

    def _check_links(self):
        """Every landform, slot and region a line names is one the design holds."""
        for f in self.forms.values():
            near, over = f.node.props.get("near"), f.node.props.get("with")
            if near and tuple(str(near).split(".")) not in self.forms:
                self.problems.append((f.node.line, f"{f.region}.{f.id} is near {near}, which is no landform: [Region].[id]"))
            if (f.pattern.on == "border") != (over is not None) or over is not None and str(over) not in self.areas:
                self.problems.append((f.node.line, f"{f.region}.{f.id}: a landform on a border, and no other, names the region over it as `with`"))
        for n in self.rivers + self.crossings + self.sights:
            for k in ("through", "by", "from", "to"):
                for s in str(n.props.get(k, "")).replace(", ", " ").split():
                    if n.name == "Crossing" and k == "to":
                        if s not in self.areas or s == str(n.args[0]):
                            self.problems.append((n.line, f"Crossing to {s!r}, which is not another region with an Area"))
                    elif not PAIR.fullmatch(s) and s != "open":
                        m = SLOT.fullmatch(s)
                        if not m or (m[1], m[2]) not in self.forms or m[3] not in self.forms[m[1], m[2]].pattern.slots:
                            self.problems.append((n.line, f"{n.name} {k} names {s!r}, which is no slot: [Region].[landform].[slot]"))

    # -- the ground, cell by cell -------------------------------------------------------

    def centre(self, c: tuple[int, int]) -> tuple[float, float]:
        return (c[0] + 0.5) / FINE, (c[1] + 0.5) / FINE

    def cell(self, x: float, y: float) -> tuple[int, int]:
        return math.floor(x * FINE), math.floor(y * FINE)

    def cells_in(self, ring: list[tuple[float, float]]):
        xs, ys = [p[0] for p in ring], [p[1] for p in ring]
        for cy in range(max(0, math.floor(min(ys) * FINE)), min(self.h, math.ceil(max(ys) * FINE) + 1)):
            for cx in range(max(0, math.floor(min(xs) * FINE)), min(self.w, math.ceil(max(xs) * FINE) + 1)):
                if inside(ring, *self.centre((cx, cy))):
                    yield cx, cy

    def _land(self):
        """The land, and each square of it a region's: the first Area holding it, else the nearest; before any landform."""
        wave = [(0.9, 0.5, 0.3), (0.4, 1.1, 1.7), (1.9, -1.3, 4.1), (2.3, 2.1, 2.2)]
        def strayed(x, y):
            dx = sum(math.sin(a * x + b * y + p) for a, b, p in wave) / 2
            dy = sum(math.sin(b * x - a * y + p + 2) for a, b, p in wave) / 2
            return x + WANDER * dx, y + WANDER * dy
        at = {(cx, cy): strayed(*self.centre((cx, cy))) for cx in range(self.w) for cy in range(self.h)}
        coasts = [pairs(n.props["coast"]) for n in self.lands]
        self.land = {c for c, p in at.items() if any(inside(r, *p) for r in coasts)}
        rings = {code: pairs(n.props["outline"]) for code, n in self.areas.items()}
        self.owner = {c: next((k for k, r in rings.items() if inside(r, *at[c])), None) for c in self.land}
        todo = deque(c for c, k in self.owner.items() if k)
        while todo:
            c = todo.popleft()
            for dx, dy in SIDE:
                if (n := (c[0] + dx, c[1] + dy)) in self.owner and self.owner[n] is None:
                    self.owner[n] = self.owner[c]
                    todo.append(n)
        for c in [c for c, k in self.owner.items() if k is None]:       # an islet no Area reaches
            self.owner[c] = min(rings, key=lambda k: min(math.dist(q, self.centre(c)) for q in rings[k]))
        self.held = {k: {c for c, o in self.owner.items() if o == k} for k in self.areas}
        for k, cells in self.held.items():
            if not cells:
                self.problems.append((self.areas[k].line, f"Area {k} holds no land"))

    def _edge(self, of: set, beside) -> list[tuple[tuple[float, float], float]]:
        """Each point of a region's edge with what `beside` holds, and the way out over it, in degrees from north."""
        out = []
        for c in of:
            if any(beside((c[0] + dx, c[1] + dy)) for dx, dy in SIDE):
                n = [(dx, dy) for dx in range(-6, 7) for dy in range(-6, 7)
                     if dx * dx + dy * dy <= 36 and beside((c[0] + dx, c[1] + dy))]
                vx, vy = sum(p[0] for p in n), sum(p[1] for p in n)
                if vx or vy:
                    out.append((self.centre(c), math.degrees(math.atan2(vx, -vy)) % 360))
        return out

    # -- where each landform lies -------------------------------------------------------

    def solve(self, again: list[str] = ()) -> list[Form]:
        """Places every landform that has no place, or that `again` names. Returns those it placed."""
        loose = [f for f in self.forms.values() if f.at is None or any(a in (f.region, f"{f.region}.{f.id}") for a in again)]
        for f in loose:
            f.at = None
        order = sorted(loose, key=lambda f: (("border", "coast", "inland").index(f.pattern.on), "side" not in f.node.props))
        for turn in range(3):                    # each in turn, then again with the rest where they are
            for f in order:
                self._place(f, last=turn == 2)
        return loose

    def _candidates(self, f: Form):
        code = f.region
        if f.pattern.on == "coast":
            return self._edge(self.held[code], lambda c: c not in self.land)
        if f.pattern.on == "border":
            other = self.held[str(f.node.props["with"])]
            return self._edge(self.held[code], lambda c: c in other)
        turns = [float(f.node.props["turn"])] if "turn" in f.node.props else range(0, 360, 45)
        return [(self.centre(c), t) for c in self.held[code] if c[0] % 2 == 0 and c[1] % 2 == 0 for t in turns]

    def _place(self, f: Form, last: bool):
        """One landform where it costs least, the others where they are."""
        want = str(self.areas[f.region].props.get("keep", "")).replace(",", " ").split()
        rank = want + [k for k in KEEP if k not in want]
        worth = {k: WEIGHT[i] for i, k in enumerate(rank)}
        mine = self.held[f.region]
        cx, cy = (sum(c[i] for c in mine) / len(mine) / FINE for i in (0, 1))
        reach = math.sqrt(len(mine) / math.pi) / FINE
        side = f.node.props.get("side")
        pack = str(self.areas[f.region].props.get("pack", "even"))
        compass = list(tables.Schema().setting_enums["Compass"]) if side else []
        near = self.forms.get(tuple(str(f.node.props.get("near", "")).split(".")))
        others = [o for o in self.forms.values() if o is not f and o.at]
        rings = [(p, [(sum(q[0] for q in p.ring) / len(p.ring), sum(q[1] for q in p.ring) / len(p.ring))] + p.ring[::2])
                 for p in f.pattern.pieces]
        marks = [tuple(pairs(n.props["at"])[0]) for n in f.pattern.slots.values()]
        bare = [(q, str(n.props.get("ground")) in WET) for q, n in zip(marks, f.pattern.slots.values())   # no piece makes its ground
                if not any(inside(p.ring, *q) for p in f.pattern.pieces if not p.over)]
        spots = [(o, [o.to_sheet(*q) for p in o.pattern.pieces if not p.over for q in p.ring[::3]] +
                  [o.to_sheet(*pairs(n.props["at"])[0]) for n in o.pattern.slots.values()]) for o in others]
        stated = pairs(f.node.props["at"])[0] if "at" in f.node.props and "turn" not in f.node.props else None
        best = None
        for at, turn in self._candidates(f):
            soft, tell = 0.0, []
            if stated:
                soft += 20 * math.dist(at, stated)
            if side:
                a = math.degrees(math.atan2(at[0] - cx, cy - at[1]))
                off = abs((a - compass.index(str(side)) * 22.5 + 180) % 360 - 180)
                far = math.dist(at, (cx, cy)) / reach
                soft += worth["side"] * (max(0, off - 20) / 30 + max(0, 0.6 - far))
                if off > 60:
                    tell.append(f"side {side}")
            if near and near.at:
                d = math.dist(at, near.at)
                soft += worth["near"] * d / reach
                if d > max(6, reach):
                    tell.append(f"near {f.node.props['near']}")
            if f.pattern.on == "inland" and pack != "even":
                far = math.dist(at, (cx, cy)) / reach
                soft += worth["pack"] * (far if pack == "centre" else max(0, 1 - far))
            if others:                           # spread, a little, whatever else is asked
                soft += 0.5 * worth["pack"] * max(0, 1 - min(math.dist(at, o.at) for o in others) / max(reach, 1))
            if best and soft >= best[0]:
                continue
            for i, scale in enumerate(SIZES):
                size = float(f.node.props.get("size", 1)) * scale
                cost = soft + i * worth["size"]
                if best and cost >= best[0]:
                    break
                put = lambda q: f.to_sheet(*q, at=at, turn=turn, size=size)
                for p, qs in rings:
                    for q in qs:
                        x, y = put(q)
                        c = self.cell(x, y)
                        if not (0.5 <= x <= self.sheet.cols - 0.5 and 0.5 <= y <= self.sheet.rows - 0.5):
                            cost += 6
                        elif p.over == "water" and q[1] > 0.5 and c in self.land:
                            cost += 1.5
                        elif p.over is None and c in self.land and c not in mine and f.pattern.on != "border":
                            cost += 1.5
                        elif f.pattern.on != "coast" and c not in self.land:
                            cost += 3
                for q in marks:
                    if (c := self.cell(*put(q))) in self.land and c not in mine and f.pattern.on != "border":
                        cost += 2
                cost += sum(5 for q, wet in bare if (self.cell(*put(q)) in self.land) == wet)
                for o, theirs in spots:
                    gap = math.dist(at, o.at)
                    if gap < 9:
                        span = max(math.hypot(*q) for p, qs in rings for q in qs) * size
                        for x, y in theirs:
                            if math.dist((x, y), at) < span + SPREAD:
                                dx, dy, a = (x - at[0]) / size, (y - at[1]) / size, math.radians(turn)
                                u, v = dx * math.cos(a) + dy * math.sin(a), dx * math.sin(a) - dy * math.cos(a)
                                cost += 4 * any(inside(p.ring, u, v) for p in f.pattern.pieces if not p.over)
                        cost += 6 * sum(1 for q in marks for p in o.pattern.pieces
                                        if p.over != "water" and inside([o.to_sheet(*r) for r in p.ring], *put(q))) if gap < 6 else 0
                if best is None or cost < best[0]:
                    best = (cost, at, turn, size, tell + ([f"size, set at {size:g}"] if i else []), cost - soft - i * worth["size"])
        if best is None:
            self.problems.append((f.node.line, f"{f.region}.{f.id} finds no ground: {f.region} has no {f.pattern.on} for it"))
            return
        f.at, f.turn, f.size = (round(best[1][0], 1), round(best[1][1], 1)), round(best[2] / 5) * 5 % 360, best[3]
        if last:
            self.gave += [f"{f.region}.{f.id} gave up {t}" for t in best[4]]
            if best[5] > 8:
                self.gave.append(f"{f.region}.{f.id} is crowded: it overlaps a neighbour, a border or the coast (strain {best[5]:.0f})")

    # -- what the design lays out --------------------------------------------------------

    @functools.cached_property
    def ground(self) -> dict[tuple[int, int], tuple]:
        """What each cell is to be: (region or None, the landform or None, its piece, terrain, height)."""
        out = {}
        for code, n in self.areas.items():
            g = self.asked(code)
            for c in self.held[code]:
                out[c] = (code, None, 0, *g)
        taken = {c for f in self.forms.values() if f.at for p in f.pattern.pieces for c in self.cells_in([f.to_sheet(*q) for q in p.ring])}
        for code, n in self.areas.items():
            self._strew(code, str(n.props.get("also", "")), out, taken)
        placed = [f for f in self.forms.values() if f.at]
        for f, spread in [(f, True) for f in placed] + [(f, False) for f in placed]:   # what follows the ground, then what makes it
            base = self.asked(f.region)
            for i, p in enumerate(f.pattern.pieces):
                if bool(p.over) != spread:
                    continue
                for c in self.cells_in([f.to_sheet(*q) for q in p.ring]):
                    was = out.get(c)
                    wet = was is None or was[3] in WET
                    if p.over and (p.over == "water") != wet or p.over == "land" and was[0] != f.region:
                        continue
                    ground = p.ground or f.node.props.get("ground") or base[0]
                    out[c] = (f.region, f.id, i + 1, ground, None if ground in WET else p.height or base[1])
        for gap in holes(set(out)):             # a scrap of sea shut in by land is land
            if len(gap) < FINE ** 2:
                x, y = min(gap)
                out.update(dict.fromkeys(gap, out[x - 1, y]))
        return out

    def _strew(self, code: str, also: str, out: dict, taken: set):
        """A region's other terrains, each in patches over its share of the ground no landform takes."""
        free = self.held[code] - taken
        depth, todo = {c: 0 for c in free if any((c[0] + dx, c[1] + dy) not in free for dx, dy in SIDE)}, deque()
        todo.extend(depth)
        while todo:
            c = todo.popleft()
            for dx, dy in SIDE:
                if (q := (c[0] + dx, c[1] + dy)) in free and q not in depth:
                    depth[q] = depth[c] + 1
                    todo.append(q)
        most, whole_of = max(depth.values(), default=0) or 1, len(free)
        for i, (terrain, share, pack) in enumerate(ALSO.findall(also)):
            def worth(c, i=i, pack=pack):
                x, y = self.centre(c)
                wave = sum(math.sin(a * x + b * y + 1.7 * i + p) for a, b, p in ((0.9, 0.7, 0.2), (-0.8, 1.2, 2.1), (1.7, -0.4, 4.4))) / 3
                return wave + {"edges": -2, "centre": 2}.get(pack, 0) * depth[c] / most
            for c in sorted(free, key=lambda c: (-worth(c), c))[:round(whole_of * int(share) / 100)]:
                out[c] = (code, None, i + 1, terrain, self.asked(code)[1])
                free.discard(c)

    def asked(self, code: str) -> tuple[str, tuple[float, float] | None]:
        n = next((c for c in self.brief.regions[code].children if c.name == "ground"), None)
        return (str(n.args[0]), spans(n.props.get("height"))) if n else ("grass", None)

    def slots(self) -> dict[str, tuple[float, float, kdl.Node]]:
        """Each slot by its name, C.cove.beach: where it lies on the sheet, and its line."""
        return {f"{f.region}.{f.id}.{k}": (*f.to_sheet(*pairs(n.props["at"])[0]), n)
                for f in self.forms.values() if f.at for k, n in f.pattern.slots.items()}

    def spot(self, name: str) -> tuple[float, float]:
        if PAIR.fullmatch(name):
            return pairs(name)[0]
        return self.slots()[name][:2]

    def outlines(self) -> dict[str, list[float]]:
        """Each region's border as a poly on the sheet: its land and the water its landforms hold."""
        import maps
        own: dict[tuple[int, int], str] = {}
        for (cx, cy), g in self.ground.items():
            if cx % 2 and cy % 2:
                own[cx // 2, cy // 2] = g[0]
        out = {}
        for code in self.areas:
            mine = {c for c, k in own.items() if k == code}
            if mine:
                body = max(split(mine), key=len)
                out[code] = [v / (FINE / 2) for v in smooth(maps.unpinched(filled(body), max(body, key=lambda q: deep(q, body))))]
        return out

    def requirements(self) -> list[dict]:
        """The design as what artgen is asked for: the sea, each region's ground, each landform's, then the rivers."""
        ground, out = self.ground, []
        sea = {(x, y) for x in range(self.w) for y in range(self.h)} - set(ground)
        near, edge = set(), [c for c in ground if ground[c][3] not in WET]
        depth, todo = dict.fromkeys(edge, 0), deque(edge)
        while todo:
            c = todo.popleft()
            for dx, dy in SIDE:
                n = (c[0] + dx, c[1] + dy)
                if n not in depth and 0 <= n[0] < self.w and 0 <= n[1] < self.h and depth[c] < SHELF * FINE:
                    depth[n] = depth[c] + 1
                    todo.append(n)
        near = sea & set(depth)
        groups: dict[tuple, set] = {("sea", "water", None, 0): near, ("sea", "deep", None, 0): sea - near}
        rises: dict[tuple, set] = {}                 # a region's own height is one over all its own ground
        for c, (code, form, i, terrain, height) in ground.items():
            if form is None and height:
                rises.setdefault((f"{code}-ground", height), set()).add(c)
                height = None
            groups.setdefault((f"{code}-{form or ('also' if i else 'ground')}", terrain, height, i), set()).add(c)
        share = {code: (str(n.props["share"]) if n is not None and "share" in n.props else "80%")
                 for code in self.areas for n in [next((c for c in self.brief.regions[code].children if c.name == "ground"), None)]}
        rise = lambda rid, area, height, want: out.append({
            "id": rid, "kind": "height", "origin": "tables", "area": area, "low": round(height[0]), "high": round(height[1]),
            "share": want, "blend": 0.5})
        for (name, height), cells in sorted(rises.items()):
            for k, one in enumerate(q for p in split(cells) for q in whole(p)):
                rise(f"{name}-height-{k + 1}", {"poly": [v / FINE for v in smooth(one)]}, height, 0.7 if len(one) >= FINE * FINE else 0.01)
        order = lambda k: (k[0] != "sea", not k[0].endswith("-ground"), k[1] not in WET, k[3])
        for key in sorted(groups, key=order):
            name, terrain, height, i = key
            code, base = name.split("-")[0], name.endswith("-ground")
            pieces = [p for p in split(groups[key]) if len(p) >= LEAST]
            for k, one in enumerate(q for p in sorted(pieces, key=len, reverse=True) for q in whole(p)):
                area = {"poly": [v / FINE for v in smooth(one)]}
                big = len(one) >= FINE * FINE
                rid = f"{name}{f'-{i}' if i else ''}-{terrain}-{k + 1}"
                want = int(share[code][:-1]) / 100 if base else 0.8 if name == "sea" else 0.5
                out.append({"id": rid, "kind": "terrain", "origin": "tables", "terrain": terrain, "area": area,
                            "share": want if big else 0.01, "blend": 0.5})
                if height:
                    rise(f"{rid}-height", area, height, 0.5 if big else 0.01)
        for i, n in enumerate(self.rivers):
            pts = self.river(n)
            out.append({"id": f"{n.args[0]}-river-{i + 1}", "kind": "path", "path": "stream", "origin": "tables",
                        "points": [round(v, 1) for p in pts for v in p], "tolerance": 1, "delta": True})
        return out

    def river(self, n: kdl.Node) -> list[tuple[float, float]]:
        import maps
        pts = [self.spot(s) for s in str(n.props["through"]).replace(", ", " ").split()]
        return maps.meander(pts, n.line)

    # -- what it is like to cross ---------------------------------------------------------

    def report(self) -> list[tuple[str, str]]:
        """What the laid-out design gets wrong, then what a referee would want to know of it."""
        out, ground = [], self.ground
        name = lambda c: ground[c][3] if c in ground else "water"
        for s, (x, y, n) in self.slots().items():
            got, want = name(self.cell(x, y)), n.props.get("ground")
            region = ground.get(self.cell(x, y), (None,))[0]
            if want and got != want or not want and got in WET:
                out.append(("error", f"slot {s} lies on {got}, and it is a place on {want or 'land'}: move or turn its landform"))
            elif region not in (None, s.split(".")[0]) and self.forms[tuple(s.split(".")[:2])].pattern.on != "border":
                out.append(("warning", f"slot {s} lies in {region}"))
        for n in self.rivers:
            if name(self.cell(*self.river(n)[-1])) not in WET:
                out.append(("error", f"line {n.line}: the river of {n.args[0]} ends on dry ground: end it at water"))
        for code, n in self.areas.items():
            line = next((c for c in self.brief.regions[code].children if c.name == "ground"), None)
            mine = [g[3] for g in ground.values() if g[0] == code and g[3] not in WET]
            want = int(str(line.props.get("share", "80%"))[:-1]) if line is not None else 0
            if (got := round(100 * mine.count(self.asked(code)[0]) / len(mine))) < want:
                out.append(("error", f"{code} is {got}% {self.asked(code)[0]}, where Brief.md line {line.line} asks {want}%"))
        joined: dict[str, set] = {k: set() for k in self.areas}
        beside = {frozenset((ground[c][0], ground[q][0])) for c in ground for dx, dy in SIDE
                  if (q := (c[0] + dx, c[1] + dy)) in ground and ground[q][0] != ground[c][0]}
        ways = set()
        for n in self.crossings:
            a, b = str(n.args[0]), str(n.props["to"])
            joined[a].add(b), joined[b].add(a), ways.add(frozenset((a, b)))
            if frozenset((a, b)) not in beside and str(n.props.get("kind")) != "water":
                out.append(("error", f"line {n.line}: {a} and {b} share no border to cross"))
        loose, seen, parts = set(self.areas), set(), 0
        while loose - seen:
            parts, todo = parts + 1, [min(loose - seen)]
            while todo:
                k = todo.pop()
                if k not in seen:
                    seen.add(k)
                    todo += joined[k] - seen
        if self.crossings:
            out += [("note", f"{k} has one way out, to {', '.join(v) or 'nowhere'}") for k, v in joined.items() if len(v) < 2]
            if parts > 1:
                out.append(("error", f"the regions fall into {parts} parts no Crossing joins"))
            out.append(("note", f"{len(self.areas)} regions, {len(ways)} joined pairs, {len(ways) - len(self.areas) + parts} loop(s)"))
        return out


# -- cells as polygons -------------------------------------------------------------------

def split(cells: set) -> list[set]:
    """The pieces of a set of cells, each joined edge to edge."""
    import maps
    out, left = [], set(cells)
    while left:
        out.append(maps.piece(left, min(left)))
        left -= out[-1]
    return out


def deep(c, cells: set) -> int:
    return sum((c[0] + dx, c[1] + dy) in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1))


def holes(cells: set) -> list[set]:
    """The cells a piece closes in and does not hold."""
    x0, x1 = min(c[0] for c in cells) - 1, max(c[0] for c in cells) + 1
    y0, y1 = min(c[1] for c in cells) - 1, max(c[1] for c in cells) + 1
    rest = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)} - cells
    import maps
    return split(rest - maps.piece(rest, (x0, y0)))


def filled(cells: set) -> set:
    return cells.union(*holes(cells))


def whole(cells: set) -> list[set]:
    """A piece as pieces without a hole, each a simple poly: cut in two through the middle of its first hole."""
    import maps
    todo, out = [cells], []
    while todo:
        one = todo.pop()
        if len(one) < LEAST:
            continue
        if (gaps := holes(one)):
            big = max(gaps, key=len)
            if len(big) < LEAST:
                todo.append(one | big)
                continue
            col = sorted(c[0] for c in big)[len(big) // 2]
            todo += split({c for c in one if c[0] <= col}) + split({c for c in one if c[0] > col})
            continue
        out.append(maps.unpinched(one, max(one, key=lambda q: deep(q, one))))
    return out


def smooth(cells: set) -> list[float]:
    """The outline of cells through the middle of each of its sides, so a stair of squares reads as a slope."""
    sides = {}
    for x, y in cells:
        for a, b, n in (((x, y), (x + 1, y), (x, y - 1)), ((x + 1, y), (x + 1, y + 1), (x + 1, y)),
                        ((x + 1, y + 1), (x, y + 1), (x, y + 1)), ((x, y + 1), (x, y), (x - 1, y))):
            if n not in cells:
                sides[a] = b
    start = at = min(sides)
    ring = []
    while True:
        to = sides[at]
        ring.append(((at[0] + to[0]) / 2, (at[1] + to[1]) / 2))
        at = to
        if at == start:
            break
    n = len(ring)
    turns = lambda a, b, c: abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > 1e-9
    return [v for i in range(n) if turns(ring[i - 1], ring[i], ring[(i + 1) % n]) for v in ring[i]]


# -- the file ------------------------------------------------------------------------------

def nodes_of(setting: Path) -> list[kdl.Node]:
    path = setting / FILE
    return kdl.fenced(path.read_text()) if path.exists() else []


@functools.cache
def _load(setting: Path, brief_path: Path, text: str, name: str) -> Terrain:
    import maps
    brief = tables.Brief(tables.Schema(brief=brief_path), brief_path)
    return Terrain(maps.Sheet(name, brief.sheets[name]), kdl.fenced(text), brief)


def load(name: str, setting: Path = tables.SETTING, brief_path: Path = tables.BRIEF) -> Terrain | None:
    """A sheet's design as Terrain.md holds it, read once a run for each state of the file."""
    path = setting / FILE
    if not path.exists() or not any(n.name == "Land" and n.args and str(n.args[0]) == name for n in nodes_of(setting)):
        return None
    return _load(setting, brief_path, path.read_text(), name)


@functools.cache
def _places(text: str) -> tuple[dict[str, tuple[float, float]], dict[str, tuple[float, float]], dict[str, float]]:
    """Each slot's square and each region's way in, from the lines alone, and each region's sheet's square in feet."""
    import maps
    nodes = kdl.fenced(text)
    ins = {str(n.args[0]): pairs(n.props["in"])[0] for n in nodes if n.name == "Area" and n.args and "in" in n.props}
    slots = {}
    for n in nodes:
        p = pattern(str(n.props.get("pattern"))) if n.name == "Landform" else None
        if p and "at" in n.props and "turn" in n.props:
            f = Form(str(n.args[0]), str(n.props["id"]), n, p, pairs(n.props["at"])[0], float(n.props["turn"]),
                     float(n.props.get("size", 1)))
            slots.update({f"{f.region}.{f.id}.{k}": f.to_sheet(*pairs(s.props["at"])[0]) for k, s in p.slots.items()})
    square = {}
    for name, node in tables.Brief(tables.Schema()).sheets.items():
        sheet = maps.Sheet(name, node)
        square.update({c: min(sheet.square, square.get(c, math.inf)) for c in sheet.codes})
    return slots, ins, square


def slot_place(code: str, slot: str, setting: Path = tables.SETTING) -> tuple[float, float] | None:
    """A slot, "cove.beach" of a region's own or "D.ridge.pass" of another's, in feet east and north of a region's way in."""
    path = setting / FILE
    if not path.exists():
        return None
    slots, ins, square = _places(path.read_text())
    at = slots.get(slot if SLOT.fullmatch(slot) else f"{code}.{slot}")
    if at is None or code not in ins:
        return None
    return round((at[0] - ins[code][0]) * square[code]), round((ins[code][1] - at[1]) * square[code])


def node_problems(schema: tables.Schema, nodes: list[kdl.Node], only: tuple[str, ...]) -> list[tuple[int, str]]:
    """Each line against its node in Setting_Schema.md: its members, those it must have, and their values."""
    out = []
    for n in nodes:
        if n.name not in only:
            out.append((n.line, f"{n.name!r} is not one of {', '.join(only)}"))
            continue
        members = {m.name: m for m in schema.shared_nodes[n.name]}
        out += [(n.line, f"{n.name} has no member {k!r}") for k in n.props if k not in members]
        out += [(n.line, f"{n.name} lacks {k}") for k, m in members.items() if not m.opt and k not in n.props]
        for k, v in n.props.items():
            if (m := members.get(k)) is None:
                continue
            if m.type == "squares" and not re.fullmatch(rf"(poly )?{PAIR.pattern}( {PAIR.pattern})*|circle [\d.]+", str(v)):
                out.append((n.line, f"{n.name} {k}: {v!r} is not squares, \"x,y\" or \"x,y x,y x,y\""))
            if m.type == "scale" and not (re.fullmatch(r"\d+(\.\d+)?", str(v)) and 0 < float(v) <= 5):
                out.append((n.line, f"{n.name} {k}: {v!r} is not a scale above 0"))
            out += [(n.line, f"{n.name} {k}: {msg}") for msg in tables.value_problems(m, str(v), schema.setting_enums, schema.words)]
    return out


DESIGN = ("Land", "Area", "Landform", "River", "Crossing", "Sight")


def problems(setting: Path = tables.SETTING, brief: tables.Brief | None = None, brief_path: Path = tables.BRIEF) -> list[tuple[str, str]]:
    """(level, message) for everything wrong with Terrain.md."""
    schema = brief.schema if brief else tables.Schema(brief=brief_path)
    brief = brief or tables.Brief(schema, brief_path)
    if not (setting / FILE).exists():
        return []
    try:
        nodes = nodes_of(setting)
    except SyntaxError as e:
        return [("error", str(e))]
    out = [("error", f"line {line}: {msg}") for line, msg in node_problems(schema, nodes, DESIGN)]
    for n in nodes:
        for part in str(n.props.get("also", "")).split(", ") if n.name == "Area" else ():
            if part and not ((m := ALSO.fullmatch(part)) and m[1] in schema.setting_enums["Ground_Type"]):
                out.append(("error", f"line {n.line}: also {part!r} is not a terrain, a share and where it gathers: forest 20% edges"))
        if n.name == "Area" and "keep" in n.props and (bad := [k for k in re.split(r"[ ,]+", str(n.props["keep"])) if k not in KEEP]):
            out.append(("error", f"line {n.line}: keep names {', '.join(bad)}, not {', '.join(KEEP)}"))
    if out:
        return out
    for name in brief.sheets:
        if (t := load(name, setting, brief_path)) is None:
            continue
        out += [("error", (f"line {line}: " if line else "") + msg) for line, msg in t.problems]
        if not t.problems:
            loose = [f"{f.region}.{f.id}" for f in t.forms.values() if f.at is None]
            out += [("warning", f"{', '.join(loose)} not placed yet: run `python3 tools/terrain.py solve`")] if loose else t.report()
    return out


def landform_problems(schema: tables.Schema) -> list[tuple[Path, str]]:
    """What is wrong with the ready landforms: a line its node does not allow, or, laid on an even coast, border or
    plain, a slot whose own ground is not what lies under it."""
    out = []
    for path in sorted(LANDFORMS.glob("*.md")):
        nodes = kdl.fenced(path.read_text())
        bad = [f"line {line}: {msg}" for line, msg in node_problems(schema, nodes, ("Landform", "Piece", "Slot"))
               if not msg.startswith(("Landform lacks",))]
        if not bad:
            p = read_pattern(nodes)
            for k, n in p.slots.items():
                u, v = pairs(n.props["at"])[0]
                got = "water" if p.on == "coast" and v > 0 else "own"
                for q in p.pieces:
                    if inside(q.ring, u, v) and (q.over is None or (q.over == "water") == (got in WET)):
                        got = q.ground or "own"
                if (want := n.props.get("ground")) and got != want or not want and got in WET:
                    bad.append(f"slot {k} lies on {got}, not {want or 'land'}")
        out += [(path, b) for b in bad]
    return out


def write_places(setting: Path, forms: list[Form]):
    """Each placed landform's `at`, `turn` and size into its line."""
    import dungeon
    path = setting / FILE
    lines = path.read_text().split("\n")
    for f in forms:
        if f.at is None:
            continue
        line = lines[f.node.line - 1]
        for k, v in (("at", f'"{f.at[0]:g},{f.at[1]:g}"'), ("turn", f"{f.turn:g}")):
            line = dungeon.with_prop(line, k, v)
        lines[f.node.line - 1] = dungeon.with_prop(line, "size", f"{f.size:g}") if f.size != 1 or "size" in f.node.props else line
    path.write_text("\n".join(lines))


# -- the drawing -----------------------------------------------------------------------------

INK = {"water": "#9cc4de", "deep": "#7fb0d0", "marsh": "#a8ba93", "sand": "#efdfb4", "desert": "#e6cf96", "grass": "#cddc9f", "scrub": "#c3bb7c",
       "forest": "#88ab6e", "rock": "#b3a79c", "snow": "#f4f4f4"}


def drawing(t: Terrain) -> str:
    """The design as a plan: its ground, each region's border, each landform and slot, rivers, crossings and sights."""
    k = 26
    W, H = t.sheet.cols * k, t.sheet.rows * k
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="sans-serif">',
           f'<rect width="{W}" height="{H}" fill="{INK["water"]}"/>']
    kinds: dict[str, set] = {}
    for c, g in t.ground.items():
        kinds.setdefault(g[3], set()).add(c)
    for terrain, cells in kinds.items():
        rows, s = "", k / FINE
        for y in sorted({c[1] for c in cells}):
            xs, start = sorted(c[0] for c in cells if c[1] == y), None
            for i, x in enumerate(xs):
                start = x if start is None else start
                if i + 1 == len(xs) or xs[i + 1] != x + 1:
                    rows += f"M{start * s:.1f} {y * s:.1f}H{(x + 1) * s:.1f}V{(y + 1) * s:.1f}H{start * s:.1f}Z"
                    start = None
        out.append(f'<path d="{rows}" fill="{INK[terrain]}" stroke="{INK[terrain]}" stroke-width="0.5"/>')
    line = lambda pts, style: f'<polyline points="{" ".join(f"{x * k:.1f},{y * k:.1f}" for x, y in pts)}" fill="none" {style}/>'
    out += [line(t.river(n), 'stroke="#3f7fa8" stroke-width="4" stroke-linejoin="round"') for n in t.rivers]
    for f in t.forms.values():
        for p in f.pattern.pieces:
            if p.height and p.height[1] >= 300:
                ring = [f.to_sheet(*q) for q in p.ring]
                out.append(line(ring + ring[:1], 'stroke="#6b5a44" stroke-width="1.5" stroke-dasharray="2 2"'))
    for o in t.outlines().values():
        pts = list(zip(o[0::2], o[1::2]))
        out.append(line(pts + pts[:1], 'stroke="#40301f" stroke-width="2" stroke-dasharray="8 4"'))
    text = lambda x, y, s, size, extra="": (f'<text x="{x * k:.1f}" y="{y * k:.1f}" font-size="{size}" fill="#2b2118" stroke="#fff" '
                                            f'stroke-width="3" paint-order="stroke" {extra}>{escape(s)}</text>')
    for n in t.sights:
        a, b = t.spot(str(n.props["from"])), t.spot(str(n.props["to"]))
        out.append(line([a, b], 'stroke="#8a3ab0" stroke-width="1.5" stroke-dasharray="1 5" stroke-linecap="round"'))
    ins = {c: pairs(n.props["in"])[0] for c, n in t.areas.items()}
    for n in t.crossings:
        a, b, by = str(n.args[0]), str(n.props["to"]), str(n.props["by"])
        mid = [] if by == "open" else [t.spot(by)]
        out.append(line([ins[a], *mid, ins[b]], 'stroke="#b3392f" stroke-width="2.5" stroke-opacity="0.75"'
                        + (' stroke-dasharray="6 5"' if str(n.props.get("kind")) == "water" else "")))
    for s, (x, y, _) in t.slots().items():
        out.append(f'<circle cx="{x * k:.1f}" cy="{y * k:.1f}" r="4" fill="#fff" stroke="#2b2118" stroke-width="1.5"/>')
        out.append(text(x + 0.25, y + 0.12, s.split(".")[2], 9))
    for f in t.forms.values():
        if f.at:
            x, y = f.to_sheet(0, -0.9)
            out.append(text(x, y, f"{f.region}.{f.id}", 13, 'font-weight="700" text-anchor="middle"'))
    for c, (x, y) in ins.items():
        out.append(f'<rect x="{x * k - 6:.1f}" y="{y * k - 6:.1f}" width="12" height="12" fill="#b3392f"/>')
        out.append(text(x + 0.4, y - 0.2, c, 26, 'font-weight="700"'))
    return "\n".join(out) + "\n</svg>\n"


def seen(t: Terrain, file: Path) -> list[tuple[str, str]]:
    """Whether each Sight's far end shows over the ground between, as the drawn sheet's heights give it."""
    import maps
    out = []
    for n in t.sights:
        a, b = str(n.props["from"]), str(n.props["to"])
        p, q = t.spot(a), t.spot(b)
        steps = max(4, math.ceil(math.dist(p, q) * 2))
        pts = [(p[0] + (q[0] - p[0]) * i / steps, p[1] + (q[1] - p[1]) * i / steps) for i in range(steps + 1)]
        up = [pt["height"] for pt in maps.facts(file, "--at", *[f"{x:.2f},{y:.2f}" for x, y in pts])["points"]]
        eye, top = up[0] + 10, up[-1] + float(n.props.get("rise", 10))
        near = [i for i in range(1, steps) if math.dist(p, pts[i]) > 1] or [steps - 1]   # whoever looks stands at the brink
        block = max(near, key=lambda i: up[i] - (eye + (top - eye) * i / steps))
        if (over := up[block] - (eye + (top - eye) * block / steps)) > 0:
            out.append(("error", f"line {n.line}: {b} is hidden from {a} by ground {over:.0f} feet too high, "
                                 f"{math.dist(p, pts[block]) :.0f} squares out"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["solve", "check", "slots"])
    ap.add_argument("region", nargs="?")
    ap.add_argument("--again", nargs="*", default=[])
    ap.add_argument("--out", type=Path)
    ap.add_argument("--brief", type=Path, default=tables.BRIEF)
    ap.add_argument("--setting", type=Path, default=tables.SETTING)
    a = ap.parse_args()
    if not (a.setting / FILE).exists():
        print(f"{a.setting / FILE} is not written yet (step 3b)")
        return 1
    brief = tables.Brief(tables.Schema(brief=a.brief), a.brief)
    if a.command == "solve":
        bad = [m for level, m in problems(a.setting, brief, a.brief) if level == "error" and not m.startswith("slot ")]
        for name in brief.sheets:
            if (t := load(name, a.setting, a.brief)) is None or t.problems:
                continue
            bad = []
            write_places(a.setting, t.solve(a.again))
            for g in t.gave:
                print(f"GAVE: {g}")
            for line, msg in t.problems:
                print(f"ERROR: line {line}: {msg}")
            if a.out and not t.problems:
                a.out.mkdir(parents=True, exist_ok=True)
                (a.out / f"{name}-design.svg").write_text(drawing(t))
                print(f"drew {a.out / f'{name}-design.svg'}")
        for m in bad:
            print(f"ERROR: {m}")
    if a.command == "slots":
        for name in brief.sheets:
            if (t := load(name, a.setting, a.brief)) is not None:
                for s, (x, y, n) in t.slots().items():
                    if a.region in (None, s.split(".")[0]):
                        print(f"{s:<28} {x:5.1f},{y:<5.1f} {n.props.get('ground', ''):<7} {n.props['takes']}")
        return 0
    found = problems(a.setting, brief, a.brief)
    for level, msg in found:
        print(f"{level.upper()}: {msg}")
    return 1 if any(level == "error" for level, _ in found) else 0


if __name__ == "__main__":
    sys.exit(main())
