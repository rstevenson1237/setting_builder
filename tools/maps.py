#!/usr/bin/env python3
"""Maps from the setting's tables, drawn by artgen (tools/artgen).

  python3 tools/maps.py place [--brief PATH] [--setting DIR] [--reseed]
  python3 tools/maps.py ground [--brief PATH] [--setting DIR]
  python3 tools/maps.py draw [--brief PATH] [--setting DIR] [--out DIR] [--fit WxH[mm|px]]

place    Reads Maps.md's `sheet` and `climate` lines and each region's `ground` and `place` lines in Brief.md, puts
         each region's way in on the sheets that list it - centred where no `place` names
         it, and keeping its placed locations on the sheet - gives it an area reaching its
         farthest location, and asks artgen for terrain meeting its ground at the way in
         and at each location, where no other region's ground meets it - on a sheet in
         miles, over one outline round them all, each Route a road through its stops, and
         no snow or desert but where the climate has them; on a sheet with a `ground`, that terrain wherever no region's reaches,
         and no river; on a sheet with land=island, the ground setting/Terrain.md lays out
         (tools/terrain.py), each region's way in where it states it. Every location is a keyed mark on its home sheet; one a
         DANGEROUS region opens from is a cave mouth keyed with that region too. Writes
         `setting/[Sheet].json` per sheet and `setting/Sheets.md`, each region's area as its
         outline in Regions.md and a WILD region's ground height as its elevation, and the place
         of each region its sheet or joins now give (tools/space.py settle). A request that cannot be met is reported by its Brief.md
         line, and exits 1. A sheet Sheets.md places already keeps its way ins and its seed, and
         says what they now miss; --reseed solves them again, which moves every region on it.
ground   Reads each placed region's ground back from its home sheet and writes its
         `Ground.md`: the region's way in, its height and terrain, the rivers, roads, hills and hollows in its
         area, the nearest lakes, lagoons, reefs and cliffs, and, once its Locations.md exists, the ground at
         each location. Run again
         after the locations are written. A location with no bearing and distance, or xyz, from
         the way in is listed and left out.
draw     Builds each block's map, `setting/region/[Code]/[Block].json`, never committed, from its tables - a
         DANGEROUS block's a dungeon, from its approved plan, a SAFE block's a settlement walled round its locations
         on its home sheet, a WILD block's the same unwalled unless it states a wall, with an approved design's streets
         and fabric and any block of another region through its ground - and with --out renders to SVG there every
         sheet, showing its regions alone (`view`), each WILD region's stretch of it with its locations, and every block.
         A DANGEROUS block's map draws what its rooms hold, and its legend (`furnish`). Location cuts (`cut_svg`) are paused.
"""
from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402,F401
import site_common as sc        # noqa: E402
import space                    # noqa: E402
import tables                   # noqa: E402
import terrain                  # noqa: E402

ARTGEN = Path(__file__).resolve().parent / "artgen" / "artgen-maps.js"
BUILD = hashlib.sha256(ARTGEN.read_bytes()).hexdigest()   # the build itself: VERSION outlives many builds
FEET = {"feet": 1, "yards": 3, "miles": 5280}
UNIT = {"feet": "ft", "yards": "yd", "miles": "mi"}
SQUARES_PER_LOCATION = 4        # the ground one location needs, in squares, before its locations exist
MARK = {"Ruin": "ruin", "Lair": "camp", "Gate": "gate"}   # a location's symbol by type, else a point
LOCATION_GROUND = 1.5           # squares round a location its region's ground must cover
BLEND = 4                       # squares over which a region's ground fades into the country round it
GROUND_SHARE = 0.8              # the share of its area a region's ground must cover, where its ground line states no share


def ground_share(regions: dict, code: str) -> float:
    """The share of a region's area its ground must cover: its Brief.md ground line's `share`, else GROUND_SHARE."""
    g = next((c for c in regions[code].children if c.name == "ground"), None) if code in regions else None
    m = re.fullmatch(r"(\d+)%", str(g.props.get("share", ""))) if g is not None else None
    return int(m[1]) / 100 if m else GROUND_SHARE
WALLED_SHARE = 0.95             # and of the ground inside its walls
SEPARATION = 0.6                # two areas' centres lie at least this much of their radii apart
BEARING_SLACK = 15              # degrees either side of a compass point
SYNCED_MAP = ("edits", "require", "overlay")   # kept by artgen's map sync, hand entries and all
REGIONAL = {"land": "inland", "sea": 0.0, "simplify": 3, "feature": 40}  # broad country and no sea, for a sheet in miles, under Maps.md's climate
ISLAND = {**REGIONAL, "sea": 0.4, "feature": 6, "simplify": 1}   # a sheet with land=island: Terrain.md gives every square its ground, rivers too
SEA = ("water", "deep")
LAGOON_REACH = 2                # squares: a lagoon has land this near on seven of its eight sides, and is a square or more
MEANDER_STEP = 2               # squares between a river's bends
MEANDER_SWING = 0.3             # how far a bend swings aside, as a share of the bend's length
CREEK_MOST = 4                  # squares: a river this long or shorter is a creek
NEAREST = 2                     # of each lake, lagoon, reef and cliff, the ones nearest a region's way in its Ground.md names
REEF_MOST = 3                   # squares: a piece of land apart from the island this small or smaller is a reef
ISLAND_STEP = 2                 # a sheet's water and landforms are read in squares this many to a sheet's square
HEADROOM = 1.25                 # the highest ground a sheet draws, over the highest a region's ground asks for
CONTOURS = 20                   # contour lines from sea level to a raised sheet's highest ground
TEMPERED = {"snow": "rock", "desert": "scrub"}   # what a sheet in miles draws in place of each its climate has none of
TEMPER_STEP = 3                 # squares between the points a sheet's ground is tempered at
TEMPER_TRIES = 3
AT_ONCE = min(4, os.cpu_count() or 1)   # seeds tried side by side
SEEDS = 8                       # terrain seeds tried before a requirement is called unmet
LOCAL_SQUARE_FEET = 60          # a sheet this fine or finer draws as a local map
MARK_GAP = 2                    # squares between two ways in
KEY_GAP = 0.8                   # squares east of a location's mark to its key


def generated(land: str | None, climate: dict) -> dict:
    """What artgen generates a sheet in miles from: its land, and Maps.md's climate."""
    weather = {k: climate[k] for k in ("moisture", "roughness", "relief", "rivers")}
    return {**ISLAND, **weather, "rivers": 0} if land == "island" else {**REGIONAL, **weather}


def feet(text: str) -> float:
    """A `distance` value, "200 yards", in feet."""
    n, unit = str(text).split()
    return float(n) * FEET[unit]


class Sheet:
    def __init__(self, name: str, node: kdl.Node, climate: dict | None = None):
        self.name, self.node = name, node
        self.square = feet(node.props["square"])
        w, h, unit = str(node.props["extent"]).replace(" by ", " ").split()
        self.cols, self.rows = round(float(w) * FEET[unit] / self.square), round(float(h) * FEET[unit] / self.square)
        self.codes = str(node.props["regions"]).split()
        self.unit = str(node.props["square"]).split()[1]
        self.per_cell = float(str(node.props["square"]).split()[0])
        self.at: dict[str, tuple[int, int]] = {}
        self.ground = str(node.props["ground"]) if "ground" in node.props else None   # wherever no region's ground reaches
        self.land = str(node.props["land"]) if "land" in node.props else None        # island: its ground is Terrain.md's
        self.climate = climate or tables.Maps(tables.maps_file()).climate
        self.seed = 0


class Request:
    """One `place` line: region `code` lies `bearing` of `of`, `lo` to `hi` squares from it."""

    def __init__(self, code: str, node: kdl.Node, square: float):
        self.code, self.node, self.of = code, node, str(node.args[0])
        compass = list(tables.Schema().setting_enums["Compass"])
        self.angle = compass.index(str(node.args[1])) * 22.5
        m = tables.SPAN_RE.fullmatch(str(node.args[2]))
        unit = FEET[m.group(3)] / square
        self.lo = float(m.group(1)) * unit
        self.hi = float(m.group(2) or m.group(1)) * unit

    def miss(self, a: tuple[float, float], b: tuple[float, float]) -> float:
        """Squares by which region `code` at a misses its place from `of` at b."""
        dx, dy = a[0] - b[0], a[1] - b[1]
        d = math.hypot(dx, dy)
        slack = max(1.0, 0.1 * self.hi)
        far = max(0.0, self.lo - slack - d, d - self.hi - slack)
        if d < 1e-9:
            return far + self.lo + 1
        off = abs((math.degrees(math.atan2(dx, -dy)) - self.angle + 180) % 360 - 180)
        return far + d * math.radians(max(0.0, off - BEARING_SLACK))

    def strain(self, a: tuple[float, float], b: tuple[float, float]) -> float:
        """Squares between region `code` at a and the middle of its place from `of` at b."""
        d = (self.lo + self.hi) / 2
        r = math.radians(self.angle)
        return math.dist(a, (b[0] + d * math.sin(r), b[1] - d * math.cos(r)))

    def said(self, a, b) -> str:
        dx, dy = a[0] - b[0], a[1] - b[1]
        return f"{math.hypot(dx, dy):.1f} squares at {math.degrees(math.atan2(dx, -dy)) % 360:.0f} degrees"


def solve(sheet: Sheet, radius: dict[str, float], requests: list[Request],
          spread: dict[str, list[tuple[float, float]]]) -> list[str]:
    """Positions for sheet.codes, in sheet.at, meeting every request, keeping the areas
    apart and every located place on the sheet. A region no request names is centred. Returns what is unmet, empty when all is met."""
    rng = random.Random(1)
    codes = sheet.codes
    reach = {c: [p for p in spread.get(c, [])] + [(sx * radius[c], sy * radius[c]) for sx in (-1, 1) for sy in (-1, 1)]
             for c in codes}
    lo = {c: (-min(p[0] for p in reach[c]), -min(p[1] for p in reach[c])) for c in codes}
    hi = {c: (sheet.cols - 1 - max(p[0] for p in reach[c]), sheet.rows - 1 - max(p[1] for p in reach[c])) for c in codes}

    def clamp(code, x, y):
        (x0, y0), (x1, y1) = lo[code], hi[code]
        return (min(max(x, x0), x1) if x0 <= x1 else (x0 + x1) / 2, min(max(y, y0), y1) if y0 <= y1 else (y0 + y1) / 2)

    def cost(at):
        at = {c: (round(x), round(y)) for c, (x, y) in at.items()}   # judged as it will be written
        c = sum(q.miss(at[q.code], at[q.of]) for q in requests)
        for i, a in enumerate(codes):
            for b in codes[i + 1:]:
                gap = max(SEPARATION * (radius[a] + radius[b]), MARK_GAP)
                c += max(0.0, gap - math.dist(at[a], at[b]))
        return c

    best, best_cost = None, math.inf
    for _ in range(12):
        at = {c: clamp(c, rng.uniform(0, sheet.cols), rng.uniform(0, sheet.rows)) for c in codes}
        now = cost(at)
        for step in range(6000):
            heat = max(0.2, (1 - step / 6000) * max(sheet.cols, sheet.rows) / 4)
            c = rng.choice(codes)
            old = at[c]
            at[c] = clamp(c, old[0] + rng.gauss(0, heat), old[1] + rng.gauss(0, heat))
            new = cost(at)
            if new <= now or rng.random() < math.exp((now - new) / max(0.05, heat / 10)):
                now = new
            else:
                at[c] = old
        if now < best_cost:
            best, best_cost = dict(at), now
        if now < 1e-6:
            break
    for c in codes:
        if not any(c in (q.code, q.of) for q in requests):
            best[c] = ((lo[c][0] + hi[c][0]) / 2, (lo[c][1] + hi[c][1]) / 2)
    at = {c: (round(x), round(y)) for c, (x, y) in best.items()}
    strain = lambda at: sum(q.strain(at[q.code], at[q.of]) for q in requests)
    moved = True
    while moved:                                  # then square by square toward each place's middle
        moved = False
        for c in codes:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                was, now = at[c], (at[c][0] + dx, at[c][1] + dy)
                if clamp(c, *now) != now:
                    continue
                before = (cost(at), strain(at))
                at[c] = now
                if cost(at) <= before[0] and strain(at) < before[1] - 1e-9:
                    moved = True
                else:
                    at[c] = was
    sheet.at = at
    out = []
    for c in codes:
        if lo[c][0] > hi[c][0] or lo[c][1] > hi[c][1]:
            out.append(f"{c}'s locations do not fit on {sheet.name}")
    for q in requests:
        if q.miss(sheet.at[q.code], sheet.at[q.of]) > 0.5:
            out.append(f"line {q.node.line}: region {q.code} place {q.of} {q.node.args[1]} "
                       f"{q.node.args[2]!r} is unmet on {sheet.name}: "
                       f"{q.said(sheet.at[q.code], sheet.at[q.of])}")
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if math.dist(sheet.at[a], sheet.at[b]) < max(SEPARATION * (radius[a] + radius[b]), MARK_GAP) - 0.5:
                lines = [str(q.node.line) for q in requests if {q.code, q.of} == {a, b}]
                out.append(f"{'line ' + ', '.join(lines) + ': ' if lines else ''}{a} and {b} cannot lie apart "
                           f"on {sheet.name}: their places leave no room")
    return out


