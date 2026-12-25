/**
 * A settlement as SVG. Its layers are drawn in a fixed order, each its own `<g id="…">`: ground, underlay, areas, water,
 * roads, bridges, walls, buildings (as roofs), trees, grid and labels, then the scale bar and compass in a band beside
 * the map.
 */
import { idSeed, rng } from '../shared/rng.ts';
import { compassSvg, esc, FONT, haloText, n1, tidy } from '../shared/svgdraw.ts';
import { pathData } from '../shared/trace.ts';
import { frameOf, r3, sizeAttrs, type Frame, type SizeUnit } from '../shared/view.ts';
import { pointsToPx } from '../shared/page.ts';
import type { Ground } from '../terrain/index.ts';
import type { ThemeName } from '../terrain/look.ts';
import { area2, offsetRing } from '../shared/plane.ts';
import { placeFurniture, type Furniture } from '../shared/furniture.ts';
import type { BuildingGeom, SettlementLayout, Tree, WallGeom } from './layout.ts';
import { underlaySvg } from './underlay.ts';
import type { Label, RoadKind, SettlementSpec } from './spec.ts';
import { BUILDING, LABEL } from './levers.ts';
import { PALETTES, PATTERNS, type Palette } from './theme.ts';

export interface RenderSettlementOptions {
  theme: ThemeName;
  /** Pixels per cell. */
  ppu: number;
  /** Drawn on a page, with its grid, names, scale and compass; else its ground alone. */
  page: boolean;
  layout: SettlementLayout;
  unit?: SizeUnit;
  /** The terrain sheet `underlay` names, and its ground. */
  underlay?: Ground;
}

const ring = (pts: number[], k: number) => pathData([{ pts, closed: true }], k);
const line = (pts: number[], k: number, closed = false) => pathData([{ pts, closed }], k);
const toP = (pts: number[]): [number, number][] => Array.from({ length: pts.length / 2 }, (_, i) => [pts[2 * i], pts[2 * i + 1]]);

/** A pattern fill tile, `cells` across. */
function patternDef(id: string, name: string, k: number, ink: string, cells = 1): string {
  const T = Math.max(4, k * cells);
  return `<pattern id="${id}" patternUnits="userSpaceOnUse" width="${n1(T)}" height="${n1(T)}"><g transform="scale(${(T / 10).toFixed(4)})">${PATTERNS[name].replaceAll('{ink}', ink)}</g></pattern>`;
}

// ---- shapes ---------------------------------------------------------------------------------------------------------

/** A tree crown: a ring of bumps. */
function crown(cx: number, cy: number, r: number, bumps: number, fill: string, edge: string, sw: number, seed: number): string {
  const rand = rng(seed), a0 = rand() * Math.PI * 2, pts: [number, number][] = [];
  for (let i = 0; i < bumps; i++) { const a = a0 + (i / bumps) * Math.PI * 2, rr = r * (0.86 + rand() * 0.1); pts.push([cx + Math.cos(a) * rr, cy + Math.sin(a) * rr]); }
  const br = r * Math.sin(Math.PI / bumps) * 1.15;
  let d = `M${n1(pts[0][0])} ${n1(pts[0][1])}`;
  for (let i = 1; i <= bumps; i++) { const p = pts[i % bumps]; d += `A${n1(br)} ${n1(br)} 0 0 1 ${n1(p[0])} ${n1(p[1])}`; }
  return `<path d="${d}Z" fill="${fill}" stroke="${edge}" stroke-width="${n1(sw)}" stroke-linejoin="round"/>`;
}

function treeSvg(t: Tree, k: number, p: Palette, u: number, seed: number): string {
  const r = (t.size * k) / 2, x = t.x * k, y = t.y * k, sw = Math.max(0.6, 0.9 * u);
  if (t.kind === 'tree') return crown(x, y, r, 9, p.tree, p.treeDark, sw, seed) + (!p.shaded ? '' : `<circle cx="${n1(x - r * 0.25)}" cy="${n1(y - r * 0.25)}" r="${n1(r * 0.35)}" fill="#ffffff" fill-opacity="0.18"/>`);
  let d = '';
  for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, rr = i % 2 ? r * 0.55 : r; d += `${i ? 'L' : 'M'}${n1(x + Math.cos(a) * rr)} ${n1(y + Math.sin(a) * rr)}`; }
  return `<path d="${d}Z" fill="${!p.shaded ? p.paper : p.treeDark}" fill-opacity="${!p.shaded ? 1 : 0.85}" stroke="${p.treeDark}" stroke-width="${n1(sw)}" stroke-linejoin="round"/><circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(Math.max(0.6, r * 0.12))}" fill="${p.ink}"/>`;
}

