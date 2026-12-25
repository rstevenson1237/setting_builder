/** A sheet, or a window on it, as SVG: the land or its hexes, rivers, roads, contours, the grid, symbols and labels, and under it a band with the scale, the compass and the legend. */
import { placeLabels, pointsToPx, textBox, type Box } from '../shared/page.ts';
import { compassSvg, esc, FONT, haloText, n1, tidy } from '../shared/svgdraw.ts';
import { pathData } from '../shared/trace.ts';
import { frameOf, PX_PER_MM, sizeAttrs, type Crop, type Frame, type SizeUnit } from '../shared/view.ts';
import { terrainsOn, type Field } from './generate.ts';
import { corner, drawIcon, hexMap, ICONS, NEIGHBOURS, riverToHex, type Hex, type HexMap } from './hexes.ts';
import { contours, landSvg, layers, patternDefs } from './land.ts';
import { isWater, type Terrain } from './levers.ts';
import { LABEL, NAMES, SYMBOL_MM, SYMBOLS, THEME, type Theme, type ThemeName } from './look.ts';
import type { TerrainSpec } from './spec.ts';

export interface View {
  theme: ThemeName;
  /** Pixels to a square, and to a line one wide. */
  k: number;
  u: number;
  window: Crop;
  unit?: SizeUnit;
  /** The ground alone: no grid, marks or band. */
  bare: boolean;
}

const symbolSvg = (kind: string, x: number, y: number, size: number, look: Theme): string =>
  `<g transform="translate(${n1(x)} ${n1(y)}) scale(${(size / 20).toFixed(3)})">${SYMBOLS[kind].svg.replaceAll('{ink}', look.ink).replaceAll('{fill}', look.symbol)}</g>`;

// ---- hexes ------------------------------------------------------------------------------------------------------------

const outline = (h: { x: number; y: number }, radius: number, k: number): string => `M${[0, 1, 2, 3, 4, 5].map(i => corner(h, radius, i).map(v => n1(v * k)).join(' ')).join('L')}Z`;
/** An icon's fill and ink, or in black and white the page's. */
const hexColours = (h: Hex['icon'], theme: ThemeName) => (theme === 'bw' ? { fill: THEME.bw.paper, ink: THEME.bw.ink } : h);

/** The hexes of land, the rivers over them, and over those the hexes of water, so that a river ends at the shore it runs into; and the coast along the hexes' edges. */
function hexSvg(hexed: HexMap, f: Field, m: TerrainSpec, { theme, k, u }: View): string {
  const { hexes, radius } = hexed, look = THEME[theme], sea = hexes.filter(h => h.icon.sea);
  const ground = (of: Hex[], id: string): string => {
    if (!of.length) return '';
    let fills = '', icons = '';
    for (const [icon, held] of Map.groupBy(of, h => h.icon)) {
      const { fill, ink } = hexColours(icon, theme), drawn = drawIcon(icon, radius * k, ink);
      // edged in its own fill, so that no paper shows between hexes
      fills += `<path d="${held.map(h => outline(h, radius, k)).join('')}" fill="${fill}" stroke="${fill}" stroke-width="${n1(0.6 * u)}"/>`;
      for (const h of held) if (h.whole) icons += `<g transform="translate(${n1(h.x * k)} ${n1(h.y * k)})">${drawn}</g>`;
    }
    return `<g id="${id}">${fills}${icons}</g>`;
  };
  let rivers = '';
  if (f.rivers.length) {
    const d = pathData(f.rivers.map(r => ({ pts: riverToHex(hexed, r), closed: false })), k), w = 0.1 * m.grid.size * k;
    rivers = `<g id="rivers" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${d}" stroke="${look.hexRiver.bank}" stroke-opacity="${look.hexRiver.opacity}" stroke-width="${n1(w * 1.8)}"/><path d="${d}" stroke="${look.hexRiver.colour}" stroke-width="${n1(w)}"/></g>`;
  }
  const land = new Set(hexes.filter(h => !h.icon.sea).map(h => `${h.q},${h.r}`));
  const coast = sea.flatMap(h => NEIGHBOURS.map(([q, r], i) => (land.has(`${h.q + q},${h.r + r}`) ? `M${[corner(h, radius, i), corner(h, radius, i + 1)].map(p => p.map(v => n1(v * k)).join(' ')).join('L')}` : ''))).join('');
  return ground(hexes.filter(h => !h.icon.sea), 'terrain') + rivers + ground(sea, 'water')
    + (coast && `<path id="coast" d="${coast}" fill="none" stroke="${look.coast.colour}" stroke-width="${n1(look.coast.width * 1.6 * u)}" stroke-linecap="round"/>`);
}

// ---- smooth land ------------------------------------------------------------------------------------------------------

