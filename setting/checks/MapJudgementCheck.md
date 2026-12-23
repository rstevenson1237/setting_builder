# Map Judgement Check - 2026-12-23, after the island was drawn from its design

I drew the maps with `python3 tools/maps.py draw --out _maps --fit 1600x1600px` and read the sheet, every WILD
region's map, A.a and F.a beside `setting/Terrain.md`, `BRIEF.md`'s lines and the write-ups of the places on
them. The other block maps have not changed since the last check, and its findings on them are kept below. I did
not draw the 110x150mm pass.

Confirmed on every item: Sheet Island, Region B, Region C, Region G, HC.a, J.a.

## Region D
- Each location lies where its write-up says: D.12 is a high bare ridge, and its pass is drawn as forest.
  Source: the `ridge` landform, which takes its region's own ground.

## Region E
- Labels and marks read: the serpent road is straight in its write-up and bends north to the statue court on the
  map. Source: E/Stops.md.

## Block A.a, Block F.a
- It is what its seed says: Puluni stands at the lagoon's head and Lemuni at a river mouth, and neither map shows
  water. Source: Blocks.md, each block's place on the sheet.

## Block HA.a
- It is what its seed says: the terraces HA.1, HA.3 and HA.5, the court HA.4 and the roofless shrine HA.8
  are drawn as rooms cut into rock. Source: artgen dungeon has no open-air room. Reported as image_tools#92.

## Block HB.a
- Floors read apart: HB.8's floor runs on without a wall into the passage to HB.13 and HB.14. Source:
  tools/plan.py.
- Labels and marks read: the locked door HB.8 to HB.9 has artgen's locked mark, but the legend does not
  key it. Source: artgen (image_tools#92).

## Block I.a
- It is what its seed says: the galleon is a column of rectangles cut into rock, not a hull, and the
  flooded I.2, I.4, I.5 and I.7 have no water drawn. Source: artgen dungeon. Reported as image_tools#91.

## Open Items
- Draw a bare top on a ridge that wants one - a `ridge` piece, or a landform of its own.
- Bring A.a and F.a to the water's edge - A/Blocks.md, F/Blocks.md.
- Draw a hull and water for I.a (image_tools#91), and open-air rooms and a locked-door key for HA.a
  (image_tools#92) - artgen.
- Wall HB.8 off from its passage - tools/plan.py.

## Owed to a tool
- A location whose write-up names the sea, a reef, a shore or a cliff, with its mark more than half a
  square from water - tools/validate_setting.py
- A block whose map has water under a building - tools/maps.py `write_blocks`
