import { isBoss } from '../../data/mobs';
import { SKILLS } from '../../data/skills';
import type { Battle, ComboId, Order, SkillId, Unit } from '../types';
import { kindling, plainDamage } from './damage';
import { BAD, fallen, has, living, reachable, unitOf } from './state';

// 아군 기술의 값, 대상, 위력. 명령 화면의 예상치도 여기서 나온다

export const COUNTER_POWER = 1.25;

export const masteryLv = (u: Unit, id: SkillId): number => u.mastery[id]?.lv ?? 1;
export const thrift = (lv: number): number => 1 - 0.1 * (lv - 1);
export const masteryBoost = (lv: number): number => 1 + 0.12 * (lv - 1);
export const mpCost = (u: Unit, id: SkillId): number => Math.round(SKILLS[id].mp * (SKILLS[id].allMp ? 1 : thrift(masteryLv(u, id))));

/** 주문의 힘. 공격과 마력을 함께 본다 */
export const spell = (u: Unit): number => u.atk + u.maxMp * 0.15;

const immune = (f: Unit): boolean => isBoss(f.mob) || f.mob === 'orb';

export function skillTargets(b: Battle, u: Unit, id: SkillId): Unit[] {
  const s = SKILLS[id];
  switch (s.target) {
    case 'self':
      return [u];
    case 'ally':
    case 'allies':
      return living(b, u.side);
    case 'fallen':
      return fallen(b, u.side);
    case 'foes':
      return reachable(b, u, 'any');
    case 'enemy': {
      const foes = reachable(b, u, s.reach);
      return id === 'drain' ? foes.filter((f) => !immune(f) && f.hp <= f.maxHp * 0.4) : foes;
    }
  }
}

/** 지금 못 쓰는 이유. 쓸 수 있으면 null */
export function blockedBy(b: Battle, u: Unit, id: SkillId): string | null {
  const s = SKILLS[id];
  if (!u.cls || s.cls !== u.cls || s.learn > u.level) return '아직 배우지 않았다';
  if (!u.slots.includes(id)) return '끼우지 않은 기술이다';
  const wait = u.cooldown[id] ?? 0;
  if (wait > 0) return `${wait}턴 뒤에`;
  if (u.mp < mpCost(u, id)) return '마력 부족';
  if (s.hpCost && u.hp < 20) return '체력 부족';
  if (id === 'mana' && u.mp >= u.maxMp * 0.95) return '마력이 가득하다';
  if (skillTargets(b, u, id).length > 0) return null;
  if (s.target === 'fallen') return '쓰러진 동료가 없다';
  if (id !== 'drain') return '닿는 적이 없다';
  return living(b, 'enemy').every(immune) ? '주인에게는 안 통한다' : '약해진 적이 없다';
}

export interface Power {
  base: number;
  /** 방어도를 무시하는지 */
  raw: boolean;
  fire?: boolean;
  crit?: boolean;
}

/** 대상 하나에게 주는 힘. 바로 피해를 주지 않는 기술은 null */
export function skillPower(u: Unit, id: SkillId, hp: number, mp: number): Power | null {
  switch (id) {
    case 'taegeuk':
      return { base: hp, raw: true };
    case 'pierce':
      return { base: hp * 0.85, raw: true };
    case 'last':
      return { base: hp * 2, raw: true };
    case 'quake':
      return { base: u.atk * 1.9, raw: false };
    case 'skysplit':
      return { base: u.maxHp * 0.7 + u.atk * 2.5, raw: true };
    case 'dance':
      return { base: hp + mp, raw: true };
    case 'backstab':
      return { base: u.atk * 2 * (has(u, 'hide') ? 3 : 1), raw: false };
    case 'vital':
      return { base: u.atk * 2.4 * (has(u, 'hide') ? 1.6 : 1), raw: true, crit: true };
    case 'fire':
      return { base: spell(u) * 1.5, raw: true, fire: true };
    case 'hell':
      return { base: mp * 1.5, raw: true, fire: true };
    case 'thunder':
      return { base: spell(u) * 1.4, raw: true };
    case 'frost':
      return { base: spell(u) * 1.7, raw: true };
    case 'judge':
      return { base: spell(u) * 3.6, raw: true };
    default:
      return null;
  }
}

/** 화상과 독이 턴마다 주는 피해 */
export const emberTick = (u: Unit): number => spell(u) * 0.9;
export const poisonTick = (u: Unit): number => u.atk * 0.6;
export const meteorPower = (u: Unit): number => spell(u) * 4;

