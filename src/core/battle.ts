import { HEAL_THANKS, HURT_LINES } from '../data/lines';
import { LOOP_UP, MOBS } from '../data/mobs';
import { MASTERY_NAMES, MOB_SKILLS, SKILLS, STANCES } from '../data/skills';
import { chance, int, next, pick, weighted, type Rng } from './rng';
import { derive, heroUnit, knownSkills } from './party';
import type { Bag, Battle, BattleEvent, BattleResult, Command, FloorId, Hero, MobId, MobSkillId, Order, SkillId, StatusId, Unit } from './types';

export const MEAT_HEAL = 0.4;
export const WINE_GAIN = 0.5;
const REST_GAIN = 0.16;
const COUNTER_POWER = 1.25;
const MAX_FOES = 5;
const EXP_PER_LEVEL = 100;

// ───────── 조회 ─────────

export const living = (b: Battle, side: Unit['side']): Unit[] => b.units.filter((u) => u.side === side && u.hp > 0 && !u.gone);

export function unitOf(b: Battle, uid: string): Unit {
  const u = b.units.find((x) => x.uid === uid);
  if (!u) throw new Error(`전투에 없는 대상입니다: ${uid}`);
  return u;
}

export const has = (u: Unit, s: StatusId): boolean => (u.status[s] ?? 0) > 0;
export const canAct = (u: Unit): boolean => u.hp > 0 && !u.gone && !has(u, 'stun');

/** 앞줄이 살아 있으면 근접 공격은 뒷줄에 닿지 않는다 */
export function reachable(b: Battle, from: Unit, reach: 'near' | 'any'): Unit[] {
  const foes = living(b, from.side === 'ally' ? 'enemy' : 'ally').filter((u) => !has(u, 'hide'));
  if (reach === 'any') return foes;
  const front = foes.filter((u) => u.row === 0);
  return front.length > 0 ? front : foes;
}

const masteryLv = (u: Unit, id: SkillId): number => u.mastery[id]?.lv ?? 1;
const thrift = (lv: number): number => 1 - 0.1 * (lv - 1);
export const mpCost = (u: Unit, id: SkillId): number => Math.round(SKILLS[id].mp * (SKILLS[id].allMp ? 1 : thrift(masteryLv(u, id))));

/** 지금 못 쓰는 이유. 쓸 수 있으면 null */
export function blockedBy(b: Battle, u: Unit, id: SkillId): string | null {
  const s = SKILLS[id];
  if (!u.cls || s.cls !== u.cls || s.learn > u.level) return '아직 배우지 않았다';
  const wait = u.cooldown[id] ?? 0;
  if (wait > 0) return `${wait}턴 뒤에`;
  if (u.mp < mpCost(u, id)) return '마력 부족';
  if (s.hpCost && u.hp < 20) return '체력 부족';
  if (s.target === 'enemy' && skillTargets(b, u, id).length === 0) {
    if (id !== 'drain') return '닿는 적이 없다';
    return living(b, 'enemy').every((f) => f.mob === 'gumiho') ? '구미호에게는 안 통한다' : '약해진 적이 없다';
  }
  if (id === 'mana' && u.mp >= u.maxMp * 0.95) return '마력이 가득하다';
  return null;
}

export function skillTargets(b: Battle, u: Unit, id: SkillId): Unit[] {
  const s = SKILLS[id];
  if (s.target === 'self') return [u];
  if (s.target === 'ally' || s.target === 'allies') return living(b, u.side);
  const foes = reachable(b, u, s.reach);
  return id === 'drain' ? foes.filter((f) => f.mob !== 'gumiho' && f.hp <= f.maxHp * 0.4) : foes;
}

// ───────── 시작 ─────────

function mobUnit(b: Battle, mob: MobId, row: 0 | 1, lane: number): Unit {
  const m = MOBS[mob];
  const up = LOOP_UP[mob === 'gumiho' ? 'boss' : 'mob'];
  const grown = (base: number, rate: number, more = 0): number => Math.round(base * (1 + rate * b.loop) + more * b.loop);
  const hp = grown(m.hp, up.hp, up.moreHp);
  return {
    uid: `e${b.nextUid++}`, side: 'enemy', name: m.name, mob, form: 0, level: m.level + b.loop * 6, exp: 0,
    hp, maxHp: hp, mp: 0, maxMp: 0, atk: grown(m.atk, up.atk, up.moreAtk), def: grown(m.def, up.atk), spd: m.spd,
    crit: 5, leech: 0, power: 0, evade: m.evade ?? 0.03, row, lane, stance: 'normal', status: {}, cooldown: {}, mastery: {},
    counters: 0, plan: null, charging: null, gone: false,
  };
}