def unpinched(cells: set, start: tuple[int, int]) -> set:
    """Cells with no two meeting only at a corner, so their outline is a simple poly: the lesser of
    each such pair is dropped, and what stays joined to start kept."""
    while True:
        pinch = next((((x, y), (x + dx, y + 1)) for x, y in sorted(cells) for dx in (-1, 1)
                      if (x + dx, y + 1) in cells and (x + dx, y) not in cells and (x, y + 1) not in cells), None)
        if pinch is None:
            return cells
        side = lambda q: sum((q[0] + dx, q[1] + dy) in cells for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        drop = min((q for q in pinch if q != start), key=side)
        cells = piece(cells - {drop}, start)


def piece(cells: set, start: tuple[int, int]) -> set:
    """The squares of cells joined edge to edge to start."""
    seen, todo = {start}, [start]
    while todo:
        x, y = todo.pop()
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n in cells and n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


def cell_outline(cells: set) -> list[float]:
    """The outer edge of squares joined edge to edge, as x,y pairs flattened, corners only."""
    edges = {}
    for x, y in cells:
        for a, b, n in (((x, y), (x + 1, y), (x, y - 1)), ((x + 1, y), (x + 1, y + 1), (x + 1, y)),
                        ((x + 1, y + 1), (x, y + 1), (x, y + 1)), ((x, y + 1), (x, y), (x - 1, y))):
            if n not in cells:
                edges.setdefault(a, []).append(b)   # cells unpinched: one edge leaves each corner of the outer ring
    start = min(edges)
    ring, at = [start], edges[start][0]
    while at != start:
        ring.append(at)
        at = edges[at][0]
    n = len(ring)
    keep = [ring[i] for i in range(n) if (ring[i - 1][0] - ring[i][0]) * (ring[(i + 1) % n][1] - ring[i][1])
            != (ring[i - 1][1] - ring[i][1]) * (ring[(i + 1) % n][0] - ring[i][0])]
    return [v for p in keep for v in p]


def artgen(*args) -> subprocess.CompletedProcess:
    """One artgen call. Its output goes through a file: on a pipe, node cuts it at 64 KB."""
    with tempfile.TemporaryFile("w+") as out:
        done = subprocess.run(["node", str(ARTGEN), *map(str, args)], stdout=out, stderr=subprocess.PIPE, text=True)
        out.seek(0)
        return subprocess.CompletedProcess(done.args, done.returncode, out.read(), done.stderr)


def map_file(sheet: Sheet, seed: int, regions: dict, radius: dict, home: dict, spread: dict,
             marks: list[tuple[float, float, str, str]], walled: dict[str, tuple[str, list[float]]],
             routes: dict[str, list[list[tuple[float, float]]]], design: "terrain.Terrain | None" = None) -> dict:
    local = sheet.square <= LOCAL_SQUARE_FEET
    circles = []                                  # (id, x, y, r, terrain): each area's ground
    for code in sheet.codes:
        ground = next((c for c in regions[code].children if c.name == "ground"), None)
        if home[code] == sheet.name and ground:
            x, y = sheet.at[code]
            circles.append((f"{code}-ground", x, y, radius[code], str(ground.args[0])))
            circles += [(f"{code}-ground-{i + 1}", round(x + dx, 1), round(y + dy, 1), LOCATION_GROUND, str(ground.args[0]))
                        for i, (dx, dy) in enumerate(p for p in spread.get(code, []) if math.hypot(*p) > radius[code])]
    clash = lambda a: any(b[4] != a[4] and math.dist(a[1:3], b[1:3]) < a[3] + b[3] + 2 for b in circles)
    m = {"id": sheet.name, "version": 1, "preset": "local" if local else "regional", "seed": seed,
         "cols": sheet.cols, "rows": sheet.rows, "grid": {"type": "square", "size": 1, "coords": False},
         "scale": {"perCell": sheet.per_cell, "unit": UNIT[sheet.unit]},
         "edits": [], "overlay": {"labels": [], "symbols": []}, "require": []}
    if not local:
        m["topo"] = {"maxElevation": 600, "interval": 50, "majorEvery": 4, "unit": "ft", "labels": False}
        m["gen"] = generated(sheet.land, sheet.climate)
    for code in sheet.codes:
        x, y = sheet.at[code]
        area = home[code] == sheet.name
        rating = str(regions[code].props.get("rating", "")).upper()
        m["overlay"]["symbols"].append({"kind": "castle" if rating == "SAFE" else "poi", "x": x, "y": y,
                                        "origin": "tables"})
        far = [p for p in spread.get(code, []) if math.hypot(*p) > radius[code]] if area else []
        lx, ly = (x + sum(p[0] for p in far) / len(far), y + sum(p[1] for p in far) / len(far)) if far else (x + 1.2, y)
        m["overlay"]["labels"].append({"text": code, "x": round(lx, 1),
                                       "y": round(ly, 1), "kind": "region" if area else "place", "origin": "tables"})
    for code, lines in routes.items():            # on a sheet in miles, a Route a road through its stops
        for i, line in enumerate(lines):
            m["require"].append({"id": f"{code}-route-{i + 1}", "kind": "path", "path": "road", "origin": "tables",
                                 "points": [round(v, 1) for p in line for v in p], "tolerance": 1})
    if design:                                    # an island: every square's ground is its design's
        m["require"] += design.requirements()
        circles, blend = [], 0.5
        high = max([h[1] for g in design.ground.values() if (h := g[4])], default=0)
    else:
        blend, high = BLEND, 0
    for x, y, kind, label in marks:
        m["overlay"]["symbols"].append({"kind": kind, "x": x, "y": y, "origin": "tables"})
        m["overlay"]["labels"].append({"text": label, "x": round(x + KEY_GAP, 1), "y": y, "kind": "place", "origin": "tables"})
    for bid, (code, (w, n, e, south)) in walled.items():  # inside each block's walls, its region's ground and no river
        x, y = sheet.at[code]
        ground = next((c for c in regions[code].children if c.name == "ground"), None)
        poly = [round(v, 2) for p in ((w, n), (e, n), (e, south), (w, south)) for v in (x + p[0] / sheet.square, y + p[1] / sheet.square)]
        if min(e - w, south - n) < sheet.square / ISLAND_STEP:   # too small to measure on its sheet: its region's ground holds it
            continue
        if ground:
            m["require"].append({"id": f"{bid}-walls", "kind": "terrain", "origin": "tables", "area": {"poly": poly},
                                 "terrain": str(ground.args[0]), "share": WALLED_SHARE})
            if span := tables.SPAN_RE.fullmatch(str(ground.props.get("height", ""))):   # and at its region's height
                low, top = (feet(f"{v} {span.group(3)}") for v in (span.group(1), span.group(2) or span.group(1)))
                m["require"].append({"id": f"{bid}-walls-height", "kind": "height", "origin": "tables", "area": {"poly": poly},
                                     "low": round(low), "high": round(top), "blend": blend})
        m["require"].append({"id": f"{bid}-walls-clear", "kind": "clear", "origin": "tables", "area": {"poly": poly}})
    if not local:                                 # on a sheet in miles, one outline round the way in and every location
        for code in dict.fromkeys(c[0].split("-")[0] for c in circles):   # in the sheet's order: a later one wins
            own = [c for c in circles if c[0].split("-")[0] == code]
            m["require"].append({"id": f"{code}-ground", "kind": "terrain", "origin": "tables", "terrain": own[0][4],
                                 "area": {"poly": hull([(x + LOCATION_GROUND * 2 * math.cos(a * math.pi / 4),
                                                         y + LOCATION_GROUND * 2 * math.sin(a * math.pi / 4))
                                                        for _, x, y, *_ in own for a in range(8)])},
                                 "share": ground_share(regions, code), "blend": BLEND})
        circles = []
    tallest = high
    for r in [r for r in m["require"] if r["kind"] == "terrain" and r["id"].endswith("-ground")]:
        ground = next(c for c in regions[r["id"][:-len("-ground")]].children if c.name == "ground")
        if "height" in ground.props:              # its ground's height over the same area, the contours raised to hold it
            low, high = (feet(f"{v} {span.group(3)}") for span in [tables.SPAN_RE.fullmatch(str(ground.props["height"]))]
                         for v in (span.group(1), span.group(2) or span.group(1)))
            m["require"].append({"id": r["id"][:-len("-ground")] + "-height", "kind": "height", "origin": "tables",
                                 "area": r["area"], "low": round(low), "high": round(high), "blend": r.get("blend", BLEND)})
            tallest = max(tallest, high)
    if not local and tallest > m["topo"]["maxElevation"]:
        top = math.ceil(tallest * HEADROOM / 100) * 100
        m["topo"].update(maxElevation=top, interval=max(50, round(top / CONTOURS / 50) * 50), majorEvery=5)
    if sheet.ground:                              # the sheet's ground everywhere, each region's own painted over its area
        whole = {"poly": [0, 0, sheet.cols, 0, sheet.cols, sheet.rows, 0, sheet.rows]}
        m["edits"] = [{"op": "paint", "terrain": sheet.ground, "shape": whole, "origin": "tables"}]
        m["edits"] += [{"op": "paint", "terrain": r["terrain"], "shape": r["area"], "origin": "tables"}
                       for r in m["require"] if r["kind"] == "terrain"]
        m["edits"] += [{"op": "paint", "terrain": c[4], "shape": {"circle": list(c[1:4])}, "origin": "tables"}
                       for c in circles if c[0].endswith("-ground") or not clash(c)]
        m["require"] += [{"id": c[0], "kind": "terrain", "origin": "tables", "area": {"circle": list(c[1:4])},
                          "terrain": c[4], "share": GROUND_SHARE} for c in circles if c[0].endswith("-ground") or not clash(c)]
        m["require"].append({"id": f"{sheet.name}-dry", "kind": "clear", "origin": "tables", "area": whole})
        circles = []
    for c in circles:                             # a location's ground yields where another region's meets it
        if c[0].endswith("-ground") or not clash(c):
            m["require"].append({"id": c[0], "kind": "terrain", "origin": "tables", "area": {"circle": list(c[1:4])},
                                 "terrain": c[4], "share": GROUND_SHARE})
    return m


def meander(points: list[tuple[float, float]], seed: int) -> list[tuple[float, float]]:
    """A line through points that bends between them as a river does: a bend every MEANDER_STEP
    squares, swung to either side by up to MEANDER_SWING of the leg, from the seed."""
    rng, out = random.Random(seed), [points[0]]
    for a, b in zip(points, points[1:]):
        n = max(1, round(math.dist(a, b) / MEANDER_STEP))
        side = rng.choice((-1, 1))
        for k in range(1, n):
            t, side = k / n, -side
            off = side * rng.uniform(0.3, 1) * MEANDER_SWING * min(math.dist(a, b), 2 * MEANDER_STEP)
            dx, dy = (b[0] - a[0]) / (math.dist(a, b) or 1), (b[1] - a[1]) / (math.dist(a, b) or 1)
            out.append((round(a[0] + t * (b[0] - a[0]) - dy * off, 1), round(a[1] + t * (b[1] - a[1]) + dx * off, 1)))
        out.append(b)
    return out


def hull(points: list[tuple[float, float]]) -> list[float]:
    """The convex hull of points, as x,y pairs flattened."""
    pts = sorted(set((round(x, 1), round(y, 1)) for x, y in points))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return [v for p in lower[:-1] + upper[:-1] for v in p]


def temper(file: Path, climate: dict) -> None:
    """Asks for rock where a sheet in miles draws snow, and scrub where it draws desert, until it draws neither
    its climate has none of: artgen tops every such sheet's highest ground with snow."""
    unwanted = {k: v for k, v in TEMPERED.items() if climate[k] == "no"}
    if not unwanted:
        return
    m = json.loads(file.read_text())
    grid = [(x + 0.5, y + 0.5) for y in range(0, m["rows"], TEMPER_STEP) for x in range(0, m["cols"], TEMPER_STEP)]
    for _ in range(TEMPER_TRIES):
        done = artgen("map", "facts", "--file", file, "--json", "--at", *[f"{x},{y}" for x, y in grid])
        points = json.loads(done.stdout).get("points", []) if done.stdout.startswith("{") else []
        found = [(p, unwanted[t["terrain"]]) for p, t in zip(grid, points) if t["terrain"] in unwanted]
        if not found:
            return
        n = len([r for r in m["require"] if r["id"].startswith(f"{m['id']}-temper")])
        m["require"][:0] = [{"id": f"{m['id']}-temper-{n + i + 1}", "kind": "terrain", "origin": "tables", "terrain": t,
                             "area": {"circle": [x, y, TEMPER_STEP]}, "share": 0.5, "blend": TEMPER_STEP}
                            for i, ((x, y), t) in enumerate(found)]
        file.write_text(json.dumps(m, indent=1))


def draw_sheet(sheet: Sheet, target: Path, build, keep: bool = False) -> tuple[list[str], int]:
    """Writes the sheet's map file with the first seed meeting every requirement, else the
    seed missing fewest; with `keep`, its own seed whatever it misses. Returns what is unmet,
    and the seed."""
    kept = json.loads(target.read_text()) if target.exists() else None
    first = kept["seed"] if kept else 1
    seeds = [first] if keep and kept else [first] + [s for s in range(1, SEEDS + 1) if s != first]
    best = None
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(AT_ONCE) as pool:
        def tried(seed) -> tuple[list[str], int, str | None]:
            fresh = Path(tmp) / f"{sheet.name}-{seed}.json"
            fresh.write_text(json.dumps(build(seed), indent=1))
            if kept:
                joined = Path(tmp) / f"joined-{seed}.json"
                built = json.loads(fresh.read_text())    # what sync leaves alone follows the tables too
                joined.write_text(json.dumps({**kept, **{k: v for k, v in built.items() if k not in SYNCED_MAP}}))
                done = artgen("map", "sync", "--file", joined, "--from", fresh, "--origin", "tables")
                if done.returncode:
                    return [f"artgen cannot sync {sheet.name}: {done.stderr.strip() or done.stdout.strip()}"], seed, None
                fresh = joined
            if sheet.square > LOCAL_SQUARE_FEET and not sheet.ground and not sheet.land:
                temper(fresh, sheet.climate)
            done = artgen("map", "check", "--file", fresh, "--json")
            report = json.loads(done.stdout) if done.stdout.strip().startswith("{") else None
            if report is None:
                return [f"artgen cannot read {sheet.name}: {(done.stderr or done.stdout).strip()}"], seed, None
            errors = [f"{e['path']}: {e['message']}" for e in report["errors"]]
            return errors + [r["text"] for r in report["requirements"] if not r["met"]], seed, fresh.read_text()

        for i in range(0, len(seeds), AT_ONCE):          # a few at once, the first of them to meet everything taken
            for got in pool.map(tried, seeds[i:i + AT_ONCE]):
                if got[2] is None:
                    return got[:2]
                if best is None or len(got[0]) < len(best[0]):
                    best = got
            if not best[0]:
                break
        target.write_text(best[2])
    return best[0], best[1]


def placed_ins(setting: Path) -> dict[str, dict[str, tuple[int, int]]]:
    """Each sheet's way ins as Sheets.md holds them, by sheet and region."""
    out: dict[str, dict] = {}
    if (setting / "Sheets.md").exists():
        for d in sc.read_tables(setting / "Sheets.md")[0].dicts():
            out.setdefault(d["Sheet"], {})[d["Region"]] = tuple(int(float(v)) for v in d["Way in"].split(","))
    return out


def place(brief_path: Path, setting: Path, reseed: bool = False) -> int:
    schema = tables.Schema(brief=brief_path)
    brief = tables.Brief(schema, brief_path)
    if brief.problems:
        for path, p in brief.problems:
            print(f"{path.name}: {p}")
        return 1
    if not brief.sheets:
        print("Maps.md asks for no sheets.")
        return 0
    sheets = {n: Sheet(n, node, brief.maps.climate) for n, node in brief.sheets.items()}
    home = {}
    for code in brief.regions:
        on = [s for s in sheets.values() if code in s.codes]
        if on:
            home[code] = min(on, key=lambda s: s.square).name
    radius = {}
    for code, node in brief.regions.items():
        n = tables.bounds(node.props.get("locations", 1))[1]
        radius[code] = max(3, math.ceil(math.sqrt(SQUARES_PER_LOCATION * n / math.pi)))
    world = world_for(setting) if (setting / "region" / "Regions.md").exists() else None
    unmet, table, outlines = [], [], {}
    ins = {} if reseed else placed_ins(setting)     # a sheet placed already keeps its way ins and its seed
    for sheet in sheets.values():
        rad = {c: (radius[c] if home[c] == sheet.name else 0) for c in sheet.codes}
        spread = {c: located(world, c, sheet.square) for c in sheet.codes if home[c] == sheet.name}
        area = {c: max([rad[c]] + [math.ceil(math.hypot(*p)) + 1 for p in spread.get(c, [])]) if rad[c] else 0
                for c in sheet.codes}
        asks = [Request(c, p, sheet.square) for c in sheet.codes
                for p in brief.regions[c].children if p.name == "place" and str(p.args[0]) in sheet.codes]
        target = setting / f"{sheet.name}.json"
        held = ins.get(sheet.name) if set(ins.get(sheet.name, {})) == set(sheet.codes) else None
        design = None
        if sheet.land == "island":
            if (design := terrain.load(sheet.name, setting, brief_path)) is None:
                unmet.append(f"{sheet.name}: its ground is designed first, in {setting / terrain.FILE} (the terrain-design skill)")
                continue
            if bad := [msg for level, msg in terrain.problems(setting, brief, brief_path) if level == "error"]:
                unmet += [f"{terrain.FILE}: {msg}" for msg in bad]
                continue
            sheet.at = {c: tuple(int(v) if v == int(v) else v for v in terrain.pairs(design.areas[c].props["in"])[0]) for c in sheet.codes}
            unmet += [f"line {q.node.line}: region {q.code} place {q.of} {q.node.args[1]} {q.node.args[2]!r} is unmet on {sheet.name}: "
                      f"{q.said(sheet.at[q.code], sheet.at[q.of])}" for q in asks if q.miss(sheet.at[q.code], sheet.at[q.of]) > 0.5]
        else:
            if held:
                sheet.at = dict(held)
            else:
                unmet += solve(sheet, rad, asks, spread)
        walled = {bid: (c, box) for c in sheet.codes if home[c] == sheet.name and world and c in world.regions
                  and world.regions[c].rating.upper() == "SAFE"
                  for bid, b in drawn_blocks(world.regions[c]).items() if (box := enclosure(world.regions[c], b)[2])}

        def build(seed, s=sheet, design=design):         # marks and routes stand where the regions do
            marks = location_marks(world, s, home) if world else []
            routes = {c: lines for c in s.codes if s.square > LOCAL_SQUARE_FEET and home[c] == s.name
                      and world and c in world.regions and (lines := route_lines(world.regions[c], s))}
            return map_file(s, seed, brief.regions, rad, home, spread, marks, walled, routes, design)

        problems, sheet.seed = draw_sheet(sheet, target, build, keep=held is not None and design is None)
        shores = design.outlines() if design else {}
        if design:
            unmet += [f"{terrain.FILE}: {msg}" for _, msg in terrain.seen(design, target)]
        for p in problems:
            ground = brief.regions.get(p.split("-")[0])
            node = next((c for c in ground.children if c.name == "ground"), None) if ground else None
            unmet.append(f"{'line ' + str(node.line) + ': ' if node else ''}{sheet.name}: {p}")
        for code in sheet.codes:
            x, y = sheet.at[code]
            table.append(f"| {sheet.name} {code} | {sheet.name} | {code} | {x},{y} |")
            if poly := shores.get(code):                 # its share of the island, in feet east and north of its way in
                outlines[code] = "poly " + " ".join(f"{round((px - x) * sheet.square)},{round((y - py) * sheet.square)}"
                                                    for px, py in zip(poly[0::2], poly[1::2]))
            elif area[code]:
                outlines[code] = f"circle {round(area[code] * sheet.square)}"
    title = "Sheets"
    if (reg := setting / "region" / "Regions.md").exists():
        first = reg.read_text().splitlines()[0]
        title = "Sheets of " + first.split(" of ", 1)[1] if " of " in first else title
    (setting / "Sheets.md").write_text(
        f"{title}\n\n| Name | Sheet | Region | Way in |\n|---|---|---|---|\n" + "\n".join(table) + "\n")
    if reg.exists():
        import dungeon
        lines = reg.read_text().split("\n")
        for i, line in enumerate(lines):
            if (m := re.match(r"Region (\S+) ", line)) and m[1] in outlines:
                lines[i] = line = dungeon.with_prop(line, "outline", f'"{outlines[m[1]]}"')
            ground = next((c for c in brief.regions[m[1]].children if c.name == "ground"), None) \
                if m and m[1] in brief.regions else None
            if ground is not None and "height" in ground.props and "rating=WILD" in line:   # the elevation its locations keep to
                lines[i] = dungeon.with_prop(line, "elevation", f'"{ground.props["height"]}"')
        reg.write_text("\n".join(lines))
        space.refresh()
        for line in space.settle():
            print(f"settled {line}")
    for u in unmet:
        print(f"UNMET: {u}")
    print(f"{len(sheets)} sheet(s) placed, {len(unmet)} request(s) unmet")
    return 1 if unmet else 0


def compass(dx: float, dy: float) -> str:
    """The Compass point of a displacement on a sheet, north being up."""
    points = list(tables.Schema().setting_enums["Compass"])
    return points[round((math.degrees(math.atan2(dx, -dy)) % 360) / 22.5) % 16]


def said(ft: float) -> str:
    """A length as a `distance` value, in the unit it reads best in."""
    if ft >= 4800:
        n, unit = round(ft / 5280 * 2) / 2, "miles"
    elif ft >= 600:
        n, unit = round(ft / 3 / 10) * 10, "yards"
    else:
        n, unit = max(10, round(ft / 10) * 10), "feet"
    return f"{n:g} {unit}"


def way(world, a: str, b: str) -> tuple[str, str] | None:
    """Where the way from location a to b runs, as (Compass point, distance): the wall it leaves
    a placed room by and its walk to the next room, else its Connection's bearing and distance."""
    region = world.regions.get(a.split(".")[0])
    if region is None:
        return None
    if region.rating.upper() == "DANGEROUS":
        import dungeon
        if (w := dungeon.walks(region.code).get((a, b))):
            return w[0], f"{w[1]} feet"
    n = next((n for n in region.files.get("Connections", []) if n.args and str(n.args[0]) == a
              and str(n.props.get("to")) == b and "bearing" in n.props and "distance" in n.props), None)
    return (str(n.props["bearing"]), str(n.props["distance"])) if n else None


def way_said(world, a: str, b: str) -> tuple[str | None, list[str]]:
    """Where the way from location a to b leaves a's room, as the referee reads it out, and what follows it: a
    walk to the next room of its block, else its Connection's bearing and distance."""
    region = world.regions.get(a.split(".")[0])
    said, rest = None, []
    if region is not None and region.rating.upper() == "DANGEROUS":
        import dungeon
        if (w := dungeon.walks(region.code).get((a, b))):
            return w[2], [f"{w[1]} feet"]
        said = dungeon.stairs(region.code).get((a, b))
    if (at := way(world, a, b)):
        rest = list(at)
    return said, rest


def location_marks(world, sheet: Sheet, home: dict) -> list[tuple[float, float, str, str]]:
    """Each location on its home sheet as a keyed mark; where a DANGEROUS region opens from
    one, a cave mouth keyed with that region's code too."""
    opens: dict[str, list[str]] = {}
    for region in world.regions.values():
        if region.rating.upper() == "DANGEROUS":
            for n in region.files.get("Connections", []):
                if n.args and str(n.props.get("to", "")).split(".")[0] != region.code:
                    opens.setdefault(str(n.props["to"]), []).append(region.code)
    out = []
    for code in sheet.codes:
        if home.get(code) != sheet.name or code not in world.regions:
            continue
        x0, y0 = sheet.at[code]
        for loc, node in world.regions[code].locations().items():
            if (o := space.offset(world.regions[code], node)) is None:
                continue
            kind = "cave-mouth" if loc in opens else MARK.get(str(node.props.get("type")), "poi")
            label = " ".join([loc] + sorted(set(opens.get(loc, []))))
            out.append((round(x0 + o[0] / sheet.square, 1), round(y0 - o[1] / sheet.square, 1), kind, label))
    return out


def route_lines(region, sheet: Sheet) -> list[list[tuple[float, float]]]:
    """Each Route of a region as squares on its sheet: through its stops in order. A route with fewer than two placed points is left out."""
    x, y = sheet.at[region.code]
    lines: dict[str, list[tuple[float, float]]] = {}
    for n in region.files.get("Stops", []):
        if n.args and (o := space.offset(region, n)) is not None:
            lines.setdefault(str(n.args[0]), []).append((x + o[0] / sheet.square, y - o[1] / sheet.square))
    return [line for line in lines.values() if len(line) > 1]


def located(world, code: str, square: float) -> list[tuple[float, float]]:
    """Each placed location of a region as squares east and south of its way in."""
    region = world.regions.get(code) if world else None
    out = []
    for node in (region.locations().values() if region else []):
        if (o := space.offset(region, node)) is not None:
            out.append((o[0] / square, -o[1] / square))
    return out


def read_only(file: Path, *args) -> subprocess.CompletedProcess:
    """An artgen call that reads a map and changes nothing. Generating the ground takes
    seconds, so the answer is kept under .maps-cache, keyed by the map file and the call."""
    key = hashlib.sha256("\0".join([file.read_text(), BUILD,
                                    *map(str, args)]).encode()).hexdigest()
    kept = CACHE / f"{key}.json"
    if kept.exists():
        return subprocess.CompletedProcess(args, *json.loads(kept.read_text()))
    done = artgen(*args, "--file", file, "--json")
    if done.returncode in (0, 1) and done.stdout.strip().startswith("{"):
        CACHE.mkdir(exist_ok=True)
        kept.write_text(json.dumps([done.returncode, done.stdout, done.stderr]))
    return done


def facts(file: Path, *args) -> dict:
    done = read_only(file, "map", "facts", *args)
    if done.returncode or not done.stdout.strip():
        raise SystemExit(f"artgen cannot read {file.name}: {(done.stderr or done.stdout).strip()}")
    return json.loads(done.stdout)


def ground_texts(brief_path: Path, setting: Path) -> tuple[dict[str, str], list[str], list[str]] | str:
    """Each placed region's Ground.md as `ground` would write it now, the locations off
    their sheets, and those with no position stated. A string says why it cannot."""
    schema = tables.Schema(brief=brief_path)
    brief = tables.Brief(schema, brief_path)
    sheets_md = setting / "Sheets.md"
    if brief.problems or not sheets_md.exists():
        return "; ".join(f"{path.name}: {p}" for path, p in brief.problems) if brief.problems else "setting/Sheets.md is missing: run `place` first"
    sheets = {n: Sheet(n, node, brief.maps.climate) for n, node in brief.sheets.items()}
    gazetteer = sc.parse_regions_gazetteer()
    world = tables.Setting({c: g["rating"] for c, g in gazetteer.items()})
    skipped, off, texts = [], [], {}
    for code, row in sheet_rows(setting).items():
        sheet, radius, x, y = sheets[row["sheet"]], row["radius"], row["x"], row["y"]
        file = setting / f"{sheet.name}.json"
        ring = ",".join(f"{px:.1f},{py:.1f}" for px, py in row.get("area") or [
            (x + radius * math.cos(a * math.pi / 8), y + radius * math.sin(a * math.pi / 8)) for a in range(16)])
        shares = facts(file, "--area", ring)["areas"][0]["terrain"]
        lines = [f'Ground {code} sheet="{sheet.name}" square="{x:g},{y:g}" ground="'
                 + ", ".join(f"{t['terrain']} {t['share']}%" for t in shares if t["share"] >= 5) + '"']
        whole = facts(file)["features"]
        reach = radius * 1.3
        cell = sheet.square

        def seen(kind, name_points, runs):
            near = min(name_points, key=lambda p: math.dist(p, (x, y)))
            if math.dist(near, (x, y)) > reach:
                return
            e, n = (near[0] - x) * cell, -(near[1] - y) * cell
            line = f'Feature {code} kind="{kind}" bearing="{compass(e, -n)}" distance="{said(math.hypot(e, n))}"'
            if runs:
                a, b = runs
                line += f' runs="{compass(b[0] - a[0], b[1] - a[1])}"'
            return line

        for kind, key in (("river", "rivers"), ("river", "generatedRivers"), ("road", "roads")):
            for f in whole.get(key, []):
                kind = "creek" if kind == "river" and f.get("length", {}).get("map", 0) <= CREEK_MOST else kind
                if line := seen(kind, f["points"], (f["points"][0], f["points"][-1])):
                    lines.append(line)
        top = facts(file)["features"].get("highest", {}).get("height", 0)
        for kind, key in (("hill", "hilltops"), ("hollow", "hollows")):
            for f in sorted((f for f in whole.get(key, []) if math.dist(f["at"], (x, y)) <= reach),
                            key=lambda f: -f["height"] if kind == "hill" else f["height"])[:3]:
                k = "crater" if kind == "hollow" and f["height"] > top / 4 else kind
                lines.append(seen(k, [f["at"]], None) + f' height="{round(f["height"])}"')
        for kind, pieces in shapes(sheet, file).items():           # the lakes, lagoons, reefs and cliffs nearest it
            near = sorted(pieces, key=lambda cells: min(math.dist(q, (x, y)) for q in cells))[:NEAREST]
            lines += [line for cells in near if (line := seen(kind, cells, None))]
        if (design := terrain.load(sheet.name, setting, brief_path)):
            for slot, (sx, sy, n) in design.slots().items():
                if slot.startswith(f"{code}."):
                    e, north = (sx - x) * cell, (y - sy) * cell
                    lines.append(f'Site {code} slot="{slot.split(".", 1)[1]}" bearing="{compass(e, -north)}" '
                                 f'distance="{said(math.hypot(e, north))}" takes="{n.props["takes"]}"')
        located = world.regions[code].locations() if code in world.regions else {}
        spots = {}
        for loc, node in located.items():
            o = space.offset(world.regions[code], node)
            if o is None:
                skipped.append(loc)
                continue
            px, py = x + o[0] / cell, y - o[1] / cell
            if 0 <= px < sheet.cols and 0 <= py < sheet.rows:
                spots[loc] = (px, py)
            else:
                off.append(loc)
        got = facts(file, "--at", f"{x:g},{y:g}", *[f"{px:.1f},{py:.1f}" for px, py in spots.values()])["points"]
        lines[0] = lines[0].replace(" ground=", f' height="{round(got[0]["height"])}" ground=', 1)
        for loc, pt in zip(spots, got[1:]):
            lines.append(f'At {loc} ground="{pt["terrain"]}" height="{round(pt["height"])}" slope="{pt["slope"]["band"]}"')
        texts[code] = f"# Ground of {code} {gazetteer[code]['name']}\n\n```kdl\n" + "\n".join(lines) + "\n```\n"
    return texts, off, skipped


def shapes(sheet: Sheet, file: Path) -> dict[str, list[list[tuple[float, float]]]]:
    """The water and landforms a sheet's ground shows, each a list of pieces, each its squares' centres: a lake, water
    not joined to the sheet's edge; a lagoon, shallow water with land within LAGOON_REACH squares on seven of its eight
    sides; a reef, a piece of land apart from the largest, of REEF_MOST squares or fewer; a cliff, ground whose slope is a
    cliff, or steep beside the water."""
    k = ISLAND_STEP
    cells = [(cx, cy) for cy in range(sheet.rows * k) for cx in range(sheet.cols * k)]
    got = dict(zip(cells, facts(file, "--at", *[f"{(cx + 0.5) / k:g},{(cy + 0.5) / k:g}" for cx, cy in cells])["points"]))
    wet = {c for c, p in got.items() if p["terrain"] in SEA}
    near = lambda c: [(c[0] + dx, c[1] + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (c[0] + dx, c[1] + dy) in got]

    def pieces(of: set) -> list[set]:
        out, left = [], set(of)
        while left:
            todo, one = [left.pop()], set()
            while todo:
                c = todo.pop()
                one.add(c)
                for n in near(c):
                    if n in left:
                        left.discard(n)
                        todo.append(n)
            out.append(one)
        return out

    edge = lambda c: c[0] in (0, sheet.cols * k - 1) or c[1] in (0, sheet.rows * k - 1)
    land = pieces(set(got) - wet)
    main = max(land, key=len, default=set())

    def walled(c) -> bool:
        hits = 0
        for dx, dy in ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)):
            hits += any((c[0] + dx * i, c[1] + dy * i) in got and (c[0] + dx * i, c[1] + dy * i) not in wet
                        for i in range(1, LAGOON_REACH * k + 1))
        return hits >= 7

    centre = lambda one: [((cx + 0.5) / k, (cy + 0.5) / k) for cx, cy in one]
    return {"lake": [centre(w) for w in pieces(wet) if not any(map(edge, w))],
            "lagoon": [centre(w) for w in pieces({c for c in wet if got[c]["terrain"] == "water" and walled(c)}) if len(w) >= k * k],
            "reef": [centre(l) for l in land if l is not main and len(l) <= REEF_MOST * k * k],
            "cliff": [centre(c) for c in pieces({c for c, p in got.items() if p["slope"]["band"] == "cliff" or
                                                 c not in wet and p["slope"]["band"] == "steep" and any(n in wet for n in near(c))})]}


