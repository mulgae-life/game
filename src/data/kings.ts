import type { MobId, MobSkillId, StanceId, StatusId } from '../core/types';

// 곁 사냥터의 왕이 따르는 규칙과 그 수치. 규칙은 core/battle/bosses가 이 값을 읽어 움직인다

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
  /** 부르고 나면 앙상한 모습이 되었다가, 다시 부르기 한 턴 전에 돌아온다. 돌아올 때 적는 말이다. 이름 뒤에 이어진다 */
  regains?: string;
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
  /** 삼키려고 벼를 때 머리 위에 띄우는 말과 적는 말, 삼킨 동안 띄우는 말. 적는 말은 이름 뒤에 이어진다 */
  says: { ready: string; readies: string; full: string };
  /** 삼킨 것을 물고 있는 곳. at은 때릴 자리, inside는 갇힌 자리다 */
  maw: { at: string; inside: string };
  /** 이 상태에 걸린 사람은 벼르지 않고 바로 삼킨다 */
  lures?: StatusId;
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
  /** 곁에 두고 지키는 것. 하나라도 깨지면 싸움이 끝날 때까지 성을 내고, 떠 있었으면 바로 내려온다 */
  nest?: MobId;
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

/** 몇 턴마다 허물을 벗어 걸린 것을 씻고, 벗은 허물을 앞에 세운다. 한동안 속살이 여려 무너진 것처럼 아프게 맞는다 */
export interface Molt extends Rule {
  kind: 'molt';
  every: number;
  shed: MobSkillId;
  hint: string;
  /** 벗어 놓은 허물 */
  husk: MobId;
  /** 속살이 여린 턴 */
  tender: number;
}

/** 마디가 남은 만큼 이어 때린다. 다칠 때마다 마디가 떨어져 비틀거리고, 마지막에는 성을 낸다. 느려지면 이어 때리지 못한다 */
export interface Segments extends Rule {
  kind: 'segments';
  /** 체력이 이 몫 아래로 내려갈 때마다 마디가 떨어진다 */
  at: number[];
  /** 모습마다 이어 때리는 힘 */
  more: number[][];
}

/** 쓰러진 것을 다시 돋게 한다. 불에 타서 쓰러진 것은 돋지 않는다 */
export interface Regrow extends Rule {
  kind: 'regrow';
  every: number;
  sow: MobSkillId;
  hint: string;
  /** 다시 돋게 하는 수 */
  calls: number;
  /** 다시 돋은 것의 체력. 처음 것에 견준 몫 */
  frail: number;
  /** 더는 돋게 하지 못할 때 적는 말. 이름 뒤에 이어진다 */
  spent: string;
}

/** 어둡게 덮어 자세와 하려는 일을 감춘다. 불을 맞으면 밝아져 비틀거린다 */
export interface Dark extends Rule {
  kind: 'dark';
  every: number;
  lid: MobSkillId;
  hint: string;
  /** 어두운 턴 */
  turns: number;
  /** 어두울 때 쓰는 기술 */
  night: Moves;
  /** 어두워질 때와, 때가 되어 다시 밝아질 때 적는 말 */
  covers: string;
  clears: string;
}

/** 맞을 때마다 품에서 새끼가 튀어나온다. 한 번에 크게 맞으면 뒤집혀 비틀거린다 */
export interface Crowd extends Rule {
  kind: 'crowd';
  pup: MobId;
  /** 튀어나오는 수 */
  pups: number;
  /** 한 번에 이만큼 깎이면 뒤집힌다. 최대 체력에 견준 몫 */
  flip: number;
}

/** 몇 턴마다 한 사람을 표적으로 짚어 부하와 함께 덮친다. 부하가 쓰러질 때마다 사나워지는 몫은 몹의 자료(mourns)에 있다 */
export interface Pack extends Rule {
  kind: 'pack';
  every: number;
  /** 짚을 때 머리 위에 띄우는 말 */
  hint: string;
  /** 부하를 잃었을 때 적는 말. 이름 뒤에 이어진다 */
  grieves: string;
}

/** 한 사람을 실로 감는다. 감긴 사람은 실뭉치가 깨질 때까지 움직이지 못한다 */
export interface Web extends Rule {
  kind: 'web';
  every: number;
  bind: MobSkillId;
  /** 감으려고 벼를 때 머리 위에 띄우는 말과 적는 말. 적는 말은 이름 뒤에 이어진다 */
  says: { ready: string; readies: string };
  /** 감긴 사람을 가두고 앞에 서는 것 */
  cocoon: MobId;
  /** 저절로 풀릴 때까지의 턴 */
  turns: number;
  /** 감긴 사람이 턴마다 잃는 체력의 몫 */
  squeeze: number;
}

/** 껍데기에 싸여 있다가, 다 깨지거나 많이 다치면 형제들과 함께 나온다 */
export interface Trio extends Rule {
  kind: 'trio';
  /** 껍데기가 막아 주는 수 */
  hits: number;
  /** 껍데기가 남아 있어도 체력이 이 몫 아래로 내려가면 나온다 */
  at: number;
  brothers: MobId[];
  /** 나온 뒤에 왕을 부르는 이름. 셋을 함께 부르던 이름은 헷갈린다 */
  first: string;
  /** 나온 뒤에 쓰는 기술 */
  out: Moves;
  /** 나올 때 적는 말 */
  opens: string;
}

/** 크게 다칠 때마다 땅속에 숨고, 앞에 똑같은 잎이 돋는다. 진짜를 건드리면 끌려 나와 크게 다친다 */
export interface Shuffle extends Rule {
  kind: 'shuffle';
  /** 이만큼 깎일 때마다 숨는다. 최대 체력에 견준 몫 */
  each: number;
  dig: MobSkillId;
  hint: string;
  /** 숨은 동안 쓰는 기술. 남은 몫은 가만히 있는다 */
  below: Moves;
  leaf: MobId;
  /** 돋는 잎의 수. 그 가운데 하나만 진짜다 */
  leaves: number;
  /** 가짜를 건드리면 뿜는 것 */
  puff: MobSkillId;
  /** 숨어 있는 턴과, 그동안 턴마다 아무는 몫 */
  turns: number;
  heals: number;
  /** 뽑혀 나올 때 잃는 체력의 몫 */
  pull: number;
}

export type RuleDef = Brood | Swallow | Plates | Sky | Suitors | Molt | Segments | Regrow | Dark | Crowd | Pack | Web | Trio | Shuffle;
