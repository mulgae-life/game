import { CAVE, hallOf } from '../data/cave';
import { DEN_IDS, RING_IDS, denOf, denWith, ringDens } from '../data/dens';
import { FEATS } from '../data/feats';
import { REGIONS, REGION_IDS, isDen, landOf } from '../data/floors';
import { HABITS, HABIT_IDS, craftName, matName } from '../data/craft';
import { MOBS, isLord } from '../data/mobs';
import { FIRST, SECOND, THIRD } from '../data/story/mates';
import { noteOf, NOTES } from '../data/story/notes';
import * as road from '../data/story/road';
import { tell, type Say, type Speaker, type Step, type Wave, type When } from '../data/story/step';
import { BUDDY_FOUND } from '../data/story/buddy';
import { CAVE_ENTER, CAVE_FOUND, CAVE_PASSED } from '../data/story/cave';
import * as summit from '../data/story/summit';
import * as village from '../data/story/village';
import { EIGHT, FAIR, FOUR, LANE, LEAP, THIRTEEN, TWELVE, thirteenFlag, type Thirteen } from '../data/story/zodiac';
import { CLASS_IDS } from '../data/classes';
import { stageKey, type Stage, type Tale } from '../data/tales';
import type { PlaceId } from '../data/town';
import { fulfilled, underway } from './deeds';
import { WALL, costOf, crafting, hunting, madeOf, matsOf, pinned, ready } from './craft';
import { caveOpen } from './cave';
import { dist, pathTo, type MobGroup } from './field';
import { josa } from './korean';
import { adviseOf, canRank, canRise, flush, lordAdvise, matchLevel, promotable } from './market';
import { leftIn, slides } from './room';
import { beaten, befriend, caveOf, cleared, count, densAt, flagged, floorOf, honorOf, leader, lordsDown, raiseFlag, regionOf, returned, ringAt, type Run } from './run';
import { closeStage } from './tales';
import type { BossId, ClassId, DenId, HabitId, LordId, RegionId } from './types';

// 언제 어떤 장면을 트는지 정하고, 그 자리에 있는 사람에 맞게 대본을 추린다

/** 이야기가 끼어드는 때 */
export type Moment =
  | { at: 'town' }
  | { at: 'floor' }
  | { at: 'mate'; cls: ClassId }
  | { at: 'before'; boss: BossId }
  | { at: 'after'; boss: BossId }
  /** 호랑이굴의 층을 지키던 것을 이겼을 때 */
  | { at: 'passed' }
  /** 여느 무리를 이겼을 때 */
  | { at: 'won' }
  /** 싸움 도중. 이름은 전투 규칙이 알려 준다 */
  | { at: 'battle'; id: string }
  | { at: 'note' }
  /** 옛 이야기로 하던 판을 이어 열었을 때 */
  | { at: 'recall' }
  /** 결말. 자정을 함께 세고, 불이 꺼지고, 해가 뜬다 */
  | { at: 'eve' }
  | { at: 'hush' }
  | { at: 'dawn' }
  /** 곁 이야기의 지금 단계 */
  | { at: 'tale'; tale: Tale; stage: Stage };

export interface Scene {
  id: string;
  steps: Step[];
  /** 곁 이야기의 장면이면 그 이야기 */
  tale?: Tale;
}

const BEFORE: Record<LordId, Step[]> = {
  tusk: road.TUSK_BEFORE, ratlord: road.RATLORD_BEFORE, gumiho: road.GUMIHO_BEFORE, dokkaebi: road.DOKKAEBI_BEFORE, reaper: road.REAPER_BEFORE, imugi: road.IMUGI_BEFORE, bulgasari: summit.BULGASARI_BEFORE,
};
const AFTER: Record<LordId, Step[]> = {
  tusk: road.TUSK_AFTER, ratlord: road.RATLORD_AFTER, gumiho: road.GUMIHO_AFTER, dokkaebi: road.DOKKAEBI_AFTER, reaper: road.REAPER_AFTER, imugi: road.IMUGI_AFTER, bulgasari: summit.BULGASARI_AFTER,
};
const FLOOR: Partial<Record<string, Step[]>> = {
  meadow1: road.MEADOW_ENTER, meadow2: road.DARE, ratden1: road.RATDEN_ENTER, ratden2: road.RATDEN_DEEP, foxden1: road.FOXDEN_ENTER, foxden2: road.FOXDEN_DEEP, goblin1: road.GOBLIN_ENTER, goblin2: road.GOBLIN_DEEP,
  haunt1: road.HAUNT_ENTER, haunt2: road.HAUNT_DEEP, lake1: road.LAKE_ENTER, lake2: road.LAKE_DEEP, void1: summit.VOID_ENTER,
};
const BATTLE: Record<string, Step[]> = {
  'void-confess': summit.CONFESS, 'void-names': summit.NAMES, 'void-lords': summit.LORDS, 'void-fixed': summit.FIXED, 'void-go': summit.GO, 'void-last': summit.LAST, 'void-won': summit.WON,
};
const TOWN: Step[][] = [village.HOME, village.TOWN1, village.TOWN2, village.TOWN3, village.TOWN4, village.TOWN5, village.TOWN6];
/** 새로 시작한 판의 첫 장면. 옛 판에는 이 자리에 지금까지의 일이 나온다 */
const HOME = 'home';

