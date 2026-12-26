import { charmOf } from '../../data/gear';
import { MOB_SKILLS, SKILLS, STANCES, STANCE_IDS, comboOf } from '../../data/skills';
import { TRAITS } from '../../data/traits';
import { LEANS, NAMED_MAX, SILENT, blockedBy, braceOf, called, canAct, counterPower, countersOf, dueling, has, living, plainDamage, poised, skillTargets, stands, struckBack, topples, traitOf, unitOf } from '../battle';
import type { Battle, Order, StanceId, Unit } from '../types';
import { comboIdeas, ideasOf, partners, restIdea, type Idea } from './ideas';
import { SURE, partnerIn, without, type Orders } from './foresee';
import { blowWorth, hpWorth, incoming, leans, lifeWorth, look, markOf, meets, menace, morrow, mpWorth, peril, popOf, sooner, spared, type View } from './view';

export type { Orders } from './foresee';

// 동료가 스스로 고르는 명령. 자동 전투에서는 주인공도 이것을 쓴다

const REST: Order = { stance: 'guard', cmd: { kind: 'rest' } };

// 적의 예고 가운데 셈으로 재지 않고 따로 챙기는 것

/** 이름이 불렸고, 대답하면 위험한지. 동료는 언제나 조용히 넘긴다. 자동으로 싸우는 주인공은 한 번 대답해 본 뒤에야 안다 */
const hushed = (b: Battle, u: Unit): boolean => called(b, u) && (u.uid !== 'me' || (u.mem.named ?? 0) >= NAMED_MAX - 2);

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
    const { reach, power, brace } = MOB_SKILLS[f.plan.skill];
    return (reach === 'all' && power >= HEAVY) || (brace === true && markOf(v.b, f)?.uid === v.me.uid);
  });

/** 이 자세로 때릴 때의 배율. 선공으로 칠 때 더 아픈 노리개가 있다 */
const dealOf = (u: Unit, stance: StanceId): number => STANCES[stance].deal * (stance === 'first' ? 1 + (charmOf(u)?.firsts ?? 0) : 1);

/** 이 적이 움직이기 전에 확실히 쓰러뜨리거나, 기대는 것을 없애거나, 싸움을 끝내는지 */
function fells(v: View, i: Idea, stance: StanceId, f: Unit): boolean {
  if (i.later || sooner(v, stance, i.cmd, f) < 1) return false;
  // 나보다 늦게 움직이는 사람이 깎을 몫은 아직 남아 있다
  const down = i.hits.filter((h) => (h.n - (h.last ?? 0)) * dealOf(v.me, stance) * SURE + (h.burst ?? 0) >= v.onTurn.get(h.to.uid)!).map((h) => h.to);
  return down.some((x) => x.uid === f.uid || x.mob === v.b.boss || leans(f, x));
}

/** 이름이 불렸을 때. 대답한 것이 되지 않는 일만 한다 */
function quiet(b: Battle, u: Unit): Order {
  const skill = u.slots.find((id) => SILENT.some((s) => s === SKILLS[id].gives?.status) && blockedBy(b, u, id) === null);
  if (!skill) return REST;
  return { stance: 'guard', cmd: { kind: 'skill', skill, target: SKILLS[skill].target === 'enemy' ? skillTargets(b, u, skill)[0]?.uid : undefined } };
}

