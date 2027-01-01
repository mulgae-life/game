import { CLASSES } from '../../data/classes';
import { charmOf } from '../../data/gear';
import { MOBS } from '../../data/mobs';
import { MOB_SKILLS, SKILLS, masteryBoost, type MobSkillDef } from '../../data/skills';
import { STATUSES, statusOf } from '../../data/status';
import { TRAITS } from '../../data/traits';
import { aimable, around, assails, backing, bearer, belled, blockedBy, boltAim, bossUnit, bringsOf, callOf, canAct, casts, caught, choirOf, clings, critMean, debtors, departs, dozes, drawn, ducks, encore, fangTick, forecast, givenTo, glimmers, has, healPower, hitters, lingers, living, marchOf, masteryLv, missOf, ousted, paceOf, pierces, placed, plainDamage, poised, powerOf, pricks, prizeOf, quarry, reachable, routeOf, roves, scented, seatOf, seen, sings, skillTargets, smart, snaggedTo, soundest, splits, summon, takesBy, taskOf, topples, trails, traitOf, turnOf, unitOf, veiled, volley, waitOf, weakest, mostOf, warns } from '../battle';
import type { Battle, Command, Deed, MobSkillId, Order, SkillId, StanceId, StatusId, Unit } from '../types';
import { foresee, leads, type Orders, type Sketch } from './foresee';

// 동료가 고르기 전에 읽는 형편. 화면에 보이는 예고와, 앞사람이 이미 정한 명령만 본다

/** 형편을 셈할 때의 무게. 고치면 npm run sim으로 앞뒤를 잰다 */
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
  /** 호령해도 나에게 오지 않는다. 여럿을 덮치는 것과 밤눈이 밝은 적의 것이다 */
  wide: boolean;
  /** 다가와서 때린다. 되받아칠 수 있다 */
  near: boolean;
  /** 자세를 뚫는다. 막아도 덜 다치지 않는다 */
  pierces: boolean;
  /** 주황 예고를 띄운 적의 기술이다. 수비로 받으면 한 대가 넘지 못하는 몫이 있다 */
  warned: boolean;
  /** 정해진 만큼 잃는다. 자세를 타지 않고, 그것으로 쓰러지지도 않는다 */
  flat?: boolean;
}

export interface View extends Omit<Sketch, 'slip'> {
  /** 앞사람들이 정한 명령 */
  given: Orders;
  /** 내 차례가 왔을 때의 나 */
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
  rates: Map<string, number>;
  /** 내가 움직인 뒤에 나를 고쳐 줄 양 */
  care: number;
  /** 이끄는 사람까지 스스로 고르는 싸움인지. 이끄는 사람이 직접 고르면, 풀어 볼 것을 동료가 먼저 풀어 버리지 않는다 */
  auto: boolean;
}

/** 체력의 값어치. 적게 남았을수록 한 칸이 귀하고, 최대치를 넘은 몫은 덜 친다 */
const worth = (r: number): number => (r >= 1 ? 1 + 0.35 * (r - 1) : r * (1.5 - 0.5 * r));
export const isCaster = (u: Unit): boolean => u.row === 1 || (u.cls !== undefined && CLASSES[u.cls].caster === true);

export const hpWorth = (v: View, u: Unit, from: number, to: number): number => ((worth(Math.max(0, to) / u.maxHp) - worth(Math.max(0, from) / u.maxHp)) * W.hp) / v.party;
export const mpWorth = (v: View, u: Unit, mp: number): number => ((isCaster(u) ? W.mp.caster : W.mp.fighter) * mp) / u.maxMp / v.party;
/** 채워 준 마력의 값어치. 마력을 태우는 필살기를 곧 다시 쓸 사람이면 그 마력이 피해로 바뀐다 */
export function fillWorth(v: View, u: Unit, mp: number): number {
  const burns = u.slots.filter((id) => (u.cooldown[id] ?? 0) < v.long).map((id) => (SKILLS[id].mpShare ?? 0) * (SKILLS[id].blow?.mp ?? 0) * masteryBoost(masteryLv(u, id)));
  return mpWorth(v, u, mp) + harmWorth(v, mp * Math.max(0, ...burns)) * BURNS;
}
/** 한 사람이 서 있는 것 */
export const lifeWorth = (v: View, r: number): number => (W.alive + W.hp * worth(r)) / v.party;
/** 적에게 주는 피해 하나의 값어치 */
export const harmWorth = (v: View, amount: number): number => (W.foe * v.zeal * amount) / v.foeHp;

/** 이 적이 한 사람을 노릴 때 맞을 사람. 줄을 보는 적이면 그 자리에 선 사람이고, 누가 호령했거나 표적이 되었으면 그 사람이다. 예고하지 않았거나 그 사람이 숨었으면 없다 */
export function markOf(b: Battle, f: Unit): Unit | undefined {
  // 저승 까마귀의 예고에 적힌 사람은 이름이 불린 사람이라 계획을 본다
  const told = f.tell && f.plan && 'target' in f.plan ? f.plan.target : undefined;
  const open = reachable(b, f, 'any');
  const spot = placed(b, f);
  return (spot && open.includes(spot) ? spot : drawn(b, f)) ?? open.find((m) => m.uid === told && (traitOf(f)?.id !== 'moonpick' || soundest(open).includes(m))) ?? (traitOf(f)?.id === 'moonpick' ? soundest(open)[0] : undefined);
}

