import type { ClassId, MobSkillId, SkillId, StanceId } from '../core/types';

/**
 * 기술 이름은 고사성어, 불교·무협의 일반 용어, 평범한 낱말로만 짓는다.
 * 공개 페이지에 올리므로 특정 게임에만 있는 고유 이름은 쓰지 않는다.
 */
export interface SkillDef {
  id: SkillId;
  cls: ClassId;
  name: string;
  /** 배우는 레벨 */
  learn: number;
  target: 'enemy' | 'ally' | 'self' | 'allies';
  /** near는 앞줄이 살아 있는 동안 뒷줄에 닿지 않는다 */
  reach: 'near' | 'any';
  mp: number;
  /** 마력을 모두 쓰는 기술. 이때 mp는 필요한 최소치다 */
  allMp?: boolean;
  /** 현재 체력에서 깎는 비율 */
  hpCost?: number;
  /** 다시 쓸 때까지 기다리는 턴 */
  wait: number;
  icon: string;
  fx: string;
  desc: string;
}

const S = (d: SkillDef): SkillDef => d;

export const SKILLS: Record<SkillId, SkillDef> = {
  taegeuk: S({ id: 'taegeuk', cls: 'warrior', name: '건곤일척', learn: 5, target: 'enemy', reach: 'near', mp: 6, hpCost: 0.66, wait: 2, icon: 'sk_taegeuk', fx: 'taegeuk', desc: '체력 66%를 써서 지금 체력만큼 때린다' }),
  double: S({ id: 'double', cls: 'warrior', name: '이중공격', learn: 5, target: 'self', reach: 'any', mp: 8, wait: 5, icon: 'sk_double', fx: 'mpup', desc: '4턴 동안 기본 공격을 두 번 한다' }),
  pierce: S({ id: 'pierce', cls: 'warrior', name: '어검술', learn: 7, target: 'enemy', reach: 'near', mp: 8, hpCost: 0.5, wait: 4, icon: 'sk_pierce', fx: 'bigslash', desc: '체력 50%를 써서 앞뒤로 선 적을 함께 꿰뚫는다' }),
  last: S({ id: 'last', cls: 'warrior', name: '동귀어진', learn: 9, target: 'enemy', reach: 'near', mp: 12, hpCost: 1, wait: 6, icon: 'sk_last', fx: 'lastblow', desc: '체력 10을 남기고 모두 걸어 두 배로 때린다' }),

  backstab: S({ id: 'backstab', cls: 'rogue', name: '월영보', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 1, icon: 'sk_backstab', fx: 'slash', desc: '뒷줄까지 넘어가 등 뒤에서 두 배로 벤다' }),
  hide: S({ id: 'hide', cls: 'rogue', name: '투명', learn: 5, target: 'self', reach: 'any', mp: 12, wait: 4, icon: 'sk_hide', fx: 'smoke', desc: '3턴 동안 적이 따로 노리지 못한다. 다음 기본 공격이나 월영보가 세 배가 된다' }),
  dance: S({ id: 'dance', cls: 'rogue', name: '회심검무', learn: 7, target: 'enemy', reach: 'near', mp: 20, allMp: true, hpCost: 0.5, wait: 4, icon: 'sk_dance', fx: 'dance', desc: '체력 50%와 마력 전부를 써서 둘을 합친 만큼 벤다' }),
  drain: S({ id: 'drain', cls: 'rogue', name: '흡기공', learn: 9, target: 'enemy', reach: 'any', mp: 14, wait: 4, icon: 'sk_drain', fx: 'drain', desc: '체력 40% 이하인 적을 빨아들여 내 체력을 두 배까지 불린다' }),

  fire: S({ id: 'fire', cls: 'mage', name: '화염부', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 0, icon: 'sk_fire', fx: 'firebolt', desc: '어느 줄이든 적 하나를 태운다' }),
  shock: S({ id: 'shock', cls: 'mage', name: '마비', learn: 5, target: 'enemy', reach: 'any', mp: 12, wait: 3, icon: 'sk_shock', fx: 'shock', desc: '적 하나를 다음 턴까지 묶는다. 기를 모으던 적은 놓친다' }),
  mana: S({ id: 'mana', cls: 'mage', name: '운기', learn: 7, target: 'self', reach: 'any', mp: 0, hpCost: 0.4, wait: 4, icon: 'sk_mana', fx: 'mpup', desc: '체력 40%를 써서 마력을 가득 채운다' }),
  hell: S({ id: 'hell', cls: 'mage', name: '지옥업화', learn: 9, target: 'enemy', reach: 'any', mp: 40, allMp: true, wait: 3, icon: 'sk_hell', fx: 'hellfire', desc: '마력을 모두 태워 그 1.5배로 때린다' }),

  heal: S({ id: 'heal', cls: 'taoist', name: '기원', learn: 5, target: 'ally', reach: 'any', mp: 15, wait: 0, icon: 'sk_heal', fx: 'heal', desc: '동료 하나의 체력을 크게 채운다' }),
  curse: S({ id: 'curse', cls: 'taoist', name: '쇠약부', learn: 5, target: 'enemy', reach: 'any', mp: 12, wait: 0, icon: 'sk_curse', fx: 'curse', desc: '5턴 동안 적 하나가 받는 피해를 30% 늘린다' }),
  healall: S({ id: 'healall', cls: 'taoist', name: '대기원', learn: 7, target: 'allies', reach: 'any', mp: 36, wait: 2, icon: 'sk_healall', fx: 'heal', desc: '모두의 체력을 채운다' }),
  vajra: S({ id: 'vajra', cls: 'taoist', name: '금강불괴', learn: 9, target: 'allies', reach: 'any', mp: 26, wait: 5, icon: 'sk_vajra', fx: 'vajra', desc: '이번 턴 동안 모두가 다치지 않는다. 가장 먼저 걸린다' }),
};

