/** How a settlement looks, from `look.kdl`: its themes and patterns. */
import { levers, svg } from '../shared/levers.ts';
import { THEME as TERRAIN, THEMES, type ThemeName } from '../terrain/look.ts';
import { AREA_KINDS, GROUNDS, ROAD_KINDS, WALL_KINDS } from './spec.ts';

const LOOK = levers('settlement/look.kdl');
export const MATERIALS = ['tile', 'thatch', 'slate', 'stone', 'wood'] as const;
export type Material = (typeof MATERIALS)[number];

function themeOf(name: ThemeName) {
  const theme = LOOK.by('theme', THEMES, l => l)[name], ground = TERRAIN[name];
  const page = theme.one('page').texts(), water = theme.all('water')[0]?.texts(), roof = theme.one('roof'), tree = theme.one('tree').texts(), ruin = theme.one('ruin').texts();
  const sand = ground.ground.sand.fill;
  return {
    paper: page.paper ?? ground.paper, ink: theme.one('page').text('ink'), halo: theme.one('page').text('halo'),
    grid: theme.one('page').text('grid'), gridOpacity: theme.one('page').number('grid-opacity'), shaded: page.shading === 'on',
    ground: { sand, ...theme.one('ground').texts() } as Record<(typeof GROUNDS)[number], string>,
    water: water?.fill ?? ground.ground.water.fill, waterEdge: water?.edge ?? ground.bank.colour, waterPattern: water?.pattern,
    road: theme.by('road', ROAD_KINDS, l => ({ fill: l.text('fill'), edge: l.text('edge'), line: l.texts().line })),
    area: theme.by('area', AREA_KINDS, l => { const { fill = sand, pattern, edge, line } = l.texts(); return { fill, pattern, edge, line, cells: +(l.texts().patternCells ?? 1) }; }),
    roof: roof.textOf(MATERIALS), ridge: roof.text('ridge'),
    wall: theme.one('wall').textOf(WALL_KINDS), post: theme.one('palisade-post').text(), tower: theme.one('tower').text(),
    floor: ruin.floor, outerWall: ruin.edge, door: theme.one('gate').text('leaf'), bridge: theme.one('bridge').text(),
    tree: tree.crown, treeDark: tree.edge, patternInk: theme.one('pattern-ink').text(),
  };
}
export type Palette = ReturnType<typeof themeOf>;
export const PALETTES: Record<ThemeName, Palette> = { color: themeOf('color'), bw: themeOf('bw') };

/** Pattern tiles, 10 by 10, `{ink}` for their colour. */
export const PATTERNS = Object.fromEntries(LOOK.all('pattern').map(l => [l.text(), svg(String(l.values()[1]))]));
