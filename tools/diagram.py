#!/usr/bin/env python3
"""The blocks of one or more DANGEROUS regions as a diagram: which joins which, on a level and between levels, and
how many ways there are round.

  python3 tools/diagram.py CODE [CODE ...] [--out F.svg]     # regions of the setting, read as one place
  python3 tools/diagram.py --file PLAN.md [--out F.svg]      # any file of plan lines

It reads the lines `tools/plan.py` solves, before or after they are solved, so it shows what the maps will join.
A count worth a second look is marked `look`; none is a fault.
"""
from __future__ import annotations

import argparse
import math
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan                     # noqa: E402

OUT = "outside"
SCALE = .8                      # drawn units to a foot
INK, WAY, STAIR, SHUT = "#2f2a24", "#2f6f8f", "#a4512c", "#8a7f70"


class Way:
    """A way out of a block: its two sides, each a block or outside; the wall it leaves by, and what closes it."""

    def __init__(self, sides: list[str], ends: list, doors: list):
        self.sides, self.ends, self.seam = sides, ends, next((e.seam for e in ends if e.seam), None)
        self.kind = next((d for d in ("secret", "locked", "portcullis") if d in doors), None)
        self.facing = next((e.facing for e in ends[::-1] if e.facing), "south")

    def __str__(self):
        return " - ".join(self.sides) + (f" ({self.kind})" if self.kind else "")


class Place:
    """Every block, and the ways between them and in from outside."""

    def __init__(self, lines):
        self.plans = {b: plan.Plan(b, lines) for b in plan.planned(lines)}
        self.head = {str(n.args[0]): n.props for n in lines if n.name == "Design" and n.args}
        self.made = {b: [str(n.props.get("made") or n.props.get("id")) for n in lines if n.name == "Layout" and str(n.args[0]) == b] for b in self.plans}
        self.problems = [f"{b}: {x}" for b, p in self.plans.items() for x in p.problems if "no outline" not in x and "no Room line" not in x]
        block = {r: b for b, p in self.plans.items() for r in [b, *p.rooms, *p.layouts]}
        self.ways, seen = [], set()
        for b, p in self.plans.items():
            for r in p.routes:
                if r.straight or len(r.ends) != 2:
                    continue
                named = [b if e.target == plan.ANY else e.target for e in r.ends]
                sides = [OUT if t == b and e.target != plan.ANY else block.get(t) for t, e in zip(named, r.ends)]
                stairs = r.stair or None not in sides and OUT not in sides and self.z(sides[0]) != self.z(sides[1])
                key = tuple(sorted(named)) if stairs else r.line      # a stair may be stated by both its levels
                if None in sides or sides[0] == sides[1] or key in seen:
                    continue
                seen.add(key)
                self.ways.append(Way(sides, r.ends, r.doors))

    def reached(self, without=None) -> set:
        """The blocks a party can walk to from outside, one way taken away."""
        got, grew = {OUT}, True
        while grew:
            grew = False
            for w in self.ways:
                if w is not without and len(set(w.sides) & got) == 1:
                    got |= set(w.sides)
                    grew = True
        return got - {OUT}

    def z(self, b: str) -> float:
        return self.plans[b].xyz[2]


def look(ok: bool) -> str:
    return "" if ok else "   <- look"


