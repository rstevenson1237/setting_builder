# Design of HC The God's Sanctum

The sanctum in two blocks. The built sanctum lies south: the stair foot, the sacrifice hall, the altar gallery and the priests' cell. The god's cavern lies north, reached by the bone passage from the hall and by a secret way from the gallery to the offering pit, with the emperor's bier behind its gate.

```kdl
Design HC.a xyz="0,0,0" outline="poly -70,0 20,0 20,-20 70,-20 70,-80 -70,-80" fill="50%" pack=centre runs=none course=straight height=30 who="Tuuzesh, Snake Man" locations="HC.1, HC.2, HC.3, HC.5" seed=56 approved="2026-12-22"
Room HC.1 width=20 length=20
Room HC.2 width=60 length=40
Room HC.3 width=30 length=30
Room HC.5 width=20 length=20
Route HC.a ends="HC.1, HC.2" kind=door door=arch
Route HC.a ends="HC.2, HC.3" kind=door door=arch
Route HC.a ends="HC.2, HC.5" kind=door door=arch
Design HC.b xyz="0,0,0" outline="poly -70,80 70,80 70,-20 20,-20 20,0 -70,0" fill="55%" pack=edges runs=short course=winding style=natural height=30 who="Tuuzesh" locations="HC.4, HC.6, HC.7, HC.8" seed=3 approved="2026-12-22"
Room HC.4 width=10 length=40 shape=hall
Room HC.6 width=70 length=50 shape=cave
Room HC.7 width=30 length=30 shape=round
Room HC.8 width=30 length=30 shape=round
Route HC.b ends="HC.4, HC.6" door=none
Route HC.b ends="HC.6, HC.7" door=locked
Route HC.b ends="HC.6, HC.8" door=none
Route HC.a ends="HC.2, HC.4" door=none at="-45,0"
Route HC.a ends="HC.3, HC.8" door=secret at="35,-20"
Route HC.a ends="HC.1, HB.13" stair=up
Place HC.1 xyz="20,-30" outline="rect 20 20" shape=rect
Place HC.2 xyz="-20,-30" outline="rect 60 40" shape=rect
Place HC.3 xyz="25,-65" outline="rect 30 30" shape=rect
Place HC.5 xyz="-10,-60" outline="rect 20 20" shape=rect
Link HC.1 to="HC.2" kind=door
Link HC.2 to="HC.3" kind=passage
Link HC.2 to="HC.5" kind=door
Link HC.2 to="HC.4" kind=passage
Link HC.3 to="HC.8" kind=passage
Place HC.4 xyz="-65,20" outline="rect 10 40" shape=hall
Place HC.6 xyz="-25,55" outline="rect 70 50" shape=cave
Place HC.7 xyz="-15,15" outline="rect 30 30" shape=round
Place HC.8 xyz="35,5" outline="rect 30 30" shape=round
Link HC.4 to="HC.6" kind=passage
Link HC.6 to="HC.7" kind=passage
Link HC.6 to="HC.8" kind=passage
Link HC.4 to="HC.2" kind=passage
Link HC.8 to="HC.3" kind=passage
```
