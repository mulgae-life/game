import { CLASSES } from '../data/classes';
import { FLOORS, type FloorDef } from '../data/floors';
import { makeField, type Field, type MobGroup } from './field';
import { rollGear } from './loot';
import { equip, makeHero, statsOf, writeBack } from './party';
import { chance, int, makeRng, type Rng } from './rng';
import { startBattle } from './battle';
import { MOBS } from '../data/mobs';
import type { Bag, Battle, ClassId, Dir, Gear, Hero, ItemId, Pt } from './types';

export const SAVE_VERSION = 1;
export const PRICES: Record<ItemId, number> = { meat: 18, wine: 22 };
export const ACORN_PRICE = 4;

/** 한 판의 모든 상태. 그대로 JSON으로 저장한다 */
export interface Run {
  version: number;
  rng: Rng;
  loop: number;
  depth: number;
  /** 주막에서 고를 수 있는 가장 깊은 사냥터 */
  reached: number;
  party: Hero[];
  coins: number;
  bag: Bag;
  /** 주웠지만 아직 끼거나 팔지 않은 장비. 고르는 도중에 창이 닫혀도 잃지 않게 저장한다 */
  loot: Gear[];
  field: Field;
  pos: Pt;
  facing: Dir;
  steps: number;
  kills: number;
  battles: number;
  falls: number;
}

export const floorOf = (run: Run): FloorDef => FLOORS[run.depth]!;
export const leader = (run: Run): Hero => run.party[0]!;
/** 보스를 잡아 이 바퀴가 끝났는지 */
export const cleared = (run: Run): boolean => floorOf(run).boss !== undefined && !run.field.groups.some((g) => g.boss);

function nextMate(run: Pick<Run, 'party'>): ClassId | null {
  const me = run.party[0]!;
  return CLASSES[me.cls].mates.find((c) => !run.party.some((h) => h.cls === c)) ?? null;
}

export function newRun(cls: ClassId, seed: number): Run {
  const rng = makeRng(seed);
  const party = [makeHero(cls, 'me', undefined, '나')];
  const run = {
    version: SAVE_VERSION, rng, loop: 0, depth: 0, reached: 0, party, coins: 0, bag: { meat: 3, wine: 2, acorn: 0 }, loot: [],
    pos: { x: 0, y: 0 }, facing: 'down' as Dir, steps: 0, kills: 0, battles: 0, falls: 0,
  };
  return enter({ ...run, field: null as unknown as Field }, 0);
}

/** 사냥터에 들어간다. 지도와 몹이 새로 정해진다 */
export function enter(run: Run, depth: number): Run {
  run.depth = depth;
  run.field = makeField(run.rng, FLOORS[depth]!, { mate: nextMate(run), last: depth === FLOORS.length - 1 });
  run.pos = { ...run.field.start };
  run.facing = 'down';
  return run;
}

/** 사냥터 출구에 닿았을 때. 다음 사냥터가 열린다 */
export function passFloor(run: Run): void {
  run.reached = Math.max(run.reached, Math.min(run.depth + 1, FLOORS.length - 1));
}

export function joinMate(run: Run): Hero | null {
  const m = run.field.mate;
  if (!m) return null;
  const h = makeHero(m.cls, `mate-${m.cls}`, leader(run).level);
  run.party.push(h);
  run.field.mate = null;
  return h;
}

/** 걷는 동안 조금씩 기운을 되찾는다 */
export function stepRegen(run: Run): void {
  run.steps += 1;
  if (run.steps % 2) return;
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = Math.min(s.maxHp, h.hp + Math.max(1, Math.round(s.maxHp * 0.007)));
    h.mp = Math.min(s.maxMp, h.mp + Math.max(1, Math.round(s.maxMp * 0.009)));
  }
}

export function openBattle(run: Run, g: MobGroup, ambush: boolean): Battle {
  run.battles += 1;
  return startBattle({ rng: run.rng, floor: floorOf(run).id, heroes: run.party, mobs: g.mobs, bag: run.bag, boss: g.boss, ambush, loop: run.loop });
}

/** 바로 주머니에 들어가는 것. 장비는 run.loot에 쌓인다 */
export interface Spoils {
  coins: number;
  acorn: number;
  meat: number;
  wine: number;
}

