/**
 * A settlement's geometry, from its file alone: building outlines turned by their angle, road and water centre lines
 * (smoothed where asked), walls with their towers and gates, the bridges where roads cross water and the trees a wood or
 * an orchard scatters.
 */
import { idSeed, rng } from '../shared/rng.ts';
import { chaikin } from '../shared/trace.ts';
import { boxOutline, inPolygon, nearestOnLine, type P } from '../shared/plane.ts';
import { GATE_WIDTH_FT, ROAD_WIDTH_FT, TOWER_FT, TREE_FT, WALL_WIDTH_FT, WATER_WIDTH_FT } from './levers.ts';
import { isLine, type Building, type GateKind, type RoadKind, type SettlementSpec, type TowerShape, type WallKind, type WaterKind } from './spec.ts';

export interface BuildingGeom {
  building: Building; index: number;
  /** The outline in site cells, turned. */
  outline: number[];
  /** Its box, turned. */
  box: number[];
  cx: number; cy: number;
}
export interface LineGeom { index: number; kind: RoadKind | WaterKind; pts: number[]; width: number; closed: boolean }
export interface WaterGeom extends LineGeom { kind: WaterKind; area: boolean }
export interface TowerGeom { x: number; y: number; shape: TowerShape; size: number; angle: number }
/** A tree of a wood or an orchard; `size` cells across. */
export interface Tree { kind: 'tree' | 'conifer'; x: number; y: number; size: number }
export interface GateGeom { kind: GateKind; x: number; y: number; angle: number; width: number; outward: P }
export interface WallGeom { index: number; kind: WallKind; pts: number[]; closed: boolean; thickness: number; towers: TowerGeom[]; gates: GateGeom[] }
export interface BridgeGeom { road: number; x0: number; y0: number; x1: number; y1: number; width: number }

export interface SettlementLayout {
  buildings: BuildingGeom[];
  roads: LineGeom[];
  water: WaterGeom[];
  walls: WallGeom[];
  bridges: BridgeGeom[];
  trees: Tree[];
}

const DEG = Math.PI / 180;

/** Turn x,y pairs by `angle` degrees about a point. */
function rotatePts(pts: number[], angle: number, cx: number, cy: number): number[] {
  if (!angle) return pts.slice();
  const c = Math.cos(angle * DEG), s = Math.sin(angle * DEG), out: number[] = [];
  for (let i = 0; i < pts.length; i += 2) { const dx = pts[i] - cx, dy = pts[i + 1] - cy; out.push(cx + dx * c - dy * s, cy + dx * s + dy * c); }
  return out;
}


/** A building's outline before turning, in site cells. */
const footprint = (b: Building): number[] => boxOutline(b.shape, b);

const roadWidth = (spec: SettlementSpec, r: { kind: RoadKind; width?: number }) => r.width ?? Math.max(0.3, ROAD_WIDTH_FT[r.kind] / spec.scale.perCell);

const closedLine = (p: number[]) => p.length >= 6 && Math.abs(p[0] - p[p.length - 2]) < 1e-9 && Math.abs(p[1] - p[p.length - 1]) < 1e-9;
const smooth = (p: number[], closed: boolean, passes = 3) => chaikin({ pts: p, closed }, passes).pts;

/** The point on a polyline nearest `at`, and the direction of its segment there (degrees). */
export function snapToLine(pts: number[], closed: boolean, at: P): { x: number; y: number; angle: number; along: number } {
  const ring = closed ? [...pts, pts[0], pts[1]] : pts, n = nearestOnLine(ring, at[0], at[1]), i = n.seg * 2;
  return { x: n.x, y: n.y, angle: Math.atan2(ring[i + 3] - ring[i + 1], ring[i + 2] - ring[i]) / DEG, along: n.along };
}