/** 이번 턴에 사람들이 움직이는 모습 */
interface Turns {
  /** 그 사람이 이 적보다 늦게 움직일 확률 */
  late(m: Unit, f: Unit): number;
  /** 잡으려는 자세 */
  pose(m: Unit): StanceId;
}
const UNKNOWN: Turns = { late: () => 1, pose: () => 'normal' };
/** 먹물 벼루는 처음 오는 기술을 지운다 */
export const wiped = (to: Unit): boolean => charmOf(to)?.blots === true && !to.spent.includes('blots');
/** 이 적이 이 사람을 이 힘으로 때리는 타격 하나. s가 없으면 기본 공격이고, odds는 이 사람을 때릴 확률이다 */
function blowAt(b: Battle, f: Unit, to: Unit, s: MobSkillDef | null, power: number, odds: number, wide: boolean): Threat {
  // 붙드는 기술은 빗나가지 않는다
  const gripped = s !== null && f.plan?.kind === 'skill' && clings(f, f.plan.skill);
  const lands = has(to, 'vajra') || (s !== null && wiped(to)) ? 0 : gripped ? 1 : 1 - missOf(f, to, s ? 'skill' : 'hit');
  const warned = s !== null && warns(f);
  const plain = plainDamage(b, seen(f), { ...to, mem: { ...to.mem, shell: 0 } }, f.atk * power, { kind: s ? 'skill' : 'hit', elem: s?.elem }) * critMean(f);
  const n = warned && !pierces(f) ? Math.min(plain, mostOf(b, to)) : plain;
  return { from: f.uid, to: to.uid, odds, lands, blow: n, amount: n * odds * lands, wide, near: !s || s.reach === 'near', pierces: pierces(f), warned };
}
/** 이 적이 이번 턴에 누구를 얼마나 때릴지. chance는 쓰러지기 전에 움직일 확률이다. 껍데기를 두른 사람은 shelled로 따로 깎는다 */
function threatsOf(b: Battle, f: Unit, mates: Unit[], chance: number, turns = UNKNOWN): Threat[] {
  if (f.atk <= 0 || has(f, 'stun')) return [];
  const { rule } = MOBS[f.mob!];
  if (rule?.kind === 'loan' && casts(f, rule.collect)) return debtors(b).map((m) => {
    const [n, lands] = [Math.min(m.hp - 1, m.mem.debt! * rule.interest), has(m, 'vajra') || wiped(m) ? 0 : 1];
    return { from: f.uid, to: m.uid, odds: chance, lands, blow: n, amount: n * chance * lands, wide: true, near: false, pierces: false, warned: false, flat: true };
  });
  const dim = veiled(f);
  // 기를 끊긴 적은 예고가 지워지지만 이번 턴을 쉰다
  const plan = (f.tell !== null && !dim) || f.plan?.kind === 'idle' ? f.plan : null;
  /** 한 번 때리는 것. s가 없으면 기본 공격이다 */
  const blows = (s: MobSkillDef | null, power: number): Threat[] => {
    const id = traitOf(f)?.id;
    const wide = s?.reach === 'all' || s?.reach === 'front' || id === 'seer' || id === 'stray';
    /** 빈틈을 찾는 적은 보통 자세로 설 사람만 크게 문다. 싸움에 적힌 내 자세는 아직 보통이다 */
    const gap = (m: Unit): number => (id === 'probe' && m.stance === 'normal' && turns.pose(m) !== 'normal' ? 1 / TRAITS.probe.by : 1);
    const blow = (to: Unit, share: number): Threat => blowAt(b, f, to, s, power * gap(to), share * chance, wide);
    if (s?.reach === 'all') return mates.map((m) => blow(m, 1));
    const row = mates.filter((m) => m.row === (f.mem.side ?? 0));
    if (s?.reach === 'front') return (row.length > 0 || id === 'vane' ? row : mates).map((m) => blow(m, 1));
    // 아무 데나 떨어지는 벼락은 저희 머리에도 떨어진다
    if (id === 'stray' && s?.elem === 'bolt') {
      const all = boltAim(b);
      return mates.filter((m) => all.includes(m)).map((m) => blow(m, 1 / all.length));
    }
    /** 먼저 움직인 사람은 물지 못하는 적이 있다 */
    const open = (m: Unit): number => (id === 'dart' ? turns.late(m, f) : 1);
    const mark = markOf(b, f);
    if (mark) return [blow(mark, open(mark))];
    const pool = quarry(b, f, s?.reach === 'any' ? 'any' : 'near').filter((m) => id !== 'probe' || turns.pose(m) === 'normal');
    const all = Math.max(1, pool.reduce((n, m) => n + open(m), 0));
    return pool.map((m) => blow(m, open(m) / all));
  };
  const s = plan?.kind === 'skill' ? MOB_SKILLS[plan.skill] : null;
  // 뿔로 받는 왕은 그 자리에 선 사람만 받는다. 숨었거나 무적이면 뿔이 박힐 뿐이다
  const spot = b.boss === f.mob ? placed(b, f) : undefined;
  if (spot && has(spot, 'hide')) return [];
  // 반격 자세면 맞을 때까지 기다린다
  const hits = s ? s.power > 0 : (!plan || plan.kind === 'attack') && seen(f).stance !== 'counter';
  const more = dim ? [] : encore(f);
  const trait = traitOf(f);
  const flies = trait?.id === 'boomerang' && plan?.kind === 'skill' && plan.skill === trait.skill;
  const back = flies ? mates.filter((m) => m.row === 1).map((m) => blowAt(b, f, m, MOB_SKILLS[trait.back], MOB_SKILLS[trait.back].power, chance, true)) : [];
  // 종이 울리면 곁의 적이 모두 한 번 더 때린다
  const band = s?.rallies ? belled(b, f) : [];
  const rung = band.flatMap((x) => threatsOf(b, { ...x, stance: 'normal', plan: null, tell: null }, mates, chance, turns).map((t) => ({ ...t, from: f.uid, blow: t.blow * s!.rallies!, amount: t.amount * s!.rallies! })));
  return [...(hits ? blows(s, plan?.kind === 'skill' ? powerOf(f, plan.skill) : BLIND * volley(f)[0]) : []), ...more.flatMap((rate) => blows(null, rate)), ...back, ...rung];
}
/** 떡을 찾는 왕이 하려던 일 대신 짚은 사람을 덮칠 확률. 명령을 정한 사람이 준 떡만 세고, 남은 사람으로 채울 수 있으면 반반보다 조금 덜 본다 */
function pounceOdds(b: Battle, boss: Unit, real: Battle, given: Orders): number {
  const calls = callOf(b, boss);
  if (calls === 0) return 0;
  const sure = givenTo(b, boss, marchOf(real, given)).length;
  const more = living(b, 'ally').filter((x) => !given[x.uid] && canAct(x) && (boss.mem.own === 1 || seatOf(b, x) !== boss.mem.pawed)).length;
  return sure >= calls ? 0 : sure + more < calls ? 1 : 0.4;
}
/** 짚은 사람을 덮치기로 한 모습. 그 사람이 숨었거나 누가 호령했으면 여느 공격처럼 겨눌 사람이 달라진다 */
const pouncing = (b: Battle, f: Unit, skill: MobSkillId): Unit => ({ ...f, plan: { kind: 'skill', skill, target: around(b, 'ally').find((x) => seatOf(b, x) === f.mem.pawed)?.uid }, tell: f.tell ?? { text: '', tone: 'warn' } });
/** 떡을 찾는 왕이 덮칠 만한 사람들. 정해져 있으면 하나다 */
export function pawable(b: Battle, f: Unit, skill: MobSkillId): Unit[] {
  const to = markOf(b, pouncing(b, f, skill));
  return to ? [to] : quarry(b, f, 'any');
}
/** 떡이 모자라면 덮치고, 차면 하려던 일을 한다. 어느 쪽일지 모르면 나눠서 본다 */
function tolled(b: Battle, f: Unit, real: Battle, given: Orders, list: (f: Unit, chance: number) => Threat[], chance: number): Threat[] {
  const rule = MOBS[f.mob!].rule;
  const odds = rule?.kind === 'toll' ? pounceOdds(b, f, real, given) : 0;
  if (rule?.kind !== 'toll' || odds === 0) return list(f, chance);
  return [...(odds < 1 ? list(f, chance * (1 - odds)) : []), ...list(pouncing(b, f, rule.pounce), odds * chance)];
}
/** 한 바퀴 도는 왕을, 이미 할 일을 정한 사람이 제치는지. 그러면 헛돌아 아무도 다치지 않는다 */
function balked(real: Battle, given: Orders, uid: string): boolean {
  const boss = unitOf(real, uid);
  const rule = MOBS[boss.mob!].rule;
  return rule?.kind === 'race' && casts(boss, rule.laps) && living(real, 'ally').some((x) => x.mem.fore !== 1 && canAct(x) && !has(x, 'charm') && taskOf(given, x.uid) && paceOf(real, given, x.uid) > turnOf(real, boss, boss.stance));
}
/** 마력의 냄새를 맡은 왕이 턴이 끝날 때 덮칠 것 */
function gulpOf(b: Battle): Threat[] {
  const boss = bossUnit(b);
  const rule = boss && MOBS[boss.mob!].rule;
  const prey = rule?.kind === 'thirst' && !boss!.mem.down && canAct(boss!) ? scented(b) : undefined;
  return prey && rule?.kind === 'thirst' ? [blowAt(b, boss!, prey, MOB_SKILLS[rule.gulp], MOB_SKILLS[rule.gulp].power, 1, true)] : [];
}
/** 사람이 두른 껍데기는 남은 수만큼의 타격만 막는다. 누가 먼저 때릴지 모르므로 맞을 것으로 보이는 수로 나눠 깎는다 */
function shelled(list: Threat[], mates: readonly Unit[]): Threat[] {
  const rates = new Map(mates.filter((m) => m.mem.shell).map((m) => {
    const hits = list.reduce((n, t) => n + (t.to === m.uid ? t.odds * t.lands : 0), 0);
    return [m.uid, 1 - (1 - TRAITS.shell.by) * Math.min(1, m.mem.shell! / Math.max(hits, 0.01))];
  }));
  return list.map((t) => (t.flat ? t : { ...t, blow: t.blow * (rates.get(t.to) ?? 1), amount: t.amount * (rates.get(t.to) ?? 1) }));
}
/** 털실에 엮인 두 사람은 서로 맞은 만큼에서 얼마쯤을 함께 다친다 */
const shared = (b: Battle, list: Threat[]): Threat[] =>
  list.concat(list.flatMap((t) => {
    const mate = t.flat ? undefined : snaggedTo(b, unitOf(b, t.to));
    return mate ? [{ ...t, to: mate.uid, lands: has(mate, 'vajra') ? 0 : t.lands, blow: t.blow * TRAITS.snarl.by, amount: has(mate, 'vajra') ? 0 : t.amount * TRAITS.snarl.by, near: false, flat: true }] : [];
  }));
