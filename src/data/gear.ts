import type { ClassId, Rarity } from '../core/types';

/** 사냥터 깊이 순서대로 약한 것부터 강한 것 */
export const WEAPONS: Record<ClassId, string[]> = {
  warrior: ['목검', '철검', '환두대도'],
  rogue: ['돌칼', '단도', '쌍비수'],
  mage: ['대나무 지팡이', '향나무 지팡이', '홍옥 지팡이'],
  taoist: ['총채', '말총 불진', '백옥 불진'],
};

export const ARMORS: Record<ClassId, string[]> = {
  warrior: ['가죽갑옷', '찰갑', '명광개'],
  rogue: ['무명옷', '가죽조끼', '야행복'],
  mage: ['베 도포', '무명 도포', '비단 도포'],
  taoist: ['베 도포', '무명 도포', '비단 도포'],
};

export const RARITY: Record<Rarity, { name: string; color: string; affixes: number; mult: number }> = {
  0: { name: '흔한', color: '#f0e8d8', affixes: 0, mult: 1 },
  1: { name: '쓸 만한', color: '#90b4e8', affixes: 1, mult: 1.12 },
  2: { name: '귀한', color: '#f0d870', affixes: 2, mult: 1.25 },
  3: { name: '신령한', color: '#f07c18', affixes: 3, mult: 1.45 },
};

export type AffixId = 'atk' | 'hp' | 'mp' | 'leech' | 'power' | 'crit';

export const AFFIX: Record<AffixId, { prefix: string; label: string; unit: string }> = {
  atk: { prefix: '날 선', label: '공격', unit: '' },
  hp: { prefix: '질긴', label: '체력', unit: '' },
  mp: { prefix: '맑은', label: '마력', unit: '' },
  leech: { prefix: '핏빛', label: '흡혈', unit: '%' },
  power: { prefix: '영험한', label: '기술 위력', unit: '%' },
  crit: { prefix: '번뜩이는', label: '치명타', unit: '%' },
};
