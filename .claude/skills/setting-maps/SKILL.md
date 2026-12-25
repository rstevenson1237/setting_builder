---
name: setting-maps
description: How this framework draws its maps with artgen - the sheets, each region's ground (an island's is designed first, by the terrain-design skill), a DANGEROUS block as a dungeon and a SAFE or WILD block as a settlement - all built from the tables by tools/maps.py, and what it writes into each artgen file and why. Use when a step places regions, writes Ground.md, applies a design or draws maps; when a map looks wrong or the validator reports one; when changing tools/maps.py, plan.py or dungeon.py; when something artgen draws should be reported upstream; or when upgrading artgen.
---

# Maps

The tables, `setting/Brief.md` and `setting/Maps.md` are the source; `templates/setting/Maps.md` says what each map option does. Every map file is built from them, is never
committed and is never edited by hand: a wrong map is fixed in a table, a `setting/Brief.md` or `setting/Maps.md` line or
the converter, then built again.

## Building

| Step | Command | Writes |
|---|---|---|
| 3b | `python3 tools/terrain.py solve [--out DIR]` (the `terrain-design` skill) | each landform's `at` and `turn` in `setting/Terrain.md`, and the design's drawing |
| 3b | `python3 tools/maps.py place` | `setting/Sheets.md`, `setting/[Sheet].json`, each region's `outline`, a WILD region's `elevation` |
| 3b, 3g | `python3 tools/maps.py ground` | each placed region's `Ground.md` |
| 3e | `python3 tools/design.py solve`, `accept` (the `block-design` and `block-plan` skills) | a designed block's places, in `Design.md`; `apply` writes a SAFE or WILD location's into `Locations.md` |
| 4a | `python3 tools/design.py apply [Code]`, then `python3 tools/space.py settle [Code]` | each DANGEROUS room's `xyz`, size and shape, each block's `outline` |
| 3b, 3g, 4a | `python3 tools/space.py settle` | the `xyz` each region, block and location owes, from the master map's centre at the sea |
| any | `python3 tools/maps.py draw [--out DIR]` | `setting/region/[Code]/[Block].json`, and the SVGs with `--out`: each sheet, each WILD region's and each block's; a DANGEROUS region's planned blocks of one floor are one map, `[Code].json` |

A request `place` or `map check` reports unmet goes to `setting/Brief.md`, `setting/Maps.md` or `setting/Terrain.md`, not to a new seed. The
validator and both builders' `--check` run every map through artgen; their findings name the
step that fixes them.

## The engine

- `tools/artgen/` is artgen's `maps` module. Its CLI is `node tools/artgen/artgen-maps.js`,
  always with `--file <path>`: this repo has no `art/` project, so the steps of artgen's skills that need one
  (`new <id>`, `brief`, `version`, `review`, `approve`, `ui`) do not apply. The converters call it through `maps.artgen()`.
- What a file can say: artgen's `dungeon-map`, `dungeon-design`, `settlement-map` and `terrain-map` skills, and
  `schema <kind> --keys` for how each key behaves (`schema dungeon --checks` for the ids `check` gives).
- To read a map without drawing it: `dungeon facts`, `map facts --at x,y`, `check`, each with
  `--json`. To look at one: `render --file F --format png --out <scratch dir>`, then view the PNG.

## What the framework writes, and why

**A DANGEROUS block's map** (`plan.block_map`) is its approved plan's solve, so a block with none is not drawn; the
plans of one floor are drawn together (`maps.drawn_blocks`), each way across a border one passage:

| Key | What, and why |
|---|---|
| `scale.perCell` | 5 ft a cell, so a 10 ft passage is `width: 2`. |
| `rooms[]` | Each room where the plan put it, in its shape: `rect`, `circle`, `cave`, `octagon` (`cut` 1/(2+√2), so a square one is regular), `hexagon`, or `points` for any other. `number: false`: the code alone labels a room; a part's label is its location's code and a letter. |
| `corridors[]` | Each passage along the squares it was routed on, `origin: "plan"`: a branch joins its trunk as `{corridor}`, a way off the map is an `exit` end, and each end's door is the kind the tables' Connection gives it. |
| `connections[]` | A door or opening where two rooms touch. |
| `rooms[].exits` | Each stair out of the block, by a wall of its own, with a note naming the way; a Rope, Ladder, Chute or Lift (`plan.SHAFT`) a `shaft-up` or `shaft-down`. |
| `rooms[].fill`, `flooded` | `open` for a room its Dressing says is `open`, water over one it says is `flooded`. |
| `hulls`, `style.rock` | A block whose Design states a `bow` is a ship: a hull round its rooms in open water, with no `bounds`, the sheet fitted to it (`plan.afloat`). |
| `grids` | A block set at an `angle` has its grid turned with it. |
| `areas[]` | Each `Rock` of the block, as rock. |
| `overlay.symbols` | `maps.furnish`: a trap inside a room by the door of each way holding a Hazard; each Mystery, Hazard and Reward as the symbol its type names (`maps.MYSTERY_MARK`, `HAZARD_MARK`, `CONTAINER_MARK`), where its `at` and `against` say, else by rule, clear of the rest and of a small room's code. |
| `legend` | The key of the symbols drawn. |
| `bounds` | The plan's ground. |
| `grid.size` | Cells to a square, from `setting/Maps.md`'s `scale` line (`maps.squares`), as on a settlement and a region's stretch of its sheet. `maps.render` writes it in the scale's label, which artgen gives for a cell. |
| `style`, `grid.clip` | `setting/Maps.md`'s dungeon look over `wall: 2.5` and `hatch: full`; the grid on the floors, or over the sheet where it says `squares=sheet`. |
| `furniture.place` | `outside`, so the scale bar and legend stand off the map, in a band `maps.fitted` sets beside or below it to suit the render's box. |

