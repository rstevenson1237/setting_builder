/** The marks on a dungeon: the symbols a map gives a point, and each room's exits, stood by their walls with their notes kept on the room's floor. */
import { pointsToPx, textBox } from '../shared/page.ts';
import { PX_PER_MM } from '../shared/view.ts';
import type { RoomGeom } from './floor.ts';
import { EXIT_INSET, LABEL, SYMBOL_MM } from './levers.ts';
import type { DungeonSpec, MarkKind, Side } from './spec.ts';

/** The sizes text and symbols are drawn at, in cells. */
export interface Sizes { note: number; room: number; symbol: number; /** From a name's anchor down to its baseline, as its place is found. */ drop: number; /** The least space between two of them. */ gap: number; page: boolean }
const OFF_PAGE: Sizes = { note: LABEL.offPage.note / 40, room: LABEL.offPage.room / 40, symbol: 0.9, drop: 5.7 / 40, gap: 0, page: false };
/** At `k` pixels a cell; on a page, text and symbols keep their size there. */
export const sizesOf = (k: number, page?: boolean): Sizes => (page
  ? { note: pointsToPx(LABEL.page.note) / k, room: pointsToPx(LABEL.page.room) / k, symbol: (SYMBOL_MM * PX_PER_MM) / k, drop: pointsToPx(LABEL.page.room) * 0.3 / k, gap: (PX_PER_MM * 0.3) / k, page: true } : OFF_PAGE);
/** What lines and furniture are measured in: a pixel of the page, or off one a cell's fortieth. */
export const unitOf = (k: number, page?: boolean): number => (page ? 1 : k / 40);

export interface Mark { kind: MarkKind; x: number; y: number; angle: number; /** What of the file it is. */ path: string }
export interface Line { text: string; x: number; y: number }
export interface ExitMark {
  room: number; text?: string; mark: Mark;
  /** Its note's lines, by their middles; where `outside`, one line at the mark, to be placed off the room. */
  lines: Line[]; outside: boolean;
}
export interface Marks { symbols: Mark[]; exits: ExitMark[] }

/** A note's box, by a line's middle. */
export const noteBox = (t: Line, size: number) => textBox(t.text, t.x, t.y + size * 0.35, size, { bold: false });
/** From a note's middle to its top or its foot, as a share of its size. */
const HALF = 0.65;
/** Kept between a note and the wall beside it. */
const PAD = 0.1;
const TOWARD: Record<Side, number> = { n: -90, e: 0, s: 90, w: 180 };

/** The free width of an outline at height `y` about `x`; empty when `x` is not inside it. */
function spanAt(outline: number[], x: number, y: number): [number, number] {
  const xs: number[] = [];
  for (let i = 0, j = outline.length - 2; i < outline.length; j = i, i += 2) {
    const yi = outline[i + 1], yj = outline[j + 1];
    if ((yi > y) !== (yj > y)) xs.push(outline[i] + ((y - yi) / (yj - yi)) * (outline[j] - outline[i]));
  }
  xs.sort((a, b) => a - b);
  for (let i = 0; i + 1 < xs.length; i += 2) if (x >= xs[i] - 1e-9 && x <= xs[i + 1] + 1e-9) return [xs[i], xs[i + 1]];
  return [x, x];
}

