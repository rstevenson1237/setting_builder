---
name: terrain-design
description: Design an outdoor sheet's ground before any location is placed - the coast, each region's shape, the landforms on it, the ways between regions and what is seen from where - stated in KDL in setting/Terrain.md, solved by tools/terrain.py and drawn as asked by tools/maps.py. Use at step 3b for a sheet with land=island, when a wild region's map does not hold what its write-ups say, when a location needs a cove, reef, ridge or ford to stand on, or when changing Terrain.md or a landform.
---

# Terrain design

The ground is decided for what happens on it, then drawn. `setting/Terrain.md` states it (nodes in
`patterns/Setting_Schema.md`); a region is a block of the land, a landform a layout on it, a slot a place in a landform
that suits a location. The map's seed only fills in between.

```kdl
Land Isle coast="8,6 15,8 20,14 19,24 10,26 5,16"
Area X in="9,20" outline="2,14 12,14 12,28 2,28" also="grass 20%, forest 12% edges"
Landform X id=cove pattern=cove side=north-west why="the pirates see every boat"
Landform X id=reef pattern=reef side=west near="X.cove" why="wrecks only a boat reaches"
River Y through="14,12 Y.ravine.falls Y.ravine.foot 4,17"
Crossing X to=Y by="Y.ridge.pass"
Sight X from="X.cove.left-head" to="X.reef.gap"
```

## Order

1. List what play needs, region by region, from `setting/Brief.md`: what is defended, hidden, seen from afar, reached only by
   boat; where a party must choose. Each need is a landform, with it as the `why`. Two to four a region; one with no
   `why` is left out.
2. Draw the `Land`'s coast with bays and headlands where the landforms want them, then each `Area`'s `outline`, freely
   over its neighbours': the first to hold a square keeps it, so borders interlock. A border runs along something: a
   ridge, a river, a scarp.
3. Give each landform its `pattern`, and only the preferences that matter: `side`, `near`, `with`, `size`. An `Area`'s
   `pack` gathers them, its `keep` says which preference gives last, its `also` spreads other terrain over the rest.
4. Join the regions with `Crossing` lines, each through a slot or `open`. Every region wants two ways out, and the whole
   a loop, unless being cut off is the point.
5. State each `Sight` play relies on, with `rise` for a tower or a pyramid.
6. `python3 tools/terrain.py solve --out DIR` places what states no `at`, writes it in, and draws the design. Read what
   gave and the notes, mend the design, and show the user the drawing before the map is made. `--again X.cove` places
   one again; an `at` and `turn` written by hand hold it.
7. `python3 tools/maps.py place` draws the ground and reads it back. A request it reports unmet is mended in
   `Terrain.md` or the region's `ground` line, never by another seed.
8. At step 3d and in `Stops.md`, a location or stop takes a `slot`: `python3 tools/terrain.py slots X`, or the `Site`
   lines of the region's `Ground.md`, say what each suits. One that needs no landform takes a bearing and distance.
   Where a write-up needs ground no slot gives, add the landform; do not bend the text or the map.

## Landforms

| Pattern | On | What it gives |
|---|---|---|
| `clearing` | inland | a stage seen from all round: grazers, and what hunts them |
| `cove` | coast | a harbour, and two heads that see every boat |
| `crater` | inland | a rim that sees everything round a floor that sees nothing, and one breach |
| `lagoon` | coast | water for canoes and not for ships, its shores in sight of each other |
| `ravine` | inland | a quick way up when dry, a trap in rain, a bar across the hills |
| `reef` | coast | wrecks only a boat reaches, one gap to guard |
| `ridge` | border | a wall with one watched pass, and tops that see both sides |
| `river-mouth` | coast | two banks with a reason to face each other |
| `sea-cliffs` | coast | a fast high road, ledges and caves reached by rope or boat |
| `shelf` | inland | a landmark with one road up |
| `strand` | coast | the easy, open way along a shore, and a point that breaks it |
| `swamp` | inland | channels for a boat, islands for anyone on foot |

A file of `landforms/` is squares from its middle, across then out: its `Piece` lines the ground, later over earlier,
and its `Slot` lines. A new one states what play it makes in its first lines, holds only ground a sheet can raise
(sand under 75 feet, marsh under 375; rock at any height its `Piece` states, down to the water), and is held to its own slots by the validator.
