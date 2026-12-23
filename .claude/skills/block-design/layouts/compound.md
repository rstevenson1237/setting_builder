# Compound

The house that rules, its guard beside its door and its shrine close by, with no home between. Power, arms and the dead are
seen together, and nobody reaches one unseen by the others.

```kdl
Location P.1 type=Authority
Location P.2 type=Authority
Location P.3 type=Temple
Design P.a locations="P.1, P.2, P.3"
Fill P.a locations="P.1" width=50 length=40
Fill P.a locations="P.2" width=40 length=30
Fill P.a locations="P.3" width=30 length=20
Tie P.a from="P.1" to="P.2" distance="30 yards"
Tie P.a from="P.1" to="P.3" distance="30 yards"
Street P.a id=main past="P.3, P.1, P.2"
Watch P.a from="P.2" to="P.1"
Watch P.a from="P.1" to="P.3"
```
