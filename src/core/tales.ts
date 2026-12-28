import { FIRST } from '../data/buddies';
import { ALL_FLOORS, REGIONS, firstFloor, floorsOf, isDen, landOf } from '../data/floors';
import { MOBS } from '../data/mobs';
import { TALES, heirloomOf, stageKey, type Gift, type Stage, type Tale } from '../data/tales';
import { TOWN_START, type PlaceId } from '../data/town';
import { at, dist, roomFor, walkable } from './field';
import { josa } from './korean';
import { heirloom } from './loot';
import { forgeFlag } from './market';
import { buddiesOf, caveOf, count, flagged, floorOf, gain, leader, lordsDown, openDens, raiseFlag, type Run } from './run';
import type { FloorId, Pt } from './types';

// 곁 이야기를 어디까지 했고 다음에 어디로 가는지. 따로 적는 수는 없고, 본 장면과 고른 답의 깃발에서만 셈한다

/** 하는 중이거나 시작할 수 있는 이야기와 그 단계 */
export interface Lead {
  tale: Tale;
  stage: Stage;
  /** 한 단계라도 했는지 */
  begun: boolean;
  /** 들를 곳의 이름 */
  where: string;
  /** 지금은 갈 수 없거나 가도 소용이 없으면 먼저 할 일 */
  first: string | null;
}

export const passed = (run: Run, t: Tale, s: Stage): boolean => flagged(run, `scene:tale-${stageKey(t, s)}`);
export const finished = (run: Run, t: Tale): boolean => t.stages.every((s) => passed(run, t, s));

/** 둘째 바퀴부터는 첫 바퀴의 마을 장면이 없는 판도 있어, 이미 지나온 것으로 친다 */
function opened(run: Run, { opens, gifts }: Tale): boolean {
  // 받을 장비를 쓸 사람이 아직 없으면 기다린다
  if (gifts.some(({ gift }) => 'gear' in gift && !run.party.some((h) => h.cls === heirloomOf(gift.gear).cls))) return false;
  if ('newyear' in opens) return run.loop > 0 && flagged(run, 'scene:update');
  if (run.loop > 0) return true;
  if ('mates' in opens) return run.party.length > opens.mates;
  return flagged(run, `scene:town${opens.lords}`) || lordsDown(run) > opens.lords;
}

const floorNo = (id: FloorId): number => ALL_FLOORS.findIndex((f) => f.id === id);

/** 이 단계로 가기 전에 먼저 할 일 */
function before(run: Run, { at: spot, beat, buddy }: Stage): string | null {
  if ('floor' in spot) {
    const { region } = ALL_FLOORS[floorNo(spot.floor)]!;
    const land = REGIONS[landOf(region)];
    if (isDen(region) && !openDens(run).includes(region)) return `${land.name}의 ${josa(MOBS[land.boss].name, '을', '를')} 이기면 길이 열린다`;
    if (!isDen(region) && floorNo(spot.floor) > run.reached) return floorNo(spot.floor) > firstFloor(region) && firstFloor(region) <= run.reached ? '앞의 층을 지나면 길이 열린다' : '이야기를 따라가면 길이 열린다';
    // 그 주인이나 왕이 아직 버티고 있으면 말을 걸 수 없다
    if ('lord' in spot.stand && !run.beaten.includes(spot.stand.lord)) return `${josa(MOBS[spot.stand.lord].name, '과', '와')} 먼저 한판 겨룬다`;
  }
  if (beat && count(run, `kill:${beat}`) === 0) return `${josa(MOBS[beat].name, '을', '를')} 먼저 이긴다`;
  if (buddy && !buddiesOf(run).some((id) => id !== FIRST.mob)) return '싸울 때 떡을 건네 길동무를 하나 사귄다';
  return null;
}

function whereOf({ at: spot }: Stage): string {
  if (!('floor' in spot)) return '버들골';
  const { region, stage } = ALL_FLOORS[floorNo(spot.floor)]!;
  return `${REGIONS[region].name}${floorsOf(region).length > 1 ? ` ${stage + 1}층` : ''}`;
}

