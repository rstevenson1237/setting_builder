# Nave and aisles

A great hall runs from the porch to a screened sanctum, with an aisle down each side and rooms off
both aisles. The aisles meet again behind the sanctum. A party sees the way to the altar at once, and may walk up the
middle, slip round by either side, or come at the sanctum from behind.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8, P.9, P.10, P.11, P.12, P.13, P.14, P.15" outline="rect 180 220" fill="40-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=80 length=20 xyz="0,-80"
Room P.2 layout=whole width=60 length=90 xyz="0,-25"
Room P.3 layout=whole width=60 length=20 xyz="0,30"
Room P.4 layout=whole width=60 length=40 xyz="0,60"
Room P.5 layout=whole width=80 length=10 shape=hall xyz="0,85"
Room P.6 layout=whole width=10 length=150 shape=hall xyz="-35,5"
Room P.7 layout=whole width=10 length=150 shape=hall xyz="35,5"
Room P.8 layout=whole width=30 length=30 xyz="-55,65"
Room P.9 layout=whole width=30 length=40 xyz="-55,30"
Room P.10 layout=whole width=30 length=30 xyz="-55,-5"
Room P.11 layout=whole width=30 length=50 xyz="-55,-45"
Room P.12 layout=whole width=30 length=40 xyz="55,60"
Room P.13 layout=whole width=30 length=30 xyz="55,25"
Room P.14 layout=whole width=30 length=50 xyz="55,-15"
Room P.15 layout=whole width=30 length=30 xyz="55,-55"
Route P.a ends="P.1, P.2" kind=door door=double
Route P.a ends="P.2, P.3" kind=door door=arch
Route P.a ends="P.3, P.4" kind=door
Route P.a ends="P.4, P.5" kind=door door=secret
Route P.a ends="P.1, P.6" kind=door door=arch
Route P.a ends="P.1, P.7" kind=door door=arch
Route P.a ends="P.6, P.5" kind=door door=arch
Route P.a ends="P.7, P.5" kind=door door=arch
Route P.a ends="P.2, P.6" kind=door
Route P.a ends="P.2, P.7" kind=door
Route P.a ends="P.6, P.8" kind=door
Route P.a ends="P.6, P.9" kind=door
Route P.a ends="P.6, P.10" kind=door
Route P.a ends="P.6, P.11" kind=door
Route P.a ends="P.7, P.12" kind=door
Route P.a ends="P.7, P.13" kind=door
Route P.a ends="P.7, P.14" kind=door
Route P.a ends="P.7, P.15" kind=door
Route P.a ends="P.8, P.9" kind=door door=secret
Route P.a ends="P.14, P.15" kind=door
Route P.a ends="P.1:south, P.a:south" door=none
Route P.a ends="P.5:north, P.a:north" door=none
Route P.a ends="P.10:west, P.a:west" door=none
Route P.a ends="P.14:east, P.a:east" door=none
Route P.a ends="P.8, P.b" stair=down
Route P.a ends="P.12, P.c" stair=up
```
