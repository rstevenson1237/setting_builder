# Map Judgement Check - 2026-12-20, after the fixes to the island's places and the map tools

I drew the maps with `python3 tools/maps.py draw --out _maps --fit 1600x1600px` and read every sheet,
WILD region and block map whole, beside each region's seed, `BRIEF.md` lines and the write-ups of the
places named below. I read the ground under each location's mark with `map facts --at`. I did not draw
the 110x150mm pass.

Confirmed on every item: Region B, Region C, Region D, Region E, A.a, A.b, A.c, F.a, HC.a, J.a.

## Sheet Island
- Its edges keep the genre: C's ground is still about 85% sand, so the wreck coast is a broad beach
  plain inland of its shore. Asking for grass instead covers the coast in forest and misses C's
  height, and a lower sand share changes nothing. Source: artgen terrain generation for the seed.

## Region G
- Labels and marks read: the crater rim G.3 and the crater floor G.6 lie 0.7 miles apart, and their keys
  crowd together. Source: G/Locations.md xyz.

## Block HA.a
- It is what its seed says: the terraces HA.1, HA.3 and HA.5, the court HA.4 and the roofless shrine HA.8
  are drawn as rooms cut into rock. Source: artgen dungeon has no open-air room. A report is written at
  `artgen-feedback/2026-12-20-HA-a/` and has not been sent.

## Block HB.a
- Floors read apart: HB.8's floor runs on without a wall into the passage to HB.13 and HB.14. Source:
  tools/plan.py.
- Labels and marks read: the locked door HB.8 to HB.9 has artgen's locked mark, but the legend does not
  key it. Source: artgen (in the HA.a report).

## Block I.a
- It is what its seed says: the galleon is a column of rectangles cut into rock, not a hull, and the
  flooded I.2, I.4, I.5 and I.7 have no water drawn. Source: artgen dungeon. A report is written at
  `artgen-feedback/2026-12-20-I-a/` and has not been sent.

## Open Items
- Send the two artgen reports (a hull and water for I.a, open-air rooms and the locked-door key for
  HA.a), then draw them once artgen can - artgen.
- Wall HB.8 off from its passage - tools/plan.py.
- Space G.3 and G.6 apart - G/Locations.md.

## Owed to a tool
- A location whose write-up names the sea, a reef, a shore or a cliff, with its mark more than half a
  square from water - tools/validate_setting.py
- A block whose map has water under a building - tools/maps.py `write_blocks`
