# Channels and hummocks

Black water in two branches from one mouth, dry hummocks between and beside them. A boat goes anywhere the channel does;
on foot each hummock is an island, and the next is only guessed at.

```kdl
Landform P.swamp on=inland
Piece P.swamp ground=marsh height="0-100 feet" outline="poly -3.2,-3 3.2,-3 3.4,0 2.6,3 -2.6,3 -3.4,0"
Piece P.swamp ground=scrub height="200-300 feet" outline="circle 0.9" at="0,-1.7"
Piece P.swamp ground=scrub height="200-300 feet" outline="circle 0.9" at="2.4,-0.6"
Piece P.swamp ground=scrub height="200-300 feet" outline="circle 0.9" at="-2.4,-0.4"
Slot P.swamp id=mouth at="0,2.6" ground=marsh takes="the way in by boat, a watch"
Slot P.swamp id=fork at="0,0.6" ground=marsh takes="a choice of channels, a weir"
Slot P.swamp id=hummock at="0,-1.7" ground=scrub takes="a stockade, a shrine"
Slot P.swamp id=right-hummock at="2.4,-0.6" ground=scrub takes="a lair, a camp, pens"
Slot P.swamp id=left-hummock at="-2.4,-0.4" ground=scrub takes="a lair, a camp, pens"
Slot P.swamp id=right-channel at="1.5,-2.4" ground=marsh takes="a pool, a nest, a channel's end"
Slot P.swamp id=left-channel at="-1.6,-2.3" ground=marsh takes="a drowned grove, a channel's end"
```