def ground(brief_path: Path, setting: Path) -> int:
    made = ground_texts(brief_path, setting)
    if isinstance(made, str):
        print(made)
        return 1
    texts, off, skipped = made
    for code, text in texts.items():
        folder = setting / "region" / code
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "Ground.md").write_text(text)
    if off:
        print("NOTE: off its sheet: " + ", ".join(off))
    if skipped:
        print("NOTE: no bearing and distance, or xyz, for " + ", ".join(skipped))
    return 0



ENGINE = {"DANGEROUS": "dungeon", "SAFE": "settlement", "WILD": "settlement"}   # the artgen engine a rating's blocks draw with



def blocks_of(region) -> dict[str, kdl.Node]:
    return {str(n.args[0]): n for n in region.files.get("Blocks", []) if n.args and n.name == "Block"}


def designed(region) -> set[str]:
    """The blocks of a region whose design the user has approved: their places come from step 3e."""
    return {str(n.args[0]) for n in region.files.get("Design", []) if n.name == "Design" and n.args and n.props.get("approved")}


def drawn_blocks(region) -> dict[str, kdl.Node]:
    """What is drawn for a region, each as a Block of the locations its map holds: a DANGEROUS region's blocks as
    dungeons, those with approved plans on one floor together as one map, named for the region; a SAFE or WILD region's
    as settlements, those with approved designs in reach of one another together as one. Region and location maps are paused."""
    blocks = blocks_of(region)
    if region.rating.upper() in ("SAFE", "WILD") and len(blocks) > 1:
        ready = {b: space.point_of(n.props.get("xyz")) for b, n in blocks.items() if b in designed(region)}
        near = {b for b, p in ready.items() for o, q in ready.items() if b != o and p and q and math.dist(p[:2], q[:2]) <= NEIGHBOURS}
        if len(near) > 1:
            node = kdl.Node("Block", min(blocks[b].line for b in near))
            node.args, node.props = [region.code], {"name": "", "locations": ", ".join(str(blocks[b].props["locations"]) for b in blocks if b in near)}
            return {region.code: node, **{b: n for b, n in blocks.items() if b not in near}}
    if region.rating.upper() != "DANGEROUS" or len(blocks) < 2:
        return blocks if region.rating.upper() in ENGINE else {}
    import plan
    ready, floors = designed(region) & set(plan.plans_of(region)), {}
    for bid, b in blocks.items():
        z = (space.point_of(b.props.get("xyz")) or [0.0, 0.0, 0.0])[2] or 0.0
        floors.setdefault(z if bid in ready else bid, {})[bid] = b
    out, several = {}, sum(len(f) > 1 for f in floors.values()) > 1
    for z, floor in floors.items():
        if len(floor) < 2:
            out |= floor
            continue
        node = kdl.Node("Block", min(b.line for b in floor.values()))
        node.args = [f"{region.code}-{list(floors).index(z) + 1}" if several else region.code]
        node.props = {"name": "", "locations": ", ".join(str(b.props["locations"]) for b in floor.values())}
        out[str(node.args[0])] = node
    return out


