// One laid-out dungeon as the drawing of a map file. Run by tools/carry.py.
import { readFileSync } from 'node:fs';
import { layoutExits } from './atlas/dungeon/exits.ts';
import { layoutHulls } from './atlas/dungeon/hulls.ts';
import { layoutDungeon } from './atlas/dungeon/layout.ts';
import { marksOf } from './atlas/dungeon/marks.ts';
import type { DungeonSpec } from './atlas/dungeon/spec.ts';

const spec = JSON.parse(readFileSync(process.argv[2], 'utf8')) as DungeonSpec, l = layoutDungeon(spec), per = spec.grid.size, n = (v: number) => v / per;
const pts = (p: number[]) => Array.from({ length: p.length / 2 }, (_, i) => [n(p[2 * i]), n(p[2 * i + 1])]);
const code = (id: string) => spec.rooms.find(r => r.id === id)?.label, form = { rect: 'rect', circle: 'round', cave: 'cave' } as Record<string, string>;
const grid = (id: string) => spec.grids?.find(g => g.rooms.includes(id));
const drawing: object[] = [];
/** A built passage's floor: its line at its width, run on past an end that meets its wall at a slant just far enough to fill the corner. */
function floor(line: number[][], w: number, slants: number[]): number[][] {
  const h = w / 2, dir = (i: number) => { const [p, q] = [line[i], line[i + 1]], d = Math.hypot(q[0] - p[0], q[1] - p[1]); return [(q[0] - p[0]) / d, (q[1] - p[1]) / d]; }, last = line.length - 1;
  const reach = slants.map(a => Math.min(h, h * Math.tan(Math.min(a, 1.2)) + .02)), side = (s: number) => line.map((p, i) => {
    if (i === 0 || i === last) { const u = dir(i ? last - 1 : 0), on = i ? reach[1] : -reach[0]; return [p[0] - u[1] * h * s + u[0] * on, p[1] + u[0] * h * s + u[1] * on]; }
    const [u, v] = [dir(i - 1), dir(i)], k = 1 / (1 + u[0] * v[0] + u[1] * v[1]); return [p[0] - (u[1] + v[1]) * h * s * k, p[1] + (u[0] + v[0]) * h * s * k];
  });
  return [...side(-1), ...side(1).reverse()];
}

for (const h of layoutHulls(spec, l)) drawing.push({ t: 'area', kind: 'deck', pts: pts(h.ring) });
l.corridors.forEach((c, i) => {
  const { from, to } = spec.corridors[i], ends = [from, to].map(e => ('room' in e ? code(e.room) : undefined)), line = pts(c.pts).filter((p, j, a) => !j || Math.hypot(p[0] - a[j - 1][0], p[1] - a[j - 1][1]) > 1e-6);
  if (line.length < 2) return;
  const slants = [0, 1].map(e => { const [p, q] = e ? [line[line.length - 1], line[line.length - 2]] : [line[0], line[1]], a = Math.atan2(q[1] - p[1], q[0] - p[0]) - (c.ends[e].angle * Math.PI) / 180; return ends[e] ? Math.abs(Math.atan2(Math.sin(a), Math.cos(a))) : Math.PI / 4; });
  drawing.push({ t: 'shape', form: 'corridor', line, w: n(c.width), ...(c.outline ? { rough: true, pts: pts(c.outline) } : { pts: floor(line, n(c.width), slants) }), ...(ends[0] && ends[1] ? { of: ends.join('>') } : {}) });
});
for (const { room, outline } of l.rooms) {
  const p = pts(outline), turn = grid(room.id)?.angle;
  drawing.push({ t: 'shape', form: form[room.shape] ?? 'poly', pts: p, of: room.label, ...(turn ? { turn } : {}) });
  if (room.fill === 'open') drawing.push({ t: 'area', kind: 'sky', pts: p, of: room.label });
  if (room.flooded) drawing.push({ t: 'area', kind: 'water', pts: p, of: room.label });
}
// Lengths of one wall that follow each other are one wall.
const walls = l.walls.map(w => [...w]);
for (let done = false; !done;) {
  done = true;
  for (let i = 0; i < walls.length && done; i++) for (let j = 0; j < walls.length && done; j++) {
    const [a, b] = [walls[i], walls[j]];
    if (i === j || Math.hypot(a[2] - b[0], a[3] - b[1]) > 1e-6 || Math.abs((a[2] - a[0]) * (b[3] - b[1]) - (a[3] - a[1]) * (b[2] - b[0])) > 1e-6) continue;
    walls[i] = [a[0], a[1], b[2], b[3]]; walls.splice(j, 1); done = false;
  }
}
for (const w of walls) drawing.push({ t: 'wall', pts: pts(w) });
for (const d of l.doors) {
  const [x, y, a, w] = d.span ? [(d.span[0][0] + d.span[1][0]) / 2, (d.span[0][1] + d.span[1][1]) / 2, (Math.atan2(d.span[1][1] - d.span[0][1], d.span[1][0] - d.span[0][0]) * 180) / Math.PI, Math.hypot(d.span[1][0] - d.span[0][0], d.span[1][1] - d.span[0][1])] : [d.x, d.y, d.angle + 90, d.width];
  drawing.push({ t: 'door', kind: d.kind, x: n(x), y: n(y), a: ((a % 180) + 180) % 180, w: n(w) });
}
const { symbols, exits } = marksOf(spec, l), SIZE = .6;
for (const s of symbols.slice(0, spec.overlay.symbols.length)) drawing.push({ t: 'symbol', kind: s.kind, x: n(s.x), y: n(s.y), a: 0, s: SIZE });
for (const { mark, text } of exits) drawing.push({ t: 'symbol', kind: mark.kind, x: n(mark.x), y: n(mark.y), a: mark.angle ? mark.angle + 90 : 0, s: SIZE + .1, to: (text ?? '').replace(/^(Up|Down) to /, '') });
for (const e of layoutExits(spec, l)) drawing.push({ t: 'symbol', kind: 'way-out', x: n(e.edge[0]), y: n(e.edge[1]), a: (Math.atan2(e.dir[0], -e.dir[1]) * 180) / Math.PI, s: n(e.width), to: e.text });
for (const { room, cx, cy } of l.rooms) if (room.label) drawing.push({ t: 'key', n: room.label, x: n(cx), y: n(cy) });
console.log(JSON.stringify(drawing));
