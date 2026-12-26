# Phase 2 - osr-vtt on the atlas

osr-vtt takes four things from the `artgen-mapgen` package. Each gets a home, and the package goes.

| It takes | For | Becomes |
|---|---|---|
| `layoutDungeon` | drawing and walking a setting's dungeon from its region file | **Nothing.** The region file says the level as drawn: its floors, passages, inner walls and doors. `tools/tabletop.py` writes them from the dungeon module, whose `facts` gains them. |
| `newDungeon`, `generateDungeon` | "Make one for me", a dungeon | A **generator** module under osr-vtt: given rooms, caves, loops, doors and a seed, it owes a level the dungeon module's `check` finds nothing wrong with. No setting uses one, so it lives there. |
| `newMap`, `generateMap`, `hexMap` | "Make a region" | The **terrain** module, with its `levers.kdl` and `hexes.kdl`. |
| the symbols of both kinds | the symbol tray and the hex sites | `content/symbols.kdl` and `content/sites.kdl` hold each drawing beside its label. |

## What the two repositories share

The dungeon and terrain modules and `shared/` are written once, here. osr-vtt keeps a copy in `src/atlas/`, brought by a script that names the
commit it came from; a test there fails where the copy was edited by hand. Its KDL comes with it, so a lever turned here reaches the table at the next copy.
The modules read their KDL through one function, `shared/levers.ts`'s `levers`: the one line a browser build answers in its own way.

## Order

1. The region file's version 3 carries the level as drawn. osr-vtt reads versions 2 and 3, and merges first; then `tools/tabletop.py` writes 3.
2. The generator, terrain and symbols move; the package, its notices and its test go.
3. Every map made from a kept seed, and every region file of the three settings, is compared before and after.

## Open

- Whether a seed must make the same dungeon and region as before. A saved map is kept as it was drawn, so only making it again from its seed would differ.
