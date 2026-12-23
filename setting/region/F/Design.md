# Design of F Lemuni

Two stockaded villages of stilt-houses facing each other across a river's mouth. The council house and the market stand on the west bank, where the
landing, the headland track and the river trail all come in under the eyes of one or the other; the boat shed and the net-makers stand on the
east bank, a bridge away. The hunters' camp is on a bluff up the river, outside both stockades, over the trail to the hills.

```kdl
Design F.a locations="F.9, F.1, F.2, F.3, F.4, F.5, F.7, F.10" slot="mouth.head" xyz="-250,1700" outline="poly -200,245 150,245 160,40 150,-190 190,-330 150,-430 0,-430 0,-190 -200,-190" seed=1 score="100" approved="2026-12-23"
Layout F.a id=quay pattern=market-green locations="F.5, F.4, F.9" from=north to="F.1" homes=7
Layout F.a id=track pattern=homes from=quay to="F.2" homes=5
Street F.a id=crossing kind=lane from=quay to="F.b"
Fabric F.a kind=cottage count=2 street=crossing
Fill F.a locations="F.9" width=40 length=40 shape=round
Fill F.a locations="F.5" width=60 length=40
Fill F.a locations="F.4" width=40 length=25
Fill F.a locations="F.1" width=25 length=25 facing=south
Fill F.a locations="F.2" width=25 length=25 facing=west
Fill F.a locations="F.3" width=70 length=30 xyz="-10,228" outside=yes
Fill F.a locations="F.7" width=50 length=40 xyz="100,-370" outside=yes
Fill F.a locations="F.10" width=15 length=15 xyz="-47,-47"
Watch F.a from="F.5" to="F.3"
Plot F.a kind=river line="215,700 215,180 230,60 215,-60 235,-180 290,-290 310,-460 300,-700" width=70
Plot F.a kind=sea outline="poly -700,700 -700,250 -300,255 -150,265 0,250 150,260 215,275 290,258 420,265 640,252 900,250 900,700"
Plot F.a kind=beach outline="poly -700,250 -300,255 -150,265 0,250 150,260 180,270 180,225 0,212 -150,225 -300,215 -700,210"
Plot F.a kind=beach outline="poly 250,265 290,258 420,265 640,252 900,250 900,210 640,212 420,225 250,220"
Plot F.a kind=scrub outline="poly 40,-300 130,-285 200,-320 235,-380 190,-440 80,-445 35,-390"
Plot F.a kind=garden outline="rect 170 35" xyz="-120,-250"
Plot F.a kind=garden outline="rect 170 35" xyz="-120,-300"
Plot F.a kind=garden outline="rect 170 35" xyz="-120,-350"
Design F.b locations="F.8, F.6" slot="mouth.head" xyz="180,1720" outline="poly -120,170 150,170 160,-150 -110,-150 -120,0" seed=19 score="100" approved="2026-12-23"
Layout F.b id=yards pattern=workshop-row locations="F.8, F.6" from=north to="F.a" homes=7
Fill F.b locations="F.8" width=50 length=25
Fill F.b locations="F.6" width=40 length=25
Plot F.b kind=garden outline="rect 140 35" xyz="60,-200"
Place F.9 xyz="0,0" outline="circle 20" shape=round
Place F.1 xyz="24,-188" outline="rect 25 25" shape=rect
Place F.2 xyz="-102,-55" outline="rect 25 25" shape=rect
Place F.3 xyz="-10,228" outline="rect 70 30" shape=rect
Place F.4 xyz="63,-5" outline="rect 40 25" shape=rect angle=87
Place F.5 xyz="58,84" outline="rect 60 40" shape=rect
Place F.7 xyz="100,-370" outline="rect 50 40" shape=rect
Place F.10 xyz="-47,-47" outline="rect 15 15" shape=rect
Place F.8 xyz="0,0" outline="rect 50 25" shape=rect
Place F.6 xyz="54,30" outline="rect 40 25" shape=rect angle=49
```