/** 전투 결과를 반영한다. 이겼으면 전리품을 돌려준다 */
export function closeBattle(run: Run, b: Battle, g: MobGroup): Spoils | null {
  for (const h of run.party) {
    const u = b.units.find((x) => x.uid === h.uid);
    if (u) writeBack(h, u);
  }
  run.kills += b.slain.length;
  if (b.over === 'flee') {
    g.calm = 8;
    run.party.forEach((h) => (h.hp = Math.max(h.hp, 1)));
    return null;
  }
  if (b.over !== 'win') return null;

  run.field.groups = run.field.groups.filter((x) => x.id !== g.id);
  const got: Spoils = { coins: b.coins, acorn: 0, meat: 0, wine: 0 };
  for (const mob of b.slain) {
    const m = MOBS[mob];
    if (chance(run.rng, m.drop?.acorn ?? 0)) got.acorn += int(run.rng, 1, 3);
    if (chance(run.rng, m.drop?.meat ?? 0)) got.meat += 1;
    if (chance(run.rng, m.drop?.wine ?? 0)) got.wine += 1;
    if (chance(run.rng, m.gear)) run.loot.push(roll(run, mob === 'gumiho'));
  }
  if (g.boss) run.loot.push(roll(run, true));
  run.coins += got.coins;
  run.bag.acorn += got.acorn;
  run.bag.meat += got.meat;
  run.bag.wine += got.wine;
  // 쓰러졌던 동료는 전투가 끝나면 털고 일어난다
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = h.hp <= 0 ? Math.round(s.maxHp * 0.3) : Math.min(s.maxHp, h.hp + Math.round(s.maxHp * 0.05));
    h.mp = Math.min(s.maxMp, h.mp + Math.round(s.maxMp * 0.1));
  }
  return got;
}

const roll = (run: Run, boss: boolean): Gear => rollGear(run.rng, { depth: run.depth, loop: run.loop, classes: run.party.map((h) => h.cls), boss });

export function openChest(run: Run, i: number): Spoils | null {
  const c = run.field.chests[i];
  if (!c || c.open) return null;
  c.open = true;
  const got: Spoils = { coins: int(run.rng, 10, 24) * (1 + run.depth), acorn: 0, meat: int(run.rng, 0, 2), wine: int(run.rng, 0, 1) };
  run.loot.push(roll(run, false));
  run.coins += got.coins;
  run.bag.meat += got.meat;
  run.bag.wine += got.wine;
  return got;
}

/** 이 장비를 쓸 사람 */
export function wearer(run: Run, g: Gear): Hero {
  const h = run.party.find((x) => x.cls === g.cls);
  if (!h) throw new Error('쓸 사람이 없는 장비입니다');
  return h;
}

/** 주운 장비 하나를 끼거나 판다. 끼면 쓰던 것을 판다 */
export function takeLoot(run: Run, use: boolean): void {
  const g = run.loot.shift();
  if (!g) throw new Error('주운 장비가 없습니다');
  const sold = use ? equip(wearer(run, g), g) : g;
  if (sold) run.coins += sold.price;
}

/** 모두 쓰러졌을 때. 성황당에서 되살아나고 돈을 조금 잃는다 */
export function revive(run: Run): number {
  const lost = Math.floor(run.coins * 0.2);
  run.coins -= lost;
  run.falls += 1;
  run.pos = { ...run.field.start };
  run.facing = 'down';
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = s.maxHp;
    h.mp = s.maxMp;
  }
  for (const g of run.field.groups) g.chasing = false;
  return lost;
}

export function restAtInn(run: Run): void {
  for (const h of run.party) {
    const s = statsOf(h);
    h.hp = s.maxHp;
    h.mp = s.maxMp;
  }
}

export function buy(run: Run, item: ItemId): boolean {
  if (run.coins < PRICES[item]) return false;
  run.coins -= PRICES[item];
  run.bag[item] += 1;
  return true;
}

export function sellAcorns(run: Run): number {
  const gain = run.bag.acorn * ACORN_PRICE;
  run.coins += gain;
  run.bag.acorn = 0;
  return gain;
}

/** 사냥터에서 물건 쓰기 */
export function useOnField(run: Run, item: ItemId, uid: string): boolean {
  const h = run.party.find((x) => x.uid === uid);
  if (!h || run.bag[item] <= 0) return false;
  const s = statsOf(h);
  if (item === 'meat' ? h.hp >= s.maxHp : h.mp >= s.maxMp) return false;
  run.bag[item] -= 1;
  if (item === 'meat') h.hp = Math.min(s.maxHp, h.hp + Math.round(s.maxHp * 0.4));
  else h.mp = Math.min(s.maxMp, h.mp + Math.round(s.maxMp * 0.5));
  return true;
}

/** 보스를 잡은 뒤 더 강해진 첫 사냥터로 돌아간다 */
export function nextLoop(run: Run): void {
  run.loop += 1;
  run.reached = 0;
  restAtInn(run);
  enter(run, 0);
}
