import { ARTS } from '../../data/classes';
import { habitOf } from '../../data/craft';
import { charmOf } from '../../data/gear';
import { MOB_SKILLS, SKILLS, STANCES, STANCE_IDS, comboOf } from '../../data/skills';
import { TRAITS } from '../../data/traits';
import { LEANS, NAMED_MAX, SILENT, SURE, aimable, blockedBy, blowsOf, braceOf, bullied, called, canAct, cleaves, counterBlows, countersOf, critMean, departs, dozes, ducks, dueling, foretold, handOf, has, inStep, lasts, living, moveNo, otherOf, paced, plainDamage, poised, powerOf, queues, ratio, readAs, seatOf, skillTargets, skims, spurns, struckBack, topples, trails, traitOf, turnOf, unitOf, weakest, mostOf } from '../battle';
import type { Battle, Command, Order, StanceId, Unit } from '../types';
import { again, biters, comboIdeas, eludes, fangWorth, grazed, ideasOf, partners, restIdea, type Idea } from './ideas';
import { leads, partnerIn, without, type Orders } from './foresee';
import { courtWorth, foiled, forgone, strikes, stung } from './kings';
import { giftWorth, lullWorth, poseWorth, shoveWorth } from './tricks';
import { PLAIN, atTurn, bite, blowWorth, finds, harmWorth, hazy, hpWorth, incoming, leans, lifeWorth, look, markOf, meets, menace, morrow, mpWorth, onOthers, peril, rateOf, sooner, spared, taking, tollOf, type View, wooed } from './view';

export type { Orders } from './foresee';

// 동료가 스스로 고르는 명령. 자동 전투에서는 주인공도 이것을 쓴다

const REST: Order = { stance: 'guard', cmd: { kind: 'rest' } };

// 적의 예고 가운데 셈으로 재지 않고 따로 챙기는 것

/** 이름이 불렸고, 대답하면 위험한지. 맡긴 사람은 언제나 조용히 넘긴다. 자동으로 싸우는 주인공은 한 번 대답해 본 뒤에야 안다 */
const hushed = (b: Battle, u: Unit, auto: boolean): boolean => called(b, u) && (!auto || u.uid !== 'me' || (u.mem.named ?? 0) >= NAMED_MAX - 2);

/** 나와 씨름하려는 적이 있으면 잡을 자세. 몸이 쏠린 쪽은 두 번에 한 번만 알아본다. 사람이 보고 고르는 보람을 남긴다 */
function leanOf(v: View): StanceId | null {
  const f = v.acting.find((x) => dueling(x) && markOf(v.b, x)?.uid === v.me.uid);
  return f ? (v.b.round % 2 === 0 ? LEANS[f.mem.lean ?? 1]!.beat : 'normal') : null;
}

/** 모두를 덮치는 기술이 이만큼 세면 막고 본다 */
const HEAVY = 1.3;

/** 모두를 덮치거나 나를 노리는 큰 한 방을 준비한 적. 누가 끊기로 했거나 아무도 다치지 않을 턴이면 없는 셈이다 */
const heavies = (v: View): Unit[] =>
  has(v.me, 'vajra') ? [] : v.acting.filter((f) => {
    if (f.plan?.kind !== 'skill' || has(f, 'stun')) return false;
    const { reach, brace } = MOB_SKILLS[f.plan.skill];
    return (reach === 'all' && powerOf(f, f.plan.skill) >= HEAVY) || (brace === true && markOf(v.b, f)?.uid === v.me.uid);
  });

/** 이 자세로 이 일을 하면 보통 자세의 몇 배로 때리는지. 선공으로 치거나, 모두가 같은 자세를 잡거나, 지난 턴과 다른 자세를 잡으면 더 아픈 노리개가 있다. 지난 턴에 맹공으로 달려온 기세와 빼먹은 셋은 선공에 실린다 */
export function dealOf(v: View, stance: StanceId, cmd: Command): number {
  const { firsts = 0, packs = 0, shifts = 0 } = charmOf(v.me) ?? {};
  const { pose } = v.me.mem;
  const lift = (s: StanceId): number => (packs > 0 && inStep(v.b, v.me, s) ? 1 + packs : 1) * (pose !== undefined && STANCE_IDS[pose] !== s ? 1 + shifts : 1);
  const gallop = stance === 'first' && cmd.kind !== 'combo' && v.me.arts.includes('gallop') && v.me.mem.ran ? 1 + ARTS.gallop.by : 1;
  const skip = stance === 'first' && cmd.kind !== 'combo' && v.me.arts.includes('skipthree') ? 1 + ARTS.skipthree.firsts : 1;
  return (STANCES[readAs(v.b, stance)].deal * gallop * skip * (stance === 'first' ? 1 + firsts : 1) * lift(stance)) / lift('normal');
}

