# Challenges of BA The Broken Castle

```kdl
Encounter BA.2 doing="reading aloud, and stopping at one line" reaction="Neutral - to whoever does not touch the book" want="the page that fell from the book" know="everyone buried here, by name" { Creature bestiary="Wight" count=1 }
Encounter BA.3 doing="lying on what she has been paid" reaction="Neutral - to anyone who has come to pay" want="the last year's gold, or the crown" know="every way out of the castle" far="metal shifting overhead" { NamedCreature named="Evening" presence="60%" }
Encounter BA.4 doing="selling the ways down from a high stool" reaction="Neutral - doubles the price for haste" answers="2 turns" want="coin, and for the chaplain to keep reading" know="which way down is safe tonight" far="a pot-bell and shouting" { NamedCreature named="Auntie Twice" presence="80%" { Purchase type="service" item="one way down, opened and described" price="40 cn" per="a head" limit="going, not coming back" } }
Encounter BA.5 doing="cooking, stealing the cooking, and fighting over it" reaction="Neutral - until somebody frees the peelers" answers="1 turn" want="onions, boots, and no trouble with Auntie Twice" know="who went down, and in what boots" far="chopping and quarrels" { Creature bestiary="Goblin" count=12 }
Encounter BA.6 doing="marking a wall, listening to the floor" reaction="Friendly" want="to leave, but with the king's crown" know="a flagstone in the floor ticks and moves" { NamedCreature named="Piers Askew" presence="100%" }
Encounter BA.8 doing="waiting at table behind sixteen chairs" reaction="Neutral - to a guest who gives a name" want="an end to the digging in the Lords' Walk" know="who came down with the king" far="a chair drawn back" { Creature bestiary="Wight" count=6 }
Encounter BA.9 doing="digging west by touch, without a light" reaction="Neutral - to anyone who keeps off the earth" want="the king's tomb opened" far="picks, never pausing" { Faction faction="The Black Castle" present=6 members="four Skeletons digging, two Ghouls hauling earth" }
Encounter BA.10 doing="standing by the tomb with a white staff" reaction="Wary - of anyone who came in uninvited" answers="1 turn" want="the digging stopped before the king returns" know="where the king went, not whether he lives" { NamedCreature named="Hugh Marrable" presence="100%" }
Hazard BA.10 type="Field" damage="Damaging" test="Sanity" condition="Frightened" { Secret trigger="lying in the tomb" tell="an undented lining" knows="the steward" fact="The household shuts the lid on its king" }
Encounter BA.13 doing="lying along the floor like wet stone" reaction="Hostile - to whoever carries most metal" left="floor licked mirror-smooth" { Creature bestiary="Grey Ooze" count=1 }
Hazard BA.13 type="Hammer" damage="Lethal" test="Constitution" wound="Crushing" tests=1 { Secret trigger="taking a coin" tell="seams above each figure" knows="nobody" }
Mystery BA.14 type="Button/Lever/Switch/Keyhole" effect="A square coin a head raises the slab" { Secret trigger="a square coin" tell="one pan hangs lower" knows="nobody" }
```
