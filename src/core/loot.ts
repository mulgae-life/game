import { AFFIX, ARMORS, DAYS, RARITY, WEAPONS, type AffixId, type GearStat } from '../data/gear';
import { CRAFT_AFFIXES, CRAFT_TIER, HABITS, craftName, craftNo, habitIn, type Grade } from '../data/craft';
import type { Heirloom } from '../data/tales/def';
import { CLASSES } from '../data/classes';
import { REGIONS, REGION_IDS } from '../data/floors';
import { LOOP_LEVELS } from '../data/mobs';
import { int, next, shuffle, weighted, type Rng } from './rng';
import { derive } from './party';
import type { ClassId, Gear, HabitId, Hero, Rarity } from './types';

/** 어디서 나왔는지에 따라 급이 나오는 몫 */
const GRADES = { pack: { '0': 48, '1': 34, '2': 15, '3': 3 }, boss: { '2': 70, '3': 30 }, tiger: { '3': 1 } };
export type GearSource = keyof typeof GRADES;

export interface RollOptions {
  /** 사냥터의 순서. 0이 첫 사냥터. 곁 사냥터는 큰 사냥터 사이의 값이고, 이름은 앞의 것을 따른다 */
  tier: number;
  loop: number;
  /** 지금 파티에 있는 직업 */
  classes: ClassId[];
  from?: GearSource;
  /** 이 사람의 이 자리에 새 장비가 얼마나 아쉬운지. 클수록 잘 나온다. 적지 않으면 모두 같다 */
  need?: (cls: ClassId, slot: GearSlot) => number;
}

type GearSlot = Gear['slot'];
const SHARE: Record<GearSlot, number> = { weapon: 0.55, armor: 0.45 };

/** 바퀴가 돌면 사냥터를 이어서 더 간 것과 같은 힘을 준다 */
export const gearStep = (tier: number, loop: number): number => tier + REGION_IDS.length * loop;
export const priceOf = (step: number, rarity: Rarity): number => Math.round((12 + 14 * step) * (1 + rarity));
/** 어느 사냥터에서 나온 장비인지 값으로 되짚는다 */
export const stepOf = (g: Pick<Gear, 'price' | 'rarity'>): number => Math.round((g.price / (1 + g.rarity) - 12) / 14);

/** 아무것도 붙지 않은 장비. 무기는 공격, 옷은 방어와 체력이 바탕이다 */
function blank(id: number, cls: ClassId, slot: GearSlot, rarity: Rarity, scale: number): Gear {
  const { caster } = CLASSES[cls];
  const g: Gear = { id, slot, cls, rarity, name: '', atk: 0, def: 0, hp: 0, mp: 0, leech: 0, power: 0, crit: 0, price: 0 };
  if (slot === 'weapon') {
    g.atk = Math.round((caster ? 4 : 7) * scale);
    if (caster) g.mp = Math.round(16 * scale);
  } else {
    g.def = Math.max(1, Math.round((caster ? 2 : 3) * scale));
    g.hp = Math.round((caster ? 18 : 30) * scale);
  }
  return g;
}

/** 붙는 능력 하나를 더한다. pick은 폭 안에서 얼마로 할지 정한다 */
function endow(g: Gear, a: AffixId, scale: number, pick: (lo: number, hi: number) => number): void {
  if (a === 'atk') g.atk += Math.round(4 * scale);
  if (a === 'hp') g.hp += Math.round(28 * scale);
  if (a === 'mp') g.mp += Math.round(20 * scale);
  if (a === 'power') g.power += pick(6, 10) + g.rarity * 2;
  if (a === 'crit') g.crit += pick(4, 7) + g.rarity;
  if (a === 'leech') g.leech += pick(3, 5) + g.rarity;
}

