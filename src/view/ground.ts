import { at, inside, isFord, pathTo, DIRS, type Field } from '../core/field';
import type { DenId, Pt, RegionId, StoryRegion } from '../core/types';
import { ALL_DENS, denOf } from '../data/dens';
import { TOWN_ROWS } from '../data/town';

// 칸마다 어떤 타일을 깔지 정한다. 이웃 칸을 보고 가장자리 그림을 고른다

/** 자리마다 늘 같은 값을 내는 0~1의 수. 다시 그려도 같은 무늬가 나온다. 더하기만 하면 무늬가 줄지어 서므로 비트를 섞는다 */
export const hash = (x: number, y: number): number => {
  let n = Math.imul(x, 374761393) ^ Math.imul(y, 668265263);
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967296;
};
const vary = (name: string, n: number, x: number, y: number): string => `${name}${Math.floor(hash(x, y) * n)}`;

const N = 1;
const E = 2;
const S = 4;
const W = 8;
const SIDES = [[N, 0, -1], [E, 1, 0], [S, 0, 1], [W, -1, 0]] as const;

/** 밟는 소리 */
export type Footing = 'step_grass' | 'step_stone' | 'step_wood' | 'step_water';
/** 타일 이름의 앞 글자와 가짓수 */
type Tiles = [name: string, kinds: number];

interface Look {
  top: Tiles;
  face: Tiles;
  base: Tiles;
  floor: Tiles;
  /** 바닥 그림을 고르게 섞지 않을 때, 그림 번호를 나올 몫만큼 적은 것 */
  mix?: number[];
  extra: Tiles;
  /** 입구에서 끝까지 까는 흙길. 가장자리는 이름 뒤에 트인 쪽의 번호가 붙는다 */
  road?: { edge: string; middle: Tiles };
  /** 물가. shore는 이름 뒤에 뭍과 닿은 변과 모서리의 번호가 붙고, pond는 번갈아 보이며 출렁이고, ford는 밟고 건너는 디딤이다 */
  water?: { shore: string; pond: Tiles; ford?: Tiles };
  /** 벽의 위와 좌우에 두르는 테두리. 허공에 뜬 바닥에만 있다 */
  rim?: { top: Tiles; right: Tiles; left: Tiles };
  /** 벽 아래에 그늘을 그리는지 */
  shade: boolean;
  /** 지도 바깥 색 */
  backdrop: string;
  /** 햇빛을 받는 곳. 아니면 등불이 번지고 전투의 하늘이 어둡다 */
  sunlit?: boolean;
  /** 전투의 하늘에 별을 띄우는지 */
  stars?: boolean;
  footing: Footing;
  /** 물 자리에 구름이 깔려 있어 디뎌도 철벅거리지 않는다 */
  dry?: boolean;
}

/** 굴의 지도 바깥 색 */
const CAVE = '#181010';

const STORY: Record<StoryRegion, Look> = {
  meadow: { top: ['cliffTop', 2], face: ['cliffFace', 3], base: ['cliffBase', 2], floor: ['grass', 6], extra: ['flower', 2], road: { edge: 'medge', middle: ['path', 4] }, shade: true, backdrop: '#2c3a1c', sunlit: true, footing: 'step_grass' },
  ratden: { top: ['ctop', 2], face: ['cface', 3], base: ['cbase', 3], floor: ['cfloor', 5], extra: ['cextra', 2], shade: true, backdrop: CAVE, footing: 'step_stone' },
  foxden: { top: ['dtop', 2], face: ['dface', 3], base: ['dbase', 3], floor: ['dfloor', 5], extra: ['dextra', 2], shade: true, backdrop: CAVE, footing: 'step_stone' },
  goblin: { top: ['gtop', 2], face: ['gface', 3], base: ['gbase', 3], floor: ['gfloor', 6], extra: ['gextra', 2], road: { edge: 'gedge', middle: ['gpath', 4] }, shade: true, backdrop: '#182038', footing: 'step_grass' },
  haunt: { top: ['htop', 2], face: ['hface', 3], base: ['hbase', 3], floor: ['hfloor', 6], extra: ['hextra', 2], shade: true, backdrop: '#0c1020', footing: 'step_wood' },
  lake: { top: ['ltop', 2], face: ['lface', 3], base: ['lbase', 3], floor: ['lfloor', 6], extra: ['lextra', 2], water: { shore: 'lshore', pond: ['lwater', 3] }, shade: true, backdrop: '#0c1020', footing: 'step_grass' },
  void: {
    top: ['vtop', 6], face: ['vface', 3], base: ['vbase', 3], floor: ['vfloor', 11], extra: ['vextra', 2], rim: { top: ['vedge', 3], right: ['vright', 2], left: ['vleft', 2] }, shade: false, backdrop: '#08060c', stars: true, footing: 'step_stone',
    // 멀쩡한 돌을 많이, 지워진 돌을 드물게
    mix: [0, 1, 3, 4, 0, 6, 1, 10, 2, 3, 0, 1, 5, 3, 7, 0, 1, 2, 3, 0, 4, 1, 8, 3, 0, 2, 1, 6, 3, 0, 9, 1, 2, 3],
  },
};

