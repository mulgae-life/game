import type { BossId, ClassId, Elem, ItemId, KingId, LordId, MobId, MobSkillId, StanceId, StatusId } from '../core/types';
import { ALL_DENS, DENS, DEN_MOBS, denWith, strays } from './dens';
import type { RuleDef } from './kings';
import type { Trait } from './traits';

/** 기술의 성질마다 듣는 정도. 1보다 크면 약점이다 */
export type Bane = Partial<Record<Elem, number>>;

/** 걸음새. 지도에서 옮겨 다니는 모습을 정한다 */
export type Gait = 'walk' | 'hop' | 'fly' | 'slide';
/** 기본 공격으로 치는 모양 */
export type Strike = 'claw' | 'bite' | 'bash' | 'slash' | 'fire' | 'water' | 'kick' | 'dice';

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
  /** 한 턴 기를 모았다가 쓰는 큰 기술과 그 확률과, 모으는 동안 머리 위에 띄우는 말 */
  windup?: { skill: MobSkillId; chance: number; hint?: string };
  /** 얼굴이 없거나 가려 무엇을 하려는지 보이지 않는다 */
  faceless?: boolean;
  /** 한 턴에 두 번 움직이거나 쉬는 확률 */
  twitch?: number;
  /** 적지 않으면 두 발로 걷는다 */
  gait?: Gait;
  /** 적지 않으면 할퀸다 */
  strike?: Strike;
  /** 별명이 지워지기 전의 직업. 그 직업처럼 때린다 */
  was?: ClassId;
  /** 스스로 움직이지 않는 것 */
  still?: boolean;
  /** 몸집이 커서 다가가지 않고 제자리에서 몸을 내민다 */
  rooted?: boolean;
  /** 몸의 아래쪽이 물에 잠겨 그림자가 지지 않는다 */
  sunk?: boolean;
  /** 이만큼(도트) 떠 있어 그림자가 아래에 진다 */
  hover?: number;
  /** 지워지는 중이라 쓰러지면 네모난 조각으로 흩어진다 */
  erased?: boolean;
  /** 기계라 중독, 겁먹음, 홀림이 듣지 않는다 */
  numb?: boolean;
  /** 싸우는 법을 바꾸는 성질 */
  trait?: Trait;
  /** 모습(form)마다 잘 듣는 것과 안 듣는 것. 모습이 더 많으면 마지막 것을 쓴다 */
  bane?: Bane[];
  /** 부하가 서 있는 동안 덜 다치는 몫 */
  cover?: number;
  /** 곁에 선 것 하나마다 턴이 끝날 때 아무는 몫 */
  feeds?: number;
  /** 곁의 것이 쓰러질 때마다 더 아프게 때리는 몫 */
  mourns?: number;
  /** 가까이서 친 사람에게 되돌려 주는 몫. 모습(form) 차례대로다 */
  pricks?: number[];
  /** 곁 사냥터의 왕이 따르는 규칙 */
  rule?: RuleDef;
  drop?: Partial<Record<ItemId | 'acorn', number>>;
  gear: number;
}

/** 한 바퀴마다 오르는 몹의 레벨. 사냥터 일곱 곳 x 3 */
export const LOOP_LEVELS = 21;
/** 다음 바퀴부터 주인과 왕에게 더 붙는 배수. 일행이 합격기와 노리개를 모두 갖추고 있어 더 세야 맞붙는다. first는 결말 이튿날에 생긴 왕에게 그날 붙는 공격의 몫 */
const LOOP_LORD = { hp: 1.25, atk: 1.6, first: 0.8 };
/** 같은 배수라도 왕마다 아픈 정도가 다르다. 경고 없는 한 대에 가득 찬 사람이 쓰러지는 일이 이야기 때보다 잦아지지 않는 데까지만 올린다. [LOOP_LORD.atk에 곱하는 몫, 누구] */
const SHARES: readonly [number, readonly MobId[]][] = [
  [2, ['tusk', 'moleking']],
  [1.6, ['stork', 'snailking', 'xtusk']],
  [1.25, ['antqueen', 'flytrap', 'oldginseng', 'balldog', 'nutbros', 'beequeen', 'riddlesnake', 'tolltiger']],
  [0.8, ['imugi', 'dokkaebi', 'gumiho', 'bulgasari', 'oneeye', 'yarnsheep', 'stargazer', 'cursetiger', 'yuthorse', 'silklady', 'flowerstag', 'eagle', 'finalking', 'dawncock', 'kitedragon', 'dashrat', 'centking', 'beamtoad', 'weepcroc', 'sandwhale', 'flametiger']],
  [0.6, ['tyrant', 'inkmaster', 'cranescholar', 'millotter', 'bloodrich', 'mantisking', 'housesnake', 'lotpig', 'rpsmonkey', 'batlord', 'mammoth']],
];
const LOOP_SHARE: Partial<Record<MobId, number>> = Object.fromEntries(SHARES.flatMap(([by, ids]) => ids.map((id) => [id, by])));

