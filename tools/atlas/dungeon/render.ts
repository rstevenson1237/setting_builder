/**
 * A dungeon drawn as SVG, its layers from the ground up. Walls come of stroking: every floor is stroked thick in the walls'
 * colour, then every floor is filled over that, so that where a corridor runs into a room no wall is left between them.
 */
import { rng } from '../shared/rng.ts';
import { placeFurniture, type Furniture, type FurnitureItem, type Side } from '../shared/furniture.ts';
import { pointsToPx, textBox } from '../shared/page.ts';
import { clockwise, DEG, inPolygon } from '../shared/plane.ts';
import { esc, FONT, haloText, n1, tidy } from '../shared/svgdraw.ts';
import { pathData } from '../shared/trace.ts';
import { frameOf, sizeAttrs, type Crop, type SizeUnit } from '../shared/view.ts';
import type { DoorGeom } from './doors.ts';
import { layoutExits } from './exits.ts';
import { turnedGrids } from './grids.ts';
import { hullSeams, layoutHulls } from './hulls.ts';
import { layoutLabels } from './labels.ts';
import { layoutDungeon, type DungeonLayout } from './layout.ts';
import { HATCH_BAND, HULL, LABEL, WALL } from './levers.ts';
import { marksOf, sizesOf, unitOf, wrapped } from './marks.ts';
import type { DungeonSpec } from './spec.ts';
import { LEGEND_DOORS, lookOf, SYMBOLS, type Look } from './theme.ts';

export interface View {
  /** Pixels to a cell. */ ppu: number;
  /** A window on the sheet, in cells. */ crop?: Crop;
  /** On a page text, symbols and lines keep their size. */ page?: boolean;
  unit?: SizeUnit;
  layout?: DungeonLayout;
}

/** A seamless tile of the page, `w` pixels square, filled with one path. */
const tile = (id: string, w: number, d: string, ink: string, width: number, opacity?: number): string =>
  `<pattern id="${id}" patternUnits="userSpaceOnUse" width="${n1(w)}" height="${n1(w)}"><path d="${d}" fill="none" stroke="${ink}"${opacity ? ` stroke-opacity="${opacity}"` : ''} stroke-width="${n1(width)}" stroke-linecap="round"/></pattern>`;

/** Hatching: threes of short strokes, each three at its own angle. */
function hatching(k: number, ink: string): string {
  const T = 4 * k, r = rng(7), step = 0.5 * k, L = 0.42 * k, gap = 0.11 * k;
  let d = '';
  for (let gy = 0; gy < T / step; gy++) for (let gx = 0; gx < T / step; gx++) {
    const cx = (gx + 0.5 + (r() - 0.5) * 0.5) * step, cy = (gy + 0.5 + (r() - 0.5) * 0.5) * step, a = r() * Math.PI;
    const dx = Math.cos(a) * L / 2, dy = Math.sin(a) * L / 2, px = -Math.sin(a) * gap, py = Math.cos(a) * gap;
    for (const ox of [-T, 0, T]) for (const oy of [-T, 0, T]) {
      const x = cx + ox, y = cy + oy;
      if (x < -L || y < -L || x > T + L || y > T + L) continue;
      for (const s of [-1, 0, 1]) d += `M${n1(x - dx + px * s)} ${n1(y - dy + py * s)}L${n1(x + dx + px * s)} ${n1(y + dy + py * s)}`;
    }
  }
  return tile('hatch', T, d, ink, Math.max(0.8, 0.045 * k));
}
/** Water: short double ripples. */
function ripples(k: number, ink: string): string {
  const w = 0.34 * k, ripple = (x: number, y: number) => `M${n1(x)} ${n1(y)}q${n1(w / 2)} ${n1(-0.12 * k)} ${n1(w)} 0t${n1(w)} 0`;
  return tile('waves', 2 * k, ripple(0.16 * k, 0.5 * k) + ripple(1.16 * k, 1.5 * k), ink, Math.max(0.7, 0.045 * k), 0.45);
}
/** Ground under the sky: scattered flecks. */
function flecking(k: number, ink: string): string {
  const T = 3 * k, r = rng(11), step = 0.5 * k;
  let d = '';
  for (let gy = 0; gy < T / step; gy++) for (let gx = 0; gx < T / step; gx++) d += `M${n1((gx + 0.2 + r() * 0.5) * step)} ${n1((gy + 0.2 + r() * 0.6) * step)}h${n1(0.07 * k)}`;
  return tile('flecks', T, d, ink, Math.max(0.7, 0.05 * k), 0.5);
}

