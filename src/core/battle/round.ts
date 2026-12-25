import { STANCES, SKILLS } from '../../data/skills';
import { MOBS } from '../../data/mobs';
import { heroUnit } from '../party';
import { chance, next, type Rng } from '../rng';
import type { Bag, Battle, BattleEvent, BattleResult, BossId, Command, Difficulty, FloorId, Hero, MobId, Order, SkillId, StatusId, Unit, WishKind } from '../types';
import { ruleOf } from './bosses';
import { castCombo, ready } from './combos';
import { hurt, kindling, lose, mend, raise, refill, wishedAtk } from './damage';
import { foeAct, planFoe } from './foes';
import { attack, charmed, heroAct } from './heroes';
import { emberTick } from './skills';
import { bossUnit, clearStatus, fallen, freeLane, has, living, mobUnit, ratio, spend, sting, unitOf } from './state';

// 싸움의 시작과 한 턴의 흐름

const FLEE = { base: 0.65, perSpeed: 0.03, least: 0.35, most: 0.95 };
/** 순서 보정. 빠르기는 수십 단위라 이 값이 앞서면 언제나 먼저다 */
const RUSH = { swift: 5000, combo: 3000, quickfoot: 2500, frost: -3000 };

export interface BattleSetup {
  rng: Rng;
  floor: FloorId;
  heroes: Hero[];
  mobs: MobId[];
  bag: Bag;
  boss?: BossId | null;
  ambush?: boolean;
  /** 몇 바퀴째인지. 0이 첫 바퀴 */
  loop?: number;
  difficulty?: Difficulty;
  momentum?: number;
  helpers?: number;
  friends?: string[];
  dragon?: boolean;
  tired?: number;
  wish?: WishKind | null;
  /** 불가살이를 이미 고쳤으면 첫 판을 건너뛴다 */
  mended?: boolean;
}

export function startBattle(s: BattleSetup): Battle {
  const b: Battle = {
    rng: s.rng, floor: s.floor, loop: s.loop ?? 0, difficulty: s.difficulty ?? 'normal', boss: s.boss ?? null, ambush: s.ambush ?? false,
    round: 0, units: [], bag: s.bag, momentum: s.momentum ?? 0, pending: [], helpers: s.helpers ?? 0, friends: s.friends ?? [], dragon: s.dragon ?? false, tired: s.tired ?? 0, over: null, nextUid: 1, coins: 0, slain: [],
    wish: s.wish ?? null, growth: {},
  };
  for (const h of s.heroes) {
    const u = heroUnit(h, 0);
    // 쓰러진 채 들어오지 않게 한다
    if (u.hp <= 0) u.hp = 1;
    u.lane = freeLane(b, 'ally', u.row);
    // 도깨비감투를 쓰면 숨은 채 시작한다
    if (u.charm === 'gamtu') u.status.hide = 2;
    u.atk = wishedAtk(b, u.atk);
    if (b.wish === 'def') u.mem.shelter = 1;
    b.units.push(u);
    b.growth[u.uid] = { cls: h.cls, weapon: h.weapon, armor: h.armor, forge: { ...h.forge }, charm: h.charm };
  }
  for (const mob of s.mobs) {
    const row = MOBS[mob].row;
    const u = mobUnit(b, mob, row, freeLane(b, 'enemy', row));
    if (mob === 'bulgasari' && s.mended) u.form = 1;
    b.units.push(u);
    ruleOf(u)?.begin?.(b, u);
  }
  // 처음의 예고는 화면이 열릴 때 그대로 그려지므로 사건으로 알리지 않는다
  beginRound(b, []);
  return b;
}

