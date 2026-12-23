# Design of HA The Pyramid's Upper Temple

The pyramid's upper temple in three blocks. The ascent climbs north in a line from the first terrace on the south edge: the great stair, the second terrace, the bell court and the shrine. The guards' rooms stand west of it, the guard room and the vestry, with a way in from the terrace and another from the shrine. The blood way stands east: the offering terrace opens off the bell court, and the blood channel runs north from it to the shaft room beside the shrine, whose shaft goes down to the halls.

```kdl
Design HA.a xyz="0,0,0" outline="poly -30,70 30,70 30,-40 40,-40 40,-70 -40,-70 -40,-40 -30,-40" fill="60%" pack=even course=straight height=15 who="Tuuzesh, Tribesman" locations="HA.1, HA.2, HA.3, HA.4, HA.8" seed=1 approved="2026-12-22"
Layout HA.a id=ascent arrange=column
Room HA.8 layout=ascent width=50 length=30
Room HA.4 layout=ascent width=40 length=30
Room HA.3 layout=ascent width=60 length=20
Room HA.2 layout=ascent width=10 length=40 shape=hall
Room HA.1 layout=ascent width=60 length=20
Route HA.a ends="HA.1:south, HA.a:south" door=none
Design HA.b xyz="0,0,0" outline="poly -70,70 -30,70 -30,-40 -40,-40 -40,-70 -70,-70" fill="25%" pack=even runs=short course=straight height=15 who="Tribesman" locations="HA.6, HA.9" seed=2 approved="2026-12-22"
Room HA.6 width=30 length=20
Room HA.9 width=20 length=30
Route HA.b ends="HA.6, HA.9"
Design HA.c xyz="0,0,0" outline="poly 30,70 70,70 70,-70 40,-70 40,-40 30,-40" fill="45%" pack=even runs=none height=15 who="Tuuzesh, Snake Man" locations="HA.5, HA.7, HA.10" seed=9 approved="2026-12-22"
Room HA.5 width=40 length=30
Room HA.7 width=10 length=40 shape=hall
Room HA.10 width=30 length=30 shape=round
Route HA.c ends="HA.5, HA.7" kind=door door=arch
Route HA.c ends="HA.7:north, HA.10" door=none
Route HA.a ends="HA.3, HA.6" door=arch at="-30,5"
Route HA.a ends="HA.8, HA.9" door=arch at="-30,45"
Route HA.a ends="HA.4, HA.5" door=none at="30,35"
Route HA.a ends="HA.8, HA.10" door=none at="30,55"
Route HA.c ends="HA.10, HB.1" stair=down
Place HA.8 xyz="-5,55" outline="rect 50 30" shape=rect
Place HA.4 xyz="0,25" outline="rect 40 30" shape=rect
Place HA.3 xyz="0,0" outline="rect 60 20" shape=rect
Place HA.2 xyz="-5,-30" outline="rect 10 40" shape=hall
Place HA.1 xyz="0,-60" outline="rect 60 20" shape=rect
Link HA.1 to="HA.2" kind=door
Link HA.2 to="HA.3" kind=door
Link HA.3 to="HA.4" kind=door
Link HA.4 to="HA.8" kind=door
Link HA.3 to="HA.6" kind=passage
Link HA.8 to="HA.9" kind=passage
Link HA.4 to="HA.5" kind=passage
Link HA.8 to="HA.10" kind=passage
Place HA.6 xyz="-45,10" outline="rect 30 20" shape=rect
Place HA.9 xyz="-40,55" outline="rect 20 30" shape=rect
Link HA.6 to="HA.9" kind=passage
Link HA.6 to="HA.3" kind=passage
Link HA.9 to="HA.8" kind=passage
Place HA.5 xyz="50,-25" outline="rect 40 30" shape=rect
Place HA.7 xyz="55,10" outline="rect 10 40" shape=hall
Place HA.10 xyz="55,55" outline="rect 30 30" shape=round
Link HA.5 to="HA.7" kind=door
Link HA.7 to="HA.10" kind=passage
Link HA.5 to="HA.4" kind=passage
Link HA.10 to="HA.8" kind=passage
```
