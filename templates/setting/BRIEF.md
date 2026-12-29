# BRIEF.md

## Purpose
The setting's design requests: every count, mix and rate it is built to, the genre it keeps to, and what this one setting holds.
Templates and schemas set none of their own.

## Context
```kdl
template scope="setting" writes="setting/BRIEF.md"
```

## Instructions
Start from the Template: `python3 tools/templates.py start` copies it to `setting/BRIEF.md`. Its levers are the
framework's defaults, and its `genre` an old-school one, each line for the user to keep, edit or replace; its `setting`
and `region` nodes are an example of each line, for the user's own to replace. The brief never
overrides a schema's rules or `CLAUDE.md`'s style tests.

- `files`, `safe`, `wild` and `dangerous` hold the framework's levers. Change a value to customise it.
- `genre` holds what every step reads and nothing in the setting contradicts, one line each:
  - `reference` - the work modelled on, and what it sets against what.
  - `lethality` - what one wrong roll costs.
  - `magic` - who works magic, how often, at what cost.
  - `society` - how settled and how ruined the country is, how far a power's writ reaches, the sides, and how a stranger's is read.
  - `characters` - who the party are, and what stands behind them.
  - `reward` - what they are after, and what having it does.
  - `naming` - which tongue proper nouns are coined from, and which are left plain.
- `setting` holds this setting's outline and what it asks of the setting files.
- `region` holds one region each, in gazetteer order: its rating, die, location count and
  outline, and any target of its own.

A share is `"N%"`, at least that share of entries rounded down to whole entries, or `"<=N%"`,
at most; a count is `N`, a range `"N-M"`, or `"N+"`, at least. A region's target replaces the
rating's only for the values it names, and a rating's share is measured across all its regions together. A quoted line is prose, read by the
step that writes what it names. The `play` line names the regions being built now:
the validator and metrics ask nothing of the others, and with no such line every region is in play. The `test` line's `walks` is how many times step 5e walks it. A `target` is measured by `tools/metrics.py`; a `rate` is
how many entries each location of a type holds in a table file; `goods` is how many of `setting/Goods.md` each region is the home of; `words` is how long each
field of a region's brief runs, or each item of a list field and each row of a table.
An `architecture` or `construction` line in `setting` is how its SAFE or DANGEROUS regions are
built, so a region states only where it differs.

## Template
# Brief

This setting's design requests. `templates/setting/BRIEF.md` says what each line holds and takes.

```kdl
// -- Framework levers ----------------------------------------------------------

files {
  Treasure rolls=20 provenance="20%" ceiling=100 {   // ceiling: no result above 100x its table's mean
    average I="0-500"                                // a table's mean, in the standard coin
    quality table=II poor="10%" normal="50%" fine="30%" masterwork="5%" cursed="5%"
    price fine="3-10x" masterwork="10-100x"          // Table II, against the same thing's listed price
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
  Peoples goods="2-4"                               // each people's
  Goods forage="5-150"                               // a forage's Value, in cn
  Language affixes="3-5" roots="15-20"               // per tongue
  Procedures wounds="Piercing Crushing Poison Fire Frost Blast Exposure Suffocation" madness=6 exchange="3%" resale="20%" {   // a Wound table per Wound_Type listed; madness: 6 for a d6 Madness table, 0 for none
    weather "1 severe, travel impossible; 2 and 3 poor; 4 to 6 calm"
    carousing "1 and 2 against the carouser; 3 and 4 nothing; 5 and 6 for them"
  }
}

safe {
  rate Inn Dressing=1 Purchases="2-4" People="2-3" Rewards=0
  rate Merchant Dressing=1 Purchases="2-4" People="1-2" Rewards=0
  rate Bank Market Dressing=1 Purchases="1-6" People="1-2" Rewards=0
  rate Authority Dressing=1 Purchases="0-2" People="1-3" Garrison="0-1" Rewards=0
  rate Temple Dressing=1 Purchases="0-1" People="1-2" Rewards=0
  rate Gate Dressing=1 Purchases="0-1" People="1-2" Rewards=0
  rate Secret Dressing=1 Purchases="0-1" People="0-1" Rewards=0 Challenges=0
  goods made="1-3"                                   // what each region makes
  words Overview=120 View=90 Approach=90 Law=70 Arrival=50 Plan=90 Places=35 Tables=25
}

wild {
  rate Lair Dressing=1 Challenges=1 Lairs=1 Rewards="0-1" Purchases=0 People="0-1"
  rate Ruin Natural Hidden Secret Dressing=1 Challenges="0-1" Rewards="0-1" Purchases=0 People="0-1"
  rate Route Dressing=1 Challenges="0-1" Stops="3-6" Rewards=0 Purchases="0-2" People="0-2"
  goods common="2-4" rare="1-2"                      // the forage each region holds
  words Overview=120 Approach=80 Terrain=110 Ways=120 Regions=40 Landmarks=40 Places=40 Tables=25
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

genre {
  reference "1981 Basic/Expert Dungeons & Dragons: a safe place to set out from, wild country round it, and dungeons under it, explored for treasure and returned from."
  lethality "High at the start and easing with experience: a first-level character falls to one or two blows, and poison can kill outright. Death is permanent at any level a party begins at."
  magic "Present but scarce. A few people cast, and seldom. Magic items are found, never bought; most are a potion or a scroll, and anything greater is rare and remembered."
  society "Settled places stand a day or more apart, built small on the edge of something great and long ruined. A lord, council or chief holds each and the road beside it, and no law reaches the wild or the dungeon. No side is good except by what it does; a stranger's is read from their speech, the marks they wear and what they do on meeting, never from a label."
  characters "Adventurers of the classes in class/, with what they carry, no standing and nobody coming for them."
  reward "Treasure carried back to safety: it buys gear, training and standing, and what a party learns is worth as much."
  naming "Plain and descriptive, in the common tongue, for what the party names. Names coined from the tongues in setting/Language.md belong to the peoples who speak them."
}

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
  people "a people: where they are at home, how they live, and what they are known for"
  play A B C                                         // the regions being built; the rest owe nothing yet
  bestiary Bandit Wolf Skeleton                      // up front; the rest added as a location needs them
  bestiary-note "What sets this setting's creatures apart."
  faction "the first faction: who they are, what they hold and what they want"
  relations "Which factions hold each other at Friendly, Tolerated, Antipathy or Hatred. Every pair not named is Neutral."
  rumours "What the rumours point at."
  quest "a thing wanted, who wants it and what they pay"
}

region A rating=SAFE die=d6 locations=10 {
  outline "The settlement a party sets out from: who runs it, what is had there, where its trouble shows, and the ground it stands on."
  target Location.type Gate="1+"
  procedure "A thing a party does here that needs a procedure of its own."
}

region B rating=WILD die=d8 locations=10 {
  outline "The wild country between the settlement and the dungeon: what lairs there, what is ruined there, where the way into the dungeon opens, and what ground it is."
  target Location.type Lair="2+" Ruin="2+"
}

region C rating=DANGEROUS die=d8 locations=12 {
  outline "The dungeon: who made it, who holds it now, what is worth taking, and its ways in and down."
  target Location.type High=2 Medium=6 Low=4
  target Reward.contents Keys=1 Lore=1
}
```
