# The atlas

The setting's maps: three modules, each asked about a map's file and answering as its own contract says. A caller relies on the
contracts alone; how a module meets its own is the module's business.

- [Terrain](terrain/Contract.md) - outdoor ground: a sheet of country by the mile, or a stretch of it by the yard.
- [Dungeon](dungeon/Contract.md) - one level of rooms and the ways between them.
- [Settlement](settlement/Contract.md) - a village or a castle, and its layout from what must stand where.

## Asking

`node tools/atlas/atlas.ts MODULE ASK --file F.json`, or `answer([...])` from `atlas.ts`. An answer is JSON on stdout. An ask that
cannot be answered says why on stderr and exits 1. `tools/atlas.py` asks for the Python tools and keeps the answers.

Every module `check`s a file and `draw`s one, and these asks mean the same in each:

- `check` - `errors`, each a `path` in the file and a `message`; none when the file holds. Every fault is told at once.
- `draw --out F.svg` - one SVG, by:
  - `--fit 720x560px` or `110x150mm` - as large as the box takes with its scale, compass and legend in a band beside the map, never over
    it; text and symbols keep their size on the page whatever the map's.
  - `--ppu N` - N pixels to a cell, for a caller that lays its own marks over it: ground alone, but for a dungeon, which is drawn whole.
  - `--crop x,y,w,h` - that window of the map, everything in it where the whole map has it.
  - `--theme color` or `bw` - for terrain and settlements.

## Every module owes

- The same file and seed give the same map, to the last digit, on every machine.
- A file is read, never written; a field no contract names is ignored.
- A scale label says what one square, or hex, of the drawn grid covers.
- Its numbers and its look are in its own KDL files, and nowhere in its code: `levers.kdl` is what it aims at and allows, `look.kdl` what
  it draws. Each line says what it does. A lever that is missing or misspelt is an error naming the file and the line's name.

## Changing one

A lever that shapes ground or a layout (`terrain/levers.kdl`, `settlement/levers.kdl`) moves places the setting is written on: after
it, run `python3 tools/validate_setting.py`, which names each request and approved design the change no longer meets. One in a
`look.kdl` changes the drawing alone.

osr-vtt, the virtual tabletop, runs a copy of the dungeon and terrain modules, taken by its own `npm run atlas`. A change made here reaches
the table at the next copy.

The code is TypeScript that node 22.18 or later runs as it stands, with nothing to install or build.