/** 길동무를 알게 되는 장면 */
const BUDDY = 'buddy';

/** 이 순간에 처음 틀 장면. 없거나 이미 보았으면 null */
export function sceneFor(run: Run, m: Moment): Scene | null {
  const found = find(run, m);
  if (!found || flagged(run, `scene:${found.id}`)) return null;
  return { ...found, steps: adapt(run, found.steps, m.at === 'mate' ? m.cls : null) };
}

/** 장면을 다 보았다고 적는다 */
export function markSeen(run: Run, s: Scene): void {
  raiseFlag(run, `scene:${s.id}`);
  if (s.id === BUDDY) befriend(run);
  if (s.tale) closeStage(run, s.tale);
}

/** 새해가 온 뒤에 마을에서 보는 장면. 앞의 것부터 튼다 */
const DAWNED: readonly (Scene & { when(run: Run): boolean })[] = [
  { id: 'day2', steps: village.DAY2, when: (run) => run.loop === 1 },
  { id: 'update', steps: village.UPDATE, when: () => true },
  { id: 'rise', steps: village.RISE, when: (run) => canRise(run, leader(run)) },
  { id: 'cave', steps: CAVE_FOUND, when: caveOpen },
  { id: 'zodiac', steps: LEAP, when: (run) => ringAt(run, 'zodiac').includes(ringDens('zodiac')[0]!) },
  { id: 'zodiac-four', steps: FOUR, when: (run) => flagged(run, 'scene:zodiac') && count(run, 'kill:yarnsheep') > 0 },
  { id: 'zodiac-fair', steps: FAIR, when: (run) => flagged(run, 'scene:zodiac-four') && count(run, 'kill:rpsmonkey') === 0 },
  { id: 'zodiac-eight', steps: EIGHT, when: (run) => flagged(run, 'scene:zodiac-four') && count(run, 'kill:lotpig') > 0 },
  { id: 'zodiac-lane', steps: LANE, when: (run) => flagged(run, 'scene:zodiac-eight') && count(run, 'kill:dashrat') === 0 },
  { id: 'zodiac-twelve', steps: TWELVE, when: (run) => flagged(run, 'scene:zodiac-eight') && count(run, 'kill:moonhare') > 0 },
];

