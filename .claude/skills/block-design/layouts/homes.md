# Homes

A lane of houses with one door a party has reason to knock at, or none. It is where the people met elsewhere sleep, who a raid
hurts, and where someone hides among neighbours who all know it.

```kdl
Location P.1 type=Temple
Design P.a locations="P.1"
Fill P.a locations="P.1" width=30 length=20
Street P.a id=main past="P.1" kind=lane
Fabric P.a kind=cottage count=8 street=main
```