/** 의리가 듣는 몫. 나보다 먼저 움직여 다른 사람을 때릴 적이면 그만큼 더 아프게 친다 */
export function loyalty(v: View, stance: StanceId, cmd: Command, f: Unit): number {
  if (!v.me.arts.includes('loyal') || (cmd.kind !== 'attack' && cmd.kind !== 'skill') || bullied(v.turn, v.me, f)) return 1;
  const struck = 1 - v.threats.reduce((n, t) => (t.from === f.uid && t.to !== v.me.uid ? n * (1 - t.odds * t.lands) : n), 1);
  return struck > 0 ? 1 + ARTS.loyal.by * struck * (1 - sooner(v, stance, cmd, f)) : 1;
}
/** 이 자세로 칠 때 이 적에게 들어갈 피해. 등딱지에 튕기거나 숫자가 넘치거나 딱지가 뒤집힐지는 한 대의 세기에 달려 있고, 손을 낸 왕에게는 자세가 곧 손이라, 그런 적은 자세마다 다시 셈한다. 턴 끝에 떨어지는 것은 자세와 상관없다 */
function sent(v: View, i: Idea, h: Idea['hits'][number], stance: StanceId): number {
  if (i.later) return h.n;
  return aside(h) ? 0 : posed(v, i, h, stance) * loyalty(v, stance, i.cmd, h.to);
}
function posed(v: View, { cmd }: Idea, h: Idea['hits'][number], stance: StanceId): number {
  const { id } = traitOf(h.to) ?? {};
  if ((id !== 'thick' && id !== 'tipover' && id !== 'overflow' && id !== 'flip' && handOf(v.turn, h.to) < 0 && !paced(v.turn, h.to)) || (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo') || !strikes(v.b, v.me, { stance, cmd }, h.to)) return h.n * dealOf(v, stance, cmd);
  const sum = (pose: StanceId): number => blowsOf(v.turn, v.me, { ...cmd, target: h.to.uid }, pose).reduce((n, x) => n + x, 0);
  const plain = sum('normal');
  // 보통 자세로 한 대도 들어가지 않으면 치명타가 보태는 평균만 얹는다
  return sum(stance) * (plain > 0 ? h.n / plain : critMean(v.me));
}

/** 직접 치지 않고 갈라져 온 몫만 받는 적인지 */
const aside = (h: Idea['hits'][number]): boolean => h.n <= 0 && h.split !== undefined;
/** 다른 적에게서 갈라져 와 이 자세로 들어갈 피해 */
const shared = (v: View, i: Idea, h: Idea['hits'][number], stance: StanceId): number => (h.split ?? 0) * dealOf(v, stance, i.cmd);

/** 이 적이 움직이기 전에 확실히 쓰러뜨리거나, 기대는 것을 없애거나, 싸움을 끝내는지 */
function fells(v: View, i: Idea, stance: StanceId, f: Unit): boolean {
  if (i.later || sooner(v, stance, i.cmd, f) < 1) return false;
  // 나보다 늦게 움직이는 사람이 깎을 몫은 아직 남아 있다
  const down = i.hits.filter((h) => (sent(v, i, h, stance) - (h.last ?? 0) * dealOf(v, stance, i.cmd) + shared(v, i, h, stance)) * SURE + (h.burst ?? 0) >= v.onTurn.get(h.to.uid)!).map((h) => h.to);
  return down.some((x) => x.uid === f.uid || x.mob === v.b.boss || leans(f, x) || trails(f, x));
}

/** 이름이 불렸을 때. 대답한 것이 되지 않는 일만 한다 */
function quiet(b: Battle, u: Unit): Order {
  const skill = u.slots.find((id) => SILENT.some((s) => s === SKILLS[id].gives?.status) && blockedBy(b, u, id) === null);
  if (!skill) return REST;
  return { stance: 'guard', cmd: { kind: 'skill', skill, target: SKILLS[skill].target === 'enemy' ? skillTargets(b, u, skill)[0]?.uid : undefined } };
}

/** 졸린 채로 쉬거나 막기만 하면 그대로 잠들어 다음 턴을 잃는다 */
const dozeCost = (v: View, { stance, cmd }: Order): number => (has(v.me, 'drowsy') && (cmd.kind === 'rest' || stance === 'guard') ? harmWorth(v, rateOf(v, v.me)) : 0);
/** 들러붙은 것은 수비로 받아 내면 떨어진다. 다음 턴에 덜 맞을 몫이다 */
const shakenOff = (v: View): number => v.acting.reduce((n, f) => n + (f.mem.latch === seatOf(v.b, v.me) && v.threats.some((t) => t.from === f.uid && t.to === v.me.uid) ? bite(v, f.atk * TRAITS.stick.by * f.mem.deep!) : 0), 0);

/** 이 자세로 이 일을 할 때의 값어치 */
function score(v: View, idea: Idea, stance: StanceId): number {
  // 반격 자세로는 기본 공격 대신 기다렸다가 되받아친다. 칼에 바른 독도 묻지 않고, 되받아 맞을 것도 없다
  const i = stance === 'counter' && idea.cmd.kind === 'attack' ? { ...idea, hits: [], gain: 0, draws: 0, haste: [] } : idea;
  // 턴 끝에 떨어지는 것은 자세와 상관없이 들어간다
  const deal = i.later ? 1 : dealOf(v, stance, i.cmd);
  const aim = 'target' in i.cmd ? i.cmd.target : undefined;
  if (i.hits.some((h) => wooed(v, h.to)) || (stance === 'counter' && snubs(v, i))) return -Infinity;
  /** 몸을 숨기려는 적에게는 그보다 먼저, 신기루를 띄운 적에게는 그보다 늦게 움직여야 닿는다. 물결을 타는 적에게는 맹공이 닿지 않는다 */
  const open = (f: Unit): number => (!i.later && skims(v.me, atTurn(v, f), stance) ? 0 : eludes(i, f) ? sooner(v, stance, i.cmd, f) : f.uid === aim && hazy(v, f) ? 1 - sooner(v, stance, i.cmd, f) : 1);
  const mark = v.foes.find((f) => f.uid === aim);
  // 겨눈 적이 숨어 버리면 나서지 않으므로 얻는 것도 치르는 것도 없다
  let n = i.gain * (mark ? open(mark) : 1);
  const order = { stance, cmd: i.cmd };
  let dealt = 0;
  /** 그 가운데 주인에게 준 것 */
  let struck = 0;
  /** 가까이서 치느라 잃을 체력. 값어치는 blowWorth가 이미 뺐으므로 쓰러질 위험에만 넣는다 */
  let toll = 0;
  /** 먼저 쓰러뜨리거나 기를 끊어 이번 턴에 때리지 못하게 될 적과 그 확률 */
  const spare = new Map<string, number>();
  const felled = new Set<string>();
  if (stance === 'counter') {
    const back = riposte(v, i);
    n += back.n;
    toll += back.toll;
    struck += back.struck;
  }
  for (const h of i.hits) {
    const hit = sent(v, i, h, stance);
    const amount = hit + shared(v, i, h, stance) + (h.burst ?? 0);
    const last = (h.last ?? 0) * deal;
    // 겨눈 적에게 닿아야 갈라진다
    const odds = aside(h) ? (mark ? open(mark) : 1) : open(h.to);
    dealt += Math.min(h.to.hp, hit) * odds;
    if (h.to.mob === v.b.boss) struck += amount * odds;
    const how = { burns: h.burns, near: i.near && !aside(h), later: i.later, last, top: (h.top ?? 0) * deal };
    n += blowWorth(v, h.to, amount, how) * odds;
    toll += tollOf(v, h.to, amount, how) * odds;
    if (!i.later && topples(h.to, amount, h.burns === true)) n += menace(v, h.to) * sooner(v, stance, i.cmd, h.to);
    const down = amount - last >= h.to.hp;
    if (down) felled.add(h.to.uid);
    // 움직이기 전에 쓰러뜨리면 이번 턴에 맞을 것도 없어진다. 쓰러뜨리지 못하고 불씨만 남겨도 이번 턴은 쉰다
    if (!i.later && (down || (amount >= h.to.hp && traitOf(h.to)?.id === 'rise'))) for (const { than, worth } of down ? spared(v, h.to) : [{ than: h.to, worth: menace(v, h.to) }]) {
      const odds = sooner(v, stance, i.cmd, than);
      n += worth * odds;
      spare.set(than.uid, odds);
    }
  }
  const foil = foiled(v, order, struck);
  /** 왕이 움직이기 전에 때려 키워 놓기만 한 한 방에 저도 그만큼 세게 맞는다 */
  let swell = 1;
  if (foil) {
    const first = sooner(v, stance, i.cmd, foil.boss);
    const odds = foil.odds * first;
    n += menace(v, foil.boss) * odds;
    spare.set(foil.boss.uid, odds);
    swell += (foil.swells - 1) * (first - odds);
  }
  n += courtWorth(v, order, struck) - dozeCost(v, order) + lullWorth(v, i, stance) + shoveWorth(v, i, stance) + poseWorth(v, stance) + giftWorth(v, i, order);
  // 반격 자세로 기다리는 것은 앞에서 맞힐 적을 비워 두었다
  n += fangWorth(v, i, stance);
  for (const h of i.haste) {
    const odds = sooner(v, stance, i.cmd, h.than, h.plan);
    n += h.worth * odds;
    // 기를 끊긴 적은 이번 턴에 때리지 못하므로 쓰러질 위험에서도 뺀다
    if (h.halts) spare.set(h.than.uid, Math.max(odds, spare.get(h.than.uid) ?? 0));
  }
  // 버티는 것은 이번 턴에 받을 것까지 모두 받은 몸으로 셈한다
  const hp = unitOf(v.b, v.me.uid).hp - i.paid;
  if (dealt > 0 && i.back > 0) n += hpWorth(v, v.me, hp, Math.min(v.me.maxHp, hp + dealt * i.back));
  // 준 피해만큼 다른 사람이 되찾는 노리개가 있다
  const { pipes = 0 } = charmOf(v.me) ?? {};
  const low = pipes > 0 && dealt > 0 ? weakest(v.mates.filter((m) => m.uid !== v.me.uid)) : null;
  if (low) n += hpWorth(v, low, low.hp, Math.min(low.maxHp, low.hp + dealt * pipes));
  // 준 피해의 얼마를 뒤늦게 한 번 더 입히는 노리개가 있다
  n += harmWorth(v, dealt * (charmOf(v.me)?.lags ?? 0));
  const [brace, calm] = [braceOf(v.me, readAs(v.b, stance)), i.still ? 1 - (charmOf(v.me)?.still ?? 0) : 1];
  const take = taking(brace, calm * swell, mostOf(v.b, v.me, stance));
  const draws = (i.draws + stung(v, order) + bucked(v, i, stance)) * brace * calm;
  // 불을 보고 달려드는 것이나 되받아치는 것에 곧바로 쓰러질 일은 하지 않는다
  if (draws >= hp) return -Infinity;
  const wound = Math.max(0, incoming(v, v.me.uid, take) + draws);
  n -= hpWorth(v, v.me, hp - wound, hp);
  // 체력을 거는 일은 다음 턴을 버틸 수 있는지도 본다
  if (i.paid > 0 && !v.foes.every((f) => felled.has(f.uid) || (v.b.boss && f.mob !== v.b.boss))) {
    const next = { ...v, threats: morrow(v) };
    const risk = (left: number): number => peril(next, v.me.uid, Math.max(1, Math.min(v.me.maxHp, left - wound - toll + v.care)), { keep: (t) => (felled.has(t.from) ? 0 : 1) });
    n -= lifeWorth(v, 0.3) * (risk(hp) - risk(hp + i.paid));
  }
  const { guards, draws: sips = 0, bides = 0 } = charmOf(v.me) ?? {};
  if (stance === 'guard' && v.me.arts.includes('fleece')) n += snug(v);
  if (stance === 'guard') n += mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * sips)) + shakenOff(v);
  // 수비로 맞으면 다음 턴에 더 아프게 때리는 노리개가 있다
  if (stance === 'guard' && bides) n += harmWorth(v, rateOf(v, v.me) * bides) * (1 - v.threats.filter((t) => t.to === v.me.uid).reduce((p, t) => p * (1 - t.odds * t.lands), 1));
  // 수비로 넘기면 껍데기가 생기는 노리개는 다음 턴의 한 대를 막아 준다. 이번 턴에 나를 노리는 가장 큰 한 대로 어림한다
  if (stance === 'guard' && guards && !v.me.mem.shell) n += hpWorth(v, v.me, v.me.maxHp - (1 - TRAITS.shell.by) * Math.max(0, ...v.threats.filter((t) => t.to === v.me.uid).map((t) => t.amount)), v.me.maxHp);
  // 버티지 못할지도 모르면 크게 꺼린다
  return n - lifeWorth(v, 0.3) * peril(v, v.me.uid, hp - toll, { take, more: draws, keep: (t) => 1 - (spare.get(t.from) ?? 0) });
}

