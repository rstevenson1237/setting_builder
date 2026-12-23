# Interlocking blocks

Five blocks on two levels, 106 rooms. Three lock together above, two below, each with its own holder, density and
passages; five ways cross a shared border and three are stairs. Built halls and a warren of caves meet along
one stepped edge.

```kdl
Design N.a xyz="0,0,0" outline="poly -300,210 -40,210 -40,60 60,60 60,-60 -120,-60 -120,-210 -300,-210" fill="25-45%" corridors=some who="Pulunita" locations="N.1, N.2, N.3, N.4, N.5, N.6, N.7, N.8, N.9, N.10, N.11, N.12, N.13, N.14, N.15, N.16, N.17, N.18, N.19, N.20, N.21, N.22, N.23"
Layout N.a id=gate pattern=gatehouse locations="N.1, N.2, N.3, N.4, N.5, N.6, N.7" turn=90
Layout N.a id=great pattern=great-room locations="N.8, N.9, N.10, N.11, N.12, N.13"
Layout N.a id=service pattern=service-hall locations="N.14, N.15, N.16, N.17, N.18, N.19, N.20, N.21, N.22"
Room N.23 width=30 length=30

Design N.b xyz="0,0,0" outline="poly -40,210 300,210 300,-20 180,-20 180,100 60,100 60,60 -40,60" fill="25-45%" corridors=few who="Snake People" locations="N.24, N.25, N.26, N.27, N.28, N.29, N.30, N.31, N.32, N.33, N.34, N.35, N.36, N.37, N.38, N.39, N.40, N.41, N.42"
Layout N.b id=chapel pattern=chapel-hall locations="N.24, N.25, N.26, N.27, N.28, N.29, N.30, N.31"
Layout N.b id=tower pattern=stair-tower locations="N.32, N.33, N.34"
Layout N.b id=cells pattern=cell-block locations="N.35, N.36, N.37, N.38, N.39, N.40, N.41, N.42"

Design N.c xyz="0,0,0" outline="poly 60,100 180,100 180,-20 300,-20 300,-210 -120,-210 -120,-60 60,-60" fill="15-35%" corridors=many style=natural who="Snake People" locations="N.43, N.44, N.45, N.46, N.47, N.48, N.49, N.50, N.51, N.52, N.53, N.54, N.55, N.56, N.57, N.58"
Layout N.c id=cross pattern=crossroads locations="N.43, N.44, N.45, N.46, N.47, N.48, N.49, N.50, N.51"
Layout N.c id=caves pattern=caves locations="N.52, N.53, N.54, N.55"
Room N.56 width=30 length=30 shape=organic
Room N.57 width=30 length=30 shape=organic
Room N.58 width=40 length=20 shape=cave

Design N.d xyz="0,0,-40" outline="poly -300,210 40,210 40,30 -60,30 -60,-90 40,-90 40,-210 -300,-210" fill="25-45%" corridors=some locations="N.59, N.60, N.61, N.62, N.63, N.64, N.65, N.66, N.67, N.68, N.69, N.70, N.71, N.72, N.73, N.74, N.75, N.76, N.77, N.78, N.79, N.80, N.81, N.82, N.83, N.84"
Layout N.d id=rings pattern=rings locations="N.59, N.60, N.61, N.62, N.63, N.64, N.65, N.66, N.67, N.68, N.69, N.70, N.71, N.72, N.73, N.74, N.75"
Layout N.d id=suites pattern=suites locations="N.76, N.77, N.78, N.79, N.80, N.81"
Layout N.d id=tower pattern=stair-tower locations="N.82, N.83, N.84"

Design N.e xyz="0,0,-40" outline="poly 40,210 300,210 300,-210 40,-210 40,-90 -60,-90 -60,30 40,30" fill="25-45%" corridors=some locations="N.85, N.86, N.87, N.88, N.89, N.90, N.91, N.92, N.93, N.94, N.95, N.96, N.97, N.98, N.99, N.100, N.101, N.102, N.103, N.104, N.105, N.106"
Layout N.e id=cloister pattern=cloister locations="N.85, N.86, N.87, N.88, N.89, N.90, N.91, N.92, N.93"
Layout N.e id=chapels pattern=chapels locations="N.94, N.95, N.96, N.97, N.98, N.99, N.100, N.101, N.102"
Layout N.e id=tower pattern=stair-tower locations="N.103, N.104, N.105"
Room N.106 width=40 length=30

Route N.a ends="N.1:south, N.a:south" door=none
Route N.c ends="cross, N.c:east"
Route N.a ends="N.a, N.b"
Route N.a ends="N.a, N.c"
Route N.b ends="N.b, N.c" door=secret
Route N.a ends="N.a, N.d"
Route N.b ends="N.b, N.e"
Route N.c ends="N.c, N.d"
Route N.d ends="N.d, N.e"
Route N.d ends="N.d, N.e" door=locked
```