/** 바깥 색이나 밟는 소리가 딸린 땅이나 보통 굴과 다른 곁 사냥터. 바깥 색은 벽 윗면의 빛깔에 맞춘다 */
const OUTSIDE: Partial<Record<DenId, Pick<Look, 'backdrop' | 'footing' | 'dry'>>> = {
  wolfden: { backdrop: '#241c1c', footing: 'step_grass' },
  deerwood: { backdrop: '#2c4828', footing: 'step_grass' },
  spiderwood: { backdrop: '#182038', footing: 'step_grass' },
  chestnut: { backdrop: '#4a3018', footing: 'step_grass' },
  flowerbed: { backdrop: '#0c2830', footing: 'step_grass' },
  cliffnest: { backdrop: '#1c3020', footing: 'step_stone' },
  ginsengvale: { backdrop: '#181010', footing: 'step_grass' },
  owlwood: { backdrop: '#182044', footing: 'step_grass' },
  bamboo: { backdrop: '#184840', footing: 'step_grass' },
  pinepass: { backdrop: '#241c1c', footing: 'step_grass' },
  cicadavale: { backdrop: '#1c3020', footing: 'step_grass' },
  burntpass: { backdrop: '#241c1c', footing: 'step_grass' },
  graveyard: { backdrop: '#0c2830', footing: 'step_grass' },
  oldhouse: { backdrop: '#241c1c', footing: 'step_wood' },
  silkhouse: { backdrop: '#4c2c60', footing: 'step_grass' },
  belltower: { backdrop: '#181028', footing: 'step_stone' },
  lanternyard: { backdrop: '#182044', footing: 'step_stone' },
  shrine: { backdrop: '#0c2830', footing: 'step_wood' },
  mosquito: { backdrop: '#241c1c', footing: 'step_grass' },
  crocriver: { backdrop: '#1c3020', footing: 'step_grass' },
  mudflat: { backdrop: '#0c1020', footing: 'step_water' },
  carpfalls: { backdrop: '#0c2830', footing: 'step_stone' },
  reedbed: { backdrop: '#0c1020', footing: 'step_grass' },
  watermill: { backdrop: '#2c2420', footing: 'step_wood' },
  blankfield: { backdrop: '#2c4828', footing: 'step_grass' },
  scrapyard: { backdrop: '#241c1c', footing: 'step_stone' },
  dinovale: { backdrop: '#1c3020', footing: 'step_grass' },
  snowfield: { backdrop: '#7c8c98', footing: 'step_grass' },
  dunes: { backdrop: '#a07c50', footing: 'step_grass' },
  cloudsea: { backdrop: '#283858', footing: 'step_grass', dry: true },
  testroom: { backdrop: '#303840', footing: 'step_wood' },
  foldroom: { backdrop: '#4c2c60', footing: 'step_grass' },
  tigeryard: { backdrop: '#1c3020', footing: 'step_grass' },
  kitehill: { backdrop: '#3c4c24', footing: 'step_grass' },
  longporch: { backdrop: '#303840', footing: 'step_wood' },
  yutfield: { backdrop: '#6c4c14', footing: 'step_grass' },
  yarnyard: { backdrop: '#1c3020', footing: 'step_grass' },
  trickfair: { backdrop: '#5c2018', footing: 'step_grass' },
  roostyard: { backdrop: '#241c1c', footing: 'step_grass' },
  ballalley: { backdrop: '#303840', footing: 'step_stone' },
  fortuneyard: { backdrop: '#2c1838', footing: 'step_grass' },
  dashlane: { backdrop: '#6c4c14', footing: 'step_grass' },
  bellhill: { backdrop: '#3c4c24', footing: 'step_grass' },
  ricepass: { backdrop: '#283858', footing: 'step_grass' },
  moonmill: { backdrop: '#0c1020', footing: 'step_stone' },
};