def block_file(region, block: kdl.Node) -> tuple[dict | None, list[str]]:
    """The artgen file for one block, by its region's rating, and what the tables leave it
    unable to draw."""
    if region.rating.upper() == "DANGEROUS":
        import plan
        ready = designed(region) & set(plan.plans_of(region))
        if str(block.args[0]) in ready or str(block.args[0]) not in blocks_of(region):
            m, problems = plan.block_map(region, block)
            if m is not None:
                furnish(region, m)
            return m, problems
        return None, []                                  # no approved plan yet: tools/design.py reports it
    return settlement_map(region, block)



# -- blocks: a SAFE region's enclosure, its buildings where its locations stand ----------

NEIGHBOURS = 1000               # feet between two settlement blocks' centres drawn on one sheet
TOWN_CELLS = (5, 10, 20)        # feet to a settlement's cell, the finest that fits
MAX_TOWN = 240                  # cells across a settlement, artgen's limit
TOWN_EDGE = 12                  # cells of ground beyond the wall
WALL_GAP = 15                   # feet between the wall and the buildings it encloses
BUILDING = {"Inn": "inn", "Merchant": "shop", "Bank": "shop", "Authority": "hall", "Temple": "temple"}
MYSTERY_MARK = {"Altar": "altar", "Statue": "statue", "Fountain": "fountain", "Throne": "throne"}   # a type with none draws none
LAYOUT_MARK = {"altar": "altar", "statue": "statue", "fountain": "fountain", "throne": "throne", "bier": "coffin",
               "coffin": "coffin", "sarcophag": "coffin", "tomb": "coffin"}   # a thing a Dressing names, by its mark
HAZARD_MARK = {"Pit": "pit", "Water": "pool", "Fire/Lava": "fire", "Broken/Weak Floor": "rubble", "Ravine/Climb": "pit",
               **dict.fromkeys(("Mechanical", "Spike", "Dart", "Hammer", "Gas", "Runes", "Field", "Attack"), "trap")}
CONTAINER_MARK = {"coffin": "coffin", "sarcophag": "coffin", "tomb": "coffin", "barrel": "barrel", "crate": "crate",
                  "bones": "bones", "skull": "bones"}   # a word in a Reward's container, else a chest
NAMED = {"Chapel": "chapel", "Temple": "temple", "Shrine": "chapel", "Forge": "smithy", "Smithy": "smithy",
         "Barracks": "barracks", "Hall": "hall", "Tavern": "tavern", "Stable": "stable", "Mill": "mill",
         "Tower": "tower", "Keep": "keep", "Warehouse": "warehouse", "Manor": "manor"}   # a word in its name, over its type
WALL = ("palisade", "fence", "hedge", "drystone", "ruined", "cavern")   # a word in the Block's wall, else a curtain
POSTERN = 10                    # feet: a Gate narrower than this is a postern, else a gatehouse
VOID_GROUND = "yard"            # the area a Void is drawn as: open ground, with nothing standing on it
WILD_PLACE = {"Gardens": ("area", "garden"), "Shore": ("water", "lake")}   # a word in a WILD name, over its type
BUILDING_KINDS = ("house", "cottage", "shop", "inn", "tavern", "smithy", "temple", "chapel", "hall", "barn", "stable", "mill",
                  "warehouse", "keep", "tower", "gatehouse", "barracks", "manor", "ruin")   # artgen's settlement buildings
GHOST = "square"                # the area another region's block is drawn as where it breaks this one's ground
TOWN_GROUND = {"sand": "sand", "desert": "sand", "rock": "stone", "snow": "snow"}   # a settlement's ground by its region's terrain
BARE = {"rivers": False, "roads": False, "contours": False}   # what of a sheet is not drawn under a settlement: at a mile a square each lies far from its true line
UNSIZED = 20                    # feet, a place's side where its Dressing states none


def enclosure(region, block: kdl.Node) -> tuple[dict, dict, list[float] | None, list[str]]:
    """A SAFE or WILD block's drawn locations, each at its place and with its footprint in feet east and
    south of the way in, the wall round them as west, north, east and south, running through
    each Gate, and what the tables leave unplaced. A Secret is under the ground and not drawn."""
    locs = region.locations()
    dress = {str(n.args[0]): n for n in region.files.get("Dressing", []) if n.args}
    problems, at, size = [], {}, {}
    for c in (m.strip() for m in str(block.props["locations"]).split(",")):
        node = locs.get(c)
        if node is None or str(node.props.get("type")) == "Secret":
            continue
        if (o := space.offset(region, node)) is None:
            problems.append(f"{c} states no bearing and distance, or xyz")
            continue
        d = dress.get(c)
        w, h = (d.props.get(k) if d else None for k in ("width", "length"))
        if w is None or h is None:
            problems.append(f"{c} states no width and length")
        at[c], size[c] = (o[0], -o[1]), (float(w or UNSIZED), float(h or UNSIZED))
    inside = [c for c in at if str(locs[c].props.get("type")) != "Gate"] or list(at)
    if not inside:
        return at, size, None, problems
    box = [min(at[c][0] - size[c][0] / 2 for c in inside) - WALL_GAP, min(at[c][1] - size[c][1] / 2 for c in inside) - WALL_GAP,
           max(at[c][0] + size[c][0] / 2 for c in inside) + WALL_GAP, max(at[c][1] + size[c][1] / 2 for c in inside) + WALL_GAP]
    for c in set(at) - set(inside):                       # the wall runs through each gate
        x, y = at[c]
        k = min(range(4), key=lambda k: abs(box[k] - (x, y)[k % 2]))
        box[k] = (x, y)[k % 2]
    return at, size, box, problems