/** 때리는 줄만 알 때의 세기. 예고하지 않은 적은 기술을 쓸 수도 있어 기본 공격보다 조금 세게 본다 */
const BLIND = 1.1;
/** 채운 마력이 싸움이 끝나기 전에 필살기로 나갈 몫 */
const BURNS = 0.5;

/** 끼운 기술로 한 턴에 주는 피해의 어림. 기다리는 턴에는 기본 공격을 한다 */
export function output(b: Battle, u: Unit): number {
  const open = reachable(b, u, 'any');
  const to = open.find((x) => !ducks(b, u, x)) ?? open[0];
  if (!to) return 0;
  // 날쌘 적만 남았으면 숨이 찼을 때로, 신기루는 걷힌 것으로, 수를 읽거나 사람을 가리거나 새겨 두거나 곧 둔갑하거나 공을 기다리는 적이면 그 규칙을 빼고 셈한다. 한 대가 빗나가는 것은 그 턴의 일일 뿐이다
  const eased = (x: Unit): Unit => ({ ...x, form: traitOf(x)?.id === 'mirage' ? 0 : x.form, mem: { ...x.mem, slipped: b.round, called: b.round, reads: 0, knew: 0, calm: 1, brink: 0, waits: 0, petted: b.round } });
  const calm = { ...b, units: b.units.map((x) => (x.uid === to.uid || traitOf(x)?.id === 'lookout' ? eased(x) : x)) };
  // 뱀의 기운이 남기는 독은 겹치지 않으므로 턴마다 한 번만 센다. 도로 꽂는 적에게는 듣지 않는다
  const seeps = u.arts.includes('snakebite') && traitOf(bearer(b, to))?.id !== 'refute' ? smart(to, 'poison', fangTick(u)) : 0;
  const hit = (cmd: Command): number => forecast(calm, u, { stance: 'normal', cmd }, true) ?? 0;
  const basic = hit({ kind: 'attack', target: to.uid });
  const blows = u.slots.flatMap((skill): { n: number; every: number }[] => {
    const s = SKILLS[skill];
    if (!s.blow) return [];
    // 체력과 마력을 모두 거는 기술은 다시 모일 때까지 오래 걸린다
    const every = waitOf(u, skill) + 1 + ((s.mpShare ?? 0) >= 1 || (s.hpCost ?? 0) >= 1 ? 3 : 0);
    // 옮겨 다니는 기술은 치는 적마다의 몫을 모두 더한다
    const n = roves(skill) ? routeOf({ ...b, units: b.units.map((x) => (x.side === 'enemy' ? eased(x) : x)) }, u, skill, to.uid, 'normal').reduce((sum, r) => sum + r.n, 0) : hit({ kind: 'skill', skill, target: to.uid }) * (s.target === 'foes' ? Math.min(3, living(b, 'enemy').length) : 1);
    return [{ n, every }];
  }).filter((x) => x.n > basic).sort((a, c) => c.n - a.n);
  /** 아직 기본 공격으로 보내는 턴의 비율 */
  let plain = 1;
  let rate = 0;
  for (const { n, every } of blows) {
    const turns = Math.min(plain, 1 / every);
    rate += n * turns;
    plain -= turns;
  }
  return rate + basic * plain + seeps;
}

export function rateOf(v: Pick<View, 'b' | 'rates'>, u: Unit): number {
  let o = v.rates.get(u.uid);
  if (o === undefined) v.rates.set(u.uid, (o = output(v.b, u)));
  return o;
}

/** 이번 턴에 이 적에게 한꺼번에 낼 수 있는 가장 큰 피해. 값은 보통 자세로 셈한다 */
export function spurtOf(v: Pick<View, 'b' | 'rates'>, u: Unit, to: Unit): number {
  const key = `${u.uid}>${to.uid}`;
  let n = v.rates.get(key);
  if (n === undefined) {
    const hit = (cmd: Command): number => forecast(v.b, u, { stance: 'normal', cmd }, true) ?? 0;
    const skills = u.slots.filter((id) => !SKILLS[id].later && blockedBy(v.b, u, id) === null && skillTargets(v.b, u, id).includes(to));
    n = Math.max(aimable(v.b, u, 'near').includes(to) ? hit({ kind: 'attack', target: to.uid }) : 0, ...skills.map((skill) => hit({ kind: 'skill', skill, target: to.uid })));
    v.rates.set(key, n);
  }
  return n;
}

/** 하려는 일을 정하기 전에는 보통 자세의 차례로 셈한다 */
export const PLAIN: Order = { stance: 'normal', cmd: { kind: 'rest' } };