/** 같은 줄에서 비어 있는 자리 */
function freeLane(b: Battle, side: Unit['side'], row: 0 | 1): number {
  const used = new Set(living(b, side).filter((u) => u.row === row).map((u) => u.lane));
  for (let i = 0; i < 3; i++) if (!used.has(i)) return i;
  return 2;
}

export interface BattleSetup {
  rng: Rng;
  floor: FloorId;
  heroes: Hero[];
  mobs: MobId[];
  bag: Bag;
  boss?: boolean;
  ambush?: boolean;
  /** 몇 바퀴째인지. 0이 첫 바퀴 */
  loop?: number;
}

export function startBattle(s: BattleSetup): Battle {
  const b: Battle = {
    rng: s.rng, floor: s.floor, loop: s.loop ?? 0, boss: s.boss ?? false, ambush: s.ambush ?? false, round: 0, units: [], bag: s.bag,
    over: null, nextUid: 1, coins: 0, slain: [], gearById: {},
  };
  for (const h of s.heroes) {
    const u = heroUnit(h, 0);
    // 쓰러진 채 들어오지 않게 한다
    if (u.hp <= 0) u.hp = 1;
    u.lane = freeLane(b, 'ally', u.row);
    b.units.push(u);
    b.gearById[u.uid] = { weapon: h.weapon, armor: h.armor };
  }
  for (const mob of s.mobs) {
    const row = MOBS[mob].row;
    b.units.push(mobUnit(b, mob, row, freeLane(b, 'enemy', row)));
  }
  beginRound(b);
  return b;
}

// ───────── 적의 예고 ─────────

