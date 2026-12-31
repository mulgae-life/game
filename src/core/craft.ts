import { GRADES, HABITS, HABIT_IDS, ODD, habitIn, matName, type Grade } from '../data/craft';
import type { MobGroup } from './field';
import { crafted, isHeirloom } from './loot';
import { equip } from './party';
import { chance, int, pick, type Rng } from './rng';
import type { Battle, Gear, HabitId, Hero, MobId, RegionId, SlotId } from './types';

// 결말 뒤에 재료를 모아 장비를 만들고, 벗은 장비를 넣어 두는 일

/** 판에서 이 일에 쓰는 것. run.ts가 이 파일을 쓰므로 판 전체의 모양은 모른다 */
export interface Bench {
  loop: number;
  tally: Record<string, number>;
  flags: string[];
  party: Hero[];
}

// ───────── 재료 ─────────

/** 재료를 모을 수 있는지. 결말을 본 뒤부터다 */
export const crafting = (run: Bench): boolean => run.loop > 0;
export const matKey = (id: HabitId): string => `mat:${HABITS[id].mob}`;
/** 지금 가진 재료. 아직 한 번도 적지 않았으면 그동안 잡은 것에서 드는 수의 절반까지 쳐 준다 */
export const matsOf = (run: Bench, id: HabitId): number =>
  run.tally[matKey(id)] ?? Math.min(Math.floor(HABITS[id].cost[0] / 2), run.tally[`kill:${HABITS[id].mob}`] ?? 0);

/** 만들거나 키운 날과, 버릇의 세기 */
export interface Made {
  day: number;
  grade: Grade;
}
const madeKey = (id: HabitId): string => `made:${id}`;
export function madeOf(run: Pick<Bench, 'tally'>, id: HabitId): Made | null {
  const n = run.tally[madeKey(id)];
  return n === undefined ? null : { day: Math.floor(n / 10), grade: (n % 10) as Grade };
}
const TOP = 3 satisfies Grade;
/** 더 할 일이 있는지. 다 키운 것도 날이 바뀌면 그날의 것으로 다시 키운다 */
export function growable(run: Bench, id: HabitId): boolean {
  const made = madeOf(run, id);
  return !made || made.grade < TOP || made.day < run.loop;
}
/** 만들거나 한 번 키우는 데 드는 재료. 다 키운 것은 숫자만 오늘 것으로 맞춘다 */
export function costOf(run: Bench, id: HabitId): number {
  const { cost, renew } = HABITS[id];
  const grade = madeOf(run, id)?.grade ?? 0;
  return grade === TOP ? renew : cost[grade];
}
/** 재료가 다 모여 지금 만들거나 키울 수 있는지 */
export const ready = (run: Bench, id: HabitId): boolean => crafting(run) && growable(run, id) && matsOf(run, id) >= costOf(run, id);

export interface Haul {
  id: HabitId;
  n: number;
}
/** 이긴 싸움에서 나온 재료를 챙긴다. 잡은 수를 적기 전에 부른다. 지금 드는 만큼 차면 더 쌓이지 않는다. slain에는 떡으로 사귄 것도 들어 있다 */
export function gather(run: Bench, b: Battle): Haul[] {
  if (!crafting(run)) return [];
  return HABIT_IDS.flatMap((id) => {
    const { mob, sheds } = HABITS[id];
    const count = (l: readonly MobId[]): number => l.filter((x) => x === mob).length;
    const fled = sheds ? b.units.filter((u) => u.mob === mob && u.gone && !u.mem.hollow).length - count(b.tamed) : 0;
    const fallen = b.units.filter((u) => u.mob === mob && u.hp <= 0 && !u.mem.hollow);
    const extra = fallen.reduce((n, u) => n + (u.mem.pilfer ?? 0) + (u.mem.odd ? ODD.more : 0), 0);
    const had = matsOf(run, id);
    const n = growable(run, id) ? Math.min(count(b.slain) + fled + extra, costOf(run, id) - had) : 0;
    if (n <= 0) return [];
    run.tally[matKey(id)] = had + n;
    return [{ id, n }];
  });
}

// ───────── 찜과, 귀한 흰 몹 ─────────

/** 대장간의 벽을 한 번 보았다는 깃발 */
export const WALL = 'wall';

/** 찜해 둔 버릇 */
export const pinned = (run: Bench): HabitId | null => HABIT_IDS.find((id) => HABITS[id].no === run.tally.pin) ?? null;
export function pin(run: Bench, id: HabitId | null): void {
  if (id) run.tally.pin = HABITS[id].no;
  else delete run.tally.pin;
}
/** 입고 있는 만든 장비 가운데 어제까지의 것 하나를 찜한다. 따로 찜해 둔 것이 있으면 건드리지 않는다 */
export function pinStale(run: Bench): void {
  const me = run.party[0]!;
  const stale = [me.weapon, me.armor].flatMap((g) => habitIn(g)?.id ?? []).find((id) => (madeOf(run, id)?.day ?? run.loop) < run.loop);
  if (stale && !pinned(run)) pin(run, stale);
}
/** 찜한 것의 재료가 아직 모자라는지 */
export const hunting = (run: Bench): HabitId | null => {
  const id = pinned(run);
  return id && crafting(run) && growable(run, id) && !ready(run, id) ? id : null;
};

/** 무리 번호 하나에 매기는 폭. 한 무리는 이보다 적다 */
const SPAN = 10;
/** 이 무리에서 귀한 흰 것이 몇째인지. 없으면 -1 */
export const oddIn = (run: Bench, g: Pick<MobGroup, 'id'>): number => (run.tally.odd !== undefined && Math.floor(run.tally.odd / SPAN) === g.id ? run.tally.odd % SPAN : -1);

