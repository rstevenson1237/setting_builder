#!/usr/bin/env python3
"""A printed hex board copied as a sheet: from a reading of the board, hex by hex, to the design script OSR VTT draws.
For a setting on somebody's existing map; no step runs it. A sheet nobody has drawn yet is designed with `terrain-design`.

    python3 tools/hexboard.py setting/maps/Country.board OUT.kdl     then, in OSR VTT, osr-map design OUT.kdl

A reading is KDL. Hexes stand point to the side; a hex is `column,row` from 0,0 at the north-west, and each odd column stands half
a hex lower. A place on a river or road is `x,y` in squares of the finished sheet, a square being one hex from side to side:
hex c,r has its middle at x = (c + 1) * 0.866, y = r + 0.5, and an odd column's at y = r + 1.

    board "Country" name="The Outland" square="5 miles" size="38x34" base="plains"     size: the sheet's, in squares
    ground m "mountains"                     a letter of the rows and the ground it is; `on=m` lays it over that letter's
    row "..mmff"                             the board's rows, north to south, a letter a hex; `.` is the base, a space no hex
    regions "AAABBB"                         the same rows, a region's letter a hex
    region A "The Forkland" at="23,14"       its name, and the hex it is written on where its middle will not do
    inset AA "Passfoot" "26,16"              a region of its own hexes inside another
    put castle "13,3 14,7" size=".7"         a mark on each hex
    place A.1 "The West Ford" "20.9,14.3" mark="ford"   a WILD region's location, at `x,y`, and its drawing; `to="BA"` where it leads off the sheet
    river "26.7,0 26.9,1 ..."                a course; so is a road
    answer "a must of the brief" "how the sheet meets it"
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import kdl

S3 = math.sqrt(3)
PATCH = 12       # a patch of base smaller than this lies inside another ground, and is drawn over it


def hexes(text: str) -> list[tuple[int, int]]:
    return [tuple(map(int, p.split(","))) for p in text.split()]


def grid(rows: list[str]) -> dict[tuple[int, int], str]:
    """Each hex and its letter, column by column."""
    held = {(c, r): ch for r, row in enumerate(rows) for c, ch in enumerate(row) if ch != " "}
    return {x: held[x] for x in sorted(held)}


class Board:
    def __init__(self, text: str):
        self.nodes = kdl.parse(text)
        self.head = next(n for n in self.nodes if n.name == "board")
        self.grounds = {str(n.args[0]): n for n in self.of("ground")}
        self.cells = grid([str(n.args[0]) for n in self.of("row")])
        self.lots = grid([str(n.args[0]) for n in self.of("regions")])
        self.w, self.h = map(int, str(self.head.props["size"]).split("x"))
        known = {".", *self.grounds}
        if bad := sorted({ch for ch in self.cells.values()} - known):
            raise SystemExit(f"rows hold {', '.join(bad)}, which no ground line names")
        if off := sorted(set(self.cells) ^ set(self.lots)) if self.lots else []:
            raise SystemExit(f"rows and regions differ over {len(off)} hexes, the first {off[0][0]},{off[0][1]}")
        self.last = {c: max(r for d, r in self.cells if d == c) for c in {c for c, _ in self.cells}}

    def of(self, name: str) -> list:
        return [n for n in self.nodes if n.name == name]

    def under(self, x) -> str:
        """The letter whose area a hex is part of: its own, or the one its ground is laid on."""
        ch = self.cells[x]
        return str(self.grounds[ch].props.get("on", ch)) if ch in self.grounds else ch

    def near(self, x) -> list[tuple[int, int]]:
        (c, r), d = x, 0 if x[0] % 2 else -1
        return [y for y in ((c, r - 1), (c, r + 1), (c - 1, r + d), (c - 1, r + d + 1), (c + 1, r + d), (c + 1, r + d + 1)) if y in self.cells]

    def areas(self) -> list[tuple[str, set]]:
        """Each unbroken stretch of one ground."""
        seen, out = set(), []
        for x in self.cells:
            if x in seen:
                continue
            area, todo = {x}, [x]
            while todo:
                for y in self.near(todo.pop()):
                    if y not in area and self.under(y) == self.under(x):
                        area.add(y)
                        todo.append(y)
            seen |= area
            out.append((self.under(x), area))
        return out

    def spread(self, cells: set) -> set:
        """The hexes, with those off the board's edge that carry their ground on to the edge of the sheet."""
        wide = max(self.last)
        def held(c, r):
            c = min(wide, max(0, c))
            return c, min(self.last[c], max(0, r))
        return {(c, r) for c in range(-1, wide + 2) for r in range(-1, max(self.last.values()) + 2) if held(c, r) in cells}

    def points(self, ring) -> str:
        return " ".join(f"{min(self.w, max(0, x)):.2f},{min(self.h, max(0, y)):.2f}" for x, y in ring)

    def rings(self, cells: set) -> list[list[tuple[float, float]]]:
        return outline(self.spread(cells))

    def script(self) -> str:
        """The sheet as OSR VTT's terrain design script."""
        p, out = self.head.props, []
        out.append(f'map {self.head.args[0]} name="{p["name"]}" square="{p["square"]}" land="{self.w}x{self.h}" ground="{p["base"]}"')
        out.append("look hexes=#true")
        ground = lambda kind, ring: f'ground {kind} points="{self.points(ring)}" rough=0 sharp="yes"'
        areas = self.areas()
        for ch, cells in areas:
            if ch != ".":
                out += [ground(self.grounds[ch].args[1], ring) for ring in self.rings(cells) if turn(ring) > 0]
        for x, ch in self.cells.items():
            if ch != self.under(x):
                out += [ground(self.grounds[ch].args[1], ring) for ring in self.rings({x}) if turn(ring) > 0]
        for ch, cells in areas:
            if ch == "." and len(cells) < PATCH:
                out += [ground(p["base"], ring) for ring in self.rings(cells) if turn(ring) > 0]
        out += [f'river via="{n.args[0]}" rough=0' for n in self.of("river")]
        out += [f'road via="{n.args[0]}"' for n in self.of("road")]
        for n in self.of("region"):
            cells = {x for x, ch in self.lots.items() if ch == str(n.args[0])}
            if not cells:
                raise SystemExit(f"region {n.args[0]} has no hex in the regions rows")
            mid = [sum(v) / len(cells) for v in zip(*map(middle, cells))]
            x, y = middle(hexes(str(n.props["at"]))[0] if "at" in n.props else min(sorted(cells), key=lambda c: math.dist(middle(c), mid)))
            out.append(f'region {n.args[0]} "{n.args[1]}" points="{self.points(max(self.rings(cells), key=turn))}" at="{x:.2f},{y:.2f}" rough=0 sharp="yes"')
        for n in self.of("inset"):
            out.append(f'region {n.args[0]} "{n.args[1]}" points="{self.points(max(outline(set(hexes(str(n.args[2])))), key=turn))}" rough=0 sharp="yes"')
        for n in self.of("put"):
            out += [f'put {n.args[0]} at="{x:.2f},{y:.2f}" size={n.props["size"]}' for x, y in map(middle, hexes(str(n.args[1])))]
        out += [f'place {n.args[0]} "{n.args[1]}" at="{n.args[2]}" mark="{n.props["mark"]}"' + (f' to="{n.props["to"]}"' if "to" in n.props else "") for n in self.of("place")]
        out += [f'answer "{n.args[0]}" "{n.args[1]}"' for n in self.of("answer")]
        return "\n".join(out) + "\n"


