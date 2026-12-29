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
  reference "Original Dungeons & Dragons of 1974 and the country its rules imply: a board of woods, hills, swamp and desert, a few small towns, castles whose owners challenge whoever passes, and dungeons under the ruined ones. Knights and enchanted woods stand beside dinosaurs, cave men and the beasts of another planet, and nobody in it finds that strange."
  lethality "High at the start and easing with experience: a first-level character falls to one or two blows, poison can kill outright, and the wild does not scale to who enters it. A party that looks before it closes can nearly always leave. Death is permanent, unless one of the few high clerics who can undo it is reached within days and paid."
  magic "Known, feared and in few hands. A wizard in a tower can do nearly anything and will lay a geas on a stranger as readily as talk; everyone else sees a spell cast once or twice in a life. Magic items are found or taken, never bought, and a lord on the road may demand one as toll."
  society "Civilisation by a thread: nine towns of a few hundred to a few thousand, walled, days apart, with the castles between them. Each castle rules what can be ridden in a day and answers to nobody. There was one king, of the five middle towns, and there is none now. No law reaches past sight of a wall. Law and Chaos are sides people declare and fight for; neither says whether a person keeps their word."
  characters "Adventurers of the classes in class/, new to Passfoot, with what they carry, no lord and nobody coming for them."
  reward "Treasure carried back over the pass: it buys gear, hirelings and standing, and in time a castle of one's own, whose holder must keep the country a day's ride round it clear. What is known of a lord, a road or a lair is worth coin to the next lord along."
  naming "Plain and descriptive, in the common tongue: Passfoot, the Broken Castle, the Forkland. A region held mostly by a people whose first tongue is not common is named in that tongue, with the common name as its gloss. Coined names, from the tongues in setting/Language.md, belong to the peoples who speak them: about half of the peoples and goods are titled so, each with a plain word beside it, and anyone from such a people may carry one."
}

