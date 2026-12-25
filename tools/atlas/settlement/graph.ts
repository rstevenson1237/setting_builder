/**
 * A settlement laid out to a graph: these buildings, at these sizes, lining these streets, held at these distances and
 * bearings from one another, inside a wall with these gates, clear of the water and in sight of one another where asked.
 * Lengths are cells of `scale.perCell`, x right and y down; bearings are degrees clockwise from north.
 */
import { above, id, list, num, oneOf, pairs, record, text, twice, held, flag, type Issue, type Shape } from '../shared/shape.ts';
import { DEG, segmentCross, type P } from '../shared/plane.ts';
import { along, angleDiff, bearingOf, boxGap, boxOf, corners, dirOf, hull, inPoly, nearestOn, polyPts, segBoxDist, type Box } from './boxes.ts';
import { BEND, LEAST, SETBACK, WALL_GAP } from './levers.ts';
import { depthInWater, lotSize, mayBlock, placeOf, sightEnds, solve, streetCrossings, wetBy, type Model } from './solver.ts';
import {
  AREA_KINDS, BUILDING_KINDS, BUILDING_SHAPES, MAX_SIDE, ROAD_KINDS, WALL_KINDS, WATER_KINDS, isLine,
  type Area, type AreaKind, type Building, type BuildingKind, type BuildingShape, type Road, type RoadKind, type Wall, type WallKind, type WaterKind,
} from './spec.ts';

/** A building, or open ground of an area's kind: its size before it is turned, `w` along its front. */
export interface GraphBuilding {
  id: string; w: number; h: number; kind: BuildingKind | AreaKind; shape?: BuildingShape;
  /** It stands here, its box's top-left corner, and does not move. */
  at?: { x: number; y: number };
  /** Beyond the wall, clear of it. */
  outside?: boolean;
}
export type StreetEnd = { gate: string } | { street: string } | { building: string };
export interface GraphStreet {
  id: string; kind?: RoadKind;
  /** The buildings it runs past from its start, each on the side named, or on either. A building lines the first street that names it; a later one runs past its front. */
  past: (string | { id: string; side: 'left' | 'right' })[];
  from?: StreetEnd; to?: StreetEnd;
  /** Streets it may cross. */
  crosses?: string[];
  /** Buildings of one kind along what is left of both its sides, over at most this share of them. */
  fill?: { kind: BuildingKind; share: number };
}
/** Where a street comes through the wall: the side of the settlement it is on. */
export interface GraphGate { id: string; bearing: number }
/** b stands on this bearing from a, or this far from it, middle to middle. */
export interface GraphTie { a: string; b: string; distance?: number; bearing?: number }

export interface Graph {
  scale: { perCell: number; unit: string };
  /** One at least stands where it is given `at`. */
  buildings: GraphBuilding[];
  streets?: GraphStreet[];
  gates?: GraphGate[];
  ties?: GraphTie[];
  /** Pairs of places, buildings or gates, with nothing built between them. */
  sees?: { from: string; to: string }[];
  /** Kept out of by buildings and wall; a street may cross it. */
  water?: { kind: WaterKind; points: number[]; width?: number }[];
  /** Round every building that is not `outside`; false for none. */
  wall: { kind: WallKind } | false;
  /** The ground it all stays on, as x,y pairs. */
  footprint?: number[];
}

/** A layout: a settlement file's own entries on a sheet that just holds them, and what is wrong with it. */
export interface Layout { cols: number; rows: number; roads: Road[]; walls: Wall[]; buildings: Building[]; areas: Area[]; faults: string[] }

// ---- what a graph must hold --------------------------------------------------------------------------------------------

