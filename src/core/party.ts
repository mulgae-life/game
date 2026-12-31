import { ARTS, BUILDS, CLASSES, RISE, SLOTS, SPIRITS, SPIRIT_IDS, START_LEVEL, type ArtDef, type WayDef } from '../data/classes';
import { habitsIn } from '../data/craft';
import { FORGE_STEP, drivesOf } from '../data/gear';
import { LINKS, type LinkDef } from '../data/links';
import { SKILLS } from '../data/skills';
import type { ArtId, CharmId, ClassId, Dress, Gear, Growth, Hero, Rank, SkillId, SlotId, SpiritId, StatusId, Unit } from './types';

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

/** 결말 뒤에 한 번 더 승급했는지. 저장본의 모양을 바꾸지 않으려고, 그때 배운 기술의 숙련이 있는 것으로 안다 */
export const risen = ({ cls, mastery }: { cls?: ClassId; mastery: Unit['mastery'] }): boolean => cls !== undefined && mastery[CLASSES[cls].rise.skill] !== undefined;

/** 직업, 레벨, 장비, 벼린 단계로 능력치를 셈한다 */
export function derive(g: Growth, level: number): Derived {
  const c = CLASSES[g.cls];
  const up = level - START_LEVEL;
  const sum = (key: 'atk' | 'def' | 'hp' | 'mp' | 'leech' | 'power' | 'crit'): number => (g.weapon?.[key] ?? 0) + (g.armor?.[key] ?? 0);
  const edge = (slot: SlotId): number => 1 + FORGE_STEP * g.forge[slot];
  const lift = risen(g) ? 1 + RISE.by : 1;
  return {
    maxHp: Math.round((c.base.hp + c.grow.hp * up + sum('hp')) * edge('armor') * lift),
    maxMp: Math.round((c.base.mp + c.grow.mp * up + sum('mp')) * edge('weapon') * lift),
    atk: Math.round((c.base.atk + c.grow.atk * up + sum('atk')) * edge('weapon') * lift),
    def: Math.round((c.base.def + c.grow.def * up + sum('def')) * edge('armor')),
    spd: Math.round(c.base.spd + c.grow.spd * up),
    crit: 6 + sum('crit'),
    leech: sum('leech'),
    power: sum('power') + drivesOf([g.charm]) * 100,
  };
}

export const statsOf = (h: Hero): Derived => derive(h, h.level);

/** 레벨이 차서 배운 기술 */
export const knownSkills = (cls: ClassId, level: number): SkillId[] => CLASSES[cls].skills.filter((id) => SKILLS[id].learn <= level);
/** 이 사람이 배운 기술을 모두 */
export const skillsOf = (h: Pick<Hero, 'cls' | 'level' | 'mastery'>): SkillId[] => [...knownSkills(h.cls, h.level), ...(risen(h) ? [CLASSES[h.cls].rise.skill] : [])];
/** 전투에 들고 갈 수 있는 기술 수 */
export const slotsOf = (h: Pick<Hero, 'cls' | 'mastery'>): number => SLOTS + (risen(h) ? RISE.slots : 0);

/** 고른 갈래와 짜임이 적힌 깃발들. 첫째를 고르면 적지 않으므로, 깃발이 없는 옛 저장본은 첫째로 읽는다 */
export type Flags = readonly string[];
export type Step = 0 | 1;
export type Way = 0 | 1;
export const wayFlag = (cls: ClassId, step: Step): string => `way:${cls}:${step}`;
export const wayOf = (cls: ClassId, step: Step, flags: Flags): Way => (flags.includes(wayFlag(cls, step)) ? 1 : 0);

