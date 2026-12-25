import { ARTS, CLASSES } from '../../data/classes';
import { ITEMS } from '../../data/items';
import { MOBS } from '../../data/mobs';
import { COMBOS, MOB_SKILLS, SKILLS, masteryBoost, raisedAt, type MobSkillDef } from '../../data/skills';
import { STATUSES } from '../../data/status';
import {
  COUNTERS, bestow, canAct, caught, clearStatus, coat, critMean, encore, evadeOf, fallen, foil, force, forecast, has, interrupt, lasting, leave, linksOn, living, masteryLv, plainDamage, ratio, reachable, seen, skillTargets, smear, sting, swings, turnOf, unitOf, wash,
} from '../battle';
import type { Battle, BattleEvent, Command, Order, SkillId, StanceId, Unit } from '../types';

// 동료가 고르기 전에 읽는 형편. 화면에 보이는 예고와, 앞사람이 이미 정한 명령만 본다

export type Orders = Record<string, Order>;

/** 형편을 재는 저울. 많은 판을 돌려 맞췄다 */
export const W = {
  /** 적의 체력을 모두 깎는 것 */
  foe: 2.6,
  /** 무리에서 적 하나를 없애는 것 */
  body: 0.35,
  /** 주인 곁의 졸개 */
  minion: 0.4,
  /** 살아 있는 것과 체력, 마력 */
  alive: 0.56,
  hp: 1.04,
  mp: { fighter: 0.19, caster: 0.32 },
  momentum: 0.22,
  /** 싸움을 끝내는 것 */
  win: 6,
};

/** 적이 이번 턴에 할 것으로 보이는 타격 */
interface Threat {
  from: string;
  to: string;
  /** 이 사람을 노릴 확률과, 노렸을 때 피하지 못할 확률 */
  odds: number;
  lands: number;
  /** 맞으면 입을 피해와, 두 확률을 곱한 평균 */
  blow: number;
  amount: number;
  /** 한 사람을 노리는 것이 아니라 여럿을 덮친다. 호령으로 끌어올 수 없다 */
  wide: boolean;
  /** 다가와서 때린다. 되받아칠 수 있다 */
  near: boolean;
}

export interface View {
  /** 지금의 싸움 */
  now: Battle;
  /** 다른 사람들이 정한 일을 끝낸 것으로 그려 본 싸움 */
  b: Battle;
  /** 내 차례가 왔을 때 남아 있을 체력. 나보다 늦게 움직이는 사람이 할 일은 아직 벌어지지 않았다 */
  onTurn: Map<string, number>;
  me: Unit;
  foes: Unit[];
  /** 이번 턴에 움직일 수 있는 적. 쓰러뜨리기로 했어도 그 전에 먼저 움직일 수 있으면 든다 */
  acting: Unit[];
  mates: Unit[];
  /** 쓰러진 사람까지 센 일행의 수 */
  party: number;
  threats: Threat[];
  /** 처음 적들의 체력. 남은 일의 양을 재는 기준 */
  foeHp: number;
  /** 우리가 한 턴에 주는 피해와, 이대로면 더 싸울 턴 */
  pace: number;
  long: number;
  /** 오래 끌수록 커진다. 서로 버티기만 하는 싸움이 끝나지 않는 일을 막는다 */
  zeal: number;
  /** 사람마다 한 턴에 주는 피해. 한 번 셈한 것을 적어 둔다 */
  rates: Map<string, Output>;
}

/** 체력의 값어치. 적게 남았을수록 한 칸이 귀하고, 최대치를 넘은 몫은 덜 친다 */
const worth = (r: number): number => (r >= 1 ? 1 + 0.35 * (r - 1) : r * (1.5 - 0.5 * r));
export const isCaster = (u: Unit): boolean => u.row === 1 || (u.cls !== undefined && CLASSES[u.cls].caster === true);

