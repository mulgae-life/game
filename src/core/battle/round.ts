import { STANCES, STANCE_IDS, SKILLS } from '../../data/skills';
import { ARTS } from '../../data/classes';
import { CHARMS, charmOf } from '../../data/gear';
import { MOBS, planted } from '../../data/mobs';
import { STATUSES } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { heroUnit, type Flags } from '../party';
import { chance, next, type Rng } from '../rng';
import type { Bag, Battle, BattleEvent, BattleResult, BossId, Command, Difficulty, FloorId, Hero, MobId, Order, SkillId, StanceId, StatusId, Unit, WishKind } from '../types';
import { react, ruleOf } from './bosses';
import { castCombo, ready } from './combos';
import { hurt, lose, mend, raise, refill, seared, tickOf, wishedAtk } from './damage';
import { amass, arise, avenge, chorus, climb, drift, flutter, foeAct, gutter, planFoe, recall, regroup, rekindle, resent, restore, ripen, serve, takeStance } from './foes';
import { alone, charmed, heroAct, instead, kindle, relish, struggle, stun } from './heroes';
import { elemOf } from './skills';
import { around, bearer, bossUnit, buried, canAct, caught, clearStatus, fallen, flit, freeLane, has, held, hitBy, living, mobUnit, moveNo, poised, spend, unitOf, weakest } from './state';

// 싸움의 시작과 한 턴의 흐름

const FLEE = { base: 0.65, perSpeed: 0.03, least: 0.35, most: 0.95 };
/** 차례를 가르는 한 단. 자세가 벌리는 폭보다 넓어, 단이 다르면 무슨 자세를 잡아도 뒤집히지 않는다 */
const TIER = 4000;
/** 먼저 걸리는 기술과 합격기는 느려진 사람이 써도 먼저 나간다. 훔친 것을 든 도둑은 무거워 맨 나중에 달아난다. 줄지어 다니는 것은 앞의 것부터 차례로 문다 */
const RUSH = { swift: 3 * TIER, combo: 2 * TIER, quickfoot: TIER, frost: -TIER, laden: -TIER, behind: -8 };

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
  purse?: number;
  /** 불가살이를 이미 고쳤으면 첫 판을 건너뛴다 */
  mended?: boolean;
  /** 승급하며 고른 갈래가 적힌 깃발 */
  flags?: Flags;
  yard?: Battle['yard'];
  /** 적이 설 줄. 적지 않으면 몹마다 정해진 줄에 선다 */
  rows?: (0 | 1)[];
}

export function startBattle(s: BattleSetup): Battle {
  const b: Battle = {
    rng: s.rng, floor: s.floor, loop: s.loop ?? 0, difficulty: s.difficulty ?? 'normal', boss: s.boss ?? null, ambush: s.ambush ?? false,
    round: 0, units: [], bag: s.bag, momentum: s.momentum ?? 0, pending: [], helpers: s.helpers ?? 0, friends: s.friends ?? [], dragon: s.dragon ?? false, tired: s.tired ?? 0, over: null, nextUid: 1, coins: 0, slain: [], downs: 0, landed: [], line: [],
    wish: s.wish ?? null, growth: {}, purse: s.purse ?? 0, yard: s.yard ?? null,
  };
  for (const h of s.heroes) {
    const u = heroUnit(h, s.flags);
    // 쓰러진 채 들어오지 않게 한다
    if (u.hp <= 0) u.hp = 1;
    u.lane = freeLane(b, 'ally', u.row);
    // 겨울잠 이불을 쓰면 숨은 채 시작한다
    if (u.charm === 'gamtu') u.status.hide = CHARMS.gamtu.turns;
    u.atk = wishedAtk(b, u.atk);
    if (b.wish === 'def') u.mem.shelter = 1;
    b.units.push(u);
    b.growth[u.uid] = { cls: h.cls, weapon: h.weapon, armor: h.armor, forge: { ...h.forge }, charm: h.charm };
  }
  for (const [i, mob] of s.mobs.entries()) {
    const row = s.rows?.[i] ?? MOBS[mob].row;
    const u = mobUnit(b, mob, row, freeLane(b, 'enemy', row));
    if (mob === 'bulgasari' && s.mended) u.form = 1;
    b.units.push(u);
    ruleOf(u)?.begin?.(b, u);
  }
  for (const u of living(b, 'ally')) {
    const { opens } = charmOf(u) ?? {};
    if (opens) for (const x of living(b, 'enemy').map((f) => bearer(b, f))) x.status[opens.status] = Math.max(x.status[opens.status] ?? 0, opens.turns);
  }
  // 처음의 예고는 화면이 열릴 때 그대로 그려지므로 사건으로 알리지 않는다
  beginRound(b, []);
  return b;
}