export function rollGear(r: Rng, o: RollOptions): Gear {
  const table = Object.fromEntries(o.classes.flatMap((c) => (['weapon', 'armor'] as const).map((s) => [`${c}:${s}`, SHARE[s] * (o.need?.(c, s) ?? 1)])));
  const [cls, slot] = weighted(r, table).split(':') as [ClassId, GearSlot];
  const rarity = Number(weighted<string>(r, GRADES[o.from ?? 'pack'])) as Rarity;
  const def = RARITY[rarity];
  const step = gearStep(o.tier, o.loop);
  const scale = (1 + 0.6 * step) * def.mult * (0.9 + 0.2 * next(r));
  const { caster } = CLASSES[cls];
  const g = blank(int(r, 1, 0x7fffffff), cls, slot, rarity, scale);
  const pool: AffixId[] = ['atk', 'hp', 'mp', 'power', 'crit', ...(caster ? [] : (['leech'] as const))];
  const chosen = shuffle(r, pool).slice(0, def.affixes);
  for (const a of chosen) endow(g, a, scale, (lo, hi) => int(r, lo, hi));
  const base = (slot === 'weapon' ? WEAPONS : ARMORS)[cls][Math.floor(o.tier)];
  if (!base) throw new Error(`장비 이름이 없는 사냥터입니다: ${o.tier}`);
  const day = DAYS[o.loop] ?? `${o.loop + 1}일째의`;
  g.name = [day, chosen.length > 0 && AFFIX[chosen[0]!].prefix, base].filter(Boolean).join(' ');
  g.price = priceOf(step, rarity);
  return g;
}

/** 이 레벨이면 사냥터를 몇 곳이나 지나온 셈인지 */
export const stepAt = (level: number): number => Math.max(0, ((level - REGIONS.meadow.advise) * REGION_IDS.length) / LOOP_LEVELS);

/** 곁 이야기에서 받는 장비. 받는 때의 레벨에 맞는 신령한 것이고, 폭은 가장 좋은 쪽으로 친다 */
export const heirloom = (d: Heirloom, level: number): Gear => fixed(d, stepAt(level), 1.1);
/** 붙는 능력이 정해진 신령한 장비. wide는 나올 때마다 달라지는 폭에서 고른 값이다 */
function fixed(d: Heirloom, step: number, wide: number): Gear {
  const rarity: Rarity = 3;
  const scale = (1 + 0.6 * step) * RARITY[rarity].mult * wide;
  const g = blank(d.no, d.cls, d.slot, rarity, scale);
  for (const a of d.affixes) endow(g, a, scale, (_, hi) => hi);
  return Object.assign(g, { name: d.name, price: priceOf(step, rarity) });
}
/** 재료를 모아 만든 장비. loop는 만들거나 키운 날이다 */
export function crafted(id: HabitId, cls: ClassId, loop: number, grade: Grade): Gear {
  const { slot } = HABITS[id];
  return fixed({ no: craftNo(id, grade), cls, slot, name: craftName(id, cls), affixes: CRAFT_AFFIXES[cls][slot] }, gearStep(CRAFT_TIER, loop), 1);
}
/** 팔면 다시 얻지 못하는 장비인지 */
export const isHeirloom = (g: Pick<Gear, 'id'>): boolean => g.id < 0 && !habitIn(g);

/** 착용했을 때 어떤 능력치가 얼마나 달라지는지 */
export function compareGear(h: Hero, g: Gear): Record<GearStat, number> {
  const a = derive(h, h.level);
  const b = derive({ ...h, [g.slot]: g }, h.level);
  return {
    hp: b.maxHp - a.maxHp, mp: b.maxMp - a.maxMp, atk: b.atk - a.atk, def: b.def - a.def,
    crit: b.crit - a.crit, leech: b.leech - a.leech, power: b.power - a.power,
  };
}

/** 전체적으로 나아지는지 어림한다. 자동 착용과 권유 표시에 쓴다 */
export function gearGain(h: Hero, g: Gear): number {
  const d = compareGear(h, g);
  return d.hp * 0.12 + d.mp * (h.cls === 'mage' ? 0.22 : 0.1) + d.atk * 1.1 + d.def * 1.4 + d.crit * 0.7 + d.leech * 1.2 + d.power * 0.8;
}
