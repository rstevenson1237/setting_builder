"""Asks of the map modules in tools/atlas/, whose `Contract.md`s say what each answers. An answer takes seconds to
work out, so it is kept under .maps-cache by the map asked about, the ask, and the modules as they stand.
"""
from __future__ import annotations

import functools
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent / "atlas"
CACHE = HERE.parent.parent / ".maps-cache"


class Unanswered(Exception):
    """An ask the modules cannot answer, and why."""


@functools.cache
def modules() -> str:
    """The modules' code and levers as they stand, as one hash."""
    held = hashlib.sha256()
    for f in sorted(f for f in HERE.rglob("*") if f.suffix in (".ts", ".kdl")):
        held.update(f.relative_to(HERE).as_posix().encode() + b"\0" + f.read_bytes())
    return held.hexdigest()


def node(*args, out=subprocess.PIPE) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["node", "--disable-warning=ExperimentalWarning", HERE / "atlas.ts", *map(str, args)], stdout=out, stderr=subprocess.PIPE, text=True)
    except FileNotFoundError:
        raise Unanswered("the maps need node, 22.18 or later") from None


def fault() -> str | None:
    """Why the modules can answer nothing: a lever missing or misspelt, or no node to run them."""
    try:
        done = node()
    except Unanswered as why:
        return str(why)
    return (re.search(r"^Error: (.*)", done.stderr, re.M) or [done.stderr] * 2)[1].strip() if done.returncode else None


def ask(module: str, command: str, m: dict | Path, *flags) -> dict:
    """The answer to one ask about a map: a file, or what one would hold. A `draw` answers with its `svg`."""
    text = m.read_text() if isinstance(m, Path) else json.dumps(m, indent=1)
    under = json.loads(text).get("underlay")              # the sheet beneath, its path from the map's own folder
    sheet = (m.parent if isinstance(m, Path) else Path()) / under["map"] if under else None
    beneath = sheet.read_text() if sheet and sheet.exists() else ""
    kept = CACHE / hashlib.sha256("\0".join([modules(), module, command, text, beneath, *map(str, flags)]).encode()).hexdigest()
    if kept.exists():
        return json.loads(kept.read_text())
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile("w+") as out:   # on a pipe, node cuts a long answer short
        file, drawn = m if isinstance(m, Path) else Path(tmp) / "map.json", Path(tmp) / "map.svg"
        if file is not m:
            file.write_text(text)
        done = node(module, command, "--file", file, *(("--out", drawn) if command == "draw" else ()), *flags, out=out)
        if done.returncode:
            raise Unanswered(done.stderr.strip())
        out.seek(0)
        said = json.loads(out.read()) | ({"svg": drawn.read_text()} if command == "draw" else {})
    CACHE.mkdir(exist_ok=True)
    part = CACHE / Path(tmp).name                         # whole, whoever else asks the same meanwhile
    part.write_text(json.dumps(said))
    part.replace(kept)
    return said
