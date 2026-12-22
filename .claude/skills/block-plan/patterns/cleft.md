# Cleft

A chasm splits the block from edge to edge, and rooms stand on both sides of it. Two ways cross, one built and one
rough, well apart. Each side sees and hears the other long before it can reach it, and whoever holds a crossing holds
something the other side wants.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8" outline="rect 220 200" fill="20-45%"
Route P.a ends="P.a:west, P.a:east" line=straight style=natural width=20 label="The Cleft"
Layout P.a id=near arrange=row gap=0 xyz="0,-60"
Room P.1 layout=near width=40 length=40
Room P.2 layout=near width=30 length=30
Room P.3 layout=near width=50 length=40 shape=hall
Room P.4 layout=near width=30 length=30
Layout P.a id=far arrange=row gap=0 xyz="0,60"
Room P.5 layout=far width=30 length=30
Room P.6 layout=far width=50 length=40
Room P.7 layout=far width=30 length=40
Room P.8 layout=far width=40 length=30 shape=irregular
Route P.a ends="P.1:north, P.5:south" door=none
Route P.a ends="P.4:north, P.8:south" style=natural width=5 door=none
Route P.a ends="P.6:north, P.a:north" door=none
Route P.a ends="P.2:south, P.a:south" door=none
Route P.a ends="P.4:east, P.a:east:s" door=none
Route P.a ends="P.5:west, P.a:west:n" door=none
Route P.a ends="P.7, P.b" stair=down
Route P.a ends="P.3, P.c" stair=up
```
