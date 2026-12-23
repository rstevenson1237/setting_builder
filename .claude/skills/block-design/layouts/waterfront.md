# Waterfront

A landing below the wall, a boat place over it, and a store or yard behind, on a street up from the water. Every stranger by water
is seen before they step ashore, and what they need for the next leg stands beside the way in. Trouble by boat lands here first.

```kdl
Location P.1 type=Gate
Location P.2 type=Merchant
Location P.3 type=Merchant
Design P.a locations="P.2, P.1, P.3"
Fill P.a locations="P.1" width=70 length=30 outside=yes
Fill P.a locations="P.2" width=50 length=25
Fill P.a locations="P.3" width=40 length=25
Tie P.a from="P.2" to="P.1" distance="40 yards"
Street P.a id=main past="P.2, P.3" from=north
Watch P.a from="P.2" to="P.1"
Fabric P.a kind=cottage count=4 street=main
```
