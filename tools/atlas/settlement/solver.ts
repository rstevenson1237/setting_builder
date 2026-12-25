/**
 * Lays a settlement's places out by annealing. A street is a line of points, one for each building it runs past and one at
 * each end; a building on a street stands beside its point, its front to the street, and turns with it; any other stands
 * free, or where the graph puts it. The solver moves street points, free buildings and gates to lower `energy`, the sum of
 * what `weight` in levers.kdl holds against a layout.
 */
import { rng } from '../shared/rng.ts';
import { simplifyLine } from '../shared/trace.ts';
import { DEG, segmentCross, type P } from '../shared/plane.ts';
import { along, bearingOf, boxGap, boxOf, corners, depthIn, dirOf, hull, hullGap, inPoly, nearestOn, polyPts, segBoxDist, type Box } from './boxes.ts';
import type { Graph, GraphBuilding, GraphGate, GraphStreet, StreetEnd } from './graph.ts';
import { waterGeom } from './layout.ts';
import { BEND, BUILDING, GAP, LEAST, ROAD_WIDTH_FT, SETBACK, STEPS, TRIES, WALL_GAP, WALL_WIDTH_FT, WEIGHT as W } from './levers.ts';
import { AREA_KINDS } from './spec.ts';

export interface Placed {
  g: GraphBuilding; i: number;
  /** Open ground: a street may touch it. */
  area: boolean;
  /** Where it stands is given. */
  fixed: boolean;
  /** The street it lines and its point there; unset, it stands free at x, y. */
  street?: number; node?: number;
  x: number; y: number;
  /** The side of its street: 1 right, -1 left, walking from the start; and whether the graph says which. */
  side: number; sideFixed: boolean;
}
export interface Street {
  id: string; i: number; s: GraphStreet; width: number;
  /** The start, one for each building it runs past, the end. */
  pts: P[];
  /** The buildings it runs past; it lines those it owns, and only meets the front of the others. */
  stops: { b: number; owns: boolean }[];
  gateFrom?: number; gateTo?: number;
  /** The building each end stands at (-1 for none). */
  endB: [number, number];
}
export interface GateAt { g: GraphGate; i: number; x: number; y: number; street?: number }
/** Water: its line or shore, and half a river's width. `near` is about how far into it a spot lies (below 0, how far off). */
export interface Wet { name: string; area: boolean; pts: P[]; flat: number[]; half: number; marks: P[]; near(x: number, y: number): number }
export interface Sight { from: number | GateAt; to: number | GateAt; names: [string, string] }

export interface Model {
  perCell: number;
  bs: Placed[]; ss: Street[]; gates: GateAt[]; water: Wet[]; sees: Sight[];
  ties: { a: number; b: number; bearing?: number; distance?: number }[];
  /** The wall's thickness; unset, there is none. */
  wall?: number;
  footprint?: number[];
  /** The streets, each after any it ends on. */
  order: number[];
}

/** A building's box as the model stands. */
export function placeOf(m: Model, b: Placed): Box {
  const { w, h } = b.g;
  if (b.street === undefined) return boxOf(b.x, b.y, w, h, 0);
  const st = m.ss[b.street], j = b.node!, pts = st.pts;
  const prev = pts[j - 1], next = pts[j + 1], [px, py] = pts[j];
  let tx = next[0] - prev[0], ty = next[1] - prev[1];
  const L = Math.hypot(tx, ty) || 1;
  tx /= L; ty /= L;
  const nx = -ty, ny = tx;           // the right of the street, walking from its start (y down)
  const off = st.width / 2 + SETBACK + h / 2;
  const angle = Math.atan2(ty, tx) / DEG;
  return boxOf(px + b.side * nx * off, py + b.side * ny * off, w, h, angle);
}

/** Clear ground between a building beyond the wall and those inside: the wall's gap on both its sides, and the wall. */
const beyondWall = (m: Model, b: Placed) => (m.wall !== undefined && b.g.outside ? 2 * WALL_GAP + m.wall : 0);

/** A lot of a street's fill, along it and back from it, in cells. */
export const lotSize = (f: NonNullable<GraphStreet['fill']>, perCell: number): [number, number] => [BUILDING[f.kind].front / perCell, BUILDING[f.kind].depth / perCell];

/** What the wall goes round, as a convex polygon: the buildings inside, and the lots that may line the streets. */
function groundOf(m: Model, boxes: Box[]): P[] {
  const pts: P[] = m.bs.flatMap((b, i) => (b.g.outside ? [] : corners(boxes[i])));
  for (const st of m.ss) {
    if (!st.s.fill) continue;
    const off = st.width / 2 + SETBACK + lotSize(st.s.fill, m.perCell)[1];
    for (let k = 0; k + 1 < st.pts.length; k++) {
      const [ax, ay] = st.pts[k], [bx, by] = st.pts[k + 1], L = Math.hypot(bx - ax, by - ay);
      if (L < 1e-9) continue;
      const nx = -(by - ay) / L * off, ny = (bx - ax) / L * off;
      pts.push([ax + nx, ay + ny], [bx + nx, by + ny], [ax - nx, ay - ny], [bx - nx, by - ny]);
    }
  }
  return hull(pts);
}

