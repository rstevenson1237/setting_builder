# Cloister

Rooms run all the way round an open court, each with a door to the next, and four of them open on the court
itself. The ring is the covered way and the court the short one, in plain sight of every window. Anything in the court is
seen before it is reached.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9" outline="rect 160 160" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=60 length=60 xyz="0,0"
Room P.2 layout=whole width=40 length=30 xyz="-40,45"
Room P.3 layout=whole width=50 length=30 xyz="5,45"
Room P.4 layout=whole width=30 length=40 xyz="45,40"
Room P.5 layout=whole width=30 length=50 xyz="45,-5"
Room P.6 layout=whole width=40 length=30 xyz="40,-45"
Room P.7 layout=whole width=50 length=30 xyz="-5,-45"
Room P.8 layout=whole width=30 length=40 xyz="-45,-40"
Room P.9 layout=whole width=30 length=50 xyz="-45,5"
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.3, P.4" kind=door
Route P.a ends="P.4, P.5" kind=door
Route P.a ends="P.5, P.6" kind=door door=locked
Route P.a ends="P.6, P.7" kind=door
Route P.a ends="P.7, P.8" kind=door
Route P.a ends="P.8, P.9" kind=door
Route P.a ends="P.9, P.2" kind=door
Route P.a ends="P.1, P.3" kind=door door=arch
Route P.a ends="P.1, P.5" kind=door
Route P.a ends="P.1, P.7" kind=door door=arch
Route P.a ends="P.1, P.9" kind=door door=secret
Route P.a ends="P.3:north, P.a:north" door=none
Route P.a ends="P.7:south, P.a:south" door=none
Route P.a ends="P.5:east, P.a:east" door=none
Route P.a ends="P.9:west, P.a:west" door=none
Route P.a ends="P.8, P.b" stair=down
Route P.a ends="P.4, P.c" stair=up
```
