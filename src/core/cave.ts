import { CAVE, PRIZES, SUITS, SWALLOWED, TIGERS, charmsAt, hallOf, mixedAt, stepIn, stretchOf, tigerAt, type PrizeId } from '../data/cave';
import { DEEP_DENS } from '../data/dens';
import { ALL_FLOORS, REGIONS, REGION_IDS, densIn, dwellers, floorsOf } from '../data/floors';
import { KING_IDS, escortOf } from '../data/mobs';
import { dropOf, forkRoom, restRoom, tigerRoom, type Road } from './room';
import { int, makeRng, pick, shuffle, weighted, type Rng } from './rng';
import { LAST_CAVE, caveOf, count, flagged, floorOf, lowerFlag, raiseFlag, strungFlag, strungOf, wearCharm, type Run } from './run';
import type { CharmId, KingId, MobId, RegionId } from './types';

// 호랑이굴에 드나들고 내려가는 일

export const caveOpen = (run: Run): boolean => run.loop > 0 && count(run, `kill:${CAVE.key}`) > 0;

/** 다시 시작할 수 있는 층. 이긴 호랑이마다 그 아래층이 하나씩 늘고, 그 묶음의 쉬는 층까지 내려갔으면 그 층도 는다 */
export function gatesOf(run: Run): number[] {
  const gate = count(run, 'cave:gate');
  const rest = gate + CAVE.rest;
  return [...Array.from({ length: gate / CAVE.stretch + 1 }, (_, i) => i * CAVE.stretch + 1), ...(count(run, 'cave:best') >= rest ? [rest] : [])];
}

/**
 * 이 묶음에서 내려가며 만나는 사냥터의 차례. 호랑이의 사냥터는 호랑이의 층에만 나오고, 바로 위 묶음에서 지나온 곳은 맨 뒤로 밀린다.
 * 굴에만 있는 사냥터는 처음 나오는 묶음에서 정해진 층마다 나오고, 그 아래로는 굴이 삼킨 곳과 섞인다. 그 주인이 기다리는 묶음에서는 빠진다
 */
function regionsIn(run: Run, stretch: number): RegionId[] {
  const lands = (SWALLOWED[stretch] ?? REGION_IDS).flatMap((id): RegionId[] => [id, ...densIn(id)]).filter((id) => !TIGERS.some((t) => t === REGIONS[id].boss));
  const tiger = tigerAt((stretch + 1) * CAVE.stretch);
  const known = DEEP_DENS.filter((id) => stretchOf(REGIONS[id].deep!) < stretch && REGIONS[id].boss !== tiger);
  const order = shuffle(makeRng(count(run, 'cave:seed') + stretch), [...lands, ...known]);
  const passed = stretch === 0 ? [] : regionsIn(run, stretch - 1).slice(0, CAVE.stretch - 1);
  const list = [...order.filter((id) => !passed.includes(id)), ...order.filter((id) => passed.includes(id))];
  const own = DEEP_DENS.find((id) => stretchOf(REGIONS[id].deep!) === stretch);
  if (own) for (const step of CAVE.haunts) list.splice(step - 1, 0, own);
  return list;
}

const roadCount = 3;
const WORTH = Object.keys(PRIZES) as PrizeId[];

/** 길마다의 몫. 덜 좋은 것부터 */
function prizesFor(run: Run, r: Rng, floor: number): PrizeId[] {
  const left = Object.fromEntries(WORTH.map((id) => [id, PRIZES[id].share])) as Record<PrizeId, number>;
  if (kingsFor(run).length === 0) left.king = 0;
  // 호랑이 바로 위에서는 건너뛸 층이 없다
  if (stepIn(floor) === CAVE.stretch - 1) left.slide = 0;
  const got: PrizeId[] = [];
  while (got.length < roadCount) {
    const p = weighted(r, left);
    left[p] = 0;
    got.push(p);
  }
  return got.sort((a, b) => WORTH.indexOf(a) - WORTH.indexOf(b));
}

/** 굴에서 다시 만나는 왕. 한 번이라도 이긴 왕만 나온다 */
export const kingsFor = (run: Run): KingId[] => KING_IDS.filter((id) => !TIGERS.includes(id) && count(run, `kill:${id}`) > 0);

/** 한 무리에 서는 수의 끝. 싸움에서 불려 올 자리를 남긴다 */
const CROWD = 4;

/** 길마다의 무리. 약한 것부터. 센 쪽부터 다른 사냥터의 몹이 낀다 */
function packsFor(r: Rng, home: RegionId, guest: RegionId, floor: number): MobId[][] {
  const { groups } = floorsOf(home).at(-1)!;
  const packs = shuffle(r, groups.map((_, i) => i)).slice(0, roadCount).sort((a, b) => a - b).map((i) => [...groups[i]!]);
  for (const mobs of packs.slice(roadCount - Math.min(roadCount, mixedAt(floor)))) mobs.splice(CROWD - 1, 1, pick(r, dwellers(guest)));
  return packs;
}

/** 이 층이 빌리는 땅. order는 이 묶음에서 만나는 사냥터의 차례다 */
const homeOf = (floor: number, order: RegionId[]): RegionId =>
  hallOf(floor) === 'tiger' ? ALL_FLOORS.find((f) => REGIONS[f.region].boss === tigerAt(floor))!.region : order[stepIn(floor) - 1]!;

