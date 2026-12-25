/** Turned grids: the floor each covers, and its lines. */
import * as exact from '../shared/exact.ts';
import { DEG } from '../shared/plane.ts';
import { corridorPieces, type Floors } from './floor.ts';
import type { DungeonSpec } from './spec.ts';

export interface TurnedGridGeom {
  /** The floor it covers, as polygons: its rooms, and the corridors that run between two of them. */
  floor: number[][];
  /** Its lines `step` cells apart over that floor, each as x0, y0, x1, y1. */
  lines: (step: number) => [number, number, number, number][];
}

export function turnedGrids(spec: DungeonSpec, l: Floors): TurnedGridGeom[] {
  return (spec.grids ?? []).map(grid => {
    const own = new Set(grid.rooms), rooms = l.rooms.filter(g => own.has(g.room.id));
    const between = l.corridors.filter((_, i) => [spec.corridors[i].from, spec.corridors[i].to].every(e => 'room' in e && own.has(e.room)));
    const floor = [...rooms.map(g => g.outline), ...between.flatMap(corridorPieces)];
    const [ax, ay] = grid.at, a = grid.angle * DEG, ux = exact.cos(a), uy = exact.sin(a);
    // the floor's reach along the grid's own two axes, from the point its lines cross at
    let u0 = Infinity, u1 = -Infinity, v0 = Infinity, v1 = -Infinity;
    for (const p of floor) for (let i = 0; i < p.length; i += 2) {
      const dx = p[i] - ax, dy = p[i + 1] - ay, u = dx * ux + dy * uy, v = dy * ux - dx * uy;
      u0 = Math.min(u0, u); u1 = Math.max(u1, u); v0 = Math.min(v0, v); v1 = Math.max(v1, v);
    }
    const at = (u: number, v: number): [number, number] => [ax + u * ux - v * uy, ay + u * uy + v * ux];
    /** The multiples of `step` from lo to hi. */
    const marks = (lo: number, hi: number, step: number) => {
      const from = Math.ceil(lo / step - 1e-9), to = Math.floor(hi / step + 1e-9);
      return Array.from({ length: Math.max(0, to - from + 1) }, (_, i) => (from + i) * step);
    };
    const lines = (step: number) => [
      ...marks(u0, u1, step).map((u): [number, number, number, number] => [...at(u, v0), ...at(u, v1)]),
      ...marks(v0, v1, step).map((v): [number, number, number, number] => [...at(u0, v), ...at(u1, v)]),
    ];
    return { floor, lines };
  });
}