@functools.lru_cache(maxsize=None)
def breaking(code: str) -> list[tuple[str, list[tuple[float, float]]]]:
    """Each block of another region that stands through this region's ground - its floor below the way in, its roof
    above, inside its outline - and its outline in feet east and north of the way in."""
    sp = space.settled()
    me = sp.things.get(code)
    here = sp.absolute(me) if me else [None]
    if None in here:
        return []
    out = []
    for t in sp.things.values():
        if t.kind != "block" or t.region == code or t.outline is None or None in (at := sp.absolute(t)):
            continue
        floor, roof = sp.reach(t)
        poly = space.polygon(t.outline, at[0] - here[0], at[1] - here[1])
        if at[2] + floor < here[2] < at[2] + roof and space.meets(poly, space.polygon(me.outline, 0.0, 0.0)):
            out.append((t.code, poly))
    return out


def region_ground(code: str) -> str | None:
    """The terrain a region's Brief.md `ground` line asks for."""
    node = tables.Brief(tables.Schema()).regions.get(code)
    ground = next((c for c in node.children if c.name == "ground"), None) if node else None
    return str(ground.args[0]) if ground and ground.args else None


def settlement_map(region, block: kdl.Node) -> tuple[dict | None, list[str]]:
    """The artgen settlement file for a SAFE or WILD region's block: each location a building at its
    place, with its footprint; a Market an open yard; a Gate a way through the wall drawn
    round the rest; a road out of each gate along its Way to another region. Its region's
    home sheet is the ground beneath it. A block with an approved design is drawn as its design laid it (`laid_map`)."""
    laid = {b: s for b in members_of(region, block) if (s := settlement_of(region, b))}
    if laid:
        return laid_map(region, laid), []
    code, bid = region.code, str(block.args[0])
    locs = region.locations()
    at, size, box, problems = enclosure(region, block)
    if not at:
        return None, problems
    kind = lambda c: str(locs[c].props.get("type"))
    across = max(box[2] - box[0], box[3] - box[1]) + 2 * TOWN_EDGE * TOWN_CELLS[0]
    step = next((c for c in TOWN_CELLS if across / c <= MAX_TOWN), TOWN_CELLS[-1])
    gates = [c for c in at if kind(c) == "Gate"]
    inside = [c for c in at if c not in gates]
    row = sheet_rows(tables.SETTING).get(code)
    sheet = tables.SETTING / f"{row['sheet']}.json" if row else None
    ground = json.loads(sheet.read_text()) if sheet and sheet.exists() else None
    square = square_of(ground) if ground else step
    way = (row["x"] * square, row["y"] * square) if ground else (0.0, 0.0)   # the way in, in feet on the sheet
    lo = [way[0] + box[0] - TOWN_EDGE * step, way[1] + box[1] - TOWN_EDGE * step]
    hi = [way[0] + box[2] + TOWN_EDGE * step, way[1] + box[3] + TOWN_EDGE * step]
    if ground:                                            # kept on the sheet beneath it
        lo = [max(0.0, lo[0]), max(0.0, lo[1])]
        hi = [min(ground["cols"] * square, hi[0]), min(ground["rows"] * square, hi[1])]
    lo = [math.floor(v / step) * step for v in lo]
    cols, rows = (math.ceil((hi[i] - lo[i]) / step) for i in (0, 1))
    cell = lambda x, y: (round((way[0] + x - lo[0]) / step, 1), round((way[1] + y - lo[1]) / step, 1))
    wall_kind = next((k for k in WALL if k in str(block.props.get("wall", ""))), "curtain")
    towers = next((t for t in ("round", "square") if t in str(block.props.get("towers", ""))), None)
    corners = [cell(box[0], box[1]), cell(box[2], box[1]), cell(box[2], box[3]), cell(box[0], box[3])]
    wall = {"kind": wall_kind, "points": [v for p in corners for v in p], "closed": True, "origin": "tables",
            **({"towers": {"shape": towers}} if towers else {}),
            "gates": [{"at": list(cell(*at[c])), "kind": "postern" if min(size[c]) < POSTERN else "gatehouse" if wall_kind == "curtain" else "gate"}
                      for c in gates]}
    walled = region.rating.upper() != "WILD" or "wall" in block.props   # a WILD place is walled only where it says
    m = {"id": f"{code}-{bid.split('.')[-1]}", "version": 1, "kind": "castle", "seed": 1, "cols": cols, "rows": rows,
         "ground": TOWN_GROUND.get(region_ground(code), "grass"), "grid": {"show": True, "size": squares("settlement", step), "sub": False},
         "scale": {"perCell": step, "unit": "ft"}, "numbers": False, "scaleBar": True, "compass": True,
         "furniture": {"place": "outside"}, "roads": [], "water": [], "walls": [wall] if walled else [], "buildings": [], "areas": [], "trees": [],
         "props": [], "overlay": {"labels": [], "symbols": []}}
    if ground:
        m["underlay"] = {"map": os.path.relpath(sheet, region.dir), "origin": [round(lo[0] / square, 4), round(lo[1] / square, 4)],
                         "scale": step / square, "layers": BARE}
    for c in inside:
        (x, y), (w, h) = cell(at[c][0] - size[c][0] / 2, at[c][1] - size[c][1] / 2), size[c]
        words = str(locs[c].props.get("name", "")).split()
        w, h = w / step, h / step
        rect = [x, y, x + w, y, x + w, y + h, x, y + h]
        wild = region.rating.upper() == "WILD"
        placed = next((WILD_PLACE[k] for k in words if k in WILD_PLACE), None) if wild else None
        if kind(c) == "Market" or (wild and placed is None and kind(c) == "Natural"):
            placed = ("area", "market" if kind(c) == "Market" else "scrub")
        if wild and kind(c) == "Route":                  # a way along the place's longer side
            line = [x, y + h / 2, x + w, y + h / 2] if w >= h else [x + w / 2, y, x + w / 2, y + h]
            m["roads"].append({"kind": "street", "points": line, "width": round(min(w, h), 1), "label": c, "origin": "tables"})
            continue
        if placed and placed[0] == "water":
            m["water"].append({"kind": placed[1], "points": rect, "origin": "tables"})
            m["overlay"]["labels"].append({"text": c, "x": round(x + w / 2, 1), "y": round(y + h / 2, 1), "kind": "name", "origin": "tables"})
            continue
        if placed:
            m["areas"].append({"kind": placed[1], "points": rect, "label": c, "origin": "tables"})
            continue
        word = next((NAMED[k] for k in NAMED if k in words), None)
        word = "ruin" if wild and kind(c) == "Ruin" else word
        m["buildings"].append({"id": c.replace(".", "-"), "kind": word or BUILDING.get(kind(c), "house"), "shape": "rect",
                               "x": x, "y": y, "w": round(w, 1), "h": round(h, 1),
                               "label": c, "origin": "tables"})
    for v in (n for n in region.files.get("Blocks", []) if n.name == "Void" and n.args and str(n.args[0]) == bid):
        centre = space.point_of(v.props.get("xyz")) or [0.0, 0.0]
        if shape := space.outline_value(v.props.get("outline")):   # open ground: nothing stands on it
            m["areas"].append({"kind": VOID_GROUND, "points": [c for x, y in space.polygon(shape, centre[0], centre[1])
                                                              for c in cell(x, -y)],
                               "label": str(v.props.get("what", "")), "origin": "tables"})
    for b, poly in breaking(code):                        # another region's block standing through this one's ground
        m["areas"].append({"kind": GHOST, "points": [v for x, y in poly for v in cell(x, -y)], "origin": "tables"})
        xs, ys = [x for x, _ in poly], [-y for _, y in poly]
        x, y = cell((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        m["overlay"]["labels"].append({"text": b, "x": x, "y": y, "kind": "name", "origin": "tables"})
    for c in gates:
        x, y = cell(*at[c])
        m["overlay"]["labels"].append({"text": c, "x": x, "y": round(y - 2, 1), "kind": "note", "origin": "tables"})
    compass = list(tables.Schema().setting_enums["Compass"])
    for n in region.files.get("Connections", []):        # a road out of each gate to another region
        a, b = str(n.args[0]) if n.args else "", str(n.props.get("to", ""))
        if a in gates and b.split(".")[0] != code and "bearing" in n.props:
            r = math.radians(compass.index(str(n.props["bearing"])) * 22.5)
            x, y = cell(*at[a])
            run = max(cols, rows)
            far = (min(max(x + math.sin(r) * run, 0), cols), min(max(y - math.cos(r) * run, 0), rows))
            m["roads"].append({"kind": "highway" if str(locs[a].props.get("at", "")) == "way in" else "path",
                               "points": [x, y, round(far[0], 1), round(far[1], 1)], "label": f"to {b}",
                               "origin": "tables"})
    return m, problems


def members_of(region, block: kdl.Node) -> list[str]:
    """The region's blocks a drawn block holds: itself, or each block drawn with it."""
    mine = {m.strip() for m in str(block.props["locations"]).split(",")}
    return [b for b, n in blocks_of(region).items() if mine & {m.strip() for m in str(n.props["locations"]).split(",")}]


def settlement_of(region, bid: str):
    """A block's approved design as its seed laid it (`settlement.Laid`), or None."""
    import settlement
    return settlement.approved(region, bid) if bid in designed(region) else None


PLOT_WATER = ("sea", "lake", "pond", "river", "stream")


def settlement_draft(region, bid: str, laid) -> dict:
    """A design as one seed lays it, drawn before it is accepted."""
    return laid_map(region, {bid: laid})


def laid_map(region, laid: dict) -> dict:
    """The artgen settlement file of one design, or of the blocks drawn on one sheet: each block's ground, wall, streets
    and buildings as its seed laid them, in the frame of the region's way in. Where a design states its own ground
    (`Plot`) that is the ground; else its region's home sheet lies beneath."""
    import settlement
    code, locs = region.code, region.locations()
    every = region.files.get("Design", [])
    blocks = blocks_of(region)
    base = {}
    for b in laid:                                        # each block's centre, east and north of the way in
        at = space.point_of(blocks[b].props.get("xyz")) if b in blocks else None
        base[b] = tuple((at or settlement.place_of(region, every, b) or (0.0, 0.0))[:2])
    put = lambda b, p: (p[0] + base[b][0], -(p[1] + base[b][1]))    # feet east and south of the way in
    plots = [(b, n) for b, s in laid.items() for n in s.st.plots]
    reach = [put(b, p) for b, s in laid.items() for part in (s.st.ground, s.wall, *s.boxes.values(), *s.areas.values()) for p in part]
    reach += [put(b, p) for b, n in plots if "outline" in n.props and str(n.props["kind"]) not in PLOT_WATER + ("beach",) for p in settlement.shape_of(n)]
    across = max(max(v) - min(v) for v in zip(*reach))
    step = next((c for c in TOWN_CELLS if (across + 2 * TOWN_EDGE * TOWN_CELLS[0]) / c <= MAX_TOWN), TOWN_CELLS[-1])
    lo = [math.floor(min(v) / step) * step - TOWN_EDGE * step for v in zip(*reach)]
    hi = [max(v) + TOWN_EDGE * step for v in zip(*reach)]
    cols, rows = (math.ceil((hi[i] - lo[i]) / step) for i in (0, 1))
    cell = lambda p: (round((p[0] - lo[0]) / step, 2), round((p[1] - lo[1]) / step, 2))
    flat = lambda b, pts: [v for p in pts for v in cell(put(b, p))]
    name = code if len(laid) > 1 else next(iter(laid))
    m = {"id": name.replace(".", "-"), "version": 1, "kind": "village", "seed": 1, "cols": cols, "rows": rows,
         "ground": TOWN_GROUND.get(region_ground(code), "grass"), "grid": {"show": True, "size": squares("settlement", step), "sub": False},
         "scale": {"perCell": step, "unit": "ft"}, "numbers": False, "scaleBar": True, "compass": True,
         "furniture": {"place": "outside"}, "roads": [], "water": [], "walls": [], "buildings": [], "areas": [], "trees": [],
         "props": [], "overlay": {"labels": [], "symbols": []}}
    row = sheet_rows(tables.SETTING).get(code)
    sheet = tables.SETTING / f"{row['sheet']}.json" if row else None
    if not plots and sheet and sheet.exists():
        ground = json.loads(sheet.read_text())
        square = square_of(ground)
        m["underlay"] = {"map": os.path.relpath(sheet, region.dir), "scale": step / square, "layers": BARE,
                         "origin": [round(row[k] + lo[i] / square, 4) for i, k in enumerate("xy")]}
    for b, n in plots:
        kind, i = str(n.props["kind"]), f"plot-{len(m['water']) + len(m['areas']) + 1}"
        if kind in ("river", "stream"):
            m["water"].append({"id": i, "kind": kind, "points": flat(b, settlement.points(n.props["line"])), "curve": "smooth",
                               "width": round(float(n.props.get("width", 20)) / step, 1), "origin": "tables"})
        elif kind in PLOT_WATER:
            m["water"].append({"id": i, "kind": kind, "points": flat(b, settlement.shape_of(n)), "curve": "none", "origin": "tables"})
        else:
            m["areas"].append({"id": i, "kind": kind, "points": flat(b, settlement.shape_of(n)), "origin": "tables"})
    for b, poly in breaking(code):                        # another region's block standing through this one's ground
        pts = [(x, -y) for x, y in poly]
        m["areas"].append({"kind": GHOST, "points": [v for p in pts for v in cell(p)], "origin": "tables"})
        mid = tuple((min(v) + max(v)) / 2 for v in zip(*pts))
        m["overlay"]["labels"].append({"text": b, **dict(zip("xy", cell(mid))), "kind": "name", "origin": "tables"})
    for b, s in laid.items():
        said = str(blocks[b].props.get("wall", "")) if b in blocks else "palisade"
        if s.wall:
            towers = next((t for t in ("round", "square") if b in blocks and t in str(blocks[b].props.get("towers", ""))), None)
            kind = next((k for k in WALL if k in said), "curtain")
            m["walls"].append({"id": f"wall-{b[-1]}", "kind": kind, "points": flat(b, s.wall), "closed": True, "origin": "tables",
                               **({"towers": {"shape": towers}} if towers else {}),
                               "gates": [{"at": list(cell(put(b, p))), "kind": "gatehouse" if kind == "curtain" else "gate"} for p in s.gate.values()]})
        for kind, line in s.streets:
            m["roads"].append({"kind": kind, "points": flat(b, line), "curve": "smooth", "origin": "tables"})
        for c, box in s.boxes.items():
            if c not in s.st.size:
                continue
            w, h = (v / step for v in s.st.size[c])
            x, y = cell(put(b, s.at[c]))
            named = next((NAMED[k] for k in NAMED if k in str(locs[c].props.get("name", "")).split()), None)
            wild = region.rating.upper() == "WILD" and str(locs[c].props.get("type")) == "Ruin"
            shape = settlement.SHAPES.get(str(s.st.fill[c].get("shape")), "rect")
            m["buildings"].append({"id": c.replace(".", "-"), "kind": "ruin" if wild else named or BUILDING.get(str(locs[c].props.get("type")), "house"),
                                   "shape": shape, "x": round(x - w / 2, 2), "y": round(y - h / 2, 2), "w": round(w, 1), "h": round(h, 1),
                                   **({"angle": s.angle[c]} if s.angle.get(c) else {}), "label": c, "origin": "tables"})
        for c, poly in s.areas.items():
            m["areas"].append({"kind": "market" if str(locs[c].props.get("type")) == "Market" else "yard", "points": flat(b, poly), "label": c, "origin": "tables"})
        for i, h in enumerate(s.homes, 1):
            x, y = cell(put(b, h["at"]))
            m["buildings"].append({"id": f"home-{b[-1]}{i}", "kind": h["kind"], "shape": "rect", "x": round(x - h["w"] / step / 2, 2), "y": round(y - h["h"] / step / 2, 2),
                                   "w": round(h["w"] / step, 1), "h": round(h["h"] / step, 1), "angle": h["angle"], "number": False, "origin": "tables"})
        for v in (n for n in s.st.lines if n.name == "Void"):   # open ground: nothing stands on it
            m["areas"].append({"kind": VOID_GROUND, "points": flat(b, settlement.shape_of(v)), "label": str(v.props.get("what", "")), "origin": "tables"})
        for c in s.st.gates:
            x, y = cell(put(b, s.at[c]))
            dx, dy = TOWARD[s.st.gates[c]]
            m["overlay"]["labels"].append({"text": c, "x": round(x + 3 * dx, 1), "y": round(y + 3 * dy, 1), "kind": "note", "origin": "tables"})
        for other in (o for o in s.gate if o in laid and b < o and b in laid[o].gate):   # the way from one block's gate to the next's
            m["roads"].append({"kind": "lane", "points": flat(b, [s.gate[other]]) + flat(other, [laid[other].gate[b]]), "origin": "tables"})
    compass = list(tables.Schema().setting_enums["Compass"])
    gates = {c: put(b, s.at[c]) for b, s in laid.items() for c in s.at if str(locs[c].props.get("type")) == "Gate"}
    for n in region.files.get("Connections", []):        # a road out of each gate to another region
        a, b = str(n.args[0]) if n.args else "", str(n.props.get("to", ""))
        if a in gates and b.split(".")[0] != code and "bearing" in n.props:
            r = math.radians(compass.index(str(n.props["bearing"])) * 22.5)
            x, y = cell(gates[a])
            run = min(max(v, 0.0) for v in ((((cols if math.sin(r) > 0 else 0) - x) / math.sin(r)) if abs(math.sin(r)) > 1e-6 else 1e9,
                                            ((y - (0 if math.cos(r) > 0 else rows)) / math.cos(r)) if abs(math.cos(r)) > 1e-6 else 1e9))
            m["roads"].append({"kind": "path", "points": [x, y, round(x + math.sin(r) * run, 1), round(y - math.cos(r) * run, 1)], "label": f"to {b}",
                               "origin": "tables"})
    return m


def cached_view(name: str, m: dict) -> Path:
    """A map file derived for drawing, under .maps-cache/views, written only when it changes."""
    out, text = CACHE / "views" / f"{name}.json", json.dumps(m)
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists() or out.read_text() != text:
        out.write_text(text)
    return out


# -- what a DANGEROUS room holds, drawn where it stands ------------------------------------
# A place in a room is a part of it (`at`), a wall it stands against (`against`), or both: toward that end of the wall.
# Map cells run east in x and south in y.

TOWARD = {"north": (0, -1), "north-east": (1, -1), "east": (1, 0), "south-east": (1, 1),
          "south": (0, 1), "south-west": (-1, 1), "west": (-1, 0), "north-west": (-1, -1)}
SIDE_WORD = {"n": "north", "e": "east", "s": "south", "w": "west"}
CURVED = ("circle", "cave")     # a room with no straight walls, so no wall ends
CLEAR = 1.6                     # cells between two symbols, or a symbol and a stair or door
INSET = 1.0                     # cells from a wall to a symbol against it
LABEL_ROOM = 6                  # cells: a room no wider keeps its centre for its code


def place_said(at: str | None, against: str | None, shape: str = "rect") -> str:
    """A stated place in a room, as the referee reads it out."""
    if against and at:
        return f"against the {at} end of the {against} wall"
    if against:
        return f"in the {against} corner" if "-" in against and shape == "rect" else f"against the {against} wall"
    return "in the centre of the room" if at == "centre" else f"in the {at} part of the room"


def place_fault(at: str | None, against: str | None, shape: str = "rect") -> str | None:
    """Why a stated place has no single spelling, or None: with `against`, `at` is a point along that wall, and a
    corner or a curved room has no ends."""
    if not (at and against):
        return None
    if "-" in against or shape in CURVED:
        what = "corner" if "-" in against and shape == "rect" else "wall"
        return f"the {against} {what} of {'an' if shape[0] in 'aeiou' else 'a'} {shape} room has no ends: state `against` alone"
    ends = ("west", "east") if against in ("north", "south") else ("north", "south")
    return None if at in ends else f"the {against} wall's ends are {' and '.join(ends)}"


def wall_said(shape: str, box: dict, point, side: str | None = None, verb: str = "in") -> str:
    """Where a door or stair stands on its room's wall: a side of the room's box, and the end of it where it stands
    in an outer third of a wall at least 30 feet long; on a wall off the box, its compass point from the centre."""
    x, y = point
    near = {"w": abs(x - box["x"]), "e": abs(x - box["x"] - box["w"]), "n": abs(y - box["y"]), "s": abs(y - box["y"] - box["h"])}
    side = side or next((s for s, d in near.items() if d < 0.3), None)
    if side is None or shape in CURVED:
        cx, cy = box["x"] + box["w"] / 2, box["y"] + box["h"] / 2
        word = space.compass()[round(math.degrees(math.atan2(x - cx, cy - y)) % 360 / 45) * 2 % 16]
        return f"{verb} the {word} wall"
    along, length, start = (x, box["w"], box["x"]) if side in "ns" else (y, box["h"], box["y"])
    ends = ("west", "east") if side in "ns" else ("north", "south")
    t = (along - start) / length if length else 0.5
    end = ends[0] if t < 1 / 3 else ends[1] if t > 2 / 3 else None
    wall = f"the {SIDE_WORD[side]} wall"
    return f"{verb} the {end} end of {wall}" if end and length >= 6 else f"{verb} {wall}"


def spot(room: dict, at: str | None, against: str | None) -> tuple[float, float]:
    """A stated place as a point in a room drawn on a map file, kept on its floor."""
    x0, y0, w, h = room["x"], room["y"], room["w"], room["h"]
    cx, cy = x0 + w / 2, y0 + h / 2
    if against:
        dx, dy = TOWARD[against]
        if room["shape"] in CURVED or (room["shape"] != "rect" and dx and dy):
            k = math.hypot(dx, dy)
            px, py = cx + dx / k * (w / 2 - INSET), cy + dy / k * (h / 2 - INSET)
        else:
            inset_x, inset_y = min(INSET, w / 2), min(INSET, h / 2)
            px = cx + dx * (w / 2 - inset_x) if dx else cx
            py = cy + dy * (h / 2 - inset_y) if dy else cy
            if at:
                ax, ay = TOWARD[at]
                px, py = px + ax * w * 0.3, py + ay * h * 0.3
    elif at and at != "centre":
        dx, dy = TOWARD[at]
        inset = 0.34 if room["shape"] == "rect" else 0.30
        px, py = cx + dx * w * inset, cy + dy * h * inset
    else:
        px, py = cx, cy
    if w <= 2 or h <= 2:                                  # a room one passage wide: along its middle
        px, py = (cx, py) if w <= 2 else (px, cy)
    if pts := room.get("points"):
        poly = list(zip(pts[::2], pts[1::2]))
        for _ in range(10):                              # drawn back toward the centre until on the floor
            if space.inside((px, py), poly, 0.8):
                break
            px, py = px + (cx - px) * 0.25, py + (cy - py) * 0.25
    return round(px, 2), round(py, 2)


def held(region) -> dict[str, list[kdl.Node]]:
    """Each location's Mysteries, Hazards and Rewards, as its tables give them."""
    out: dict[str, list[kdl.Node]] = {}
    for n in region.files.get("Challenges", []) + region.files.get("Rewards", []):
        if n.args and n.name in ("Mystery", "Hazard", "Reward"):
            out.setdefault(str(n.args[0]), []).append(n)
    return out


def mark_of(n: kdl.Node, layout: str = "") -> str | None:
    """The symbol of a Mystery, Hazard or Reward. A Mystery whose type its room's Dressing never names is drawn as
    the first thing that Dressing does name which has a mark: a Throne mystery on a bier is a bier."""
    if n.name == "Mystery":
        kind = str(n.props.get("type"))
        named = [(layout.find(w), v) for w, v in LAYOUT_MARK.items() if w in layout]
        return MYSTERY_MARK.get(kind) if kind.lower() in layout or not named else min(named)[1]
    if n.name == "Hazard":
        return HAZARD_MARK.get(str(n.props.get("type")))
    words = str(n.props.get("container", "")).lower()
    return next((v for k, v in CONTAINER_MARK.items() if k in words), "chest")


def furnish(region, m: dict) -> None:
    """A DANGEROUS block's map with what its rooms hold: a trap at the door of each way holding a Hazard, then each
    Mystery, Hazard and Reward as the symbol its type names - where its `at` and `against` say, else a Mystery nearest
    the centre, a Hazard by the nearest door and a Reward farthest from every door, each clear of the rest and of a
    small room's code - and the legend. A room with no place left for one draws none."""
    import dungeon
    f = dungeon.engine("facts", m)
    rooms = {r["label"]: r for r in m["rooms"]}
    rid = {r["id"]: r["label"] for r in m["rooms"]}
    doors: dict[str, list] = {c: [] for c in rooms}
    taken: dict[str, list] = {c: [] for c in rooms}
    door_to: dict[tuple[str, str], tuple[float, float]] = {}
    for r in f.get("rooms", []):
        for d in r.get("doors", []):
            doors[r["label"]].append(tuple(d["at"]))
            if d.get("to") in rid:
                door_to.setdefault((r["label"], rid[d["to"]]), tuple(d["at"]))
        for e in r.get("exits") or []:
            taken[r["label"]].append(tuple(e["at"]))
            if (far := re.search(r"to (\S+)", e.get("text", ""))):
                door_to.setdefault((r["label"], far[1]), tuple(e["at"]))
    for x in m.get("connections", []):
        a, b = rid.get(x["a"]), rid.get(x["b"])
        if a and b:
            doors[a].append(tuple(x["at"]))
            doors[b].append(tuple(x["at"]))
            door_to.setdefault((a, b), tuple(x["at"]))
            door_to.setdefault((b, a), tuple(x["at"]))
    symbols = m["overlay"]["symbols"]
    for n in region.files.get("Connections", []):          # a trap on a way: inside its room, by its door
        a, b = (str(n.args[0]), str(n.props.get("to"))) if n.args else ("", "")
        if a in rooms and (door := door_to.get((a, b))) and any(k.name == "Hazard" for k in n.children):
            r = rooms[a]
            cx, cy = r["x"] + r["w"] / 2, r["y"] + r["h"] / 2
            k = math.dist(door, (cx, cy)) or 1
            p = (round(door[0] + (cx - door[0]) / k * CLEAR, 2), round(door[1] + (cy - door[1]) / k * CLEAR, 2))
            symbols.append({"kind": "trap", "x": p[0], "y": p[1], "origin": "tables"})
            taken[a].append(p)
    layouts = {str(d.args[0]): f'{d.props.get("obvious", "")} {d.props.get("layout", "")}'.lower()
               for d in region.files.get("Dressing", []) if d.args}
    for code, items in held(region).items():
        r = rooms.get(code)
        if r is None:
            continue
        if min(r["w"], r["h"]) <= LABEL_ROOM:              # a small room's centre is its code's
            taken[code].append((r["x"] + r["w"] / 2, r["y"] + r["h"] / 2))
        stated = [n for n in items if "at" in n.props or "against" in n.props]
        ruled = sorted((n for n in items if n not in stated), key=lambda n: ("Mystery", "Hazard", "Reward").index(n.name))
        for n in stated:
            if kind := mark_of(n, layouts.get(code, "")):
                p = spot(r, n.props.get("at"), n.props.get("against"))
                symbols.append({"kind": kind, "x": p[0], "y": p[1], "origin": "tables"})
                taken[code].append(p)
        slots = [spot(r, at, None) for at in ["centre", *TOWARD]]
        near = lambda p: min((math.dist(p, d) for d in doors[code]), default=0)
        for n in ruled:
            kind = mark_of(n, layouts.get(code, ""))
            free = [p for p in dict.fromkeys(slots) if all(math.dist(p, q) >= CLEAR for q in taken[code] + doors[code])]
            if not kind or not free:
                continue
            if n.name == "Mystery":
                p = min(free, key=lambda p: math.dist(p, slots[0]))
            elif n.name == "Hazard":
                p = min(free, key=lambda p: (near(p), p == slots[0]))
            else:
                p = max([q for q in free if q != slots[0]] or free, key=near)
            symbols.append({"kind": kind, "x": p[0], "y": p[1], "origin": "tables"})
            taken[code].append(p)
    m["legend"] = True


@functools.cache
def world_for(setting: Path) -> tables.Setting:
    gazetteer = sc.parse_regions_gazetteer()
    return tables.Setting({c: g["rating"] for c, g in gazetteer.items()})



@functools.cache
def built(code: str, bid: str, setting: Path = tables.SETTING) -> tuple[Path | None, tuple[str, ...]]:
    """A block's map file, built from its tables as `setting/region/[Code]/[Block].json`, which
    git ignores, and written only when it changes; and what the tables leave it unable to
    draw. The file is None where nothing can be drawn."""
    region = world_for(setting).regions[code]
    m, problems = block_file(region, drawn_blocks(region)[bid])
    if m is None:
        return None, tuple(problems)
    target, text = region.dir / f"{bid}.json", json.dumps(m, indent=1)
    if not target.exists() or target.read_text() != text:
        target.write_text(text)
    return target, tuple(problems)


def clutter(m: dict) -> list[str]:
    """What a block's map file draws twice or lays over its ground: a number badge beside a
    code, or scale, compass and title standing on the map."""
    out = []
    if (m.get("furniture") or {}).get("place") != "outside":
        out.append("the scale and compass stand on the map, not outside it")
    if m.get("numbers") is not False or any(r.get("number") not in (None, False) for r in m.get("rooms", []) + m.get("buildings", [])):
        out.append("a number badge sits beside the code that labels it")
    return out


def write_blocks(world, only: str | None = None) -> list[str]:
    """Each drawn block's map file. Returns what cannot be drawn."""
    import dungeon
    out = []
    for code, region in world.regions.items():
        if only and code != only:
            continue
        engine = ENGINE.get(region.rating.upper())
        for bid, block in drawn_blocks(region).items():
            target, problems = built(code, bid)
            out += [f"{bid}: {p}" for p in problems]
            if target is None:
                continue
            out += [f"{bid}: {d}" for d in clutter(json.loads(target.read_text()))]
            done = artgen(engine, "check", "--file", target, "--json")
            for e in json.loads(done.stdout).get("errors", []) if done.stdout.startswith("{") else []:
                out.append(f"{bid}: {e['path']}: {e['message']}")
            if engine == "dungeon":
                out += [f"{bid}: {d}" for level, d in dungeon.defects(region, block, json.loads(target.read_text())) if level == "error"]
                with tempfile.TemporaryDirectory() as tmp:
                    shown = artgen("dungeon", "render", "--file", fitted(target, BLOCK_FIT, tmp), "--format", "svg", "--fit", BLOCK_FIT,
                                   "--json", "--out", tmp)
                    for left in json.loads(shown.stdout).get("unplaced", []) if shown.stdout.startswith("{") else []:
                        out.append(f"{bid}: the note {left['text']!r} found no room on the page")
    return out


# -- renders --------------------------------------------------------------------

SITE_FIT = "720x560px"
BLOCK_FIT = "880x680px"         # a block's map on the site: the page's width, room for its codes and its legend
PDF_FIT = "110x150mm"


def own_ids(svg: str, prefix: str) -> str:
    """The svg with its ids made its own, so several can share one page."""
    ids = set(re.findall(r'\bid="([^"]+)"', svg))
    for i in ids:
        svg = svg.replace(f'id="{i}"', f'id="{prefix}-{i}"').replace(f"url(#{i})", f"url(#{prefix}-{i})") \
                 .replace(f'href="#{i}"', f'href="#{prefix}-{i}"')
    return svg


CACHE = Path(__file__).resolve().parent.parent / ".maps-cache"


def furniture_outside(svg: str) -> str:
    """A terrain map with its legend, scale bar and compass in a band under it. The map engine
    draws them over the ground and has no setting to put them elsewhere, as the dungeon and
    settlement engines do."""
    vb = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([-\d.]+) ([-\d.]+)"', svg)
    if not vb:
        return svg
    x0, y0, w, h = map(float, vb.groups())
    found = []                                              # (name, start, end) of each top-level furniture group
    for name in ("legend", "scale", "compass"):
        if not (m := re.search(rf'<g id="{name}"[ >]', svg)):
            continue
        depth, at = 0, m.start()
        for t in re.finditer(r"<g[ >]|</g>", svg[at:]):
            depth += 1 if t.group().startswith("<g") else -1
            if not depth:
                found.append((name, at, at + t.end()))
                break
    if not found:
        return svg
    box = {}                                                # name -> (left, top, width, height)
    for name, a, b in found:
        part = svg[a:b]
        if name == "compass":
            c = re.search(r'<circle cx="([-\d.]+)" cy="([-\d.]+)" r="([-\d.]+)"', part)
            n = re.search(r'<text x="[-\d.]+" y="([-\d.]+)" font-size="([-\d.]+)"', part)
            cx, cy, r = map(float, c.groups())
            top = float(n.group(1)) - float(n.group(2))
            box[name] = (cx - r, top, 2 * r, cy + r - top)
        else:
            r = re.search(r'<rect x="([-\d.]+)" y="([-\d.]+)" width="([-\d.]+)" height="([-\d.]+)"', part)
            box[name] = tuple(map(float, r.groups()))
    pad = box["scale"][0] - x0 if "scale" in box else 12 * w / 560
    row = [b for n, b in box.items() if n != "legend"]
    beside = sum(b[2] + pad for b in box.values()) + pad <= w      # else the legend goes under the others, no wider than the map
    lw, lh = box["legend"][2:] if "legend" in box else (0, 0)
    size = 1 if beside else min(1, (w - 2 * pad) / lw)
    first = max((b[3] for b in row), default=0)
    band = max(first, lh) + 2 * pad if beside else first + lh * size + 3 * pad
    paper = re.search(r'<rect [^>]*fill="(#[0-9a-f]+)"', svg[found[0][1]:]).group(1)
    left = {"scale": x0 + pad, "legend": x0 + w - pad - lw * size}
    if "compass" in box:
        free = [left["scale"] + box["scale"][2] if "scale" in box else x0 + pad, left["legend"] if "legend" in box and beside else x0 + w - pad]
        left["compass"] = (free[0] + free[1] - box["compass"][2]) / 2

    def move(n: str) -> str:
        k = size if n == "legend" else 1
        top = y0 + h + pad + (first + pad if n == "legend" and not beside else 0)
        return f"translate({left[n] - box[n][0] * k:.1f} {top - box[n][1] * k:.1f})" + (f" scale({k:.3f})" if k != 1 else "")

    moved = "".join(f'<g transform="{move(n)}">{svg[a:b]}</g>' for n, a, b in found)
    for _, a, b in sorted(found, reverse=True, key=lambda f: f[1]):
        svg = svg[:a] + svg[b:]
    ink = re.search(r'stroke="(#[0-9a-f]+)"', moved).group(1)
    strip = (f'<rect x="{x0}" y="{y0 + h}" width="{w}" height="{band:.1f}" fill="{paper}"/>'
             f'<path d="M{x0} {y0 + h}h{w}" stroke="{ink}" stroke-width="1.5"/>')
    svg = svg.replace("</svg>", strip + moved + "</svg>")
    svg = svg.replace(vb.group(0), f'viewBox="{x0:g} {y0:g} {w:g} {h + band:.1f}"', 1)
    return re.sub(r'(<svg [^>]*?\bheight=")([\d.]+)', lambda m: f"{m.group(1)}{float(m.group(2)) * (h + band) / h:.1f}", svg, 1)


def render(kind: str, file: Path, fit: str, *extra, label: str = "") -> str | None:
    """One render as SVG. A render takes seconds, so it is kept under .maps-cache, keyed by
    the map file, the map drawn under it, the engine and the arguments."""
    under = json.loads(file.read_text()).get("underlay")
    key = hashlib.sha256("\0".join([file.read_text(), (file.parent / under["map"]).read_text() if under else "",
                                    BUILD, kind, str(theme(kind)),
                                    fit, *map(str, extra)]).encode()).hexdigest()
    kept = CACHE / f"{key}.svg"
    if kept.exists():
        svg = kept.read_text()
    else:
        svg = render_fresh(kind, file, fit, *extra)
        if svg is None:
            return None
        CACHE.mkdir(exist_ok=True)
        kept.write_text(svg)
    m = json.loads(file.read_text())
    if (size := m["grid"].get("size", 1)) != 1:             # artgen's scale names a cell's ground for a square or hex of any size
        svg = re.sub(r"1 (hex|square) = [\d.]+", lambda s: f"1 {s[1]} = {size * m['scale']['perCell']:g}", svg)
    if kind == "map":
        svg = furniture_outside(svg)
    name = re.sub(r"[^\w-]", "-", label or file.stem)
    svg = own_ids(svg, name)
    if label:
        svg = svg.replace("<svg ", f'<svg role="img" aria-label="{label}" ', 1)
    return svg


def look(kind: str) -> dict[str, str]:
    """What Maps.md's `look` line says of how every map of a kind is drawn - dungeon,
    settlement or terrain - and nothing for a key it leaves out."""
    return tables.Maps(tables.maps_file()).looks.get(kind, {})


def squares(kind: str, cell: float) -> float:
    """How many cells, each `cell` feet, a grid square of a map of a kind is across: Maps.md's `scale` line. A region's
    is its sheet's own square where the line says so."""
    said = tables.Maps(tables.maps_file()).scale[kind]
    n = 1.0 if said == "sheet" else round(feet(said) / cell, 6)
    return int(n) if n == int(n) else n


def square_of(m: dict) -> float:
    """What a map file's cell covers, in feet."""
    return feet(f"{m['scale']['perCell']} {dict((v, k) for k, v in UNIT.items())[m['scale']['unit']]}")


def show(key: str) -> str:
    """What Maps.md's `show` line says of the maps the site and PDF hold, or its default."""
    return tables.Maps(tables.maps_file()).show[key]


def theme(kind: str) -> str | None:
    """The theme a sheet (kind `map`) or settlement is drawn in, None for a dungeon."""
    return look({"map": "terrain", "settlement": "settlement"}[kind]).get("theme", "color") if kind in ("map", "settlement") else None


JUNGLE = {"forest": "jungle", "forest-mixed": "jungle", "forest-heavy": "jungle-heavy", "forest-mixed-heavy": "jungle-heavy",
          "forested-hills": "jungle-hills", "evergreen-hills": "jungle-hills", "evergreen-mountain": "jungle-mountain"}   # a wooded hex's icon, and its jungle one


def hexed(file: Path) -> Path:
    """A sheet as the site and PDF draw it: in hexes, where Maps.md's terrain look states what one covers in the sheet's own
    unit, each with the icon artgen fits to its ground, and jungle for forest where the look says so: artgen has no jungle ground."""
    said, m = look("terrain"), json.loads(file.read_text())
    size, _, unit = said.get("hexes", "no").partition(" ")
    if UNIT.get(unit) != m["scale"]["unit"]:
        return file
    m["grid"] = {"type": "hex", "size": float(size) / m["scale"]["perCell"], "coords": False}
    m["hexes"] = {"on": True}
    if said.get("woods") == "jungle":
        plain = cached_view(f"{file.stem}-hexes", m)
        m["hexes"]["set"] = {h["hex"]: JUNGLE[h["tile"]] for h in json.loads(read_only(plain, "map", "hexes").stdout)["hexes"] if h["tile"] in JUNGLE}
    return cached_view(f"{file.stem}-hexed", m)


def region_drawn(file: Path) -> Path:
    """A sheet as a region's own map draws it: as `hexed` does, unless the look keeps those maps smooth, on squares of
    Maps.md's region scale."""
    if look("terrain").get("wild") != "smooth" and (drawn := hexed(file)) != file:
        return drawn
    m = json.loads(file.read_text())
    if (size := squares("region", square_of(m))) == m["grid"]["size"]:
        return file
    m["grid"]["size"] = size
    return cached_view(f"{file.stem}-squares", m)


def fitted(file: Path, fit: str, tmp: str) -> Path:
    """A dungeon file with its band of scale and legend on the side that leaves its map largest in the fit box:
    beside a map narrower than the box, below one wider."""
    m = json.loads(file.read_text())
    if (m.get("furniture") or {}).get("place") != "outside" or "cols" not in m:
        return file
    w, h = (float(v) for v in re.findall(r"[\d.]+", fit)[:2])
    m["furniture"]["side"] = "right" if m["cols"] / m["rows"] < w / h else "bottom"
    (out := Path(tmp) / "fitted" / file.name).parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(m))
    return out


def render_fresh(kind: str, file: Path, fit: str, *extra) -> str | None:
    with tempfile.TemporaryDirectory() as tmp:
        file = fitted(file, fit, tmp) if kind == "dungeon" else file
        args = [kind, "render", "--file", file, "--format", "svg", *(("--fit", fit) if fit else ()), "--out", tmp, *extra]
        if t := theme(kind):
            args += ["--theme", t]
        if artgen(*args).returncode:
            return None
        svgs = sorted(Path(tmp).glob("*.svg"))
        if not svgs:
            return None
        return svgs[0].read_text()


def sheet_rows(setting: Path = tables.SETTING) -> dict[str, dict]:
    """Per region on a sheet, its home row of Sheets.md - the finest sheet listing it - with its
    way in there and the radius of its Region's outline, in squares, and a poly outline's corners on the sheet."""
    path = setting / "Sheets.md"
    if not path.exists():
        return {}
    squares = {n: Sheet(n, node).square for n, node in tables.Brief(tables.Schema()).sheets.items()}
    outline = {str(n.args[0]): space.outline_value(n.props.get("outline")) for n in tables.gazetteer() if n.args}
    out = {}
    for d in sc.read_tables(path)[0].dicts():
        code, sheet = d["Region"], d["Sheet"]
        shape = outline.get(code)
        if sheet not in squares or not shape or shape[0] not in ("circle", "poly"):
            continue
        if code not in out or squares[sheet] < squares[out[code]["sheet"]]:
            x, y, sq = *(float(v) for v in d["Way in"].split(",")), squares[sheet]
            if shape[0] == "circle":
                out[code] = {"sheet": sheet, "x": x, "y": y, "radius": round(shape[1] / sq)}
            else:
                out[code] = {"sheet": sheet, "x": x, "y": y, "radius": math.ceil(max(math.hypot(*q) for q in shape[1]) / sq),
                             "area": [(x + e / sq, y - n / sq) for e, n in shape[1]]}
    return out


def view(name: str, setting: Path, region: str | None = None) -> tuple[Path, dict] | None:
    """A sheet as it is shown, under .maps-cache: whole, its regions alone - each by its code and name at its heart, and
    each way into a DANGEROUS region by that region's code - or, where Maps.md shows sheets=locations, every mark; or one region's locations alone, each by its key.
    Returns the file, the areas, by region, whose borders it draws, and the lines of the walls it draws."""
    file = setting / f"{name}.json"
    if not file.exists():
        return None
    m, rows = json.loads(file.read_text()), {c: r for c, r in sheet_rows(setting).items() if r["sheet"] == name and "area" in r}
    names = {str(n.args[0]): str(n.props.get("name", "")) for n in tables.gazetteer() if n.args}
    labels, symbols = m["overlay"]["labels"], m["overlay"]["symbols"]
    keyed = {(round(lb["x"] - KEY_GAP, 1), lb["y"]): lb["text"].split() for lb in labels if lb.get("kind") == "place"}
    marks, walls = {k[0]: xy for xy, k in keyed.items()}, []
    if region is None and show("sheets") == "locations":
        areas = rows
    elif region is None:
        doors = [(s, keyed[(s["x"], s["y"])][1:]) for s in symbols if s["kind"] == "cave-mouth" and (s["x"], s["y"]) in keyed]
        m["overlay"] = {"symbols": [s for s, _ in doors],
                        "labels": [{"text": " ".join(codes), "x": round(s["x"] + KEY_GAP, 1), "y": s["y"], "kind": "place"} for s, codes in doors]
                        + [lb for c, r in rows.items() for x, y in [heart(r["area"])]
                           for lb in ({"text": c, "x": x, "y": y, "kind": "region"}, {"text": names.get(c, ""), "x": x, "y": y + 0.8, "kind": "place"})]}
        areas = rows
    if region is None:
        brief = tables.Brief(tables.Schema())
        for c, r in rows.items():               # each wall, through its locations and on to its region's edge
            for n in (n for n in brief.regions[c].children if n.name == "wall" and n.args):
                if len(line := [at for k in str(n.args[0]).split() if (at := marks.get(k))]) >= 2:
                    walls.append([edge(r["area"], line[0], line[1]), *line, edge(r["area"], line[-1], line[-2])])
    if region is not None:
        own = lambda k: k[0].split(".")[0] == region
        m["overlay"] = {"labels": [lb for lb in labels if lb.get("kind") == "place" and own(lb["text"].split())],
                        "symbols": [s for s in symbols if own(keyed.get((s["x"], s["y"]), ["-"]))]}
        areas = {region: rows[region]} if region in rows else {}
    return cached_view(f"{name}-{region or 'regions'}", m), areas, walls


def within(poly: list[tuple[float, float]], x: float, y: float) -> bool:
    """Whether a point lies inside a polygon."""
    edges = zip(poly, poly[1:] + poly[:1])
    return bool(sum((y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1) for (x1, y1), (x2, y2) in edges) % 2)


def heart(poly: list[tuple[float, float]]) -> tuple[float, float]:
    """The point inside a polygon farthest from its edges, to a quarter square: where its name is written."""
    edges = list(zip(poly, poly[1:] + poly[:1]))

    def clear(x, y):
        out = math.inf
        for (ax, ay), (bx, by) in edges:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / ((dx * dx + dy * dy) or 1)))
            out = min(out, math.hypot(x - ax - t * dx, y - ay - t * dy))
        return out

    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    inner = [(i / 4, j / 4) for i in range(math.floor(min(xs) * 4), math.ceil(max(xs) * 4) + 1)
             for j in range(math.floor(min(ys) * 4), math.ceil(max(ys) * 4) + 1) if within(poly, i / 4, j / 4)]
    return max(inner, key=lambda p: clear(*p)) if inner else (sum(xs) / len(xs), sum(ys) / len(ys))


