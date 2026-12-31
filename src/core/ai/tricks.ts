import { ARTS } from '../../data/classes';
import { MOB_SKILLS, SKILLS } from '../../data/skills';
import { TRAITS } from '../../data/traits';
import {
  SURE, assails, borrowed, canAct, cudOf, elemOf, gluttons, has, hungBy, keptIn, living, lunges, marchOf, pends, plainDamage, pounces, reachable, roused, rovesTo, shovers, sleepy, stoutest, tipped, topplers, traitOf, trapFor, tugged, unitOf, waitOf,
} from '../battle';
import type { Command, Order, SkillId, StanceId, Unit } from '../types';
import type { Idea } from './ideas';
import { ails, atTurn, danger, dazeWorth, harmWorth, hpWorth, lifeWorth, markOf, menace, rateOf, shaky, type View } from './view';

// 맞은 자리에서 버릇을 부리는 적들과, 띠의 마지막 네 신이 준 기운에 매기는 값

/** 이 한 번에 확실히 쓰러질 만큼 맞는지 */
const falls = (h: Idea['hits'][number]): boolean => h.n * SURE + (h.burst ?? 0) >= h.to.hp;
/** 이만큼 맞을 때 잃는 값과 쓰러질 위험 */
const hurts = (v: View, m: Unit, n: number): number => (has(m, 'vajra') ? 0 : hpWorth(v, m, m.hp - n, m.hp) + lifeWorth(v, 0.3) * shaky(m.hp, n));
/** 다른 사람이 이번 턴에 이 적을 치기로 했는지. 앞섰는지는 가리지 않는다 */
const pokers = (v: View, f: Unit): Command[] =>
  Object.entries(v.given).flatMap(([uid, o]) => (uid !== v.me.uid && aims(v, uid, o, f) && !(o.cmd.kind === 'attack' && o.stance === 'counter') ? [o.cmd] : []));
const aims = (v: View, uid: string, o: Order, f: Unit): boolean =>
  assails(o.cmd) && (('target' in o.cmd && o.cmd.target === f.uid) || (o.cmd.kind === 'skill' && SKILLS[o.cmd.skill].target === 'foes' && !SKILLS[o.cmd.skill].later) || rovesTo(v.b, unitOf(v.b, uid), o, f));
/** 아직 명령을 정하지 않은 사람 수 */
const open = (v: View): number => v.mates.filter((m) => m.uid !== v.me.uid && canAct(m) && !v.given[m.uid]).length;

/** 때리는 일에 버릇들이 보태는 것 */
export function addTricks(v: View, i: Idea): void {
  if (i.later) return;
  const { cmd } = i;
  if (cmd.kind !== 'attack' && cmd.kind !== 'skill' && cmd.kind !== 'combo') return;
  const crew = cmd.kind === 'combo' ? 2 : 1;
  for (const h of [...i.hits]) {
    if (h.n <= 0) continue;
    const f = atTurn(v, h.to);
    switch (traitOf(h.to)?.id) {
      case 'whirl':
        addSpin(v, i, h, f);
        break;
      case 'savory':
        // 흉내 낸 불에도 냄새가 퍼진다
        if ((elemOf(cmd) ?? (cmd.kind === 'attack' ? borrowed(v.turn, v.me) : undefined)) === 'fire' && !falls(h)) for (const m of gluttons(v.turn, f)) i.haste.push({ than: m, worth: menace(v, m) + harmWorth(v, Math.min(h.to.hp, h.to.maxHp * TRAITS.savory.by)) });
        break;
      case 'leaky': {
        const { hits } = TRAITS.leaky;
        const holes = (f.mem.holes ?? 0) + crew;
        if (holes >= hits) Object.assign(h, { burst: Infinity, last: 0 });
        else i.gain += (harmWorth(v, Math.max(0, h.to.hp - h.n)) * crew) / (hits - (f.mem.holes ?? 0));
        break;
      }
      case 'scoop':
        if (falls(h)) i.gain += v.mates.reduce((n, m) => n + Object.keys(m.mem).filter((key) => key.startsWith('kept:')).length * harmWorth(v, rateOf(v, m)) * RETURNS, 0);
        else if (cmd.kind === 'skill' && SKILLS[cmd.skill].wait > 0 && !keptIn(v.me, cmd.skill)) i.gain -= harmWorth(v, rateOf(v, v.me)) * RETURNS;
        break;
      case 'clatter':
        if (!falls(h)) addRattle(v, i, f);
        break;
      case 'dough':
        addTug(v, i, h, f);
        break;
      case 'hoist': {
        const hung = f.form === 1 ? hungBy(v.turn, f) : undefined;
        if (!hung) break;
        const to = v.foes.find((x) => x.uid === hung.uid);
        if (to) i.hits.push({ to, n: 0, burst: to.maxHp * TRAITS.hoist.by });
        i.gain += dazeWorth(v, 1);
        break;
      }
      case 'shards':
        if (h.n >= h.to.hp && !has(v.me, 'vajra') && !has(v.me, 'steady')) i.gain -= harmWorth(v, rateOf(v, v.me)) * TRAITS.shards.turns;
        break;
    }
  }
  addTrap(v, i);
}
/** 담긴 기술 하나를 돌려받거나 잃는 것을 한 턴의 피해에 견준 몫 */
const RETURNS = 0.6;

