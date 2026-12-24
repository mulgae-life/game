import { MOBS } from '../../data/mobs';
import { MOB_SKILLS } from '../../data/skills';
import { chance, weighted } from '../rng';
import type { Battle, BattleEvent, MobSkillId, Unit } from '../types';
import { hurt, mend } from './damage';
import { countered } from './heroes';
import { dragOut, has, living, reachable, setStatus, sting, unitOf } from './state';

// 적이 하려는 일을 정하고(예고) 실제로 움직인다

/** 턴마다 자라는 몹이 한 단계마다 세지는 비율 */
const GROWTH = 1.28;

/** 명령을 고르기 전에 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
export function planFoe(b: Battle, ev: BattleEvent[], u: Unit): void {
  const m = MOBS[u.mob!];
  if (m.still) {
    u.plan = { kind: 'idle' };
    return;
  }
  takeStance(b, u);
  if (m.grows) grow(ev, u, m.grows, b.round > 1);
  if (u.charging) {
    const { skill } = u.charging;
    const target = reaim(b, u, 'near');
    u.plan = { kind: 'skill', skill, target };
    u.stance = 'normal';
    u.tell = { text: MOB_SKILLS[skill].name, tone: 'warn', target };
    return;
  }
  if (m.coward && u.hp <= u.maxHp * m.coward && chance(b.rng, 0.55)) {
    u.plan = { kind: 'flee' };
    u.stance = 'first';
    u.tell = { text: '달아나려 한다', tone: 'info' };
    return;
  }
  if (m.twitch && chance(b.rng, m.twitch)) {
    // 깨진 몹은 두 번 움직이거나 멈춘다
    u.mem.twice = chance(b.rng, 0.55) ? 1 : 0;
    u.tell = u.mem.twice ? { text: '두 번 움직인다', tone: 'warn' } : { text: '멈췄다', tone: 'info' };
    u.plan = u.mem.twice ? { kind: 'attack' } : { kind: 'idle' };
    u.stance = 'normal';
    return;
  }
  u.mem.twice = 0;
  if (m.windup && chance(b.rng, m.windup.chance)) {
    const to = foeTarget(b, u, 'near');
    u.plan = { kind: 'charge', skill: m.windup.skill, target: to?.uid };
    u.stance = 'normal';
    u.tell = { text: '기를 모은다', tone: 'info', target: to?.uid };
    return;
  }
  u.plan = { kind: 'attack' };
  for (const [skill, p] of Object.entries(m.skills) as [MobSkillId, number][]) {
    if (!chance(b.rng, p) || idle(b, skill)) continue;
    u.plan = { kind: 'skill', skill };
    if (u.stance === 'counter') u.stance = 'normal';
    break;
  }
}

export function takeStance(b: Battle, u: Unit): void {
  u.stance = weighted(b.rng, MOBS[u.mob!].stances);
  // 뒤를 잡힌 적은 첫 턴에 되받아치지도 못한다
  if (b.ambush && b.round === 1 && u.stance === 'counter') u.stance = 'normal';
}

/** 쓸모없는 때에 쓰는 기술인지. 다친 동료가 없는데 고치려 들지 않게 한다 */
function idle(b: Battle, id: MobSkillId): boolean {
  const s = MOB_SKILLS[id];
  return s.heal !== undefined && s.reach === 'mates' && living(b, 'enemy').every((x) => x.hp > x.maxHp * 0.8);
}

function grow(ev: BattleEvent[], u: Unit, most: number, now: boolean): void {
  if (!now || u.form >= most || has(u, 'stun') || has(u, 'frost')) return;
  u.form += 1;
  u.atk = Math.round(u.atk * GROWTH);
  ev.push({ t: 'form', uid: u.uid, form: u.form }, { t: 'log', text: `${u.name}, 올려다볼수록 커진다`, tone: 'bad' });
}

/** 노릴 사람을 고른다. 호령한 전사가 있으면 그쪽으로 쏠리고, 약해진 쪽을 조금 더 노린다 */
export function foeTarget(b: Battle, u: Unit, reach: 'near' | 'any', want?: string): Unit | null {
  const loud = reachable(b, u, 'any').find((x) => has(x, 'taunt'));
  if (loud) return loud;
  const pool = reachable(b, u, reach);
  const wanted = pool.find((x) => x.uid === want);
  if (wanted) return wanted;
  if (pool.length === 0) return null;
  const table: Record<string, number> = {};
  for (const x of pool) table[x.uid] = 1 + (x.hp < x.maxHp * 0.35 ? 0.6 : 0) + (x.cls === 'warrior' ? 0.4 : 0);
  return unitOf(b, weighted(b.rng, table));
}

/** 기를 모으는 사이에 노리던 사람이 쓰러지거나 숨었으면 다시 고른다. 예고한 사람과 맞는 사람이 어긋나지 않게 한다 */
export function reaim(b: Battle, u: Unit, reach: 'near' | 'any'): string | undefined {
  if (!u.charging) throw new Error(`기를 모으고 있지 않습니다: ${u.name}`);
  u.charging.target = foeTarget(b, u, reach, u.charging.target)?.uid;
  return u.charging.target;
}

