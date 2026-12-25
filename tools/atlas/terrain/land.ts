/** The land as it is painted: each terrain a layer, its edges smoothed, under the rivers, the contours and whatever stands on it. */
import { inPolygon, lineLength } from '../shared/plane.ts';
import { n1 } from '../shared/svgdraw.ts';
import { chaikin, isolines, pathData, simplifyLine, simplifyShared, type Line } from '../shared/trace.ts';
import { terrainsOn, type Field } from './generate.ts';
import { isWater, T, TERRAINS, type Terrain } from './levers.ts';
import { LEAST_CONTOUR, PATTERNS, SMOOTH_CONTOURS, THEME, TILE, type Theme, type ThemeName } from './look.ts';
import type { TerrainSpec } from './spec.ts';

export interface Layer { terrain: Terrain; lines: Line[] }

/**
 * The land as layers to paint in order: the most common terrain first, which covers the sheet, then the rest, then water, then deep water.
 * Each is outlined together with all that is painted over it, so neighbours share one line and nothing shows between them. Rings are closed,
 * holes among them: fill with evenodd.
 */
export function layers(f: Field): Layer[] {
  const on = terrainsOn(f), order = [...on.filter(t => !isWater(t)), ...(['water', 'deep'] as const).filter(t => on.includes(t))];
  const w = f.w + 4, h = f.h + 4, rank = new Uint8Array(TERRAINS.length);
  order.forEach((t, i) => { rank[T[t]] = i; });
  const outlines = order.map((_, layer): Line[] => {
    if (!layer) return [];
    // two samples beyond each edge: the first repeats it, so shapes run off the sheet, and the second closes every ring
    const on = new Float32Array(w * h), soft = new Float32Array(w * h);
    for (let j = 1; j < h - 1; j++) for (let i = 1; i < w - 1; i++) on[j * w + i] = rank[f.terrain[Math.min(f.h - 1, Math.max(0, j - 2)) * f.w + Math.min(f.w - 1, Math.max(0, i - 2))]] >= layer ? 1 : 0;
    for (let j = 1; j < h - 1; j++) for (let i = 1; i < w - 1; i++) {
      let s = 0;
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) s += on[(j + dj) * w + i + di] * (di && dj ? 1 : di || dj ? 2 : 4);
      soft[j * w + i] = s / 16;
    }
    return isolines(soft, w, h, 0.5).map(l => chaikin({ pts: l.pts.map(v => (v + 0.5 - 2) / f.res), closed: l.closed }, 1)).filter(l => l.closed && l.pts.length >= 6);
  });
  return simplifyShared(outlines, 0.04).map((lines, i) => ({ terrain: order[i], lines }));
}

/** Whether a point (in squares) is water as the land is painted: where squares are large, its smoothed edges are what a reader sees. */
export function paintedWater(f: Field): (x: number, y: number) => boolean {
  const painted = layers(f).toReversed();
  return (x, y) => isWater((painted.find((l, i) => i === painted.length - 1 || l.lines.reduce((inside, { pts }) => inside !== inPolygon(pts, x, y), false)))!.terrain);
}

/** The land at `k` pixels a square, its lines in units of `u` pixels, with the patterns it is filled with. */
export function landSvg(m: Pick<TerrainSpec, 'cols' | 'rows'>, painted: Layer[], look: Theme, k: number, u: number): string {
  const whole = `M0 0H${n1(m.cols * k)}V${n1(m.rows * k)}H0Z`;
  return painted.map(({ terrain, lines }, i) => {
    const d = i ? pathData(lines, k) : whole, { fill, pattern } = look.ground[terrain], line = isWater(terrain) ? look.coast : look.edge;
    if (!d) return '';
    return `<path d="${d}" fill="${fill}"${i ? ` fill-rule="evenodd" stroke="${line.colour === 'own' ? fill : line.colour}" stroke-width="${n1(line.width * u)}" stroke-linejoin="round"` : ''}/>`
      + (pattern ? `<path d="${d}" fill="url(#pat-${terrain})"${i ? ' fill-rule="evenodd"' : ''}/>` : '');
  }).join('');
}

/** The patterns of some terrains, a tile sized to squares of `k` pixels. */
export function patternDefs(terrains: Terrain[], look: Theme, k: number): string {
  const size = Math.max(TILE.least, Math.min(TILE.most, k * TILE.cells)) * look.patternSize;
  return terrains.map(t => {
    const { pattern, ink = look.ink } = look.ground[t];
    return pattern ? `<pattern id="pat-${t}" patternUnits="userSpaceOnUse" width="${n1(size)}" height="${n1(size)}"><g transform="scale(${n1(size / 10)})">${PATTERNS[pattern].replaceAll('{ink}', ink)}</g></pattern>` : '';
  }).join('');
}

/** The land alone, for a map that lies over it: its patterns and its paint. */
export function landBeneath(m: TerrainSpec, f: Field, theme: ThemeName, k: number, u: number): string {
  const look = THEME[theme], painted = layers(f);
  return `<defs>${patternDefs(painted.map(l => l.terrain), look, k)}</defs>${landSvg(m, painted, look, k, u)}`;
}

/** The contours of each step above the water, smoothed, without the shortest loops. */
export function contours(m: TerrainSpec, f: Field): { level: number; lines: Line[] }[] {
  const { w, h } = f, step = m.topo.interval / m.topo.maxElevation, out: { level: number; lines: Line[] }[] = [];
  let e = f.height;
  for (let pass = 0; pass < 1 + Math.round(m.gen.simplify * SMOOTH_CONTOURS); pass++) {
    const from = e;
    e = new Float32Array(from.length);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      let s = 0, n = 0;
      for (let y = Math.max(0, j - 1); y <= Math.min(h - 1, j + 1); y++) for (let x = Math.max(0, i - 1); x <= Math.min(w - 1, i + 1); x++) { s += from[y * w + x]; n++; }
      e[j * w + i] = s / n;
    }
  }
  for (let level = 1; level * step < 1 - 1e-9; level++) {
    const lines = isolines(e, w, h, level * step).map(l => simplifyLine(chaikin({ pts: l.pts.map(v => (v + 0.5) / f.res), closed: l.closed }, 2), 0.04))
      .filter(l => lineLength(l.closed ? [...l.pts, l.pts[0], l.pts[1]] : l.pts) >= LEAST_CONTOUR[m.preset]);
    if (lines.length) out.push({ level, lines });
  }
  return out;
}
