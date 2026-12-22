# The Drowned Foundry, from first draft to last

A bell foundry cut into a hill above a lake. Its masters cast bells that called up what lives in the water, and the
lake came in. Lamp thieves hold the top, the drowned founders walk the bottom, and the watch between them are the
last founder's children, who want the lake put out. A party comes for the bell metal, and returns because it cannot
carry a bell.

## First draft

Three levels, 24 rooms, each level a hall with rooms off it and one stair to the next.

```kdl
Design A.a locations="A.1, A.2, A.3, A.4, A.5, A.6, A.7, A.8" xyz="0,0,0"
Layout A.a id=yard arrange=spine entry=A.2
Room A.2 layout=yard
Room A.3 layout=yard
Room A.4 layout=yard
Room A.5 layout=yard
Room A.6 layout=yard
Room A.7 layout=yard
Room A.8 layout=yard
Route A.a ends="A.a:south, A.1"
Route A.a ends="A.1, A.2"
Route A.a ends="A.8, B.1"
Design B.a locations="B.1, B.2, B.3, B.4, B.5, B.6, B.7, B.8, B.9" xyz="0,0,-40"
Layout B.a id=casting arrange=spine entry=B.2
Room B.2 layout=casting
Room B.3 layout=casting
Room B.4 layout=casting
Room B.5 layout=casting
Room B.6 layout=casting
Room B.7 layout=casting
Room B.8 layout=casting
Room B.9 layout=casting
Route B.a ends="B.1, B.2"
Route B.a ends="B.9, C.1"
Design C.a locations="C.1, C.2, C.3, C.4, C.5, C.6, C.7" xyz="0,0,-80"
Layout C.a id=lake arrange=radial entry=C.2
Room C.2 layout=lake
Room C.3 layout=lake
Room C.4 layout=lake
Room C.5 layout=lake
Room C.6 layout=lake
Room C.7 layout=lake
Route C.a ends="C.1, C.2"
Goal C.7 what="the great bell"
```

`complex.py` finds no loops, one entrance, and a tree: every room hangs on the way before it, and the bell on all of
them. The critique adds what it can't count. All six doors off A.2 look alike, nothing on one level touches another,
and the thieves have no reason to know the children exist.

## What changed, and why

- **Two roads down.** The thieves' stair (A.8 to B.1) keeps its guard. The lake's old overflow (A.6 to C.3) drops
  past level B and floods when the sluice is opened.
- **The rings.** The ore ramp joins A.5 to B.6, so level A can be left from either end. On B the flue behind the
  furnace is a way round the children's watch. On C the shore
  walk joins the overflow's foot to the workshop.
- **The fold.** The master's office, B.9, lost its door to the casting hall. It is reached by a stair up from C.5,
  and its window is seen from the hall.
- **Borders.** The children watch B.1 and B.6 and will sell a crossing for news of the lake.
- **The sluice.** B.7's wheel lowers the lake: the bell stands dry, the overflow fills, and the drowned come up.
- **The clapper.** Three wax plugs quiet a bell for one crossing. There are five places to want one.

## Last draft

```kdl
Design A.a locations="A.1, A.2, A.3, A.4, A.5, A.6, A.7, A.8" xyz="0,0,0"
Room A.1                        // gate yard: the thieves' lookout, who can be paid
Room A.2                        // sorting hall: three ways on, one lit, one smoking, one wet
Layout A.a id=den arrange=cluster links=none
Room A.3 layout=den             // the thieves' beds
Room A.4 layout=den             // their boss, who wants a buyer for bell metal
Room A.8 layout=den             // stair head, guarded and lamp-lit
Room A.5                        // ore ramp: warm draught up from the furnace
Room A.6                        // overflow: a wet drop, and the lake's sound far down
Room A.7                        // pattern store: the drawing that shows the office's stair
Route A.a ends="A.a:south, A.1"
Route A.a ends="A.a:east, A.7" door=secret
Route A.a ends="A.1, A.2"
Route A.a ends="A.2, A.3"
Route A.a ends="A.3, A.4" kind=door
Route A.a ends="A.3, A.8" kind=door
Route A.a ends="A.2, A.5, A.7"
Route A.a ends="A.2, A.6"
Route A.a ends="A.8, B.1"
Route A.a ends="A.5, B.6"
Route A.a ends="A.6, C.3" style=natural

Design B.a locations="B.1, B.2, B.3, B.4, B.5, B.6, B.7, B.8, B.9" xyz="0,0,-40"
Room B.1                        // the children's gate: a crossing sold for news
Room B.2                        // casting hall: the office window high in its wall
Layout B.a id=home arrange=cluster links=none
Room B.3 layout=home            // where the children sleep
Room B.4 layout=home            // the eldest, who wants the sluice opened and says only half of why
Room B.5 layout=home            // their dead, in wax
Room B.6                        // furnace floor: the second watch, asleep by the warmth
Room B.7                        // sluice room: the wheel
Room B.8                        // flue: soot, tight, a way behind the watch
Room B.9                        // master's office: the ledger of who bought bells
Route B.a ends="B.1, B.2"
Route B.a ends="B.1, B.3"
Route B.a ends="B.3, B.4" kind=door
Route B.a ends="B.3, B.5" kind=door
Route B.a ends="B.2, B.6"
Route B.a ends="B.2, B.7"
Route B.a ends="B.6, B.8, B.7" door=secret
Route B.a ends="B.4, B.7"
Route B.a ends="B.7, C.1"
Route B.a ends="B.9, C.5"

Design C.a locations="C.1, C.2, C.3, C.4, C.5, C.6, C.7" xyz="0,0,-80"
Room C.1                        // landing: a boat, and one oar
Room C.2                        // the lake: the bell's crown breaks the water in its middle
Room C.3                        // overflow foot: bones of the last who came this way
Room C.4                        // drowned founders' workshop: they still cast, in mud
Room C.5                        // tuning room: rings when anyone speaks in it
Room C.6                        // wax store
Room C.7                        // the great bell
Route C.a ends="C.1, C.2"
Route C.a ends="C.2, C.3" style=natural
Route C.a ends="C.2, C.7" style=natural
Route C.a ends="C.3, C.4" style=natural
Route C.a ends="C.4, C.6"
Route C.a ends="C.4, C.5"
Route C.a ends="C.4, C.7" door=locked

Holder D name="the lamp thieves" layouts="A.1, den" wants="a buyer for bell metal, and the children's gate"
Holder D name="the founder's children" layouts="B.1, home, B.6, B.7" wants="the lake put out"
Holder D name="the drowned" layouts="C.4, C.5, C.7" wants="the bell rung"
Goal C.7 what="the great bell"
Goal B.9 what="the ledger of who bought bells"
Effect D from=B.7 to="C.7, A.6, C.3" does="the wheel lowers the lake: the bell stands dry and the overflow fills"
Effect D from=B.7 to=B.1 does="the drowned climb to the children's gate"
Effect D from=A.7 to=B.9 does="the drawing shows a stair up from the tuning room"
Effect D from=C.5 to="B.2, A.6" does="a word spoken there is heard as ringing"
Effect D from=A.4 to=B.6 does="the boss's cousin sleeps on the second watch, and can be bought"
Budget D item="wax plug" placed=3 uses=5
```

Six loops, two entrances, and more than one route to the bell. One `look` remains: the office is reached only past
the workshop and the tuning room, which is the fold, and is meant.
