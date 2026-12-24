# Dangerous Schema

A DANGEROUS region's tables: rooms behind doors, and what a room hides. Its seed and
brief are `patterns/Region_Schema.md`'s.

```kdl
enum Dangerous_Type High Medium Low
enum Connection_Type Open Archway Broken Crude Wooden Banded Stone Iron Hatch Ladder Rope Chute Lift   // Hatch: a door in a floor, deck or roof;
// Ladder, Rope (a rope or a winch) and Chute (a slide or drop, one way down) climb, with `climb` for the rise; Lift: a machine
enum Contents_Type "Treasure I" "Treasure II" "Treasure III" "Treasure IV" "Treasure V" Magic Hoards Lore Keys "Unique Treasures" "Magical Tomes"
enum Purchase_Type menu service sale   // food and drink by the portion; a thing done for a party; goods handed over
enum Part centre north north-east east south-east south south-west west north-west
enum Side north north-east east south-east south south-west west north-west
enum Mystery_Type Altar Statue Fountain Fresco Tapestry Throne "Button/Lever/Switch/Keyhole" Mirror Flooring
enum Hazard_Type {
  Mechanical Pit Spike Dart Hammer Gas
  Magical Runes Field Attack
  Environmental "Fire/Lava" Water Tide Current Ice "Ravine/Climb" "Broken/Weak Floor" Poison Insects
}

node Seed {
  kind Dangerous_Kind
  comes text                // what a party sees at the way in, and what it comes for
  who entry Bestiary Factions "Named Creatures" list   // who lives here; the tables place them
  changing text             // what is changing; a single holding barely moves the Danger track: what presses instead
}
node Conditions {           // every room, unless a Dressing, Block or Connection says otherwise
  material gloss
  height feet
  width feet                // of a passage
  light gloss
  sound string              // what carries it and what hides it
  footing gloss
  air gloss
  fire string               // what a lit fire does
}

node Location {
  name string               // per setting/Genre.md's Naming, after the rest is decided; named only where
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
  width feet                // across, west to east as the room lies; a round room's diameter
  length feet               // north to south
  xyz point opt drawn       // x,y,z: its centre from its block's, its floor from the block's floor; its plan's, written by `tools/design.py apply`;
                            // a block states it for every room or for none
  against anchor opt drawn  // touching another room of its block, its xyz then a slide across the side and a gap along it
  outline outline opt drawn // a "poly" where no shape draws the room: its extent its width and length, centred
                            // on its place
  height feet opt           // floor to roof, where it matters at the table
  shape Room_Shape opt      // rect where unset
  open Yes_No opt           // yes: under the sky, as a terrace or a court is
  flooded Yes_No opt        // yes: water stands over its floor
  layout string
  mark entry Factions list opt   // the faction whose Identity shows here
  left entry History list opt    // the event whose Left mark shows here
}
node Encounter {
  one-of Creature NamedCreature Faction
  doing string
  reaction Reaction
  answers time opt          // how soon it reaches an alarm raised elsewhere in its region; unset, it does not come
  want string opt
  know string opt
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
  one-of Purchase opt       // what it sells a party; a DANGEROUS region keeps no shop
}
node Purchase {
  type Purchase_Type
  item string
  price price
  per gloss opt             // what one price buys: "a night", "each"
  limit gloss opt           // the stock, hours or terms that cap it
}
node Faction {
  faction entry Factions
  present number
  members string
}
node Procedure {
  procedure entry "Local Procedures"
}
node Purpose {
  unique string opt
  pressure string opt
  signs location list opt
}
node Hazard {
  type Hazard_Type
  damage Damage_Type
  test Test
  wound Wound_Type opt      // a Lethal Test of Constitution's: one of setting/Brief.md's Procedures wounds
  condition gloss opt       // a Nuisance or Damaging Test's: a name in Procedures.md's Conditions
  tests number range="1-3" opt   // a Lethal Test's severity
  at Part opt               // where it stands in its room, set in from the walls; unstated, its map's rule places it
  against Side opt          // the wall it stands against, found as a Connection's `wall` is; with `at`, that end of it
  one-of Secret
}
node Mystery {
  type Mystery_Type
  effect string
  test Test opt             // where it asks one; then a Hazard's damage, wound, condition and tests rules hold
  damage Damage_Type opt
  wound Wound_Type opt
  condition gloss opt
  tests number range="1-3" opt
  at Part opt               // where it stands in its room, set in from the walls; unstated, its map's rule places it
  against Side opt          // the wall it stands against, found as a Connection's `wall` is; with `at`, that end of it
  one-of Secret
}
node Reward {
  container gloss
  contents pull Contents_Type
  at Part opt               // where it stands in its room, set in from the walls; unstated, its map's rule places it
  against Side opt          // the wall it stands against, found as a Connection's `wall` is; with `at`, that end of it
  one-of Encounter Hazard Mystery Secret Lock opt
}
node Connection {
  to location
  type Connection_Type      // the door at this end: one door, the same both sides, where the rooms touch
  bearing Compass opt drawn // where the far end lies from this one, on a sloping way out of the block
  distance distance opt drawn   // with bearing; a way between two rooms of a block states neither
  climb feet opt            // up, or down where negative, where the way changes level
  wall Compass opt drawn    // where it leaves this room: the door stands where the line from the room's centre on this
                            // bearing meets its wall, or as near as a door fits
  orientation gloss opt     // the same in words, for the reader
  width feet opt            // where it differs from its block's; within both rooms' footprints
  height feet opt
  one-of Encounter Hazard Mystery Secret Lock opt
}
node Block {               // one level: a map of its own
  name string
  locations location list
  xyz point opt drawn       // x,y,z: its centre from its region's origin, the first block's usually 0,0,0; written by
                            // `tools/space.py settle`, a later one over or under the block a climbing way joins it to
  against anchor opt drawn  // touching another block of its region, its xyz then a slide and a gap
  outline outline opt drawn // the ground its rooms lie in, its plan's; stated where they state xyz
  width feet opt            // of its passages, where they differ from the seed's Conditions
  height feet opt
}
node Rock {                // ground within a block that no room or passage takes: a shaft, a collapse, a solid core
  what gloss                // what fills it, written on its map
  outline outline           // feet round its xyz
  xyz point opt             // its centre from its block's; the block's centre where unstated
}
node Secret {              // what sets off or opens the thing it sits on, and what gives it away
  trigger gloss
  tell gloss
  knows gloss opt           // who knows it, or nobody
  fact string opt           // what it hides, where the node it sits on does not say
}
node Lock {
  key entry Keys
}

folder Dangerous type=Dangerous_Type {
  Locations Location
  Purpose Purpose
  Dressing Dressing
  Challenges Encounter Hazard Mystery
  Rewards Reward
  Procedures Procedure
  Blocks Block Rock
  Connections Connection
  Design Design Layout Room Route Void Place Link Part
}
```
