"""The finished maps, `setting/maps/[Map].json`: each designed in OSR VTT to what the setting asks of it, and handed back.

`tools/osr-map.mjs` draws one and reads it in words; it is built by OSR VTT (`npm run build:map` there) and never edited here.
A block or a floor with such a file is shown from it; any other is drawn from the tables.

    node tools/osr-map.mjs read setting/maps/HB.json HB.4     what a visitor finds at a place, for whoever writes it
"""
from __future__ import annotations

import functools
import hashlib
import json
import subprocess
from pathlib import Path

import atlas
import tables

DISPLAY = Path(__file__).resolve().parent / "osr-map.mjs"
OPENING = {"Open", "Archway", "Broken", "Crude", "Ladder", "Rope", "Chute", "Lift"}     # a way of these has no door to shut
SHUT = {"door", "double", "locked", "barred", "portcullis"}


def file_of(bid: str, setting: Path = tables.SETTING) -> Path | None:
    """A block's or floor's finished map, where it has one."""
    file = setting / "maps" / f"{bid}.json"
    return file if file.exists() else None


@functools.cache
def held(file: Path) -> dict:
    return json.loads(file.read_text(encoding="utf-8"))


def ask(command: str, file: Path, *flags):
    """What the display answers of a map file, kept under .maps-cache by the file and the display as they stand."""
    told = "\0".join([hashlib.sha256(DISPLAY.read_bytes()).hexdigest(), command, file.read_text(encoding="utf-8"), *map(str, flags)])
    kept = atlas.CACHE / hashlib.sha256(told.encode()).hexdigest()
    if not kept.exists():
        try:
            done = subprocess.run(["node", DISPLAY, command, file, "--json", *map(str, flags)], capture_output=True, text=True, encoding="utf-8")
        except FileNotFoundError:
            raise atlas.Unanswered("the maps need node, 22.18 or later") from None
        if not done.stdout:
            raise atlas.Unanswered(done.stderr.strip())
        atlas.CACHE.mkdir(exist_ok=True)
        kept.write_text(done.stdout, encoding="utf-8")
    return json.loads(kept.read_text(encoding="utf-8"))


def draw(file: Path, fit: str) -> str:
    return ask("draw", file, "--fit", fit)["svg"]


def fits(way, back, door: str | None) -> bool:
    """Whether a door as a map draws it is the one a Connection states, by its own side or, where one door serves both, by either."""
    own = {k.name for k in way.children}
    for kids in (own, own | {k.name for k in back.children} if back is not None else own):
        if "Secret" in kids:
            hit = door == "secret"
        elif "Lock" in kids:
            hit = door in SHUT
        else:
            hit = door in (None, "arch") if str(way.props.get("type")) in OPENING else door in SHUT
        if hit:
            return True
    return False


def problems(region, block, file: Path) -> list[str]:
    """What is wrong with a finished map: what its own check finds, then its places, ways and doors held to the tables'."""
    m, codes = held(file), {c.strip() for c in str(block.props["locations"]).split(",")}
    out = ask("check", file)
    if not (m.get("carried") or m.get("approved")):
        out.append("nobody has approved it")
    drawn = {p["code"] for p in m["places"]}
    out += [f"{c} is not on it" for c in sorted(codes - drawn)] + [f"it shows {c}, which is not one of its locations" for c in sorted(drawn - codes)]
    doors: dict[tuple[str, str], list] = {}
    for w in m["ways"]:
        if w["b"]:
            doors.setdefault((w["a"], w["b"]), []).append(w["doors"][0])
            doors.setdefault((w["b"], w["a"]), []).append(w["doors"][-1])
    told = {(str(n.args[0]), str(n.props.get("to"))): n for n in region.files.get("Connections", []) if n.args}
    leaves = {e["from"] for e in m["exits"]} | {w["a"] for w in m["ways"] if not w["b"]}
    for (a, b), n in told.items():
        if a not in drawn:
            continue
        if b not in codes:
            out += [] if a in leaves else [f"{a} leads to {b}, but no way on the map leaves it there"]
        elif (a, b) not in doors:
            out.append(f"{a} leads to {b}, but the map draws no way between them")
        elif not any(fits(n, told.get((b, a)), d) for d in doors[a, b]):
            kids = " and ".join(k.name for k in n.children if k.name in ("Lock", "Secret"))
            out.append(f"{a} to {b} is {n.props.get('type')}{f' with a {kids}' if kids else ''}, but the map draws {' and '.join(d or 'an opening' for d in doors[a, b])}")
    if not m.get("carried"):
        out += [f"the map joins {a} and {b}, which the tables do not" for a, b in doors if a < b and (a, b) not in told and (b, a) not in told]
    return out
