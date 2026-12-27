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

**Settled at** names where a party finds out - the Location Code, or codes, holding what
confirms, denies, or corrects this rumour, filled from what that location holds. For a `P` entry it
also names **which half is false**, in a clause, because "partially true" without that is
a mark the referee cannot act on.

A `U` is one the build neither confirms nor denies: its Settled at is `none`, then where a
party would look, and nothing written there answers it. A rumour the build does settle is
T, P or F.

A rumour whose answer lies in a region not laid out yet is settled at that region's code.

A rumour that points off the map says so - `Settled at: none` - a decision on
the page. Without it, a deliberate lead beyond
the edge of the setting and a dangling reference to something nobody ever wrote read
exactly alike.

This column is referee-side, exactly as the truth mark is, and is never shared. It records
where the truth is, not what the party should do about it - per
`patterns/Setting_Schema.md`, a rumour is a lead and not an instruction.
