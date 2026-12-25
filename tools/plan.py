#!/usr/bin/env python3
"""Block plans: a block laid out from what its design states - its layouts, its rooms and the routes between them.

  python3 tools/plan.py solve CODE [BLOCK] [--out DIR] [--seeds N]    # a region's planned blocks, from Design.md
  python3 tools/plan.py solve --file PLAN.md [BLOCK] [--out DIR]     # any file of plan lines, for trying one out
  python3 tools/plan.py accept CODE BLOCK                            # write the solved places and ways into Design.md
  python3 tools/plan.py apply CODE                                   # step 4a's share: an approved plan's places into the tables
  --free: a region's stair rooms are not held over the rooms they meet, for the first level of a chain

A plan is a DANGEROUS block's `Design` line with its `Layout`, `Room` and `Route` lines
(`patterns/Region_Schema.md`; how to write one: the `block-plan` skill). Every size and place is in feet,
x east and y north of the parent's centre; the solver works on the map's 10 ft squares. Every place, facing, side
and length is a goal, never a rule: the solver tries `--seeds` orders of placing, routes every way in each, and keeps
the one that routes most and comes nearest what the block asks, then reports each goal it missed. A plan that still leaves a
room unplaced or a way unrouted lets its goals go in turn (`ladder`), the last its `keep` names first, and says which it
did. Only a stated outline never gives: every room and passage lies inside it. An approved plan is solved again exactly as accepted: its `Place` lines hold each
room and only its recorded seed is tried.
"""
from __future__ import annotations

import copy
import argparse
import heapq
import json
import math
import random
import re
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402

SQ = 10                         # feet to a square: the lattice rooms stand on and passages run along
CELL = 5                        # feet to an artgen cell
K = SQ // CELL                  # cells to a square
EDGE = 1                        # squares of rock round the block on the map
ROOM = 20                       # feet: a room's side where it states none
FACING = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}
SIDES = {"north": "we", "south": "we", "east": "ns", "west": "ns"}
ARRANGE = ("cluster", "row", "column", "grid", "spine", "ring", "split", "court", "radial")
SHAPES = {"rect": "rect", "hall": "rect", "round": "circle", "oval": "circle", "octagon": "octagon", "hexagon": "hexagon",
          "cave": "cave", "organic": "cave", "diamond": "poly", "ell": "poly", "cross": "poly", "apse": "poly",
          "irregular": "poly"}                    # each shape, as artgen draws it
CORNERED = ("round", "oval", "octagon", "diamond", "hexagon", "cave", "organic")   # box corners of rock: a ring hub's diagonals
CURVED = ("round", "oval", "cave", "organic", "diamond")   # no stretch of wall another room can share
DIAGONAL = {"north-east": "ne", "south-east": "se", "south-west": "sw", "north-west": "nw"}
STEPS8 = list(FACING.values()) + [(1, -1), (1, 1), (-1, 1), (-1, -1)]   # the lattice's moves: straight, then diagonal
SHAFT = ("Rope", "Ladder", "Chute", "Lift")   # Connection types climbed, not walked: drawn as a shaft
DOORS = ("door", "secret", "locked", "portcullis", "arch", "double", "open", "none")
CODE_RE = re.compile(r"[A-Z]{1,2}\.\d+")
BLOCK_RE = re.compile(r"[A-Z]{1,2}\.[a-z]")
FEET_RE = re.compile(r"(-?\d+(?:\.\d+)?)(?: feet)?")
EXAMPLES = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "block-plan" / "examples"
PATTERNS = EXAMPLES.parent / "layouts"
ANY = "*"                       # an end led to whichever layout lies nearest: this block's own, on a way to another block
CORRIDORS = ("few", "some", "many")
PACK = ("centre", "edges", "even")
RUNS = ("none", "short", "long", "mixed")
COURSE = ("straight", "winding")
KEEP = ("shape", "size", "fill", "runs", "pack", "course", "place")   # what a plan holds to, longest first, where its Design's `keep` says no other
CLOSE = 3                       # squares: a passage no longer than this is a short one
TURN = {"north": "east", "east": "south", "south": "west", "west": "north", "north-east": "south-east",
        "south-east": "south-west", "south-west": "north-west", "north-west": "north-east",
        "n": "e", "e": "s", "s": "w", "w": "n", "row": "column", "column": "row"}   # each, a quarter turn clockwise


def feet(v, default=None) -> float | None:
    if v is None:
        return default
    m = FEET_RE.fullmatch(str(v).strip())
    return float(m[1]) if m else default


def squares(v: float) -> int:
    return max(1, math.ceil(v / SQ - 1e-9))


def point(v) -> tuple[float, float] | None:
    if v is None:
        return None
    try:
        c = [float(x) for x in str(v).split(",")]
    except ValueError:
        return None
    return (c[0], c[1]) if len(c) >= 2 else None


def words(v) -> list[str]:
    return [w.strip() for w in str(v or "").split(",") if w.strip()]


# -- what a plan states ------------------------------------------------------------------

@dataclass
class Room:
    key: str                    # its code, or a made-up id for a room no location holds
    named: bool
    w: int                      # squares
    h: int
    shape: str = "rect"
    layout: str | None = None
    origin: tuple | None = None # feet from its parent's centre, x east, y north
    facing: str | None = None
    side: str | None = None
    label: str | None = None
    line: int = 0
    sized: bool = False         # the plan states its size, so a layout stretched to fill its block leaves it
    at: tuple | None = None     # (i, j): its box's top-left square in the block, once placed


@dataclass
class Layout:
    id: str
    arrange: str = "cluster"
    gap: int = 0                # squares between its rooms
    origin: tuple | None = None
    facing: str | None = None
    side: str | None = None
    entry: str | None = None
    links: str = "auto"
    cols: int | None = None
    align: str = "centre"
    door: str = "door"
    rooms: list = field(default_factory=list)
    line: int = 0
    diagonal: set = field(default_factory=set)   # (hub, room): a straight diagonal passage, not one on the lattice
    w: int | None = None        # split and court: the ground it fills, squares
    h: int | None = None
    loops: float = .15          # split: the share of its other shared walls given a door too
    depth: int = 2              # court: rooms deep from the courtyard to the outer wall, squares
    sweep: float = 360          # radial: degrees its rooms spread over, centred on the bearing
    bearing: float = 0
    ready: bool = False         # taken from a pattern: it may be stretched to fill its block
    mouths: list = field(default_factory=list)   # (room, its wall): where a pattern's passages leave it
    loose: bool = False         # a pattern whose turn the plan leaves to the solver


@dataclass
class End:
    target: str
    facing: str | None = None
    side: str | None = None
    seam: tuple | None = None   # a way to a block beside this one: where it crosses their border, feet from the region's origin
    span: tuple = ()            # and every place it may, where the plan leaves that to the first of the two solved


@dataclass
class Route:
    ends: list
    length: str = "short"       # short, long, far (its ends set well apart), or a count of squares
    kind: str = "passage"       # passage, or door: through a shared wall where the rooms touch
    doors: list = field(default_factory=list)
    width: float = SQ
    stair: str | None = None    # up or down: a way out of the block drawn as a stair in its room
    label: str | None = None
    line: int = 0
    inner: bool = False         # one of a layout's own ways
    style: str = "built"        # natural: rough walls
    straight: bool = False      # a cleft: drawn straight from edge to edge before any room is placed, crossed by passages
    diagonal: bool = True       # may run on the diagonal between squares
    course: str | None = None   # straight or winding; the block's where unset
    seen: bool = False          # it states its own length
    own: bool = False           # a pattern's own way, drawn as the pattern has it
    spare: bool = False         # a way round the block's `corridors` asks for, let go where none fits


