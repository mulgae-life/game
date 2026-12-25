import { CLASSES, RANK_LEVELS, SLOTS } from '../data/classes';
import { FORGE_MAX } from '../data/gear';
import { ITEMS } from '../data/items';
import { REGIONS } from '../data/floors';
import { LOOP_LEVELS } from '../data/mobs';
import { questOf } from '../data/quests';
import { healAll, lastNight, lowerFlag, openRegions, raiseFlag, tally, type Run } from './run';
import { keepShare, knownSkills, wayFlag, wornBuild, type Flags, type Step, type Way } from './party';
import type { Hero, ItemId, SlotId } from './types';

// 마을에서 돈으로 하는 일과 승급

export const ACORN_PRICE = 4;
/** 떠돌이 장수가 주막보다 비싸게 받는 배율 */
export const PEDDLER_MARKUP = 1.5;

export function buy(run: Run, item: ItemId, markup = 1): boolean {
  const price = Math.round(ITEMS[item].price * markup);
  if (run.coins < price) return false;
  run.coins -= price;
  run.bag[item] += 1;
  return true;
}

/** 도토리를 찾는 부탁을 맡고 있으면 건넬 만큼은 남겨 둔다 */
export const keptAcorns = (run: Run): number => (run.quests.acorn?.done === false ? Math.min(run.bag.acorn, questOf('acorn').need.n) : 0);

export function sellAcorns(run: Run): number {
  const kept = keptAcorns(run);
  const gain = (run.bag.acorn - kept) * ACORN_PRICE;
  run.coins += gain;
  run.bag.acorn = kept;
  return gain;
}

/** 열린 사냥터가 깊을수록 방값이 오른다. 마지막 밤에는 받지 않는다 */
export const roomPrice = (run: Run): number => (lastNight(run) ? 0 : 6 * openRegions(run).length + 60 * run.loop);

/** 주막에서 쉰다. 돈이 모자라면 있는 만큼만 받는다 */
export function restAtInn(run: Run): number {
  const paid = Math.min(run.coins, roomPrice(run));
  run.coins -= paid;
  tally(run, 'inn');
  healAll(run);
  return paid;
}

// ───────── 벼리기 ─────────

/** 지금 벼릴 수 있는 가장 높은 단계. 사냥터가 하나 열릴 때마다 한 단계씩 풀린다 */
export const forgeLimit = (run: Run): number => (run.loop > 0 ? FORGE_MAX : Math.min(FORGE_MAX, openRegions(run).length));

export const FORGE_COST = [60, 130, 260, 460, 740, 1100, 1600];
export const forgePrice = (h: Hero, slot: SlotId): number | null => FORGE_COST[h.forge[slot]] ?? null;

export function forge(run: Run, h: Hero, slot: SlotId): boolean {
  const price = forgePrice(h, slot);
  if (price === null || h.forge[slot] >= forgeLimit(run) || run.coins < price) return false;
  run.coins -= price;
  keepShare(h, () => (h.forge[slot] += 1));
  tally(run, 'forge');
  return true;
}

// ───────── 승급 ─────────

/** 지금 승급할 수 있는지 */
export const canRank = (h: Hero): boolean => h.rank < 2 && h.level >= RANK_LEVELS[h.rank as 0 | 1];

export function rankUp(run: Run, h: Hero, way: Way = 0): void {
  if (!canRank(h)) throw new Error('아직 승급할 수 없습니다');
  h.rank = (h.rank + 1) as 1 | 2;
  takeWay(run, h, (h.rank - 1) as Step, way);
}

/** 이미 오른 승급의 갈래를 바꾼다. 값을 받지 않는다 */
export function takeWay(run: Run, h: Hero, step: Step, way: Way): void {
  if (step >= h.rank) throw new Error('아직 오르지 않은 승급입니다');
  const flag = wayFlag(h.cls, step);
  if (way === 1) raiseFlag(run, flag);
  else lowerFlag(run, flag);
}

// ───────── 준비 ─────────

export type Chore = 'skill' | 'charm' | 'rank' | 'forge';
const GEAR_SLOTS: SlotId[] = ['weapon', 'armor'];

/** 배운 것이 더 있는데 처음 배운 기술만 그대로 끼우고 있는지. 그 가운데에서 짠 짜임이면 고른 것으로 본다 */
const untouched = (h: Hero, flags: Flags): boolean =>
  h.slots.length === SLOTS && knownSkills(h.cls, h.level).length > SLOTS && CLASSES[h.cls].skills.slice(0, SLOTS).every((id) => h.slots.includes(id)) && wornBuild(h, flags) < 0;

/** 해 두면 세지는데 아직 하지 않은 일. 품이 덜 드는 것부터 */
export function choresOf(run: Run): Chore[] {
  const spare = run.charms.some((c) => run.party.every((h) => h.charm !== c));
  const canForge = (h: Hero, slot: SlotId): boolean => h.forge[slot] < forgeLimit(run) && (forgePrice(h, slot) ?? Infinity) <= run.coins;
  const left: Record<Chore, boolean> = {
    skill: run.party.some((h) => untouched(h, run.flags)),
    charm: spare && run.party.some((h) => !h.charm),
    rank: run.party.some(canRank),
    forge: run.party.some((h) => GEAR_SLOTS.some((s) => canForge(h, s))),
  };
  return (Object.keys(left) as Chore[]).filter((c) => left[c]);
}

/** 사냥터를 고르는 화면에 적는 권장 레벨. 바퀴가 돌면 함께 오른다 */
export const adviseOf = (run: Run, region: keyof typeof REGIONS): number => REGIONS[region].advise + run.loop * LOOP_LEVELS;
