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
import random
import sys
from collections import defaultdict
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan                     # noqa: E402

OUT = "outside"
FAR = 60                        # feet a stair may run across before its rooms want moving nearer
SCALE = .8                      # drawn units to a foot
INK, WAY, STAIR, SHUT = "#2f2a24", "#2f6f8f", "#a4512c", "#8a7f70"


class Way:
    def __init__(self, ends: list[str], doors: list, seam=None):
        self.ends, self.seam = ends, seam
        self.kind = next((d for d in ("secret", "locked", "portcullis") if d in doors), None)

    def __str__(self):
        return " - ".join(self.ends) + (f" ({self.kind})" if self.kind else "")


def spare(ways: list[list[str]]) -> int:
    """The loops in a set of ways: each beyond the fewest that would hold what they join together."""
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


class Place:
    """Every block with its rooms, the ways inside each and the ways between them."""

    def __init__(self, lines):
        self.plans = {b: plan.Plan(b, lines) for b in plan.planned(lines)}
        self.made = {str(n.args[0]): n.props.get("made") for n in lines if n.name == "Design" and n.args}
        self.problems = [f"{b}: {x}" for b, p in self.plans.items() for x in p.problems if "no outline" not in x and "no Room line" not in x]
        self.block = {r: b for b, p in self.plans.items() for r in p.rooms}
        entry = {k: lay.entry or lay.rooms[0].key for p in self.plans.values() for k, lay in p.layouts.items()}
        self.inner, self.between, seen = defaultdict(list), [], set()
        for b, p in self.plans.items():
            for lay in p.layouts.values():
                self.inner[b] += [Way([x, y], [lay.door]) for x, y in plan.arrange(lay, random.Random(1))[1]]
            for r in p.routes:
                if r.straight:
                    continue
                ends = [OUT if e.target in self.plans else entry.get(e.target, e.target) for e in r.ends]
                ends = [e for e in ends if e in self.block or e == OUT]
                key = tuple(sorted(ends))
                if len(ends) < 2 or key in seen:        # a way both its blocks state
                    continue
                seen.add(key)
                way = Way(ends, r.doors, r.ends[0].seam)
                (self.inner[b] if {self.block.get(e) for e in ends} == {b} else self.between).append(way)

    def sides(self, w: Way) -> list[str]:
        return list(dict.fromkeys(self.block.get(e, OUT) for e in w.ends))

    def reached(self, without=None) -> set:
        """The blocks a party can walk to from outside, one way taken away."""
        got, grew = {OUT}, True
        while grew:
            grew = False
            for w in self.between:
                s = set(self.sides(w))
                if w is not without and s & got and not s <= got:
                    got |= s
                    grew = True
        return got - {OUT}

    def z(self, b: str) -> float:
        return self.plans[b].xyz[2]

    def across(self, w: Way) -> float | None:
        """How far a stair's two rooms stand apart on the plan, where both state their places."""
        at = []
        for e in w.ends:
            p = self.plans[self.block[e]]
            r = p.rooms[e]
            base = p.layouts[r.layout].origin if r.layout else (0, 0)
            if base is None or r.origin is None:
                return None
            at.append((p.xyz[0] + base[0] + r.origin[0], p.xyz[1] + base[1] + r.origin[1]))
        return ((at[0][0] - at[1][0]) ** 2 + (at[0][1] - at[1][1]) ** 2) ** .5


def look(ok: bool) -> str:
    return "" if ok else "   <- look"


def report(c: Place) -> list[str]:
    pairs = [c.sides(w) for w in c.between]
    joined = [p for p in pairs if OUT not in p]
    floors = sorted({c.z(b) for b in c.plans}, reverse=True)
    rooms, loops = len(c.block), spare(joined)
    doors = [w for w, p in zip(c.between, pairs) if OUT in p]
    out = [f"{len(c.plans)} blocks on {len(floors)} level(s), {rooms} rooms; {len(joined)} ways between blocks make {loops} loops"
           + look(loops > 0 or len(c.plans) < 3),
           f"Ways in from outside: {len(doors)}{look(len(doors) > 1)}"]
    out += [f"  {w}" for w in doors]
    for z in floors:
        here = [b for b in c.plans if c.z(b) == z]
        away = sum(1 for p in joined if len({c.z(b) for b in p}) > 1 and any(c.z(b) == z for b in p))
        out.append(f"Level at {z:g} ft: {away} way(s) to other levels{look(away > 1 or len(floors) == 1)}")
        for b in here:
            mine = [w for w, p in zip(c.between, pairs) if b in p]
            out.append(f"  {b}{f' {c.made[b]}' if c.made.get(b) else ''}: {len(c.plans[b].rooms)} rooms, "
                       f"{spare([w.ends for w in c.inner[b] if OUT not in w.ends])} loops inside; {len(mine)} way(s) out{look(len(mine) > 1)}")
    lost = set(c.plans) - c.reached()
    if lost:
        out.append(f"Reached by no way from outside: {', '.join(sorted(lost))}{look(False)}")
    for w in c.between:
        if gone := set(c.plans) - lost - c.reached(without=w):
            out.append(f"The only way to {', '.join(sorted(gone))}: {w}{look(False)}")
    for w, p in zip(c.between, pairs):
        if OUT not in p and len({c.z(b) for b in p}) > 1 and (d := c.across(w)) is not None and d > FAR:
            out.append(f"The stair {w} runs {d:.0f} ft across{look(False)}")
    return out


