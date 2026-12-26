# Design of A Puluni

Three stockaded villages behind the great wall. Puluni, the largest, stands at the lagoon's head: the landing and the market are on the water side,
where the market sees every boat, and the chiefs' house, the watch house and the ancestor house stand together above them, on the way to the land gate.
Naloni, the canoe-makers' and guides' village, stands two miles south along the lagoon, its yard on the shore and the guides' hall inside the stockade,
looking down on it. Tiwani, the fishers' village, stands on the east coast round the fish stores.

```kdl
Design A.b locations="A.7, A.6" xyz="-12888,-26136" outline="poly -230,-200 -230,80 -120,80 -60,200 230,200 230,-200" seed=11 score="100" approved="2026-12-23"
Layout A.b id=hall pattern=homes locations="A.7" from=south to=north homes=8
Fill A.b locations="A.7" width=40 length=25
Fill A.b locations="A.6" width=60 length=40 xyz="-185,40" outside=yes
Watch A.b from="A.7" to="A.6"
Plot A.b kind=lake outline="poly -600,-600 -350,-600 -300,-280 -260,-20 -205,130 -110,280 100,600 -600,600"
Plot A.b kind=beach outline="poly -350,-600 -300,-280 -260,-20 -205,130 -110,280 100,600 190,600 -30,280 -110,130 -150,0 -210,-280 -260,-600"
Plot A.b kind=garden outline="rect 60 160" xyz="130,-30"
Design A.c locations="A.8" xyz="17149,-21648" outline="poly -170,-140 -170,140 150,140 165,0 150,-140" seed=2 score="100" approved="2026-12-23"
Layout A.c id=stores pattern=homes locations="A.8" from=east to=west homes=9
Fill A.c locations="A.8" width=40 length=30
Plot A.c kind=sea outline="poly 150,-600 160,-200 175,-60 180,60 160,200 150,600 600,600 600,-600"
Plot A.c kind=beach outline="poly 150,-600 160,-200 175,-60 180,60 160,200 150,600 100,600 120,200 135,60 130,-60 115,-200 100,-600"
Plot A.c kind=yard outline="rect 25 70" xyz="140,90"
Place A.7 xyz="0,0" outline="rect 40 25" shape=rect
Place A.6 xyz="-185,40" outline="rect 60 40" shape=rect
Place A.8 xyz="0,0" outline="rect 40 30" shape=rect
```
