import type { BossId, MobId, MobSkillId, StanceId } from '../core/types';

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
  /** 한 턴 기를 모았다가 쓰는 큰 기술과 그 확률 */
  windup?: { skill: MobSkillId; chance: number };
  /** 얼굴이 없어 무엇을 하려는지 보이지 않는다 */
  faceless?: boolean;
  /** 턴마다 자라는 단계 수 */
  grows?: number;
  /** 한 턴에 두 번 움직이거나 쉬는 확률 */
  twitch?: number;
  /** 스스로 움직이지 않는 것 */
  still?: boolean;
  drop?: { acorn?: number; meat?: number; wine?: number };
  gear: number;
}

/**
 * 레벨마다 몹이 대체로 지니는 체력과 공격. [레벨, 체력, 공격]
 * 바퀴가 돌면 같은 몹이 이 곡선을 따라 세진다. 배율을 하나로 정하면 첫 사냥터의 약한 몹은 상대가 되지 않는다.
 */
export const CURVE: [number, number, number][] = [
  [5, 75, 29], [8.5, 460, 103], [12.3, 1250, 138], [15.3, 2400, 266], [18.3, 3250, 339], [21.3, 5000, 400], [24.7, 6200, 455], [30, 8100, 546],
];

/** 한 바퀴마다 오르는 몹의 레벨. 사냥터 일곱 곳 x 3 */
export const LOOP_LEVELS = 21;
/** 다음 바퀴부터 주인에게 더 붙는 배수. 일행이 합격기와 노리개를 모두 갖추고 있어 조금 더 세야 맞붙는다 */
export const LOOP_LORD = { hp: 1.25, atk: 1.12 };
/** 다음 바퀴부터 공격을 덜 올리는 주인. 한 턴에 두 번 움직이거나 모두를 덮쳐 같은 배수라도 훨씬 아프다 */
export const LOOP_EASE: Partial<Record<MobId, number>> = { gumiho: 0.84, imugi: 0.93 };

const M = (id: MobId, d: Omit<MobDef, 'id'>): MobDef => ({ id, ...d });

