# Settlement

Lays out a place from what must stand near what, and draws one from its plain shapes.

## Given, to draw

A settlement: `cols` and `rows` of cells, `scale`, `ground`, and its `roads`, `water`, `walls` with their gates and towers, `buildings`,
`areas` and `overlay.labels`, each a kind and where it lies. `underlay` names a terrain sheet to lie over, and where on it.
`spec.ts` holds each field and its bounds.

## Given, to lay out

A graph (`graph.ts`): the `buildings` by size, one at least where it stands; the `streets` that run past them, and from and to what; the
`gates` by the side they face; `ties`, how far and which way one lies from another; `sees`, what must be seen from where; and
the `water`, `wall` and `footprint` it is laid in.

## Asked, it answers

- `check` - `errors`, and `warnings`: a building over another, in water, or across a road or wall; a gate off its wall.
- `layout --file GRAPH --seed N` - the settlement's roads, walls, buildings and areas, and its `faults`: each thing the graph
  asked that this layout does not give.
- `draw` - the settlement.

## It owes

- A layout that gives what the graph asks as nearly as the seed allows, with every shortfall in `faults`: a caller tries seeds and keeps
  the one with fewest.
- What the graph gives a place stays there. Homes a street asks for by share fill only room nothing else needs.
- The sheet beneath drawn as its land and shore alone, with the settlement's own roads and water over it.