export const hpWorth = (v: View, u: Unit, from: number, to: number): number => ((worth(Math.max(0, to) / u.maxHp) - worth(Math.max(0, from) / u.maxHp)) * W.hp) / v.party;
export const mpWorth = (v: View, u: Unit, mp: number): number => ((isCaster(u) ? W.mp.caster : W.mp.fighter) * mp) / u.maxMp / v.party;
/** 한 사람이 서 있는 것 */
export const lifeWorth = (v: View, r: number): number => (W.alive + W.hp * worth(r)) / v.party;
/** 적에게 주는 피해 하나의 값어치 */
export const harmWorth = (v: View, amount: number): number => (W.foe * v.zeal * amount) / v.foeHp;

/** 이 적이 한 사람을 노릴 때 맞을 사람. 누가 호령했으면 그 사람이다. 예고하지 않았거나 그 사람이 숨었으면 없다 */
export function markOf(b: Battle, f: Unit): Unit | undefined {
  const open = reachable(b, f, 'any');
  // 저승사자의 예고에 적힌 사람은 이름이 불린 사람이라 계획을 본다
  const told = f.tell && f.plan && 'target' in f.plan ? f.plan.target : undefined;
  return open.find((m) => has(m, 'taunt')) ?? open.find((m) => m.uid === told);
}

/** 이 적이 이번 턴에 누구를 얼마나 때릴지. chance는 쓰러지기 전에 움직일 확률이다 */
function threatsOf(b: Battle, f: Unit, mates: Unit[], chance: number): Threat[] {
  if (f.atk <= 0 || has(f, 'stun')) return [];
  const veiled = f.mob !== undefined && MOBS[f.mob].faceless === true;
  // 기를 끊긴 적은 예고가 지워지지만 이번 턴을 쉰다
  const plan = (f.tell !== null && !veiled) || f.plan?.kind === 'idle' ? f.plan : null;
  /** 한 번 때리는 것. s가 없으면 기본 공격이다 */
  const blows = (s: MobSkillDef | null, power: number): Threat[] => {
    const wide = s?.reach === 'all' || s?.reach === 'front';
    const blow = (to: Unit, share: number): Threat => {
      const [odds, lands] = [share * chance, has(to, 'vajra') ? 0 : 1 - evadeOf(to)];
      const n = plainDamage(seen(f), to, f.atk * power, { kind: s ? 'skill' : 'hit' }) * critMean(f);
      return { from: f.uid, to: to.uid, odds, lands, blow: n, amount: n * odds * lands, wide, near: !s || s.reach === 'near' };
    };
    if (s?.reach === 'all') return mates.map((m) => blow(m, 1));
    const front = mates.filter((m) => m.row === 0);
    if (s?.reach === 'front') return (front.length > 0 ? front : mates).map((m) => blow(m, 1));
    const mark = markOf(b, f);
    if (mark) return [blow(mark, 1)];
    const pool = reachable(b, f, s?.reach === 'any' ? 'any' : 'near');
    return pool.map((m) => blow(m, 1 / pool.length));
  };
  const s = plan?.kind === 'skill' ? MOB_SKILLS[plan.skill] : null;
  // 반격 자세면 맞을 때까지 기다린다
  const hits = s ? s.power > 0 : (!plan || plan.kind === 'attack') && seen(f).stance !== 'counter';
  const more = veiled ? 0 : encore(f);
  return [...(hits ? blows(s, s?.power ?? 1.1) : []), ...(more > 0 ? blows(null, more) : [])];
}

