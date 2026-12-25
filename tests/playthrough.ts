import { enter, folkOf, goTown, joinMate, leader, newRun, nextLoop, raiseFlag, regionOf, type Run } from '../src/core/run';
import { goalOf, markSeen, sceneFor, type Moment, type Scene } from '../src/core/story';
import type { ClassId } from '../src/core/types';
import { CLASS_IDS } from '../src/data/classes';
import { FLOORS, REGIONS } from '../src/data/floors';
import { NOTES } from '../src/data/story/notes';
import type { Speaker, Step } from '../src/data/story/step';

/** 이야기를 처음부터 다음 날까지 밟으며 본 장면 하나 */
export interface Beat {
  at: Moment['at'];
  /** 장면을 청한 자리. 장면이 비어도 어디인지 알 수 있다 */
  label: string;
  scene: Scene | null;
  /** 그 자리에 있는 이용자. 이야기 엔진의 판단과 따로 셈한다 */
  here: ClassId[];
}

export interface Choice {
  /** 쪽지마다 답장하는지 */
  reply: boolean;
  /** 이무기를 용이라고 부르는지 */
  dragon: boolean;
}

/** 전투가 알려 오는 차례 */
const VOID_TALK = ['void-confess', 'void-names', 'void-lords', 'void-fixed', 'void-go', 'void-last'];

export interface Play {
  beats: Beat[];
  /** 걸음마다 화면 위에 뜨는 할 일. 같은 말이 이어지면 한 번만 적는다 */
  goals: string[];
}

/** 실제로 합류하는 차례대로 한 바퀴를 돈다 */
export function playthrough(cls: ClassId, choice: Choice): Play {
  const run = newRun(cls, 7);
  const beats: Beat[] = [];
  const goals: string[] = [];
  const goal = (): void => {
    const g = goalOf(run);
    if (goals.at(-1) !== g) goals.push(g);
  };
  const see = (m: Moment, label: string): void => {
    const scene = sceneFor(run, m);
    beats.push({ at: m.at, label, scene, here: around(run, m) });
    if (scene) markSeen(run, scene);
  };

  see({ at: 'town' }, '마을 0');
  goal();
  FLOORS.forEach((d, depth) => {
    enter(run, depth);
    see({ at: 'floor' }, `입장 ${d.id}`);
    goal();
    const mate = run.field.mate?.cls;
    if (mate) {
      see({ at: 'mate', cls: mate }, `합류 ${mate}`);
      joinMate(run);
      goal();
    }
    // 둘레의 무리를 다 잡고 나서 문이나 주인을 찾는다
    run.field.groups = run.field.groups.filter((g) => g.boss);
    goal();
    if (depth === 0) see({ at: 'note' }, '첫 쪽지');
    if (!d.last) return;
    if (choice.reply) run.replied.push(...NOTES.filter((n) => n.region === d.region).map((n) => n.id));
    const { boss } = REGIONS[d.region];
    see({ at: 'before', boss }, `${boss} 앞`);
    if (boss === 'bulgasari') for (const id of VOID_TALK) see({ at: 'battle', id }, id);
    run.beaten.push(boss);
    see({ at: 'after', boss }, `${boss} 뒤`);
    if (boss === 'imugi' && choice.dragon) raiseFlag(run, 'dragon');
    goal();
    goTown(run);
    if (boss === 'bulgasari') return;
    see({ at: 'town' }, `마을 ${run.beaten.length}`);
    if (choice.reply && run.beaten.length === 1) see({ at: 'town' }, '첫 귀환자');
    goal();
  });
  see({ at: 'ending' }, '결말');
  see({ at: 'silence' }, '정적');
  see({ at: 'morning' }, '아침');
  nextLoop(run);
  see({ at: 'town' }, '다음 날');
  goal();
  return { beats, goals };
}

/** 일행과 막 만난 사람, 그리고 마을에 서 있거나 하늘문까지 따라온 같은 직업의 이용자 */
function around(run: Run, m: Moment): ClassId[] {
  const out = run.party.slice(1).map((h) => h.cls);
  if (m.at === 'mate') out.push(m.cls);
  const twin = run.place === 'town' ? folkOf(run).some((f) => f.kind === 'stay') : regionOf(run).id === 'void';
  if (twin) out.push(leader(run).cls);
  return out;
}

/** 고르는 말 아래에 달린 줄까지 모두 편다 */
export const flat = (steps: Step[]): Step[] => steps.flatMap((s) => (s.t === 'ask' ? [s, ...s.options.flatMap((o) => flat(o.then ?? []))] : [s]));

/** 한 줄에서 화면에 글자로 나오는 것 */
export function wordsOf(s: Step): string[] {
  if (s.t === 'say' || s.t === 'tell' || s.t === 'notice') return [s.text];
  if (s.t === 'shout') return [s.name, s.text];
  if (s.t === 'ask') return s.options.map((o) => o.text);
  if (s.t === 'either') return s.lines.map((l) => l.text);
  return [];
}

export const isUser = (who: Speaker): who is ClassId => (CLASS_IDS as Speaker[]).includes(who);