function find(run: Run, m: Moment): Scene | null {
  const first = run.loop === 0;
  switch (m.at) {
    case 'town': {
      // 이미 본 것은 지나치고, 때가 된 것을 차례로 하나씩 튼다
      if (!first) return DAWNED.find(({ id, when }) => !flagged(run, `scene:${id}`) && when(run)) ?? null;
      const n = lordsDown(run);
      const main = n === 0 ? HOME : `town${n}`;
      if (!flagged(run, `scene:${main}`) && TOWN[n]) return { id: main, steps: TOWN[n] };
      return returned(run).length > 0 ? { id: 'back', steps: village.FIRST_BACK } : null;
    }
    case 'passed': {
      const steps = CAVE_PASSED[caveOf(run)];
      return steps ? { id: `cave-${caveOf(run)}-passed`, steps } : null;
    }
    case 'won':
      // 이튿날 아침의 소식을 다 들은 뒤에 나온다
      return !first && flagged(run, 'scene:update') ? { id: BUDDY, steps: BUDDY_FOUND } : null;
    case 'floor': {
      const cave = caveOf(run);
      if (cave > 0) return CAVE_ENTER[cave] ? { id: `cave-${cave}`, steps: CAVE_ENTER[cave] } : null;
      const d = floorOf(run);
      const steps = isDen(d.region) ? denOf(d.region).enter : first ? FLOOR[d.id] : undefined;
      return steps ? { id: `floor-${d.id}`, steps } : null;
    }
    case 'mate':
      return { id: `mate-${m.cls}`, steps: meeting(run, m.cls) };
    case 'before':
      // 왕의 장면은 몇 바퀴째든 처음 만났을 때 한 번 나온다
      if (!isLord(m.boss)) return { id: `before-${m.boss}`, steps: denWith(m.boss).lord.before };
      return first ? { id: `before-${m.boss}`, steps: BEFORE[m.boss] } : { id: `again-${m.boss}-${run.loop}`, steps: road.AGAIN[m.boss] ?? [] };
    case 'after':
      if (!isLord(m.boss)) return { id: `after-${m.boss}`, steps: denWith(m.boss).lord.after };
      if (first) return { id: `after-${m.boss}`, steps: AFTER[m.boss] };
      return m.boss === 'imugi' && !flagged(run, 'dragon') ? { id: `call-dragon-${run.loop}`, steps: road.IMUGI_AGAIN } : null;
    case 'battle': {
      const steps = BATTLE[m.id];
      if (!steps) throw new Error(`없는 장면입니다: ${m.id}`);
      // 여러 번 져서 다시 싸울 때 긴 고백을 되풀이하지 않는다. 고치는 장면은 규칙이 바뀌는 때라 늘 보여 준다
      return first ? { id: m.id, steps } : null;
    }
    case 'note':
      return { id: 'note', steps: village.FIRST_NOTE };
    case 'recall':
      return started(run) ? { id: HOME, steps: recap(run) } : null;
    case 'eve':
      return first ? { id: 'eve', steps: village.EVE } : null;
    case 'hush':
      return first ? { id: 'hush', steps: village.HUSH } : null;
    case 'dawn':
      return first ? { id: 'dawn', steps: village.DAWN } : null;
    case 'tale':
      return { id: `tale-${stageKey(m.tale, m.stage)}`, steps: m.stage.steps, tale: m.tale };
  }
}

/** 한 걸음이라도 나아간 판인지. 막 만든 판과 가린다 */
export const started = (run: Run): boolean => run.place === 'field' || run.loop > 0 || run.reached > 0 || run.party.length > 1 || lordsDown(run) > 0 || flagged(run, 'scene:town0');

/** 앞이야기를 끝까지 듣지 못한 채 아직 첫 장면에도 이르지 않은 판인지 */
export const unheard = (run: Run): boolean => !started(run) && !flagged(run, 'scene:prologue') && !flagged(run, `scene:${HOME}`);

/** 자정에 불이 꺼진 뒤부터 해가 뜨기 전까지. 이때 닫은 판은 검은 화면에서 이어진다 */
export const blackout = (run: Run): boolean => run.loop === 0 && flagged(run, 'scene:eve') && !flagged(run, 'scene:dawn');

/** 옛 이야기로 여기까지 온 사람에게 알려 줄 것. 아직 보지 않은 장면의 일은 그 장면이 말한다 */
function recap(run: Run): Step[] {
  const over = run.loop > 0;
  const seen = (m: { scene: string; lords: number } | undefined): boolean => m !== undefined && (over || flagged(run, m.scene.startsWith('void-') ? m.scene : `scene:${m.scene}`) || lordsDown(run) > m.lords);
  const lines = village.RECAP.filter((l) => (!l.past || seen(l.past)) && !seen(l.until)).map((l) => l.text);
  return [...lines, ...(over ? village.RECAP_END : [])].map((x) => tell(x));
}

/** 몇 번째로 합류하는지에 따라 만나는 장면이 다르다. 합류하기 전에 부른다 */
function meeting(run: Run, cls: ClassId): Step[] {
  const order = run.party.length;
  const table: Partial<Record<ClassId, Step[]>> = order === 1 ? FIRST : order === 2 ? SECOND : THIRD;
  const steps = table[cls];
  if (!steps) throw new Error(`만나는 장면이 없습니다: ${cls}, ${order}번째`);
  return steps;
}

