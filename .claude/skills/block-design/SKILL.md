---
name: block-design
description: How this framework designs a block before its tables are written - step 3e - from its locations, laid out, drawn and approved by the user, so Connections.md, Blocks.md and Dressing.md follow the picture. Use at step 3e, when designing a SAFE or WILD block as a settlement, when changing an approved design, or when the validator reports a design and its tables disagree. A DANGEROUS block's lines are the block-plan skill's.
---

# Block design

Every DANGEROUS region, and any other region whose `setting/Brief.md` node has a `design` line, is designed here, at
step 3e, once its `Locations.md` stands. The design file is `setting/region/[Code]/Design.md`
(`patterns/Region_Schema.md`, `templates/region/Design.md`). A DANGEROUS block is a plan: the `block-plan` skill
says how its lines are written and solved. A SAFE or WILD block is a settlement, below.

## Order

1. Read the region's `setting/Brief.md` node (`python3 tools/validate_setting.py --brief [Code]`), its `Seed.md`, its
   `Locations.md` and `setting/Genre.md`. Ask the user only what they leave open, three questions at most.
2. Write `Design.md` without places: a `Design` per block, then the lines that state it.
3. `python3 tools/design.py solve [Code] [Block]` lays it out and draws it. Show the user the drawing and what
   the solve reports.
4. `python3 tools/design.py accept [Code] [Block]` (`--seed N` for a settlement) for the one they pick. It writes
   the places, ways, seed and score. `approved` is the user's word and nothing else sets it.
5. `python3 tools/design.py apply [Code]` writes an approved design's places into the tables: a SAFE or WILD
   location's into `Locations.md` now, and its block's into `Blocks.md` once step 3f has written it, a DANGEROUS room's into `Dressing.md` at step 4a. Steps 3f and 4a write
   the rest to agree: `python3 tools/design.py check [Code]` says what still differs and which step owes it.

## A settlement

Most things done in a safe place need no roll, so nothing in it should be hard to find. Design instead for who sees a stranger arrive, which places
overlook one another, where each errand is done and where trouble gets in.

```kdl
Design X.a slot="mouth.head" xyz="-250,0" outline="poly -200,235 150,235 160,-190 -200,-190" locations="X.1, X.2, …"
Layout X.a id=quay pattern=market-green locations="X.5, X.4, X.1" from=north to="X.2" homes=7
Street X.a id=crossing kind=lane from=quay to="X.b"
Fill X.a locations="X.2" width=25 length=25 facing=south
Watch X.a from="X.5" to="X.3"
Plot X.a kind=river line="215,700 230,60 300,-700" width=70
```

1. Cut the place into blocks: a village, a bank of a river, a quarter of a city. Its `slot` is the landform it stands at
   (`python3 tools/terrain.py slots X`), its `xyz` how far from there; blocks within 1,000 feet are drawn on one sheet.
2. State its ground before its buildings: a `Plot` for each water, beach, garden or bluff the text names, and an `outline`
   that keeps off the water and that nothing leaves. Its water lies the way its sheet's does.
3. Choose layouts from the table, by what they do in play, and give each its locations in the pattern's order. A `Layout` is a street
   of its own `id`; `from` and `to` join it to a gate, another layout's street or a side of the wall, and `homes` sets how many houses line it.
4. Add what no layout gives: a `Fill` for a place's size, a Gate's `facing`, or a place `outside` the wall, with its `xyz` where it must stand on one
   spot; a `Street`; a `Watch` for each open line play relies on; a `Tie`, a bearing or a distance the solver weighs. A `Street` `to` another
   block, stated in both, is the way between them, a bridge where it crosses water.
5. Pin as little as possible. The first location stands at the block's centre and a Secret where its `Fill` says; every other place pinned is one the solver cannot move out of the way.

| Pattern | Places | What it gives |
|---|---|---|
| `waterfront` | a landing, two on the street above it | strangers by water seen before they step ashore |
| `market-green` | market, inn, the house that rules | bed, bargains and hearing in one place |
| `compound` | the house that rules, its guard, its shrine | power, arms and the dead together, no home between |
| `gate-yard` | a gate, its watch, an inn | a stranger stopped and looked over |
| `workshop-row` | up to four trades | one walk to buy, hire and mend |
| `homes` | one, or none | where the people sleep, and who a raid hurts |

`solve` lays out twelve seeds, takes ten from a hundred for each fault the engine reports, and names them:
a building in the water or across the wall, a `Watch` something blocks, whatever leaves the `outline`. Where no seed holds everything, give the ground more room or
state less. A city's gridded streets cross where one `crosses` the other; a `Fabric` with a `share` lines a street with buildings round what stands there.
A new pattern is a file in `layouts/`: its `Location` types, its lines over `P.1` on, and its street `main`; the validator lays each out alone.

## When a design changes

Edit the lines, solve and accept again. `accept` clears `approved`, so the user approves it again,
and the validator names each table line that now differs. Re-run step 4b for each write-up whose
directions or neighbours changed.
