import { FEED } from '../../data/buddies';
import { ARTS } from '../../data/classes';
import { habitOf } from '../../data/craft';
import { charmOf } from '../../data/gear';
import { ITEMS } from '../../data/items';
import { MOBS } from '../../data/mobs';
import type { LinkDef } from '../../data/links';
import { COMBOS, MOB_SKILLS, SKILLS, masteryBoost, raisedAt } from '../../data/skills';
import { statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { aftermath, aimable, answer, borrowed, cleaves, otherOf, brighten, catches, envenom, fangOnce, around, avengers, backOf, buckers, bearer, besides, bestow, blockedBy, blowAway, blotted, blowsOf, bossUnit, bruise, burning, burstBy, canAct, casts, clad, clearStatus, clearUp, coat, comboHeal, coolOf, crack, dazesOn, dive, duck, ducks, elemOf, endure, evades, felt, lunges, pounces, ruleOf, seatOf, tooSoon, trapFor, untie, expose, extrasOf, face, fallen, favored, feasted, flinch, flips, flit, flowOf, foil, fold, force, grant, has, healPower, hitBy, holdsOn, hpSpend, inksOn, interrupt, itemTargets, karmaTo, lasting, leave, leftover, lend, letBe, lineOf, lineUp, linksOn, living, mark, masteryLv, mended, moveNo, mpSpend, nextInLine, pall, pierced, plainDamage, plummet, poised, pop, poured, pressed, quell, rackets, raise, reachable, react, readerOf, recoil, refill, relay, relish, ogle, portions, rebut, resent, ripple, routeOf, roves, rung, seen, seethe, setStatus, sift, sizzle, skillTargets, smear, snatch, spares, spend, spill, sprawl, sprawls, spread, sprung, stands, startled, steadily, sting, stockOf, strays, talisman, tally, thaw, traitOf, transform, tumble, turnOf, unearth, unhook, unitOf, wager, wash, watched, weakest, wooed, REST_GAIN, SURE, SWING_GAIN, feedable, munch, sniff, tinge, weep, wafts, waitOf } from '../battle';
import type { Battle, BattleEvent, Command, Elem, Order, StanceId, Unit } from '../types';

// 앞사람이 정한 일이 벌어진 뒤를 그려 본다. 규칙의 함수를 규칙과 같은 차례로 불러, 그린 것이 실제와 어긋나지 않게 한다

export type Orders = Record<string, Order>;
/** 이 사람의 명령을 뺀 나머지 */
export const without = (given: Orders, uid: string): Orders => {
  const { [uid]: _, ...rest } = given;
  return rest;
};
/** 합격기에 함께 나서느라 제 차례를 쓰는 사람. 합격기는 한 턴에 한 번뿐이다 */
export const partnerIn = (given: Orders): string | undefined => Object.values(given).map((o) => o.cmd).find((c) => c.kind === 'combo')?.mate;

export interface Sketch {
  /** 지금의 싸움 */
  now: Battle;
  /** 내 차례가 왔을 때의 싸움. 나보다 늦게 움직이는 사람이 할 일은 아직 벌어지지 않았다 */
  turn: Battle;
  /** 다른 사람들이 정한 일을 모두 끝낸 싸움. 나보다 늦게 움직이는 사람이 거는 상태와 거는 체력은 내가 움직일 때 아직 없으므로 넣지 않는다. 적이 움직이기 전에 확실히 거는 마비와 겁만 넣는다 */
  b: Battle;
  /** 내 차례가 왔을 때 적마다 남아 있을 체력. 앞사람의 피해를 적게 잡아, 이것까지 깎으면 확실히 쓰러진다 */
  onTurn: Map<string, number>;
  /** 때리기로 한 적이 맞기 전에 먼저 움직일 확률 */
  slip: Map<string, number>;
}

/** 명령 하나를 그리는 동안 함께 보는 것 */
interface Deed extends Omit<Sketch, 'turn'> {
  u: Unit;
  stance: StanceId;
  cmd: Command;
  /** 나보다 먼저 움직이는지 */
  ahead: boolean;
  /** 규칙의 함수가 내는 사건. 보여 줄 데가 없어 버린다 */
  ev: BattleEvent[];
  /** 산삼 잎이나 실뭉치를 치거나 불길을 끄는 것처럼, 왕이 곧바로 반응하는 일을 했는지 */
  stirs: boolean;
}

/** 이 명령을 고른 사람이 than보다 먼저 움직일 확률. 차례는 턴이 시작될 때의 모습으로 한 번만 정해지므로 그려 본 싸움이 아니라 지금의 싸움으로 셈한다. plan은 than이 이미 정한 일이다 */
export function leads(now: Battle, u: Unit, stance: StanceId, cmd: Command, than: Unit, plan?: Order): number {
  const [a, c] = [unitOf(now, u.uid), unitOf(now, than.uid)];
  const gap = turnOf(now, a, stance, cmd) - turnOf(now, c, plan?.stance ?? seen(c).stance, plan?.cmd);
  return Math.max(0, Math.min(1, 0.5 + gap / (0.2 * (a.spd + c.spd))));
}

/** 인과응보를 익힌 도사가 이만큼 고칠 때 그 적이 입는 피해 */
export const karma = (b: Battle, u: Unit, to: Unit, healed: number, { stance, cmd }: Order): number =>
  ducks(b, u, to) || tooSoon(b, u, to, cmd, stance) ? 0 : felt(to, plainDamage(b, u, to, healed * ARTS.karma.by, { kind: 'skill', raw: true, bonus: true }, stance));

/** mine은 내가 하려는 일이다. 누구보다 먼저 움직이는지를 셈하는 데만 쓴다 */
export function foresee(now: Battle, me: Unit, given: Orders, mine: Order): Sketch {
  // 통째로 베껴 그린다. 난수도 따로 굴러 진짜 싸움은 그대로다
  const b = structuredClone(now);
  // 아직 정하지 않은 사람과 자세를 잡지 못하는 사람은 보통 자세로 친다. 지난 턴의 자세는 이번 턴과 상관없다
  for (const u of b.units) if (u.side === 'ally') u.stance = (poised(u) && given[u.uid]?.stance) || 'normal';
  b.prior = null;
  // 맨 앞이나 맨 뒤의 사람을 노리는 적이 있어, 내가 설 자리까지 넣어 줄을 세운다
  b.line = lineOf(now, { ...given, [me.uid]: mine });
  const lord = bossUnit(b);
  if (lord) ruleOf(lord)?.opens?.(b, lord, { ...given, [me.uid]: mine });
  const k: Omit<Sketch, 'turn'> = { now, b, onTurn: new Map(living(now, 'enemy').map((f) => [f.uid, f.hp])), slip: new Map() };
  const mySpeed = turnOf(now, me, mine.stance, mine.cmd);
  // 합격기에 따라나선 사람이 따로 골라 둔 일은 벌어지지 않는다
  const partner = partnerIn(given);
  const acts = Object.entries(given).filter(([uid]) => uid !== me.uid && uid !== partner)
    .map(([uid, { stance, cmd }]) => ({ u: unitOf(b, uid), stance, cmd, speed: turnOf(now, unitOf(now, uid), stance, cmd) }))
    .sort((x, y) => y.speed - x.speed);
  const play = (ahead: boolean): void => {
    for (const { u, stance, cmd, speed } of acts) if (speed > mySpeed === ahead && canAct(u) && !has(u, 'charm')) steadily(u, () => happen({ ...k, u, stance, cmd, ahead, ev: [], stirs: false }));
  };
  play(true);
  /** 맨 나중에 움직이면 더 아프게 때리는 노리개를 달았는지. 그러면 누가 이미 움직였는지까지 적어 둔다 */
  const trails = charmOf(me)?.trails !== undefined;
  // 나보다 늦은 사람이 없으면 두 싸움은 같다
  const turn = trails || acts.some((x) => x.speed <= mySpeed) ? structuredClone(b) : b;
  if (trails) {
    for (const { u, cmd, speed } of acts) if (speed > mySpeed) for (const uid of cmd.kind === 'combo' ? [u.uid, cmd.mate] : [u.uid]) unitOf(turn, uid).mem.acted = b.round;
    // 누가 일으켜도 이번 턴에는 차례가 없다
    for (const x of fallen(now, 'ally')) unitOf(turn, x.uid).mem.passed = b.round;
  }
  play(false);
  return { ...k, turn };
}

/** 고른 기술을 앞사람의 일로 못 쓰게 됐으면 규칙대로 기본 공격으로 바꾼다. 마력이 다 찬 주술사의 운기가 그렇다. 반격 자세여도 기다리지 않고 나서서 치므로 보통 자세로 셈한다 */
function settle(d: Deed): Deed {
  const { b, u, stance, cmd } = d;
  if (cmd.kind !== 'skill' || blockedBy(b, u, cmd.skill) === null) return d;
  const near = aimable(b, u, 'near');
  const others = near.filter((x) => !letBe(b, x));
  // 고른 적에게 닿지 않으면 다른 적을 친다. 여럿이면 누구일지 알 수 없어, 저를 겨눈 것으로 적어 아무도 다치지 않게 둔다
  const to = near.find((x) => x.uid === cmd.target) ?? (others.length === 1 ? others[0]! : u);
  return { ...d, stance: stance === 'counter' ? 'normal' : stance, cmd: { kind: 'attack', target: to.uid } };
}

function happen(deed: Deed): void {
  const d = settle(deed);
  const { b, u, stance, cmd, ahead, ev } = d;
  // 어지러운 사람이 누구를 칠지는 알 수 없다
  if (strays(b, u, cmd)) return;
  /** 이번 턴에 실제로 하는 일. 반격 자세로 기다리는 것은 움직인 것이 아니다 */
  const done = cmd.kind === 'attack' && stance === 'counter' ? null : cmd;
  const crew = cmd.kind === 'combo' ? [u, unitOf(b, cmd.mate)] : [u];
  const { downs } = b;
  const before = b.landed.length;
  /** 복조리가 걸러 갈 몫을 재려고 적어 둔 우리의 체력 */
  const were = b.units.filter((x) => x.side === 'ally').map((x) => ({ x, hp: x.hp }));
  const reader = readerOf(b, u, { stance, cmd });
  const king = bossUnit(b);
  // 맨 나중에 움직이는 왕에게는 나보다 늦은 사람의 일도 제때 듣는다
  if (king && (ahead || king.mem.looms) && LIVELY.some((kind) => kind === MOBS[king.mob!].rule?.kind)) d.stirs = true;
  if (cmd.kind === 'attack') {
    const to = aimable(b, u, 'near').find((x) => x.uid === cmd.target);
    // 반격 자세면 맞을 때까지 기다린다
    if (to && stance !== 'counter') swing(d, cmd, to);
  } else if (cmd.kind === 'rest') {
    refill(d.ev, u, u.maxMp * REST_GAIN);
    clearStatus(b, ev, u, 'sealed');
    const { resting } = charmOf(u) ?? {};
    if (resting) for (const x of around(b, 'ally')) lift(x, x.maxHp * resting);
  } else if (cmd.kind === 'item') use(d, cmd);
  // 받아먹고 따라올지는 알 수 없어, 안 따라온 것으로 본다. 동료가 이것을 보고 다른 적부터 친다
  else if (cmd.kind === 'feed') {
    const to = feedable(b).find((x) => x.uid === cmd.target);
    if (to) {
      b.bag[FEED.item] -= 1;
      munch(b, to);
    }
  }
  else if (cmd.kind === 'combo') together(d, cmd);
  else if (cmd.kind === 'skill') cast(d, cmd);
  if (done) {
    b.prior = { uid: u.uid, cmd: done };
    tinge(b, crew, done);
  }
  for (const x of crew) {
    const { hide } = x.status;
    relish(b, d.ev, x, downs);
    // 먼저 움직일 수 있는 적은 다시 숨기 전에 때린다
    if (hide === undefined && has(x, 'hide') && !outruns(d)) delete x.status.hide;
  }
  if (reader) parried(d, reader);
  thaw(b, ev, crew, cmd);
  if (elemOf(cmd) === 'fire') flutter(d);
  if (ahead) {
    revenge(d, hitBy(b, u, before));
    kicked(d);
    habits(d, crew, done, before);
    weep(b, d.ev);
    bounce(d);
  }
  if (rackets(cmd)) scatter(d);
  douse(d);
  if (d.stirs) stir(d, done);
  turnInto(d);
  // 꾀인 사람은 나보다 늦게 붙잡아도 턴이 끝나기 전이면 된다
  const who = wooed(b);
  if (who && holdsOn(u, cmd, who)) clearStatus(b, ev, who, 'beckoned');
  if (ahead) {
    flit(b, ev);
    untie(b, ev);
    plummet(b, ev);
    resent(b);
    clearUp(b, ev);
  }
  clad(b, ev);
  relay(b, ev);
  wish(d);
  pall(b, ev);
  rebut(b, ev, u);
  strain(d, were.reduce((n, { x, hp }) => n + Math.max(0, x.hp - hp), 0));
  if (done && done.kind !== 'rest') tally(b, ev, crew);
  if (done) answer(b, ev, crew, done);
  // 줄의 맨 앞이 움직이기 전에 멈추면 뒤의 것들은 이번 턴을 쉰다
  const { head } = lineUp(b);
  if (head && intime(d, head)) tumble(b, ev);
}

/** 맞거나 나을 때마다 곧바로 달라지는 왕 */
const LIVELY = ['beat', 'hoard', 'tie', 'hex', 'loan', 'climb', 'program', 'redlight', 'avalanche', 'stars', 'patch', 'boast', 'guises', 'fetch', 'oracle'] as const;

/** 불을 본 불나방들이 몸을 던지고 진다. 이것으로 쓰러지는 것까지는 그리지 않는다 */
function flutter(d: Deed): void {
  for (const f of living(d.b, 'enemy')) {
    const hit = dive(d.b, f, d.u);
    if (!hit) continue;
    if (d.ahead) hit.to.hp = Math.max(1, hit.to.hp - hit.n);
    land(d, f, 0, { all: true, fades: true, burst: f.hp, back: false });
  }
}

/** 읽힌 수로 치거나 겨루는 데에 끼어들었다. 되받아 맞고, 왕은 처음부터 다시 센다 */
function parried({ b, u, ev }: Deed, by: Unit): void {
  const { rule } = MOBS[by.mob!];
  if (rule?.kind !== 'duel' && rule?.kind !== 'bout') return;
  by.mem[rule.kind === 'duel' ? 'caught' : 'cut'] = 1;
  suffer(ev, u, rule.kind === 'duel' ? plainDamage(b, by, u, by.atk * rule.riposte, { kind: 'hit' }) : flowOf(b, by, rule, u));
}
/** 앞사람이 되받아 맞는다. 이것으로 쓰러지는 것까지는 그리지 않는다 */
const suffer = (ev: BattleEvent[], u: Unit, n: number): void => {
  if (has(u, 'vajra')) return;
  u.hp = Math.max(1, u.hp - n);
  if (n > 0) crack(ev, u);
};
/** 곁의 적을 때린 사람을 가물치가 되문다 */
function revenge({ b, u, ev }: Deed, hit: string[]): void {
  for (const f of avengers(b, u, hit)) {
    f.mem.bit = b.round;
    suffer(ev, u, plainDamage(b, f, u, f.atk * TRAITS.avenge.by, { kind: 'hit' }));
  }
}

/** 덫에 물리고, 맞은 것들이 규칙 그대로 버릇을 부린다. 정해진 만큼 잃는 체력이라 운을 타지 않는다 */
function habits(d: Deed, crew: readonly Unit[], done: Command | null, before: number): void {
  const { now, b, u, stance, cmd, ev, onTurn, slip } = d;
  const foes = living(b, 'enemy').map((f) => ({ f, hp: f.hp, acted: f.mem.acted }));
  const { move } = u.mem;
  u.mem.move = moveNo(cmd, stance);
  // 먼저 움직일 수 있는 것은 할 일을 마친 것으로 본다
  for (const { f } of foes) if (!intime(d, f)) f.mem.acted = b.round;
  // 나보다 먼저 덤빌 것이 있으면 그것이 대신 물린다
  const trap = lunges(done) && !foes.some(({ f }) => pounces(f) && !intime(d, f) && trapFor(b, f)) ? trapFor(b, u) : undefined;
  const trait = trap && traitOf(trap);
  if (trait?.id === 'snap') {
    trap!.mem.bit = b.round;
    suffer(ev, u, plainDamage(b, trap!, u, trap!.atk * MOB_SKILLS[trait.skill].power, { kind: 'skill' }));
  }
  const passed = crew.map((x) => x.mem.passed);
  for (const x of crew) x.mem.passed = b.round;
  aftermath(b, ev, u, before);
  crew.forEach((x, i) => (x.mem.passed = passed[i]!));
  u.mem.move = move!;
  for (const { f, hp, acted } of foes) {
    f.mem.acted = acted!;
    if (f.hp !== hp) onTurn.set(f.uid, Math.max(0, (onTurn.get(f.uid) ?? hp) - (hp - f.hp)));
    if (f.hp <= 0) slip.set(f.uid, Math.max(slip.get(f.uid) ?? 0, 1 - leads(now, u, stance, cmd, f)));
  }
}
/** 먼저 움직인 조랑말을 가까이서 친 사람이 걷어차인다 */
function kicked({ b, u, ev }: Deed): void {
  for (const f of buckers(b, u)) suffer(ev, u, plainDamage(b, f, u, f.atk * TRAITS.kickback.by, { kind: 'hit' }));
  for (const x of b.units) delete x.mem.kicked;
}

/** 가까이서 눌린 것이 튕겨 올라 덮친다 */
function bounce({ b, u, ev }: Deed): void {
  for (const { u: f, skill } of sprung(b, u)) {
    f.mem.bit = b.round;
    const to = pressed(b, f);
    if (to && !blotted(ev, f, to, skill)) suffer(ev, to, plainDamage(b, f, to, f.atk * MOB_SKILLS[skill].power, { kind: 'skill' }));
  }
  for (const x of b.units) delete x.mem.coiled;
}
/** 작은 학이 다 모였으면 적이 모두 기운을 되찾는다 */
function wish({ b, ev, ahead, onTurn }: Deed): void {
  const before = living(b, 'enemy').map((f) => ({ f, hp: f.hp }));
  grant(b, ev);
  if (ahead) for (const { f, hp } of before) onTurn.set(f.uid, (onTurn.get(f.uid) ?? hp) + f.hp - hp);
}
/** 우리가 되찾은 체력을 복조리가 걸러 적을 고친다 */
function strain({ b, ev, ahead, onTurn }: Deed, healed: number): void {
  const before = living(b, 'enemy').map((f) => ({ f, hp: f.hp }));
  sift(b, ev, healed);
  if (ahead) for (const { f, hp } of before) onTurn.set(f.uid, (onTurn.get(f.uid) ?? hp) + f.hp - hp);
}
/** 왕이 다음 모습으로 둔갑한다. 나보다 늦게 치더라도 왕이 움직이기 전이면 하려던 일을 그만둔다 */
function turnInto(d: Deed): void {
  const boss = bossUnit(d.b);
  if (boss && (d.ahead || intime(d, boss)) && transform(d.b, d.ev, boss) && d.ahead) d.onTurn.set(boss.uid, boss.hp);
}

/** 요란한 소리에 놀란 것들이 모두를 들이받는다 */
function scatter({ b, ev }: Deed): void {
  for (const { by, skill } of startled(b)) {
    by.mem.bit = b.round;
    for (const x of around(b, 'ally')) if (!blotted(ev, by, x, skill)) suffer(ev, x, plainDamage(b, by, x, by.atk * MOB_SKILLS[skill].power, { kind: 'skill' }));
  }
}

/** 왕의 불길을 끈다. 나보다 늦게 끄는 것은 불길만 줄여 두고, 왕이 늘어지는 것은 아직 그리지 않는다 */
function douse(d: Deed): void {
  const cool = coolOf(d.b, d.cmd);
  if (cool === 0) return;
  if (d.ahead) d.stirs = true;
  else {
    const boss = bossUnit(d.b)!;
    boss.mem.gauge = quell(boss, cool);
  }
}

/** 왕의 반응을 규칙 그대로 벌인다. 정해진 만큼 잃는 체력이라 운을 타지 않는다 */
function stir(d: Deed, done: Command | null): void {
  const { b, u, ev, onTurn } = d;
  const boss = bossUnit(b);
  if (!boss) return;
  const before = living(b, 'enemy').map((f) => ({ f, hp: f.hp }));
  const { plan, tell } = boss;
  const { stage } = boss.mem;
  react(b, ev, u, done);
  // 왕이 먼저 움직일 수 있으면 하려던 일은 그대로 한다
  if (!intime(d, boss)) Object.assign(boss, { plan, tell });
  for (const { f, hp } of before) onTurn.set(f.uid, Math.max(0, (onTurn.get(f.uid) ?? hp) - (hp - f.hp)));
  // 둔갑했으면 체력의 끝부터 다르다
  if (boss.mem.stage !== stage) onTurn.set(boss.uid, boss.hp);
}

/** 적이 움직이기 전에 확실히 닿는지. 늦으면 이번 턴에는 막지 못한다 */
const intime = ({ now, u, stance, cmd }: Deed, to: Unit): boolean => leads(now, u, stance, cmd, to) >= 1;
/** 움직일 수 있는 적 모두보다 확실히 먼저인지. 앞사람이 쓰러뜨릴 적도 그 전에 움직일 수 있으면 센다 */
const outruns = (d: Deed): boolean =>
  living(d.now, 'enemy').map((f) => unitOf(d.b, f.uid)).every((f) => has(f, 'stun') || intime(d, f) || (f.hp <= 0 && !d.slip.get(f.uid)));

/** 이번 턴에 빚을 거두거나 담은 것을 게워 내려는 왕인지. 그러고 나면 맞은 것을 처음부터 다시 센다 */
function settles(f: Unit): boolean {
  const { rule } = MOBS[f.mob!];
  return (rule?.kind === 'loan' && casts(f, rule.collect)) || (rule?.kind === 'hoard' && casts(f, rule.belch));
}

type Doing<K extends Command['kind']> = Extract<Command, { kind: K }>;
/** 그 적에게 한 대씩 들어갈 피해의 어림 */
const guess = ({ b, u, stance }: Deed, cmd: Doing<'attack' | 'skill' | 'combo'>, to: Unit): number[] => blowsOf(b, u, { ...cmd, target: to.uid }, stance);

/** 체력을 채우고, 채운 만큼을 돌려준다 */
function lift(x: Unit, n: number): number {
  const gain = x.hp > 0 ? Math.max(0, Math.min(x.maxHp - x.hp, mended(x, n))) : 0;
  x.hp += gain;
  return gain;
}
/** 나쁜 상태를 씻는다. 적이 먼저 움직일 수 있으면, 끌려 나온 사람은 앞줄에 선 채로 맞는다 */
function rinse(d: Deed, x: Unit): void {
  const { row, lane } = x;
  wash(d.b, d.ev, x);
  if (!outruns(d)) Object.assign(x, { row, lane });
}

/** 어떻게 맞는지 */
interface Blow {
  /** 남은 체력이 얼마든 모두 깎는다 */
  all?: boolean;
  /** 스스로 지는 것이라 등불도 붙들지 못한다 */
  fades?: boolean;
  /** 함께 터지는 독이나 불쏘시개. 운을 타지 않고 되찾지도 못한다 */
  burst?: number;
  /** burst에도 운이 따르는지. 때린 피해에서 갈라져 온 것이다 */
  split?: boolean;
  /** 준 피해에서 되찾을 것을 되찾는지 */
  back?: boolean;
  /** 필살기로 친 것. 체력을 되찾지 못한다 */
  finisher?: boolean;
  /** 다가가서 때리는 것 */
  near?: boolean;
  /** 이번 턴에 치는 수. 한 사람하고만 겨루는 왕의 맞수가 된다 */
  own?: boolean;
  /** 고치면서 덤으로 들어간 것 */
  bonus?: boolean;
  /** 여럿을 함께 때리는 것 */
  wide?: boolean;
  elem?: Elem;
}
/** 적의 체력을 깎고, 그 피해에서 되찾을 것을 되찾는다. n이 0이고 burst만 있으면 곁에서 터진 것에 휩쓸린 것이다. 연계로 나눠 줄 수 있게, 들어간 만큼을 돌려준다 */
function land(d: Deed, to: Unit, n: number, { all = false, fades = false, burst = 0, split = false, back = true, finisher = false, near = false, own = false, bonus = false, wide = false, elem }: Blow = {}): number {
  const { now, b, u, stance, cmd, ahead, onTurn, slip } = d;
  const { id } = traitOf(to) ?? {};
  if (n + burst <= 0) {
    // 신기루를 쳤으면 아무도 피하거나 알려 주지 않는다
    if (tooSoon(b, u, to, cmd, stance)) return 0;
    // 이 한 대를 피하느라 숨이 차거나 알려 주느라 지쳐, 다음 사람부터는 맞는다
    if (ducks(b, u, to)) {
      if (ahead) duck(b, d.ev, to);
    } else if (id === 'overflow') spill(d.ev, to);
    return 0;
  }
  /** 지금 깎이는 몫. 뒤늦게 아파하는 적은 맞은 것을 미뤄 둔다 */
  const cut = id === 'late' && !all ? 0 : n;
  const least = cut * SURE + burst * (split ? SURE : 1);
  // 한 번 버티는 적은 쓰러질 만큼 맞아도 1이 남는다. 함께 터지는 독은 견디지 못한다. 산삼 잎과 등불 곁의 적은 언제나 남는다
  const lit = !fades && watched(b, to);
  const firm = lit || (burst === 0 && (stands(to, elem) || id === 'bait'));
  const flipped = flips(to, n * SURE);
  const dead = (hp: number): boolean => all || flipped || least >= hp;
  const left = (hp: number, dealt: number): number => (dead(hp) ? (firm ? 1 : 0) : Math.max(1, hp - dealt));
  const { hp: was } = to;
  const stood = was > 0;
  const held = stood && firm && dead(to.hp);
  const lies = stood && dead(to.hp) && sprawls(b, to);
  // 버티거나 뻗기만 하는 적에게는 남은 체력만큼만 들어간다
  const took = held || lies ? to.hp - 1 : n;
  // 나보다 늦게 치더라도 그 사람이 맞수가 된다. 그 전에 내가 나서면 자리를 빼앗는 셈이다
  if (own && n > 0) face(b, u, to, { kind: 'hit' });
  if (ahead && back) {
    if (!finisher) lift(u, took * backOf(u));
    const { pipes = 0 } = charmOf(u) ?? {};
    const low = pipes > 0 ? weakest(besides(b, u)) : null;
    if (low) lift(low, took * pipes);
  }
  if (ahead && held && !lit) {
    const { plan, tell } = to;
    endure(d.ev, to, elem);
    // 불씨만 남으면 하려던 일을 잊는다. 그 전에 움직일 수 있으면 그대로 한다
    if (!intime(d, to)) Object.assign(to, { plan, tell });
  }
  const dealt = Math.min(to.hp, cut);
  const { lags = 0 } = charmOf(u) ?? {};
  if (stood && n + n * lags > cut) to.mem.put = (to.mem.put ?? 0) + (n - cut) + n * lags;
  // 왕이 셈을 끝낸 뒤에 때릴 수 있는 것은 그 셈에 넣지 않는다
  if (!settles(to) || intime(d, to)) bruise(to, n + burst, u, n / favored(u, to) + burst);
  to.hp = lies ? 1 : left(to.hp, cut + burst);
  // 깨뜨린 사람은 다음 턴에 조각을 줍는다
  if (ahead && stood && n > 0 && to.hp <= 0 && id === 'shards') to.mem.broke = seatOf(b, u);
  if (n > 0) fold(b);
  slip.set(to.uid, Math.max(slip.get(to.uid) ?? 0, 1 - leads(now, u, stance, cmd, to)));
  if (ahead && stood && near) recoil(b, d.ev, u, to, dealt);
  if (ahead && n > 0) {
    expose(d.ev, to);
    // 되차는 것은 먼저 움직인 뒤에만 찬다. 앞섰는지 모르면 차지 않는 것으로 본다
    if (leads(now, u, stance, cmd, to) <= 0) to.mem.acted = b.round;
    if (to.hp > 0) {
      const { plan, tell } = to;
      if (plan) to.plan = { ...plan };
      flinch(b, d.ev, u, to, took, { duo: cmd.kind === 'combo', elem, move: bonus ? 0 : moveNo(cmd, stance), near });
      // 먼저 움직일 수 있는 것은 노리던 사람을 그대로 친다
      if (id === 'sworn' && !intime(d, to)) Object.assign(to, { plan, tell });
    }
  }
  // 훔친 것을 안은 왕은 크게 얻어맞는 순간 떨어뜨린다
  if (ahead && (id === 'bait' || (id === 'wrap' && to.hp <= 0) || to.mem.hold)) d.stirs = true;
  if (lies) {
    sprawl(b, d.ev, to);
    onTurn.set(to.uid, 1);
    return took;
  }
  // 마지막 형제까지 쓰러지면 뻗어 있던 형제들도 함께 진다
  if (to.hp <= 0 && id === 'kin') for (const x of living(b, 'enemy')) if (traitOf(x)?.id === 'kin') x.hp = 0;
  if (n > 0 && elem === 'fire') to.mem.scorched = b.round;
  if (n > 0 && stood) {
    for (const { to: x, n: rings } of rung(b, to, dealt)) land(d, x, 0, { burst: rings, back: false });
    if (elem === 'fire') grill(d, to, bonus);
  }
  // 맨 나중에 움직이는 왕은 나보다 늦은 사람이 때린 것도 본다
  if (n > 0 && (ahead || to.mem.looms)) mark(b, u, to, bonus);
  if (ahead) {
    onTurn.set(to.uid, left(onTurn.get(to.uid)!, least));
    if (n > 0 && id === 'chime') refill(d.ev, u, u.maxMp * TRAITS.chime.by);
    // 한 번에 쓰러뜨려도 껍질을 벗긴 사람의 눈은 맵다
    if (n > 0 && near) sniff(u, to);
    if (to.hp > 0) {
      if (n > 0) crack(d.ev, to);
      seethe(d.ev, to);
      if (n > 0) unhook(b, d.ev, to);
    }
  }
  if (!stood || to.hp > 0 || !to.mob) return took;
  ripple(b, d.ev, to);
  for (const f of living(b, 'enemy')) if (intime(d, f)) foil(f, to.mob);
  const next = wide ? undefined : nextInLine(b, to);
  if (next && n + burst > was) land(d, next, 0, { burst: n + burst - was, back: false });
  if (!ahead) return took;
  spread(b, d.ev, to);
  b.downs += 1;
  if (near) pop(b, d.ev, to, u);
  return took;
}

/** 불에 맞은 부침개가 익는다. 다 익으면 쓰러지고 모두 나눠 먹는다 */
function grill(d: Deed, to: Unit, bonus: boolean): void {
  if (!sizzle(d.b, to, d.u, bonus)) return;
  if (to.hp > 0) land(d, to, 0, { all: true, burst: to.hp, back: false });
  for (const x of around(d.b, 'ally')) lift(x, x.maxHp * TRAITS.fry.by);
}

/** 불에 맞은 불쏘시개가 터진다. 곁의 적이 함께 다치고, 다른 불쏘시개로 옮아 이어 터진다 */
function blast(d: Deed, u: Unit): void {
  if (traitOf(u)?.id !== 'tinder' || !spend(u, 'tinder')) return;
  if (u.hp > 0) land(d, u, 0, { all: true, burst: u.hp });
  for (const x of living(d.b, 'enemy')) {
    if (traitOf(x)?.id === 'tinder') blast(d, x);
    else land(d, x, 0, { burst: u.maxHp * TRAITS.tinder.by });
  }
}

/** 갈라지는 버릇이 다른 적에게도 나눠 주는 몫 */
function cleave(d: Deed, to: Unit, took: number, wide = false): void {
  const next = took > 0 && cleaves(d.u, { wide }) ? otherOf(d.b, d.u, to) : null;
  if (next) land(d, next, 0, { burst: took * habitOf(d.u, 'halve'), split: true, back: false });
}

/** 기본 공격. 맞힐 때마다 마력이 돌아오고 칼에 바른 독이 묻는다. 숨어 있던 것은 드러난다 */
function swing(d: Deed, cmd: Doing<'attack' | 'skill'>, to: Unit): void {
  const { b, u, stance, ahead, ev } = d;
  const blows = guess(d, cmd, to);
  /** 도적이 흉내 낸 속성 */
  const elem = cmd.kind === 'attack' ? borrowed(b, u) : undefined;
  if (ahead) brighten(b, ev, u, elem);
  // 뱀의 기운은 처음 맞은 한 대에만 실린다
  const first = blows.findIndex((n) => n > 0);
  blows.forEach((n, i) => {
    // 묻어 있던 독이 한 번 더 듣는 것은 함께 터지는 것으로 친다
    cleave(d, to, land(d, to, n, { near: true, own: true, elem, burst: i === first ? fangOnce(b, u, to, stance) : 0 }));
    if (!ahead || n <= 0 || to.hp <= 0) return;
    if (i === first) envenom(b, ev, u, to, false);
    coat(ev, u, bearer(b, to));
  });
  refill(ev, u, u.maxMp * SWING_GAIN * blows.filter((n) => n > 0).length);
  if (ahead) clearStatus(b, ev, u, 'hide');
}

function use(d: Deed, { item, target }: Doing<'item'>): void {
  const { b, u, ev } = d;
  const it = ITEMS[item];
  const pool = itemTargets(b, u, item);
  const to = pool.find((x) => x.uid === target) ?? (it.raise ? pool[0] : u);
  if (!to || stockOf(b, u, item) <= 0) return;
  if (!spares(u, item) || !spend(u, 'saves')) b.bag[item] -= 1;
  if (it.raise) {
    raise(ev, to, it.raise);
    const { broth } = charmOf(u) ?? {};
    if (broth) for (const x of around(b, 'ally')) if (x.uid !== to.uid) lift(x, x.maxHp * broth);
  }
  if (it.washes) rinse(d, to);
  for (const { to: x, share } of portions(b, u, item, to)) {
    if (it.hp) lift(x, x.maxHp * it.hp * share);
    if (it.mp) refill(ev, x, x.maxMp * it.mp * share);
  }
  ogle(b, ev, (f) => intime(d, f));
}

function together(d: Deed, cmd: Doing<'combo'>): void {
  const { b, u, ahead, ev } = d;
  const c = COMBOS[cmd.combo];
  const mate = unitOf(b, cmd.mate);
  const elem = c.blow?.elem;
  b.momentum = leftover(u, mate);
  if (c.raise) for (const x of fallen(b, 'ally')) raise(ev, x, c.raise);
  const foes = reachable(b, u, 'any');
  const list = c.target === 'allies' ? around(b, 'ally') : c.target === 'foes' ? foes : aimable(b, u, 'any').filter((x) => x.uid === cmd.target);
  const hits = list.map((x) => ({ x, blows: guess(d, cmd, x) }));
  if (c.target === 'foes') sweepAway(d, list, { duo: true, wide: true });
  if (ahead) brighten(b, ev, u, elem);
  for (const { x, blows } of hits) {
    for (const n of blows) {
      // 불쏘시개에 휩쓸려 이미 쓰러진 적에게서는 되찾을 것이 없다
      land(d, x, n, { back: x.hp > 0, wide: c.target === 'foes', elem });
      if (ahead && n > 0) mark(b, mate, x, false, true);
      if (n > 0 && elem === 'fire') blast(d, x);
    }
  }
  // 모두 맞은 뒤에 남길 것을 남긴다. 한 대도 맞지 않은 적에게는 남지 않는다
  for (const { x, blows } of hits) {
    if (x.hp <= 0 || (c.blow && !blows.some((n) => n > 0))) continue;
    if (c.washes) rinse(d, x);
    if (c.heals) lift(x, comboHeal(u, mate, cmd.combo, x));
    if (c.cuts && intime(d, x)) interrupt(ev, x);
    if (ahead) leave(ev, u, mate, cmd.combo, bearer(b, x));
  }
}

/** 모두를 때리는 바람에 호랑나비가 날려 간다. 그 전에 움직일 수 있으면 하려던 일은 하고 간다 */
function sweepAway(d: Deed, list: readonly Unit[], how: Parameters<typeof wafts>[3]): void {
  for (const x of list.filter((f) => wafts(d.b, d.u, f, how))) {
    const { plan, tell } = x;
    if (d.ahead) blowAway(d.b, d.ev, x);
    Object.assign(x, intime(d, x) ? { plan: { kind: 'idle' }, tell: null } : { plan, tell });
  }
}

/** 터진 연계로 걸어 둔 것이 풀리고, 가장 다친 사람이 낫는다 */
function release(d: Deed, to: Unit, links: LinkDef[], dealt: number): void {
  for (const l of links) {
    const low = l.share ? weakest(besides(d.b, d.u)) : null;
    if (low) lift(low, dealt * l.share!);
    if (l.spent) clearStatus(d.b, d.ev, to, l.mark);
  }
}

function cast(d: Deed, cmd: Doing<'skill'>): void {
  const { b, u, stance, ahead, ev } = d;
  const id = cmd.skill;
  const s = SKILLS[id];
  const lv = masteryLv(u, id);
  const pool = skillTargets(b, u, id);
  const targets = s.target === 'enemy' || s.target === 'ally' || s.target === 'fallen' ? pool.filter((x) => x.uid === cmd.target) : pool;
  const to = targets[0];
  if (!to) return;
  const missed = targets.filter((x) => evades(b, u, id, x, stance));
  const elem = s.blow?.elem;
  // 힘은 값을 치르기 전의 체력과 마력에서 나온다
  const hits = roves(id) ? routeOf(b, u, id, to.uid, stance).map((x) => ({ to: x.to, blows: [x.n], wide: false })) : s.blow && !s.later ? [...targets.map((x) => ({ to: x, blows: guess(d, cmd, x), wide: s.target === 'foes' })), ...pierced(b, u, id, to, stance).map((x) => ({ to: x.to, blows: [x.n], wide: true }))] : [];
  if (ahead) {
    wager(u, hpSpend(b, u, id, to));
    if (s.own === 'first') bestow(ev, u, id, lv, u);
  }
  const paid = Math.min(u.mp, mpSpend(u, id));
  u.mp -= paid;
  Object.assign(u.mem, { paid, paidAt: b.round });
  const wait = waitOf(u, id);
  if (wait > 0) u.cooldown[id] = wait + 1;
  // 땅속에 숨은 적은 놀라 튀어나온다. 내가 움직일 때 이미 나와 있는지는 차례에 달렸다
  if (s.shakes) for (const x of targets) {
    if (ahead) unearth(b, ev, x);
    else if (has(x, 'under') && intime(d, x)) x.plan = { kind: 'idle' };
  }
  if (s.blow && !s.later && s.target === 'foes') sweepAway(d, targets, { sweep: true });
  if (ahead && hits.length > 0) brighten(b, ev, u, elem);
  // 던진 것을 받아 문 왕은 하려던 일을 잊는다. 그 전에 움직일 수 있으면 그대로 한다
  const catcher = [...targets, ...hits.map((h) => h.to)].find((x) => catches(b, u, id, x));
  if (catcher) {
    const { plan, tell } = catcher;
    snatch(b, ev, u, id, catcher);
    if (!intime(d, catcher)) Object.assign(catcher, { plan, tell });
  }
  let longer = 0;
  const inks = new Map(hits.map((h) => [h.to.uid, inksOn(h.to, id)]));
  /** 이 기술에 이미 맞은 적 */
  const struck = new Set<string>();
  for (const h of hits) {
    const links = missed.includes(h.to) ? [] : linksOn(b, u, id, h.to);
    const burst = burstBy(links, h.to);
    h.blows.forEach((n, i) => {
      // 분신은 한 번 더 따라 치지만, 이미 쓰러진 적에게서는 되찾을 것이 없다
      const back = h.to.hp > 0;
      const fang = n > 0 && !struck.has(h.to.uid) ? fangOnce(b, u, h.to, stance) : 0;
      if (n > 0) struck.add(h.to.uid);
      const took = land(d, h.to, n, { burst: (i === 0 ? burst : 0) + fang, back, finisher: s.finisher, near: s.reach === 'near', own: true, wide: h.wide, elem });
      cleave(d, h.to, took, h.wide);
      if (n > 0 && elem === 'fire') blast(d, h.to);
      if (!ahead) return;
      // 튕긴 한 대에는 걸어 둔 것이 풀리지 않는다. 묻은 독만 탄다
      release(d, h.to, n > 0 ? links : links.filter((l) => l.burst), back ? took : 0);
      if (n <= 0) return;
      if (h.to.hp > 0) for (const st of inks.get(h.to.uid)!) clearStatus(b, ev, h.to, st);
      envenom(b, ev, u, h.to, false);
      if (h.to.hp > 0) smear(ev, u, id, bearer(b, h.to));
      const dazes = s.blow?.crit && h.to.hp > 0 ? dazesOn(u, h.to) : undefined;
      if (!dazes) return;
      setStatus(ev, bearer(b, h.to), dazes.status, dazes.turns);
      if (intime(d, h.to)) h.to.plan = { kind: 'idle' };
    });
    if (ahead && h.blows.some((n) => n > 0)) longer = Math.max(longer, ...links.map((l) => l.longer ?? 0));
  }
  if (s.shows && ahead) clearStatus(b, ev, u, 'hide');
  if (s.feasts) {
    const taken = to.hp;
    land(d, to, missed.includes(to) ? 0 : taken, { all: true });
    // 한 번 버틴 적에게서는 아무것도 빼앗지 못한다
    if (ahead && to.hp <= 0) u.hp = feasted(u, s.feasts, taken);
  }
  if (s.refills) refill(ev, u, u.maxMp * s.refills);
  if (s.washes) for (const x of targets) rinse(d, x);
  if (s.mend) {
    const amount = healPower(u, id) * masteryBoost(lv);
    const healed = targets.reduce((n, x) => n + lift(x, amount), 0);
    const { spills } = charmOf(u) ?? {};
    if (spills && s.target === 'ally') for (const x of around(b, 'ally')) if (!targets.includes(x)) lift(x, amount * spills);
    const foe = karmaTo(b, u);
    if (foe) land(d, foe, karma(b, u, foe, healed, { stance, cmd }), { bonus: true });
  }
  for (const x of poured(u, id, targets)) refill(ev, x, x.maxMp * s.pours!);
  if (s.raise) raise(ev, to, raisedAt(s, lv));
  if (s.sting && ahead && !missed.includes(to) && to.hp > 0) sting(ev, bearer(b, to), s.sting.status, burning(u, s.sting.turns), lasting(u, force(u, s.sting.blow)) * masteryBoost(lv));
  for (const x of targets) {
    if (missed.includes(x) && !s.own) continue;
    // 쓰러뜨린 적에게 걸 것을 액막이가 대신 받지는 않는다
    if (x.hp <= 0 && !s.own) continue;
    const early = intime(d, x);
    // 적을 묶거나 덜 아프게 때리게 하는 것은, 나보다 늦어도 적이 움직이기 전이면 덕을 본다
    if (s.own !== 'first' && (s.gives?.status === 'stun' ? early : ahead)) bestow(ev, u, id, lv, s.own ? u : bearer(b, x), longer);
    else if (early && !ahead) for (const g of extrasOf(u, id, x)) if (statusOf(g.status).deals) setStatus(ev, bearer(b, x), g.status, g.turns);
    if (s.cuts && !missed.includes(x) && early) interrupt(ev, x);
  }
  if (ahead && s.smites) for (const x of targets) Object.assign(x.mem, talisman(b, u, id));
  if (ahead) lend(b, ev, id, s.own ? [u] : targets);
  if (s.follows) swing(d, cmd, to);
}