setting {
  test walks=3 "A hex-crawl that starts small and opens as it is walked: a party sets out from Passfoot, crosses open country by the day, goes down under the Broken Castle and back, and next session picks any edge of the map it has seen and goes that way. Every region is built only when play comes near it, and nothing built early closes off what a later one may be."
  outline "A wild inland country 190 miles by 170, on the map of the Outdoor Survival board: two rivers from one, two swamps, two deserts, mountains in long walls, and woods over a quarter of it. Nine towns, twenty-six castles, and the wild between them, thick with monsters by the kind of ground: lycanthropes, centaurs and stranger things in the woods; cave men, mammoths, giants and dragons in the mountains; dinosaurs and the dead in the swamps; nomads in one desert and another world's beasts in the other. Regions A to Z are the board's own stretches of ground, each WILD; a town or a dungeon takes the letter of the region it lies in and one more. What is not yet built is in setting/ideas/IdeaBoard.md."
  pressure "The king of the five middle towns kept the castles from each other's throats. A year ago his seat over the pass was broken in one night from the air and he did not come out. Since then each lord takes tolls on what was the king's road, the river pirates come down as far as the river town, and the dead of the towns' graveyards, whom the king's chaplain used to lay, get up after dark. Each month a castle on the Forkland's edge sends riders to claim it, and the towns have nobody to send back."
  architecture "Built small for a hard winter and a bad night: timber and thatch inside one wall of timber on stone, one or two gates barred at dusk, wells within, graveyards without."
  construction "Built under something: cellars below a castle, crypts below the cellars, and below those the halls of whoever was there first, each level cut by different hands in a different stone, with more than one way between any two."
  history "Another people held the hills before men came, and cut halls under the pass; they are gone and nobody agrees where."
  history "Wizards opened a gate in the western desert to somewhere with two moons, and what walked through it stayed."
  history "Settlers came down the river from the north, built nine towns, and lost the country between them to the castles raised to protect it."
  history "One lord took the pass, was crowned by the five middle towns, and ruled from it until the night his castle was broken from the air."
  truth "A lord met on the road by daylight will offer a joust to anyone armed and mounted: the loser's armour to the winner, or a safe night in the castle to a loser who fought fairly."
  truth "The dead of the towns rise at night until the words are said over each grave, and only the Order's clerics still have them."
  truth "Silver hurts what wears a man's shape by day, and Underwood is the only town that sells it openly."
  truth "Whoever holds a castle and keeps its country clear for a season is called its lord by all the others, whatever they were before."
  truth "A wizard's geas ends when its terms are met to the letter, and wizards word them in haste."
  procedures "Travel is by the hex, 5 miles across: two a watch at the rules' pace on any ground, with rough ground told by a lower Difficulty die, and more by boat. A party can lose its way, most often in swamp and desert, seldom on a river. Meeting a castle's people on the road is its own procedure: the challenge, the toll, the geas. Disease in the swamps, thirst in the deserts, cold on the snow. Dragons and riders on flying beasts are seen from far off over open ground."
  tongue "the common tongue, spoken in every town and castle"
  tongue "the elves' tongue, spoken in the woods and in Underwood, and by centaurs and the things of the forest"
  tongue "the riders' tongue, from the other side of the desert gate, spoken in the Combed Desert, and badly by the desert nomads"
  tongue "the Reed Talk, spoken by the boat people of the two swamps: soft, open and even"
  tongue "the High Speech, spoken by the cave people of the hills and mountains: short, shut words"
  people "the Ford Folk: the settlers' children, farmers and carters of the middle towns, who came down the river; known for barley, blue cloth and hard cheese"
  people "the Wood Elves: at home in Underwood and the woods west of the river, older than the towns; known for bows, silver and a leaf wine"
  people "the Reed People: boat people of the two swamps and the river between, born on the water; known for smoked eel, black sailcloth and crab"
  people "the High Hunters: cave people of the hills and the high ranges, few, strong and careful; known for mammoth hide, amber and flint"
  people "the Tent People: horse nomads of the two deserts, who follow the wells; known for salt, carpets and a bitter black drink"
  people "the Halflings: small farmers of the East Valley and the southern grass, who live in banks and keep open tables; known for pipeweed, cider and boots"
  play A AA AB B BA C                                    // the regions being built; the rest owe nothing yet
  bestiary Bandit Goblin Orc Skeleton Ghoul Werewolf Wolf Caveman Griffon Dragon "Giant Spider"   // up front; the rest added as a location needs them
  bestiary-note "The classic monsters under their classic names, each made this country's own by where it is met and what it wants. Names that belong to a novel are replaced with the common ones: treant, halfling, and new ones for the desert gate's beasts."
  faction "the Five Towns: the wardens of the middle towns, two in the Forkland, two on the West Bank and one on the Middle Plain, who want the road safe and cannot agree on a king"
  faction "the Order: armed clerics of Law, one brotherhood across the country with a few castles of its own, who lay the dead, take a tithe and want the next king to be theirs"
  faction "the free lords: fighters in castles, each for themselves, with griffons, rocs or giants in service, who respect a good joust and want the Forkland"
  faction "the black castle: the necromancer of the Sunken Country and those who take their orders, who want the king's crypt under the pass"
  faction "the river pirates: crews out of the Fork Swamp, who live on the river trade and want no king at all"
  relations "The Five Towns and the river pirates hold each other at Hatred. The Order and the black castle hold each other at Hatred. The free lords and the Five Towns hold each other at Antipathy."
  relations "The Five Towns hold the Order Friendly; the Order holds the Five Towns Tolerated. The black castle and the river pirates hold each other Tolerated. Every pair not named is Neutral."
  rumours "Twelve, each pointing at a place or person within 50 miles of Passfoot, or at the first sight of something further off: the Broken Castle and what broke it, the pass and the desert beyond, both woods, the river town, the pirates, and one each at the black castle and the desert gate."
  quest "the king's crown, or proof he is dead, from under the Broken Castle: the Five Towns' wardens pay for either"
  quest "the book of burial words from the castle chapel, wanted by the Order's cleric in Passfoot before the next new moon"
  quest "a free lord's squire, taken at the pass and held for ransom by the goblins, whose lord will not admit the loss"
  quest "whoever in the Forkland's woods is a man by day, wanted by Underwood alive"
  quest "a barge of iron sunk by pirates in the Fork Swamp, wanted by the river town's smiths"
}