/** 아직 끝나지 않은 이야기 모두. 하는 중인 것이 앞이고, 그다음은 지금 갈 수 있는 것부터다 */
export function leadsOf(run: Run): Lead[] {
  const all = TALES.flatMap((tale): Lead[] => {
    const stage = tale.stages.find((s) => !passed(run, tale, s));
    const begun = tale.stages.some((s) => passed(run, tale, s));
    return stage && (begun || opened(run, tale)) ? [{ tale, stage, begun, where: whereOf(stage), first: before(run, stage) }] : [];
  });
  const rank = (l: Lead): number => (l.begun ? 0 : 2) + (l.first ? 1 : 0);
  return all.sort((a, b) => rank(a) - rank(b));
}

const ready = (run: Run): Lead[] => leadsOf(run).filter((l) => l.first === null);

/** 마을의 이 장소에서 들을 이야기 */
export const talesAt = (run: Run, place: PlaceId): Lead[] => ready(run).filter(({ stage: { at: spot } }) => 'place' in spot && spot.place === place);
/** 마을의 이 사람에게서 들을 이야기 */
export const taleWith = (run: Run, folk: string): Lead | undefined => ready(run).find(({ stage: { at: spot } }) => 'folk' in spot && spot.folk === folk);
/** 이 층에 가서 할 이야기 */
export const talesOn = (run: Run, floor: FloorId): Lead[] => ready(run).filter(({ stage: { at: spot } }) => 'floor' in spot && spot.floor === floor);
/** 이 표시가 가리키는 이야기 */
export const taleBy = (run: Run, key: string): Lead | undefined => ready(run).find((l) => stageKey(l.tale, l.stage) === key);

/** 지금 자리에 세워 둘 표시. 호랑이굴은 밖의 땅을 빌려 쓸 뿐이라 세우지 않는다 */
function marksHere(run: Run): { key: string; cell: Pt | null }[] {
  if (caveOf(run) > 0) return [];
  const here = run.place === 'town' ? ready(run).filter((l) => 'town' in l.stage.at) : talesOn(run, floorOf(run).id);
  return here.map(({ tale, stage }) => ({ key: stageKey(tale, stage), cell: 'town' in stage.at ? stage.at.town : null }));
}

/** 표시를 지금 단계에 맞춘다. 지난 것은 막던 칸까지 비우고, 새것은 난수를 쓰지 않고 세운다. 새로 선 이야기를 돌려준다 */
export function settleTales(run: Run): Lead[] {
  const f = run.field;
  const want = marksHere(run);
  const stale = f.spots.filter((s) => s.kind === 'tale' && !want.some((w) => w.key === s.tale));
  for (const s of stale) f.block[at(f, s.x, s.y)] = 0;
  f.spots = f.spots.filter((s) => !stale.includes(s));
  const fresh: Lead[] = [];
  for (const { key, cell } of want) {
    if (f.spots.some((s) => s.tale === key)) continue;
    // 이어 하는 판에서는 바로 그 칸에 서 있을 수 있다
    if (cell && dist(cell, run.pos) === 0) run.pos = { ...TOWN_START };
    const p = cell ? (walkable(f, cell.x, cell.y) ? cell : null) : roomFor(f, run.pos);
    // 설 자리가 없으면 다음에 다시 찾는다
    if (!p) continue;
    f.spots.push({ x: p.x, y: p.y, kind: 'tale', tale: key, used: false });
    f.block[at(f, p.x, p.y)] = 1;
    fresh.push(taleBy(run, key)!);
  }
  return fresh;
}

/** 이 답으로 받는 것 */
export const giftOf = (run: Run, t: Tale): Gift | null => t.gifts.find((g) => g.on === undefined || flagged(run, g.on))?.gift ?? null;

/** 단계 하나를 마쳤을 때 할 일. 마지막 단계였으면 받는 것까지 챙겨, 저장이 한 번에 끝나게 한다 */
export function closeStage(run: Run, t: Tale): void {
  if (finished(run, t)) {
    const gift = giftOf(run, t);
    if (!gift) throw new Error(`고른 답이 없는 이야기입니다: ${t.id}`);
    if ('charm' in gift) gain(run, gift.charm);
    else if ('gear' in gift) run.loot.push(heirloom(heirloomOf(gift.gear), leader(run).level));
    else raiseFlag(run, forgeFlag(gift.forge));
  }
  settleTales(run);
}
