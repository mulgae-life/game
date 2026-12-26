import { CLASSES } from '../../data/classes';
import { MOBS } from '../../data/mobs';
import { MOB_SKILLS } from '../../data/skills';
import { TRAITS, type Trait } from '../../data/traits';
import { jeon, josa } from '../korean';
import { chance, int, weighted } from '../rng';
import type { Battle, BattleEvent, MobId, MobSkillId, StanceId, Tell, TraitId, Unit } from '../types';
import { hurt, mend, winded } from './damage';
import { countered } from './heroes';
import { become, caught, clearStatus, dragOut, has, held, living, poised, quarry, ratio, reachable, setStatus, sting, traitOf, unitOf, weakest } from './state';

// 적이 하려는 일을 정하고(예고) 실제로 움직인다

/** 그냥 때리려 할 때 성질마다 머리 위에 띄우는 말 */
const OMENS: Partial<Record<TraitId, Tell>> = {
  blind: { text: '더듬거린다', tone: 'info' },
  flurry: { text: '여러 번 찬다', tone: 'info' },
  hunter: { text: '사냥한다', tone: 'warn' },
  leap: { text: '뒷줄을 노린다', tone: 'info' },
  pierce: { text: '막아도 뚫는다', tone: 'info' },
};
/** 그냥 때리려 할 때 머리 위에 띄우는 말. 날쌘 적은 숨이 찼는지를, 달아날 적은 남은 턴을 알린다 */
function omenOf(b: Battle, u: Unit): Tell | undefined {
  const trait = traitOf(u);
  if (trait?.id === 'nimble') return winded(b, u) ? { text: '숨이 차다', tone: 'info' } : { text: '몸이 가볍다', tone: 'info' };
  if (trait?.id === 'runner') return { text: `${(u.mem.left ?? 0) + 1}턴 뒤 달아난다`, tone: 'warn' };
  return trait && OMENS[trait.id];
}

/** 명령을 고르기 전에 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
export function planFoe(b: Battle, ev: BattleEvent[], u: Unit): void {
  const m = MOBS[u.mob!];
  const { trait } = m;
  if (trait?.id === 'hatch') {
    stir(u);
    return;
  }
  if (trait?.id === 'bloom') {
    swell(u, trait);
    return;
  }
  if (m.still) {
    u.plan = { kind: 'idle' };
    return;
  }
  takeStance(b, u);
  if (trait?.id === 'burrow' && lurk(b, u, trait)) return;
  if (trait?.id === 'thief') {
    prowl(b, u, trait);
    return;
  }
  if (trait?.id === 'runner' && bolt(u)) return;
  if (trait?.id === 'grow') grow(ev, u, trait, b.round > 1);
  if (u.mem.mimic) {
    u.plan = { kind: 'attack' };
    u.tell = { text: '흉내를 낸다', tone: 'warn' };
    return;
  }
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
    u.stance = poised(u) ? 'first' : 'normal';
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
  // 다친 사람을 쫓는 적은 누구를 물지 미리 알린다
  const target = trait?.id === 'hunter' ? foeTarget(b, u, 'near')?.uid : undefined;
  const omen = omenOf(b, u);
  u.plan = { kind: 'attack', target };
  if (omen) u.tell = { ...omen, target };
  for (const [skill, p] of Object.entries(m.skills) as [MobSkillId, number][]) {
    if (!chance(b.rng, p) || idle(b, skill)) continue;
    // 뒷줄까지 닿는 기술이면 뒷줄에서도 다친 사람을 찾는다
    const prey = target && MOB_SKILLS[skill].reach === 'any' ? foeTarget(b, u, 'any')?.uid : target;
    u.plan = { kind: 'skill', skill, target: prey };
    u.tell = prey && omen ? { ...omen, target: prey } : null;
    if (u.stance === 'counter') u.stance = 'normal';
    break;
  }
}

/** 바로 앞 턴에 맞은 것만 흉내 낸다. 굳거나 홀려 한 턴을 넘기면 잊는다 */
export function recall(u: Unit): void {
  if (traitOf(u)?.id !== 'parrot') return;
  u.mem.mimic = u.mem.heard ?? 0;
  delete u.mem.heard;
}

