#!/usr/bin/env python3
"""A complex measured before it is laid out: how its rooms join, across every level, counted from its design's text.

  python3 tools/complex.py FILE [FILE ...]      # a sketch, or several regions' Design.md read as one complex

It reads the plan lines `tools/plan.py` solves - `Design`, `Layout`, `Room`, `Route` - whether or not they state sizes
yet, and four lines of a sketch's own (the `megadungeon-design` skill): `Holder`, `Goal`, `Effect` and `Budget`. It judges
nothing the text does not say: a count outside the skill's range is marked `look`, and the designer decides.
A move is one way walked: a door, a passage or a stair.
"""
from __future__ import annotations

import random
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kdl                      # noqa: E402
import plan                     # noqa: E402

EXAMPLE = Path(__file__).resolve().parent.parent / ".claude" / "skills" / "megadungeon-design" / "example.md"
OUT = "outside"
AREAS_A_LOOP = 9                # the most areas a loop may answer for
WAYS = 2                        # the fewest ways between a level and the rest
CUT = .25                       # the share of the complex one way's loss may close
FAR = 3                         # moves apart at which an effect reaches across the level
ENDS = (.2, .5)                 # the share of the areas that end a way: under it nothing is held back, over it nothing joins
EXTRA = {"Holder": ("name", "layouts", "wants"), "Goal": ("what",), "Effect": ("from", "to", "does"),
         "Budget": ("item", "placed", "uses")}


class Way:
    def __init__(self, ends: list[str], doors: list):
        self.ends, self.secret, self.shut = ends, "secret" in doors, bool({"locked", "portcullis"} & set(doors))

    def __str__(self):
        return " - ".join(self.ends) + (" (secret)" if self.secret else "")