/** 나보다 먼저 움직인 조랑말을 가까이서 치고 걷어차일 피해. 이 한 번에 쓰러질 것은 차지 못한다 */
const bucked = (v: View, i: Idea, stance: StanceId): number =>
  !i.near || i.later ? 0 : i.hits.reduce((n, h) => (traitOf(h.to)?.id === 'kickback' && canAct(h.to) && h.n > 0 && h.n * SURE < h.to.hp ? n + plainDamage(v.turn, h.to, v.me, h.to.atk * TRAITS.kickback.by, { kind: 'hit' }) * grazed(v.me) * (1 - sooner(v, stance, i.cmd, h.to)) : n), 0);
/** 내가 막아서서 곁의 사람들이 덜 다치는 값어치 */
const snug = (v: View): number =>
  v.mates.reduce((n, m) => (m.uid === v.me.uid ? n : n + hpWorth(v, m, m.hp - incoming(v, m.uid), m.hp - incoming(v, m.uid) * (1 - ARTS.fleece.by))), 0);

/** 반격 자세를 잡으면 떡을 건네는 적까지 되받아치게 되는지 */
const snubs = (v: View, i: Idea): boolean => {
  const near = v.threats.filter((t) => t.near && (t.to === v.me.uid || (i.pulls && !t.wide))).map((t) => t.from);
  return [...v.foes.filter((f) => near.includes(f.uid)), ...biters(v, i)].some((f) => struckBack(v.b, v.me, f).some((x) => wooed(v, x)));
};