A stated place reads out as `maps.place_said` gives it, and a door or stair's as `maps.wall_said`: the site and PDF
add the second to each exit (`site_common.exit_text`).

The validator reads the file back with `dungeon check --errors <ids>` (the ids are `dungeon.FAULTS`; `dungeon.SEEN` the
warnings it passes on) and `dungeon facts` (each passage's `path`, its doors, `unreached`, each room's `exits`), held to
the tables' ways. The location cuts are `render --room CODE --margin N`.

**A SAFE or WILD block** (`maps.settlement_map`): `kind: castle` with the block's own walls where it has them, rather than
the engine's; each location as a `buildings[]`, `areas[]`, `water[]` or `roads[]` entry by its type and the words of its
name, a Gate as the wall's gate; the home sheet's terrain map as the `underlay`, and the region's ground as the
settlement's. With an approved design (`maps.laid_map`): its wall, gates, streets, places and homes as its seed laid them (`tools/settlement.py`), its `Plot`s as
the ground in place of the underlay. Designed blocks within `maps.NEIGHBOURS` of one another are one map, `[Code].json`, a lane joining the gates each opens toward the other. A block of another region that stands through the region's ground (`maps.breaking`), as
the pyramid's tip through the sand, is an open `square` with its code, which the design's streets and fabric keep off.

**What is shown** (`maps.view`): a sheet file keeps every mark, and `setting/Maps.md`'s `show` line says what the site and PDF show of it: by default a sheet with its regions alone - each
region's code and name at the heart of its area, its border dashed round it, and each way into a DANGEROUS region by that
region's code - and each WILD region as its stretch of the sheet with its own locations keyed. A SAFE or DANGEROUS region
is shown by its block maps. Where the terrain `look` states `hexes`, `maps.hexed` turns the sheet (and, without `wild=smooth`, each
region's stretch of it) into an artgen hex map as it is drawn: the ground is generated the same, each hex takes the icon closest to
it, and `woods=jungle` sets each wooded hex's icon to its jungle one, which artgen never picks. The sheet file stays on
squares, so placing, `facts` and the underlays do not change. A sheet drawn for its hexes wants a `hexes` no larger than its
smallest reef or islet: `map hexes --file F --json` lists each hex and its ground. The virtual tabletop is handed the same maps on the same squares, with their ground alone, a region drawn in hexes as those hexes with its rivers,
roads and border as lines, its locations keyed beside
it, and a SAFE region's stretch of the sheet too where a location stands in no block (`tools/tabletop.py`).

A sheet with a `ground` is painted that terrain, then each region's ground over its area, with no generated river.
A sheet with `land=island` is its `setting/Terrain.md` alone (`terrain.Terrain.requirements`): the sea, each region's
ground, each landform's pieces, then the heights and the rivers, each asked for as an artgen `require`, so the seed gives only
the shapes between. artgen lays water first and land over it, and a height asked for over water raises land there, so no
height reaches the sea. A region's outline is the ground the design gives it.
A region's `wall` line is drawn on the shown sheet (`maps.edge` carries it to the region's edge). A region's outline reaches over the water to each of its places that
lies there, as a wreck on a reef. A settlement's underlay leaves out the sheet's rivers, roads and contours (`maps.BARE`):
at a mile a square each lies far from its true line. Its shore is the sheet's own, so a village by
the water has its Block's `xyz` set by that shore.
An underground place's rock edge is its Block's `wall="cavern"`.

## When artgen is wrong

Gaps already reported are image_tools' issues labelled `artgen-feedback`. For a new one:

```sh
node tools/artgen/artgen-maps.js report --file setting/region/G/G.a.json --note "what is wrong" --made-by "python3 tools/maps.py draw"
```

It writes `artgen-feedback/<date>-<id>/` (ignored by git): the file, the render, the versions,
`case.md` and `ISSUE.md`, and sends nothing. Show the user; only when they agree, run it again
with `--issue`, which opens the issue on the artgen repo with `GH_TOKEN` or `GITHUB_TOKEN`, or
prints a link without one. A cloud session's token is not one GitHub's API takes (it answers 401):
there, give the user the link, with `ISSUE.md`'s body to paste where it is too long for one. That repo
turns each report into a consumer fixture each release is tested on.

## Upgrading artgen

```sh
npx -y github:rstevenson1237/image_tools#artgen-dist-v<version> update --no-scaffold --notes <scratch dir>/notes.md
```

Pin the release tag. The installer replaces the files it installed, keeps any edited here, writes its section of
`CLAUDE.md`, and with `--no-scaffold` makes no `art/` project. Before it, keep the validator's output and a site build
and the block maps (`maps.py draw --out`); after it, run the validator, `space.py` and both `--check`s, and compare the
maps. Commit the install alone. Then read the release notes for anything the framework now does round a fault the engine
fixes, try it without the workaround, and drop the workaround where `check` finds no more. A settlement's
seed may lay it out differently under a new engine: the validator names each place that moved, and the design is solved and accepted again. Map caches key on the bundle's
hash (`maps.BUILD`), so a new build draws everything again.