def edge(area: list[tuple[float, float]], a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float]:
    """Where a line from b through a, carried on past a, leaves an area: the end of a wall."""
    d = math.dist(a, b) or 1
    ux, uy, t = (a[0] - b[0]) / d, (a[1] - b[1]) / d, 0.0
    while within(area, a[0] + ux * (t + 0.1), a[1] + uy * (t + 0.1)) and t < 50:
        t += 0.1
    return round(a[0] + ux * t, 2), round(a[1] + uy * t, 2)


def with_borders(svg: str, areas: dict, across: float, walls: list = ()) -> str:
    """A terrain map's SVG with each region's border and each wall drawn under its symbols, if it has any, `across` squares wide in
    the render."""
    vb = re.search(r'viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ', svg)
    at = re.search(r'<g id="[^"]*symbols"', svg)
    if not areas or not vb:
        return svg
    k = float(vb.group(1)) / across
    ink = m.group(1) if (m := re.search(r'<g id="labels">.*?fill="(#[0-9a-f]+)">', svg)) else "#3b2a1a"   # the labels' ink
    paths = "".join(f'<path d="M{"L".join(f"{x * k:.1f} {y * k:.1f}" for x, y in r["area"])}Z"/>' for r in areas.values())
    group = (f'<g id="borders" fill="none" stroke="{ink}" stroke-width="{max(1.2, k / 8):.1f}" stroke-dasharray="{k / 2:.1f} {k / 4:.1f}" '
             f'stroke-linejoin="round" stroke-opacity="0.8">{paths}</g>')
    group += "".join(f'<polyline points="{" ".join(f"{x * k:.1f},{y * k:.1f}" for x, y in line)}" fill="none" '
                     f'stroke="{ink}" stroke-width="{max(2.5, k / 4):.1f}" stroke-linejoin="round" stroke-linecap="round"/>' for line in walls)
    i = at.start() if at else svg.rindex("</svg>")
    return svg[:i] + group + svg[i:]