/** A door in a wall `t` pixels thick. */
function doorSvg(door: DoorGeom, k: number, t: number, u: number, { doors, colour }: Look): string {
  const { kind, x, y, angle, width, flush = [false, false] } = across(door), { ink, floor } = colour, W = width * k, hw = W / 2, d = Math.max(t * 1.5, 0.28 * k);
  const rect = (rx: number, ry: number, w: number, h: number, fill: string) => `<rect x="${n1(rx)}" y="${n1(ry)}" width="${n1(w)}" height="${n1(h)}" fill="${fill}"${fill === floor ? ` stroke="${ink}" stroke-width="${n1(Math.max(1, 1.4 * u))}"` : ''}/>`;
  // a leaf is a thin bar across the opening, or a square with a jamb each side
  const leaves = (n: number) => {
    const w = W / n, leaf = (i: number) => (doors === 'square' ? rect(-w / 2, -hw + i * w, w, w, floor) : rect(-d / 2, -hw + i * w, d, w, floor)), jamb = Math.max(2, 0.14 * k);
    return Array.from({ length: n }, (_, i) => leaf(i)).join('') + (doors === 'square' ? rect(-t / 2, -hw - jamb, t, jamb, ink) + rect(-t / 2, hw, t, jamb, ink) : '');
  };
  // an arch narrows the opening where a wall runs straight on past it, so that the passage reads apart from the room
  const arch = () => {
    const s = Math.min(0.25 * k, W / 4), [a, b] = flush;
    return (a ? rect(-t / 2, -hw - t / 2, t, s + t / 2, ink) : '') + (b ? rect(-t / 2, hw - s, t, s + t / 2, ink) : '')
      + rect(-d / 2, -hw + (a ? s : 0) - d * 0.25, d, d * 0.6, ink) + rect(-d / 2, hw - (b ? s : 0) - d * 0.35, d, d * 0.6, ink);
  };
  const bars = () => { const n = Math.max(3, Math.round(width * 4)); return Array.from({ length: n }, (_, i) => `<circle cy="${n1(-hw + (W * (i + 0.5)) / n)}" r="${n1(Math.max(1.2, 0.06 * k))}" fill="${ink}"/>`).join(''); };
  const drawn = {
    door: () => leaves(1), double: () => leaves(2), arch, portcullis: bars, secret: () => rect(-t / 2 - 0.5, -hw - 0.5, t + 1, W + 1, ink),
    locked: () => rect(-d / 2, -hw, d, W, floor) + `<path d="M${n1(-d / 2)} 0H${n1(d / 2)}" stroke="${ink}" stroke-width="${n1(Math.max(2, d * 0.35))}"/>`,
  }[kind]();
  // a corridor's door stands on the wall outside the room's line; one between two rooms, on the line itself
  const off = door.corridor === undefined ? 0 : t / 2, ox = x * k + Math.cos(angle * DEG) * off, oy = y * k + Math.sin(angle * DEG) * off, fs = Math.max(10, 0.5 * k);
  return `<g transform="translate(${n1(ox)} ${n1(oy)}) rotate(${n1(angle)})">${drawn}</g>` + (kind === 'secret' ? haloText('S', ox, oy + fs * 0.35, fs, ink, { halo: floor }, 'font-weight="700"') : '');
}