export const buildFlag = (cls: ClassId, i: number): string => `build:${cls}:${i}`;
export const buildOf = (cls: ClassId, flags: Flags): number => Math.max(0, BUILDS[cls].findIndex((_, i) => flags.includes(buildFlag(cls, i))));
/** 그 짜임대로 이 레벨에 끼우는 기술 */
export const planOf = (cls: ClassId, level: number, i: number): SkillId[] => BUILDS[cls][i]!.order.filter((id) => SKILLS[id].learn <= level).slice(0, SLOTS);
/** 그 짜임이 제대로 서려면 더 배워야 하는 기술. 먼저 배우는 것부터 */
export const awaited = (cls: ClassId, level: number, i: number): SkillId[] => BUILDS[cls][i]!.order.slice(0, SLOTS).filter((id) => SKILLS[id].learn > level).sort((a, b) => SKILLS[a].learn - SKILLS[b].learn);
/** 그 짜임대로 이 사람이 끼울 기술. 결말 뒤에 승급하며 늘어난 자리에는 그때 배운 기술을 끼운다 */
export const outfit = (h: Pick<Hero, 'cls' | 'level' | 'mastery'>, i: number): SkillId[] => [...planOf(h.cls, h.level, i), ...(risen(h) ? [CLASSES[h.cls].rise.skill] : [])];
/** 지금 끼운 기술이 몇째 짜임인지. 손수 고른 것이면 -1. 자리보다 많이 배워야 짜임끼리 달라지므로 그때만 묻는다 */
export const wornBuild = (h: Hero): number => BUILDS[h.cls].findIndex((_, i) => outfit(h, i).every((id) => h.slots.includes(id)));
/** 이 레벨에 권하는 기술 */
export const suggest = (cls: ClassId, level: number, flags: Flags = []): SkillId[] => planOf(cls, level, buildOf(cls, flags));

/** 지금까지 승급하며 고른 갈래 */
const waysOf = (h: Pick<Hero, 'cls' | 'rank'>, flags: Flags): WayDef[] => CLASSES[h.cls].ranks.slice(0, h.rank).map((pair, i) => pair[wayOf(h.cls, i as Step, flags)]);

/** 승급하며 몸에 밴 재주 */
export const artsOf = (h: Pick<Hero, 'cls' | 'rank'>, flags: Flags): ArtId[] => waysOf(h, flags).map((w) => w.art);

/** 승급하며 몸에 밴 재주만. 띠의 신에게서 받은 기운은 뺀다 */
const rankArts = ({ arts }: Pick<Unit, 'arts'>): ArtId[] => arts.filter((id) => !(id in SPIRITS));
/** 싸우는 사람이 몇 번 승급했는지 */
export const rankOf = (u: Pick<Unit, 'arts'>): Rank => rankArts(u).length as Rank;
/** 입은 옷. 결말 뒤에 한 번 더 승급하면 새 옷으로 갈아입는다 */
export const dressOf = (h: Pick<Hero, 'cls' | 'rank' | 'mastery'>): Dress => (risen(h) ? 3 : h.rank);
/** 싸우는 사람이 입은 옷 */
export const dressIn = (u: Pick<Unit, 'cls' | 'arts' | 'mastery'>): Dress => (risen(u) ? 3 : rankOf(u));
/** 마지막으로 승급하며 얻은 재주 */
export const lastArt = (u: Pick<Unit, 'arts'>): ArtId | undefined => rankArts(u).at(-1);

/** 이 기운을 받았다는 깃발 */
export const spiritFlag = (id: SpiritId): string => `spirit:${id}`;
/** 띠의 신에게서 받아 이 직업의 몸에 깃든 기운 */
export const spiritsOf = (cls: ClassId, flags: Flags): SpiritId[] => SPIRIT_IDS.filter((id) => SPIRITS[id].cls === cls && flags.includes(spiritFlag(id)));
/** 이 기운을 듣겠다고 골랐다는 깃발 */
export const heedFlag = (id: SpiritId): string => `heed:${id}`;
/** 받은 기운 가운데 지금 듣는 하나. 고르지 않았으면 먼저 받은 것이다 */
export function heededOf(cls: ClassId, flags: Flags): SpiritId | undefined {
  const own = spiritsOf(cls, flags);
  return own.find((id) => flags.includes(heedFlag(id))) ?? own[0];
}

