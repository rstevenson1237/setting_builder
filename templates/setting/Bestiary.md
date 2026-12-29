# Bestiary.md

## Purpose
Reusable, system-neutral creature templates for the setting.

## Context
```kdl
template scope="setting" writes="setting/Bestiary.md" shape="Bestiary"
read "setting/Setting.md"
read "setting/History.md"
read "setting/Truths.md"
field "Bestiary.Description" from="Bestiary.Appearance, Bestiary.Goal, Bestiary.Habitat, Bestiary.Signs, Bestiary.Speech, Bestiary.On meeting, Bestiary.Tactics, Bestiary.Defeat, Bestiary.Bargain" sentences="2-6"
```

## Instructions
Each entry is one record following its fields in `patterns/Setting_Schema.md`.

Write the entries `setting/BRIEF.md` asks for up front, in its mix and AD spread. The Bestiary then
grows as the build needs it: a location or region seed that needs a creature the Bestiary
lacks adds its entry here first, then cites it.

Answer the schema's questions that matter for this creature, each in a short note. An answer is
true of every creature of the kind: one creature's look, distances, times and habits are its
Encounter's, written at its location.

Then write `Description` from those answers: what it is, where it is found, and what it does, in
short phrases that leave the creature's name out. The site and PDF show it in place of the answers, so it
carries what a referee needs of each and adds nothing to them. It does not repeat `Special` or the stat line.

Cut any field the schema does not name.