/** 적이 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
function beginRound(b: Battle, ev: BattleEvent[]): void {
  b.round += 1;
  // 주인이 다른 적의 머리 위에 예고를 띄우기도 하므로 먼저 모두 비운다
  for (const u of living(b, 'enemy')) Object.assign(u, { counters: 0, tell: null });
  for (const u of living(b, 'enemy')) {
    if (!u.mob) continue;
    if (has(u, 'stun')) {
      u.plan = { kind: 'idle' };
      u.stance = 'normal';
      u.tell = { text: u.mob === 'orb' ? '빛이 멎었다' : '움직이지 못한다', tone: 'info' };
      continue;
    }
    const rule = ruleOf(u);
    if (rule) rule.plan(b, ev, u);
    else planFoe(b, ev, u);
  }
}

export function resolveRound(b: Battle, orders: Record<string, Order>): BattleEvent[] {
  if (b.over) throw new Error('이미 끝난 전투입니다');
  const ev: BattleEvent[] = [];
  const cmds = new Map<string, Command>();
  /** 합격기에 함께 나서느라 제 차례를 쓰는 사람 */
  let partner: string | null = null;
  for (const u of living(b, 'ally')) {
    const o = orders[u.uid];
    if (!o) throw new Error(`명령이 빠졌습니다: ${u.name}`);
    u.stance = has(u, 'stun') || has(u, 'charm') || has(u, 'fear') ? 'normal' : o.stance;
    u.counters = 0;
    let cmd = o.cmd;
    if (cmd.kind === 'combo') {
      // 기세는 한 번 쓸 만큼뿐이다. 서로를 짝으로 고르면 먼저 선 사람의 것만 남긴다
      if (partner === null && ready(b, u, unitOf(b, cmd.mate))) partner = cmd.mate;
      else cmd = alone(b, cmd.target);
    }
    cmds.set(u.uid, cmd);
  }

  const speed = new Map(b.units.map((u) => [u.uid, u.spd * (0.9 + 0.2 * next(b.rng)) + STANCES[u.stance].order + rush(b, u, cmds.get(u.uid))]));
  const line = b.units.filter((u) => u.hp > 0 && !u.gone).sort((a, c) => speed.get(c.uid)! - speed.get(a.uid)!);
  let shown = Math.floor(b.momentum);

  for (const u of line) {
    if (b.over) break;
    if (u.hp <= 0 || u.gone || u.uid === partner) continue;
    if (has(u, 'stun')) {
      ev.push({ t: 'log', text: `${u.name}, 몸이 굳어 움직이지 못한다`, tone: u.side === 'ally' ? 'bad' : 'plain' });
      continue;
    }
    let done: Command | null = null;
    if (u.side === 'enemy') {
      if (b.ambush && b.round === 1) continue;
      const rule = ruleOf(u);
      if (rule) rule.act(b, ev, u);
      else foeAct(b, ev, u);
    } else if (has(u, 'charm')) charmed(b, ev, u);
    else done = allyAct(b, ev, u, cmds.get(u.uid)!);
    const boss = bossUnit(b);
    if (boss && !b.over) ruleOf(boss)?.after?.(b, ev, boss, u, done);
    if (Math.floor(b.momentum) !== shown) {
      shown = Math.floor(b.momentum);
      ev.push({ t: 'momentum', value: shown });
    }
    settle(b, ev);
  }

  if (!b.over) endRound(b, ev);
  if (!b.over) beginRound(b, ev);
  if (!b.over && Math.floor(b.momentum) !== shown) ev.push({ t: 'momentum', value: Math.floor(b.momentum) });
  return ev;
}

function rush(b: Battle, u: Unit, cmd: Command | undefined): number {
  if (cmd?.kind === 'skill' && SKILLS[cmd.skill].swift && !has(u, 'stun')) return RUSH.swift;
  if (cmd?.kind === 'combo') return RUSH.combo;
  if (has(u, 'frost')) return RUSH.frost;
  return b.round === 1 && u.arts.includes('quickfoot') ? RUSH.quickfoot : 0;
}

/** 실제로 한 일을 돌려준다 */
function allyAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Command): Command {
  if (cmd.kind === 'flee') {
    ev.push({ t: 'act', uid: u.uid });
    flee(b, ev, u);
    return cmd;
  }
  if (cmd.kind !== 'combo') {
    heroAct(b, ev, u, cmd);
    return cmd;
  }
  ev.push({ t: 'act', uid: u.uid });
  const mate = unitOf(b, cmd.mate);
  if (ready(b, u, mate)) {
    if (castCombo(b, ev, u, mate, cmd.combo, cmd.target)) return cmd;
    ev.push({ t: 'log', text: '칠 상대가 보이지 않는다. 기세를 거두었다', tone: 'plain' });
    return { kind: 'rest' };
  }
  // 짝이 그새 쓰러졌거나 굳었으면 혼자 친다
  attack(b, ev, u, cmd.target);
  return alone(b, cmd.target);
}

/** 합격기를 못 하게 된 사람이 대신 하는 일 */
const alone = (b: Battle, target?: string): Command => ({ kind: 'attack', target: target ?? living(b, 'enemy')[0]!.uid });

function flee(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (b.boss) {
    ev.push({ t: 'log', text: '등을 보일 수 없다', tone: 'bad' });
    return;
  }
  const fastest = Math.max(...living(b, 'enemy').map((x) => x.spd));
  if (chance(b.rng, Math.max(FLEE.least, Math.min(FLEE.most, FLEE.base + (u.spd - fastest) * FLEE.perSpeed)))) {
    ev.push({ t: 'log', text: '짚신이 벗겨지도록 달아났다', tone: 'plain' });
    finish(b, ev, 'flee');
  } else ev.push({ t: 'log', text: '달아나지 못했다', tone: 'bad' });
}

// ───────── 끝맺음 ─────────