/** given은 앞사람이 정한 명령, mine은 내가 하려는 일, free는 나를 보고 다시 고를 수 있는 사람이다 */
export function look(real: Battle, u: Unit, given: Orders, mine = PLAIN, free: readonly Unit[] = [], auto = true): View {
  const { turn, b, onTurn, slip } = foresee(real, u, given, mine);
  const [foes, mates] = [living(b, 'enemy'), around(b, 'ally')];
  /** 이번 턴에 움직일 확률 */
  const chance = (f: Unit): number => (f.hp > 0 || lingers(b, f) ? 1 : slip.get(f.uid)!);
  const acting = caught(real) ? [] : living(real, 'enemy').map((x) => unitOf(b, x.uid)).filter((f) => chance(f) > 0);
  /** 내가 하려는 일과 앞사람들이 정한 명령. 아직 정하지 않은 사람은 보통 자세로 친다 */
  const orderOf = (m: Unit): Order => (m.uid === u.uid ? mine : (given[m.uid] ?? PLAIN));
  /** 굳거나 겁먹어 자세를 잡지 못하는 사람은 무엇을 골랐어도 보통 자세다 */
  const poseOf = (m: Unit): StanceId => (poised(unitOf(real, m.uid)) ? orderOf(m).stance : 'normal');
  const turns: Turns = { late: (m, f) => 1 - leads(real, m, poseOf(m), orderOf(m).cmd, f), pose: poseOf };
  /** 따라쟁이는 저보다 바로 앞에 나선 사람이 치지 않았으면 가만히 있는다. 정한 명령만 보고 가린다 */
  const mute = (f: Unit): boolean => (traitOf(f)?.id === 'ape' && shy(real, given, f)) || balked(real, given, f.uid);
  const main = (f: Unit): boolean => f.side === 'enemy' && counts(b, f);
  const rates = new Map<string, number>();
  const pace = Math.max(1, mates.reduce((n, m) => n + rateOf({ b, rates }, m), 0));
  const left = foes.filter(main).reduce((n, f) => n + leftOf(f), 0);
  // 끝이 보이지 않게 단단한 상대라도 눈앞의 몇 턴을 기준으로 잰다
  const foeHp = Math.max(1, Math.min(pace * FAR, b.units.filter(main).reduce((n, f) => n + f.maxHp, 0)));
  return { now: real, given, auto, turn, b, onTurn, me: unitOf(turn, u.uid), foes, acting, mates, party: b.units.filter((x) => x.side === 'ally').length, threats: shared(b, shelled([...acting.flatMap((f) => (mute(f) ? [] : tolled(b, f, real, given, (x, n) => threatsOf(b, x, mates, n, turns), chance(f)))), ...gulpOf(b)], mates)), foeHp, pace, long: left / pace, zeal: 1 + Math.max(0, b.round - PATIENCE) / PATIENCE, rates, care: careOf(real, u, given, free, mine) };
}
/** 이 명령대로면 따라쟁이 바로 앞에 나설 사람의 일. 아무도 없으면 없다 */
export function ahead(b: Battle, orders: Orders, f: Unit): Deed | undefined {
  const at = turnOf(b, f, seen(f).stance);
  return marchOf(b, orders).filter(({ uid, cmd }) => turnOf(b, unitOf(b, uid), orders[uid]?.stance ?? 'normal', cmd) > at).at(-1);
}
/** 바로 앞에 나설 사람이 치지 않기로 했는지. 아무도 나서지 않았으면 아직 모른다 */
function shy(b: Battle, orders: Orders, f: Unit): boolean {
  const deed = ahead(b, orders, unitOf(b, f.uid));
  return deed !== undefined && !assails(deed.cmd);
}
/** 이 적을 쓰러뜨리려면 더 때려야 하는 만큼. 이미 맞고도 뒤늦게 아파할 몫은 뺀다 */
export const leftOf = (f: Unit): number => Math.max(0, f.hp - (f.mem.due ?? 0) - (f.mem.put ?? 0));
/** 신기루만 서 있어, 저보다 먼저 움직이면 헛것을 치게 되는 적인지. 누가 먼저 굳히면 걷힌다 */
export const hazy = (v: View, f: Unit): boolean => glimmers(v.me, unitOf(v.now, f.uid)) && canAct(atTurn(v, f));
/** 내 차례가 왔을 때의 그 적. 나보다 늦게 걸릴 마비는 아직 없으므로, 내 공격을 피하거나 사양하는지는 이 모습으로 가린다 */
export const atTurn = (v: View, f: Unit): Unit => unitOf(v.turn, f.uid);
/** 내가 움직인 뒤에 나를 고쳐 줄 양. 명령이 정해진 사람은 정한 대로, 다시 고를 수 있는 사람은 고칠 수 있으면 고쳐 준다고 본다 */
function careOf(b: Battle, me: Unit, given: Orders, free: readonly Unit[], mine: Order): number {
  const cures = (u: Unit, id: SkillId): number => healPower(u, id) * masteryBoost(masteryLv(u, id));
  return Math.max(0, ...living(b, 'ally').map((u) => {
    if (u.uid === me.uid || !canAct(u) || has(u, 'charm')) return 0;
    const { stance, cmd } = given[u.uid] ?? PLAIN;
    if (free.includes(u)) return turnOf(b, u, stance) < turnOf(b, me, mine.stance, mine.cmd) ? Math.max(0, ...u.slots.filter((id) => blockedBy(b, u, id) === null).map((id) => cures(u, id))) : 0;
    if (cmd.kind !== 'skill' || turnOf(b, u, stance, cmd) >= turnOf(b, me, mine.stance, mine.cmd)) return 0;
    return SKILLS[cmd.skill].target === 'allies' || cmd.target === me.uid ? cures(u, cmd.skill) : 0;
  }));
}
/** 이 턴을 넘기면 결판을 내려 든다 */
const PATIENCE = 25;
/** 내다보는 턴의 끝 */
const FAR = 25;

/** 쓰러뜨려야 싸움이 끝나는 적인지. 주인과 싸울 때는 주인뿐이지만, 삼 형제는 모두 쓰러뜨려야 한다. 건드리지 않은 느긋한 것과 곶감과 복덩이는 그대로 두면 떠난다 */
const counts = (b: Battle, f: Unit): boolean => (b.boss ? f.mob === b.boss || traitOf(f)?.id === 'kin' : !departs(f) && traitOf(f)?.id !== 'fortune');

/** 타격마다 받는 배율 */
type Take = (t: Threat) => number;
/** 이 자세로 받는 배율. 뚫는 적 앞에서는 막아도 덜 다치지 않는다. calm은 자세와 상관없이 덜 다치는 몫, most는 예고한 기술 한 대가 넘지 못하는 피해다 */
export const taking = (brace: number, calm = 1, most = Infinity): Take => (t) => {
  if (t.flat) return 1;
  if (t.pierces) return Math.max(1, brace) * calm;
  return t.warned && t.blow > 0 ? Math.min(brace * calm, most / t.blow) : brace * calm;
};
const PLAINLY: Take = () => 1;

/** 이번 턴에 이 사람이 맞을 것으로 보이는 피해 */
export const incoming = (v: View, uid: string, take = PLAINLY): number => v.threats.reduce((n, t) => n + (t.to === uid ? t.amount * take(t) : 0), 0);

/** 이만큼(hurt) 맞으면 쓰러질 만한지. 피해에 15%를 얹은 것이 체력의 여섯 할을 넘으면 걱정하기 시작하고, 체력만큼이면 1이다 */
export const shaky = (hp: number, hurt: number): number => Math.max(0, Math.min(1, (hurt * 1.15) / Math.max(1, hp) - 0.6) / 0.4);
/** 이번 턴에 이 사람이 쓰러질 위험. 드물게 맞아도 한 방이 크면 그 확률만큼은 위험하다. take는 타격마다 받는 배율, more는 더 맞게 되는 피해, keep은 저마다 남는 몫이다 */
export function peril(v: View, uid: string, hp: number, { take = PLAINLY, more = 0, keep = () => 1 }: { take?: Take; more?: number; keep?(t: Threat): number } = {}): number {
  const all = v.threats.filter((t) => t.to === uid);
  const left = all.reduce((n, t) => (t.flat ? Math.max(1, n - t.amount * keep(t)) : n), hp);
  const list = all.filter((t) => !t.flat).map((t) => ({ blow: t.blow * take(t), odds: t.odds * t.lands * keep(t) }));
  const mean = Math.max(0, list.reduce((n, t) => n + t.blow * t.odds, more));
  return Math.max(shaky(left, mean), ...list.map((t) => t.odds * shaky(left, mean + t.blow * (1 - t.odds))));
}
/** 이번 턴에 다른 사람들이 입을 상처와 쓰러질 위험 */
export const onOthers = (v: View): number =>
  v.mates.reduce((n, m) => n + (m.uid === v.me.uid ? 0 : hpWorth(v, m, m.hp - incoming(v, m.uid), m.hp) + lifeWorth(v, 0.3) * peril(v, m.uid, m.hp)), 0);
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