const M = (id: MobId, d: Omit<MobDef, 'id'>): MobDef => ({ id, ...d });

export const MOBS: Record<MobId, MobDef> = {
  // 성 밖 풀밭
  squirrel: M('squirrel', { name: '다람쥐', level: 5, hp: 78, atk: 26, def: 1, spd: 14, exp: 16, coins: [2, 6], row: 0, stances: { normal: 6, first: 2, guard: 1 }, skills: {}, drop: { acorn: 0.8 }, strike: 'bash', gear: 0.05 }),
  hopper: M('hopper', { name: '메뚜기', level: 5, hp: 100, atk: 30, def: 1, spd: 11, exp: 18, coins: [2, 7], row: 0, stances: { normal: 6, first: 2, counter: 1 }, skills: { kick: 0.25 }, drop: { meat: 0.35 }, gait: 'hop', strike: 'bash', gear: 0.06 }),
  pheasant: M('pheasant', { name: '장끼', level: 6, hp: 108, atk: 32, def: 1, spd: 17, evade: 0.1, exp: 18, coins: [3, 8], row: 1, stances: { normal: 5, first: 4 }, skills: { gust: 0.45 }, drop: { meat: 0.3 }, strike: 'bash', gear: 0.07 }),
  // 쥐굴
  rat: M('rat', { name: '집쥐', level: 8, hp: 640, atk: 100, def: 3, spd: 13, exp: 15, coins: [5, 12], row: 0, stances: { normal: 5, assault: 3, guard: 2 }, skills: {}, drop: { meat: 0.12 }, strike: 'bite', gear: 0.1 }),
  bat: M('bat', { name: '박쥐', level: 8, hp: 450, atk: 88, def: 1, spd: 19, evade: 0.14, exp: 15, coins: [4, 10], row: 1, stances: { normal: 5, first: 4 }, skills: { leech: 0.45 }, gait: 'fly', strike: 'bite', gear: 0.09 }),
  snake: M('snake', { name: '뱀', level: 9, hp: 830, atk: 118, def: 4, spd: 8, exp: 17, coins: [6, 14], row: 0, stances: { normal: 4, counter: 4, assault: 1 }, skills: { venom: 0.45 }, drop: { wine: 0.15 }, gait: 'slide', strike: 'bite', gear: 0.12 }),
  // 여우굴
  fox: M('fox', { name: '여우', level: 12, hp: 2100, atk: 172, def: 5, spd: 17, exp: 12, coins: [10, 20], row: 0, stances: { normal: 3, first: 3, assault: 3 }, skills: { scratch: 0.3 }, coward: 0.2, drop: { meat: 0.2 }, gear: 0.12 }),
  firefox: M('firefox', { name: '불씨여우', level: 12, hp: 1800, atk: 159, def: 4, spd: 12, exp: 13, coins: [12, 24], row: 1, stances: { normal: 4, assault: 3, guard: 2 }, skills: { wisp: 0.75 }, drop: { wine: 0.2 }, strike: 'fire', gear: 0.14 }),
  whitefox: M('whitefox', { name: '눈여우', level: 13, hp: 1680, atk: 140, def: 4, spd: 16, evade: 0.08, exp: 15, coins: [14, 26], row: 1, stances: { normal: 4, first: 3, guard: 2 }, skills: { foxrain: 0.5, charm: 0.35 }, drop: { wine: 0.2 }, strike: 'water', gear: 0.15 }),
  // 반달 고개
  dokbul: M('dokbul', { name: '불반디', level: 15, hp: 2500, atk: 277, def: 2, spd: 21, evade: 0.2, exp: 12, coins: [14, 26], row: 1, stances: { normal: 4, first: 5 }, skills: { catchfire: 0.6 }, drop: { wine: 0.15 }, gait: 'fly', strike: 'fire', gear: 0.1 }),
  broom: M('broom', { name: '싸리도치', level: 15, hp: 3400, atk: 290, def: 5, spd: 14, exp: 13, coins: [16, 30], row: 0, stances: { normal: 4, counter: 2, first: 2 }, skills: { broomsweep: 0.4, merry: 0.22 }, drop: { meat: 0.15 }, gait: 'hop', strike: 'bash', gear: 0.12 }),
  onefoot: M('onefoot', { name: '외다리왜가리', level: 16, hp: 4950, atk: 358, def: 8, spd: 9, exp: 17, coins: [20, 38], row: 0, stances: { normal: 4, assault: 3, guard: 2 }, skills: {}, windup: { skill: 'stomp', chance: 0.4 }, drop: { meat: 0.2 }, gait: 'hop', strike: 'bash', gear: 0.15 }),
  // 달 없는 절
  egg: M('egg', { name: '달걀귀신', level: 18, hp: 5050, atk: 380, def: 6, spd: 13, exp: 13, coins: [20, 36], row: 0, stances: { normal: 2, assault: 3, counter: 3, first: 2 }, skills: { facesteal: 0.4 }, faceless: true, strike: 'bash', gear: 0.12 }),
  maiden: M('maiden', { name: '접동새', level: 18, hp: 4200, atk: 362, def: 5, spd: 15, evade: 0.08, exp: 14, coins: [22, 38], row: 1, stances: { normal: 5, first: 2, guard: 2 }, skills: { wail: 0.32, hairbind: 0.45 }, drop: { wine: 0.2 }, gait: 'fly', gear: 0.13 }),
  shade: M('shade', { name: '그림자두꺼비', level: 19, hp: 5900, atk: 320, def: 7, spd: 10, exp: 16, coins: [24, 42], row: 0, stances: { normal: 5, assault: 2 }, skills: { shadowclaw: 0.5 }, trait: { id: 'grow', steps: 2, how: '올려다볼수록 커진다' }, gait: 'slide', gear: 0.15 }),
  // 이무기 늪
  drowned: M('drowned', { name: '늪메기', level: 21, hp: 5560, atk: 516, def: 7, spd: 12, exp: 14, coins: [26, 46], row: 0, stances: { normal: 4, assault: 3, first: 2 }, skills: { drag: 0.5 }, drop: { wine: 0.2 }, gait: 'slide', sunk: true, gear: 0.13 }),
  crab: M('crab', { name: '참게', level: 21, hp: 4800, atk: 499, def: 190, spd: 8, exp: 15, coins: [28, 48], row: 0, stances: { normal: 3, guard: 4, assault: 1 }, skills: { pinch: 0.45 }, drop: { meat: 0.3 }, gear: 0.14 }),
  turtle: M('turtle', { name: '자라', level: 22, hp: 6440, atk: 478, def: 80, spd: 6, exp: 15, coins: [28, 48], row: 0, stances: { counter: 6, guard: 2, normal: 2 }, skills: { latch: 0.3 }, drop: { meat: 0.2 }, strike: 'bite', gear: 0.14 }),
  // 하늘문
  xsquirrel: M('xsquirrel', { name: '깨진 다람쥐', level: 24, hp: 7180, atk: 536, def: 6, spd: 20, exp: 12, coins: [30, 50], row: 0, stances: { normal: 4, first: 4, assault: 2 }, skills: { gnaw: 0.4 }, twitch: 0.35, drop: { acorn: 1 }, erased: true, strike: 'bash', gear: 0.12 }),
  xbat: M('xbat', { name: '깨진 박쥐', level: 24, hp: 6220, atk: 504, def: 4, spd: 24, evade: 0.16, exp: 12, coins: [30, 50], row: 1, stances: { normal: 4, first: 4 }, skills: { leech: 0.5 }, twitch: 0.35, erased: true, gait: 'fly', strike: 'bite', gear: 0.12 }),
  xfox: M('xfox', { name: '깨진 여우', level: 25, hp: 8220, atk: 562, def: 9, spd: 18, exp: 14, coins: [32, 54], row: 0, stances: { normal: 3, assault: 4, first: 2 }, skills: { scratch: 0.45 }, twitch: 0.35, erased: true, gear: 0.14 }),
  lostwarrior: M('lostwarrior', { name: '이름 없는 전사', level: 25, hp: 9870, atk: 547, def: 60, spd: 12, exp: 17, coins: [40, 70], row: 0, stances: { normal: 3, assault: 4, guard: 2 }, skills: { lostblow: 0.35 }, erased: true, was: 'warrior', gear: 0.18 }),
  lostrogue: M('lostrogue', { name: '이름 없는 도적', level: 25, hp: 7920, atk: 536, def: 8, spd: 22, evade: 0.14, exp: 17, coins: [40, 70], row: 0, stances: { normal: 3, first: 5 }, skills: { loststep: 0.5 }, erased: true, was: 'rogue', gear: 0.18 }),
  lostmage: M('lostmage', { name: '이름 없는 주술사', level: 25, hp: 6570, atk: 524, def: 6, spd: 15, exp: 17, coins: [40, 70], row: 1, stances: { normal: 4, assault: 3 }, skills: { lostfire: 0.8 }, erased: true, was: 'mage', gear: 0.18 }),
  losttaoist: M('losttaoist', { name: '이름 없는 도사', level: 25, hp: 6960, atk: 460, def: 8, spd: 14, exp: 17, coins: [40, 70], row: 1, stances: { normal: 4, guard: 4 }, skills: { lostheal: 0.6 }, erased: true, was: 'taoist', gear: 0.18 }),

  // 연습장. 체력은 같은 레벨의 주인과 비슷하다
  straw: M('straw', { name: '허수아비', level: 5, hp: 570, atk: 0, def: 0, spd: 1, evade: 0, exp: 0, coins: [0, 0], row: 0, stances: { normal: 1 }, skills: {}, still: true, gear: 0 }),

  // 첫 길동무. 싸울 적으로는 나오지 않는다
  mini: M('mini', { name: '콩이', level: 26, hp: 1, atk: 0, def: 0, spd: 1, exp: 0, coins: [0, 0], row: 0, stances: { normal: 1 }, skills: {}, strike: 'bite', gear: 0 }),

  // 주인들. 규칙은 core/battle/bosses 에 있다
  tusk: M('tusk', { name: '외엄니', level: 8, hp: 2500, atk: 70, def: 5, spd: 10, exp: 120, coins: [60, 80], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, strike: 'bash', gear: 1 }),
  ratlord: M('ratlord', { name: '서생원', level: 11, hp: 8300, atk: 150, def: 5, spd: 14, exp: 120, coins: [120, 160], row: 0, stances: { normal: 4, first: 2, guard: 2 }, skills: {}, gear: 1 }),
  gumiho: M('gumiho', { name: '구미호', level: 14, hp: 16600, atk: 276, def: 8, spd: 15, exp: 130, coins: [220, 300], row: 0, stances: { normal: 4, assault: 3, first: 2, counter: 1 }, skills: {}, gear: 1 }),
  dokkaebi: M('dokkaebi', { name: '반달 장사', level: 17, hp: 33000, atk: 570, def: 12, spd: 12, exp: 130, coins: [320, 420], row: 0, stances: { normal: 5, assault: 3 }, skills: {}, strike: 'bash', gear: 1 }),
  reaper: M('reaper', { name: '저승 까마귀', level: 20, hp: 45600, atk: 730, def: 12, spd: 17, exp: 130, coins: [420, 540], row: 0, stances: { normal: 5, first: 2, guard: 1 }, skills: {}, strike: 'slash', gear: 1 }),
  imugi: M('imugi', { name: '이무기', level: 23, hp: 41000, atk: 760, def: 16, spd: 13, exp: 140, coins: [540, 680], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, strike: 'bite', rooted: true, gear: 1 }),
  orb: M('orb', { name: '여의주', level: 23, hp: 8700, atk: 0, def: 0, spd: 1, evade: 0, exp: 0, coins: [0, 0], row: 1, stances: { normal: 1 }, skills: {}, still: true, gait: 'slide', hover: 40, gear: 0 }),
  bulgasari: M('bulgasari', { name: '불가살이', level: 26, hp: 92000, atk: 2030, def: 20, spd: 11, exp: 200, coins: [999, 999], row: 0, stances: { normal: 4, assault: 3 }, skills: {}, bane: [{}, { fire: 1.5 }], strike: 'bash', rooted: true, gear: 1 }),

  ...DEN_MOBS,
};