/** 반격 자세로 되받아치는 값어치와, 그러다 잃을 체력, 주인에게 줄 피해. 눈길을 끌면 남을 노리던 적까지 나에게 오고, 숨으면 찾아낼 줄 아는 적만 나를 찾는다 */
function riposte(v: View, { cmd, pulls, hides }: Idea): { n: number; toll: number; struck: number } {
  const { me } = v;
  let left = countersOf(me);
  let [n, toll, struck] = [0, 0, 0];
  for (const t of v.threats) {
    if (left <= 0) break;
    const f = t.near && (t.to === me.uid || (pulls && !t.wide)) ? v.foes.find((x) => x.uid === t.from) : undefined;
    if (!f || t.odds <= 0 || (hides && !finds(f, me))) continue;
    // 노릴 사람이 여럿이면 나에게 올 몫만 친다
    const odds = Math.min(1, left, t.odds);
    left -= odds;
    const back = struckBack(v.b, me, f);
    for (const x of back) {
      const amount = ducks(v.b, me, x) || foretold(me, x, moveNo(cmd, 'counter')) || spurns(v.b, me, x) ? 0 : counterBlows(me).reduce((sum, power) => sum + plainDamage(v.b, me, x, power, { kind: 'hit' }, 'counter'), 0);
      const how = { near: true, last: lasts(v.b, x) ? amount : 0 };
      n += blowWorth(v, x, amount, how) * odds;
      toll += tollOf(v, x, amount, how) * odds;
      if (x.mob === v.b.boss) struck += amount * odds;
      const beside = amount > 0 && cleaves(me, { swath: back.length > 1 }) ? otherOf(v.b, me, x) : null;
      if (beside) n += blowWorth(v, beside, amount * habitOf(me, 'halve'), { near: false, last: 0 }) * odds;
    }
  }
  return { n, toll, struck };
}