interface ComboBlow {
  /** 두 사람의 힘을 더한 것에 곱하는 배율. 주인 하나를 칠 때 두 사람이 따로 큰 기술을 쓴 합과 비슷하게 맞춘다 */
  rate: number;
  times?: number;
  pure?: boolean;
  fire?: boolean;
  /** 적이 적을수록 한 몸에 몰린다 */
  gather?: boolean;
}
/** 적을 때리는 합격기 */
export const COMBO_BLOWS: Partial<Record<ComboId, ComboBlow>> = {
  cross: { rate: 9, pure: true },
  flamesword: { rate: 2.8, fire: true, gather: true },
  firedance: { rate: 0.95, times: 8, fire: true },
  stormcall: { rate: 2.1, gather: true },
};
/** 적이 foes명일 때 하나에게 들어가는 배율. 하나뿐이면 두 배가 된다 */
export const comboRate = (blow: ComboBlow, foes: number): number => blow.rate * (blow.gather ? 1 + 1 / foes : 1);
/** 직업이 달라도 힘이 비슷해지도록 술사는 주문의 힘으로 셈한다 */
const mightOf = (u: Unit): number => (u.cls === 'mage' || u.cls === 'taoist' ? spell(u) : u.atk);
export const comboForce = (u: Unit, mate: Unit): number => mightOf(u) + mightOf(mate);

export const healPower = (u: Unit, id: 'heal' | 'healall'): number => (id === 'heal' ? 70 + u.level * 14 : 45 + u.level * 9) * (u.arts.includes('warmth') ? 1.2 : 1);

/** 명령을 고르는 화면에 보여 줄 예상치. 피해나 회복이 없는 명령은 null */
export function forecast(b: Battle, u: Unit, o: Order): number | null {
  // 겁먹은 사람은 고른 자세를 잡지 못한다
  const me = { ...u, stance: has(u, 'fear') ? 'normal' : o.stance };
  const { cmd } = o;
  // 얼굴 없는 적의 자세는 알 수 없으므로 보통으로 친다
  const seen = (uid: string): Unit => {
    const t = unitOf(b, uid);
    return t.mob === 'egg' ? { ...t, stance: 'normal' } : t;
  };
  if (cmd.kind === 'attack') {
    const to = seen(cmd.target);
    if (me.stance === 'counter') return Math.round(plainDamage(me, to, u.atk * COUNTER_POWER, { kind: 'hit' }));
    const first = plainDamage(me, to, u.atk * (has(u, 'hide') ? 3 : 1), { kind: 'hit' });
    const second = has(u, 'double') ? plainDamage(me, to, u.atk, { kind: 'hit' }) : 0;
    const shade = has(u, 'echo') ? plainDamage(me, to, u.atk * 0.5, { kind: 'hit' }) : 0;
    return Math.round(first + second + shade);
  }
  if (cmd.kind === 'combo') {
    const blow = COMBO_BLOWS[cmd.combo];
    if (!blow || !cmd.target) return null;
    const foes = reachable(b, u, 'any').length;
    // 여러 번 터지는 것은 적들에게 흩어지므로 한 명 몫만 셈한다
    const rate = comboRate(blow, foes) * ((blow.times ?? foes) / foes);
    return Math.round(plainDamage(me, seen(cmd.target), comboForce(u, unitOf(b, cmd.mate)) * rate, { kind: 'skill', raw: true, pure: blow.pure, fire: blow.fire }));
  }
  if (cmd.kind !== 'skill') return null;
  const boost = masteryBoost(masteryLv(u, cmd.skill));
  if (cmd.skill === 'heal' || cmd.skill === 'healall') return Math.round(healPower(u, cmd.skill) * boost);
  if (!cmd.target) return null;
  const to = seen(cmd.target);
  if (cmd.skill === 'ember') return Math.round(emberTick(u) * boost * 4 * kindling(to));
  // 별은 다음 턴에 떨어지므로 서로의 지금 자세와 상관없다
  if (cmd.skill === 'meteor') return Math.round(plainDamage({ ...me, stance: 'normal' }, { ...to, stance: 'normal' }, meteorPower(u) * boost, { kind: 'skill', raw: true, fire: true }));
  const p = skillPower(u, cmd.skill, u.hp, u.mp);
  if (!p) return null;
  const once = plainDamage(me, to, p.base * boost, { kind: 'skill', raw: p.raw, fire: p.fire }) * (p.crit ? (u.arts.includes('keeneye') ? 2 : 1.5) : 1);
  return Math.round(once * (has(u, 'echo') ? 1.5 : 1));
}

/** 씻어 낼 것이 있는지 */
export const tainted = (u: Unit): boolean => BAD.some((s) => has(u, s)) || (u.mem.named ?? 0) > 0;
