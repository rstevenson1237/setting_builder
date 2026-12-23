# Workshop row

Trades side by side along one side of a lane, their yards open to it and homes across the way. One walk settles what a party
buys, hires and mends, and each trade hears what is said to the next.

```kdl
Location P.1 type=Merchant
Location P.2 type=Merchant
Location P.3 type=Merchant
Location P.4 type=Merchant
Design P.a locations="P.1, P.2, P.3, P.4"
Fill P.a locations="P.1" width=60 length=40
Fill P.a locations="P.2, P.3, P.4" width=40 length=25
Street P.a id=main past="P.1:left, P.2:left, P.3:left, P.4:left" kind=lane
Watch P.a from="P.1" to="P.2"
Fabric P.a kind=cottage count=3 street=main
```
