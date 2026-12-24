import { CLASSES, LOADOUTS, SLOTS, START_LEVEL } from '../data/classes';
import { FORGE_STEP } from '../data/gear';
import { SKILLS } from '../data/skills';
import type { ArtId, ClassId, Gear, Growth, Hero, SkillId, SlotId, Unit } from './types';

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

/** 직업, 레벨, 장비, 벼린 단계로 능력치를 셈한다 */
export function derive(g: Growth, level: number): Derived {
  const c = CLASSES[g.cls];
  const up = level - START_LEVEL;
  const sum = (key: 'atk' | 'def' | 'hp' | 'mp' | 'leech' | 'power' | 'crit'): number => (g.weapon?.[key] ?? 0) + (g.armor?.[key] ?? 0);
  const edge = (slot: SlotId): number => 1 + FORGE_STEP * g.forge[slot];
  return {
    maxHp: Math.round((c.base.hp + c.grow.hp * up + sum('hp')) * edge('armor')),
    maxMp: Math.round((c.base.mp + c.grow.mp * up + sum('mp')) * edge('weapon')),
    atk: Math.round((c.base.atk + c.grow.atk * up + sum('atk')) * edge('weapon')),
    def: Math.round((c.base.def + c.grow.def * up + sum('def')) * edge('armor')),
    spd: Math.round(c.base.spd + c.grow.spd * up),
    crit: 6 + sum('crit'),
    leech: sum('leech'),
    power: sum('power') + (g.charm === 'foxbead' ? 15 : 0),
  };
}

export const statsOf = (h: Hero): Derived => derive(h, h.level);

export const knownSkills = (cls: ClassId, level: number): SkillId[] => CLASSES[cls].skills.filter((id) => SKILLS[id].learn <= level);

/** 이 레벨에 권하는 기술 */
export function suggest(cls: ClassId, level: number): SkillId[] {
  const best = LOADOUTS[cls].filter(([lv]) => lv <= level).pop();
  return best ? [...best[1]] : knownSkills(cls, level).slice(0, SLOTS);
}

/** 승급하며 몸에 밴 재주 */
export const artsOf = (h: Pick<Hero, 'cls' | 'rank'>): ArtId[] => CLASSES[h.cls].ranks.slice(0, h.rank).map((r) => r.art);

/** 승급에 따라 달라지는 직업 이름 */
export const titleOf = (h: Pick<Hero, 'cls' | 'rank'>): string => (h.rank === 0 ? CLASSES[h.cls].name : CLASSES[h.cls].ranks[h.rank - 1]!.name);

export function makeHero(cls: ClassId, uid: string, level = START_LEVEL, name = CLASSES[cls].nick): Hero {
  const h: Hero = {
    uid, cls, name, level, exp: 0, hp: 0, mp: 0, weapon: null, armor: null, charm: null, forge: { weapon: 0, armor: 0 }, rank: 0,
    slots: suggest(cls, level), picked: false, mastery: {},
  };
  const s = statsOf(h);
  h.hp = s.maxHp;
  h.mp = s.maxMp;
  return h;
}

export function heroUnit(h: Hero, lane: number): Unit {
  const s = statsOf(h);
  const arts = artsOf(h);
  return {
    uid: h.uid, side: 'ally', name: h.name, cls: h.cls, form: 0, look: null, level: h.level, exp: h.exp,
    hp: h.hp, maxHp: s.maxHp, mp: h.mp, maxMp: s.maxMp, atk: s.atk, def: s.def, spd: s.spd,
    crit: s.crit, leech: s.leech, power: s.power, evade: (h.cls === 'rogue' ? 0.12 : 0.03) + (arts.includes('quickfoot') ? 0.08 : 0),
    row: CLASSES[h.cls].row, lane, stance: 'normal', status: {}, sting: {}, slots: [...h.slots], cooldown: {}, mastery: structuredClone(h.mastery),
    arts, charm: h.charm, spent: [], counters: 0, plan: null, tell: null, charging: null, mem: {}, gone: false,
  };
}

/** 전투가 끝난 뒤 전투 상태를 인물에게 되돌려 적는다 */
export function writeBack(h: Hero, u: Unit): void {
  h.level = u.level;
  h.exp = u.exp;
  h.mastery = u.mastery;
  h.slots = [...u.slots];
  h.hp = Math.max(0, Math.min(u.maxHp, u.hp));
  h.mp = Math.min(u.maxMp, u.mp);
}

/** 최대치가 바뀐 만큼 현재치도 옮긴다. 줄어들 때 쓰러지지는 않게 한다 */
export function keepShare(h: Hero, change: () => void): void {
  const before = statsOf(h);
  change();
  const after = statsOf(h);
  h.hp = h.hp <= 0 ? 0 : Math.max(1, Math.min(after.maxHp, h.hp + Math.max(0, after.maxHp - before.maxHp)));
  h.mp = Math.min(after.maxMp, h.mp + Math.max(0, after.maxMp - before.maxMp));
}

export function equip(h: Hero, g: Gear): Gear | null {
  if (g.cls !== h.cls) throw new Error(`${CLASSES[h.cls].name}은(는) 이 장비를 쓸 수 없습니다`);
  const old = h[g.slot];
  keepShare(h, () => (h[g.slot] = g));
  return old;
}

/** 전투에 들고 갈 기술을 끼운다. 이미 낀 기술이면 두 자리를 맞바꾼다 */
export function slotSkill(h: Hero, at: number, id: SkillId): void {
  if (SKILLS[id].cls !== h.cls || SKILLS[id].learn > h.level) throw new Error(`배우지 않은 기술입니다: ${id}`);
  if (at < 0 || at >= SLOTS) throw new Error(`없는 자리입니다: ${at}`);
  const now = h.slots.indexOf(id);
  if (now === -1) {
    if (at >= h.slots.length) h.slots.push(id);
    else h.slots[at] = id;
    return;
  }
  const to = Math.min(at, h.slots.length - 1);
  [h.slots[now], h.slots[to]] = [h.slots[to]!, id];
}
