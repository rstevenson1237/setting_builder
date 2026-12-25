/**
 * What a sound file can still get wrong once it is drawn: a building over another, in water, across a road or a wall or off
 * the sheet, a gate far from its wall, a label off the sheet.
 */
import type { Issue } from '../shared/shape.ts';
import { inPolygon, nearestOnLine } from '../shared/plane.ts';
import type { Ground } from '../terrain/index.ts';
import { inWater, layoutSettlement, snapToLine } from './layout.ts';
import type { SettlementSpec } from './spec.ts';
import { waterBeneath } from './underlay.ts';

/** The share of a polygon's sample points (every half cell) inside another test. */
function share(poly: number[], test: (x: number, y: number) => boolean): number {
  const xs = poly.filter((_, i) => i % 2 === 0), ys = poly.filter((_, i) => i % 2 === 1);
  let n = 0, hit = 0;
  for (let y = Math.min(...ys) + 0.25; y < Math.max(...ys); y += 0.5) for (let x = Math.min(...xs) + 0.25; x < Math.max(...xs); x += 0.5) {
    if (!inPolygon(poly, x, y)) continue;
    n++;
    if (test(x, y)) hit++;
  }
  return n ? hit / n : 0;
}

/** How much of a line's length (cells) lies inside a polygon. */
function lengthInside(pts: number[], closed: boolean, poly: number[]): number {
  const n = pts.length / 2, step = 0.25;
  let len = 0;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const j = (i + 1) % n, ax = pts[i * 2], ay = pts[i * 2 + 1], dx = pts[j * 2] - ax, dy = pts[j * 2 + 1] - ay, L = Math.hypot(dx, dy), k = Math.ceil(L / step);
    for (let s = 0; s < k; s++) if (inPolygon(poly, ax + dx * (s + 0.5) / k, ay + dy * (s + 0.5) / k)) len += L / k;
  }
  return len;
}

/** What is wrong with a settlement as drawn, over the sheet beneath it where it has one. */
export function lintSettlement(spec: SettlementSpec, ground?: Ground): Issue[] {
  const out: Issue[] = [], l = layoutSettlement(spec), under = ground && waterBeneath(spec, ground);
  const add = (path: string, message: string) => out.push({ path, message });

  l.buildings.forEach((g, i) => {
    const at = `buildings[${i}]`, b = g.building;
    if (g.outline.some((v, j) => (j % 2 ? v < 0 || v > spec.rows : v < 0 || v > spec.cols))) add(at, `${b.id} runs off the sheet`);
    const wet = share(g.outline, (x, y) => inWater(l.water, x, y));
    if (wet > 0.2) add(at, `${b.id} stands in water (${Math.round(wet * 100)}% of it)`);
    else if (under) {
      const sea = share(g.outline, under);
      if (sea > 0.2) add(at, `${b.id} stands in the water of the map under it (${Math.round(sea * 100)}% of it)`);
    }
    const onRoad = l.roads.findIndex(r => r.kind !== 'path' && share(g.outline, (x, y) => nearestOnLine(r.pts, x, y).d < r.width / 2) > 0.2);
    if (onRoad >= 0) add(at, `${b.id} stands across roads[${onRoad}] (a ${l.roads[onRoad].kind})`);
    // a wall that runs through it, but for the kinds that are built into one
    if (!['gatehouse', 'tower', 'keep'].includes(b.kind)) {
      const wi = l.walls.findIndex(w => lengthInside(w.pts, w.closed, g.outline) > 1);
      if (wi >= 0) add(at, `${b.id} stands across walls[${wi}]`);
    }
    for (let j = 0; j < i; j++) {
      const o = l.buildings[j], ob = o.building;
      if (Math.abs(o.cx - g.cx) > (b.w + b.h + ob.w + ob.h) / 2 || Math.abs(o.cy - g.cy) > (b.w + b.h + ob.w + ob.h) / 2) continue;
      if (share(g.outline, (x, y) => inPolygon(o.outline, x, y)) > 0.05) add(at, `${b.id} overlaps ${ob.id} (buildings[${j}])`);
    }
  });
  l.walls.forEach((w, i) => {
    spec.walls[i].gates?.forEach((gt, j) => {
      const s = snapToLine(w.pts, w.closed, gt.at);
      if (Math.hypot(s.x - gt.at[0], s.y - gt.at[1]) > 3) add(`walls[${i}].gates[${j}]`, `the gate is ${Math.round(Math.hypot(s.x - gt.at[0], s.y - gt.at[1]))} cells from its wall (drawn on the wall)`);
    });
  });
  spec.overlay.labels.forEach((lb, i) => { if (lb.x < 0 || lb.y < 0 || lb.x > spec.cols || lb.y > spec.rows) add(`overlay.labels[${i}]`, `"${lb.text}" is off the sheet`); });
  return out;
}