/** 맞은 쥐불통이 다음 사람에게로 넘어간다 */
function addSpin(v: View, i: Idea, h: Idea['hits'][number], f: Unit): void {
  if (falls(h) || !pends(v.turn, f) || f.plan?.kind !== 'skill') return;
  const line = reachable(v.turn, f, 'any');
  const now = markOf(v.turn, f);
  const at = line.findIndex((m) => m.uid === now?.uid);
  const next = line[(at + 1) % line.length];
  if (!now || !next || next.uid === now.uid) return;
  const { power, elem } = MOB_SKILLS[f.plan.skill];
  const cost = (m: Unit): number => hurts(v, unitOf(v.b, m.uid), plainDamage(v.turn, f, m, f.atk * power, { kind: 'skill', elem }));
  i.haste.push({ than: h.to, worth: cost(now) - cost(next) });
}

/** 울린 워낭에 곁의 적이 모두 나에게 몰린다. 남을 노리던 것이 나에게 오므로, 버틸 만한 사람이 울려야 한다 */
function addRattle(v: View, i: Idea, f: Unit): void {
  let sum = 0;
  for (const m of roused(v.turn, f)) {
    const n = plainDamage(v.turn, m, v.me, m.atk, { kind: 'hit' });
    sum += n;
    i.haste.push({ than: m, worth: menace(v, m) - hpWorth(v, v.me, v.me.hp - n, v.me.hp) - lifeWorth(v, 0.3) * (shaky(v.me.hp, sum) - shaky(v.me.hp, sum - n)) });
  }
}

/** 가까이와 멀리서 함께 당기면 뚝 끊어진다 */
function addTug(v: View, i: Idea, h: Idea['hits'][number], f: Unit): void {
  if (f.mem.cut === v.b.round) return;
  const near = (cmd: Command): number => (cmd.kind === 'attack' || (cmd.kind === 'skill' && SKILLS[cmd.skill].reach === 'near') ? NEAR : FAR);
  const [mine, had] = [i.near ? NEAR : FAR, pokers(v, f).reduce((bits, cmd) => bits | near(cmd), tugged(v.turn, f))];
  const snap = TRAITS.dough.by * h.to.maxHp;
  if (had !== 0 && (had | mine) === (NEAR | FAR)) Object.assign(h, { burst: (h.burst ?? 0) + (had === (NEAR | FAR) ? 0 : snap) });
  // 아직 아무도 당기지 않았으면, 뒤에 고를 사람이 반대쪽을 맡을 수 있다
  else if (had === 0 && open(v) > 0) i.gain += harmWorth(v, Math.min(h.to.hp, snap)) * 0.4;
}
const [NEAR, FAR] = [1, 2];

/** 맨 먼저 가까이서 덤비면 덫에 물린다. 덤비려는 적이 있으면 그보다 늦게 나설수록 낫다 */
function addTrap(v: View, i: Idea): void {
  const trap = lunges(i.cmd) ? trapFor(v.turn, v.me) : undefined;
  const trait = trap && traitOf(trap);
  if (!trap || trait?.id !== 'snap' || i.hits.some((h) => h.to.uid === trap.uid && falls(h))) return;
  const n = plainDamage(v.turn, trap, v.me, trap.atk * MOB_SKILLS[trait.skill].power, { kind: 'skill' });
  const rushers = v.acting.filter((f) => pounces(f) && trapFor(v.b, f) !== undefined);
  if (rushers.length === 0) {
    i.draws += n;
    return;
  }
  // 가장 빠른 것 하나가 대신 물려 준다
  const first = rushers.reduce((a, f) => (f.spd > a.spd ? f : a));
  i.haste.push({ than: first, worth: -hurts(v, v.me, n) - harmWorth(v, Math.min(first.hp, first.maxHp * TRAITS.snap.at)) });
}

