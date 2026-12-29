# Tables

## Purpose
The table files of one region, `setting/region/[Region Code]/[Table].md`: one file per
table its rating's schema, `patterns/[Rating]_Schema.md`, names, each holding entries.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code]/[Table].md" shape="tables"
read "setting/region/[Region Code]/Seed.md"
read "setting/region/Regions.md" part="this region's die"
read "setting/region/[Region Code]/Locations.md"
read "setting/region/[Region Code]/Connections.md"
read "setting/region/[Region Code]/[Table].md"
read "setting/Bestiary.md" part="titles, Numbers, Signs and On meeting"
read "setting/Factions.md" part="titles, Identity and Fields"
read "setting/Peoples.md" part="titles, Tongue and Names" once="written"
read "setting/Goods.md" part="titles, From and Value" once="written"
read "setting/History.md" part="titles and Left"
read "setting/Language.md" part="roots and Coined here"
read "setting/Procedures.md" part="House Rules, Conditions, Wounds"
run "--pending [Region Code]"
field "Encounter" from="Seed.who"
field "Person" from="Seed.who"
field "Dressing.mark" from="Seed.who, Factions.Identity"
field "Dressing.left" from="History.Left"
field "Person.form" from="Language.Coined here"
field "Person.quest" from="Quests.Name"
field "Person.bound" from="Location.name, Region.name, Quests.Name"
field "Purchase.seller" from="Person.name"
field "Lair" from="Encounter, Bestiary"
field "Person.people" from="Seed.who, Peoples.Home"
field "Purchase.good" from="Goods.From"
field "Purpose.signs" from="Location.tags"
field "Hazard.wound" from="Hazard.damage"
field "Encounter.answers" from="Connection.to"
field "Lock.key" from="Keys.Found at"
```

## Instructions
Write each table file its folder names that the region lacks and some type's `rate` gives an
entry, and add to each Connections entry what stands in its way. Purpose first, where the folder has one;
then each table in one pass.

No entry states a size, a shape or where a thing stands in its room: the map draws them, and `setting/maps/[Map].kdl` asks for
one that matters at the table. A Dressing states a `height` only where it is not its Conditions'.

Each room gets the entries its type's `rate` line in `setting/BRIEF.md` gives, choosing within a range
for a reason its tags give, and toward `setting/BRIEF.md`'s targets. The occupants the seed's `who`
names are placed as Encounters - in a SAFE region as People, Named Creatures and Faction members, and a
Garrison at an Authority; in a WILD region one person met by name, on the road or
at a camp, is a Person; in a DANGEROUS region that one is a Named Creature, its entry's Deal what it
bargains for and a Purchase under it what it sells - and a `procedure` line in the region's node of `setting/BRIEF.md` as a
Procedure entry at the location it fits, any type and at most one a location. A room a
Purpose's `signs` names carries a sign of it. A Lair location holds its holder as an Encounter and how it is
found, neared and left empty as a Lair. An entry that will not fit its room is a finding
for the Setting Judgement Check, never moved or dropped here.

Most of a SAFE region's People are of the peoples the seed's `who` names, and one or two are far from home. What a SAFE region makes is
sold in it, beside what its neighbours do. A WILD region's Person is most often `bound` somewhere: to a place on the map, or after
a thing or person an entry holds.

A Person's name is made as their people's `Names` says, opens with a first name nobody else in the setting has, and written with its `form` per `patterns/Common_Schema.md`; a tongue or family
name is recorded in `setting/Language.md` first. A Dressing's `mark` is the Identity of a
faction that holds, passes through or contests the room; every faction a region's seed names in
`who` is marked somewhere in it. A Dressing's `left` is each History event whose Left mark the
room shows. A Hazard's `test` is Constitution with a `wound`, Fate with a `condition`, or Sanity; a Mystery that asks a Test states it the same way. A DANGEROUS Encounter's `answers` is set where an alarm raised
elsewhere in the region brings it out.

A `Lock` goes where a way wants a gate, on whatever node the schema lets hold one, naming
its key; the key's `Keys.md` entry is written with it. Once the pass is written, the validator
owes each key it has no place for: a stub Reward pulling `Keys: [name]`, in a location the lock
does not bar, in this region or another. A key whose region is not yet written stays a warning
until its pass. Likewise a setting entry whose Found at or Appears at names a location no table
holds it is placed there as a stub, holding only what placement fixes; the next pass fills the
rest.
