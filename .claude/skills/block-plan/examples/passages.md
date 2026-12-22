# One set of rooms, four ways

A cell block, a great room and three loose rooms, planned four times: packed wall to wall, strung along winding passages,
a mix of the two, and in a block of no stated shape, which takes the ground it needs.

```kdl
Design N.a xyz="0,0,0" outline="poly -150,130 150,130 150,-130 20,-130 20,-20 -150,-20" fill="50%" pack=centre corridors=some runs=none locations="N.1, N.2, N.3, N.4, N.5, N.6, N.7, N.8, N.9, N.10, N.11, N.12, N.13, N.14"
Layout N.a id=cells1 pattern=cell-block locations="N.1, N.2, N.3, N.4, N.5, N.6"
Layout N.a id=hall1 pattern=great-room locations="N.7, N.8, N.9, N.10, N.11"
Room N.12 width=30 length=30 shape=round
Room N.13 width=30 length=20
Room N.14

Design N.b xyz="320,0,0" outline="poly -150,130 150,130 150,-130 20,-130 20,-20 -150,-20" fill="40%" pack=edges corridors=some runs=long course=winding locations="N.15, N.16, N.17, N.18, N.19, N.20, N.21, N.22, N.23, N.24, N.25, N.26, N.27, N.28"
Layout N.b id=cells2 pattern=cell-block locations="N.15, N.16, N.17, N.18, N.19, N.20"
Layout N.b id=hall2 pattern=great-room locations="N.21, N.22, N.23, N.24, N.25"
Room N.26 width=30 length=30 shape=round
Room N.27 width=30 length=20
Room N.28

Design N.c xyz="640,0,0" outline="poly -150,130 150,130 150,-130 20,-130 20,-20 -150,-20" fill="40%" pack=even corridors=some runs=mixed course=straight locations="N.29, N.30, N.31, N.32, N.33, N.34, N.35, N.36, N.37, N.38, N.39, N.40, N.41, N.42"
Layout N.c id=cells3 pattern=cell-block locations="N.29, N.30, N.31, N.32, N.33, N.34"
Layout N.c id=hall3 pattern=great-room locations="N.35, N.36, N.37, N.38, N.39"
Room N.40 width=30 length=30 shape=round
Room N.41 width=30 length=20
Room N.42

Design N.d corridors=some runs=short locations="N.43, N.44, N.45, N.46, N.47, N.48, N.49, N.50, N.51, N.52, N.53, N.54, N.55, N.56"
Layout N.d id=cells4 pattern=cell-block locations="N.43, N.44, N.45, N.46, N.47, N.48"
Layout N.d id=hall4 pattern=great-room locations="N.49, N.50, N.51, N.52, N.53"
Room N.54 width=30 length=30 shape=round
Room N.55 width=30 length=20
Room N.56
```
