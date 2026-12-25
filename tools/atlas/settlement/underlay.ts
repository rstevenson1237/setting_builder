/** The ground under a settlement: a window of a terrain sheet, its land alone, nested in the settlement's drawing. */
import { n1 } from '../shared/svgdraw.ts';
import { landBeneath, paintedWater } from '../terrain/land.ts';
import type { ThemeName } from '../terrain/look.ts';
import type { Ground } from '../terrain/index.ts';
import type { SettlementSpec } from './spec.ts';

/** The land at `k` pixels a cell, its lines as wide as the settlement's own; nothing where the settlement lies off the sheet. */
export function underlaySvg(m: SettlementSpec, { sheet, field }: Ground, k: number, theme: ThemeName, u: number): string {
  const { origin: [ox, oy], scale } = m.underlay!, ppu = k / scale;
  const x0 = Math.max(0, ox), y0 = Math.max(0, oy), w = Math.min(sheet.cols, ox + m.cols * scale) - x0, h = Math.min(sheet.rows, oy + m.rows * scale) - y0;
  if (w <= 0 || h <= 0) return '';
  const size = `width="${n1(w * ppu)}" height="${n1(h * ppu)}"`;
  return `<svg id="underlay" x="${n1((x0 - ox) * ppu)}" y="${n1((y0 - oy) * ppu)}" ${size} viewBox="${n1(x0 * ppu)} ${n1(y0 * ppu)} ${n1(w * ppu)} ${n1(h * ppu)}">${landBeneath(sheet, field, theme, ppu, u)}</svg>`;
}

/** Whether a spot (in cells) is water on the sheet beneath, as it is drawn there. */
export function waterBeneath(m: SettlementSpec, { sheet, field }: Ground): (x: number, y: number) => boolean {
  const { origin: [ox, oy], scale } = m.underlay!, wet = paintedWater(field);
  return (x, y) => { const mx = ox + x * scale, my = oy + y * scale; return mx >= 0 && my >= 0 && mx <= sheet.cols && my <= sheet.rows && wet(mx, my); };
}
