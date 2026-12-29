# Rumours.md

## Purpose
A referee-facing table of rumours of varying truth that serve as adventure hooks into the setting.

## Context
```kdl
template scope="setting" writes="setting/Rumours.md" shape="Rumours"
read "setting/Setting.md"
read "setting/History.md"
read "setting/Truths.md"
read "setting/region/[Region Code]/Seed.md" part="each region's"
run "--location [Location Code]" once="written"
```

## Instructions
Create a table of rumours, numbered to the die `setting/BRIEF.md` sets, each following
its fields in `patterns/Setting_Schema.md`, marked T, P, F or U in the shares `setting/BRIEF.md` sets.

The **Rumour** is what the players hear, whole, with nothing in it that says which part is wrong.

**Settled at** names where a party finds out - the Location Code, or codes, holding what
confirms, denies, or corrects this rumour, filled from what that location holds.

**Truth** tells the referee what is so, in a plain sentence or two: for a `T`, what the rumour leaves out;
for a `P`, which part is wrong and what is right; for an `F`, what happens instead.

A `U` is one the build neither confirms nor denies: its Settled at is `none`, then where a
party would look, and nothing written there answers it. A rumour the build does settle is
T, P or F.

A rumour whose answer lies in a region not laid out yet is settled at that region's code.

A rumour that points off the map says so - `Settled at: none` - a decision on
the page. Without it, a deliberate lead beyond
the edge of the setting and a dangling reference to something nobody ever wrote read
exactly alike.

These columns are referee-side, exactly as the truth mark is, and are never shared. They record
where the truth is, not what the party should do about it - per
`patterns/Setting_Schema.md`, a rumour is a lead and not an instruction.
