# Connections.md

## Purpose
The ways between a region's locations, `setting/region/[Region Code]/Connections.md`, and its
`Blocks.md` where its rating's schema holds one.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code]/Connections.md setting/region/[Region Code]/Blocks.md" shape="tables"
read "setting/region/[Region Code]/Seed.md"
read "setting/region/Regions.md" part="the regions this one joins"
read "setting/region/[Region Code]/Locations.md"
field "Way.to" from="Entry.from, Location.type"
field "Connection.to" from="Entry.from, Location.type"
field "Connection.width" from="Conditions.width"
field "Block.locations" from="Location.type"
```

## Instructions
One entry per side of every way between two locations, with `to` and `type` set from this end, and `climb` where the way
changes level. A way within one map states no `bearing` or `distance`, which the map gives; one that leaves every map
states both, and the far side's entry reverses the bearing. What stands in a way - an Encounter, Hazard, Mystery,
Secret or Lock - is added with the tables.
Each side's `type` is the door at its own end. Where the two rooms touch, the way is one
door in their shared wall, and both sides give it the same `type` and the same Secret; where a passage
joins them, each end is a door of its own, and its type, Secret and Lock are that end's.

Every location is reachable from an entrance the seed's Entries name, and a way into a gated
location carries the gate its folder's `join` line names. A way to another region joins only a
region this one joins in `setting/region/Regions.md`.

Where the schema holds Blocks, every location is in exactly one block and a way that climbs
joins two blocks. A stair between blocks states a `climb` and no bearing or distance, the two rooms one over the
other; a sloping way states a `climb`, a bearing and a distance. A Block or Connection states its
passages' `width` and `height` only where they differ from the seed's Conditions, a
Connection's within both rooms' outlines.