/** 앞사람들이 다 쓰러뜨릴 것 같아도 빗나갈 수 있다. 그때는 혼자 있는 것처럼 고른다. 그대로 두면 떠날 것은 싸울 상대로 치지 않는다 */
function survey(b: Battle, u: Unit, given: Orders, free: readonly Unit[], auto: boolean, mine?: Order): View {
  const seen = look(b, u, given, mine, free, auto);
  const v = seen.foes.every(departs) ? look(b, u, {}, undefined, free, auto) : seen;
  // 신기루는 걷힌 것으로 두고 셈한다. 늦게 움직여야 닿는 것은 자세마다 따로 본다
  for (const x of [v.b, v.turn]) for (const f of living(x, 'enemy')) if (traitOf(f)?.id === 'mirage') f.form = 0;
  return v;
}

/** 자세까지 정한 일 하나의 값어치 */
interface Weighed {
  idea: Idea;
  order: Order;
  n: number;
  /** 이 값을 셈할 때 그린 차례. 합격기처럼 다시 볼 것이 없으면 없다 */
  line?: string;
}
/** 왕에게 주는 피해. 함께 막아 낼 수 있는지를 볼 때 쓴다 */
const struckBy = (v: View, i: Idea, stance: StanceId): number => i.hits.reduce((n, h) => n + (h.to.mob === v.b.boss ? sent(v, i, h, stance) + shared(v, i, h, stance) + (h.burst ?? 0) : 0), 0);
/** 내 차례나 자세에 따라 맞을 사람이 달라지는 적인지. 줄의 끝을 노리거나, 보통 자세인 사람만 문다 */
const sways = (f: Unit): boolean => queues(f) || traitOf(f)?.id === 'probe';
/** 이 전망에서 할 만한 일과 자세마다의 값어치 */
function weigh(v: View, ideas: Idea[]): Weighed[] {
  const lean = leanOf(v);
  // 자세는 턴이 시작될 때 정해진다. 앞사람이 겁을 씻어 주기로 했어도 이번 턴에는 잡지 못한다
  const poses: StanceId[] = !poised(unitOf(v.now, v.me.uid)) ? ['normal'] : lean ? [lean] : STANCE_IDS;
  // 막을 수 없으면 큰 한 방이 와도 할 일을 한다
  const threats = poses.includes('guard') ? heavies(v) : [];
  /** 때리지 않는 일은 수비부터 본다. 값어치가 같으면 덜 다치고, 체력을 거는 사람보다 확실히 늦게 고친다 */
  const calmly = [...poses].sort((x, y) => Number(y === 'guard') - Number(x === 'guard'));
  /** 이 적의 큰 한 방이 오지 않게 하는 일인지 */
  const stops = (i: Idea, stance: StanceId, f: Unit): boolean => {
    if (fells(v, i, stance, f)) return true;
    const foil = foiled(v, { stance, cmd: i.cmd }, struckBy(v, i, stance));
    return foil?.boss.uid === f.uid && foil.odds >= 0.5;
  };
  // 내가 비키면 다른 사람이 물린다. 그 몫을 빼지 않으면 서로 물러서다가 가장 약한 사람이 맞는다
  const shoved = v.foes.some(sways) ? onOthers(v) : 0;
  const all = ideas.flatMap((i) =>
    (i.hits.length > 0 ? poses : calmly).filter((stance) => meets(v, stance, i.cmd) && (readAs(v.b, stance) === 'guard' || i.cut || threats.every((f) => stops(i, stance, f)))).map((stance) => ({ idea: i, order: { stance, cmd: i.cmd }, n: score(v, i, stance) - shoved })));
  return has(v.me, 'dizzy') ? blurred(v, all) : all;
}
/** 어지러우면 누구를 칠지 모른다. 한 적만 겨누는 일은 누구를 겨누든 모두의 평균으로 본다 */
function blurred(v: View, list: Weighed[]): Weighed[] {
  const same = ({ order: { stance, cmd } }: Weighed): string | null => ('target' in cmd && v.foes.some((f) => f.uid === cmd.target && !dozes(f)) ? JSON.stringify([stance, { ...cmd, target: '' }]) : null);
  return list.map((x) => {
    const key = same(x);
    const alike = key === null ? [x] : list.filter((y) => same(y) === key);
    return { ...x, n: alike.reduce((n, y) => n + y.n, 0) / alike.length };
  });
}

