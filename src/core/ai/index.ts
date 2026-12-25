import { MOB_SKILLS, SKILLS, STANCES, STANCE_IDS } from '../../data/skills';
import { LEANS, NAMED_MAX, SILENT, blockedBy, braceOf, called, canAct, counterPower, has, living, plainDamage, poised, reachable, skillTargets } from '../battle';
import type { Battle, Order, StanceId, Unit } from '../types';
import { ideasOf, restIdea, type Idea } from './ideas';
import { SURE, blowWorth, counters, hpWorth, incoming, leans, lifeWorth, look, markOf, peril, sooner, spared, type Orders, type View } from './view';

export type { Orders } from './view';

// 동료가 스스로 고르는 명령. 자동 전투에서는 주인공도 이것을 쓴다

const REST: Order = { stance: 'guard', cmd: { kind: 'rest' } };

// 적의 예고 가운데 셈으로 재지 않고 따로 챙기는 것

/** 이름이 불렸고, 대답하면 위험한지. 동료는 언제나 조용히 넘긴다. 자동으로 싸우는 주인공은 한 번 대답해 본 뒤에야 안다 */
const hushed = (b: Battle, u: Unit): boolean => called(b, u) && (u.uid !== 'me' || (u.mem.named ?? 0) >= NAMED_MAX - 2);

