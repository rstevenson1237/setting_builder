# Brief.md

## Purpose
The setting's design requests: every count, mix and rate it is built to, and what this one setting holds.
Templates and schemas set none of their own.

## Context
```kdl
template scope="setting" writes="setting/Brief.md"
```

## Instructions
Start from the Template: `python3 tools/templates.py start` copies it to `setting/Brief.md`. Its levers are the
framework's defaults; its `setting` and `region` nodes are an example of each line, for the user's own to replace. The brief
never overrides a schema's rules or `STYLE.md`.

- `files`, `safe`, `wild` and `dangerous` hold the framework's levers. Change a value to customise it.
- `setting` holds this setting's outline and what it asks of the setting files.
- `region` holds one region each, in gazetteer order: its rating, die, location count and
  outline, and any target of its own.

A share is `"N%"`, at least that share of entries rounded down to whole entries, or `"<=N%"`,
at most; a count is `N`, a range `"N-M"`, or `"N+"`, at least. A region's target replaces the
rating's only for the values it names, and a rating's share is measured across all its regions together. A quoted line is prose, read by the
step that writes what it names. The `test` line's `walks` is how many times step 5e walks it. A `target` is measured by `tools/metrics.py`; a `rate` is
how many entries each location of a type holds in a table file; `words` is how long each
field of a region's brief runs, or each item of a list field and each row of a table.
An `architecture` or `construction` line in `setting` is how its SAFE or DANGEROUS regions are
built, so a region states only where it differs.

A region on a sheet of `setting/Maps.md` may hold:

- one `ground` line, a terrain its area must have - at least 80% of it, or the `share` it states - optionally a `height`
  its area stands at (a distance or `"N-M unit"` above the sea), which is also the elevation a WILD region's locations
  keep to, then prose the writing reads and the solver does not;
- `place` lines: another region on a sheet with it, a compass direction, and a distance or `"N-M unit"` from that
  region's way in;
- a `wall` line: location codes in order along a wall, drawn on the sheet through each and on to the region's edge past both ends.

A `design` line in a region asks for its blocks to be designed before their tables are written (step 3e); a
DANGEROUS region's always are. It holds `fill`, the share of a block's ground its rooms cover; `pad`, the ground
kept clear round each room; and `footprint`, the block's ground round its centre - a distance for a square, or
`"rect W L"`, `"circle R"` or `"poly x,y x,y ..."` in feet - that a settlement is laid out on and a level's drawing comes
as near as a readable layout allows. A `design` line with `block` (`block="A.b"`) sets these for that block alone.

## Template
# Brief

This setting's design requests. `templates/setting/Brief.md` says what each line holds and takes.

