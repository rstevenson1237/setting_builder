#!/usr/bin/env node
/**
 * The atlas: the setting's maps, asked for from the command line. Each module's `Contract.md` says what may be asked of
 * it and what it owes; this file reads the files an ask names, puts the ask, and prints the answer as JSON.
 *
 *   node tools/atlas/atlas.ts terrain    check|facts|hexes|draw      --file F
 *   node tools/atlas/atlas.ts dungeon    check|facts|fit|draw        --file F
 *   node tools/atlas/atlas.ts settlement check|layout|draw           --file F
 *
 *   draw   --out F.svg [--fit 720x560px|110x150mm | --ppu 40] [--crop x,y,w,h] [--theme color|bw] [--room CODE … --margin 2]
 *   facts  [--at x,y …] [--area x,y,x,y,…]     fit  --margin 2
 *   layout --seed N
 *
 * With no ask it reads every module's levers, and prints nothing where they hold.
 */
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import * as dungeon from './dungeon/index.ts';
import * as settlement from './settlement/index.ts';
import * as terrain from './terrain/index.ts';
import { parseCrop, parseFit } from './shared/view.ts';

/** A command's flags, each with the values that follow it. */
class Flags {
  private readonly held = new Map<string, string[]>();
  constructor(args: string[]) {
    let name = '';
    for (const a of args) if (a.startsWith('--')) this.held.set(name = a.slice(2), this.held.get(name) ?? []); else this.all(name).push(a);
  }
  all(name: string): string[] { return this.held.get(name) ?? []; }
  one(name: string): string | undefined { return this.all(name).at(-1); }
  need(name: string): string { const v = this.one(name); if (v === undefined) throw new Error(`--${name} is needed`); return v; }
  number(name: string): number | undefined { const v = this.one(name); if (v !== undefined && !Number.isFinite(+v)) throw new Error(`--${name}: a number`); return v === undefined ? undefined : +v; }
}

const read = (file: string): unknown => JSON.parse(readFileSync(file, 'utf8'));
const numbers = (v: string): number[] => v.split(',').map(Number);

/** How a map is to be drawn, as the flags say. */
const viewOf = (f: Flags) => ({
  ...(f.one('fit') !== undefined && { fit: parseFit(f.need('fit')) }), ...(f.one('ppu') !== undefined && { ppu: f.number('ppu') }),
  ...(f.one('crop') !== undefined && { crop: parseCrop(f.need('crop')) }),
  theme: f.one('theme') === 'bw' ? 'bw' as const : 'color' as const,
});

/** The terrain sheet a map names as the ground beneath it; its path is from the map's own folder. */
function beneath(file: string, m: { underlay?: { map: string } }) {
  if (!m.underlay) return undefined;
  const sheet = resolve(dirname(file), m.underlay.map);
  if (!existsSync(sheet)) throw new Error(`underlay.map: no such map file ${m.underlay.map}`);
  return terrain.groundOf(terrain.parseTerrain(read(sheet)));
}

type Ask = (file: string, f: Flags) => unknown;
const drawn = (f: Flags, { svg, ...rest }: { svg: string }): unknown => { writeFileSync(f.need('out'), svg); return rest; };

const ASKS: Record<string, Record<string, Ask>> = {
  terrain: {
    check: file => terrain.check(read(file)),
    facts: (file, f) => terrain.facts(terrain.parseTerrain(read(file)), { at: f.all('at').map(v => numbers(v) as [number, number]), areas: f.all('area').map(numbers) }),
    hexes: file => ({ hexes: terrain.hexes(terrain.parseTerrain(read(file))) }),
    draw: (file, f) => drawn(f, terrain.draw(terrain.parseTerrain(read(file)), viewOf(f))),
  },
  dungeon: {
    check: file => dungeon.check(read(file)),
    facts: file => dungeon.dungeonFacts(dungeon.parseDungeon(read(file))),
    fit: (file, f) => dungeon.fitDungeon(dungeon.parseDungeon(read(file)), f.number('margin') ?? 2),
    draw: (file, f) => drawn(f, dungeon.draw(dungeon.parseDungeon(read(file)), { ...viewOf(f), rooms: f.all('room'), margin: f.number('margin') ?? 2 })),
  },
  settlement: {
    check: file => { const raw = read(file); return settlement.check(raw, () => beneath(file, raw as { underlay?: { map: string } })); },
    layout: (file, f) => settlement.layOut(read(file), f.number('seed') ?? 1),
    draw: (file, f) => { const m = settlement.parseSettlement(read(file)); return drawn(f, settlement.draw(m, { ...viewOf(f), underlay: beneath(file, m) })); },
  },
};

/** One ask answered: what it prints. */
export function answer([kind, ask, ...rest]: string[]): unknown {
  const put = ASKS[kind]?.[ask], f = new Flags(rest);
  if (!put) throw new Error(`the atlas answers ${Object.entries(ASKS).map(([k, asks]) => `${k} ${Object.keys(asks).join('|')}`).join(', ')}`);
  return put(f.need('file'), f);
}

if (process.argv[1] === import.meta.filename) {
  const asked = process.argv.slice(2);
  if (asked.length) try { writeFileSync(1, `${JSON.stringify(answer(asked))}\n`); } catch (e) { console.error((e as Error).message); process.exitCode = 1; }
}