/** 주인과 함께 나오는 것 */
export const BOSS_SIDE: Partial<Record<BossId, MobId[]>> = { imugi: ['orb'] };
/** 이야기의 주인. 이야기가 흐르는 차례대로 */
export const BOSS_IDS: LordId[] = ['tusk', 'ratlord', 'gumiho', 'dokkaebi', 'reaper', 'imugi', 'bulgasari'];
/** 곁 사냥터와 호랑이굴의 왕 */
export const KING_IDS: KingId[] = ALL_DENS.map((id) => DENS[id].king);
const among = <T extends MobId>(list: readonly T[]) => (m: MobId | undefined): m is T => m !== undefined && (list as readonly MobId[]).includes(m);
export const isLord = among(BOSS_IDS);
/** 주인이거나 왕. 이겨야 사냥터가 끝난다 */
export const isBoss = among<BossId>([...BOSS_IDS, ...KING_IDS]);
/** 바퀴마다 주인과 왕에게 더 붙는 배수. 결말 뒤에 생기는 왕은 처음 만나는 날부터 붙는다. 자료에 적힌 공격보다 약해지지는 않는다 */
export function loopLord(mob: MobId, loop: number): { hp: number; atk: number } {
  const late = isBoss(mob) && !isLord(mob) && denWith(mob).since !== undefined;
  if (!isBoss(mob) || (loop === 0 && !late)) return { hp: 1, atk: 1 };
  return { hp: LOOP_LORD.hp, atk: Math.max(1, LOOP_LORD.atk * (LOOP_SHARE[mob] ?? 1) * (loop === 0 ? LOOP_LORD.first : 1)) };
}
/** 제자리를 떠나지 못하는 것. 알, 꽃봉오리, 실뭉치 같은 것이다 */
export const planted = (id: MobId): boolean => MOBS[id].still === true || MOBS[id].trait?.id === 'bloom';
/** 기계에게 듣지 않는 상태 */
export const NUMB_TO: readonly StatusId[] = ['poison', 'fear', 'charm'];
export const numbTo = (id: MobId | undefined, s: StatusId): boolean => id !== undefined && MOBS[id].numb === true && NUMB_TO.includes(s);
/** 주인이나 왕과 싸울 때만 나오는 것 */
export const retinue = (id: BossId): MobId[] => BOSS_SIDE[id] ?? (isLord(id) ? [] : strays(denWith(id)));
/** 그것을 데리고 나오는 주인이나 왕 */
export const keeperOf = (mob: MobId): BossId | undefined => [...BOSS_IDS, ...KING_IDS].find((id) => retinue(id).includes(mob));
/** 싸움이 시작될 때 주인이나 왕의 곁에 서는 것 */
export const escortOf = (id: BossId): MobId[] => BOSS_SIDE[id] ?? MOBS[id].rule?.escort ?? [];
/** 이 몹이 싸우는 동안 하고 나오는 모습들. 둔갑하는 왕이 아니면 저 하나뿐이다 */
export const facesOf = (id: MobId): MobId[] => {
  const { rule } = MOBS[id];
  return rule?.kind === 'guises' ? [id, ...rule.masks.map((m) => m.id)] : [id];
};
/** 주인이나 왕이거나, 주인과 한 몸인 것. 흡기공이 통하지 않는다 */
export const isLordly = (m: MobId | undefined): boolean => isBoss(m) || Object.values(BOSS_SIDE).some((side) => side.some((x) => x === m));