class Complex:
    """Every level's rooms and the ways between them, as one graph; `problems` holds what the text gets wrong."""

    def __init__(self, lines: list[kdl.Node]):
        self.problems, self.level, self.layout_of, self.ways = [], {}, {}, []
        self.extra, self.beyond = defaultdict(list), []      # beyond: the ends in no level read here
        plans = {b: plan.Plan(b, lines) for b in plan.planned(lines)}
        entry = {}
        for bid, p in plans.items():
            self.problems += [f"{bid}: {x}" for x in p.problems if "no outline" not in x and "no Room line" not in x]
            for key in p.rooms:
                self.level[key] = bid
            for lay in p.layouts.values():
                entry[lay.id] = entry[f"{bid}.{lay.id}"] = lay.entry or lay.rooms[0].key
                for r in lay.rooms:
                    self.layout_of[r.key] = f"{bid}.{lay.id}"
                if lay.links != "none":
                    _, links, _ = plan.arrange(lay, random.Random(1))
                    self.ways += [Way([a, b], [lay.door]) for a, b in links]
        seen = set()
        for bid, p in plans.items():
            for r in p.routes:
                if r.straight:
                    continue
                ends = [OUT if e.target in plans else p.layouts[e.target].entry or p.layouts[e.target].rooms[0].key
                        if e.target in p.layouts else entry.get(e.target, e.target) for e in r.ends]
                self.beyond += [e for e in ends if e not in self.level and e != OUT]
                ends = [e for e in ends if e in self.level or e == OUT]
                if len(ends) < 2:
                    continue
                key = (r.line, frozenset(ends)) if len({self.level.get(e) for e in ends}) == 1 else frozenset(ends)
                if key in seen:                         # a stair both its levels state
                    continue
                seen.add(key)
                self.ways.append(Way(ends, r.doors))
        for n in lines:
            if n.name in EXTRA:
                self.extra[n.name].append(n)
                for k in EXTRA[n.name]:
                    if n.props.get(k) is None:
                        self.problems.append(f"line {n.line}: {n.name} states no {k}")
        for n in self.extra["Effect"]:
            for c in plan.words(n.props.get("from")) + plan.words(n.props.get("to")):
                if c not in self.level:
                    self.problems.append(f"line {n.line}: Effect names {c}, which is no room of this complex")
        for n in self.extra["Goal"]:
            if not n.args or str(n.args[0]) not in self.level:
                self.problems.append(f"line {n.line}: Goal opens with a room of this complex")
        self.held = {}
        for n in self.extra["Holder"]:
            for c in plan.words(n.props.get("layouts")):
                got = [k for k, lay in self.layout_of.items() if lay == c or lay.split(".")[-1] == c] or [c] * (c in self.level)
                if not got:
                    self.problems.append(f"line {n.line}: Holder names {c}, which is no layout or room")
                self.held.update({k: str(n.props.get("name")) for k in got})

    # -- walking it -----------------------------------------------------------------------

    def graph(self, without=None, secret=True, within=None) -> dict:
        """Each node's neighbours; a way of three or more ends meets at a node of its own, which costs no move."""
        g = defaultdict(set)
        for k in self.level:
            if within in (None, self.level[k]):
                g[k]
        for i, w in enumerate(self.ways):
            ends = [e for e in w.ends if within is None or self.level.get(e) == within]
            if w is without or w.secret and not secret or len(ends) < 2:
                continue
            for a in ends if len(ends) > 2 else ends[:1]:
                b = ("junction", i) if len(ends) > 2 else ends[1]
                g[a].add(b)
                g[b].add(a)
        return g

    @staticmethod
    def walk(g: dict, start) -> dict:
        """Moves from a node to every other it reaches."""
        far, now, d = {start: 0}, [start], 0
        while now:
            nxt = []
            for a in now:
                for b in g[a]:
                    for c in g[b] if isinstance(b, tuple) else (b,):
                        if c not in far:
                            far[c] = d + 1
                            nxt.append(c)
            now, d = nxt, d + 1
        return far

    def shortest(self, g: dict, start, end) -> list[str]:
        """The rooms on one shortest way from a node to another, both included; empty where none joins them."""
        far = self.walk(g, end)
        if start not in far:
            return []
        out = [start]
        while out[-1] != end:
            near = [c for b in g[out[-1]] for c in (g[b] if isinstance(b, tuple) else (b,))]
            out.append(min((c for c in near if c in far), key=lambda c: (far[c], str(c))))
        return out

    def parts(self, g: dict) -> list[set]:
        left, out = {k for k in g if not isinstance(k, tuple) and k != OUT}, []
        while left:
            got = set(self.walk(g, min(left))) & left
            out.append(got)
            left -= got
        return out

    def loops(self, within=None) -> int:
        """Ways round: each way beyond the fewest that would hold the rooms together."""
        spare, sets = 0, {}

        def root(x):
            while sets.setdefault(x, x) != x:
                x = sets[x]
            return x
        for w in self.ways:
            ends = [e for e in w.ends if within is None or self.level.get(e) == within]
            for a, b in zip(ends, ends[1:]):
                if root(a) == root(b):
                    spare += 1
                sets[root(a)] = root(b)
        return spare


def mark(ok: bool) -> str:
    return "" if ok else "   <- look"