/** The land and its rivers: the rivers' banks stop at the shore, and their water runs over it into the lake or sea. */
function smoothSvg(m: TerrainSpec, f: Field, { theme, k, u }: View, fr: Frame): { ground: string; rivers: string; contours: string; defs: string } {
  const look = THEME[theme], painted = layers(f), sheet = `width="${m.cols * k}" height="${m.rows * k}"`, bank = n1(look.bank.width * 2 * u);
  const d = pathData(f.rivers.map(r => ({ pts: r.outline, closed: true })), k), sea = painted.findIndex(l => isWater(l.terrain));
  const water = sea > 0 ? pathData(painted[sea].lines, k) : sea ? '' : `M0 0H${n1(m.cols * k)}V${n1(m.rows * k)}H0Z`;
  const mask = (id: string, out: string) => `<mask id="${id}" maskUnits="userSpaceOnUse" x="${fr.x}" y="${fr.y}" width="${fr.w}" height="${fr.h}"><rect ${sheet} fill="#fff"/>${out}</mask>`;
  const lines = contours(m, f).map(({ level, lines }) => `<path d="${pathData(lines, k)}" stroke-width="${n1((level % m.topo.majorEvery ? look.contour.width : look.contour.major) * u)}"/>`).join('');
  return {
    ground: `<g id="terrain">${landSvg(m, painted, look, k, u)}</g>`,
    rivers: d && `<g id="rivers" stroke-linejoin="round"><g mask="url(#river-land)"><path d="${d}" fill="${look.bank.colour}" stroke="${look.bank.colour}" stroke-width="${bank}"/></g><path d="${d}" fill="${look.ground.water.fill}"/></g>`,
    contours: `<g id="contours"${d ? ' mask="url(#no-river)"' : ''} fill="none" stroke="${look.contour.colour}" stroke-opacity="${look.contour.opacity}" stroke-linejoin="round" stroke-linecap="round">${lines}</g>`,
    defs: patternDefs(painted.map(l => l.terrain), look, k) + (d && mask('river-land', water && `<path d="${water}" fill="#000" fill-rule="evenodd"/>`) + mask('no-river', `<path d="${d}" fill="#000" stroke="#000" stroke-width="${bank}" stroke-linejoin="round"/>`)),
  };
}

// ---- marks ------------------------------------------------------------------------------------------------------------

/** The grid's lines: squares, or whole hexes in one path, which does not darken where it runs over itself. */
function gridPath({ cols, rows, grid: { type, size } }: TerrainSpec, k: number): string {
  let d = '';
  if (type === 'square') {
    for (let x = 0; x <= cols + 1e-9; x += size) d += `M${n1(x * k)} 0V${n1(rows * k)}`;
    for (let y = 0; y <= rows + 1e-9; y += size) d += `M0 ${n1(y * k)}H${n1(cols * k)}`;
    return d;
  }
  const radius = size / Math.sqrt(3);
  for (let c = 0; c * 1.5 * radius - radius < cols; c++) for (let r = -1; r * size - size < rows; r++) d += outline({ x: radius + c * 1.5 * radius, y: size / 2 + r * size + (c % 2 ? size / 2 : 0) }, radius, k);
  return d;
}

/** The symbols and the labels, each label moved clear of the symbols and the labels before it; and those no room was found for. */
function marksSvg(m: TerrainSpec, look: Theme, theme: ThemeName, k: number): { svg: string; unplaced: { text: string }[] } {
  const { symbols, labels } = m.overlay, z = SYMBOL_MM * PX_PER_MM;
  const texts = labels.map(l => ({ ...l, text: l.kind === 'region' ? l.text.toUpperCase() : l.text, size: pointsToPx(LABEL[l.kind]), spacing: l.kind === 'region' ? 0.18 : 0 }));
  const boxes = texts.map(({ text, size, spacing, x, y }) => ({ x: x * k, y: y * k, clear: 0, box: textBox(text, x * k, y * k + size * 0.35, size, { bold: true, spacing: size * spacing }) }));
  const placed = placeLabels(boxes, symbols.map((s): Box => ({ x: s.x * k - z / 2, y: s.y * k - z / 2, w: z, h: z })), { x: 0, y: 0, w: m.cols * k, h: m.rows * k }, PX_PER_MM * 0.3);
  // over hexes a symbol stands on a disc, clear of the drawing under it
  const disc = (x: number, y: number) => (m.grid.type === 'hex' ? `<circle cx="${n1(x)}" cy="${n1(y)}" r="${n1(z * 0.62)}" fill="${look.halo}" fill-opacity="${theme === 'bw' ? 1 : 0.85}"/>` : '');
  return {
    svg: (symbols.length ? `<g id="symbols">${symbols.map(s => disc(s.x * k, s.y * k) + symbolSvg(s.kind, s.x * k, s.y * k, z, look)).join('')}</g>` : '')
      + (labels.length ? `<g id="labels">${texts.map(({ text, size, spacing, kind }, i) => haloText(text, placed[i].x, placed[i].y + size * 0.35, size, look.label[kind], look, `font-weight="700"${spacing ? ` letter-spacing="${n1(size * spacing)}"` : ''}`)).join('')}</g>` : ''),
    unplaced: labels.flatMap(({ text }, i) => (placed[i].placed ? [] : [{ text }])),
  };
}

