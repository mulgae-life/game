import { CAVE, type PrizeId } from '../data/cave';
import type { PropKind, RegionDef } from '../data/floors';
import { at, blank, put, type Field, type MobGroup } from './field';
import { pick, type Rng } from './rng';
import type { MobId, Pt } from './types';

// 호랑이굴의 방 하나. 들어서면 길 셋과 그 끝에 있는 것이 한눈에 보인다

/** 눕힌 휴대폰의 높이와 세운 휴대폰의 폭에 드는 크기. 동아줄은 둘째 길과 셋째 길 사이의 벽 앞에 내려와 있다 */
const ROOM = { w: 13, h: 9, rope: { x: 8, y: 7 } };
/** 방에서 한눈에 보여야 하는 칸 수. 양옆 길의 무리와 문턱 위로 솟은 문까지 든다 */
export const SIGHT = { w: 10.4, h: 9.4 };
/** 길의 가운데 칸 */
const ROADS = [2, 6, 10];
/** 줄마다 놓이는 것. 문턱은 벽 속에 있고, 길목을 지키는 무리의 머리가 길 끝의 것을 가리지 않는다 */
const ROW = { maw: 1, prize: 2, neck: 4, guard: 5, hall: 6 };

/** 혀를 내민 문은 미끄럼틀이고, 입을 다문 문으로는 나갈 수 없다 */
const SLIDE = 'maw1';
const SHUT = 'maw2';
const MAWS: PropKind[] = ['maw0', SLIDE, SHUT];

/** 길 하나를 지키는 무리와 그 끝에 있는 것 */
export interface Road {
  prize: PrizeId;
  mobs: MobId[];
}

const carve = (f: Field, x0: number, y0: number, w: number, h: number): void => {
  for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) f.wall[at(f, x, y)] = 0;
};
const guard = (id: number, x: number, y: number, mobs: MobId[], boss: boolean): MobGroup => ({ id, x, y, mobs, boss, dir: 'down', chasing: false, calm: 0 });

/** 벽을 파고 동아줄을 내린다. wide면 길을 가르지 않고 넓게 튼다 */
function hollow(wide: boolean): Field {
  const f = blank(ROOM.w, ROOM.h, 1);
  const top = wide ? ROW.prize : ROW.hall;
  carve(f, 1, top, ROOM.w - 2, ROOM.h - 1 - top);
  if (!wide) for (const x of ROADS) {
    carve(f, x - 1, ROW.prize, 3, ROW.neck - ROW.prize);
    carve(f, x, ROW.neck, 1, ROW.hall - ROW.neck);
  }
  // 길 셋 앞에서는 두 길 사이에 선다. 살펴보려고 한 걸음 내디딘 것이 싸움이 되지 않게 한다
  f.start = { x: wide ? ROADS[1]! : (ROADS[0]! + ROADS[1]!) / 2, y: ROOM.h - 2 };
  put(f, 'rope0', ROOM.rope.x, ROOM.rope.y);
  return f;
}

/** 그 사냥터의 소품을 두는 곳. 길을 지키는 무리와 길 끝의 것을 가리지 않는다 */
const NOOKS: Pt[] = [{ x: 4, y: ROW.neck }, { x: 0, y: ROW.hall + 1 }, { x: 12, y: ROW.hall + 1 }];
/** 호랑이의 큰 몸과 문에 가리지 않는 안쪽 구석 */
const LAIR: Pt = { x: ROADS[2]!, y: ROW.prize + 1 };
const dress = (r: Rng, f: Field, region: RegionDef, nooks: Pt[]): void => nooks.forEach((p, i) => put(f, (i === 0 && region.sign) || pick(r, region.props), p.x, p.y));

/** 문을 연다. 문턱을 밟으면 내려간다 */
function unlock(f: Field, x: number): void {
  const sill = at(f, x, ROW.maw);
  f.wall[sill] = f.block[sill] = 0;
  f.exit = { x, y: ROW.maw };
}

/** 길 끝에 놓인 것의 자리. 문 앞을 비켜 방의 가운데 쪽에 놓고, 옆길에 선 왕의 큰 몸에 가리면 반대쪽에 놓는다 */
function prizeAt(i: number, king: number): Pt {
  const inner = i === ROADS.length - 1 ? -1 : 1;
  return { x: ROADS[i]! + (king === i + inner ? -inner : inner), y: ROW.prize };
}

function place(f: Field, prize: PrizeId, i: number, king: number): void {
  const p = prizeAt(i, king);
  put(f, prize === 'slide' ? SLIDE : 'maw0', ROADS[i]!, ROW.maw);
  if (prize === 'slide') return;
  if (prize === 'chest' || prize === 'king') f.chests.push({ ...p, open: false, mimic: false });
  else f.spots.push({ ...p, kind: prize, used: false });
  f.block[at(f, p.x, p.y)] = 1;
}