// ───────── 대본 추리기 ─────────

/** 그 자리에서 말할 수 있는지. 네 이웃은 일행일 때만 말한다. 그 가운데 하나인 주인공은 me로 말한다 */
export const present = (run: Run, who: Speaker): boolean => !(CLASS_IDS as Speaker[]).includes(who) || run.party.slice(1).some((h) => h.cls === who);

function holds(run: Run, w: When | undefined): boolean {
  if (!w) return true;
  return (!w.replied || run.replied.includes(w.replied)) && (!w.flag || flagged(run, w.flag)) && (!w.not || !flagged(run, w.not)) && (!w.hero || leader(run).cls === w.hero) && (!w.other || leader(run).cls !== w.other) && (w.newyear === undefined || dawned(run) === w.newyear);
}

/** newcomer는 막 만나는 사람. 아직 일행이 아니지만 말한다 */
function adapt(run: Run, steps: Step[], newcomer: ClassId | null): Step[] {
  const here = (who: Speaker): boolean => present(run, who) || who === newcomer;
  const out: Step[] = [];
  for (const s of steps) {
    if (!holds(run, s.when)) continue;
    if (s.t === 'say') {
      if (here(s.who)) out.push({ ...s, text: fill(run, s.text) });
    } else if (s.t === 'either') {
      const line = s.lines.find((l: Say & { when?: When }) => holds(run, l.when) && here(l.who));
      if (line) out.push({ ...line, text: fill(run, line.text) });
    } else if (s.t === 'emote') {
      if (here(s.who)) out.push(s);
    } else if (s.t === 'ask') {
      out.push({ ...s, options: s.options.map((o) => ({ ...o, ...(o.then ? { then: adapt(run, o.then, newcomer) } : {}) })) });
    } else if (s.t === 'tell') out.push({ ...s, text: fill(run, s.text) });
    else if (s.t === 'shout') out.push({ ...s, name: fill(run, s.name), text: fill(run, s.text) });
    else if (s.t === 'cheer') out.push({ ...s, lines: s.lines.filter((l) => holds(run, l.when)).map((l) => ({ ...l, text: fill(run, l.text) })) });
    else out.push(s);
  }
  return out;
}

function fill(run: Run, text: string): string {
  if (!text.includes('{')) return text;
  // 이름은 함수로 넘긴다. 글자로 넘기면 $&가 든 이름이 바꿀 자리를 뜻하는 기호로 읽힌다
  const first = returned(run)[0];
  return text.replaceAll('{나}', () => leader(run).name).replaceAll('{온이}', first ? noteOf(first).who : '').replaceAll('{남은일}', leftover(run));
}

/** 결말을 본 뒤에도 남아 있는 일 */
function leftover(run: Run): string {
  const letters = NOTES.length - run.replied.length;
  const blanks = FEATS.length - run.feats.length;
  if (letters === 0 && blanks === 0) return '버드나무에도 비석에도 빈자리가 없다. 오늘은 그냥 놀면 된다.';
  if (letters === 0) return `쪽지에는 모두 답장했다. 비석에는 빈자리가 ${blanks}개 남았다.`;
  return `아직 답장을 기다리는 사람이 ${letters}명 있다.${blanks > 0 ? ` 비석에도 빈자리가 ${blanks}개 남았다.` : ''}`;
}

// ───────── 이야기 속의 날과 모인 사람, 할 일 ─────────

/** 새해가 밝았는지 */
export const dawned = (run: Run): boolean => run.loop > 0 || flagged(run, 'scene:dawn');

/** 넷이 등을 돌리고 지내는 동안인지 */
export const apart = (run: Run): boolean => run.loop === 0 && flagged(run, 'scene:town4') && !flagged(run, 'scene:town5');

/** 이긴 주인 수에 따라 버들골에 모인 사람 수. 마지막은 한 해의 날수다 */
const HEADS = [12, 15, 21, 30, 44, 63, 90, 365];
/** 마지막 싸움에 사람이 몰려올 때마다 세는 수 */
export const WAVES: Record<Wave, number> = { 1: 120, 2: 240, 3: HEADS.at(-1)! };
export function headsOf(run: Run): number {
  if (run.loop > 0) return HEADS.at(-1)! + run.replied.length + 12 * run.loop;
  // 마지막 싸움에 모두 모인 뒤에는 져서 다시 붙어도 아무도 돌아가지 않는다
  return cleared(run) || flagged(run, 'void-fixed') ? HEADS.at(-1)! : HEADS[lordsDown(run)]! + run.replied.length;
}