/** 적이 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
function beginRound(b: Battle, ev: BattleEvent[]): void {
  b.round += 1;
  b.landed = [];
  for (const u of living(b, 'ally')) delete u.mem.still;
  // 주인이 다른 적의 머리 위에 예고를 띄우기도 하므로 먼저 모두 비운다
  for (const u of living(b, 'enemy')) {
    Object.assign(u, { counters: 0, tell: null });
    recall(u);
  }
  for (const u of living(b, 'enemy')) {
    if (!u.mob) continue;
    if (has(u, 'stun')) {
      u.plan = { kind: 'idle' };
      u.stance = 'normal';
      u.tell = { text: u.mob === 'orb' ? '빛이 멎었다' : '몸이 굳었다', tone: 'info' };
      continue;
    }
    if (has(u, 'charm') || has(u, 'sprawled')) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' }, tell: { text: has(u, 'charm') ? '넋이 나갔다' : '뻗어 있다', tone: 'info' } });
      continue;
    }
    if (caught(b)) {
      takeStance(b, u);
      u.plan = { kind: 'idle' };
      u.tell = { text: '허를 찔렸다', tone: 'info' };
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
  // 연습은 한 사람만 그만두어도 그 자리에서 끝난다
  if (b.yard && Object.values(orders).some((o) => o.cmd.kind === 'flee')) {
    finish(b, ev, 'flee');
    return ev;
  }
  const cmds = new Map<string, Command>();
  /** 합격기에 함께 나서느라 제 차례를 쓰는 사람 */
  let partner: string | null = null;
  for (const u of living(b, 'ally')) {
    const o = orders[u.uid];
    if (!o) throw new Error(`명령이 빠졌습니다: ${u.name}`);
    u.stance = poised(u) ? o.stance : 'normal';
    u.counters = 0;
    u.mem.dozy = Number(has(u, 'drowsy'));
    let cmd = o.cmd;
    if (cmd.kind === 'combo') {
      // 기세는 한 번 쓸 만큼뿐이다. 서로를 짝으로 고르면 먼저 선 사람의 것만 남긴다
      if (partner === null && ready(b, u, unitOf(b, cmd.mate))) partner = cmd.mate;
      else cmd = alone(b, cmd.target);
    }
    cmds.set(u.uid, cmd);
  }
  /** 이번 턴에 제 할 일을 적어 둔다. 합격기에 함께 나서는 사람은 제 할 일이 없다 */
  const note = (u: Unit): void => {
    const cmd = cmds.get(u.uid)!;
    const own = u.uid !== partner;
    // 되풀이하는 수를 읽는 적이 있다
    u.mem.move = own ? moveNo(cmd, u.stance) : 0;
    // 쉬거나 물건을 쓰는 턴에 덜 다치는 노리개가 있다. 홀린 사람은 쉬는 것이 아니다
    u.mem.still = charmOf(u)?.still && own && !has(u, 'charm') && (cmd.kind === 'rest' || cmd.kind === 'item') ? 1 : 0;
  };
  for (const u of fallen(b, 'ally')) u.mem.move = 0;
  for (const uid of cmds.keys()) note(unitOf(b, uid));

  const speed = new Map(b.units.map((u) => [u.uid, turnOf(b, u, u.stance, cmds.get(u.uid)) + u.spd * SWAY * (2 * next(b.rng) - 1)]));
  const line = b.units.filter((u) => u.hp > 0 && !u.gone).sort((a, c) => speed.get(c.uid)! - speed.get(a.uid)!);
  b.line = line.filter((u) => u.side === 'ally').map((u) => u.uid);
  let shown = Math.floor(b.momentum);

  for (const u of line) {
    if (b.over) break;
    // 제 차례에 아무것도 못 하면 수를 쓴 것이 아니다
    if (u.side === 'ally' && (!canAct(u) || has(u, 'charm'))) u.mem.move = 0;
    if (u.hp <= 0 || u.gone || u.uid === partner) continue;
    if (has(u, 'stun')) {
      ev.push({ t: 'log', text: `${u.name}, ${u.mem.slept === b.round - 1 ? '깊이 잠들어' : '몸이 굳어'} 움직이지 못한다`, tone: u.side === 'ally' ? 'bad' : 'plain' });
      continue;
    }
    if (has(u, 'sprawled')) continue;
    let done: Command | null = null;
    const before = b.landed.length;
    if (u.side === 'ally') u.mem.acted = b.round;
    if (held(u)) struggle(b, ev, u);
    else if (has(u, 'charm')) charmed(b, ev, u);
    else if (u.side === 'enemy') {
      const rule = ruleOf(u);
      if (rule) rule.act(b, ev, u);
      else foeAct(b, ev, u);
    } else {
      const cmd = cmds.get(u.uid)!;
      done = allyAct(b, ev, u, cmd);
      if (u.mem.dozy && (done?.kind === 'rest' || u.stance === 'guard')) u.mem.lulled = b.round;
      // 함께 나서지 못했으면 짝은 제 할 일을 한다
      if (cmd.kind === 'combo' && done?.kind !== 'combo') {
        partner = null;
        note(unitOf(b, cmd.mate));
      }
    }
    if (!b.over) {
      if (done && elemOf(done) === 'fire') flutter(b, ev, u);
      if (u.side === 'ally') avenge(b, ev, u, hitBy(b, u, before));
      react(b, ev, u, done);
      regroup(b, ev);
    }
    if (Math.floor(b.momentum) !== shown) {
      shown = Math.floor(b.momentum);
      ev.push({ t: 'momentum', value: shown });
    }
    settle(b, ev);
  }

  if (!b.over) endRound(b, ev);
  for (const u of living(b, 'ally')) Object.assign(u.mem, { last: u.mem.move ?? 0, pose: STANCE_IDS.indexOf(u.stance) });
  if (!b.over) beginRound(b, ev);
  if (!b.over && Math.floor(b.momentum) !== shown) ev.push({ t: 'momentum', value: Math.floor(b.momentum) });
  return ev;
}