region A rating=WILD die=d8 locations=10 {
  outline "The Forkland: the wedge of country between the west river and the east river, with the Fork Swamp at its point and the Wishbone Hills closing its base. Two woods, a short ridge between them, and open grass down to both banks. It holds two towns, AA at the hills' foot and AB inside the western wood, and no castle, so each lord round it claims it and none keeps it. Its ground: grass, two woods, a ridge, a river on two sides."
  procedure "Taking a chick or a hoard out of a griffons' nest."
}

region AA rating=SAFE die=d6 locations=10 {
  outline "Passfoot: the walled village a party starts from, on the grass at the Wishbone Hills' foot, where the track over the pass begins. The west wood is a morning's walk, the east wood closer, the Broken Castle in plain sight above. A few hundred people, a warden chosen by the households, an inn, a smith, a chapel of the Order and a market that sells what comes back from the hills. The graveyard is outside the wall and the gates are barred at dusk because of it. Its ground: open grass at a hill's foot, a stream, a wall of timber on stone."
  target Location.type Gate="1+"
  procedure "Being let in after the gates are barred."
}

region AB rating=SAFE die=d6 locations=8 {
  outline "Underwood: the town inside the Forkland's western wood, twenty miles from AA, older than the other towns and built among standing trees. Its people are elves and those who have lived beside them; they sell bows, silver and safe passage through the wood, and take no coin from anyone who has cut a live tree. Its ground: old forest, clearings, a spring."
  target Location.type Gate="1+"
  procedure "Speaking for someone on trial before the elves."
}

region B rating=WILD die=d8 locations=8 {
  outline "The Wishbone Hills: three arms of steep hill meeting in one knot, the wall between the Forkland, the Middle Plain and the desert. A pass crosses the east arm from AA to the desert's edge, under the Broken Castle; a second castle, held, stands at the south arm's tip. Cave men hunt the tops and flying beasts nest there. The way into BA is here. Its ground: ridges, one pass, caves."
  procedure "Getting through a cleft where any noise brings the rock down."
  procedure "Bargaining with a wizard who would rather lay a geas."
}

region BA rating=DANGEROUS die=d8 locations=14 {
  outline "The dungeon under the Broken Castle: the king's own seat until it was thrown down from the air, and cellars, crypts and older halls below, dug by whoever held the pass before him. What broke it nests in its one standing tower; goblins hold the cellars and sell the way through; the dead king's household keeps the crypts. Ways in: the fallen gatehouse, a cleft in the hillside, and the tower from above. Ways down go on past what is drawn."
  target Location.type High=3 Medium=7 Low=4
  target Reward.contents Hoards=1 Keys=1 Lore=2
}

region C rating=WILD die=d8 locations=8 {
  outline "The Shut Desert: dry ground ringed by hills but for a gap to the north and one to the south-west, crossed by nomads and by dervishes who allow no one at their wells. Blue dragons hunt it. No one has settled it. Its ground: sand and stone flats under a rim of hills."
  procedure "Asking for water at a well the dervishes keep."
}

region D rating=WILD die=d8 locations=10 {
  outline "The West Bank: the open plain along the west river's far side, from the High Pass to the Hook Wood, with a small forked ridge and its castle in the middle. It holds two towns: the river town at the Wishbone's western tip, the only one on the water and the richest, and a second on the grass under the High Pass. Its ground: grass, a river bank with fords, one low ridge."
}

region E rating=WILD die=d8 locations=8 {
  outline "The Fork Swamp: where the one river out of the north becomes two. Every boat north or south spends a day in it. Black channels, sunk barges, river pirates, and what lives in deep water. Its ground: swamp and open channel."
}

region F rating=WILD die=d8 locations=8 {
  outline "The River Wood: a dense wood on the west river's near bank, with a castle in it at the end of a cut road. Its ground: forest, one road, a river edge with a ford."
}

region G rating=WILD die=d8 locations=9 {
  outline "The Middle Plain: grass from the Wishbone's southern foot to the lower river, with one town under the hills between a wood and the desert's back wall. Its ground: grass, a ford on the lower river."
}

region H rating=WILD die=d10 locations=10 {
  outline "The White Wall: the largest southern range, snow on its eastern heads, round the Shut Desert from north-east to south-west. Two castles stand at its southern foot, one at the end of a pass to the desert. Giants, dragons and cave men. Its ground: high mountain, snow, one pass."
}