```kdl
// -- Framework levers ----------------------------------------------------------

files {
  Treasure rolls=20 provenance="20%" ceiling=100 {   // ceiling: no result above 100x its table's mean
    average I="0-500"                                // a table's mean, in the standard coin
    quality table=II poor="10%" normal="50%" fine="30%" masterwork="5%" cursed="5%"
    price normal=100 fine="3-10x" masterwork="10-100x"   // Table II, against a normal item
    effect fine="33%"                                // share of each quality carrying an effect
    spread "Result 1 sits well below the table's average; results 2 and 3 are each slightly below it, or about double the average weight for their value."
  }
  Magic rolls=12
  Rumours die=12 T=4 P=3 F=3 U=2
  Bestiary specials-from=4                           // AD below which a Special is rare
  Factions count=5 marks=2                          // marks: identity marks each shows
  Quests count=5
  History events=4
  Truths count=5
  Language affixes="3-5" roots="15-20"               // per tongue
  Procedures wounds="Piercing Crushing Poison Fire Frost Blast Exposure Suffocation" madness=6 exchange="3%" resale="20%" {   // a Wound table per Wound_Type listed; madness: 6 for a d6 Madness table, 0 for none
    weather "1 severe, travel impossible; 2 and 3 poor; 4 to 6 calm"
    carousing "1 and 2 against the carouser; 3 and 4 nothing; 5 and 6 for them"
  }
}

safe {
  rate Inn Dressing=1 Purchases="2-4" People="2-3" Rewards=0
  rate Merchant Dressing=1 Purchases="2-4" People="1-2" Rewards=0
  rate Bank Market Dressing=1 Purchases="1-3" People="1-2" Rewards=0
  rate Authority Dressing=1 Purchases="0-2" People="1-3" Garrison="0-1" Rewards=0
  rate Temple Dressing=1 Purchases="0-1" People="1-2" Rewards=0
  rate Gate Dressing=1 Purchases="0-1" People="1-2" Rewards=0
  rate Secret Dressing=1 Purchases="0-1" People="0-1" Rewards=0 Challenges=0
  words Overview=120 View=90 Approach=90 Law=70 Arrival=50 Plan=90 Places=35 Tables=25
}

wild {
  rate Lair Dressing=1 Challenges=1 Rewards=0 Purchases=0
  rate Ruin Natural Hidden Secret Dressing=1 Challenges="0-1" Rewards=0 Purchases=0
  rate Route Dressing=1 Challenges="0-1" Stops="3-6" Rewards=0 Purchases=0
  words Overview=120 Approach=80 Terrain=110 Ways=120 Landmarks=40 Places=40 Tables=25
}

dangerous {
  rate High Purpose=1 Dressing=1 Challenges="1-2" Rewards="1-2"
  rate Medium Dressing=1 Challenges=1 Rewards="0-1"
  rate Low Dressing=1 Rewards="0-1"
  words Overview=100 Approach=70 Entrances=60 Prizes=50 Places=35 Tables=25
  target Location.type High="17%" Medium="50%" Low="33%"
  target Hazard.damage Nuisance="40%" Damaging="40%" Lethal="20%"
  target Reward.contents Keys="10%" Lore="15%"
}

// -- This setting --------------------------------------------------------------

setting {
  test walks=3 "What a party does here from arrival to leaving, naming each kind of place the setting must prove in play."
  outline "What the setting is: its settled places, the wild country between them, its dungeon, and who holds each."
  pressure "What is already going wrong, who it hurts, and what it does if nobody acts. Not aimed at the party."
  architecture "How its SAFE regions are built."
  construction "How its DANGEROUS regions are built."
  history "An event as a fact: one line for each the files node counts, oldest first."
  truth "A rule of the setting a party can use or run into, one line each."
  procedures "What this setting asks of its hazards, travel and Tests."
  tongue "the common tongue, and who speaks it"
  tongue "a second tongue, and who speaks it"
  bestiary Bandit Wolf Skeleton                      // up front; the rest added as a location needs them
  bestiary-note "What sets this setting's creatures apart."
  faction "the first faction: who they are, what they hold and what they want"
  relations "Which factions hold each other at Friendly, Tolerated, Antipathy or Hatred. Every pair not named is Neutral."
  rumours "What the rumours point at."
  quest "a thing wanted, who wants it and what they pay"
}

region A rating=SAFE die=d6 locations=10 {
  ground grass height="100-200 feet" share="70%" "how the ground looks, for the writing"
  outline "The settlement a party sets out from: who runs it, what is had there, and where its trouble shows."
  design footprint="500 feet"
  target Location.type Gate="1+"
  procedure "A thing a party does here that needs a procedure of its own."
}

region B rating=WILD die=d8 locations=10 {
  ground forest height="200-800 feet" "how the ground looks, for the writing"
  place A north "4-8 miles"
  outline "The wild country between the settlement and the dungeon: what lairs there, what is ruined there, and where the way into the dungeon opens."
  target Location.type Lair="2+" Ruin="2+"
}

region C rating=DANGEROUS die=d8 locations=12 {
  outline "The dungeon: who made it, who holds it now, what is worth taking, and its ways in and down."
  design fill="25-45%" footprint="180 feet"
  target Location.type High=2 Medium=6 Low=4
  target Reward.contents Keys=1 Lore=1
}
```
