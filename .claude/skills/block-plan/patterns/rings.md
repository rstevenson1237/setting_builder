# Rings within rings

Bands of rooms and walks lie one inside another round a sealed heart, and no door faces the next. Each
wall must be walked round to find its door, so a party passes most of the block on the way in, hears the heart long
before it enters, and can be headed off or can slip away round the other side.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10, P.11, P.12, P.13, P.14, P.15, P.16, P.17" outline="rect 180 180" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=40 length=40 shape=octagon xyz="0,0"
Room P.2 layout=whole width=60 length=20 xyz="-10,30"
Room P.3 layout=whole width=20 length=60 xyz="30,10"
Room P.4 layout=whole width=60 length=20 xyz="10,-30"
Room P.5 layout=whole width=20 length=60 xyz="-30,-10"
Room P.6 layout=whole width=90 length=10 shape=hall xyz="-5,45"
Room P.7 layout=whole width=10 length=90 shape=hall xyz="45,5"
Room P.8 layout=whole width=90 length=10 shape=hall xyz="5,-45"
Room P.9 layout=whole width=10 length=90 shape=hall xyz="-45,-5"
Room P.10 layout=whole width=60 length=20 xyz="-40,60"
Room P.11 layout=whole width=60 length=20 xyz="20,60"
Room P.12 layout=whole width=20 length=70 xyz="60,35"
Room P.13 layout=whole width=20 length=50 xyz="60,-25"
Room P.14 layout=whole width=70 length=20 xyz="35,-60"
Room P.15 layout=whole width=50 length=20 xyz="-25,-60"
Room P.16 layout=whole width=20 length=60 xyz="-60,-40"
Room P.17 layout=whole width=20 length=60 xyz="-60,20"
Route P.a ends="P.10, P.11" kind=door
Route P.a ends="P.11, P.12" kind=door
Route P.a ends="P.12, P.13" kind=door
Route P.a ends="P.13, P.14" kind=door
Route P.a ends="P.14, P.15" kind=door door=locked
Route P.a ends="P.15, P.16" kind=door
Route P.a ends="P.16, P.17" kind=door
Route P.a ends="P.17, P.10" kind=door door=secret
Route P.a ends="P.6, P.7" kind=door door=arch
Route P.a ends="P.7, P.8" kind=door door=arch
Route P.a ends="P.8, P.9" kind=door door=arch
Route P.a ends="P.9, P.6" kind=door door=arch
Route P.a ends="P.11, P.6" kind=door
Route P.a ends="P.13, P.7" kind=door
Route P.a ends="P.15, P.8" kind=door
Route P.a ends="P.17, P.9" kind=door door=secret
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.3, P.4" kind=door
Route P.a ends="P.4, P.5" kind=door door=secret
Route P.a ends="P.8, P.4" kind=door
Route P.a ends="P.6, P.2" kind=door door=secret
Route P.a ends="P.5, P.1" kind=door
Route P.a ends="P.3, P.1" kind=door door=secret
Route P.a ends="P.10:north, P.a:north" door=none
Route P.a ends="P.14:south, P.a:south" door=none
Route P.a ends="P.12:east, P.a:east" door=none
Route P.a ends="P.16:west, P.a:west" door=none
Route P.a ends="P.1, P.b" stair=down
Route P.a ends="P.17, P.c" stair=up
```