/** 이 자세로 이 일을 할 때의 값어치 */
function score(v: View, idea: Idea, stance: StanceId): number {
  // 반격 자세로는 기본 공격 대신 기다렸다가 되받아친다. 칼에 바른 독도 묻지 않고, 되받아 맞을 것도 없다
  const i = stance === 'counter' && idea.cmd.kind === 'attack' ? { ...idea, hits: [], gain: 0, draws: 0 } : idea;
  // 턴 끝에 떨어지는 것은 자세와 상관없이 들어간다
  const deal = i.later ? 1 : dealOf(v.me, stance);
  let n = i.gain;
  let dealt = 0;
  /** 터뜨려서 잃을 체력. 값어치는 blowWorth가 이미 뺐으므로 쓰러질 위험에만 넣는다 */
  let pops = 0;
  /** 먼저 쓰러뜨려 이번 턴에 때리지 못하게 될 적과 그 확률 */
  const spare = new Map<string, number>();
  const felled = new Set<string>();
  if (stance === 'counter') {
    const back = riposte(v, i);
    n += back.n;
    pops += back.pops;
  }
  for (const h of i.hits) {
    const amount = h.n * deal + (h.burst ?? 0);
    const last = (h.last ?? 0) * deal;
    dealt += Math.min(h.to.hp, h.n * deal);
    const how = { burns: h.burns, near: i.near, later: i.later, last };
    n += blowWorth(v, h.to, amount, how);
    pops += popOf(v, h.to, amount, how);
    if (!i.later && topples(h.to, amount, h.burns === true)) n += menace(v, h.to) * sooner(v, stance, i.cmd, h.to);
    if (amount - last >= h.to.hp) felled.add(h.to.uid);
    // 움직이기 전에 쓰러뜨리면 이번 턴에 맞을 것도 없어진다
    if (!i.later && amount - last >= h.to.hp) for (const { than, worth } of spared(v, h.to)) {
      const odds = sooner(v, stance, i.cmd, than);
      n += worth * odds;
      spare.set(than.uid, odds);
    }
  }
  for (const h of i.haste) n += h.worth * sooner(v, stance, i.cmd, h.than);
  // 버티는 것은 이번 턴에 받을 것까지 모두 받은 몸으로 셈한다
  const hp = unitOf(v.b, v.me.uid).hp - i.paid;
  if (dealt > 0 && i.back > 0) n += hpWorth(v, v.me, hp, Math.min(v.me.maxHp, hp + dealt * i.back));
  const take = braceOf(v.me, stance) * (i.still ? 1 - (charmOf(v.me)?.still ?? 0) : 1);
  const wound = Math.max(0, incoming(v, v.me.uid) + i.draws) * take;
  n -= hpWorth(v, v.me, hp - wound, hp);
  // 체력을 거는 일은 다음 턴을 버틸 수 있는지도 본다
  if (i.paid > 0 && !v.foes.every((f) => felled.has(f.uid) || (v.b.boss && f.mob !== v.b.boss))) {
    const next = { ...v, threats: morrow(v) };
    const risk = (left: number): number => peril(next, v.me.uid, Math.max(1, Math.min(v.me.maxHp, left - wound - pops + v.care)), { keep: (t) => (felled.has(t.from) ? 0 : 1) });
    n -= lifeWorth(v, 0.3) * (risk(hp) - risk(hp + i.paid));
  }
  const { guards, draws = 0 } = charmOf(v.me) ?? {};
  if (stance === 'guard') n += mpWorth(v, v.me, Math.min(v.me.maxMp - v.me.mp, v.me.maxMp * draws));
  // 수비로 넘기면 껍데기가 생기는 노리개는 다음 턴의 한 대를 막아 준다. 이번 턴에 나를 노리는 가장 큰 한 대로 어림한다
  if (stance === 'guard' && guards && !v.me.mem.shell) n += hpWorth(v, v.me, v.me.maxHp - (1 - TRAITS.shell.by) * Math.max(0, ...v.threats.filter((t) => t.to === v.me.uid).map((t) => t.amount)), v.me.maxHp);
  // 버티지 못할지도 모르면 크게 꺼린다
  return n - lifeWorth(v, 0.3) * peril(v, v.me.uid, hp - pops, { take, more: i.draws, keep: (t) => 1 - (spare.get(t.from) ?? 0) });
}

