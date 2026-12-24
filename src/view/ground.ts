import { at, inside, pathTo, DIRS, type Field } from '../core/field';
import type { Pt, RegionId } from '../core/types';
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

interface Look {
  /** 타일 이름의 앞 글자들과 가짓수 */
  top: [string, number];
  face: [string, number];
  base: [string, number];
  floor: [string, number];
  extra: [string, number];
  /** 흙길을 까는지 */
  road: boolean;
  /** 벽 아래에 그늘을 그리는지 */
  shade: boolean;
  /** 지도 바깥 색 */
  backdrop: string;
}

export const LOOKS: Record<RegionId, Look> = {
  meadow: { top: ['cliffTop', 2], face: ['cliffFace', 3], base: ['cliffBase', 2], floor: ['grass', 6], extra: ['flower', 2], road: true, shade: true, backdrop: '#2c3a1c' },
  ratden: { top: ['ctop', 2], face: ['cface', 3], base: ['cbase', 3], floor: ['cfloor', 5], extra: ['cextra', 2], road: false, shade: true, backdrop: '#181010' },
  foxden: { top: ['dtop', 2], face: ['dface', 3], base: ['dbase', 3], floor: ['dfloor', 5], extra: ['dextra', 2], road: false, shade: true, backdrop: '#181010' },
  goblin: { top: ['gtop', 2], face: ['gface', 3], base: ['gbase', 3], floor: ['gfloor', 6], extra: ['gextra', 2], road: true, shade: true, backdrop: '#182038' },
  haunt: { top: ['htop', 2], face: ['hface', 3], base: ['hbase', 3], floor: ['hfloor', 6], extra: ['hextra', 2], road: false, shade: true, backdrop: '#0c1020' },
  lake: { top: ['ltop', 2], face: ['lface', 3], base: ['lbase', 3], floor: ['lfloor', 6], extra: ['lextra', 2], road: false, shade: true, backdrop: '#0c1020' },
  void: { top: ['vtop', 6], face: ['vface', 3], base: ['vbase', 3], floor: ['vfloor', 11], extra: ['vextra', 2], road: false, shade: false, backdrop: '#08060c' },
};
export const TOWN_BACKDROP = '#2c3a1c';

/** 하늘문 바닥은 멀쩡한 돌을 많이, 지워진 돌을 드물게 섞는다 */
const VOID_FLOOR = [0, 1, 3, 4, 0, 6, 1, 10, 2, 3, 0, 1, 5, 3, 7, 0, 1, 2, 3, 0, 4, 1, 8, 3, 0, 2, 1, 6, 3, 0, 9, 1, 2, 3];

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
    if (region === 'void') {
      if (!wall(x, y - 1)) return plain(vary('vedge', 3, x, y));
      if (!wall(x - 1, y)) return plain(vary('vright', 2, x, y));
      if (!wall(x + 1, y)) return plain(vary('vleft', 2, x, y));
    }
    return plain(vary(...look.top, x, y));
  }
  const shades = { shadeTop: look.shade && wall(x, y - 1), shadeLeft: look.shade && wall(x - 1, y) };
  if (f.water[at(f, x, y)]) {
    const wet = (dx: number, dy: number): boolean => inside(f, x + dx, y + dy) && f.water[at(f, x + dx, y + dy)] === 1;
    const [n, e, s, w] = [wet(0, -1), wet(1, 0), wet(0, 1), wet(-1, 0)];
    const sides = (n ? 0 : N) + (e ? 0 : E) + (s ? 0 : S) + (w ? 0 : W);
    const nooks = (n && w && !wet(-1, -1) ? 1 : 0) + (n && e && !wet(1, -1) ? 2 : 0) + (s && e && !wet(1, 1) ? 4 : 0) + (s && w && !wet(-1, 1) ? 8 : 0);
    if (sides || nooks) return { name: `lshore${sides}_${nooks}`, ...shades };
    const v = Math.floor(hash(x, y) * 3);
    return { name: `lwater${v}`, next: `lwater${(v + 1) % 3}`, ...shades };
  }
  if (road.has(at(f, x, y))) {
    const mask = SIDES.reduce((m, [bit, dx, dy]) => (wall(x + dx, y + dy) || road.has(at(f, x + dx, y + dy)) ? m : m + bit), 0);
    const [edge, middle] = region === 'goblin' ? (['gedge', 'gpath'] as const) : (['medge', 'path'] as const);
    return { name: mask ? `${edge}${mask}` : vary(middle, 4, x, y), ...shades };
  }
  if (hash(y, x) < 0.07) return { name: vary(...look.extra, x, y), ...shades };
  if (region === 'void') return { name: `vfloor${VOID_FLOOR[Math.floor(hash(x, y) * VOID_FLOOR.length)]}`, ...shades };
  return { name: vary(...look.floor, x, y), ...shades };
}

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

/** 버들골의 한 칸 */
export function townTile(x: number, y: number): Tile {
  const cell = (i: number, j: number): string => TOWN_ROWS[Math.max(0, Math.min(TOWN_ROWS.length - 1, j))]![Math.max(0, Math.min(TOWN_ROWS[0]!.length - 1, i))]!;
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