/** Points every `step` along a polyline with the direction there, starting `start` in. */
function along(pts: number[], step: number, start = 0): { x: number; y: number; angle: number }[] {
  const out: { x: number; y: number; angle: number }[] = [];
  let carry = start;
  for (let i = 0; i + 3 < pts.length; i += 2) {
    const dx = pts[i + 2] - pts[i], dy = pts[i + 3] - pts[i + 1], len = Math.hypot(dx, dy);
    if (!len) continue;
    let t = carry;
    for (; t <= len + 1e-9; t += step) out.push({ x: pts[i] + (dx * t) / len, y: pts[i + 1] + (dy * t) / len, angle: Math.atan2(dy, dx) / DEG });
    carry = t - len;
  }
  return out;
}

/** The centroid of a ring (its vertex average, enough to tell the inside from the outside of a wall). */
const centroid = (p: number[]): P => { let x = 0, y = 0; for (let i = 0; i < p.length; i += 2) { x += p[i]; y += p[i + 1]; } return [(2 * x) / p.length, (2 * y) / p.length]; };

function wallGeom(spec: SettlementSpec, index: number): WallGeom {
  const w = spec.walls[index], closed = !!w.closed, pts = w.points.slice(), thickness = Math.max(0.2, WALL_WIDTH_FT[w.kind] / spec.scale.perCell);
  const size = Math.max(1, TOWER_FT / spec.scale.perCell), shape = w.towers?.shape ?? 'round', n = pts.length / 2;
  // a tower stands at each point, turned with the run that leaves it (the last of an open wall with the run that comes to it)
  const towers: TowerGeom[] = !w.towers ? [] : Array.from({ length: n }, (_, i) => {
    const from = closed || i < n - 1 ? i : i - 1, to = (from + 1) % n;
    return { x: pts[2 * i], y: pts[2 * i + 1], shape, size, angle: Math.atan2(pts[2 * to + 1] - pts[2 * from + 1], pts[2 * to] - pts[2 * from]) / DEG };
  });
  const [mx, my] = closed ? centroid(pts) : [NaN, NaN];
  const gates: GateGeom[] = (w.gates ?? []).map(g => {
    const s = snapToLine(pts, closed, g.at), width = Math.max(0.6, GATE_WIDTH_FT[g.kind] / spec.scale.perCell);
    let nx = -Math.sin(s.angle * DEG), ny = Math.cos(s.angle * DEG);
    if (closed && (s.x - mx) * nx + (s.y - my) * ny < 0) { nx = -nx; ny = -ny; }
    return { kind: g.kind, x: s.x, y: s.y, angle: s.angle, width, outward: [nx, ny] };
  });
  // twin towers flank a gatehouse; towers that fall in an opening go
  const kept = towers.filter(tw => !gates.some(g => g.kind !== 'postern' && Math.hypot(tw.x - g.x, tw.y - g.y) < g.width / 2 + tw.size * 0.4));
  for (const g of gates) if (g.kind === 'gatehouse') {
    const dx = Math.cos(g.angle * DEG), dy = Math.sin(g.angle * DEG), off = g.width / 2 + size / 2;
    for (const sg of [-1, 1]) kept.push({ x: g.x + sg * off * dx + g.outward[0] * size * 0.25, y: g.y + sg * off * dy + g.outward[1] * size * 0.25, shape, size, angle: g.angle });
  }
  return { index, kind: w.kind, pts, closed, thickness, towers: kept, gates };
}

/** Whether a site point is in water (on a river's ribbon or inside a pond, lake or sea). */
export function inWater(water: WaterGeom[], x: number, y: number): boolean {
  return water.some(w => (w.area ? inPolygon(w.pts, x, y) : nearestOnLine(w.closed ? [...w.pts, w.pts[0], w.pts[1]] : w.pts, x, y).d < w.width / 2));
}