/** 빠르기가 운에 따라 흔들리는 폭 */
const SWAY = 0.1;
/** 이번 턴에 움직이는 차례. 클수록 먼저다. 운에 따라 흔들리는 폭은 뺀 값이다 */
export const turnOf = (b: Battle, u: Unit, stance: StanceId, cmd?: Command): number => u.spd + STANCES[stance].order + rush(b, u, cmd);

/** 이 명령대로면 우리가 움직일 차례. 명령을 정하지 않은 사람은 보통 자세로 친다 */
export const lineOf = (b: Battle, orders: Record<string, Order>): string[] => {
  const speed = (u: Unit): number => turnOf(b, u, orders[u.uid]?.stance ?? 'normal', orders[u.uid]?.cmd);
  return living(b, 'ally').sort((a, c) => speed(c) - speed(a)).map((u) => u.uid);
};

function rush(b: Battle, u: Unit, cmd: Command | undefined): number {
  if (cmd?.kind === 'skill' && SKILLS[cmd.skill].swift && !has(u, 'stun')) return RUSH.swift;
  if (cmd?.kind === 'combo') return RUSH.combo;
  if (has(u, 'frost')) return RUSH.frost;
  if (u.mem.loot || u.mem.took) return RUSH.laden;
  if (u.mem.place) return RUSH.behind * u.mem.place;
  return b.round === 1 && u.arts.includes('quickfoot') ? RUSH.quickfoot : 0;
}

