# Ravine and falls

A stream cut deep between two shoulders, falls at its head. It is the quick way up in dry weather and a trap in rain,
and it stands across any way that runs along the hills.

```kdl
Landform P.ravine on=inland
Piece P.ravine height="900-1500 feet" outline="poly -0.4,-2.2 -1.7,-1.8 -1.9,0 -1.4,1.8 -0.4,1.6"
Piece P.ravine height="900-1500 feet" outline="poly 0.4,-2.2 1.7,-1.8 1.9,0 1.4,1.8 0.4,1.6"
Piece P.ravine height="500-700 feet" outline="poly -0.4,-1.4 0.4,-1.4 0.5,2.4 -0.5,2.4"
Slot P.ravine id=head at="0,-2" takes="a crossing above the falls, the stream's start"
Slot P.ravine id=falls at="0,-1.1" takes="falls, a cave behind them, a pool"
Slot P.ravine id=shoulder at="1.2,0" takes="a rope bridge, nests, a camp"
Slot P.ravine id=foot at="0,2" takes="a tree, a camp, a ford"
```
