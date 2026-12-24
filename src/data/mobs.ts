import type { MobId, MobSkillId, StanceId } from '../core/types';

export interface MobDef {
  id: MobId;
  name: string;
  level: number;
  hp: number;
  atk: number;
  def: number;
  spd: number;
  evade?: number;
  exp: number;
  coins: [number, number];
  row: 0 | 1;
  stances: Partial<Record<StanceId, number>>;
  skills: Partial<Record<MobSkillId, number>>;
  /** 체력이 이 비율보다 낮으면 달아나려 한다 */
  coward?: number;
  drop?: { acorn?: number; meat?: number; wine?: number };
  gear: number;
}

/**
 * 한 바퀴 돌 때마다 몹이 세지는 정도.
 * 배율만 올리면 첫 사냥터의 약한 몹은 네 사람의 상대가 되지 않아 정해진 양을 함께 더한다.
 */
export const LOOP_UP = {
  mob: { hp: 0.55, atk: 0.7, moreHp: 1300, moreAtk: 140 },
  boss: { hp: 1.15, atk: 0.8, moreHp: 0, moreAtk: 0 },
};

export const MOBS: Record<MobId, MobDef> = {
  squirrel: { id: 'squirrel', name: '다람쥐', level: 5, hp: 62, atk: 20, def: 1, spd: 14, exp: 16, coins: [2, 6], row: 0, stances: { normal: 6, first: 2, guard: 1 }, skills: {}, drop: { acorn: 0.8 }, gear: 0.05 },
  rabbit: { id: 'rabbit', name: '토끼', level: 5, hp: 80, atk: 23, def: 1, spd: 11, exp: 18, coins: [2, 7], row: 0, stances: { normal: 6, first: 2, counter: 1 }, skills: { kick: 0.25 }, drop: { meat: 0.35 }, gear: 0.06 },
  rat: { id: 'rat', name: '시궁쥐', level: 7, hp: 260, atk: 50, def: 3, spd: 13, exp: 19, coins: [5, 12], row: 0, stances: { normal: 5, assault: 3, guard: 2 }, skills: {}, drop: { meat: 0.12 }, gear: 0.12 },
  bat: { id: 'bat', name: '박쥐', level: 7, hp: 180, atk: 43, def: 1, spd: 19, evade: 0.14, exp: 19, coins: [4, 10], row: 1, stances: { normal: 5, first: 4 }, skills: { leech: 0.45 }, gear: 0.1 },
  snake: { id: 'snake', name: '뱀', level: 8, hp: 330, atk: 54, def: 4, spd: 8, exp: 22, coins: [6, 14], row: 0, stances: { normal: 4, counter: 4, assault: 1 }, skills: { venom: 0.45 }, drop: { wine: 0.15 }, gear: 0.14 },
  fox: { id: 'fox', name: '여우', level: 9, hp: 740, atk: 100, def: 5, spd: 17, exp: 22, coins: [10, 20], row: 0, stances: { normal: 3, first: 3, assault: 3 }, skills: { scratch: 0.3 }, coward: 0.25, drop: { meat: 0.2 }, gear: 0.18 },
  firefox: { id: 'firefox', name: '불여우', level: 10, hp: 640, atk: 90, def: 4, spd: 12, exp: 26, coins: [12, 24], row: 1, stances: { normal: 4, assault: 3, guard: 2 }, skills: { wisp: 0.75 }, drop: { wine: 0.25 }, gear: 0.22 },
  gumiho: { id: 'gumiho', name: '구미호', level: 12, hp: 7400, atk: 172, def: 8, spd: 15, exp: 160, coins: [300, 400], row: 0, stances: { normal: 4, assault: 3, first: 2, counter: 1 }, skills: {}, gear: 1 },
};