def shown_sheets(setting: Path = tables.SETTING) -> list[Path]:
    """The sheets the site and PDF show whole."""
    return [] if show("sheets") == "none" else sorted(setting.glob("*.json"))


def shown_wild(region) -> bool:
    """Whether a region has a map of its own cut from its sheet."""
    return region.rating.upper() == "WILD" and show("wild") == "yes"


def section_svg(setting: Path = tables.SETTING) -> str | None:
    """The setting from the side (`space.section`), where Maps.md shows its elevation."""
    if show("elevation") == "no":
        return None
    world = world_for(setting)
    return space.section(space.Space(world, tables.Brief(world.schema))) or None


def sheet_svg(name: str, fit: str = SITE_FIT, setting: Path = tables.SETTING) -> str | None:
    """A sheet whole, showing its regions alone."""
    if not (v := view(name, setting)):
        return None
    svg = render("map", hexed(v[0]), fit, label=f"Sheet {name}")
    return svg and with_borders(svg, v[1], json.loads(v[0].read_text())["cols"], v[2])


def region_window(code: str, setting: Path = tables.SETTING) -> tuple[Path, dict, tuple[int, int, int, int]] | None:
    """A region's stretch of its home sheet, its area and a square round it: the sheet's file with that region's locations
    alone keyed, the area whose border is drawn, and the window's corner and size in the sheet's squares. It opens on a line of the grid its map is drawn on."""
    row = sheet_rows(setting).get(code)
    if not row or "area" not in row or not (v := view(row["sheet"], setting, code)):
        return None
    m = json.loads(v[0].read_text())
    xs, ys = [p[0] for p in row["area"]], [p[1] for p in row["area"]]
    step = max(1, squares("region", square_of(m)))
    x0, y0 = (max(0, math.floor((math.floor(min(v)) - 1) / step) * step) for v in (xs, ys))
    x1, y1 = min(m["cols"], math.ceil(max(xs)) + 1), min(m["rows"], math.ceil(max(ys)) + 1)
    return v[0], v[1], (x0, y0, x1 - x0, y1 - y0)


