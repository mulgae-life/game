import { CLASSES, RANK_LEVELS, SLOTS, isLate } from '../data/classes';
import { FORGE_MAX } from '../data/gear';
import { ITEMS } from '../data/items';
import { REGIONS, REGION_IDS, isDen } from '../data/floors';
import { LOOP_LEVELS, MOBS } from '../data/mobs';
import { questOf } from '../data/quests';
import { count, flagged, healAll, honorOf, lastNight, leader, loopIn, lowerFlag, openRegions, raiseFlag, tally, type Run } from './run';
import { keepShare, knownSkills, risen, slotsOf, wayFlag, wornBuild, type Step, type Way } from './party';
import type { Hero, ItemId, RegionId, SlotId } from './types';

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
  if (honorOf(run)) tally(run, 'honor');
  healAll(run);
  return paid;
}

// ───────── 벼리기 ─────────

const GEAR_SLOTS: SlotId[] = ['weapon', 'armor'];

/** 대장장이가 이름을 새겨 준 자리라는 깃발. 모두가 그 자리를 한 단 더 벼린다 */
export const forgeFlag = (slot: SlotId): string => `forge:${slot}`;
const named = (run: Run, slot?: SlotId): number => (slot && flagged(run, forgeFlag(slot)) ? 1 : 0);
/** 이 자리를 끝까지 벼렸을 때의 단계 */
export const forgeTop = (run: Run, slot: SlotId): number => FORGE_MAX + named(run, slot);
/** 지금 벼릴 수 있는 가장 높은 단계. 사냥터가 하나 열릴 때마다 한 단계씩 풀린다 */
export const forgeLimit = (run: Run, slot?: SlotId): number => (run.loop > 0 ? FORGE_MAX : Math.min(FORGE_MAX, openRegions(run).length)) + named(run, slot);

/** 맨 끝의 값은 이름을 새긴 자리에만 든다 */
export const FORGE_COST = [60, 130, 260, 460, 740, 1100, 1600, 2300];
/** 한 단 더 벼리는 값. top은 이름을 새긴 자리에서만 다르다 */
export const forgePrice = (h: Hero, slot: SlotId, top = FORGE_MAX): number | null => (h.forge[slot] < top ? (FORGE_COST[h.forge[slot]] ?? null) : null);

export function forge(run: Run, h: Hero, slot: SlotId): boolean {
  const price = forgePrice(h, slot, forgeTop(run, slot));
  if (price === null || h.forge[slot] >= forgeLimit(run, slot) || run.coins < price) return false;
  run.coins -= price;
  keepShare(h, () => (h.forge[slot] += 1));
  tally(run, 'forge');
  return true;
}

/** 지금 벼릴 수 있는 것 가운데 가장 싼 값. 모두 벼렸으면 null */
export function cheapestForge(run: Run): number | null {
  const open = run.party.flatMap((h) => GEAR_SLOTS.filter((s) => h.forge[s] < forgeLimit(run, s)).flatMap((s) => forgePrice(h, s, forgeTop(run, s)) ?? []));
  return open.length > 0 ? Math.min(...open) : null;
}
/** 가장 싼 벼림이 가진 돈의 이만큼 아래면 대장간에 들르라고 권한다 */
const FORGE_SPARE = 1 / 8;
/** 그 말을 듣고 대장간에 다녀온 날을 적는 칸. 돈을 남겨 두려는 사람에게 하루에 한 번만 말한다 */
const BENCHED = 'forge-later';
export const bench = (run: Run): void => void (run.tally[BENCHED] = run.loop);
/** 결말 뒤에 벼릴 돈이 넉넉한지 */
export const flush = (run: Run): boolean => run.loop > 0 && count(run, BENCHED) !== run.loop && (cheapestForge(run) ?? Infinity) < run.coins * FORGE_SPARE;

// ───────── 승급 ─────────

/** 지금 승급할 수 있는지 */
export const canRank = (h: Hero): boolean => h.rank < 2 && h.level >= RANK_LEVELS[h.rank as 0 | 1];