/** 그냥 때리기만 할 때의 타격 */
const plainly = (v: View, f: Unit, b = v.b): Threat[] => threatsOf(b, { ...f, plan: { kind: 'attack' }, tell: null }, v.mates, 1);
/** 다음 턴에 올 것으로 보이는 타격. 모으던 기는 터지고, 이번 턴에 부르는 것까지 와 있다고 본다. 그 밖에는 무엇을 할지 모르므로 그냥 때린다고 본다 */
export function morrow(v: View): Threat[] {
  const b = structuredClone(v.b);
  for (const f of v.acting) summon(b, [], bringsOf(f), true);
  return living(b, 'enemy').flatMap((f) => (f.plan?.kind === 'charge' ? threatsOf(b, { ...f, plan: { ...f.plan, kind: 'skill' } }, v.mates, 1) : plainly(v, f, b)));
}

/** 이 적이 움직이기 전에 멈추면 이번 턴에 덜게 되는 상처의 값어치. 뒤를 따르던 것들도 함께 선다 */
export const halted = (v: View, to: Unit): number => v.acting.filter((f) => trails(f, to)).reduce((n, f) => n + menace(v, f), menace(v, to));
/** 줄을 쥔 to를, 매인 것보다 먼저 멈추면 한 대를 덜 맞는 값어치 */
export const loosed = (v: View, to: Unit): { than: Unit; worth: number }[] =>
  v.acting.filter((f) => f.mem.pulled === seatOf(v.b, to)).map((f) => ({ than: f, worth: menace(v, f) / volley(f).length }));
/** to를 than보다 먼저 쓰러뜨려 덜게 되는 상처의 값어치. to에 기대어 쓰려던 기술은 보통 공격이 된다 */
export function spared(v: View, to: Unit): { than: Unit; worth: number }[] {
  return [{ than: to, worth: halted(v, to) + (ripe(to) ? bloom(v, to) : 0) }, ...loosed(v, to), ...v.acting.filter((f) => leans(f, to)).map((f) => ({ than: f, worth: menace(v, f) - wound(v, plainly(v, f)) }))];
}
/** 이 적이 앞으로 때릴 힘. 깨어날 것은 깨어난 뒤의 힘으로 본다. 가만히 있는 것에는 없다. shoves가 거짓이면 깨어나며 무엇을 밀어낼지는 보지 않는다 */
function might(b: Battle, f: Unit, shoves = true): number {
  const trait = traitOf(f);
  if (trait?.id === 'hatch') {
    const grown = ((MOBS[trait.into].atk * f.maxHp) / MOBS[f.mob!].hp) * backing(b, f);
    // 깨어나면서 곁의 적을 밀어낼 것은 그만큼 덜 급하다. 알 둘이 서로를 밀어낼 참이면 끝이 없으므로 한 번만 본다
    const out = shoves && MOBS[trait.into].trait?.id === 'usurp' ? ousted(b, f) : undefined;
    return out ? Math.max(0, grown - might(b, out, false)) : grown;
  }
  if (trait?.id === 'bloom' || dozes(f)) return 0;
  return f.atk * backing(b, f) * swells(b, f);
}
/** 성질이 앞으로 더해 줄 배율 */
function swells(b: Battle, f: Unit): number {
  const trait = traitOf(f);
  switch (trait?.id) {
    // 한 번 더 자란 힘
    case 'grow':
      return f.form < trait.steps ? 1 + TRAITS.grow.by : 1;
    // 하나가 빠지면 뒤의 것이 한 칸씩 당겨지므로, 어느 것이 빠지든 맨 뒤의 힘만큼 준다
    case 'train':
      return 1 + TRAITS.train.by * (living(b, 'enemy').filter((x) => traitOf(x)?.id === 'train').length - 1);
    // 금이 간 갑옷은 다른 적이 때릴 때에도 더 아프다
    case 'peck':
      return 1 + (STATUSES.cracked.takes - 1) * TRAITS.peck.turns;
    // 한 번 굴릴 때마다 커지는 공
    case 'rolling': {
      const now = 1 + TRAITS.rolling.by * (f.mem.rolled ?? 0);
      return Math.min(TRAITS.rolling.most, now + TRAITS.rolling.by) / Math.min(TRAITS.rolling.most, now);
    }
    // 곁의 가장 센 것이 한 번 더 때리게 한다
    case 'puppet':
      return Math.max(1, ...living(b, 'enemy').filter((x) => x.uid !== f.uid && traitOf(x)?.id !== 'puppet').map((x) => x.atk / f.atk));
    // 앞줄을 치고 돌아오며 뒷줄을 친다
    case 'boomerang':
      return 1.5;
    // 태엽이 풀리고 다시 감는 동안을 고르게 나눈 힘
    case 'unwind': {
      const { most, by, turns } = TRAITS.unwind;
      return (((2 * most - by * (turns - 1)) / 2) * turns) / (turns + 1) / (most - by * (f.mem.wound ?? 0));
    }
    default:
      return 1;
  }
}
/** 곁의 적에게 보태 주는 힘. 쓰러뜨리면 함께 사라진다. 잃고 사나워지는 왕이 있으면 0보다 작을 수 있다 */
const lends = (b: Battle, f: Unit): number => living(b, 'enemy').reduce((n, x) => n + (x.uid === f.uid ? 0 : x.atk * (backing(b, x) - backing(b, x, f))), 0);
/** 이만한 힘으로 한 번 맞을 때 입을 상처의 어림 */
export const bite = (v: View, atk: number): number => (W.hp * 0.9 * atk) / (v.mates.reduce((n, m) => n + m.maxHp, 1) / v.mates.length) / v.party;
/** 그 적이 앞으로 한 턴마다 입힐 상처의 어림. 이번 턴에 무엇을 하는지는 보지 않는다 */
export const danger = (v: View, f: Unit): number => bite(v, might(v.b, f) + lends(v.b, f));
/** 적 모두가 앞으로 한 턴마다 한 사람에게 입힐 상처의 어림 */
export const pressure = (v: View): number => v.foes.reduce((n, f) => n + danger(v, f), 0) / v.mates.length;