/** 명령을 고르기 전에 적의 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
export function beginRound(b: Battle): void {
  b.round += 1;
  for (const u of living(b, 'enemy')) {
    if (!u.mob) continue;
    const m = MOBS[u.mob];
    u.counters = 0;
    u.stance = weighted(b.rng, m.stances);
    // 뒤를 잡힌 적은 첫 턴에 되받아치지도 못한다
    if (b.ambush && b.round === 1 && u.stance === 'counter') u.stance = 'normal';
    if (u.mob === 'gumiho') {
      planBoss(b, u);
      continue;
    }
    if (m.coward && u.hp <= u.maxHp * m.coward && chance(b.rng, 0.55)) {
      u.plan = { kind: 'flee' };
      u.stance = 'first';
      continue;
    }
    u.plan = { kind: 'attack' };
    for (const [skill, p] of Object.entries(m.skills) as [MobSkillId, number][]) {
      if (chance(b.rng, p)) {
        u.plan = { kind: 'skill', skill };
        if (u.stance === 'counter') u.stance = 'normal';
        break;
      }
    }
  }
}

function planBoss(b: Battle, u: Unit): void {
  if (u.charging) {
    u.plan = { kind: 'skill', skill: u.charging };
    u.stance = 'normal';
    return;
  }
  const minions = living(b, 'enemy').length - 1;
  if (u.form === 0) {
    if (b.round % 5 === 3 && minions === 0) u.plan = { kind: 'skill', skill: 'callfox' };
    else u.plan = { kind: 'skill', skill: weighted<MobSkillId>(b.rng, { scratch: 5, charm: b.round % 2 === 0 ? 3 : 0, wisp: 3 }) };
  } else if (b.round % 4 === 0) {
    u.plan = { kind: 'charge', skill: 'foxstorm' };
    u.stance = 'normal';
  } else {
    u.plan = { kind: 'skill', skill: weighted<MobSkillId>(b.rng, { scratch: 3, sweep: 4, liver: 3, charm: 1 }) };
  }
  if (u.stance === 'counter' && u.plan.kind === 'skill') u.stance = 'normal';
}

// ───────── 한 턴 ─────────

export function resolveRound(b: Battle, orders: Record<string, Order>): BattleEvent[] {
  if (b.over) throw new Error('이미 끝난 전투입니다');
  const ev: BattleEvent[] = [];
  for (const u of living(b, 'ally')) {
    const o = orders[u.uid];
    if (!o) throw new Error(`명령이 빠졌습니다: ${u.name}`);
    u.stance = has(u, 'stun') || has(u, 'charm') ? 'normal' : o.stance;
    u.counters = 0;
  }

  const speed = new Map<string, number>();
  for (const u of b.units) {
    const o = orders[u.uid];
    const rush = o?.cmd.kind === 'skill' && o.cmd.skill === 'vajra' ? 5000 : 0;
    speed.set(u.uid, u.spd * (0.9 + 0.2 * next(b.rng)) + STANCES[u.stance].order + rush);
  }
  const line = b.units.filter((u) => u.hp > 0 && !u.gone).sort((a, c) => speed.get(c.uid)! - speed.get(a.uid)!);

  for (const u of line) {
    if (b.over) break;
    if (u.hp <= 0 || u.gone) continue;
    if (has(u, 'stun')) {
      ev.push({ t: 'log', text: `${u.name}, 몸이 굳어 움직이지 못한다`, tone: u.side === 'ally' ? 'bad' : 'plain' });
      continue;
    }
    if (u.side === 'enemy') {
      if (b.ambush && b.round === 1) continue;
      foeAct(b, ev, u);
    } else if (has(u, 'charm')) {
      charmed(b, ev, u);
    } else {
      heroAct(b, ev, u, orders[u.uid]!.cmd);
    }
    settle(b, ev);
  }

  if (!b.over) endRound(b, ev);
  if (!b.over) beginRound(b);
  return ev;
}

function settle(b: Battle, ev: BattleEvent[]): void {
  if (b.over) return;
  if (living(b, 'ally').length === 0) finish(b, ev, 'lose');
  else if (living(b, 'enemy').length === 0) finish(b, ev, 'win');
}

function finish(b: Battle, ev: BattleEvent[], result: BattleResult): void {
  b.over = result;
  ev.push({ t: 'over', result });
}

function endRound(b: Battle, ev: BattleEvent[]): void {
  for (const u of b.units) {
    if (u.hp <= 0 || u.gone) continue;
    if (has(u, 'poison')) {
      const amount = Math.max(1, Math.round(u.maxHp * 0.06));
      u.hp = Math.max(1, u.hp - amount);
      ev.push({ t: 'damage', uid: u.uid, amount, hp: u.hp, kind: 'poison' });
    }
    if (u.side === 'ally' && u.mp < u.maxMp) {
      u.mp = Math.min(u.maxMp, u.mp + Math.max(1, Math.round(u.maxMp * 0.02)));
      ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain: 0 });
    }
    for (const key of Object.keys(u.status) as StatusId[]) {
      const left = (u.status[key] ?? 0) - 1;
      if (left > 0) u.status[key] = left;
      else {
        delete u.status[key];
        if (key !== 'steady') ev.push({ t: 'status', uid: u.uid, status: key, on: false });
      }
    }
    for (const key of Object.keys(u.cooldown) as SkillId[]) {
      const left = (u.cooldown[key] ?? 0) - 1;
      if (left > 0) u.cooldown[key] = left;
      else delete u.cooldown[key];
    }
  }
  settle(b, ev);
}

// ───────── 피해와 회복 ─────────

interface Hit {
  kind: 'hit' | 'skill';
  /** 방어도를 적용하지 않는다 */
  raw?: boolean;
  sure?: boolean;
}

/** 운(±7%)과 치명타를 뺀 피해량 */
function plainDamage(from: Unit, to: Unit, base: number, h: Hit): number {
  let amount = base * STANCES[from.stance].deal * STANCES[to.stance].take;
  if (!h.raw) amount *= 100 / (100 + 5 * Math.max(0, to.def));
  if (h.kind === 'skill') amount *= 1 + from.power / 100;
  if (has(to, 'curse')) amount *= 1.3;
  return amount;
}

const masteryBoost = (lv: number): number => 1 + 0.12 * (lv - 1);