/** 끼운 기술로 한 턴에 주는 피해의 어림과, 기본 공격으로 보내는 턴의 비율 */
interface Output {
  rate: number;
  plain: number;
}
export function output(b: Battle, u: Unit): Output {
  const to = reachable(b, u, 'any')[0];
  if (!to) return { rate: 0, plain: 1 };
  const hit = (cmd: Command): number => forecast(b, u, { stance: 'normal', cmd }) ?? 0;
  const basic = hit({ kind: 'attack', target: to.uid });
  const blows = u.slots.flatMap((skill): { n: number; every: number }[] => {
    const s = SKILLS[skill];
    if (!s.blow) return [];
    // 체력과 마력을 모두 거는 기술은 다시 모일 때까지 오래 걸린다
    const every = s.wait + 1 + ((s.mpShare ?? 0) >= 1 || (s.hpCost ?? 0) >= 1 ? 3 : 0);
    return [{ n: hit({ kind: 'skill', skill, target: to.uid }) * (s.target === 'foes' ? Math.min(3, living(b, 'enemy').length) : 1), every }];
  }).filter((x) => x.n > basic).sort((a, c) => c.n - a.n);
  let plain = 1;
  let rate = 0;
  for (const { n, every } of blows) {
    const turns = Math.min(plain, 1 / every);
    rate += n * turns;
    plain -= turns;
  }
  return { rate: rate + basic * plain, plain };
}

export function rateOf(v: Pick<View, 'b' | 'rates'>, u: Unit): Output {
  let o = v.rates.get(u.uid);
  if (!o) v.rates.set(u.uid, (o = output(v.b, u)));
  return o;
}

/** 확실히 쓰러진다고 보는 몫. 피해는 운에 따라 7%까지 덜 들어간다 */
export const SURE = 0.93;

/** 이 명령을 고른 사람이 than보다 먼저 움직일 확률. 차례는 턴이 시작될 때의 모습으로 한 번만 정해지므로 그려 본 싸움이 아니라 지금의 싸움으로 셈한다 */
function leads(now: Battle, u: Unit, stance: StanceId, cmd: Command, than: Unit): number {
  const [a, c] = [unitOf(now, u.uid), unitOf(now, than.uid)];
  const gap = turnOf(now, a, stance, cmd) - turnOf(now, c, seen(c).stance);
  return Math.max(0, Math.min(1, 0.5 + gap / (0.2 * (a.spd + c.spd))));
}

/** 앞사람이 정한 일이 벌어진 뒤로 그려 본다. 나보다 늦게 움직이는 사람이 거는 상태는 아직 없는 것으로 친다 */
function foresee(b: Battle, me: Unit, given: Orders): Sketch {
  // 규칙의 함수를 그대로 부르므로 통째로 베껴 그린다. 난수도 따로 굴러 진짜 싸움은 그대로다
  const c = structuredClone(b);
  // 아직 정하지 않은 사람은 보통 자세로 친다. 지난 턴의 자세는 이번 턴과 상관없다
  for (const u of c.units) if (u.side === 'ally') u.stance = given[u.uid]?.stance ?? 'normal';
  const k: Sketch = { now: b, b: c, onTurn: new Map(b.units.map((u) => [u.uid, u.hp])), slip: new Map() };
  const mine = turnOf(b, me, 'normal');
  const of = (uid: string | undefined): Unit | undefined => c.units.find((x) => x.uid === uid);
  for (const [uid, o] of Object.entries(given)) {
    const u = of(uid);
    if (!u || uid === me.uid || !canAct(u) || has(u, 'charm')) continue;
    happen(k, u, o, turnOf(b, u, o.stance, o.cmd) > mine, of);
  }
  return k;
}

/** 앞일을 그려 본 것 */
interface Sketch extends Pick<View, 'now' | 'b' | 'onTurn'> {
  /** 때리기로 한 적이 맞기 전에 먼저 움직일 확률 */
  slip: Map<string, number>;
}