/** 꽃봉오리는 가만히 부풀다가 때가 되면 핀다. 얼면 멎는다 */
function swell(u: Unit, { skill }: Extract<Trait, { id: 'bloom' }>): void {
  const { left = 1 } = u.mem;
  u.stance = 'normal';
  if (has(u, 'frost')) Object.assign(u, { plan: { kind: 'idle' }, tell: { text: '얼어서 피지 못한다', tone: 'info' } });
  else {
    const ripe = left <= 1;
    u.plan = ripe ? { kind: 'skill', skill } : { kind: 'idle' };
    u.tell = ripe ? { text: '곧 핀다', tone: 'warn' } : { text: `${left - 1}턴 뒤 핀다`, tone: 'info' };
    u.mem.left = left - 1;
  }
}

/** 때가 되면 달아난다. 달아날 턴이면 true */
function bolt(u: Unit): boolean {
  const { left = 0 } = u.mem;
  u.mem.left = left - 1;
  if (left > 0) return false;
  u.stance = 'normal';
  u.plan = { kind: 'flee' };
  u.tell = { text: '달아나려 한다', tone: 'warn' };
  return true;
}

/** 깨어날 때까지 남은 턴을 알린다. 그동안에는 약하게 때리거나 가만히 있는다 */
function stir(u: Unit): void {
  const left = u.mem.hatch ?? 1;
  u.stance = 'normal';
  u.plan = { kind: MOBS[u.mob!].still ? 'idle' : 'attack' };
  u.tell = left > 1 ? { text: `${left}턴 뒤 깨어난다`, tone: 'info' } : { text: '곧 깨어난다', tone: 'warn' };
}

/** 턴이 끝날 때 깨어날 날이 하루 가까워진다. 굳거나 얼면 멎는다. 깨어났으면 true */
export function ripen(b: Battle, ev: BattleEvent[], u: Unit): boolean {
  const trait = traitOf(u);
  if (trait?.id !== 'hatch' || has(u, 'stun') || has(u, 'frost')) return false;
  u.mem.hatch = (u.mem.hatch ?? 1) - 1;
  if (u.mem.hatch > 0) return false;
  become(b, ev, u, trait.into);
  return true;
}

/** 뻗었던 형제가 다시 일어난다 */
export function arise(ev: BattleEvent[], u: Unit): void {
  if (!u.mem.laid || has(u, 'sprawled')) return;
  delete u.mem.laid;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 벌떡 일어났다!`, tone: 'bad' });
  mend(ev, u, u.maxHp * TRAITS.kin.by - u.hp, { by: u.uid });
}

/** 한 번 때리고, 땅속에 숨고, 솟구치기를 되풀이한다. 숨거나 솟구칠 차례면 true */
function lurk(b: Battle, u: Unit, { strike: skill }: Extract<Trait, { id: 'burrow' }>): boolean {
  const under = has(u, 'under');
  if (!under) u.mem.clock = (u.mem.clock ?? 0) + 1;
  if (!under && u.mem.clock! % 2 !== 0) return false;
  u.stance = 'normal';
  const target = under ? foeTarget(b, u, 'near')?.uid : undefined;
  u.plan = { kind: 'skill', skill: under ? skill : 'burrow', target };
  u.tell = under ? { text: '땅이 들썩인다', tone: 'warn', target } : { text: '땅속으로 숨는다', tone: 'info' };
  return true;
}

/** 돈을 훔치고, 훔쳤으면 달아난다 */
function prowl(b: Battle, u: Unit, { snatch: skill }: Extract<Trait, { id: 'thief' }>): void {
  if (u.mem.loot) {
    u.stance = 'normal';
    u.plan = { kind: 'flee' };
    u.tell = { text: '훔친 돈을 들고 달아난다', tone: 'warn' };
    return;
  }
  if (u.stance === 'counter') u.stance = 'normal';
  const target = foeTarget(b, u, 'any')?.uid;
  u.plan = { kind: 'skill', skill, target };
  u.tell = { text: '주머니를 노린다', tone: 'info', target };
}

/** 한 번에 훔치는 돈. 레벨에 곱한다 */
const LOOT: [number, number] = [2, 4];
/** 훔친 만큼 전리품에서 빠진다. 달아나기 전에 잡으면 돌려받는다 */
function steal(b: Battle, ev: BattleEvent[], u: Unit, to: Unit): void {
  if (b.yard || u.mem.loot) return;
  u.mem.loot = u.level * int(b.rng, ...LOOT);
  b.coins -= u.mem.loot;
  ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} ${to.name}의 돈 ${jeon(u.mem.loot)}을 훔쳤다`, tone: 'bad' });
}