/** Each side of a convex polygon (clockwise on the sheet) moved out by `by`, end to end. */
function movedOut(poly: P[], by: number): P[] {
  const out: P[] = [];
  for (let i = 0; i < poly.length; i++) {
    const [ax, ay] = poly[i], [bx, by2] = poly[(i + 1) % poly.length], L = Math.hypot(bx - ax, by2 - ay);
    if (L < 1e-9) continue;
    const nx = (by2 - ay) / L * by, ny = -(bx - ax) / L * by;
    out.push([ax + nx, ay + ny], [bx + nx, by2 + ny]);
  }
  if (out.length) out.push(out[0]);
  return out;
}

/** How far into water a point lies (0: on dry ground). */
export function depthInWater(w: Wet, x: number, y: number): number {
  if (w.near(x, y) < -1) return 0;
  const d = nearestOn(w.pts, x, y).d;
  return w.area ? (inPoly(w.flat, x, y) ? d : 0) : Math.max(0, w.half - d);
}
/** How far a building would have to move to stand clear of water (0: it does), near enough to push it out. */
export function wetBy(w: Wet, b: Box): number {
  if (w.near(b.cx, b.cy) < -b.r - 1.5) return 0;
  const centre = nearestOn(w.pts, b.cx, b.cy).d, sunk = w.area && inPoly(w.flat, b.cx, b.cy);
  if (sunk) return centre + b.r;
  if (centre > w.half + b.r + 0.2) return 0;
  for (let k = 0; k + 1 < w.pts.length; k++) if (segBoxDist(b, w.pts[k], w.pts[k + 1]) < w.half + 0.2) return Math.max(0.2, w.half + b.r + 0.2 - centre);
  return 0;
}

/** The two ends of a sight, and whether a building stands between them if it is in the way. */
export const sightEnds = (boxes: Box[], s: Sight): [P, P] => [s.from, s.to].map(e => (typeof e === 'number' ? [boxes[e].cx, boxes[e].cy] : [e.x, e.y]) as P) as [P, P];
export const mayBlock = (m: Model, s: Sight, i: number) => !m.bs[i].area && i !== s.from && i !== s.to;

/** Set a gate's street to end where it stands. */
function endAtGate(m: Model, gt: GateAt): void {
  if (gt.street === undefined) return;
  const st = m.ss[gt.street];
  if (st.gateFrom === gt.i) st.pts[0] = [gt.x, gt.y];
  if (st.gateTo === gt.i) st.pts[st.pts.length - 1] = [gt.x, gt.y];
}

