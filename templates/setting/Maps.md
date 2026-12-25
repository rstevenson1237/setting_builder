# Maps.md

## Purpose
The setting's map configuration: the terrain sheets, the scale each kind of map is drawn at, which maps the site and PDF
show, the climate their ground is generated in, and the look of each kind of map.

## Context
```kdl
template scope="setting" writes="setting/Maps.md"
```

## Instructions
Start from the Template: `python3 tools/templates.py start` copies it to `setting/Maps.md`. It states every option at
its default, but for the example `sheet`. A key left out takes its default; a look's, artgen's own drawing.

**`origin`** - the master map: the sheet whose centre at the sea is (0,0,0), x east, y north, z up, in feet. Without
one, the regions state their places from a point of their own.

**`sheet`** - one line per terrain map, opening with its name. A DANGEROUS region is on none.

- `square` - the ground one square covers, a distance: `"1 miles"`, `"25 yards"`. At 60 feet or less it draws as a local map.
- `extent` - `"W by H unit"`.
- `regions` - the codes it holds. A region on two sheets is at home on the finer.
- `ground` - optional: the terrain it is wherever no region's ground reaches.
- `land` - optional, in place of `ground`: `island`, land in a sea, whose coast, regions and landforms are designed
  first, in `setting/Terrain.md` (step 3b).

**`scale`** - the ground one square of the grid covers, by map kind, on the site, in the PDF and on the virtual tabletop
alike. It changes the squares alone: every place, size and distance stays. A whole sheet's squares are its own `square`.

- `dungeon`, `settlement` - any number of 5 feet, `"5 feet"`, `"10 feet"`. Rooms and passages stand on squares of 10 feet, so on
  larger ones walls fall inside a square and the tabletop's arrow keys stop at some doors and passages.
- `region` - a SAFE or WILD region's own stretch of its sheet: `sheet`, the sheet's `square`; or a distance that divides that
  `square` or is a multiple of it, `"0.5 miles"`. Finer squares keep close locations apart on the
  tabletop. Where the terrain look draws the region in `hexes`, the hex is its scale.

**`show`** - what the site and PDF hold beside the block maps, which are always drawn.

- `sheets` - `regions`: each sheet whole, with each region's code, name and border and the ways into the dungeons;
  `locations`: the same sheet with every location's mark and key; `none`: no sheet.
- `wild` - `yes`: each WILD region's stretch of its sheet, its locations keyed; `no`: none, so `sheets=locations` is
  where they are found.
- `elevation` - `yes`: the setting from the side, every level from floor to roof and the ways between; `no`: none. It
  suits a setting that goes deep more than one that spreads wide.

**`climate`** - what a sheet coarser than 60 feet to a square is generated from. A change moves nothing until
`python3 tools/maps.py place` draws the sheets again.

- `snow`, `desert` - `no` draws rock in place of snow, and scrub in place of desert, on a sheet with neither `ground`
  nor `land`; `yes` leaves them where they fall.
- `moisture` - 0 to 1, dry to wet: how much of the ground is forest and marsh.
- `roughness` - 0 to 1: how broken the ground is.
- `relief` - 0 to 1: how much higher the hills stand than the low ground.
- `rivers` - 0 to 20: how many are generated. A sheet with `ground` or `land` has only those asked for.

**`look`** - one line per map kind, how every map of that kind is drawn.

- `dungeon` - `hatch` (`band`, `full` or `none`), the hatching round the rooms; `rock` (`hatch`, `solid` or `none`), the
  ground between them; `squares` (`floor` or `sheet`), whether the grid is on the floors alone or over the whole sheet, as
  graph paper; `wall`, the stroke, 0.2 to 4; `numbers` (`badge` or `plain`); `doors` (`bar` or `square`);
  `preset` (`dark` or `blueprint`), a whole look at once; and the colours `rock-color`, `floor`, `ink`, `grid` and
  `wall-color`, each `"#rrggbb"`.
- `settlement`, `terrain` - `theme` (`color` or `bw`).
- `terrain` also takes `hexes` - `no`: smooth ground with contours, on squares; or the ground one hex covers, side to side, as
  `"1 miles"`: a classic hex map, each hex an icon fitted to its ground, on every whole sheet whose `square` is in that unit.
  Ground smaller than half a hex is lost. It changes the drawing alone: every place, border and distance stays. Beside it,
  `woods` - a wooded hex's icon, `forest` or `jungle`; and `wild` - each region's own stretch of the sheet in the same `hexes`,
  which the virtual tabletop opens as hexes to paint, or `smooth`, which it opens as a picture.

## Template
# Maps

This setting's maps: the sheets, what the site and PDF show, and how they are drawn.
`templates/setting/Maps.md` says what each line takes.

```kdl
maps {
  origin Country
  sheet Country square="1 miles" extent="24 by 24 miles" regions="A B"
  scale dungeon="10 feet" settlement="10 feet" region=sheet
  show sheets=regions wild=yes elevation=no
  climate snow=no desert=no moisture=0.6 roughness=0.3 relief=0.2 rivers=2
  look dungeon hatch=band rock=hatch squares=sheet wall=2 numbers=plain doors=bar floor="#ffffff" ink="#000000" grid="#a9b8c4"   // black and white on graph paper
  look settlement theme=color
  look terrain theme=color hexes=no woods=forest wild=hexes
}
```