/** 실제로 한 일을 돌려준다. 맞을 때까지 기다리기로 했으면 null이다 */
function allyAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Command): Command | null {
  if (cmd.kind === 'flee') {
    ev.push({ t: 'act', uid: u.uid });
    flee(b, ev, u);
    return cmd;
  }
  if (cmd.kind !== 'combo') return heroAct(b, ev, u, cmd);
  ev.push({ t: 'act', uid: u.uid });
  const mate = unitOf(b, cmd.mate);
  if (ready(b, u, mate)) {
    const { downs } = b;
    if (castCombo(b, ev, u, mate, cmd.combo, cmd.target)) {
      mate.mem.acted = b.round;
      for (const x of [u, mate]) relish(b, ev, x, downs);
      return cmd;
    }
    ev.push({ t: 'log', text: '칠 상대가 보이지 않는다. 기세를 거두었다.', tone: 'plain' });
    return { kind: 'rest' };
  }
  // 짝이 그새 쓰러졌거나 굳었으면 혼자 친다
  return instead(b, ev, u, cmd.target);
}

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
    raise(ev, u, CHARMS.deathcoin.by);
    back = true;
  }
  return back;
}

function finish(b: Battle, ev: BattleEvent[], result: BattleResult): void {
  b.over = result;
  // 붙들고 있던 것이 독이나 화상에 쓰러져도 풀려난다
  for (const u of living(b, 'ally')) for (const s of ['gulped', 'wrapped', 'pinned'] as const) clearStatus(b, ev, u, s);
  if (result === 'win') {
    for (const u of living(b, 'enemy')) {
      u.gone = true;
      ev.push({ t: 'leave', uid: u.uid, ...(planted(u.mob!) ? { fades: true } : {}) });
    }
  }
  ev.push({ t: 'over', result });
}

/** 턴마다 저절로 돌아오는 마력 */
export const SEEP = 0.02;

function endRound(b: Battle, ev: BattleEvent[]): void {
  fallStars(b, ev);
  flit(b, ev);
  resent(b);
  settle(b, ev);
  if (b.over) return;
  const boss = bossUnit(b);
  for (const u of b.units) if (u.hp > 0 && !u.gone) linger(b, ev, u);
  // 상태가 줄기 전에 마무리해야, 턴 끝에 무너지거나 홀린 것도 적힌 턴만큼만 간다
  if (boss && boss.hp > 0) react(b, ev, boss, null);
  if (boss && boss.hp > 0) ruleOf(boss)?.dusk?.(b, ev, boss);
  for (const u of b.units) {
    if (u.hp <= 0 || u.gone) continue;
    climb(b, ev, u);
    restore(b, ev, u);
    nod(b, ev, u);
    if (!ripen(b, ev, u)) fade(b, ev, u);
    arise(ev, u);
    rekindle(ev, u);
  }
  chorus(b, ev);
  amass(b, ev);
  serve(b, ev);
  drift(b, ev);
  care(b, ev);
  coin(b, ev);
  if (boss && boss.hp > 0) {
    react(b, ev, boss, null);
    ruleOf(boss)?.end?.(b, ev, boss);
  }
  settle(b, ev);
}

/** 턴 끝에 한 사람이 다치고 되찾는 것. 화상과 독, 저절로 돌아오는 마력, 노리개, 미뤄 둔 것 */
function linger(b: Battle, ev: BattleEvent[], u: Unit): void {
  for (const s of ['burn', 'poison'] as const) {
    if (!has(u, s) || buried(u) || has(u, 'vajra')) continue;
    // 아군은 독과 화상만으로 쓰러지지 않는다
    lose(b, ev, u, tickOf(u, s), s, u.side === 'enemy');
  }
  if (u.hp <= 0) return;
  if (u.side === 'ally' && u.mp < u.maxMp) refill(ev, u, Math.max(1, u.maxMp * (SEEP + (u.arts.includes('manaflow') ? ARTS.manaflow.by : 0))));
  const { guards, draws } = charmOf(u) ?? {};
  if (guards && u.stance === 'guard' && !u.mem.shell) {
    u.mem.shell = 1;
    ev.push({ t: 'shell', uid: u.uid, left: 1 });
  }
  if (draws && u.stance === 'guard' && u.mp < u.maxMp) refill(ev, u, u.maxMp * draws);
  knit(b, ev, u);
  gutter(b, ev, u);
  repay(b, ev, u);
}

