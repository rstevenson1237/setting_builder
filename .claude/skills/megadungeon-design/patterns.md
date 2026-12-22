# Patterns of a megadungeon

Moves taken from published complexes that play well, each with what it does at the table and the lines that state
it. Take the move, never the place: a map read for this file is studied for how it works and copied nowhere. Where
each was seen is at the foot.

## Ways in and down

**The grand way past.** The obvious entrance climbs or drops past whole levels and opens on none of them, so the
bold start far from the middle and the careful start near it. *(1)*
`Route A.a ends="A.a:south, C.1"` - no level between opens onto it; the write-ups there hear feet pass.

**The hidden near door.** A way in from outside that a search or a rumour finds, close to what the front door is
far from. Finding it should save a third of the walk or more. *(1, 2, 3)*
`Route A.a ends="A.14, A.a:east" door=secret`

**Two roads down.** One built and watched, one natural and wild, that cross every level or two. A party changes
road when the one it is on gets worse. *(3, 4)*
`Route A.a ends="A.6, B.1"` and `Route A.a ends="A.11, B.9" style=natural`

**The fold.** A place on one level that is reached only from the level below it. A party passes under it, learns it
is there, and climbs back up into it. *(3)*
`Route B.a ends="B.12, C.7"` - and no other way to B.12.

**The level that can be left alone.** Its way up and way down stand in one room. What it holds is a wager, not a
toll. *(3)*

## Ways round

**The ring with a guard.** The straight way is watched, and the way round it is longer, darker or wetter. *(4, 5)*
`Route A.a ends="A.4, A.9"` and `Route A.a ends="A.4, A.7, A.9" style=natural`

**The way that opens from behind.** Barred on the near side, it is a shortcut home once a party has come round to
it, and the reason the third visit is quicker than the first. *(3)*
`Route A.a ends="A.2, A.17" door=locked` - its bar is on A.17's side, said at both rooms.

**The river road.** One long fast way touches many rooms: a creek, a cleft, a rail. It is quicker than the
corridors and worse to be caught on. *(2, 5)*
`Route A.a ends="A.1, A.8, A.12, A.20" style=natural`

**Seen before reached.** A balcony, a chasm, a grating: a party sees the prize, or the thing that keeps it, several
rooms before it can get there. *(4, 5)* State it as an `Effect`, never a `Route`, which is drawn as a way to walk:
`does="A.3's balcony looks down on A.15's altar"`.

## Who holds it

**Districts.** Each holder has its own ground, its own shape of room and its own habits, and a party knows without
being told that it has crossed over. *(5)* A `Layout` or two for each, and a `Holder` line naming them.

**Few borders, all watched.** Two or three ways between districts, each a place to pay, talk, sneak or fight. *(5)*

**The holder at the door.** Whoever sits at the entrance wants something other than blood: a toll, news, a rival
hurt. The first choice is about people. *(2, 5)*

**A hand on another level.** Scouts, envoys, a hidden camp, a raiding path: each holder has business where it does
not live, so meeting it there tells a party where it does. *(3)*

## What one room does to another

**One cause, many effects.** A sluice, a wheel, a fire: working it helps in one room and harms in two. *(2)*
`Effect M from=B.6 to="A.5, B.14, C.3" does="turning the wheel lights the lamps, wakes the press and drains the pool"`

**The far clue.** What a lock asks for is told at the other end of the level, and is worth reading before its
lock is met. *(2, 3)*

**Three clues.** What a party must learn to go on is told in three rooms, in three ways. A thing it may miss needs
one.

**Too little to go round.** Something with more uses than there are pieces, each use worth having. *(2)*

**What reaches you first.** Wind, water, sound or smell from a place two levels down, before its cause is met. *(3)*

**Somebody wants it done.** A prisoner or a schemer asks for the wheel to be turned, and does not say why. *(2)*

## What goes wrong

- **The tree.** A hall with a room behind each door. Every room is a dead end and every choice is a guess.
- **The drain.** One stair between each level and the next: the whole depth hangs on the narrowest guard.
- **The sieve.** Every room opens on every other. Nothing can be held, hidden or guarded, so nothing is chosen.
- **The way past the point.** A shortcut to the prize that misses the thing guarding it. Every route to a goal may
  differ, and each still meets what the goal is about.
- **The hunt for doors.** So much sits behind unhinted secret doors that a party searches every wall. *(5)*
- **The effect told once.** A wheel's room says what it does and the far room does not, so the referee there
  never knows. *(2)*
- **The size nobody can run.** More rooms than a referee can hold in mind; divide it or cut it. *(5)*

---

Seen in: 1, a stepped temple of three levels. 2, *The Hyqueous Vaults* (2017). 3, *Dyson's Delve*. 4, a keep and
its halls on four levels, and a level of halls and caves. 5, *The Halls of Arden Vul*, its level 3.