/** 굴의 층에 들어선다. 지도는 이 층이 빌린 사냥터의 것이다 */
export function enterCave(run: Run, floor: number): Run {
  if (caveOf(run) === 0) run.tally['cave:seed'] = int(run.rng, 1, 0x7fffffff);
  // 흰 몹은 무리의 번호로 적혀 있어, 밖의 것이 굴의 무리에 옮겨 붙지 않게 한다
  delete run.tally.odd;
  const r = run.rng;
  const hall = hallOf(floor);
  const order = regionsIn(run, stretchOf(floor));
  const step = stepIn(floor);
  const tiger = tigerAt(floor);
  const home = homeOf(floor, order);
  const region = REGIONS[home];
  if (hall === 'tiger') run.field = tigerRoom(r, region, [tiger, ...escortOf(tiger)]);
  else if (hall === 'rest') run.field = restRoom();
  else {
    const prizes = prizesFor(run, r, floor);
    // 이 묶음에서 들르지 않는 사냥터의 몹이 낀다
    const packs = packsFor(r, home, order[CAVE.stretch - 1 + step - 1]!, floor);
    const roads = prizes.map((prize, i): Road => {
      const king = prize === 'king' ? pick(r, kingsFor(run)) : null;
      return { prize, mobs: king ? [king, ...escortOf(king)] : packs[i]! };
    });
    run.field = forkRoom(r, region, shuffle(r, roads));
  }
  run.place = 'field';
  run.depth = ALL_FLOORS.indexOf(floorsOf(home).at(-1)!);
  run.tally.cave = floor;
  raiseFlag(run, LAST_CAVE);
  run.tally['cave:best'] = Math.max(count(run, 'cave:best'), floor);
  run.pos = { ...run.field.start };
  run.facing = 'up';
  run.prayed = false;
  return run;
}

/** 저장한 뒤에 굴의 차례가 바뀌었으면 서 있던 층을 새로 짓는다 */
export function realign(run: Run): void {
  const floor = caveOf(run);
  if (floor > 0 && floorOf(run).region !== homeOf(floor, regionsIn(run, stretchOf(floor)))) enterCave(run, floor);
}

/** 열린 문이 이어지는 층. 미끄럼틀도 호랑이를 지나치지는 못한다 */
export function nextFloor(run: Run): number {
  const floor = caveOf(run);
  return Math.min(floor + dropOf(run.field), hallOf(floor) === 'tiger' ? Infinity : (stretchOf(floor) + 1) * CAVE.stretch);
}

// ───────── 굴에서 다는 노리개 ─────────

/** 이 층에서 이 사람이 단 노리개 모두. 맨 앞은 밖에서도 다는 것이다 */
export function wornIn(run: Run, uid: string, floor: number): CharmId[] {
  const h = run.party.find((x) => x.uid === uid)!;
  return [...(h.charm ? [h.charm] : []), ...strungOf(run, uid, floor)];
}

/** 지금 이 노리개를 단 사람 */
export const holderOf = (run: Run, id: CharmId, floor: number): string | null => run.party.find((h) => wornIn(run, h.uid, floor).includes(id))?.uid ?? null;

/** 뗀다. 밖에서도 다는 것을 떼면 다음 것이 그 자리로 온다 */
export function takeOff(run: Run, id: CharmId, floor: number): void {
  for (const h of run.party) {
    lowerFlag(run, strungFlag(h.uid, id));
    if (h.charm !== id) continue;
    const [next] = strungOf(run, h.uid, floor);
    if (next) lowerFlag(run, strungFlag(h.uid, next));
    wearCharm(run, h.uid, next ?? null);
  }
}

/** 하나 더 단다. 다른 사람이 달고 있었으면 가져온다. 자리가 없으면 이 층에서 듣는 맨 뒤의 것과 바꾼다 */
export function putOn(run: Run, uid: string, id: CharmId, floor: number): void {
  const worn = wornIn(run, uid, floor);
  const [mine, last] = [strungFlag(uid, id), strungFlag(uid, worn.at(-1) ?? '')];
  // 더 깊은 층에서 들을 제 노리개를 골랐으면 떼지 않고 자리만 바꾼다. 깊은 층의 차림이 그대로 남는다
  if (!flagged(run, mine)) takeOff(run, id, floor);
  if (worn.length >= charmsAt(floor)) run.flags = run.flags.map((f) => (f === last ? mine : f === mine ? last : f));
  else if (run.party.find((h) => h.uid === uid)!.charm === null) wearCharm(run, uid, id);
  else raiseFlag(run, mine);
}

/** 아직 아무도 달지 않은 노리개 */
const spareIn = (run: Run, floor: number): CharmId[] => run.charms.filter((id) => holderOf(run, id, floor) === null);

/** 빈자리에 알아서 단다. 이미 단 것은 건드리지 않는다. 한 사람씩 돌아가며 직업에 어울리는 것부터 고른다 */
export function fillCharms(run: Run, floor: number): void {
  for (let i = 0; i < charmsAt(floor); i++) {
    for (const h of run.party) {
      if (wornIn(run, h.uid, floor).length > i) continue;
      const spare = spareIn(run, floor);
      const best = SUITS[h.cls].find((id) => spare.includes(id)) ?? spare[0];
      if (best) putOn(run, h.uid, best, floor);
    }
  }
}

/** 알아서 달 자리와 남는 노리개가 있는지 */
export const canFill = (run: Run, floor: number): boolean => spareIn(run, floor).length > 0 && run.party.some((h) => wornIn(run, h.uid, floor).length < charmsAt(floor));
