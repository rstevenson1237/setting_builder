/** Where the rooms' names and the exits' notes are drawn, clear of the symbols and of one another. All is in cells. */
import * as exact from '../shared/exact.ts';
import { overlaps, placeLabels, textBox, type Box } from '../shared/page.ts';
import { inPolygon } from '../shared/plane.ts';
import { ownersAt, type Floors, type RoomGeom } from './floor.ts';
import { noteBox, type Line, type Marks, type Sizes } from './marks.ts';
import type { DungeonSpec } from './spec.ts';

/** A line from one point to another: x0, y0, x1, y1. */
export type Leader = [number, number, number, number];
/** A room's name about its anchor, `scale` times its size. One that found no clear place is not `placed`. */
export interface RoomName { room: number; text: string; x: number; y: number; scale: number; box: Box; placed: boolean; leader?: Leader }
export interface Labels { names: RoomName[]; notes: Line[]; /** The lines from what stands off its room to its place. */ leaders: Leader[]; /** The names and notes with no clear place. */ unplaced: { text: string }[] }

const moved = (b: Box, dx: number, dy: number): Box => ({ ...b, x: b.x + dx, y: b.y + dy });
const symbolBoxes = (marks: Marks, size: number): Box[] => marks.symbols.map(s => ({ x: s.x - size / 2, y: s.y - size / 2, w: size, h: size }));