const END: Shape = (v, at, faults) => { if (!v || !['gate', 'street', 'building'].some(k => k in (v as object))) faults.push({ path: at, message: '{gate}, {street} or {building}' }); };
const SHAPE = record({
  scale: record({ perCell: above(0), unit: text }),
  buildings: list(record({ id, w: num(0.5), h: num(0.5), kind: oneOf([...BUILDING_KINDS, ...AREA_KINDS]) }, { shape: oneOf(BUILDING_SHAPES), at: record({ x: num(), y: num() }), outside: flag })),
}, {
  streets: list(record({ id, past: list((v, at, faults) => (typeof v === 'string' ? undefined : record({ id }, { side: oneOf(['left', 'right']) })(v, at, faults))) },
    { kind: oneOf(ROAD_KINDS), from: END, to: END, crosses: list(text), fill: record({ kind: oneOf(BUILDING_KINDS), share: above(0) }) })),
  gates: list(record({ id, bearing: num() })), ties: list(record({ a: text, b: text }, { distance: above(0), bearing: num() })), sees: list(record({ from: text, to: text })),
  water: list((v, at, faults) => record({ kind: oneOf(WATER_KINDS), points: pairs(isLine((v as { kind: WaterKind })?.kind) ? 2 : 3) }, { width: above(0) })(v, at, faults)),
  wall: (v, at, faults) => { if (v !== false) record({ kind: oneOf(WALL_KINDS) })(v, at, faults); }, footprint: pairs(3),
});

function graphFaults(g: Graph): Issue[] {
  const e: Issue[] = [], add = (path: string, message: string) => { e.push({ path, message }); };
  SHAPE(g, '', e);
  if (e.length) return e;
  const streets = g.streets ?? [], gates = g.gates ?? [];
  e.push(...twice(g.buildings, 'buildings'), ...twice(streets, 'streets'), ...twice(gates, 'gates'));
  const buildings = new Set(g.buildings.map(b => b.id)), doors = new Set(gates.map(b => b.id)), nth = new Map(streets.map((s, i) => [s.id, i]));
  const known = (path: string, v: string, what: string, ...sets: { has(v: string): boolean }[]) => { if (!sets.some(s => s.has(v))) add(path, `no ${what} ${v}`); };
  if (!g.buildings.some(b => b.at)) add('buildings', 'one at least stands `at` a place');
  if (!g.wall && gates.length) add('wall', 'false, but there are gates (a gate stands in a wall)');
  const comes = new Map<string, number>();
  streets.forEach((s, i) => {
    const at = `streets[${i}]`, ids = s.past.map(p => (typeof p === 'string' ? p : p.id));
    ids.forEach((b, j) => { known(`${at}.past[${j}]`, b, 'building', buildings); if (ids.indexOf(b) < j) add(`${at}.past[${j}]`, `${b} is named twice`); });
    for (const k of ['from', 'to'] as const) {
      const end = s[k], path = `${at}.${k}`;
      if (!end) continue;
      if ('building' in end) known(path, end.building, 'building', buildings);
      else if ('street' in end) known(path, end.street, 'street', nth);
      else { known(path, end.gate, 'gate', doors); if (comes.has(end.gate)) add(path, `${end.gate} already ends streets[${comes.get(end.gate)}]`); else comes.set(end.gate, i); }
    }
    if (!ids.length && !(s.from && s.to)) add(at, 'a street that runs past no building needs both ends');
    s.crosses?.forEach((c, j) => known(`${at}.crosses[${j}]`, c, 'street', nth));
  });
  // a street ends on another only once that one is laid
  const round = (i: number, over: number[]): boolean => over.includes(i) || [streets[i].from, streets[i].to].some(end => !!end && 'street' in end && nth.has(end.street) && round(nth.get(end.street)!, [...over, i]));
  streets.forEach((_, i) => { if (round(i, [])) add(`streets[${i}]`, "its ends lead round to itself through other streets' ends"); });
  g.ties?.forEach((t, i) => { for (const k of ['a', 'b'] as const) known(`ties[${i}].${k}`, t[k], 'building', buildings); if (t.distance === undefined && t.bearing === undefined) add(`ties[${i}]`, 'a distance, a bearing or both'); });
  g.sees?.forEach((t, i) => { for (const k of ['from', 'to'] as const) known(`sees[${i}].${k}`, t[k], 'building or gate', buildings, doors); if (t.from === t.to) add(`sees[${i}]`, 'two different places'); });
  return e;
}

// ---- the layout ---------------------------------------------------------------------------------------------------------

const r1 = (v: number) => Math.round(v * 10) / 10;