export const MOBS: Record<MobId, MobDef> = {
  // 성 밖 풀밭
  squirrel: M('squirrel', { name: '다람쥐', level: 5, hp: 62, atk: 26, def: 1, spd: 14, exp: 16, coins: [2, 6], row: 0, stances: { normal: 6, first: 2, guard: 1 }, skills: {}, drop: { acorn: 0.8 }, gear: 0.05 }),
  rabbit: M('rabbit', { name: '토끼', level: 5, hp: 80, atk: 30, def: 1, spd: 11, exp: 18, coins: [2, 7], row: 0, stances: { normal: 6, first: 2, counter: 1 }, skills: { kick: 0.25 }, drop: { meat: 0.35 }, gear: 0.06 }),
  pheasant: M('pheasant', { name: '장끼', level: 6, hp: 86, atk: 32, def: 1, spd: 17, evade: 0.1, exp: 18, coins: [3, 8], row: 1, stances: { normal: 5, first: 4 }, skills: { gust: 0.45 }, drop: { meat: 0.3 }, gear: 0.07 }),
  // 쥐굴
  rat: M('rat', { name: '집쥐', level: 8, hp: 460, atk: 105, def: 3, spd: 13, exp: 13, coins: [5, 12], row: 0, stances: { normal: 5, assault: 3, guard: 2 }, skills: {}, drop: { meat: 0.12 }, gear: 0.1 }),
  bat: M('bat', { name: '박쥐', level: 8, hp: 320, atk: 92, def: 1, spd: 19, evade: 0.14, exp: 13, coins: [4, 10], row: 1, stances: { normal: 5, first: 4 }, skills: { leech: 0.45 }, gear: 0.09 }),
  snake: M('snake', { name: '뱀', level: 9, hp: 590, atk: 112, def: 4, spd: 8, exp: 15, coins: [6, 14], row: 0, stances: { normal: 4, counter: 4, assault: 1 }, skills: { venom: 0.45 }, drop: { wine: 0.15 }, gear: 0.12 }),
  // 여우굴
  fox: M('fox', { name: '여우', level: 12, hp: 1400, atk: 150, def: 5, spd: 17, exp: 12, coins: [10, 20], row: 0, stances: { normal: 3, first: 3, assault: 3 }, skills: { scratch: 0.3 }, coward: 0.2, drop: { meat: 0.2 }, gear: 0.12 }),
  firefox: M('firefox', { name: '불씨여우', level: 12, hp: 1200, atk: 138, def: 4, spd: 12, exp: 13, coins: [12, 24], row: 1, stances: { normal: 4, assault: 3, guard: 2 }, skills: { wisp: 0.75 }, drop: { wine: 0.2 }, gear: 0.14 }),
  whitefox: M('whitefox', { name: '눈여우', level: 13, hp: 1120, atk: 122, def: 4, spd: 16, evade: 0.08, exp: 15, coins: [14, 26], row: 1, stances: { normal: 4, first: 3, guard: 2 }, skills: { foxrain: 0.5, charm: 0.35 }, drop: { wine: 0.2 }, gear: 0.15 }),
  // 도깨비 고개
  dokbul: M('dokbul', { name: '도깨비불', level: 15, hp: 1650, atk: 241, def: 2, spd: 21, evade: 0.2, exp: 12, coins: [14, 26], row: 1, stances: { normal: 4, first: 5 }, skills: { catchfire: 0.6 }, drop: { wine: 0.15 }, gear: 0.1 }),
  broom: M('broom', { name: '빗자루도깨비', level: 15, hp: 2250, atk: 252, def: 5, spd: 14, exp: 13, coins: [16, 30], row: 0, stances: { normal: 4, counter: 2, first: 2 }, skills: { broomsweep: 0.4, merry: 0.22 }, drop: { meat: 0.15 }, gear: 0.12 }),
  onefoot: M('onefoot', { name: '외다리도깨비', level: 16, hp: 3300, atk: 311, def: 8, spd: 9, exp: 17, coins: [20, 38], row: 0, stances: { normal: 4, assault: 3, guard: 2 }, skills: {}, windup: { skill: 'stomp', chance: 0.4 }, drop: { meat: 0.2 }, gear: 0.15 }),
  // 달 없는 절
  egg: M('egg', { name: '달걀귀신', level: 18, hp: 3250, atk: 364, def: 6, spd: 13, exp: 13, coins: [20, 36], row: 0, stances: { normal: 2, assault: 3, counter: 3, first: 2 }, skills: { facesteal: 0.4 }, faceless: true, gear: 0.12 }),
  maiden: M('maiden', { name: '처녀귀신', level: 18, hp: 2700, atk: 347, def: 5, spd: 15, evade: 0.08, exp: 14, coins: [22, 38], row: 1, stances: { normal: 5, first: 2, guard: 2 }, skills: { wail: 0.32, hairbind: 0.45 }, drop: { wine: 0.2 }, gear: 0.13 }),
  shade: M('shade', { name: '그슨대', level: 19, hp: 3800, atk: 304, def: 7, spd: 10, exp: 16, coins: [24, 42], row: 0, stances: { normal: 5, assault: 2 }, skills: { shadowclaw: 0.5 }, grows: 2, gear: 0.15 }),
  // 이무기 늪
  drowned: M('drowned', { name: '물귀신', level: 21, hp: 4950, atk: 416, def: 7, spd: 12, exp: 14, coins: [26, 46], row: 0, stances: { normal: 4, assault: 3, first: 2 }, skills: { drag: 0.5 }, drop: { wine: 0.2 }, gear: 0.13 }),
  crab: M('crab', { name: '참게', level: 21, hp: 4300, atk: 402, def: 190, spd: 8, exp: 15, coins: [28, 48], row: 0, stances: { normal: 3, guard: 4, assault: 1 }, skills: { pinch: 0.45 }, drop: { meat: 0.3 }, gear: 0.14 }),
  turtle: M('turtle', { name: '자라', level: 22, hp: 5750, atk: 385, def: 80, spd: 6, exp: 15, coins: [28, 48], row: 0, stances: { counter: 6, guard: 2, normal: 2 }, skills: { latch: 0.3 }, drop: { meat: 0.2 }, gear: 0.14 }),
  // 하늘문
  xsquirrel: M('xsquirrel', { name: '깨진 다람쥐', level: 24, hp: 5900, atk: 466, def: 6, spd: 20, exp: 12, coins: [30, 50], row: 0, stances: { normal: 4, first: 4, assault: 2 }, skills: { gnaw: 0.4 }, twitch: 0.35, drop: { acorn: 1 }, gear: 0.12 }),
  xbat: M('xbat', { name: '깨진 박쥐', level: 24, hp: 5100, atk: 438, def: 4, spd: 24, evade: 0.16, exp: 12, coins: [30, 50], row: 1, stances: { normal: 4, first: 4 }, skills: { leech: 0.5 }, twitch: 0.35, gear: 0.12 }),
  xfox: M('xfox', { name: '깨진 여우', level: 25, hp: 6750, atk: 489, def: 9, spd: 18, exp: 14, coins: [32, 54], row: 0, stances: { normal: 3, assault: 4, first: 2 }, skills: { scratch: 0.45 }, twitch: 0.35, gear: 0.14 }),
  lostwarrior: M('lostwarrior', { name: '이름 없는 전사', level: 25, hp: 8100, atk: 476, def: 60, spd: 12, exp: 17, coins: [40, 70], row: 0, stances: { normal: 3, assault: 4, guard: 2 }, skills: { lostblow: 0.35 }, gear: 0.18 }),
  lostrogue: M('lostrogue', { name: '이름 없는 도적', level: 25, hp: 6500, atk: 466, def: 8, spd: 22, evade: 0.14, exp: 17, coins: [40, 70], row: 0, stances: { normal: 3, first: 5 }, skills: { loststep: 0.5 }, gear: 0.18 }),
  lostmage: M('lostmage', { name: '이름 없는 주술사', level: 25, hp: 5400, atk: 456, def: 6, spd: 15, exp: 17, coins: [40, 70], row: 1, stances: { normal: 4, assault: 3 }, skills: { lostfire: 0.8 }, gear: 0.18 }),
  losttaoist: M('losttaoist', { name: '이름 없는 도사', level: 25, hp: 5700, atk: 400, def: 8, spd: 14, exp: 17, coins: [40, 70], row: 1, stances: { normal: 4, guard: 4 }, skills: { lostheal: 0.6 }, gear: 0.18 }),

  // 주인들. 규칙은 core/battle/bosses 에 있다
  tusk: M('tusk', { name: '외엄니', level: 8, hp: 1580, atk: 62, def: 5, spd: 10, exp: 120, coins: [60, 80], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, gear: 1 }),
  ratlord: M('ratlord', { name: '서생원', level: 11, hp: 4250, atk: 140, def: 5, spd: 14, exp: 120, coins: [120, 160], row: 0, stances: { normal: 4, first: 2, guard: 2 }, skills: {}, gear: 1 }),
  gumiho: M('gumiho', { name: '구미호', level: 14, hp: 9800, atk: 250, def: 8, spd: 15, exp: 130, coins: [220, 300], row: 0, stances: { normal: 4, assault: 3, first: 2, counter: 1 }, skills: {}, gear: 1 }),
  dokkaebi: M('dokkaebi', { name: '도깨비 대장', level: 17, hp: 16500, atk: 400, def: 12, spd: 12, exp: 130, coins: [320, 420], row: 0, stances: { normal: 5, assault: 3 }, skills: {}, gear: 1 }),
  reaper: M('reaper', { name: '저승사자', level: 20, hp: 24000, atk: 400, def: 12, spd: 17, exp: 130, coins: [420, 540], row: 0, stances: { normal: 5, first: 2, guard: 1 }, skills: {}, gear: 1 }),
  imugi: M('imugi', { name: '이무기', level: 23, hp: 33000, atk: 645, def: 16, spd: 13, exp: 140, coins: [540, 680], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, gear: 1 }),
  orb: M('orb', { name: '여의주', level: 23, hp: 5600, atk: 0, def: 0, spd: 1, evade: 0, exp: 0, coins: [0, 0], row: 1, stances: { normal: 1 }, skills: {}, still: true, gear: 0 }),
  bulgasari: M('bulgasari', { name: '불가살이', level: 26, hp: 52000, atk: 820, def: 20, spd: 11, exp: 200, coins: [999, 999], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, gear: 1 }),
};

export const BOSS_IDS: BossId[] = ['tusk', 'ratlord', 'gumiho', 'dokkaebi', 'reaper', 'imugi', 'bulgasari'];
export const isBoss = (m: MobId | undefined): m is BossId => m !== undefined && (BOSS_IDS as MobId[]).includes(m);
