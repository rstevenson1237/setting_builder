# Maps.md

## Purpose
The setting's map configuration: the terrain sheets, the scale each kind of map is drawn at, which maps the site and PDF
show, and the look of the dungeons and the sheets.

## Context
```kdl
template scope="setting" writes="setting/Maps.md"
```

## Instructions
Start from the Template: `python3 tools/templates.py start` copies it to `setting/Maps.md`. It states every option at
its default, but for the example `sheet`. A key left out takes its default; a look's, the map's own drawing. A look and a
scale are part of what a new map must provide: a finished map keeps its own until it is designed again, but for `region`.

**`origin`** - the master map: the sheet whose centre at the sea is (0,0,0), x east, y north, z up, in feet. Without
one, the regions state their places from a point of their own.

**`sheet`** - one line per terrain map, opening with its name. A DANGEROUS region is on none.

- `square` - the ground one square covers, a distance: `"1 miles"`, `"25 yards"`.
- `extent` - `"W by H unit"`.
- `regions` - the codes it holds. A region on two sheets is at home on the finer.

**`scale`** - the ground one square of the grid covers, by map kind, on the site, in the PDF and on the virtual tabletop
alike. A whole sheet's squares are its own `square`.

- `dungeon`, `settlement` - any number of 5 feet, `"5 feet"`, `"10 feet"`. Rooms and passages stand on squares of 10 feet, so on
  larger ones walls fall inside a square and the tabletop's arrow keys stop at some doors and passages.
- `region` - a SAFE or WILD region's own stretch of its sheet: `sheet`, the sheet's `square`; or a distance that divides that
  `square` or is a multiple of it, `"0.5 miles"`. Finer squares keep close locations apart on the
  tabletop.

**`show`** - what the site and PDF hold beside the block maps, which are always drawn.

- `sheets` - `regions`: each sheet whole, with each region's code, name and border and the ways into the dungeons;
  `locations`: the same sheet with every location's mark and key; `none`: no sheet.
- `wild` - `yes`: each WILD region's stretch of its sheet, its locations keyed; `no`: none, so `sheets=locations` is
  where they are found.
- `elevation` - `yes`: the setting from the side, every level from floor to roof and the ways between; `no`: none. It
  suits a setting that goes deep more than one that spreads wide.

**`look`** - one line per map kind, how every map of that kind is drawn.

- `dungeon` - `hatch` (`band`, `full` or `none`), the hatching round the rooms; `rock` (`hatch`, `solid` or `none`), the
  ground between them; `squares` (`floor` or `sheet`), whether the grid is on the floors alone or over the whole sheet, as
  graph paper; `wall`, the stroke, 0.2 to 4; and the colours `rock-color`, `floor`, `ink`, `grid` and
  `wall-color`, each `"#rrggbb"`.
- `terrain` - `hexes` (`no` or `yes`): smooth ground with contours, or a hex map, each hex a square of its sheet across.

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
  look dungeon hatch=band rock=hatch squares=sheet wall=2 floor="#ffffff" ink="#000000" grid="#a9b8c4"   // black and white on graph paper
  look terrain hexes=no
}
```
