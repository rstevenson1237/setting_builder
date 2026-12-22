# Gatehouse

The way in is a passage between two guard rooms, closed at both ends, with a mustering hall behind. Each
guard room has a stair hall of its own, and one has a hidden door outside the inner gate. A party may talk, fight, wait for the
change of guard, or find the way the guards use themselves.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7" outline="rect 140 170" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=20 length=50 shape=hall xyz="0,-40"
Room P.2 layout=whole width=30 length=50 xyz="-25,-40"
Room P.3 layout=whole width=30 length=50 xyz="25,-40"
Room P.4 layout=whole width=80 length=40 xyz="0,5"
Room P.5 layout=whole width=40 length=40 xyz="-30,45"
Room P.6 layout=whole width=30 length=40 xyz="5,45"
Room P.7 layout=whole width=30 length=40 xyz="35,45"
Route P.a ends="P.1, P.2" kind=door door=secret
Route P.a ends="P.1, P.3" kind=door
Route P.a ends="P.1, P.4" kind=door door=portcullis
Route P.a ends="P.2, P.4" kind=door
Route P.a ends="P.3, P.4" kind=door
Route P.a ends="P.4, P.5" kind=door
Route P.a ends="P.4, P.6" kind=door
Route P.a ends="P.4, P.7" kind=door door=locked
Route P.a ends="P.5, P.6" kind=door
Route P.a ends="P.6, P.7" kind=door door=secret
Route P.a ends="P.1:south, P.a:south" door=none
Route P.a ends="P.6:north, P.a:north" door=none
Route P.a ends="P.5:west, P.a:west" door=none
Route P.a ends="P.7:east, P.a:east" door=none
Route P.a ends="P.5, P.b" stair=down
Route P.a ends="P.7, P.c" stair=up
```