// ---- the band ---------------------------------------------------------------------------------------------------------

/** A round number of squares for the scale bar, about a fifth of the map across. */
function scaleCells(width: number): number {
  const target = width / 5;
  return [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50].find(n => n >= target * 0.75) ?? Math.max(1, Math.round(target));
}

/** A piece of the band: its size, and its drawing from its top-left corner. */
interface Piece { id: string; w: number; h: number; draw: (x: number, y: number) => string }

function pieces(m: TerrainSpec, f: Field, hexed: HexMap | null, on: Terrain[], { theme, k }: View, fr: Frame): { scale: Piece; compass?: Piece; legend: Piece } {
  const look = THEME[theme], { ink, paper } = look, { perCell, unit } = m.scale;
  const box = (x: number, y: number, w: number, h: number) => `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}" rx="4" fill="${paper}" fill-opacity="0.92" stroke="${ink}" stroke-width="1"/>`;
  const write = (text: string, x: number, y: number, size: number, attrs = '') => `<text x="${n1(x)}" y="${n1(y)}" font-size="${n1(size)}" fill="${ink}"${attrs}>${esc(text)}</text>`;

  const n = scaleCells(fr.w / k), length = n * k;
  const scale: Piece = { id: 'scale', w: length + 34, h: 40, draw: (bx, by) => {
    const x = bx + 8, y = by + 18, mid = ' text-anchor="middle"';
    return box(bx, by, length + 34, 40) + [0, 1, 2, 3].map(i => `<rect x="${n1(x + (length / 4) * i)}" y="${n1(y)}" width="${n1(length / 4)}" height="5" fill="${i % 2 ? paper : ink}" stroke="${ink}" stroke-width="0.8"/>`).join('')
      + write('0', x, y - 5, 11, mid) + write(`${tidy(n * perCell)} ${unit}`, x + length, y - 5, 11, mid)
      + write(`1 ${m.grid.type} = ${tidy(m.grid.size * perCell)} ${unit}`, x + length / 2, y + 16, 9.35, mid);
  } };
  const compass: Piece = { id: 'compass', w: 36, h: 53, draw: (x, y) => compassSvg(x + 18, y + 35, 18, look) };

  type Row = { name: string; draw: (x: number, y: number, w: number, h: number) => string };
  const inWindow = ({ x, y, whole }: Hex) => whole && x * k > fr.x && x * k < fr.r && y * k > fr.y && y * k < fr.b, across = (x: number, y: number, w: number) => `M${n1(x)} ${n1(y)}h${n1(w)}`;
  const ground: Row[] = hexed
    ? [...ICONS.values()].filter(icon => hexed.hexes.some(h => h.icon === icon && inWindow(h))).map(icon => ({ name: icon.name, draw: (x, y, w, h) => {
      const { fill, ink: line } = hexColours(icon, theme), at = { x: x + w / 2, y: y + h / 2 };
      return `<path d="${outline(at, h * 0.64, 1)}" fill="${fill}" stroke="${ink}" stroke-width="0.6"/><g transform="translate(${n1(at.x)} ${n1(at.y)})">${drawIcon(icon, h * 0.64, line)}</g>`;
    } }))
    : on.map(t => ({ name: NAMES[t], draw: (x, y, w, h) => {
      const rect = `<rect x="${n1(x)}" y="${n1(y)}" width="${n1(w)}" height="${n1(h)}"`, { fill, pattern } = look.ground[t];
      return `${rect} fill="${fill}" stroke="${ink}" stroke-width="0.6"/>${pattern ? `${rect} fill="url(#pat-${t})"/>` : ''}`;
    } }));
  const rows: Row[] = [
    ...ground,
    ...(f.rivers.length ? [{ name: 'River', draw: (x: number, y: number, w: number, h: number) => {
      const edge = look.bank.width;
      return `<path d="${across(x, y + h / 2, w)}" stroke="${look.bank.colour}" stroke-width="5"/><path d="${across(x + edge, y + h / 2, w - 2 * edge)}" stroke="${look.ground.water.fill}" stroke-width="${n1(5 - 2 * edge)}"/>`;
    } }] : []),
    ...(f.roads.length ? [{ name: 'Road', draw: (x: number, y: number, w: number, h: number) => `<path d="${across(x, y + h / 2, w)}" stroke="${look.road}" stroke-width="2" stroke-dasharray="5 3"/>` }] : []),
    ...Object.entries(SYMBOLS).flatMap(([kind, { legend }]): Row[] => (legend && m.overlay.symbols.some(s => s.kind === kind) ? [{ name: legend, draw: (x, y, w, h) => symbolSvg(kind, x + w / 2, y + h / 2, 15, look) }] : [])),
  ];
  const columns = rows.length > 12 ? 2 : 1, per = Math.ceil(rows.length / columns), rh = hexed ? 20 : 18, cw = hexed ? 165 : 150, w = cw * columns, h = per * rh + 12;
  const legend: Piece = { id: 'legend', w, h, draw: (x, y) => box(x, y, w, h) + rows.map((row, i) => {
    const sx = x + 8 + Math.floor(i / per) * cw, sy = y + 8 + (i % per) * rh, sw = 24, sh = rh - 5;
    return row.draw(sx, sy, sw, sh) + write(row.name, sx + sw + 7, sy + sh / 2 + 4.2, 12);
  }).join('') };
  return { scale, ...(m.compass && { compass }), legend };
}