/** 값어치가 가장 큰 것. 할 만한 것이 없으면 null */
const best = (list: readonly Weighed[]): Weighed | null => list.reduce<Weighed | null>((a, x) => (x.n > (a?.n ?? -Infinity) ? x : a), null);

/** 이 명령을 내면 나보다 먼저 움직이는 사람들. 아직 움직이지 않은 사람만 무는 적이 있으면 그보다 먼저 움직일 확률을, 보통 자세만 무는 적이 있으면 그 자세인지를 함께 적는다 */
const before = (b: Battle, u: Unit, given: Orders, { stance, cmd }: Order): string =>
  [...(living(b, 'enemy').some((f) => traitOf(f)?.id === 'probe') ? [stance === 'normal'] : []), ...Object.entries(given).filter(([uid, o]) => turnOf(b, unitOf(b, uid), o.stance, o.cmd) > turnOf(b, u, stance, cmd)).map(([uid]) => uid), ...living(b, 'enemy').filter((f) => traitOf(f)?.id === 'dart').map((f) => leads(b, u, stance, cmd, f).toFixed(1))].join();

function decide(b: Battle, u: Unit, given: Orders, { lead, bag, auto }: { lead: boolean; bag: boolean; auto: boolean }, free: readonly Unit[]): Order {
  if (hushed(b, u, auto)) return quiet(b, u);
  if (!canAct(u) || has(u, 'charm') || living(b, 'enemy').length === 0) return REST;
  const v = survey(b, u, given, free, auto);
  // 합격기의 짝은 함께 나서므로 자세만 고른다. 명령은 쉬기로 채우지만 쉬는 것은 아니다
  if (partnerIn(given) === u.uid) return best(weigh(v, [{ ...restIdea(v), still: false }]))?.order ?? REST;
  const views = new Map([[before(b, u, given, PLAIN), v]]);
  /** 이 명령을 낼 때의 차례로 내다본 것 */
  const at = (order: Order): { line: string; w: View } => {
    const line = before(b, u, given, order);
    const w = views.get(line) ?? survey(b, u, given, free, auto, order);
    views.set(line, w);
    return { line, w };
  };
  // 보통은 보통 자세의 차례로 한 번만 내다본다. 자세마다 맞을 사람이 달라지는 적이 있으면 처음부터 따로 본다
  const poses: readonly StanceId[] = living(b, 'enemy').some(sways) ? STANCE_IDS : ['normal'];
  const lines = new Map<string, Weighed[]>();
  const list = poses.flatMap((stance): Weighed[] => {
    const { line, w } = at({ ...PLAIN, stance });
    // 자세가 달라도 차례는 대개 같다. 모든 자세를 한꺼번에 셈하므로 차례마다 한 번이면 된다
    const all = lines.get(line) ?? weigh(w, ideasOf(w, bag));
    lines.set(line, all);
    return all.filter((x) => poses.length === 1 || x.order.stance === stance).map((x) => ({ ...x, line }));
  });
  // 데려간 사람이 하려던 일은 벌어지지 않고, 합격기는 다른 사람들보다 먼저 나간다. 짝마다 그에 맞게 다시 내다본다
  if (lead) for (const mate of partners(b, u)) {
    const both = survey(b, u, without(given, mate.uid), free, auto, { stance: 'normal', cmd: { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid } });
    list.push(...weigh(both, comboIdeas(both, mate)).map((x) => ({ ...x, n: x.n + forgone(both, given, x.order) })));
  }
  // 내다본 차례와 달리 고른 명령에서 앞뒤가 바뀌는 사람이 있으면 그 차례로 다시 셈한다
  for (;;) {
    const x = best(list);
    if (!x) return REST;
    if (x.line === undefined) return x.order;
    const { line, w } = at(x.order);
    if (x.line === line) return x.order;
    x.line = line;
    const i = again(w, x.idea);
    x.n = (i && weigh(w, [i]).find((y) => y.order.stance === x.order.stance)?.n) ?? -Infinity;
  }
}

