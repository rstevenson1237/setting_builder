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
read "setting/Peoples.md" part="each its People name" once="written"
read "setting/Goods.md" part="each its Purchases name" once="written"
run "--location [Location Code]"
format {
  line header pattern="[Location Code] **[Location Name]** ([type]) - *[tags]*" hint="its three tags"
  line summary pattern="[Player Summary]" out="readaloud" hint="what a party sees on arriving, to be read aloud in the third person, with each Feature it names in **bold**"
  line notes pattern="*[Referee Notes]*" hint="size and shape as its map gives them, and what the referee needs to run the location - never what its contents are a sign of"
  line feature pattern="**[Feature Name]:** [feature]" count="many" hint="the feature, where the map draws it, and any act on it with its effect, never opening by repeating its name; a hidden exit is written here, in the Feature that hides it. What a referee looks up is on lines of its own under it, each `- [Label]: [text]`"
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
- The read-aloud summary says what a party sees, hears and smells, in plain words. Everything else is
  for the referee: say what a thing is, what it does and what it means, secrets included.
- A Person is a Feature named for them: who they are, how they look and act, and what they do on meeting
  a party, in short phrases. Then a line for each of these the referee needs, a phrase or a plain
  sentence: `- Wants:` the goal, and what they give for it; `- Knows:` the fact itself, not that they know
  one; `- Sells:` goods and services, with prices; `- Secret:` what they hide, how they do it, and what gives it away;
  `- Quest:` the quest they hold, cited. Their `bestiary` is not
  cited: the site and PDF show its stats with them. A Named Creature met by name is
  a short Feature citing its entry, with only what is particular to this room. A Person's `people` shows once, in how they speak,
  dress or eat, and is named where the referee would not guess it. A WILD
  region's Person shows how they take strangers and where they are `bound` before they say a word: in their pace, load and `company`. A `member`
  shows one of the faction's Identity marks; one who hides their faction has it on their `- Secret:` line, with the mark a
  party could catch. A
  Garrison or a Faction's members are one Feature for each kind among them, citing that kind's
  Bestiary entry among the faction's Fields - never the faction; the faction shows in its Identity. A Purchase is written
  with its `price` - a listed one worked out by the seed's `prices` - and `per` in the Feature that sells it, its `seller`'s where it has one, a menu or sale as the goods, a service as
  the act. One with a `good` cites it, `(Good: Name)`.
- A Lair is its Features: its `sign` as what a party meets on the way in, its `approach` where the ground gives cover or gives
  them away, and its `away` as what is there with the holder gone.
- A Stop is a Feature named for its `feature`, in the route's order, saying how far along the
  route it lies, as the map has it or, where it shows none, its `at`; one with a `to` says where its path leads, by that
  location's code.
- A key is cited at the location it lies and at each location whose Lock names it.
- A Feature that works magic does it once, or at a cost a party feels, per `setting/BRIEF.md`'s
  `magic`; a lasting boon is a Reward from the Magic table, never a fixture.
- A Local Procedure is the thing a party can start - the table, the game - cited from its
  Feature; its rules stay in the entry.
- Ground, height and what can be seen are as the map says; a Feature never contradicts it.
- A location with no Connections entry has no Exits line.