def report(c: Place) -> list[str]:
    joined, doors = [w for w in c.ways if OUT not in w.sides], [w for w in c.ways if OUT in w.sides]
    floors = sorted({c.z(b) for b in c.plans}, reverse=True)
    loops = plan.loops_of([w.sides for w in joined])
    out = [f"{len(c.plans)} blocks on {len(floors)} level(s), {sum(len(p.rooms) for p in c.plans.values())} rooms; "
           f"{len(joined)} ways between blocks make {loops} loops{look(loops > 0 or len(c.plans) < 3)}",
           f"Ways in from outside: {len(doors)}{look(len(doors) > 1)}"]
    for z in floors:
        away = sum(len({c.z(b) for b in w.sides}) > 1 and z in {c.z(b) for b in w.sides} for w in joined)
        out.append(f"Level at {z:g} ft: {away} way(s) to other levels{look(away > 1 or len(floors) == 1)}")
        for b in (b for b in c.plans if c.z(b) == z):
            mine, p = [w for w in c.ways if b in w.sides], c.plans[b]
            who = c.head[b].get("who")
            out.append(f"  {b}: {len(p.rooms)} rooms in {', '.join(c.made[b]) or 'no layout'}; {f'{p.aim:.0%}' if p.aim else f'{p.fill[0]:.0%}-{p.fill[1]:.0%}'} full, {'spread evenly' if p.pack == 'even' else f'packed to the {p.pack}'}, {f'passages {p.runs}, ' if p.runs else ''}"
                       f"{p.corridors or 'only stated'} {p.style} corridors{f', turned {p.angle:g} degrees' if p.angle else ''}{f'; {who}' if who else ''}; {len(mine)} way(s) out{look(len(mine) > 1)}")
    lost = set(c.plans) - c.reached()
    if lost:
        out.append(f"Reached by no way from outside: {', '.join(sorted(lost))}{look(False)}")
    for w in c.ways:
        if gone := set(c.plans) - lost - c.reached(without=w):
            out.append(f"The only way to {', '.join(sorted(gone))}: {w}{look(False)}")
    return out


