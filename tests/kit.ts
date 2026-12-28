import { chooseOrders } from '../src/core/ai';
import { living, plainDamage, resolveRound, startBattle, unitOf, type BattleSetup } from '../src/core/battle';
import { makeHero } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import type { RuleDef } from '../src/data/kings';
import { MOBS, escortOf } from '../src/data/mobs';
import { SKILLS } from '../src/data/skills';
import type { Trait } from '../src/data/traits';
import type { Bag, Battle, BattleEvent, BossId, ClassId, Command, DenMob, Hero, KingId, MobId, MobSkillId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';

// 전투 테스트가 함께 쓰는 도구

/** 기술을 모두 배운 레벨 */
const ALL = Math.max(...Object.values(SKILLS).map((s) => s.learn));

export const EMPTY: Bag = { meat: 0, wine: 0, ginseng: 0, talisman: 0, acorn: 0 };
export const PARTY: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'];

export type Of<T extends BattleEvent['t']> = Extract<BattleEvent, { t: T }>;

export interface Scene {
  heroes: ClassId[];
  mobs: MobId[];
  level?: number;
  seed?: number;
  boss?: BossId;
  /** 싸우기 전에 사람을 손본다 */
  ready?(h: Hero): void;
  more?: Partial<BattleSetup>;
}

export function stage(s: Scene): Battle {
  const heroes = s.heroes.map((c) => makeHero(c, c, s.level ?? ALL));
  if (s.ready) heroes.forEach(s.ready);
  return startBattle({ rng: makeRng(s.seed ?? 7), floor: 'void1', heroes, mobs: s.mobs, bag: { meat: 2, wine: 2, ginseng: 1, talisman: 1, acorn: 0 }, boss: s.boss ?? null, ...s.more });
}

export const foes = (b: Battle): Unit[] => b.units.filter((u) => u.side === 'enemy');
export const foe = (b: Battle, i = 0): Unit => foes(b)[i]!;
export const hero = (b: Battle, cls: ClassId): Unit => unitOf(b, cls);

/** 동료가 혼자서 고르는 명령 */
export const chooseOrder = (b: Battle, u: Unit): Order => chooseOrders(b, [u])[u.uid]!;

/** 체력을 통째로 바꾼다. 모습을 바꾸는 왕은 문턱도 함께 옮긴다 */
function bulk(u: Unit, hp: number): Unit {
  if (u.mem.brink) u.mem.brink = Math.ceil((u.mem.brink * hp) / u.maxHp);
  return Object.assign(u, { hp, maxHp: hp });
}
/** 맞아도 끄떡없고 가만히 있는 적으로 바꾼다. 치명타와 회피도 없앤다 */
export function calm(b: Battle, hp = 1_000_000): void {
  for (const u of foes(b)) Object.assign(bulk(u, hp), { atk: 0, def: 0, evade: 0, crit: 0, stance: 'normal', plan: { kind: 'idle' }, tell: null });
  for (const u of b.units) if (u.side === 'ally') Object.assign(u, { crit: 0, evade: 0 });
}

export const does = (cmd: Command, stance: StanceId = 'normal'): Order => ({ stance, cmd });
export const REST = does({ kind: 'rest' });
export const hit = (to: Unit, stance: StanceId = 'normal'): Order => does({ kind: 'attack', target: to.uid }, stance);

/** 적힌 사람만 움직이고 나머지는 쉰다 */
export function turn(b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] {
  const all = Object.fromEntries(b.units.filter((u) => u.side === 'ally').map((u) => [u.uid, orders[u.cls!] ?? REST]));
  return resolveRound(b, all);
}

/** 적을 다시 가만히 세운다. 적은 턴마다 자세를 새로 잡기 때문이다 */
export function freeze(b: Battle): void {
  for (const u of foes(b)) Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
}

/** 적을 가만히 세워 두고 한 턴을 보낸다 */
export function still(b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] {
  freeze(b);
  return turn(b, orders);
}

/** 그 기술을 끼우고 쓴다. 숙련은 오르지 않게 묶는다 */
export function cast(u: Unit, skill: SkillId, target?: Unit, lv = 1, stance: StanceId = 'normal'): Order {
  if (!u.slots.includes(skill)) u.slots[0] = skill;
  u.mastery[skill] = { lv, tries: -99 };
  return does({ kind: 'skill', skill, target: target?.uid }, stance);
}

export const all = <T extends BattleEvent['t']>(ev: BattleEvent[], t: T): Of<T>[] => ev.filter((e): e is Of<T> => e.t === t);
export const damage = (ev: BattleEvent[], u: Unit, kind?: Of<'damage'>['kind']): number[] =>
  all(ev, 'damage').flatMap((e) => (e.uid === u.uid && (!kind || e.kind === kind) ? [e.amount] : []));
export const sum = (list: number[]): number => list.reduce((a, c) => a + c, 0);
/** 사건이 처음 나온 자리. 없으면 -1 */
export const at = (ev: BattleEvent[], want: Partial<BattleEvent>): number =>
  ev.findIndex((e) => Object.entries(want).every(([k, v]) => (e as unknown as Record<string, unknown>)[k] === v));
/** 피해의 운(±7%) 안에 드는지 견줄 때 쓰는 비율의 범위 */
export const near = (x: number, want: number, slack = 0.16): boolean => Math.abs(x / want - 1) <= slack;

// ───────── 몹의 성질과 왕의 규칙을 볼 때 ─────────

export const traitIn = <I extends Trait['id']>(mob: DenMob, id: I): Extract<Trait, { id: I }> => {
  const { trait } = MOBS[mob];
  if (trait?.id !== id) throw new Error(`${mob}의 성질이 ${id}가 아니다`);
  return trait as Extract<Trait, { id: I }>;
};
export const rule = <K extends RuleDef['kind']>(id: KingId, kind: K): Extract<RuleDef, { kind: K }> => {
  const r = MOBS[id].rule;
  if (r?.kind !== kind) throw new Error(`${id}의 규칙이 ${kind}가 아니다`);
  return r as Extract<RuleDef, { kind: K }>;
};
/** 맞아도 끄떡없고 아프게 때리지 않는 적. 타고난 성질과 움직임은 그대로다 */
export function tough(b: Battle, hp = 1_000_000): Battle {
  for (const u of foes(b)) Object.assign(bulk(u, hp), { atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
  return b;
}
export const pit = (heroes: ClassId[], mobs: DenMob[]): Battle => tough(stage({ heroes, mobs }));
/** 왕과 맞서는 싸움. 곁의 적은 데려온 그대로다 */
export function court(king: KingId, heroes: ClassId[] = ['warrior', 'mage'], { alone = false, hp = 1_000_000 } = {}): Battle {
  const b = stage({ heroes, mobs: [king, ...(alone ? [] : escortOf(king))], boss: king });
  Object.assign(bulk(foe(b), hp), { atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
  return b;
}
export const plan = (u: Unit): string | undefined => (u.plan && 'skill' in u.plan ? u.plan.skill : u.plan?.kind);
export function until(b: Battle, want: (u: Unit) => boolean, u = foe(b), most = 30): Unit {
  for (let i = 0; !want(u); i++) {
    if (i > most) throw new Error('기다리던 때가 오지 않는다');
    turn(b);
  }
  return u;
}
export const blow = (b: Battle, from: Unit, to: Unit, stance?: StanceId): number => plainDamage(b, from, to, 1000, { kind: 'hit' }, stance);
/** 이 적이 때린 사람 */
export const prey = (ev: BattleEvent[], u: Unit): string[] => [...new Set([...all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target), ...all(ev, 'mobskill').filter((e) => e.uid === u.uid).flatMap((e) => e.targets)])];
export const said = (ev: BattleEvent[]): string => all(ev, 'log').map((e) => e.text).join('\n');
/** 다른 누구보다 먼저 움직이는 사람 */
export const quick = (u: Unit): Unit => Object.assign(u, { spd: 9_999 });
/** 쓰러지지 않는 사람들 */
export const hardy = (b: Battle, hp = 100_000): Battle => {
  for (const u of living(b, 'ally')) Object.assign(u, { hp, maxHp: hp });
  return b;
};
/** 한 대에 쓰러질 만큼만 남긴다 */
export const frail = (u: Unit): Unit => Object.assign(u, { hp: 1 });
/** 이 적이 이 기술을 쓰려 한다 */
export const will = (u: Unit, skill: MobSkillId, target?: string): Unit => Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill, target } });
/** 한 턴 동안 이 사람이나 적에게 벌어진 일 */
export const fell = (ev: BattleEvent[], u: Unit): boolean => all(ev, 'down').some((e) => e.uid === u.uid);
export const forms = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'form').filter((e) => e.uid === u.uid).map((e) => e.form);
export const used = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'mobskill').filter((e) => e.uid === u.uid).map((e) => e.skill);
/** 이 상태가 걸린(on이 false면 풀린) 이들 */
export const marks = (ev: BattleEvent[], s: StatusId, on = true): string[] => all(ev, 'status').filter((e) => e.status === s && e.on === on).map((e) => e.uid);
