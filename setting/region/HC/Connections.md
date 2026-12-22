# Connections of HC The God's Sanctum

```kdl
Connection HC.1 to="HC.2" type="Archway"
Connection HC.2 to="HC.1" type="Archway"
Connection HC.2 to="HC.3" type="Archway"
Connection HC.3 to="HC.2" type="Archway"
Connection HC.2 to="HC.4" type="Open" bearing="north-west" distance="65 feet"
Connection HC.4 to="HC.2" type="Open" bearing="south-east" distance="65 feet"
Connection HC.2 to="HC.5" type="Archway"
Connection HC.5 to="HC.2" type="Archway"
Connection HC.3 to="HC.8" type="Stone" bearing="north" distance="70 feet" { Secret trigger="a chain ring twisted" tell="drag marks, bare niche" knows="the priests" }
Connection HC.8 to="HC.3" type="Stone" bearing="south" distance="70 feet" { Secret trigger="the shortest chain pulled" tell="one wall-hung chain" knows="the priests" }
Connection HC.4 to="HC.6" type="Open"
Connection HC.6 to="HC.4" type="Open"
Connection HC.6 to="HC.7" type="Iron" { Lock key="The Serpent Ring" }
Connection HC.7 to="HC.6" type="Iron"
Connection HC.6 to="HC.8" type="Open"
Connection HC.8 to="HC.6" type="Open"
Connection HC.1 to="HB.13" type="Open" climb=60 orientation="up the cut stair"
```