/** 맹공으로 함께 치면 돌절구가 엎어진다. 아직 정하지 않은 사람까지 모여야 엎어지면 제 몫만 친다 */
export function shoveWorth(v: View, i: Idea, stance: StanceId): number {
  const duo = i.cmd.kind === 'combo';
  if (i.later || (stance !== 'assault' && !duo)) return 0;
  return i.hits.reduce((n, h) => {
    const f = atTurn(v, h.to);
    if (traitOf(f)?.id !== 'tipover' || h.n <= 0 || falls(h) || tipped(v.b, f)) return n;
    const pledged = Object.entries(v.given).filter(([uid, o]) => uid !== v.me.uid && aims(v, uid, o, f) && (o.stance === 'assault' || o.cmd.kind === 'combo')).map(([uid]) => uid);
    const [need, had, crew] = [topplers(v.b), new Set([...shovers(v.turn, f), ...pledged]).size, duo ? 2 : 1];
    if (had >= need || had + crew + open(v) < need) return n;
    const worth = menace(v, h.to) + danger(v, h.to) * TRAITS.tipover.turns;
    return n + (had + crew >= need ? worth : worth / need);
  }, 0);
}

/** 치지 않는 일을 하면 글 읽는 소리에 졸린다. 아무도 건드리지 않은 적은 재워 두는 것이 낫다 */
export function lullWorth(v: View, i: Idea, stance: StanceId): number {
  const reader = v.foes.find((f) => traitOf(f)?.id === 'lull' && canAct(f));
  if (!reader || i.hits.some((h) => h.to.uid === reader.uid && falls(h))) return 0;
  const idle = i.later || !assails(i.cmd) || (i.cmd.kind === 'attack' && stance === 'counter');
  const nods = idle && !has(v.me, 'vajra') ? ails(v, v.me, 'drowsy', TRAITS.lull.turns) : 0;
  const asleep = sleepy(v.b).foes;
  return -nods - i.hits.reduce((n, h) => n + (h.n > 0 && !falls(h) && asleep.some((f) => f.uid === h.to.uid) && pokers(v, h.to).length === 0 ? danger(v, h.to) : 0), 0);
}

/** 나를 받으려는 송아지에게는 맹공으로, 나를 내리찍는 떡메에는 수비로 맞선다 */
export const poseWorth = (v: View, stance: StanceId): number =>
  v.acting.reduce((n, f) => {
    const trait = traitOf(f);
    if ((trait?.id !== 'ram' && trait?.id !== 'pound') || f.plan?.kind !== 'skill' || f.plan.skill !== trait.skill || markOf(v.b, f)?.uid !== v.me.uid) return n;
    const odds = v.threats.filter((t) => t.from === f.uid && t.to === v.me.uid).reduce((sum, t) => sum + t.odds * t.lands, 0);
    if (trait.id === 'ram') return stance === 'assault' ? n + odds * (danger(v, f) * TRAITS.ram.turns + dazeWorth(v, TRAITS.ram.turns)) : n;
    const to = stoutest(living(v.b, 'enemy').filter((x) => x.uid !== f.uid)) ?? f;
    return stance === 'guard' ? n + odds * harmWorth(v, Math.min(to.hp, to.maxHp * TRAITS.pound.at)) : n;
  }, 0);

/** 띠의 마지막 네 신이 준 기운이 이 일에 보태는 값. 더 아프게 때리는 것은 예상 피해에 이미 들어 있다 */
export function giftWorth(v: View, i: Idea, { stance, cmd }: Order): number {
  const { me } = v;
  let n = 0;
  if (cmd.kind === 'rest' && me.arts.includes('cudchew')) n += cudOf(v.b, me).reduce((sum, x) => sum + harmWorth(v, Math.min(x.to.hp, x.n)), 0);
  if (stance === 'first' && me.arts.includes('skipthree') && i.hits.some((h) => h.n > 0)) n += waiting(me, i, cmd) * harmWorth(v, rateOf(v, me)) * SKIP * ARTS.skipthree.by;
  const last = cmd.kind === 'combo' ? unitOf(v.b, cmd.mate) : me;
  if (!assails(cmd) && [me, last].some((x) => x.arts.includes('offbeat'))) {
    const line = marchOf(v.now, { ...v.given, [me.uid]: { stance, cmd } });
    const next = line[line.findIndex((x) => x.uid === last.uid) + 1];
    const mate = next && next.cmd.kind !== 'combo' && assails(next.cmd) ? unitOf(v.b, next.uid) : undefined;
    if (mate) n += harmWorth(v, rateOf(v, mate) * ARTS.offbeat.by);
  }
  return n;
}
/** 이번 턴이 지나도 더 기다려야 할 기술의 수. 이번에 쓰는 것도 세고, 소쿠리에 담긴 것과 담길 것은 뺀다 */
function waiting(me: Unit, i: Idea, cmd: Command): number {
  const old = (Object.keys(me.cooldown) as SkillId[]).filter((id) => me.cooldown[id]! > 1 && !keptIn(me, id)).length;
  const fresh = cmd.kind === 'skill' && waitOf(me, cmd.skill) > 0 && !i.hits.some((h) => traitOf(h.to)?.id === 'scoop');
  return old + Number(fresh);
}
/** 기다리는 기술 하나가 한 턴 일찍 돌아오는 것을 한 턴의 피해에 견준 몫 */
const SKIP = 0.15;