/** 졸린 채로 쉬거나 수비 자세로 있었으면 그대로 잠든다. 무적이거나, 방금 묶였다 풀려 버티는 사람은 잠들지 않는다 */
function nod(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (u.mem.lulled !== b.round || !has(u, 'drowsy') || has(u, 'steady') || has(u, 'vajra')) return;
  ev.push({ t: 'log', text: `${u.name}, 꾸벅꾸벅 졸다가 잠들었다`, tone: 'bad' });
  u.mem.slept = b.round;
  stun(ev, u, 1);
}

/** 저절로 아무는 적. 곁에 선 것만큼 아무는 왕도 있다. 이번 턴에 불에 데었으면 아물지 않는다 */
function knit(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!u.mob || seared(b, u)) return;
  const { trait, feeds = 0 } = MOBS[u.mob];
  const share = (trait?.id === 'regen' ? TRAITS.regen.by : 0) + feeds * (living(b, u.side).length - 1);
  if (share > 0) mend(ev, u, u.maxHp * share, { by: u.uid });
}

/** 미뤄 둔 피해와, 날이 다 된 부고가 돌아온다. 미룬 것만으로 쓰러지지는 않는다 */
function repay(b: Battle, ev: BattleEvent[], u: Unit): void {
  const comes = (text: string, amount: number, kills: boolean): void => {
    ev.push({ t: 'log', text: `${u.name}, ${text}`, tone: 'bad' });
    if (has(u, 'vajra')) ev.push({ t: 'block', uid: u.uid });
    else lose(b, ev, u, amount, 'hit', kills);
  };
  const { due = 0, put = 0 } = u.mem;
  if (due > 0 || put > 0) Object.assign(u.mem, { due: put, put: 0 });
  if (due > 0) comes('미뤄 둔 피해가 돌아왔다', due, false);
  if (u.status.doomed !== 1) return;
  ev.push({ t: 'due', uid: u.uid, status: 'doomed' });
  comes('부고에 적힌 날이 되었다!', u.maxHp * STATUSES.doomed.by, true);
}

/** 한 턴 전에 부른 별이 떨어진다 */
function fallStars(b: Battle, ev: BattleEvent[]): void {
  const due = b.pending.filter((p) => p.round <= b.round);
  b.pending = b.pending.filter((p) => p.round > b.round);
  for (const p of due) {
    const from = unitOf(b, p.from);
    const targets = living(b, 'enemy').filter((x) => !buried(x));
    if (targets.length === 0) continue;
    ev.push({ t: 'skill', uid: from.uid, skill: p.skill, targets: targets.map((x) => x.uid), lv: 1, echo: true });
    const { raw, elem } = SKILLS[p.skill].blow!;
    const { downs } = b;
    for (const x of targets) {
      const dealt = hurt(b, ev, { ...from, stance: 'normal' }, x, p.base, { kind: 'skill', raw, sure: true, elem, wide: true, bonus: true });
      if (dealt > 0 && x.hp > 0 && elem === 'fire') kindle(ev, from, bearer(b, x));
    }
    relish(b, ev, from, downs);
  }
}

/** 신선의 보살핌. 가장 다친 사람을 조금 고친다 */
function care(b: Battle, ev: BattleEvent[]): void {
  const by = living(b, 'ally').find((u) => u.arts.includes('care'));
  if (!by) return;
  const low = weakest(around(b, 'ally'))!;
  mend(ev, low, low.maxHp * ARTS.care.by, { by: by.uid });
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