/** 고른 대상 하나에게 주는 힘. 피해를 주지 않거나 한 번에 끝내는 기술은 null */
function skillPower(u: Unit, id: SkillId, hp: number, mp: number): { base: number; raw: boolean } | null {
  switch (id) {
    case 'taegeuk':
      return { base: hp, raw: true };
    case 'pierce':
      return { base: hp * 0.85, raw: true };
    case 'last':
      return { base: hp * 2, raw: true };
    case 'dance':
      return { base: hp + mp, raw: true };
    case 'fire':
      return { base: u.atk * 2.5, raw: true };
    case 'hell':
      return { base: mp * 1.5, raw: true };
    case 'backstab':
      return { base: u.atk * 2 * (has(u, 'hide') ? 3 : 1), raw: false };
    default:
      return null;
  }
}

const healPower = (u: Unit, id: 'heal' | 'healall'): number => (id === 'heal' ? 70 + u.level * 12 : 45 + u.level * 8);

/** 명령을 고르는 화면에 보여 줄 예상치. 피해나 회복이 없는 명령은 null */
export function forecast(b: Battle, u: Unit, o: Order): number | null {
  const me = { ...u, stance: o.stance };
  const { cmd } = o;
  if (cmd.kind === 'attack') {
    if (o.stance === 'counter') return Math.round(plainDamage(me, unitOf(b, cmd.target), u.atk * COUNTER_POWER, { kind: 'hit' }));
    const first = plainDamage(me, unitOf(b, cmd.target), u.atk * (has(u, 'hide') ? 3 : 1), { kind: 'hit' });
    const second = has(u, 'double') ? plainDamage(me, unitOf(b, cmd.target), u.atk, { kind: 'hit' }) : 0;
    return Math.round(first + second);
  }
  if (cmd.kind !== 'skill') return null;
  const boost = masteryBoost(masteryLv(u, cmd.skill));
  if (cmd.skill === 'heal' || cmd.skill === 'healall') return Math.round(healPower(u, cmd.skill) * boost);
  const p = skillPower(u, cmd.skill, u.hp, u.mp);
  return p && cmd.target ? Math.round(plainDamage(me, unitOf(b, cmd.target), p.base * boost, { kind: 'skill', raw: p.raw })) : null;
}

function hurt(b: Battle, ev: BattleEvent[], from: Unit, to: Unit, base: number, h: Hit): number {
  if (to.hp <= 0 || to.gone) return 0;
  if (has(to, 'vajra')) {
    ev.push({ t: 'block', uid: to.uid });
    return 0;
  }
  if (!h.sure && !has(to, 'stun') && chance(b.rng, to.evade)) {
    ev.push({ t: 'miss', uid: to.uid });
    return 0;
  }
  const crit = chance(b.rng, from.crit / 100);
  const luck = 0.93 + 0.14 * next(b.rng);
  const dealt = Math.max(1, Math.round(plainDamage(from, to, base, h) * luck * (crit ? 1.5 : 1)));
  to.hp = Math.max(0, to.hp - dealt);
  ev.push({ t: 'damage', uid: to.uid, amount: dealt, hp: to.hp, crit, kind: h.kind });
  if (from.leech > 0 && from.hp > 0) mend(ev, from, dealt * (from.leech / 100));
  if (to.hp === 0) fall(b, ev, to);
  else if (to.side === 'ally' && to.cls && to.hp < to.maxHp * 0.3 && chance(b.rng, 0.3)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HURT_LINES[to.cls]) });
  if (to.mob === 'gumiho' && to.form === 0 && to.hp > 0 && to.hp <= to.maxHp * 0.55) {
    to.form = 1;
    to.charging = null;
    to.atk = Math.round(to.atk * 1.15);
    to.status = {};
    ev.push({ t: 'form', uid: to.uid, form: 1 }, { t: 'log', text: '구미호가 본모습을 드러냈다! 아홉 꼬리가 펼쳐진다', tone: 'bad' });
  }
  return dealt;
}

function mend(ev: BattleEvent[], u: Unit, amount: number): void {
  if (u.hp <= 0 || u.hp >= u.maxHp) return;
  const gain = Math.max(1, Math.min(u.maxHp - u.hp, Math.round(amount)));
  u.hp += gain;
  ev.push({ t: 'heal', uid: u.uid, amount: gain, hp: u.hp });
}

