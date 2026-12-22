# Four quarters

Two halls cross at a great round chamber and cut the block into four quarters, each a knot of rooms with
a door on each hall beside it. The chamber is the quick way and the watched one; a party that knows a quarter can go from
one hall to the next through its rooms and never show itself in the middle. Give each quarter to somebody.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10, P.11, P.12, P.13, P.14, P.15, P.16, P.17" outline="rect 220 220" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=60 length=60 shape=octagon xyz="0,0"
Room P.2 layout=whole width=20 length=60 shape=hall xyz="0,60"
Room P.3 layout=whole width=60 length=20 shape=hall xyz="60,0"
Room P.4 layout=whole width=20 length=60 shape=hall xyz="0,-60"
Room P.5 layout=whole width=60 length=20 shape=hall xyz="-60,0"
Room P.6 layout=whole width=60 length=30 xyz="-40,65"
Room P.7 layout=whole width=20 length=40 xyz="-70,30"
Room P.8 layout=whole width=30 length=40 xyz="-45,30"
Room P.9 layout=whole width=30 length=50 xyz="25,55"
Room P.10 layout=whole width=40 length=30 xyz="60,65"
Room P.11 layout=whole width=40 length=40 xyz="60,30"
Room P.12 layout=whole width=50 length=30 xyz="55,-25"
Room P.13 layout=whole width=30 length=40 xyz="25,-60"
Room P.14 layout=whole width=40 length=40 xyz="60,-60"
Room P.15 layout=whole width=50 length=30 xyz="-55,-25"
Room P.16 layout=whole width=40 length=40 xyz="-60,-60"
Room P.17 layout=whole width=30 length=40 xyz="-25,-60"
Route P.a ends="P.1, P.2" kind=door door=arch
Route P.a ends="P.1, P.3" kind=door door=arch
Route P.a ends="P.1, P.4" kind=door door=arch
Route P.a ends="P.1, P.5" kind=door door=arch
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.6, P.7" kind=door
Route P.a ends="P.6, P.8" kind=door
Route P.a ends="P.7, P.5" kind=door
Route P.a ends="P.7, P.8" kind=door door=secret
Route P.a ends="P.2, P.9" kind=door
Route P.a ends="P.9, P.10" kind=door
Route P.a ends="P.10, P.11" kind=door
Route P.a ends="P.11, P.3" kind=door
Route P.a ends="P.9, P.11" kind=door door=secret
Route P.a ends="P.3, P.12" kind=door
Route P.a ends="P.12, P.14" kind=door
Route P.a ends="P.14, P.13" kind=door
Route P.a ends="P.13, P.4" kind=door
Route P.a ends="P.5, P.15" kind=door
Route P.a ends="P.15, P.16" kind=door
Route P.a ends="P.16, P.17" kind=door door=locked
Route P.a ends="P.17, P.4" kind=door
Route P.a ends="P.15, P.17" kind=door
Route P.a ends="P.2:north, P.a:north" door=none
Route P.a ends="P.3:east, P.a:east" door=none
Route P.a ends="P.4:south, P.a:south" door=none
Route P.a ends="P.5:west, P.a:west" door=none
Route P.a ends="P.8, P.b" stair=down
Route P.a ends="P.14, P.c" stair=up
```
