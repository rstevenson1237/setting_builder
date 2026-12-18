# Setting Judgement Check - 2026-12-17, the island build after #128

A full read of every setting-level file, region brief and write-up, for contradictions and
for wording a referee cannot run. Region tables were read only where a write-up raised a doubt.

Confirmed on every item: none in full. Every region has at least one finding.

## Setting-level
- Nothing contradicts: the treasure hunters' map. `BRIEF.md` and their Want give them "a map of their own". Their Resources give them "a half-copy of the party's map", and their Knowledge "a copy of the route". Source: generator at 4a (Factions).
- Nothing contradicts: the Crown-pearl of the mer lords (Magic 12) is worth 6000 cn, more than the Serpent Crown (5000 cn), which is the setting's one Unique Treasure. Nothing else names any mer lords. It also calls the tongue "the Mer Speech", which no write-up uses. Source: generator at 4a (Magic); `GENRE.md` Magic level ("anything greater is rare and remembered").
- Nothing contradicts: the egg-stone's altar. History and B.5 have the tribes take the stone from the lizard men's altar, which still stands empty at B.5. A.12 sets it in "a niche cut in a snake emperor's altar", which makes a second altar that nothing explains. Source: generator at 4b.
- Nothing contradicts: Rank the Crested "gives back a captive or its loot" for iron (Named Creatures), but at J.7 "sells a captive's ransom for 50 cn, each". Thazsheek "offers a vial of the sleeper's venom" for a captive, but at HB.11 sells it "for 300 cn, three vials". Neither page says what the venom does. Source: generator at 4b.
- Genre held across levels: the treasure hunters live on "tinned stores" (Bestiary, Factions, C.3, Treasure IV 12), and the galleon's gun deck has "cannon rusted fast" (I.3). Nothing else in the setting has canning or gunpowder: the pirates fight with cutlasses and the hunters with crossbows. Source: generator; `GENRE.md` names no technology level.
- Every secret has its answer: The Lost Hunters still has no truth. The validator warns about it, D.10 holds only centipedes and a snapped bow, and J.5's captives are cave men. Source: schema (Quests has no truth field) and generator at 4d. This was carried from the last pass.
- Every secret has its answer: the F region's "southern token" (F's brief, Law, Events, F.4, F.5, F.9, F's seed) is refused, noted and punished, but nothing says what one is. A referee cannot tell whether a party carries one. Source: seed at 3c.
- Every secret has its answer: the HA.8 altar gives "a vision" when a name is spoken over it, but nothing says what is seen. HC.8's "offerings are dropped here for the god", but the god lies in HC.6 and nothing says where the pit leads. Source: generator at 4b.
- Vocabulary is precise, misuses: "Bestiary : Snake Man" is cited for mixed groups of bound men and snake men at E.5 (8), E.9 (3), HA.2 (4), HA.6 (6), HB.3 (6) and HB.7 (8), so the bound men in those counts get a snake man's AD and poison bite. Last pass fixed HB.5 alone. Source: schema (a group cites one Bestiary entry) and generator.
- Vocabulary is precise, more misuses: a giant leech is "a black, ribbed slug" (Bestiary, B.2), a giant centipede is "a many-legged worm" (Bestiary, D.10, E.3, J.8), and "prize crew" is used for plunder (Factions, C.2). Also "cooperage" for barrels (HB.10) and "gold leaf" for heaped gold plates (HC.2). Source: generator.
- Vocabulary is precise, a repeated gloss: one frame says that dressing "is a sign of" something. HA.5 and HA.7 say "a sign of the shrine", HB.6 and HB.10 "a sign of the pens' purpose", HC.4 "signs of the god" and J.6 "a sign of the band's raids". Each restates what the Feature already shows. `metrics --tells` lists 13 more glosses (A.10, A.11, A.6, A.9, B.7, B.8, C.6, D.3, E.9, F.10, F.3). Source: template (Location.md's italic line).
- Said once: every Bestiary Description restates its Sight, Range and Disposition nearly word for word, each opening "... reach(es) a party first". Source: schema (Bestiary Description).
- Distinct: Kunotewa and the D.3 tyrannosaur share the same opening line ("a forty-foot reptile on two legs ... a head as long as a man") and live a few miles apart. Nothing says whether they are one beast or two, and Rumour 7 ("the great reptile of the clearings") reads either way. Source: generator.
- Coinage: none untracked.

## Region A
- Nothing contradicts: A's Places line for A.10 has "three council speakers", but the write-up has one speaker (Hatokali), a senior chief and an elder. Source: generator at 4e.
- Nothing contradicts: the View shows three villages curving along the shore from the beach 300 yards off, but the Plan puts Naloni two miles south "on the lagoon" and Tiwani on the east coast. "Two miles south" of a south-shore village is out to sea. Source: generator at 4e (Plan) and 3e (design).
- Nothing contradicts: the niche lies "behind" the hearth (A.10 italic, A.12, the Plan), but A.10's hearthstone "opens a way down" and A.12's way out "lifts from below". Source: generator at 4b.
- Nothing contradicts: A.3 keeps "two watch canoes ... by day and one by night", but its watch is "paddlers and spearmen of four canoes ... slung beside the tower". That counts four canoes and has the people slung. Source: generator at 4b.
- Tests: A's Event 4, "the chiefs stop the hiring of guides until it is answered", does not say what has to be answered or by whom. Source: generator at 4e.
- Tests: Passing the Great Gate's COMPLICATION has the warden keep "one item as a gift for the visitor's bowls", so an item goes to Kunotewa's bowls. Its FAILURE, "turns the party back; it stays outside", only reads right for a party coming in. Source: generator at 4a (Local Procedures).

## Region B
- Tests: B's Approach, "two watch canoes ... take slipping by or passing", is the seed's `takes` field pasted in, not a sentence. B.1's channel mouth begins "by the wall's end" and then "runs on by water to the wall's end tower, A.3", which loops back to where it started. Source: template (Region.md Approach from Entry) and generator.
- Nothing contradicts: at B.8, the lizard men's lookout and the giant python are in the same tree. Source: generator at 4b.
- Nothing contradicts: B's Approach from the hill jungle is "a watch of wading under the lookout's eye", but its landing point, B.8, is "the last dry rise". Source: generator.
- One room: B.3's "nest mounds ... each guarded" names no guard beyond the three crocodiles on the bank. Source: generator.
- Carried from the last pass: B.9's captive "with a scale-mark under her shirt" has no answer. Bound men are made by the cult, but she is held for sale to the cult. Source: generator.

## Region C
- Every way can be walked: C.1 names C.2, C.4, C.5, C.6, C.7 and C.9 nowhere along its stops. "The pirates' cove C.2 lies beyond the dunes" does not say how far or by which path, and C.9, the only way into I, has no way to it from the shore. Source: template (Route Stops) and generator.
- Nothing contradicts: C.8's italic says "the arch is on the way along the shore path", but C.1 says "a path leads to C.8". Source: generator.
- Nothing contradicts: C.10 says "the pirates and the treasure hunters both watch from here", but holds only "a pirate", counted as 2. Source: generator.
- Nothing contradicts: C.7's weed "belt" is "woven into a collar" in its own Feature. Source: generator.
- Tests: C.9 has "one refused the gap is holed", which leaves unclear what is refused, and the mer people want "a pilot's token" that no page defines or places. Source: generator.

## Region D
- Every way can be walked: D.12, where the trail from the gate comes up, has its only exit back to A.1. D.2's is back to C.10. Neither joins D.1, so a party leaving A by the gate reaches no named way north. Source: template (WILD Ways) and generator; see the walk check.
- Tests: D.1's italic "The crossing is two days" sits on a 5.5-mile route at 2 miles a watch, and does not say what crossing it means. D's Encounter 4 says the triceratops "charge if their young are nearer", without saying nearer than what. D.9's rotting logs are "home to what lives in rot", which names nothing. Source: generator.
- Said once: a snapped bow appears three times, at D.1's cairn, in D.10's opening and at D.10's ash ring. Source: generator.

## Region E
- Tests: E's Approach, "crossing takes going unguided", is the seed's field pasted in. Its Overview's "or is driven here" names no one who drives. Its Landmark E.4, "a faint hissing in the air whispers in the head", is garbled. Source: template and generator at 4e.
- Nothing contradicts: E.6's bound men are "locked from outside", but E.6 never says who locks them in or why. Source: generator.

## Region F
- Nothing contradicts: F.8's boatwright "knows the coast's landings east to the headland", but G lies south-west of F and F.2's track "runs west ... to the headlands". Source: generator at 4b.
- Nothing contradicts: F's Places line for F.9 has "a speaker keeps the shirt laced to the throat", but the F.9 write-up gives Vakomano the pass-phrase instead and no shirt. Source: generator at 4e.
- Nothing contradicts: F's Approach puts "two fishers and a horn" at the beach, but F.3 has one, Lemuhuna. F.3's tag "drum-watched" names a drum that the write-up does not have. Source: generator.
- Vocabulary is precise: the fishers and gutters at F.4 (6) and F.5 (30) cite Bestiary : Hill Hunter, whose Sight and Range are bowmen with dogs at the hunters' camp. Lemunita has no other Field. Source: `BRIEF.md` and schema (one Field per faction).
- Distinct: Vakomano "knows what each elder fears", and A.10's Hatokali "knows what each chief fears". This was carried from the last pass. Source: template.
- Tests: the Plan's "on the nearer bank" does not say nearer to what. F.2's "the treasure hunters' landing country" is not a place. Source: generator at 4e.

## Region G
- Every way can be walked: G.6, the crater floor, has no way down from G.3's rim. Source: generator.
- Discrete and discoverable: G.8, the Hidden cave, holds a dry ledge "where a hunter could sleep" and nothing else. Source: generator at 4b.
- Tests: G.7's "a gale takes a step off it" and G's Landmark G.7 ("the gale takes a step off the edge") read as the gale taking the step. G's Approach names "the crater landing", which is G.2, "the hunters' landing", everywhere else. Source: generator.

## Region HA
- The brief was delivered: `BRIEF.md` gives HA "a shaft and a stair" leading down. There is only the shaft. Source: generator (last pass's shaft fix dropped the stair from the seed).
- Nothing contradicts: the Overview gives the pyramid "a stair on each face", but only the south stair exists. HA.2, "the Great Stair", climbs "the pyramid's face" with wind carrying voices down it, yet is entered through "a worn opening ... into the pyramid's face". It is unclear whether it is inside or out. Source: generator.
- Nothing contradicts: HA.6's watch draws lots, but its opening has "a dice game on a table". HA.8 is "a roofless shrine" and also "the first emperor's throne room". Source: generator.
- One room: a captive's path is not clear. Captives are "first laid on the block" at HA.5, then "lowered here at dusk" at HA.10, held at HB.6 and killed at HC.2. Nothing says whether the HA.5 block kills them or only bleeds them. Source: generator.

## Region HB
- Nothing contradicts: the shaft still has both a rope and a chain. HA.10 says "the winch rope is the only way down" and HB.1 says "the winch rope beside the chain". There are also two winch crews, one at the top (HA.10) and one at the foot (HB.2), for one shaft. This was carried from the last pass. Source: generator.
- Nothing contradicts: Thazsheek offers "the watch's rota" as a reward, but HB.11's italic has it "written on the desk". Source: generator.
- Tests: HB.12 is tagged "locked" and its Feature reads "the locked racks: a single shelf with an iron lid". HB.9's italic restates HB.8's locked door and Scale Seal. Source: generator.

## Region HC
- Tests: HC.7's crown calls for a Test of Sanity, 3d, for lifting it, and nothing says why lifting it is a test of the mind. HC.5's box "brings a test" and "wards its lid" (Danger 4) without saying what is seen or felt. Source: generator.

## Region I
- Nothing contradicts: I.1's companionway is "a steep wooden stair down to the cabin below", but its exit is "a wooden door". I.4 is "a vast echoing hold" of 30 by 30 feet. I.2 is tagged "locked" with nothing locked in it. Source: generator.
- Nothing contradicts: the Captain's Log says "the captain's chest holds the silver", and I.2 has a sea-chest and mer people "stripping the cabin's silver". The silver bars are in I.7's strongbox, and the sea-chest has no Feature. Source: generator.
- Tests: I.2's cabin door costs a Test of Constitution, 2d, Suffocation, when it only "lets water seep in". I.5's mer people "want the passages and tides known to them", which is garbled. Source: generator.
- Carried from the last pass: the tide floods "to the second deck", but every deck lies at one height. Source: tools/design.py and plan.py.

## Region J
- Nothing contradicts: J.4's cook pits are "smoking", but "lighting a flame in the foul air here sickens". J's Prizes and Danger 3 repeat the rule. Source: generator.
- Tests: J.2's italic "A band's snares." and J.5's "clink of chains" in a pit barred with lashed logs. Source: generator.

## Room to Grow
- The Lost Hunters (Quests, F.7, D.10) - write what took them. The likeliest answer is J's troglodytes, which would also give J.5 a reason to hold their gear beside the cave men.
- The southern token (F) - say what it is. For example, the white clay stripes of the Pulunita identity would tie it to A.
- The pilot's token (C.9) - say who gives it, Loalvae at C.4 or the reef pilot of the Procedures' hire list, and place it.
- Rumour 12, the sinkhole and the cistern - J.7 and J.8's "faint draught" and HB.14's "steps down" are the only hints. A Mystery Feature at either end would make it discoverable.
- The bound men in the councils - F.9 now murmurs the pass-phrase, which is the first place it can be overheard. A.10's Hatokali has no tell beyond the laced shirt.

## Open Items
- HA has no stair down to the halls, which `BRIEF.md`'s HA outline asks for beside the shaft; its seed says "no stair". Either the brief drops the stair, or HA and HB are re-planned with one - user (`BRIEF.md`), then step 3e.

## Owed to a tool
- A Feature naming two creature kinds ("snake man", "bound men") with one Bestiary cite - tools/validate_setting.py
- A location's tag word ("locked", "drum-watched") with nothing in its write-up that matches - tools/metrics.py
- A region brief's Places line whose people or counts differ from the location's write-up - tools/validate_setting.py
- A seed field (`takes`, `refused`) copied into the brief as a clause that is not a sentence - tools/metrics.py --tells
- A location in a WILD region that no Stop, Exit or Way reaches - tools/space.py
- A Magic or Treasure value above the setting's Unique Treasure - tools/validate_setting.py
- An italic line of the shape "X is a sign of Y" - tools/metrics.py --tells

## Resolved since
- A faction's members are one Feature for each kind among them (templates/region/Location.md); Tuuzesh's Fields add Tribesman and Lemunita's add Tribesman; `check_member_cites` warns on a Bestiary cite no entry places. E.5, E.9, HA.2, HA.6, HB.3 and HB.7 split; F.4 and F.5's fishers cite Tribesman.
- The italic line never says what its contents are a sign of (Location.md), and `metrics --tells` counts "is a sign of" as a conclusion. HA.5, HA.7, HB.6, HB.10, HC.4 and J.6 reworded.
- The treasure hunters hold half of their own map; the Crown-pearl is the Black pearl of the reef at 2500 cn; tinned stores are casks of salt meat, and the galleon's gun deck is the Lower Deck with oar-ports.
- The Lost Hunters' truth: the troglodytes took them, and their bow-case lies at J.6. The southern token is defined in F's Law; Loalvae gives the pilot's token at C.4.
- The shaft has one rope and one winch at HA.10; HB.2 is the Loading Room, which signals it by a cord.
- A's View, A.10's Places line, the hearth (under, not behind), A.3's canoes, Event 4 and the gate procedure's results; F.8's west, F.9's Places line, F's boat watch and F.3's tag.
- Garbled lines: B's and E's Approach, B.1's channel mouth, C.9, E.4, G.7, G's landing, I.5, J.7's ransom, HB.11's venom and rota; the HA.8 vision, the HC.8 pit and the crown's Sanity Test.
- Misused words: leech, centipede, prize crew, cooperage, gold leaf. J.4 lights no fire; I.1's door, I.4's size, and the HB.12 and I.2 tags.
- Correction: A's Plan putting Naloni two miles south is not out to sea, since the peninsula runs south from Puluni at the lagoon's head; only the View was wrong.
- The second pass, on every remaining finding: Kunotewa is the notch-tailed bone-maker, older and larger than the clearings' tyrants, and D.3 says they are two. The 13 glosses rewritten. B.8's python in a fig below the lookout's tree; B.3's nests; B.9's bound woman answered in its notes. C.8's path, C.10's two pirates with the hunters' old coat, C.7's collar. D.1's two days, D's Encounter 4, D.9, and one snapped bow. E's seed "follows a patrol's captives"; E.5's snake man keeps E.6's key. F.3's second fisher; Vakomano's line; F's Plan and F.2. G.3's scree slope to G.6; G.8 a hidden camp. HA a stair up the south face, HA.2 inside it, HA.8 the empire's high altar, HA.5's captives bled and lowered. HB.9, HC.5, I.2's door and sea-chest, the Captain's Log on the strongbox, I's flood waist-deep in three rooms, J.2 and J.5. templates/region/Brief.md: a seed's fields in sentences, never set down as they stand.
- Corrections: Bestiary Descriptions restate their fields by design (the schema writes Description from them, and the site shows it in their place). D.12, D.2 and G.6 were never cut off: a WILD region's landmarks are reached across the region itself, and the validator refuses an edge between them.
