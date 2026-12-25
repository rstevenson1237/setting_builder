/** A sheet, or a window of it, drawn to fit a page; or its ground alone, at so many pixels a square. */
import { clampCrop, fitPpu, type Asked } from '../shared/view.ts';
import { generate } from './generate.ts';
import { render } from './render.ts';
import type { TerrainSpec } from './spec.ts';

export function draw(m: TerrainSpec, { fit, ppu = 40, crop, theme }: Asked): ReturnType<typeof render> {
  const window = clampCrop(crop ?? [0, 0, m.cols, m.rows], m.cols, m.rows), k = fit ? fitPpu(window[2], window[3], fit) : ppu;
  return render(m, generate(m), { theme, k, u: fit ? 1 : k / 40, window, unit: fit?.unit, bare: !fit });
}