export function takeStance(b: Battle, u: Unit): void {
  u.stance = poised(u) ? weighted(b.rng, MOBS[u.mob!].stances) : 'normal';
  // 뒤를 잡힌 적은 되받아치지도 못한다
  if (caught(b) && u.stance === 'counter') u.stance = 'normal';
}

/** 자세마다 실제로 잡는 몫. planFoe가 보통으로 되돌리는 때까지 셈한다. 제 규칙대로 움직이는 주인은 어림이다 */
export function habitsOf(id: MobId): Partial<Record<StanceId, number>> {
  const { stances, skills, twitch = 0, windup, trait } = MOBS[id];
  if (trait?.id === 'hatch' || trait?.id === 'bloom') return { normal: 1 };
  const winds = (1 - twitch) * (windup?.chance ?? 0);
  // 기를 모으면 모으는 턴과 터뜨리는 턴이 모두 보통 자세다
  // 땅속에 숨는 적은 세 턴에 한 번만, 달아나는 적은 마지막 턴을 빼고 자세를 고른다
  const poses = trait?.id === 'burrow' ? 1 / 3 : trait?.id === 'runner' ? trait.turns / (trait.turns + 1) : 1;
  const free = ((1 - twitch - winds) / (1 + winds)) * poses;
  const plain = trait?.id === 'thief' ? 0 : Object.values(skills).reduce((n, p) => n * (1 - p), 1);
  const total = Object.values(stances).reduce((n, w) => n + w, 0);
  const out: Partial<Record<StanceId, number>> = {};
  const add = (s: StanceId, n: number): void => void (out[s] = (out[s] ?? 0) + n);
  add('normal', 1 - free);
  for (const [s, w] of Object.entries(stances) as [StanceId, number][]) {
    const held = s === 'counter' ? plain : 1;
    add(s, (free * held * w) / total);
    add('normal', (free * (1 - held) * w) / total);
  }
  return out;
}

/** 쓸모없는 때에 쓰는 기술인지. 다친 동료가 없는데 고치려 들지 않게 한다 */
function idle(b: Battle, id: MobSkillId): boolean {
  const s = MOB_SKILLS[id];
  return s.heal !== undefined && s.reach === 'mates' && living(b, 'enemy').every((x) => x.hp > x.maxHp * 0.8);
}

function grow(ev: BattleEvent[], u: Unit, { steps, how }: Extract<Trait, { id: 'grow' }>, now: boolean): void {
  if (!now || u.form >= steps || has(u, 'stun') || has(u, 'frost')) return;
  u.form += 1;
  u.atk = Math.round(u.atk * (1 + TRAITS.grow.by));
  ev.push({ t: 'form', uid: u.uid, form: u.form }, { t: 'log', text: `${u.name}, ${how}`, tone: 'bad' });
}

/** 호령한 사람이 있으면 그쪽으로 쏠린다. 없으면 표적이 된 사람이다 */
export function drawn(b: Battle, u: Unit): Unit | undefined {
  const open = reachable(b, u, 'any');
  return open.find((x) => has(x, 'taunt')) ?? open.find((x) => has(x, 'marked'));
}

/** 노릴 사람을 고른다. 눈길을 끄는 사람이 먼저고, 약해진 쪽을 조금 더 노린다 */
export function foeTarget(b: Battle, u: Unit, reach: 'near' | 'any', want?: string): Unit | null {
  const loud = drawn(b, u);
  if (loud) return loud;
  const pool = quarry(b, u, reach);
  const wanted = pool.find((x) => x.uid === want);
  if (wanted) return wanted;
  if (pool.length === 0) return null;
  const low = weakest(pool)!;
  if (traitOf(u)?.id === 'hunter' && ratio(low) < 1) return low;
  const table: Record<string, number> = {};
  for (const x of pool) table[x.uid] = 1 + (x.hp < x.maxHp * 0.35 ? 0.6 : 0) + ((x.cls && CLASSES[x.cls].draw) ?? 0);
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

/** 기본 공격 한 번에 이어 때리는 힘. 맨 앞이 첫 대다. 여러 발로 차는 몹, 맞은 것을 흉내 내는 몹, 두 번 움직이는 깨진 몹이 있다 */
export function volley(u: Unit): [number, ...number[]] {
  const { by, hits } = TRAITS.flurry;
  if (traitOf(u)?.id === 'flurry') return [by, ...Array.from({ length: hits - 1 }, () => by)];
  if (u.mem.mimic) return [Math.min(TRAITS.parrot.most, 1 + (u.mem.mimic * TRAITS.parrot.by) / u.atk)];
  return u.mem.twice ? [1, 0.8] : [1];
}

/** 뒤이어 더 때린다. 때릴 사람이 없으면 그친다 */
export function again(b: Battle, ev: BattleEvent[], u: Unit, rates: readonly number[]): void {
  for (const rate of rates) if (u.hp > 0 && living(b, 'ally').length > 0 && quarry(b, u, 'near').length > 0) strike(b, ev, u, rate);
}

/** 곁에 있어야 하는 몹이 사라져 쓰지 못하게 된 기술을 거둔다 */
export function foil(u: Unit, gone: MobId): void {
  if (u.plan?.kind !== 'skill' || MOB_SKILLS[u.plan.skill].needs !== gone) return;
  u.plan = { kind: 'attack' };
  u.tell = null;
}

/** 기를 모으기 시작한다 */
export function windUp(ev: BattleEvent[], u: Unit, skill: MobSkillId, text: string, target?: string): void {
  u.charging = { skill, target };
  ev.push({ t: 'charge', uid: u.uid, skill, target }, { t: 'log', text, tone: 'bad' });
}

/** 모은 기를 터뜨린다. 끊기지 않으려고 부리던 오기도 여기서 풀린다 */
export function unleash(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!u.charging) return;
  u.charging = null;
  clearStatus(b, ev, u, 'grit');
}