function energy(m: Model): number {
  const boxes = m.bs.map(b => placeOf(m, b));
  let E = 0;
  const n = boxes.length, nearest = new Array<number>(n).fill(Infinity), bound = new Array<number>(n).fill(Infinity);
  // a bound on each one's nearest gap from the centres alone (the gap is at most the centres' distance less the inner half-sizes)
  const inner = boxes.map(b => Math.min(b.hw, b.hh)), dist: number[] = new Array(n * n);
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const d = Math.hypot(boxes[i].cx - boxes[j].cx, boxes[i].cy - boxes[j].cy), ub = d - inner[i] - inner[j];
    dist[i * n + j] = d;
    if (ub < bound[i]) bound[i] = ub;
    if (ub < bound[j]) bound[j] = ub;
  }
  // buildings against buildings: the least gap, and each one's nearest neighbour
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const a = boxes[i], b = boxes[j], d = dist[i * n + j];
    if (d - a.r - b.r > Math.max(bound[i], bound[j], LEAST)) continue;
    const g = boxGap(a, b);
    if (g < nearest[i]) nearest[i] = g;
    if (g < nearest[j]) nearest[j] = g;
    if (g < LEAST) { const v = LEAST - g; E += W.clear * v * v; }
  }
  for (let i = 0; i < n; i++) {
    const b = m.bs[i];
    if (b.fixed || nearest[i] === Infinity) continue;
    // one outside a wall has the wall between it and its neighbours
    const gap = Math.max(GAP, beyondWall(m, b)), g = nearest[i], s = Math.max(gap, 1);
    if (g < gap && g >= LEAST) E += W.nearIn * ((gap - g) / s) ** 2;
    // a building held by a distance is placed by it; the others keep near their neighbours
    else if (g > gap && !m.ties.some(t => (t.a === i || t.b === i) && t.distance !== undefined)) { const v = (g - gap) / s; E += W.nearOut * (v < 3 ? v * v : 6 * v - 9); }
  }
  // buildings against streets
  for (const st of m.ss) {
    const want = st.width / 2 + SETBACK * 0.75;
    for (let i = 0; i < n; i++) {
      const bx = boxes[i], minWant = m.bs[i].area ? st.width / 2 : want;
      for (let k = 0; k + 1 < st.pts.length; k++) {
        if ((k === 0 && st.endB[0] === i) || (k === st.pts.length - 2 && st.endB[1] === i)) continue;
        const p = st.pts[k], q = st.pts[k + 1];
        // a cheap reject: the segment's box against the building's circle
        if (Math.min(p[0], q[0]) - bx.cx > bx.r + minWant || bx.cx - Math.max(p[0], q[0]) > bx.r + minWant || Math.min(p[1], q[1]) - bx.cy > bx.r + minWant || bx.cy - Math.max(p[1], q[1]) > bx.r + minWant) continue;
        const d = segBoxDist(bx, p, q);
        if (d < minWant) { const v = minWant - d; E += W.street * v * v; }
      }
    }
    // how sharply it turns
    for (let k = 1; k + 1 < st.pts.length; k++) {
      const [ax, ay] = st.pts[k - 1], [bx, by] = st.pts[k], [cx, cy] = st.pts[k + 1];
      const a1 = Math.atan2(by - ay, bx - ax), a2 = Math.atan2(cy - by, cx - bx);
      let t = Math.abs(a2 - a1) / DEG; if (t > 180) t = 360 - t;
      E += W.smooth * t * t;
      if (t > BEND) E += W.bend * (t - BEND) ** 2;
    }
    // a building it only runs past: its point stands at the building's front
    st.stops.forEach((sp, k) => {
      if (sp.owns) return;
      const d = segBoxDist(boxes[sp.b], st.pts[k + 1], st.pts[k + 1]), v = d - (st.width / 2 + SETBACK);
      E += W.pass * v * v;
    });
    // free ends keep short
    for (const k of [0, st.pts.length - 1]) {
      const end = k === 0 ? st.s.from : st.s.to;
      if (end) continue;
      const o = st.pts[k === 0 ? 1 : k - 1];
      E += W.end * Math.hypot(st.pts[k][0] - o[0], st.pts[k][1] - o[1]);
    }
    // an end on a street or at a building
    for (const [k, end] of [[0, st.s.from], [st.pts.length - 1, st.s.to]] as const) {
      if (!end) continue;
      const [x, y] = st.pts[k];
      if ('street' in end) { const o = m.ss.find(s => s.id === end.street)!; const d = nearestOn(o.pts, x, y).d; E += W.join * d * d; }
      else if ('building' in end) { const bi = m.bs.findIndex(b => b.g.id === end.building), d = segBoxDist(boxes[bi], [x, y], [x, y]), v = d - SETBACK; E += W.pass * v * v; }
    }
  }
  // streets that cross (not at the end where one joins the other)
  for (const _ of streetCrossings(m)) E += W.cross;
  // ties
  for (const { a, b, distance, bearing } of m.ties) {
    const A = boxes[a], B = boxes[b], dx = B.cx - A.cx, dy = B.cy - A.cy, d = Math.hypot(dx, dy);
    if (distance !== undefined) E += W.distance * ((d - distance) / distance) ** 2;
    if (bearing !== undefined && d > 0.01) E += W.bearing * (1 - Math.cos((bearingOf(dx, dy) - bearing) * DEG));
  }
  // gates: out past what stands inside, at their bearing
  if (m.gates.length) {
    const inside = boxes.filter((_, i) => !m.bs[i].g.outside), cx = inside.reduce((s, b) => s + b.cx, 0) / Math.max(inside.length, 1), cy = inside.reduce((s, b) => s + b.cy, 0) / Math.max(inside.length, 1);
    for (const gt of m.gates) {
      const [ux, uy] = dirOf(gt.g.bearing);
      let far = -Infinity;
      for (const b of inside) for (const [x, y] of corners(b)) far = Math.max(far, (x - cx) * ux + (y - cy) * uy);
      const out = (gt.x - cx) * ux + (gt.y - cy) * uy, side = -(gt.x - cx) * uy + (gt.y - cy) * ux, want = far + WALL_GAP;
      E += W.gate * (out - want) ** 2 + W.gateSide * side * side / Math.max(1, want);
    }
  }
  // the ground the wall goes round, where something is held against it
  const wall = m.wall !== undefined && (m.footprint || m.water.length || m.bs.some(b => b.g.outside)) ? { ground: groundOf(m, boxes), thick: m.wall } : null;
  if (m.footprint) {
    const f = m.footprint, edge = polyPts(f, true);
    const keep = (x: number, y: number, w: number, least: number) => { if (!inPoly(f, x, y)) { const v = least + nearestOn(edge, x, y).d; E += w * v * v; } };
    for (const bx of boxes) for (const [x, y] of corners(bx)) keep(x, y, W.footprint, 1);
    // the streets at their width, and the wall's outer face
    for (const st of m.ss) for (const [x, y] of along(st.pts, 2, st.width / 2)) keep(x, y, W.footprintLine, 0.5);
    if (wall) for (const [x, y] of along(movedOut(wall.ground, WALL_GAP + wall.thick), 2)) keep(x, y, W.footprintLine, 0.5);
  }
  // buildings beyond the wall: clear of it, by its gap
  if (wall) m.bs.forEach((b, i) => {
    if (!b.g.outside) return;
    const short = beyondWall(m, b) - hullGap(wall.ground, boxes[i]);
    if (short > 0) E += W.outside * short * short;
  });
  // water: buildings out of it, walls clear of it, streets across it by the short way
  for (const w of m.water) {
    for (const bx of boxes) { const v = wetBy(w, bx); if (v > 0) E += W.water * v * v; }
    if (wall) {
      let deep = 0, whole = w.area;
      const { ground, thick } = wall, by = WALL_GAP + thick + w.half, xs = ground.map(p => p[0]), ys = ground.map(p => p[1]), x0 = Math.min(...xs) - by, x1 = Math.max(...xs) + by, y0 = Math.min(...ys) - by, y1 = Math.max(...ys) + by;
      for (const [x, y] of w.marks) { if (x < x0 || x > x1 || y < y0 || y > y1) { whole = false; continue; } const d = depthIn(ground, by, x, y); if (d > deep) deep = d; if (d < 2 * thick + 1) whole = false; }
      // a pond that lies wholly inside is no matter
      if (deep > 0 && !whole) E += W.water * deep * deep;
    }
    for (const st of m.ss) {
      let wet = 0;
      for (const [x, y] of along(st.pts, 1)) if (depthInWater(w, x, y) > 0) wet++;
      if (wet) E += W.wet * wet;
      for (const p of [st.pts[0], st.pts[st.pts.length - 1]]) { const d = depthInWater(w, p[0], p[1]); if (d > 0) E += W.water * (0.5 + d) ** 2; }
    }
  }
  // open sights: no building near the line between them
  for (const s of m.sees) {
    const [p, q] = sightEnds(boxes, s);
    for (let i = 0; i < n; i++) if (mayBlock(m, s, i) && segBoxDist(boxes[i], p, q) < 0.3) { const v = 0.3 + boxes[i].r - nearestOn([p, q], boxes[i].cx, boxes[i].cy).d; E += W.sees * (0.5 + v) ** 2; }
  }
  // a faint pull to the middle, so nothing drifts
  for (const bx of boxes) E += W.pull * (bx.cx * bx.cx + bx.cy * bx.cy);
  return E;
}
/** Each pair of segments where two streets cross, as the streets' indices (not where one ends on the other, at that end). */
export function* streetCrossings(m: Model): Generator<[number, number]> {
  const joinEnd = (S: Street, T: Street, k: number) => (k === 0 && S.s.from && 'street' in S.s.from && S.s.from.street === T.id) || (k === S.pts.length - 2 && S.s.to && 'street' in S.s.to && S.s.to.street === T.id);
  for (let a = 0; a < m.ss.length; a++) for (let b = a + 1; b < m.ss.length; b++) {
    const A = m.ss[a], B = m.ss[b];
    if (A.s.crosses?.includes(B.id) || B.s.crosses?.includes(A.id)) continue;   // a junction the graph asks for
    for (let i = 0; i + 1 < A.pts.length; i++) for (let j = 0; j + 1 < B.pts.length; j++) {
      if (joinEnd(A, B, i) || joinEnd(B, A, j)) continue;
      if (segmentCross(A.pts[i], A.pts[i + 1], B.pts[j], B.pts[j + 1])) yield [a, b];
    }
  }
}
// ---- the model ----------------------------------------------------------------------------------------------------------