function setStatus(ev: BattleEvent[], u: Unit, s: StatusId, turns: number): void {
  // 거는 턴의 끝에서 1이 줄어들므로 하나 더해 둔다
  u.status[s] = Math.max(u.status[s] ?? 0, turns + 1);
  ev.push({ t: 'status', uid: u.uid, status: s, on: true });
}

function fall(b: Battle, ev: BattleEvent[], u: Unit): void {
  u.status = {};
  u.charging = null;
  ev.push({ t: 'down', uid: u.uid });
  if (u.side !== 'enemy' || !u.mob) return;
  const m = MOBS[u.mob];
  b.slain.push(u.mob);
  b.coins += int(b.rng, m.coins[0], m.coins[1]);
  gainExp(b, ev, u, m.exp);
}

/** 적을 쓰러뜨린 즉시 경험치가 들어온다. 레벨이 오르면 체력과 마력이 가득 찬다 */
function gainExp(b: Battle, ev: BattleEvent[], from: Unit, base: number): void {
  for (const u of living(b, 'ally')) {
    const gap = from.level - u.level;
    u.exp += Math.max(1, Math.round(base * Math.max(0.2, Math.min(1.6, 1 + gap * (gap >= 0 ? 0.12 : 0.16)))));
    while (u.exp >= EXP_PER_LEVEL) {
      u.exp -= EXP_PER_LEVEL;
      const known = knownSkills(u.cls!, u.level);
      u.level += 1;
      const g = b.gearById[u.uid] ?? { weapon: null, armor: null };
      const s = derive(u.cls!, u.level, g.weapon, g.armor);
      Object.assign(u, { maxHp: s.maxHp, maxMp: s.maxMp, atk: s.atk, def: s.def, spd: s.spd, hp: Math.max(u.hp, s.maxHp), mp: s.maxMp });
      ev.push({ t: 'level', uid: u.uid, level: u.level, hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp });
      ev.push({ t: 'log', text: `${u.name}, ${u.level}레벨이 되었다. 체력과 마력이 가득 찼다`, tone: 'gold' });
      for (const id of knownSkills(u.cls!, u.level)) {
        if (known.includes(id)) continue;
        ev.push({ t: 'learn', uid: u.uid, skill: id }, { t: 'log', text: `${u.name}, 새 기술을 배웠다: ${SKILLS[id].name}`, tone: 'gold' });
      }
    }
    ev.push({ t: 'exp', uid: u.uid, exp: u.exp });
  }
}

// ───────── 아군 행동 ─────────

function heroAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Command): void {
  if (u.stance === 'counter' && cmd.kind === 'attack') return; // 맞을 때까지 기다린다
  ev.push({ t: 'act', uid: u.uid });
  switch (cmd.kind) {
    case 'attack':
      attack(b, ev, u, cmd.target);
      return;
    case 'skill':
      castHero(b, ev, u, cmd.skill, cmd.target);
      return;
    case 'item':
      useItem(b, ev, u, cmd.item, cmd.target);
      return;
    case 'rest': {
      const gain = Math.min(u.maxMp - u.mp, Math.round(u.maxMp * REST_GAIN));
      u.mp += gain;
      ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain }, { t: 'log', text: `${u.name}, 숨을 고른다`, tone: 'plain' });
      return;
    }
    case 'flee':
      flee(b, ev, u);
      return;
  }
}

/** 고른 적이 이미 쓰러졌으면 닿는 적 가운데 하나로 바꾼다 */
function aim(b: Battle, target: string | undefined, pool: Unit[]): Unit | null {
  return pool.find((x) => x.uid === target) ?? (pool.length > 0 ? pick(b.rng, pool) : null);
}

function attack(b: Battle, ev: BattleEvent[], u: Unit, target?: string): void {
  const hits = has(u, 'double') ? 2 : 1;
  const hidden = has(u, 'hide');
  for (let i = 0; i < hits; i++) {
    const to = aim(b, target, reachable(b, u, 'near'));
    if (!to || u.hp <= 0) return;
    ev.push({ t: 'melee', uid: u.uid, target: to.uid });
    hurt(b, ev, u, to, u.atk * (hidden && i === 0 ? 3 : 1), { kind: 'hit' });
    if (hidden && i === 0) reveal(ev, u);
    countered(b, ev, u, to);
  }
}

