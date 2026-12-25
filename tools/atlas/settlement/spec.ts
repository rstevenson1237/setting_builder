/**
 * A settlement's file: a village or a castle from plain shapes. It holds the roads, water, walls with their towers and
 * gates, buildings, areas of ground and labels, and may lie over a window of a terrain sheet.
 *
 * Coordinates are cells (x right, y down), `scale.perCell` units each.
 */
import { above, flag, id, list, num, oneOf, pairs, point, record, text, twice, whole, held, type Issue, type Shape } from '../shared/shape.ts';

export const GROUNDS = ['grass', 'dirt', 'sand', 'snow', 'stone'] as const;
export type Ground = (typeof GROUNDS)[number];
export const ROAD_KINDS = ['highway', 'street', 'lane', 'alley', 'path', 'track'] as const;
export type RoadKind = (typeof ROAD_KINDS)[number];
/** Water: lines with a width, then areas. */
export const WATER_LINES = ['river', 'stream'] as const;
export const WATER_KINDS = [...WATER_LINES, 'pond', 'lake', 'sea'] as const;
export type WaterKind = (typeof WATER_KINDS)[number];
export const isLine = (kind: WaterKind): boolean => (WATER_LINES as readonly string[]).includes(kind);
/** `cavern` is the rough rock edge of an underground settlement: all beyond it is drawn as solid rock. */
export const WALL_KINDS = ['curtain', 'palisade', 'fence', 'hedge', 'drystone', 'ruined', 'cavern'] as const;
export type WallKind = (typeof WALL_KINDS)[number];
export const TOWER_SHAPES = ['round', 'square'] as const;
export type TowerShape = (typeof TOWER_SHAPES)[number];
/** A block over the wall with a passage and twin towers, doors in the wall, or a narrow door. */
export const GATE_KINDS = ['gatehouse', 'gate', 'postern'] as const;
export type GateKind = (typeof GATE_KINDS)[number];
export const BUILDING_KINDS = [
  'house', 'cottage', 'shop', 'inn', 'tavern', 'smithy', 'temple', 'chapel', 'hall', 'barn', 'stable', 'mill', 'warehouse',
  'keep', 'tower', 'gatehouse', 'barracks', 'manor', 'ruin',
] as const;
export type BuildingKind = (typeof BUILDING_KINDS)[number];
export const BUILDING_SHAPES = ['rect', 'circle', 'octagon'] as const;
export type BuildingShape = (typeof BUILDING_SHAPES)[number];
export const AREA_KINDS = ['field', 'garden', 'orchard', 'wood', 'scrub', 'marsh', 'graveyard', 'market', 'square', 'yard', 'paddock', 'rubble', 'beach'] as const;
export type AreaKind = (typeof AREA_KINDS)[number];
export const LABEL_KINDS = ['name', 'note'] as const;

interface Entry { id?: string }
export interface Road extends Entry { kind: RoadKind; points: number[]; /** Cells; unset, its kind's. */ width?: number; curve?: 'none' | 'smooth'; label?: string }
export interface Water extends Entry { kind: WaterKind; points: number[]; width?: number }
export interface Gate { at: [number, number]; kind: GateKind }
/** A wall along its points, round to the first when `closed`, with a tower at each point where it has towers. */
export interface Wall extends Entry { kind: WallKind; points: number[]; closed?: boolean; towers?: { shape: TowerShape }; gates?: Gate[] }
/** A building by its box before it is turned `angle` degrees clockwise about its middle. */
export interface Building { id: string; kind: BuildingKind; shape: BuildingShape; x: number; y: number; w: number; h: number; angle?: number; label?: string }
export interface Area extends Entry { kind: AreaKind; points: number[]; label?: string }
export interface Label { text: string; x: number; y: number; kind: (typeof LABEL_KINDS)[number] }

/** The terrain sheet beneath: its file (from this file's folder), the sheet's point at this one's corner, and the sheet's units in one cell. */
export interface Underlay { map: string; origin: [number, number]; scale: number }

export interface SettlementSpec {
  id: string;
  cols: number;
  rows: number;
  ground: Ground;
  grid: { size: number };
  scale: { perCell: number; unit: string };
  roads: Road[];
  water: Water[];
  walls: Wall[];
  buildings: Building[];
  areas: Area[];
  underlay?: Underlay;
  overlay: { labels: Label[] };
}

export const MAX_SIDE = 240;

const SHAPE: Shape = record({
  id, cols: whole(4, MAX_SIDE), rows: whole(4, MAX_SIDE), ground: oneOf(GROUNDS), grid: record({ size: num(0.5) }), scale: record({ perCell: above(0), unit: text }),
  roads: list(record({ kind: oneOf(ROAD_KINDS), points: pairs(2) }, { id, width: above(0), curve: oneOf(['none', 'smooth']), label: text })),
  water: list((v, at, faults) => record({ kind: oneOf(WATER_KINDS), points: pairs(isLine((v as Water)?.kind) ? 2 : 3) }, { id, width: above(0) })(v, at, faults)),
  walls: list((v, at, faults) => record({ kind: oneOf(WALL_KINDS), points: pairs((v as Wall)?.closed ? 3 : 2) },
    { id, closed: flag, towers: record({ shape: oneOf(TOWER_SHAPES) }), gates: list(record({ at: point, kind: oneOf(GATE_KINDS) })) })(v, at, faults)),
  buildings: list(record({ id, kind: oneOf(BUILDING_KINDS), shape: oneOf(BUILDING_SHAPES), x: num(), y: num(), w: num(0.5), h: num(0.5) }, { angle: num(), label: text })),
  areas: list(record({ kind: oneOf(AREA_KINDS), points: pairs(3) }, { id, label: text })),
  overlay: record({ labels: list(record({ text, x: num(), y: num(), kind: oneOf(LABEL_KINDS) })) }),
}, { underlay: record({ map: text, origin: point, scale: above(0) }) });

/** What is wrong with a settlement's file, each fault with its path; none when it holds. */
export function settlementFaults(raw: unknown): Issue[] {
  const faults: Issue[] = [];
  SHAPE(raw, '', faults);
  const m = raw as Record<string, { id?: unknown }[]> | null;
  return faults.length ? faults : ['roads', 'water', 'walls', 'buildings', 'areas'].flatMap(k => twice(m![k], k));
}

export const parseSettlement = (raw: unknown): SettlementSpec => held('settlement', raw as SettlementSpec, settlementFaults(raw));