/** The graph's water for the solver. */
function waterOf(g: Graph): Wet[] {
  return (g.water ?? []).map((w, i): Wet => {
    const geom = waterGeom(g.scale.perCell, w, i), pts = polyPts(simplifyLine({ pts: geom.pts, closed: geom.closed }, 0.1).pts, geom.closed), flat = pts.flat(), half = geom.width / 2;
    // the solver asks this of every spot at every step, so it is worked out once, over the water's box and a rim beyond which nothing is near it
    const rim = half + 40, xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), x0 = Math.floor(Math.min(...xs) - rim), y0 = Math.floor(Math.min(...ys) - rim), cols = Math.ceil(Math.max(...xs) + rim) - x0 + 1, rows = Math.ceil(Math.max(...ys) + rim) - y0 + 1;
    const grid = new Float32Array(cols * rows).fill(NaN);
    const near = (x: number, y: number) => {
      const i = Math.round(x) - x0, j = Math.round(y) - y0;
      if (i < 0 || j < 0 || i >= cols || j >= rows) return -40;
      const n = j * cols + i;
      if (Number.isNaN(grid[n])) { const d = nearestOn(pts, i + x0, j + y0).d; grid[n] = geom.area ? (inPoly(flat, i + x0, j + y0) ? d : -d) : half - d; }
      return grid[n];
    };
    return { name: `the ${w.kind}`, area: geom.area, pts, flat, half, marks: [...along(pts, 2)], near };
  });
}

