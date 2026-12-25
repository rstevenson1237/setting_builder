/** A settlement's levers, from `levers.kdl`. */
import { levers } from '../shared/levers.ts';
import { BUILDING_KINDS, GATE_KINDS, ROAD_KINDS, WALL_KINDS, WATER_LINES } from './spec.ts';
import type { Material } from './theme.ts';

const L = levers('settlement/levers.kdl');
export const ROAD_WIDTH_FT = L.one('road-width').numberOf(ROAD_KINDS);
export const WATER_WIDTH_FT = L.one('water-width').numberOf(WATER_LINES);
export const WALL_WIDTH_FT = L.one('wall-width').numberOf(WALL_KINDS);
export const GATE_WIDTH_FT = L.one('gate-width').numberOf(GATE_KINDS);
export const TOWER_FT = L.one('tower-width').number();
export const TREE_FT = L.one('tree-width').number();
export type Roof = 'none' | 'battlement' | 'cone' | 'gable' | 'hip' | 'thatch';
export const BUILDING = L.by('building', BUILDING_KINDS, l => ({ roof: l.text('roof') as Roof, round: l.text('round') as Roof, material: l.text('material') as Material, front: l.number('front'), depth: l.number('depth') }));
export const GAP = L.one('gap').number(), LEAST = L.one('least').number(), SETBACK = L.one('setback').number(), WALL_GAP = L.one('wall-gap').number(), BEND = L.one('bend').number();
export const TRIES = L.one('tries').number(), STEPS = L.one('steps').numberOf(['each', 'least', 'most']);
export const WEIGHT = L.one('weight').numbers();
export const LABEL = L.one('label').numberOf(['name', 'note', 'place']);
