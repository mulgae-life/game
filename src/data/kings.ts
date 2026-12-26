import type { MobId, MobSkillId, StanceId } from '../core/types';

// 곁 사냥터의 왕이 따르는 규칙과 그 수치. 규칙은 core/battle/kings가 이 값을 읽어 움직인다

/** 기술마다 쓰는 확률. 남은 몫은 기본 공격이다 */
export type Moves = Partial<Record<MobSkillId, number>>;

interface Rule {
  /** 싸움이 시작될 때 곁에 서는 것 */
  escort?: MobId[];
  /** 여느 턴에 쓰는 기술 */
  moves: Moves;
}

/** 몇 턴마다 부하를 부른다. 부를 수 있는 만큼 부르고 나면 더 부르지 못한다 */
export interface Brood extends Rule {
  kind: 'brood';
  every: number;
  call: MobSkillId;
  /** 부르기 전에 머리 위에 띄우는 말 */
  hint: string;
  young: MobId[];
  /** 부하가 이만큼 서 있으면 부르지 않는다 */
  most: number;
  /** 부르는 수 */
  calls: number;
  /** 모두 부른 뒤에 적는 말. 이름 뒤에 이어진다 */
  spent: string;
}

/** 한 사람을 산 채로 삼킨다. 배를 세게 맞으면 뱉는다 */
export interface Swallow extends Rule {
  kind: 'swallow';
  every: number;
  gulp: MobSkillId;
  /** 배가 부른 동안 쓰는 기술 */
  full: MobSkillId;
  /** 이만큼 맞으면 뱉는다. 최대 체력에 견준 몫 */
  spill: number;
  /** 삼켜진 사람이 턴마다 잃는 체력의 몫 */
  digest: number;
  /** 뱉을 때까지의 턴 */
  turns: number;
}

/** 껍데기가 여러 겹이다. 다 깨지면 맨몸으로 버티다가 다시 두른다 */
export interface Plates extends Rule {
  kind: 'plates';
  /** 두를 때마다 막아 주는 수. 뒤로 갈수록 얇다 */
  hits: number[];
  /** 맨몸으로 있는 턴 */
  bare: number;
  /** 맨몸일 때 쓰는 기술 */
  naked: Moves;
  rebuild: MobSkillId;
  hint: string;
}

/** 날아올라 가까운 공격을 피하다가 한 사람에게 내리꽂는다 */
export interface Sky extends Rule {
  kind: 'sky';
  every: number;
  soar: MobSkillId;
  plunge: MobSkillId;
  hint: string;
  /** 떠 있는 동안 이만큼 맞으면 떨어진다. 최대 체력에 견준 몫 */
  crash: number;
}

/** 둔갑한 모습 하나 */
export interface Guise {
  name: string;
  /** 늘 잡는 자세 */
  stance: StanceId;
  skill: MobSkillId;
  /** 기본 공격을 피할 확률 */
  evade?: number;
  /** 껍데기처럼 막아 주는 수 */
  shell?: number;
}

/** 몇 턴마다 다른 것으로 둔갑한다. 다 돌면 제 모습으로 돌아와 비틀거린다 */
export interface Suitors extends Rule {
  kind: 'suitors';
  disguise: MobSkillId;
  /** 한 모습으로 있는 턴 */
  turns: number;
  guises: Guise[];
}

export type RuleDef = Brood | Swallow | Plates | Sky | Suitors;