function modelOf(g: Graph, water: Wet[], rand: () => number): Model {
  const { perCell } = g.scale, byId = new Map(g.buildings.map((b, i) => [b.id, i]));
  const bs: Placed[] = g.buildings.map((b, i) => ({
    g: b, i, area: (AREA_KINDS as readonly string[]).includes(b.kind), fixed: !!b.at, x: b.at ? b.at.x + b.w / 2 : 0, y: b.at ? b.at.y + b.h / 2 : 0, side: 1, sideFixed: false,
  }));
  const gates: GateAt[] = (g.gates ?? []).map((gt, i) => ({ g: gt, i, x: 0, y: 0 })), gateIdx = new Map(gates.map(x => [x.g.id, x.i]));
  const ss = (g.streets ?? []).map((s, i): Street => {
    const stops = s.past.map(stop => {
      const { id, side } = typeof stop === 'string' ? { id: stop, side: undefined } : stop, b = bs[byId.get(id)!], owns = !b.fixed && b.street === undefined;
      if (owns) { b.street = i; if (side) { b.side = side === 'right' ? 1 : -1; b.sideFixed = true; } }
      return { b: b.i, owns };
    });
    const at = (e?: StreetEnd) => (e && 'building' in e ? byId.get(e.building)! : -1), gate = (e?: StreetEnd) => (e && 'gate' in e ? gateIdx.get(e.gate)! : undefined);
    const st = { id: s.id, i, s, width: ROAD_WIDTH_FT[s.kind ?? 'street'] / perCell, pts: [], stops, endB: [at(s.from), at(s.to)] as [number, number], gateFrom: gate(s.from), gateTo: gate(s.to) };
    for (const k of [st.gateFrom, st.gateTo]) if (k !== undefined) gates[k].street = i;
    return st;
  });
  // sides alternate along each street, unless the graph says
  for (const st of ss) {
    let k = 0;
    st.stops.forEach((stop, j) => { const b = bs[stop.b]; if (stop.owns) { b.node = j + 1; if (!b.sideFixed) b.side = k % 2 ? -1 : 1; k++; } });
  }
  const named = (id: string) => byId.get(id) ?? gates[gateIdx.get(id)!];
  const order: number[] = [];
  const visit = (i: number) => {
    if (order.includes(i)) return;
    for (const end of [ss[i].s.from, ss[i].s.to]) if (end && 'street' in end) visit(ss.findIndex(s => s.id === end.street));
    order.push(i);
  };
  ss.forEach((_, i) => visit(i));
  const m: Model = {
    perCell, bs, ss, gates, water, order, footprint: g.footprint, wall: g.wall ? WALL_WIDTH_FT[g.wall.kind] / perCell : undefined,
    ties: (g.ties ?? []).map(t => ({ ...t, a: byId.get(t.a)!, b: byId.get(t.b)! })), sees: (g.sees ?? []).map(t => ({ from: named(t.from), to: named(t.to), names: [t.from, t.to] })),
  };
  seedPlaces(m, rand);
  return m;
}

