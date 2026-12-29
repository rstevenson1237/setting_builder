# Brief.md

## Purpose
A region's brief, `setting/region/[Region Code].md`: its run sheet, written once its
locations exist and rewritten when its seed or tables change. A referee holding it, with
what the site draws beside it, can run an excursion into the region without opening a
location.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code].md" shape="brief"
read "setting/region/Regions.md" part="the regions inside this one"
read "setting/region/[Region Code]/Seed.md"
read "setting/region/[Region Code]/[Table].md"
field "Overview" from="Seed.comes, Seed.who, Seed.changing, Rung"
field "View" from="View"
field "Approach" from="Entry, Seed.crossing, Seed.off"
field "Law" from="Law"
field "Terrain" from="Seed.terrain, Ruling"
field "Arrival" from="Dressing.obvious, Dressing.layout"
field "Plan" from="Block, Way, Location.type"
field "Ways" from="Stop.feature, Stop.at, Stop.to, Dressing.obvious"
field "Regions" from="Entry.from, Connection.to, View, Region.tag"
field "Landmarks" from="Dressing.obvious, Dressing.ambiance, Stop.sight"
field "Entrances" from="Dressing.obvious, Dressing.layout, Connection.to"
field "Prizes" from="Dressing.obvious, Dressing.layout, Connection.type"
field "Places" from="Lair.sign, Dressing.obvious, Dressing.ambiance, Dressing.condition, Secret.tell"
field "Tables" from="Encounter.doing, Encounter.bound, Person.bound, Encounter.reaction, Hazard, Rung"
```

## Instructions
Write for a referee who has read nothing else on the region: who does what, what happens next, and what a
hint means. Write every field of the rating's `brief`, in its order, from the seed and the tables
alone. The seed's fields are its nodes as prose, each member once, in sentences - never a field's words set down as they stand. A list field holds an
item for each location or region its `holds=` gives it, in code order, as `--skeleton 4g [Region
Code]` lists them; one that holds none is left out. What `drawn` names - the Conditions
among it - is never written here.

A brief's table is a d6, each row `[Name] - [one line]`. A WILD region's Encounter table is rolled when its Difficulty die shows
a 1; where the region holds more encounters than six rows, a row offers several, one of which is
met. A DANGEROUS region's Danger table is numbered 6 to 1 in that order, as
`setting/Procedures.md`'s bands run: 6 a sign a party notices, 1 the thing that acts.

Every fact about a location names it by code. A fact no entry holds is an entry to add to
the tables, not a line here. A setting entry is cited by its table's `cite=`: `(Named
Creature: Name)`, `(Faction: Name)` or `(Local Procedure: Name)`.
