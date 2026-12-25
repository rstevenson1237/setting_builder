/** Each requirement of a sheet measured on its ground. Nothing is mended: one that is unmet is said to be. */
import { lineDistance } from '../shared/plane.ts';
import { samplesIn } from './areas.ts';
import { sharesOf } from './facts.ts';
import { crosses, type Field } from './generate.ts';
import { SHARE, TOLERANCE } from './levers.ts';
import type { Requirement, TerrainSpec } from './spec.ts';

/** `text` reads `C-forest terrain forest 0.71 < 0.80 unmet`. */
export interface Measured { id: string; met: boolean; text: string }

/** What a requirement asks for, how much of it there is (null: nothing to measure), and the least, or for a distance or a count the most, it may be. */
function measure(m: TerrainSpec, f: Field, r: Requirement): { what: string; is: number | null; least?: number; most?: number } {
  switch (r.kind) {
    case 'terrain': return { what: r.terrain, is: (sharesOf(f, samplesIn(f, r.area)).find(s => s.terrain === r.terrain)?.share ?? 0) / 100, least: r.share };
    case 'height': {
      const ground = samplesIn(f, r.area), top = m.topo.maxElevation, slack = top * 1e-6;
      const held = ground.filter(n => f.height[n] * top >= r.low - slack && f.height[n] * top <= r.high + slack).length;
      return { what: `${r.low}-${r.high} ${m.topo.unit}`, is: ground.length ? Math.round((held / ground.length) * 100) / 100 : 0, least: r.share ?? SHARE };
    }
    case 'path': {
      const way = (r.path === 'stream' ? f.rivers : f.roads).find(v => v.id === r.id);
      const far = way && Math.max(...Array.from({ length: r.points.length / 2 }, (_, i) => lineDistance(way.pts, r.points[i * 2], r.points[i * 2 + 1])));
      return { what: r.path, is: far === undefined ? null : Math.round(far * 100) / 100, most: r.tolerance ?? TOLERANCE };
    }
    case 'clear': return { what: 'rivers', is: f.rivers.filter(v => v.id === undefined && (crosses(v.pts, [r]) || crosses(v.outline, [r]))).length, most: 0 };
  }
}

export const measured = (m: TerrainSpec, f: Field): Measured[] => m.require.map(r => {
  const { what, is, least, most } = measure(m, f, r), asked = (least ?? most)!;
  const met = is !== null && (least !== undefined ? is >= asked - 1e-9 : is <= asked + 1e-9), sign = least !== undefined ? (met ? '>=' : '<') : met ? '<=' : '>';
  return { id: r.id, met, text: `${r.id} ${r.kind} ${what} ${is === null ? 'no path' : is.toFixed(2)} ${sign} ${asked.toFixed(2)} ${met ? 'met' : 'unmet'}` };
});