function reveal(ev: BattleEvent[], u: Unit): void {
  if (!has(u, 'hide')) return;
  delete u.status.hide;
  ev.push({ t: 'status', uid: u.uid, status: 'hide', on: false });
}

/** 반격 자세인 상대를 기본 공격으로 때리면 되받아 맞는다. 적의 근접 기술에는 아군도 되받아친다 */
function countered(b: Battle, ev: BattleEvent[], from: Unit, to: Unit): void {
  if (to.stance !== 'counter' || !canAct(to) || to.counters >= 2 || from.hp <= 0) return;
  to.counters += 1;
  ev.push({ t: 'melee', uid: to.uid, target: from.uid, counter: true });
  hurt(b, ev, to, from, to.atk * COUNTER_POWER, { kind: 'hit' });
}

function practice(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId): { lv: number; up: boolean } {
  const m = (u.mastery[id] ??= { lv: 1, tries: 0 });
  if (m.lv < 4 && chance(b.rng, 0.12 + 0.07 * m.tries)) {
    m.lv += 1;
    m.tries = 0;
    ev.push({ t: 'mastery', uid: u.uid, skill: id, lv: m.lv }, { t: 'log', text: `${SKILLS[id].name}, '${MASTERY_NAMES[m.lv]}' 경지에 올랐다!`, tone: 'gold' });
    return { lv: m.lv, up: true };
  }
  m.tries += 1;
  return { lv: m.lv, up: false };
}

