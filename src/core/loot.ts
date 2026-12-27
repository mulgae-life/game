import { AFFIX, ARMORS, DAYS, RARITY, WEAPONS, type AffixId, type GearStat } from '../data/gear';
import { CLASSES } from '../data/classes';
import { REGION_IDS } from '../data/floors';
import { int, next, shuffle, weighted, type Rng } from './rng';
import { derive } from './party';
import type { ClassId, Gear, Hero, Rarity } from './types';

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

export function rollGear(r: Rng, o: RollOptions): Gear {
  const table = Object.fromEntries(o.classes.flatMap((c) => (['weapon', 'armor'] as const).map((s) => [`${c}:${s}`, SHARE[s] * (o.need?.(c, s) ?? 1)])));
  const [cls, slot] = weighted(r, table).split(':') as [ClassId, GearSlot];
  const rarity = Number(weighted<string>(r, GRADES[o.from ?? 'pack'])) as Rarity;
  const def = RARITY[rarity];
  const step = gearStep(o.tier, o.loop);
  const scale = (1 + 0.6 * step) * def.mult * (0.9 + 0.2 * next(r));
  const { caster } = CLASSES[cls];
  const g: Gear = {
    id: int(r, 1, 0x7fffffff), slot, cls, rarity, name: '',
    atk: 0, def: 0, hp: 0, mp: 0, leech: 0, power: 0, crit: 0, price: 0,
  };
  if (slot === 'weapon') {
    g.atk = Math.round((caster ? 4 : 7) * scale);
    if (caster) g.mp = Math.round(16 * scale);
  } else {
    g.def = Math.max(1, Math.round((caster ? 2 : 3) * scale));
    g.hp = Math.round((caster ? 18 : 30) * scale);
  }
  const pool: AffixId[] = ['atk', 'hp', 'mp', 'power', 'crit', ...(caster ? [] : (['leech'] as const))];
  const chosen = shuffle(r, pool).slice(0, def.affixes);
  for (const a of chosen) {
    if (a === 'atk') g.atk += Math.round(4 * scale);
    if (a === 'hp') g.hp += Math.round(28 * scale);
    if (a === 'mp') g.mp += Math.round(20 * scale);
    if (a === 'power') g.power += int(r, 6, 10) + rarity * 2;
    if (a === 'crit') g.crit += int(r, 4, 7) + rarity;
    if (a === 'leech') g.leech += int(r, 3, 5) + rarity;
  }
  const base = (slot === 'weapon' ? WEAPONS : ARMORS)[cls][Math.floor(o.tier)];
  if (!base) throw new Error(`장비 이름이 없는 사냥터입니다: ${o.tier}`);
  const day = DAYS[o.loop] ?? `${o.loop + 1}일째의`;
  g.name = [day, chosen.length > 0 && AFFIX[chosen[0]!].prefix, base].filter(Boolean).join(' ');
  g.price = priceOf(step, rarity);
  return g;
}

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
