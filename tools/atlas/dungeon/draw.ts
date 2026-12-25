/** A dungeon, or the window round some of its rooms, drawn to fit a page together with its scale and legend. */
import { clampCrop, fitPpu, largest, PX_PER_MM, type Asked } from '../shared/view.ts';
import { layoutDungeon, roomWindow } from './layout.ts';
import { dungeonRenderSize, renderDungeon, type View } from './render.ts';
import type { DungeonSpec } from './spec.ts';

/** Fewer pixels to a cell than this shows nothing. */
const LEAST = 0.5;

export function draw(m: DungeonSpec, { fit, ppu = 40, crop, rooms, margin }: Omit<Asked, 'theme'> & { rooms: string[]; margin: number }): { svg: string; unplaced: { text: string }[] } {
  const layout = layoutDungeon(m), window = rooms.length ? roomWindow(m, layout, rooms, margin) : crop, view = { layout, crop: window };
  if (!fit) return renderDungeon(m, { ...view, ppu }, 'bottom');
  const px = fit.unit === 'mm' ? PX_PER_MM : 1, [, , w, h] = clampCrop(window ?? [0, 0, m.cols, m.rows], m.cols, m.rows), start = fitPpu(w, h, fit);
  const v = (k: number): View => ({ ...view, ppu: k, page: true, unit: fit.unit });
  // the band grows as the map shrinks, so the scale steps down until both fit, then is refined; the band goes where the map comes out larger, on its other side where it fits only there
  for (const s of m.cols / m.rows < fit.w / fit.h ? ['right', 'bottom'] as const : ['bottom', 'right'] as const) {
    const fits = (k: number) => { const r = dungeonRenderSize(m, v(k), s); return r.width <= fit.w * px + 1e-6 && r.height <= fit.h * px + 1e-6; };
    let k = start;
    while (k >= LEAST && !fits(k)) k *= 0.97;
    if (k >= LEAST) return renderDungeon(m, v(k === start ? k : largest(fits, k, k / 0.97, 20)), s);
  }
  throw new Error(`${fit.w}x${fit.h}${fit.unit}: no scale fits the map with its scale and legend beside it`);
}