/** 명령 하나가 남기는 것. ahead는 나보다 먼저 움직이는지 */
function happen({ now, b: c, onTurn, slip }: Sketch, u: Unit, o: Order, ahead: boolean, of: (uid: string | undefined) => Unit | undefined): void {
  const { cmd } = o;
  // 남는 것은 규칙의 함수로 건다. 그러면서 생기는 사건은 보여 줄 데가 없어 버린다
  const ev: BattleEvent[] = [];
  const land = (to: Unit, n: number): void => {
    const left = (hp: number, dealt: number): number => (n * SURE >= hp ? 0 : Math.max(1, hp - dealt));
    to.hp = left(to.hp, n);
    slip.set(to.uid, Math.max(slip.get(to.uid) ?? 0, 1 - leads(now, u, o.stance, cmd, to)));
    if (ahead) onTurn.set(to.uid, left(onTurn.get(to.uid)!, n * SURE));
    if (to.hp <= 0 && to.mob) for (const f of living(c, 'enemy')) if (intime(f)) foil(f, to.mob);
  };
  /** 때린 피해의 어림을 돌려준다 */
  const strike = (to: Unit, hit: Command): number => {
    const n = forecast(c, u, { stance: o.stance, cmd: hit }) ?? 0;
    if (n > 0) land(to, n);
    return n;
  };
  /** 기본 공격이 맞을 때마다 칼에 바른 독이 묻고, 숨어 있던 것이 드러난다 */
  const stab = (to: Unit): void => {
    if (!ahead) return;
    for (const _ of swings(u)) coat(ev, u, to);
    clearStatus(c, ev, u, 'hide');
  };
  const lift = (to: Unit, n: number): void => void (to.hp > 0 && (to.hp = Math.min(to.maxHp, to.hp + n)));
  const wake = (to: Unit, share: number): void => {
    if (to.hp > 0) return;
    to.hp = to.maxHp * share;
    if (ahead) onTurn.set(to.uid, to.hp);
  };
  /** 적이 움직이기 전에 확실히 닿는지. 늦으면 이번 턴에는 막지 못한다 */
  const intime = (to: Unit): boolean => leads(now, u, o.stance, cmd, to) >= 1;
  if (cmd.kind === 'attack') {
    const to = of(cmd.target);
    if (to && o.stance !== 'counter') {
      strike(to, cmd);
      stab(to);
    }
  } else if (cmd.kind === 'item') {
    const to = of(cmd.target);
    const d = ITEMS[cmd.item];
    if (to && d.raise) wake(to, d.raise);
    if (to && d.washes && ahead) wash(c, ev, to);
    if (to && d.hp) lift(to, to.maxHp * d.hp);
  } else if (cmd.kind === 'combo') {
    const d = COMBOS[cmd.combo];
    const mate = of(cmd.mate)!;
    if (d.raise) for (const x of fallen(c, 'ally')) wake(x, d.raise);
    const one = of(cmd.target);
    for (const x of d.target === 'allies' ? living(c, 'ally') : d.target === 'foes' ? reachable(c, u, 'any') : one ? [one] : []) {
      if (d.blow) strike(x, { ...cmd, target: x.uid });
      if (d.heals) lift(x, x.maxHp * d.heals);
      if (d.cuts && intime(x)) interrupt(ev, x);
      if (ahead && d.washes) wash(c, ev, x);
      if (ahead && x.hp > 0) leave(ev, u, mate, cmd.combo, x);
    }
  } else if (cmd.kind === 'skill') {
    const s = SKILLS[cmd.skill];
    const lv = masteryLv(u, cmd.skill);
    const pool = skillTargets(c, u, cmd.skill);
    const targets = s.target === 'foes' || s.target === 'allies' ? pool : s.target === 'self' ? [u] : pool.filter((x) => x.uid === cmd.target);
    for (const to of targets) {
      const struck = s.blow !== undefined && !s.later;
      const links = struck ? linksOn(c, u, cmd.skill, to) : [];
      const dealt = struck || s.follows ? strike(to, { ...cmd, target: to.uid }) : 0;
      if (s.feasts) land(to, Infinity);
      if (s.mend) lift(to, forecast(c, u, { stance: o.stance, cmd: { ...cmd, target: to.uid } }) ?? 0);
      if (s.raise) wake(to, raisedAt(s, lv));
      // 묶는 것은 적이 움직이기 전이면 나보다 늦어도 덕을 본다
      if (s.gives?.status === 'stun' ? intime(to) : ahead) {
        // 분신은 한 번 더 따라 친다
        for (const l of links) {
          if (l.share) lift(living(c, 'ally').reduce((a, m) => (ratio(m) < ratio(a) ? m : a)), dealt * l.share);
          if (l.spent) clearStatus(c, ev, to, l.mark);
        }
        if (struck) for (const _ of has(u, 'echo') ? [1, 2] : [1]) smear(ev, u, cmd.skill, to);
        if (s.shows) clearStatus(c, ev, u, 'hide');
        if (s.washes) wash(c, ev, to);
        if (s.sting) sting(ev, to, s.sting.status, s.sting.turns, lasting(u, force(u, s.sting.blow)) * masteryBoost(lv));
        bestow(ev, u, cmd.skill, lv, s.own ? u : to, Math.max(0, ...links.map((l) => l.longer ?? 0)));
        if (s.follows) stab(to);
      }
      if (s.cuts && intime(to)) interrupt(ev, to);
    }
  }
}

