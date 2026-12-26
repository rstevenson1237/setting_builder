# Locations.md

## Purpose
A region's locations, `setting/region/[Region Code]/Locations.md`: what stands where, before any
of it is written.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code]/Locations.md" shape="tables"
read "setting/region/[Region Code]/Seed.md"
read "setting/region/Regions.md" part="this region's die"
read "setting/region/[Region Code]/Ground.md"
read "setting/Language.md"
field "Location.name" from="Language.Coined here"
field "Location.bearing" from="Feature.bearing, Feature.distance, At.ground"
field "Location.slot" from="Site.slot"
```

## Instructions
Write the count `setting/Brief.md` sets for the region, in its targets' type mix, each placed from the
region's way in by bearing and distance, by `xyz` (x,y,z; a WILD one on the master map x,y, its ground
giving its height), `against` a placed sibling, or by the `slot` of a landform, a `Site` of `Ground.md` whose `takes` suits it, so the region
reads as one plan, distances in the region's units, on ground `Ground.md` shows can hold it.

A location of a SAFE or WILD region whose `setting/Brief.md` node has a `design` line states no place: its design
(step 3e) gives it one, as a finished map in `setting/maps/` does each place on it.

A location's name carries no form: it is common, or points at a coinage `setting/Language.md`
already records, and never coins one.