def middle(x) -> tuple[float, float]:
    c, r = x
    return (c + 1) * S3 / 2, r + (1 if c % 2 else .5)


def outline(cells: set) -> list[list[tuple[float, float]]]:
    """The rings round a set of hexes: its outer edges one way round, its holes the other."""
    corner = lambda x, i: (round((mx := middle(x))[0] + math.cos(i * math.pi / 3) / S3, 2), round(mx[1] + math.sin(i * math.pi / 3) / S3, 2))
    snap: dict = {}
    def one(p):      # two hexes round a shared corner differently in the last place
        near = ((round(p[0] + a, 2), round(p[1] + b, 2)) for a in (-.01, 0, .01) for b in (-.01, 0, .01))
        return next((snap[q] for q in near if q in snap), None) or snap.setdefault(p, p)
    edges = {(one(corner(x, i)), one(corner(x, (i + 1) % 6))) for x in sorted(cells) for i in range(6)}
    onward: dict = {}
    for a, b in sorted(edges):
        if (b, a) not in edges:
            onward.setdefault(a, []).append(b)
    rings = []
    while onward:
        start = at = next(iter(onward))
        ring = []
        while True:
            ring.append(at)
            to = onward[at].pop()
            if not onward[at]:
                del onward[at]
            at = to
            if at == start:
                break
        rings.append(ring)
    return rings


def turn(ring) -> float:
    """A ring's area, below nothing for a hole."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    Path(sys.argv[2]).write_text(Board(Path(sys.argv[1]).read_text(encoding="utf-8")).script(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
