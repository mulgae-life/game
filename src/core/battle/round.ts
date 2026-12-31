import { STANCE_IDS, SKILLS } from '../../data/skills';
import { ARTS } from '../../data/classes';
import { habitOf, oddName } from '../../data/craft';
import { CHARMS, charmOf, wears } from '../../data/gear';
import { MOBS, numbTo, planted } from '../../data/mobs';
import { STATUSES } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { heroUnit, type Flags } from '../party';
import { chance, next, type Rng } from '../rng';
import type { Bag, Battle, BattleEvent, BattleResult, BossId, Buddy, CharmId, Command, Difficulty, FloorId, Hero, MobId, Order, SkillId, StatusId, Unit, WishKind } from '../types';
import { react, ruleOf, transform } from './bosses';
import { feed, pitchIn } from './buddy';
import { castCombo, ready } from './combos';
import { airyFirst, hurt, lose, mend, raise, refill, seared, tickOf, wishedAtk } from './damage';
import { amass, answer, arise, avenge, buck, chorus, clad, climb, conspire, drift, estrange, flutter, foeAct, grant, gutter, homing, huddle, pall, palled, planFoe, rebound, rebut, recall, regroup, rekindle, relay, resent, restore, ripen, serve, shape, sift, startle, takeStance, tally, weep } from './foes';
import { alone, charmed, heroAct, instead, kindle, relish, struggle, stun, thaw } from './heroes';
import { aftermath, connive, keptIn, trapped, unscoop, windDown } from './quirks';
import { elemOf, rackets, tinge } from './skills';
import { around, bearer, bossUnit, buried, canAct, caught, clearStatus, fallen, flit, freeLane, has, held, hitBy, living, mobUnit, moveNo, poised, seatOf, skillNo, spend, traitOf, unitOf, warns, weakest } from './state';
import { turnOf } from './turn';

// 싸움의 시작과 한 턴의 흐름

const FLEE = { base: 0.65, perSpeed: 0.03, least: 0.35, most: 0.95 };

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
  /** 호랑이굴에서 사람마다 더 단 노리개 */
  strung?: Record<string, CharmId[]>;
  yard?: Battle['yard'];
  /** 호랑이굴의 층이 정한 적의 레벨과 세기 */
  deep?: Battle['deep'];
  /** 몇째 적이 귀한 흰 것인지. 없으면 -1 */
  odd?: number;
  /** 적이 설 줄. 적지 않으면 몹마다 정해진 줄에 선다 */
  rows?: (0 | 1)[];
  /** 데리고 온 길동무와, 떡을 건네 데려올 수 있는 싸움인지 */
  buddy?: Buddy | null;
  feeds?: boolean;
}

export function startBattle(s: BattleSetup): Battle {
  const b: Battle = {
    rng: s.rng, floor: s.floor, loop: s.loop ?? 0, difficulty: s.difficulty ?? 'normal', boss: s.boss ?? null, ambush: s.ambush ?? false,
    self: s.boss ?? null, round: 0, units: [], bag: s.bag, momentum: s.momentum ?? 0, pending: [], helpers: s.helpers ?? 0, friends: s.friends ?? [], dragon: s.dragon ?? false, tired: s.tired ?? 0, over: null, nextUid: 1, coins: 0, slain: [], downs: 0, landed: [], line: [], went: [], prior: null, hue: null,
    wish: s.wish ?? null, growth: {}, purse: s.purse ?? 0, yard: s.yard ?? null, deep: s.deep ?? null, law: null,
    buddy: s.buddy ?? null, feeds: s.feeds ?? false, tamed: [],
  };
  for (const h of s.heroes) {
    const u = heroUnit(h, s.flags, s.strung?.[h.uid]);
    // 쓰러진 채 들어오지 않게 한다
    if (u.hp <= 0) u.hp = 1;
    u.lane = freeLane(b, 'ally', u.row);
    u.atk = wishedAtk(b, u.atk);
    if (b.wish === 'def') u.mem.shelter = 1;
    b.units.push(u);
    b.growth[u.uid] = { cls: h.cls, weapon: h.weapon, armor: h.armor, forge: { ...h.forge }, charm: h.charm, mastery: h.mastery };
  }
  for (const [i, mob] of s.mobs.entries()) {
    const row = s.rows?.[i] ?? MOBS[mob].row;
    const u = mobUnit(b, mob, row, freeLane(b, 'enemy', row));
    if (mob === 'bulgasari' && s.mended) u.form = 1;
    if (i === s.odd) {
      u.mem.odd = 1;
      u.name = oddName(mob);
    }
    b.units.push(u);
    ruleOf(u)?.begin?.(b, u);
  }
  // 노리개의 끈을 푸는 적이 있으면, 시작할 때 듣는 노리개도 듣지 않는다
  pall(b, []);
  for (const u of living(b, 'ally')) {
    // 겨울잠 이불을 쓰면 숨은 채 시작한다
    if (wears(u, 'gamtu')) u.status.hide = CHARMS.gamtu.turns;
    if (habitOf(u, 'husk')) u.mem.shell = 1;
    const { opens } = charmOf(u) ?? {};
    if (opens) for (const x of living(b, 'enemy').map((f) => bearer(b, f)).filter((f) => !numbTo(f.mob, opens.status))) x.status[opens.status] = Math.max(x.status[opens.status] ?? 0, opens.turns);
  }
  // 처음의 예고는 화면이 열릴 때 그대로 그려지므로 사건으로 알리지 않는다
  beginRound(b, []);
  return b;
}

