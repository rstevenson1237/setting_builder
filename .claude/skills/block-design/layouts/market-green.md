# Market green

Open ground where goods change hands, an inn at one side and the house that rules at the other. A party finds its bed, its
bargains and its hearing without asking the way, and whoever rules sees who buys from whom.

```kdl
Location P.1 type=Market
Location P.2 type=Inn
Location P.3 type=Authority
Design P.a locations="P.3, P.1, P.2"
Fill P.a locations="P.1" width=70 length=50
Fill P.a locations="P.2" width=40 length=30
Fill P.a locations="P.3" width=50 length=40
Tie P.a from="P.3" to="P.1" distance="35 yards"
Tie P.a from="P.1" to="P.2" distance="30 yards"
Street P.a id=main past="P.1, P.2, P.3"
Watch P.a from="P.3" to="P.1"
Watch P.a from="P.2" to="P.1"
Fabric P.a kind=cottage count=4 street=main
```
