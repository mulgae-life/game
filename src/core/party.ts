import { CLASSES, START_LEVEL } from '../data/classes';
import { SKILLS } from '../data/skills';
import type { ClassId, Gear, Hero, SkillId, Unit } from './types';

export interface Derived {
  maxHp: number;
  maxMp: number;
  atk: number;
  def: number;
  spd: number;
  crit: number;
  leech: number;
  power: number;
}

export function derive(cls: ClassId, level: number, weapon: Gear | null, armor: Gear | null): Derived {
  const c = CLASSES[cls];
  const up = level - START_LEVEL;
  const sum = (key: 'atk' | 'def' | 'hp' | 'mp' | 'leech' | 'power' | 'crit'): number => (weapon?.[key] ?? 0) + (armor?.[key] ?? 0);
  return {
    maxHp: Math.round(c.base.hp + c.grow.hp * up + sum('hp')),
    maxMp: Math.round(c.base.mp + c.grow.mp * up + sum('mp')),
    atk: Math.round(c.base.atk + c.grow.atk * up + sum('atk')),
    def: Math.round(c.base.def + c.grow.def * up + sum('def')),
    spd: Math.round(c.base.spd + c.grow.spd * up),
    crit: 6 + sum('crit'),
    leech: sum('leech'),
    power: sum('power'),
  };
}

export const statsOf = (h: Hero): Derived => derive(h.cls, h.level, h.weapon, h.armor);

export function makeHero(cls: ClassId, uid: string, level = START_LEVEL, name = CLASSES[cls].nick): Hero {
  const s = derive(cls, level, null, null);
  return { uid, cls, name, level, exp: 0, hp: s.maxHp, mp: s.maxMp, weapon: null, armor: null, mastery: {} };
}

export const knownSkills = (cls: ClassId, level: number): SkillId[] => CLASSES[cls].skills.filter((id) => SKILLS[id].learn <= level);

export function heroUnit(h: Hero, lane: number): Unit {
  const s = statsOf(h);
  return {
    uid: h.uid, side: 'ally', name: h.name, cls: h.cls, form: 0, level: h.level, exp: h.exp,
    hp: h.hp, maxHp: s.maxHp, mp: h.mp, maxMp: s.maxMp, atk: s.atk, def: s.def, spd: s.spd,
    crit: s.crit, leech: s.leech, power: s.power, evade: h.cls === 'rogue' ? 0.12 : 0.03,
    row: CLASSES[h.cls].row, lane, stance: 'normal', status: {}, cooldown: {}, mastery: structuredClone(h.mastery),
    counters: 0, plan: null, charging: null, gone: false,
  };
}

/** 전투가 끝난 뒤 전투 상태를 인물에게 되돌려 적는다 */
export function writeBack(h: Hero, u: Unit): void {
  h.level = u.level;
  h.exp = u.exp;
  h.mastery = u.mastery;
  h.hp = Math.max(0, Math.min(u.maxHp, u.hp));
  h.mp = Math.min(u.maxMp, u.mp);
}

export function equip(h: Hero, g: Gear): Gear | null {
  if (g.cls !== h.cls) throw new Error(`${CLASSES[h.cls].name}은(는) 이 장비를 쓸 수 없습니다`);
  const before = statsOf(h);
  const old = h[g.slot];
  h[g.slot] = g;
  const after = statsOf(h);
  // 최대치가 바뀐 만큼 현재치도 옮긴다. 줄어들 때 쓰러지지는 않게 한다
  h.hp = h.hp <= 0 ? 0 : Math.max(1, Math.min(after.maxHp, h.hp + Math.max(0, after.maxHp - before.maxHp)));
  h.mp = Math.min(after.maxMp, h.mp + Math.max(0, after.maxMp - before.maxMp));
  return old;
}