def report(c: Complex) -> list[str]:
    out, rooms, g = [], len(c.level), c.graph()
    levels = list(dict.fromkeys(c.level.values()))
    loops, doors = c.loops(), [w for w in c.ways if OUT in w.ends]
    out.append(f"The complex: {rooms} areas on {len(levels)} level(s), {len(c.ways)} ways, {loops} loops"
               f" - one for each {rooms / max(1, loops):.0f} areas{mark(rooms <= AREAS_A_LOOP * loops)}")
    ends = [k for k in c.level if len(g[k]) == 1]
    out.append(f"Dead ends: {len(ends)} of {rooms} ({len(ends) / rooms:.0%}){mark(ENDS[0] <= len(ends) / rooms <= ENDS[1])}")
    out.append(f"Entrances: {len(doors)}{mark(len(doors) > 1)}")
    out += [f"  {w}" for w in doors]
    if c.beyond:
        out.append(f"Leads on to rooms not read here: {', '.join(dict.fromkeys(c.beyond))}")
    far = c.walk(g, OUT)
    cut_off = sorted(set(c.level) - set(far))
    if cut_off:
        out.append(f"Reached by no way from outside: {', '.join(cut_off)}{mark(False)}")
    open_ = c.walk(c.graph(secret=False), OUT)
    out.append("Reached only by a secret way: " + (", ".join(sorted(set(far) - set(open_) - {OUT})) or "nothing"))

    out.append("Levels:")
    for lv in levels:
        gl = c.graph(within=lv)
        mine = [k for k in c.level if c.level[k] == lv]
        shuts = sum(k in ends for k in mine)
        away = [w for w in c.ways if any(c.level.get(e) == lv for e in w.ends) and any(c.level.get(e) != lv for e in w.ends)]
        alone = len(levels) == 1
        out.append(f"  {lv}: {len(mine)} areas, {c.loops(lv)} loops, {shuts} dead ends, "
                   f"{len(c.parts(gl))} part(s), {len(away)} way(s) to elsewhere{mark(alone or len(away) >= WAYS)}")

    cuts = []
    for w in c.ways:
        lost = set(far) - set(c.walk(c.graph(without=w), OUT))
        if len(lost) > CUT * rooms:
            cuts.append(f"  {w}: closes {len(lost)} areas")
    out.append(f"Ways whose loss closes more than {CUT:.0%} of the complex: {len(cuts) or 'none'}{mark(not cuts)}")
    out += cuts

    shut = [w for w in c.ways if w.shut and len(w.ends) == 2]
    if shut:
        out.append("Locked ways, and the shortest way round each:")
        for w in shut:
            round_ = c.shortest(c.graph(without=w), *w.ends)
            out.append(f"  {w}: {' > '.join(round_) if round_ else 'none'}")

    if c.held:
        sides = [(w, dict.fromkeys(c.held.get(e) for e in w.ends if e != OUT)) for w in c.ways]
        met = [(w, [h for h in hs if h]) for w, hs in sides if sum(h is not None for h in hs) > 1]
        edge = sum(None in hs and len(hs) == 2 for _, hs in sides)
        out.append(f"Borders: {len(met)} between two holders, {edge} onto ground nobody holds")
        out += [f"  {w}: {' / '.join(hs)}" for w, hs in met]
    if c.extra["Goal"]:
        out.append("Goals:")
        for n in c.extra["Goal"]:
            k = str(n.args[0]) if n.args else ""
            if k not in c.level:
                continue
            forced = [w for w in c.ways if k in far and k not in c.walk(c.graph(without=w), OUT) and k not in w.ends]
            out.append(f"  {k}, {n.props.get('what')}: {far.get(k, 'never')} moves in"
                       + (f"; every route takes {'; '.join(map(str, forced))}" if forced else "; more than one route")
                       + (", then its one way in" if len(g[k]) == 1 else "")
                       + mark(not forced))
            if k in far:
                out.append(f"    shortest: {' > '.join(c.shortest(g, OUT, k))}")
    if c.extra["Effect"]:
        reach = []
        for n in c.extra["Effect"]:
            for a in plan.words(n.props.get("from")):
                reach += [(c.walk(g, a).get(b, 0), a, b, n) for b in plan.words(n.props.get("to")) if a in c.level and b in c.level]
        wide = sum(d >= FAR for d, *_ in reach)
        out.append(f"Effects: {len(reach)} between two rooms, {wide} of them {FAR} or more moves apart{mark(3 * wide >= len(reach))}")
        out += [f"  {a} -> {b}, {d} moves: {n.props.get('does')}" for d, a, b, n in reach]
        still = [lv for lv in levels if not any(lv in (c.level[a], c.level[b]) for _, a, b, _ in reach)]
        if still:
            out.append(f"  no effect touches {', '.join(still)}{mark(False)}")
    for n in c.extra["Budget"]:
        try:
            placed, uses = int(n.props["placed"]), int(n.props["uses"])
        except (KeyError, ValueError):
            continue
        out.append(f"Budget: {n.props.get('item')}: {placed} placed, {uses} uses{mark(placed < uses)}")
    return out


def drafts_of(path: Path) -> list[tuple[int, list[kdl.Node]]]:
    """Each KDL fence of a file read alone, with the line it opens on: a file that shows more than one draft."""
    out, lines, start = [], path.read_text().splitlines(), None
    for i, line in enumerate(lines, 1):
        if line.strip() == "```kdl":
            start = i
        elif line.strip() == "```" and start:
            out.append((start, kdl.parse("\n".join(lines[start:i - 1]), start + 1)))
            start = None
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    c = Complex([n for f in argv for n in plan.lines_of(Path(f))])
    if not c.level:
        print("no Design line with a Room, Layout or Route line", file=sys.stderr)
        return 2
    for x in c.problems:
        print(f"problem: {x}")
    print("\n".join(report(c)))
    return 1 if c.problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
