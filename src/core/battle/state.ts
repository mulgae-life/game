import { DIFFICULTIES } from '../../data/difficulty';
import { CURVE, LOOP_EASE, LOOP_LEVELS, LOOP_LORD, MOBS, isBoss } from '../../data/mobs';
import { MOB_SKILLS } from '../../data/skills';
import { statusOf } from '../../data/status';
import type { Battle, BattleEvent, MobId, StatusId, Unit } from '../types';

// 전투 상태를 들여다보고 상태 이상과 자리를 다루는 바탕 함수들

export const MAX_FOES = 5;

export const other = (side: Unit['side']): Unit['side'] => (side === 'ally' ? 'enemy' : 'ally');
export const living = (b: Battle, side: Unit['side']): Unit[] => b.units.filter((u) => u.side === side && u.hp > 0 && !u.gone);
export const fallen = (b: Battle, side: Unit['side']): Unit[] => b.units.filter((u) => u.side === side && u.hp <= 0 && !u.gone);

export function unitOf(b: Battle, uid: string): Unit {
  const u = b.units.find((x) => x.uid === uid);
  if (!u) throw new Error(`전투에 없는 대상입니다: ${uid}`);
  return u;
}

export const bossUnit = (b: Battle): Unit | null => b.units.find((u) => u.mob !== undefined && u.mob === b.boss) ?? null;

export const has = (u: Unit, s: StatusId): boolean => (u.status[s] ?? 0) > 0;
export const canAct = (u: Unit): boolean => u.hp > 0 && !u.gone && !has(u, 'stun');
/** 뒤를 잡힌 적들이 쉬는 첫 턴인지 */
export const caught = (b: Battle): boolean => b.ambush && b.round === 1;
/** 자세를 골라 잡을 수 있는지 */
export const poised = (u: Unit): boolean => !(Object.keys(u.status) as StatusId[]).some((s) => has(u, s) && statusOf(s).pose);
/** 자세가 화면에 보이지 않는 적 */
const veiled = (u: Unit): boolean => u.mob !== undefined && MOBS[u.mob].faceless === true && !has(u, 'stun');
/** 화면에 보이는 대로의 모습. 보이지 않는 자세는 보통으로 친다 */
export const seen = (u: Unit): Unit => (veiled(u) && u.stance !== 'normal' ? { ...u, stance: 'normal' } : u);
export const ratio = (u: Unit): number => u.hp / u.maxHp;
/** 체력이 가장 적은 비율로 남은 쪽 */
export const weakest = (list: readonly Unit[]): Unit | null => list.reduce<Unit | null>((a, x) => (a === null || ratio(x) < ratio(a) ? x : a), null);
/** 붙잡은 사람과 자세로 겨루려는 적인지 */
export const dueling = (f: Unit): boolean => f.plan?.kind === 'skill' && MOB_SKILLS[f.plan.skill].duel === true;
/** 모은 기를 끊을 만한 적인지 */
export const loaded = (f: Unit): boolean => f.charging !== null && !has(f, 'grit') && !dueling(f);

/** 전투마다 한 번뿐인 것을 쓴다. 이미 썼으면 false */
export function spend(u: Unit, key: string): boolean {
  if (u.spent.includes(key)) return false;
  u.spent.push(key);
  return true;
}

/** 앞줄이 살아 있으면 근접 공격은 뒷줄에 닿지 않는다 */
export function reachable(b: Battle, from: Unit, reach: 'near' | 'any'): Unit[] {
  const foes = living(b, other(from.side)).filter((u) => !has(u, 'hide') && !has(u, 'under'));
  if (reach === 'any') return foes;
  const front = foes.filter((u) => u.row === 0);
  return front.length > 0 ? front : foes;
}

// ───────── 상태 ─────────

/** 정화와 부적으로 씻기는 것 */
export const BAD: StatusId[] = ['curse', 'stun', 'poison', 'charm', 'burn', 'frost', 'fear', 'dragged', 'eaten', 'broken'];

export function setStatus(ev: BattleEvent[], u: Unit, s: StatusId, turns: number): void {
  // 거는 턴의 끝에서 1이 줄어들므로 하나 더해 둔다
  u.status[s] = Math.max(u.status[s] ?? 0, turns + 1);
  if (statusOf(s).pose === 'drop') u.stance = 'normal';
  ev.push({ t: 'status', uid: u.uid, status: s, on: true });
}

export function clearStatus(b: Battle, ev: BattleEvent[], u: Unit, s: StatusId): void {
  if (!has(u, s)) return;
  delete u.status[s];
  if (s === 'poison' || s === 'burn') delete u.sting[s];
  if (s === 'dragged') goHome(b, ev, u);
  // 버티는 중인지는 화면에 보이지 않는다
  if (s !== 'steady') ev.push({ t: 'status', uid: u.uid, status: s, on: false });
}

export function cleanse(b: Battle, ev: BattleEvent[], u: Unit): boolean {
  const bad = BAD.filter((s) => has(u, s));
  for (const s of bad) clearStatus(b, ev, u, s);
  return bad.length > 0;
}

