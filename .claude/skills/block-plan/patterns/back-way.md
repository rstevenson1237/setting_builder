# Hall with a back way

Rooms stand along both sides of a hall, and behind one row a narrow service way runs the hall's whole
length, with its own doors into most of the rooms. The hall is where one is met; the back way is how the household moves,
listens and escapes. The rooms on the other side have only the hall.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10, P.11, P.12" outline="rect 140 220" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=20 length=140 shape=hall xyz="0,10"
Room P.2 layout=whole width=10 length=140 shape=hall xyz="-45,10"
Room P.3 layout=whole width=30 length=30 xyz="-25,65"
Room P.4 layout=whole width=30 length=40 xyz="-25,30"
Room P.5 layout=whole width=30 length=40 xyz="-25,-10"
Room P.6 layout=whole width=30 length=30 xyz="-25,-45"
Room P.7 layout=whole width=40 length=40 xyz="30,60"
Room P.8 layout=whole width=40 length=30 xyz="30,25"
Room P.9 layout=whole width=40 length=40 xyz="30,-10"
Room P.10 layout=whole width=40 length=30 xyz="30,-45"
Room P.11 layout=whole width=100 length=30 xyz="0,-75"
Room P.12 layout=whole width=100 length=10 shape=hall xyz="0,85"
Route P.a ends="P.11, P.1" kind=door door=double
Route P.a ends="P.11, P.2" kind=door door=secret
Route P.a ends="P.12, P.1" kind=door door=arch
Route P.a ends="P.12, P.2" kind=door
Route P.a ends="P.1, P.3" kind=door
Route P.a ends="P.1, P.4" kind=door
Route P.a ends="P.1, P.5" kind=door
Route P.a ends="P.1, P.6" kind=door door=locked
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.2, P.4" kind=door door=secret
Route P.a ends="P.2, P.5" kind=door
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.1, P.7" kind=door
Route P.a ends="P.1, P.8" kind=door
Route P.a ends="P.1, P.9" kind=door
Route P.a ends="P.1, P.10" kind=door
Route P.a ends="P.7, P.8" kind=door door=secret
Route P.a ends="P.11:south, P.a:south" door=none
Route P.a ends="P.12:north, P.a:north" door=none
Route P.a ends="P.9:east, P.a:east" door=none
Route P.a ends="P.2:west, P.a:west" door=none
Route P.a ends="P.10, P.b" stair=down
Route P.a ends="P.7, P.c" stair=up
```