function castHero(b: Battle, ev: BattleEvent[], u: Unit, id: SkillId, target?: string): void {
  const s = SKILLS[id];
  if (blockedBy(b, u, id)) {
    // 고른 뒤 상황이 바뀌어 못 쓰게 됐으면 기본 공격으로 대신한다
    attack(b, ev, u, target);
    return;
  }
  const to = s.target === 'enemy' || s.target === 'ally' ? aim(b, target, skillTargets(b, u, id)) : u;
  if (!to) return;
  const targets = s.target === 'allies' ? living(b, u.side) : [to];
  const cost = mpCost(u, id);
  const { lv, up } = practice(b, ev, u, id);
  const boost = masteryBoost(lv);
  const hpNow = u.hp;
  const power = skillPower(u, id, u.hp, u.mp);

  // 숙련이 오른 그 한 번은 마력을 쓰지 않는다. 마력을 모두 태우는 기술은 예외다
  if (s.allMp) u.mp = 0;
  else if (!up) u.mp -= cost;
  if (cost > 0) ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain: 0 });
  if (s.hpCost) {
    // 마력이 들지 않는 기술은 숙련의 보람이 없으므로 체력을 덜 쓰게 한다
    const share = s.hpCost * (s.mp === 0 ? thrift(lv) : 1);
    u.hp = id === 'last' ? Math.min(u.hp, 10) : Math.max(1, Math.round(u.hp * (1 - share)));
    ev.push({ t: 'damage', uid: u.uid, amount: hpNow - u.hp, hp: u.hp, kind: 'cost' });
  }
  if (s.wait > 0) u.cooldown[id] = s.wait + 1;
  ev.push({ t: 'skill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid), lv });

  const hit = (x: Unit, base: number, raw = true): number => hurt(b, ev, u, x, base * boost, { kind: 'skill', raw, sure: true });
  if (id === 'backstab') ev.push({ t: 'melee', uid: u.uid, target: to.uid, behind: true });
  if (id === 'dance') reveal(ev, u);
  if (power) hit(to, power.base, power.raw);

  switch (id) {
    case 'pierce': {
      const behind = living(b, 'enemy').filter((x) => x.row === 1 && x.uid !== to.uid);
      for (const x of behind) hit(x, hpNow * 0.4);
      break;
    }
    case 'double':
      setStatus(ev, u, 'double', 3 + lv);
      break;
    case 'backstab':
      reveal(ev, u);
      break;
    case 'hide':
      setStatus(ev, u, 'hide', 3);
      break;
    case 'drain': {
      const taken = to.hp;
      hurt(b, ev, u, to, to.hp * 10, { kind: 'skill', raw: true, sure: true });
      if (to.hp === 0) {
        const full = Math.round(Math.min(u.maxHp * 2, u.hp + u.maxHp + taken));
        ev.push({ t: 'heal', uid: u.uid, amount: full - u.hp, hp: full });
        u.hp = full;
      }
      break;
    }
    case 'shock':
      stun(ev, to, to.mob === 'gumiho' ? 0 : lv >= 3 ? 2 : 1);
      break;
    case 'mana': {
      const gain = u.maxMp - u.mp;
      u.mp = u.maxMp;
      ev.push({ t: 'mp', uid: u.uid, mp: u.mp, gain });
      break;
    }
    case 'heal': {
      const low = to.hp < to.maxHp * 0.3;
      mend(ev, to, healPower(u, id) * boost);
      if (low && to.uid !== u.uid && chance(b.rng, 0.4)) ev.push({ t: 'say', uid: to.uid, text: pick(b.rng, HEAL_THANKS) });
      break;
    }
    case 'healall':
      for (const x of targets) mend(ev, x, healPower(u, id) * boost);
      break;
    case 'curse':
      setStatus(ev, to, 'curse', 4 + lv);
      break;
    case 'vajra':
      for (const x of targets) setStatus(ev, x, 'vajra', 0);
      break;
  }
}

function stun(ev: BattleEvent[], to: Unit, turns: number): void {
  if (to.charging) {
    to.charging = null;
    ev.push({ t: 'log', text: `${to.name}, 모으던 기운이 흩어졌다!`, tone: 'good' });
  } else if (has(to, 'steady')) {
    ev.push({ t: 'block', uid: to.uid }, { t: 'log', text: `${to.name}, 버텨 냈다`, tone: 'plain' });
    return;
  }
  setStatus(ev, to, 'stun', turns);
  // 같은 적을 계속 묶어 두지 못하게 한동안 버틴다
  to.status.steady = turns + (to.mob === 'gumiho' ? 6 : 4);
}

function useItem(b: Battle, ev: BattleEvent[], u: Unit, item: 'meat' | 'wine', target: string): void {
  if (b.bag[item] <= 0) {
    ev.push({ t: 'log', text: '남은 것이 없다', tone: 'plain' });
    return;
  }
  const to = living(b, u.side).find((x) => x.uid === target) ?? u;
  b.bag[item] -= 1;
  ev.push({ t: 'item', uid: u.uid, item, target: to.uid });
  if (item === 'meat') mend(ev, to, to.maxHp * MEAT_HEAL);
  else {
    const gain = Math.min(to.maxMp - to.mp, Math.round(to.maxMp * WINE_GAIN));
    to.mp += gain;
    ev.push({ t: 'mp', uid: to.uid, mp: to.mp, gain });
  }
}

function flee(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (b.boss) {
    ev.push({ t: 'log', text: '등을 보일 수 없다', tone: 'bad' });
    return;
  }
  const foes = living(b, 'enemy');
  const fastest = Math.max(...foes.map((x) => x.spd));
  if (chance(b.rng, Math.max(0.35, Math.min(0.95, 0.65 + (u.spd - fastest) * 0.03)))) {
    ev.push({ t: 'log', text: '짚신이 벗겨지도록 달아났다', tone: 'plain' });
    finish(b, ev, 'flee');
  } else ev.push({ t: 'log', text: '달아나지 못했다', tone: 'bad' });
}

function charmed(b: Battle, ev: BattleEvent[], u: Unit): void {
  const mates = living(b, 'ally').filter((x) => x.uid !== u.uid);
  ev.push({ t: 'act', uid: u.uid });
  if (mates.length === 0 || chance(b.rng, 0.4)) {
    ev.push({ t: 'log', text: `${u.name}, 넋을 놓고 서 있다`, tone: 'bad' });
    return;
  }
  const to = pick(b.rng, mates);
  ev.push({ t: 'log', text: `${u.name}, 홀려서 동료를 친다`, tone: 'bad' }, { t: 'melee', uid: u.uid, target: to.uid });
  hurt(b, ev, u, to, u.atk * 0.7, { kind: 'hit' });
}

// ───────── 적 행동 ─────────

function foeTarget(b: Battle, u: Unit, reach: 'near' | 'any'): Unit | null {
  const pool = reachable(b, u, reach);
  if (pool.length === 0) return null;
  // 약해진 쪽을 조금 더 노린다
  const table: Record<string, number> = {};
  for (const x of pool) table[x.uid] = 1 + (x.hp < x.maxHp * 0.35 ? 0.6 : 0) + (x.cls === 'warrior' ? 0.4 : 0);
  return unitOf(b, weighted(b.rng, table));
}

function foeAct(b: Battle, ev: BattleEvent[], u: Unit): void {
  const plan = u.plan ?? { kind: 'attack' as const };
  if (plan.kind === 'attack' && u.stance === 'counter') return;
  ev.push({ t: 'act', uid: u.uid });
  if (plan.kind === 'flee') {
    u.gone = true;
    ev.push({ t: 'leave', uid: u.uid }, { t: 'log', text: `${u.name}, 꽁무니를 뺐다`, tone: 'plain' });
    return;
  }
  if (plan.kind === 'charge') {
    u.charging = plan.skill;
    ev.push({ t: 'charge', uid: u.uid, skill: plan.skill }, { t: 'log', text: `${u.name}, 꼬리마다 푸른 불이 맺힌다. 다음 턴이 위험하다!`, tone: 'bad' });
    return;
  }
  if (plan.kind === 'attack') {
    const to = foeTarget(b, u, 'near');
    if (!to) return lost(ev, u);
    ev.push({ t: 'melee', uid: u.uid, target: to.uid });
    hurt(b, ev, u, to, u.atk, { kind: 'hit' });
    countered(b, ev, u, to);
    return;
  }
  foeSkill(b, ev, u, plan.skill);
}

const lost = (ev: BattleEvent[], u: Unit): void => {
  ev.push({ t: 'log', text: `${u.name}, 아무도 보이지 않아 두리번거린다`, tone: 'plain' });
};

function foeSkill(b: Battle, ev: BattleEvent[], u: Unit, id: MobSkillId): void {
  const s = MOB_SKILLS[id];
  u.charging = null;
  if (id === 'callfox') {
    ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: [] });
    for (const mob of ['fox', 'firefox'] as const) {
      if (living(b, 'enemy').length >= MAX_FOES) break;
      const row = MOBS[mob].row;
      const x = mobUnit(b, mob, row, freeLane(b, 'enemy', row));
      x.lane = Math.max(1, x.lane);
      // 불려 온 몹은 도중에 끼어들었으므로 다음 턴부터 움직인다
      b.units.push(x);
      ev.push({ t: 'join', unit: structuredClone(x) });
    }
    return;
  }
  let targets: Unit[];
  if (s.reach === 'all') targets = living(b, 'ally');
  else if (s.reach === 'front') {
    const front = living(b, 'ally').filter((x) => x.row === 0);
    targets = front.length > 0 ? front : living(b, 'ally');
  } else {
    const to = foeTarget(b, u, s.reach);
    if (!to) return lost(ev, u);
    targets = [to];
  }
  ev.push({ t: 'mobskill', uid: u.uid, skill: id, targets: targets.map((x) => x.uid) });
  for (const to of targets) {
    if (id === 'charm') {
      if (has(to, 'vajra') || chance(b.rng, 0.3)) ev.push({ t: 'miss', uid: to.uid });
      else setStatus(ev, to, 'charm', 1);
      continue;
    }
    const dealt = hurt(b, ev, u, to, u.atk * s.power, { kind: 'skill' });
    if (dealt === 0) continue;
    if (id === 'leech') mend(ev, u, dealt * 0.5);
    if (id === 'liver') mend(ev, u, dealt * 1.5);
    if (id === 'venom' && to.hp > 0) setStatus(ev, to, 'poison', 3);
    if (s.reach === 'near') countered(b, ev, u, to);
  }
  // 본모습의 구미호는 한 턴에 두 번 움직인다
  if (u.form === 1 && u.hp > 0 && id !== 'foxstorm') {
    const to = foeTarget(b, u, 'near');
    if (!to) return;
    ev.push({ t: 'melee', uid: u.uid, target: to.uid });
    hurt(b, ev, u, to, u.atk * 0.8, { kind: 'hit' });
    countered(b, ev, u, to);
  }
}
