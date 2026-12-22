# Connections of HB The Pyramid's Halls

```kdl
Connection HB.1 to="HB.2" type="Wooden"
Connection HB.2 to="HB.1" type="Wooden"
Connection HB.2 to="HB.3" type="Wooden"
Connection HB.3 to="HB.2" type="Wooden"
Connection HB.2 to="HB.4" type="Open"
Connection HB.4 to="HB.2" type="Open"
Connection HB.3 to="HB.4" type="Wooden"
Connection HB.4 to="HB.3" type="Wooden"
Connection HB.4 to="HB.12" type="Wooden"
Connection HB.12 to="HB.4" type="Wooden"
Connection HB.4 to="HB.7" type="Wooden"
Connection HB.7 to="HB.4" type="Wooden"
Connection HB.4 to="HB.5" type="Wooden" bearing="west" distance="55 feet"
Connection HB.5 to="HB.4" type="Banded" bearing="east" distance="55 feet"
Connection HB.4 to="HB.8" type="Open" bearing="south-south-west" distance="95 feet"
Connection HB.8 to="HB.4" type="Open" bearing="north-north-east" distance="95 feet"
Connection HB.5 to="HB.6" type="Wooden"
Connection HB.6 to="HB.5" type="Wooden"
Connection HB.5 to="HB.10" type="Wooden"
Connection HB.10 to="HB.5" type="Wooden"
Connection HB.6 to="HB.10" type="Stone" { Secret trigger="the drain grate turned" tell="stains under one wall" knows="the keepers" }
Connection HB.10 to="HB.6" type="Stone" { Secret trigger="the end hook pulled" tell="stains under one wall" knows="the keepers" }
Connection HB.6 to="HB.8" type="Stone" bearing="south-south-east" distance="70 feet" { Secret trigger="the hook-ring pulled down" tell="a ring worn bright" knows="the snake people" }
Connection HB.8 to="HB.6" type="Stone" bearing="north-north-west" distance="70 feet" { Secret trigger="a serpent's head pressed" tell="a draughty empty alcove" knows="the snake people" }
Connection HB.7 to="HB.14" type="Wooden" bearing="south-south-east" distance="65 feet"
Connection HB.14 to="HB.7" type="Open" bearing="north-north-west" distance="65 feet"
Connection HB.8 to="HB.9" type="Banded" { Lock key="The Scale Seal" }
Connection HB.9 to="HB.8" type="Banded"
Connection HB.8 to="HB.13" type="Archway"
Connection HB.13 to="HB.8" type="Archway"
Connection HB.9 to="HB.11" type="Stone" { Secret trigger="a wall panel pushed" tell="an arc in coin-dust" knows="Thazsheek" }
Connection HB.11 to="HB.9" type="Stone" { Secret trigger="the chair's arm turned" tell="an arc-scraped floor" knows="Thazsheek" }
Connection HB.11 to="HB.13" type="Wooden"
Connection HB.13 to="HB.11" type="Open"
Connection HB.13 to="HB.14" type="Open"
Connection HB.14 to="HB.13" type="Open"
Connection HB.1 to="HA.10" type="Rope" climb=100 orientation="up the winch rope"
Connection HB.13 to="HC.1" type="Open" climb=-60 orientation="down the cut stair"
```
