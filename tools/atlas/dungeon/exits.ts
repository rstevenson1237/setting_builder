/** Where corridors leave the level: where each stops being drawn, and where it starts to fade. */
import * as exact from '../shared/exact.ts';
import { reversed, type P } from '../shared/plane.ts';
import type { Floors } from './floor.ts';
import { FADE } from './levers.ts';
import type { DungeonSpec } from './spec.ts';

export interface ExitGeom {
  text: string; width: number;
  /** Where the corridor stops: the sheet's edge, or its end where that lies on the sheet. */
  edge: P;
  /** Where its fade starts, and the unit direction out from there. */
  from: P; dir: P;
}

/** A path's point `d` along it, no further than its end. */
function pointAt(path: number[], d: number): P {
  let at = 0;
  for (let i = 0; i + 3 < path.length; i += 2) {
    const len = exact.hypot(path[i + 2] - path[i], path[i + 3] - path[i + 1]);
    if (at + len >= d && len > 0) { const t = (d - at) / len; return [path[i] + (path[i + 2] - path[i]) * t, path[i + 1] + (path[i + 3] - path[i + 1]) * t]; }
    at += len;
  }
  return [path[path.length - 2], path[path.length - 1]];
}

/** How far along a path it first comes onto the sheet; null when it never does. */
function onSheet(path: number[], cols: number, rows: number): number | null {
  const inside = (x: number, y: number) => x >= 0 && y >= 0 && x <= cols && y <= rows;
  if (inside(path[0], path[1])) return 0;
  let at = 0;
  for (let i = 0; i + 3 < path.length; i += 2) {
    const [x0, y0, x1, y1] = path.slice(i, i + 4), dx = x1 - x0, dy = y1 - y0, len = exact.hypot(dx, dy);
    if (inside(x1, y1)) {
      // the latest of its entries across the four edges
      const entries = ([[-dx, x0], [dx, cols - x0], [-dy, y0], [dy, rows - y0]] as const).filter(([p]) => p < 0).map(([p, q]) => q / p);
      return at + len * Math.max(0, ...entries);
    }
    at += len;
  }
  return null;
}

export function layoutExits(spec: DungeonSpec, l: Floors): ExitGeom[] {
  return spec.corridors.flatMap((c, i) => ([c.from, c.to] as const).flatMap((e, end) => {
    if (!('at' in e)) return [];
    const { pts, width } = l.corridors[i], path = end ? reversed(pts) : pts, on = onSheet(path, spec.cols, spec.rows);
    if (on === null) return [];
    const edge = pointAt(path, on), from = pointAt(path, on + FADE), dx = edge[0] - from[0], dy = edge[1] - from[1], L = exact.hypot(dx, dy) || 1;
    return [{ text: e.exit.text, width, edge, from, dir: [dx / L, dy / L] as P }];
  }));
}
