/** A map's furniture (its title, scale bar, legend and compass) in a band beside it, so that nothing on the map is hidden. The band adds to the drawing's size. */
import type { Frame } from './view.ts';

export type Side = 'bottom' | 'right';
/** One piece, in pixels, and how to draw it from its top-left corner. `rank` is its place in the band, lowest first. */
export interface FurnitureItem { rank: number; w: number; h: number; draw: (x: number, y: number) => string }
export interface Furniture { svg: string; band: { right: number; bottom: number } }

/** Each piece in line below the map from its left, or beside it from its top, `pad` apart, starting a new line where the next would run past the map's end. */
export function placeFurniture(items: FurnitureItem[], fr: Frame, side: Side, pad: number): Furniture {
  const below = side === 'bottom', start = below ? fr.x : fr.y, end = below ? fr.r : fr.b, edge = below ? fr.b : fr.r;
  const at = new Map<FurnitureItem, [number, number]>();
  let along = start + pad, across = edge + pad, line = 0, past = 0, out = 0;
  for (const item of items.toSorted((a, b) => a.rank - b.rank)) {
    const [length, depth] = below ? [item.w, item.h] : [item.h, item.w];
    if (along > start + pad && along + length + pad > end) { along = start + pad; across += line + pad; line = 0; }
    at.set(item, below ? [along, across] : [across, along]);
    along += length + pad; line = Math.max(line, depth);
    out = Math.max(out, across + line + pad - edge); past = Math.max(past, along - end);
  }
  return { svg: items.map(item => item.draw(...at.get(item)!)).join(''), band: below ? { right: past, bottom: out } : { right: out, bottom: past } };
}
