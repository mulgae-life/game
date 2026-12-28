import { CAVE, hallOf } from '../data/cave';
import { denOf, denWith } from '../data/dens';
import { FEATS } from '../data/feats';
import { REGIONS, REGION_IDS, isDen, landOf, type RegionDef } from '../data/floors';
import { MOBS, isLord } from '../data/mobs';
import { FIRST, SECOND, STAY, THIRD } from '../data/story/mates';
import { noteOf, NOTES } from '../data/story/notes';
import * as road from '../data/story/road';
import type { Say, Speaker, Step, When } from '../data/story/step';
import { BUDDY_FOUND } from '../data/story/buddy';
import { CAVE_ENTER, CAVE_FOUND, CAVE_PASSED } from '../data/story/cave';
import * as summit from '../data/story/summit';
import * as village from '../data/story/village';
import { CLASS_IDS, CLASSES } from '../data/classes';
import type { PlaceId } from '../data/town';
import { fulfilled, underway } from './deeds';
import { caveOpen } from './cave';
import { dist, pathTo, type MobGroup } from './field';
import { josa } from './korean';
import { canRank } from './market';
import { leftIn, slides } from './room';
import { beaten, befriend, caveOf, cleared, count, flagged, floorOf, leader, lordsDown, raiseFlag, regionOf, returned, type Run } from './run';
import type { BossId, ClassId, LordId } from './types';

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
  | { at: 'ending' }
  | { at: 'silence' }
  | { at: 'morning' };