/** A first place for everything: free buildings spread round the middle (or at their ties' targets), streets laid straight from their start. */
function seedPlaces(m: Model, rand: () => number): void {
  const tieFar = Math.max(0, ...m.ties.map(t => t.distance ?? 0));
  // the middle of what stands where it is given, and how far the rest may reach round it
  const fixed = m.bs.filter(b => b.fixed), mx = fixed.reduce((s, b) => s + b.x, 0) / fixed.length, my = fixed.reduce((s, b) => s + b.y, 0) / fixed.length;
  const R = Math.max(Math.sqrt(m.bs.reduce((s, b) => s + (b.g.w + GAP) * (b.g.h + GAP), 0) / Math.PI) * 1.2, tieFar * 0.6, 6);
  // free buildings: at a tie's target from one already placed, else round the middle; those tied only to buildings on a
  // street wait until the streets are laid
  const placed = new Set(fixed.map(b => b.i));
  const free = m.bs.filter(b => !b.fixed && b.street === undefined);
  const onStreet = (i: number) => m.bs[i].street !== undefined;
  const centre = (i: number): P => { const b = m.bs[i]; if (b.street === undefined) return [b.x, b.y]; const bx = placeOf(m, b); return [bx.cx, bx.cy]; };
  const placeFree = (b: Placed, streetsLaid: boolean): boolean => {
    const t = m.ties.find(t => { const o = t.a === b.i ? t.b : t.b === b.i ? t.a : -1; return o >= 0 && (placed.has(o) || (streetsLaid && onStreet(o))); });
    if (!t) return false;
    const oi = t.a === b.i ? t.b : t.a, o = m.bs[oi], [ox, oy] = centre(oi), sign = t.a === b.i ? -1 : 1;
    const d = t.distance ?? (b.g.w + o.g.w) / 2 + GAP * 2;
    const at = (bearing: number) => { const [ux, uy] = dirOf(bearing); b.x = ox + sign * ux * d; b.y = oy + sign * uy * d; };
    if (t.bearing !== undefined) at(t.bearing);
    else if (!streetsLaid) at(rand() * 360);
    else {
      // with the streets laid, the bearing round its partner that sits best (off the streets and the other buildings)
      const turn = rand() * 360;
      let best = Infinity, pick = turn;
      for (let k = 0; k < 12; k++) { at(turn + k * 30); const e = energy(m); if (e < best) { best = e; pick = turn + k * 30; } }
      at(pick);
    }
    placed.add(b.i);
    return true;
  };
  const scatter = (b: Placed) => { const a = rand() * 2 * Math.PI, beyond = beyondWall(m, b), r = beyond ? R + beyond : R * Math.sqrt(rand()) * 0.8; b.x = mx + Math.cos(a) * r; b.y = my + Math.sin(a) * r; placed.add(b.i); };
  for (let pass = 0; pass < free.length; pass++) if (!free.some(b => !placed.has(b.i) && placeFree(b, false))) break;
  for (const b of free) if (!placed.has(b.i) && !m.ties.some(t => (t.a === b.i && onStreet(t.b)) || (t.b === b.i && onStreet(t.a)))) scatter(b);
  // gates: out at their bearing
  for (const gt of m.gates) { const [ux, uy] = dirOf(gt.g.bearing), d = R + WALL_GAP; gt.x = mx + ux * d; gt.y = my + uy * d; }
  // streets, in order
  for (const si of m.order) {
    const st = m.ss[si], s = st.s;
    let start: P, heading: number;
    const fronts = st.stops.map(sp => { const b = m.bs[sp.b]; return sp.owns ? b.g.w : 0; });
    const total = fronts.reduce((a, f) => a + f / 2 + GAP, 0) + GAP * 2;
    const toMiddle = (x: number, y: number) => Math.atan2(my - y, mx - x);
    if (st.gateFrom !== undefined) { const gt = m.gates[st.gateFrom]; start = [gt.x, gt.y]; heading = toMiddle(gt.x, gt.y); }
    else if (s.from && 'street' in s.from) {
      const o = m.ss.find(x => x.id === (s.from as { street: string }).street)!, k = 1 + Math.floor(rand() * Math.max(1, o.pts.length - 2));
      const a = o.pts[Math.min(k, o.pts.length - 1)], bb = o.pts[Math.max(0, k - 1)];
      start = [a[0], a[1]]; heading = Math.atan2(a[1] - bb[1], a[0] - bb[0]) + (rand() < 0.5 ? 1 : -1) * Math.PI / 2;
    } else if (s.from && 'building' in s.from) { const b = m.bs.find(x => x.g.id === (s.from as { building: string }).building)!; start = [b.x, b.y + b.g.h / 2 + SETBACK]; heading = rand() * 2 * Math.PI; }
    else if (st.gateTo !== undefined) { const gt = m.gates[st.gateTo], [ux, uy] = dirOf(gt.g.bearing + 180); start = [gt.x + ux * total, gt.y + uy * total]; heading = Math.atan2(gt.y - start[1], gt.x - start[0]); }
    else { const a = rand() * 2 * Math.PI; start = [mx + Math.cos(a) * R * 0.7, my + Math.sin(a) * R * 0.7]; heading = toMiddle(start[0], start[1]); }
    // toward where the ties want its buildings, when they say
    const wants: P[] = [], wantOf = new Map<number, P[]>();
    for (const sp of st.stops) {
      if (!sp.owns) continue;
      for (const t of m.ties) {
        if (t.distance === undefined || t.bearing === undefined) continue;
        const other = t.a === sp.b ? t.b : t.b === sp.b ? t.a : -1;
        if (other < 0 || !(m.bs[other].fixed || (m.bs[other].street === undefined && placed.has(other)))) continue;
        const o = m.bs[other], [ux, uy] = dirOf(t.bearing), sign = t.a === sp.b ? -1 : 1;
        const w: P = [o.x + sign * ux * t.distance, o.y + sign * uy * t.distance];
        wants.push(w);
        wantOf.set(sp.b, [...(wantOf.get(sp.b) ?? []), w]);
      }
    }
    if (wants.length && st.gateFrom === undefined) {
      const wx = wants.reduce((a, p) => a + p[0], 0) / wants.length, wy = wants.reduce((a, p) => a + p[1], 0) / wants.length;
      if (Math.hypot(wx - start[0], wy - start[1]) > 1) heading = Math.atan2(wy - start[1], wx - start[0]);
    }
    const hx = Math.cos(heading), hy = Math.sin(heading);
    const pts: P[] = [start];
    let along = GAP * 2;
    st.stops.forEach((sp, k) => {
      const f = fronts[k];
      along += k ? Math.max(f, fronts[k - 1]) / 2 + GAP : f / 2;
      if (!sp.owns) { const b = m.bs[sp.b]; pts.push([b.x - hx * (b.g.h / 2 + st.width), b.y - hy * (b.g.h / 2 + st.width)]); return; }
      // a building whose ties say where it stands: its point there; the rest follow on from it
      const w = wantOf.get(sp.b);
      if (w) {
        const [wx, wy] = [w.reduce((a, p) => a + p[0], 0) / w.length, w.reduce((a, p) => a + p[1], 0) / w.length];
        along = Math.max(along, (wx - start[0]) * hx + (wy - start[1]) * hy);
        pts.push([wx, wy]);
        return;
      }
      pts.push([start[0] + hx * along, start[1] + hy * along]);
    });
    const last = pts[pts.length - 1];
    pts.push([last[0] + hx * (fronts[fronts.length - 1] ?? 0) / 2 + hx * GAP * 2, last[1] + hy * (fronts[fronts.length - 1] ?? 0) / 2 + hy * GAP * 2]);
    if (st.gateTo !== undefined) { const gt = m.gates[st.gateTo]; pts[pts.length - 1] = [gt.x, gt.y]; }
    st.pts = pts;
  }
  // the rest of the free buildings, now the streets are laid
  for (let pass = 0; pass < free.length; pass++) if (!free.some(b => !placed.has(b.i) && placeFree(b, true))) break;
  for (const b of free) if (!placed.has(b.i)) scatter(b);
}

