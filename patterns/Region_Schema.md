# Region Schema

What `setting/region/` holds: the gazetteer, `Regions.md`, one `Region` node a region, then for
each region, by rating, beside its tables:

- its `seed`, the nodes of `setting/region/[Code]/Seed.md`, written before any location
  exists and naming none, each opening with the region code. A `seed` line names its
  nodes in order, each `=N`, exactly N, or `="1+"`; a node its rating's schema defines is
  that rating's own.
- its `brief`, `setting/region/[Code].md`, written from the seed and the tables and stale
  when they change: the seed's fields as prose, then one list field per `holds=`, each
  item opening with the codes it is about. `holds=` names location types, `entrance`
  (a location joined to a region that is not DANGEROUS) or `rest`; each location is held
  by the first field naming it, and named by exactly that one; a list field that holds no
  location is left out. How long each field or item runs is `setting/Brief.md`'s `words`.
- what is `drawn` from the seed and the tables beside the brief, never written: Conditions,
  Inhabitants, Services, Procedures, Loot, Alarm, Leads, Secrets.

Every brief sentence carries something usable at the table - a name, count, price, place,
distance or ruling; why a place exists or how it feels is cut. A brief is read beside the
region's maps and what is drawn: it says what they cannot, what a party
notices and hears, and restates no place, size, height, person or price they show.

```kdl
enum Rating SAFE WILD DANGEROUS
enum Region_Die d4 d6 d8 d10 d12
node Region file="setting/region/Regions.md" {   // opens with the region's code; one or two capital letters, ascending; a first letter holds one region or a group (FA, FB), never both
  name string               // per setting/Genre.md's Naming
  form Place_Form           // of the name
  gloss gloss               // what a tongue name means; `none` where the name is plain
  rating Rating
  die Region_Die            // setting/Brief.md's, per Procedures.md
  joins region list         // every region it borders, and the WILD region a DANGEROUS one opens from; a join is mutual
  tag string                // one phrase, the region one step past its name
  xyz point opt drawn       // its way in from the setting's origin: x,y,z for a SAFE or DANGEROUS region, x,y for a WILD one;
                            // written by `tools/space.py settle` from its sheet and joins
  elevation span opt        // a WILD region's: the heights its locations keep to
  outline outline opt drawn // its area, where no sheet's map draws it
}

enum Safe_Kind steading thorp village town seat hold   // a household; a few; trades; a market and authority;
                                                        // a greater power's seat; a garrison with folk under its walls
enum Terrain hills mountains plains forest swamp desert jungle coast sea underground   // one, or two in combination; sea: open
// water, a reef or a lagoon, its ground water or deep on its sheet; underground: a cavern or delving under the surface
enum Dangerous_Kind collection "single holding"   // a worked complex in blocks, sized by its die; one occupant's home, sized by what it holds -
                                                  // a lair or a seat, never a complex of rooms with no master

enum Side n s e w           // the half of that side: w or e on a north or south one, n or s on an east or west one
enum Yes_No yes no

node Rung {                 // what the situation does next, true whether or not a party engages
  if string                 // what sets it off
  then text                 // what follows
}
node Entry {                // a way in
  name gloss
  from string opt           // where it opens from
  stands text               // who or what stands at it or watches it
  takes text opt            // what passing takes; a word, key or token it takes is a Lock on the
                            // way's Connection, naming a Key that says where it is found
  refused text opt          // what befalls the turned away
}

region Safe {
  seed Seed=1 View=1 Rung=2 Entry="1+" Law="1+"
  brief {
    Overview text           // the Seed and both Rungs, each with what sets it off
    View text
    Approach text           // every Entry
    Law text                // every Law
    Arrival text list out=bullets holds=Gate    // what a party meets there that the Approach does not say
    Plan text               // how the locations sit, what is reached through what
    Places text list out=bullets holds=rest     // what each holds and what a party goes there for, what is noticed
                                    // or heard there, a secret shown only as what a party can notice
    Tables text out=table   // d6 Events
  }
  drawn Inhabitants Services Loot Leads Secrets
}

region Wild {
  seed Seed=1 Rung=2 Entry="1+" Ruling="1+"
  brief {
    Overview text           // the Seed and both Rungs, each with what sets it off
    Approach text           // every Entry, and the crossing on and off the best route
    Terrain text            // the Seed's terrain, then every Ruling
    Ways text list out=bullets holds=Route      // how long it takes, its stops in order and where each leads
    Landmarks text list out=bullets holds=Landmark   // what shows of it and from how far, how it is reached from a Way
    Places text list out=bullets holds=rest     // what is noticed or heard there, a secret shown only as what a party can notice
    Tables text out=table   // d6 Encounter
  }
  drawn Inhabitants Services Loot Procedures Leads Secrets
}

region Dangerous {
  seed Seed=1 Rung=2 Entry="1+" Conditions=1
  brief {
    Overview text           // the Seed and both Rungs, each with what sets it off
    Approach text           // every Entry
    Entrances text list out=bullets holds=entrance   // how it shows from outside
    Prizes text list out=bullets holds=High     // what holds it, and its prize
    Places text list out=bullets holds=rest     // what is noticed or heard there, a secret shown only as what a party can notice
    Tables text out=table   // d6 Danger: its rows numbered 6 (noticing) down to 1 (acting), in that order
  }
  drawn Conditions Inhabitants Services Loot Alarm Procedures Leads Secrets
}
```
