# LocalProcedures.md

## Purpose
A registry of procedures that belong to a place - a forage table, a game played at an inn,
a rule a crossing adds to a standing move. Each extends one rule of `campaign/`, and is
never a second way to do what that rule or `setting/Procedures.md` already settles. Each entry is written from the table entries naming it.

## Context
```kdl
template scope="setting" writes="setting/LocalProcedures.md" shape="Local Procedures"
read "setting/Setting.md"
read "setting/Procedures.md"
read "campaign/Designer_Notes.md" part="Player Procedures"
read "setting/region/[Region Code]/Seed.md" part="each region holding an entry naming it"
read naming="Local Procedures"
```

## Instructions
Write each entry a table names and this file lacks, per `patterns/Setting_Schema.md`, with its
Found at the locations naming it. `Extends` names the rule it plugs into, as a
`(Rule: Name)` citation names it, and the entry adds only what the place changes. A
table's Results are rows `1` to its die; a contest or variant's are the three results,
one line each. Stakes and prices are in cn. The Tell is
something a party can see, hear or be told, never an instruction to play.
