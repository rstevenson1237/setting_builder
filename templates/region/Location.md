# Location.md

## Purpose
One location's write-up, `setting/region/[Region Code]/[Location Number].md`.

## Context
```kdl
template scope="[Region Code]" writes="setting/region/[Region Code]/[Location Number].md"
read "setting/Truths.md"
read "setting/Procedures.md" part="House Rules, Conditions, Time and Distance"
read "setting/Language.md" part="roots for a coined name, and the coinages recorded"
read "setting/region/[Region Code]/Seed.md"
run "--location [Location Code]"
format {
  line header pattern="[Location Code] **[Location Name]** ([type]) - *[tags]*" hint="its three tags"
  line summary pattern="[Player Summary]" out="readaloud" hint="what a party sees on arriving, to be read aloud in the third person, with each Feature it names in **bold**"
  line notes pattern="*[Referee Notes]*" hint="size, shape, and what the referee needs to run the location - never what its contents are a sign of"
  line feature pattern="**[Feature Name]:** [feature]" count="many" hint="the feature, where it sits - where its entry states `at` or `against`, in the words `maps.place_said` gives them - and any act on it with its effect, never opening by repeating its name; a hidden exit is written here, in the Feature that hides it"
  line exits pattern="**Exits:** [exits]" count="optional" hint="each exit as \"[make and condition] -> [Location Code] [Location Name]\", where it leaves the room and how far it runs left to the map, which the site and PDF add; an exit off the map ends \"-> [where it leads]\" and comes last"
}
cite Bestiary form="([Demeanor], [Number appearing], Bestiary : [Entry Name])" example="(Wary, 6, Bestiary : Soldier)" note="Demeanor the item its reaction opens with; Number appearing its Creature count, or of a Faction's present the share of each kind its members name, citing that kind's Field"
cite Roll form="([Table], d[N])" example="(Treasure I, d20)" note="Treasure I-V or Magic; N the table's rolls"
cite "Test of Constitution" form="(Test of Constitution, [cost])" example="(Test of Constitution, 2d, Fire)" note="on every hazard Feature, from its Hazard, and every Mystery that asks a Test; the cost a Damaging Test's Condition, or a Lethal Test's [X]d and Wound Type, X its severity"
cite "Test of Sanity" form="(Test of Sanity, [cost])" example="(Test of Sanity, 1d)" note="the cost a Damaging Test's Condition, or a Lethal Test's [X]d; Lethal only where setting/Procedures.md has a Madness table"
cite "Test of Fate" form="(Test of Fate, [Condition])" example="(Test of Fate, Exhausted)" note="a Nuisance Test's"
```

## Instructions
- Write every entry, and nothing without one. An entry naming this location from
  elsewhere is written as what a party meets of it here.
- Each thing a party can look at, act on, take, fight or open is its own Feature. An entry
  carries every Feature: Dressing carries what the room visibly holds, and anything a party
  can talk to, fight, take or open has an entry of its own, written before its Feature.
- A Dressing's `mark` is the faction's Identity, shown on something in the room.
- A Person is a Feature named for them: what they want and know come out in what they say
  and do, never as a list, and a `quest` they hold is cited there; a Named Creature met by name is written
  the same way, from its entry's Asks, Knows and Quest. A `member` is the
  referee's: the Feature shows one of the faction's Identity marks as a party could catch it - seen,
  overheard, given away - and nothing else of the faction. A
  Garrison or a Faction's members are one Feature for each kind among them, citing that kind's
  Bestiary entry among the faction's Fields - never the faction; the faction shows in its Identity. A Purchase is written
  with its `price` and `per` in the Feature that sells it, a menu or sale as the goods, a service as
  the act.
- A Stop is a Feature named for its `feature`, in the route's order, saying how far along the
  route it lies, as `--location` measures it from the first stop; one with a `to` says where its path leads, by that
  location's code.
- A key is cited at the location it lies and at each location whose Lock names it.
- A Feature that works magic does it once, or at a cost a party feels, per `setting/Genre.md`'s Magic
  level; a lasting boon is a Reward from the Magic table, never a fixture.
- A Local Procedure is the thing a party can start - the table, the game - cited from its
  Feature; its rules stay in the entry.
- Ground, height and slope are the `At` entry in `Ground.md`; a Feature never contradicts them.
- A location with no Connections entry has no Exits line.
- A Part is one of the location's own rooms no table addresses - a cell, a closet, a side chamber - labelled on
  the map with its code and letter: a Feature named for that label, with its size and the room it opens off. It
  holds what the location's entries put there; nothing outside the location leads to it, so it is no exit.