/** 반격 자세로 되받아치는 값어치와, 그러다 터뜨려서 잃을 체력. 눈길을 끌면 남을 노리던 적까지 나에게 오고, 숨으면 앞을 못 보는 적만 나를 찾는다 */
function riposte(v: View, { pulls, hides }: Idea): { n: number; pops: number } {
  const { me } = v;
  let left = countersOf(me);
  let [n, pops] = [0, 0];
  for (const t of v.threats) {
    if (left <= 0) break;
    const f = t.near && (t.to === me.uid || (pulls && !t.wide)) ? v.foes.find((x) => x.uid === t.from) : undefined;
    if (!f || t.odds <= 0 || (hides && traitOf(f)?.id !== 'blind')) continue;
    // 노릴 사람이 여럿이면 나에게 올 몫만 친다
    const odds = Math.min(1, left, t.odds);
    left -= odds;
    for (const x of struckBack(v.b, me, f)) {
      const amount = plainDamage(v.b, me, x, counterPower(me), { kind: 'hit' }, 'counter');
      const how = { near: true, last: stands(x) ? amount : 0 };
      n += blowWorth(v, x, amount, how) * odds;
      pops += popOf(v, x, amount, how) * odds;
    }
  }
  return { n, pops };
}

/** 앞사람들이 다 쓰러뜨릴 것 같아도 빗나갈 수 있다. 그때는 혼자 있는 것처럼 고른다 */
function survey(b: Battle, u: Unit, given: Orders, free: readonly Unit[], mine?: Order): View {
  const v = look(b, u, given, mine, free);
  return v.foes.length > 0 ? v : look(b, u, {}, undefined, free);
}

/** 이 전망에서 할 만한 일과 자세마다의 값어치 */
function weigh(v: View, ideas: Idea[]): { order: Order; n: number }[] {
  const lean = leanOf(v);
  // 자세는 턴이 시작될 때 정해진다. 앞사람이 겁을 씻어 주기로 했어도 이번 턴에는 잡지 못한다
  const poses: StanceId[] = !poised(unitOf(v.now, v.me.uid)) ? ['normal'] : lean ? [lean] : STANCE_IDS;
  // 막을 수 없으면 큰 한 방이 와도 할 일을 한다
  const threats = poses.includes('guard') ? heavies(v) : [];
  return ideas.flatMap((i) =>
    poses.filter((stance) => meets(v, stance, i.cmd) && (stance === 'guard' || i.cut || threats.every((f) => fells(v, i, stance, f)))).map((stance) => ({ order: { stance, cmd: i.cmd }, n: score(v, i, stance) })));
}

function decide(b: Battle, u: Unit, given: Orders, lead: boolean, free: readonly Unit[]): Order {
  if (hushed(b, u)) return quiet(b, u);
  if (!canAct(u) || has(u, 'charm') || living(b, 'enemy').length === 0) return REST;
  const v = survey(b, u, given, free);
  // 합격기의 짝은 함께 나서므로 자세만 고른다. 명령은 쉬기로 채우지만 쉬는 것은 아니다
  const list = weigh(v, partnerIn(given) === u.uid ? [{ ...restIdea(v), still: false }] : ideasOf(v, lead));
  // 데려간 사람이 하려던 일은 벌어지지 않고, 합격기는 다른 사람들보다 먼저 나간다. 짝마다 그에 맞게 다시 내다본다
  if (lead) for (const mate of partners(b, u)) {
    const both = survey(b, u, without(given, mate.uid), free, { stance: 'normal', cmd: { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid } });
    list.push(...weigh(both, comboIdeas(both, mate)));
  }
  return list.reduce<(typeof list)[0] | null>((a, x) => (a === null || x.n > a.n ? x : a), null)?.order ?? REST;
}

/** 두 번 훑는다. 두 번째에는 서로가 고른 것을 알고 다시 고른다 */
const PASSES = 2;

/** 이미 정한 명령을 보고 나머지 사람의 명령을 함께 고른다. lead는 가방과 합격기까지 맡는다 */
export function chooseOrders(b: Battle, who: Unit[], given: Orders = {}, lead: Unit | null = null): Orders {
  const plan: Orders = { ...given };
  // 혼자 고를 때는 다시 볼 것이 없다
  for (let pass = who.length > 1 ? 0 : PASSES - 1; pass < PASSES; pass++) {
    // 마지막으로 훑을 때는 아직 차례가 오지 않은 사람만 나를 보고 다시 고른다
    who.forEach((u, i) => {
      plan[u.uid] = decide(b, u, without(plan, u.uid), u === lead, pass < PASSES - 1 ? who : who.slice(i + 1));
    });
  }
  return Object.fromEntries(who.map((u) => [u.uid, plan[u.uid]!]));
}
