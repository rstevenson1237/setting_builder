#!/usr/bin/env python3
"""The setting from the side, drawn from its finished maps: each map set beside, over or under the one a way joins it to.

  python3 tools/section.py --out FILE [--along x|y] [--heights N]

A way joins two maps where each leaves it, at the climb and the distance its Connection says. Rooms are drawn from floor to roof,
at their Dressing's height or the region's Conditions', and open country and settlements as marks at their places' heights."""
from __future__ import annotations

import argparse
import math
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mapfile                  # noqa: E402
import maps                     # noqa: E402
import tables                   # noqa: E402

WIDTH = 1400                    # pixels across
EDGE = (150, 40, 40, 70)        # pixels left of, above, right of and below the drawing
DEPTH_STEP = 50                 # feet between the depth marks


class Level:
    """A finished map and where it lies: feet east and north of the first one's corner, and up from its ground."""

    def __init__(self, m: dict):
        self.m, self.per, self.at = m, mapfile.square(m), None
        self.places = {p["code"]: p for p in m["places"]}

    def leaves(self, code: str, to: str) -> tuple[float, float, float]:
        """Where a way leaves this map, from its corner: at the edge or the stair it draws, else from the middle of the place."""
        on = next((e["at"] for e in self.m["exits"] if e["from"] in (code, "") and {to, to.split(".")[0]} & set(e["to"].split())), self.places[code]["at"])
        return on[0] * self.per, -on[1] * self.per, float(self.places[code].get("high", 0))

    def spread(self, code: str, axis: int) -> tuple[float, float]:
        """A place's two edges on an axis, in the setting."""
        p = self.places[code]
        box = p.get("box") or [*p["at"], *p["at"]]
        a, b = (self.at[axis] + v * self.per * (-1 if axis else 1) for v in (box[axis], box[axis + 2]))
        return min(a, b), max(a, b)

    def stand(self, code: str) -> tuple[float, float, float]:
        """Where a place stands in the setting."""
        p = self.places[code]
        return self.at[0] + p["at"][0] * self.per, self.at[1] - p["at"][1] * self.per, self.at[2] + float(p.get("high", 0))


def joins(world) -> list[tuple[str, str, float, float, float]]:
    """Each way between two places, once: its ends, and how far east, north and up the far one lies. Those that climb come first,
    as they alone say how high one map stands over another."""
    out, points = {}, list(world.schema.setting_enums["Compass"])
    for region in world.regions.values():
        for n in region.files.get("Connections", []):
            a, b, (point, far, _) = str(n.args[0]), str(n.props["to"]), maps.off_map(n)
            turn, ft = (math.radians(points.index(point) * 22.5), maps.feet(far)) if point else (0.0, 0.0)
            way = (a, b, math.sin(turn) * ft, math.cos(turn) * ft, maps.climb(n))
            if (b, a) not in out or not out[b, a][4] and way[4]:
                out.pop((b, a), None)
                out[a, b] = way
    return sorted(out.values(), key=lambda w: not w[4])


def levels(ways) -> dict[str, Level]:
    """The level each place is on, of the maps that ways join to the first: the open country, or else the first map there is."""
    found = [Level(mapfile.held(f)) for f in sorted((tables.SETTING / "maps").glob("*.json"))]
    on = {c: level for level in found for c in level.places}
    if not found:
        return {}
    next((v for v in found if v.m["kind"] == "terrain"), found[0]).at = (0.0, 0.0, 0.0)
    moved = True
    while moved:
        moved = False
        for a, b, *way in ways:
            if a not in on or b not in on or (on[a].at is None) == (on[b].at is None):
                continue
            near, far, sign = (a, b, 1) if on[a].at else (b, a, -1)
            here, there = on[near].leaves(near, far), on[far].leaves(far, near)
            on[far].at = tuple(o + h + sign * w - t for o, h, w, t in zip(on[near].at, here, way, there))
            moved = True
            break                                           # a way that climbs is taken before one that does not
    return {c: level for c, level in on.items() if level.at}