function settle(b: Battle, ev: BattleEvent[]): void {
  if (b.over) return;
  if (living(b, 'ally').length === 0 && !rescued(b, ev)) finish(b, ev, 'lose');
  else if (won(b)) finish(b, ev, 'win');
}

/** 주인이 쓰러지면 불려 온 것들은 흩어진다 */
function won(b: Battle): boolean {
  const boss = bossUnit(b);
  return living(b, 'enemy').length === 0 || (boss !== null && boss.hp <= 0);
}

/** 모두 쓰러졌어도 싸움이 이어지는지 */
function rescued(b: Battle, ev: BattleEvent[]): boolean {
  if (coin(b, ev)) return true;
  const boss = bossUnit(b);
  return boss !== null && (ruleOf(boss)?.save?.(b, ev, boss) ?? false);
}

/** 저승 노잣돈을 쥔 사람은 한 번 되돌아온다 */
function coin(b: Battle, ev: BattleEvent[]): boolean {
  let back = false;
  for (const u of fallen(b, 'ally')) {
    if (u.charm !== 'deathcoin' || !spend(u, 'deathcoin')) continue;
    ev.push({ t: 'log', text: `${u.name}, 노잣돈을 치르고 돌아왔다`, tone: 'gold' });
    raise(ev, u, 0.3);
    back = true;
  }
  return back;
}

function finish(b: Battle, ev: BattleEvent[], result: BattleResult): void {
  b.over = result;
  if (result === 'win') {
    for (const u of living(b, 'enemy')) {
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid });
    }
  }
  ev.push({ t: 'over', result });
}

function endRound(b: Battle, ev: BattleEvent[]): void {
  fallStars(b, ev);
  settle(b, ev);
  if (b.over) return;
  for (const u of b.units) {
    if (u.hp <= 0 || u.gone) continue;
    for (const s of ['burn', 'poison'] as const) {
      if (!has(u, s) || has(u, 'under') || has(u, 'vajra')) continue;
      // 아군은 독과 화상만으로 쓰러지지 않는다
      lose(b, ev, u, (u.sting[s] ?? u.maxHp * 0.06) * (s === 'burn' ? kindling(u) : 1), s, u.side === 'enemy');
    }
    if (u.hp <= 0) continue;
    if (u.side === 'ally' && u.mp < u.maxMp) refill(ev, u, Math.max(1, u.maxMp * (u.arts.includes('manaflow') ? 0.07 : 0.02)));
    fade(b, ev, u);
  }
  care(b, ev);
  coin(b, ev);
  const boss = bossUnit(b);
  if (boss && boss.hp > 0) {
    const rule = ruleOf(boss);
    rule?.after?.(b, ev, boss, boss, null);
    rule?.end?.(b, ev, boss);
  }
  settle(b, ev);
}

/** 한 턴 전에 부른 별이 떨어진다 */
function fallStars(b: Battle, ev: BattleEvent[]): void {
  const due = b.pending.filter((p) => p.round <= b.round);
  b.pending = b.pending.filter((p) => p.round > b.round);
  for (const p of due) {
    const from = unitOf(b, p.from);
    const targets = living(b, 'enemy').filter((x) => !has(x, 'under'));
    if (targets.length === 0) continue;
    ev.push({ t: 'skill', uid: from.uid, skill: p.skill, targets: targets.map((x) => x.uid), lv: 1, echo: true });
    for (const x of targets) {
      const dealt = hurt(b, ev, { ...from, stance: 'normal' }, x, p.base, { kind: 'skill', raw: true, sure: true, fire: true });
      if (dealt > 0 && x.hp > 0 && from.arts.includes('ember')) sting(ev, x, 'burn', 2, emberTick(from) * 0.5);
    }
  }
}

/** 신선의 보살핌. 가장 다친 사람을 조금 고친다 */
function care(b: Battle, ev: BattleEvent[]): void {
  if (!living(b, 'ally').some((u) => u.arts.includes('care'))) return;
  const low = living(b, 'ally').reduce((a, c) => (ratio(c) < ratio(a) ? c : a));
  mend(ev, low, low.maxHp * 0.06);
}

/** 상태와 기다림이 한 턴씩 줄어든다 */
function fade(b: Battle, ev: BattleEvent[], u: Unit): void {
  for (const key of Object.keys(u.status) as StatusId[]) {
    const left = (u.status[key] ?? 0) - 1;
    if (left > 0) u.status[key] = left;
    else {
      u.status[key] = 1;
      clearStatus(b, ev, u, key);
    }
  }
  for (const key of Object.keys(u.cooldown) as SkillId[]) {
    const left = (u.cooldown[key] ?? 0) - 1;
    if (left > 0) u.cooldown[key] = left;
    else delete u.cooldown[key];
  }
}
