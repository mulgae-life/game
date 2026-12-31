import type { Moves } from '../../../data/kings';
import { MOBS } from '../../../data/mobs';
import { MOB_SKILLS } from '../../../data/skills';
import { next } from '../../rng';
import { josa } from '../../korean';
import type { Battle, BattleEvent, Command, MobId, MobSkillId, Order, Tell, Unit } from '../../types';
import { hurt, type Hit } from '../damage';
import { blotted, foeTarget, lost, powerOf, unleash } from '../foes';
import { clearStatus, has, living, setStatus, unitOf } from '../state';

/** 사냥터의 주인마다 다른 규칙. 턴 진행이 정해진 때에 부른다 */
export interface BossRule {
  /** 이 왕 앞에서는 우리의 차례가 운에 흔들리지 않는다 */
  steady?: true;
  /** 싸움이 시작될 때 */
  begin?(b: Battle, u: Unit): void;
  /** 명령을 고르기 전에 자세와 행동을 정하고 예고한다 */
  plan(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 우리의 명령이 모두 정해져 차례가 선 때. 아직 아무도 움직이지 않았다 */
  opens?(b: Battle, u: Unit, orders: Record<string, Order>): void;
  /** 차례가 왔을 때 */
  act(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 제 차례에 뒤이어 더 때리는 힘을 차례대로 */
  again?(u: Unit): number[];
  /** 이번 턴에 부르려는 것. 다음 턴을 내다볼 때 본다 */
  brings?(u: Unit): MobId[];
  /** 이번 턴에 제 몸에 걸린 나쁜 것을 씻으려는지 */
  rinses?(u: Unit): boolean;
  /** 한 사람이 이만큼 때리면 하려던 일을 잊고 비틀거리는지. burns는 불로 때리는 것이고, wait는 닿을 때까지의 턴이다 */
  topples?(u: Unit, amount: number, burns: boolean, wait: number): boolean;
  /** 곁에 선 이것을 건드리면 왕이 잃을 체력 */
  prize?(u: Unit, bait: Unit): number;
  /** 누군가 움직인 뒤마다. 아군이 움직였으면 무엇을 했는지 함께 받는다 */
  after?(b: Battle, ev: BattleEvent[], u: Unit, actor: Unit, cmd: Command | null): void;
  /** 모두 움직인 뒤, 걸린 상태가 한 턴씩 줄기 전. 턴 끝에 사람을 때리거나 붙드는 일은 여기서 한다. 그래야 무적과 마비가 그대로 듣고, 거는 상태도 적힌 턴만큼 간다 */
  dusk?(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 걸린 상태까지 줄고 나서 한 턴이 끝날 때 */
  end?(b: Battle, ev: BattleEvent[], u: Unit): void;
  /** 일행이 모두 쓰러졌을 때. 다시 일으켜 싸움을 이으면 true */
  save?(b: Battle, ev: BattleEvent[], u: Unit): boolean;
}

/** 다음에 쓸 기술을 정한다 */
export function intend(u: Unit, skill: MobSkillId, target?: string, tell: Tell | null = null): void {
  u.plan = { kind: 'skill', skill, target };
  // 기술을 쓰는 동안에는 반격 자세를 잡지 못한다
  if (u.stance === 'counter') u.stance = 'normal';
  u.tell = tell;
}

/** 여느 턴에 할 일. 적힌 확률대로 기술을 쓰고, 남은 몫은 그냥 때린다 */
export function improvise(b: Battle, u: Unit, moves: Moves): void {
  let roll = next(b.rng);
  for (const [skill, p] of Object.entries(moves) as [MobSkillId, number][]) {
    if (roll < p) {
      intend(u, skill);
      return;
    }
    roll -= p;
  }
  u.plan = { kind: 'attack' };
}

/** 이번 턴에 이 기술을 쓰기로 했는지 */
export const casts = (u: Unit, skill: MobSkillId): boolean => u.plan?.kind === 'skill' && u.plan.skill === skill;

/** 이번 턴에 기를 모으고 다음 턴에 터뜨린다 */
export function brew(u: Unit, skill: MobSkillId, target: string | undefined, text: string): void {
  u.plan = { kind: 'charge', skill, target };
  u.stance = 'normal';
  u.tell = { text, tone: 'info', target };
}

/** 한 사람을 붙들거나 씨름하는 것이라 빗나가지 않는 기술인지 */
export function clings(u: Unit, skill: MobSkillId): boolean {
  const { rule } = MOBS[u.mob!];
  const grip = rule?.kind === 'swallow' ? rule.gulp : rule?.kind === 'web' ? rule.bind : rule?.kind === 'tie' ? rule.knot : undefined;
  return grip === skill || MOB_SKILLS[skill].duel === true;
}

/** 왕의 규칙이 한 사람을 기술로 직접 때린다. 먹물로 지웠거나, 앞사람을 때리다가 왕이 쓰러졌으면 다치지 않는다 */
export const smite = (b: Battle, ev: BattleEvent[], u: Unit, to: Unit, skill: MobSkillId, how: Partial<Hit> = {}): number =>
  u.hp <= 0 || blotted(ev, u, to, skill) ? 0 : hurt(b, ev, u, to, u.atk * powerOf(u, skill), { kind: 'skill', sure: clings(u, skill), ...how });

/** 모은 기를 한 사람에게 터뜨린다. braced는 수비하거나 무적이라 받아 냈는지, erased는 먹물로 지웠는지다. 겨눌 사람이 없으면 null */
export function pounce(b: Battle, ev: BattleEvent[], u: Unit, skill: MobSkillId, { want }: { want?: string }): { to: Unit; braced: boolean; erased: boolean; dealt: number; hit: Extract<BattleEvent, { t: 'mobskill' }> } | null {
  const to = foeTarget(b, u, 'any', want);
  if (!to) {
    lost(b, ev, u);
    return null;
  }
  unleash(b, ev, u);
  const braced = to.stance === 'guard' || has(to, 'vajra');
  const hit: Extract<BattleEvent, { t: 'mobskill' }> = { t: 'mobskill', uid: u.uid, skill, targets: [to.uid] };
  ev.push(hit);
  const erased = blotted(ev, u, to, skill);
  return { to, braced, erased, hit, dealt: erased ? 0 : smite(b, ev, u, to, skill) };
}

/** 지난번에 본 뒤로 왕을 새로 때린 사람들. 한 사람이 움직일 때마다 보므로, 이번에 움직인 사람의 일이 없으면 모두 되받아친 것이다. 늦게 떨어진 별처럼 나서서 친 것이 아닌 것은 뺀다 */
export function blows(b: Battle, u: Unit): Unit[] {
  const from = u.mem.heedAt === b.round ? (u.mem.heed ?? 0) : 0;
  Object.assign(u.mem, { heedAt: b.round, heed: b.landed.length });
  return [...new Set(b.landed.slice(from).filter((l) => l.to === u.uid && !l.bonus).map((l) => l.by))].map((uid) => unitOf(b, uid));
}

/** 왕의 규칙이 세는 것을 바꾸고 화면에 알린다 */
export function gauge(ev: BattleEvent[], u: Unit, now: number): void {
  const was = u.mem.gauge ?? 0;
  if (was === now) return;
  u.mem.gauge = now;
  ev.push({ t: 'gauge', uid: u.uid, now, up: now > was });
}

/** 몇 턴 동안 무너져 아무것도 하지 못한다. midway는 턴이 끝나기 전에 무너지는 것이라, 이번 턴을 덤으로 친다 */
export function slump(ev: BattleEvent[], u: Unit, form: number, turns: number, text: string, midway = false): void {
  Object.assign(u, { form, charging: null, plan: { kind: 'idle' }, tell: null });
  u.mem.down = turns + (midway ? 1 : 0);
  ev.push({ t: 'form', uid: u.uid, form }, { t: 'log', text, tone: 'gold' });
  setStatus(ev, u, 'broken', u.mem.down - 1);
}
/** 무너져 있는 턴에 할 일. 아무것도 하지 않는다 */
export function lieDown(u: Unit, text: string): void {
  Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text, tone: 'info' } });
}
/** 무너져 있던 턴을 하나 센다. 이번에 일어나면 true */
export function getsUp(ev: BattleEvent[], u: Unit, text: string): boolean {
  u.mem.down = (u.mem.down ?? 1) - 1;
  if (u.mem.down > 0) return false;
  u.form = 0;
  ev.push({ t: 'form', uid: u.uid, form: 0 }, { t: 'log', text, tone: 'bad' });
  return true;
}

/** 붙들고 있던 사람을 놓는다. verb는 '뱉었다'처럼 놓는 말이고, reels는 억지로 놓쳐 비틀거릴 때 덧붙이는 말이다 */
export function letGo(b: Battle, ev: BattleEvent[], u: Unit, grip: 'gulped' | 'pinned', verb: string, reels: string | null): void {
  const who = living(b, 'ally').find((x) => has(x, grip));
  if (who) clearStatus(b, ev, who, grip);
  u.form = 0;
  if (u.hp > 0) ev.push({ t: 'form', uid: u.uid, form: 0 });
  if (who) ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${josa(who.name, '을', '를')} ${verb}${reels ? `. ${reels}` : ''}`, tone: reels ? 'gold' : 'plain' });
  if (!reels) return;
  Object.assign(u, { plan: { kind: 'idle' }, tell: null });
  setStatus(ev, u, 'broken', 1);
}

/** 몇 번째 턴인지 세는 시계. 기절해 있는 동안에는 가지 않는다 */
export function tick(u: Unit): number {
  u.mem.clock = (u.mem.clock ?? 0) + 1;
  return u.mem.clock;
}
