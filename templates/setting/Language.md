# Language.md

## Purpose
The setting's tongues - phoneme inventories, syllable shapes, affixes, and a growing root
list - so that proper nouns coined weeks apart still sound like they come from the same
world. The framework's one living artifact: seeded, tailored once the setting is written,
and appended to every time a proper noun is coined.

## Context
```kdl
template scope="setting" writes="setting/Language.md" shape="Language"
read "setting/Setting.md" once="written"
read "setting/Bestiary.md" once="written"
read "setting/Factions.md" once="written"
field "Language.Coined here" from="Person.name, Person.form, Named Creatures.Form, Factions.Form, Peoples.Form, Goods.Form, Location.name"
```

## Instructions
Each tongue answers what a referee needs at the table - who speaks it, what to know, how it sounds, and
what a party without it can do - then holds what a new word is made from: its consonants and vowels, its syllable shape, its
affixes, and its roots, for each tongue `setting/BRIEF.md` names. Consonants and vowels are written
as the letters a name spells them with, digraphs included; the syllable opens with its
pattern, in C, V and parentheses round what is optional, which every root fits once or more.
Every root, affix and coinage is spelled from its own tongue's letters alone.

A coinage is recorded only for a name that coins it: a being's name (person, creature,
faction, people or good) whose Name_Form is `tongue` or `family`, or the setting's or a region's name whose
Place_Form is `tongue`. A location's name may point at a coinage already recorded. Each is
`Noun = root + root`, every part a root or affix of its own tongue, then what it means.
Where it is used is read from the names, never written here; a coinage no name uses or
points at is cut, and a name that coins one is recorded before it is written.
