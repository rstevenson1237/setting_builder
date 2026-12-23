# Sea cliffs

High ground broken off at the sea. The top is a fast road with a view; the ledges and the caves at the foot are
reached from it by rope or path, or from a boat.

```kdl
Landform P.cliffs on=coast
Piece P.cliffs ground=scrub height="400-700 feet" over=land outline="poly -3.5,3 3.5,3 3.5,-1.5 -3.5,-1.5"
Piece P.cliffs ground=scrub height="400-700 feet" outline="poly -2.3,-1.2 -2,0.3 -0.6,1.1 0.6,1.1 2,0.3 2.3,-1.2"
Slot P.cliffs id=point at="0,0.6" ground=scrub takes="a shrine, a cairn, a lookout"
Slot P.cliffs id=top at="0,-0.8" ground=scrub takes="a road, a camp, a watch"
Slot P.cliffs id=ledge at="1.6,0" ground=scrub takes="nests, a hermit, a path down"
Slot P.cliffs id=cave at="-1.6,0" ground=scrub takes="a cave mouth in the face, a sea stair"
```