/** 이야기가 시작하는 날이 끝나지 않는 섣달그믐의 며칠째인지 */
const EVES = 100;
export const FIRST_DAY = '새해 첫날';
/** 이야기의 날. 땅 하나를 지나면 하루가 간다. 새해가 온 뒤로는 새해의 날을 센다 */
export function dayOf(run: Run): string {
  if (run.loop > 0) return `새해 ${run.loop + 1}일째`;
  return dawned(run) ? FIRST_DAY : `그믐 ${EVES + Math.min(lordsDown(run), REGION_IDS.length - 1)}일째`;
}

/** 책력의 열셋째 칸에 적은 이름 */
export const thirteenth = (run: Run): string => THIRTEEN[(Object.keys(THIRTEEN) as Thirteen[]).find((id) => flagged(run, thirteenFlag(id))) ?? 'neighbor'];
/** 지도 옆에 적는 오늘. 끝 칸에 이름을 적은 뒤로는 날마다 방석에 앉은 이웃의 날이다 */
export function todayOf(run: Run): string {
  const honor = honorOf(run);
  return honor ? `${MOBS[honor.id].name}의 날` : dayOf(run);
}

/** 어두운 정도. 묵은해가 날마다 흐려져 0은 해 질 녘, 1은 한밤이다. 새해가 뜨면 낮이다 */
export const nightOf = (run: Run): number => (dawned(run) ? -1 : Math.min(1, lordsDown(run) / 4));

/** 지금 깔아 둘 배경 음악. 곁 사냥터에는 따로 정한 것이 없으면 딸린 큰 사냥터의 곡이 흐른다. 마을은 사람이 모일수록 흥겨워지고, 마지막 싸움에서 이긴 뒤로는 해가 뜰 때까지 한 곡이 이어진다 */
export function songOf(run: Run): string {
  if (cleared(run) && !dawned(run)) return 'ending';
  if (run.place === 'field') {
    const { id } = regionOf(run);
    return (isDen(id) ? denOf(id).song : undefined) ?? landOf(id);
  }
  return dawned(run) || returned(run).length >= 6 || lordsDown(run) >= 5 ? 'town_full' : 'town';
}

/** 결말 뒤에 이기면 새로운 곳이 생기는 왕. 이끄는 차례대로다 */
const KEYS: readonly BossId[] = [CAVE.key, ...RING_IDS.flatMap((ring) => denOf(ringDens(ring)[0]!).after ?? [])];
/** 이 왕을 처음 이기면 새로운 곳의 소식이 마을에 와 있는지 */
export const opensNew = (boss: BossId): boolean => KEYS.includes(boss);
/** 그런 왕 가운데, 아직 이기지 못한 첫째가 있는 사냥터 */
export function gatekeeper(run: Run): DenId | undefined {
  if (run.loop === 0) return undefined;
  const next = KEYS.find((king) => count(run, `kill:${king}`) === 0);
  return DEN_IDS.find((id) => denOf(id).king === next);
}

/** 이 바퀴부터 한 번도 이기지 못한 둘레의 왕에게도 이끈다 */
const KINGS_FROM = 2;
/** 다음에 갈 곳. 마을의 할 일과 성문의 지도가 함께 쓴다. 갈 곳이 없으면 null */
export function nextStop(run: Run): RegionId | 'cave' | null {
  const lands = cleared(run) ? [] : REGION_IDS.filter((id) => !beaten(run, id));
  if (run.loop === 0) return lands[0] ?? null;
  const prey = hunting(run);
  if (prey) return HABITS[prey].den;
  if (caveOpen(run) && count(run, 'cave:best') === 0) return 'cave';
  const keeper = gatekeeper(run);
  if (keeper) return keeper;
  const unmet = (id: DenId): boolean => count(run, `kill:${denOf(id).king}`) === 0;
  const courts = RING_IDS.flatMap((ring) => ringAt(run, ring).find(unmet) ?? []);
  // 둘레의 왕은 땅마다 하루에 하나씩만 권한다
  const kings = run.loop < KINGS_FROM ? [] : REGION_IDS.map((id) => densAt(run, id)).filter((dens) => !dens.some((id) => beaten(run, id))).flatMap((dens) => dens.filter(unmet));
  // 하늘문은 이기면 하루가 가므로 맨 뒤에 둔다
  const last = (id: RegionId): number => Number(id === REGION_IDS.at(-1));
  return [...courts, ...lands, ...kings].sort((a, c) => last(a) - last(c) || adviseOf(run, a) - adviseOf(run, c))[0] ?? null;
}