export function rankUp(run: Run, h: Hero, way: Way = 0): void {
  if (!canRank(h)) throw new Error('아직 승급할 수 없습니다');
  h.rank = (h.rank + 1) as 1 | 2;
  takeWay(run, h, (h.rank - 1) as Step, way);
}

/** 결말 뒤에 한 번 더 승급할 수 있는지. 주인공만 하고, 앞의 두 번을 마쳐야 한다 */
export const canRise = (run: Run, h: Hero): boolean => run.loop > 0 && h === leader(run) && h.rank === 2 && !risen(h);

/** 한 번 더 승급한다. 새 기술을 배워, 늘어난 자리에 바로 끼운다 */
export function rise(run: Run, h: Hero): void {
  if (!canRise(run, h)) throw new Error('아직 승급할 수 없습니다');
  const { skill } = CLASSES[h.cls].rise;
  keepShare(h, () => (h.mastery[skill] = { lv: 1, tries: 0 }));
  if (h.slots.length < slotsOf(h)) h.slots.push(skill);
}

/** 서당에서 승급할 사람이 있는지 */
export const promotable = (run: Run, h: Hero): boolean => canRank(h) || canRise(run, h);

/** 이미 오른 승급의 갈래를 바꾼다. 값을 받지 않는다 */
export function takeWay(run: Run, h: Hero, step: Step, way: Way): void {
  if (step >= h.rank) throw new Error('아직 오르지 않은 승급입니다');
  const flag = wayFlag(h.cls, step);
  if (way === 1) raiseFlag(run, flag);
  else lowerFlag(run, flag);
}

// ───────── 준비 ─────────

export type Chore = 'skill' | 'charm' | 'rank' | 'forge';

/** 배운 것이 더 있는데 처음 배운 기술만 그대로 끼우고 있는지. 그 가운데에서 짠 짜임이면 고른 것으로 본다 */
const untouched = (h: Hero): boolean =>
  // 새해에 승급하며 배운 기술은 저절로 끼워지므로 세지 않는다
  h.slots.filter((id) => !isLate(id)).length === SLOTS && knownSkills(h.cls, h.level).length > SLOTS && CLASSES[h.cls].skills.slice(0, SLOTS).every((id) => h.slots.includes(id)) && wornBuild(h) < 0;

/** 해 두면 세지는데 아직 하지 않은 일. 더 세지는 것부터 */
export function choresOf(run: Run): Chore[] {
  const spare = run.charms.some((c) => run.party.every((h) => h.charm !== c));
  const left: Record<Chore, boolean> = {
    rank: run.party.some((h) => promotable(run, h)),
    forge: (cheapestForge(run) ?? Infinity) <= run.coins,
    charm: spare && run.party.some((h) => !h.charm),
    skill: run.party.some(untouched),
  };
  return (Object.keys(left) as Chore[]).filter((c) => left[c]);
}

/** 주인 앞에 설 만한 레벨. 승급과 소생처럼 싸움을 바꾸는 것이 주인보다 한 레벨 위에 몰려 있다. 싸움을 익히는 첫 사냥터에서는 오래 붙들지 않는다 */
export const lordAdvise = (run: Run, land: RegionId): number =>
  MOBS[REGIONS[land].boss].level + (run.loop === 0 && land === REGION_IDS[0] ? -1 : 1) + loopIn(run, land) * LOOP_LEVELS;

/** 사냥터를 고르는 화면에 적는 권장 레벨. 바퀴가 돌면 함께 오른다 */
export const adviseOf = (run: Run, region: keyof typeof REGIONS): number => REGIONS[region].advise + loopIn(run, region) * LOOP_LEVELS;

/** 이 땅의 주인이나 왕에게 맞설 만한 레벨. 지도에 적는 것과 같다 */
export const matchLevel = (run: Run, region: RegionId): number => (isDen(region) ? adviseOf(run, region) : lordAdvise(run, region));
