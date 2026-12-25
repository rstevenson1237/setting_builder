/** What a sheet's ground is, read back in numbers. Positions and lengths are in squares to a tenth, heights in whole contour steps, shares in whole percent. */
import * as exact from '../shared/exact.ts';
import { lineLength } from '../shared/plane.ts';
import { percentShares, roundTo } from '../shared/round.ts';
import { simplifyLine } from '../shared/trace.ts';
import { samplesIn } from './areas.ts';
import { FEET, PROMINENCE, SLOPE, TERRAINS, type Terrain } from './levers.ts';
import type { Field } from './generate.ts';
import type { TerrainSpec } from './spec.ts';
import { around } from './ways.ts';

type Point = [number, number];
export interface Share { terrain: Terrain; share: number }
export interface Spot { terrain: Terrain; height: number; slope: 'flat' | 'gentle' | 'steep' | 'cliff' }
interface Line { points: Point[]; length: number }
interface Summit { height: number; at: Point }
export interface Features { rivers: Line[]; roads: Line[]; hilltops: Summit[]; hollows: Summit[]; highest: number }

const tenth = (v: number) => roundTo(v, 0.1);

/** The terrains of some samples, the most common first. */
export function sharesOf(f: Field, samples: number[]): Share[] {
  const count = new Array<number>(TERRAINS.length).fill(0);
  for (const n of samples) count[f.terrain[n]]++;
  return percentShares(TERRAINS.map((t, i): [Terrain, number] => [t, count[i]]).filter(([, c]) => c)).map(([terrain, share]) => ({ terrain, share })).sort((a, b) => b.share - a.share);
}

/** The ground at a point: its terrain, its height, and its slope across one square. */
export function spotAt(m: TerrainSpec, f: Field, [x, y]: Point): Spot {
  if (!(x >= 0 && x <= m.cols && y >= 0 && y <= m.rows)) throw new Error(`${x},${y} is off the sheet (0 to ${m.cols} by 0 to ${m.rows})`);
  const { res, w, h } = f, top = m.topo.maxElevation;
  const sample = (i: number, j: number) => f.height[Math.min(h - 1, Math.max(0, j)) * w + Math.min(w - 1, Math.max(0, i))];
  const height = (px: number, py: number): number => {
    const u = px * res - 0.5, v = py * res - 0.5, i = Math.floor(u), j = Math.floor(v), fx = u - i, fy = v - j;
    return top * ((sample(i, j) * (1 - fx) + sample(i + 1, j) * fx) * (1 - fy) + (sample(i, j + 1) * (1 - fx) + sample(i + 1, j + 1) * fx) * fy);
  };
  const x0 = Math.max(0, x - 0.5), x1 = Math.min(m.cols, x + 0.5), y0 = Math.max(0, y - 0.5), y1 = Math.min(m.rows, y + 0.5);
  const rise = exact.hypot((height(x1, y) - height(x0, y)) / (x1 - x0), (height(x, y1) - height(x, y0)) / (y1 - y0));
  const slope = (rise * FEET[m.topo.unit]) / (m.scale.perCell * FEET[m.scale.unit]);
  return {
    terrain: TERRAINS[f.terrain[Math.min(h - 1, Math.floor(y * res)) * w + Math.min(w - 1, Math.floor(x * res))]], height: roundTo(height(x, y), m.topo.interval),
    slope: slope < SLOPE.flat ? 'flat' : slope < SLOPE.gentle ? 'gentle' : slope < SLOPE.steep ? 'steep' : 'cliff',
  };
}

/**
 * Every summit of a grid `cols` wide, and how far down from it one must go before climbing to higher ground (from the highest, to the lowest
 * cell). Cells are taken from the highest and joined to those already taken; where two pieces of ground meet, the lower summit's is settled.
 * Equal cells are taken in reading order, so a plateau is one summit.
 */
function summits(v: Float64Array, cols: number): { n: number; prominence: number }[] {
  const order = Array.from(v.keys()).sort((a, b) => v[b] - v[a] || a - b), parent = new Int32Array(v.length).fill(-1), peak = new Int32Array(v.length), out: { n: number; prominence: number }[] = [];
  const find = (n: number): number => { while (parent[n] !== n) { parent[n] = parent[parent[n]]; n = parent[n]; } return n; };
  for (const n of order) {
    parent[n] = n; peak[n] = n;
    around(n, cols, v.length / cols, m => {
      if (parent[m] < 0) return;
      const a = find(n), b = find(m);
      if (a === b) return;
      const keep = v[peak[a]] > v[peak[b]] || (v[peak[a]] === v[peak[b]] && peak[a] < peak[b]) ? a : b, lose = keep === a ? b : a;
      out.push({ n: peak[lose], prominence: v[peak[lose]] - v[n] });
      parent[lose] = keep;
    });
  }
  out.push({ n: peak[find(order[0])], prominence: v[order[0]] - v[order.at(-1)!] });
  return out;
}

/** A sheet's rivers (the required first), roads, hilltops from the highest, hollows of dry ground from the lowest, and its highest ground. */
export function features(m: TerrainSpec, f: Field): Features {
  const { cols, rows, topo: { maxElevation: top, interval } } = m, r = f.res, mean = new Float64Array(cols * rows);
  for (let y = 0; y < rows; y++) for (let x = 0; x < cols; x++) {
    let s = 0;
    for (let j = y * r; j < (y + 1) * r; j++) for (let i = x * r; i < (x + 1) * r; i++) s += f.height[j * f.w + i];
    mean[y * cols + x] = (s / (r * r)) * top;
  }
  const line = ({ pts }: { pts: number[] }): Line => {
    const thin = simplifyLine({ pts, closed: false }, 0.25).pts;
    return { points: Array.from({ length: thin.length / 2 }, (_, i): Point => [tenth(thin[i * 2]), tenth(thin[i * 2 + 1])]), length: tenth(lineLength(pts)) };
  };
  const listed = (found: ReturnType<typeof summits>, up: 1 | -1): Summit[] => found
    .filter(s => s.prominence >= PROMINENCE * interval - 1e-9 && (up === 1 || roundTo(mean[s.n], interval) > 0))
    .sort((a, b) => up * (mean[b.n] - mean[a.n]) || b.prominence - a.prominence || a.n - b.n)
    .map(({ n }) => ({ height: roundTo(mean[n], interval), at: [(n % cols) + 0.5, Math.floor(n / cols) + 0.5] }));
  return {
    rivers: [...f.rivers.filter(v => v.id !== undefined), ...f.rivers.filter(v => v.id === undefined)].map(line), roads: f.roads.map(line),
    hilltops: listed(summits(mean, cols), 1), hollows: listed(summits(mean.map(v => -v), cols), -1), highest: roundTo(f.height.reduce((a, b) => (b > a ? b : a), 0) * top, interval),
  };
}

/** The ground at each point asked for and over each outline (flat x,y pairs); with neither, the sheet's features. */
export function facts(m: TerrainSpec, f: Field, { at, areas }: { at: Point[]; areas: number[][] }): { points?: Spot[]; areas?: Share[][]; features?: Features } {
  if (!at.length && !areas.length) return { features: features(m, f) };
  return { points: at.map(p => spotAt(m, f, p)), areas: areas.map(poly => sharesOf(f, samplesIn(f, { poly }))) };
}
