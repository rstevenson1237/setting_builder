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
read "setting/region/[Region Code]/Design.md" once="written"
field "Way.to" from="Entry.from, Location.type"
field "Connection.to" from="Entry.from, Location.type"
field "Connection.width" from="Conditions.width"
field "Block.locations" from="Location.type"
```

## Instructions
One entry per side of every way between two locations, with `to`, `type`, `bearing` and
`distance` set from this end (and `climb` where the way changes level); the far side's entry reverses the
bearing. What stands in a way - an Encounter, Hazard, Mystery, Secret or Lock - is added with the tables.
Each side's `type` is the door at its own end. Where the plan has the two rooms touch, the way is one
door in their shared wall, and both sides give it the same `type` and the same Secret; where a passage
joins them, each end is a door of its own, and its type, Secret and Lock are that end's.

Every location is reachable from an entrance the seed's Entries name, and a way into a gated
location carries the gate its folder's `join` line names. A way to another region joins only a
region this one joins in `setting/region/Regions.md`.

Where `Design.md` holds a design for a block, its `Link`s are the block's ways, one entry for each
side of each, and its `Void`s are the block's `Rock` or `Void` entries; what stands in a way is not the design's.

Where the schema holds Blocks, every location is in exactly one block and a way that climbs
joins two blocks. A stair between blocks states a `climb` and no bearing or distance, the two rooms one over the
other; a sloping way states a `climb`, a bearing and a distance. A way between two rooms of a
block, or two places of one finished map, states neither, which its plan or the map gives. A Block states a `poly` outline where its level is no
square, and a Rock entry for each stretch of it no room or passage takes. A Block or Connection states its
passages' `width` and `height` only where they differ from the seed's Conditions, a
Connection's within both rooms' outlines.
