import { AFFIX, ARMORS, RARITY, WEAPONS, type AffixId } from '../data/gear';
import { int, next, pick, shuffle, weighted, type Rng } from './rng';
import { derive } from './party';
import type { ClassId, Gear, Hero, Rarity } from './types';

export interface RollOptions {
  /** 사냥터 깊이. 0이 첫 사냥터 */
  depth: number;
  loop: number;
  /** 지금 파티에 있는 직업 */
  classes: ClassId[];
  boss?: boolean;
}

export function rollGear(r: Rng, o: RollOptions): Gear {
  const cls = pick(r, o.classes);
  const slot = next(r) < 0.55 ? 'weapon' : 'armor';
  const rarity = Number(weighted(r, o.boss ? { '2': 70, '3': 30 } : { '0': 48, '1': 34, '2': 15, '3': 3 })) as Rarity;
  const def = RARITY[rarity];
  const tier = Math.min(2, o.depth);
  const scale = (1 + 0.6 * o.depth + 0.9 * o.loop * 3 * 0.6) * def.mult * (0.9 + 0.2 * next(r));
  const caster = cls === 'mage' || cls === 'taoist';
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
  const base = (slot === 'weapon' ? WEAPONS : ARMORS)[cls][tier] as string;
  g.name = chosen.length > 0 ? `${AFFIX[chosen[0]!].prefix} ${base}` : base;
  g.price = Math.round((12 + 14 * o.depth) * (1 + rarity) * (1 + o.loop * 0.5));
  return g;
}

/** 착용했을 때 어떤 능력치가 얼마나 달라지는지 */
export function compareGear(h: Hero, g: Gear): Record<'maxHp' | 'maxMp' | 'atk' | 'def' | 'crit' | 'leech' | 'power', number> {
  const a = derive(h.cls, h.level, h.weapon, h.armor);
  const b = derive(h.cls, h.level, g.slot === 'weapon' ? g : h.weapon, g.slot === 'armor' ? g : h.armor);
  return {
    maxHp: b.maxHp - a.maxHp, maxMp: b.maxMp - a.maxMp, atk: b.atk - a.atk, def: b.def - a.def,
    crit: b.crit - a.crit, leech: b.leech - a.leech, power: b.power - a.power,
  };
}

/** 전체적으로 나아지는지 어림한다. 자동 착용과 권유 표시에 쓴다 */
export function gearGain(h: Hero, g: Gear): number {
  const d = compareGear(h, g);
  return d.maxHp * 0.12 + d.maxMp * (h.cls === 'mage' ? 0.22 : 0.1) + d.atk * 1.1 + d.def * 1.4 + d.crit * 0.7 + d.leech * 1.2 + d.power * 0.8;
}