export function look(real: Battle, u: Unit, given: Orders): View {
  const { b, onTurn, slip } = foresee(real, u, given);
  const me = b.units.find((x) => x.uid === u.uid)!;
  const [foes, mates] = [living(b, 'enemy'), living(b, 'ally')];
  /** 이번 턴에 움직일 확률 */
  const chance = (f: Unit): number => (f.hp > 0 ? 1 : slip.get(f.uid)!);
  const acting = caught(real) ? [] : living(real, 'enemy').map((x) => unitOf(b, x.uid)).filter((f) => chance(f) > 0);
  const main = (f: Unit): boolean => f.side === 'enemy' && (!b.boss || f.mob === b.boss);
  const rates = new Map<string, Output>();
  const pace = Math.max(1, mates.reduce((n, m) => n + rateOf({ b, rates }, m).rate, 0));
  const left = foes.filter(main).reduce((n, f) => n + f.hp, 0);
  // 끝이 보이지 않게 단단한 상대라도 눈앞의 몇 턴을 기준으로 잰다
  const foeHp = Math.max(1, Math.min(pace * FAR, b.units.filter(main).reduce((n, f) => n + f.maxHp, 0)));
  return { now: real, b, onTurn, me, foes, acting, mates, party: b.units.filter((x) => x.side === 'ally').length, threats: acting.flatMap((f) => threatsOf(b, f, mates, chance(f))), foeHp, pace, long: left / pace, zeal: 1 + Math.max(0, b.round - PATIENCE) / PATIENCE, rates };
}
/** 이 턴을 넘기면 결판을 내려 든다 */
const PATIENCE = 25;
/** 내다보는 턴의 끝 */
const FAR = 25;

/** 이번 턴에 이 사람이 맞을 것으로 보이는 피해 */
export const incoming = (v: View, uid: string): number => v.threats.reduce((n, t) => n + (t.to === uid ? t.amount : 0), 0);

/** 체력 hp로 맞아 쓰러질 만한지. 평균의 여섯 할에서 걱정하기 시작해 조금 더 맞아도 쓰러질 만큼이면 1이다 */
const shaky = (hp: number, hurt: number): number => Math.max(0, Math.min(1, (hurt * 1.15) / Math.max(1, hp) - 0.6) / 0.4);
/** 이번 턴에 이 사람이 쓰러질 위험. 드물게 맞아도 한 방이 크면 그 확률만큼은 위험하다. take는 자세가 받는 배율, more는 더 맞게 되는 피해, keep은 저마다 남는 몫이다 */
export function peril(v: View, uid: string, hp: number, { take = 1, more = 0, keep = () => 1 }: { take?: number; more?: number; keep?(t: Threat): number } = {}): number {
  const list = v.threats.filter((t) => t.to === uid).map((t) => ({ blow: t.blow, odds: t.odds * t.lands * keep(t) }));
  const mean = Math.max(0, list.reduce((n, t) => n + t.blow * t.odds, more));
  return Math.max(shaky(hp, mean * take), ...list.map((t) => t.odds * shaky(hp, (mean + t.blow * (1 - t.odds)) * take)));
}
const wound = (v: View, list: Threat[]): number =>
  list.reduce((n, t) => {
    const to = v.mates.find((m) => m.uid === t.to);
    return to ? n + hpWorth(v, to, to.hp - t.amount, to.hp) : n;
  }, 0);
