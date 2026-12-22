# Streets and islands

Two long streets joined by three cross streets, with islands of small rooms standing between them. Rooms
open on different streets, and a few back on one another, so any room is a short cut to somebody who knows it. Good for
barracks, workshops and tombs, for patrols that can be timed, and for a chase.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10, P.11, P.12, P.13" outline="rect 130 210" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=10 length=170 shape=hall xyz="-40,0"
Room P.2 layout=whole width=10 length=170 shape=hall xyz="40,0"
Room P.3 layout=whole width=70 length=10 shape=hall xyz="0,80"
Room P.4 layout=whole width=70 length=10 shape=hall xyz="0,0"
Room P.5 layout=whole width=70 length=10 shape=hall xyz="0,-80"
Room P.6 layout=whole width=40 length=30 xyz="-15,60"
Room P.7 layout=whole width=30 length=30 xyz="20,60"
Room P.8 layout=whole width=30 length=40 xyz="-20,25"
Room P.9 layout=whole width=40 length=40 xyz="15,25"
Room P.10 layout=whole width=30 length=40 xyz="-20,-25"
Room P.11 layout=whole width=40 length=30 xyz="15,-20"
Room P.12 layout=whole width=40 length=30 xyz="-15,-60"
Room P.13 layout=whole width=30 length=40 xyz="20,-55"
Route P.a ends="P.1, P.3" kind=door door=arch
Route P.a ends="P.2, P.3" kind=door door=arch
Route P.a ends="P.1, P.4" kind=door door=arch
Route P.a ends="P.2, P.4" kind=door door=arch
Route P.a ends="P.1, P.5" kind=door door=arch
Route P.a ends="P.2, P.5" kind=door door=arch
Route P.a ends="P.6, P.3" kind=door
Route P.a ends="P.6, P.7" kind=door door=secret
Route P.a ends="P.7, P.2" kind=door
Route P.a ends="P.8, P.1" kind=door
Route P.a ends="P.9, P.4" kind=door
Route P.a ends="P.8, P.9" kind=door door=secret
Route P.a ends="P.10, P.1" kind=door
Route P.a ends="P.10, P.11" kind=door
Route P.a ends="P.11, P.2" kind=door
Route P.a ends="P.12, P.5" kind=door
Route P.a ends="P.12, P.13" kind=door door=secret
Route P.a ends="P.13, P.2" kind=door door=locked
Route P.a ends="P.3:north, P.a:north" door=none
Route P.a ends="P.5:south, P.a:south" door=none
Route P.a ends="P.1:west, P.a:west" door=none
Route P.a ends="P.2:east, P.a:east" door=none
Route P.a ends="P.9, P.b" stair=down
Route P.a ends="P.12, P.c" stair=up
```