// ---- annealing -----------------------------------------------------------------------------------------------------------

type Undo = () => void;

function anneal(m: Model, steps: number, rand: () => number): number {
  const movable: { kind: 'b' | 'p' | 'g' | 'side' | 'street' | 'spin' | 'jump' | 'smooth'; i: number; j?: number }[] = [];
  for (const b of m.bs) {
    if (b.fixed) continue;
    if (b.street === undefined) {
      movable.push({ kind: 'b', i: b.i }, { kind: 'b', i: b.i });
      // a building held by a distance may jump to another spot at that distance (past a street that walls it in)
      if (m.ties.some(t => (t.a === b.i || t.b === b.i) && t.distance !== undefined)) movable.push({ kind: 'jump', i: b.i });
    }
    else if (!b.sideFixed) movable.push({ kind: 'side', i: b.i });
  }
  for (const st of m.ss) {
    st.pts.forEach((_, j) => { if ((j === 0 && st.gateFrom !== undefined) || (j === st.pts.length - 1 && st.gateTo !== undefined)) return; movable.push({ kind: 'p', i: st.i, j }, { kind: 'p', i: st.i, j }); });
    movable.push({ kind: 'street', i: st.i }, { kind: 'spin', i: st.i });
    // a point set back toward the line through its neighbours: takes a kink out of a street
    for (let j = 1; j + 1 < st.pts.length; j++) movable.push({ kind: 'smooth', i: st.i, j });
  }
  for (const gt of m.gates) movable.push({ kind: 'g', i: gt.i });
  if (!movable.length) return energy(m);
  const spanOf = () => {
    const xs = m.bs.map(b => placeOf(m, b)), lo = Math.min(...xs.map(b => b.cx - b.r)), hi = Math.max(...xs.map(b => b.cx + b.r)), lo2 = Math.min(...xs.map(b => b.cy - b.r)), hi2 = Math.max(...xs.map(b => b.cy + b.r));
    return Math.max(hi - lo, hi2 - lo2, 10);
  };
  const s0 = spanOf() / 5, s1 = 0.15, T0 = 6, T1 = 0.004;
  let E = energy(m), bestE = E;
  let best = snapshot(m);
  const gauss = () => { let u = 0; while (!u) u = rand(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * rand()); };
  for (let k = 0; k < steps; k++) {
    const f = k / steps, T = T0 * (T1 / T0) ** f, step = s0 * (s1 / s0) ** f;
    const mv = movable[Math.floor(rand() * movable.length)];
    let undo: Undo;
    if (mv.kind === 'jump') {
      const b = m.bs[mv.i], ox = b.x, oy = b.y, ties = m.ties.filter(t => (t.a === b.i || t.b === b.i) && t.distance !== undefined), t = ties[Math.floor(rand() * ties.length)];
      const oi = t.a === b.i ? t.b : t.a, o = placeOf(m, m.bs[oi]), sign = t.a === b.i ? -1 : 1;
      const [ux, uy] = dirOf(t.bearing !== undefined ? t.bearing + gauss() * 20 : rand() * 360);
      b.x = o.cx + sign * ux * t.distance!; b.y = o.cy + sign * uy * t.distance!;
      undo = () => { b.x = ox; b.y = oy; };
    } else if (mv.kind === 'smooth') {
      const pts = m.ss[mv.i].pts, p = pts[mv.j!], a = pts[mv.j! - 1], c = pts[mv.j! + 1], ox = p[0], oy = p[1], f = 0.3 + 0.7 * rand();
      p[0] += ((a[0] + c[0]) / 2 - p[0]) * f; p[1] += ((a[1] + c[1]) / 2 - p[1]) * f;
      undo = () => { p[0] = ox; p[1] = oy; };
    } else if (mv.kind === 'b') { const b = m.bs[mv.i], ox = b.x, oy = b.y; b.x += gauss() * step; b.y += gauss() * step; undo = () => { b.x = ox; b.y = oy; }; }
    else if (mv.kind === 'g') { const gt = m.gates[mv.i], ox = gt.x, oy = gt.y; gt.x += gauss() * step; gt.y += gauss() * step; endAtGate(m, gt); undo = () => { gt.x = ox; gt.y = oy; endAtGate(m, gt); }; }
    else if (mv.kind === 'p') { const p = m.ss[mv.i].pts[mv.j!], ox = p[0], oy = p[1]; p[0] += gauss() * step; p[1] += gauss() * step; undo = () => { p[0] = ox; p[1] = oy; }; }
    else if (mv.kind === 'side') { const b = m.bs[mv.i]; b.side = -b.side; undo = () => { b.side = -b.side; }; }
    else {
      const st = m.ss[mv.i], old = st.pts.map(p => [p[0], p[1]] as P);
      const keep = (j: number) => (j === 0 && st.gateFrom !== undefined) || (j === st.pts.length - 1 && st.gateTo !== undefined);
      if (mv.kind === 'street') { const dx = gauss() * step, dy = gauss() * step; st.pts.forEach((p, j) => { if (!keep(j)) { p[0] += dx; p[1] += dy; } }); }
      else {
        // about the end that is held (a gate, a street or a building it starts or ends at), else its middle
        const piv = st.pts[st.s.from ? 0 : st.s.to ? st.pts.length - 1 : Math.floor(st.pts.length / 2)], a = gauss() * 0.25 * (step / s0 + 0.1), c = Math.cos(a), s = Math.sin(a), [px, py] = [piv[0], piv[1]];
        st.pts.forEach((p, j) => { if (keep(j)) return; const dx = p[0] - px, dy = p[1] - py; p[0] = px + dx * c - dy * s; p[1] = py + dx * s + dy * c; });
      }
      undo = () => { st.pts.forEach((p, j) => { p[0] = old[j][0]; p[1] = old[j][1]; }); };
    }
    const E2 = energy(m);
    if (E2 <= E || rand() < Math.exp((E - E2) / T)) { E = E2; if (E < bestE) { bestE = E; best = snapshot(m); } }
    else undo();
  }
  restore(m, best);
  return bestE;
}

