import type { Rng } from './rng';

export type ClassId = 'warrior' | 'rogue' | 'mage' | 'taoist';
export type MobId = 'squirrel' | 'rabbit' | 'rat' | 'bat' | 'snake' | 'fox' | 'firefox' | 'gumiho';
export type FloorId = 'meadow' | 'ratden' | 'foxden';

export type SkillId =
  | 'double' | 'taegeuk' | 'pierce' | 'last'
  | 'backstab' | 'hide' | 'dance' | 'drain'
  | 'fire' | 'shock' | 'mana' | 'hell'
  | 'heal' | 'healall' | 'curse' | 'vajra';

export type MobSkillId = 'kick' | 'leech' | 'venom' | 'wisp' | 'scratch' | 'charm' | 'liver' | 'sweep' | 'foxstorm' | 'callfox';

export type StanceId = 'normal' | 'assault' | 'guard' | 'first' | 'counter';
export type StatusId = 'double' | 'hide' | 'curse' | 'stun' | 'poison' | 'vajra' | 'charm' | 'steady';
export type ItemId = 'meat' | 'wine';

export type Dir = 'up' | 'down' | 'left' | 'right';
export interface Pt {
  x: number;
  y: number;
}

export type Rarity = 0 | 1 | 2 | 3;

export interface Gear {
  id: number;
  slot: 'weapon' | 'armor';
  cls: ClassId;
  rarity: Rarity;
  name: string;
  atk: number;
  def: number;
  hp: number;
  mp: number;
  /** 준 피해의 몇 %를 체력으로 되돌리는지 */
  leech: number;
  /** 기술 위력 증가 % */
  power: number;
  /** 치명타 확률 증가 % */
  crit: number;
  price: number;
}

export interface Mastery {
  lv: number;
  /** 마지막으로 오른 뒤 쓴 횟수. 쌓일수록 오를 확률이 커진다 */
  tries: number;
}

export interface Hero {
  uid: string;
  cls: ClassId;
  name: string;
  level: number;
  exp: number;
  hp: number;
  mp: number;
  weapon: Gear | null;
  armor: Gear | null;
  mastery: Partial<Record<SkillId, Mastery>>;
}

export interface Bag {
  meat: number;
  wine: number;
  acorn: number;
}

export type FoePlan =
  | { kind: 'attack' }
  | { kind: 'skill'; skill: MobSkillId }
  | { kind: 'charge'; skill: MobSkillId }
  | { kind: 'flee' };

export interface Unit {
  uid: string;
  side: 'ally' | 'enemy';
  name: string;
  cls?: ClassId;
  mob?: MobId;
  form: number;
  level: number;
  exp: number;
  hp: number;
  maxHp: number;
  mp: number;
  maxMp: number;
  atk: number;
  def: number;
  spd: number;
  crit: number;
  leech: number;
  power: number;
  evade: number;
  /** 0 앞줄, 1 뒷줄 */
  row: 0 | 1;
  lane: number;
  stance: StanceId;
  /** 상태별 남은 턴 */
  status: Partial<Record<StatusId, number>>;
  cooldown: Partial<Record<SkillId, number>>;
  mastery: Partial<Record<SkillId, Mastery>>;
  counters: number;
  plan: FoePlan | null;
  /** 기를 모으는 중인 기술 */
  charging: MobSkillId | null;
  gone: boolean;
}

export type Command =
  | { kind: 'attack'; target: string }
  | { kind: 'skill'; skill: SkillId; target?: string }
  | { kind: 'item'; item: ItemId; target: string }
  | { kind: 'rest' }
  | { kind: 'flee' };

export interface Order {
  stance: StanceId;
  cmd: Command;
}

export type BattleResult = 'win' | 'lose' | 'flee';

export interface Battle {
  rng: Rng;
  floor: FloorId;
  /** 몇 바퀴째인지. 0이 첫 바퀴 */
  loop: number;
  boss: boolean;
  ambush: boolean;
  round: number;
  units: Unit[];
  bag: Bag;
  over: BattleResult | null;
  nextUid: number;
  coins: number;
  slain: MobId[];
  gearById: Record<string, { weapon: Gear | null; armor: Gear | null }>;
}

export type Tone = 'plain' | 'good' | 'bad' | 'gold' | 'chat';

export type BattleEvent =
  | { t: 'act'; uid: string }
  | { t: 'melee'; uid: string; target: string; counter?: boolean; behind?: boolean }
  | { t: 'skill'; uid: string; skill: SkillId; targets: string[]; lv: number }
  | { t: 'mobskill'; uid: string; skill: MobSkillId; targets: string[] }
  | { t: 'damage'; uid: string; amount: number; hp: number; crit?: boolean; kind: 'hit' | 'skill' | 'poison' | 'cost' }
  | { t: 'heal'; uid: string; amount: number; hp: number }
  | { t: 'mp'; uid: string; mp: number; gain: number }
  | { t: 'block'; uid: string }
  | { t: 'miss'; uid: string }
  | { t: 'status'; uid: string; status: StatusId; on: boolean }
  | { t: 'down'; uid: string }
  | { t: 'leave'; uid: string }
  | { t: 'mastery'; uid: string; skill: SkillId; lv: number }
  | { t: 'level'; uid: string; level: number; hp: number; maxHp: number; mp: number; maxMp: number }
  | { t: 'exp'; uid: string; exp: number }
  | { t: 'learn'; uid: string; skill: SkillId }
  | { t: 'charge'; uid: string; skill: MobSkillId }
  | { t: 'form'; uid: string; form: number }
  | { t: 'join'; unit: Unit }
  | { t: 'item'; uid: string; item: ItemId; target: string }
  | { t: 'say'; uid: string; text: string }
  | { t: 'log'; text: string; tone: Tone }
  | { t: 'over'; result: BattleResult };
