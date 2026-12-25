/** What a file that holds can still get wrong once it is drawn. Each finding has the path of the entry it is about, and an id. */
import * as exact from '../shared/exact.ts';
import { overlaps } from '../shared/page.ts';
import { area2, inPolygon, lineLength, nearestOnLine, reversed, samples, segmentCross, selfCrossing, type P } from '../shared/plane.ts';
import type { Issue } from '../shared/shape.ts';
import { doorStand, type DoorGeom } from './doors.ts';
import { ownersAt } from './floor.ts';
import { layoutHulls } from './hulls.ts';
import { roomNames } from './labels.ts';
import { layoutDungeon } from './layout.ts';
import { OPENING, SEVERITY, type Finding } from './levers.ts';
import { marksOf, noteBox, sizesOf } from './marks.ts';
import type { DungeonSpec } from './spec.ts';

const at = ([x, y]: number[]) => `${x.toFixed(1)},${y.toFixed(1)}`;
const cells = (n: number) => `${n} cell${n === 1 ? '' : 's'}`;

/** Whether two doors' openings lie over each other: along one wall, sharing more than a hair of their length, or crossing. */
function openingsMeet(a: DoorGeom, b: DoorGeom): boolean {
  const opening = (d: DoorGeom): [P, P] => { const r = (d.angle * Math.PI) / 180, x = -exact.sin(r) * d.width / 2, y = exact.cos(r) * d.width / 2; return [[d.x - x, d.y - y], [d.x + x, d.y + y]]; };
  const [p0, p1] = opening(a), [q0, q1] = opening(b), ux = (p1[0] - p0[0]) / a.width, uy = (p1[1] - p0[1]) / a.width;
  if (Math.abs(ux * (q1[1] - q0[1]) - uy * (q1[0] - q0[0])) >= 1e-6 * b.width) return !!segmentCross(p0, p1, q0, q1);
  const off = Math.abs((q0[0] - p0[0]) * uy - (q0[1] - p0[1]) * ux), t0 = (q0[0] - p0[0]) * ux + (q0[1] - p0[1]) * uy, t1 = (q1[0] - p0[0]) * ux + (q1[1] - p0[1]) * uy;
  return off < 0.3 && Math.min(a.width, Math.max(t0, t1)) - Math.max(0, Math.min(t0, t1)) > 0.1;
}

