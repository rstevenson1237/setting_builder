# Cell block

Locked cells down both sides of a passage, with a guard room across its end. Each is a small choice: who is
in it, what they heard, whether to let them out. Some cells have been joined by those who had
the time.

```kdl
Design P.a locations="P.1, P.2, P.3, P.4, P.5, P.6, P.7, P.8" outline="rect 110 160" fill="20-70%"
Layout P.a id=whole links=none xyz="0,0"
Room P.1 layout=whole width=10 length=90 shape=hall xyz="0,15"
Room P.2 layout=whole width=50 length=30 xyz="0,-45"
Room P.3 layout=whole width=30 length=30 xyz="-20,45"
Room P.4 layout=whole width=30 length=30 xyz="-20,15"
Room P.5 layout=whole width=30 length=30 xyz="-20,-15"
Room P.6 layout=whole width=30 length=30 xyz="20,45"
Room P.7 layout=whole width=30 length=30 xyz="20,15"
Room P.8 layout=whole width=30 length=30 xyz="20,-15"
Route P.a ends="P.1, P.2" kind=door door=locked
Route P.a ends="P.1, P.3" kind=door door=locked
Route P.a ends="P.1, P.4" kind=door door=locked
Route P.a ends="P.1, P.5" kind=door door=locked
Route P.a ends="P.1, P.6" kind=door door=locked
Route P.a ends="P.1, P.7" kind=door door=locked
Route P.a ends="P.1, P.8" kind=door door=locked
Route P.a ends="P.4, P.5" kind=door door=secret
Route P.a ends="P.7, P.8" kind=door door=secret
Route P.a ends="P.2:south, P.a:south" door=none
Route P.a ends="P.2:east, P.a:east" door=none
```