// ---- roofs ----------------------------------------------------------------------------------------------------------

/** A turned rectangle's ridge: along its long axis, `inset` (0..1 of its short side) short of each end; and its corners. */
function ridgeOf(w: number[]): { a: [number, number]; b: [number, number]; corners: [number, number][]; short: number } {
  const c = toP(w), side = (i: number, j: number) => Math.hypot(c[j][0] - c[i][0], c[j][1] - c[i][1]);
  const mid = (i: number, j: number): [number, number] => [(c[i][0] + c[j][0]) / 2, (c[i][1] + c[j][1]) / 2];
  const long01 = side(0, 1) >= side(1, 2);
  return long01 ? { a: mid(0, 3), b: mid(1, 2), corners: c, short: side(1, 2) } : { a: mid(0, 1), b: mid(3, 2), corners: c, short: side(0, 1) };
}

function roofSvg(g: BuildingGeom, k: number, p: Palette, u: number): string {
  const b = g.building, roof = BUILDING[b.kind][b.shape === 'rect' ? 'roof' : 'round'], d = ring(g.outline, k), sw = Math.max(0.8, 1.1 * u), tone = p.roof[BUILDING[b.kind].material];
  const shadow = !p.shaded ? '' : `<path d="${d}" transform="translate(${n1(0.22 * k)} ${n1(0.22 * k)})" fill="#000000" fill-opacity="0.16"/>`;
  if (roof === 'none') {
    return `<path d="${d}" fill="${p.floor}" fill-opacity="0.55" stroke="${p.outerWall}" stroke-width="${n1(Math.max(1.5 * u, 0.25 * k))}" stroke-dasharray="${n1(k * 0.9)} ${n1(k * 0.35)} ${n1(k * 0.4)} ${n1(k * 0.5)}" stroke-linejoin="miter"/>`;
  }
  let g2 = `${shadow}<path d="${d}" fill="${tone}" stroke="${p.ink}" stroke-width="${n1(sw)}" stroke-linejoin="${roof === 'thatch' ? 'round' : 'miter'}"/>`;
  const ln = (dd: string, w = sw * 0.9, color = p.ridge) => `<path d="${dd}" fill="none" stroke="${color}" stroke-width="${n1(w)}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const M = (q: [number, number]) => `${n1(q[0] * k)} ${n1(q[1] * k)}`;
  if (roof === 'cone') {
    const pts = toP(g.outline), step = Math.max(1, Math.floor(pts.length / 8));
    let dd = '';
    for (let i = 0; i < pts.length; i += step) dd += `M${M([g.cx, g.cy])}L${M(pts[i])}`;
    g2 += ln(dd, sw * 0.6) + `<circle cx="${n1(g.cx * k)}" cy="${n1(g.cy * k)}" r="${n1(Math.max(1.5, 0.12 * k))}" fill="${p.ridge}"/>`;
    return g2;
  }
  if (roof === 'battlement') {
    const inset = Math.min(0.35, Math.min(b.w, b.h) * 0.12), r = offsetRing(toP(g.outline), area2(g.outline) > 0 ? -inset : inset).flat();
    g2 += `<path d="${d}" fill="none" stroke="${p.ink}" stroke-width="${n1(Math.max(2 * u, 0.3 * k))}" stroke-dasharray="${n1(0.4 * k)} ${n1(0.32 * k)}" stroke-linejoin="miter"/>`;
    g2 += `<path d="${ring(r, k)}" fill="none" stroke="${p.ink}" stroke-width="${n1(sw * 0.7)}"/>`;
    return g2;
  }
  // gable, hip and thatch: a ridge (a hip roof also runs a line from each corner to its nearer end)
  const r = ridgeOf(g.box), len = Math.hypot(r.b[0] - r.a[0], r.b[1] - r.a[1]) || 1, ux = (r.b[0] - r.a[0]) / len, uy = (r.b[1] - r.a[1]) / len;
  const cut = roof === 'hip' ? Math.min(len / 2 - 0.05, r.short / 2) : 0, a: [number, number] = [r.a[0] + ux * cut, r.a[1] + uy * cut], bb: [number, number] = [r.b[0] - ux * cut, r.b[1] - uy * cut];
  let dd = `M${M(a)}L${M(bb)}`;
  if (roof === 'hip') for (const c of r.corners) dd += `M${M(c)}L${M(Math.hypot(c[0] - a[0], c[1] - a[1]) < Math.hypot(c[0] - bb[0], c[1] - bb[1]) ? a : bb)}`;
  g2 += ln(dd, roof === 'hip' ? sw * 0.7 : sw);
  if (roof === 'thatch') {
    const r = offsetRing(toP(g.outline), area2(g.outline) > 0 ? -0.25 : 0.25).flat();
    g2 += `<path d="${ring(r, k)}" fill="none" stroke="${p.ridge}" stroke-opacity="0.5" stroke-width="${n1(sw * 0.6)}" stroke-dasharray="${n1(0.15 * k)} ${n1(0.2 * k)}"/>`;
  }
  return g2;
}

// ---- walls ----------------------------------------------------------------------------------------------------------

/**
 * A cavern wall's rough line: resampled about every half its thickness and pushed in and out by up to its thickness, lightly
 * smoothed so it reads as worn rock (none at an open line's ends). Fixed by the wall's index, so every render is the same.
 * Each point carries the unit normal of its run and its push.
 */
function cavernLine(w: WallGeom): { x: number; y: number; nx: number; ny: number; off: number }[] {
  const pts = w.closed ? [...w.pts, w.pts[0], w.pts[1]] : w.pts, step = Math.max(0.5, w.thickness * 0.45), r = rng(idSeed(`cavern-${w.index}`));
  const at: { x: number; y: number; nx: number; ny: number; off: number }[] = [];
  for (let i = 0; i + 3 < pts.length; i += 2) {
    const dx = pts[i + 2] - pts[i], dy = pts[i + 3] - pts[i + 1], len = Math.hypot(dx, dy);
    if (len < 1e-9) continue;
    const n = Math.max(1, Math.round(len / step));
    for (let j = 0; j < n; j++) at.push({ x: pts[i] + (dx * j) / n, y: pts[i + 1] + (dy * j) / n, nx: -dy / len, ny: dx / len, off: 0 });
  }
  if (!w.closed && at.length) { const q = at[at.length - 1]; at.push({ ...q, x: pts[pts.length - 2], y: pts[pts.length - 1] }); }
  const raw = at.map(() => (r() - 0.5) * 2 * w.thickness), m = raw.length;
  at.forEach((q, i) => {
    let s = 0, c = 0;
    for (let d = -1; d <= 1; d++) { const j = i + d; if (w.closed || (j >= 0 && j < m)) { const wt = d ? 1 : 2; s += raw[((j % m) + m) % m] * wt; c += wt; } }
    q.off = s / c;
  });
  if (!w.closed && m) { at[0].off = 0; at[m - 1].off = 0; }
  return at;
}

/**
 * A cavern's edge: its rough line, with solid rock beyond it when it is closed (everything outside the ring), a heavy ink edge,
 * a fainter ledge a little into the rock, and short strokes of the rock face along the edge.
 */
function cavernSvg(w: WallGeom, k: number, p: Palette, sw: number, th: number, W: number, H: number): string {
  const at = cavernLine(w), m = at.length;
  if (m < 2) return '';
  const rough = (extra: number) => at.flatMap(q => [q.x + q.nx * (q.off + extra), q.y + q.ny * (q.off + extra)]);
  // the rock's side: outside a closed ring (whichever way the ring runs); the left of an open line
  const ring = rough(0), out = w.closed ? (area2(w.pts) > 0 ? -1 : 1) : 1, path = (q: number[], closed: boolean) => pathData([{ pts: q, closed }], k);
  let g = '';
  if (w.closed) g += `<path d="M${-k} ${-k}H${n1(W + k)}V${n1(H + k)}H${-k}Z${path(ring, true)}" fill="${p.wall.cavern}" fill-rule="evenodd"/>`;
  g += `<path d="${path(rough(out * w.thickness * 0.45), w.closed)}" fill="none" stroke="${p.ink}" stroke-width="${n1(sw * 0.7)}" stroke-opacity="0.55" stroke-linejoin="round"/>`;
  // the rock face: a short stroke into the rock at every other point
  let face = '';
  for (let i = 0; i < m; i += 2) {
    const q = at[i], x = q.x + q.nx * q.off, y = q.y + q.ny * q.off, len = w.thickness * (0.35 + (0.25 * ((i * 7) % 5)) / 4);
    face += `M${n1(x * k)} ${n1(y * k)}L${n1((x + q.nx * out * len) * k)} ${n1((y + q.ny * out * len) * k)}`;
  }
  g += `<path d="${face}" stroke="${p.ink}" stroke-width="${n1(sw * 0.8)}" stroke-linecap="round" stroke-opacity="0.8"/>`;
  g += `<path d="${path(ring, w.closed)}" fill="none" stroke="${p.ink}" stroke-width="${n1(Math.max(sw * 2.2, th * 0.12))}" stroke-linejoin="round" stroke-linecap="round"/>`;
  return g;
}

function wallSvg(w: WallGeom, k: number, p: Palette, u: number, W: number, H: number, defs: string[]): string {
  const d = line(w.pts, k, w.closed), th = w.thickness * k, sw = Math.max(0.8, 1.1 * u), tone = p.wall[w.kind];
  const mid = `wall-gates-${w.index}`, cut = w.gates.map(g => `<rect x="${n1(-g.width * k / 2)}" y="${n1(-th * 2)}" width="${n1(g.width * k)}" height="${n1(th * 4)}" transform="translate(${n1(g.x * k)} ${n1(g.y * k)}) rotate(${n1(g.angle)})" fill="#000"/>`).join('');
  if (cut) defs.push(`<mask id="${mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="${n1(W)}" height="${n1(H)}"><rect width="${n1(W)}" height="${n1(H)}" fill="#fff"/>${cut}</mask>`);
  const S = (width: number, color: string, extra = '') => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${n1(width)}"${extra.includes('linecap') ? '' : ' stroke-linejoin="miter" stroke-linecap="butt"'}${extra}/>`;
  let body = '';
  const dots = (step: number, r: number, fill: string, edge: string) => {
    const pts = w.closed ? [...w.pts, w.pts[0], w.pts[1]] : w.pts;
    let s = '', carry = 0;
    for (let i = 0; i + 3 < pts.length; i += 2) {
      const dx = pts[i + 2] - pts[i], dy = pts[i + 3] - pts[i + 1], len = Math.hypot(dx, dy);
      let t = carry;
      for (; t <= len; t += step) s += `<circle cx="${n1((pts[i] + (dx * t) / len) * k)}" cy="${n1((pts[i + 1] + (dy * t) / len) * k)}" r="${n1(r)}" fill="${fill}" stroke="${edge}" stroke-width="${n1(sw * 0.7)}"/>`;
      carry = t - len;
    }
    return s;
  };
  if (w.kind === 'curtain') body = S(th + 2 * sw, p.ink) + S(th, tone) + S(th * 0.28, p.ink, ` stroke-dasharray="${n1(th * 0.45)} ${n1(th * 0.35)}"`);
  else if (w.kind === 'ruined') body = S(th + 2 * sw, p.ink, ` stroke-dasharray="${n1(k * 3)} ${n1(k * 1.2)} ${n1(k * 1.5)} ${n1(k * 0.9)}"`) + S(th, tone, ` stroke-dasharray="${n1(k * 3)} ${n1(k * 1.2)} ${n1(k * 1.5)} ${n1(k * 0.9)}"`);
  else if (w.kind === 'drystone') body = S(th + 2 * sw, p.ink) + S(th, !p.shaded ? p.paper : tone) + S(th * 0.45, p.ink, ` stroke-dasharray="${n1(th * 0.3)} ${n1(th * 0.5)}" stroke-opacity="0.7"`);
  else if (w.kind === 'cavern') body = cavernSvg(w, k, p, sw, th, W, H);
  else if (w.kind === 'palisade') body = S(th * 0.5, p.wall.palisade) + dots(th * 0.95, th / 2, p.post, p.ink);
  else if (w.kind === 'hedge') body = S(th, !p.shaded ? p.paper : tone, ' stroke-linecap="round" stroke-linejoin="round"') + dots(th * 0.7, th * 0.52, !p.shaded ? p.paper : tone, p.treeDark);
  else body = S(Math.max(sw, th * 0.6), tone) + dots(Math.max(1, 6 / Math.max(1, th / k)) * k * 0.25 + k, Math.max(sw, th * 0.7), tone, p.ink);
  let g = `<g${cut ? ` mask="url(#${mid})"` : ''}>${body}</g>`;
  // towers, then the gates over the openings
  for (const t of w.towers) {
    const r = (t.size * k) / 2;
    g += t.shape === 'square'
      ? `<g transform="translate(${n1(t.x * k)} ${n1(t.y * k)}) rotate(${n1(t.angle)})"><rect x="${n1(-r)}" y="${n1(-r)}" width="${n1(2 * r)}" height="${n1(2 * r)}" fill="${p.tower}" stroke="${p.ink}" stroke-width="${n1(sw * 1.3)}"/><rect x="${n1(-r * 0.7)}" y="${n1(-r * 0.7)}" width="${n1(1.4 * r)}" height="${n1(1.4 * r)}" fill="none" stroke="${p.ink}" stroke-width="${n1(sw * 0.6)}"/></g>`
      : `<circle cx="${n1(t.x * k)}" cy="${n1(t.y * k)}" r="${n1(r)}" fill="${p.tower}" stroke="${p.ink}" stroke-width="${n1(sw * 1.3)}"/><circle cx="${n1(t.x * k)}" cy="${n1(t.y * k)}" r="${n1(r * 0.68)}" fill="none" stroke="${p.ink}" stroke-width="${n1(sw * 0.6)}"/>`;
  }
  for (const gt of w.gates) {
    const gw = gt.width * k, depth = Math.max(th * 2.2, k * 1.2);
    let s = '';
    if (gt.kind === 'gatehouse') {
      s += `<rect x="${n1(-gw / 2 - th)}" y="${n1(-depth / 2)}" width="${n1(gw + 2 * th)}" height="${n1(depth)}" fill="${p.tower}" stroke="${p.ink}" stroke-width="${n1(sw * 1.2)}"/>`;
      s += `<rect x="${n1(-gw / 2)}" y="${n1(-depth / 2 - sw)}" width="${n1(gw)}" height="${n1(depth + 2 * sw)}" fill="${p.road.street.fill}"/>`;
      s += `<path d="M${n1(-gw / 2)} ${n1(-depth / 2)}V${n1(depth / 2)}M${n1(gw / 2)} ${n1(-depth / 2)}V${n1(depth / 2)}" stroke="${p.ink}" stroke-width="${n1(sw)}"/>`;
      const n = Math.max(3, Math.round(gt.width * 3));
      for (const y of [-depth * 0.25, depth * 0.25]) for (let i = 0; i < n; i++) s += `<circle cx="${n1(-gw / 2 + (gw * (i + 0.5)) / n)}" cy="${n1(y)}" r="${n1(Math.max(0.8, 0.07 * k))}" fill="${p.ink}"/>`;
    } else {
      const leaf = (x: number, lw: number) => `<rect x="${n1(x)}" y="${n1(-th * 0.2)}" width="${n1(lw)}" height="${n1(th * 0.4)}" fill="${p.door}" stroke="${p.ink}" stroke-width="${n1(sw)}"/>`;
      s += gt.kind === 'gate' ? leaf(-gw / 2, gw / 2) + leaf(0, gw / 2) : leaf(-gw / 2, gw);
      s += `<path d="M${n1(-gw / 2)} ${n1(-th * 0.6)}V${n1(th * 0.6)}M${n1(gw / 2)} ${n1(-th * 0.6)}V${n1(th * 0.6)}" stroke="${p.ink}" stroke-width="${n1(sw * 1.6)}"/>`;
    }
    g += `<g transform="translate(${n1(gt.x * k)} ${n1(gt.y * k)}) rotate(${n1(gt.angle)})">${s}</g>`;
  }
  return `<g id="wall-${w.index}">${g}</g>`;
}