function bridgesOf(roads: LineGeom[], water: WaterGeom[]): BridgeGeom[] {
  const out: BridgeGeom[] = [];
  for (const r of roads) {
    const step = 0.2, pts = along(r.pts, step);
    let run: typeof pts = [];
    const flush = () => {
      if (run.length) {
        const a = run[0], b = run[run.length - 1], len = Math.hypot(b.x - a.x, b.y - a.y) || step, ux = (b.x - a.x) / len || Math.cos(a.angle * DEG), uy = (b.y - a.y) / len || Math.sin(a.angle * DEG), ext = 0.5;
        out.push({ road: r.index, x0: a.x - ux * ext, y0: a.y - uy * ext, x1: b.x + ux * ext, y1: b.y + uy * ext, width: r.width + 0.3 });
      }
      run = [];
    };
    for (const p of pts) { if (inWater(water, p.x, p.y)) run.push(p); else flush(); }
    flush();
  }
  return out;
}

/** Trees spread over the woods and orchards, from each area's id (or index) so they stay put when other things change. */
function areaTrees(spec: SettlementSpec): Tree[] {
  const out: Tree[] = [], per = spec.scale.perCell;
  spec.areas.forEach((a, i) => {
    if (a.kind !== 'wood' && a.kind !== 'orchard') return;
    const xs = a.points.filter((_, j) => j % 2 === 0), ys = a.points.filter((_, j) => j % 2 === 1);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), rand = rng(idSeed(a.id ?? `area-${i}`));
    if (a.kind === 'orchard') {
      const gap = Math.max(1, 18 / per);
      for (let y = y0 + gap / 2; y < y1; y += gap) for (let x = x0 + gap / 2; x < x1; x += gap) if (inPolygon(a.points, x, y)) out.push({ kind: 'tree', x, y, size: (11 / per) * (0.85 + rand() * 0.3) });
      return;
    }
    // a wood: crowns on a jittered grid, now and then a conifer, fewer where the grid would be very fine
    const crown = TREE_FT / per, gap = Math.max(0.8, crown * 0.8), cap = 3000;
    for (let y = y0 + gap / 2; y < y1 && out.length < cap; y += gap) for (let x = x0 + gap / 2; x < x1 && out.length < cap; x += gap) {
      const px = x + (rand() - 0.5) * gap * 0.8, py = y + (rand() - 0.5) * gap * 0.8;
      if (inPolygon(a.points, px, py)) out.push({ kind: rand() < 0.25 ? 'conifer' : 'tree', x: px, y: py, size: crown * (0.75 + rand() * 0.5) });
    }
  });
  return out;
}

/** Water as it is drawn: a lake's shore and a river's course smoothed. */
export function waterGeom(perCell: number, w: { kind: WaterKind; points: number[]; width?: number }, index: number): WaterGeom {
  const area = !isLine(w.kind), across = area ? 0 : WATER_WIDTH_FT[w.kind as 'river' | 'stream'], closed = area || closedLine(w.points);
  const pts = smooth(closed && !area ? w.points.slice(0, -2) : w.points, closed, area ? 3 : 2);
  return { index, kind: w.kind, pts, width: area ? 0 : w.width ?? Math.max(0.3, across / perCell), closed, area };
}

export function layoutSettlement(spec: SettlementSpec): SettlementLayout {
  const buildings: BuildingGeom[] = spec.buildings.map((building, index) => {
    const cx = building.x + building.w / 2, cy = building.y + building.h / 2;
    return { building, index, outline: rotatePts(footprint(building), building.angle ?? 0, cx, cy), box: rotatePts(boxOutline('rect', building), building.angle ?? 0, cx, cy), cx, cy };
  });
  const roads: LineGeom[] = spec.roads.map((r, index) => ({ index, kind: r.kind, pts: r.curve === 'smooth' ? smooth(r.points, false) : r.points.slice(), width: roadWidth(spec, r), closed: false }));
  const water: WaterGeom[] = spec.water.map((w, index) => waterGeom(spec.scale.perCell, w, index));
  return { buildings, roads, water, walls: spec.walls.map((_, i) => wallGeom(spec, i)), bridges: bridgesOf(roads, water), trees: areaTrees(spec) };
}
