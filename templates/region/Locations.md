# Locations.md

## Purpose
A region's locations, `setting/region/[Region Code]/Locations.md`: what stands where, before any
of it is written.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code]/Locations.md" shape="tables"
read "setting/region/[Region Code]/Seed.md"
read "setting/region/Regions.md" part="this region's die"
read "setting/Language.md"
field "Location.name" from="Language.Coined here"
```

## Instructions
Write the count `setting/Brief.md` sets for the region, in its targets' type mix.

A location states no place: its map gives it one. A place it needs is said in `setting/maps/[Map].kdl` - the ground it
stands on, what it sees, what lies a walk away. One that is on no map states its own, from the region's way in by bearing and
distance, by `xyz`, or `against` a placed sibling.

A location's name carries no form: it is common, or points at a coinage `setting/Language.md`
already records, and never coins one.