def draw(c: Place) -> str:
    """The diagram: each level a panel of its blocks where they stand, one under another; a line for each way, a curve for each stair."""
    floors = sorted({c.z(b) for b in c.plans}, reverse=True)
    box = {}
    for b, p in c.plans.items():
        xs, ys = [x for x, _ in p.outline], [y for _, y in p.outline]
        box[b] = [p.xyz[0] + min(xs), -p.xyz[1] - max(ys), p.xyz[0] + max(xs), -p.xyz[1] - min(ys)]
    west = min(v[0] for v in box.values())
    down, y = {}, 80                                    # the levels one under another, so a stair runs near straight down
    for z in floors:
        here = [box[b] for b in box if c.z(b) == z]
        down[z] = y - min(v[1] for v in here) * SCALE
        y += (max(v[3] for v in here) - min(v[1] for v in here)) * SCALE + 90
    put = lambda z, px, py: (170 + (px - west) * SCALE, down[z] + py * SCALE)
    W, H = max(900, 230 + (max(v[2] for v in box.values()) - west) * SCALE), y
    under, over, spot = [], [], {}
    for z in floors:
        py = min(put(z, 0, v[1])[1] for b, v in box.items() if c.z(b) == z)
        under.append(f'<text x="20" y="{py + 20:.0f}" font-size="18" font-weight="bold">Level at</text>'
                     f'<text x="20" y="{py + 42:.0f}" font-size="18" font-weight="bold">{z:g} ft</text>')
    for b, (x0, y0, x1, y1) in box.items():
        (ax, ay), (bx, by) = put(c.z(b), x0, y0), put(c.z(b), x1, y1)
        spot[b] = ((ax + bx) / 2, (ay + by) / 2)
        under.append(f'<rect x="{ax + 3:.1f}" y="{ay + 3:.1f}" width="{bx - ax - 6:.1f}" height="{by - ay - 6:.1f}" rx="8" fill="#f3e9d5" stroke="{INK}" stroke-width="2"/>')
        inside = spare([w.ends for w in c.inner[b] if OUT not in w.ends])
        said = [b, c.made.get(b) or "", f"{len(c.plans[b].rooms)} rooms", f"{inside} loop{'' if inside == 1 else 's'}"]
        over += [f'<text x="{ax + 13:.1f}" y="{ay + 23 + 17 * k:.1f}" font-size="{16 if not k else 12}" stroke="#f3e9d5" stroke-width="4" paint-order="stroke"'
                 f'{" font-weight=" + chr(34) + "bold" + chr(34) if not k else ""}>{escape(str(t))}</text>'
                 for k, t in enumerate(t for t in said if t)]
    over += [f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7" fill="{INK}"/>' for px, py in spot.values()]
    met: dict = defaultdict(int)
    for w in c.between:
        s = c.sides(w)
        stroke = SHUT if w.kind else None
        dash = ' stroke-dasharray="7 5"' if w.kind else ""
        if OUT in s:
            b = next(k for k in s if k != OUT)
            e = next(r for p in (c.plans[b],) for r in p.routes if any(t.target in w.ends for t in r.ends) and any(t.target == b for t in r.ends))
            face = next((t.facing for t in e.ends if t.target == b and t.facing), "south")
            vx, vy = plan.FACING[face]
            ax, ay = spot[b]
            z = c.z(b)
            (x0, y0), (x1, y1) = put(z, *box[b][:2]), put(z, *box[b][2:])
            ex, ey = ax + vx * ((x1 - x0) / 2 + 24), ay + vy * ((y1 - y0) / 2 + 24)
            under.append(f'<path d="M{ax:.1f} {ay:.1f} L{ex:.1f} {ey:.1f}" stroke="{INK}" stroke-width="4" fill="none" marker-end="url(#tip)"/>')
            continue
        a, b = s[0], s[-1]
        (ax, ay), (bx, by) = spot[a], spot[b]
        n = met[frozenset((a, b))]
        met[frozenset((a, b))] += 1
        if c.z(a) == c.z(b):
            mx, my = put(c.z(a), w.seam[0], -w.seam[1]) if w.seam else ((ax + bx) / 2, (ay + by) / 2 + 24 * n)
            under.append(f'<path d="M{ax:.1f} {ay:.1f} L{mx:.1f} {my:.1f} L{bx:.1f} {by:.1f}" stroke="{stroke or WAY}" stroke-width="5" fill="none" stroke-linejoin="round"{dash}/>')
        else:
            bow = 26 * (1 if sum(met.values()) % 2 else -1)
            under.append(f'<path d="M{ax:.1f} {ay:.1f} C{(2 * ax + bx) / 3 + bow:.1f} {(2 * ay + by) / 3:.1f} {(ax + 2 * bx) / 3 + bow:.1f} {(ay + 2 * by) / 3:.1f} {bx:.1f} {by:.1f}" '
                         f'stroke="{stroke or STAIR}" stroke-width="3.5" fill="none"{dash}/>')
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
