import type { Difficulty } from '../core/types';

export interface DifficultyDef {
  id: Difficulty;
  name: string;
  desc: string;
  /** 적의 체력과 공격에 곱하는 값 */
  hp: number;
  atk: number;
}

export const DIFFICULTIES: Record<Difficulty, DifficultyDef> = {
  story: { id: 'story', name: '이야기', desc: '적이 약하다. 이야기를 편하게 본다.', hp: 0.75, atk: 0.65 },
  normal: { id: 'normal', name: '보통', desc: '주인 앞에서는 예고를 읽고 자세를 고른다. 승급하고 벼려 두면 한결 낫다.', hp: 1.15, atk: 1.2 },
  spicy: { id: 'spicy', name: '매운맛', desc: '적이 세다. 예고를 놓치면 한 번에 쓰러지기도 한다.', hp: 1.4, atk: 1.65 },
};

export const DIFFICULTY_IDS: Difficulty[] = ['story', 'normal', 'spicy'];
