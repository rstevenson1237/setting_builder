# Chapel hall

A hall runs from the porch to a sanctum, with an aisle down each side. The aisles meet again behind the
sanctum. A party sees the way to the altar at once, and may walk up the middle, slip round by either side, or come at the
sanctum from behind.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8" outline="rect 160 170" fill="20-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=60 length=20 xyz="0,-55"
Room P.2 layout=whole width=40 length=70 xyz="0,-10"
Room P.3 layout=whole width=40 length=30 xyz="0,40"
Room P.4 layout=whole width=60 length=10 shape=hall xyz="0,60"
Room P.5 layout=whole width=10 length=100 shape=hall xyz="-25,5"
Room P.6 layout=whole width=10 length=100 shape=hall xyz="25,5"
Room P.7 layout=whole width=30 length=30 xyz="-45,0"
Room P.8 layout=whole width=30 length=30 xyz="45,0"
Route P.a ends="P.1, P.2" kind=door door=double
Route P.a ends="P.2, P.3" kind=door door=arch
Route P.a ends="P.3, P.4" kind=door door=secret
Route P.a ends="P.1, P.5" kind=door door=arch
Route P.a ends="P.1, P.6" kind=door door=arch
Route P.a ends="P.5, P.4" kind=door door=arch
Route P.a ends="P.6, P.4" kind=door door=arch
Route P.a ends="P.2, P.5" kind=door
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.5, P.7" kind=door
Route P.a ends="P.6, P.8" kind=door
Route P.a ends="P.1:south, P.a:south" door=none
Route P.a ends="P.4:north, P.a:north" door=none
Route P.a ends="P.7:west, P.a:west" door=none
Route P.a ends="P.8:east, P.a:east" door=none
```
