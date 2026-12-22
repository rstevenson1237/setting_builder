---
name: block-plan
description: Write a DANGEROUS block's design as a plan - the block's ground, its layouts, its rooms and the routes between them, stated in KDL and laid out by tools/plan.py. Use at step 3e for every DANGEROUS level (ready patterns joined block to block, a hub with spokes, an axis of halls, levels joined by stairs), when a plan leaves a way unrouted or misses a goal, or when changing an approved plan.
---

# Block plans

A plan is a DANGEROUS block's design at step 3e (`patterns/Region_Schema.md`). Its lines go in
`setting/region/[Code]/Design.md`: the block's `Design` line, then `Layout`, `Room` and `Route` lines, and a `Void`
for ground no room or passage takes. `tools/design.py solve` and `accept` hand the block to `tools/plan.py`; the
`block-design` skill says how a design is approved, applied and changed.

## A level of blocks

A block holds one interesting design of 7 to 17 rooms, and a level or a complex is blocks joined to one another. The
choice at each block is which pattern suits it; the routing is between blocks, and is read off their diagram.

```kdl
Design X.a pattern=gate locations="X.1, X.2, X.3, X.4, X.5, X.6, X.7" xyz="-90,-195,0"
Design X.b pattern=quarters turn=90 locations="X.8, X.9, …" xyz="0,0,0"
Route X.a ends="X.a, X.b"
```

1. Pick each block's pattern below by how it plays, turned if that suits. The block's locations take the pattern's rooms
   in the order its file lists them; with fewer locations its last rooms are left out. A `Room` line for one of its
   codes changes that room's shape or size, and any other `Route` adds a way.
2. Stand the blocks so those to be joined share a border: `xyz` is a block's centre, z its floor, and a pattern's
   `outline` its size.
3. Join them, one `Route` a way. A block as an end takes whichever of its pattern's ways out faces the other block, or
   for a block above or below, its stair; name the room where another suits, first where the way should cross the border
   level with it. A way in from outside names its room: `ends="X.1:south, X.a:south"`.
4. `python3 tools/diagram.py [Code …]` draws and counts the blocks before anything is solved. Every block wants two ways
   out, every level two ways to others, and the whole a loop that climbs one stair and comes down by another. Mark a way
   `locked` or `secret` and see what still goes round it. Mend the diagram, then solve: the maps draw these same lines.

| Pattern | Rooms | What it gives |
|---|---|---|
| `gate` | 7 | a guarded way in, and the guards' own way round it |
| `nave` | 15 | a great hall in plain view, an aisle down each side, a back door to the sanctum |
| `rings` | 17 | bands of rooms round a sealed heart, no door facing the next |
| `quarters` | 17 | four knots of rooms round a crossing, each a way past the middle |
| `chapels` | 9 | a hub with four ways, and a ring of small rooms round it |
| `cloister` | 9 | a ring of rooms round an open court that shows whoever crosses it |
| `streets` | 13 | two streets, three cross streets, islands of rooms between |
| `back-way` | 12 | a hall of rooms with a service way behind one side |
| `suites` | 10 | two chains of rooms, deeper and deeper, joined by a hidden door |
| `caves` | 7 | a great cave ringed by lesser ones, with crawls from each to the next |
| `cleft` | 8 | a chasm with rooms on both sides and two crossings |

Where none fits, write the block's own lines, below. A new pattern is a file in `patterns/` written the same way: rooms
`P.1` on, the ones other rooms depend on first, a `Route` to `P.a:[side]` for each way out, and one to `P.b` with
`stair=down` and `P.c` with `stair=up` for its stairs.

## Solving

Every place, facing, side and length is a goal. The solver keeps a plan that routes every way over one that meets
a goal, and says each goal it missed: read the report before showing the map. A way that finds no path first gives up
its own walls, then joins a passage from its other end where that joins no room the way does not (never at a door
or on a spoke), then is routed first and every way again; only then does the whole plan set its goals aside - sides,
facings, lengths, then a larger block, then passages that cross. A level of many rooms wants a block no larger than
its fill asks: spare ground spreads the areas to the edges and lengthens every passage.

