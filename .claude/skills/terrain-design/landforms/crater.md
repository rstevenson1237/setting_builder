# Crater

A broken ring of high ground round a sunken floor. The rim is seen from everywhere and sees everywhere; the floor
sees nothing out, and a breach is the one easy way in.

```kdl
Landform P.crater on=inland
Piece P.crater height="900-1400 feet" outline="circle 2.3"
Piece P.crater ground=grass height="450-600 feet" outline="poly -0.9,-0.7 0,-1 0.9,-0.7 1,0.3 0.5,1 0.4,2.4 -0.4,2.4 -0.5,1 -1,0.3"
Slot P.crater id=rim at="1.6,-0.4" takes="a watch, nests, a shrine"
Slot P.crater id=far-rim at="-1.6,-0.6" takes="a watch, nests, a shrine"
Slot P.crater id=floor at="0,-0.1" ground=grass takes="a lair, a spring, ruins out of sight"
Slot P.crater id=breach at="0,2" ground=grass takes="a gate, a camp, the way in"
```