/** by가 이 기술로 저나 저희를 고치거나 세지게 하는 값어치 */
function helps(v: View, by: Unit, id: MobSkillId): number {
  const { heal = 0, gives, reach } = MOB_SKILLS[id];
  const list = reach === 'mates' ? v.foes : reach === 'self' ? [by] : [];
  const lift = gives ? ((statusOf(gives.status).deals ?? 1) - 1) * gives.turns : 0;
  return list.reduce((n, f) => n + danger(v, f) * lift + (counts(v.b, f) ? harmWorth(v, Math.min(f.maxHp - f.hp, f.maxHp * heal)) : 0), 0);
}
/** by가 이 기술을 한 번 쓰는 것의 값어치. 때리는 것과 저희를 돕는 것을 더한다 */
export function castWorth(v: View, by: Unit, id: MobSkillId): number {
  const { power, reach } = MOB_SKILLS[id];
  return helps(v, by, id) + bite(v, by.atk * power) * (reach === 'all' ? v.mates.length : 1);
}
/** 이번 턴에 피거나 마지막 잔치를 벌이는지 */
export function ripe(f: Unit): boolean {
  const trait = traitOf(f);
  return (trait?.id === 'bloom' || trait?.id === 'mayfly') && f.plan?.kind === 'skill' && f.plan.skill === trait.skill;
}
/** 꽃봉오리나 하루살이가 지면서 벌일 일의 값어치. 이번 턴이면 때리는 몫은 이미 타격(threats)에 있다 */
export function bloom(v: View, f: Unit): number {
  const trait = traitOf(f);
  if (trait?.id !== 'bloom' && trait?.id !== 'mayfly') return 0;
  return ripe(f) ? helps(v, f, trait.skill) : castWorth(v, f, trait.skill);
}
/** 시끄러운 것 하나가 한 턴에 막는 기세의 어림. 가득 찬 것에 견준 몫이다 */
const CHEER = 0.12;
/** 노리개가 우리의 공격에 보태는 몫의 어림 */
const CHARMED = 0.12;
/** 배를 곯리거나 노리개의 끈을 푸는 것이 한 턴에 막는 것. 여럿이 서 있으면 하나를 치워도 걷히지 않으므로 나눈다 */
function smothers(v: View, f: Unit): number {
  const id = traitOf(f)?.id;
  if (id !== 'famine' && id !== 'unstring') return 0;
  const all = v.foes.filter((x) => traitOf(x)?.id === id).length;
  if (id === 'unstring') return harmWorth(v, v.pace * CHARMED) / all;
  const low = weakest(v.mates);
  const cure = Math.max(0, ...v.mates.flatMap((m) => m.slots.map((s) => healPower(m, s) * masteryBoost(masteryLv(m, s)))));
  return low ? hpWorth(v, low, low.hp, Math.min(low.maxHp, low.hp + cure * TRAITS.famine.by)) / all : 0;
}
/** 이 적이 앞으로 이만큼의 턴 동안 입을 다무는 값어치. 기세가 다시 차고, 합창이 그치고, 우리를 덮던 것이 걷힌다 */
export function hush(v: View, f: Unit, turns: number): number {
  const din = traitOf(f)?.id === 'din' && sings(f) ? W.momentum * CHEER : 0;
  const band = choirOf(v.foes);
  const song = band.includes(f) ? v.foes.reduce((n, x) => n + harmWorth(v, Math.min(x.maxHp - x.hp, x.maxHp * TRAITS.choir.by)), 0) : 0;
  // 하나를 줄여도 노래가 이어지면 그칠 때까지 줄여야 할 수로 나눈다
  const left = choirOf(band.filter((x) => x !== f)).length > 0 ? band.length - 1 : 1;
  return (din + song / left + smothers(v, f)) * Math.min(turns, v.long);
}

/** 이번 턴에 그 사람보다 먼저 움직일 확률 */
export const sooner = (v: View, stance: StanceId, cmd: Command, than: Unit, plan?: Order): number => leads(v.now, v.me, stance, cmd, than, plan);

/** 이 자세로 이 일을 할 때, 내 차례에 겨눈 적에게 정말 닿는지. 앞을 막은 것을 치우기로 한 사람보다 먼저 움직이면 막은 것에 들어간다 */
export function meets(v: View, stance: StanceId, cmd: Command): boolean {
  const to = 'target' in cmd ? cmd.target : undefined;
  if (!v.foes.some((f) => f.uid === to)) return true;
  const reach = cmd.kind === 'attack' ? 'near' : cmd.kind === 'skill' ? SKILLS[cmd.skill].reach : 'any';
  const open = (b: Battle): boolean => aimable(b, unitOf(b, v.me.uid), reach).some((f) => f.uid === to);
  // 처음부터 닿는 적은 다시 그려 볼 것이 없다
  return open(v.now) || open(foresee(v.now, unitOf(v.now, v.me.uid), v.given, { stance, cmd }).turn);
}

/** 붙들린 사람을 풀어 주는 값어치. 남은 턴 동안 하지 못할 일과, 그동안 조여 잃을 체력이다 */
export function freed(v: View, who: Unit, left: number, squeeze: number): number {
  const turns = Math.min(left, v.long);
  return harmWorth(v, rateOf(v, who) * turns) + hpWorth(v, who, who.hp - who.maxHp * squeeze * turns, who.hp);
}
/** 실뭉치에 감긴 사람을 풀어 주는 값어치 */
function frees(v: View): number {
  const who = living(v.b, 'ally').find((x) => has(x, 'wrapped'));
  const { rule } = MOBS[v.b.boss!];
  return who && rule?.kind === 'web' ? freed(v, who, who.status.wrapped!, rule.squeeze) : 0;
}

/** 왕의 곁에 선 것 하나를 없애면 얻는 것. 왕에게 더 들어갈 피해가 대부분이다 */
function uncovers(v: View, f: Unit): number {
  if (!v.b.boss) return 0;
  const { id } = traitOf(f) ?? {};
  // 대신 맞는 허물이 서 있으면 하나만 겨누는 공격이 왕에게 닿지 않는다
  if (id === 'decoy') return harmWorth(v, v.pace * Math.min(v.long, 1));
  if (id === 'wrap') return frees(v);
  const { rule } = MOBS[v.b.boss];
  const boss = v.foes.find((x) => x.mob === v.b.boss);
  // 지키던 알이 깨지면 왕이 성을 낸다
  if (boss && rule?.kind === 'sky' && rule.nest === f.mob) return has(boss, 'rage') ? 0 : -danger(v, boss) * (STATUSES.rage.deals - 1) * Math.min(v.long, 4);
  const { cover = 0, feeds = 0 } = MOBS[v.b.boss];
  const [turns, hp] = [Math.min(v.long, 3), boss?.maxHp ?? 0];
  // 가려 주던 것은 마지막 하나까지 치워야 하므로 부하 수로 나눈다
  return harmWorth(v, (v.pace * turns * cover) / Math.max(1, v.foes.length - 1) + hp * feeds * turns);
}

/** 어떻게 때리는지. burns는 불로, near는 다가가서 때리는 것이고, later는 다음 턴이 끝날 때에야 떨어지는 것이다. last는 한 번 버티는 적에게 헛되이 쓰일 마지막 한 대, top은 가장 센 한 대다 */
export interface Manner {
  burns?: boolean;
  near?: boolean;
  later?: boolean;
  last?: number;
  top?: number;
}
/** 이만큼 때리면 쓰러질 확률의 어림 */
const fells = (f: Unit, amount: number): number => Math.max(0, Math.min(1, (amount / f.hp - 0.9) / 0.2));
/** 숨은 이 사람을 찾아내는 적인지. 앞을 못 보는 적은 가리지 않고 물고, 밤눈이 밝은 적은 알아본다. 달빛이 비추면 누구에게나 보인다 */
export const finds = (f: Unit, to: Unit): boolean => has(to, 'moonlit') || traitOf(f)?.id === 'blind' || traitOf(f)?.id === 'seer';
/** 가까이서 쳐서 내가 잃을 체력. 쓰러지며 터지는 적과 가시가 돋은 적이 있다 */
export const tollOf = (v: View, f: Unit, amount: number, { near = false, last = 0 }: Manner): number =>
  !near || has(v.me, 'vajra') ? 0 : Math.min(f.hp, amount) * pricks(f) + (traitOf(f)?.id === 'burst' ? fells(f, amount - last) * v.me.maxHp * TRAITS.burst.by : 0);
