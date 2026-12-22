# Twin suites

Two chains of rooms lie side by side, each entered room by room, and touch only at the near end and by a
hidden door further in. Depth is felt: each room is more private than the last. The hidden door makes two dead ends into one
loop, and is worth finding from either side.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10" outline="rect 240 120" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=50 length=40 xyz="-75,20"
Room P.2 layout=whole width=40 length=40 xyz="-30,20"
Room P.3 layout=whole width=30 length=40 xyz="5,20"
Room P.4 layout=whole width=50 length=40 xyz="45,20"
Room P.5 layout=whole width=30 length=40 xyz="85,20"
Room P.6 layout=whole width=40 length=40 xyz="-80,-20"
Room P.7 layout=whole width=50 length=40 xyz="-35,-20"
Room P.8 layout=whole width=30 length=40 xyz="5,-20"
Room P.9 layout=whole width=30 length=40 xyz="35,-20"
Room P.10 layout=whole width=50 length=40 xyz="75,-20"
Route P.a ends="P.1, P.2" kind=door
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.3, P.4" kind=door door=locked
Route P.a ends="P.4, P.5" kind=door
Route P.a ends="P.6, P.7" kind=door
Route P.a ends="P.7, P.8" kind=door
Route P.a ends="P.8, P.9" kind=door
Route P.a ends="P.9, P.10" kind=door
Route P.a ends="P.1, P.6" kind=door door=arch
Route P.a ends="P.4, P.9" kind=door door=secret
Route P.a ends="P.1:north, P.a:north" door=none
Route P.a ends="P.6:south, P.a:south" door=none
Route P.a ends="P.1:west, P.a:west" door=none
Route P.a ends="P.10:east, P.a:east" door=none
Route P.a ends="P.5, P.b" stair=down
Route P.a ends="P.10, P.c" stair=up
```