/** 적이 자세와 행동을 정한다. 플레이어는 이 예고를 보고 고른다 */
function beginRound(b: Battle, ev: BattleEvent[]): void {
  b.round += 1;
  b.landed = [];
  b.prior = null;
  for (const u of living(b, 'ally')) {
    delete u.mem.still;
    const husk = habitOf(u, 'husk');
    if (husk > 0 && b.round > 1 && (b.round - 1) % husk === 0 && !u.mem.shell) {
      u.mem.shell = 1;
      ev.push({ t: 'habit', uid: u.uid, habit: 'husk' }, { t: 'shell', uid: u.uid, left: 1 });
    }
    // 이번 턴에 또 맞아도, 지난 턴에 수비로 맞은 덕은 남는다
    u.mem.warm = Number(u.mem.bided === b.round - 1);
    u.mem.dawn = Number(u.arts.includes('daybreak') && b.round % ARTS.daybreak.turns === 0);
    if (u.mem.dawn) ev.push({ t: 'art', uid: u.uid, art: 'daybreak' }, { t: 'log', text: `새벽이다! ${u.name}, ${u.slots.some((id) => SKILLS[id].mpShare) ? '모두 태우는 기술 말고는 ' : ''}마력이 들지 않는다.`, tone: 'gold' });
  }
  // 주인이 다른 적의 머리 위에 예고를 띄우기도 하므로 먼저 모두 비운다
  for (const u of living(b, 'enemy')) {
    Object.assign(u, { counters: 0, tell: null });
    // 지난 턴에 부른 이름은 이번 턴에는 부르지 않은 것이다
    if (u.mem.victim !== undefined) Object.assign(u.mem, { hail: u.mem.victim, victim: 0 });
    recall(u);
    // 되감기면 돌아갈 자리
    u.mem.was = u.hp;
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
  if (caught(b)) return;
  conspire(b, ev);
  connive(b, ev);
}

export function resolveRound(b: Battle, orders: Record<string, Order>): BattleEvent[] {
  if (b.over) throw new Error('이미 끝난 전투입니다');
  const ev: BattleEvent[] = [];
  // 연습은 한 사람만 그만두어도 그 자리에서 끝난다
  if (b.yard && Object.values(orders).some((o) => o.cmd.kind === 'flee')) {
    finish(b, ev, 'flee');
    return ev;
  }
  // 예고는 싸우는 동안 바뀌므로, 명령을 고를 때 보이던 경고를 적어 둔다
  for (const f of living(b, 'enemy')) if (warns(f)) f.mem.warned = b.round;
  const cmds = new Map<string, Command>();
  /** 합격기에 함께 나서느라 제 차례를 쓰는 사람 */
  let partner: string | null = null;
  for (const u of living(b, 'ally')) {
    const o = orders[u.uid];
    if (!o) throw new Error(`명령이 빠졌습니다: ${u.name}`);
    u.stance = poised(u) ? o.stance : 'normal';
    if (poised(u)) u.mem.posed = b.round;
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
    u.mem.still = own && !has(u, 'charm') && (cmd.kind === 'rest' || cmd.kind === 'item' || cmd.kind === 'feed') ? 1 : 0;
  };
  // 도중에 일어나도 이번 턴에는 차례가 없다
  for (const u of fallen(b, 'ally')) Object.assign(u.mem, { move: 0, passed: b.round });
  for (const uid of cmds.keys()) note(unitOf(b, uid));

  const lord = bossUnit(b);
  const sway = lord && ruleOf(lord)?.steady ? 0 : SWAY;
  const speed = new Map(b.units.map((u) => [u.uid, turnOf(b, u, u.stance, cmds.get(u.uid)) + u.spd * sway * (2 * next(b.rng) - 1)]));
  const line = b.units.filter((u) => u.hp > 0 && !u.gone).sort((a, c) => speed.get(c.uid)! - speed.get(a.uid)!);
  b.line = line.filter((u) => u.side === 'ally').map((u) => u.uid);
  b.went = [];
  if (lord) ruleOf(lord)?.opens?.(b, lord, Object.fromEntries([...cmds].map(([uid, cmd]) => [uid, { stance: unitOf(b, uid).stance, cmd }])));
  let shown = Math.floor(b.momentum);

  for (const u of line) {
    if (b.over) break;
    u.mem.passed = b.round;
    // 제 차례에 아무것도 못 하면 수를 쓴 것이 아니다
    if (u.side === 'ally' && (!canAct(u) || has(u, 'charm'))) u.mem.move = 0;
    /** 쓰러졌지만 하려던 일을 마저 하려는지 */
    const undone = u.mem.undone === b.round;
    if ((u.hp <= 0 && !undone) || u.gone || u.uid === partner) continue;
    // 쓰러진 것이 하던 일을 마치는 동안에는 칠 적이 없다. 이긴 것이나 같으므로 더 나서지 않는다
    if (u.side === 'ally' && living(b, 'enemy').length === 0) continue;
    if (has(u, 'stun')) {
      const why = u.mem.slept === b.round - 1 ? '깊이 잠들어' : u.mem.iced === b.round - 1 ? '꽁꽁 얼어' : u.mem.sweeps === b.round - 1 ? '조각을 줍느라' : '몸이 굳어';
      ev.push({ t: 'log', text: `${u.name}, ${why} 움직이지 못한다`, tone: u.side === 'ally' ? 'bad' : 'plain' });
      continue;
    }
    if (has(u, 'sprawled')) continue;
    let done: Command | null = null;
    /** 이 일에 나선 사람들. 합격기면 둘이다 */
    let who = [u];
    const before = b.landed.length;
    const at = ev.length;
    u.mem.acted = b.round;
    if (traitOf(u)?.id === 'mirage') shape(ev, u, 0);
    if (held(u)) struggle(b, ev, u);
    else if (has(u, 'charm')) charmed(b, ev, u);
    else if (u.side === 'enemy') {
      const rule = ruleOf(u);
      if (rule) rule.act(b, ev, u);
      else foeAct(b, ev, u);
    } else {
      const cmd = cmds.get(u.uid)!;
      done = allyAct(b, ev, u, cmd);
      if (done?.kind === 'combo') who = [u, unitOf(b, done.mate)];
      // 칠 적이 없어 거둔 것은 나선 것이 아니다
      if (done && u.mem.spared !== b.round) {
        for (const x of who) b.went.push({ uid: x.uid, cmd: done });
        b.prior = { uid: u.uid, cmd: done };
        tinge(b, who, done);
      }
      if (done && skillNo(u.mem.move ?? 0)) Object.assign(u.mem, { [`tried${u.mem.move}`]: 1, wrote: u.mem.move });
      if (u.mem.dozy && (done?.kind === 'rest' || u.stance === 'guard')) u.mem.lulled = b.round;
      // 함께 나서지 못했으면 짝은 제 할 일을 한다
      if (cmd.kind === 'combo' && done?.kind !== 'combo') {
        partner = null;
        note(unitOf(b, cmd.mate));
      }
    }
    if (undone) lay(ev, u);
    if (!b.over) {
      if (done) thaw(b, ev, who, done);
      if (done && elemOf(done) === 'fire') flutter(b, ev, u);
      if (u.side === 'ally') avenge(b, ev, u, hitBy(b, u, before));
      buck(b, ev, u);
      trapped(b, ev, u, at, done);
      aftermath(b, ev, u, before);
      weep(b, ev);
      rebound(b, ev, u);
      if (done && rackets(done)) startle(b, ev);
      react(b, ev, u, done);
      regroup(b, ev);
      rebut(b, ev, u.side === 'ally' ? u : riposter(b, before));
      sift(b, ev, healedIn(b, ev, at));
      if (done && done.kind !== 'rest') tally(b, ev, who);
      // 닿는 적이 없어 치지 못했으면 대답한 것이 아니다
      if (done && ev.slice(at).some((e) => e.t === 'combo' || ((e.t === 'melee' || e.t === 'skill') && e.uid === u.uid))) answer(b, ev, who, done);
    }
    savor(b, ev);
    if (Math.floor(b.momentum) !== shown) {
      shown = Math.floor(b.momentum);
      ev.push({ t: 'momentum', value: shown });
    }
    settle(b, ev);
  }

  if (!b.over) endRound(b, ev);
  // 눈이 밝은 사람은 저를 때린 적을 새겨 둔다
  for (const u of living(b, 'ally')) if (u.arts.includes('longeye')) for (const l of b.landed) if (l.to === u.uid && !l.bonus) u.mem[`wrong:${seatOf(b, unitOf(b, l.by))}`] = b.round;
  for (const u of living(b, 'ally')) Object.assign(u.mem, { last: u.mem.move ?? 0, pose: STANCE_IDS.indexOf(u.stance), ran: u.stance === 'assault' && hitBy(b, u, 0).length > 0 && b.went.some(({ uid, cmd }) => uid === u.uid && cmd.kind !== 'combo') ? 1 : 0 });
  if (!b.over) beginRound(b, ev);
  if (!b.over && Math.floor(b.momentum) !== shown) ev.push({ t: 'momentum', value: Math.floor(b.momentum) });
  return ev;
}

/** 빠르기가 운에 따라 흔들리는 폭 */
const SWAY = 0.1;
/** 하려던 일을 마치고 눕는다 */
function lay(ev: BattleEvent[], u: Unit): void {
  delete u.mem.undone;
  u.status = {};
  ev.push({ t: 'down', uid: u.uid });
}

/** 부적의 벼락으로 적을 쓰러뜨린 사람의 노리개도 듣는다. 적이 나선 동안의 일이라 그 일이 끝난 뒤에 듣는다 */
function savor(b: Battle, ev: BattleEvent[]): void {
  for (const u of b.units) {
    if (u.mem.thundered === undefined) continue;
    delete u.mem.thundered;
    relish(b, ev, u, -1);
  }
}

/** 실제로 한 일을 돌려준다. 맞을 때까지 기다리기로 했으면 null이다 */
function allyAct(b: Battle, ev: BattleEvent[], u: Unit, cmd: Command): Command | null {
  if (cmd.kind === 'flee') {
    ev.push({ t: 'act', uid: u.uid });
    flee(b, ev, u);
    return cmd;
  }
  if (cmd.kind === 'feed') {
    ev.push({ t: 'act', uid: u.uid });
    feed(b, ev, u, cmd.target);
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

/** 주인이 쓰러지면 불려 온 것들은 흩어진다. 쓰러지고도 할 일이 남은 것이 있으면 그것까지 기다린다 */
function won(b: Battle): boolean {
  const boss = bossUnit(b);
  return (living(b, 'enemy').length === 0 && !b.units.some((u) => u.mem.undone)) || (boss !== null && boss.hp <= 0);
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
  // 쓰러진 사람에게는 상태가 남지 않아, 끈을 푸는 적이 있는지 따로 본다
  if (palled(b, 'unstring')) return false;
  for (const u of fallen(b, 'ally')) {
    if (!wears(u, 'deathcoin') || !spend(u, 'deathcoin')) continue;
    ev.push({ t: 'log', text: `${u.name}, 노잣돈을 치르고 돌아왔다`, tone: 'gold' });
    raise(ev, u, CHARMS.deathcoin.by);
    back = true;
  }
  if (back) pall(b, ev);
  return back;
}

function finish(b: Battle, ev: BattleEvent[], result: BattleResult): void {
  b.over = result;
  for (const u of b.units) if (u.mem.undone) lay(ev, u);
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

/** at번째 타격부터 마지막으로 되받아친 우리 편 */
const riposter = (b: Battle, at: number): Unit | undefined => b.landed.slice(at).map((x) => unitOf(b, x.by)).filter((x) => x.side === 'ally').at(-1);
/** at번째 사건부터 우리가 되찾은 체력을 모두 더한 것. 쓰러졌다가 일어난 체력도 든다 */
const healedIn = (b: Battle, ev: readonly BattleEvent[], at: number): number => ev.slice(at).reduce((n, e) => n + ((e.t === 'heal' || e.t === 'revive') && unitOf(b, e.uid).side === 'ally' ? (e.t === 'heal' ? e.amount : e.hp) : 0), 0);

/** 턴마다 저절로 돌아오는 마력 */
export const SEEP = 0.02;

function endRound(b: Battle, ev: BattleEvent[]): void {
  const at = ev.length;
  fallStars(b, ev);
  if (!won(b)) pitchIn(b, ev);
  // 길동무가 건 것은 돌려줄 사람이 싸움터에 없다
  rebut(b, ev);
  homing(b, ev);
  savor(b, ev);
  flit(b, ev);
  resent(b);
  settle(b, ev);
  if (b.over) return;
  const boss = bossUnit(b);
  /** 막 둔갑한 턴에는 새 규칙이 턴 끝에 하는 일을 거른다 */
  const rule = (): ReturnType<typeof ruleOf> => (boss && boss.hp > 0 && boss.mem.turned !== b.round ? ruleOf(boss) : null);
  for (const u of b.units) if (u.hp > 0 && !u.gone) linger(b, ev, u);
  clad(b, ev);
  relay(b, ev);
  grant(b, ev);
  windDown(b, ev);
  // 상태가 줄기 전에 마무리해야, 턴 끝에 무너지거나 홀린 것도 적힌 턴만큼만 간다
  if (boss && boss.hp > 0) react(b, ev, boss, null);
  rule()?.dusk?.(b, ev, boss!);
  // 그러다 쓰러졌으면 턴 끝의 나머지 일은 벌어지지 않는다
  if (boss && boss.hp <= 0) return settle(b, ev);
  for (const u of b.units) {
    if (u.hp <= 0 || u.gone) continue;
    climb(b, ev, u);
    restore(b, ev, u);
    nod(b, ev, u);
    stiffen(b, ev, u);
    if (!ripen(b, ev, u)) fade(b, ev, u);
    arise(ev, u);
    rekindle(ev, u);
  }
  chorus(b, ev);
  amass(b, ev);
  huddle(b, ev);
  serve(b, ev);
  estrange(b, ev);
  drift(b, ev);
  // 굳었던 것이 풀리면 다시 우리를 덮는다
  pall(b, ev);
  care(b, ev);
  coin(b, ev);
  sift(b, ev, healedIn(b, ev, at));
  if (boss && boss.hp > 0) {
    react(b, ev, boss, null);
    rule()?.end?.(b, ev, boss);
    // 둔갑한 턴에 맞은 것을 새 모습이 다음 턴까지 세지 않는다
    if (boss.mem.turned === b.round) boss.mem.struck = 0;
    transform(b, ev, boss, true);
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
  const heals = habitOf(u, 'mend');
  if (heals > 0) mend(ev, u, u.maxHp * heals, { by: u.uid });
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

/** 한기가 다 찬 사람이 얼어붙는다. 무적이거나, 방금 묶였다 풀려 버티는 사람은 얼지 않는다 */
function stiffen(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!has(u, 'chilled') || (u.mem.chilled ?? 0) < TRAITS.chiller.turns || has(u, 'steady') || has(u, 'vajra')) return;
  clearStatus(b, ev, u, 'chilled');
  ev.push({ t: 'log', text: `${u.name}, 온몸이 꽁꽁 얼었다`, tone: 'bad' });
  u.mem.iced = b.round;
  stun(ev, u, 1);
}

/** 저절로 아무는 적. 곁에 선 것만큼 아무는 왕도 있다. 이번 턴에 불에 데었으면 아물지 않는다 */
function knit(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (!u.mob || seared(b, u)) return;
  const { trait, feeds = 0 } = MOBS[u.mob];
  const share = (trait?.id === 'regen' ? TRAITS.regen.by : 0) + feeds * (living(b, u.side).length - 1);
  if (share > 0) mend(ev, u, u.maxHp * share, { by: u.uid });
}

/** 미뤄 둔 피해와, 날이 다 된 부고가 돌아온다. 우리는 미룬 것만으로 쓰러지지 않는다. 숨거나 뻗은 것은 다시 나온 뒤에 아파한다 */
function repay(b: Battle, ev: BattleEvent[], u: Unit): void {
  if (buried(u)) return;
  const comes = (text: string, amount: number, kills: boolean): void => {
    ev.push({ t: 'log', text: `${u.name}, ${text}`, tone: 'bad' });
    if (has(u, 'vajra')) ev.push({ t: 'block', uid: u.uid });
    else lose(b, ev, u, amount, 'hit', kills);
  };
  const { due = 0, put = 0 } = u.mem;
  if (due > 0 || put > 0) Object.assign(u.mem, { due: put, put: 0 });
  if (due > 0 && u.side === 'enemy') ev.push({ t: 'quirk', uid: u.uid, trait: 'late' });
  if (due > 0) comes(u.side === 'enemy' ? '뒤늦게 아파한다!' : '미뤄 둔 피해가 돌아왔다', due, u.side === 'enemy');
  if (u.hp <= 0) return;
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
    // 부르고 쓰러진 사람에게는 상태가 남지 않아, 끈이 풀린 동안인지 따로 본다
    const by = from.hp <= 0 && palled(b, 'unstring') ? { ...from, status: { unstrung: 1 } } : from;
    for (const x of airyFirst(targets)) {
      const dealt = hurt(b, ev, by, x, p.base, { kind: 'skill', raw, sure: true, elem, wide: true, sweep: true, bonus: true, pose: 'normal' });
      if (dealt > 0 && x.hp > 0 && elem === 'fire') kindle(ev, from, bearer(b, x));
    }
    relish(b, ev, from, downs);
    rebut(b, ev, from);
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
  // 지워진 기술은 다음 턴에 쓰지 못한다. 물린 턴에 고른 것은 그대로 나간다
  const wiped = u.mem.wiped === undefined ? undefined : skillNo(u.mem.wiped);
  delete u.mem.wiped;
  if (wiped) u.cooldown[wiped] = Math.max(u.cooldown[wiped] ?? 0, TRAITS.rub.turns + 1);
  /** 선공으로 때린 턴에는 더 빨리 돌아온다 */
  const skips = u.arts.includes('skipthree') && u.stance === 'first' && hitBy(b, u, 0).length > 0 ? ARTS.skipthree.by : 0;
  for (const key of Object.keys(u.cooldown) as SkillId[]) {
    // 소쿠리에 담긴 기술은 기다림이 줄지 않는다
    if (keptIn(u, key)) continue;
    const left = (u.cooldown[key] ?? 0) - 1 - skips;
    if (left > 0) u.cooldown[key] = left;
    else delete u.cooldown[key];
  }
  const { renews } = charmOf(u) ?? {};
  if (!renews || b.round % renews !== 0 || Object.keys(u.cooldown).length === 0) return;
  u.cooldown = {};
  unscoop(u);
  ev.push({ t: 'log', text: `${u.name}, 기다리던 기술이 모두 돌아왔다`, tone: 'good' });
}
