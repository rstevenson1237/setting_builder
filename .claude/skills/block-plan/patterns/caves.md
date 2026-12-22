# Caves in a ring

A great cave with lesser ones all round it, each joined to its neighbours by a crawl as well as to the middle. Nothing
is square and no way is straight, so a party steers by sound, water and draught. The crawls are the way round whatever
lives in the great cave.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7" outline="rect 220 220" fill="15-35%"
Layout P.a id=whole arrange=radial entry=P.1 gap=10 xyz="0,0" door=arch
Room P.1 layout=whole width=60 length=50 shape=organic
Room P.2 layout=whole width=30 length=40 shape=organic
Room P.3 layout=whole width=40 length=30 shape=organic
Room P.4 layout=whole width=30 length=30 shape=organic
Room P.5 layout=whole width=40 length=30 shape=organic
Room P.6 layout=whole width=30 length=40 shape=organic
Room P.7 layout=whole width=30 length=30 shape=organic
Route P.a ends="P.2, P.3" style=natural width=5 door=none
Route P.a ends="P.3, P.4" style=natural width=5 door=none
Route P.a ends="P.5, P.6" style=natural width=5 door=none
Route P.a ends="P.6, P.7" style=natural width=5 door=none
Route P.a ends="P.2:north, P.a:north" door=none
Route P.a ends="P.5:south, P.a:south" door=none
Route P.a ends="P.4, P.a:east" door=none
Route P.a ends="P.7, P.a:west" door=none
Route P.a ends="P.3, P.b" stair=down
Route P.a ends="P.6, P.c" stair=up
```