/** 나와 씨름하려는 적이 있으면 잡을 자세. 몸이 쏠린 쪽은 두 번에 한 번만 알아본다. 사람이 보고 고르는 보람을 남긴다 */
function leanOf(v: View): StanceId | null {
  const f = v.acting.find((x) => x.plan?.kind === 'skill' && x.plan.skill === 'wrestle' && markOf(v.b, x)?.uid === v.me.uid);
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

/** 이 적이 움직이기 전에 확실히 쓰러뜨리거나, 기대는 것을 없애거나, 싸움을 끝내는지 */
function fells(v: View, i: Idea, stance: StanceId, f: Unit): boolean {
  if (sooner(v, stance, i.cmd, f) < 1 || (i.cmd.kind === 'skill' && SKILLS[i.cmd.skill].later)) return false;
  const down = i.hits.filter((h) => h.n * STANCES[stance].deal * SURE >= h.to.hp).map((h) => h.to);
  return down.some((x) => x.uid === f.uid || x.mob === v.b.boss || leans(f, x));
}

/** 이름이 불렸을 때. 대답한 것이 되지 않는 일만 한다 */
function quiet(b: Battle, u: Unit): Order {
  const skill = u.slots.find((id) => SILENT.some((s) => s === SKILLS[id].gives?.status) && blockedBy(b, u, id) === null);
  if (!skill) return REST;
  return { stance: 'guard', cmd: { kind: 'skill', skill, target: SKILLS[skill].target === 'enemy' ? skillTargets(b, u, skill)[0]?.uid : undefined } };
}

/** 이 자세로 이 일을 할 때의 값어치 */
function score(v: View, i: Idea, stance: StanceId): number {
  const { deal } = STANCES[stance];
  let n = i.gain;
  let dealt = 0;
  /** 먼저 쓰러뜨려 이번 턴에 때리지 못하게 될 적과 그 확률 */
  const spare = new Map<string, number>();
  if (stance === 'counter') n += riposte(v, i.pulls);
  // 반격 자세로는 기본 공격 대신 기다렸다가 되받아친다
  if (stance !== 'counter' || i.cmd.kind !== 'attack') for (const h of i.hits) {
    const amount = h.n * deal;
    dealt += Math.min(h.to.hp, amount);
    n += blowWorth(v, h.to, amount);
    // 움직이기 전에 쓰러뜨리면 이번 턴에 맞을 것도 없어진다
    if (amount >= h.to.hp) for (const { than, worth } of spared(v, h.to)) {
      const odds = sooner(v, stance, i.cmd, than);
      n += worth * odds;
      spare.set(than.uid, odds);
    }
  }
  for (const h of i.haste) n += h.worth * sooner(v, stance, i.cmd, h.than);
  const hp = v.me.hp - i.paid;
  if (dealt > 0 && i.back > 0) n += hpWorth(v, v.me, hp, Math.min(v.me.maxHp, hp + dealt * i.back));
  const take = braceOf(v.me, stance);
  n -= hpWorth(v, v.me, hp - Math.max(0, incoming(v, v.me.uid) + i.draws) * take, hp);
  // 버티지 못할지도 모르면 크게 꺼린다
  return n - lifeWorth(v, 0.3) * peril(v, v.me.uid, hp, { take, more: i.draws, keep: (t) => 1 - (spare.get(t.from) ?? 0) });
}

/** 반격 자세로 되받아치는 값어치. pulls면 남을 노리던 적까지 나에게 온다 */
function riposte(v: View, pulls: boolean): number {
  const { me } = v;
  let left = counters(me);
  let n = 0;
  for (const t of v.threats) {
    if (left <= 0) break;
    const f = t.near && (t.to === me.uid || (pulls && !t.wide)) ? v.foes.find((x) => x.uid === t.from) : undefined;
    if (!f || t.odds <= 0) continue;
    // 노릴 사람이 여럿이면 나에게 올 몫만 친다
    const odds = Math.min(1, left, t.odds);
    left -= odds;
    const others = me.arts.includes('riposte') ? reachable(v.b, me, 'near').filter((x) => x.uid !== f.uid) : [];
    for (const x of [f, ...others]) n += blowWorth(v, x, plainDamage(me, x, counterPower(me), { kind: 'hit' }, 'counter')) * odds;
  }
  return n;
}

function decide(b: Battle, u: Unit, given: Orders, lead: boolean): Order {
  if (hushed(b, u)) return quiet(b, u);
  if (!canAct(u) || has(u, 'charm') || living(b, 'enemy').length === 0) return REST;
  // 앞사람들이 다 쓰러뜨릴 것 같아도 빗나갈 수 있다. 그때는 혼자 있는 것처럼 고른다
  const planned = look(b, u, given);
  const v = planned.foes.length > 0 ? planned : look(b, u, {});
  const lean = leanOf(v);
  const threats = lean ? [] : heavies(v);
  const poses: StanceId[] = lean ? [lean] : !poised(u) ? ['normal'] : STANCE_IDS;
  // 합격기의 짝은 함께 나서므로 자세만 고른다
  const paired = Object.values(given).some((o) => o.cmd.kind === 'combo' && o.cmd.mate === u.uid);
  let best: { order: Order; n: number } | null = null;
  for (const i of paired ? [restIdea(v)] : ideasOf(v, lead)) {
    for (const stance of poses) {
      if (stance !== 'guard' && !i.cut && !threats.every((f) => fells(v, i, stance, f))) continue;
      const n = score(v, i, stance);
      if (!best || n > best.n) best = { order: { stance, cmd: i.cmd }, n };
    }
  }
  return best?.order ?? REST;
}

/** 두 번 훑는다. 두 번째에는 서로가 고른 것을 알고 다시 고른다 */
const PASSES = 2;

/** 이미 정한 명령을 보고 나머지 사람의 명령을 함께 고른다. lead는 가방과 합격기까지 맡는다 */
export function chooseOrders(b: Battle, who: Unit[], given: Orders = {}, lead: Unit | null = null): Orders {
  const plan: Orders = { ...given };
  // 혼자 고를 때는 다시 볼 것이 없다
  for (let pass = who.length > 1 ? 0 : PASSES - 1; pass < PASSES; pass++) {
    for (const u of who) {
      const { [u.uid]: _, ...others } = plan;
      plan[u.uid] = decide(b, u, others, u === lead);
    }
  }
  return Object.fromEntries(who.map((u) => [u.uid, plan[u.uid]!]));
}
