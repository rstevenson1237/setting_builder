/** What a dungeon's map comes to, in cells to a tenth, for its asker to hold against its own tables. */
import { roundTo } from '../shared/round.ts';
import { layoutDungeon } from './layout.ts';
import { marksOf } from './marks.ts';
import type { DungeonSpec, End } from './spec.ts';

type Point = [number, number];
export interface RoomFacts {
  id: string; label: string | null; shape: string;
  box: { x: number; y: number; w: number; h: number };
  /** The doors of its corridors, each with the room at the corridor's other end. */
  doors: { at: Point; to: string | null }[];
  exits: { at: Point; text: string | null }[];
  /** The rooms it shares a wall and a door with; `at` is null where they share no wall. */
  connections: { to: string; at: Point | null; connection: number }[];
}
export interface DungeonFacts { rooms: RoomFacts[]; /** Each corridor's course as drawn. */ corridors: { from: End; to: End; path: number[] }[]; /** The rooms no way reaches. */ unreached: string[] }

export function dungeonFacts(spec: DungeonSpec): DungeonFacts {
  const l = layoutDungeon(spec), rnd = (v: number) => roundTo(v, 0.1), pt = (x: number, y: number): Point => [rnd(x), rnd(y)], { exits } = marksOf(spec, l);
  const roomOf = (e: End) => ('room' in e ? e.room : null);
  const rooms = l.rooms.map(({ room: { id, label = null, shape, x, y, w, h } }, i): RoomFacts => ({
    id, label, shape, box: { x: rnd(x), y: rnd(y), w: rnd(w), h: rnd(h) },
    doors: spec.corridors.flatMap((c, k) => ([[c.from, c.to], [c.to, c.from]] as const).flatMap(([e, other], end) => {
      const p = l.corridors[k].ends[end];
      return roomOf(e) === id && c.doors[end] ? [{ at: pt(p.x, p.y), to: roomOf(other) }] : [];
    })),
    exits: exits.filter(e => e.room === i).map(e => ({ at: pt(e.mark.x, e.mark.y), text: e.text ?? null })),
    connections: l.connections.flatMap(c => { const { a, b } = spec.connections[c.index]; return [[a, b], [b, a]].filter(([r]) => r === id).map(([, to]) => ({ to, at: c.wall && pt(c.x, c.y), connection: c.index })); }),
  }));
  const reached = new Set([...spec.corridors.flatMap(c => [roomOf(c.from), roomOf(c.to)]), ...spec.connections.flatMap(c => [c.a, c.b])]);
  return { rooms, corridors: spec.corridors.map((c, i) => ({ from: c.from, to: c.to, path: l.corridors[i].pts.map(rnd) })), unreached: rooms.filter(r => !reached.has(r.id)).map(r => r.id) };
}
