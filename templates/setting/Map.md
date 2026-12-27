# Map.md

## Purpose
What one map must do that no table says, `setting/maps/[Map].kdl`: a sheet's, before its regions' locations are placed, or a
block's or floor's, once its tables are written. The map is designed in OSR VTT to this and to what the tables hold.

## Context
```kdl
template scope="[Region Code]" writes="setting/maps/[Map].kdl"
read "setting/MAPS.md"
read "setting/region/[Region Code]/Seed.md" once="written"
read "setting/region/[Region Code]/Locations.md" once="written"
read "setting/region/[Region Code]/Connections.md" once="written"
```

## Instructions
Say what a party must be able to do, see, reach or be kept from, and leave the shapes to the designer. State nothing a
table holds: `python3 tools/mapfile.py brief [Map]` adds the places, the ways, their doors, the scale and the look. Feet
throughout, and squares on a sheet.

- `why` - one line: what a party comes for, what stands against it, and what pulls it two ways.
- `must` - what is held to the map, one a line: `loops=5`; two places `seen=`, `unseen=`, `near=`, `apart=` or a `walk=`
  from each other, with `least` or `most`; or a sentence, which the designer answers and the user judges.
- `wish` - what is good to have.
- `place` - a location's `size` in a dungeon or settlement, by feet or `tiny` to `huge`; in a dungeon `sky=yes`, a room under
  the sky, or `water=yes`, one with water over its floor; its `side` of a settlement's walls,
  `inside`, `outside` or `below`; the ground it stands `on` outdoors, and the `least` or `most` feet above the sea.
- `region` - on a sheet, the `ground` its area must have, the `least` or `most` of it a share in hundredths.
- `way` - on a sheet, two regions or places joined `by` `road` or `water`; in a settlement, one that is no plain street.

## Template
```kdl
map "[Map]" {
  why "What a party comes for, and what makes each way to it cost something."
  place "[Location Code]" size="large"
  must apart="[Location Code],[Location Code]" least=150
  must "a party can come from one end to the other without crossing the middle"
  wish "what would make it easy to run"
}
```
