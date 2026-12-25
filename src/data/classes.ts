import type { ArtId, ClassId, SkillId } from '../core/types';

export interface RankDef {
  name: string;
  art: ArtId;
}

export interface ClassDef {
  id: ClassId;
  name: string;
  /** 직업 선택 화면의 한 줄 소개 */
  pitch: string;
  /** 이 직업으로 하면 매 턴 무엇을 고민하는지 */
  play: string;
  /** 이 직업으로 접속한 이용자의 별명 */
  nick: string;
  row: 0 | 1;
  base: { hp: number; mp: number; atk: number; def: number; spd: number };
  grow: { hp: number; mp: number; atk: number; def: number; spd: number };
  /** 배우는 차례대로 */
  skills: SkillId[];
  /** 함께할 동료가 합류하는 순서 */
  mates: ClassId[];
  /** 승급 두 번 */
  ranks: [RankDef, RankDef];
}

export const START_LEVEL = 5;
/** 승급할 수 있는 레벨 */
export const RANK_LEVELS = [12, 20] as const;
/** 전투에 들고 갈 수 있는 기술 수 */
export const SLOTS = 4;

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
    skills: ['taegeuk', 'double', 'pierce', 'last', 'roar', 'quake', 'oath', 'skysplit'],
    mates: ['taoist', 'mage', 'rogue'],
    ranks: [{ name: '선봉장', art: 'callus' }, { name: '대장군', art: 'unyield' }],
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
    skills: ['backstab', 'hide', 'dance', 'drain', 'venom', 'smoke', 'vital', 'shadow'],
    mates: ['taoist', 'warrior', 'mage'],
    ranks: [{ name: '의적', art: 'quickfoot' }, { name: '무영객', art: 'keeneye' }],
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
    skills: ['fire', 'shock', 'mana', 'hell', 'thunder', 'frost', 'ember', 'meteor'],
    mates: ['warrior', 'taoist', 'rogue'],
    ranks: [{ name: '술법사', art: 'manaflow' }, { name: '대술사', art: 'ember' }],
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
    skills: ['heal', 'curse', 'healall', 'vajra', 'purify', 'revive', 'might', 'judge'],
    mates: ['warrior', 'rogue', 'mage'],
    ranks: [{ name: '큰도사', art: 'warmth' }, { name: '신선', art: 'care' }],
  },
};

export const CLASS_IDS: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'];

/** 레벨마다 권하는 네 기술. 동료는 따로 바꿔 주지 않으면 이대로 끼운다 */
export const LOADOUTS: Record<ClassId, [level: number, slots: SkillId[]][]> = {
  warrior: [[12, ['taegeuk', 'pierce', 'last', 'roar']], [15, ['taegeuk', 'pierce', 'quake', 'roar']], [23, ['taegeuk', 'skysplit', 'pierce', 'roar']]],
  rogue: [[19, ['backstab', 'dance', 'drain', 'vital']], [23, ['shadow', 'dance', 'drain', 'vital']]],
  mage: [[12, ['thunder', 'shock', 'mana', 'hell']], [23, ['thunder', 'meteor', 'mana', 'hell']]],
  taoist: [[15, ['heal', 'healall', 'vajra', 'revive']], [19, ['healall', 'vajra', 'revive', 'might']], [23, ['healall', 'judge', 'revive', 'might']]],
};

/** 승급하면 몸에 배는 재주 */
export const ARTS: Record<ArtId, { name: string; desc: string }> = {
  callus: { name: '굳은살', desc: '수비 자세로 맞을 때 더 적게 다친다' },
  unyield: { name: '불굴', desc: '전투마다 한 번, 쓰러질 피해를 체력 1로 버틴다' },
  quickfoot: { name: '날랜 발', desc: '더 잘 피하고, 전투 첫 턴에 먼저 움직인다' },
  keeneye: { name: '급소 눈썰미', desc: '치명타가 두 배로 들어간다' },
  manaflow: { name: '마력 순환', desc: '턴마다 마력이 5% 돌아온다' },
  ember: { name: '불씨', desc: '불을 쓰는 기술이 화상을 남긴다' },
  warmth: { name: '온정', desc: '회복량이 20% 늘어난다' },
  care: { name: '보살핌', desc: '턴이 끝날 때 가장 다친 사람을 조금 고친다' },
};
