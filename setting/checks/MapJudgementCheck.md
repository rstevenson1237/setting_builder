# Map Judgement Check - 2026-12-29

Confirmed on every item: AA.a, BA.b, BA.c, BA.d

## Country, and regions A, B and C
- One place: the Price Hole (B.2) is marked 2.25 miles from the Broken Castle and the Low Door (B.3) 3.5 miles, but B.2's steps reach BA.4 in 100 feet and B.3's cleft drops 60 feet into BA.12. Source: `setting/maps/Country.board`.
- What a party walks on is drawn: the king's road from Passfoot to the west ford (A.1) is not drawn, and the pass road (B.1) stops at the castle, 2 miles short of the desert. Source: `setting/maps/Country.board`.
- Labels and marks read: at 1600 pixels the scale bar of regions A, B and C is 80 pixels long and says 5 miles, where a 5-mile hex is 123 to 145. It is right at the site's size. Source: tool, OSR VTT's `src/map/page.ts`, which cuts the bar to its frame and keeps the words.

## Block AB.a
- Labels and marks read: the label AB.8 lies under the words Hammer Path. Source: the map's design.

## Block BA.a
- It is what its seed says: the split across the chapel floor (BA.2), which parts the door from the lectern, is drawn as one shaft. Source: the map's design.

## Open Items
- Move B.2 and B.3 beside BA - `setting/maps/Country.board`
- Draw the king's road and the whole pass road - `setting/maps/Country.board`
- Move the label AB.8 clear of Hammer Path - AB.a
- Draw the split from wall to wall - BA.a
- Shorten the scale bar's words with the bar - OSR VTT