/** A door as it is drawn: across its `span` where it has one. */
function across(d: DoorGeom): DoorGeom {
  const [[ax, ay], [bx, by]] = d.span ?? [[0, 0], [0, 0]], width = Math.hypot(bx - ax, by - ay);
  if (width < 1e-6) return d;
  let a = Math.atan2(bx - ax, -(by - ay));
  if (Math.cos(a - d.angle * DEG) < 0) a += Math.PI;
  return { ...d, x: (ax + bx) / 2, y: (ay + by) / 2, angle: a / DEG, width, flush: undefined };
}

/** The symbols, doors and grounds a legend names, each drawn about 0, 0. */
function legendEntries(spec: DungeonSpec, l: DungeonLayout, look: Look, u: number): { name: string; draw: string }[] {
  const { ink, floor, wall, open, water } = look.colour;
  const swatch = (fill: string, marks: string) => `<rect x="${n1(-8 * u)}" y="${n1(-6 * u)}" width="${n1(16 * u)}" height="${n1(12 * u)}" fill="${fill}" stroke="${ink}" stroke-width="${n1(u)}"/>${marks}`;
  const ripple = (x: number, y: number) => `<path d="M${n1(x * u)} ${n1(y * u)}q${n1(2 * u)} ${n1(-2 * u)} ${n1(4 * u)} 0t${n1(4 * u)} 0" fill="none" stroke="${ink}" stroke-opacity="0.6" stroke-width="${n1(0.8 * u)}" stroke-linecap="round"/>`;
  const flecks = [[-5, -3], [0, -2], [4, -3.4], [-3, 1], [2, 2], [5, 0.6], [-5.6, 3.4], [-0.6, 4]].map(([x, y]) => `M${n1(x * u)} ${n1(y * u)}h${n1(1.2 * u)}`).join('');
  // a door stands in a stretch of wall, as the map draws it
  const size = 14 * u, t = 2.4 * u, width = 0.62, gap = (width * size) / 2;
  const door = (kind: DoorGeom['kind']) => `<path d="M0 ${n1(-9 * u)}V${n1(-gap)}M0 ${n1(gap)}V${n1(9 * u)}" stroke="${wall}" stroke-width="${n1(t)}"/>${doorSvg({ x: 0, y: 0, angle: 0, width, kind }, size, t, u, look)}`;
  return [
    ...[...new Set([...spec.overlay.symbols, ...spec.rooms.flatMap(r => r.exits ?? [])].map(s => s.kind))].map(kind => ({ name: SYMBOLS[kind].name, draw: `<g transform="scale(${((18 * u) / 20).toFixed(3)})">${symbol(kind, ink, floor)}</g>` })),
    ...LEGEND_DOORS.filter(([kind]) => l.doors.some(d => d.kind === kind)).map(([kind, name]) => ({ name, draw: door(kind) })),
    ...(spec.rooms.some(r => r.fill === 'open') ? [{ name: 'Open to the sky', draw: swatch(open, `<path d="${flecks}" stroke="${ink}" stroke-opacity="0.7" stroke-width="${n1(u)}" stroke-linecap="round"/>`) }] : []),
    ...(spec.rooms.some(r => r.flooded) ? [{ name: 'Flooded', draw: swatch(water, ripple(-6, -1) + ripple(-2, 3.4)) }] : []),
  ];
}
const symbol = (kind: keyof typeof SYMBOLS, ink: string, fill: string): string => SYMBOLS[kind].svg.replaceAll('{ink}', ink).replaceAll('{fill}', fill);