/** 곁 사냥터의 바닥. 타일의 이름은 사냥터의 id로 시작한다. 하늘과 바깥의 빛깔은 따로 정하지 않았으면 딸린 땅을 따른다 */
function denLook(id: DenId): Look {
  const { land, shape } = denOf(id);
  const { backdrop, sunlit, footing } = STORY[land];
  const t = (name: string, kinds: number): Tiles => [`${id}_${name}`, kinds];
  return {
    top: t('top', 2), face: t('face', 3), base: t('base', 3), floor: t('floor', 6), extra: t('extra', 2), shade: true,
    ...(shape === 'open' ? { road: { edge: `${id}_edge`, middle: t('path', 4) } } : {}),
    ...(shape === 'isle' || shape === 'paddy' ? { water: { shore: `${id}_shore`, pond: t('water', 3), ford: t('ford', 3) } } : {}),
    ...(shape === 'cave' ? { backdrop: CAVE, footing: 'step_stone' } : { backdrop, sunlit, footing }),
    ...OUTSIDE[id],
  };
}

export const LOOKS: Record<RegionId, Look> = { ...STORY, ...(Object.fromEntries(ALL_DENS.map((id) => [id, denLook(id)])) as Record<DenId, Look>) };
export const TOWN_BACKDROP = '#2c3a1c';

export interface Tile {
  name: string;
  /** 물결이 바뀌는 칸의 다음 순간 */
  next?: string;
  shadeTop: boolean;
  shadeLeft: boolean;
}

/** 사냥터의 한 칸 */
export function fieldTile(f: Field, region: RegionId, road: Set<number>, x: number, y: number): Tile {
  const look = LOOKS[region];
  // 위쪽 바깥은 벽으로, 나머지 바깥도 벽으로 본다
  const wall = (i: number, j: number): boolean => !inside(f, i, j) || f.wall[at(f, i, j)] === 1;
  const plain = (name: string): Tile => ({ name, shadeTop: false, shadeLeft: false });
  if (wall(x, y)) {
    if (!wall(x, y + 1)) return plain(vary(...look.base, x, y));
    if (!wall(x, y + 2)) return plain(vary(...look.face, x, y));
    if (look.rim) {
      if (!wall(x, y - 1)) return plain(vary(...look.rim.top, x, y));
      if (!wall(x - 1, y)) return plain(vary(...look.rim.right, x, y));
      if (!wall(x + 1, y)) return plain(vary(...look.rim.left, x, y));
    }
    return plain(vary(...look.top, x, y));
  }
  const shades = { shadeTop: look.shade && wall(x, y - 1), shadeLeft: look.shade && wall(x - 1, y) };
  if (f.water[at(f, x, y)] && look.water) {
    const { shore, pond, ford } = look.water;
    if (ford && isFord(f, x, y)) return { name: vary(...ford, x, y), ...shades };
    const wet = (dx: number, dy: number): boolean => inside(f, x + dx, y + dy) && f.water[at(f, x + dx, y + dy)] === 1;
    const [n, e, s, w] = [wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)];
    const sides = (n ? 0 : N) + (e ? 0 : E) + (s ? 0 : S) + (w ? 0 : W);
    const nooks = (n && w && !wet(-1, -1) ? 1 : 0) + (n && e && !wet(1, -1) ? 2 : 0) + (s && e && !wet(1, 1) ? 4 : 0) + (s && w && !wet(-1, 1) ? 8 : 0);
    if (sides || nooks) return { name: `${shore}${sides}_${nooks}`, ...shades };
    const [name, kinds] = pond;
    const v = Math.floor(hash(x, y) * kinds);
    return { name: `${name}${v}`, next: `${name}${(v + 1) % kinds}`, ...shades };
  }
  if (look.road && road.has(at(f, x, y))) {
    const mask = SIDES.reduce((m, [bit, dx, dy]) => (wall(x + dx, y + dy) || road.has(at(f, x + dx, y + dy)) ? m : m + bit), 0);
    return { name: mask ? `${look.road.edge}${mask}` : vary(...look.road.middle, x, y), ...shades };
  }
  if (hash(y, x) < 0.07) return { name: vary(...look.extra, x, y), ...shades };
  return { name: look.mix ? `${look.floor[0]}${look.mix[Math.floor(hash(x, y) * look.mix.length)]}` : vary(...look.floor, x, y), ...shades };
}