def drawn(world, along: str | None = None, heights: float = 3.0) -> str | None:
    """The side view as an SVG, or None where no map is finished. `along` is the axis drawn across, `x` (east to the right) or
    `y` (north to the right), the one the setting spreads farther on where unstated; `heights` is how many times as tall
    heights are drawn."""
    names = {str(n.args[0]): str(n.props.get("name", "")) for n in tables.gazetteer() if n.args}
    ways = joins(world)
    on = {c: level for c, level in levels(ways).items() if "." in c}
    if not on:
        return None
    k = "xy".index(along) if along else max((0, 1), key=lambda k: max(v.spread(c, k)[1] for c, v in on.items()) - min(v.spread(c, k)[0] for c, v in on.items()))
    span = {c: v.spread(c, k) for c, v in on.items()}
    floor_of = {c: v.stand(c)[2] for c, v in on.items()}
    roof = {}
    for code, region in world.regions.items():
        if region.rating.upper() == "DANGEROUS":
            usual = region.seed("Conditions")
            dress = {str(n.args[0]): n.props for n in region.files.get("Dressing", []) if n.args}
            roof |= {c: floor_of[c] + float(dress.get(c, {}).get("height", usual.props.get("height", 0) if usual else 0)) for c in region.locations() if c in on}
    lo, hi = min(a for a, _ in span.values()), max(b for _, b in span.values())
    top, bottom = max([0.0, *floor_of.values(), *roof.values()]), min([0.0, *floor_of.values()])
    left, above, right, below = EDGE
    px = (WIDTH - left - right) / ((hi - lo) or 1)
    X = lambda v: left + (v - lo) * px
    Y = lambda z: above + (top - z) * px * heights
    height = Y(bottom) + below
    want = maps.look("dungeon")
    ink, floor, rock = want.get("ink", "#222222"), want.get("floor", "#ffffff"), want.get("rock-color", "#dddddd")
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height:.0f}" width="{WIDTH}" height="{height:.0f}" '
           f'role="img" aria-label="Section" font-family="sans-serif" font-size="11" fill="{ink}">',
           f'<style>text {{ paint-order: stroke; stroke: {floor}; stroke-width: 3px; stroke-linejoin: round; }}</style>',
           f'<rect width="{WIDTH}" height="{height:.0f}" fill="{floor}"/>',
           f'<rect x="{left}" y="{Y(0):.1f}" width="{WIDTH - left - right}" height="{Y(bottom) - Y(0) + 20:.1f}" fill="{rock}"/>']
    for z in range(0, int(bottom) - 1, -DEPTH_STEP):
        out.append(f'<line x1="{left - 6}" y1="{Y(z):.1f}" x2="{left}" y2="{Y(z):.1f}" stroke="{ink}"/>'
                   f'<text x="{left - 10}" y="{Y(z) + 4:.1f}" text-anchor="end">{"ground" if z == 0 else f"{z} ft"}</text>')
    for code, region in world.regions.items():              # what is named: open ground by a line under it, and rooms by the block they fill
        here = [c for c in region.locations() if c in on]
        if not here:
            continue
        a, b = min(span[c][0] for c in here), max(span[c][1] for c in here)
        if region.rating.upper() == "DANGEROUS":
            z0, z1 = min(floor_of[c] for c in here), max(roof[c] for c in here)
            out.append(f'<rect x="{X(a):.1f}" y="{Y(z1):.1f}" width="{(b - a) * px:.1f}" height="{Y(z0) - Y(z1):.1f}" fill="{floor}" fill-opacity="0.35" stroke="{ink}" stroke-width="0.6"/>'
                       f'<text x="{X(a) - 6:.1f}" y="{(Y(z0) + Y(z1)) / 2 + 4:.1f}" text-anchor="end">{code} {escape(names.get(code, "").split(" - ")[0])}</text>')
        else:
            z = min(floor_of[c] for c in here)
            out.append(f'<line x1="{X(a):.1f}" y1="{Y(z):.1f}" x2="{X(b):.1f}" y2="{Y(z):.1f}" stroke="{ink}" stroke-width="1.5" stroke-dasharray="6 3"/>'
                       f'<text x="{X(b):.1f}" y="{Y(z) + 16:.1f}" text-anchor="end">{code} {escape(names.get(code, ""))}</text>')
    for c, (a, b) in span.items():
        tall = max(Y(floor_of[c]) - Y(roof.get(c, floor_of[c])), 3)     # a place with no roof is a mark on its ground
        out.append(f'<rect x="{X(a):.1f}" y="{Y(floor_of[c]) - tall:.1f}" width="{max((b - a) * px, 1.5):.1f}" height="{tall:.1f}" fill="{floor}" stroke="{ink}" stroke-width="0.8"><title>{c}</title></rect>')
    for a, b, *_ in ways:
        if a not in on or b not in on or on[a] is on[b] and abs(floor_of[a] - floor_of[b]) < 0.5:     # a level way is its map's
            continue
        xa, xb = X(on[a].stand(a)[k]), X(on[b].stand(b)[k])
        out.append(f'<line x1="{xa:.1f}" y1="{Y(floor_of[a]):.1f}" x2="{xb:.1f}" y2="{Y(floor_of[b]):.1f}" stroke="{ink}" stroke-width="1.6"><title>{a} to {b}</title></line>')
        if on[a] is not on[b] and abs(xa - xb) > 40:        # a long way between maps names its ends
            for c, x, far in ((a, xa, xb), (b, xb, xa)):
                out.append(f'<text x="{x:.1f}" y="{Y(floor_of[c]) - 5:.1f}" text-anchor="{"end" if x > far else "start"}" font-size="10">{c}</text>')
    bar = 10 ** math.floor(math.log10((hi - lo) / 4 or 1))
    out.append(f'<line x1="{left}" y1="{height - 30:.0f}" x2="{left + bar * px:.1f}" y2="{height - 30:.0f}" stroke="{ink}" stroke-width="2"/>'
               f'<text x="{left}" y="{height - 12:.0f}">{bar:g} feet across; heights drawn {heights:g} times as tall; '
               f'{("west", "south")[k]} at the left, {("east", "north")[k]} at the right</text>')
    return "\n".join(out + ["</svg>"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--along", choices=["x", "y"], help="the axis drawn across; the wider where unstated")
    ap.add_argument("--heights", type=float, default=3.0, help="how many times as tall heights are drawn")
    a = ap.parse_args()
    if not (svg := drawn(maps.world_for(tables.SETTING), a.along, a.heights)):
        print("no map is finished yet")
        return 1
    a.out.write_text(svg, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
