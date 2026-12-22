# Blocks askew

A great room in the middle and four blocks fitted against it: one turned 50 degrees and wrapped round a corner, one a winding
passage with rooms off it, one small, one wrapped round the corner opposite. Each states its own fill and packing.

```kdl
Design N.a xyz="0,0,0" outline="rect 180 260" fill="55%" pack=centre corridors=few locations="N.1, N.2, N.3, N.4, N.5"
Layout N.a id=hall pattern=ring-hall locations="N.1, N.2, N.3, N.4, N.5"

Design N.b xyz="70,130,0" outline="poly -70,0 75,125 125,60 165,-25 20,-120 20,0" angle=50 fill="50%" pack=even corridors=some locations="N.6, N.7, N.8"
Layout N.b id=strips links=none
Room N.6 layout=strips width=40 length=90 xyz="-40,0"
Room N.7 layout=strips width=40 length=100 xyz="0,5"
Room N.8 layout=strips width=40 length=110 xyz="40,-10"
Route N.b ends="N.8:north, N.b:north" door=none
Route N.b ends="N.6, N.7" kind=door
Route N.b ends="N.7, N.8" kind=door

Design N.c xyz="250,-65,0" outline="poly -160,75 170,65 160,-75 -160,-55" fill="45%" pack=edges corridors=few style=natural locations="N.9, N.10, N.11, N.12"
Room N.9 width=40 length=40 xyz="-110,40"
Room N.10 width=30 length=30 xyz="-105,-40"
Room N.11 width=40 length=40 shape=organic xyz="10,40"
Room N.12 shape=organic facing=east
Route N.c ends="N.9:south, N.12:west, N.10:north, N.11:south" door=none

Design N.d xyz="-130,30,0" outline="poly -40,40 40,40 40,-40 -45,-35" fill="60%" pack=even corridors=few locations="N.13, N.14, N.15"
Layout N.d id=cells links=none facing=west
Room N.13 layout=cells width=30 length=40 xyz="-15,20"
Room N.14 layout=cells width=30 length=40 xyz="15,20"
Room N.15 layout=cells width=60 length=20 xyz="0,-10"
Route N.d ends="N.13, N.15" kind=door
Route N.d ends="N.14, N.15" kind=door

Design N.e xyz="-120,-150,0" outline="poly -90,90 30,90 30,20 100,20 120,-85 -110,-75" fill="50%" pack=even corridors=few locations="N.16, N.17, N.18"
Room N.16 xyz="-30,70"
Room N.17 shape=round xyz="-40,-20"
Room N.18 xyz="70,-40"
Route N.e ends="N.16:south, N.17:north"
Route N.e ends="N.17:east, N.18:west"

Route N.a ends="N.a, N.b"
Route N.a ends="N.a, N.b"
Route N.a ends="N.a, N.c"
Route N.a ends="N.3:south:e, N.a:south" door=none
Route N.a ends="N.a, N.d"
Route N.a ends="N.a, N.e"
```