/** The scale and the legend, in the band beside the map. */
function furniture(spec: DungeonSpec, l: DungeonLayout, look: Look, v: View, side: Side): Furniture {
  const k = v.ppu, u = unitOf(k, v.page), fr = frameOf(v.crop, spec.cols, spec.rows, k), pad = 12 * u, { ink, paper } = look.colour, items: FurnitureItem[] = [];
  const box = (x: number, y: number, w: number, h: number) => `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}" rx="${n1(4 * u)}" fill="${paper}" stroke="${ink}" stroke-width="${n1(u)}"/>`;
  const entries = spec.legend ? legendEntries(spec, l, look, u) : [];
  if (entries.length) {
    // in columns no taller than the map where it stands beside it, and than a third of the map below it
    const rh = 22 * u, fs = 12 * u, cw = 50 * u + Math.max(...entries.map(e => textBox(e.name, 0, 0, fs, { bold: false }).w));
    const rows = Math.max(6, Math.floor((side === 'right' ? fr.h - 2 * pad - 12 * u : fr.h * 0.34) / rh)), cols = Math.ceil(entries.length / rows), per = Math.ceil(entries.length / cols), w = cols * cw, h = per * rh + 12 * u;
    const entry = (e: (typeof entries)[number], x: number, y: number) => `<g transform="translate(${n1(x + 18 * u)} ${n1(y)})">${e.draw}</g><text x="${n1(x + 36 * u)}" y="${n1(y + fs * 0.35)}" font-size="${n1(fs)}" fill="${ink}">${esc(e.name)}</text>`;
    items.push({ rank: 2, w, h, draw: (x, y) => `<g id="legend">${box(x, y, w, h)}${entries.map((e, i) => entry(e, x + Math.floor(i / per) * cw, y + 6 * u + (i % per) * rh + rh / 2)).join('')}</g>` });
  }
  // a bar about a fifth of the map long
  const fifth = fr.w / k / 5, n = [2, 4, 6, 8, 10, 12, 16, 20, 24, 30, 40].find(c => c >= fifth * 0.75) ?? Math.max(1, Math.round(fifth));
  const len = n * k, fs = 11 * u, seg = Math.min(4, n), h = 40 * u, note = `1 square = ${tidy(spec.grid.size * spec.scale.perCell)} ${spec.scale.unit}`, noteW = textBox(note, 0, 0, fs * 0.85, { bold: false }).w, w = Math.max(len + 34 * u, noteW + 16 * u);
  items.push({
    rank: 1, w, h, draw: (bx, by) => {
      const x = bx + 8 * u, y = by + 18 * u, text = (tx: number, ty: number, size: number, t: string) => `<text x="${n1(tx)}" y="${n1(ty)}" font-size="${n1(size)}" fill="${ink}" text-anchor="middle">${t}</text>`;
      const bar = Array.from({ length: seg }, (_, i) => `<rect x="${n1(x + (len / seg) * i)}" y="${n1(y)}" width="${n1(len / seg)}" height="${n1(5 * u)}" fill="${i % 2 ? paper : ink}" stroke="${ink}" stroke-width="${n1(0.8 * u)}"/>`).join('');
      return `<g id="scale">${box(bx, by, w, h)}${bar}${text(x, y - 5 * u, fs, '0')}${text(x + len, y - 5 * u, fs, `${tidy(n * spec.scale.perCell)} ${esc(spec.scale.unit)}`)}${text(Math.max(x + len / 2, x + noteW / 2), y + 16 * u, fs * 0.85, esc(note))}</g>`;
    },
  });
  return placeFurniture(items, fr, side, pad);
}

/** The drawing's size in pixels, its band with it. */
export function dungeonRenderSize(spec: DungeonSpec, v: View, side: Side): { width: number; height: number } {
  const fr = frameOf(v.crop, spec.cols, spec.rows, v.ppu), { band } = furniture(spec, v.layout ?? layoutDungeon(spec), lookOf(spec.style), v, side);
  return { width: fr.w + band.right, height: fr.h + band.bottom };
}

