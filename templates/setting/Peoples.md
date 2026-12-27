# Peoples.md

## Purpose
The peoples of the setting: who anyone met comes from, and how a referee voices, dresses and feeds them.

## Context
```kdl
template scope="setting" writes="setting/Peoples.md" shape="Peoples"
read "setting/Setting.md"
read "setting/History.md"
read "setting/Language.md" part="Spoken by, roots and Coined here"
read "setting/region/Regions.md"
read "setting/Goods.md" part="titles" once="written"
field "Peoples.Home" from="Region.name"
field "Peoples.Form" from="Language.Coined here"
field "Peoples.Goods" from="Goods.From"
field "Peoples.Look" sentences="1-2"
field "Peoples.Speech" sentences="1-3"
field "Peoples.Fare" sentences="1-3"
field "Peoples.Custom" sentences="1-3"
```

## Instructions
Write the peoples `setting/BRIEF.md`'s `people` lines name, each following its fields in `patterns/Setting_Schema.md`.

A people with a tongue of its own is titled in it, as the goods only it makes are, and each such title carries its `Gloss`: prose
uses the gloss, and the coined word is what its own people say aloud. `setting/BRIEF.md`'s `naming` says how many.

Any two must be told apart by any one field, read alone. What a people looks like, says and eats comes from the ground it
lives on and what grows there. A Custom is something done in front of a stranger, who can keep it or break it, and never
says what a people believes or how all of them behave.
