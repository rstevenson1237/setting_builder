# Map Judgement Check - 2026-12-20, the Island sheet shown by its regions, each WILD region's own map

I drew the maps with `python3 tools/maps.py draw --out _maps --fit 1600x1600px` and read every sheet,
WILD region and block map whole, beside each region's seed, `BRIEF.md` lines and the write-ups of the
places named below. I read the ground under each location's mark with `map facts --at`. I did not draw
the 110x150mm pass.

Confirmed on every item: A.b, A.c, J.a.

## Sheet Island
- Its edges keep the genre: C's ground is 84% sand, so the wreck coast is drawn as ten miles of desert
  inland of its beaches, where the seed asks for "beaches, sea cliffs and caves". Source: BRIEF.md C
  `ground sand` (the share applies over the whole area).
- It is what its seed says: A's great wall across the peninsula's neck is not drawn. Its gate (A.1) and
  east end (A.3) are on the sheet only as A's location marks. Source: tools/maps.py (no wall on a sheet).

## Region B
- It is what its seed says: the swamp stands 300 to 500 feet up, and B.8 "The Last Dry Rise" at 600 feet
  in forest. BRIEF.md asks no height for B, so the generator lifts it with D's hills. Source: BRIEF.md B
  `ground` (no `height`).

## Region C
- Each location lies where its write-up says: the wrecks C.5, C.6 and C.7, the reef gap C.9 (and the way
  into the drowned galleon) and the mer caves C.4 are on dry sand, about a mile inland of the water. The
  pirates' cove C.2 is a mile from the sea as well. Source: C/Locations.md xyz, and tools/maps.py place
  (land regions are kept half a square in from the coast).
- Each location lies where its write-up says: the wave-cut sea arch C.8, the shore path C.1 and the
  lookout cliff C.10 lie three to five miles inland, on flat sand. Source: C/Locations.md xyz.
- Labels and marks read: C.9 and C.7 lie 0.2 miles apart and their keys overlap. Source: C/Locations.md
  xyz.

## Region D
- It is what its seed says: D.8 "The Ravine Falls" lies nearly 3 miles from any river. Every location
  in "ridges and ravines" reads as flat ground. Source: BRIEF.md D (no `river` line), artgen (a
  one-mile square smooths a ravine away).

## Region E
- It is what its seed says: no river is drawn in E. E.8 "The Slow River" lies almost 6 miles from the
  nearest one. Source: BRIEF.md E (no `river` line).
- Labels and marks read: E.1 and E.5 lie a quarter mile apart, and their keys touch. Source:
  E/Locations.md xyz.

## Region G
- It is what its seed says: no crater is drawn. The rim G.3 and the floor G.6 both stand at 1,100 feet
  on flat scrub, where G.6 is "sunken" below the rim. Source: BRIEF.md G (no hollow asked), artgen.
- Each location lies where its write-up says: G.7 "The Windward Point" juts to the sea and G.1 "The
  Shore Track" is cliff-edged, but both lie 3 miles inland at 1,000 feet. Source: G/Locations.md xyz.

## Block A.a
- It is what its seed says: a band of deep water runs diagonally through the stockade, and the guest
  house A.4, the market A.5 and the ancestor house A.9 stand in it. A.2 "The Lagoon Beach" is drawn as a
  gatehouse, not a beach. Source: A/Blocks.md A.a xyz (the village sits on the sheet's coastline), and
  tools/maps.py (a Gate is drawn as the wall's gate).

## Block F.a
- It is what its seed says: the whole village, wall and all, stands in shallow water. A stone curtain
  wall with four gatehouses rings it, where the seed asks for stilt-houses at a river mouth. Source:
  F/Blocks.md F.a xyz (on the river mouth), and tools/maps.py (a block with no `wall` gets a curtain).
- The block keeps its shape: F.7 "The Hunters' Camp" is inside the village, where BRIEF.md puts it "up
  the river". Source: F/Locations.md and F/Blocks.md.

## Block HA.a
- Every way reads as itself: HA.10 to HB.1 is drawn as "Stairs down", but the Connection is a winch
  rope. Source: tools/plan.py (a climb is drawn as a stair whatever its type).
- It is what its seed says: the terraces and the open stair of the pyramid's top are drawn as rooms cut
  into rock. Source: tools/plan.py, artgen dungeon (no open ground).

## Block HB.a
- Every way reads as itself: HB.1 to HA.10 is drawn as "Stairs up", not a rope. The locked banded door
  HB.8 to HB.9 is drawn the same as an unlocked door. Source: tools/plan.py, tools/maps.py.
- Floors read apart: HB.8's floor runs on without a wall into the passage to HB.13 and HB.14. Source:
  tools/plan.py.

## Block HC.a
- Labels and marks read: HC.7 "The Emperor's Bier" carries a throne symbol, not a bier. Source:
  tools/maps.py `MYSTERY_MARK`.

## Block I.a
- It is what its seed says: the galleon is a column of rectangles cut into rock, not a hull. The
  flooded hold I.4 has no water drawn. Source: tools/plan.py, artgen dungeon.

## Open Items
- Move C's wrecks, reef gap, mer caves and cove onto the reef and shoreline, and its arch, shore path
  and cliff to the coast. Lower C's sand share so its interior is not desert. Source: C/Locations.md,
  BRIEF.md C.
- Move G.7 and G.1 to the windward cliffs, and ask for a hollow at G.6 below G.3. Source:
  G/Locations.md, BRIEF.md G.
- Add a `river` line for E through E.8, and for D through D.8. Source: BRIEF.md.
- Give B a low `height`. Source: BRIEF.md B.
- Put A.a's stockade on land with A.2 at the water's edge, and draw A.2 as a beach. Source:
  A/Blocks.md, tools/maps.py.
- Put F.a on the bank beside the river mouth, give it a palisade, and move F.7 up the river. Source:
  F/Blocks.md, F/Locations.md.
- Draw the great wall across A's neck on the sheet. Source: tools/maps.py.
- Draw a Rope Connection as a shaft, not a stair, and mark locked doors. Source: tools/plan.py,
  tools/maps.py.
- Give HC.7 a bier mark. Source: tools/maps.py.
- Draw the galleon as a hull with water in its flooded rooms, and HA's terraces as open ground. Source:
  tools/plan.py, artgen (report upstream).

## Owed to a tool
- A location whose write-up names the sea, a reef, a shore or a cliff, with its mark more than half a
  square from water - tools/validate_setting.py
- A block whose map has water under a building - tools/maps.py `write_blocks`
- A Connection of type Rope drawn as a stair - tools/validate_setting.py