const from = (v: View, f: Unit): Threat[] => v.threats.filter((t) => t.from === f.uid);
/** 그 적이 이번 턴에 입힐 상처의 값어치 */
export const menace = (v: View, f: Unit): number => wound(v, from(v, f));

/** f가 이번 턴에 쓰려는 기술이 to에 기대는지 */
export const leans = (f: Unit, to: Unit): boolean => f.plan?.kind === 'skill' && to.mob !== undefined && MOB_SKILLS[f.plan.skill].needs === to.mob;

/** to를 than보다 먼저 쓰러뜨려 덜게 되는 상처의 값어치. to에 기대어 쓰려던 기술은 보통 공격이 된다 */
export function spared(v: View, to: Unit): { than: Unit; worth: number }[] {
  const plain = (f: Unit): Threat[] => threatsOf(v.b, { ...f, plan: { kind: 'attack' }, tell: null }, v.mates, 1);
  return [{ than: to, worth: menace(v, to) }, ...v.acting.filter((f) => leans(f, to)).map((f) => ({ than: f, worth: menace(v, f) - wound(v, plain(f)) }))];
}
/** 그 적이 앞으로 한 턴마다 입힐 상처의 어림. 이번 턴에 무엇을 하는지는 보지 않는다 */
export const danger = (v: View, f: Unit): number => (W.hp * 0.9 * f.atk) / (v.mates.reduce((n, m) => n + m.maxHp, 1) / v.mates.length) / v.party;

/** 이번 턴에 그 사람보다 먼저 움직일 확률 */
export const sooner = (v: View, stance: StanceId, cmd: Command, than: Unit): number => leads(v.now, v.me, stance, cmd, than);

/** 적 하나를 이만큼 때리는 값어치. 쓰러뜨리면 앞으로 덜 맞는 몫까지 친다 */
export function blowWorth(v: View, f: Unit, amount: number): number {
  const main = !v.b.boss || f.mob === v.b.boss;
  const kill = Math.max(0, Math.min(1, (amount / f.hp - 0.9) / 0.2));
  const dealt = Math.min(f.hp, amount);
  if (main) return harmWorth(v, dealt) + kill * (v.b.boss ? W.win : W.body / v.foes.length + danger(v, f));
  // 빛이 차오르는 여의주는 다 차기 전에 깨야 한다
  const lit = f.mob === 'orb' ? (0.1 * (f.mem.light ?? 0) * dealt) / f.maxHp + kill * 0.3 : 0;
  return W.minion * ((0.6 * dealt) / f.maxHp + 0.4 * kill) + kill * danger(v, f) + lit;
}

/** 이 사람이 숨었다가 치면 더 들어가는 몫. 숨은 덕을 가장 크게 보는 공격으로 셈한다 */
export function ambush(u: Unit): number {
  const gains = u.slots.map((id: SkillId) => {
    const w = SKILLS[id].blow;
    return w?.hidden ? (w.atk ?? 0) * (w.hidden - 1) : 0;
  });
  return Math.max(STATUSES.hide.by - 1, ...gains) * u.atk;
}

/** 반격 자세로 한 턴에 되받아치는 수 */
export const counters = (u: Unit): number => (u.arts.includes('riposte') ? ARTS.riposte.by : COUNTERS);