export function renderDungeon(spec: DungeonSpec, v: View, side: Side): { svg: string; unplaced: { text: string }[] } {
  const k = v.ppu, u = unitOf(k, v.page), l = v.layout ?? layoutDungeon(spec), look = lookOf(spec.style), { ink, paper, floor, wall, rock, water, open } = look.colour;
  const W = spec.cols * k, H = spec.rows * k, t = WALL * k * look.wall, fr = frameOf(v.crop, spec.cols, spec.rows, k), size = sizesOf(k, v.page), marks = marksOf(spec, l, size), labels = layoutLabels(spec, l, marks, size);
  const closed = (p: number[]) => pathData([{ pts: p, closed: true }], k), sheet = (fill: string) => `<rect width="${W}" height="${H}" fill="${fill}"/>`;
  const defs: string[] = [], parts: string[] = [sheet(paper)];
  const inBounds = (g: string) => (spec.bounds ? `<g clip-path="url(#bounds-clip)">${g}</g>` : g);

  // the floors, widened by `extra`: rooms and natural passages filled, built corridors stroked to their width with square ends. Every
  // ring turns the same way, so that floors laid over each other add up
  const roomD = [...l.rooms.map(g => g.outline), ...l.corridors.flatMap(c => (c.outline ? [c.outline] : []))].map(p => closed(clockwise(p))).join('');
  const built = l.corridors.filter(c => !c.outline).map(c => ({ d: pathData([{ pts: c.pts, closed: false }], k), w: c.width * k }));
  const floors = (fill: string, extra: number) =>
    (roomD && `<path d="${roomD}" fill="${fill}"${extra ? ` stroke="${fill}" stroke-width="${n1(extra * 2)}" stroke-linejoin="miter"` : ''}/>`)
    + built.map(c => `<path d="${c.d}" fill="none" stroke="${fill}" stroke-width="${n1(c.w + extra * 2)}" stroke-linecap="square" stroke-linejoin="miter"/>`).join('');

  if (spec.bounds) defs.push(`<clipPath id="bounds-clip"><path d="${closed(spec.bounds)}"/></clipPath>`);
  const wet = l.rooms.filter(g => g.room.flooded).map(g => closed(clockwise(g.outline))).join(''), sky = l.rooms.filter(g => g.room.fill === 'open').map(g => closed(clockwise(g.outline))).join('');
  if (wet || look.rock === 'water') defs.push(ripples(k, ink));
  if (sky) defs.push(flecking(k, ink));
  if (look.rock === 'hatch' || spec.areas?.length) defs.push(hatching(k, look.colour.hatch));
  if (look.rock !== 'none' || spec.areas?.length) {
    const reach = 2 * (t + HATCH_BAND * k);
    const ground = {
      none: () => '', solid: () => sheet(rock), water: () => sheet(water) + sheet('url(#waves)'),
      hatch: () => (look.hatch === 'full' ? sheet('url(#hatch)')
        : `<g fill="url(#hatch)" stroke="url(#hatch)" stroke-linejoin="round" stroke-linecap="round">${roomD && `<path d="${roomD}" stroke-width="${n1(reach)}"/>`}${built.map(c => `<path d="${c.d}" fill="none" stroke-width="${n1(c.w + reach)}"/>`).join('')}</g>`),
    }[look.rock]();
    const held = (spec.areas ?? []).map(a => `<path d="${closed(a.points)}" fill="${look.rock === 'solid' ? rock : 'url(#hatch)'}" stroke="${ink}" stroke-width="${n1(u)}"/>`).join('');
    parts.push(`<g id="rock">${inBounds(ground + held)}</g>`);
  }
  if (spec.bounds) parts.push(`<path id="bounds" d="${closed(spec.bounds)}" fill="none" stroke="${ink}" stroke-width="${n1(1.5 * u)}"/>`);

  const hulls = layoutHulls(spec, l);
  if (hulls.length) {
    parts.push(`<g id="hulls">${hulls.map((h, i) => {
      const d = closed(h.ring), planks = hullSeams(h).map(([x0, y0, x1, y1]) => `M${n1(x0 * k)} ${n1(y0 * k)}L${n1(x1 * k)} ${n1(y1 * k)}`).join('');
      return `<g id="hull-${i}"><path d="${d}" fill="${rock}"/><path d="${planks}" stroke="${ink}" stroke-opacity="0.3" stroke-width="${n1(0.8 * u)}"/><path d="${d}" fill="none" stroke="${wall}" stroke-width="${n1(HULL.timber * k)}" stroke-linejoin="round"/></g>`;
    }).join('')}</g>`);
  }

  // a room under the sky has a line of light along its walls, a low wall seen from above
  const parapets = sky && `<g id="parapets" stroke-linejoin="miter"><path d="${sky}" fill="none" stroke="${open}" stroke-width="${n1(t * 1.36)}"/><path d="${sky}" fill="none" stroke="${wall}" stroke-width="${n1(t * 0.64)}"/></g>`;
  const inner = l.walls.map(([x0, y0, x1, y1]) => `M${n1(x0 * k)} ${n1(y0 * k)}L${n1(x1 * k)} ${n1(y1 * k)}`).join('');
  parts.push(`<g id="floors"><g id="walls">${floors(wall, t)}${parapets}</g><g id="floor">${floors(floor, 0)}</g>`
    + (sky && `<g id="open"><path d="${sky}" fill="${open}"/><path d="${sky}" fill="url(#flecks)"/></g>`) + (wet && `<g id="water"><path d="${wet}" fill="${water}"/><path d="${wet}" fill="url(#waves)"/></g>`)
    + (inner && `<path id="partitions" d="${inner}" stroke="${look.colour.innerWall}" stroke-width="${n1(WALL * k * look.innerWall * 1.1)}" stroke-linecap="square" fill="none"/>`) + '</g>');

  // the grid: a line at each square, and a fainter one at each cell of it; turned rooms have their own
  const [faint, strong] = look.colour.gridFaint ? [0.16, 0.38] : [0.5, 1], rule = (d: string, opacity: number, w: number) => `<path d="${d}" stroke="${look.colour.grid}" stroke-opacity="${opacity}" stroke-width="${n1(w * u)}"/>`;
  const ruled = (lines: (step: number) => string) => (spec.grid.size > 1 ? rule(lines(1), faint, 0.8) : '') + rule(lines(spec.grid.size), strong, 1.1);
  const square = (step: number) => {
    let d = '';
    for (let x = 0; x <= spec.cols + 1e-9; x += step) d += `M${n1(x * k)} 0V${H}`;
    for (let y = 0; y <= spec.rows + 1e-9; y += step) d += `M0 ${n1(y * k)}H${W}`;
    return d;
  };
  const mask = (id: string, body: string) => { defs.push(`<mask id="${id}" maskUnits="userSpaceOnUse" x="0" y="0" width="${W}" height="${H}">${body}</mask>`); return ` mask="url(#${id})"`; };
  const turned = turnedGrids(spec, l).map(g => ({ ...g, d: g.floor.map(p => closed(clockwise(p))).join('') })), clip = spec.grid.clip === 'floor';
  const over = clip || turned.length ? mask('floor-mask', (clip ? floors('#ffffff', 0) : sheet('#ffffff')) + turned.map(g => `<path d="${g.d}" fill="#000000"/>`).join('')) : '';
  parts.push(inBounds(`<g id="grid" fill="none"${over}>${ruled(square)}</g>`));
  turned.forEach((g, i) => parts.push(inBounds(`<g id="grid-turned-${i}" fill="none"${mask(`turned-mask-${i}`, `<path d="${g.d}" fill="#ffffff"/>`)}>${ruled(step => g.lines(step).map(([x0, y0, x1, y1]) => `M${n1(x0 * k)} ${n1(y0 * k)}L${n1(x1 * k)} ${n1(y1 * k)}`).join(''))}</g>`)));

  // where a corridor leaves the level it fades to paper, unless it ends inside a ship, whose side goes on past it; a boxed note says where it leads
  const exits = layoutExits(spec, l).map((x, i) => {
    const len = Math.hypot(x.edge[0] - x.from[0], x.edge[1] - x.from[1]) * k, past = 2 * k, wide = (x.width + 1) * k + 2 * (t + (look.hatch === 'band' ? HATCH_BAND * k : 0));
    let fade = '';
    if (len > 0.5 && !hulls.some(h => inPolygon(h.ring, ...x.edge))) {
      defs.push(`<linearGradient id="exit-fade-${i}" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="${paper}" stop-opacity="0"/><stop offset="${(len / (len + past)).toFixed(3)}" stop-color="${paper}" stop-opacity="1"/></linearGradient>`);
      fade = `<g transform="translate(${n1(x.from[0] * k)} ${n1(x.from[1] * k)}) rotate(${n1(Math.atan2(x.dir[1], x.dir[0]) / DEG)})"><rect x="0" y="${n1(-wide / 2)}" width="${n1(len + past)}" height="${n1(wide)}" fill="url(#exit-fade-${i})"/></g>`;
    }
    // a note by an east or west edge lies along its corridor, so it is kept narrow
    const [ax, ay] = x.dir.map(Math.abs), fs = v.page ? pointsToPx(LABEL.page.note) : LABEL.offPage.note * u, lines = wrapped(x.text, line => line.length <= (ax > ay ? 16 : 28));
    const w = Math.max(...lines.map(q => q.length)) * fs * 0.56 + 14 * u, h = fs * (0.7 + 1.2 * lines.length), reach = ax * w / 2 + ay * h / 2 + 4 * u;
    const cx = Math.min(fr.r - w / 2 - 2 * u, Math.max(fr.x + w / 2 + 2 * u, x.edge[0] * k - x.dir[0] * reach)), cy = Math.min(fr.b - h / 2 - 2 * u, Math.max(fr.y + h / 2 + 2 * u, x.edge[1] * k - x.dir[1] * reach));
    return `${fade}<rect x="${n1(cx - w / 2)}" y="${n1(cy - h / 2)}" width="${n1(w)}" height="${n1(h)}" fill="${paper}" stroke="${ink}" stroke-width="${n1(1.2 * u)}"/>`
      + lines.map((q, j) => `<text x="${n1(cx)}" y="${n1(cy + fs * (0.35 + 1.2 * (j - (lines.length - 1) / 2)))}" font-size="${n1(fs)}" text-anchor="middle" fill="${ink}">${esc(q)}</text>`).join('');
  });
  const group = (id: string, body: string, attrs = '') => { if (body) parts.push(`<g id="${id}"${attrs}>${body}</g>`); };
  group('exits', exits.join(''));
  group('doors', l.doors.map(d => doorSvg(d, k, t, u, look)).join(''));
  const scale = ((v.page ? size.symbol * k : k) / 20).toFixed(3);
  group('symbols', marks.symbols.map(s => `<g transform="translate(${n1(s.x * k)} ${n1(s.y * k)})${s.angle ? ` rotate(${n1(s.angle)})` : ''} scale(${scale})">${symbol(s.kind, ink, floor)}</g>`).join(''));
  group('leaders', labels.leaders.map(([x0, y0, x1, y1]) => `<path d="M${n1(x0 * k)} ${n1(y0 * k)}L${n1(x1 * k)} ${n1(y1 * k)}"/>`).join(''), ` stroke="${ink}" stroke-width="${n1(Math.max(1, 0.8 * u))}" stroke-linecap="round"`);
  group('room-labels', labels.names.map(n => haloText(n.text, n.x * k, n.y * k + 5 * u * n.scale, size.room * k * n.scale, ink, { halo: floor }, 'font-weight="700"')).join(''));
  group('labels', labels.notes.map(q => haloText(q.text, q.x * k, q.y * k + size.note * k * 0.35, size.note * k, ink, { halo: floor }, 'font-style="italic"')).join(''));

  const { svg, band } = furniture(spec, l, look, v, side), out = { ...fr, w: fr.w + band.right, h: fr.h + band.bottom, r: fr.r + band.right, b: fr.b + band.bottom };
  const box = ({ x, y, w, h }: typeof fr, attrs: string) => `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}" ${attrs}/>`;
  return {
    unplaced: labels.unplaced,
    svg: `<svg xmlns="http://www.w3.org/2000/svg" ${sizeAttrs(out, v.unit)} font-family="${FONT}"><defs>${defs.join('')}<clipPath id="map-clip"><rect x="${fr.x}" y="${fr.y}" width="${fr.w}" height="${fr.h}"/></clipPath></defs>`
      + `${box(out, `fill="${paper}"`)}<g clip-path="url(#map-clip)">${parts.join('')}</g>${box(fr, `fill="none" stroke="${ink}" stroke-width="${n1(1.5 * u)}"`)}${svg}</svg>`,
  };
}