// ---- the band ---------------------------------------------------------------------------------------------------------

/** A round number of cells for the scale bar, about a fifth of the map across. */
function scaleCells(width: number): number {
  const target = width / 5;
  return [1, 2, 4, 5, 6, 8, 10, 12, 16, 20, 24, 30, 40, 50, 60, 80, 100].find(n => n >= target * 0.75) ?? Math.max(1, Math.round(target));
}

/** The scale and the compass, in a band under the map. */
function furniture({ grid, scale: { perCell, unit } }: SettlementSpec, fr: Frame, k: number, { paper, ink }: Palette): Furniture {
  const n = scaleCells(fr.w / k), length = n * k, parts = Math.min(4, n), w = length + 34, h = 40;
  const write = (text: string, x: number, y: number, size: number) => `<text x="${n1(x)}" y="${n1(y)}" font-size="${n1(size)}" fill="${ink}" text-anchor="middle">${esc(text)}</text>`;
  const scale = (bx: number, by: number) => {
    const x = bx + 17, y = by + 18;
    return `<g id="scale"><rect x="${n1(bx)}" y="${n1(by)}" width="${n1(w)}" height="${h}" rx="4" fill="${paper}" fill-opacity="0.94" stroke="${ink}" stroke-width="1"/>`
      + Array.from({ length: parts }, (_, i) => `<rect x="${n1(x + (length / parts) * i)}" y="${n1(y)}" width="${n1(length / parts)}" height="5" fill="${i % 2 ? paper : ink}" stroke="${ink}" stroke-width="0.8"/>`).join('')
      + write('0', x, y - 5, 11) + write(`${tidy(n * perCell)} ${unit}`, x + length, y - 5, 11) + write(`1 square = ${tidy(grid.size * perCell)} ${unit}`, x + length / 2, y + 16, 9.35) + '</g>';
  };
  return placeFurniture([{ rank: 1, w, h, draw: scale }, { rank: 3, w: 44, h: 56, draw: (x, y) => compassSvg(x + 22, y + 34, 18, { ink, paper }) }], fr, 'bottom', 12);
}

