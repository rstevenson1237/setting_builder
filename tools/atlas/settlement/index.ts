/** Settlement maps: what is asked of them and what they owe is `Contract.md`. */
import type { Issue } from '../shared/shape.ts';
import { lintSettlement } from './lint.ts';
import { parseSettlement, settlementFaults } from './spec.ts';
import type { Ground } from '../terrain/index.ts';

export { parseSettlement, type SettlementSpec } from './spec.ts';
export { layOut } from './graph.ts';
export { draw } from './draw.ts';

/** What is wrong with a settlement's file, or, where nothing is, with its drawing over the sheet `beneath` it. */
export function check(raw: unknown, beneath: () => Ground | undefined): { errors: Issue[]; warnings: Issue[] } {
  const errors = settlementFaults(raw);
  return { errors, warnings: errors.length ? [] : lintSettlement(parseSettlement(raw), beneath()) };
}