/** 마을에서 먼저 들를 곳과 거기서 할 일. 답장은 사람을 불러오므로 맨 앞에 둔다 */
export function errandOf(run: Run): { at: PlaceId; text: string; what?: 'forge' } | null {
  // 자정을 기다리는 동안에는 할 일이 없다
  if (cleared(run) && run.loop === 0) return null;
  if (run.notes.some((id) => !run.replied.includes(id))) return { at: 'willow', text: '버드나무에 답장을 매단다' };
  if (underway(run).some((q) => fulfilled(run, q.id))) return { at: 'board', text: '게시판에서 부탁을 마무리한다' };
  if (run.party.some((h) => promotable(run, h))) return { at: 'school', text: '서당에서 승급한다' };
  if (crafting(run) && !flagged(run, WALL)) return { at: 'smithy', text: '대장간 벽에 새로 걸린 그림을 본다' };
  const wish = pinned(run);
  if (wish && ready(run, wish)) return { at: 'smithy', text: `대장간에서 ${josa(craftName(wish, leader(run).cls), '을', '를')} ${madeOf(run, wish) ? '키운다' : '만든다'}` };
  if (flush(run)) return { at: 'smithy', text: '대장간에서 장비를 벼린다', what: 'forge' };
  const to = nextStop(run);
  if (!to) return null;
  return { at: 'gate', text: to === 'cave' ? `성문을 나가 ${josa(CAVE.name, '을', '를')} 찾아간다` : `성문을 나가 ${josa(REGIONS[to].name, '으로', '로')} 간다` };
}

/** 결말 뒤에는 맞설 만한 레벨보다 이만큼 낮아도 주인이나 왕에게 곧장 이끈다 */
const SLACK = 3;
/** 이 층에서 이만큼은 자라고 지나가는 편이 좋다 */
function ripeAt(run: Run): number {
  const land = regionOf(run);
  if (run.loop > 0) return matchLevel(run, land.id) - SLACK;
  return floorOf(run).last ? lordAdvise(run, land.id) : land.advise + (learning(run) ? 1 : 2);
}

/** 처음 하는 사람이 싸움을 익히는 곳인지. 여기서는 동료가 싸움을 먼저 끝내 버리지 않는다 */
export const learning = (run: Run): boolean => run.loop === 0 && regionOf(run).id === REGION_IDS[0];

/** 아직 덜 자란 사람에게 권하는 가장 가까운 무리. 할 일만 따라가도 맨몸으로 주인 앞에 서지 않게 한다. 무리를 다 잡았으면 덜 자랐어도 없다 */
export function quarryOf(run: Run): MobGroup | null {
  if (run.place !== 'field' || caveOf(run) > 0 || beaten(run, regionOf(run).id)) return null;
  const wild = run.field.groups.filter((g) => !g.boss);
  // 맨 첫 층에서는 두 번만 싸워 보고 지나간다
  if (run.loop === 0 && run.depth === 0 ? floorOf(run).count - wild.length >= 2 : leader(run).level >= ripeAt(run)) return null;
  const steps = new Map(wild.map((g) => [g, pathTo(run.field, run.pos, g).length]));
  // 방금 도망친 무리로 다시 이끌지 않는다
  return wild.sort((a, c) => Number(a.calm > 0) - Number(c.calm > 0) || steps.get(a)! - steps.get(c)!)[0] ?? null;
}