class Plan:
    """One block's plan: its outline on the lattice, its rooms and layouts, its routes, and what is wrong with it."""

    def __init__(self, bid: str, lines: list[kdl.Node], others: dict[str, tuple] | None = None, pins: dict | None = None,
                 seed: int = 1, given: frozenset = frozenset(), steps: int | None = None):
        self.bid, self.problems, self.others, self.typed = bid, [], others or {}, set()
        heads = [n for n in lines if n.name == "Design" and n.args]
        head = next((n for n in heads if str(n.args[0]) == bid), None)
        if head is None:
            raise ValueError(f"no Design line for {bid}")
        ids = {str(n.props.get("id")) for n in lines if n.name == "Layout" and n.args and str(n.args[0]) == bid}
        held = set(words(head.props.get("locations")))
        elsewhere = {c for n in heads if n is not head for c in words(n.props.get("locations"))}
        theirs = {(str(n.args[0]), str(n.props.get("id"))) for n in lines if n.name == "Layout" and n.args}   # an id may serve two blocks
        mine = [n for n in lines if n.args and (str(n.args[0]) == bid or n.name == "Room" and (
            str(n.args[0]) in held or str(n.props.get("layout")) in ids and str(n.args[0]) not in elsewhere or
            len(heads) == 1 and CODE_RE.fullmatch(str(n.args[0])) and str(n.args[0]) not in elsewhere) or
            n.name == "Route" and any((t := e.split(":")[0].strip()) in held | {bid} or t in ids and (str(n.args[0]), t) not in theirs for e in words(n.props.get("ends"))))]
        self.head = head
        p = head.props
        self.angle = float(p.get("angle", 0)) % 360
        self.pins = {k: self.own(*v) for k, v in (pins or {}).items()}   # a stair's room: feet from the block's centre it stands over
        self.locations = words(p.get("locations"))
        self.aim = int(str(p["fill"]).rstrip("%")) / 100 if re.fullmatch(r"\d+%", str(p.get("fill"))) else None   # one share: what its layouts stretch to
        self.pack = str(p.get("pack", "even" if p.get("corridors") and (p.get("outline") or p.get("runs") == "long") else "centre"))
        if self.pack not in PACK:
            self.say(head, f"pack {self.pack} is not one of {', '.join(PACK)}", typed=True)
            self.pack = "even"
        self.fill = self.fill_of(p.get("fill"))
        self.facing, self.side = p.get("facing"), p.get("side")
        self.width = feet(p.get("width"), SQ)
        self.diagonals = str(p.get("diagonals", "yes")) != "no"
        self.corridors, self.style = p.get("corridors"), str(p.get("style", "built"))
        if self.corridors is not None and self.corridors not in CORRIDORS:
            self.say(head, f"corridors {self.corridors} is not one of {', '.join(CORRIDORS)}", typed=True)
            self.corridors = None
        self.runs, self.course = p.get("runs"), p.get("course")
        for k, told in (("runs", RUNS), ("course", COURSE)):
            if getattr(self, k) not in (None, *told):
                self.say(head, f"{k} {getattr(self, k)} is not one of {', '.join(told)}", typed=True)
                setattr(self, k, None)
        first = words(p.get("keep"))
        if odd := [k for k in first if k not in KEEP]:
            self.say(head, f"keep {', '.join(odd)} is not of {', '.join(KEEP)}", typed=True)
        self.keep = [k for k in dict.fromkeys(first) if k in KEEP] + [k for k in KEEP if k not in first]
        self.under: set[str] = set()                    # those of them whose stair meets a room already laid out: placed first
        self.over: dict[str, tuple] = {}                # a room with a stair: the ground of the room it meets, or of that one's block while it is not laid out
        self.given = frozenset(given)                   # the levers let go
        self.pad = int(feet(p.get("pad"), 0) // SQ) if p.get("pad") is not None else (1 if self.fill[1] >= .4 else 2)
        self.height = feet(p.get("height"), SQ)         # floor to roof
        self.xyz = [float(c) for c in str(p.get("xyz", "0,0,0")).split(",")] + [0.0] * 3
        self.layouts: dict[str, Layout] = {}
        self.rooms: dict[str, Room] = {}
        self.routes: list[Route] = []
        self.problems += p.get("faults", [])
        made = 0
        for n in mine:
            q = n.props
            if n.name == "Layout":
                lay = Layout(str(q.get("id")), str(q.get("arrange", "cluster")), int(feet(q.get("gap"), 0) // SQ),
                             point(q.get("xyz")), q.get("facing"), q.get("side"), q.get("entry"),
                             str(q.get("links", "auto")), int(q["cols"]) if q.get("cols") else None,
                             str(q.get("align", "centre")), str(q.get("door", "door")), line=n.line,
                             w=squares(feet(q["width"])) if q.get("width") else None,
                             h=squares(feet(q["length"])) if q.get("length") else None,
                             loops=float(str(q.get("loops", "15%")).rstrip("%")) / 100,
                             depth=squares(feet(q.get("depth"), 2 * SQ)),
                             sweep=float(q.get("sweep", 360)), bearing=float(q.get("bearing", 0)),
                             ready="made" in q, mouths=list(q.get("mouths", [])), loose=bool(q.get("loose")))
                if lay.arrange not in ARRANGE:
                    self.say(n, f"arrange {lay.arrange} is not one of {', '.join(ARRANGE)}", typed=True)
                    lay.arrange = "cluster"
                if lay.id in self.layouts or CODE_RE.fullmatch(lay.id) or BLOCK_RE.fullmatch(lay.id):
                    self.say(n, f"layout id {lay.id!r} is taken or reads as a location or block")
                self.layouts[lay.id] = lay
        for n in mine:
            q = n.props
            if n.name != "Room":
                continue
            code = str(n.args[0])
            shape = str(q.get("shape", "rect"))
            if shape not in SHAPES:
                self.say(n, f"shape {shape} is not one of {', '.join(SHAPES)}", typed=True)
                shape = "rect"
            w, h = feet(q.get("width"), ROOM), feet(q.get("length"), ROOM)
            if (w % SQ or h % SQ) and code != bid:
                self.say(n, f"{w:g} by {h:g} ft is drawn {squares(w) * SQ} by {squares(h) * SQ}: rooms stand on {SQ} ft squares")
            layout = q.get("layout")
            if layout is not None and layout not in self.layouts:
                self.say(n, f"layout {layout!r} is no Layout of {bid}")
                layout = None
            count = int(q.get("count", 1)) if code == bid else 1
            for _ in range(count):
                if code == bid:
                    made += 1
                    key, named = f"{bid}-{made}", False
                else:
                    key, named = code, True
                    if key in self.rooms:
                        self.say(n, f"{key} has two Room lines")
                        continue
                r = Room(key, named, squares(w), squares(h), shape, layout, point(q.get("xyz")),
                         DIAGONAL.get(str(q.get("facing")), q.get("facing")),
                         q.get("side"), q.get("label"), n.line, bool(q.get("sized", {"width", "length"} & set(q))))
                self.rooms[key] = r
                if layout:
                    self.layouts[layout].rooms.append(r)
        for c in self.locations:
            if c not in self.rooms:
                self.problems.append(f"{c} has no Room line: drawn {ROOM} ft square, placed where it routes best")
                self.rooms[c] = Room(c, True, squares(ROOM), squares(ROOM))   # its size free, as one stating none
        for c, r in self.rooms.items():
            if r.named and self.locations and c not in self.locations:
                self.problems.append(f"{c} has a Room line but is not one of the Design's locations")
        for n in mine:
            if n.name == "Route":
                self.routes.append(self.route(n))
        for lay in self.layouts.values():
            if not lay.rooms:
                self.problems.append(f"layout {lay.id} holds no rooms")
        self.layouts = {k: v for k, v in self.layouts.items() if v.rooms}
        self.voids = [n for n in mine if n.name == "Void"]
        self.free = not p.get("outline") and not any(r.straight for r in self.routes)   # no shape stated: its rooms and ways take the ground they need
        self.outline = self.outline_of(p.get("outline"))
        far = 0
        for r in self.routes:                           # a way that states no length takes the block's
            if r.length == "" :
                far += 1
                r.length = "far" if self.runs == "long" or self.runs == "mixed" and far % 2 == 0 else "short"
        self.changed: dict[str, set] = {"size": set(), "shape": set()}
        for lay in self.layouts.values():               # each seed tries a pattern another way round
            if lay.loose:
                for _ in range(random.Random(f"{seed}:{lay.id}:turn").randrange(4) if seed > 1 else 0):
                    self.turn(lay)
        rng = random.Random(f"{seed}:rooms")
        for r in self.rooms.values():
            if r.layout is None and r.facing is None and "side" in self.given and rng.random() < .5:
                r.w, r.h = r.h, r.w
            if "shape" in self.given and rng.random() < .5 and (r.layout is None or not self.layouts[r.layout].ready):
                self.plainer(r)
        self.lies = [self.out(*q) for q in self.outline]   # as it lies in the region, feet from its centre
        self.stretch(int(p.get("stretch", 0)) if steps is None else steps)

    def turn(self, lay: Layout) -> None:
        """A pattern a quarter turn clockwise: its rooms, its own ways and where its passages leave it."""
        keys = {r.key for r in lay.rooms}
        if lay.arrange == "column":                     # turned to a row it runs the other way
            lay.rooms.reverse()
        lay.arrange, lay.align = TURN.get(lay.arrange, lay.arrange), TURN.get(lay.align, lay.align)
        lay.w, lay.h, lay.bearing = lay.h, lay.w, (lay.bearing + 90) % 360
        for r in lay.rooms:
            r.w, r.h = r.h, r.w
            r.origin = (r.origin[1], -r.origin[0]) if r.origin else None
            r.facing, r.side = DIAGONAL.get(TURN.get(r.facing), TURN.get(r.facing)), TURN.get(r.side)
        for r in self.routes:
            if r.own and all(e.target in keys for e in r.ends):
                for e in r.ends:
                    e.facing, e.side = TURN.get(e.facing), TURN.get(e.side)
        lay.mouths = [(m, TURN.get(wall)) for m, wall in lay.mouths]

    def plainer(self, r: Room) -> None:
        """A room of the same area nearer a square, or squared off where it is near one already."""
        area, was = r.w * r.h, (r.w, r.h, r.shape)
        if max(r.w, r.h) > 2 * min(r.w, r.h):
            a = max(1, math.isqrt(area))
            r.w, r.h = (a, math.ceil(area / a)) if r.w <= r.h else (math.ceil(area / a), a)
        elif SHAPES[r.shape] != "rect":
            r.shape = "rect"
        if was != (r.w, r.h, r.shape):
            self.changed["shape"].add(r.key)

    def out(self, x: float, y: float) -> tuple[float, float]:
        """A point of the block's own frame as it lies in the region: turned `angle` degrees clockwise about its centre."""
        c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
        return (x * c + y * s, y * c - x * s) if self.angle else (x, y)

    def own(self, x: float, y: float) -> tuple[float, float]:
        """A point of the region, from the block's centre, in the block's own frame."""
        c, s = math.cos(math.radians(self.angle)), math.sin(math.radians(self.angle))
        return (x * c - y * s, y * c + x * s) if self.angle else (x, y)

    def stretch(self, steps: int) -> None:
        """Its ready layouts, and its rooms of no stated size, made larger by this many steps, the least grown first - or,
        below none, smaller, the least shrunk first: each step a row or column of squares let in, or taken out, through
        the rooms one line crosses, so walls that met still meet. A room whose size the plan states keeps it, unless
        `size` is given up."""
        self.stretched, was = 0, {k: r.w * r.h for k, r in self.rooms.items()}
        stated, one = {k: (r.w, r.h) for k, r in self.rooms.items() if r.sized}, 1 if steps > 0 else -1
        if "size" in self.given:
            for r in self.rooms.values():
                r.sized = False
        ready = [lay for lay in self.layouts.values() if lay.ready or one < 0] + \
            [Layout(r.key, rooms=[r]) for r in self.rooms.values() if r.layout is None and not r.sized]
        while abs(self.stretched) < abs(steps):
            grown = lambda lay: sum(r.w * r.h for r in lay.rooms) / sum(was[r.key] for r in lay.rooms)
            for lay in sorted(ready, key=grown, reverse=one < 0):
                if self.let_in(lay, was, one):
                    break
            else:
                break
            self.stretched += one
        self.changed["size"] = {k for k, v in stated.items() if (self.rooms[k].w, self.rooms[k].h) != v}

    def let_in(self, lay: Layout, was: dict, one: int = 1) -> bool:
        rs = lay.rooms
        least = lambda v: v + one >= 2                  # no room is shrunk to a passage's breadth
        if len(rs) == 1:
            r = rs[0]
            wide = r.w <= r.h if one > 0 else r.w > r.h
            if not (min(r.w, r.h) if r.shape == "round" else r.w if wide else r.h) + min(one, 0) >= (2 if one < 0 else 1):
                return False
            r.w, r.h = (r.w + one, r.h + one) if r.shape == "round" else (r.w + wide * one, r.h + (not wide) * one)
            return True
        if any(r.origin is None for r in rs):           # arranged by rule: each room is grown and the rule lays them out again
            had = [(r.w, r.h) for r in rs]
            for r in rs:
                if not r.sized:
                    r.w, r.h = (v + one * (v > 1 and least(v)) for v in (r.w, r.h))
            return had != [(r.w, r.h) for r in rs]
        box = {r.key: (r.origin[0] / SQ - r.w / 2, -r.origin[1] / SQ - r.h / 2, r.w, r.h) for r in rs}
        meets = lambda b: {(m, n) for m in b for n in b if m < n and
                           ((b[m][0] + b[m][2] == b[n][0] or b[n][0] + b[n][2] == b[m][0]) and min(b[m][1] + b[m][3], b[n][1] + b[n][3]) - max(b[m][1], b[n][1]) >= 1 or
                            (b[m][1] + b[m][3] == b[n][1] or b[n][1] + b[n][3] == b[m][1]) and min(b[m][0] + b[m][2], b[n][0] + b[n][2]) - max(b[m][0], b[n][0]) >= 1)}
        size = [max(b[k] + b[k + 2] for b in box.values()) - min(b[k] for b in box.values()) for k in (0, 1)]
        ground = [(max(v) - min(v)) / SQ for v in zip(*self.outline)]
        best = None
        for k in (0, 1):                                # across, then along
            for line in sorted({b[k] + d for b in box.values() for d in range(1, int(b[k + 2]) + (one < 0))}):
                new = {}
                for r in rs:
                    b = list(box[r.key])
                    if b[k] < line < b[k] + b[k + 2] + (one < 0):
                        b[k + 2] += one
                    elif b[k] >= line:
                        b[k] += one
                    new[r.key] = b
                for r in rs if one > 0 else ():         # a wall that stood on the line: the room before it follows
                    b = new[r.key]
                    if b[k] + b[k + 2] == line and b[k + 2] > 1 and any(
                            box[o][k] == line and min(b[3 - k] + b[1 - k], box[o][3 - k] + box[o][1 - k]) - max(b[1 - k], box[o][1 - k]) >= 1 for o in box):
                        b[k + 2] += 1
                if any(r.sized and new[r.key][2:] != list(box[r.key][2:]) for r in rs) or not meets(box) <= meets(new) or any(
                        min(new[m][0] + new[m][2], new[n][0] + new[n][2]) > max(new[m][0], new[n][0]) and
                        min(new[m][1] + new[m][3], new[n][1] + new[n][3]) > max(new[m][1], new[n][1]) for m in new for n in new if m < n):
                    continue
                moved = [r for r in rs if new[r.key][k + 2] != box[r.key][k + 2]]
                if one < 0 and (not moved or meets(new) != meets(box) or any(not least(box[r.key][k + 2]) for r in moved)):
                    continue                            # the rock between two rooms stays, and so does a passage's room
                gain = sum(new[r.key][2] * new[r.key][3] - box[r.key][2] * box[r.key][3] for r in moved)
                if one > 0:
                    often = max(new[r.key][2] * new[r.key][3] / was[r.key] for r in moved)
                    cost = (size[k] / ground[k] > size[1 - k] / ground[1 - k], -gain / often ** 2, k, line)   # the way its ground has more to spare
                else:
                    cost = (size[k] / ground[k] < size[1 - k] / ground[1 - k], -min(new[r.key][2] * new[r.key][3] / was[r.key] for r in moved), gain, k, line)
                if best is None or cost < best[0]:
                    best = (cost, new)
        if best is None:
            return False
        for r in rs:
            x, y, r.w, r.h = best[1][r.key]
            r.origin = ((x + r.w / 2) * SQ, -(y + r.h / 2) * SQ)
        return True

    def say(self, n: kdl.Node, msg: str, typed: bool = False):
        """A fault in the plan; typed: one the schema's types catch too, which the validator reports from there."""
        self.problems.append(f"line {n.line}: {msg}")
        if typed:
            self.typed.add(self.problems[-1])

    @staticmethod
    def fill_of(v) -> tuple[float, float]:
        m = re.fullmatch(r"(\d+)(?:-(\d+))?%", str(v or "45-60%"))
        if not m:
            return .45, .6
        lo, hi = int(m[1]) / 100, int(m[2] or m[1]) / 100
        return (lo, hi) if m[2] else (lo - .05, hi + .05)   # one share is a goal, met near enough

    def route(self, n: kdl.Node) -> Route:
        q = n.props
        ends = []
        for raw in words(q.get("ends")):
            bits = [b.strip() for b in raw.split(":")]
            e = End(bits[0], bits[1] if len(bits) > 1 and bits[1] else None, bits[2] if len(bits) > 2 else None)
            if e.facing and e.facing not in FACING:
                self.say(n, f"{raw}: facing is north, south, east or west")
                e.facing = None
            if e.side and (not e.facing or e.side not in SIDES[e.facing]):
                self.say(n, f"{raw}: side is {' or '.join(SIDES.get(e.facing, 'nswe'))} for facing {e.facing}")
                e.side = None
            ends.append(e)
        if len(ends) < 2:
            self.say(n, "a Route has two or more ends")
        if len(ends) == 2 and any(e.target != self.bid and BLOCK_RE.fullmatch(e.target) or q.get("seam") for e in ends):
            for e in ends:                              # a way to another block leaves this one by its nearest layout
                if e.target == self.bid:
                    e.target = ANY
        length = str(q.get("length", "" if self.runs else "short"))   # unset, the block's `runs`
        if length not in ("", "short", "long"):
            f = feet(length)
            if f is None:
                self.say(n, f"length {length!r} is short, long, a count of {SQ} ft squares or \"N feet\"", typed=True)
                length = "short"
            else:
                length = str(max(1, round(f / SQ)) if "feet" in length else int(f))
        doors = words(q.get("door", "door"))
        for d in doors:
            if d not in DOORS:
                self.say(n, f"door {d} is not one of {', '.join(DOORS)}", typed=True)
        width = feet(q.get("width"), self.width)
        straight = str(q.get("line", "")) == "straight"
        if straight and any(e.target != self.bid for e in ends):
            self.say(n, "a straight route runs from one edge of its block to another: each end is the block")
            straight = False
        if width > SQ * (2 if straight else 1):
            self.say(n, f"a route is at most {SQ} ft wide; a wider way is a room (shape hall)")
            width = SQ
        kind = str(q.get("kind", "passage"))
        if kind not in ("passage", "door"):
            self.say(n, "kind is passage or door", typed=True)
            kind = "passage"
        for e in ends:
            e.seam, e.span = q.get("seam"), tuple(q.get("span", ()))
        course = q.get("course")
        if course not in (None, *COURSE):
            self.say(n, f"course {course} is not one of {', '.join(COURSE)}", typed=True)
            course = None
        return Route(ends, "short" if q.get("own") else length, kind, [None if d == "none" else d for d in doors], width,
                     q.get("stair"), q.get("label"), n.line, style=str(q.get("style", self.style)), straight=straight,
                     diagonal=str(q.get("diagonal", "yes")) != "no", course=course, own=bool(q.get("own")), seen="length" in q)

    def outline_of(self, v) -> list[tuple[float, float]]:
        """The block's outline in feet from its centre, x east, y north; grown round its rooms where it states none."""
        bits = str(v or "").split()
        self.shaped = bool(bits)                        # a stated shape is held: another block may lie against it
        if bits and bits[0] == "rect" and len(bits) == 3:
            w, h = float(bits[1]), float(bits[2])
            return [(-w / 2, h / 2), (w / 2, h / 2), (w / 2, -h / 2), (-w / 2, -h / 2)]
        if bits and bits[0] == "circle" and len(bits) == 2:
            r = float(bits[1])
            return [(r * math.cos(math.pi * i / 12), r * math.sin(math.pi * i / 12)) for i in range(24)]
        if bits and bits[0] == "poly":
            return [self.own(*(float(c) for c in b.split(","))) for b in bits[1:]]   # drawn as it lies in the region
        if v is not None:
            self.problems.append(f"outline {v!r} is \"rect W H\", \"circle R\" or \"poly x,y …\"")
        area = sum(r.w * r.h for r in self.rooms.values()) * SQ * SQ
        side = math.ceil(math.sqrt(area / max(.1, sum(self.fill) / 2)) / (2 * SQ)) * 2 * SQ
        side = max(side, max((max(r.w, r.h) for r in self.rooms.values()), default=2) * SQ + 2 * SQ)
        if self.free:                                   # room to lie as they please: what they leave bare is cut away
            side = math.ceil(side * 1.5 / (2 * SQ)) * 2 * SQ
        return [(-side / 2, side / 2), (side / 2, side / 2), (side / 2, -side / 2), (-side / 2, -side / 2)]


# -- a layout's rooms against one another --------------------------------------------------

def arrange(lay: Layout, rng: random.Random) -> tuple[dict[str, tuple[int, int]], list[tuple[str, str]], list[str]]:
    """Each room's top-left in the layout's own frame (squares, y south), the ways between its rooms, and what
    the arrangement could not do."""
    rs, g, notes = lay.rooms, lay.gap, []
    at: dict[str, tuple[int, int]] = {}
    links: list[tuple[str, str]] = []
    if lay.arrange in ("row", "column"):
        across = max((r.h if lay.arrange == "row" else r.w) for r in rs)
        run = 0
        for k, r in enumerate(rs):
            size = r.h if lay.arrange == "row" else r.w
            off = {"centre": (across - size) // 2, "n": 0, "w": 0, "s": across - size, "e": across - size}.get(lay.align, 0)
            at[r.key] = (run, off) if lay.arrange == "row" else (off, run)
            nxt = rs[k + 1] if k + 1 < len(rs) else None   # a round room shares no wall: a passage's room is left
            run += (r.w if lay.arrange == "row" else r.h) + (max(g, 1) if nxt and "round" in (r.shape, nxt.shape) else g)
        links = [(a.key, b.key) for a, b in zip(rs, rs[1:])]
    elif lay.arrange == "grid":
        cols = lay.cols or math.ceil(math.sqrt(len(rs)))
        cw, ch = max(r.w for r in rs), max(r.h for r in rs)
        for k, r in enumerate(rs):
            c, w = k % cols, k // cols
            at[r.key] = (c * (cw + g) + (cw - r.w) // 2, w * (ch + g) + (ch - r.h) // 2)
            if c:
                links.append((rs[k - 1].key, r.key))
            elif w:
                links.append((rs[k - cols].key, r.key))
    elif lay.arrange == "spine":
        hall = next((r for r in rs if r.key == lay.entry), rs[0])
        long_x = hall.w >= hall.h
        a_side, b_side = ("north", "south") if long_x else ("west", "east")
        sides = {a_side: [], b_side: []}
        flip = 0
        for r in rs:
            if r is hall:
                continue
            if r.facing in sides:
                sides[r.facing].append(r)
            else:
                sides[(a_side, b_side)[flip]].append(r)
                flip ^= 1
        runs = {s: sum((r.w if long_x else r.h) for r in v) + g * max(0, len(v) - 1) for s, v in sides.items()}
        span = hall.w if long_x else hall.h
        if max(runs.values()) > span:
            notes.append(f"layout {lay.id}: hall {hall.key} grown from {span * SQ} to {max(runs.values()) * SQ} ft to hold its rooms")
            span = max(runs.values())
            if long_x:
                hall.w = span
            else:
                hall.h = span
        deep = {s: max(((r.h if long_x else r.w) for r in v), default=0) for s, v in sides.items()}
        base = deep[a_side] + g          # the hall's near edge, squares from the layout's top or left
        at[hall.key] = (0, base) if long_x else (base, 0)
        for s, v in sides.items():
            run = (span - runs[s]) // 2
            for r in v:
                d = r.h if long_x else r.w
                near = base - g - d if s == a_side else base + (hall.h if long_x else hall.w) + g
                at[r.key] = (run, near) if long_x else (near, run)
                run += (r.w if long_x else r.h) + g
                links.append((hall.key, r.key))
    elif lay.arrange == "ring":
        hub = next((r for r in rs if r.key == lay.entry), rs[0])
        order = ["north", "south", "east", "west", "ne", "sw", "se", "nw"]
        taken: dict[str, int] = {}
        at[hub.key] = (0, 0)
        free = [o for o in order]
        for r in rs:
            if r is hub:
                continue
            want = r.facing if r.facing in order else None
            way = want or (free.pop(0) if free else order[len(taken) % 8])
            if want in free:
                free.remove(want)
            push = taken.get(way, 0)
            gap = max(g, 1) if lay.links != "wall" else 0
            vx = 1 if "e" in way[-1:] or way == "east" else -1 if way == "west" or way[-1:] == "w" else 0
            vy = -1 if way.startswith("n") else 1 if way.startswith("s") else 0
            if way in ("east", "west"):
                vy = 0
            x = {1: hub.w + gap + push, -1: -gap - r.w - push, 0: (hub.w - r.w) // 2}[vx]
            y = {1: hub.h + gap + push, -1: -gap - r.h - push, 0: (hub.h - r.h) // 2}[vy]
            if vx and vy and hub.shape in CORNERED:      # a diagonal point: a straight spoke from the hub
                x = hub.w + gap + push if vx > 0 else -gap - r.w - push      # corner to corner on the diagonal
                y = hub.h + gap + push if vy > 0 else -gap - r.h - push
                lay.diagonal.add((hub.key, r.key))
            taken[way] = push + (r.w if vx else r.h) + gap
            at[r.key] = (x, y)
            links.append((hub.key, r.key))
    elif lay.arrange == "split":
        at, links = split(lay, rs, rng, notes)
    elif lay.arrange == "court":
        at, links = court(lay, rs, rng, notes)
    elif lay.arrange == "radial":
        at, links = radial(lay, rs, g)
    else:                                               # cluster: each room set against one already placed
        first = rs[0]
        at[first.key] = (0, 0)
        for r in rs[1:]:
            best = None
            for o in rs:
                if o.key not in at or o is r:
                    continue
                ox, oy = at[o.key]
                spots = [(ox + o.w + g, oy + (o.h - r.h) // 2, "east"), (ox - g - r.w, oy + (o.h - r.h) // 2, "west"),
                         (ox + (o.w - r.w) // 2, oy - g - r.h, "north"), (ox + (o.w - r.w) // 2, oy + o.h + g, "south")]
                for x, y, way in spots:
                    if any(x < at[k][0] + rr.w and at[k][0] < x + r.w and y < at[k][1] + rr.h and at[k][1] < y + r.h
                           for k, rr in ((k, lay_room(rs, k)) for k in at)):
                        continue
                    xs = [at[k][0] for k in at] + [x]
                    ys = [at[k][1] for k in at] + [y]
                    xe = [at[k][0] + lay_room(rs, k).w for k in at] + [x + r.w]
                    ye = [at[k][1] + lay_room(rs, k).h for k in at] + [y + r.h]
                    cost = (max(xe) - min(xs)) * (max(ye) - min(ys)) + (0 if r.facing in (None, way) else 1000)
                    if best is None or cost < best[0]:
                        best = (cost, x, y, o.key)
            if best is None:
                notes.append(f"layout {lay.id}: {r.key} found no place against its rooms")
                continue
            at[r.key] = best[1:3]
            links.append((best[3], r.key))
    if all(r.origin is not None for r in rs):           # every room placed by hand: the layout is drawn as stated
        at = {r.key: (math.floor(r.origin[0] / SQ - r.w / 2 + 1e-9), math.floor(-r.origin[1] / SQ - r.h / 2 + 1e-9))
              for r in rs}                              # all the same way: a half square is half a square for every room
    for r in rs:                                        # a room's own place in the layout overrides the arrangement
        if r.origin is not None and r.key in at and not all(q.origin is not None for q in rs):
            xs = [at[k][0] for k in at]
            ys = [at[k][1] for k in at]
            xe = [at[k][0] + lay_room(rs, k).w for k in at]
            ye = [at[k][1] + lay_room(rs, k).h for k in at]
            cx, cy = (min(xs) + max(xe)) / 2, (min(ys) + max(ye)) / 2
            at[r.key] = (round(cx + r.origin[0] / SQ - r.w / 2), round(cy - r.origin[1] / SQ - r.h / 2))
    if lay.links == "none":
        named = {r.key for r in rs if r.named}
        links = [(a, b) for a, b in links if not (a in named and b in named)]
    lo = (min(v[0] for v in at.values()), min(v[1] for v in at.values()))
    return {k: (v[0] - lo[0], v[1] - lo[1]) for k, v in at.items()}, links, notes


def lay_room(rs, key):
    return next(r for r in rs if r.key == key)


def tree(rs: list[Room], at: dict, rng: random.Random, loops: float, start: str) -> list[tuple[str, str]]:
    """Doors through the walls a dense block's rooms share: a tree reaching every room from the first, then a share
    of the rest, so the block has loops."""
    def shared(a, b):
        (ax, ay), (bx, by) = at[a.key], at[b.key]
        if ax + a.w == bx or bx + b.w == ax:
            return min(ay + a.h, by + b.h) - max(ay, by) >= 1
        if ay + a.h == by or by + b.h == ay:
            return min(ax + a.w, bx + b.w) - max(ax, bx) >= 1
        return False
    pairs = [(a, b) for k, a in enumerate(rs) for b in rs[k + 1:] if shared(a, b)]
    rng.shuffle(pairs)
    reached, out, rest = {start}, [], []
    while True:
        step = next(((a, b) for a, b in pairs if (a.key in reached) != (b.key in reached)), None)
        if step is None:
            break
        pairs.remove(step)
        out.append((step[0].key, step[1].key))
        reached |= {step[0].key, step[1].key}
    rest = [(a.key, b.key) for a, b in pairs if a.key in reached and b.key in reached]
    return out + rest[:round(len(rest) * loops)]


def split(lay: Layout, rs: list[Room], rng: random.Random, notes: list) -> tuple[dict, list]:
    """A dense block: its ground cut in two again and again, a larger piece more often, at a varied place, until there
    is a piece for each room; the largest pieces to the rooms that ask for most."""
    area = sum(r.w * r.h for r in rs)
    W = lay.w or max(2, round(math.sqrt(area) * rng.uniform(.9, 1.25)))
    H = lay.h or max(2, math.ceil(area / W))
    cells, least = [(0, 0, W, H)], 2
    while len(cells) < len(rs):
        able = [c for c in cells if max(c[2], c[3]) >= 2 * least]
        if not able:
            if least == 1:
                notes.append(f"layout {lay.id}: {W * SQ} by {H * SQ} ft holds {len(cells)} rooms, not {len(rs)}")
                break
            least = 1
            continue
        c = rng.choices(able, weights=[(c[2] * c[3]) ** 2 for c in able])[0]
        cells.remove(c)
        x, y, w, h = c
        across = w > h or w == h and rng.random() < .5
        size = w if across else h
        cut = min(size - least, max(least, round(size * rng.choice((.25, .33, .4, .6, .67, .75)))))
        cells += [(x, y, cut, h), (x + cut, y, w - cut, h)] if across else [(x, y, w, cut), (x, y + cut, w, h - cut)]
    cells.sort(key=lambda c: -c[2] * c[3])
    order = sorted(rs, key=lambda r: -r.w * r.h)
    at = {}
    for r, (x, y, w, h) in zip(order, cells):
        r.w, r.h, r.shape = w, h, "rect" if r.shape not in ("rect", "hall") else r.shape
        at[r.key] = (x, y)
    for r in order[len(cells):]:
        lay.rooms.remove(r)
    placed = [r for r in rs if r.key in at]
    start = lay.entry if lay.entry in at else placed[0].key
    return at, tree(placed, at, rng, lay.loops, start)


def court(lay: Layout, rs: list[Room], rng: random.Random, notes: list) -> tuple[dict, list]:
    """Rooms round a courtyard, a ring `depth` squares thick: each side cut into rooms of varied length, a door
    from each to the next all the way round."""
    d, n = lay.depth, len(rs)
    W = lay.w or max(2 * d + 2, math.ceil(n / 4 * 2.5) + 2 * d)
    H = lay.h or W
    sides = [("top", W), ("right", H - 2 * d), ("bottom", W), ("left", H - 2 * d)]
    share = [max(1 if n >= 4 else 0, round(n * L / sum(L for _, L in sides))) for _, L in sides]
    while sum(share) > n:
        share[share.index(max(share))] -= 1
    while sum(share) < n:
        share[share.index(min(share))] += 1
    at, order = {}, iter(rs)
    for (name, L), k in zip(sides, share):
        if not k:
            continue
        if k > L:
            notes.append(f"layout {lay.id}: its {name} side holds {L} rooms, not {k}")
            k = L
        cuts = sorted(rng.sample(range(1, L), k - 1)) if k > 1 else []
        runs = [(a, b - a) for a, b in zip([0] + cuts, cuts + [L])]
        for a, length in runs:
            r = next(order)
            r.shape = "rect"
            if name == "top":
                r.w, r.h, at[r.key] = length, d, (a, 0)
            elif name == "bottom":
                r.w, r.h, at[r.key] = length, d, (W - a - length, H - d)
            elif name == "right":
                r.w, r.h, at[r.key] = d, length, (W - d, d + a)
            else:
                r.w, r.h, at[r.key] = d, length, (0, H - d - a - length)
    for r in list(order):
        lay.rooms.remove(r)
    ring = [r.key for r in rs if r.key in at]
    return at, list(zip(ring, ring[1:] + ring[:1])) if len(ring) > 2 else list(zip(ring, ring[1:]))


def radial(lay: Layout, rs: list[Room], g: int) -> tuple[dict, list]:
    """Rooms spread evenly round a hub over the sweep, centred on the bearing, far enough out not to touch, each
    reached from the hub by a passage the router runs - straight, or on the diagonal."""
    hub = next((r for r in rs if r.key == lay.entry), rs[0])
    out = [r for r in rs if r is not hub]
    if not out:
        return {hub.key: (0, 0)}, []
    big = max(max(r.w, r.h) for r in out)
    whole = lay.sweep >= 359
    step = lay.sweep / (len(out) if whole else max(1, len(out) - 1))
    reach = max(hub.w, hub.h) / 2 + max(g, 1) + big / 2 + 1
    while True:
        at = {hub.key: (0, 0)}
        for k, r in enumerate(out):
            a = math.radians(lay.bearing - (0 if whole else lay.sweep / 2) + k * step)
            cx, cy = hub.w / 2 + reach * math.sin(a), hub.h / 2 - reach * math.cos(a)
            at[r.key] = (round(cx - r.w / 2), round(cy - r.h / 2))
        boxes = [(at[r.key], r) for r in rs]
        clash = any(p[0] - 1 < q[0] + s.w and q[0] - 1 < p[0] + r.w and p[1] - 1 < q[1] + s.h and q[1] - 1 < p[1] + r.h
                    for k, (p, r) in enumerate(boxes) for q, s in boxes[k + 1:])
        if not clash:
            break
        reach += 1
    lay.diagonal |= {(hub.key, r.key) for r in out}       # spokes, straight at any angle
    return at, [(hub.key, r.key) for r in out]


# -- a room's shape: its outline, and the stretches of each wall a door can stand in -----------

SIDE_OF = {"north": 0, "east": 1, "south": 2, "west": 3}


def notches(r: Room) -> dict[str, tuple[int, int]]:
    """The corners a rectilinear room is cut back from, each (across, along) in squares: an ell loses one quarter, a
    cross all four corners, an irregular room some corners by chance - the same chance for the same room."""
    rng = random.Random(f"{r.key}:{r.w}x{r.h}")
    corners = ["nw", "ne", "se", "sw"]
    if r.shape == "ell" and r.w >= 2 and r.h >= 2:
        return {rng.choice(corners): (max(1, r.w // 2), max(1, r.h // 2))}
    if r.shape == "cross" and r.w >= 3 and r.h >= 3:
        return {c: (r.w // 3, r.h // 3) for c in corners}
    if r.shape == "irregular" and r.w >= 2 and r.h >= 2:
        out = {}
        for c in corners:
            if rng.random() < .6:
                out[c] = (rng.randint(1, max(1, r.w // 3)), rng.randint(1, max(1, r.h // 3)))
        return out or {rng.choice(corners): (1, 1)}
    return {}


def apse_side(r: Room) -> str:
    """The side an apse rounds: away from the way the room faces, else its longer axis's far end."""
    back = {"north": "south", "south": "north", "east": "west", "west": "east"}
    if r.facing in back:
        return back[r.facing]
    return "north" if r.h >= r.w else "east"


def outline(r: Room) -> list[tuple[float, float]] | None:
    """A drawn-as-poly room's outline in squares from its box's top-left, y south; None where artgen draws the shape."""
    w, h = r.w, r.h
    if r.shape == "diamond":
        return [(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)]
    if r.shape == "apse":
        side = apse_side(r)
        long, short = (h, w) if side in ("north", "south") else (w, h)
        rad = min(short / 2, long / 2)
        arc = [(short / 2 + short / 2 * math.cos(t), rad - rad * math.sin(t))
               for t in (math.pi * k / 12 for k in range(13))]        # across, along: the curve at along = 0
        body = arc[::-1] + [(short, long), (0, long)]
        flip = {"north": lambda a, b: (a, b), "south": lambda a, b: (a, h - b),
                "west": lambda a, b: (b, a), "east": lambda a, b: (w - b, a)}[side]
        return [flip(a, b) for a, b in body]
    cut = notches(r)
    if not cut:
        return None
    nw, ne, se, sw = (cut.get(c, (0, 0)) for c in ("nw", "ne", "se", "sw"))
    pts = [(nw[0], 0), (w - ne[0], 0), (w - ne[0], ne[1]), (w, ne[1]), (w, h - se[1]), (w - se[0], h - se[1]),
           (w - se[0], h), (sw[0], h), (sw[0], h - sw[1]), (0, h - sw[1]), (0, nw[1]), (nw[0], nw[1])]
    out = []
    for q in pts:
        if not out or q != out[-1]:
            out.append(q)
    return out[:-1] if out[0] == out[-1] else out


def opens(r: Room, side: str, shared: bool = False) -> list[int]:
    """The squares along one side of a room's box (west to east, north to south) whose wall a door can stand in: a
    passage's (shared False) or one through a wall another room shares (shared True)."""
    n = r.w if side in ("north", "south") else r.h
    every = list(range(n))
    middle = lambda share: [k for k in every if abs(k + .5 - n / 2) <= max(.5, n * share)]
    if r.shape in ("rect", "hall"):
        return every
    if r.shape in CURVED:
        return [] if shared else middle(.2)
    if r.shape == "octagon":
        cut = min(r.w, r.h) / (2 + math.sqrt(2))
        return [k for k in every if cut <= k + .5 <= n - cut] or ([] if shared else middle(0))
    if r.shape == "hexagon":
        return middle(.2) if side in ("north", "south") else ([] if shared else middle(0))
    if r.shape == "apse":
        curve = apse_side(r)
        if side == curve:
            return [] if shared else middle(.15)
        if {side, curve} in ({"north", "south"}, {"east", "west"}):
            return every
        rad = math.ceil(min(r.w, r.h) / 2)             # the curve's reach along the sides beside it
        near_start = curve in ("north", "west")
        return [k for k in every if (k >= rad if near_start else k < n - rad)]
    cut = notches(r)
    lost = set()
    first, last = {"north": ("nw", "ne"), "south": ("sw", "se"), "west": ("nw", "sw"), "east": ("ne", "se")}[side]
    across = 0 if side in ("north", "south") else 1
    lost |= set(range(cut.get(first, (0, 0))[across]))
    lost |= set(range(n - cut.get(last, (0, 0))[across], n))
    return [k for k in every if k not in lost]


# -- the block on the lattice ---------------------------------------------------------------

def inside(poly, x, y) -> bool:
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def crosses(a: tuple, b: tuple) -> bool:
    """Two straight lines, each its two ends first, cross."""
    turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return turn(a[0], a[1], b[0]) * turn(a[0], a[1], b[1]) < 0 and turn(b[0], b[1], a[0]) * turn(b[0], b[1], a[1]) < 0


def through(a: tuple, x, y, w, h) -> bool:
    """A straight line runs through a box."""
    return crosses(a, ((x, y), (x + w, y + h))) or crosses(a, ((x + w, y), (x, y + h)))


@dataclass
class Item:
    key: str
    w: int
    h: int
    rooms: dict                 # room key -> (dx, dy) in the item
    origin: tuple | None = None
    facing: str | None = None
    side: str | None = None
    at: tuple | None = None


class Solver:
    """One attempt at a plan: its items placed by one seed's order, then every route run on the lattice."""

    def __init__(self, plan: Plan, seed: int, relax: set[str]):
        self.plan, self.seed, self.relax = plan, seed, relax
        self.rng = random.Random(seed)
        self.notes: list[str] = []
        self.missed: list[str] = []
        xs, ys = [x for x, _ in plan.outline], [y for _, y in plan.outline]
        self.level: int = 0                              # how far down the ladder of goals set aside it was tried
        need = sum((r.w + plan.pad) * (r.h + plan.pad) for r in plan.rooms.values()) * SQ * SQ / max(.1, plan.fill[1])
        have = (max(xs) - min(xs)) * (max(ys) - min(ys))
        grow = max(1.25, math.sqrt(need / have)) if "grow" in relax and not plan.shaped else 1.0   # a quarter, or what the rooms need
        self.gw = math.ceil((max(xs) - min(xs)) * grow / SQ)
        self.gh = math.ceil((max(ys) - min(ys)) * grow / SQ)
        self.ox, self.oy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2   # the outline's centre, feet
        cx, cy = self.gw / 2, self.gh / 2
        self.poly = [(x * grow, y * grow) for x, y in plan.outline]
        self.close = plan.runs in ("none", "mixed") and "length" not in relax   # its layouts may stand wall to wall
        self.pad = 0 if self.close else plan.pad
        self.course, self.rough, self.wild = None, {}, False
        near = .499 if plan.shaped else 0               # wholly inside its shape, whatever the slant of an edge
        self.cell_in = [[all(inside(self.poly, (i + .5 + a - cx) * SQ + self.ox, (cy - j - .5 - b) * SQ + self.oy)
                             for a in {near, -near} for b in {near, -near})
                         for j in range(self.gh)] for i in range(self.gw)]
        for v in plan.voids:
            o = point(v.props.get("xyz")) or (0.0, 0.0)
            bits = str(v.props.get("outline", "")).split()
            if len(bits) == 3 and bits[0] == "rect":
                w, h = float(bits[1]), float(bits[2])
                for i in range(self.gw):
                    for j in range(self.gh):
                        x, y = (i + .5 - cx) * SQ, (cy - j - .5) * SQ
                        if abs(x - o[0]) < w / 2 and abs(y - o[1]) < h / 2:
                            self.cell_in[i][j] = False
        held = [(i, j) for i in range(self.gw) for j in range(self.gh) if self.cell_in[i][j]]
        turn = zip(self.poly, self.poly[1:] + self.poly[:1])
        self.cells = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in turn)) / 2 / SQ ** 2 - sum(
            float(b[1]) * float(b[2]) / SQ ** 2 for v in plan.voids if len(b := str(v.props.get("outline", "")).split()) == 3)
        self.mid = tuple(sum(c[k] + .5 for c in held) / max(1, len(held)) for k in (0, 1))   # the middle of its ground
        self.deep = [[0] * self.gh for _ in range(self.gw)]   # squares in from its edge, whatever its shape
        rim, step = {c for c in held if any(not self.ok(c[0] + x, c[1] + y) for x, y in STEPS8)}, 1
        while rim:
            for i, j in rim:
                self.deep[i][j] = step
            rim, step = {(i + x, j + y) for i, j in rim for x, y in STEPS8 if self.ok(i + x, j + y) and not self.deep[i + x][j + y]}, step + 1
        self.owner: dict[tuple[int, int], tuple[str, str]] = {}
        self.links: list[tuple[str, str, str]] = []      # (a, b, door) through a shared wall
        self.reserved, self.routing, self.slant, self.spokes, self.doorways = {}, None, False, set(), {}
        self.corridors: list[dict] = []
        self.failed: list[str] = []
        self.length_error = 0
        self.crossed = 0
        self.over = {k: {(math.floor(self.gw / 2 + (x - self.ox) / SQ), math.floor(self.gh / 2 - (y - self.oy) / SQ)) for x, y in spots}
                     for k, spots in plan.over.items() if k in plan.rooms}   # the squares under or over what a room's stair meets
        self.crossings, self.spots, self.crosses = {}, {}, {}   # each border end's squares, the place in the region each stands for, and the one taken, by line
        self.went: dict[int, str] = {}                   # a way to another block, by its line: the room and wall it leaves by
        self.crossable: set[str] = set()                 # clefts: passages cross them
        self.cleft: set[tuple[int, int]] = set()

    def lay_clefts(self) -> list[dict]:
        """Each straight route as a cleft from one edge to the other: the squares it crosses, which no room takes."""
        out, relax = [], self.relax
        self.relax = relax - {"facing", "side"}         # a cleft keeps its edges whatever else gives way
        for n, r in enumerate(x for x in self.plan.routes if x.straight):
            rid = f"c{n + 1}"
            pts = []
            for e in r.ends[:2]:
                _, ws = self.resolve(e, None)
                if not ws:
                    break
                sq, pt, step = sorted(ws, key=lambda w: (w[0][0], w[0][1]))[len(ws) // 2]
                pts.append([pt[0] + step[0] * K / 2, pt[1] + step[1] * K / 2])
            if len(pts) < 2 or pts[0] == pts[1]:
                self.failed.append(f"route on line {r.line}: no two edges to run the cleft between")
                continue
            (x0, y0), (x1, y1) = pts
            reach = r.width / CELL / 2 + K / 2
            steps = int(math.hypot(x1 - x0, y1 - y0) * 2) + 1
            for t in range(steps + 1):
                x, y = x0 + (x1 - x0) * t / steps, y0 + (y1 - y0) * t / steps
                for i in range(int((x - reach) // K) - EDGE, int((x + reach) // K) - EDGE + 1):
                    for j in range(int((y - reach) // K) - EDGE, int((y + reach) // K) - EDGE + 1):
                        cx, cy = (i + EDGE) * K + K / 2, (j + EDGE) * K + K / 2
                        if self.ok(i, j) and abs((x1 - x0) * (cy - y0) - (y1 - y0) * (cx - x0)) / math.hypot(x1 - x0, y1 - y0) < reach:
                            self.cleft.add((i, j))
                            self.owner[(i, j)] = ("corr", rid)
            self.crossable.add(rid)
            text = r.label or "Cleft"
            out.append({"id": rid, "from": {"at": pts[0], "exit": {"text": text}}, "to": {"at": pts[1], "exit": {"text": text}},
                        "via": [round(v, 2) for v in pts[0] + pts[1]], "width": round(r.width / CELL, 2), "origin": "plan",
                        "style": r.style, "doors": [None, None]})
        self.relax = relax
        return out

    # -- placing ------------------------------------------------------------------

    def ok(self, i, j) -> bool:
        return 0 <= i < self.gw and 0 <= j < self.gh and self.cell_in[i][j]

    def items(self) -> list[Item]:
        p, out, self.inner = self.plan, [], []
        for lay in p.layouts.values():
            members = list(lay.rooms)
            at, links, notes = arrange(lay, random.Random(f"{self.seed}:{lay.id}"))
            self.notes += notes
            for r in members:                           # a room its ground had no piece for
                if r.key not in at:
                    p.rooms.pop(r.key, None)
            w = max(at[r.key][0] + r.w for r in lay.rooms)
            h = max(at[r.key][1] + r.h for r in lay.rooms)
            origin = lay.origin
            held = next((r for r in lay.rooms if r.key in p.pins), None)
            if held:                                    # a held room - over a stair, or where it was accepted - wins                 # a stair's room over the room it meets: the layout moves with it
                e, n = p.pins[held.key]
                origin = (e - (at[held.key][0] + held.w / 2 - w / 2) * SQ, n + (at[held.key][1] + held.h / 2 - h / 2) * SQ)
            out.append(Item(lay.id, w, h, at, origin, lay.facing, lay.side))
            for a, b in links:
                kind = "diagonal" if (a, b) in lay.diagonal else "door" if lay.gap == 0 and lay.arrange != "radial" else "passage"
                self.inner.append(Route([End(a), End(b)], "short", kind, [None if lay.door == "none" else lay.door], p.width, inner=True, line=lay.line))
        for r in p.rooms.values():
            if r.layout is None:
                out.append(Item(r.key, r.w, r.h, {r.key: (0, 0)}, p.pins.get(r.key) or r.origin, r.facing, r.side))
        return out

    def place(self, items: list[Item], first: set = frozenset()) -> None:
        p = self.plan
        owner_of = {k: it.key for it in items for k in it.rooms}
        for lay in p.layouts.values():
            owner_of[lay.id] = lay.id
        self.owner_of = owner_of
        self.door_pairs = {frozenset(e.target for e in r.ends[:2]) for r in p.routes + self.inner
                           if r.kind == "door" and all(e.target in p.rooms for e in r.ends[:2])}
        ties: dict[str, list[tuple[str, Route]]] = {it.key: [] for it in items}
        self.gates: dict[tuple[int, int], set] = {}      # the square inside each crossing to another block, and the rooms that may stand on it
        self.pulls: dict[str, list] = {it.key: [] for it in items}   # the crossings each item has a way to, and the room it leaves by
        for r in p.routes:
            for e in r.ends:
                if e.seam and not (e.target in p.rooms or e.target in p.layouts or e.target == ANY):
                    sqs = [w[0] for w in self.resolve(e, None)[1]]
                    for o in r.ends:
                        if o is not e:
                            mine = {o.target} if o.target in p.rooms else {q.key for q in p.layouts[o.target].rooms} if o.target in p.layouts else set()
                            if len(sqs) == 1:
                                self.gates.setdefault(sqs[0], set()).update(k for k in mine if p.rooms[k].shape not in CURVED)
                            if mine:
                                self.pulls[owner_of[o.target]].append((o.target if o.target in p.rooms else None, sqs, r))
        for r in p.routes + self.inner:
            keys = [owner_of.get(e.target) for e in r.ends]
            for a in keys:
                for b in keys:
                    if a and b and a != b:
                        ties[a].append((b, r))
        fixed = [it for it in items if it.origin is not None]
        rest = [it for it in items if it.origin is None]
        self.rng.shuffle(rest)
        rest.sort(key=lambda it: (it.key not in first, not set(it.rooms) & self.plan.under, it.facing is None and "facing" not in self.relax,
                                  -len(ties[it.key]) - it.w * it.h / 50))
        lead = lambda x: x.key in first or bool(set(x.rooms) & self.plan.under)
        anchors = fixed + [x for x in rest if lead(x)] + \
            [x for x in rest if not lead(x) and x.facing and "facing" not in self.relax]
        order, seen = [], set()
        for it in anchors + rest:                       # anchors first, then outward along the ways from them
            if it.key in seen:
                continue
            queue = [it] if it not in anchors else [a for a in anchors if a.key not in seen]
            while queue:
                x = queue.pop(0)
                if x.key in seen:
                    continue
                seen.add(x.key)
                order.append(x)
                queue += [y for y in rest if y.key not in seen and any(b == y.key for b, _ in ties[x.key])]
        self.wants = {k: sum(r.kind != "door" for _, r in v) + len(self.pulls[k]) for k, v in ties.items()}
        placed: list[Item] = []
        self.strung: list[tuple] = []                    # each way between two items placed, as a straight line, and what it joins
        cx, cy = self.gw / 2, self.gh / 2
        f = sum(p.fill) / 2
        spare = sum(map(sum, self.cell_in)) - sum(it.w * it.h for it in items)
        self.room = max(1.0, math.sqrt(max(0, spare) / len(items)) / 1.5) if items else 1.0   # the gap that spreads them evenly
        for it in order:
            best = None
            if it.origin is not None:
                i = math.floor(cx + (it.origin[0] - self.ox) / SQ - it.w / 2 + .5)   # halves up, all one way
                j = math.floor(cy - (it.origin[1] - self.oy) / SQ - it.h / 2 + .5)
                cands = [(i, j)] + [(i + di, j + dj) for d in range(1, 6) for di in range(-d, d + 1)
                                    for dj in range(-d, d + 1) if max(abs(di), abs(dj)) == d]
            else:
                cands = [(i, j) for i in range(self.gw - it.w + 1) for j in range(self.gh - it.h + 1)]
            for i, j in cands:
                if not self.fits(it, i, j, placed, ties):
                    continue
                s = self.score(it, i, j, placed, ties, f)
                if it.origin is not None:
                    s += 50 * (abs(i - cands[0][0]) + abs(j - cands[0][1]))
                if best is None or s < best[0]:
                    best = (s, i, j)
                if it.origin is not None and best and best[0] < 1e8 and (i, j) == cands[0]:
                    break
            if best is None:
                self.unplaced.append(it.key)
                continue
            it.at = (best[1], best[2])
            if it.origin is not None and it.at != cands[0]:
                self.missed.append(f"{it.key} moved {SQ * (abs(it.at[0] - cands[0][0]) + abs(it.at[1] - cands[0][1]))} ft from its xyz")
            mid, spots = (it.at[0] + it.w / 2, it.at[1] + it.h / 2), {o.key: (o.at[0] + o.w / 2, o.at[1] + o.h / 2) for o in placed}
            self.strung += [(mid, spots[b], {it.key, b}) for b, _ in ties[it.key] if b in spots] + \
                [(mid, min(((x + .5, y + .5) for x, y in sqs), key=lambda q: math.dist(q, mid)), {it.key}) for _, sqs, _ in self.pulls[it.key]]
            placed.append(it)
            for k, (dx, dy) in it.rooms.items():
                r = p.rooms[k]
                r.at = (it.at[0] + dx, it.at[1] + dy)
                for a in range(r.w):
                    for b in range(r.h):
                        self.owner[(r.at[0] + a, r.at[1] + b)] = ("room", k)
        self.placed = placed

    def fits(self, it: Item, i, j, placed, ties) -> bool:
        for k, (dx, dy) in it.rooms.items():
            r = self.plan.rooms[k]
            for a in range(r.w):
                for b in range(r.h):
                    sq = (i + dx + a, j + dy + b)
                    if not self.ok(*sq) or sq in self.cleft or k not in self.gates.get(sq, (k,)):
                        return False
        for o in placed:
            joined = any(b == o.key and r.kind == "door" for b, r in ties[it.key])
            bare = self.close and not joined and (not self.plan.corridors and not any(b == o.key for b, _ in ties[it.key]) or any(
                len(x.rooms) == 1 and self.plan.rooms[k].shape in CURVED for x in (it, o) for k in x.rooms))   # wall to wall where no door will be: a passage's room instead
            pad = 0 if joined else max(1, self.plan.pad) if bare else self.pad
            if i < o.at[0] + o.w + pad and o.at[0] < i + it.w + pad and j < o.at[1] + o.h + pad and o.at[1] < j + it.h + pad:
                if not (joined or it.origin is not None and o.origin is not None) or self.overlaps(it, i, j, o, max(1, self.plan.pad) if bare else self.pad):   # two given places may lie in one another's hollows
                    return False
        return True

    def overlaps(self, it, i, j, o, pad=0) -> bool:
        """Any room of it at (i, j) on, or within pad of, a room of o it shares no door with."""
        for k, (dx, dy) in it.rooms.items():
            r = self.plan.rooms[k]
            for kk, (ex, ey) in o.rooms.items():
                q = self.plan.rooms[kk]
                g = 0 if frozenset((k, kk)) in self.door_pairs else pad
                if i + dx < o.at[0] + ex + q.w + g and o.at[0] + ex < i + dx + r.w + g and \
                        j + dy < o.at[1] + ey + q.h + g and o.at[1] + ey < j + dy + r.h + g:
                    if g or (i + dx < o.at[0] + ex + q.w and o.at[0] + ex < i + dx + r.w and
                             j + dy < o.at[1] + ey + q.h and o.at[1] + ey < j + dy + r.h):
                        return True
        return False

    def clear(self, r: Room, i, j, boxes) -> int:
        """How many passages could leave a room, were its box to stand at (i, j) and these boxes stand too: two side by side need
        a square between."""
        free = {q for q in self.sides(r, i, j) if self.ok(*q) and self.owner.get(q, ("",))[0] != "room" and not any(
            x <= q[0] < x + w and y <= q[1] < y + h for x, y, w, h in boxes)}
        out = 0
        for a, b in sorted(free):
            if (a - 1, b) not in free and (a, b - 1) not in free:
                n = 1
                while (a + n, b) in free or (a, b + n) in free:
                    n += 1
                out += (n + 1) // 2
        return out

    def sides(self, r: Room, i, j) -> list[tuple[int, int]]:
        """The squares outside a room's doors, were its box to stand at (i, j)."""
        return [(i + n, j - 1 if f == "north" else j + r.h) if f in ("north", "south") else (i - 1 if f == "west" else i + r.w, j + n)
                for f in FACING for n in opens(r, f)]

    def score(self, it: Item, i, j, placed, ties, f) -> float:
        s = 0.0
        byk = {o.key: o for o in placed}

        def box(item, at, ends):
            """The box of the room a route names in this item - or the whole item, where it names the layout."""
            k = next((e.target for e in ends if e.target in item.rooms), None)
            if k is None:
                return at[0], at[1], item.w, item.h, None
            dx, dy = item.rooms[k]
            r = self.plan.rooms[k]
            return at[0] + dx, at[1] + dy, r.w, r.h, k
        if self.plan.shaped and len(self.pulls) <= 16:  # a way drawn straight that would cross another, or run through a room
            mid = (i + it.w / 2, j + it.h / 2)
            mine = [(mid, (byk[b].at[0] + byk[b].w / 2, byk[b].at[1] + byk[b].h / 2), {it.key, b}) for b, _ in ties[it.key] if b in byk] + \
                [(mid, min(((x + .5, y + .5) for x, y in sqs), key=lambda q: math.dist(q, mid)), {it.key}) for _, sqs, _ in self.pulls[it.key]]
            s += 6 * sum(not a[2] & b[2] and crosses(a, b) for a in mine for b in self.strung)
            s += 6 * sum(o.key not in a[2] and through(a, o.at[0], o.at[1], o.w, o.h) for a in mine for o in placed)
            s += 6 * sum(it.key not in b[2] and through(b, i, j, it.w, it.h) for b in self.strung)
        for k in self.plan.under - set(it.rooms):        # ground a room with a stair will want
            if k in self.over and self.owner_of.get(k) not in byk:
                s += 4 * sum(i + dx <= gx < i + dx + self.plan.rooms[q].w and j + dy <= gy < j + dy + self.plan.rooms[q].h
                             for q, (dx, dy) in it.rooms.items() for gx, gy in self.over[k])
        for k, sqs in self.over.items():                # over or under the room its stair meets
            if k in it.rooms and sqs:
                dx, dy = it.rooms[k]
                w, h = self.plan.rooms[k].w, self.plan.rooms[k].h
                s += 20 * min(max(0, gx - i - dx - w + 1, i + dx - gx) + max(0, gy - j - dy - h + 1, j + dy - gy) for gx, gy in sqs)
        for k, sqs, r in self.pulls[it.key]:       # near where its way crosses into the next block
            dx, dy = it.rooms[k] if k else (0, 0)
            w, h = (self.plan.rooms[k].w, self.plan.rooms[k].h) if k else (it.w, it.h)
            if k and self.plan.rooms[k].shape in CURVED:   # it is met at the middle of a side, never on the border itself
                d = min(abs(gx - x) + abs(gy - y) for gx, gy in sqs for x, y in self.sides(self.plan.rooms[k], i + dx, j + dy))
            else:
                d = min(max(0, gx - i - dx - w + 1, i + dx - gx) + max(0, gy - j - dy - h + 1, j + dy - gy) for gx, gy in sqs)
            s += -.3 * d if r.length in ("long", "far") and "length" not in self.relax else d
        if self.plan.shaped and len(self.pulls) <= 16:  # wall enough left clear for each passage, its own and its neighbours'
            boxes = [(i + dx, j + dy, self.plan.rooms[k].w, self.plan.rooms[k].h) for k, (dx, dy) in it.rooms.items()]
            for o, (x, y) in [(it, (i, j))] + [(o, o.at) for o in placed if i <= o.at[0] + o.w + 1 and o.at[0] <= i + it.w + 1 and j <= o.at[1] + o.h + 1 and o.at[1] <= j + it.h + 1]:
                if len(o.rooms) == 1:
                    s += 15 * max(0, self.wants[o.key] - self.clear(self.plan.rooms[o.key], x, y, () if o is it else boxes))
        for b, r in ties[it.key]:
            o = byk.get(b)
            if o is None:
                continue
            ax, ay, aw, ah, ka = box(it, (i, j), r.ends)
            bx, by, bw, bh, kb = box(o, o.at, r.ends)
            dx = max(0, bx - (ax + aw), ax - (bx + bw))
            dy = max(0, by - (ay + ah), ay - (by + bh))
            d = dx + dy
            if r.kind == "door" and not d:              # touching where no door fits: a corner, a curve, a cut
                ox = min(ax + aw, bx + bw) - max(ax, bx)
                oy = min(ay + ah, by + bh) - max(ay, by)
                if ox < 1 and oy < 1:
                    d = 1
                elif ka and kb:
                    ra, rb = self.plan.rooms[ka], self.plan.rooms[kb]
                    keep = ra.at, rb.at
                    ra.at, rb.at = (ax, ay), (bx, by)
                    d = 0 if self.touching(ra, rb) else 1
                    ra.at, rb.at = keep
            for e in r.ends:                            # an end's facing: the far end lies that way from it
                if e.facing not in FACING or "facing" in self.relax:
                    continue
                me = self.owner_of.get(e.target)
                if me not in (it.key, o.key):
                    continue
                vx, vy = FACING[e.facing]
                ux = (ax + aw / 2) - (bx + bw / 2)
                uy = (ay + ah / 2) - (by + bh / 2)
                if me == it.key:
                    ux, uy = -ux, -uy
                along = ux * vx + uy * vy
                s += (10 if r.kind == "door" else 3) * max(0.0, (aw + bw) / 2 * abs(vx) + (ah + bh) / 2 * abs(vy) - along) \
                    + 0.5 * abs(ux * vy - uy * vx)
            if r.kind == "door":
                s += 6 * d
            elif r.length == "far" and "length" not in self.relax:
                s -= .6 * min(d, max(self.gw, self.gh) / 2)
            elif r.length in ("short", "far") or "length" in self.relax:
                s += d * (3 if self.plan.runs == "none" and "length" not in self.relax else 1)
            elif r.length == "long":
                s -= 0.6 * d
            else:
                s += 1.5 * abs(d + 1 - int(r.length))
            if self.plan.course == "straight" and "course" not in self.relax and dx and dy:   # in line, so a passage needs no turn
                s += 2 + min(dx, dy) / 2
        if placed and self.plan.runs and "length" not in self.relax:
            near = min(math.hypot(max(0, i - o.at[0] - o.w, o.at[0] - i - it.w), max(0, j - o.at[1] - o.h, o.at[1] - j - it.h)) for o in placed)
            if self.plan.runs == "none" or self.plan.runs == "mixed" and len(placed) % 2:
                s += 2 * near
            elif self.plan.runs in ("long", "mixed"):
                s -= min(near, self.room * 1.5)
            if self.plan.runs == "mixed" and 0 < near < self.plan.pad:
                s += 5
        fx = (i + it.w / 2) / self.gw
        fy = (j + it.h / 2) / self.gh
        hint = 4 * max(self.gw, self.gh)
        if it.facing in FACING and "facing" not in self.relax:
            s += hint * {"north": fy, "south": 1 - fy, "west": fx, "east": 1 - fx}[it.facing]
            if it.side and "side" not in self.relax:
                t = fx if it.facing in ("north", "south") else fy
                s += hint * max(0, {"w": t - .5, "e": .5 - t, "n": t - .5, "s": .5 - t}.get(it.side, 0))
        if self.tight:                                  # a block too full for its rooms: pack them to its walls
            s += 0.4 * min(i, j, self.gw - i - it.w, self.gh - j - it.h)
        else:
            if self.plan.corridors or "pack" in self.plan.head.props:   # its layouts spread over its whole ground, whatever its shape
                gaps = [math.hypot(max(0, i - o.at[0] - o.w, o.at[0] - i - it.w), max(0, j - o.at[1] - o.h, o.at[1] - j - it.h)) for o in placed]
                edge = min(self.deep[a][b] for a in (i, i + it.w - 1) for b in (j, j + it.h - 1)) - 1
                if self.close:                          # wall to wall: only where they stand is left to choose
                    gaps = [0]
                if self.plan.pack == "even":
                    s -= min([self.room, *gaps]) + min(self.room / 2, edge)
                elif self.plan.pack == "edges":         # against its ground's walls, the rock left in the middle
                    s += 3 * edge - min([self.room, *gaps]) / 2
                else:
                    s += 1.5 * math.hypot(i + it.w / 2 - self.mid[0], j + it.h / 2 - self.mid[1])
            else:
                s += (1 - f) * 0.4 * math.hypot(i + it.w / 2 - self.gw / 2, j + it.h / 2 - self.gh / 2)
        return s + self.rng.random() * (0.01 if self.seed <= 16 else (self.seed % 16 + 1) / 2)   # later seeds stray farther from the best place

    def weave(self) -> list[Route]:
        """The passages the block's `corridors` asks for between its layouts, as they lie: few, the shortest that join
        them all; some, half of the rest between neighbours; many, every one. Neighbours have no third between them."""
        p = self.plan
        if not p.corridors:
            return []
        spots = {it.key: (it.at[0] + it.w / 2, it.at[1] + it.h / 2) for it in self.placed}
        box = {it.key: it for it in self.placed}
        root = {k: k for k in spots}

        def top(k):
            while root[k] != k:
                k = root[k]
            return k

        def gap(a, b):
            x, y = box[a], box[b]
            return math.hypot(max(0, y.at[0] - x.at[0] - x.w, x.at[0] - y.at[0] - y.w), max(0, y.at[1] - x.at[1] - x.h, x.at[1] - y.at[1] - y.h))
        joined = set()
        for r in p.routes:
            keys = [self.owner_of[e.target] for e in r.ends if self.owner_of.get(e.target) in spots]
            for a, b in zip(keys, keys[1:]):
                joined.add(frozenset((a, b)))
                root[top(a)] = top(b)
        pairs = sorted((gap(a, b), a, b) for a in spots for b in spots if a < b and frozenset((a, b)) not in joined)
        made, rest = [], []
        for d, a, b in pairs:
            if top(a) != top(b):
                root[top(a)] = top(b)
                made.append((a, b, False))
            elif not any(math.dist(spots[a], spots[c]) ** 2 + math.dist(spots[b], spots[c]) ** 2 < math.dist(spots[a], spots[b]) ** 2
                         for c in spots if c not in (a, b)):
                rest.append((a, b, True))
        if p.runs == "long":
            rest.reverse()
        elif p.runs == "mixed":                         # the nearest, the farthest, the next nearest ...
            rest = [rest[k // 2] if k % 2 == 0 else rest[-1 - k // 2] for k in range(len(rest))]
        rest = rest[:{"few": 0, "some": math.ceil(len(rest) / 2), "many": len(rest)}[p.corridors]]
        door = [None if p.style == "natural" else "door"]
        return [Route([End(a), End(b)], "short", "passage", door, p.width, style=p.style, spare=spare) for a, b, spare in made + rest]

    # -- routing ------------------------------------------------------------------

    def resolve(self, e: End, other: tuple | None, mouths: bool = True) -> tuple[str, list]:
        """An end's kind - room, layout, exit or stair - and the squares a passage may leave it from, each
        (door square, (wall point in cells), the wall's outward step)."""
        p = self.plan
        facing = e.facing if "facing" not in self.relax else None
        side = e.side if "side" not in self.relax else None
        if e.target in p.rooms:
            return "room", self.walls([p.rooms[e.target]], facing, side, e.target in p.rooms and not p.rooms[e.target].named)
        if e.target == ANY:
            loose = self.walls([r for r in p.rooms.values() if r.layout is None and r.named], facing, side, False)
            return "layout", [w for k in p.layouts for w in self.resolve(End(k, e.facing, e.side), None, mouths)[1]] + loose
        if mouths and e.target in p.layouts and p.layouts[e.target].mouths and not p.layouts[e.target].entry:
            got = [(m, self.walls([p.rooms[m]], wall, None, False)) for m, wall in p.layouts[e.target].mouths if m in p.rooms]
            mine = [w for (_, ws), (_, wall) in zip(got, p.layouts[e.target].mouths) if not facing or wall == facing for w in ws]
            if mine or got:
                return "layout", mine or [w for _, ws in got for w in ws]
        if e.target in p.layouts:
            lay = p.layouts[e.target]
            rs = [r for r in lay.rooms if r.key == lay.entry] if lay.entry and not facing else lay.rooms
            return "layout", self.walls(rs, facing, side, False, outer=facing is not None)
        if e.seam:                                      # where the block beside this one meets it, on the edge between them
            if (known := self.crossings.get(id(e))) is not None:
                return "exit", known
            edge = [((i, j), self.wall_point(i, j, vx, vy), (vx, vy)) for i in range(self.gw) for j in range(self.gh)
                    if self.ok(i, j) for vx, vy in FACING.values() if not self.ok(i + vx, j + vy)]
            got = {}
            for spot in e.span or (e.seam,):
                x, y = p.own(spot[0] - p.xyz[0], spot[1] - p.xyz[1])
                at = ((self.gw / 2 + (x - self.ox) / SQ + EDGE) * K, (self.gh / 2 - (y - self.oy) / SQ + EDGE) * K)
                near = min(edge, key=lambda o: math.dist(o[1], at))
                got.setdefault(near[0], near)
                self.spots.setdefault((id(e), near[0]), spot)
            self.crossings[id(e)] = list(got.values())
            return "exit", self.crossings[id(e)]
        out = []                                        # a way out of the block, at its edge: an end naming this block
        way = facing if e.target == p.bid else self.toward(e.target)   # faces its side; one naming another, that block's
        for i in range(self.gw):
            for j in range(self.gh):
                if not self.ok(i, j):
                    continue
                for f, (vx, vy) in FACING.items():
                    if way and f != way:
                        continue
                    if not self.ok(i + vx, j + vy):
                        out.append(((i, j), self.wall_point(i, j, vx, vy), (vx, vy), f))
        if way and out:
            if way in ("north", "south"):
                edge = min(o[0][1] for o in out) if way == "north" else max(o[0][1] for o in out)
                out = [o for o in out if o[0][1] == edge] or out
                xs = sorted(o[0][0] for o in out)
                if side:
                    mid = (xs[0] + xs[-1]) / 2
                    out = [o for o in out if (o[0][0] <= mid) == (side == "w")] or out
            else:
                edge = max(o[0][0] for o in out) if way == "east" else min(o[0][0] for o in out)
                out = [o for o in out if o[0][0] == edge] or out
                ys = sorted(o[0][1] for o in out)
                if side:
                    mid = (ys[0] + ys[-1]) / 2
                    out = [o for o in out if (o[0][1] <= mid) == (side == "n")] or out
        return "exit", [(o[0], o[1], o[2]) for o in out]

    def toward(self, target: str) -> str | None:
        """The side of the block facing another block of the plan or region, where its xyz is known."""
        far = self.plan.others.get(target)
        if far is None:
            return None
        dx, dy = self.plan.own(far[0] - self.plan.xyz[0], far[1] - self.plan.xyz[1])
        if abs(dx) < 1 and abs(dy) < 1:
            return None
        return ("east" if dx > 0 else "west") if abs(dx) > abs(dy) else ("north" if dy > 0 else "south")

    def wall_point(self, i, j, vx, vy) -> tuple[float, float]:
        """The middle of square (i, j)'s wall on the side (vx, vy), in artgen cells."""
        x, y = (i + EDGE) * K + K / 2, (j + EDGE) * K + K / 2
        return x + vx * K / 2, y + vy * K / 2

    def walls(self, rooms: list[Room], facing, side, plain: bool, outer: bool = False) -> list:
        """Door squares round these rooms: outside a wall, on the facing wall where one is asked, and on the
        half of it the side asks; where none is free, the nearest the ask allows."""
        cand = []
        for r in rooms:
            if r.at is None:                            # not placed: it has no walls yet
                continue
            i0, j0 = r.at
            for f, (vx, vy) in FACING.items():
                if f in ("north", "south"):
                    span = [(i0 + a, j0 - 1 if f == "north" else j0 + r.h) for a in range(r.w)]
                else:
                    span = [(i0 - 1 if f == "west" else i0 + r.w, j0 + b) for b in range(r.h)]
                good = set(opens(r, f))                  # off the cut corners, notches and curves
                for k, (a, b) in enumerate(span):
                    if k not in good:
                        continue
                    own = self.owner.get((a, b))
                    if own and own[0] == "room" or not self.ok(a, b):
                        continue                         # a wall against another room, or the block's edge
                    pt = self.wall_point(a - vx, b - vy, vx, vy)
                    if r.shape == "diamond" and (r.w if f in ("north", "south") else r.h) % 2:   # met at its point
                        x0, y0 = (r.at[0] + EDGE) * K, (r.at[1] + EDGE) * K
                        pt = (x0 + r.w * K / 2 * (1 + vx), y0 + r.h * K / 2 * (1 + vy))
                    cand.append(((a, b), pt, (vx, vy), f, k / max(1, len(span) - 1)))
        if facing:
            mine = [c for c in cand if c[3] == facing]
            if mine and outer:                          # the most northern (or southern...) of a layout's walls
                key = {"north": lambda c: c[0][1], "south": lambda c: -c[0][1],
                       "west": lambda c: c[0][0], "east": lambda c: -c[0][0]}[facing]
                lead = min(key(c) for c in mine)
                mine = [c for c in mine if key(c) == lead]
            if side and mine:
                along = (lambda c: c[0][0]) if facing in ("north", "south") else (lambda c: c[0][1])
                lo, hi = min(along(c) for c in mine), max(along(c) for c in mine)
                mid = (lo + hi) / 2
                half = [c for c in mine if (along(c) <= mid if side in "wn" else along(c) >= mid)]
                mine = half or mine
            cand = mine or cand
        return [(c[0], c[1], c[2]) for c in cand]

    def walls_out(self, e: End, way) -> list:
        """An end's walls that stand on the block's edge, facing out: the way asked first."""
        p = self.plan
        rooms = [p.rooms[e.target]] if e.target in p.rooms else p.layouts[e.target].rooms if e.target in p.layouts else []
        out = []
        for r in rooms:
            if r.at is None:
                continue
            i0, j0 = r.at
            for f, (vx, vy) in FACING.items():
                if way and f != way:
                    continue
                span = [(i0 + a, j0 - 1 if f == "north" else j0 + r.h) for a in range(r.w)] if f in ("north", "south") \
                    else [(i0 - 1 if f == "west" else i0 + r.w, j0 + b) for b in range(r.h)]
                n = len(span)
                for k, (a, b) in enumerate(span):
                    if abs(k + .5 - n / 2) < max(1, n / 4) and not self.ok(a, b):
                        out.append(((a, b), self.wall_point(a - vx, b - vy, vx, vy), (vx, vy)))
        return sorted(out, key=lambda w: abs(w[1][0] + w[1][1]))[:1] if out else []

    def diagonal(self, rid, hub: Room, r: Room, rt: Route, door):
        """A straight spoke from the hub to the room, along the line between their centres: from where it leaves the
        hub's outline to where it meets the room's, the squares it crosses taken."""
        def centre(x: Room):
            return (x.at[0] + EDGE + x.w / 2) * K, (x.at[1] + EDGE + x.h / 2) * K

        def rim(x: Room, toward):
            cx, cy = centre(x)
            ux, uy = toward[0] - cx, toward[1] - cy
            norm = math.hypot(ux, uy) or 1
            ux, uy = ux / norm, uy / norm
            w, h = x.w * K / 2, x.h * K / 2
            if x.shape in ("round", "oval", "cave", "organic"):        # the ellipse its box holds
                t = 1 / math.hypot(ux / w, uy / h)
                return cx + ux * t, cy + uy * t
            pts = outline(x)
            if x.shape == "octagon":
                c = min(x.w, x.h) * K / (2 + math.sqrt(2))
                poly = [(-w + c, -h), (w - c, -h), (w, -h + c), (w, h - c), (w - c, h), (-w + c, h), (-w, h - c), (-w, -h + c)]
            elif pts:
                poly = [(a * K - w, b * K - h) for a, b in pts]
            else:
                poly = [(-w, -h), (w, -h), (w, h), (-w, h)]
            best = None
            for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
                d = ux * (y1 - y0) - uy * (x1 - x0)
                if abs(d) < 1e-9:
                    continue
                t = (x0 * (y1 - y0) - y0 * (x1 - x0)) / d       # along the ray
                u = (x0 * uy - y0 * ux) / d                     # along the edge
                if t > 0 and -1e-9 <= u <= 1 + 1e-9 and (best is None or t > best):
                    best = t
            return cx + ux * (best or 0), cy + uy * (best or 0)
        def flat_side(x: Room, toward):
            """A square-cornered room's door on a spoke: the middle of its wall that faces the far room best."""
            cx, cy = centre(x)
            w, h = x.w * K / 2, x.h * K / 2
            sides = [(cx, cy - h, "north"), (cx + w, cy, "east"), (cx, cy + h, "south"), (cx - w, cy, "west")]
            good = [q for q in sides if opens(x, q[2])] or sides
            return min(good, key=lambda q: math.dist(q[:2], toward))[:2]
        squared = lambda x: x.shape not in CORNERED
        a = flat_side(hub, centre(r)) if squared(hub) else rim(hub, centre(r))
        b = flat_side(r, a) if squared(r) else rim(r, centre(hub))
        if squared(hub):
            a = flat_side(hub, b)
        self.spokes.add(rid)                            # no crossroads on a spoke: its doors are at its ends
        steps = max(4, int(math.dist(a, b) * 2))
        nx, ny = (a[1] - b[1]) / (math.dist(a, b) or 1), (b[0] - a[0]) / (math.dist(a, b) or 1)
        half = rt.width / CELL / 2 * .9
        for t in range(steps + 1):                      # the squares its width crosses are taken
            for off in (-half, 0, half):
                x = a[0] + (b[0] - a[0]) * t / steps + nx * off
                y = a[1] + (b[1] - a[1]) * t / steps + ny * off
                sq = (int(x // K) - EDGE, int(y // K) - EDGE)
                if sq not in self.owner:
                    self.take([sq], rid, doors=False)
        pa, pb = [round(v, 2) for v in a], [round(v, 2) for v in b]
        self.corridors.append({"id": rid, "from": {"room": rid_of(hub.key), "port": pa}, "to": {"room": rid_of(r.key), "port": pb},
                               "via": pa + pb, "width": round(rt.width / CELL, 2), "origin": "plan", "doors": [door, door]})

    def free(self, c, rid, join=frozenset()) -> bool:
        if not self.ok(*c):
            return False
        own = self.owner.get(c)
        return own is None or own[0] == "corr" and (own[1] in join or own[1] in self.crossable or
                                                    "cross" in self.relax and own[1] != rid and own[1] not in self.spokes
                                                    and c not in self.doorways)   # never through another's doorway

    def crowded(self, c, rid, join=frozenset()) -> bool:
        """A square beside another passage's, where a passage would run into it."""
        if "cross" in self.relax:                       # a crossroads, but never beside another's doorway
            return any(self.doorways.get((c[0] + vx, c[1] + vy), rid) != rid for vx, vy in FACING.values())
        return any(o != rid and o not in join and o not in self.crossable for o in self.beside.get(c, ()))

    def search(self, starts, goals, rid, banned=frozenset(), join=frozenset(), field_only=False):
        """Least-cost path on the lattice from any start (square, step out of its wall) to any goal square: a step costs
        1, a diagonal one 1.5, a half turn 0.8 more and a turn 2 more, a square beside a room's wall 1.5 more, a crossing
        20. A diagonal step needs both squares it cuts the corner of clear and away from any room's wall, and never leaves a door or meets one."""
        def rooms_by(q):
            return {o[1] for vx, vy in FACING.values() if (o := self.owner.get((q[0] + vx, q[1] + vy))) and o[0] == "room"}

        def stacked(g):                                 # a door beside another's into the same room: drawn on top of it
            for vx, vy in FACING.values():
                d = (g[0] + vx, g[1] + vy)
                if self.doorways.get(d, rid) not in (rid, *join) and rooms_by(g) & rooms_by(d):
                    return True
            return False
        goals = {g for g in goals if not stacked(g)}
        starts = [(sq, step) for sq, step in starts if not stacked(sq)]
        half, full = {"straight": (3, 8), "winding": (.2, .4)}.get(self.course, (.8, 2))
        first = {sq for sq, _ in starts}
        moves = STEPS8 if self.slant else list(FACING.values())
        dist, prev, heap = {}, {}, []
        for sq, step in starts:
            if sq in banned or not self.free(sq, rid, join) or self.crowded(sq, rid, join):
                continue
            st = (sq, step)
            dist[st] = 0
            heapq.heappush(heap, (0, sq, step))
        while heap:
            d, sq, step = heapq.heappop(heap)
            if d > dist.get((sq, step), 1e18):
                continue
            if sq in goals and not field_only:
                path, st = [sq], (sq, step)
                while st in prev:
                    st = prev[st]
                    path.append(st[0])
                return path[::-1], d
            for vx, vy in moves:
                nxt = (sq[0] + vx, sq[1] + vy)
                if nxt in banned or not self.free(nxt, rid, join):
                    continue
                if (tight := self.crowded(nxt, rid, join)) and nxt not in goals:
                    continue
                turn = (vx * step[0] + vy * step[1]) / (math.hypot(vx, vy) * (math.hypot(*step) or 1)) if step != (0, 0) else 1
                if vx and vy:
                    if sq in first or nxt in goals or turn < -1e-9:
                        continue
                    if any(c in banned or not self.free(c, rid, join) or self.hugs(c) or self.owner.get(c, ("", ""))[0] == "corr"
                           and self.owner[c][1] not in join and self.owner[c][1] not in self.crossable
                           for c in ((sq[0] + vx, sq[1]), (sq[0], sq[1] + vy))):
                        continue
                elif step[0] and step[1] and turn < -1e-9:
                    continue                            # no sharper than a right angle off a diagonal
                bend = 0 if turn > .99 else half if turn > .5 else full
                cost = (1.5 if vx and vy else 1) + bend + (1.5 if self.hugs(nxt) else 0) + 20 * tight
                if (ask := self.reserved.get(nxt)) and self.routing not in ask:   # before a wall another route asks for
                    cost += 8
                if self.course == "winding":            # softer rock and harder, and it goes round the hard
                    spot = (nxt[0] // 2, nxt[1] // 2)
                    if spot not in self.rough:
                        self.rough[spot] = 6 * random.Random(f"{self.seed}:{spot}").random()
                    cost += self.rough[spot]
                if self.wild and self.deep[nxt[0]][nxt[1]] == 1:   # rough walls would stray over the block's edge
                    cost += 6
                own = self.owner.get(nxt)
                if own and own[0] == "corr" and own[1] not in join:
                    cost += 3 if own[1] in self.crossable else 20
                nd = d + cost
                if nd < dist.get((nxt, (vx, vy)), 1e18):
                    dist[(nxt, (vx, vy))] = nd
                    prev[(nxt, (vx, vy))] = (sq, step)
                    heapq.heappush(heap, (nd, nxt, (vx, vy)))
        if field_only:
            out = {}
            for (sq, _), d in dist.items():
                out[sq] = min(out.get(sq, 1e18), d)
            return out
        return None, None

    def hugs(self, c) -> bool:
        return c in self.hugging

    def run(self, rid, a_ends, b_ends, length) -> list | None:
        """The squares of a passage from a door square of a to one of b, near the length asked."""
        starts = [(sq, step) for sq, _, step in a_ends]
        goals = {sq for sq, _, _ in b_ends}
        path, _ = self.search(starts, goals, rid)
        if path is None:
            return None
        if length in ("short", "far") or "length" in self.relax:
            return path
        want = None if length == "long" else int(length)
        if want is not None and run_of(path) >= want:
            if run_of(path) > want + 1:
                self.missed.append(f"route {rid}: {run_of(path) * SQ:.0f} ft where {want * SQ} ft was asked, the least it can run")
                self.length_error += run_of(path) - want
            return path
        fa = self.search(starts, (), rid, field_only=True)
        fb = self.search([(sq, step) for sq, _, step in b_ends], (), rid, field_only=True)
        pool = [w for w in fa if w in fb and w not in goals]
        if want is None:
            pool.sort(key=lambda w: -(fa[w] + fb[w]))
        else:
            pool.sort(key=lambda w: abs(fa[w] + fb[w] - want * 1.4))
        best = path
        for w in pool[:24]:
            leg1, _ = self.search(starts, {w}, rid)
            if leg1 is None:
                continue
            ban = set(leg1[:-1])
            for c in leg1[:-1]:
                ban |= {(c[0] + vx, c[1] + vy) for vx, vy in STEPS8}
            ban.discard(w)
            ban -= {leg1[-1]}
            step = (leg1[-1][0] - leg1[-2][0], leg1[-1][1] - leg1[-2][1]) if len(leg1) > 1 else (0, 0)
            leg2, _ = self.search([(w, step)], goals, rid, banned=frozenset(ban - {w}))
            if leg2 is None:
                continue
            whole = leg1 + leg2[1:]
            if len(set(whole)) != len(whole):
                continue
            if want is None:
                if run_of(whole) > run_of(best):
                    best = whole
            elif abs(run_of(whole) - want) < abs(run_of(best) - want):
                best = whole
                if abs(run_of(whole) - want) < .5:
                    break
        if want is not None and abs(run_of(best) - want) > 1:
            self.missed.append(f"route {rid}: {run_of(best) * SQ:.0f} ft where {want * SQ} ft was asked")
            self.length_error += abs(run_of(best) - want)
        return best

    def take(self, path, rid, doors: bool = True, joins: bool = False):
        if path and doors:                              # a passage's doorways: its ends, but where it meets a trunk
            self.doorways.setdefault(path[0], rid)
            if not joins:
                self.doorways.setdefault(path[-1], rid)
                way = lambda k: k.split("b")[0]         # its last square beside another's: the two run together there
                self.crossed += any((o := self.owner.get((path[-1][0] + vx, path[-1][1] + vy))) and o[0] == "corr" and
                                    way(o[1]) != way(rid) and o[1] not in self.crossable for vx, vy in FACING.values())
        for a, b in zip(path, path[1:]):                # a diagonal step cuts across two corners: they are its too
            if a[0] != b[0] and a[1] != b[1]:
                for c in ((b[0], a[1]), (a[0], b[1])):
                    if self.owner.get(c) is None:
                        self.owner[c] = ("corr", rid)
                    for vx, vy in FACING.values():
                        self.beside.setdefault((c[0] + vx, c[1] + vy), set()).add(rid)
        for c in path:
            for vx, vy in FACING.values():               # the squares beside it, which another passage keeps off
                self.beside.setdefault((c[0] + vx, c[1] + vy), set()).add(rid)
            if self.owner.get(c, ("", ""))[1] in self.crossable:   # a passage over a cleft leaves it the cleft's
                continue
            if self.owner.get(c, ("", ""))[0] == "corr" and self.owner[c][1] != rid:
                self.crossed += 1
            self.owner[c] = ("corr", rid)

    def touching(self, a: Room, b: Room):
        """The middle of the longest stretch of wall rooms a and b share and a door can stand in, in cells; else None."""
        ai, aj, bi, bj = a.at[0], a.at[1], b.at[0], b.at[1]
        if ai + a.w == bi or bi + b.w == ai:            # side by side, east and west
            west, east = (a, b) if ai + a.w == bi else (b, a)
            rows = set(west.at[1] + k for k in opens(west, "east", True)) & set(east.at[1] + k for k in opens(east, "west", True))
            run = longest(rows)
            if run:
                return ((east.at[0] + EDGE) * K, (run[0] + run[1] + 1) / 2 * K + EDGE * K)
        if aj + a.h == bj or bj + b.h == aj:
            north, south = (a, b) if aj + a.h == bj else (b, a)
            cols = set(north.at[0] + k for k in opens(north, "south", True)) & set(south.at[0] + k for k in opens(south, "north", True))
            run = longest(cols)
            if run:
                return ((run[0] + run[1] + 1) / 2 * K + EDGE * K, (south.at[1] + EDGE) * K)
        return None

    def route_all(self, first: list = ()):
        p = self.plan
        self.reserved: dict[tuple[int, int], set] = {}   # the door squares a route's end asks for, and those beside them
        for n, r in enumerate(p.routes):
            for e in r.ends:
                if e.facing and (e.target in p.rooms or e.target in p.layouts):
                    for sq, _, _ in self.resolve(e, None)[1]:
                        for vx, vy in [(0, 0)] + list(FACING.values()):
                            self.reserved.setdefault((sq[0] + vx, sq[1] + vy), set()).add(id(r))
        lead = [r for k in first for r in p.routes + self.woven if id(r) == k]
        todo = list(self.inner) + lead + sorted((r for r in p.routes + self.woven if not r.straight and id(r) not in first), key=lambda r: (r.spare, r.length == "long", r.length not in ("short", "far"), r.kind != "door"))
        ground, out = self.cell_in, lambda r: p.free and any(e.target == p.bid or e.target not in self.owner_of and e.target != ANY for e in r.ends)
        todo.sort(key=out)                              # ways out of a block of no shape: last, from the edge of what it holds
        for n, r in enumerate(todo):
            rid = f"r{n + 1}"
            if self.cell_in is ground and out(r):
                a, b, c, d = self.held()
                self.cell_in = [[ground[i][j] and a <= i < c and b <= j < d for j in range(self.gh)] for i in range(self.gw)]
            self.course = None if r.inner or r.own or "course" in self.relax else r.course or p.course
            self.routing, before = id(r), len(self.failed)
            self.slant = r.diagonal and p.diagonals
            self.wild = r.style == "natural" and p.shaped
            self.route(r, rid)
            if r.spare and len(self.failed) > before:
                self.failed = self.failed[:before]
            if len(self.failed) > before:
                self.stuck.append(id(r))
            if not r.inner and not r.own:
                self.between.add(rid)
        self.cell_in = ground

    def held(self) -> tuple[int, int, int, int]:
        """The ground its rooms and ways take, a square of rock round it: west, north, east and south edges."""
        xs, ys = zip(*self.owner) if self.owner else ((0,), (0,))
        return max(0, min(xs) - 1), max(0, min(ys) - 1), min(self.gw, max(xs) + 2), min(self.gh, max(ys) + 2)

    def crop(self) -> None:
        """A block of no stated shape cut to what it holds, every place in it kept."""
        a, b, c, d = self.held()
        self.ox += (a + (c - a) / 2 - self.gw / 2) * SQ
        self.oy -= (b + (d - b) / 2 - self.gh / 2) * SQ
        off = lambda q: (q[0] - a, q[1] - b)
        slide = lambda v: [x - (b if k % 2 else a) * K for k, x in enumerate(v)]
        for r in self.plan.rooms.values():
            r.at = off(r.at) if r.at else None
        for it in self.placed:
            it.at = off(it.at)
        self.owner = {off(q): o for q, o in self.owner.items()}
        self.doorways = {off(q): o for q, o in self.doorways.items()}
        self.beside = {off(q): o for q, o in self.beside.items()}
        self.links = [(x, y, door, tuple(slide(mid))) for x, y, door, mid in self.links]
        for k in self.corridors:
            k["via"] = slide(k["via"])
            for e in (k["from"], k["to"]):
                e.update({w: slide(e[w]) for w in ("at", "port", "near") if w in e})
        self.gw, self.gh, self.cell_in = c - a, d - b, [[True] * (d - b) for _ in range(c - a)]
        self.cells, self.mid = self.gw * self.gh, (self.gw / 2, self.gh / 2)
        x, y = self.gw * SQ / 2, self.gh * SQ / 2
        self.poly = [(self.ox + i * x, self.oy + j * y) for i, j in ((-1, 1), (1, 1), (1, -1), (-1, -1))]

    def wall_to_wall(self, a: End, b: End, r: Route):
        """Two rooms, one of each end's, that share a wall a door can stand in: those the ends' passages leave by first."""
        p = self.plan
        mine = lambda e: [p.rooms[e.target]] if e.target in p.rooms else p.layouts[e.target].rooms if e.target in p.layouts else []
        first = {m for e in (a, b) if e.target in p.layouts for m in [p.layouts[e.target].entry] + [m for m, _ in p.layouts[e.target].mouths]}
        got = [(-(x.key in first) - (y.key in first), x.key, y.key, mid) for x in mine(a) for y in mine(b)
               if x.key != y.key and x.at and y.at and (mid := self.touching(x, y))]
        return min(got)[1:] if got else None

    def route(self, r: Route, rid: str):
        p = self.plan
        label = f"route on line {r.line}" if r.line and not r.inner else f"{r.ends[0].target} to {r.ends[1].target}"
        here = lambda e: e.target in p.rooms or e.target in p.layouts or e.target == ANY
        order = {e.target: k for k, e in reversed(list(enumerate(r.ends)))}
        door = lambda e: (r.doors[min(order.get(e.target, 0), len(r.doors) - 1)]) if r.doors else "door"
        inside = [e for e in r.ends if here(e)]
        if not inside:
            return
        ends = []
        for e in r.ends:                                # an end in a block over or under this one is a stair
            far = p.others.get(e.target)
            climb = ("up" if far[2] > p.xyz[2] else "down") if far and not here(e) and abs(far[2] - p.xyz[2]) > 1e-6 else \
                r.stair if r.stair and not here(e) and e.target != p.bid else None
            if climb:
                if inside[0].target == ANY:             # which rooms it joins is picked once both blocks are laid out
                    return
                room = p.rooms.get(inside[0].target) or next(iter(p.layouts[inside[0].target].rooms), None)
                if room and room.at:
                    self.stairs.append((room.key, climb, (inside[0].facing or "north")[0], e.target))
            else:
                ends.append(e)
        ends = [e for e in ends if here(e)] + [e for e in ends if not here(e)]
        if len(ends) < 2:
            return
        a, b = ends[0], ends[1]
        ra, rb = p.rooms.get(a.target), p.rooms.get(b.target)
        if r.kind == "diagonal" and ra and rb and ra.at and rb.at:
            self.diagonal(rid, ra, rb, r, door(a))
            return
        if ra and rb and ra.at and rb.at and (mid := self.touching(ra, rb)) and (r.kind == "door" or r.inner) and len(ends) == 2:
            self.links.append((a.target, b.target, door(a) or "open", mid))
            return
        if self.close and r.kind == "passage" and not (r.inner or r.own or r.seen) and len(ends) == 2 and not a.facing and not b.facing \
                and (met := self.wall_to_wall(a, b, r)):
            self.links.append((met[0], met[1], door(a) or "open", met[2]))
            self.near += 1
            return
        if ra and rb and r.kind == "door" and not r.inner:
            self.missed.append(f"{label}: {a.target} and {b.target} do not touch, so the door is a passage")
        kinds = []
        for e in (a, b):
            if e.target in p.rooms and p.rooms[e.target].at is None or \
                    e.target in p.layouts and any(q.at is None for q in p.layouts[e.target].rooms):
                self.failed.append(f"{label}: {e.target} was not placed")
                return
            kinds.append(self.resolve(e, None))
        (ka, wa), (kb, wb) = kinds
        for (kx, wx, ex), (ky, wy, ey), flip in (((ka, wa, a), (kb, wb, b), False), ((kb, wb, b), (ka, wa, a), True)):
            if kx != "exit" and ky == "exit" and len(ends) == 2 and not ey.seam:   # a room on the block's edge: out through its wall
                way = (ey.facing if ey.target == p.bid else ex.facing or self.toward(ey.target)) \
                    if "facing" not in self.relax else None
                edge = [w for w in self.walls_out(ex, way)]
                if edge:
                    sq, pt, step = edge[0]
                    out = [pt[0] + step[0] * K / 2, pt[1] + step[1] * K / 2]
                    room = ex.target if ex.target in p.rooms else self.owner_room(sq, step)
                    self.corridors.append({"id": rid, "from": {"room": rid_of(room), "port": [round(v, 2) for v in pt]},
                                           "to": {"at": out, "exit": {"text": f"To {ey.target}" if ey.target != p.bid else "Out"}},
                                           "via": [round(v, 2) for v in list(pt) + out], "width": round(r.width / CELL, 2),
                                           "origin": "plan", "doors": [door(ex), None]})
                    return
        for e, (_, wx), far in ((a, (kb, wb), b), (b, (ka, wa), a)):   # its wall is the border: a door straight through it
            for sq, pt, step in sorted(wx, key=lambda w: abs(w[0][0] - sum(v[0][0] for v in wx) / len(wx)) + abs(w[0][1] - sum(v[0][1] for v in wx) / len(wx))) \
                    if far.seam and len(ends) == 2 and not here(far) else ():
                own, side = self.owner.get(sq, ("", "")), next(f for f, v in FACING.items() if v == step)
                if own[0] == "room" and (own[1] == e.target or e.target in p.layouts and own[1] in {q.key for q in p.layouts[e.target].rooms}):
                    q = p.rooms[own[1]]
                    if q.shape not in CURVED and (sq[0] - q.at[0] if step[1] else sq[1] - q.at[1]) in opens(q, side):
                        self.went[r.line], self.crosses[r.line] = f"{q.key}:{side}", self.spots[(id(far), sq)]
                        self.corridors.append({"id": rid, "from": {"room": rid_of(q.key), "port": [round(v, 2) for v in pt]},
                                               "to": {"at": [pt[0] + step[0] * K / 2, pt[1] + step[1] * K / 2], "exit": {"text": f"To {far.target}"}},
                                               "via": [*pt, pt[0] + step[0] * K / 2, pt[1] + step[1] * K / 2], "width": round(r.width / CELL, 2),
                                               "origin": "plan", "doors": [door(e), None], "way": r.line, "flush": True})
                        return
        if not wa or not wb:
            self.failed.append(f"{label}: no free wall at {a.target if not wa else b.target}")
            return
        path = None
        if ra and rb and ra.layout and ra.layout == rb.layout and p.layouts[ra.layout].ready:   # a pattern's own way: wall middle to middle
            mid = lambda ws: sorted(ws, key=lambda w: (w[0][0], w[0][1]))[(len(ws) - 1) // 2:len(ws) // 2 + 1]
            path = self.run(rid, mid(wa), mid(wb), r.length)
        if path is None:
            path = self.run(rid, wa, wb, r.length)
        if path and self.plan.runs in ("none", "short", "mixed") and r.length == "short" and run_of(path) > CLOSE and not r.own \
                and any(e.target == ANY or e.target in p.layouts and p.layouts[e.target].mouths for e in (a, b)):   # a long way round, only to leave a pattern where it asks
            (kx, wx), (ky, wy) = (self.resolve(e, None, False) for e in (a, b))
            if wx and wy and (other := self.run(rid, wx, wy, r.length)) and run_of(other) * 1.5 < run_of(path):
                path, (ka, wa), (kb, wb) = other, (kx, wx), (ky, wy)
        if path is None and (a.facing or b.facing) and "facing" not in self.relax:   # this route's own walls give way first
            loose = [End(e.target) if e.target != p.bid and not e.seam else e for e in (a, b)]
            (ka, wa), (kb, wb) = (self.resolve(e, None) for e in loose)
            if wa and wb and (path := self.run(rid, wa, wb, r.length)) is not None:
                self.missed.append(f"{label}: no way by the walls asked, so it leaves by others")
                a, b = loose
        if path is None and any(e.target == ANY or e.target in p.layouts and p.layouts[e.target].mouths for e in (a, b)):
            free = [self.resolve(e, None, False) for e in (a, b)]   # then a layout's own ways out, for any wall it has
            if free[0][1] and free[1][1] and (path := self.run(rid, free[0][1], free[1][1], r.length)) is not None:
                (ka, wa), (kb, wb) = free
        if path is None and ka != "exit" and kb != "exit" and len(ends) == 2:
            if self.branch(rid, a, b, ka, wa, kb, wb, r, door, label):
                return
        if path is None:
            self.failed.append(f"{label}: no way from {a.target} to {b.target}")
            return
        self.take(path, rid)
        self.corridors.append(self.corridor(rid, path, (ka, wa, door(a), a), (kb, wb, door(b) if kb != "exit" else None, b), r))
        for k, e in enumerate(ends[2:], start=2):       # each further end: a branch to the nearest of the passage
            ke, we = self.resolve(e, None)
            trunk = {c for c, o in self.owner.items() if o == ("corr", rid)}
            goals = {(c[0] + vx, c[1] + vy) for c in trunk for vx, vy in FACING.values()} - trunk
            goals = {g for g in goals if self.free(g, rid + "b")}
            bid = f"{rid}b{k}"
            starts = [(sq, step) for sq, _, step in we]
            if ke == "exit":
                path, _ = self.search([(c, (0, 0)) for c in goals], {sq for sq, _, _ in we}, bid, join=frozenset({rid}))
                path = path[::-1] if path else None
            else:
                path, _ = self.search(starts, goals, bid, join=frozenset({rid}))
            if path is None and ke != "exit":            # else a passage of its own to another end, by any wall
                ke, we = self.resolve(End(e.target), None)
                for o in ends[:k]:
                    ko, wo = self.resolve(End(o.target) if o.target != p.bid else o, None)
                    if we and wo and (path := self.run(bid, we, wo, "short")) is not None:
                        self.take(path, bid)
                        self.corridors.append(self.corridor(bid, path, (ke, we, door(e), e),
                                                            (ko, wo, door(o) if ko != "exit" else None, o), r))
                        self.missed.append(f"{label}: {e.target} finds no way to the passage, so runs to {o.target}")
                        break
                else:
                    self.failed.append(f"{label}: no way from {e.target} to the passage")
                continue
            if path is None:
                self.failed.append(f"{label}: no way from {e.target} to the passage")
                continue
            self.take(path, bid, joins=True)
            joint = next(c for c in trunk if abs(c[0] - path[-1][0]) + abs(c[1] - path[-1][1]) == 1)
            self.corridors.append(self.corridor(bid, path, (ke, we, door(e) if ke != "exit" else None, e), ("join", joint, None, rid), r))

    def ends_of(self, e: End) -> set:
        """The rooms, by map id, the plan routes this end to: its own and every other end of a route it is an end of."""
        p = self.plan
        rooms_of = lambda t: {rid_of(t)} if t in p.rooms else {rid_of(q.key) for q in p.layouts[t].rooms} if t in p.layouts else set()
        out = rooms_of(e.target)
        for r in p.routes + self.woven + self.inner:
            if any(x.target == e.target for x in r.ends):
                for x in r.ends:
                    out |= rooms_of(x.target)
        return out

    def branch(self, rid, a, b, ka, wa, kb, wb, r, door, label) -> bool:
        """Where no passage of its own fits, one end's way off a passage that already leaves the other end."""
        for (x, kx, wx, dx), (y, ky, wy) in (((b, kb, wb, 1), (a, ka, wa)), ((a, ka, wa, 0), (b, kb, wb))):
            rooms = {rid_of(y.target)} if y.target in self.plan.rooms else \
                {rid_of(q.key) for q in self.plan.layouts[y.target].rooms} if y.target in self.plan.layouts else set()
            mine = self.ends_of(x)
            for c in list(self.corridors):
                if "corridor" in c["to"] or c["id"] in self.spokes or not ({c["from"].get("room"), c["to"].get("room")} & rooms):
                    continue
                if not {e["room"] for e in (c["from"], c["to"]) if "room" in e} <= mine | rooms:
                    continue                            # it would join rooms the plan does not
                trunk = {q for q, o in self.owner.items() if o == ("corr", c["id"])}
                ends = {(int(x // K) - EDGE + vx, int(y // K) - EDGE + vy) for x, y in (c["via"][:2], c["via"][-2:])
                        for vx, vy in [(0, 0)] + STEPS8}       # not at its doors
                goals = {(q[0] + vx, q[1] + vy) for q in trunk - ends for vx, vy in FACING.values()} - trunk
                goals = {g for g in goals if self.free(g, rid) and g not in ends}
                path, _ = self.search([(sq, step) for sq, _, step in wx], goals, rid, join=frozenset({c["id"]}))
                if path is None:
                    continue
                self.take(path, rid, joins=True)
                joint = next(q for q in trunk if abs(q[0] - path[-1][0]) + abs(q[1] - path[-1][1]) == 1)
                self.corridors.append(self.corridor(rid, path, (kx, wx, door(x), x), ("join", joint, None, c["id"]), r))
                self.missed.append(f"{label}: no wall of its own left free, so {x.target} joins the passage at {y.target}")
                return True
        return False

    def corridor(self, rid, path, a, b, r: Route) -> dict:
        """An artgen corridor along these squares: from a's wall to b's, a passage's end, or the block's edge."""
        centre = lambda c: [(c[0] + EDGE) * K + K / 2, (c[1] + EDGE) * K + K / 2]

        def end(spec, sq):
            kind, ws, door, e = spec
            if kind == "join":
                return {"corridor": e, "near": centre(ws)}, None
            pt, step = next((w[1], w[2]) for w in ws if w[0] == sq)
            if kind != "exit" and any(x.seam for x in r.ends):
                self.went[r.line] = f"{self.owner_room(sq, step)}:{next(f for f, v in FACING.items() if v == step)}"
            if kind == "exit":
                if e.seam:
                    self.crosses[r.line] = self.spots[(id(e), sq)]
                x, y = centre(sq)
                return {"at": [x + step[0] * K / 2, y + step[1] * K / 2],
                        "exit": {"text": f"To {e.target}" if e.target != self.plan.bid else "Out"}}, None
            room = e.target if e.target in self.plan.rooms else self.owner_room(sq, step)
            if self.plan.rooms[room].shape == "diamond":   # met at its point: an opening, no door
                door = None
            return {"room": rid_of(room), "port": [round(pt[0], 2), round(pt[1], 2)]}, door
        f, df = end(a, path[0])
        t, dt = end(b, path[-1]) if b[0] != "join" else end(b, None)
        pts = [centre(c) for c in path]
        if b[0] == "join":
            pts.append(centre(b[1]))
        bends = [pts[0]]
        for p0, p1, p2 in zip(pts, pts[1:], pts[2:]):
            if (p1[0] - p0[0]) * (p2[1] - p1[1]) != (p1[1] - p0[1]) * (p2[0] - p1[0]):
                bends.append(p1)
        bends.append(pts[-1])
        bends = [b for k, b in enumerate(bends) if not k or b != bends[k - 1]]
        via = [v for p in bends for v in p]
        rim = [q for q in path if self.deep[q[0]][q[1]] == 1 and q not in ((path[0],) if a[0] == "exit" else (path[-1],) if b[0] == "exit" else ())]
        rough = r.style == "natural" and not (rim and self.plan.shaped)   # by the block's edge its walls are smooth, and stay inside it
        c = {"id": rid, "from": f, "to": t, "via": via, "width": round(r.width / CELL, 2), "origin": "plan",
             "doors": [df, dt], **({"way": r.line} if any(x.seam for x in r.ends) else {}), **({"style": "natural"} if rough else {})}
        if r.label:
            c["label"] = r.label
        return c

    def owner_room(self, sq, step) -> str:
        own = self.owner.get((sq[0] - step[0], sq[1] - step[1]))
        return own[1] if own else ""

    def solve(self):
        self.stairs = []
        items, first, self.tight = self.items(), set(), False
        for k in range(4):                              # an item that found no room is placed earlier, and all again
            self.unplaced, self.owner, self.missed, self.cleft, self.crossable, self.beside = [], {}, [], set(), set(), {}
            clefts = self.lay_clefts()
            for r in self.plan.rooms.values():
                r.at = None
            for it in items:
                it.at = None
            self.place(items, first)
            if not self.unplaced:
                break
            first |= set(self.unplaced)
            self.tight = k >= 1
        self.notes += [f"{k} finds no room in the block" for k in self.unplaced]
        self.woven = self.weave()
        self.hugging = {(c[0] + vx, c[1] + vy) for c, o in self.owner.items() if o[0] == "room" for vx, vy in FACING.values()}
        self.corridors += clefts
        unplaced = [k for k, r in self.plan.rooms.items() if r.at is None]
        self.failed += [f"{k} was not placed" for k in unplaced]
        base = (dict(self.owner), list(self.corridors), list(self.failed), list(self.missed))
        best, first = None, []
        for _ in range(4):                              # a way left unrouted is routed first, and every way again
            self.owner, self.corridors, self.failed, self.missed = dict(base[0]), list(base[1]), list(base[2]), list(base[3])
            self.beside, self.links, self.stairs, self.stuck, self.length_error, self.crossed = {}, [], [], [], 0, 0
            self.between, self.near = set(), 0
            self.spokes, self.doorways = set(), {}
            self.route_all(first)
            self.failed += [f"{o[1]} leaves the block's ground" for o in sorted({o for q, o in self.owner.items() if not self.ok(*q)})]
            got = (len(self.failed), self.crossed, len(self.missed), self.length_error)
            if best is None or got < best[0]:
                best = (got, dict(self.owner), list(self.corridors), list(self.failed), list(self.missed), dict(self.beside),
                        list(self.links), list(self.stairs), self.length_error, self.crossed, dict(self.doorways), set(self.spokes), set(self.between), self.near)
            if not self.stuck:
                break
            first = list(dict.fromkeys(self.stuck + first))
        (_, self.owner, self.corridors, self.failed, self.missed, self.beside, self.links, self.stairs,
         self.length_error, self.crossed, self.doorways, self.spokes, self.between, self.near) = best
        if self.plan.free:
            self.crop()
        self.check_hints()
        self.find_parts()
        return self

    def find_parts(self):
        """Each room no location holds, as a part of the location it opens off: the nearest reached from a location
        through such rooms alone, its letter the order it is reached in, and the room it opens off and how."""
        p, ways = self.plan, {}
        for a, b, _, _ in self.links:
            ways.setdefault(a, []).append((b, "door"))
            ways.setdefault(b, []).append((a, "door"))
        nets: dict[str, set] = {}
        for c in self.corridors:
            if c["id"] in self.crossable:
                continue
            root = c["to"].get("corridor") or c["id"]
            nets.setdefault(root, set()).update(e["room"].replace("-", ".") if e["room"].replace("-", ".") in p.rooms
                                                 else e["room"] for e in (c["from"], c["to"]) if "room" in e)
        for net in nets.values():
            keys = [k for k in (x if x in p.rooms else next((q for q in p.rooms if rid_of(q) == x), x) for x in net)]
            for a in keys:
                ways.setdefault(a, []).extend((b, "passage") for b in keys if b != a)
        self.parts: dict[str, tuple[str, str, str, str]] = {}   # room -> (location, letter, opens off, kind)
        count: dict[str, int] = {}
        queue = sorted(k for k, r in p.rooms.items() if r.named and r.at)
        owner = {k: k for k in queue}
        while queue:
            here = queue.pop(0)
            for there, kind in sorted(ways.get(here, []), key=lambda w: (w[1] != "door", w[0])):
                r = p.rooms.get(there)
                if r is None or r.named or there in owner or r.at is None:
                    continue
                loc = owner[here]
                owner[there] = loc
                count[loc] = count.get(loc, 0) + 1
                letter = "abcdefghijklmnopqrstuvwxyz"[(count[loc] - 1) % 26]
                self.parts[there] = (loc, letter, here if here == loc else self.parts[here][0] + self.parts[here][1], kind)
                queue.append(there)
        for k, r in p.rooms.items():
            if not r.named and r.at and k not in self.parts:
                self.notes.append(f"{k} opens off no location: no write-up holds it")

    def part_label(self, key: str) -> str | None:
        got = getattr(self, "parts", {}).get(key)
        return got[0] + got[1] if got else None

    def check_hints(self):
        for k, (e, n) in self.plan.pins.items():
            r = self.plan.rooms.get(k)
            if r and r.at:
                x = (r.at[0] + r.w / 2 - self.gw / 2) * SQ + self.ox
                y = (self.gh / 2 - r.at[1] - r.h / 2) * SQ + self.oy
                if abs(x - e) > r.w * SQ / 2 or abs(y - n) > r.h * SQ / 2:
                    self.missed.append(f"{k} stands at {x:g},{y:g}, not over the room its stair meets at {e:g},{n:g}: "
                                       f"solve this level --free, then place the next")
        cover, (lo, hi) = self.carved(), self.plan.fill
        if self.plan.shaped and not lo - .02 <= cover <= hi + .02:
            self.notes.append(f"{cover:.0%} of the block is carved, outside the fill of {lo:.0%}-{hi:.0%}: "
                              f"{'grow the rooms or shrink the outline' if cover < lo else 'shrink the rooms or grow the outline'}")
        for it in self.placed:
            if it.facing in FACING:
                fx = (it.at[0] + it.w / 2) / self.gw
                fy = (it.at[1] + it.h / 2) / self.gh
                v = {"north": fy, "south": 1 - fy, "west": fx, "east": 1 - fx}[it.facing]
                if v > .5:
                    self.missed.append(f"{it.key} is not in the {it.facing} of the block")
                elif it.side:
                    t = fx if it.facing in ("north", "south") else fy
                    if (t > .5) == (it.side in "wn"):
                        self.missed.append(f"{it.key} is not on the {it.side} side")

    def carved(self) -> float:
        """The share of its ground that is rooms and passages, not rock."""
        ways = sum(o[0] == "corr" for o in self.owner.values()) * self.plan.width / SQ
        return (sum(r.w * r.h for r in self.plan.rooms.values() if r.at) + ways) / max(1, self.cells)

    def sheet(self) -> tuple[float, float, float, float]:
        """Its map's sheet as the block lies in the region: squares across and along, and its middle in feet."""
        if not self.plan.angle:
            return self.gw, self.gh, self.ox, self.oy
        xs, ys = zip(*(self.plan.out(*q) for q in self.poly))
        return math.ceil((max(xs) - min(xs)) / SQ), math.ceil((max(ys) - min(ys)) / SQ), (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2

    def spot(self, r: Room) -> tuple[float, float]:
        """A placed room's centre as it lies in the region, feet from the block's."""
        return self.plan.out((r.at[0] + r.w / 2 - self.gw / 2) * SQ + self.ox, (self.gh / 2 - r.at[1] - r.h / 2) * SQ + self.oy)

    def spread(self) -> float:
        """How far from the middle of its ground its rooms stand, 1 where they are spread through all of it."""
        far = lambda sq: math.hypot(sq[0] + .5 - self.mid[0], sq[1] + .5 - self.mid[1])
        rooms = [far(q) for q, o in self.owner.items() if o[0] == "room"]
        ground = [far((i, j)) for i in range(self.gw) for j in range(self.gh) if self.ok(i, j)]
        return (sum(rooms) / max(1, len(rooms))) / max(.1, sum(ground) / max(1, len(ground)))

    def walks(self) -> list[tuple[float, int, float]]:
        """Each passage between its layouts and loose rooms: how long it is in squares, its turns, and the straight line between its ends."""
        out = []
        for c in self.corridors:
            if c["id"] in self.between:
                pts = list(zip(c["via"][::2], c["via"][1::2]))
                out.append((sum(math.dist(*q) for q in zip(pts, pts[1:])) / K + 1, max(0, len(pts) - 2), math.dist(pts[0], pts[-1]) / K + 1))
        return out

    def misses(self) -> dict[str, float]:
        """How far it falls short of each thing its plan asks, from 0 to 1, by the lever that would mend it."""
        p, clamp = self.plan, lambda v: max(0.0, min(1.0, v))
        mean = lambda v: sum(v) / len(v) if v else 0.0
        walks, reach = self.walks(), max(4.0, .3 * max(self.gw, self.gh))
        short, long = lambda n: clamp((n - CLOSE) / 8), lambda n: clamp(1 - n / reach)
        out = {k: len(v) / max(1, len(p.rooms)) for k, v in p.changed.items()}
        if p.shaped:
            cover = self.carved()
            out["fill"] = clamp(2 * abs(p.aim - cover) / p.aim) if p.aim else clamp(4 * max(p.fill[0] - cover, cover - p.fill[1], 0))
            if p.pack and (p.corridors or "pack" in p.head.props):
                out["pack"] = {"centre": clamp(self.spread() - .5), "edges": clamp(1.5 - self.spread()), "even": clamp(2 * abs(self.spread() - 1))}[p.pack]
        runs = sorted([0.0] * self.near + [n for n, _, _ in walks])
        half = (len(runs) + 1) // 2
        out["runs"] = {"none": mean([clamp(n / 8) for n in runs]), "short": mean([short(n) for n in runs]), "long": mean([long(n) for n in runs]),
                       "mixed": mean([short(n) for n in runs[:half]] + [long(n) for n in runs[half:]])}.get(p.runs, 0.0)
        out["runs"] = clamp(out["runs"] + self.length_error / 40)
        turned = [(n, bends, line) for n, bends, line in walks if n > CLOSE]
        out["course"] = {"straight": mean([clamp(b / 3) for _, b, _ in turned]),
                         "winding": mean([clamp(1 - b / max(2, n / 4)) for n, b, _ in turned])}.get(p.course, 0.0)
        out["place"] = clamp(len(self.missed) / 10)
        return out

    def score_of(self) -> tuple:
        """What a better solve has less of: ways unrouted, passages crossed, then what it misses, each lever counting for more the
        longer its plan keeps to it; of two alike, the one with less passage."""
        got = self.misses()
        return (len(self.failed), self.crossed, round(sum(got.get(k, 0) / (n + 1) for n, k in enumerate(self.plan.keep)), 4),
                sum(len(c["via"]) for c in self.corridors))


def run_of(path: list) -> float:
    """A path's length in squares, a diagonal step its diagonal."""
    return 1 + sum(math.dist(a, b) for a, b in zip(path, path[1:]))


def longest(squares: set) -> tuple[int, int] | None:
    """The first and last square of the longest unbroken run in a set of squares along one line."""
    best, run = None, None
    for k in sorted(squares):
        run = (run[0], k) if run and k == run[1] + 1 else (k, k)
        if best is None or run[1] - run[0] > best[1] - best[0]:
            best = run
    return best


def rid_of(code: str) -> str:
    return code.replace(".", "-")


# -- the map ----------------------------------------------------------------------------------

def drawn(room: dict) -> list[tuple[float, float]]:
    """A map's room as points, in cells: what artgen draws of its shape, a cave's walls rough."""
    x, y, w, h = room["x"], room["y"], room["w"], room["h"]
    if room.get("points"):
        return list(zip(room["points"][::2], room["points"][1::2]))
    if room["shape"] == "octagon":
        c = room["cut"] * min(w, h)
        return [(x + a, y + b) for a, b in ((c, 0), (w - c, 0), (w, c), (w, h - c), (w - c, h), (c, h), (0, h - c), (0, c))]
    if room["shape"] == "hexagon":
        return [(x + a * w, y + b * h) for a, b in ((.25, 0), (.75, 0), (1, .5), (.75, 1), (.25, 1), (0, .5))]
    if room["shape"] in ("circle", "cave"):
        rng, rough = random.Random(room.get("seed", 1)), .16 if room["shape"] == "cave" else 0
        waves = [(rng.uniform(.3, 1) * rough / k, k, rng.uniform(0, 2 * math.pi)) for k in (2, 3, 5)]
        reach = lambda t: 1 - sum(a * (1 + math.sin(k * t + f)) / 2 for a, k, f in waves)
        return [(x + w / 2 * (1 + reach(t) * math.cos(t)), y + h / 2 * (1 + reach(t) * math.sin(t)))
                for t in (2 * math.pi * k / 48 for k in range(48))]
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def lay_over(s: Solver, m: dict) -> None:
    """A map drawn in a turned block's own frame, laid as the block lies in the region: every room its points, every
    passage and door turned with it."""
    w, h, ox, oy = s.sheet()

    def put(u, v):
        x, y = s.plan.out((u / K - EDGE - s.gw / 2) * SQ + s.ox, (s.gh / 2 - v / K + EDGE) * SQ + s.oy)
        return round(((x - ox) / SQ + w / 2 + EDGE) * K, 9), round((h / 2 - (y - oy) / SQ + EDGE) * K, 9)   # so fine, slanted walls that meet are one
    turn = lambda v: [c for u in zip(v[::2], v[1::2]) for c in put(*u)]
    for room in m["rooms"]:
        x, y, rw, rh = room["x"], room["y"], room["w"], room["h"]
        for e in room.get("exits", []):                 # a stair by its wall
            vx, vy = {"n": (0, -1), "s": (0, 1), "e": (1, 0), "w": (-1, 0)}[e.pop("side")]
            e["at"] = list(put(x + rw / 2 + vx * (rw / 2 - 1.5), y + rh / 2 + vy * (rh / 2 - 1.5)))
            e["angle"] = round((math.degrees(math.atan2(vy, vx)) + s.plan.angle) % 360, 1)
        if room["shape"] == "circle" and rw == rh:
            cx, cy = put(x + rw / 2, y + rh / 2)
            room["x"], room["y"] = round(cx - rw / 2, 3), round(cy - rh / 2, 3)
            continue
        pts = [put(*q) for q in drawn(room)]
        for k in ("cut", "seed"):
            room.pop(k, None)
        xs, ys = zip(*pts)
        room.update(shape="poly", points=[c for q in pts for c in q], x=min(xs), y=min(ys), w=round(max(xs) - min(xs), 9), h=round(max(ys) - min(ys), 9))
    m["corridors"] = [{**c, "via": turn(c["via"]), **{side: {k: turn(v) if k in ("at", "port", "near") else v for k, v in c[side].items()}
                                                      for side in ("from", "to")}} for c in m["corridors"]]
    for x in m["connections"]:
        x["at"] = turn(x["at"])
    m["grids"] = [{"rooms": [room["id"] for room in m["rooms"]], "angle": round((s.plan.angle + 45) % 90 - 45, 1), "at": list(put(EDGE * K, EDGE * K))}]
    m["bounds"], m["cols"], m["rows"] = turn(m["bounds"]), (w + 2 * EDGE) * K, (h + 2 * EDGE) * K


def dungeon_file(s: Solver, title: str | None = None, look: bool = True) -> dict:
    p = s.plan
    rooms = []
    for k, r in p.rooms.items():
        if r.at is None:
            continue
        shape = SHAPES[r.shape]
        room = {"id": rid_of(k), "shape": shape, "x": (r.at[0] + EDGE) * K, "y": (r.at[1] + EDGE) * K,
                "w": r.w * K, "h": r.h * K, "number": False, "origin": "plan"}
        if r.named:
            room["label"] = r.label or k
        else:                                           # a part: its location's code and its letter
            room["label"] = s.part_label(k) or r.label or ""
        if shape == "octagon":
            room["cut"] = round(1 / (2 + math.sqrt(2)), 4)
        if shape == "cave":                             # organic: the same room draws the same walls
            room["seed"] = sum(map(ord, k)) % 997 + 1
        if (pts := outline(r)) is not None:
            room["points"] = [round(v, 3) for a, b in pts for v in (room["x"] + a * K, room["y"] + b * K)]
        rooms.append(room)
    for key, way, side, far in s.stairs:
        room = next(x for x in rooms if x["id"] == rid_of(key))
        sides = [x["side"] for x in room.get("exits", [])]
        side = next((d for d in [side] + list("nesw") if d not in sides), side)   # each stair by a wall of its own
        room.setdefault("exits", []).append({"kind": "stairs-up" if way == "up" else "stairs-down", "side": side,
                                             "text": f"{'Up' if way == 'up' else 'Down'} to {far}"})
    cx, cy = s.gw / 2, s.gh / 2
    bounds = [v for x, y in s.poly for v in (round((cx + (x - s.ox) / SQ + EDGE) * K, 2), round((cy - (y - s.oy) / SQ + EDGE) * K, 2))]
    m = {"id": rid_of(p.bid), "version": 2, "seed": s.seed, "cols": (s.gw + 2 * EDGE) * K, "rows": (s.gh + 2 * EDGE) * K,
         "grid": {"show": True, "size": K, "sub": True, "clip": "floor"},
         "style": {"hatch": "full", "wall": 1.5}, "scale": {"perCell": CELL, "unit": "ft"},
         "numbers": False, "scaleBar": True, "compass": False, "furniture": {"place": "outside"},
         "rooms": rooms, "corridors": [{k: copy.deepcopy(v) for k, v in c.items() if k not in ("way", "flush")} for c in s.corridors],
         "connections": [{"a": rid_of(a), "b": rid_of(b), "at": [round(mid[0], 2), round(mid[1], 2)],
                          "kind": d if d in DOORS and d != "none" else "open", "origin": "plan"} for a, b, d, mid in s.links],
         "overlay": {"labels": [], "symbols": []}, "bounds": bounds}
    if p.angle:
        lay_over(s, m)
    if title:
        m["title"] = title
    if look:
        try:
            import dungeon
            dungeon.look_over(m, m["style"])
        except Exception:                               # a plan tried outside the setting keeps the plain look
            pass
    return m


# -- solving ------------------------------------------------------------------------------------

SAID = {"side": "sides set aside", "facing": "facings set aside", "course": "the passages' course set aside", "pack": "the packing set aside",
        "length": "lengths set aside", "fill": "rooms of no stated size made smaller", "cross": "passages let cross",
        "size": "rooms made smaller than stated", "shape": "rooms' shapes made plainer", "grow": "the ground grown"}
LETS = {"place": ("side", "facing"), "runs": ("length",)}   # the goals a lever sets aside, where not its own name


def ladder(p: Plan) -> list[tuple[frozenset, int | None]]:
    """What a plan lets go, a little more each time, until every room stands on its ground and every way routes: the levers from
    the last its `keep` names back to the first, each with the steps its rooms shrink by. Its shape is never on the list."""
    out, gone = [(frozenset(), None)], frozenset()
    if p.free:
        p.keep = [k for k in p.keep if k not in ("fill", "size", "shape")]
    for k in reversed(p.keep):
        if k in ("course", "pack") and k not in p.head.props:
            continue
        if k in ("size", "shape") and "cross" not in gone:
            gone |= {"cross"}
            out.append((gone, out[-1][1]))
        for goal in LETS.get(k, (k,)):
            gone |= {goal}
            out += [(gone, -n) for n in (2, 5, 10, 20, 40)] if k in ("fill", "size") else [(gone, out[-1][1])]
    return out + ([(gone | {"grow"}, None), (gone | {"grow", "cross"}, None)] if not p.shaped else [])


def rank(s: Solver) -> tuple:
    """Of two solves the better is the lesser: every way routed, then the least let go, then nearest what its plan asks."""
    return (len(s.failed), s.lacks, s.level, *s.score_of()[1:])


def solve(lines: list[kdl.Node], bid: str, seeds: int = 16, others: dict | None = None,
          pins: dict | None = None, only: int | None = None, met: dict | None = None) -> tuple[Solver | None, list[str]]:
    """The best attempt at a block's plan. Where its `fill` is one share, its ready layouts are stretched, or shrunk, until what is
    carved comes near it, and the solve nearest all its plan asks is kept."""
    s, said = attempt(lines, bid, seeds, others, pins, only, met)
    if s is None or s.plan.aim is None or not s.plan.shaped or only or s.failed or "stretch" in s.plan.head.props:
        return s, said
    best, low, high, relax, level = s, s.plan.stretched, None, s.relax, s.level
    way = 1 if s.plan.aim > s.carved() else -1
    leap, steps = way, low + way
    for _ in range(9):
        s, _ = attempt(lines, bid, min(seeds, 6), others, pins, None, met, steps, relax, level)
        off = (s.plan.aim - s.carved()) * way
        if rank(s) < rank(best):
            best = s
        if s.failed or s.crossed > best.crossed or off < 0 or s.plan.stretched != steps:
            high = steps
        else:
            low = steps
        if abs(off) < .015 and best is s or high is not None and abs(high - low) < 2:
            break
        leap *= 2
        steps = int((low + high) / 2) if high is not None else low + leap
    return best, said


def attempt(lines: list[kdl.Node], bid: str, seeds: int = 16, others: dict | None = None, pins: dict | None = None,
            only: int | None = None, met: dict | None = None, steps: int | None = None, relax: frozenset = frozenset(), level: int = 0) -> tuple[Solver | None, list[str]]:
    """The best solve of a block's plan as it stands: over seeds, then down the ladder of goals set aside until every
    way routes and each stair to a block already laid out (met) finds two rooms; with the plan's own problems. Given `steps`,
    its rooms stretched by them, and only the goals of `relax` set aside."""
    best, lacks = None, lambda s: stairs({**met, bid: s}, lines)[1] if met else 0
    try:
        first = Plan(bid, lines, others, pins)
    except ValueError as e:
        return None, [str(e)]
    stood = {k: v for s in (met or {}).values() if s and s.plan.xyz[2] != first.xyz[2] for k, v in standing(s).items()}
    over, under = {}, set()
    for a, b in [q for n in lines if n.name == "Route" and len(e := [w.split(":")[0] for w in words(n.props.get("ends"))]) == 2 for q in (e, e[::-1])]:
        if a in first.rooms and b in stood:
            x, y, w, h = stood[b]
            under.add(a)
            over[a] = [(x - w / 2 + SQ * (i + .5), y - h / 2 + SQ * (j + .5)) for i in range(int(w // SQ)) for j in range(int(h // SQ))]
        elif a in first.rooms and (n := next((n for n in lines if n.name == "Design" and n.props.get("outline") and
                                              b in [str(n.args[0])] + words(n.props.get("locations")) and str(n.args[0]) != bid), None)):
            far = Plan(str(n.args[0]), [n])
            if far.xyz[2] != first.xyz[2]:
                held = ground(far)
                over[a] = [(x * SQ / 2, y * SQ / 2) for x, y in held if all((x + 2 * i, y + 2 * j) in held for i, j in STEPS8)]
    gave = words(first.head.props.get("gave"))
    rungs = [(frozenset(gave), None)] if only and gave else [(frozenset(relax), steps)] if steps is not None else ladder(first)
    if seeds >= 16:                                     # a small block's solve is quick, and its few rooms want more tries
        seeds = max(seeds, min(64, 480 // max(1, len(first.rooms))))
    easy = not (first.runs or first.course or first.head.props.get("pack"))   # nothing asked that one solve may do better than another
    tried: set = set()
    for level, (relax, shrunk) in enumerate(rungs, start=level):
        if best and best.unplaced and not relax & {"fill", "size", "shape", "grow"}:
            continue                                    # no room for a room: only smaller ones help
        if shrunk and steps is None and (had := (relax, Plan(bid, lines, others, pins, 1, relax, shrunk).stretched)) in tried | {(relax, 0)}:
            continue                                    # nothing left to shrink
        elif shrunk and steps is None:
            tried.add(had)
        for seed in [only] if only else range(1, (max(6, seeds // 3) if shrunk and steps is None else seeds) + 1):
            p = Plan(bid, lines, others, pins, seed, relax, shrunk)
            p.under = under
            p.over = {k: [p.own(x - p.xyz[0], y - p.xyz[1]) for x, y in spots] for k, spots in over.items()}
            s = Solver(p, seed, set(relax)).solve()
            s.lacks, s.level = lacks(s), level
            if best is None or rank(s) < rank(best):
                best = s
            if not s.failed and not s.missed and not s.crossed and not s.lacks and (easy or s.score_of()[2] < .03):
                break
        if not best.failed and (not best.lacks or relax >= {"side", "facing"}):
            break
    if best.relax:
        best.notes.append("to keep every room on its ground and every way routed: " + ", ".join(SAID[k] for k in SAID if k in best.relax))
    return best, best.plan.problems


def loops_of(ways: list[list]) -> int:
    """The loops in a set of ways, each a list of what it joins: every one past the fewest that hold them together."""
    up, loops = {}, 0

    def root(x):
        while up.setdefault(x, x) != x:
            x = up[x]
        return x
    for ends in ways:
        for a, b in zip(ends, ends[1:]):
            loops += root(a) == root(b)
            up[root(a)] = root(b)
    return loops


def report(s: Solver) -> list[str]:
    p = s.plan
    out = []
    out.append(f"{p.bid}: {len(p.rooms)} rooms ({sum(r.named for r in p.rooms.values())} locations), "
               f"{len(s.corridors)} passages, {len(s.links)} doors through shared walls; seed {s.seed}; "
               f"{s.carved():.0%} of the block is carved " +
               (f"(asked {f'{p.aim:.0%}' if p.aim else f'{p.fill[0]:.0%}-{p.fill[1]:.0%}'})" if p.shaped else "(it states no shape, so it took what ground it needed)"))
    nets = defaultdict(set)
    for c in s.corridors:
        if c["id"] not in s.crossable:
            nets[c["to"].get("corridor") or c["id"]] |= {e["room"] for e in (c["from"], c["to"]) if "room" in e}
    ways = [[rid_of(a), rid_of(b)] for a, b, *_ in s.links] + [sorted(n) for n in nets.values()]
    out[-1] += f"; {loops_of(ways)} loops inside"
    if p.runs or p.course:
        walks = sorted(n for n, _, _ in s.walks())
        out.append(f"  passages asked: {', '.join(v for v in (p.runs and f'runs {p.runs}', p.course) if v)}; got {s.near} layouts or rooms met wall to wall, "
                   + (f"{len(walks)} passages of {walks[0] * SQ:.0f} to {walks[-1] * SQ:.0f} ft, {sum(b for _, b, _ in s.walks())} turns in them" if walks else "no passage"))
    worst = [f"{k} {v:.0%}" for k in p.keep if (v := s.misses().get(k, 0)) >= .25]
    if worst:
        out.append(f"  short of what it asks, by how far: {', '.join(worst)}")
    for c in s.corridors:
        out.append(f"  {c['id']}: {describe(c)}")
    for x in s.failed:
        out.append(f"  UNROUTED: {x}")
    for x in s.missed:
        out.append(f"  goal missed: {x}")
    for x in s.notes:
        out.append(f"  note: {x}")
    if s.crossed:
        out.append(f"  note: {s.crossed} square(s) where passages cross or run together")
    return out


def describe(c: dict) -> str:
    def end(e):
        return e.get("room") or (f"passage {e['corridor']}" if "corridor" in e else e.get("exit", {}).get("text", "edge"))
    pts = list(zip(c["via"][::2], c["via"][1::2]))
    run = sum(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pts, pts[1:])) * CELL + SQ
    return f"{end(c['from'])} to {end(c['to'])}, about {run:.0f} ft"


def engine(*args) -> tuple[int, str]:
    import subprocess
    js = Path(__file__).resolve().parent / "artgen" / "artgen-maps.js"
    done = subprocess.run(["node", str(js), *map(str, args)], capture_output=True, text=True)
    return done.returncode, done.stdout + done.stderr


def write(s: Solver, out: Path, render: bool = True) -> list[str]:
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"{s.plan.bid}.json"
    f.write_text(json.dumps(dungeon_file(s), indent=1))
    said = []
    code, text = engine("dungeon", "check", "--file", f, "--json")
    try:
        got = json.loads(text[text.index("{"):])
        leaving = {f"corridors[{k}]" for k, c in enumerate(s.corridors) if "exit" in c["to"] or "exit" in c["from"]}
        clefts = {f"crosses corridor {k} " for k, c in enumerate(s.corridors) if c["id"] in s.crossable}
        said += [f"  map {w.get('id', 'error')}: {w['path']}: {w['message']}" for w in got.get("errors", []) + got.get("warnings", [])
                 if not (w.get("id") == "outside-bounds" and w["path"] in leaving)
                 and not (w.get("id") == "corridors-cross" and any(c in w["message"] for c in clefts))]
    except (ValueError, KeyError):
        said.append(f"  map check: {text.strip()[:300]}")
    if render:
        engine("dungeon", "render", "--file", f, "--format", "png", "--out", out, "--ppu", 24)
        said.append(f"  drawn: {out / (s.plan.bid + '.png')}")
    return said


def lines_of(path: Path) -> list[kdl.Node]:
    text = path.read_text()
    return expand(kdl.fenced(text) if "```kdl" in text else kdl.parse(text))


def region_lines(codes: list[str]) -> list[kdl.Node]:
    """Several regions' Design lines as one place: each block where its region stands."""
    folder, out = Path(__file__).resolve().parent.parent / "setting" / "region", []
    stands = {str(n.args[0]): n.props.get("xyz") for n in kdl.fenced((folder / "Regions.md").read_text()) if n.name == "Region"}
    axes = lambda v: ([float(c) for c in str(v or "0,0,0").split(",")] + [0.0] * 3)[:3]
    for code in codes:
        for n in kdl.fenced((folder / code / "Design.md").read_text()):
            if n.name == "Design":
                n.props["xyz"] = ",".join(f"{a + b:g}" for a, b in zip(axes(stands.get(code)), axes(n.props.get("xyz"))))
            out.append(n)
    return expand(out)


# -- patterns, and the ways between blocks --------------------------------------------------------

def node(name: str, line: int, args, props: dict) -> kdl.Node:
    n = kdl.Node(name, line)
    n.args, n.props = list(args), dict(props)
    return n


def turned(n: kdl.Node) -> kdl.Node:
    """A plan line a quarter turn clockwise."""
    q, spin = dict(n.props), lambda x, y: f"{y:g},{-x:g}"
    if xy := point(q.get("xyz")):
        q["xyz"] = spin(*xy)
    if "width" in q and "length" in q and n.name in ("Room", "Layout"):
        q["width"], q["length"] = q["length"], q["width"]
    if bits := str(q.get("outline", "")).split():
        q["outline"] = f"rect {bits[2]} {bits[1]}" if bits[0] == "rect" else \
            "poly " + " ".join(spin(*point(b)) for b in bits[1:]) if bits[0] == "poly" else q["outline"]
    if "bearing" in q or q.get("arrange") == "radial":
        q["bearing"] = (float(q.get("bearing", 0)) + 90) % 360
    for k in ("facing", "side", "align", "arrange"):
        if q.get(k) in TURN:
            q[k] = TURN[q[k]]
    if n.name == "Route":
        q["ends"] = ", ".join(":".join([e.split(":")[0]] + [TURN.get(b, b) for b in e.split(":")[1:]]) for e in words(q["ends"]))
    return node(n.name, n.line, n.args, q)


def pattern(name: str, turn: int = 0) -> list[kdl.Node]:
    """A pattern's lines, turned; a column turned to a row runs the other way, so its rooms are read backward."""
    lines = kdl.fenced((PATTERNS / f"{name}.md").read_text())
    for _ in range(turn // 90 % 4):
        for i in {n.props.get("id") for n in lines if n.name == "Layout" and n.props.get("arrange") == "column"}:
            spots = [k for k, n in enumerate(lines) if n.name == "Room" and n.props.get("layout") == i]
            for k, m in zip(spots, [lines[k] for k in reversed(spots)]):
                lines[k] = m
        lines = [turned(n) for n in lines]
    return lines


def expand(lines: list[kdl.Node]) -> list[kdl.Node]:
    """Plan lines with each Layout's `pattern` written out over its locations, and each way between two blocks that lie
    side by side given the place it crosses their border."""
    faced = {e.split(":")[0] for n in lines if n.name == "Route" for e in words(n.props.get("ends")) if ":" in e}
    lines = [node(n.name, n.line, n.args, n.props) if n.name in ("Design", "Route", "Layout") else n for n in lines]
    heads = {str(n.args[0]): n for n in lines if n.name == "Design" and n.args}
    faults: dict[str, list] = defaultdict(list)
    own = {str(n.args[0]): n for n in lines if n.name == "Room" and n.args and CODE_RE.fullmatch(str(n.args[0]))}
    out = [n for n in lines if n.name != "Room" or str(n.args[0]) not in own]
    for lay in [n for n in lines if n.name == "Layout" and n.args and n.props.get("pattern")]:
        q, bid = lay.props, str(lay.args[0])
        settled = "turn" in q or str(q["id"]) in faced
        name, turn, codes = str(q.pop("pattern")), int(q.pop("turn", 0)), words(q.pop("locations", ""))
        if turn % 90 or not (PATTERNS / f"{name}.md").exists():
            faults[bid].append(f"line {lay.line}: pattern {name} turned {turn} is none of "
                               f"{', '.join(sorted(f.stem for f in PATTERNS.glob('*.md')))}, turned 90, 180 or 270")
            continue
        got = pattern(name, turn)
        roles = words(next(n for n in got if n.name == "Design").props["locations"])
        if not 0 < len(codes) <= len(roles):
            faults[bid].append(f"line {lay.line}: pattern {name} holds 1 to {len(roles)} locations, not {len(codes)}")
        as_code = dict(zip(roles, codes))
        model = next(n for n in got if n.name == "Layout").props
        lay.props = {**{k: v for k, v in model.items() if k not in ("id", "xyz", "entry")}, **q, "made": name, "mouths": []}
        lay.props["loose"] = not settled and not any(
            c in faced or c in own and {"xyz", "facing", "width", "length"} & set(own[c].props) for c in codes)
        if model.get("arrange") == "radial":
            lay.props["entry"] = as_code.get(model.get("entry"), codes[0] if codes else "")
        for n in got:
            if n.name == "Room" and (code := as_code.get(str(n.args[0]))):
                mine = own.pop(code, None)
                out.append(node("Room", mine.line if mine else lay.line, [code],
                                {**n.props, **(mine.props if mine else {}), "layout": q["id"],
                                 "sized": bool(mine and {"width", "length"} & set(mine.props))}))
            elif n.name == "Route":
                ends = [e.split(":") for e in words(n.props["ends"])]
                if BLOCK_RE.fullmatch(ends[1][0]):      # a way out of the pattern
                    if ends[0][0] in as_code:
                        lay.props["mouths"].append((as_code[ends[0][0]], (ends[0] + [None])[1]))
                elif all(e[0] in as_code for e in ends):
                    out.append(node("Route", lay.line, [bid], {**n.props, "own": True, "ends": ", ".join(":".join([as_code[e[0]]] + e[1:]) for e in ends)}))
    out += own.values()
    seams(out, heads, faults)
    for b, said in faults.items():
        heads[b].props["faults"] = said
    return out


def ground(p: Plan) -> set[tuple[int, int]]:
    """The squares a block takes of its floor, each by twice its centre in squares from the region's origin."""
    lies = [(x + p.xyz[0], y + p.xyz[1]) for x, y in p.lies]
    xs, ys = zip(*lies)
    return {(2 * i + 1, 2 * j + 1) for i in range(math.floor(min(xs) / SQ), math.ceil(max(xs) / SQ))
            for j in range(math.floor(min(ys) / SQ), math.ceil(max(ys) / SQ)) if inside(lies, (i + .5) * SQ, (j + .5) * SQ)}


def seams(lines: list, heads: dict, faults: dict) -> None:
    """Where each way between two blocks of a floor crosses their border, whatever its shape: the ways between two
    blocks spread along what they share, each off the corners. Blocks on one another's ground are a fault."""
    block = {c: b for b, h in heads.items() for c in [b] + words(h.props.get("locations"))}
    over = defaultdict(list)
    for n in lines:
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        sides = [block.get(e) for e in ends]
        if len(ends) == 2 and None not in sides and sides[0] != sides[1]:
            over[tuple(sorted(sides))].append(n)
    if len(heads) < 2:
        return
    plans = {b: Plan(b, [h]) for b, h in heads.items() if h.props.get("outline")}
    held = {b: ground(p) for b, p in plans.items()}
    level = lambda a, b: a in plans and b in plans and plans[a].xyz[2] == plans[b].xyz[2]
    meet = lambda a, b: min(p.xyz[2] + p.height for p in (plans[a], plans[b])) > max(plans[a].xyz[2], plans[b].xyz[2])   # one's floor under the other's roof
    for a in held:
        for b in held:
            if a < b and meet(a, b) and (both := held[a] & held[b]):
                faults[b].append(f"{len(both)} of its squares lie on {a}'s ground" + ("" if level(a, b) else f", its floor and roof within {a}'s"))
    for (a, b), ways in over.items():
        if not level(a, b):
            continue
        shared = {((x, y), (vx, vy)) for x, y in held[a] for vx, vy in FACING.values() if (x + 2 * vx, y + 2 * vy) in held[b]}
        if not shared:
            if any(e in heads for n in ways for e in (w.split(":")[0] for w in words(n.props["ends"]))):
                faults[a].append(f"line {ways[0].line}: {a} and {b} share no border on the {SQ} ft squares")
            continue
        clear = [s for s in shared if all(((s[0][0] + 2 * d * s[1][1], s[0][1] + 2 * d * s[1][0]), s[1]) in shared for d in (-1, 1))] or list(shared)
        xs, ys = [s[0][0] for s in clear], [s[0][1] for s in clear]
        clear.sort(key=lambda s: s[0] if max(xs) - min(xs) >= max(ys) - min(ys) else s[0][::-1])
        for k, n in enumerate(ways):
            (x, y), (vx, vy) = clear[(2 * k + 1) * len(clear) // (2 * len(ways))]
            if at := point(n.props.get("at")):          # where the plan asks for it, as near as they meet
                (x, y), (vx, vy) = min(sorted(shared), key=lambda s: math.dist([(c + v) * SQ / 2 for c, v in zip(*s)], at))
            n.props["seam"] = ((x + vx) * SQ / 2, (y + vy) * SQ / 2)
            if not n.props.get("at"):                   # the first of the two solved takes whichever suits it
                n.props["span"] = [((sx + ux) * SQ / 2, (sy + uy) * SQ / 2) for (sx, sy), (ux, uy) in clear]


def hold(lines: list, s: Solver) -> None:
    """Each way to a block beside this one, held where this solve crosses their border, for the other to meet."""
    for n in lines:
        if n.name == "Route" and n.line in s.crosses and "span" in n.props:
            n.props["seam"] = s.crosses[n.line]
            del n.props["span"]


def lay(lines: list, blocks: list[str], met: dict, one) -> tuple[dict, list]:
    """Every block solved by `one`, floor by floor, each meeting those before it; and the lines, with where each way crosses.
    A block that had to let goals go to fit round its neighbours is tried before them, and the better order kept."""
    out, floors = {}, defaultdict(list)
    for n in lines:
        if n.name == "Design" and n.args and str(n.args[0]) in blocks:
            floors[([float(v) for v in str(n.props.get("xyz", "0")).split(",")] + [0.0] * 3)[2]].append(str(n.args[0]))
    for order in floors.values():
        best, tried = None, []
        while order not in tried and len(tried) < 4:
            tried.append(order)
            ls = [node(n.name, n.line, n.args, n.props) if n.name == "Route" else n for n in lines]
            got = {}
            for b in order:
                got[b] = one(b, ls, {**met, **{k: s for k, (s, _) in {**out, **got}.items() if s}})
                if got[b][0]:
                    hold(ls, got[b][0])
            ss = [s for s, _ in got.values() if s]
            total = tuple(map(sum, zip(*((len(s.failed), s.lacks, s.crossed, s.level, s.score_of()[2]) for s in ss))))
            if best is None or total < best[0]:
                best = (total, got, ls)
            worst = max(ss, key=lambda s: (len(s.failed), s.lacks, s.crossed, s.level), default=None)
            if worst is None or not (worst.failed or worst.lacks or worst.level):
                break
            order = [worst.plan.bid] + [b for b in order if b != worst.plan.bid]
        out.update(best[1])
        lines = best[2]
    return out, lines


def standing(s: Solver) -> dict[str, tuple]:
    """Where each location of a solved block stands in the region: its centre, width and length, in feet."""
    t = math.radians(s.plan.angle)
    part = abs(math.cos(t)) + abs(math.sin(t))          # of a turned room, the square that surely lies within it
    size = lambda r: (min(r.w, r.h) * SQ / part,) * 2 if s.plan.angle else (r.w * SQ, r.h * SQ)
    return {k: tuple(a + b for a, b in zip(s.spot(r), s.plan.xyz)) + size(r) for k, r in s.plan.rooms.items() if r.named and r.at}


def overlap(a: tuple, b: tuple) -> float:
    """The ground two standing rooms share, seen from above: the lesser of its two sides, in feet."""
    return min((a[k + 2] + b[k + 2]) / 2 - abs(a[k] - b[k]) for k in (0, 1))


def quiet(s: Solver) -> dict[str, float]:
    """How ill each location of a solved block suits a stair: its doors, more for a hall, more for a stair it has."""
    out = {k: 3.0 * (r.shape == "hall") for k, r in s.plan.rooms.items() if r.named and r.at}
    for a, b, *_ in s.links:
        for k in (a, b):
            if k in out:
                out[k] += .5
    for c in s.corridors:
        for e in (c["from"], c["to"]):
            k = str(e.get("room", "")).replace("-", ".")
            if k in out:
                out[k] += .5
    for k, *_ in s.stairs:
        if k in out:
            out[k] += 4
    return out


def stairs(done: dict[str, Solver], lines: list) -> tuple[dict[int, tuple[str, str]], int]:
    """The rooms each way between two blocks on two levels joins, by its place among the lines - of the rooms that stand
    one over the other, the quietest pair, each stair a pair of its own where it can be - and how many ways find none."""
    out, none, quiets = {}, 0, {b: quiet(s) for b, s in done.items()}
    block = {c: b for b, s in done.items() for c in [b, *s.plan.rooms]}
    for i, n in enumerate(lines):
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        sides = [block.get(e) for e in ends]
        if len(ends) != 2 or None in sides:
            continue
        a, b = (done[x] for x in sides)
        if a.plan.xyz[2] == b.plan.xyz[2]:
            continue
        if not set(ends) & set(done):                   # two rooms the plan names: they stand one over the other, or do not
            at, bt = standing(a), standing(b)
            none += ends[0] not in at or ends[1] not in bt or overlap(at[ends[0]], bt[ends[1]]) < SQ
            continue
        at, bt, ca, cb = standing(a), standing(b), quiets[sides[0]], quiets[sides[1]]
        pairs = [(ca[x] + cb[y] - overlap(at[x], bt[y]) / 20, x, y) for x in at for y in bt
                 if ends[0] in (sides[0], x) and ends[1] in (sides[1], y) and overlap(at[x], bt[y]) >= SQ]
        if not pairs:
            none += 1
            continue
        _, x, y = min(pairs)
        ca[x] += 4
        cb[y] += 4
        out[i] = (x, y)
    return out, none


def climb(done: dict[str, Solver], picked: dict[int, tuple[str, str]]) -> None:
    """Draws each stair picked in both its rooms."""
    home = {c: s for s in done.values() for c in s.plan.rooms}
    for x, y in picked.values():
        a, b = home[x], home[y]
        up = b.plan.xyz[2] > a.plan.xyz[2]
        a.stairs.append((x, "up" if up else "down", "n", y))
        b.stairs.append((y, "down" if up else "up", "n", x))


def levels(done: list[Solver], look: bool = True) -> dict[float, dict]:
    """The blocks of each floor as one map, by its height: each block's rooms where the block stands, and each way
    between two of them joined where it crosses their border. Its `corner` is the region's feet at its top left."""
    out, floors = {}, defaultdict(list)
    for s in done:
        floors[s.plan.xyz[2]].append(s)
    for z, ss in floors.items():
        if len(ss) < 2:
            continue
        corner = lambda s: (lambda w, h, x, y: (s.plan.xyz[0] + x - w / 2 * SQ, s.plan.xyz[1] + y + h / 2 * SQ))(*s.sheet())
        west, north = min(corner(s)[0] for s in ss), max(corner(s)[1] for s in ss)
        whole, legs = None, {}
        for n, s in enumerate(ss):
            m = dungeon_file(s, look=look)
            dx, dy = round((corner(s)[0] - west) / CELL, 2), round((north - corner(s)[1]) / CELL, 2)
            move = lambda v: [round(c + (dy if k % 2 else dx), 9) for k, c in enumerate(v)]
            for r in m["rooms"]:
                r["x"], r["y"] = r["x"] + dx, r["y"] + dy
                if "points" in r:
                    r["points"] = move(r["points"])
            for x in m["connections"] + m.get("grids", []):
                x["at"] = move(x["at"])
            crossing = {c["id"]: c["way"] for c in s.corridors if "way" in c}
            flush = {c["id"] for c in s.corridors if "flush" in c}
            for c in m["corridors"]:
                way = crossing.get(c["id"])
                if c["id"] in flush:
                    c["via"] = c["via"][:2]
                c["id"], c["via"] = f"b{n}{c['id']}", move(c["via"])
                if way is not None and "exit" in c["to"]:
                    legs[c["id"]] = way
                for e in (c["from"], c["to"]):
                    for k in ("at", "port", "near"):
                        if k in e:
                            e[k] = move(e[k])
                    if "corridor" in e:
                        e["corridor"] = f"b{n}{e['corridor']}"
            m["bounds"] = move(m["bounds"])
            if whole is None:
                whole = m
            else:
                for k in ("rooms", "corridors", "connections"):
                    whole[k] += m[k]
                if "grids" in m:
                    whole.setdefault("grids", []).extend(m["grids"])
            whole["cols"] = max(whole["cols"], math.ceil(max(m["bounds"][::2]) + EDGE * K))
            whole["rows"] = max(whole["rows"], math.ceil(max(m["bounds"][1::2]) + EDGE * K))
        open_: dict[int, dict] = {}
        joined: dict[str, str] = {}
        for c in list(whole["corridors"]):              # the two legs of a way, met at the border
            if (way := legs.get(c["id"])) is None:
                continue
            if way not in open_:
                open_[way] = c
                continue
            first = open_.pop(way)
            back = [v for k in range(len(c["via"]) - 2, -1, -2) for v in c["via"][k:k + 2]]
            first["via"], first["to"], first["doors"][1] = first["via"] + back, c["from"], c["doors"][0]
            whole["corridors"].remove(c)
            joined[c["id"]] = first["id"]
            if len(first["via"]) == 4 and math.dist(first["via"][:2], first["via"][2:]) < K / 2:   # two rooms back to back on the border: a door
                whole["corridors"].remove(first)
                whole["connections"].append({"a": first["from"]["room"], "b": first["to"]["room"], "at": first["via"][:2],
                                             "kind": first["doors"][0] or "open", "origin": "plan"})
        for c in whole["corridors"]:                    # a passage that joined a leg now part of the other block's
            if c["to"].get("corridor") in joined:
                c["to"]["corridor"] = joined[c["to"]["corridor"]]
        whole.pop("bounds")
        whole["id"], whole["corner"] = f"{ss[0].plan.bid.split('.')[0]}-level", (west, north)
        out[z] = whole
    return out


def planned(lines: list[kdl.Node]) -> list[str]:
    """The blocks these lines plan: a Design with a Layout, Room or Route line."""
    has = {str(n.args[0]) for n in lines if n.name in ("Layout", "Route") and n.args} | \
          {str(n.args[0]) for n in lines if n.name == "Room" and n.args and BLOCK_RE.fullmatch(str(n.args[0]))}
    room_blocks = {str(n.args[0]) for n in lines if n.name == "Design" and n.args and
                   (n.props.get("pattern") or any(r.name == "Room" and r.args and str(r.args[0]) in words(n.props.get("locations")) for r in lines))}
    return [str(n.args[0]) for n in lines if n.name == "Design" and n.args and str(n.args[0]) in has | room_blocks]


def others_of(lines) -> dict:
    """Each block's xyz, under its id, its layouts' ids and its locations' codes: where a way out of another block leads."""
    out = {}
    for n in lines:
        if n.name == "Design" and n.args and n.props.get("xyz"):
            c = ([float(x) for x in str(n.props["xyz"]).split(",")] + [0.0, 0.0])[:3]
            bid = str(n.args[0])
            for k in [bid] + words(n.props.get("locations")) + [str(m.props.get("id")) for m in lines
                                                               if m.name == "Layout" and m.args and str(m.args[0]) == bid]:
                out[k] = tuple(c)
    return out


def corners(r: Room) -> list[tuple[float, float]]:
    """A room's outline in feet from its box's centre, x east, y north."""
    pts = outline(r) or [(q[0] / K, q[1] / K) for q in drawn({"shape": SHAPES[r.shape], "x": 0, "y": 0, "w": r.w * K, "h": r.h * K,
                                                              "cut": 1 / (2 + math.sqrt(2))})]
    return [((a - r.w / 2) * SQ, (r.h / 2 - b) * SQ) for a, b in pts]


def accept_lines(s: Solver) -> list[str]:
    """The `Place` and `Link` lines one solve writes: each location's centre from the block's, and each way between
    two locations of the block - every pair a route's passage joins."""
    p, out = s.plan, []
    for k, r in p.rooms.items():
        if not r.named or r.at is None:
            continue
        x, y = (round(v) if p.angle else v for v in s.spot(r))
        if p.angle and not (r.w == r.h and r.shape in ("round", "oval")):   # turned with its block: its outline as it lies
            pts = [p.out(a, b) for a, b in corners(r)]
            mx, my = ((min(v) + max(v)) / 2 for v in zip(*pts))
            out.append(f'Place {k} xyz="{x:g},{y:g}" outline="poly {" ".join(f"{round(a - mx)},{round(b - my)}" for a, b in pts)}"')
        elif (pts := outline(r)) is not None and r.shape != "diamond":   # a shape no Room_Shape names: its outline
            poly = " ".join(f"{round((a - r.w / 2) * SQ)},{round((r.h / 2 - b) * SQ)}" for a, b in pts)   # whole feet
            out.append(f'Place {k} xyz="{x:g},{y:g}" outline="poly {poly}"')
        else:
            out.append(f'Place {k} xyz="{x:g},{y:g}" outline="rect {r.w * SQ} {r.h * SQ}" '
                       f'shape={ {"oval": "round", "organic": "cave"}.get(r.shape, r.shape)}')
    for k, (loc, letter, off, kind) in sorted(getattr(s, "parts", {}).items(), key=lambda kv: (kv[1][0], kv[1][1])):
        r = p.rooms[k]
        x, y = (round(v) if p.angle else v for v in s.spot(r))
        out.append(f'Part {loc} id={letter} xyz="{x:g},{y:g}" outline="rect {r.w * SQ} {r.h * SQ}" '
                   f'shape={ {"oval": "round", "organic": "cave"}.get(r.shape, r.shape) if r.shape in SHAPES else "rect"} '
                   f'opens="{off}" kind={kind}')
    seen = set()
    named = lambda e: e if e in p.rooms and p.rooms[e].named else None
    pairs = [(a, b, "door") for a, b, _, _ in s.links]
    groups: dict[str, set] = {}
    for c in s.corridors:
        root = c["to"].get("corridor") or c["id"]
        g = groups.setdefault(root, set())
        for e in (c["from"], c["to"]):
            if "room" in e:
                g.add(e["room"].replace("-", "."))
    for g in groups.values():
        for a in g:
            for b in g:
                if a < b:
                    pairs.append((a, b, "passage"))
    num = lambda c: int(c.split(".")[1])
    for a, b, kind in sorted((min(x, y, key=num), max(x, y, key=num), k) for x, y, k in pairs if named(x) and named(y)):
        if (a, b) not in seen:
            seen.add((a, b))
            out.append(f'Link {a} to="{b}" kind={kind}')
    return out


# -- the framework's side: a region's planned blocks ------------------------------------------

def plans_of(region) -> list[str]:
    """A region's planned blocks: Design lines with Layout, Room or Route lines."""
    return planned(region.files.get("Design", []))


def pins_of(lines, bid: str) -> dict:
    """Each room of the block with a stair to a level already designed and approved: the centre of the box it stands
    over there. A stair to a level not yet designed holds nothing: that level is placed from this one."""
    import maps
    import space
    head = next((n for n in lines if n.name == "Design" and n.args and str(n.args[0]) == bid), None)
    world = maps.world_for(maps.tables.SETTING)
    settled = lambda c: (r := world.regions.get(c.split(".")[0])) is not None and any(
        c in words(n.props.get("locations")) for n in r.files.get("Design", []) if n.name == "Design" and n.props.get("approved"))
    out = {}
    for c in words(head.props.get("locations")) if head else []:
        region = world.regions.get(c.split(".")[0])
        if region is None:                              # a plan tried outside the setting
            continue
        far = [f for f in space.settled().stairs_from(c) if f not in words(head.props.get("locations"))]
        if any(settled(f) for f in far) and (pin := space.settled().pin(c)):
            out[c] = (pin[0], pin[1])
    return out


def accepted(lines, bid: str) -> tuple[dict, int | None] | None:
    """An approved plan as it was accepted: each location held at its Place, and its seed - so its map is what was
    approved, whatever the levels round it have done since."""
    head = next((n for n in lines if n.name == "Design" and n.args and str(n.args[0]) == bid), None)
    if head is None or not head.props.get("approved"):
        return None
    held = set(words(head.props.get("locations")))
    pins = {str(n.args[0]): tuple(float(v) for v in str(n.props["xyz"]).split(",")[:2])
            for n in lines if n.name == "Place" and n.args and str(n.args[0]) in held and n.props.get("xyz")}
    return pins, int(head.props["seed"]) if str(head.props.get("seed", "")).isdigit() else None


SOLVED: dict = {}                  # one solve a run for each plan as its lines stand


BRIEFED = ("fill", "pad")   # a Design setting Brief.md's `design` line may give


def with_brief(lines: list[kdl.Node], code: str) -> list[kdl.Node]:
    """A region's Design lines with each Design's settings filled from Brief.md's `design` line for the region,
    where the Design states none of its own."""
    import tables
    asked = [c for n in tables.brief_nodes() if n.name == "region" and n.args and str(n.args[0]) == code
             for c in n.children if c.name == "design"]
    pick = lambda line: {k: v for k, v in (line.props.items() if line is not None else ()) if k in BRIEFED}
    lines = expand(lines)
    region = pick(next((c for c in asked if "block" not in c.props), None))
    blocks = {str(c.props["block"]): pick(c) for c in asked if "block" in c.props}
    if not region and not any(blocks.values()):
        return lines
    out = []
    for n in lines:
        if n.name == "Design":
            m = kdl.Node(n.name, n.line)
            m.args, m.props, m.children = n.args, {**region, **blocks.get(str(n.args[0]) if n.args else "", {}), **n.props}, n.children
            n = m
        out.append(n)
    return out


def solved(lines, bid: str):
    """A region's planned block, solved: as accepted where it is approved, else held over the levels its stairs meet."""
    key = (bid, repr([(n.name, n.args, sorted(n.props.items())) for n in lines]))
    if key not in SOLVED:
        if got := accepted(lines, bid):
            SOLVED[key] = solve(lines, bid, others=others_of(lines), pins=got[0], only=got[1])
        else:
            SOLVED[key] = solve(lines, bid, others=others_of(lines), pins=pins_of(lines, bid))
    return SOLVED[key]


def problems_of(region, bid: str) -> tuple[list[str], list[str]]:
    """A planned block's faults - what the plan states wrongly, past what the schema's types catch - and the ways no
    solve routes."""
    lines = with_brief(region.files.get("Design", []), region.code)
    s, said = solved(lines, bid)
    said = [m for m in said if not s or m not in s.plan.typed]
    return said, (s.failed if s else ["no solve"])


def span(m: dict) -> tuple[float, float]:
    """A drawn level's extent in feet, east and north: its rooms and the passages between them."""
    xs, ys = [], []
    for r in m["rooms"]:
        xs += [r["x"], r["x"] + r["w"]]
        ys += [r["y"], r["y"] + r["h"]]
    for c in m["corridors"]:
        for q in (c["from"].get("port"), c["to"].get("port"), c.get("via")):
            if q and isinstance(q[0], (int, float)):
                xs.append(q[0])
                ys.append(q[1])
    cell = SQ / 2
    return (max(xs) - min(xs)) * cell, (max(ys) - min(ys)) * cell


def goals_missed(region, bid: str) -> list[str]:
    """The places a planned block's rooms asked for (a Room's xyz) that its solve could not give: each a best attempt."""
    s, _ = solved(with_brief(region.files.get("Design", []), region.code), bid)
    return [m for m in (s.missed if s else []) if m.endswith("from its xyz")]


def block_map(region, block: kdl.Node) -> tuple[dict | None, list[str]]:
    """The map of an approved plan, or of the plans of one floor (`maps.drawn_blocks`): its solve, with each door the
    kind the tables' Connections give it, and each Rock."""
    import dungeon
    import space
    lines = with_brief(region.files.get("Design", []), region.code)
    members = set(words(block.props.get("locations")))
    bids = [b for b in planned(lines) if b == str(block.args[0])] or \
        [str(n.args[0]) for n in lines if n.name == "Design" and members & set(words(n.props.get("locations")))]
    got = [solved(lines, b) for b in bids]
    said = [x for _, problems in got for x in problems]
    solves = [s for s, _ in got]
    if not solves or None in solves:
        return None, said
    if len(solves) == 1:
        m = dungeon_file(solves[0], look=False)
        w, h, ox, oy = solves[0].sheet()
        corner = (ox - w / 2 * SQ, oy + h / 2 * SQ)
    else:
        m = next(iter(levels(solves, look=False).values()))
        corner = m.pop("corner")
    dungeon.look_over(m, {"hatch": "full", "wall": dungeon.ROUTED_WALL})
    ways, hung = {}, set()
    for n in region.files.get("Connections", []):
        if n.args and "to" in n.props:
            kids = {k.name for k in n.children}
            kind = "locked" if "Lock" in kids else "secret" if "Secret" in kids else dungeon.DOOR.get(str(n.props.get("type")), "door")
            ways[(str(n.args[0]), str(n.props["to"]))] = kind
            if str(n.props.get("type")) in SHAFT:
                hung.add((str(n.args[0]), str(n.props["to"])))
    for room in m["rooms"]:                             # a way up or down a rope, ladder, chute or lift is a shaft, not a stair
        for x in room.get("exits", []):
            if (str(room.get("label", "")), x["text"].split()[-1]) in hung:
                x["kind"] = x["kind"].replace("stairs", "shaft")
    dress = {str(n.args[0]): n.props for n in region.files.get("Dressing", []) if n.args}
    for room in m["rooms"]:                             # a part is as its location is
        got = dress.get(str(room.get("label", "")).rstrip("abcdefghijklmnopqrstuvwxyz"), {})
        if str(got.get("open")) == "yes":
            room["fill"] = "open"
        if str(got.get("flooded")) == "yes":
            room["flooded"] = True
    code = lambda rid: rid.replace("-", ".")
    groups: dict[str, set] = {}                         # rooms each network of passages joins
    root = {}
    for c in m["corridors"]:
        root[c["id"]] = root.get(c["to"].get("corridor"), c["to"].get("corridor")) or c["id"]
        groups.setdefault(root[c["id"]], set()).update(e["room"] for e in (c["from"], c["to"]) if "room" in e)
    for c in m["corridors"]:
        for k, e in enumerate((c["from"], c["to"])):
            if "room" not in e or c["doors"][k] is None:
                continue
            here = code(e["room"])
            got = [ways[(here, code(o))] for o in groups[root[c["id"]]] if (here, code(o)) in ways]
            if got:
                c["doors"][k] = next((g for g in got if g in ("locked", "secret")), got[0]) or "arch"
    for x in m["connections"]:
        got = ways.get((code(x["a"]), code(x["b"]))) or ways.get((code(x["b"]), code(x["a"])))
        if (code(x["a"]), code(x["b"])) in ways or (code(x["b"]), code(x["a"])) in ways:
            x["kind"] = got or dungeon.GAP.get("Archway", "open")
    cell = lambda x, y: (round(((x - corner[0]) / SQ + EDGE) * K, 2), round(((corner[1] - y) / SQ + EDGE) * K, 2))
    for s, r in ((s, r) for s in solves for r in dungeon.rocks_of(region, s.plan.bid)):   # feet round its xyz, from its block's centre
        xy = space.point_of(r.props.get("xyz")) or [0.0, 0.0]
        if len(solves) > 1:
            xy = [xy[0] + s.plan.xyz[0], xy[1] + s.plan.xyz[1]]
        if (shape := space.outline_value(r.props.get("outline"))) is not None:
            m.setdefault("areas", []).append({"points": [v for p in space.polygon(shape, xy[0], xy[1]) for v in cell(*p)],
                                              "kind": "rock", "label": str(r.props.get("what", "")), "origin": "tables"})
    if bow := next((str(n.props["bow"]) for n in lines if n.name == "Design" and "bow" in n.props and str(n.args[0]) in bids), None):
        m = afloat(m, bow)
    return m, said + [f for s in solves for f in s.failed]


def on_lattice(m: dict) -> None:
    """Moves what a cut sheet holds east and south by less than a square, until its rooms stand on the sheet's squares again."""
    dx, dy = (-m["rooms"][0][k] % K for k in "xy")
    flat = lambda pts: [round(v + (dy if i % 2 else dx), 3) for i, v in enumerate(pts)]
    for thing in (*m["rooms"], *m["corridors"], *m["connections"], *m.get("areas", []), *(c[k] for c in m["corridors"] for k in ("from", "to"))):
        for k in ("points", "via", "at", "port"):
            if k in thing:
                thing[k] = flat(thing[k])
        if "x" in thing:
            thing["x"], thing["y"] = thing["x"] + dx, thing["y"] + dy
    m["cols"], m["rows"] = (math.ceil((m[k] + d) / K) * K for k, d in (("cols", dx), ("rows", dy)))


def afloat(m: dict, bow: str) -> dict:
    """A ship's map: a hull round its rooms, open water round that, on a sheet that holds both, each way off it run through the hull."""
    import dungeon
    m = {k: v for k, v in m.items() if k != "bounds"}
    m = dungeon.fit({**m, "style": {**m["style"], "rock": "water"}, "hulls": [{"bow": bow[0], "origin": "plan"}]}, EDGE * K)
    on_lattice(m)
    for c in m["corridors"]:
        for e, near in ((c["from"], slice(0, 2)), (c["to"], slice(-2, None))):
            if "exit" in e:
                x, y = c["via"][near]
                bx, by = c["via"][2:4] if near.start == 0 else c["via"][-4:-2]
                c["via"][near] = e["at"] = [x if x == bx else m["cols"] if x > bx else 0, y if y == by else m["rows"] if y > by else 0]
    return m


def apply(code: str) -> list[str]:
    """Step 4a's share of an approved plan: each location's place, size and
    shape into Dressing.md, the block's outline into Blocks.md, and off its Connections inside the block each wall,
    bearing and distance, which its map gives."""
    import dungeon
    import maps
    world = maps.world_for(maps.tables.SETTING)
    region = world.regions[code]
    lines = with_brief(region.files.get("Design", []), code)
    approved = {str(n.args[0]): n for n in lines if n.name == "Design" and n.args and n.props.get("approved")}
    done = []
    for bid, head in approved.items():
        if bid not in planned(lines):
            continue
        members = set(words(head.props.get("locations")))
        places = {str(n.args[0]): n for n in lines if n.name == "Place" and n.args and str(n.args[0]) in members}
        path = region.dir / "Dressing.md"
        text = []
        for line in path.read_text().splitlines():
            m = re.match(r"Dressing (\S+) ", line)
            if m and (pl := places.get(m[1])):
                bits = str(pl.props["outline"]).split()
                had = re.search(r'xyz="-?\d+,-?\d+,(-?\d+)"', line)       # its floor stays the tables'
                for k in ("xyz", "width", "length", "shape", "outline"):
                    line = dungeon.without(line, k)
                if bits[0] == "rect":
                    w, l = bits[1], bits[2]
                else:
                    pts = [tuple(float(v) for v in q.split(",")) for q in bits[1:]]
                    w = f"{max(x for x, _ in pts) - min(x for x, _ in pts):g}"
                    l = f"{max(y for _, y in pts) - min(y for _, y in pts):g}"
                line = dungeon.with_prop(line, "width", w)
                line = dungeon.with_prop(line, "length", l)
                line = dungeon.with_prop(line, "xyz", f'"{pl.props["xyz"]},{had[1] if had else 0}"')
                if bits[0] == "poly":
                    line = dungeon.with_prop(line, "outline", f'"{pl.props["outline"]}"')
                elif str(pl.props.get("shape", "rect")) != "rect":
                    line = dungeon.with_prop(line, "shape", str(pl.props["shape"]))
                done.append(f"{m[1]}: placed")
            text.append(line)
        path.write_text("\n".join(text) + "\n")
        if head.props.get("outline") or head.props.get("hull"):
            path = region.dir / "Blocks.md"
            path.write_text("\n".join(dungeon.with_prop(l, "outline", f'"{lying(head)}"')
                                      if l.startswith(f"Block {bid} ") else l for l in path.read_text().splitlines()) + "\n")
        path = region.dir / "Connections.md"
        text = []
        for line in path.read_text().splitlines():
            m = re.match(r'Connection (\S+) to="?([^"\s]+)"?', line)
            if m and m[1] in members and m[2] in members:
                for k in ("wall", "bearing", "distance"):
                    line = dungeon.without(line, k)
            text.append(line)
        path.write_text("\n".join(text) + "\n")
    return done


def lying(head: kdl.Node) -> str:
    """A Design's outline as it lies in the region: a turned one's corners."""
    if not head.props.get("outline"):
        return str(head.props.get("hull"))
    if not float(head.props.get("angle", 0)) or not head.props.get("outline"):
        return str(head.props.get("outline"))
    return "poly " + " ".join(f"{round(x)},{round(y)}" for x, y in Plan(str(head.args[0]), [head]).lies)


def hull_of(s: Solver) -> str:
    """The ground a block of no stated shape took, as its outline: feet from its centre, as it lies in the region."""
    return "poly " + " ".join(f"{round(x)},{round(y)}" for x, y in (s.plan.out(*q) for q in s.poly))


def file_of(code: str) -> Path:
    return Path(__file__).resolve().parent.parent / "setting" / "region" / code / "Design.md"


def kept(code: str, bid: str, by: str) -> Solver | None:
    """A block already accepted, solved again as it was, standing where region `by` sees it; None where it is not."""
    if not file_of(code).exists():
        return None
    lines = with_brief(lines_of(file_of(code)), code)
    head = next((n for n in lines if n.name == "Design" and str(n.args[0]) == bid), None)
    pins = {str(n.args[0]): point(n.props.get("xyz")) for n in lines if n.name == "Place" and n.args}
    if head is None or "seed" not in head.props or not all(c in pins for c in words(head.props.get("locations"))):
        return None
    mine = {c: pins[c] for c in words(head.props.get("locations"))}
    s, _ = solve(lines, bid, others=others_of(lines), pins=mine, only=int(head.props["seed"]))
    if code != by:
        import tables
        at = {str(n.args[0]): n.props.get("xyz") for n in tables.gazetteer() if n.args}
        if at.get(code) and at.get(by):                 # else a level not yet placed: its region's origin stands over the other's
            here, there = ([float(v) for v in str(at[c]).split(",")] + [0.0] * 3 for c in (by, code))
            s.plan.xyz = [c + t - h for c, h, t in zip(s.plan.xyz, here, there)]
    return s


def blocks_met(lines: list, done: dict[str, Solver], code: str) -> dict[str, Solver]:
    """The solves given, and each accepted block a way of theirs names that is not among them."""
    out = dict(done)
    for n in lines:
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        if len(ends) == 2 and set(ends) & set(done):
            for e in ends:
                if e not in out and BLOCK_RE.fullmatch(e) and (s := kept(e.split(".")[0], e, code)):
                    out[e] = s
    return out


def settle_ways(code: str, bid: str, s: Solver) -> None:
    """Writes, in place of a block's id in a Route, the room its accepted solve leaves by, and for a stair the two rooms
    that stand one over the other, once both blocks are accepted - in each region's file; then the `Link`s between blocks."""
    path = file_of(code)
    lines = lines_of(path)
    picked, _ = stairs(met := blocks_met(lines, {bid: s}, code), lines)
    text, more = path.read_text().splitlines(), []

    def name(line: str, new: list[str], stair: str | None = None) -> str:
        line = re.sub(r'ends="[^"]*"', f'ends="{", ".join(new)}"', line)
        return line if stair is None or " stair=" in line else f"{line} stair={stair}"
    for i, n in enumerate(lines):
        k = n.line - 1
        if n.name != "Route":
            continue
        ends = words(n.props["ends"])
        if n.line in s.went and bid in ends:
            text[k] = name(text[k], [s.went[n.line] if e == bid else e for e in ends])
        if n.line in s.crosses and " at=" not in text[k]:   # and where it crosses their border, for the other to meet
            text[k] += ' at="{:g},{:g}"'.format(*s.crosses[n.line])
        if n.line in s.went and bid in ends:
            continue
        if i in picked:
            a, b = picked[i]
            z = [next(t.plan.xyz[2] for t in met.values() if c in t.plan.rooms) for c in (a, b)]
            text[k] = name(text[k], [a, b], "up" if z[1] > z[0] else "down")
            far = next((c for c in (a, b) if c.split(".")[0] != code), None)
            if far:                                     # the other region's level draws it too
                near = b if far == a else a
                more.append((far, near, [e.split(":")[0] for e in ends], "down" if z[(a, b).index(near)] < z[(a, b).index(far)] else "up", words(n.props.get("door"))[::1 if far == a else -1]))
    path.write_text("\n".join(text) + "\n")
    for far, near, was, way, door in more:
        other = file_of(far.split(".")[0])
        text = other.read_text().splitlines()
        home = next(b for b, t in met.items() if far in t.plan.rooms)
        row = f'Route {home} ends="{far}, {near}" stair={way}' + (f' door="{", ".join(door)}"' if door else "")
        k = next((i for i, l in enumerate(text) if l.startswith("Route ") and (m := re.search(r'ends="([^"]*)"', l)) and
                  sorted(w.split(":")[0] for w in words(m[1])) == sorted(was)), None)
        if k is not None:
            text[k] = row
        elif row not in text:
            text.insert(max(i for i, l in enumerate(text) if l.strip() == "```"), row)
        other.write_text("\n".join(text) + "\n")
    lines = lines_of(path)
    block = {c: str(n.args[0]) for n in lines if n.name == "Design" for c in words(n.props.get("locations"))}
    text = path.read_text().splitlines()
    for n in lines:
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        if len(ends) == 2 and all(e in block for e in ends) and block[ends[0]] != block[ends[1]]:
            for a, b in (ends, ends[::-1]):
                if not any(l.startswith(f'Link {a} to="{b}"') for l in text):
                    text.insert(max(i for i, l in enumerate(text) if l.strip() == "```"), f'Link {a} to="{b}" kind=passage')
    path.write_text("\n".join(text) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["solve", "accept", "apply"])
    ap.add_argument("code", nargs="?")
    ap.add_argument("block", nargs="?")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seeds", type=int, default=16)
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--free", action="store_true", help="ignore where the levels a stair joins put its rooms")
    a = ap.parse_args(argv)
    if a.command == "apply":
        done = apply(a.code)
        print(f"{a.code}: {len(done)} locations placed in Dressing.md" if done else f"{a.code} has no approved plan")
        return 0 if done else 1
    if a.file:
        lines, where, block = lines_of(a.file), a.file, a.code
    else:
        if not a.code:
            ap.error("name a region, or --file")
        where = file_of(a.code)
        if not where.exists():
            print(f"{where} does not exist", file=sys.stderr)
            return 1
        lines, block = with_brief(lines_of(where), a.code), a.block
    blocks = [b for b in planned(lines) if block in (None, b)]
    if not blocks:
        print(f"{where} plans no block{' ' + block if block else ''}: a plan is a Design line with Layout, Room and Route lines",
              file=sys.stderr)
        return 1
    out = a.out or Path(tempfile.gettempdir()) / "plans"
    bad, done = 0, []
    whole = lines if a.file else with_brief(lines_of(where), a.code)
    met = {} if a.file else {b: s for b in planned(whole) if b not in blocks and (s := kept(a.code, b, a.code))}
    if not a.file:
        met = blocks_met([n for n in whole if n.name == "Route" and any(b in str(n.props.get("ends")) for b in blocks)], {**met, **dict.fromkeys(blocks)}, a.code)
        met = {b: s for b, s in met.items() if s}

    def one(b, ls, met):
        held = None if a.file else accepted(ls, b)      # an approved plan keeps the places it was approved with
        return solve(ls, b, a.seeds, others_of(ls), held[0], only=held[1]) if held else \
            solve(ls, b, a.seeds, others_of(ls), None if a.file or a.free else pins_of(ls, b), met=met)
    got, lines = lay(lines, blocks, met, one)
    for b, (s, problems) in got.items():
        for x in problems:
            print(f"  plan: {x}")
        if s is None:
            bad += 1
            continue
        if a.command == "accept":
            if s.failed:
                print("\n".join(report(s)))
                print(f"{b} leaves ways unrouted: nothing written", file=sys.stderr)
                bad += 1
                continue
            text = where.read_text()
            fresh = [l for l in text.splitlines() if not re.match(rf"\s*(Place|Link|Part) ({re.escape(b.split('.')[0])}\.\d+)\b", l)
                     or not any(l.strip().split()[1] == c for c in s.plan.rooms)]
            close = max(i for i, l in enumerate(fresh) if l.strip() == "```")
            fresh[close:close] = accept_lines(s)
            fresh = [re.sub(r' (?:(?:seed|stretch)=\S+|(?:gave|hull)="[^"]*")', "", re.sub(r' approved="[^"]*"', "", l)) + f" seed={s.seed}" + (f" stretch={s.plan.stretched}" if s.plan.stretched else "") +
                     (f' gave="{", ".join(k for k in SAID if k in s.relax)}"' if s.relax else "") +
                     (f' hull="{hull_of(s)}"' if s.plan.free else "")
                     if l.startswith(f"Design {b} ") else l for l in fresh]
            where.write_text("\n".join(fresh) + "\n")
            settle_ways(a.code, b, s)
            for f in sorted(file_of(a.code).parent.parent.glob("*/Design.md")):   # a stair another region's file states
                other = f.parent.name
                for n in lines_of(f) if other != a.code else []:
                    ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
                    far = [e for e in ends if e != b and BLOCK_RE.fullmatch(e)]
                    if b in ends and far and (t := kept(other, far[0], other)):
                        settle_ways(other, far[0], t)
            print(f"{b}: wrote {len(accept_lines(s))} Place and Link lines to {where}")
            continue
        bad += bool(s.failed)
        done.append(s)
        met[b] = s
    picked, _ = stairs(met, lines)
    climb(met, picked)
    for s in done:
        print("\n".join(report(s)))
        print("\n".join(write(s, out, not a.no_render)))
    for i, n in enumerate(lines):
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        if i in picked:
            print(f"  the way {' to '.join(ends)}: a stair from {picked[i][0]} to {picked[i][1]}")
        elif rooms := [s.went[n.line] for s in done if n.line in s.went]:
            print(f"  the way {' to '.join(ends)}: {' to '.join(rooms)}")
        elif len(ends) == 2 and all(e in met for e in ends):
            print(f"  the way {' to '.join(ends)}: no room of one stands over or under a room of the other")
            bad += 1
    home = {k: t for t in met.values() for k in t.plan.rooms}
    for i, n in enumerate(lines):                       # a stair between two rooms the plan names
        ends = [e.split(":")[0] for e in words(n.props.get("ends"))] if n.name == "Route" else []
        if len(ends) == 2 and all(e in home for e in ends) and home[ends[0]].plan.xyz[2] != home[ends[1]].plan.xyz[2] and (
                any(e not in standing(home[e]) for e in ends) or overlap(*(standing(home[e])[e] for e in ends)) < SQ):
            print(f"  the stair {' to '.join(ends)}: the two do not stand one over the other")
            bad += 1
    for z, m in levels(done).items():
        m.pop("corner")
        f = out / f"level{z:+g}.json"
        f.write_text(json.dumps(m, indent=1))
        if not a.no_render:
            engine("dungeon", "render", "--file", f, "--format", "png", "--out", out, "--ppu", 12)
        print(f"  the floor at {z:g} ft: {f}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