/** 길 셋이 갈라지는 방. 왼쪽 길부터 적는다 */
export function forkRoom(r: Rng, region: RegionDef, roads: Road[]): Field {
  const f = hollow(false);
  const king = roads.findIndex((x) => x.prize === 'king');
  roads.forEach(({ prize, mobs }, i) => {
    place(f, prize, i, king);
    f.groups.push(guard(i + 1, ROADS[i]!, ROW.guard, [...mobs], prize === 'king'));
  });
  dress(r, f, region, NOOKS);
  return f;
}

/** 싸우지 않고 숨을 돌리는 방. 서낭당과 돌탑과 떠돌이 장수가 있고 문이 열려 있다 */
export function restRoom(): Field {
  const f = hollow(true);
  put(f, 'shrine0', ROADS[0]!, ROW.guard);
  put(f, 'maw0', ROADS[1]!, ROW.maw);
  unlock(f, ROADS[1]!);
  for (const [kind, y] of [['cairn', ROW.prize], ['peddler', ROW.guard]] as const) {
    f.spots.push({ x: ROADS[2]!, y, kind, used: false });
    f.block[at(f, ROADS[2]!, y)] = 1;
  }
  return f;
}

/** 호랑이가 있는 방 */
export function tigerRoom(r: Rng, region: RegionDef, mobs: MobId[]): Field {
  const f = hollow(true);
  put(f, SHUT, ROADS[1]!, ROW.maw);
  f.groups.push(guard(0, ROADS[1]!, ROW.guard, [...mobs], true));
  const [, ...corners] = NOOKS;
  dress(r, f, region, region.deep ? corners : [LAIR, ...corners]);
  if (region.deep) {
    // 굴에만 사는 호랑이는 제집이 곁에 있다
    put(f, region.altar!, LAIR.x, LAIR.y);
    for (let x = LAIR.x - region.seat!.side; x < ROOM.w - 1; x++) f.block[at(f, x, LAIR.y)] = 1;
  }
  return f;
}

/** 무리를 이겼다. 그 길의 문만 열리고 나머지 길은 무너진다 */
export function shutRoads(f: Field, won: MobGroup): void {
  unlock(f, won.x);
  for (const g of f.groups) put(f, 'rubble0', g.x, g.y);
  f.groups = [];
  for (const p of f.props.filter((o) => MAWS.includes(o.kind))) p.kind = p.x !== won.x ? SHUT : p.kind === SLIDE ? SLIDE : 'maw0';
}

/** 이 무리가 지키는 길의 끝에 있는 것 */
export function prizeOf(f: Field, g: MobGroup): PrizeId {
  if (g.boss) return 'king';
  const spot = f.spots.find((s) => Math.abs(s.x - g.x) <= 1);
  return f.props.some((p) => p.kind === SLIDE && p.x === g.x) ? 'slide' : spot ? (spot.kind as PrizeId) : 'chest';
}

/** 누른 칸으로 고른 길을 지키는 무리. 무리 너머를 누르면 그 길이고, 길과 길 사이의 벽을 누르면 가까운 길이다 */
export function roadAt(f: Field, p: Pt): MobGroup | undefined {
  const beyond = f.groups.filter((g) => p.y <= g.y);
  const off = (g: MobGroup): number => Math.abs(g.x - p.x);
  return beyond.find((g) => off(g) <= 1) ?? (beyond.length > 1 ? beyond.reduce((a, g) => (off(g) < off(a) ? g : a)) : undefined);
}

/** 문이 미끄럼틀인지 */
export const slides = (f: Field): boolean => f.props.some((p) => p.kind === SLIDE && p.x === f.exit?.x);
/** 다음 층까지 내려가는 층수 */
export const dropOf = (f: Field): number => (slides(f) ? CAVE.slide : 1);

/** 그냥 지나가겠다고 한 것. 층을 옮기면 자리째 사라지므로 저장하지 않는다 */
const passed = new WeakSet<Pt>();
export const passBy = (p: Pt): void => void passed.add(p);

/** 열린 길에 남은 것 가운데 아직 챙기지 않은 것 */
export function leftIn(f: Field): Pt | null {
  const { exit } = f;
  if (!exit) return null;
  return [...f.chests.filter((c) => !c.open), ...f.spots.filter((s) => !s.used && s.kind !== 'peddler' && !passed.has(s))].find((p) => Math.abs(p.x - exit.x) <= 1) ?? null;
}