/** 턴마다 피해를 주는 상태. 더 센 쪽이 남는다 */
export function sting(ev: BattleEvent[], u: Unit, s: 'burn' | 'poison', turns: number, amount: number): void {
  if (has(u, 'vajra') || u.hp <= 0) return;
  u.sting[s] = Math.max(u.sting[s] ?? 0, Math.max(1, Math.round(amount)));
  setStatus(ev, u, s, turns);
}

// ───────── 자리 ─────────

/** 한 줄에 설 수 있는 자리. 뒷줄 둘이 끌려 나오면 앞줄에 넷이 선다 */
const LANES = 4;

/** 같은 줄에서 from부터 찾은 빈자리. 쓰러진 아군은 다시 일어날 수 있어 자리를 비운 것으로 치지 않는다 */
export function freeLane(b: Battle, side: Unit['side'], row: 0 | 1, from = 0): number {
  const used = new Set(b.units.filter((u) => u.side === side && u.row === row && !u.gone && (u.hp > 0 || side === 'ally')).map((u) => u.lane));
  for (let i = from; i < LANES; i++) if (!used.has(i)) return i;
  return LANES - 1;
}

/** 뒷줄에 선 사람을 앞줄로 끌어낸다 */
export function dragOut(b: Battle, ev: BattleEvent[], u: Unit, turns: number): void {
  if (u.row === 0 || has(u, 'vajra')) return;
  u.mem.homeLane = u.lane;
  u.lane = freeLane(b, u.side, 0);
  u.row = 0;
  setStatus(ev, u, 'dragged', turns);
  ev.push({ t: 'row', uid: u.uid, row: u.row, lane: u.lane });
}

function goHome(b: Battle, ev: BattleEvent[], u: Unit): void {
  const taken = b.units.some((x) => x.side === u.side && x.uid !== u.uid && !x.gone && x.row === 1 && x.lane === u.mem.homeLane);
  u.lane = taken ? freeLane(b, u.side, 1) : (u.mem.homeLane ?? 0);
  u.row = 1;
  ev.push({ t: 'row', uid: u.uid, row: u.row, lane: u.lane });
}

// ───────── 적 만들기 ─────────

/** 이 레벨의 몹이 대체로 지니는 체력과 공격 */
function curve(level: number): { hp: number; atk: number } {
  const i = Math.max(1, CURVE.findIndex(([lv]) => lv >= level));
  // 표를 벗어난 레벨은 마지막 두 점의 기울기로 잇는다
  const at = level > CURVE[CURVE.length - 1]![0] ? CURVE.length - 1 : i;
  const [a, c] = [CURVE[at - 1]!, CURVE[at]!];
  const t = (level - a[0]) / (c[0] - a[0]);
  return { hp: a[1] + (c[1] - a[1]) * t, atk: a[2] + (c[2] - a[2]) * t };
}

export function mobUnit(b: Battle, mob: MobId, row: 0 | 1, lane: number): Unit {
  const m = MOBS[mob];
  const lift = b.yard ? Math.max(0, b.yard.level - m.level) : b.loop * LOOP_LEVELS;
  const level = m.level + lift;
  /** 오른 레벨을 바퀴 수로 친 것 */
  const loops = lift / LOOP_LEVELS;
  const [now, then] = [curve(m.level), curve(level)];
  const hard = DIFFICULTIES[b.difficulty];
  // 여의주는 정해진 턴 안에 깨야 하는 것이라 더 단단하게 하지 않는다
  const lord = b.loop > 0 && isBoss(mob) ? { hp: LOOP_LORD.hp, atk: LOOP_LORD.atk * (LOOP_EASE[mob] ?? 1) } : { hp: 1, atk: 1 };
  const fresh = isBoss(mob) ? 1 - b.tired : 1;
  const hp = Math.max(1, Math.round(m.hp * (then.hp / now.hp) * hard.hp * lord.hp * fresh * (b.yard?.tough ?? 1)));
  return {
    uid: `e${b.nextUid++}`, side: 'enemy', name: m.name, mob, form: 0, look: null, level, exp: 0,
    hp, maxHp: hp, mp: 0, maxMp: 0, atk: Math.round(m.atk * (then.atk / now.atk) * hard.atk * lord.atk * fresh), def: Math.round(m.def * (1 + 0.4 * loops)), spd: Math.round(m.spd + loops * 12),
    crit: 5, leech: 0, power: 0, evade: m.evade ?? 0.03, row, lane, stance: 'normal', status: {}, sting: {}, slots: [], cooldown: {}, mastery: {},
    arts: [], charm: null, spent: [], counters: 0, plan: null, tell: null, charging: null, mem: {}, gone: false,
  };
}

/** 싸움 도중에 적을 더 부른다. 자리가 없으면 부르지 못한다 */
export function summon(b: Battle, ev: BattleEvent[], mobs: MobId[]): void {
  for (const mob of mobs) {
    if (living(b, 'enemy').length >= MAX_FOES) return;
    const row = MOBS[mob].row;
    // 가운데는 주인의 자리라 비켜 선다
    const u = mobUnit(b, mob, row, freeLane(b, 'enemy', row, b.boss ? 1 : 0));
    b.units.push(u);
    ev.push({ t: 'join', unit: structuredClone(u) });
  }
}
