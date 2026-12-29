# Wild Schema

A WILD region's tables: country reached from the region itself, and what lies off its
tracks. Its seed and brief are `patterns/Region_Schema.md`'s.

```kdl
enum Wild_Type Route Hidden Secret {
  Landmark Lair Ruin Natural
}
enum Hazard_Type {
  Ground "Rockfall/Slide" "Bog/Quicksand" "Cliff/Climb" Thorns
  Water Ford Flood "Thin Ice" Tide Current
  Living Poison Insects
  Weather Storm Fog Cold Heat
}
enum Mystery_Type "Standing Stone" Cairn Spring Pool "Old Tree" Shrine "Carved Rock" Ring
enum Contents_Type "Treasure I" "Treasure II" "Treasure III" "Treasure IV" "Treasure V" Magic Hoards Lore Keys "Unique Treasures" "Magical Tomes"
enum Purchase_Type menu service sale   // food and drink by the portion; a thing done for a party; goods handed over

node Person {               // one met on the way or camped off it: most are strangers here too
  name string
  form Name_Form
  role gloss
  personality gloss
  bestiary entry Bestiary opt // whose stats they fight with; left out for one who is no fighter
  reaction Reaction opt     // to strangers met out here; rolled where left out
  bound string opt          // where they are going, or what they are out here to find; left out, they live here
  company gloss opt         // who or what travels with them
  wants text                // of whoever they meet, and what they offer for it
  knows text                // what they have seen on their way, or of this ground
  people entry Peoples opt  // where they are from, which their speech, dress and table show; every Person's, where the setting has Peoples
  member entry Factions opt // the faction they belong to, where they belong to one
  quest entry Quests opt    // the quest they give; left empty until Quests.md is written (step 4e)
}

node Seed {
  terrain Terrain
  comes text                // what a party sees crossing in, and what brings anyone
  who entry Bestiary Factions "Named Creatures" Peoples list   // who is out here; the tables place them
  changing text             // what is changing, and who is behind it and who is hurt
  crossing time opt         // the best route, end to end
  off time opt              // and off it
}
node Ruling {               // what this ground changes from setting/Procedures.md's Time and Distance, never
                            // a restatement of it; ground is never a location
  on gloss                  // the road, off it, the worst ground, night, fog, a fire
  buys text                 // what an action buys there, what loses a party and what finds the way
}

node Location {
  name string               // per setting/BRIEF.md's naming, after the rest is decided; named only where
                            // something refers to it again. In whose mouth: border passers,
                            // the departed, or its occupants
  tags tag list n=3
  type kind
}
node Dressing {
  obvious string
  former gloss opt
  condition tag opt
  ambiance gloss opt
  layout string
  mark entry Factions list opt   // the faction whose Identity shows here
  left entry History list opt    // the event whose Left mark shows here
}
node Block {                // a map of its own: a place's buildings, where its locations stand, on the region's ground
  name string
  locations location list
  wall gloss opt            // drawn round the locations where stated; its height and what stands on it
  towers gloss opt          // their shape and where they stand
}
node Lair {                 // one place, with no rooms behind it; one worked out in rooms is a DANGEROUS region its Way opens on
  sign string               // what shows of its holder before the lair does, and how far off
  approach string           // how a party gets close, and what gives it away
  away string               // when its holder is out, and what is there then
}
node Encounter {
  one-of Creature NamedCreature Faction
  doing string
  bound string opt          // where it is going or what it hunts; left out, it stays by this place
  reaction Reaction
  want text opt
  know text opt
  left gloss opt
  far gloss opt
}
node Creature {
  bestiary entry Bestiary
  count number
}
node NamedCreature {
  named entry "Named Creatures"
  presence percent
}
node Faction {
  faction entry Factions
  present number
  members string
}
node Hazard {              // ground or weather: it shows itself before it bites
  type Hazard_Type
  damage Damage_Type
  test Test
  wound Wound_Type opt     // a Lethal Test of Constitution's: one of setting/BRIEF.md's Procedures wounds
  condition gloss opt      // a Nuisance or Damaging Test's: a name in Procedures.md's Conditions
  tests number range="1-3" opt   // a Lethal Test's severity
  sign gloss
}
node Mystery {
  type Mystery_Type
  effect string
  test Test opt            // where it asks one; then a Hazard's damage, wound, condition and tests rules hold
  damage Damage_Type opt
  wound Wound_Type opt
  condition gloss opt
  tests number range="1-3" opt
  act gloss                // what sets it off
  tell gloss
}
node Reward {              // nothing is pristine outdoors
  container gloss           // and what weather has done to it
  contents pull Contents_Type   // its Lore cut, never written
  one-of Encounter Hazard Mystery Secret opt
}
node Purchase {
  type Purchase_Type
  item string
  good entry Goods opt      // the good it is
  price price
  per gloss opt             // what one price buys: "a night", "each"
  limit gloss opt           // the stock, hours or terms that cap it
}
node Procedure {
  procedure entry "Local Procedures"
}
node Stop {                 // a place of interest on a Route, listed in order from where the route starts
  feature gloss             // the Feature its write-up gives it
  at string opt             // where along the route it stands, where no map shows it
  sight string              // what a party finds there and can do
  to location opt           // where a path from it leads, in this region or another: a Route is then a
                            // slice through the region, the stops its way to what lies off it
}
node Way {
  to location
  orientation string opt    // how it goes, in words, for the reader; first the way and distance from this end where
                            // it does not climb and no one map holds both ends: "north 90 feet, out to the stern"
  one-of Secret opt
}
node Secret {              // the way into a Secret location: what opens it, what shows it is there, and when
  trigger gloss
  tell gloss
  knows gloss opt           // who knows it, or nobody
  fact string opt           // what it hides, where the node it sits on does not say
  when gloss opt
}

folder Wild type=Wild_Type {
  Locations Location
  Dressing Dressing
  Challenges Encounter Hazard Mystery
  Lairs Lair opt                                   // a Lair's only
  Rewards Reward opt
  Purchases Purchase opt
  Procedures Procedure
  People Person opt                                // where no faction speaks for them
  Blocks Block opt
  Stops Stop                                       // a Route's only
  Connections Way
  top Landmark Route  // reached from the region itself, so never joined to one another
  join Hidden Landmark Route  // a type connects only to these within its region
  join Secret Landmark Route gate=Secret  // and the Way into it carries a Secret
}
```
