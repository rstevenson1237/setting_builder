# Hall in a ring

A great room stands alone in the middle, and a passage runs all the way round it with a short way in from each side.
Whoever walks the passage hears the room before they see it, and may choose which door to come in by. Whoever holds the
room has four doors to watch.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5" outline="rect 160 200" fill="20-80%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=60 length=100 xyz="0,0"
Room P.2 layout=whole width=120 length=10 shape=hall xyz="0,75"
Room P.3 layout=whole width=120 length=10 shape=hall xyz="0,-75"
Room P.4 layout=whole width=10 length=140 shape=hall xyz="-55,0"
Room P.5 layout=whole width=10 length=140 shape=hall xyz="55,0"
Route P.a ends="P.1:north, P.2:south" door=double
Route P.a ends="P.1:south, P.3:north" door=double
Route P.a ends="P.1:west, P.4:east"
Route P.a ends="P.1:east, P.5:west"
Route P.a ends="P.2, P.4" kind=door door=open
Route P.a ends="P.2, P.5" kind=door door=open
Route P.a ends="P.3, P.4" kind=door door=open
Route P.a ends="P.3, P.5" kind=door door=open
Route P.a ends="P.2:north, P.a:north" door=none
Route P.a ends="P.3:south, P.a:south" door=none
Route P.a ends="P.4:west, P.a:west" door=none
Route P.a ends="P.5:east, P.a:east" door=none
```