## The lines

All sizes and places are feet; x east, y north of the parent's centre. Rooms stand on the map's 10 ft squares.

- `Design` - the block: `xyz` its place in the region (z its floor), `outline` its ground (`rect W L`, `circle R`,
  `poly …`), `fill` the share the rooms should cover, `facing`/`side` where it keeps to, `width` its passages (5 or 10).
  `fill`, `pad` and the other settings come from the region's `design` line in `BRIEF.md` where the Design states
  none; the drawn level comes as near the brief's `footprint` as a readable layout allows, and the validator warns
  where it misses by more than a square or a tenth.
- `Layout` - rooms set against one another and placed as one, by `arrange`:
  - row, column, grid (`cols`): in line; `gap` between them (0 shares walls, with doors).
  - spine: a hall with its rooms down both sides. ring: a hub with its rooms on its eight points; a diagonal room
    of a curved or cornered hub and shape is reached by a straight spoke.
  - split: a dense block, its `width` by `length` cut into rooms of every size sharing walls, a door to each and
    `loops` of the rest. court: rooms round a yard, `depth` deep, a door from each to the next all the way round.
    split and court size their own rooms (each a rect).
  - radial: rooms spread evenly round a hub over `sweep` degrees about `bearing`, each on its own straight spoke.
  - cluster (where unset): each room set against one already placed.
  `entry` is the room a route to the layout reaches, and a spine's hall or a ring's or radial's hub.
- `Room` - a location, opening with its code; or rooms no location holds, opening with the block's id, with `count`.
  Each of those is a part of the location it opens off - the nearest reached through such rooms - labelled with that
  code and a letter (M.53a), written by `accept` as a `Part` line and by step 4b as a Feature of that location's
  write-up. No route names a part: only its location's own doors lead to it.
  `layout`, `width`, `length`, and `xyz` or `facing`/`side` within its parent. `shape`: rect, hall, round, oval,
  octagon, hexagon, diamond, cave or organic (rough and smooth irregular), apse (rounded at the end away from its
  facing), ell, cross or irregular (cut back at its corners, the same way each time for the same room). A door
  stands only on a straight stretch of wall: a curved room shares no wall with another, and is met near a side's middle.
- `Route` - a way with two or more `ends`. An end is a location, a layout, the block itself (a way off the map at
  its edge) or a location of another block (a passage toward it, or a stair where its floor is higher or lower).
  `:facing` after an end is the wall it leaves by - a layout's or block's outermost on that side - and `:side` the
  half of it. `length` is short, long, a count of 10 ft squares, or `"N feet"`, of the first two ends; a further end
  branches off the passage. `kind=door` sets the first two ends against one another, a door in their shared wall.
  `door` gives each end's door, one kind or one an end. `style=natural` gives it rough walls. `line=straight` between
  two edges of the block is a cleft, laid before any room: rooms keep off it and passages cross it.
- `Void` - ground no room or passage takes.

Passages run on the 10 ft squares, straight or on the diagonal where that is shorter, never cutting a room's
corner; `diagonals=no` on the Design, or `diagonal=no` on a Route, keeps them to straight runs.

The examples in `examples/` and the patterns in `patterns/` are each solved by the validator: start from the one closest to the level.

## Order

1. Write the plan from the region's brief node, `Seed.md` and `Locations.md`, each room sized for what its location
   is. `python3 tools/plan.py solve --file F.md` tries a plan outside the setting;
   `python3 tools/design.py solve [Code]` solves the region's and draws it.
2. Read the report: `UNROUTED` and `goal missed` lines say what to change - a larger outline, a facing that
   fights another, a length the ground cannot give. A note says which goals were set aside to route every way.
3. Show the user the drawing; `python3 tools/design.py accept [Code]` writes the `Place`, `Link` and `Part` lines.
   Once approved the plan is solved again exactly as accepted, and `python3 tools/design.py apply [Code]` writes its
   places into the tables at 4a.
4. A stair's room is held over the room it meets on a placed level. Plan the first level of a chain with `--free`,
   then place its neighbours from it.
