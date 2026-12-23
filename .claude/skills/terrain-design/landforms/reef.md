# Reef with a gap

A shelf of rock and a sandbar awash a mile or two off the shore, quiet water behind them and one gap through. A boat takes the gap, or a
pilot, or is holed; what is wrecked on them is reached only from the water.

```kdl
Landform P.reef on=coast
Piece P.reef ground=water over=water outline="poly -4.5,4 4.5,4 4.5,-1 -4.5,-1"
Piece P.reef ground=rock height="0-20 feet" outline="poly -4.1,2.3 -3,2.6 -1.6,2.5 -0.8,2.3 -0.9,2.9 -2,3.1 -3.2,3.2 -4.2,2.9"
Piece P.reef ground=sand height="0-20 feet" outline="poly 0.8,2.3 1.8,2.5 3,2.4 4.1,2.1 4.2,2.7 3,3 1.8,3.1 0.9,2.9"
Slot P.reef id=gap at="0,2.6" ground=water takes="a wreck, a sea lair's door, a guard"
Slot P.reef id=left-bar at="-2.3,2.8" ground=rock takes="a wreck, a marker, a lair"
Slot P.reef id=right-bar at="2.4,2.75" ground=sand takes="a wreck, a marker, a lair"
Slot P.reef id=lagoon at="-1.5,1.6" ground=water takes="divers, a sunk hull, a boat"
```
