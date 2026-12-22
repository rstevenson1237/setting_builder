# Chapels round a hub

A wide hub opens on four chapels, and a small room behind each corner joins every chapel to the next. The
hub shows all four choices at once; the corner rooms are the way round it, so whoever holds the hub never holds the
chapels, and a party driven out of one door can come back by another.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9" outline="rect 180 180" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=60 length=60 shape=octagon xyz="0,0"
Room P.2 layout=whole width=60 length=40 shape=octagon xyz="0,50"
Room P.3 layout=whole width=40 length=60 shape=octagon xyz="50,0"
Room P.4 layout=whole width=60 length=40 shape=octagon xyz="0,-50"
Room P.5 layout=whole width=40 length=60 shape=octagon xyz="-50,0"
Room P.6 layout=whole width=40 length=40 xyz="50,50"
Room P.7 layout=whole width=40 length=40 xyz="50,-50"
Room P.8 layout=whole width=40 length=40 xyz="-50,-50"
Room P.9 layout=whole width=40 length=40 xyz="-50,50"
Route P.a ends="P.1, P.2" kind=door door=arch
Route P.a ends="P.1, P.3" kind=door door=arch
Route P.a ends="P.1, P.4" kind=door door=arch
Route P.a ends="P.1, P.5" kind=door door=arch
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.6, P.3" kind=door
Route P.a ends="P.3, P.7" kind=door door=secret
Route P.a ends="P.7, P.4" kind=door
Route P.a ends="P.4, P.8" kind=door
Route P.a ends="P.8, P.5" kind=door
Route P.a ends="P.5, P.9" kind=door
Route P.a ends="P.9, P.2" kind=door door=secret
Route P.a ends="P.2:north, P.a:north" door=none
Route P.a ends="P.3:east, P.a:east" door=none
Route P.a ends="P.4:south, P.a:south" door=none
Route P.a ends="P.5:west, P.a:west" door=none
Route P.a ends="P.9, P.b" stair=down
Route P.a ends="P.7, P.c" stair=up
```