/** Where a segment from inside to outside a closed polygon crosses it (the first crossing from `a`). */
function crossing(poly: P[], a: P, b: P): P | null {
  let best: P | null = null, bt = Infinity;
  for (let i = 0; i < poly.length; i++) {
    const c = poly[i], d = poly[(i + 1) % poly.length];
    const x = segmentCross(a, b, c, d);
    if (x) { const t = Math.hypot(x[0] - a[0], x[1] - a[1]); if (t < bt) { bt = t; best = x; } }
  }
  return best;
}

/** The wall's outline round what stands inside: the hull of the buildings' corners grown by the gap. */
function wallOutline(boxes: Box[], gap: number): P[] {
  const pts = boxes.flatMap(corners);
  const grown: P[] = [];
  for (const [x, y] of pts) for (let k = 0; k < 8; k++) grown.push([x + gap * Math.cos((k * Math.PI) / 4), y + gap * Math.sin((k * Math.PI) / 4)]);
  // drop points that barely bend the line
  const h = hull(grown), out: P[] = [];
  for (let i = 0; i < h.length; i++) {
    const a = out.length ? out[out.length - 1] : h[h.length - 1], b = h[i], c = h[(i + 1) % h.length];
    const t = Math.abs(Math.atan2(c[1] - b[1], c[0] - b[0]) - Math.atan2(b[1] - a[1], b[0] - a[0]));
    const turn = Math.min(t, 2 * Math.PI - t);
    if (turn > 8 * DEG && Math.hypot(b[0] - a[0], b[1] - a[1]) > 0.5) out.push(b);
  }
  return out.length >= 3 ? out : h;
}

interface Lot { id: string; kind: BuildingKind; box: Box }
/**
 * The lots of each street with a `fill`: along both its sides, one every `w / share` cells of its length, centred on that
 * point, facing the street at the setback and turned with its run. A lot closer than the least gap to a building (keyed
 * or a lot already laid) or that a street runs across is left empty, and so is one off the footprint, in water or in the way of a sight.
 */
function fillStreets(m: Model, boxes: Box[]): Lot[] {
  const out: Lot[] = [];
  for (const st of m.ss) {
    const f = st.s.fill;
    if (!f) continue;
    const [w, h] = lotSize(f, m.perCell), pitch = w / f.share;
    // the street by length: each run's start, length and direction
    const runs: { a: P; len: number; ux: number; uy: number; at: number }[] = [];
    let total = 0;
    for (let k = 0; k + 1 < st.pts.length; k++) {
      const a = st.pts[k], b = st.pts[k + 1], len = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (len < 1e-9) continue;
      runs.push({ a, len, ux: (b[0] - a[0]) / len, uy: (b[1] - a[1]) / len, at: total }); total += len;
    }
    let n = 0;
    for (const side of [-1, 1]) for (let t = w / 2; t + w / 2 <= total + 1e-9; t += pitch) {
      const r = runs.find(q => t <= q.at + q.len + 1e-9) ?? runs[runs.length - 1], along = t - r.at;
      // the lot's front lies along the run; it stands `side` of it (right is +1, walking from the start: y down)
      const nx = -r.uy * side, ny = r.ux * side, off = st.width / 2 + SETBACK + h / 2;
      const cx = r.a[0] + r.ux * along + nx * off, cy = r.a[1] + r.uy * along + ny * off;
      const box = boxOf(cx, cy, w, h, Math.atan2(r.uy, r.ux) / DEG);
      // whole along its run (not round a bend), clear of every building and street
      if (along - w / 2 < -1e-6 || along + w / 2 > r.len + 1e-6) continue;
      if ([...boxes, ...out.map(o => o.box)].some(b => boxGap(box, b) < LEAST - 1e-6)) continue;
      if (m.ss.some(o => o.pts.some((p, k) => k + 1 < o.pts.length && segBoxDist(box, p, o.pts[k + 1]) < o.width / 2 - 1e-6))) continue;
      if (m.footprint && corners(box).some(([x, y]) => !inPoly(m.footprint!, x, y))) continue;
      if (m.water.some(w => wetBy(w, box) > 0) || m.sees.some(s => { const [p, q] = sightEnds(boxes, s); return segBoxDist(box, p, q) < 0.3; })) continue;
      out.push({ id: `${st.id.replace(/[^\w-]+/g, '-')}-f${++n}`, kind: f.kind, box });
    }
  }
  return out;
}