/** 노릴 사람을 찾지 못했다. 모으던 기도 함께 풀린다 */
export function lost(ev: BattleEvent[], u: Unit): void {
  if (u.charging) {
    u.charging = null;
    ev.push({ t: 'interrupt', uid: u.uid });
  }
  ev.push({ t: 'log', text: `${u.name}, 아무도 보이지 않아 두리번거린다`, tone: 'plain' });
}

/** 가까이 다가가 때린다 */
export function strike(b: Battle, ev: BattleEvent[], u: Unit, rate = 1, want?: string): void {
  const to = foeTarget(b, u, 'near', want);
  if (!to) return lost(ev, u);
  ev.push({ t: 'melee', uid: u.uid, target: to.uid });
  hurt(b, ev, u, to, u.atk * rate, { kind: 'hit' });
  countered(b, ev, u, to);
}

/** 기를 모으기 시작한다 */
export function windUp(ev: BattleEvent[], u: Unit, skill: MobSkillId, text: string, target?: string): void {
  u.charging = { skill, target };
  ev.push({ t: 'charge', uid: u.uid, skill, target }, { t: 'log', text, tone: 'bad' });
}

export function foeAct(b: Battle, ev: BattleEvent[], u: Unit): void {
  const plan = u.plan ?? { kind: 'attack' as const };
  if (plan.kind === 'idle' || (plan.kind === 'attack' && u.stance === 'counter')) return;
  ev.push({ t: 'act', uid: u.uid });
  switch (plan.kind) {
    case 'flee':
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${u.name}, 꽁무니를 뺐다`, tone: 'plain' });
      return;
    case 'charge':
      windUp(ev, u, plan.skill, `${u.name}, 크게 움츠린다. 다음 턴이 위험하다!`, plan.target);
      return;
    case 'attack':
      strike(b, ev, u);
      if (u.mem.twice && u.hp > 0 && living(b, 'ally').length > 0) strike(b, ev, u, 0.8);
      return;
    case 'skill':
      foeSkill(b, ev, u, plan.skill, plan.target);
  }
}

/** 기술의 대상. 노릴 사람이 없으면 빈 목록 */
export function skillAim(b: Battle, u: Unit, id: MobSkillId, want?: string): Unit[] {
  const s = MOB_SKILLS[id];
  switch (s.reach) {
    case 'self':
      return [u];
    case 'mates':
      return living(b, u.side);
    case 'all':
      return living(b, 'ally').filter((x) => !has(x, 'under'));
    case 'front': {
      const front = living(b, 'ally').filter((x) => x.row === 0);
      return front.length > 0 ? front : living(b, 'ally');
    }
    default: {
      const to = foeTarget(b, u, s.reach, want);
      return to ? [to] : [];
    }
  }
}

export function foeSkill(b: Battle, ev: BattleEvent[], u: Unit, id: MobSkillId, want?: string): void {
  const s = MOB_SKILLS[id];
  const targets = skillAim(b, u, id, want);
  if (targets.length === 0) return lost(ev, u);
  u.charging = null;
  ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid) });
  for (const to of targets) {
    if (s.heal) mend(ev, to, to.maxHp * s.heal);
    if (s.power === 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      continue;
    }
    const dealt = hurt(b, ev, u, to, u.atk * s.power, { kind: 'skill' });
    if (dealt === 0) continue;
    if (s.drain) mend(ev, u, dealt * s.drain, to);
    if (to.hp > 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      if (id === 'drag') dragOut(b, ev, to, 2);
    }
    if (s.reach === 'near') countered(b, ev, u, to);
  }
}

/** 맞은 사람에게 상태를 건다 */
function afflict(b: Battle, ev: BattleEvent[], u: Unit, to: Unit, id: MobSkillId): void {
  const g = MOB_SKILLS[id].gives!;
  const friendly = to.side === u.side;
  const proof = has(to, 'vajra') || (g.status === 'charm' && to.charm === 'foxbead');
  // 수비 자세는 나쁜 것도 절반은 막는다
  const p = friendly ? g.chance : g.chance * (to.stance === 'guard' && g.chance < 1 ? 0.5 : 1);
  if (proof || !chance(b.rng, p)) {
    if (MOB_SKILLS[id].power === 0 && !friendly) ev.push({ t: 'miss', uid: to.uid });
    return;
  }
  if (g.status === 'burn') sting(ev, to, 'burn', g.turns, u.atk * 0.28);
  else if (g.status === 'poison') sting(ev, to, 'poison', g.turns, to.maxHp * 0.06);
  // 묶인 사람을 또 묶어 아무것도 못 하게 하지 않는다
  else if (g.status === 'stun') {
    if (has(to, 'steady')) return;
    setStatus(ev, to, 'stun', g.turns);
    to.status.steady = g.turns + 3;
  } else setStatus(ev, to, g.status, g.turns);
}