interface Snap { bs: [number, number, number][]; ss: P[][]; gs: P[] }
const snapshot = (m: Model): Snap => ({ bs: m.bs.map(b => [b.x, b.y, b.side]), ss: m.ss.map(s => s.pts.map(p => [p[0], p[1]] as P)), gs: m.gates.map(g => [g.x, g.y]) });
function restore(m: Model, s: Snap): void {
  m.bs.forEach((b, i) => { [b.x, b.y, b.side] = s.bs[i]; });
  m.ss.forEach((st, i) => { st.pts = s.ss[i].map(p => [p[0], p[1]] as P); });
  m.gates.forEach((g, i) => { [g.x, g.y] = s.gs[i]; });
}

/** The best layout of a graph found from a seed on. */
export function solve(g: Graph, seed: number): Model {
  const water = waterOf(g), moving = g.buildings.length + (g.streets ?? []).reduce((s, x) => s + x.past.length + 2, 0) + (g.gates ?? []).length;
  const steps = Math.min(STEPS.most, Math.max(STEPS.least, moving * STEPS.each));
  let best: { m: Model; e: number } | undefined;
  for (let t = 0; t < TRIES; t++) {
    const rand = rng(seed * 7919 + t * 104729 + 13), m = modelOf(g, water, rand), e = anneal(m, steps, rand);
    if (!best || e < best.e) best = { m, e };
  }
  return best!.m;
}
