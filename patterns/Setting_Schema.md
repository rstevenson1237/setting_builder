# Setting Schema

Every setting file in `setting/`: its fields, under the `table` line naming it, written in
`patterns/Common_Schema.md`'s values. A table's `cite=` is the label another file cites one
of its entries by: `(Label: Title)`. Its `stat=`, fields set
on one line under the entry's title, as a referee scans a stat block; its `timeline=`, a field
the site and PDF set its entries on a rail by, in the file's order, marking each era its
enum opens with; its `glossary=`, a field whose `- ` items, each a term then ` = ` or ` - `,
the site and PDF gather from every entry into one list, each term with the names using it; its
`part=`, a field and the heading the site and PDF set above it and the fields after it.

A table of more than about 12 entries shows a Description, a few short phrases or sentences combining
its other fields; a shorter one shows each field, in short phrases or plain sentences.

```kdl
// -- setting/BRIEF.md's genre governs every file here, and nothing here answers one of its lines differently.

// -- Setting.md: its name, its form (a Place_Form, as a `Form:` line), a tag line no other setting of its genre fits, a `Calendar:` line
//    that dates what a `Rung` waits for, counted from the day play begins, and an outline
//    of two or three sentences: what the party does here, a pressure already going wrong
//    that is not aimed at them, and what this setting has that a generic one lacks.

// -- Procedures.md: what the ruleset assumes a setting provides, once for the whole setting:
//    how a hazard is stated (a trigger, a Test, a count of Tests, a penalty), a Wound table
//    for each damage Type setting/BRIEF.md lists and a Madness table where it asks for one, the
//    Conditions, the coin and ordinary prices, time and distance, weather, encounter
//    distance, the Danger bands and carousing. It restates none of the ruleset and holds
//    nothing that belongs to one place. Tailoring adjusts, never replaces.

// -- Tongues. A coinage is registered under its tongue's "Coined here", decomposed into
//    that tongue's roots and affixes and glossed once; it is used only in a name whose
//    Name_Form is family or tongue, and each such name is a coinage recorded here.
table Language doc file="setting/Language.md" heading=2 title="Tongues of [Setting Name]" glossary="Coined here" part="Consonants: Making new words" {
  Speakers text               // who speaks it?
  "What to know" text         // what does it tell a party, or change at the table?
  "Sounds like" text          // how does a referee voice it?
  "Without it" text opt       // what can a party that does not speak it still do, and who can interpret?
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
table Bestiary entry file="setting/Bestiary.md" stat="AD MA Numbers Special" {
  Type Bestiary_Type
  AD dice count="1-18" bonus="-2..6"   // 1 a man's match; 2-3 superior; 4-5 larger, highly dangerous;
                                       // 6-8 supernatural; 9-12 gargantuan; 13-16 served; 17-18 a titan
  Special text                         // what its dice do not say, a line per ability, or `none`
  MA number range="2-6" opt            // dice rolled at once in Encounter Initiative, each its own action, about AD/4; omitted at 1
  Numbers number opt                   // how many one lair or band holds
  // What does the referee need to know to run it? Each is of the whole kind, and an optional
  // one is left out where its answer is what any referee would assume.
  Appearance text                      // what do the players see?
  Goal text                            // what does it want?
  Habitat text opt                     // where is it usually found?
  Signs text opt                       // what could warn the players that it is near?
  Speech text opt                      // how well does it speak the common tongue, or is it silent? Left out for an ordinary person or animal
  "On meeting" text opt                // what does it do first, if it does not simply attack?
  Tactics text opt                     // how does it fight, if it does more than attack the nearest enemy?
  Defeat text opt                      // does it flee, surrender or fight to the death?
  Bargain text opt                     // what will it accept to leave the party alone?
  Description text                     // the answers above, combined into short phrases
}

table "Named Creatures" entry file="setting/NamedCreatures.md" cite="Named Creature" stat="AD MA Special" {   // as an Encounter meets it
  Form Name_Form              // of its title
  Type Bestiary_Type
  AD dice count="1-18" bonus="-2..6"
  Special text                // what its dice do not say, or `none`
  MA number range="2-6" opt
  "Appears at" place from=NamedCreature
  // Each in short phrases or plain sentences.
  Who text                    // who are they, and why do they matter to a party?
  "Playing them" text         // how do they look, speak and act? One mannerism is enough
  "On meeting" text           // what do they do first, and what changes it?
  Wants text                  // what is their goal, and why?
  Deal text opt               // what do they ask of a party, and what do they give for it, with prices
  Knows text opt              // what can a party learn from them? Name the location it is about
  "If attacked" text opt      // what do they do, who comes to help, and when do they give up?
  Member entry Factions opt   // the faction it leads or belongs to
  Quest entry Quests opt      // the quest it gives; left empty until Quests.md is written (step 4e)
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
  Resources text              // who leads it, then the assets, territory, coin or manpower it can spend
  Knowledge text              // what makes it worth dealing with rather than only fighting
  Tactics text                // what it does when contested, and what that gains it
  Reactions text              // noticed, crossed, injured
  Goals text                  // the objectives driving it now
  Relations relation          // each other faction, by Relation
  Fields entry Bestiary list none
}

// -- Peoples. Where someone is from: how a referee voices, feeds and dresses anyone the party meets.
//    A people is at home in its regions and met anywhere, holds no opinion as one, and is
//    neither a faction nor a creature kind.
table Peoples entry file="setting/Peoples.md" cite=People {
  Form Name_Form              // of its title
  Gloss gloss opt             // as a faction's
  Home region list            // then where in them, and how they live there
  Look text                   // what tells them at sight: dress and what they carry, before the body
  Tongue entry Language       // their own, which their goods and names are coined in
  Speech text                 // how they bend the common tongue: a turn of phrase or two a referee can say aloud
  Names text                  // how a name is made, with parts enough that people of one town open differently, and some ready to use
  Fare text                   // a dish, a drink, and how a stranger is fed
  Goods entry Goods list      // what they are known for, each from one of their regions
  Custom text                 // one thing they do that no other people does, and what keeping or breaking it brings a stranger
}

// -- Goods. What a region grows, gathers or makes that no other does as well. A forage is what
//    the rules' Forage or Hunt finds in a WILD region: its common on a COMPLICATION, its rare on a SUCCESS.
enum Good_Kind forage crop food drink textile craft art material
enum Rarity common rare
enum Brew_Kind potion salve oil powder poison incense     // what the rules' Alchemy makes
table Goods entry file="setting/Goods.md" cite=Good stat="Rarity Value Wt" {
  Form Name_Form              // of its title: tongue where the people who make or gather it have their own word
  Gloss gloss opt             // as a faction's
  Kind Good_Kind
  From region list            // where it grows or is made
  Rarity Rarity opt           // a forage's
  Description text            // what it is, by look, smell or taste, then what a party can do with it; for a forage, the ground it grows on
  Brews Brew_Kind opt         // then what one dose does, plainly enough to adjudicate
  Value coin                  // of one, where it comes from
  Wt number
}

// -- The past and the rules. An event is a fact, never a clock aimed at the party, stated
//    in two sentences at most. A truth is a class, shows at more than one rating, sharpens
//    setting/BRIEF.md's genre and never overrides it; a mystery or open truth says it is one.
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

// -- Rumours: no speaker built in, and never what the players should do. A P is
//    wrong in one part (elsewhere, count, taken, person, creature, cause, age, survivor), which its Truth corrects; U is
//    the referee's by design: nothing in the build confirms or denies it, and its Settled
//    at is none. Each points at a region, location, person, creature,
//    treasure, event, truth, faction, route or price.
enum Truth_Mark T P F U
table Rumours roll file="setting/Rumours.md" {
  "#" number
  Rumour text
  "T/P/F/U" Truth_Mark
  "Settled at" place none     // for a U, none, then where a party would look
  Truth text opt              // what is so, for the referee alone; for a U, that the referee decides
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
  Does text                   // plainly enough to adjudicate, at setting/BRIEF.md's magic line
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
enum Pay fee share favour loan bait
table Quests entry file="setting/Quests.md" cite=Quest layout="rows" {
  Name text
  Ask Ask
  Giver text                  // who wants it, and how a party hears of it
  Reluctance Reluctance
  Object text                 // what, specifically
  Obstacle Obstacle
  Truth text opt              // what is so, where the Obstacle is misdescribed or misplaced: the referee's answer
  Terms Pay                   // then what is paid, how much and when
  "Points to" place none
}
```
