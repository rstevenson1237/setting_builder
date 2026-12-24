# Setting Schema

Every setting file in `setting/`: its fields, under the `table` line naming it, written in
`patterns/Common_Schema.md`'s values. A table's `cite=` is the label another file cites one
of its entries by: `(Label: Title)`. Its `stat=`, fields set
on one line under the entry's title, as a referee scans a stat block; its `timeline=`, a field
the site and PDF set its entries on a rail by, in the file's order, marking each era its
enum opens with; its `glossary=`, a field whose `- ` items, each a term then ` = ` or ` - `,
the site and PDF gather from every entry into one list, each term with the names using it.

```kdl
// -- GENRE.md answers, once each and in this order: Reference (the work modelled on, and
//    what it sets against what); Lethality (what one wrong roll costs); Magic level (who
//    works magic, how often, at what cost); Authority (how far a power's writ reaches);
//    Allegiance (the sides, and how a stranger's is read); Population density (how far
//    apart settled places sit, and what lies between); Decay (how far past its peak a
//    settled place stands); Player characters (who they are, what stands behind them);
//    Reward (what they are after, what having it does); Naming (which tongue proper nouns
//    are coined from, which are left plain). Nothing here answers one differently.

// -- Setting.md: its name, its form (a Place_Form, as a `Form:` line), a tag line no other setting of its genre fits, and an outline
//    of two or three sentences: what the party does here, a pressure already going wrong
//    that is not aimed at them, and what this setting has that a generic one lacks.

// -- Procedures.md: what the ruleset assumes a setting provides, once for the whole setting:
//    how a hazard is stated (a trigger, a Test, a count of Tests, a penalty), a Wound table
//    for each damage Type BRIEF.md lists and a Madness table where it asks for one, the
//    Conditions, the coin and ordinary prices, time and distance, weather, encounter
//    distance, the Danger bands and carousing. It restates none of the ruleset and holds
//    nothing that belongs to one place. Tailoring adjusts, never replaces.

// -- Tongues. A coinage is registered under its tongue's "Coined here", decomposed into
//    that tongue's roots and affixes and glossed once; it is used only in a name whose
//    Name_Form is family or tongue, and each such name is a coinage recorded here.
enum Speakers present departed arrived side non-people jargon liturgy
table Language doc file="setting/Language.md" heading=2 title="Tongues of [Setting Name]" glossary="Coined here" {
  "Spoken by" Speakers
  Consonants text             // an inventory no other tongue shares
  Vowels text
  Syllable text               // a shape no other tongue shares, as (C)V(C)
  Affixes text                // each marks one thing: place, water, smallness, plural, belonging, age, direction, negation, title
  Roots text out=bullets      // "- root - gloss" lines naming ground, water, growth, weather, colour,
                              // body, making, exchange, light, the dead, number, direction - never abstractions
  "Coined here" text opt out=bullets   // "- Noun = root + root - what it means"
}

// -- Creatures. One stat block is one creature, or one swarm fought as a single thing.
//    AD is d6 only, with no bonus as the baseline; a tougher creature gets more dice, and a bonus
//    or penalty tells one creature from another at the same dice. A proper name
//    means a Named Creature; ordinary wildlife is a WILD region's Terrain, not an entry.
// Men human; Humanoid a non-human people; Giant a people over twice human size; Beast an
// animal, natural or grown past it; Wyrm a great reptile; Undead a dead thing not stopped;
// Construct a made thing; Horror no natural kind; Fey bound by its own rules; Fiend from
// outside the world; Fantasy this setting's own.
enum Bestiary_Type Men Humanoid Giant Beast Wyrm Undead Construct Horror Fey Fiend Fantasy
enum Sign "a mark" "a track" "a sound" "a smell"
table Bestiary entry file="setting/Bestiary.md" stat="AD MA Numbers Special" {
  Type Bestiary_Type
  AD dice count="1-18" bonus="-2..6"   // 1 a man's match; 2-3 superior; 4-5 larger, highly dangerous;
                                       // 6-8 supernatural; 9-12 gargantuan; 13-16 served; 17-18 a titan
  Special text                         // what its dice do not say, a line per ability, or `none`
  MA number range="2-6" opt            // dice rolled at once in Encounter Initiative, each its own action, about AD/4; omitted at 1
  Sight text                           // what a party sees of any creature of the kind when it comes into view
  Range text opt                       // where it lives and what it eats
  Numbers number opt                   // how many one lair or band holds
  Sign Sign opt                        // what reaches a party before it does
  Disposition text opt                 // what it does on being met, before anyone fights
  Description text                     // the referee's read of it, written from Sight, Range, Sign and Disposition
}

table "Named Creatures" entry file="setting/NamedCreatures.md" cite="Named Creature" stat="AD MA Special" {   // as an Encounter meets it
  Form Name_Form              // of its title
  Type Bestiary_Type
  AD dice count="1-18" bonus="-2..6"
  Special text                // what its dice do not say, or `none`
  MA number range="2-6" opt
  "Appears at" place from=NamedCreature
  Reacts text                 // what it does on meeting a party
  Wants text                  // a standing goal, stated without the party
  Asks text opt               // what it wants of a party, and what it offers for it
  Knows text opt
  Member entry Factions opt   // the faction it leads or belongs to
  Quest entry Quests opt      // the quest it gives; left empty until Quests.md is written (step 4d)
  Description text            // one to three sentences, as a Bestiary entry's
}

// -- Factions. AD is set against other factions' dice and nothing else; a goal is a
//    condition acted on every turn, never a countdown. Relations are read from the
//    faction's own side, so two can differ.
enum Want route resource person cleared sealed legitimacy debt rival knowing hiding
enum Relation Friendly Tolerated Neutral Antipathy Hatred   // 5 to 1, each with a die: d12 d10 d8 d6 d4
table Factions entry file="setting/Factions.md" cite=Faction {
  Form Name_Form              // of its title
  Gloss gloss opt             // what the common tongue calls it, written wherever it is named in prose; a tongue title's only
  AD dice bonus="0..0"
  Want Want                   // concrete enough to be interfered with
  Identity text               // repeated identically everywhere: colour, device, habit, arms, mark, phrase, tongue
  Resources text              // assets, territory, coin or manpower it can spend
  Knowledge text              // what makes it worth dealing with rather than only fighting
  Tactics text                // its move when contested
  Reactions text              // noticed, crossed, injured
  Goals text                  // the objectives driving it now
  Relations relation          // each other faction, by Relation
  Fields entry Bestiary list none
}

// -- The past and the rules. An event is a fact, never a clock aimed at the party, stated
//    in two sentences at most. A truth is a class, shows at more than one rating, sharpens
//    GENRE.md and never overrides it; a mystery or open truth says it is one.
enum Age recent living old ancient   // within ten years; within living memory; recorded but not remembered; before any record
table History entry file="setting/History.md" timeline=When {
  When Age                    // then the years ago, vaguer the older it is; entries run oldest first
  Event text
  Left text                   // the physical mark findable now
  Codes place from=Dressing none
}
table Truths entry file="setting/Truths.md" layout="rows" {
  Truth text                  // the rule in one sentence, not its mood; where two files answer one
                              // question differently, the answer the referee holds is set here
  Handle text                 // an act a referee could adjudicate
  Codes place none
}

// -- Rumours: no speaker built in, and never what the players should do. A P names its
//    false half (elsewhere, count, taken, person, creature, cause, age, survivor); U is
//    the referee's by design: nothing in the build confirms or denies it, and its Settled
//    at is none. Each points at a region, location, person, creature,
//    treasure, event, truth, faction, route or price.
enum Truth_Mark T P F U
table Rumours roll file="setting/Rumours.md" {
  "#" number
  Rumour text
  "T/P/F/U" Truth_Mark
  "Settled at" place none     // and for a P, which half is false; for a U, none, then where a party would look
}

// -- Finds. A result is the thing itself, tied to no place or container. Value is in
//    cn at about 100 per wt; wt 0 is pocketed, 1 one hand, 2 both, 3+ more
//    than one carrier, and is never shrunk to keep a number tidy.
table "Treasure I" roll file="setting/Treasure1.md" title="Treasure Table I - Scavenged Loot" {
  "#" number
  Item text
  Value number
  Wt number
}
enum Quality poor normal fine masterwork cursed   // masterwork always has an effect; cursed presents as fine or masterwork
table "Treasure II" roll file="setting/Treasure2.md" title="Treasure Table II - Equipment and Armaments" {
  "#" number
  Item text
  Quality Quality
  Effect text                 // or -
  Value number
  Wt number
}
table "Treasure III" roll file="setting/Treasure3.md" as="Treasure I" title="Treasure Table III - Gems and Jewelry"
table "Treasure IV" roll file="setting/Treasure4.md" as="Treasure I" title="Treasure Table IV - Luxury and Trade Goods"
table "Treasure V" roll file="setting/Treasure5.md" as="Treasure I" title="Treasure Table V - Treasure Cache"
enum Lasts once charges lasting
table Magic roll file="setting/Magic.md" title="Magic Table" {
  "#" number
  Item text
  Does text                   // plainly enough to adjudicate, at GENRE.md's Magic level
  Lasts Lasts
  Tell text                   // what shows it is magic before use
  Value number
  Wt number
}
table Hoards entry file="setting/Hoards.md" cite=Hoard {   // one owner, one location
  "Found at" place from=Reward
  Owner entry Bestiary Factions "Named Creatures"   // the entry that gathered it
  Items finds
}
enum Does once class adjacent solution knowledge passage ward
enum Cost toll noticed bound desperate foreign sought forbidden
enum Origin event truth lost reclaimed grave unlikely unmade   // never one nothing established accounts for
table "Unique Treasures" entry file="setting/UniqueTreasures.md" cite="Unique Treasure" {
  "Found at" place from=Reward
  Does Does
  Cost Cost list none
  Origin Origin               // then the entry that accounts for it
  Description text            // what it is, does and costs, in a referee's words
}
enum Reading time tongue rite cost
table "Magical Tomes" entry file="setting/MagicalTomes.md" cite="Magical Tome" {   // learned, never discharged
  "Found at" place from=Reward
  Teaches text                // what a reader able to use it learns
  Reading Reading
}

// -- A procedure that belongs to a place: a table to roll (forage, hunt, a region's weather),
//    a contest played out (a tavern game), or a rule a place adds to a standing move. It
//    extends one rule of campaign/ and is never a second way to do what that rule or
//    Procedures.md already settles.
enum Proc_Kind table contest variant
enum Roll_Die Combat Skill Magic Difficulty d6   // an Action Die, the region's Difficulty die, or a d6
table "Local Procedures" entry file="setting/LocalProcedures.md" cite="Local Procedure" {
  Kind Proc_Kind
  Extends rule
  "Found at" place from=Procedure
  Roll Roll_Die               // then whose it is, and what it decides
  Stakes text                 // what a party risks and what it can win, coin in cn
  Results text out=bullets    // each row or rung of the result on its own `- ` line
  Tell text                   // what shows a party it can be done here
}

// -- Lore is a made thing with an author inside the setting, wrong or partial (unknowing,
//    lying, secondhand, late, interested, unfinished); never spoken, never omniscient.
enum Lore_Form written cut woven drawn arranged
enum Lore_Does purpose connection hook naming dating contradiction translation   // translation: a clue to reading a tongue's script
table Lore entry file="setting/Lore.md" cite=Lore {
  Form Lore_Form
  "Found at" place from=Reward
  Voice text                  // whose, and how they are wrong or partial
  Does Lore_Does list
  Text text                   // read aloud in under a minute
}

// -- A key opens a lock at another location; one that opens nothing is treasure, and
//    none gates its own room.
enum Key_Form key profile fitting seal token bone word measure fragment
enum Apart deliberate transit loot burial trust later
enum Key_Link maker material measure tongue wear inscription record
table Keys entry file="setting/Keys.md" cite=Keys layout="rows" {
  Name text
  Form Key_Form
  "Found at" place from=Reward
  Opens place from=Lock       // the location its lock opens into: its way's `to`
  Feature text                // which Feature it fits, and what it does
  Apart Apart
  Connection Key_Link list
}

// -- A quest points one way, and says where, or `none` when that is off this map.
enum Ask retrieve find deliver destroy verify take collect recover message
enum Reluctance unable burned shamed needed "turned back"
enum Obstacle living guarded fragile watched contested misplaced misdescribed
// -- Terrain.md: a sheet's ground, designed before any location is written. A sheet with `land=island` is drawn from it
//    alone. Its places are squares of the sheet, "column,row" from the north-west corner; the `terrain-design` skill's
//    landforms/ are in squares from their middle, across then out.
enum Shore coast border inland     // what a landform stands on: out is to sea, over the border, or the way it faces
enum Over water land
enum Crossing_Kind land water
value scale                        // a number: 1 as its file draws it
value squares                      // "x,y", or "x,y x,y x,y ..." round a shape
node Land {                        // an island, opening with its sheet's name; an Area holds each part of it
  coast squares                    // drawn wandering a little, so it wants few corners
}
node Area {                        // a region's ground, opening with its code: a block of the land
  in squares                       // its way in, a whole square
  outline squares                  // drawn freely over its neighbours' and the sea: land two hold is the first one's, land none
                                   // holds the nearest's, so the regions lock together along borders both share
  also string opt                  // what else grows or lies on it, "forest 20% edges, grass 10%": each its share of the ground no landform
                                   // takes, and where it gathers, as a Pack; even where unstated
  pack Pack opt                    // where its inland landforms gather; even where unset
  keep text opt                    // which of side, near, size, pack its landforms hold to longest; unset, that order
}
node Landform {                    // a ready landform on a region's ground, opening with the region's code
  id tag                           // its name, which a slot is called by: C.cove.beach
  pattern tag                      // a file of landforms/
  side Compass opt                 // the part of its region it keeps to
  near string opt                  // another landform it stands by: [Region].[id]
  with region opt                  // on a border: the region over it
  size scale opt
  at squares opt                   // its middle, written by `tools/terrain.py solve` where unset
  turn number opt                  // degrees clockwise from out being north, as `at`
  ground Ground_Type opt           // what its pieces that state none are, as a ridge's bare top; its region's own where unset
  why string opt                   // what it is there to do in play
  on Shore opt                     // a ready landform's own, in its file alone
}
node River {                       // opening with the region it rises in
  through text                     // slots and squares, source first, water last
}
node Crossing {                    // a way from one region to another, opening with the first
  to region
  by string                        // the slot it goes through, or open where nothing bars the way
  kind Crossing_Kind opt           // water where it goes by boat; land where unset
}
node Sight {                       // what must be seen from where, opening with the region looked from
  from string                      // a slot or a square
  to string
  rise feet opt                    // how far what stands there reaches over its ground; 10 where unset
}
node Piece {                       // of a ready landform: one shape of ground, a later over an earlier
  ground Ground_Type opt           // its region's own where unset
  height span opt
  outline squares                  // "poly x,y x,y x,y ..." or "circle R"
  at squares opt                   // its middle
  over Over opt                    // laid only where the ground is already that
}
node Slot {                        // of a ready landform: a place in it that suits a location
  id tag
  at squares
  ground Ground_Type opt           // what lies under it; any land where unset
  takes text                       // what would stand there, and why there
}

// -- Sheets.md: written by `tools/maps.py place`, never by hand. Where each region's way in
//    lies on each sheet BRIEF.md asks for, in squares from the north-west corner; its home
//    sheet is the finest listing it, and its area there its Region's outline.
table Sheets entry file="setting/Sheets.md" layout="rows" {
  Name text                   // the sheet and the region, as "Frontier C"
  Sheet text
  Region text
  "Way in" text
}
enum Pay fee share favour loan bait
table Quests entry file="setting/Quests.md" cite=Quest layout="rows" {
  Name text
  Ask Ask
  Giver text                  // who wants it, and how a party hears of it
  Reluctance Reluctance
  Object text                 // what, specifically
  Obstacle Obstacle
  Truth text opt              // what is so, where the Obstacle is misdescribed or misplaced: the referee's answer
  Terms Pay                   // then the giver's own words
  "Points to" place none
}
```
