import type { ClassId, SkillId } from '../core/types';

export interface ClassDef {
  id: ClassId;
  name: string;
  /** 직업 선택 화면의 한 줄 소개 */
  pitch: string;
  /** 이 직업으로 하면 매 턴 무엇을 고민하는지 */
  play: string;
  /** 동료로 만났을 때 쓰는 별명. 옛 온라인 게임 이용자 말투의 동료들이다 */
  nick: string;
  row: 0 | 1;
  base: { hp: number; mp: number; atk: number; def: number; spd: number };
  grow: { hp: number; mp: number; atk: number; def: number; spd: number };
  skills: SkillId[];
  /** 함께할 동료가 합류하는 순서 */
  mates: ClassId[];
}

export const START_LEVEL = 5;

export const CLASSES: Record<ClassId, ClassDef> = {
  warrior: {
    id: 'warrior',
    name: '전사',
    pitch: '체력을 깎아 한 방을 친다',
    play: '체력이 많을수록 세다. 지금 크게 때릴지, 회복을 기다릴지 고른다.',
    nick: '무쇠주먹',
    row: 0,
    base: { hp: 250, mp: 44, atk: 31, def: 9, spd: 10 },
    grow: { hp: 36, mp: 5, atk: 4.6, def: 1.7, spd: 0.8 },
    skills: ['taegeuk', 'double', 'pierce', 'last'],
    mates: ['taoist', 'mage', 'rogue'],
  },
  rogue: {
    id: 'rogue',
    name: '도적',
    pitch: '숨었다가 뒤에서 벤다',
    play: '몸을 숨겨 힘을 모으고 뒷줄부터 끊는다. 체력과 마력을 한꺼번에 터뜨린다.',
    nick: '그림자밟기',
    row: 0,
    base: { hp: 200, mp: 72, atk: 28, def: 6, spd: 15 },
    grow: { hp: 28, mp: 9, atk: 4.2, def: 1.2, spd: 1.1 },
    skills: ['backstab', 'hide', 'dance', 'drain'],
    mates: ['taoist', 'warrior', 'mage'],
  },
  mage: {
    id: 'mage',
    name: '주술사',
    pitch: '마력을 태워 불기둥을 세운다',
    play: '적을 묶고, 마력을 다시 채우고, 모아서 한 번에 쏟아붓는다.',
    nick: '불장난금지',
    row: 1,
    base: { hp: 140, mp: 130, atk: 16, def: 4, spd: 11 },
    grow: { hp: 18, mp: 19, atk: 2.4, def: 0.9, spd: 0.9 },
    skills: ['fire', 'shock', 'mana', 'hell'],
    mates: ['warrior', 'taoist', 'rogue'],
  },
  taoist: {
    id: 'taoist',
    name: '도사',
    pitch: '동료를 살리고 적을 무르게 한다',
    play: '누구를 언제 살릴지 정한다. 적을 쇠약하게 만들면 동료의 한 방이 커진다.',
    nick: '동동주한잔',
    row: 1,
    base: { hp: 160, mp: 120, atk: 17, def: 6, spd: 9 },
    grow: { hp: 21, mp: 17, atk: 2.4, def: 1.1, spd: 0.8 },
    skills: ['heal', 'curse', 'healall', 'vajra'],
    mates: ['warrior', 'rogue', 'mage'],
  },
};

export const CLASS_IDS: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'];