/** 재료를 주는 몹이 사는 층에 들어섰을 때. 찜한 몹은 꼭 하나 서게 하고, 가끔 귀한 흰 것을 섞는다 */
export function stockFloor(run: Bench, rng: Rng, land: RegionId, groups: MobGroup[], packs: readonly MobId[][]): void {
  delete run.tally.odd;
  if (!crafting(run)) return;
  const here = HABIT_IDS.filter((id) => HABITS[id].den === land);
  const wild = groups.filter((g) => !g.boss);
  if (here.length === 0 || wild.length === 0) return;
  const wanted = pinned(run);
  if (wanted && here.includes(wanted) && !wild.some((g) => g.mobs.includes(HABITS[wanted].mob))) pick(rng, wild).mobs = [...pick(rng, packs.filter((p) => p.includes(HABITS[wanted].mob)))];
  if (!chance(rng, ODD.chance)) return;
  const spots = wild.flatMap((g) => g.mobs.flatMap((mob, i) => (here.some((id) => HABITS[id].mob === mob) ? [g.id * SPAN + i] : [])));
  if (spots.length > 0) run.tally.odd = spots[int(rng, 0, spots.length - 1)]!;
}

// ───────── 장비 ─────────

const KEPT = 'kept:';
/** 넣어 둔 장비를 적은 깃발인지, 그 글에 적힌 것 */
export const keptText = (flag: string): string | null => (flag.startsWith(KEPT) ? flag.slice(KEPT.length) : null);
const keptAll = (run: Bench): Gear[] => run.flags.flatMap((f) => keptText(f) ?? []).map((t) => JSON.parse(t) as Gear);
function keep(run: Bench, g: Gear): void {
  run.flags.push(KEPT + JSON.stringify(g));
}
function unkeep(run: Bench, g: Gear): void {
  run.flags = run.flags.filter((f) => f !== KEPT + JSON.stringify(g));
}

/** 만든 장비. 주인공의 것이다 */
export function craftedOf(run: Bench, id: HabitId): Gear | null {
  const made = madeOf(run, id);
  return made && crafted(id, run.party[0]!.cls, made.day, made.grade);
}
const plain = (g: Gear): boolean => !habitIn(g) && !isHeirloom(g);
/** 벗어서 넣어 둔 보통 장비. 자리마다 한 벌이다 */
export const spareOf = (run: Bench, h: Hero, slot: SlotId): Gear | undefined => keptAll(run).find((g) => g.cls === h.cls && g.slot === slot && plain(g));
/** 이 자리에 갈아입을 수 있는 것. 지금 입은 것은 뺀다 */
export function closetOf(run: Bench, h: Hero, slot: SlotId): Gear[] {
  const worn = habitIn(h[slot]);
  const made = h === run.party[0] ? HABIT_IDS.filter((id) => HABITS[id].slot === slot && id !== worn?.id).flatMap((id) => craftedOf(run, id) ?? []) : [];
  return [...made, ...keptAll(run).filter((g) => g.cls === h.cls && g.slot === slot)];
}

/** 보통 장비를 넣어 둔다. 그 자리에 이미 넣어 둔 것이 있으면 팔 것으로 돌려준다 */
export function stow(run: Bench, h: Hero, g: Gear): Gear | null {
  const old = plain(g) ? spareOf(run, h, g.slot) : undefined;
  if (old) unkeep(run, old);
  keep(run, g);
  return old ?? null;
}

const same = (a: Gear, b: Gear | null): boolean => JSON.stringify(a) === JSON.stringify(b);
/** 이것을 입으면 팔릴 보통 장비. 주운 것과 바로 바꾸면 쓰던 것이, 벗어 넣어 둘 자리가 없으면 먼저 넣어 둔 것이 밀려난다 */
export function ousted(run: Bench, h: Hero, g: Gear): Gear | null {
  const old = h[g.slot];
  if (!old || !plain(old) || same(g, old)) return null;
  if (!plain(g)) return spareOf(run, h, g.slot) ?? null;
  return keptAll(run).some((x) => same(x, g)) ? null : old;
}
/** 입고, 쓰던 것을 치운다. 팔 것이 남으면 돌려준다. 만든 것은 벽에 걸리고, 나머지는 넣어 둔다. 이미 입은 것이면 아무 일도 없다 */
export function don(run: Bench, h: Hero, g: Gear): Gear | null {
  if (same(g, h[g.slot])) return null;
  const sold = ousted(run, h, g);
  unkeep(run, g);
  const old = equip(h, g);
  if (sold && sold !== old) unkeep(run, sold);
  if (old && old !== sold && !habitIn(old)) keep(run, old);
  return sold;
}

/** 재료를 내고 만들거나 한 번 키운다. 키우면 숫자가 오늘 것이 되고 버릇이 한 단계 짙어진다. 입고 있으면 그대로 갈아입힌다. 찜은 풀려 다음에 무엇을 할지 다시 고르되, 어제의 것을 맞춘 참이면 입고 있는 다른 어제의 것을 이어서 찜한다 */
export function craft(run: Bench, id: HabitId): Gear {
  if (!ready(run, id)) throw new Error(`아직 만들 수 없습니다: ${matName(id)}`);
  const me = run.party[0]!;
  const { slot } = HABITS[id];
  const made = madeOf(run, id);
  run.tally[matKey(id)] = matsOf(run, id) - costOf(run, id);
  run.tally[madeKey(id)] = run.loop * 10 + (made ? Math.min(TOP, made.grade + 1) : GRADES[0]!);
  const mine = pinned(run) === id;
  if (mine) pin(run, null);
  const g = craftedOf(run, id)!;
  if (habitIn(me[slot])?.id === id) equip(me, g);
  if (mine && made && made.day < run.loop) pinStale(run);
  return g;
}
