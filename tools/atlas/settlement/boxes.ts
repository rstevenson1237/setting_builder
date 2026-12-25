/** The plane geometry a settlement is laid out with: turned boxes, lines of points and convex outlines. Angles are degrees clockwise, y down. */
import { DEG, type P } from '../shared/plane.ts';

/** A building's oriented box: its centre, half-sizes, and the cos and sin of its angle. */
export interface Box { cx: number; cy: number; hw: number; hh: number; c: number; s: number; r: number }
export const boxOf = (cx: number, cy: number, w: number, h: number, angle: number): Box => {
  const c = Math.cos(angle * DEG), s = Math.sin(angle * DEG);
  return { cx, cy, hw: w / 2, hh: h / 2, c, s, r: Math.hypot(w, h) / 2 };
};
export const corners = (b: Box): P[] => [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => [b.cx + u * b.hw * b.c - v * b.hh * b.s, b.cy + u * b.hw * b.s + v * b.hh * b.c] as P);

/** The gap between two boxes along the axis that separates them most (negative: they overlap by that much). */
export function boxGap(a: Box, b: Box): number {
  const dx = b.cx - a.cx, dy = b.cy - a.cy;
  let best = -Infinity;
  for (const [ux, uy] of [[a.c, a.s], [-a.s, a.c], [b.c, b.s], [-b.s, b.c]]) {
    const ra = a.hw * Math.abs(a.c * ux + a.s * uy) + a.hh * Math.abs(-a.s * ux + a.c * uy);
    const rb = b.hw * Math.abs(b.c * ux + b.s * uy) + b.hh * Math.abs(-b.s * ux + b.c * uy);
    const g = Math.abs(dx * ux + dy * uy) - ra - rb;
    if (g > best) best = g;
  }
  return best;
}

/** The distance from a segment to a box (0 when the segment touches or crosses it). */
export function segBoxDist(b: Box, p: P, q: P): number {
  // into the box's own frame
  const loc = (x: number, y: number): P => { const dx = x - b.cx, dy = y - b.cy; return [dx * b.c + dy * b.s, -dx * b.s + dy * b.c]; };
  const [ax, ay] = loc(p[0], p[1]), [bx, by] = loc(q[0], q[1]);
  // does the segment meet the box? (Liang–Barsky)
  let t0 = 0, t1 = 1;
  const dx = bx - ax, dy = by - ay;
  const clip = (pp: number, qq: number) => { if (pp === 0) return qq >= 0; const t = qq / pp; if (pp < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; } return true; };
  if (clip(-dx, ax + b.hw) && clip(dx, b.hw - ax) && clip(-dy, ay + b.hh) && clip(dy, b.hh - ay) && t0 <= t1) return 0;
  const ptBox = (x: number, y: number) => Math.hypot(Math.max(Math.abs(x) - b.hw, 0), Math.max(Math.abs(y) - b.hh, 0));
  const ptSeg = (x: number, y: number) => { const L = dx * dx + dy * dy, t = L ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L)) : 0; return Math.hypot(ax + dx * t - x, ay + dy * t - y); };
  return Math.min(ptBox(ax, ay), ptBox(bx, by), ptSeg(-b.hw, -b.hh), ptSeg(b.hw, -b.hh), ptSeg(b.hw, b.hh), ptSeg(-b.hw, b.hh));
}

export const nearestOn = (pts: P[], x: number, y: number): { x: number; y: number; d: number } => {
  let best = { x: pts[0][0], y: pts[0][1], d: Infinity };
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], dx = bx - ax, dy = by - ay, L = dx * dx + dy * dy;
    const t = L ? Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / L)) : 0, px = ax + dx * t, py = ay + dy * t, d = Math.hypot(px - x, py - y);
    if (d < best.d) best = { x: px, y: py, d };
  }
  return best;
};

/** The convex hull of points (clockwise in screen space). */
export function hull(pts: P[]): P[] {
  const p = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (p.length < 3) return p;
  const cr = (o: P, a: P, b: P) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lo: P[] = [], up: P[] = [];
  for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (const q of p.slice().reverse()) { while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}

/** How far a box stands from a convex polygon, along the axis that separates them most (negative: they overlap by that much). */
export function hullGap(poly: P[], b: Box): number {
  const cs = corners(b);
  let best = -Infinity;
  const axis = (ux: number, uy: number) => {
    let a0 = Infinity, a1 = -Infinity, b0 = Infinity, b1 = -Infinity;
    for (const [x, y] of poly) { const d = x * ux + y * uy; if (d < a0) a0 = d; if (d > a1) a1 = d; }
    for (const [x, y] of cs) { const d = x * ux + y * uy; if (d < b0) b0 = d; if (d > b1) b1 = d; }
    best = Math.max(best, b0 - a1, a0 - b1);
  };
  axis(b.c, b.s); axis(-b.s, b.c);
  for (let i = 0; i < poly.length; i++) {
    const [ax, ay] = poly[i], [bx, by] = poly[(i + 1) % poly.length], L = Math.hypot(bx - ax, by - ay);
    if (L > 1e-9) axis((by - ay) / L, -(bx - ax) / L);
  }
  return best;
}

/** How deep a point lies in a convex polygon (clockwise on the sheet) moved out by `by`; 0 or less outside it. */
export function depthIn(poly: P[], by: number, x: number, y: number): number {
  let d = -Infinity;
  for (let i = 0; i < poly.length; i++) {
    const [ax, ay] = poly[i], [bx, by2] = poly[(i + 1) % poly.length], L = Math.hypot(bx - ax, by2 - ay);
    if (L > 1e-9) d = Math.max(d, ((x - ax) * (by2 - ay) - (y - ay) * (bx - ax)) / L);
  }
  return by - d;
}

/** Points along a line of points, no further than `step` apart, both its sides `half` out when it has a width. */
export function* along(pts: P[], step: number, half = 0): Generator<P> {
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, ay] = pts[i], [bx, by] = pts[i + 1], L = Math.hypot(bx - ax, by - ay);
    if (L < 1e-9) continue;
    const n = Math.max(1, Math.ceil(L / step)), nx = -(by - ay) / L * half, ny = (bx - ax) / L * half;
    for (let k = i ? 1 : 0; k <= n; k++) {
      const x = ax + (bx - ax) * k / n, y = ay + (by - ay) * k / n;
      if (half) { yield [x + nx, y + ny]; yield [x - nx, y - ny]; } else yield [x, y];
    }
  }
}

/** Bearing (degrees clockwise from north) as a unit vector, y down. */
export const dirOf = (bearing: number): P => [Math.sin(bearing * DEG), -Math.cos(bearing * DEG)];
export const bearingOf = (dx: number, dy: number) => ((Math.atan2(dx, -dy) / DEG) + 360) % 360;
export const angleDiff = (a: number, b: number) => { const d = Math.abs(((a - b) % 360 + 360) % 360); return d > 180 ? 360 - d : d; };

export function inPoly(poly: number[], x: number, y: number): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 2; i < poly.length; j = i, i += 2) {
    const xi = poly[i], yi = poly[i + 1], xj = poly[j], yj = poly[j + 1];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
/** x,y pairs as points; `close` ends them where they start. */
export const polyPts = (p: number[], close = false): P[] => { const o: P[] = []; for (let i = 0; i + 1 < p.length; i += 2) o.push([p[i], p[i + 1]]); if (close && o.length) o.push(o[0]); return o; };