function labelSvg(l: Label, k: number, p: Palette): string {
  const fs = pointsToPx(LABEL[l.kind]);
  return haloText(l.text, l.x * k, l.y * k + fs * 0.35, fs, p.ink, p, l.kind === 'name' ? 'font-weight="700"' : 'font-style="italic"');
}

// ---- the sheet --------------------------------------------------------------------------------------------------------

export function renderSettlementSvg(spec: SettlementSpec, o: RenderSettlementOptions): string {
  const k = o.ppu, W = spec.cols * k, H = spec.rows * k, u = o.page ? 1 : k / 24, theme = o.theme, p = PALETTES[theme];
  const l = o.layout, fr = frameOf(undefined, spec.cols, spec.rows, k);
  const parts: string[] = [], defs: string[] = [], sw = Math.max(0.6, 0.9 * u);
  const pat = new Set<string>(), usePat = (name: string, cells = 1) => { const id = `p-${name}`; if (!pat.has(id)) { pat.add(id); defs.push(patternDef(id, name, k, p.patternInk, cells)); } return `url(#${id})`; };

  parts.push(`<rect id="ground" width="${n1(W)}" height="${n1(H)}" fill="${p.ground[spec.ground]}"/>`);
  if (o.underlay) parts.push(underlaySvg(spec, o.underlay, k, theme, u));

  if (spec.areas.length) {
    let g = '';
    for (const a of spec.areas) {
      const st = p.area[a.kind], d = ring(a.points, k);
      g += `<path d="${d}" fill="${st.fill}"${st.edge ? ` stroke="${st.edge}" stroke-width="${n1(sw * 1.4)}"${st.line === 'dashed' ? ` stroke-dasharray="${n1(k * 0.5)} ${n1(k * 0.25)}"` : ''}` : ''}/>`;
      if (st.pattern) g += `<path d="${d}" fill="${usePat(st.pattern, st.cells)}"/>`;
      if (!p.shaded && !st.edge) g += `<path d="${d}" fill="none" stroke="${p.ink}" stroke-width="${n1(sw * 0.7)}" stroke-opacity="0.6"/>`;
    }
    parts.push(`<g id="areas">${g}</g>`);
  }

  if (l.water.length) {
    const edge = l.water.map(w => (w.area ? `<path d="${ring(w.pts, k)}" fill="${p.waterEdge}" stroke="${p.waterEdge}" stroke-width="${n1(sw * 2.4)}" stroke-linejoin="round"/>` : `<path d="${line(w.pts, k, w.closed)}" fill="none" stroke="${p.waterEdge}" stroke-width="${n1(w.width * k + sw * 2.4)}" stroke-linecap="round" stroke-linejoin="round"/>`)).join('');
    const fill = (paint: string) => l.water.map(w => (w.area ? `<path d="${ring(w.pts, k)}" fill="${paint}"/>` : `<path d="${line(w.pts, k, w.closed)}" fill="none" stroke="${paint}" stroke-width="${n1(w.width * k)}" stroke-linecap="round" stroke-linejoin="round"/>`)).join('');
    parts.push(`<g id="water">${edge}${fill(p.water)}${p.waterPattern ? fill(usePat(p.waterPattern, 1.5)) : ''}</g>`);
  }

  if (l.roads.length) {
    const sorted = [...l.roads].sort((a, b) => b.width - a.width);
    let edges = '', fills = '';
    for (const r of sorted) {
      const st = p.road[r.kind as RoadKind], d = line(r.pts, k), w = r.width * k;
      if (st.line === 'dashed') { fills += `<path d="${d}" fill="none" stroke="${st.edge}" stroke-width="${n1(Math.max(sw, w * 0.5))}" stroke-dasharray="${n1(w * 1.2)} ${n1(w * 0.8)}" stroke-linecap="round" stroke-linejoin="round"/>`; continue; }
      const cap = st.line === 'ruts' ? 'butt' : 'round';
      edges += `<path d="${d}" fill="none" stroke="${st.edge}" stroke-width="${n1(w + (st.line === 'ruts' ? 0 : sw * 2.2))}" stroke-linecap="${cap}" stroke-linejoin="round"/>`;
      fills += `<path d="${d}" fill="none" stroke="${st.line === 'ruts' ? p.ground[spec.ground] : st.fill}" stroke-width="${n1(st.line === 'ruts' ? w * 0.62 : w)}" stroke-linecap="${cap}" stroke-linejoin="round"/>`;
    }
    parts.push(`<g id="roads">${edges}${fills}</g>`);
  }

  if (l.bridges.length) {
    let g = '';
    for (const b of l.bridges) {
      const len = Math.hypot(b.x1 - b.x0, b.y1 - b.y0) * k, a = (Math.atan2(b.y1 - b.y0, b.x1 - b.x0) * 180) / Math.PI, bw = b.width * k;
      g += `<g transform="translate(${n1(b.x0 * k)} ${n1(b.y0 * k)}) rotate(${n1(a)})"><rect x="0" y="${n1(-bw / 2)}" width="${n1(len)}" height="${n1(bw)}" fill="${p.bridge}" stroke="${p.ink}" stroke-width="${n1(sw)}"/><path d="M0 ${n1(-bw / 2 + sw * 1.5)}H${n1(len)}M0 ${n1(bw / 2 - sw * 1.5)}H${n1(len)}" stroke="${p.ink}" stroke-width="${n1(sw * 1.6)}"/></g>`;
    }
    parts.push(`<g id="bridges">${g}</g>`);
  }

  // a cavern's rock is solid: it is drawn over the grid (and over anything beyond its edge), in a layer of its own after it
  const caverns = l.walls.filter(w => w.kind === 'cavern'), others = l.walls.filter(w => w.kind !== 'cavern');
  if (others.length) parts.push(`<g id="walls">${others.map(w => wallSvg(w, k, p, u, W, H, defs)).join('')}</g>`);

  if (l.buildings.length) parts.push(`<g id="buildings">${l.buildings.map(b => roofSvg(b, k, p, u)).join('')}</g>`);

  if (l.trees.length)
    parts.push(`<g id="trees">${l.trees.map((t, i) => treeSvg(t, k, p, u, idSeed(`${t.x.toFixed(2)},${t.y.toFixed(2)}`) ^ i)).join('')}</g>`);

  if (o.page) {
    let d = '';
    for (let x = 0; x <= spec.cols + 1e-9; x += spec.grid.size) d += `M${n1(x * k)} 0V${n1(H)}`;
    for (let y = 0; y <= spec.rows + 1e-9; y += spec.grid.size) d += `M0 ${n1(y * k)}H${n1(W)}`;
    parts.push(`<g id="grid" fill="none"><path d="${d}" stroke="${p.grid}" stroke-opacity="${p.gridOpacity}" stroke-width="${n1(0.9 * u)}"/></g>`);
  }
  if (caverns.length) parts.push(`<g id="caverns">${caverns.map(w => wallSvg(w, k, p, u, W, H, defs)).join('')}</g>`);

  if (o.page) {
    const fs = pointsToPx(LABEL.place);
    let names = '';
    for (const { building: b, cx, cy } of l.buildings) if (b.label) names += haloText(b.label, cx * k, cy * k + fs * 0.3, fs, p.ink, p, 'font-weight="700"');
    for (const a of spec.areas) if (a.label) { const xs = a.points.filter((_, i) => i % 2 === 0), ys = a.points.filter((_, i) => i % 2 === 1); names += haloText(a.label, ((Math.min(...xs) + Math.max(...xs)) / 2) * k, ((Math.min(...ys) + Math.max(...ys)) / 2) * k, fs, p.ink, p, 'font-style="italic"'); }
    for (const r of l.roads) {
      const label = spec.roads[r.index].label;
      if (!label || r.pts.length < 4) continue;
      const i = Math.floor((r.pts.length / 2 - 1) / 2) * 2, x0 = r.pts[i], y0 = r.pts[i + 1], x1 = r.pts[i + 2], y1 = r.pts[i + 3];
      let a = (Math.atan2(y1 - y0, x1 - x0) * 180) / Math.PI;
      if (a > 90) a -= 180; else if (a < -90) a += 180;
      const mx = ((x0 + x1) / 2) * k, my = ((y0 + y1) / 2) * k;
      names += `<g transform="rotate(${n1(a)} ${n1(mx)} ${n1(my)})">${haloText(label, mx, my + fs * 0.35, fs * 0.9, p.ink, p, 'font-style="italic"')}</g>`;
    }
    if (names) parts.push(`<g id="names">${names}</g>`);
    if (spec.overlay.labels.length) parts.push(`<g id="labels">${spec.overlay.labels.map(lb => labelSvg(lb, k, p)).join('')}</g>`);
  }

  // the map in a frame, and the band of plain paper beside it
  const { svg: beyond, band } = o.page ? furniture(spec, fr, k, p) : { svg: '', band: { right: 0, bottom: 0 } };
  const out = { ...fr, w: fr.w + band.right, h: fr.h + band.bottom };
  const rect = (f: { x: number; y: number; w: number; h: number }, attrs: string) => (o.page ? `<rect x="${n1(f.x)}" y="${n1(f.y)}" width="${n1(f.w)}" height="${n1(f.h)}" ${attrs}/>` : '');
  return `<svg xmlns="http://www.w3.org/2000/svg" ${sizeAttrs(out, o.unit)} font-family="${FONT}"><defs>${defs.join('')}<clipPath id="map-clip"><rect x="${n1(fr.x)}" y="${n1(fr.y)}" width="${n1(fr.w)}" height="${n1(fr.h)}"/></clipPath></defs>${rect(out, `fill="${p.paper}"`)}<g clip-path="url(#map-clip)">${parts.join('')}</g>${rect(fr, `fill="none" stroke="${p.ink}" stroke-width="${n1(1.5 * u)}"`)}${beyond}</svg>`;
}

/** The size on a page of a settlement at `k` pixels a cell, and of the band under it. */
export function settlementRenderSize(spec: SettlementSpec, k: number): { width: number; height: number } {
  const fr = frameOf(undefined, spec.cols, spec.rows, k), { band } = furniture(spec, fr, k, PALETTES.color);
  return { width: r3(fr.w + band.right), height: r3(fr.h + band.bottom) };
}