def region_svg(code: str, fit: str = SITE_FIT, setting: Path = tables.SETTING) -> str | None:
    """A region's map: its home sheet cropped to its area and a square round it, with its locations keyed."""
    if not (cut := region_window(code, setting)):
        return None
    file, areas, (x, y, w, h) = cut
    svg = render("map", region_drawn(file), fit, "--crop", f"{x},{y},{w},{h}", label=f"Map of region {code}")
    return svg and with_borders(svg, areas, w)


def block_svg(code: str, bid: str, fit: str = BLOCK_FIT, setting: Path = tables.SETTING) -> str | None:
    file = built(code, bid, setting)[0]
    engine = ENGINE.get(world_for(setting).regions[code].rating.upper(), "dungeon")
    return render(engine, file, fit, label=f"Map of {bid}") if file else None


def cut_svg(loc: str, world, fit: str = SITE_FIT, setting: Path = tables.SETTING) -> str | None:
    """A location's cut: its room and doors from its block's map, or the stretch of its home
    sheet round its mark."""
    code = loc.split(".")[0]
    region = world.regions.get(code)
    if region is None:
        return None
    for bid, block in drawn_blocks(region).items():
        if loc in [m.strip() for m in str(block.props["locations"]).split(",")]:
            if file := built(code, bid, setting)[0]:          # the room and its parts, labelled with its code and a letter
                parts = [r["label"] for r in json.loads(file.read_text()).get("rooms", [])
                         if re.fullmatch(re.escape(loc) + "[a-z]", str(r.get("label", "")))]
                return render("dungeon", file, fit, *[a for x in [loc] + parts for a in ("--room", x)], "--margin", "2",
                              label=f"Map of {loc}")
    row = sheet_rows(setting).get(code)
    node = region.locations().get(loc)
    if not row or node is None or (o := space.offset(region, node)) is None:
        return None
    file = setting / f"{row['sheet']}.json"
    sheet = json.loads(file.read_text())
    cell = square_of(sheet)
    px, py = row["x"] + o[0] / cell, row["y"] - o[1] / cell
    if not (0 <= px < sheet["cols"] and 0 <= py < sheet["rows"]):
        return None
    x0, y0 = max(0, min(math.floor(px - 8), sheet["cols"] - 16)), max(0, min(math.floor(py - 8), sheet["rows"] - 16))
    return render("map", region_drawn(file), fit, "--crop", f"{x0},{y0},16,16", label=f"Map of {loc}")



def draw(brief_path: Path, setting: Path, out: Path | None, fit: str | None) -> int:
    world = world_for(setting)
    problems = write_blocks(world)
    if out:
        out.mkdir(parents=True, exist_ok=True)
        put = lambda name, svg: svg and (out / name).write_text(svg)
        for f in shown_sheets(setting):
            put(f"{f.stem}.svg", sheet_svg(f.stem, fit or SITE_FIT, setting))
        for code, region in world.regions.items():
            if shown_wild(region):
                put(f"{code}.svg", region_svg(code, fit or BLOCK_FIT, setting))
            for bid in drawn_blocks(region):
                put(f"{bid}.svg", block_svg(code, bid, fit or BLOCK_FIT, setting))
        put("section.svg", section_svg(setting))
    for p in problems:
        print(f"UNDRAWN: {p}")
    return 1 if problems else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["place", "ground", "draw"])
    ap.add_argument("--brief", type=Path, default=tables.BRIEF)
    ap.add_argument("--setting", type=Path, default=tables.SETTING)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--fit", help=f"default {SITE_FIT} a sheet, {BLOCK_FIT} a block")
    ap.add_argument("--reseed", action="store_true", help="place: draw every sheet afresh, its way ins and seed solved again")
    a = ap.parse_args()
    if a.command == "draw":
        return draw(a.brief, a.setting, a.out, a.fit)
    if a.command == "place":
        return place(a.brief, a.setting, a.reseed)
    return ground(a.brief, a.setting)


if __name__ == "__main__":
    sys.exit(main())
