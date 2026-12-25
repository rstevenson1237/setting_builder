/** A settlement drawn to fit a page, with its scale and compass in a band under it; or its ground alone, at so many pixels a cell. */
import { fitPpu, largest, PX_PER_MM, type Asked } from '../shared/view.ts';
import type { Ground } from '../terrain/index.ts';
import { layoutSettlement } from './layout.ts';
import { renderSettlementSvg, settlementRenderSize } from './render.ts';
import type { SettlementSpec } from './spec.ts';

export function draw(m: SettlementSpec, { fit, ppu = 24, theme, underlay }: Omit<Asked, 'crop'> & { underlay?: Ground }): { svg: string } {
  if (fit) {
    const start = fitPpu(m.cols, m.rows, fit), px = fit.unit === 'mm' ? PX_PER_MM : 1;
    const fits = (k: number) => { const r = settlementRenderSize(m, k); return r.width <= fit.w * px + 1e-6 && r.height <= fit.h * px + 1e-6; };
    ppu = fits(start) ? start : largest(fits, 0, start, 30);
  }
  return { svg: renderSettlementSvg(m, { ppu, theme, page: !!fit, layout: layoutSettlement(m), unit: fit?.unit, underlay }) };
}
