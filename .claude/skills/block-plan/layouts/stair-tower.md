# Stair tower

An eight-sided chamber round a stair, a lobby before it and a watch room beside. Small, plain to find again,
and worth holding: whoever has the tower decides who changes level.

```kdl
Design P.a locations="P.1, P.2, P.3" outline="rect 100 100" fill="20-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=40 length=40 shape=octagon xyz="-10,10"
Room P.2 layout=whole width=40 length=20 xyz="-10,-20"
Room P.3 layout=whole width=20 length=60 xyz="20,0"
Route P.a ends="P.1, P.2" kind=door door=arch
Route P.a ends="P.2, P.3" kind=door
Route P.a ends="P.1, P.3" kind=door door=secret
Route P.a ends="P.2:south, P.a:south" door=none
Route P.a ends="P.3:east, P.a:east" door=none
Route P.a ends="P.2:west, P.a:west" door=none
```
