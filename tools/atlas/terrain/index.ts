/** Terrain sheets: what is asked of them and what they owe is `Contract.md`. */
import type { Issue } from '../shared/shape.ts';
import { facts as factsOf } from './facts.ts';
import { generate, type Field } from './generate.ts';
import { hexMap } from './hexes.ts';
import { measured, type Measured } from './measure.ts';
import { parseTerrain, terrainFaults, type TerrainSpec } from './spec.ts';

export { draw } from './draw.ts';

/** What is wrong with a sheet's file, or, where nothing is, each requirement measured on its ground. */
export function check(raw: unknown): { errors: Issue[]; requirements: Measured[] } {
  const errors = terrainFaults(raw);
  if (errors.length) return { errors, requirements: [] };
  const m = parseTerrain(raw);
  return { errors, requirements: measured(m, generate(m)) };
}

/** The ground at each point and over each outline, or with neither the sheet's features. */
export const facts = (m: TerrainSpec, ask: Parameters<typeof factsOf>[2]): ReturnType<typeof factsOf> => factsOf(m, generate(m), ask);

/** The hexes whose middles are on a sheet in hexes, by their places on the table's grid, each with its icon. */
export function hexes(m: TerrainSpec): { q: number; r: number; tile: string }[] {
  if (m.grid.type !== 'hex') throw new Error('grid.type: the sheet is not in hexes');
  return hexMap(m, generate(m)).hexes.filter(h => h.whole).map(({ q, r, icon }) => ({ q, r, tile: icon.kind }));
}

export { parseTerrain, type TerrainSpec };
/** A sheet and its ground, for a map that lies over it. */
export interface Ground { sheet: TerrainSpec; field: Field }
export const groundOf = (sheet: TerrainSpec): Ground => ({ sheet, field: generate(sheet) });