region I rating=WILD die=d10 locations=12 {
  outline "The East Valley: the long plain either side of the east river, between the Forkland and the eastern woods, cut by two bare ridges with a pass through each. A castle on the nearer ridge overlooks the river and takes its toll. One town lies far out at the eastern edge. Its ground: grass, two ridges, a river with five fords."
}

region J rating=WILD die=d10 locations=10 {
  outline "The High Pass: the great northern range, snow on its heads, with one road through it from north to south and a castle at each end and one at its middle. The south castle is the Order's, and a high cleric lives there. Its ground: high mountain, snow, one long pass."
}

region K rating=WILD die=d8 locations=9 {
  outline "The North Wood: a tall wood between the High Pass and the river, with two castles in it a day apart and no road to either. Its ground: old forest, two pools."
}

region L rating=WILD die=d6 locations=8 {
  outline "The Bank Wood: forest from the river's east side to the first eastern ridge, with nobody's castle in it. Its ground: forest and swamp edge."
}

region M rating=WILD die=d10 locations=10 {
  outline "The Great West Wood: the largest forest, between the Combed Desert and the High Pass, with a castle at its heart, another on its western edge and one road across its south. Its ground: old forest, one road."
}

region N rating=WILD die=d8 locations=10 {
  outline "The Hook Wood: a round wood with a castle in it, joined by a neck of trees to a long one that curls south and west round the Sunken Country. Its ground: forest."
}

region O rating=WILD die=d10 locations=10 {
  outline "The Sunken Country: the great south-western swamp, a black castle on a mere at its middle and one sunken road through it, shut in on the east by trees and a ridge. Great lizards out of an older age live in its deep parts, and the dead do not stay down in it. Its ground: deep swamp, a mere, a rim of trees and a ridge."
}

region P rating=WILD die=d8 locations=9 {
  outline "The Long Wood: a wood running to the southern edge, a cut road and a castle in its head, a second castle on a pool at its foot. Its ground: forest, one road, two pools."
}

region Q rating=WILD die=d8 locations=8 {
  outline "The Bow Wood: a narrow bent wood across the south-east with one gap cut through it. Its ground: forest, a day across at its widest."
}

region R rating=WILD die=d8 locations=8 {
  outline "The Far Ridge: the south-eastern ridge, a castle over its one pass, and the empty grass behind it to the edge of what anyone has seen. Its ground: a ridge, one pass, grass."
}

region S rating=WILD die=d6 locations=8 {
  outline "The South Plain: a strip of grass between the White Wall and the Bow Wood, open to the south, with a frontier town at the edge. Its ground: grass."
}

region T rating=WILD die=d6 locations=8 {
  outline "The West Gap: a pocket of grass behind the desert's last ridge, with a frontier town on the western edge whose only roads are the desert and the Hook Wood. Its ground: grass."
}

region U rating=WILD die=d8 locations=9 {
  outline "The Southwest Corner: where the swamp's waters run out, a dark wood on its west and river flats on its east, with a castle under the Sunken Country's ridge. Its ground: forest, grass, three small rivers with fords."
}

region V rating=WILD die=d10 locations=10 {
  outline "The Combed Desert: steppe and sand under four parallel ridges, open to the west, where a gate to another world stood or stands: beasts with too many legs graze it and tall green riders hunt them. Castles hold both ends of its southern ridge. Its ground: desert, four ridges with grass between them, one pass."
}

region W rating=WILD die=d8 locations=8 {
  outline "The Lone Mountains: a knot of snow-headed mountains in the empty north-west, held by nobody who has said so. Its ground: high mountain."
}

region X rating=WILD die=d8 locations=9 {
  outline "The North Plain: the widest grass, from the western edge to the North Wood, with one town at the northern edge and one castle at the tip of the Great West Wood. Its ground: grass."
}

region Y rating=WILD die=d8 locations=9 {
  outline "The Corner Wood: the north-eastern forest and the bare ridge beside it, a castle on each. Its ground: forest, a ridge."
}

region Z rating=WILD die=d8 locations=8 {
  outline "The East Wood: the forest between the east river and the eastern edge, a castle on a pool in the middle of it. Its ground: forest."
}
```
