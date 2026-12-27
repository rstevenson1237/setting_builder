# Connections of BA The Broken Castle

```kdl
Connection BA.1 to="BA.2" type="Archway"
Connection BA.2 to="BA.1" type="Archway"
Connection BA.1 to="BA.3" type="Broken"
Connection BA.3 to="BA.1" type="Broken"
Connection BA.4 to="BA.5" type="Open"
Connection BA.5 to="BA.4" type="Wooden"
Connection BA.4 to="BA.7" type="Crude"
Connection BA.7 to="BA.4" type="Crude"
Connection BA.5 to="BA.7" type="Wooden"
Connection BA.7 to="BA.5" type="Wooden"
Connection BA.5 to="BA.6" type="Iron" { Encounter doing="playing knucklebones for a boot" reaction="Neutral - sells a look for a coin" answers="1 turn" { Creature bestiary="Goblin" count=2 } }
Connection BA.6 to="BA.5" type="Iron"
Connection BA.8 to="BA.9" type="Archway"
Connection BA.9 to="BA.8" type="Archway"
Connection BA.8 to="BA.10" type="Banded" { Lock key="The Chamberlain's Ring" }
Connection BA.10 to="BA.8" type="Banded"
Connection BA.10 to="BA.11" type="Archway"
Connection BA.11 to="BA.10" type="Archway"
Connection BA.8 to="BA.11" type="Wooden" { Secret trigger="a candle bracket pulled" tell="one bracket, no wax" knows="the household" }
Connection BA.11 to="BA.8" type="Wooden" { Secret trigger="a candle bracket pulled" tell="light under a panel" knows="the household" }
Connection BA.12 to="BA.13" type="Stone"
Connection BA.13 to="BA.12" type="Stone"
Connection BA.12 to="BA.14" type="Open"
Connection BA.14 to="BA.12" type="Open"
Connection BA.13 to="BA.14" type="Archway"
Connection BA.14 to="BA.13" type="Archway"
Connection BA.1 to="BA.5" type="Chute" climb=-20 orientation="down the kitchen flue"
Connection BA.5 to="BA.1" type="Rope" climb=20 orientation="up the flue, forty iron rungs gone"
Connection BA.2 to="BA.9" type="Broken" climb=-50 orientation="down through the split floor" { Hazard type="Broken/Weak Floor" damage="Damaging" test="Constitution" condition="Bloodied" { Secret trigger="more than one crossing" tell="tiles tip and tick" } }
Connection BA.9 to="BA.2" type="Broken" climb=50 orientation="up through the split roof"
Connection BA.3 to="BA.10" type="Stone" climb=-50 orientation="down the king's own stair" { Secret trigger="the hearth's back pushed" tell="an unburnt hearth-back" knows="the king" }
Connection BA.10 to="BA.3" type="Stone" climb=50 orientation="up the king's own stair" { Secret trigger="a crowned shield turned" tell="a draught behind it" knows="the steward" }
Connection BA.4 to="BA.8" type="Banded" climb=-30 orientation="down the cellar stair"
Connection BA.8 to="BA.4" type="Archway" climb=30 orientation="up the cellar stair"
Connection BA.7 to="BA.9" type="Rope" climb=-30 orientation="down the well to a window"
Connection BA.9 to="BA.7" type="Rope" climb=30 orientation="up the well from a window"
Connection BA.7 to="BA.12" type="Rope" climb=-70 orientation="down the well to the water" { Hazard type="Water" damage="Nuisance" test="Fate" condition="Exposed" { Secret trigger="the rope's wet end" tell="rope stops short" knows="Auntie Twice" } }
Connection BA.12 to="BA.7" type="Rope" climb=70 orientation="up the well"
Connection BA.6 to="BA.14" type="Lift" climb=-70 orientation="down on a slab of the floor" { Secret trigger="a square coin" tell="a ticking flagstone" knows="Piers Askew" }
Connection BA.14 to="BA.6" type="Lift" climb=70 orientation="up on the weighing slab"
Connection BA.9 to="BA.12" type="Crude" climb=-40 orientation="down the diggers' hole"
Connection BA.12 to="BA.9" type="Crude" climb=40 orientation="up the diggers' hole"
Connection BA.10 to="BA.13" type="Stone" climb=-40 orientation="down steps cut for short legs" { Secret trigger="the tomb's foot pushed" tell="a square coin nearby" knows="nobody" }
Connection BA.13 to="BA.10" type="Stone" climb=40 orientation="up steps cut for short legs" { Secret trigger="a coin, last hand" tell="one palm worn bright" knows="nobody" }
Connection BA.1 to="B.1" type="Open" orientation="south 200 feet, down the fallen wall"
Connection BA.4 to="B.2" type="Hatch" orientation="south 100 feet, up the goblins' steps"
Connection BA.12 to="B.3" type="Rope" climb=60 orientation="up the cleft to the Low Door" { Hazard type="Ravine/Climb" damage="Nuisance" test="Fate" condition="Exhausted" { Secret trigger="climbing with a load" tell="scraped, packless walls" } }
```
