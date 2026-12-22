---
name: megadungeon-design
description: Design a complex of several DANGEROUS levels as one place before any level is laid out - who holds it, how its levels join, the ways round, what one room does to another, and what a party returns for - as a short text sketch measured by tools/complex.py. Use when a brief asks for a megadungeon, a many-levelled ruin or two or more DANGEROUS regions of one letter; when a level plays as a line of rooms; or when judging a design before it is solved. Each level's own plan is the block-plan skill's.
---

# Designing a megadungeon

A good complex is one place with many ways through it. This skill decides those ways, in text, before
`Locations.md` fixes a level's rooms (step 3d) or a plan its shape (step 3e). The sketch is written in the
`block-plan` skill's own lines, without sizes, so an approved sketch becomes each level's plan by adding them.

`patterns.md` holds the moves to build with, each with what it does at the table and the lines that state it.
`example.md` is one small complex taken from its first draft to its last. Read both before the first sketch.

## Order

1. **Concept.** From `GENRE.md`, `BRIEF.md` and the region's outline, one sentence each: what the place was built
   for; what happened to it; who holds it now and what each wants from the others; what a party comes for, and
   why it comes back. Ask the user only what these leave open, three questions at most.
2. **Levels.** For each: what it was for, who holds it, its one shape (an axis, a ring, a warren, a cave round a
   lake) unlike its neighbours', and the thing seen or heard early that a party reaches late. A level is 50 to 100
   rooms at most; past about 40, divide it into districts, each a `Layout` or several with its own holder.
3. **Ways.** Every entrance, and every way between levels, before any room. Start from two routes down that differ
   in kind - watched stairs, a flooded cave - and cross them where a party would want to change its mind.
4. **Rooms.** What each does for the level: guards a border, offers a choice, warns, pays, rests, or changes
   something elsewhere. Cut or merge one that does none. Name each room's part in a `//` comment.
5. **Effects.** What one room changes, explains or threatens in another; then one thing worth spending in more
   places than there is of it.
6. **Measure** the sketch, and **critique** it, below. Revise until each `look` is mended or meant.
7. **Show the user** the concept, the sketch, its measure and what each remaining `look` buys. Only they approve.
   Then carry it into the build, below.

## The sketch

One markdown file outside `setting/`, one KDL fence. A level is a `Design` (its `locations` and `xyz`, z its floor);
its `Layout`, `Room` and `Route` lines are the `block-plan` skill's. A `Route` whose ends lie on two levels is a way
between them, a stair up or down by their z, stated once and without `stair`; one that ends on its own block's id
opens outside. Three or more ends meet in one passage.
Four more lines are the sketch's own:

```kdl
Holder M name="the bell watch" layouts="barracks, M.4" wants="the lower hall back"
Goal M.20 what="the drowned bell"
Effect M from=M.12 to="M.5, M.20" does="opening the sluice drains the lower hall and floods the barracks"
Budget M item="blessed oil" placed=4 uses=7
```

`python3 tools/complex.py FILE` counts what they make; given each region's `Design.md` it reads a complex already
planned. A count is a question, never a score to win: a loop between two empty rooms adds nothing. Which rooms of a `split`
or a `cluster` join is the solver's choice; where it matters, give the layout `links=none` and state each door as a
`Route` with `kind=door`.

| It says | Aim for | Because |
|---|---|---|
| areas a loop, over the whole complex | 9 or fewer | a party can go round, flee, or arrive from behind; a small level may take its loops from its stairs |
| ways from a level to elsewhere | 2 to 4 | one stair is a gate, and whoever holds it ends the expedition |
| ways whose loss closes a quarter | none | one collapsed stair or unbeaten guard should cost a route, not the dungeon |
| what only a secret way reaches | prizes and shortcuts | a party that finds no secret door still has a dungeon |
| routes to a goal | more than one | the choice of route is the main choice a party has |
| effects 3 or more moves apart | a third or more | the far end is what makes a party think back, and go back |
| a budget's uses over what is placed | more uses | a thing there is enough of is a key; a thing there is too little of is a decision |
| dead ends, over the whole complex | a fifth to a half | fewer, and nothing can be held or hidden; more, and nothing joins |

## Critique

Walk it three times in text from different entrances - bold, careful, and fleeing with a wounded companion -
noting at each room what a party knows, the ways it can see, and why it would pick one. Then ask:

- **Is each choice informed?** Two identical doors are a coin toss. A smell, a light, a draught or a sound tells
  them apart.
- **Does it turn back on itself?** Somewhere a party meets a place it has seen from the other side, or opens a
  shortcut home.
- **Can the point be missed?** Follow every route to each goal, the shortest first: each may cost something different,
  and none may slip past what the goal is about.
- **Does each lock hold?** For every locked, barred or watched way, take the way round that `complex.py` lists. The
  key, the guard and whatever waits behind it must still make sense to somebody who came by that way.
- **Is the key outside its own lock?** So must be the proof, the name and the clue that open a person or a place.
- **Does each thing happen when a party can be there?** Hold every creature, clue and way to the hours it keeps.
- **What if they do the plain thing** - walk out with the prize, kill the leader, never come back? Answer that before
  the clever endings.
- **What does each holder do when a border breaks?** A border nobody watches is only a door.
- **What is different on the second visit?** At least one holder has a plan that ripens on a day, with what stops it.
- **Where is it dull?** Name the three weakest rooms and mend or cut them.
- **Could any level be lifted out unnoticed?** Then nothing ties it to the rest.

Write the answers down, change the sketch, and measure again. One pass is never enough: the first draft of a
complex is nearly always a tree.

## Into the build

- Each level is one DANGEROUS region of the group's letter; its count, footprint and outline are `BRIEF.md`'s,
  which the user edits. Its rooms are its `Locations.md`, 3d.
- A level's lines go to its `Design.md` at 3e, without the four sketch lines, and gain their sizes there.
- A `Holder` goes to the `Seed.md` of each level it stands on and to `setting/Factions.md`; what it does when a
  border breaks is a `Rung`.
- An `Effect` is written at both its ends at 4a, so a referee at either room learns of the other - go down the
  `Effect` lines and find each in both write-ups: a barred way as a
  `Lock` and its `Keys.md` entry, a clue as `Lore.md`'s, the rest as a Feature in each room.
- A `Budget`'s pieces are placed as Rewards at 4a, and each use is a Feature that says what it costs.