/** Text in lines, broken at spaces where the next word would not fit. */
export function wrapped(text: string, fits: (line: string) => boolean): string[] {
  const lines: string[] = [];
  for (const word of text.split(/\s+/).filter(Boolean)) {
    const last = lines.at(-1);
    if (last !== undefined && fits(`${last} ${word}`)) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  return lines.length ? lines : [text];
}

/** A room's exits: each stands in the middle of its wall, or of its own stretch where several share one, with its note toward the room's middle. */
function roomExits(g: RoomGeom, room: number, size: Sizes): ExitMark[] {
  const r = g.room, exits = r.exits ?? [], { note, symbol, page } = size, gap = note * 1.25;
  const width = (t: string) => textBox(t, 0, 0, note, { bold: false }).w, wrap = (t: string, max: number) => wrapped(t, line => width(line) <= max);
  return exits.map((x, j) => {
    const sharing = x.at ? [] : exits.filter(o => !o.at && o.side === x.side), n = sharing.length, rank = sharing.indexOf(x);
    const level = x.side === 'n' || x.side === 's', ix = Math.min(EXIT_INSET, r.w / 3), iy = Math.min(EXIT_INSET, r.h / 3);
    let [sx, sy] = x.at ?? (x.side === 'n' ? [g.cx, r.y + iy] : x.side === 's' ? [g.cx, r.y + r.h - iy] : x.side === 'w' ? [r.x + ix, g.cy] : [r.x + r.w - ix, g.cy]);
    const stretch = (level ? r.w : r.h) / Math.max(1, n);
    if (n > 1) { const mid = (level ? r.x : r.y) + stretch * (rank + 0.5); if (level) sx = mid; else sy = mid; }
    let lines: Line[] = [], outside = false;
    if (x.text) {
      const way = x.side === 's' ? -1 : 1, stacked = n > 1 && !level;
      // a cell or so from the mark, and as much further as a larger mark and note need
      let ny = sy + way * (1.1 + (symbol - OFF_PAGE.symbol) / 2 + (note - OFF_PAGE.note) / 2);
      // a note off the floor altogether is left as one line, for `check` to find
      const free = (y: number) => { const [a, b] = spanAt(g.outline, sx, y); return b - a <= 0 ? Infinity : Math.max(0.5, b - a - 2 * PAD); };
      let text: string[];
      if (stacked) {
        // the mark and its note stand together in the middle of their stretch
        const lay = (count: number) => { const top = r.y + stretch * rank + Math.max(0, (stretch - symbol - 0.1 - gap * count) / 2); return { sy: top + symbol / 2, ny: top + symbol + 0.1 + note / 2 }; };
        text = wrap(x.text, free(lay(1).ny));
        ({ sy, ny } = lay(text.length));
        text = wrap(x.text, free(ny));
      } else text = wrap(x.text, Math.min(free(ny), level && n > 1 ? stretch - 2 * PAD : Infinity));
      lines = text.map((t, i) => {
        // centred on the mark, moved off a wall it would cross, and in the middle of a room it is wider than
        const y = ny + (way > 0 ? i : i - text.length + 1) * gap, [a, b] = spanAt(g.outline, sx, y), lo = a + PAD + width(t) / 2, hi = b - PAD - width(t) / 2;
        return { text: t, x: b - a <= 0 ? sx : lo > hi ? (a + b) / 2 : Math.min(hi, Math.max(lo, sx)), y };
      });
      const stood = sy;
      if (!x.at && !stacked) {
        // the mark and its note move together to stay within the room's height
        const lo = r.y + PAD, hi = r.y + r.h - PAD, half = note * HALF;
        const top = Math.min(sy - symbol / 2, ...lines.map(q => q.y - half)), foot = Math.max(sy + symbol / 2, ...lines.map(q => q.y + half));
        const dy = foot > hi ? Math.max(hi - foot, lo - top) : top < lo ? Math.min(lo - top, hi - foot) : 0;
        sy += dy; for (const q of lines) q.y += dy;
      }
      // on a page, a note that cannot lie whole on the room's floor goes outside it
      outside = page && lines.some(q => {
        const w = width(q.text), [a, b] = spanAt(g.outline, q.x, q.y), half = note * HALF;
        return b - a <= 0 || q.x - w / 2 < a - 1e-6 || q.x + w / 2 > b + 1e-6 || q.y - half < r.y - 1e-6 || q.y + half > r.y + r.h + 1e-6;
      });
      if (outside) { sy = stood; lines = [{ text: x.text, x: sx, y: sy }]; }
    }
    // a shaft stands upright: its own arrow says up or down
    const angle = x.angle ?? (x.kind.startsWith('shaft') ? 0 : x.side ? TOWARD[x.side] : -90);
    return { room, text: x.text, mark: { kind: x.kind, x: sx, y: sy, angle, path: `rooms[${room}].exits[${j}]` }, lines, outside };
  });
}

export function marksOf(spec: DungeonSpec, l: { rooms: RoomGeom[] }, size: Sizes = OFF_PAGE): Marks {
  const exits = l.rooms.flatMap((g, i) => roomExits(g, i, size));
  return { symbols: [...spec.overlay.symbols.map((s, i) => ({ kind: s.kind, x: s.x, y: s.y, angle: 0, path: `overlay.symbols[${i}]` })), ...exits.map(e => e.mark)], exits };
}
