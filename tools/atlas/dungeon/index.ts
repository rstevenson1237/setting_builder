/** Dungeon maps: what is asked of them and what they owe is `Contract.md`. */
import type { Issue } from '../shared/shape.ts';
import { lintDungeon } from './lint.ts';
import { dungeonFaults, parseDungeon } from './spec.ts';

export { parseDungeon, type DungeonSpec } from './spec.ts';
export { dungeonFacts } from './facts.ts';
export { fitDungeon } from './layout.ts';
export { draw } from './draw.ts';

/** What is wrong with a dungeon's file, or, where nothing is, with its map; `levers.kdl` says how bad each finding is. */
export function check(raw: unknown): { errors: Issue[]; warnings: Issue[] } {
  const faults = dungeonFaults(raw);
  return faults.length ? { errors: faults, warnings: [] } : lintDungeon(parseDungeon(raw));
}
