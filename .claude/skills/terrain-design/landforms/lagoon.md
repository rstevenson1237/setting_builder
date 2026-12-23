# Lagoon

Shallow water shut in by two spits, one passage between them and a beach at its head. Canoes cross it and ships cannot; the shore round it is
all in one another's sight.

```kdl
Landform P.lagoon on=coast
Piece P.lagoon ground=water outline="poly -2.6,1.8 2.6,1.8 2.6,-0.4 1.8,-1.5 -1.8,-1.5 -2.6,-0.4"
Piece P.lagoon ground=sand height="0-20 feet" outline="poly -2.9,0.2 -0.5,0.5 -0.6,1.4 -2.9,1.1"
Piece P.lagoon ground=sand height="0-20 feet" outline="poly 2.9,0.2 0.5,0.5 0.6,1.4 2.9,1.1"
Piece P.lagoon ground=sand height="0-50 feet" over=land outline="poly -2.2,-1.4 2.2,-1.4 1.8,-1.8 -1.8,-1.8"
Slot P.lagoon id=passage at="0,1" ground=water takes="a watch boat, a pilot, a ship's anchorage"
Slot P.lagoon id=water at="0,-0.5" ground=water takes="canoes, stilt houses"
Slot P.lagoon id=head at="0,-2" takes="a village, a landing"
Slot P.lagoon id=left-shore at="-3.1,-0.8" takes="a village, a yard"
Slot P.lagoon id=right-shore at="3.1,-0.8" takes="a village, a yard"
Slot P.lagoon id=spit at="-1.7,0.8" ground=sand takes="a beacon, graves, nets"
```