/** 이 층에서 찜한 재료를 모으는 중인지 */
export const gathering = (run: Run): HabitId | null => {
  const id = run.place === 'field' && caveOf(run) === 0 ? hunting(run) : null;
  return id && HABITS[id].den === regionOf(run).id ? id : null;
};
/** 이 층에서 재료가 나오는 것들. 결말 뒤에만 있다 */
export const matsHere = (run: Run): HabitId[] => (crafting(run) && run.place === 'field' && caveOf(run) === 0 ? HABIT_IDS.filter((id) => HABITS[id].den === regionOf(run).id) : []);
/** 왕을 빼고 이 층의 무리를 다 이겼는지 */
export const emptied = (run: Run): boolean => run.field.groups.every((g) => g.boss);
/** 찜한 재료를 주는 몹이 든 가장 가까운 무리 */
export function prizeFoe(run: Run): MobGroup | null {
  const id = gathering(run);
  if (!id) return null;
  const steps = (g: MobGroup): number => pathTo(run.field, run.pos, g).length;
  return run.field.groups.filter((g) => !g.boss && g.mobs.includes(HABITS[id].mob)).sort((a, c) => Number(a.calm > 0) - Number(c.calm > 0) || steps(a) - steps(c))[0] ?? null;
}

/** 무리를 짧게 부르는 말. 왕과 주인은 곁의 적을 세지 않는다 */
export function packName({ mobs, boss }: MobGroup): string {
  const { name } = MOBS[mobs[0]!];
  if (boss || mobs.length === 1) return name;
  return new Set(mobs).size === 1 ? `${name} ${mobs.length}마리` : `${name} 외 ${mobs.length - 1}마리`;
}

/** 바로 앞에 있는 이 사냥터의 주인 */
export function lordAhead(run: Run): MobGroup | null {
  const lord = run.place === 'field' && run.field.groups.find((g) => g.boss);
  return lord && dist(run.pos, lord) <= 3 ? lord : null;
}

/** 굴에서 다음에 덤빌 무리. 바로 앞을 막아섰거나 이 방에 하나뿐인 것이다 */
export function foeAhead(run: Run): MobGroup | null {
  const { groups } = run.field;
  return groups.find((g) => dist(run.pos, g) <= 1) ?? (groups.length === 1 ? groups[0]! : null);
}

function caveGoal(run: Run): string {
  const { exit } = run.field;
  if (exit) return hallOf(caveOf(run)) === 'rest' && !run.prayed ? '서낭당에서 쉰다' : leftIn(run.field) ? '길 끝의 것을 챙긴다' : slides(run.field) ? '혀를 타고 내려간다' : '문으로 내려간다';
  const foe = foeAhead(run);
  return foe ? `${packName(foe)}에게 덤빈다` : '길을 하나 고른다';
}

/** 찜한 재료를 이 땅에서 다 모아 대장간에 갈 때인지 */
function laden(run: Run): boolean {
  const id = pinned(run);
  return id !== null && ready(run, id) && HABITS[id].den === regionOf(run).id;
}
/** 마을에 다녀올 때인지. 찜한 재료를 다 모았거나, 주인을 이겼거나, 다 자랐는데 승급하지 않은 채 주인 앞에 섰을 때다 */
export const homeward = (run: Run): boolean =>
  laden(run) || beaten(run, regionOf(run).id) || (run.loop === 0 && floorOf(run).last && !run.field.mate && run.party.some(canRank) && quarryOf(run) === null);

/** 화면 위에 한 줄로 적는 다음 할 일 */
export function goalOf(run: Run): string {
  if (run.place === 'town') return errandOf(run)?.text ?? '';
  if (caveOf(run) > 0) return caveGoal(run);
  const here = regionOf(run);
  const wish = gathering(run);
  if (wish) return prizeFoe(run) ? `${josa(matName(wish), '을', '를')} 모은다 ${matsOf(run, wish)}/${costOf(run, wish)}` : '한 바퀴 더 돈다';
  if (laden(run)) return '서낭당에서 마을로 돌아간다';
  if (beaten(run, here.id)) return cleared(run) ? '' : '서낭당에서 마을로 돌아간다';
  const boss = MOBS[here.boss].name;
  if (run.field.mate) return '근처에 누가 있다';
  const prey = quarryOf(run);
  if (prey) return run.depth === 0 && count(run, 'kill') === 0 ? `${MOBS[prey.mobs[0]!].name}부터 잡아 본다` : '무리를 잡아 힘을 기른다';
  if (homeward(run)) return '서낭당에서 마을로 가 승급한다';
  if (lordAhead(run)) return `${boss}에게 덤빈다`;
  return floorOf(run).last ? `${josa(boss, '을', '를')} 찾는다` : '안쪽으로 가는 문을 찾는다';
}