def draw(c: Place) -> str:
    """The diagram: each level a panel of its blocks in their own shapes, where they stand, one under another; a line for each way."""
    floors = sorted({c.z(b) for b in c.plans}, reverse=True)
    shape = {b: [(p.xyz[0] + x, -p.xyz[1] - y) for x, y in p.lies] for b, p in c.plans.items()}
    west = min(x for v in shape.values() for x, _ in v)
    east = max(x for v in shape.values() for x, _ in v)
    down, y = {}, 70                                    # the levels one under another, so a stair runs near straight down
    for z in floors:
        ys = [q for b, v in shape.items() if c.z(b) == z for _, q in v]
        down[z] = y - min(ys) * SCALE
        y += (max(ys) - min(ys)) * SCALE + 90
    put = lambda z, px, py: (170 + (px - west) * SCALE, down[z] + py * SCALE)
    W, H = max(960, 230 + (east - west) * SCALE), y
    under, over, spot = [], [], {}
    for z in floors:
        py = min(put(z, 0, q)[1] for b, v in shape.items() if c.z(b) == z for _, q in v)
        under.append(f'<text x="20" y="{py + 20:.0f}" font-size="18" font-weight="bold">Level at</text>'
                     f'<text x="20" y="{py + 42:.0f}" font-size="18" font-weight="bold">{z:g} ft</text>')
    tints = ["#f3e9d5", "#e3ead9", "#e9e0ea", "#f2ddd0", "#dbe6ec"]
    for k, (b, v) in enumerate(shape.items()):
        z = c.z(b)
        said = [b, *([str(c.head[b]["who"])] if c.head[b].get("who") else []), f"{len(c.plans[b].rooms)} rooms", *c.made[b]]
        held = plan.ground(c.plans[b])
        wide, tall = (int(n / SCALE / 5) for n in (24 + 7 * max(map(len, said)), 10 + 15 * len(said)))
        box = [(dx, -dy) for dx in range(-4, wide + 1, 2) for dy in range(-4, tall + 1, 2)]
        room = {(x, q): sum((x + dx, q + dy) in held for dx, dy in box) for x, q in held}
        fits = [s for s in room if room[s] == max(room.values())]   # where its label stands inside it, the middle of those
        mx, my = (sum(s[i] for s in fits) / len(fits) for i in (0, 1))
        x, q = min(fits, key=lambda s: math.dist(s, (mx, my)))
        spot[b] = put(z, x * 5, -q * 5)
        pts = " ".join("{:.1f},{:.1f}".format(*put(z, *q)) for q in v)
        under.append(f'<polygon points="{pts}" fill="{tints[k % len(tints)]}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>')
        over += [f'<text x="{spot[b][0] + 13:.1f}" y="{spot[b][1] + 5 + 15 * i:.1f}" font-size="{12 if i else 16}" stroke="{tints[k % len(tints)]}" '
                 f'stroke-width="4" paint-order="stroke"{"" if i else " font-weight=" + chr(34) + "bold" + chr(34)}>{escape(t)}</text>'
                 for i, t in enumerate(said)]
    over += [f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7" fill="{INK}"/>' for px, py in spot.values()]
    for k, w in enumerate(c.ways):
        dash = ' stroke-dasharray="7 5"' if w.kind else ""
        if OUT in w.sides:
            b = next(x for x in w.sides if x != OUT)
            vx, vy = plan.FACING[w.facing]
            ux, uy = c.plans[b].out(vx, -vy)            # a turned block's own side, as it lies
            vx, vy = (round(ux), 0) if abs(ux) > abs(uy) else (0, round(-uy))
            (ax, ay), v = spot[b], [put(c.z(b), *q) for q in shape[b]]
            ex = ax if not vx else (max if vx > 0 else min)(q[0] for q in v) + 26 * vx
            ey = ay if not vy else (max if vy > 0 else min)(q[1] for q in v) + 26 * vy
            under.append(f'<path d="M{ax:.1f} {ay:.1f} L{ex:.1f} {ey:.1f}" stroke="{INK}" stroke-width="4" fill="none" marker-end="url(#tip)"{dash}/>')
            continue
        a, b = w.sides
        (ax, ay), (bx, by) = spot[a], spot[b]
        if c.z(a) == c.z(b):
            mx, my = put(c.z(a), w.seam[0], -w.seam[1]) if w.seam else ((ax + bx) / 2, (ay + by) / 2)
            under.append(f'<path d="M{ax:.1f} {ay:.1f} L{mx:.1f} {my:.1f} L{bx:.1f} {by:.1f}" stroke="{SHUT if w.kind else WAY}" stroke-width="5" fill="none" stroke-linejoin="round"{dash}/>')
        else:
            bow = 34 * (1 - 2 * sum(set(o.sides) == set(w.sides) for o in c.ways[:k]))   # a second stair between two blocks bows the other way
            under.append(f'<path d="M{ax:.1f} {ay:.1f} C{(2 * ax + bx) / 3 + bow:.1f} {(2 * ay + by) / 3:.1f} {(ax + 2 * bx) / 3 + bow:.1f} {(ay + 2 * by) / 3:.1f} {bx:.1f} {by:.1f}" '
                         f'stroke="{SHUT if w.kind else STAIR}" stroke-width="3.5" fill="none"{dash}/>')
    key = [(WAY, "a way on one level", ""), (STAIR, "a stair", ""), (SHUT, "locked or secret", ' stroke-dasharray="7 5"'), (INK, "in from outside", "")]
    for k, (ink, text, dash) in enumerate(key):
        x0 = 60 + 210 * k
        over.append(f'<path d="M{x0} {H - 25:.0f} h34" stroke="{ink}" stroke-width="5"{dash}/><text x="{x0 + 44}" y="{H - 20:.0f}" font-size="14">{text}</text>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" width="{W:.0f}" height="{H:.0f}" font-family="sans-serif" fill="{INK}">'
            f'<defs><marker id="tip" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0 L10 5 L0 10z" fill="{INK}"/></marker></defs>'
            f'<rect width="100%" height="100%" fill="#fff"/>' + "\n".join(under + over) + "</svg>\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("codes", nargs="*")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if not a.file and not a.codes:
        ap.error("name a region, or --file")
    lines = plan.lines_of(a.file) if a.file else plan.region_lines(a.codes)
    c = Place(lines)
    if not c.plans:
        print("no planned block", file=sys.stderr)
        return 1
    print("\n".join([f"problem: {x}" for x in c.problems] + report(c)))
    if a.out:
        a.out.write_text(draw(c))
        print(f"drawn: {a.out}")
    return 1 if c.problems else 0


if __name__ == "__main__":
    sys.exit(main())
