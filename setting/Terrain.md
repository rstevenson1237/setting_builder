# Terrain of The Isle of the Serpent Crown

```kdl
Land Island coast="8.2,6.6 10.5,6 12,8.4 13.6,9.2 15.2,8.6 17,6.8 19,8 19.6,11 18.3,14 17.6,17 18.6,19 20.8,20.6 22.4,23 22.8,26 22.2,28.6 20.9,30.5 21.8,33 22.2,36 21.2,39 19,41 17.4,41.8 16.2,43.4 16.2,45.6 17,48.4 15.6,51 13.5,52 11.8,50.8 11,48.6 10.4,46 10,43.8 8.8,43 7.4,40.6 7,38 6.6,35.6 6.4,33 5.8,30.6 4.6,28.6 4,26.6 4.4,24.8 4,23 2.8,21.4 2.7,19 3.6,16.4 4.4,14 4.8,11.4 6,8.6"

Area A in="13,42" outline="6,42.6 11,42.2 13.5,40.4 16,41 18,43 19,54 6,54" also="forest 20% edges, marsh 5% edges"
Area E in="19,27" outline="17,19 17.6,24 17,28 17.8,31 24,31 24,18" also="marsh 6%"
Area B in="18,35" outline="17.6,32 24,30.4 24,43 16.6,43 15,38.6 15.2,34" also="forest 14% edges"
Area F in="12,13" outline="7.4,4 21,4 21,14 17,17.4 12.6,17.4 9.4,14.6 7.6,11" also="forest 14% edges"
Area C in="8,33" outline="2,29.4 7,29.6 10.6,31 11.6,35 11.4,42.2 4,42.8" also="grass 20%, forest 12% edges"
Area G in="8,17" outline="0,8 7.6,8 9.4,14.6 11.6,17.4 11,20.4 8.6,22.6 0,23.4" also="grass 22%"
Area D in="14,26" outline="0,22 11,20.4 12.6,17.4 24,17.4 17.6,24 17,28 16.2,30.4 15,38.6 14,41 11.4,41 11.6,35 10.6,31 0,30" also="grass 6%" pack=centre

Landform A id=lagoon pattern=lagoon side=west why="three villages in sight of each other" size=0.8 at="10.1,45.1" turn=265
Landform B id=swamp pattern=swamp side=south why="a war fought by canoe" size=0.9 turn=180 at="18.1,38.6"
Landform C id=cove pattern=cove side=north-west why="the pirates see every boat" size=0.8 at="6.6,32.6" turn=240
Landform C id=reef pattern=reef side=west near="C.cove" why="wrecks only a boat reaches" size=0.9 at="6.6,36.6" turn=270
Landform C id=mer pattern=sea-cliffs at="6.9,37.4" why="the mer people's doors" size=0.5 turn=255
Landform C id=strand pattern=strand side=south why="the easy way from the gate" size=0.7 at="7.9,41.4" turn=255
Landform D id=western pattern=ridge with=C why="the cave men watch the climb" size=0.7 at="11.6,34.6" turn=260
Landform D id=wall-ridge pattern=ridge with=A ground=scrub why="the gate seen, the hills seen" size=0.5 at="12.9,39.9" turn=165
Landform D id=scarp pattern=ridge with=E why="where every guide stops" size=0.9 side=east at="16.9,28.6" turn=80
Landform D id=ravine pattern=ravine side=west why="quick when dry, a trap in rain" size=0.9 turn=270 at="7.6,26.1"
Landform D id=clearing pattern=clearing why="grazers, and what eats them" at="12.1,27.1" turn=0
Landform E id=shelf pattern=shelf why="the pyramid over the canopy" size=0.9 turn=270 at="20.9,25.6"
Landform F id=mouth pattern=river-mouth side=north why="two villages, one river" at="14.6,8.6" turn=355
Landform G id=windward pattern=sea-cliffs side=north-west why="the track in the wind" size=0.8 at="4.9,13.1" turn=285
Landform G id=landing pattern=strand side=west why="the one place boats land" size=0.6 at="3.6,18.1" turn=265
Landform G id=bird-cliffs pattern=sea-cliffs side=south-west why="nests, and a hidden cave" size=0.7 at="3.1,22.4" turn=230
Landform G id=crater pattern=crater side=south-east why="a floor nobody sees into" size=0.8 turn=135 at="9.1,19.1"

River D through="13.6,24 F.mouth.ford F.mouth.water"
River D through="D.ravine.head D.ravine.falls D.ravine.foot 2.5,25.5"
River E through="18.3,20.8 18.6,23.8 18.4,27.2 20,29 22.9,29.4"

Crossing A to=C by="C.strand.point"
Crossing A to=D by="D.wall-ridge.pass"
Crossing A to=B by="B.swamp.mouth" kind=water
Crossing C to=D by="D.western.pass"
Crossing D to=B by=open
Crossing D to=E by="D.scarp.pass"
Crossing D to=F by=open
Crossing D to=G by="G.crater.breach"
Crossing F to=G by="G.windward.top"

Sight D from="D.wall-ridge.left-top" to="13,43.6" rise=40
Sight D from="D.scarp.left-top" to="E.shelf.centre" rise=200
Sight C from="C.cove.left-head" to="C.reef.gap"
```