/** A name is tried at its full size, then at these with its width measured letter by letter. */
const SCALES = [1, 0.85, 0.75];
const tightEms = (text: string) => [...text].reduce((w, c) => w + (/[.,:;'!|Iil]/.test(c) ? 0.32 : /[1jrtf \-]/.test(c) ? 0.5 : /[MWmw]/.test(c) ? 0.95 : 0.68), 0);
/** Kept between a name moved to a wall and the wall; and between the places tried. */
const PAD = 0.2, STEP = 0.25;

/**
 * Each room's name stands at the room's middle. Where it would lie on a symbol, a note or another name it goes to the first clear
 * place by a wall of its room, then to the clear place nearest the middle, then takes a smaller size, and last stands on the rock
 * beside the room with a leader into it.
 */
export function roomNames(spec: DungeonSpec, l: Floors, marks: Marks, size: Sizes): RoomName[] {
  const taken = symbolBoxes(marks, size.symbol), notes = marks.exits.filter(e => !e.outside).flatMap(e => e.lines.map(t => noteBox(t, size.note)));
  const clear = (b: Box, over = false) => !taken.some(t => overlaps(b, t)) && (over || !notes.some(t => overlaps(b, t)));
  const boxOf = (text: string, scale: number, tight: boolean): Box => {
    const b = textBox(text, 0, size.drop * scale, size.room * scale, { bold: true }), w = tightEms(text) * size.room * scale;
    return tight ? { ...b, w, x: -w / 2 } : b;
  };
  const place = (g: RoomGeom, room: number, text: string): RoomName | undefined => {
    const r = g.room, centre: [number, number] = [g.cx, g.cy], tries = [{ scale: 1, tight: false, over: false }, ...SCALES.map(scale => ({ scale, tight: true, over: false })), ...(size.page ? SCALES.map(scale => ({ scale, tight: true, over: true })) : [])];
    for (const { scale, tight, over } of tries) {
      const b = boxOf(text, scale, tight), free = ([x, y]: [number, number]) => clear(moved(b, x, y), over);
      const walls: [number, number][] = [[g.cx, r.y + PAD - b.y], [g.cx, r.y + r.h - PAD - (b.y + b.h)], [r.x + PAD - b.x, g.cy], [r.x + r.w - PAD - (b.x + b.w), g.cy]];
      // in a narrow hall a name overhangs its walls wherever it stands, so by a wall only its middle need be in the room
      const middle = ([x, y]: [number, number]) => inPolygon(g.outline, x + b.x + b.w / 2, y + b.y + b.h / 2);
      const spot = !tight && free(centre) ? centre : [centre, ...walls].find(p => middle(p) && free(p)) ?? within(g, b).find(free);
      if (spot) return { room, text, x: spot[0], y: spot[1], scale, box: moved(b, ...spot), placed: true };
    }
    return undefined;
  };
  const out: RoomName[] = [];
  l.rooms.forEach((g, room) => {
    const text = g.room.label;
    if (!text) return;
    const name = place(g, room, text);
    if (name) taken.push(name.box);
    out.push(name ?? { room, text, x: g.cx, y: g.cy, scale: 1, box: moved(boxOf(text, 1, false), g.cx, g.cy), placed: false });
  });
  out.forEach((name, i) => {
    if (name.placed) return;
    const b = boxOf(name.text, 1, false), spot = beside(spec, l, l.rooms[name.room], b, clear);
    if (spot) out[i] = { ...name, x: spot.at[0], y: spot.at[1], box: moved(b, ...spot.at), placed: true, leader: spot.leader };
    taken.push(out[i].box);
  });
  return out;
}

/** The places over a room where the whole of a box lies on its floor, nearest its middle first. */
function within(g: RoomGeom, b: Box): [number, number][] {
  const r = g.room, spots: [number, number][] = [];
  const whole = (x: number, y: number) => [0, 0.5, 1].every(fx => [0, 0.5, 1].every(fy => inPolygon(g.outline, x + b.x - PAD + fx * (b.w + 2 * PAD), y + b.y - PAD + fy * (b.h + 2 * PAD))));
  for (let i = -Math.ceil(r.w / STEP); i <= r.w / STEP; i++) for (let j = -Math.ceil(r.h / STEP); j <= r.h / STEP; j++) if (whole(g.cx + i * STEP, g.cy + j * STEP)) spots.push([g.cx + i * STEP, g.cy + j * STEP]);
  const far = ([x, y]: [number, number]) => exact.hypot(x - g.cx, y - g.cy);
  return spots.sort((a, b) => far(a) - far(b));
}

/** A clear place beside a room: off every floor, on the sheet and as near as it can stand, with a leader into the room that crosses no other floor. */
function beside(spec: DungeonSpec, l: Floors, g: RoomGeom, box: Box, clear: (b: Box) => boolean): { at: [number, number]; leader: Leader } | undefined {
  const r = g.room, { w, h } = box, floor = (x: number, y: number) => ownersAt(l, x, y).length > 0;
  const onFloor = (b: Box) => {
    const nx = Math.max(2, Math.ceil(w / 0.4)), ny = Math.max(2, Math.ceil(h / 0.4));
    for (let i = 0; i <= nx; i++) for (let j = 0; j <= ny; j++) if (floor(b.x + (i / nx) * w, b.y + (j / ny) * h)) return true;
    return false;
  };
  const leaderOf = (b: Box): Leader | undefined => {
    const cx = b.x + w / 2, cy = b.y + h / 2, L = exact.hypot(g.cx - cx, g.cy - cy) || 1, dx = (g.cx - cx) / L, dy = (g.cy - cy) / L, INTO = 0.4;
    const from = Math.min(Math.abs(dx) > 1e-9 ? w / 2 / Math.abs(dx) : Infinity, Math.abs(dy) > 1e-9 ? h / 2 / Math.abs(dy) : Infinity);
    for (let t = from; t <= L; t += 0.05) {
      const x = cx + dx * t, y = cy + dy * t;
      if (inPolygon(g.outline, x, y)) return [cx + dx * from, cy + dy * from, x + dx * INTO, y + dy * INTO];
      if (floor(x, y)) return undefined;
    }
    return undefined;
  };
  for (const gap of [0.5, 1, 1.75, 2.75, 4].map(f => f * h)) {
    // along each side of the room, the places level with its middle first
    const spots: { b: Box; off: number }[] = [];
    for (let s = -Math.ceil((r.w + w) / 2 / STEP); s <= (r.w + w) / 2 / STEP; s++) for (const y of [r.y - gap - h, r.y + r.h + gap]) spots.push({ b: { x: r.x + r.w / 2 + s * STEP - w / 2, y, w, h }, off: Math.abs(s) });
    for (let s = -Math.ceil((r.h + h) / 2 / STEP); s <= (r.h + h) / 2 / STEP; s++) for (const x of [r.x - gap - w, r.x + r.w + gap]) spots.push({ b: { x, y: r.y + r.h / 2 + s * STEP - h / 2, w, h }, off: Math.abs(s) });
    for (const { b } of spots.sort((p, q) => p.off - q.off)) {
      if (b.x < 0 || b.y < 0 || b.x + w > spec.cols || b.y + h > spec.rows || !clear(b) || onFloor(b)) continue;
      const leader = leaderOf(b);
      if (leader) return { at: [b.x - box.x, b.y - box.y], leader };
    }
  }
  return undefined;
}

/** Every name and note in its place. On a page a note moves clear of the rest, and one its room cannot hold stands outside with a leader to its mark. */
export function layoutLabels(spec: DungeonSpec, l: Floors, marks: Marks, size: Sizes): Labels {
  const names = roomNames(spec, l, marks, size), unplaced = names.filter(n => !n.placed).map(n => ({ text: n.text })), taken = [...symbolBoxes(marks, size.symbol), ...names.map(n => n.box)];
  const held = marks.exits.filter(e => e.lines.length).map(e => {
    const bs = e.lines.map(t => noteBox(t, size.note)), x = Math.min(...bs.map(b => b.x)), y = Math.min(...bs.map(b => b.y));
    return { ...e, box: { x, y, w: Math.max(...bs.map(b => b.x + b.w)) - x, h: Math.max(...bs.map(b => b.y + b.h)) - y } };
  });
  const roomLeaders = names.flatMap(n => (n.leader ? [n.leader] : []));
  if (!size.page) return { names, notes: held.flatMap(e => e.lines), leaders: roomLeaders, unplaced };
  const to = new Map<ExitNote, [number, number]>(), leaders: Leader[] = [], lost = new Set<ExitNote>(), inside = held.filter(e => !e.outside);
  type ExitNote = (typeof held)[number];
  placeLabels(inside.map(e => ({ x: 0, y: 0, box: e.box, clear: 0 })), taken, { x: 0, y: 0, w: spec.cols, h: spec.rows }, size.gap).forEach((p, i) => {
    to.set(inside[i], [p.x, p.y]);
    taken.push(moved(inside[i].box, p.x, p.y));
    if (!p.placed) lost.add(inside[i]);
  });
  for (const e of held.filter(q => q.outside)) {
    const b = around(spec, l, e, e.box, taken, size);
    taken.push(b ?? e.box);
    if (!b) { lost.add(e); continue; }
    to.set(e, [b.x - e.box.x, b.y - e.box.y]);
    // from the mark's edge to the nearest point of the note
    const { x, y } = e.mark, nx = Math.max(b.x, Math.min(b.x + b.w, x)), ny = Math.max(b.y, Math.min(b.y + b.h, y)), d = Math.hypot(nx - x, ny - y), r = size.symbol / 2;
    if (d > r) leaders.push([x + ((nx - x) / d) * r, y + ((ny - y) / d) * r, nx, ny]);
  }
  return {
    names, leaders: [...leaders, ...roomLeaders], unplaced: [...unplaced, ...held.filter(e => lost.has(e)).flatMap(e => e.lines.map(t => ({ text: t.text })))],
    notes: held.flatMap(e => { const [dx, dy] = to.get(e) ?? [0, 0]; return e.lines.map(t => ({ ...t, x: t.x + dx, y: t.y + dy })); }),
  };
}

/** A clear place for a note round its mark, on the rock where it can be and never on another floor than its room's. */
function around(spec: DungeonSpec, l: Floors, e: { room: number; mark: { x: number; y: number } }, { w, h }: Box, taken: Box[], size: Sizes): Box | undefined {
  // 0 over rock, 1 over its own room, 2 over another floor
  const cost = (b: Box) => Math.max(...[0, 0.5, 1].flatMap(fx => [0, 0.5, 1].map(fy => { const at = ownersAt(l, b.x + fx * w, b.y + fy * h); return at.some(o => !('room' in o && o.room === e.room)) ? 2 : at.length ? 1 : 0; })));
  for (const r of [0.6, 0.9, 1.3, 1.8, 2.5, 3.4, 4.5]) {
    let best: { b: Box; c: number } | undefined;
    for (let s = 0; s < 16 && best?.c !== 0; s++) {
      const a = (s * Math.PI) / 8, dx = Math.cos(a), dy = Math.sin(a);
      const reach = r * size.symbol + Math.min(Math.abs(dx) > 1e-9 ? w / 2 / Math.abs(dx) : Infinity, Math.abs(dy) > 1e-9 ? h / 2 / Math.abs(dy) : Infinity);
      const b: Box = { x: e.mark.x + dx * reach - w / 2, y: e.mark.y + dy * reach - h / 2, w, h };
      if (b.x < 0 || b.y < 0 || b.x + w > spec.cols || b.y + h > spec.rows || taken.some(t => overlaps(b, t, size.gap))) continue;
      const c = cost(b);
      if (c < 2 && (!best || c < best.c)) best = { b, c };
    }
    if (best) return best.b;
  }
  return undefined;
}