/** 모두가 이만큼의 턴 동안 비틀거리는 왕을 때려 더 넣는 피해의 값어치 */
export const dazeWorth = (v: View, turns: number): number => harmWorth(v, v.pace * Math.min(v.long, turns) * (STATUSES.broken.takes - 1));
/** 부고에 적힌 날이 오면 잃는 것. 그 전에 싸움이 끝날 것 같으면 없다 */
function dated(v: View, x: Unit): number {
  const loss = x.maxHp * STATUSES.doomed.by;
  return (x.status.doomed ?? 0) > v.long + 1 ? 0 : hpWorth(v, x, x.hp - loss, x.hp) + (x.hp <= loss ? lifeWorth(v, 0.3) : 0);
}
/** 졸리거나 어지럽거나 물린 사람이 한 턴에 잃을 몫의 어림 */
const VAGUE = 0.3;
/** 이 상태가 앞으로 한 사람에게 끼칠 해. 더 다치고, 덜 아프게 때리거나 빗나간다 */
export function ails(v: View, x: Unit, s: StatusId, turns: number): number {
  if (s === 'doomed') return dated(v, x);
  // 다 찬 채로 턴이 끝나면 얼어서 한 턴을 잃는다. 이번 턴에 더 쌓일 것까지 본다
  if (s === 'chilled') {
    const more = v.threats.reduce((n, t) => n + (t.to === x.uid && traitOf(unitOf(v.b, t.from))?.id === 'chiller' ? t.odds * t.lands : 0), 0);
    return harmWorth(v, rateOf(v, x)) * Math.min(1, ((x.mem.chilled ?? 1) + more) / TRAITS.chiller.turns) ** 2;
  }
  // 졸음은 이번 턴에 할 일을 하면 달아나고, 어지러움과 물린 것은 무엇을 하려는지에 따라 달라서 조금만 친다
  if (s === 'drowsy' || s === 'dizzy' || s === 'bitten') return harmWorth(v, rateOf(v, x) * VAGUE * turns);
  const { deals = 1 } = statusOf(s);
  const [foe] = v.foes;
  const miss = (left: number): number => (foe ? missOf({ ...x, status: { ...x.status, [s]: left } }, foe) : 0);
  // 빗나가는 것은 기본 공격뿐이라 반만 친다
  return harmWorth(v, rateOf(v, x) * (1 - deals + (miss(1) - miss(0)) / 2) * turns) + pressure(v) * (takesBy(x, s) - 1) * turns;
}

/** 이 적이 홀린 이 사람을 삼키려고 기다리는지. 그 전에 정신을 차리면 삼키지 못한다 */
export function awaits(f: Unit, x: Unit): boolean {
  const { rule } = MOBS[f.mob!];
  return rule?.kind === 'swallow' && rule.lures !== undefined && has(x, rule.lures) && !f.charging && f.plan?.kind === 'skill' && f.plan.skill === rule.gulp && f.plan.target === x.uid;
}

/** 형제 하나를 쓰러뜨리는 값어치. 서 있는 형제가 있으면 곧 다시 일어나므로, 나머지도 그 전에 쓰러뜨릴 수 있을 때라야 덕을 본다 */
function layWorth(v: View, f: Unit): number {
  const { turns, by } = TRAITS.kin;
  const rest = v.foes.filter((x) => x.uid !== f.uid && traitOf(x)?.id === 'kin' && !has(x, 'sprawled')).reduce((n, x) => n + x.hp, 0);
  return rest === 0 ? W.win : danger(v, f) * turns - harmWorth(v, f.maxHp * by) * Math.min(1, rest / (v.pace * turns));
}
/** 함께 쓰러뜨려야 하는 형제나 짝. 저도 든다 */
const bonded = (v: View, f: Unit): Unit[] => {
  const id = traitOf(f)?.id;
  return v.foes.filter((x) => traitOf(x)?.id === id && ((id === 'kin' && !has(x, 'sprawled')) || (id === 'twin' && x.mob === f.mob)));
};
/** 고르게 깎으려고, 체력이 많이 남은 형제를 치는 것을 더 친다 */
function evenly(v: View, f: Unit): number {
  const kin = bonded(v, f);
  return kin.length < 2 || !kin.some((x) => x.uid === f.uid) ? 1 : Math.max(0.6, Math.min(1.4, (f.hp * kin.length) / kin.reduce((n, x) => n + x.hp, 0)));
}
/** 짝을 남기고 쓰러뜨리면, 성이 난 짝이 쓰러질 때까지 더 때릴 몫 */
const widowed = (v: View, f: Unit): number =>
  traitOf(f)?.id !== 'twin' ? 0 : bonded(v, f).reduce((n, x) => n + (x.uid === f.uid || has(x, 'rage') ? 0 : danger(v, x) * (STATUSES.rage.deals - 1) * Math.min(4, x.hp / v.pace)), 0);
/** 돈이나 산삼을 들고 달아나거나 알을 맡기고 떠날 적을 그 전에 잡는 값어치 */
const LOOT = 0.3;

/** 폭포를 오르던 것을 건드려 처음부터 다시 오르게 하는 값어치. 이번 턴에 누가 먼저 건드렸으면 더 얻을 것이 없다 */
function stemmed(v: View, f: Unit): number {
  const { by, turns } = TRAITS.upstream;
  if (traitOf(f)?.id !== 'upstream' || hitters(v.b, f).length > 0) return 0;
  const fierce = f.form === 1 ? danger(v, f) * (1 - 1 / (1 + by)) : (danger(v, f) * by * ((f.mem.steps ?? 0) + 1)) / turns;
  return fierce * Math.min(2, v.long);
}
/** 곁의 적을 닦고 고쳐 주는 것을 없애는 값어치 */
function tended(v: View, f: Unit): number {
  const trait = traitOf(f);
  const others = v.foes.filter((x) => x.uid !== f.uid && counts(v.b, x));
  if (trait?.id !== 'groom' || others.length === 0) return 0;
  return harmWorth(v, ((MOB_SKILLS[trait.skill].heal ?? 0) * others.reduce((n, x) => n + x.maxHp, 0)) / others.length) * Math.min(2, v.long);
}
/** 우리가 되찾은 체력을 거르는 것을 없애는 값어치. 한 턴에 한 번 고칠 만큼으로 어림한다 */
function strained(v: View, f: Unit): number {
  if (traitOf(f)?.id !== 'sieve') return 0;
  // 모두를 고치는 기술이면 저마다 되찾은 것이 모두 걸러진다
  const cure = Math.max(0, ...v.mates.flatMap((m) => m.slots.map((s) => healPower(m, s) * masteryBoost(masteryLv(m, s)) * (SKILLS[s].target === 'allies' ? v.mates.length : 1))));
  return harmWorth(v, cure * TRAITS.sieve.by) * Math.min(3, v.long);
}
/** 흩어진 부품이 곁의 기계를 감싸서 헛되게 할 몫 */
const scraps = (v: View, f: Unit): number =>
  traitOf(f)?.id === 'scrapon' && v.foes.some((x) => x.uid !== f.uid && MOBS[x.mob!].numb && !x.mem.shell) ? harmWorth(v, (v.pace / v.mates.length) * (1 - TRAITS.shell.by) * TRAITS.scrapon.hits) : 0;
