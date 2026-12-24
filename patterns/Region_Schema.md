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
- its `design`, `setting/region/[Code]/Design.md`, for a DANGEROUS region and any region whose `setting/Brief.md` node
  has a `design` line: what its blocks are to look like, written at step 3e from `Locations.md`, before any other table.
  Each block is one `Design`, then the lines that state it - in DANGEROUS a plan's `Layout`, `Room`, `Route` and
  `Void`; in SAFE and WILD `Layout`, `Fill`, `Plot`, `Street`, `Tie`, `Fabric`, `Watch` and `Void` - and, once solved, a `Place` for each location and,
  in DANGEROUS, a `Link` for each way inside the block and a `Part` for each of its rooms no location
  holds. Once the user approves a design, the tables are written to agree with it.

Every brief sentence carries something usable at the table - a name, count, price, place,
distance or ruling; why a place exists or how it feels is cut. A brief is read beside the
region's maps, `Ground.md` and what is drawn: it says what they cannot, what a party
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
  elevation span opt        // a WILD region's: the heights its locations keep to, from setting/Brief.md's ground height
  outline outline opt drawn // its area on its home sheet; written by `tools/maps.py place`
}

enum Safe_Kind steading thorp village town seat hold   // a household; a few; trades; a market and authority;
                                                        // a greater power's seat; a garrison with folk under its walls
enum Terrain hills mountains plains forest swamp desert jungle coast sea underground   // one, or two in combination; sea: open
// water, a reef or a lagoon, its ground water or deep on its sheet; underground: a cavern or delving under the surface
enum Dangerous_Kind collection "single holding"   // a worked complex in blocks, sized by its die; one occupant's home, sized by what it holds -
                                                  // a lair or a seat, never a complex of rooms with no master

enum Link_Kind door passage   // a door through a wall two rooms share; a passage between rooms that do not touch
enum Facing north south east west north-east south-east south-west north-west   // the side of its parent a thing keeps to
enum Side n s e w           // the half of that side: w or e on a north or south one, n or s on an east or west one
enum Arrange cluster row column grid spine ring split court radial   // how a layout sets its rooms against one another
enum Plan_Shape rect hall round oval octagon hexagon diamond cave organic apse ell cross irregular   // a plan's room: a Room_Shape;
                            // oval a round room's ellipse; organic a smooth cave; apse a rect rounded at the end away from its
                            // facing; ell, cross and irregular a rect cut back at its corners
enum Door_Kind door secret locked portcullis arch double open none
enum Passage_Style built natural   // natural: rough walls
enum Runs none short long mixed   // how far a way between layouts goes: none, they stand wall to wall, a door between; mixed, some so and some long
enum Course straight winding
enum Corridors few some many   // few: the least that join every layout; some: half the rest between neighbours too; many: all of them
enum Route_Line straight    // a cleft: straight from one edge of its block to another
enum Stair up down
enum Yes_No yes no
enum Bow north east south west
enum Layout_Links auto none   // auto: its arrangement joins its rooms; none: only routes join its locations