/** Whether a street's end segment stands at building `i`, so may touch it. */
const endsAt = (st: Model['ss'][number], k: number, i: number) => (k === 0 && st.endB[0] === i) || (k === st.pts.length - 2 && st.endB[1] === i);
const turnAt = (pts: P[], k: number) => angleDiff(bearingOf(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]), bearingOf(pts[k + 1][0] - pts[k][0], pts[k + 1][1] - pts[k][1]));

/** What the layout still gets wrong. */
function faultsOf(m: Model, boxes: Box[], outline: P[] | null, gates: P[]): string[] {
  const faults: string[] = [];
  for (const t of m.ties) {
    const A = boxes[t.a], B = boxes[t.b], a = m.bs[t.a].g.id, b = m.bs[t.b].g.id, dx = B.cx - A.cx, dy = B.cy - A.cy, d = Math.hypot(dx, dy), br = bearingOf(dx, dy);
    if (t.distance !== undefined && Math.abs(d - t.distance) / t.distance > 0.25) faults.push(`${a} to ${b} is ${r1(d)} cells apart, against ${t.distance}`);
    if (t.bearing !== undefined && angleDiff(br, t.bearing) > 45) faults.push(`${b} lies at ${Math.round(br)}° from ${a}, against ${t.bearing}°`);
  }
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const gg = boxGap(boxes[i], boxes[j]);
    if (gg < LEAST - 0.05) faults.push(`${m.bs[i].g.id} and ${m.bs[j].g.id} are ${r1(Math.max(gg, 0))} cells apart${gg < 0 ? ' (they overlap)' : ''}, against the least ${LEAST}`);
  }
  for (const st of m.ss) for (let i = 0; i < boxes.length; i++) {
    if (m.bs[i].area) continue;
    for (let k = 0; k + 1 < st.pts.length; k++) if (!endsAt(st, k, i) && segBoxDist(boxes[i], st.pts[k], st.pts[k + 1]) < st.width / 2 - 0.05) { faults.push(`${m.bs[i].g.id} stands across street ${st.id}`); break; }
  }
  if (outline) {
    const ring = [...outline, outline[0]], flat = outline.flat(), thick = m.wall!;
    m.bs.forEach((b, i) => {
      if (!b.g.outside) return;
      const d = Math.min(...outline.map((p, j) => segBoxDist(boxes[i], p, ring[j + 1]))) - thick / 2;
      if (d <= 0) faults.push(`${b.g.id} stands across the wall`);
      else if (inPoly(flat, boxes[i].cx, boxes[i].cy)) faults.push(`${b.g.id} stands inside the wall, though it is \`outside\``);
      else if (d < WALL_GAP - 0.1) faults.push(`${b.g.id} is ${r1(d)} cells from the wall, against its gap of ${WALL_GAP}`);
    });
  }
  for (const w of m.water) {
    m.bs.forEach((b, i) => { const c = corners(boxes[i]); if (depthInWater(w, boxes[i].cx, boxes[i].cy) > 0 || [...along([...c, c[0]], 0.5)].some(([x, y]) => depthInWater(w, x, y) > 0.1)) faults.push(`${b.g.id} stands in ${w.name}`); });
    if (outline && [...along([...outline, outline[0]], 0.5, m.wall! / 2)].some(([x, y]) => depthInWater(w, x, y) > 0.1)) faults.push(`the wall runs into ${w.name}`);
    for (const st of m.ss) for (const [end, p] of [['starts', st.pts[0]], ['ends', st.pts[st.pts.length - 1]]] as const) if (depthInWater(w, p[0], p[1]) > 0.1) faults.push(`street ${st.id} ${end} in ${w.name}`);
  }
  const asDrawn = (e: (typeof m.sees)[number]['from']) => (typeof e === 'number' ? e : { ...e, x: gates[e.i][0], y: gates[e.i][1] });
  for (const s of m.sees) {
    const [p, q] = sightEnds(boxes, { ...s, from: asDrawn(s.from), to: asDrawn(s.to) });
    m.bs.forEach((b, i) => { if (mayBlock(m, s, i) && segBoxDist(boxes[i], p, q) === 0) faults.push(`${b.g.id} stands between ${s.names[0]} and ${s.names[1]}`); });
  }
  if (m.footprint) {
    const f = m.footprint, edge = polyPts(f, true);
    const beyond = (pts: Iterable<P>) => { let d = 0; for (const [x, y] of pts) if (!inPoly(f, x, y)) d = Math.max(d, nearestOn(edge, x, y).d); return d; };
    const leaves = (what: string, pts: Iterable<P>) => { const d = beyond(pts); if (d > 0.05) faults.push(`${what} leaves the footprint by ${r1(Math.max(d, 0.1))} cells`); };
    m.bs.forEach((b, i) => { const c = corners(boxes[i]); leaves(b.g.id, along([...c, c[0]], 0.5)); });
    for (const st of m.ss) leaves(`street ${st.id}`, along(st.pts, 0.5, st.width / 2));
    if (outline) leaves('the wall', along([...outline, outline[0]], 0.5, m.wall! / 2));
  }
  const crossed = new Map<string, number>();
  for (const [a, b] of streetCrossings(m)) { const k = `${m.ss[a].id} and ${m.ss[b].id}`; crossed.set(k, (crossed.get(k) ?? 0) + 1); }
  for (const [k, n] of crossed) faults.push(`streets ${k} cross${n > 1 ? ` ${n} times` : ''}`);
  for (const st of m.ss) for (let k = 1; k + 1 < st.pts.length; k++) {
    const t = turnAt(st.pts, k);
    if (t > BEND + 10) faults.push(`street ${st.id} turns ${Math.round(t)}° at ${st.stops[k - 1] ? m.bs[st.stops[k - 1].b].g.id : 'its end'}, past its bend of ${BEND}°`);
  }
  return faults;
}