export function foeAct(b: Battle, ev: BattleEvent[], u: Unit): void {
  const plan = u.plan ?? { kind: 'attack' as const };
  if (plan.kind === 'idle' || (plan.kind === 'attack' && u.stance === 'counter')) return;
  const blooms = traitOf(u)?.id === 'bloom';
  if (blooms && has(u, 'frost')) {
    // 피려던 턴에 얼면 녹을 때까지 멎는다
    u.mem.left = 1;
    return;
  }
  ev.push({ t: 'act', uid: u.uid });
  clearStatus(b, ev, u, 'under');
  switch (plan.kind) {
    case 'flee':
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${u.name}, 꽁무니를 뺐다`, tone: 'plain' });
      return;
    case 'charge':
      windUp(ev, u, plan.skill, `${u.name}, 크게 움츠린다. 다음 턴이 위험하다!`, plan.target);
      return;
    case 'attack': {
      const [first, ...rest] = volley(u);
      strike(b, ev, u, first, plan.target);
      again(b, ev, u, rest);
      return;
    }
    case 'skill':
      foeSkill(b, ev, u, plan.skill, plan.target);
      if (blooms && u.hp > 0) wither(ev, u);
  }
}

/** 할 일을 다 하고 진다. 쓰러뜨린 것이 아니라 얻을 것이 없다 */
export function wither(ev: BattleEvent[], u: Unit): void {
  u.gone = true;
  ev.push({ t: 'leave', uid: u.uid, fades: true });
}

/** 여럿을 덮치는 기술이 닿는 사람들. 숨은 사람도 맞는다 */
const exposed = (b: Battle): Unit[] => living(b, 'ally').filter((x) => !held(x));

/** 기술의 대상. 노릴 사람이 없으면 빈 목록 */
export function skillAim(b: Battle, u: Unit, id: MobSkillId, want?: string): Unit[] {
  const s = MOB_SKILLS[id];
  switch (s.reach) {
    case 'self':
      return [u];
    case 'mates':
      return living(b, u.side);
    case 'all':
      return exposed(b);
    case 'front': {
      const front = exposed(b).filter((x) => x.row === 0);
      return front.length > 0 ? front : exposed(b);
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
  unleash(b, ev, u);
  ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid) });
  if (s.buries) {
    setStatus(ev, u, 'under', 1);
    ev.push({ t: 'log', text: `${josa(u.name, '이', '가')} 땅속으로 숨었다. 곧 솟구친다!`, tone: 'bad' });
  }
  for (const to of targets) {
    if (s.heal) mend(ev, to, to.maxHp * s.heal);
    if (s.power === 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      continue;
    }
    const dealt = hurt(b, ev, u, to, u.atk * s.power, { kind: 'skill', near: s.reach === 'near' });
    if (dealt === 0) continue;
    if (s.drain) mend(ev, u, dealt * s.drain, { from: to.uid });
    // 되돌려 받은 피해로 먼저 쓰러졌으면 훔치지 못한다
    if (s.steals && u.hp > 0) steal(b, ev, u, to);
    if (to.hp > 0) {
      if (s.gives) afflict(b, ev, u, to, id);
      if (s.pulls) dragOut(b, ev, to, s.pulls);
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
