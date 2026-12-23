# Great room

One room large enough to feast, muster or fight in, with a passage of service rooms at its low end and a
private chamber at its high one. A stair hall behind joins the two ends out of sight. Whoever holds the room is met in the
open; whoever serves it comes and goes unseen.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6" outline="rect 150 140" fill="20-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=80 length=60 xyz="-15,20"
Room P.2 layout=whole width=80 length=10 shape=hall xyz="-15,-15"
Room P.3 layout=whole width=30 length=30 xyz="-40,-35"
Room P.4 layout=whole width=50 length=30 xyz="0,-35"
Room P.5 layout=whole width=30 length=40 xyz="40,30"
Room P.6 layout=whole width=30 length=40 xyz="40,-10"
Route P.a ends="P.1, P.2" kind=door door=arch
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.2, P.4" kind=door
Route P.a ends="P.3, P.4" kind=door
Route P.a ends="P.1, P.5" kind=door
Route P.a ends="P.5, P.6" kind=door door=secret
Route P.a ends="P.6, P.2" kind=door
Route P.a ends="P.1:west, P.a:west" door=none
Route P.a ends="P.1:north, P.a:north" door=none
Route P.a ends="P.6:east, P.a:east" door=none
Route P.a ends="P.4:south, P.a:south" door=none
```
