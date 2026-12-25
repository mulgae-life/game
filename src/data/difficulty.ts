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
  normal: { id: 'normal', name: '보통', desc: '예고를 읽어야 사냥터의 주인을 이긴다', hp: 1, atk: 1 },
  spicy: { id: 'spicy', name: '매운맛', desc: '적이 세다. 자세와 합격기를 잘 써야 이긴다.', hp: 1.2, atk: 1.4 },
};

export const DIFFICULTY_IDS: Difficulty[] = ['story', 'normal', 'spicy'];