/** 사냥터의 한 칸을 밟는 소리. 물 위의 디딤이거나 바로 아래가 물이면 철벅거린다 */
export const footingOf = (f: Field, region: RegionId, p: Pt): Footing => (!LOOKS[region].dry && (f.water[at(f, p.x, p.y)] || f.water[at(f, p.x, p.y + 1)]) ? 'step_water' : LOOKS[region].footing);

/** 입구에서 끝까지 난 두 칸 너비의 흙길 */
export function roadOf(f: Field, region: RegionId, goal: Pt | null): Set<number> {
  const road = new Set<number>();
  if (!LOOKS[region].road || !goal) return road;
  let p = { ...f.start };
  const lay = (q: Pt): void => {
    for (const i of [0, 1]) if (inside(f, q.x + i, q.y) && !f.wall[at(f, q.x + i, q.y)]) road.add(at(f, q.x + i, q.y));
  };
  lay(p);
  for (const k of pathTo(f, p, goal)) {
    p = { x: p.x + DIRS[k].x, y: p.y + DIRS[k].y };
    lay(p);
  }
  return road;
}

/** 버들골 지도의 글자. 바깥은 가장자리와 같다고 본다 */
const cell = (x: number, y: number): string => TOWN_ROWS[Math.max(0, Math.min(TOWN_ROWS.length - 1, y))]![Math.max(0, Math.min(TOWN_ROWS[0]!.length - 1, x))]!;

export const townFooting = (p: Pt): Footing => (cell(p.x, p.y) === '.' ? 'step_grass' : 'step_stone');

/** 버들골의 한 칸 */
export function townTile(x: number, y: number): Tile {
  const c = cell(x, y);
  const plain = (name: string, next?: string): Tile => ({ name, shadeTop: false, shadeLeft: false, ...(next ? { next } : {}) });
  if (c === '#') return plain(cell(x, y + 1) !== '#' ? vary('tbase', 3, x, y) : cell(x, y + 2) !== '#' ? vary('tface', 3, x, y) : vary('ttop', 2, x, y));
  if (c === '.') return plain(hash(y, x) < 0.06 ? vary('tflower', 2, x, y) : vary('tgrass', 6, x, y));

  const turf = (q: string): boolean => (c === 'w' ? q !== 'w' : '.#w'.includes(q));
  const mask = (hit: (q: string) => boolean): number => SIDES.reduce((m, [bit, dx, dy]) => (hit(cell(x + dx, y + dy)) ? m + bit : m), 0);
  /** 두 변이 모두 이어진 모서리만 안쪽으로 꺾인다 */
  const nooks = (hit: (q: string) => boolean, sides: number): number =>
    ([[16, 1, -1, N | E], [32, 1, 1, S | E], [64, -1, 1, S | W], [128, -1, -1, N | W]] as const).reduce((m, [bit, dx, dy, side]) => (hit(cell(x + dx, y + dy)) && !(sides & side) ? m + bit : m), 0);
  const dirt = (q: string): boolean => q === 'p';
  let g = mask(turf);
  let p = c === 's' ? mask(dirt) : 0;
  const sides = g | p;
  g += nooks(turf, sides);
  if (c === 's') p += nooks(dirt, sides);
  if (p) return plain(`tyard_${g}_${p}`);
  const name = c === 'p' ? 'path' : c === 's' ? 'stone' : 'water';
  if (g) return plain(`t${name}_${g}_${c === 'w' ? 0 : Math.floor(hash(x, y) * 2)}`);
  const v = Math.floor(hash(x, y) * 4);
  return c === 'w' ? plain(`twater${v * 2}`, `twater${v * 2 + 1}`) : plain(`t${name}${v}`);
}