/** 두 번 훑는다. 두 번째에는 서로가 고른 것을 알고 다시 고른다 */
const PASSES = 2;

/** 누가 이만큼 아래로 다치면 아끼던 힘을 다 쓴다 */
const SPARE = 0.5;
/** 고치는 일이 아니면 앞의 적을 때리기만 하는 명령으로 바꾼다. 처음 하는 사람이 해 볼 일을 동료가 다 해 버리지 않게 한다. 주인 앞이거나 누가 크게 다쳤으면 그대로 둔다 */
export function soften(b: Battle, orders: Orders): Orders {
  if (b.boss || b.units.some((u) => u.side === 'ally' && ratio(u) < SPARE)) return orders;
  return Object.fromEntries(Object.entries(orders).map(([uid, o]) => {
    if (o.cmd.kind === 'item' || (o.cmd.kind === 'skill' && SKILLS[o.cmd.skill].mend)) return [uid, o];
    const [foe] = aimable(b, unitOf(b, uid), 'near');
    return [uid, { stance: 'normal', cmd: foe ? { kind: 'attack', target: foe.uid } : { kind: 'rest' } }];
  }));
}

/** 이미 정한 명령을 보고 나머지 사람의 명령을 함께 고른다. 스스로 나서는 자동에서는 lead가 있다. full을 끄면 합격기와 가방은 사람이 쓰게 남겨 두고, 자세도 보통과 수비만 잡는다. lead는 합격기까지 맡고, 가방은 손이 큰 사람이 있으면 그 사람이 맡는다 */
export function chooseOrders(b: Battle, who: Unit[], given: Orders = {}, lead: Unit | null = null, full = true): Orders {
  const plan: Orders = { ...given };
  const others = (u: Unit): string => JSON.stringify(without(plan, u.uid));
  /** 저마다 고를 때 본 남의 명령 */
  const known = new Map<string, string>();
  const keeper = lead && (who.find((u) => u.arts.includes('bighand') && canAct(u) && !has(u, 'charm')) ?? lead);
  const choose = (u: Unit, free: readonly Unit[]): void => {
    known.set(u.uid, others(u));
    plan[u.uid] = decide(b, u, without(plan, u.uid), { lead: full && u === lead, bag: full && u === keeper, auto: lead !== null }, free);
  };
  // 혼자 고를 때는 다시 볼 것이 없다
  for (let pass = who.length > 1 ? 0 : PASSES - 1; pass < PASSES; pass++) {
    // 마지막으로 훑을 때는 아직 차례가 오지 않은 사람만 나를 보고 다시 고른다
    who.forEach((u, i) => choose(u, pass < PASSES - 1 ? who : who.slice(i + 1)));
  }
  // 뒷사람이 명령을 고쳤으면, 옛 명령을 믿고 고른 사람은 다시 고른다
  for (const u of who) if (known.get(u.uid) !== others(u)) choose(u, []);
  const plain = (o: Order): Order => (full || o.stance === 'guard' ? o : { ...o, stance: 'normal' });
  return Object.fromEntries(who.map((u) => [u.uid, plain(plan[u.uid]!)]));
}

/** 자동 전투의 명령. 주인과 왕 앞에서 합격기와 가방과 모든 자세까지 맡기는 것은 이야기 난이도뿐이다 */
export const autoOrders = (b: Battle, able: Unit[]): Orders => chooseOrders(b, able, {}, able[0], b.boss === null || b.difficulty === 'story');

/** 지휘하지 않을 때, 이미 정한 명령을 보고 나머지 동료가 스스로 할 일 */
export const followOrders = (b: Battle, given: Orders): Orders => chooseOrders(b, living(b, 'ally').filter((u) => canAct(u) && !has(u, 'charm') && !given[u.uid]), given);
