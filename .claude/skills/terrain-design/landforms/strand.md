# Strand and point

Open beach under low dunes, broken by one rocky point. The beach is the easy way along the coast, in sight the
whole length; the point makes a party choose the water's edge or the climb round.

```kdl
Landform P.strand on=coast
Piece P.strand ground=sand height="0-50 feet" over=land outline="poly -4,3 4,3 4,-1.1 -4,-1.1"
Piece P.strand ground=scrub height="200-300 feet" outline="poly -3.1,-0.9 -2.9,0.9 -2.2,1.2 -1.7,0.7 -1.5,-0.9"
Slot P.strand id=point at="-2.3,0.7" ground=scrub takes="an arch, a beacon, a lookout"
Slot P.strand id=camp at="1,-0.6" ground=sand takes="a camp, a village, huts"
Slot P.strand id=landing at="3,-0.5" ground=sand takes="a boat's landing, a beached wreck"
```