/** A graph laid out from a seed. */
export function layOut(raw: unknown, seed: number): Layout {
  const g = held('settlement graph', raw as Graph, graphFaults(raw as Graph)), m = solve(g, seed), boxes = m.bs.map(b => placeOf(m, b));
  // street ends on other streets snap onto them
  for (const si of m.order) {
    const st = m.ss[si];
    for (const [k, end] of [[0, st.s.from], [st.pts.length - 1, st.s.to]] as const) {
      if (end && 'street' in end) { const o = m.ss.find(s => s.id === end.street)!, q = nearestOn(o.pts, st.pts[k][0], st.pts[k][1]); st.pts[k] = [q.x, q.y]; }
    }
  }
  const lots = fillStreets(m, boxes);
  // the wall round what stands inside, and each gate where its street meets it
  const inside = [...boxes.filter((_, i) => !m.bs[i].g.outside), ...lots.map(f => f.box)];
  const outline = m.wall !== undefined && inside.length ? wallOutline(inside, WALL_GAP + m.wall / 2) : null;
  const gatePts: P[] = m.gates.map(gt => {
    if (!outline) return [gt.x, gt.y];
    const st = gt.street !== undefined ? m.ss[gt.street] : undefined;
    if (st) {
      const atStart = st.gateFrom === gt.i, inner = atStart ? st.pts[1] : st.pts[st.pts.length - 2];
      const [ux, uy] = dirOf(gt.g.bearing), far: P = [inner[0] + (gt.x - inner[0]) * 4 + ux * 50, inner[1] + (gt.y - inner[1]) * 4 + uy * 50];
      const x = crossing(outline, inner, [gt.x, gt.y]) ?? crossing(outline, inner, far);
      if (x) { if (atStart) st.pts[0] = x; else st.pts[st.pts.length - 1] = x; return x; }
    }
    const cx = inside.reduce((s, b) => s + b.cx, 0) / inside.length, cy = inside.reduce((s, b) => s + b.cy, 0) / inside.length, [ux, uy] = dirOf(gt.g.bearing);
    return crossing(outline, [cx, cy], [cx + ux * 1e4, cy + uy * 1e4]) ?? [gt.x, gt.y];
  });
  // a street's free end stays inside the wall: cut where it leaves, a setback short of it
  if (outline) for (const st of m.ss) {
    for (const [k, end, inner] of [[0, st.s.from, 1], [st.pts.length - 1, st.s.to, st.pts.length - 2]] as const) {
      if (end) continue;
      const p = st.pts[k], q = st.pts[inner], x = crossing(outline, q, p);
      if (!x) continue;
      const d = Math.hypot(x[0] - q[0], x[1] - q[1]), back = Math.min(d, m.wall! / 2 + SETBACK + 0.5);
      st.pts[k] = d > 1e-6 ? [x[0] + (q[0] - x[0]) * back / d, x[1] + (q[1] - x[1]) * back / d] : q;
    }
  }
  // the sheet: everything drawn
  const all: P[] = [...boxes.flatMap(corners), ...lots.flatMap(f => corners(f.box)), ...m.ss.flatMap(s => s.pts), ...(outline ?? []), ...gatePts];
  // and the near bank of water close by, so that a river the graph gives is seen
  for (const w of m.water) {
    const near = all.reduce((o, [x, y]) => { const n = nearestOn(w.pts, x, y); return n.d < o.d ? n : o; }, nearestOn(w.pts, all[0][0], all[0][1]));
    if (near.d < w.half + 60) all.push([near.x - w.half, near.y - w.half], [near.x + w.half, near.y + w.half]);
  }
  const x0 = Math.min(...all.map(p => p[0])), y0 = Math.min(...all.map(p => p[1]));
  const x1 = Math.max(...all.map(p => p[0])), y1 = Math.max(...all.map(p => p[1]));
  const ox = Math.floor(x0), oy = Math.floor(y0), cols = Math.ceil(x1 - ox), rows = Math.ceil(y1 - oy);
  const sx = (x: number) => r1(x - ox), sy = (y: number) => r1(y - oy);
  const flat = (pts: P[]) => pts.flatMap(([x, y]) => [sx(x), sy(y)]);
  const faults = faultsOf(m, boxes, outline, gatePts), dashed = (id: string) => id.replace(/[^\w-]+/g, '-');
  if (Math.max(cols, rows) > MAX_SIDE) faults.push(`the sheet would be ${cols}×${rows} cells, over ${MAX_SIDE}: use larger cells`);
  /** A box as a building's entry. It draws the same turned about, so its angle stays within a quarter turn. */
  const turned = (b: Box) => {
    const w = b.hw * 2, h = b.hh * 2;
    let angle = Math.atan2(b.s, b.c) / DEG;
    while (angle > 90) angle -= 180;
    while (angle <= -90) angle += 180;
    return { x: sx(b.cx - w / 2), y: sy(b.cy - h / 2), w: r1(w), h: r1(h), ...(r1(angle) && { angle: r1(angle) }) };
  };
  return {
    cols, rows,
    roads: m.ss.map((st): Road => ({ id: dashed(st.id), kind: st.s.kind ?? 'street', points: flat(st.pts), ...(st.pts.some((_, k) => k > 0 && k + 1 < st.pts.length && turnAt(st.pts, k) > 4) && { curve: 'smooth' as const }) })),
    walls: outline && g.wall ? [{ id: 'wall', kind: g.wall.kind, points: flat(outline), closed: true, gates: gatePts.map(([x, y]) => ({ at: [sx(x), sy(y)] as [number, number], kind: 'gate' as const })) }] : [],
    buildings: [
      ...m.bs.flatMap((b, i) => (b.area ? [] : [{ id: dashed(b.g.id), kind: b.g.kind as BuildingKind, shape: b.g.shape ?? 'rect' as const, ...turned(boxes[i]), label: b.g.id }])),
      ...lots.map(f => ({ id: f.id, kind: f.kind, shape: 'rect' as const, ...turned(f.box) })),
    ],
    areas: m.bs.flatMap((b, i) => (b.area ? [{ id: dashed(b.g.id), kind: b.g.kind as AreaKind, points: flat(corners(boxes[i])), label: b.g.id }] : [])),
    faults,
  };
}