export interface Scene {
  id: string;
  steps: Step[];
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
const TOWN: Step[][] = [village.LOGIN, village.TOWN1, village.TOWN2, village.TOWN3, village.TOWN4, village.TOWN5, village.TOWN6];

/** 길동무를 알게 되는 장면 */
const BUDDY = 'buddy';

/** 이 순간에 처음 틀 장면. 없거나 이미 보았으면 null */
export function sceneFor(run: Run, m: Moment): Scene | null {
  const found = find(run, m);
  if (!found || flagged(run, `scene:${found.id}`)) return null;
  return { id: found.id, steps: adapt(run, found.steps, m.at === 'mate' ? m.cls : null) };
}

/** 장면을 다 보았다고 적는다 */
export function markSeen(run: Run, s: Scene): void {
  raiseFlag(run, `scene:${s.id}`);
  if (s.id === BUDDY) befriend(run);
}

function find(run: Run, m: Moment): Scene | null {
  const first = run.loop === 0;
  switch (m.at) {
    case 'town': {
      if (!first && run.loop === 1 && !flagged(run, 'scene:day2')) return { id: 'day2', steps: village.DAY2 };
      if (!first) return flagged(run, 'scene:update') && caveOpen(run) ? { id: 'cave', steps: CAVE_FOUND } : { id: 'update', steps: village.UPDATE };
      const n = lordsDown(run);
      const main = `town${n}`;
      if (!flagged(run, `scene:${main}`) && TOWN[n]) return { id: main, steps: n === 1 ? [...TOWN[1]!, ...STAY[leader(run).cls], ...village.TOWN1_END] : TOWN[n] };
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
    case 'ending':
      return first ? { id: 'ending', steps: village.ENDING } : null;
    case 'silence':
      return first ? { id: 'silence', steps: village.SILENCE } : null;
    case 'morning':
      return first ? { id: 'morning', steps: village.MORNING } : null;
  }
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

/** 주인공과 같은 직업이라 마을에 남은 사람이 와 있는지. 하늘문에는 다 함께 간다 */
const stays = (run: Run): boolean => lordsDown(run) > 0 && (run.place === 'town' || regionOf(run).id === 'void');

/** 그 자리에서 말할 수 있는지. 네 이용자 말고는 대본에 적힌 대로 나온다 */
export function present(run: Run, who: Speaker): boolean {
  if (!(CLASS_IDS as Speaker[]).includes(who)) return true;
  if (who === leader(run).cls) return stays(run);
  return run.party.some((h) => h.cls === who);
}

function holds(run: Run, w: When | undefined): boolean {
  if (!w) return true;
  return (!w.replied || run.replied.includes(w.replied)) && (!w.flag || flagged(run, w.flag)) && (!w.not || !flagged(run, w.not)) && (!w.hero || leader(run).cls === w.hero);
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
    } else if (s.t === 'tell' || s.t === 'notice') out.push({ ...s, text: fill(run, s.text) });
    else if (s.t === 'shout') out.push({ ...s, name: fill(run, s.name), text: fill(run, s.text) });
    else if (s.t === 'cheer') out.push({ ...s, lines: s.lines.filter((l) => holds(run, l.when)).map((l) => ({ ...l, text: fill(run, l.text) })) });
    else out.push(s);
  }
  return out;
}

const WEAPON_WORD: Record<ClassId, string> = { warrior: '칼', rogue: '비수', mage: '지팡이', taoist: '불진' };

function fill(run: Run, text: string): string {
  if (!text.includes('{')) return text;
  const first = returned(run)[0];
  return text.replaceAll('{나}', leader(run).name).replaceAll('{무기}', WEAPON_WORD[leader(run).cls]).replaceAll('{동물}', CLASSES[leader(run).cls].animal).replaceAll('{온이}', first ? noteOf(first).who : '').replaceAll('{남은일}', leftover(run));
}

/** 결말을 본 뒤에도 남아 있는 일 */
function leftover(run: Run): string {
  const letters = NOTES.length - run.replied.length;
  const blanks = FEATS.length - run.feats.length;
  if (letters === 0 && blanks === 0) return '버드나무에도 비석에도 빈자리가 없다. 오늘은 그냥 놀면 된다.';
  if (letters === 0) return `쪽지에는 모두 답장했다. 비석에는 빈자리가 ${blanks}개 남았다.`;
  return `아직 답장을 기다리는 사람이 ${letters}명 있다.${blanks > 0 ? ` 비석에도 빈자리가 ${blanks}개 남았다.` : ''}`;
}

// ───────── 이야기 속의 시각과 접속자, 할 일 ─────────

/** 잡은 주인 수에 따른 마을의 시각과 접속자 수 */
const TIMELINE: { clock: string; online: number }[] = [
  { clock: '18:05', online: 5 }, { clock: '19:10', online: 9 }, { clock: '20:05', online: 17 }, { clock: '21:00', online: 31 },
  { clock: '21:50', online: 64 }, { clock: '22:40', online: 118 }, { clock: '23:25', online: 207 }, { clock: '23:59', online: 1204 },
];
const now = (run: Run): (typeof TIMELINE)[number] => TIMELINE[Math.min(lordsDown(run), TIMELINE.length - 1)]!;

/** 자정이 지나 다시 접속한 뒤인지 */
const morning = (run: Run): boolean => run.loop === 0 && flagged(run, 'scene:silence');

export function onlineOf(run: Run): number {
  if (morning(run)) return 1812;
  return run.loop === 0 ? now(run).online + run.replied.length : 1204 + 211 * run.loop + 37 * run.replied.length;
}

/** 첫 바퀴에만 시각이 흐른다. 서버가 닫히지 않은 뒤로는 날짜를 센다 */
export function clockOf(run: Run): string {
  if (run.loop > 0) return `${run.loop + 1}일째`;
  if (morning(run)) return '08:30';
  return (run.place === 'field' && regionOf(run).clock) || now(run).clock;
}

/** 지도 옆에 적는 때. 지금 시각으로 읽히지 않게, 이야기 속 자정까지 남은 시간으로 적는다 */
export function hourOf(run: Run): string {
  if (run.loop > 0) return clockOf(run);
  if (morning(run)) return '이튿날 아침';
  const [h, m] = clockOf(run).split(':').map(Number) as [number, number];
  const left = 24 * 60 - (h * 60 + m);
  return `자정까지 ${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}`;
}

/** 밤이 깊은 정도. 0은 해 질 녘, 1은 한밤. 다음 날부터는 낮이다 */
export const nightOf = (run: Run): number => (run.loop > 0 || morning(run) ? -1 : Math.min(1, lordsDown(run) / 4));

/** 지금 깔아 둘 배경 음악. 곁 사냥터에는 딸린 큰 사냥터의 곡이 흐른다. 마을은 사람이 모일수록 흥겨워지고, 마지막 싸움에서 이긴 뒤로는 자정까지 한 곡이 이어진다 */
export function songOf(run: Run): string {
  if (cleared(run) && run.loop === 0 && !morning(run)) return 'ending';
  if (run.place === 'field') return landOf(regionOf(run).id);
  return run.loop > 0 || morning(run) || returned(run).length >= 6 || lordsDown(run) >= 5 ? 'town_full' : 'town';
}

/** 이야기가 기다리는 큰 사냥터 */
const nextLand = (run: Run): RegionDef | undefined => REGION_IDS.map((id) => REGIONS[id]).find((r) => !beaten(run, r.id));

/** 마을에서 먼저 들를 곳과 거기서 할 일. 답장은 사람을 불러오므로 맨 앞에 둔다 */
export function errandOf(run: Run): { at: PlaceId; text: string } | null {
  // 자정을 기다리는 동안에는 할 일이 없다
  if (cleared(run) && run.loop === 0) return null;
  if (run.notes.some((id) => !run.replied.includes(id))) return { at: 'willow', text: '버드나무에 답장을 매단다' };
  if (underway(run).some((q) => fulfilled(run, q.id))) return { at: 'board', text: '게시판에서 부탁을 마무리한다' };
  if (run.party.some(canRank)) return { at: 'school', text: '서당에서 승급한다' };
  if (caveOpen(run) && count(run, 'cave:best') === 0) return { at: 'gate', text: `성문을 나가 ${josa(CAVE.name, '을', '를')} 찾아간다` };
  const next = nextLand(run);
  return next && !cleared(run) ? { at: 'gate', text: `성문을 나가 ${josa(next.name, '으로', '로')} 간다` } : null;
}

/** 이 층에서 이만큼은 자라고 지나가는 편이 좋다 */
const ripeAt = (run: Run): number => (floorOf(run).last ? MOBS[regionOf(run).boss].level - 1 : regionOf(run).advise + 1);

/** 처음 하는 사람이 싸움을 익히는 곳인지. 여기서는 동료가 싸움을 먼저 끝내 버리지 않는다 */
export const learning = (run: Run): boolean => run.loop === 0 && regionOf(run).id === REGION_IDS[0];

/** 아직 덜 자란 사람에게 권하는 가장 가까운 무리. 할 일만 따라가도 맨몸으로 주인 앞에 서지 않게 한다 */
export function quarryOf(run: Run): MobGroup | null {
  if (run.place !== 'field' || run.loop > 0 || beaten(run, regionOf(run).id)) return null;
  const wild = run.field.groups.filter((g) => !g.boss);
  // 맨 첫 층에서는 두 번만 싸워 보고 지나간다
  if (run.depth === 0 ? floorOf(run).count - wild.length >= 2 : leader(run).level >= ripeAt(run)) return null;
  const steps = new Map(wild.map((g) => [g, pathTo(run.field, run.pos, g).length]));
  // 방금 도망친 무리로 다시 이끌지 않는다
  return wild.sort((a, c) => Number(a.calm > 0) - Number(c.calm > 0) || steps.get(a)! - steps.get(c)!)[0] ?? null;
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

/** 화면 위에 한 줄로 적는 다음 할 일 */
export function goalOf(run: Run): string {
  if (run.place === 'town') return errandOf(run)?.text ?? '';
  if (caveOf(run) > 0) return caveGoal(run);
  const here = regionOf(run);
  if (beaten(run, here.id)) return cleared(run) ? '' : '서낭당에서 마을로 돌아간다';
  const boss = MOBS[here.boss].name;
  if (run.field.mate) return '근처에 누가 있다';
  const prey = quarryOf(run);
  if (prey) return run.depth === 0 && count(run, 'kill') === 0 ? `${MOBS[prey.mobs[0]!].name}부터 잡아 본다` : '무리를 잡아 힘을 기른다';
  if (lordAhead(run)) return `${boss}에게 덤빈다`;
  return floorOf(run).last ? `${josa(boss, '을', '를')} 찾는다` : '안쪽으로 가는 문을 찾는다';
}

/** 마을에 남은 이용자. 첫 주인을 잡고 돌아오면 버드나무 아래에 와 있다 */
export const stayer = (run: Run): ClassId | null => (lordsDown(run) > 0 || run.loop > 0 ? leader(run).cls : null);
