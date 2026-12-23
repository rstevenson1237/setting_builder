# Cove between heads

Sheltered water between two high heads, a beach at its back. Whoever holds a head sees every boat that comes in,
and nobody on the beach sees past it.

```kdl
Landform P.cove on=coast
Piece P.cove ground=sand height="0-50 feet" outline="poly -1.4,-1 1.4,-1 1.1,-2.5 -1.1,-2.5"
Piece P.cove ground=water outline="poly -1.4,2 1.4,2 1.2,-0.5 0.8,-1.7 -0.8,-1.7 -1.2,-0.5"
Piece P.cove ground=scrub height="300-600 feet" outline="circle 1" at="-2.3,0"
Piece P.cove ground=scrub height="300-600 feet" outline="circle 1" at="2.3,0"
Slot P.cove id=anchorage at="0,-0.8" ground=water takes="a ship at anchor, boats"
Slot P.cove id=beach at="0,-2.1" ground=sand takes="huts, a landing, a camp"
Slot P.cove id=left-head at="-2.3,0" ground=scrub takes="a lookout, a tower, a false light"
Slot P.cove id=right-head at="2.3,0" ground=scrub takes="a lookout, a tower, a false light"
Slot P.cove id=mouth at="0,1.4" ground=water takes="a wreck, a chain, a guard boat"
```