export const MASTERY_NAMES = ['', '', '숙련', '통달', '극의'] as const;

export interface MobSkillDef {
  name: string;
  fx: string;
  reach: 'near' | 'any' | 'front' | 'all';
  power: number;
}

export const MOB_SKILLS: Record<MobSkillId, MobSkillDef> = {
  kick: { name: '뒷발차기', fx: 'slash', reach: 'near', power: 1.5 },
  leech: { name: '피 빨기', fx: 'bite', reach: 'any', power: 1.1 },
  venom: { name: '독니', fx: 'bite', reach: 'near', power: 0.9 },
  wisp: { name: '여우불', fx: 'foxfire', reach: 'any', power: 1.15 },
  scratch: { name: '할퀴기', fx: 'claw', reach: 'near', power: 1.35 },
  charm: { name: '홀리기', fx: 'curse', reach: 'any', power: 0 },
  liver: { name: '간 빼먹기', fx: 'drain', reach: 'any', power: 1.5 },
  sweep: { name: '아홉 꼬리', fx: 'slash', reach: 'front', power: 1.05 },
  foxstorm: { name: '여우불 난무', fx: 'foxstorm', reach: 'all', power: 2.5 },
  callfox: { name: '부르는 소리', fx: 'poof', reach: 'any', power: 0 },
};

export interface StanceDef {
  id: StanceId;
  name: string;
  icon: string;
  /** 주는 피해 배율 */
  deal: number;
  /** 받는 피해 배율 */
  take: number;
  /** 행동 순서 보정 */
  order: number;
  desc: string;
}

export const STANCES: Record<StanceId, StanceDef> = {
  normal: { id: 'normal', name: '보통', icon: 'st_normal', deal: 1, take: 1, order: 0, desc: '치우치지 않는다' },
  assault: { id: 'assault', name: '맹공', icon: 'st_assault', deal: 1.25, take: 1.25, order: 0, desc: '더 세게 때리고 더 아프게 맞는다' },
  guard: { id: 'guard', name: '수비', icon: 'st_guard', deal: 0.75, take: 0.5, order: -1000, desc: '덜 맞는 대신 늦게 움직인다' },
  first: { id: 'first', name: '선공', icon: 'st_first', deal: 0.9, take: 1.15, order: 1000, desc: '먼저 움직이고 빈틈을 보인다' },
  counter: { id: 'counter', name: '반격', icon: 'st_counter', deal: 1, take: 0.85, order: -2000, desc: '기다렸다가 맞는 순간 되받아친다' },
};

export const STANCE_IDS: StanceId[] = ['normal', 'assault', 'guard', 'first', 'counter'];
