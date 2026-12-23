# Gate yard

A gate, the house that watches it, and a bed for whoever is let in, before the street goes on to anything worth having. A stranger is
stopped, looked over and talked about here; an attack by land is met here.

```kdl
Location P.1 type=Gate
Location P.2 type=Authority
Location P.3 type=Inn
Design P.a locations="P.2, P.1, P.3"
Fill P.a locations="P.1" width=25 length=25 facing=north
Fill P.a locations="P.2" width=40 length=30
Fill P.a locations="P.3" width=40 length=25
Street P.a id=main past="P.2, P.3" from="P.1"
Watch P.a from="P.2" to="P.1"
Fabric P.a kind=cottage count=3 street=main
```