node Design {               // a block's design, opening with its id
  locations location list   // every location of the block; Locations.md holds exactly these
  xyz point opt             // its centre from its region's origin, as Blocks.md's; with a slot, from that
  slot string opt           // a settlement: the slot of Terrain.md it stands at, [landform].[slot]
  outline outline opt       // the ground its rooms fill and never leave; unset, they lie as they please round xyz and the outline is the hull of what they hold;
                            // its drawing comes as near setting/Brief.md's footprint as a readable layout allows
  fill string opt           // the share of the outline carved, rooms and passages, the rest rock: "N%", which a plan's ready layouts
                            // and rooms of no stated size are stretched or shrunk to meet, or "N-M%", which holds them at their size; unset, setting/Brief.md's design line
  pack Pack opt             // a plan: where in the outline its layouts gather; even where it states corridors
  angle number opt          // a plan: degrees clockwise its rooms and passages are turned, and a rect outline; a poly is stated as it lies
  pad string opt            // "N feet" kept clear round each room, so joined rooms stand twice it apart, a passage between
  hull outline opt drawn    // where it states no outline, the ground the solved rooms and ways hold, which Blocks.md draws
  seed number opt drawn     // the solver's seed for the places below
  stretch number opt drawn  // the steps its layouts were stretched to meet its fill; below none, shrunk
  gave text opt drawn       // a plan: the goals its solve set aside
  score string opt drawn    // the engine's score for that seed, out of 100
  approved string opt       // the date the user approved it; only their word sets it
  facing Facing opt         // a plan: the side of the region it keeps to, where it states no xyz
  side Side opt
  width feet opt            // a plan: its passages' width, 5 or 10; 10 where unset
  corridors Corridors opt   // a plan: how many passages join its layouts, beside its Route lines; unset, the Route lines alone
  runs Runs opt             // a plan: how far a way between two of its layouts goes, where its Route states no length; short where unset
  course Course opt         // a plan: how they go, where a Route states none; unset, whichever is shorter
  keep text opt             // a plan: which of shape, size, fill, runs, pack, course, place it holds to longest, first to last; unset, that order
  bow Bow opt               // a plan: the block is a ship: its hull is drawn round its rooms, its bow this way, in open water
  height feet opt           // a plan: floor to roof; no room of it stands higher, and no other block lies between; 10 where unset
  style Passage_Style opt   // a plan: its passages' walls, where a Route states none; built where unset
  who entry Bestiary Factions "Named Creatures" list opt   // a plan: who holds it and what lives there
  diagonals Yes_No opt      // a plan: no, and no passage runs on the diagonal; yes where unset
}
node Layout {               // a plan: a group of rooms set against one another, placed in the block as one, opening with the block's id;
                            // a settlement: places set along a street of the layout's own name, which takes only `id`, `pattern`,
                            // `locations`, `facing`, `from`, `to` and `homes`
  id tag                    // its name, which a Room and a Route cite
  pattern tag opt           // a ready layout: of the block-plan skill's layouts/, for its arrange and Room lines; a settlement's, of block-design's
  turn number opt           // 0, 90, 180 or 270: the pattern turned that far clockwise; unset, however it lies best
  locations location list opt   // the locations that take the pattern's rooms, in its order; its last rooms are left out where they run short
  arrange Arrange opt       // cluster where unset; a spine's or ring's first room (or entry) is its hall or hub
  gap feet opt              // between its rooms; 0, sharing walls, where unset
  xyz point opt             // its centre from the block's; unset, where its routes run best
  facing Facing opt         // unset xyz: the side of the block it keeps to
  side Side opt
  entry location opt        // the room a route to the layout reaches, and a spine's hall or a ring's hub
  links Layout_Links opt    // auto where unset
  cols number opt           // a grid's rooms a row
  align Side opt            // a row's or column's rooms lined up on one side; centred where unset
  door Door_Kind opt        // the door between its rooms; door where unset
  width feet opt            // split and court: the ground it fills, across and along; unset, its rooms' sum
  length feet opt
  loops percent opt         // split: the share of its other shared walls given a door, once every room is reached; 15% where unset
  depth feet opt            // court: from the yard to the outer wall; 20 where unset
  sweep number opt          // radial: the degrees its rooms spread over; 360 where unset
  bearing number opt        // radial: degrees clockwise from north at the middle of the sweep; 0 where unset
  from text opt             // a settlement: where its street starts and ends, as a Street's
  to text opt
  homes number opt          // a settlement: the unkeyed buildings along its street; its pattern's count where unset
}
node Room {                 // a plan: one location, opening with its code, or rooms no location holds, opening with the block's id
  layout tag opt            // the layout it is part of; the block's own where unset
  width feet opt            // across and along, in 10 ft steps; 20 where unset
  length feet opt
  shape Plan_Shape opt      // rect where unset
  xyz point opt             // its centre from its layout's, or the block's: a place asked for, met as nearly as a coherent layout allows
  facing Facing opt         // unset xyz: the side of its parent it keeps to; in a ring, the hub's side it stands on
  side Side opt
  count number opt          // opening with the block's id: how many such rooms
  label string opt          // a name for a room no location holds
}
node Route {                // a plan: a way between two or more ends, opening with the block's id; every goal it states gives way to a route that works
  ends text                 // "end, end, ...": each a location, a layout, this block (its edge), a location of another block, or - between two
                            // blocks - a block, for whichever of its rooms suits, which accept then writes in its place; then
                            // ":facing" - the wall it leaves by, a layout's or block's outermost on that side - then ":side", its half
  at point opt              // a way to a block beside this one: where it crosses their border, from the region's origin; unset, where the first of the two solved finds best, which accept writes
  length run opt            // the Design's runs where unset, else short; long, as long as fits; of its first two ends
  kind Link_Kind opt        // door: through a wall the first two ends share, set against one another; passage where unset
  door Door_Kind list opt   // the door at each end: one for all, or one an end
  width feet opt            // 5 or 10; the Design's where unset
  stair Stair opt           // a way out of the block drawn as a stair in its room; a block over or under is one unasked
  style Passage_Style opt   // built where unset
  diagonal Yes_No opt       // no: this route keeps to straight runs; yes where unset
  course Course opt         // the Design's where unset
  line Route_Line opt       // a cleft, laid before the rooms, which keep off it, and crossed by passages; up to 20 ft wide
  label string opt          // a note; a cleft's, at each edge
}
enum Plot_Kind sea lake pond river stream beach field garden orchard wood scrub marsh graveyard paddock square yard rubble
node Fill {                 // SAFE and WILD: locations as buildings the solver places, each the kind its type gives; the block's first stands at its centre
  locations location list
  width feet opt            // each one's across and along; 20 where unset
  length feet opt
  shape Room_Shape opt      // rect where unset; round and octagon are drawn as such
  xyz point opt             // its centre from its block's: a place it must stand at, as a Secret does; unset, where its street, its ties and the ground suit
  facing Facing opt         // a Gate: the side of the wall it is cut in; unset, a place of its own, as a landing is
  outside Yes_No opt        // yes: beyond the wall
}
node Plot {                 // SAFE and WILD: the settlement's own ground, drawn in place of its sheet's; no building or wall stands in its water
  kind Plot_Kind
  outline outline opt       // what it fills, feet round its xyz
  xyz point opt
  line text opt             // a river's or stream's middle, "x,y x,y ..."
  width feet opt            // a river's or stream's; 20 where unset
}
node Tie {                  // SAFE and WILD: how one location lies from another, which the solver weighs: a bearing, a distance or both
  from location
  to location
  bearing Compass opt
  distance distance opt
}
node Street {               // SAFE and WILD: a street, the buildings it runs past in order from its start
  id tag opt
  past text opt             // "code, code, ...", each with ":left" or ":right" where the side matters
  kind gloss opt            // a road kind; a street where unset
  crosses text opt          // the streets it may cross at a junction
  from text opt             // where it starts and ends: a Gate with a facing; a street; a location; a Facing, for a gate no location holds
  to text opt               // on that side; or another block, for a gate toward it and a way on to that block's own
}
node Fabric {               // SAFE and WILD: what stands between the keyed places, drawn and never keyed, opening with the block's id
  kind gloss                // a building kind: ruin, house, ...
  share percent opt         // the share of a street's front it lines round what stands there; or
  count number opt          // how many, laid out with the rest along `street`
  street tag opt            // the street it lines; with a share, unset, every street no other Fabric lines
}
node Watch {                // SAFE and WILD: who sees what - from one location an open line to each other, no building between
  from location
  to location list
}
node Void {                 // ground within the block that no location or way takes; in DANGEROUS the block's Rock
  what gloss                // what fills it, written on its map
  outline outline           // feet round its xyz
  xyz point opt             // its centre from its block's; the block's centre where unstated
}
node Place {                // opening with a location code: where the solver put it; written by `tools/design.py accept`
  xyz point drawn
  outline outline opt drawn // a "poly" where no shape draws the room
  shape Room_Shape opt drawn
  angle number opt drawn    // a settlement's: degrees clockwise its building is turned
}
node Part {                 // opening with a location code: one of its rooms no table addresses - a plan's room no location holds,
                            // given to the location it opens off; its write-up holds it, and nothing outside the location leads to it
  id tag drawn              // its letter: the location's code and it label the room on the map
  xyz point drawn
  outline outline drawn
  shape Room_Shape opt drawn
  opens string drawn        // the room it opens off: its location, or another of its parts by label
  kind Link_Kind drawn
}
node Link {                 // opening with a location code: a way to another location of the block, or of another block of the region; written by `accept`
  to location drawn
  kind Link_Kind drawn
}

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
