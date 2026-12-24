# Treasure.md

## Purpose
Five reusable random treasure tables (Treasure Tables I-V), each a table of found valuables, for the referee to roll on when a location's content calls for treasure.

## Context
```kdl
template scope="setting" writes="setting/Treasure1.md setting/Treasure2.md setting/Treasure3.md setting/Treasure4.md setting/Treasure5.md" shape="Treasure I, Treasure II, Treasure III, Treasure IV, Treasure V"
read "setting/Procedures.md" part="the coin every value is stated in"
read "setting/Setting.md"
read "setting/History.md"
read "setting/Truths.md"
```

Do not consult location, region, or faction files - these tables are setting-level and reusable everywhere, not tied to any specific place, hoard, or owner. Do not decide what container holds the treasure, where it is found, or how it is moved or used - that is the location entry's job, not this table's.

## Instructions
One file per table: `setting/Treasure1.md` through `setting/Treasure5.md`, corresponding
to Treasure Tables I-V in order. Each is a list of the results `setting/Brief.md` sets, each following
its fields in `patterns/Setting_Schema.md`. Results run in randomised order - never ascending or descending by value - spread as
`setting/Brief.md` sets.

Head each table with one line: every value is in cn, per `setting/Procedures.md`.

```
TABLES
  I     Scavenged Loot - everyday debris, minor coin, tools, scraps; mostly useful
        rather than valuable
  II    Equipment and Armaments - weapons, armour, adventuring gear, each of a quality
  III   Gems and Jewelry - value-dense and weightless; the band where carrying
        capacity stops being a constraint
  IV    Luxury and Trade Goods - bulk with a function; the band where weight is the
        whole problem
  V     Treasure Cache - mixed coinage, including foreign or old issues, plate, and a
        hoard's worth of one thing; the only table where one result changes a party's
        plans, and usually more than a party can carry out in one trip
```