export function lintDungeon(spec: DungeonSpec): { errors: Issue[]; warnings: Issue[] } {
  const l = layoutDungeon(spec), marks = marksOf(spec, l), size = sizesOf(1), errors: Issue[] = [], warnings: Issue[] = [];
  const add = (id: Finding, path: string, message: string) => { if (SEVERITY[id] !== 'off') (SEVERITY[id] === 'error' ? errors : warnings).push({ path, message, id }); };
  const inRoom = (x: number, y: number) => l.rooms.some(g => inPolygon(g.outline, x, y));

  l.rooms.forEach(({ room: r, outline }, i) => {
    const crossed = r.shape === 'poly' && selfCrossing(outline), floor = Math.abs(area2(outline)) / 2;
    if (crossed) add('outline-crosses', `rooms[${i}].points`, `the outline crosses itself (walls ${crossed[0]} and ${crossed[1]}); list the corners in order round the room`);
    else if (floor < 0.5) add('no-floor', `rooms[${i}]`, `${r.id} has almost no floor (${floor.toFixed(2)} square cells)`);
    if (r.x < 0 || r.y < 0 || r.x + r.w > spec.cols || r.y + r.h > spec.rows) add('off-sheet', `rooms[${i}]`, `${r.id} runs off the sheet (0,0 to ${spec.cols},${spec.rows})`);
    l.rooms.slice(0, i).forEach(({ room: o, outline: other }) => {
      let n = 0;
      for (let y = Math.floor(Math.max(r.y, o.y)); y < Math.min(r.y + r.h, o.y + o.h); y++) for (let x = Math.floor(Math.max(r.x, o.x)); x < Math.min(r.x + r.w, o.x + o.w); x++) if (inPolygon(outline, x + 0.5, y + 0.5) && inPolygon(other, x + 0.5, y + 0.5)) n++;
      if (n) add('rooms-overlap', `rooms[${i}]`, `${r.id} lies over ${o.id} (${cells(n)})`);
    });
  });

  const roomsOf = spec.corridors.map(c => [c.from, c.to].flatMap(e => ('room' in e ? [e.room] : [])));
  l.corridors.forEach((g, i) => {
    const c = spec.corridors[i], path = `corridors[${i}]`, long = lineLength(g.pts);
    for (const side of ['from', 'to'] as const) {
      const e = c[side], inside = 'at' in e && l.rooms.find(r => inPolygon(r.outline, ...e.at));
      if (inside) add('end-in-room', `${path}.${side}`, `ends at ${at(e.at)}, inside ${inside.room.id} or on its wall; join it to the room, or end it clear of the wall`);
      const own = 'room' in e && l.rooms.find(r => r.room.id === e.room), line = side === 'from' ? g.pts : reversed(g.pts);
      if (own && samples(line, 0.25).some(([x, y]) => { const { along } = nearestOnLine(line, x, y); return along > 0.5 && along < long - 0.5 && inPolygon(own.outline, x, y); }))
        add('reenters-room', `${path}.${side}`, `leaves ${own.room.id} and runs back into it, over the rock between`);
    }
    if (roomsOf[i].length === 2 && exact.hypot(g.ends[0].x - g.ends[1].x, g.ends[0].y - g.ends[1].y) < 0.05) add('way-no-passage', path, `${roomsOf[i].join(' and ')} touch where it runs, so it draws no passage and no opening in their wall; join them with a connection`);
    const line = samples(g.pts, 0.25);
    for (const { room, outline } of l.rooms) if (!roomsOf[i].includes(room.id) && line.some(([x, y]) => inPolygon(outline, x, y))) add('through-room', path, `runs through ${room.id}, which it does not join`);

    l.corridors.slice(0, i).forEach((o, j) => {
      const joins = (p: number, q: number) => [spec.corridors[p].from, spec.corridors[p].to].some(e => 'corridor' in e && e.corridor === spec.corridors[q].id);
      if (joins(i, j) || joins(j, i)) return;
      let cross: P | null = null;
      for (let a = 0; a + 3 < o.pts.length && !cross; a += 2) for (let b = 0; b + 3 < g.pts.length && !cross; b += 2) {
        const x = segmentCross([o.pts[a], o.pts[a + 1]], [o.pts[a + 2], o.pts[a + 3]], [g.pts[b], g.pts[b + 1]], [g.pts[b + 2], g.pts[b + 3]]);
        if (x && !inRoom(...x)) cross = x;
      }
      // corridors that leave one room may join and part there, but then they read as one passage
      if (!roomsOf[i].some(r => roomsOf[j].includes(r))) { if (cross) add('corridors-cross', path, `crosses corridor ${j} at ${at(cross)} with no junction`); return; }
      const together = samples(o.pts, 0.25).filter(([x, y]) => !inRoom(x, y) && nearestOnLine(g.pts, x, y).d < Math.min(o.width, g.width) / 2).length * 0.25;
      if (cross) add('passages-tangle', path, `crosses corridor ${j}, which leaves a room it leaves too, at ${at(cross)}`);
      else if (together > 2) add('passages-tangle', path, `runs together with corridor ${j}, which leaves a room it leaves too, for ${together.toFixed(1)} cells`);
    });
  });

  l.connections.forEach((c, i) => {
    const { a, b, at: asked, kind } = spec.connections[i], path = `connections[${i}]`, what = kind === 'open' ? 'opening' : kind;
    if (!c.wall) { add('way-no-passage', path, `${a} and ${b} share no wall, so the ${what} is not drawn; move one room against the other, or link them with a corridor`); return; }
    const long = exact.hypot(c.wall[1][0] - c.wall[0][0], c.wall[1][1] - c.wall[0][1]);
    if (long < OPENING - 1e-6) add('wall-too-short', path, `the wall ${a} and ${b} share is ${long.toFixed(1)} cells, narrower than the ${what}`);
    if (exact.hypot(asked[0] - c.x, asked[1] - c.y) > 0.75) add('connection-off-wall', `${path}.at`, `${asked.join(',')} is not on the wall ${a} and ${b} share; the ${what} is at ${at([c.x, c.y])}`);
  });
  const doorPath = (d: DoorGeom) => (d.connection !== undefined ? `connections[${d.connection}]` : `corridors[${d.corridor}].doors`);
  l.doors.forEach((d, i) => {
    const on = doorStand(spec, l, d), under = l.doors.slice(0, i).find(o => openingsMeet(o, d)), what = `the ${d.kind} at ${at([d.x, d.y])} stands`;
    if (on === 'open' || on === 'rock') add('door-off-wall', doorPath(d), `${what} ${on === 'open' ? 'in open floor' : 'on rock'}, not on a wall between two floors`);
    if (under) add('doors-stacked', doorPath(d), `${what} on the ${under.kind} of ${doorPath(under)}`);
  });

  if (spec.bounds || spec.areas?.length) {
    // each floor's cells past the level's bounds, and on each area of rock
    const past = new Map<string, number>(), rock = new Map<string, number>(), count = (m: Map<string, number>, key: string) => m.set(key, (m.get(key) ?? 0) + 1);
    for (let y = 0.5; y < spec.rows; y++) for (let x = 0.5; x < spec.cols; x++) {
      const [o] = ownersAt(l, x, y);
      if (!o) continue;
      const path = 'room' in o ? `rooms[${o.room}]` : `corridors[${o.corridor}]`;
      if (spec.bounds && !inPolygon(spec.bounds, x, y)) count(past, path);
      spec.areas?.forEach((a, i) => { if (inPolygon(a.points, x, y)) count(rock, `${path} ${i}`); });
    }
    for (const [path, n] of past) add('outside-bounds', path, `has ${cells(n)} of floor outside the level's bounds`);
    for (const [key, n] of rock) { const [path, i] = key.split(' '); add('in-keep-out', path, `has ${cells(n)} of floor on the rock of areas[${i}]`); }
  }
  layoutHulls(spec, l).forEach((h, i) => {
    for (const id of h.outside) add('outside-hull', `hulls[${i}]`, `${id} is not wholly inside the hull`);
    if (h.ring.some((v, k) => v < 0 || v > (k % 2 ? spec.rows : spec.cols))) add('off-sheet', `hulls[${i}]`, 'the hull runs off the sheet');
  });

  for (const n of roomNames(spec, l, marks, size)) if (!n.placed) add('label-overlap', `rooms[${n.room}]`, `${l.rooms[n.room].room.id}'s name finds no clear place in the room or beside it`);
  marks.exits.forEach((e, i) => {
    const g = l.rooms[e.room], past = e.lines.find(t => { const b = noteBox(t, size.note); return [[b.x, b.y], [b.x + b.w, b.y], [b.x, b.y + b.h], [b.x + b.w, b.y + b.h]].some(([x, y]) => !inPolygon(g.outline, x, y)); });
    if (past) add('note-off-floor', e.mark.path, `the note "${past.text}" runs over ${g.room.id}'s wall; shorten it, or make the room wider`);
    const under = marks.exits.slice(0, i).find(o => exact.hypot(e.mark.x - o.mark.x, e.mark.y - o.mark.y) < 0.6);
    if (under) add('marks-overlap', e.mark.path, `${e.mark.kind} at ${at([e.mark.x, e.mark.y])} is drawn on ${under.mark.path}'s mark; give the exits different sides`);
    const boxes = e.lines.map(t => noteBox(t, size.note)), met = marks.exits.slice(0, i).find(o => o.lines.some(t => boxes.some(b => overlaps(b, noteBox(t, size.note)))));
    if (met) add('label-overlap', e.mark.path, `the note "${e.text}" lies over the note "${met.text}"`);
  });
  for (const s of marks.symbols) if (s.x < 0 || s.y < 0 || s.x > spec.cols || s.y > spec.rows) add('off-sheet', s.path, `${s.kind} at ${at([s.x, s.y])} is off the sheet`);
  return { errors, warnings };
}
