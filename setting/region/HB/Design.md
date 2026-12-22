# Design of HB The Pyramid's Halls

The halls in three blocks. The watch holds the north-east under the shaft: the long hall with the guard room, the armoury and the barracks off it, and the winch rooms beside them. The pens hold the north-west: the captives' pens, the larder and the feeding cell. The snake people hold the south: their quarters, the stair head beside them, the treasury and the priests' study in the south-east corner, and the cistern on a rough passage from the barracks. Secret ways join the feeding cell to the larder and the quarters, and the study to the treasury.

```kdl
Design HB.a xyz="0,0,0" outline="poly -30,100 90,100 90,0 50,0 50,-20 -10,-20 -10,40 -30,40" fill="40%" pack=centre runs=short height=12 who="Tribesman, Snake Man, Giant Python" locations="HB.1, HB.2, HB.3, HB.4, HB.7, HB.12" seed=21 approved="2026-12-22"
Room HB.4 width=10 length=80 shape=hall
Room HB.3 width=30 length=20
Room HB.12 width=30 length=20
Room HB.7 width=40 length=30
Room HB.1 width=20 length=20
Room HB.2 width=30 length=20
Route HB.a ends="HB.1, HB.2" kind=door
Route HB.a ends="HB.2, HB.4" door=none
Route HB.a ends="HB.2, HB.3"
Route HB.a ends="HB.4, HB.3" kind=door
Route HB.a ends="HB.4, HB.12" kind=door
Route HB.a ends="HB.4, HB.7" kind=door
Design HB.b xyz="0,0,0" outline="poly -90,100 -30,100 -30,40 -10,40 -10,0 -90,0" fill="45%" pack=edges runs=none height=12 who="Tribesman, Giant Centipede" locations="HB.5, HB.6, HB.10" seed=12 approved="2026-12-22"
Room HB.5 width=40 length=50
Room HB.6 width=20 length=20
Room HB.10 width=20 length=30
Route HB.b ends="HB.5, HB.10" kind=door
Route HB.b ends="HB.5, HB.6" kind=door
Route HB.b ends="HB.6, HB.10" kind=door door=secret
Design HB.c xyz="0,0,0" outline="poly -90,0 -10,0 -10,-20 50,-20 50,0 90,0 90,-100 -90,-100" fill="50%" pack=edges runs=mixed course=winding style=natural height=12 who="Snake Man, Thazsheek" locations="HB.8, HB.9, HB.11, HB.13, HB.14" seed=60 approved="2026-12-22"
Room HB.8 width=60 length=40
Room HB.9 width=30 length=30
Room HB.11 width=30 length=30
Room HB.13 width=20 length=20
Room HB.14 width=30 length=40 shape=organic
Route HB.c ends="HB.8, HB.9" kind=door door=locked
Route HB.c ends="HB.9, HB.11" kind=door door=secret
Route HB.c ends="HB.8, HB.13" kind=door
Route HB.c ends="HB.13, HB.11"
Route HB.c ends="HB.13, HB.14" door=none
Route HB.a ends="HB.4, HB.8" door=none at="5,-20"
Route HB.a ends="HB.7, HB.14" at="65,0"
Route HB.a ends="HB.4, HB.5" at="-10,25"
Route HB.b ends="HB.6, HB.8" door=secret at="-55,0"
Route HB.c ends="HB.13, HC.1" stair=down
Route HB.a ends="HB.1, HA.10" stair=up
Place HB.8 xyz="-20,-50" outline="rect 60 40" shape=rect
Place HB.9 xyz="35,-85" outline="rect 30 30" shape=rect
Place HB.11 xyz="65,-85" outline="rect 30 30" shape=rect
Place HB.13 xyz="20,-30" outline="rect 20 20" shape=rect
Place HB.14 xyz="65,-40" outline="rect 30 40" shape=cave
Link HB.11 to="HB.13" kind=passage
Link HB.13 to="HB.14" kind=passage
Link HB.8 to="HB.13" kind=door
Link HB.8 to="HB.9" kind=passage
Link HB.9 to="HB.11" kind=door
Link HB.8 to="HB.4" kind=passage
Link HB.14 to="HB.7" kind=passage
Link HB.8 to="HB.6" kind=passage
Place HB.4 xyz="5,40" outline="rect 10 80" shape=hall
Place HB.3 xyz="25,80" outline="rect 30 20" shape=rect
Place HB.12 xyz="-15,50" outline="rect 30 20" shape=rect
Place HB.7 xyz="30,15" outline="rect 40 30" shape=rect
Place HB.1 xyz="60,50" outline="rect 20 20" shape=rect
Place HB.2 xyz="35,50" outline="rect 30 20" shape=rect
Link HB.1 to="HB.2" kind=door
Link HB.2 to="HB.3" kind=passage
Link HB.2 to="HB.4" kind=passage
Link HB.3 to="HB.4" kind=door
Link HB.4 to="HB.12" kind=door
Link HB.4 to="HB.7" kind=door
Link HB.4 to="HB.8" kind=passage
Link HB.7 to="HB.14" kind=passage
Link HB.4 to="HB.5" kind=passage
Place HB.5 xyz="-50,45" outline="rect 40 50" shape=rect
Place HB.6 xyz="-60,10" outline="rect 20 20" shape=rect
Place HB.10 xyz="-80,15" outline="rect 20 30" shape=rect
Link HB.5 to="HB.10" kind=door
Link HB.5 to="HB.6" kind=door
Link HB.6 to="HB.10" kind=door
Link HB.5 to="HB.4" kind=passage
Link HB.6 to="HB.8" kind=passage
```