type Worn = Pick<Hero, 'cls' | 'rank' | 'slots'>;
/** 이 사람이 적에게 그 상태를 걸 수 있게 하는 재주가 있는지. 재주가 듣는 기술도 끼워야 한다 */
const marksByArt = (h: Worn, s: StatusId, flags: Flags): boolean =>
  artsOf(h, flags).some((a) => {
    const { adds }: ArtDef = ARTS[a];
    return adds?.gives.status === s && h.slots.some((id) => id === adds.to || (adds.to === 'flame' && SKILLS[id].blow?.elem === 'fire'));
  });
/** 이 일행이 지금 짜임으로 터뜨릴 수 있는 연계. 거는 사람과 터뜨리는 사람이 모두 있어야 한다 */
export const linksOf = (party: readonly Worn[], flags: Flags): LinkDef[] =>
  Object.values(LINKS).filter((l) => {
    const [giver, taker] = l.pair.map((cls) => party.find((h) => h.cls === cls));
    return giver && taker && (giver.slots.some((id) => l.from.includes(id)) || marksByArt(giver, l.mark, flags)) && taker.slots.some((id) => l.by.includes(id));
  });

/** 그 재주가 딸린 갈래의 이름. 재주가 없으면 처음 직업의 이름 */
export const nameByArt = (cls: ClassId, art: ArtId | undefined): string => CLASSES[cls].ranks.flat().find((w) => w.art === art)?.name ?? CLASSES[cls].name;

/** 승급에 따라 달라지는 직업 이름 */
export const titleOf = (h: Pick<Hero, 'cls' | 'rank' | 'mastery'>, flags: Flags): string => (risen(h) ? CLASSES[h.cls].rise.name : nameByArt(h.cls, artsOf(h, flags).at(-1)));
/** 싸우는 사람의 직업 이름 */
export const titleIn = (u: Pick<Unit, 'arts' | 'mastery'> & { cls: ClassId }): string => (risen(u) ? CLASSES[u.cls].rise.name : nameByArt(u.cls, lastArt(u)));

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

/** 싸울 때의 모습. 설 자리는 싸움을 여는 쪽이 정한다 */
export function heroUnit(h: Hero, flags: Flags = [], strung: CharmId[] = []): Unit {
  const s = statsOf(h);
  const spirit = heededOf(h.cls, flags);
  const arts = [...artsOf(h, flags), ...(spirit ? [spirit] : [])];
  const habits = habitsIn(h);
  return {
    uid: h.uid, side: 'ally', name: h.name, cls: h.cls, form: 0, look: null, level: h.level, exp: h.exp,
    hp: h.hp, maxHp: s.maxHp, mp: h.mp, maxMp: s.maxMp, atk: s.atk, def: s.def, spd: s.spd,
    crit: s.crit, leech: s.leech, power: s.power + drivesOf(strung) * 100, evade: CLASSES[h.cls].evade + (arts.includes('quickfoot') ? ARTS.quickfoot.by : 0),
    row: CLASSES[h.cls].row, lane: 0, stance: 'normal', status: {}, sting: {}, slots: [...h.slots], cooldown: {}, mastery: structuredClone(h.mastery),
    arts, charm: h.charm, ...(strung.length > 0 && { strung: [...strung] }), ...(Object.keys(habits).length > 0 && { habits }), spent: [], counters: 0, plan: null, tell: null, charging: null, mem: {}, gone: false,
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
  if (!skillsOf(h).includes(id)) throw new Error(`배우지 않은 기술입니다: ${id}`);
  if (at < 0 || at >= slotsOf(h)) throw new Error(`없는 자리입니다: ${at}`);
  const now = h.slots.indexOf(id);
  if (now === -1) {
    if (at >= h.slots.length) h.slots.push(id);
    else h.slots[at] = id;
    return;
  }
  const to = Math.min(at, h.slots.length - 1);
  [h.slots[now], h.slots[to]] = [h.slots[to]!, id];
}
