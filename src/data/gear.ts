import type { CharmId, ClassId, Rarity } from '../core/types';

/** 사냥터 순서대로. 뒤로 갈수록 좋다 */
export const WEAPONS: Record<ClassId, string[]> = {
  warrior: ['목검', '철검', '고리자루칼', '쌍룡검', '사인검', '용천검', '별무리검'],
  rogue: ['돌칼', '단도', '쌍비수', '초승칼', '귀면비수', '교룡아', '그믐칼'],
  mage: ['대나무 지팡이', '향나무 지팡이', '산호 지팡이', '벽조목 지팡이', '백골 지팡이', '수정 지팡이', '별빛 지팡이'],
  taoist: ['총채', '말총 불진', '백옥 불진', '청동 방울', '금강저', '진주 불진', '은하 불진'],
};

export const ARMORS: Record<ClassId, string[]> = {
  warrior: ['가죽갑옷', '찰갑', '명광개', '두정갑', '용린갑', '현무갑', '천문갑'],
  rogue: ['무명옷', '가죽조끼', '야행복', '도깨비옷', '그늘옷', '물비늘옷', '그믐옷'],
  mage: ['베 도포', '무명 도포', '비단 도포', '달빛 도포', '먹물 도포', '물결 도포', '별빛 도포'],
  taoist: ['베 도포', '무명 도포', '비단 도포', '학창의', '가사', '용포', '구름옷'],
};

/** 다음 바퀴부터 이름 앞에 붙는 날. 여기에 없는 날은 숫자로 센다 */
export const DAYS = ['', '이튿날의', '사흗날의', '나흗날의', '닷샛날의', '엿샛날의', '이렛날의'];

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

export interface CharmDef {
  id: CharmId;
  name: string;
  icon: string;
  desc: string;
}

/** 사냥터의 주인이 하나씩 주는 노리개. 누구나 하나 달 수 있다 */
export const CHARMS: Record<CharmId, CharmDef> = {
  tusk: { id: 'tusk', name: '부러진 엄니', icon: 'ch_tusk', desc: '수비나 반격 자세로 맞으면 받은 피해의 80%를 되돌려 준다' },
  gat: { id: 'gat', name: '서생원의 갓', icon: 'ch_gat', desc: '전투마다 한 번, 쓰러질 공격을 피한다' },
  foxbead: { id: 'foxbead', name: '여우구슬', icon: 'ch_foxbead', desc: '기술이 25% 세지고, 홀리지 않는다' },
  gamtu: { id: 'gamtu', name: '도깨비감투', icon: 'ch_gamtu', desc: '몸을 숨긴 채로 전투를 시작한다' },
  deathcoin: { id: 'deathcoin', name: '저승 노잣돈', icon: 'ch_deathcoin', desc: '전투마다 한 번, 쓰러져도 턴이 끝날 때 일어난다' },
  pearl: { id: 'pearl', name: '여의주 조각', icon: 'ch_pearl', desc: '기세가 훨씬 빨리 찬다' },
  ironscale: { id: 'ironscale', name: '불가살이 비늘', icon: 'ch_ironscale', desc: '받는 피해가 15% 줄어든다' },
};

/** 대장간에서 한 단계 벼릴 때마다 능력치가 느는 비율. 무기는 공격과 마력, 옷은 체력과 방어 */
export const FORGE_STEP = 0.04;
export const FORGE_MAX = 7;
