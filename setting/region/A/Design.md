# Design of A Puluni

Three stockaded villages behind the great wall. Puluni, the largest, stands at the lagoon's head: the landing and the market are on the water side,
where the market sees every boat, and the chiefs' house, the watch house and the ancestor house stand together above them, on the way to the land gate.
Naloni, the canoe-makers' and guides' village, stands two miles south along the lagoon, its yard on the shore and the guides' hall inside the stockade,
looking down on it. Tiwani, the fishers' village, stands on the east coast round the fish stores.

```kdl
Design A.a locations="A.10, A.2, A.4, A.5, A.9, A.11, A.12" slot="lagoon.head" xyz="-1943,-208" outline="poly -350,-240 -350,240 290,240 290,-240" seed=23 score="100" approved="2026-12-23"
Layout A.a id=landing pattern=waterfront locations="A.2, A.5, A.4" facing=west from=west homes=6
Layout A.a id=chiefs pattern=compound locations="A.10, A.11, A.9" from=landing to=east
Layout A.a id=homes pattern=homes from=landing homes=10
Fill A.a locations="A.2" width=40 length=80 xyz="-325,0"
Fill A.a locations="A.5" width=70 length=50
Fill A.a locations="A.4" width=40 length=30
Fill A.a locations="A.12" width=15 length=15 xyz="-47,47"
Plot A.a kind=lake outline="poly -700,-600 -380,-600 -390,-210 -365,60 -385,230 -370,600 -700,600"
Plot A.a kind=beach outline="poly -380,-600 -390,-210 -365,60 -385,230 -370,600 -290,600 -280,230 -270,60 -285,-210 -300,-600"
Plot A.a kind=garden outline="rect 200 50" xyz="60,290"
Plot A.a kind=garden outline="rect 160 50" xyz="120,-290"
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
Place A.10 xyz="0,0" outline="rect 50 40" shape=rect
Place A.2 xyz="-325,0" outline="rect 40 80" shape=rect
Place A.4 xyz="-228,27" outline="rect 40 30" shape=rect angle=353
Place A.5 xyz="-225,-42" outline="rect 70 50" shape=rect
Place A.9 xyz="-83,-29" outline="rect 30 20" shape=rect angle=30
Place A.11 xyz="0,-90" outline="rect 40 30" shape=rect angle=37
Place A.12 xyz="-47,47" outline="rect 15 15" shape=rect
```
