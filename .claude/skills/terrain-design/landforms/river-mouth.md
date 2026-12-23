# River mouth

A river widening into the sea between two flat banks. Boats, fresh water and a crossing meet here, so people do
too: each bank is a place, and the river between is the reason for both.

```kdl
Landform P.mouth on=coast
Piece P.mouth ground=grass height="100-200 feet" over=land outline="poly -2.5,2 2.5,2 2.2,-2.4 -2.2,-2.4"
Piece P.mouth ground=water outline="poly -0.9,1.5 0.9,1.5 0.4,-0.8 0.3,-1.5 -0.3,-1.5 -0.4,-0.8"
Slot P.mouth id=water at="0,-0.9" ground=water takes="the river's end, boats"
Slot P.mouth id=left-bank at="-1.4,-1.1" ground=grass takes="a village, a market, a fort"
Slot P.mouth id=right-bank at="1.4,-1.1" ground=grass takes="a village, a market, a fort"
Slot P.mouth id=head at="0,-1.7" takes="a village on each bank, a quay"
Slot P.mouth id=ford at="0,-2.2" ground=grass takes="a ford, a bridge, a ferry"
```