/** 종이학이 소원을 빌면 적들이 되찾을 체력의 값어치. dealt는 그 전에 더 깎아 둘 만큼이다 */
export const wishWorth = (v: View, dealt: (f: Unit) => number = () => 0): number =>
  v.foes.reduce((n, x) => n + (counts(v.b, x) ? harmWorth(v, Math.min(x.maxHp - x.hp + dealt(x), x.maxHp * TRAITS.wish.by)) : 0), 0);
/** 배에 모은 피를 쏟게 해 가장 다친 사람이 되찾는 값어치 */
function spilled(v: View, f: Unit): number {
  const low = f.mem.sac ? weakest(v.mates) : null;
  return low ? hpWorth(v, low, low.hp, Math.min(low.maxHp, low.hp + f.mem.sac!)) : 0;
}

/** 쓰러질 만한 한 대가 이보다 자주 맞을 것 같으면 위험하다고 본다 */
const DIRE = 0.2;
/** 이 적의 한 대에 이번 턴 쓰러질 만한 사람이 있는지. 다른 적에게 맞을 몫은 미리 뺀다 */
const deadly = (v: View, f: Unit): boolean =>
  from(v, f).some((t) => t.odds * t.lands > DIRE && t.blow * 1.15 >= unitOf(v.b, t.to).hp - (incoming(v, t.to) - t.amount));
/** 누가 이번 턴에 떡을 건네는 적인지. 따라오지 않아도 다음 턴에 또 건넬 수 있게 살려 둔다. 떡으로는 막지 못할 위험이 있으면 예외다 */
export const wooed = (v: View, f: Unit): boolean => f.mem.treatAt === v.b.round && !f.charging && !deadly(v, f);
/** 떡을 먹인 적은 사귀려는 것이다. 다른 적이 있는 동안에는 치는 값어치를 이만큼으로 본다 */
const SPARED = 0.3;

/** 적 하나를 이만큼 때리는 값어치 */
export function blowWorth(v: View, f: Unit, amount: number, how: Manner = {}): number {
  const worth = plainWorth(v, f, amount, how);
  return worth > 0 && f.mem.treated && v.foes.some((x) => !x.mem.treated) ? worth * SPARED : worth;
}

/** 쓰러뜨리면 앞으로 덜 맞는 몫까지 친다 */
function plainWorth(v: View, f: Unit, amount: number, how: Manner = {}): number {
  const { burns = false, later = false, last = 0, top = 0 } = how;
  const { id } = traitOf(f) ?? {};
  // 밥을 짓는 것은 쳐도 얻을 것이 없다. 그대로 두면 밥상을 두고 떠난다
  if (id === 'cook') return 0;
  // 곶감이 서 있으면 곁의 적이 덜 아프게 때린다. 혼자 남으면 떠나므로, 없애서 덜 맞을 때만 친다
  if (id === 'dread') return fells(f, amount - last) * danger(v, f);
  const left = leftOf(f);
  // 이미 넉넉히 맞고 뒤늦게 쓰러질 것은 더 칠 까닭이 없다
  if (left <= 0) return 0;
  // 느긋한 것은 건드리면 성을 낸다. 그대로 두면 먹던 것을 두고 떠난다
  if (dozes(f)) return amount > 0 ? -(1 - fells(f, amount - last)) * bite(v, f.atk * STATUSES.rage.deals) * Math.min(4, 1 + f.hp / v.pace) : 0;
  // 산삼 잎은 얼마나 세게 치는지가 아니라 어느 것을 건드리는지가 중요하다
  if (id === 'bait') {
    const prize = amount > 0 ? prizeOf(v.b, f) : 0;
    return prize > 0 ? harmWorth(v, prize) + dazeWorth(v, 1.5) : amount > 0 && !has(v.me, 'vajra') ? -ails(v, v.me, 'curse', TRAITS.rash.turns) : 0;
  }
  const down = fells(id === 'late' ? { ...f, hp: left } : f, amount - last);
  // 갈라질 적은 불이 아니면 쓰러뜨려도 때리는 수가 줄지 않는다
  const kill = splits(v.b, f) && !burns ? 0 : down;
  // 불씨만 남은 것은 이번 턴 안에 꺼야 되살아나지 않는다
  const dealt = Math.min(left, amount) + (f.mem.embers && !later ? down * f.maxHp * TRAITS.rise.by : 0);
  const toll = hpWorth(v, v.me, v.me.hp - tollOf(v, f, amount, how), v.me.hp);
  // 비틀거리는 동안 모두가 더 아프게 때린다. 늦게 떨어지는 것은 다음 턴에 닿는다
  const daze = topples(f, amount, burns, later ? 1 : 0) ? dazeWorth(v, 1) : 0;
  // 흉내 내는 적은 쓰러뜨리지 못하면 맞은 만큼 되갚는다
  const echo = id === 'parrot' ? (1 - down) * bite(v, Math.min((TRAITS.parrot.most - 1) * f.atk, top * TRAITS.parrot.by)) : 0;
  const prey = id === 'runner' || id === 'cuckoo' || f.mem.loot || f.mem.took ? LOOT * ((0.4 * dealt) / f.maxHp + 0.6 * kill) : 0;
  /** 없애면 앞으로 겪지 않을 일 */
  const rid = danger(v, f) + (ripe(f) ? 0 : bloom(v, f)) + hush(v, f, 3) + tended(v, f) + strained(v, f) + spilled(v, f) - widowed(v, f) - scraps(v, f);
  const stem = amount > 0 && !later ? (1 - down) * stemmed(v, f) : 0;
  if (counts(v.b, f)) {
    const end = !v.b.boss ? W.body / v.foes.length + rid : id === 'kin' ? layWorth(v, f) : W.win;
    return harmWorth(v, dealt) * evenly(v, f) + kill * end + daze + prey + stem - echo - toll;
  }
  // 빛이 차오르는 여의주는 다 차기 전에 깨야 한다
  const lit = f.mob === 'orb' ? (0.1 * (f.mem.light ?? 0) * dealt) / f.maxHp + kill * 0.3 : 0;
  // 여럿이 나눠 쳐야 깨지는 실뭉치는 깎은 만큼도 친다
  const [boon, share] = [uncovers(v, f), id === 'wrap' ? 0.5 * kill + (0.5 * dealt) / f.hp : kill];
  return W.minion * ((0.6 * dealt) / f.maxHp + 0.4 * kill) + kill * rid + share * boon + lit - toll;
}

/** 이 사람이 숨었다가 치면 더 들어가는 몫. 숨은 덕을 가장 크게 보는 공격으로 셈한다 */
export function ambush(u: Unit): number {
  const gains = u.slots.map((id: SkillId) => {
    const w = SKILLS[id].blow;
    return w?.hidden ? (w.atk ?? 0) * (w.hidden - 1) : 0;
  });
  return Math.max(STATUSES.hide.by - 1, ...gains) * u.atk;
}
