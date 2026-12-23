# Ridge and pass

A wall of high ground with one saddle through it. Everyone who will not climb uses the pass, so it is watched; the
tops at either side see both countries.

```kdl
Landform P.ridge on=border
Piece P.ridge height="1200-1900 feet" outline="poly -4,-0.6 -3,-0.9 -1.2,-0.9 -0.5,-0.3 -0.5,0.3 -1.2,0.9 -3,0.9 -4,0.6"
Piece P.ridge height="1200-1900 feet" outline="poly 4,-0.6 3,-0.9 1.2,-0.9 0.5,-0.3 0.5,0.3 1.2,0.9 3,0.9 4,0.6"
Slot P.ridge id=pass at="0,0" takes="a watch, a toll, posts, a fight"
Slot P.ridge id=left-top at="-2,0" takes="a lookout, caves, a beacon"
Slot P.ridge id=right-top at="2,0" takes="a lookout, caves, a beacon"
Slot P.ridge id=foot at="0,-1.8" takes="a trail head, a camp, a spring"
```