/** The band under the map: the scale at its left, the legend at its right and the compass between; where they do not fit in line, the legend below the others and no wider than the map. */
function bandSvg({ scale, compass, legend }: ReturnType<typeof pieces>, look: Theme, fr: Frame): { svg: string; h: number } {
  const pad = 12, row = compass ? [scale, compass] : [scale], beside = [...row, legend].reduce((s, p) => s + p.w + pad, pad) <= fr.w;
  const size = beside ? 1 : Math.min(1, (fr.w - 2 * pad) / legend.w), first = Math.max(...row.map(p => p.h)), h = beside ? Math.max(first, legend.h) + 2 * pad : first + legend.h * size + 3 * pad;
  const left = fr.x + pad, right = fr.r - pad - legend.w * size, top = fr.b + pad;
  const group = (p: Piece, x: number, y: number, by = 1) => `<g id="${p.id}"${by < 1 ? ` transform="translate(${n1(x)} ${n1(y)}) scale(${by.toFixed(3)})"` : ''}>${by < 1 ? p.draw(0, 0) : p.draw(x, y)}</g>`;
  const svg = `<rect x="${n1(fr.x)}" y="${n1(fr.b)}" width="${n1(fr.w)}" height="${n1(h)}" fill="${look.paper}"/><path d="M${n1(fr.x)} ${n1(fr.b)}h${n1(fr.w)}" stroke="${look.ink}" stroke-width="1.5"/>`
    + group(legend, right, top + (beside ? 0 : first + pad), size) + group(scale, left, top)
    + (compass ? group(compass, (left + scale.w + (beside ? right : fr.r - pad) - compass.w) / 2, top) : '');
  return { svg, h };
}

// ---- the sheet --------------------------------------------------------------------------------------------------------

export function render(m: TerrainSpec, f: Field, v: View): { svg: string; unplaced: { text: string }[] } {
  const { k, u, theme } = v, look = THEME[theme], fr = frameOf(v.window, m.cols, m.rows, k), hexed = m.grid.type === 'hex' ? hexMap(m, f) : null;
  const smooth = hexed ? null : smoothSvg(m, f, v, fr), { svg: marks, unplaced } = v.bare ? { svg: '', unplaced: [] } : marksSvg(m, look, theme, k);
  const roads = f.roads.map(({ pts, width }) => { const w = Math.max(1.2 * u, width * k); return `<path d="${pathData([{ pts, closed: false }], k)}" stroke="${look.road}" stroke-width="${n1(w)}" stroke-dasharray="${n1(w * 3)} ${n1(w * 2)}"/>`; }).join('');
  const map = [
    hexed ? hexSvg(hexed, f, m, v) : smooth!.ground + smooth!.rivers,
    roads && `<g id="roads" fill="none" stroke-linecap="round" stroke-linejoin="round">${roads}</g>`,
    smooth?.contours,
    v.bare ? '' : `<g id="grid"><path d="${gridPath(m, k)}" fill="none" stroke="${look.grid}" stroke-opacity="${look.gridOpacity}" stroke-width="${n1(u)}"/></g>`,
    marks,
  ].join('');
  const band = v.bare ? { svg: '', h: 0 } : bandSvg(pieces(m, f, hexed, hexed ? [] : terrainsOn(f), v, fr), look, fr);
  return {
    svg: `<svg xmlns="http://www.w3.org/2000/svg" ${sizeAttrs({ ...fr, h: fr.h + band.h }, v.unit)} font-family="${FONT}"><defs>${smooth?.defs ?? ''}<clipPath id="map-clip"><rect x="${fr.x}" y="${fr.y}" width="${fr.w}" height="${fr.h}"/></clipPath></defs><g clip-path="url(#map-clip)">${map}</g>${band.svg}</svg>`,
    unplaced,
  };
}
