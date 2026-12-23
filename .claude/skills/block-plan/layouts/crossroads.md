# Crossroads

Four short halls meet at a chamber, and in two of the corners a pair of rooms joins one hall to the next. The
chamber is the quick way and the watched one; a party that knows the corner rooms can pass and never show itself in the
middle.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9" outline="rect 160 160" fill="20-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=40 length=40 shape=octagon xyz="0,0"
Room P.2 layout=whole width=20 length=40 shape=hall xyz="0,40"
Room P.3 layout=whole width=40 length=20 shape=hall xyz="40,0"
Room P.4 layout=whole width=20 length=40 shape=hall xyz="0,-40"
Room P.5 layout=whole width=40 length=20 shape=hall xyz="-40,0"
Room P.6 layout=whole width=30 length=30 xyz="25,45"
Room P.7 layout=whole width=40 length=20 xyz="40,20"
Room P.8 layout=whole width=30 length=30 xyz="-25,-45"
Room P.9 layout=whole width=40 length=20 xyz="-40,-20"
Route P.a ends="P.1, P.2" kind=door door=arch
Route P.a ends="P.1, P.3" kind=door door=arch
Route P.a ends="P.1, P.4" kind=door door=arch
Route P.a ends="P.1, P.5" kind=door door=arch
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.6, P.7" kind=door door=secret
Route P.a ends="P.7, P.3" kind=door
Route P.a ends="P.4, P.8" kind=door
Route P.a ends="P.8, P.9" kind=door
Route P.a ends="P.9, P.5" kind=door
Route P.a ends="P.2:north, P.a:north" door=none
Route P.a ends="P.3:east, P.a:east" door=none
Route P.a ends="P.4:south, P.a:south" door=none
Route P.a ends="P.5:west, P.a:west" door=none
```
