import type { ArtId, ClassId, SkillId, SpiritId, StanceId } from '../core/types';
import { fill } from './fill';
import type { Give } from './skills';

/** 승급하며 고르는 갈래 하나. 이름과 몸에 배는 재주가 다르다 */
export interface WayDef {
  name: string;
  art: ArtId;
}

export interface ClassDef {
  id: ClassId;
  name: string;
  /** 게임 속의 모습 */
  animal: string;
  /** 직업 선택 화면의 한 줄 소개 */
  pitch: string;
  /** 이 직업으로 하면 매 턴 무엇을 고민하는지 */
  play: string;
  /** 이 직업인 이웃의 별명 */
  nick: string;
  row: 0 | 1;
  /** 주문으로 싸운다. 무기에 마력이 붙고, 함께 치는 힘을 공격 대신 주문으로 셈한다 */
  caster?: true;
  /** 피할 확률 */
  evade: number;
  /** 적이 남보다 더 노리는 정도 */
  draw?: number;
  base: { hp: number; mp: number; atk: number; def: number; spd: number };
  grow: { hp: number; mp: number; atk: number; def: number; spd: number };
  /** 배우는 차례대로 */
  skills: SkillId[];
  /** 함께할 동료가 합류하는 순서 */
  mates: ClassId[];
  /** 승급 두 번. 그때마다 두 갈래 가운데 하나를 고른다 */
  ranks: [[WayDef, WayDef], [WayDef, WayDef]];
  /** 결말 뒤에 주인공만 한 번 더 하는 승급의 이름과, 그때 배우는 기술 */
  rise: { name: string; skill: SkillId };
}

export const START_LEVEL = 5;
/** 승급할 수 있는 레벨 */
export const RANK_LEVELS = [12, 20] as const;
/** 전투에 들고 갈 수 있는 기술 수 */
export const SLOTS = 4;
/** 결말 뒤에 주인공이 한 번 더 승급하면 체력과 마력과 공격과 고치는 힘이 by만큼 늘고, 들고 가는 기술이 slots개 는다 */
export const RISE = { by: 0.2, slots: 1 };

export const CLASSES: Record<ClassId, ClassDef> = {
  warrior: {
    id: 'warrior',
    name: '전사',
    animal: '삽살개',
    pitch: '체력을 깎아 한 방을 친다',
    play: '체력이 많을수록 세다. 지금 크게 때릴지, 회복을 기다릴지 고른다.',
    nick: '무쇠주먹',
    row: 0,
    evade: 0.03,
    draw: 0.4,
    base: { hp: 250, mp: 44, atk: 31, def: 9, spd: 10 },
    grow: { hp: 36, mp: 5, atk: 4.6, def: 1.7, spd: 0.8 },
    skills: ['taegeuk', 'double', 'pierce', 'last', 'roar', 'quake', 'oath', 'skysplit'],
    mates: ['taoist', 'mage', 'rogue'],
    ranks: [[{ name: '선봉장', art: 'callus' }, { name: '싸움꾼', art: 'riposte' }], [{ name: '대장군', art: 'unyield' }, { name: '맹장', art: 'laststand' }]],
    rise: { name: '상장군', skill: 'rout' },
  },
  rogue: {
    id: 'rogue',
    name: '도적',
    animal: '고양이',
    pitch: '숨었다가 뒤에서 벤다',
    play: '몸을 숨겨 힘을 모으고 뒷줄부터 끊는다. 체력과 마력을 한꺼번에 터뜨린다.',
    nick: '그림자밟기',
    row: 0,
    evade: 0.12,
    base: { hp: 200, mp: 72, atk: 28, def: 6, spd: 15 },
    grow: { hp: 28, mp: 9, atk: 4.2, def: 1.2, spd: 1.1 },
    skills: ['backstab', 'hide', 'dance', 'drain', 'venom', 'smoke', 'vital', 'shadow'],
    mates: ['taoist', 'warrior', 'mage'],
    ranks: [[{ name: '의적', art: 'quickfoot' }, { name: '땅꾼', art: 'contagion' }], [{ name: '무영객', art: 'keeneye' }, { name: '밤손님', art: 'vanish' }]],
    rise: { name: '대도', skill: 'phantom' },
  },
  mage: {
    id: 'mage',
    name: '주술사',
    animal: '너구리',
    pitch: '마력을 태워 불기둥을 세운다',
    play: '적을 묶고, 마력을 다시 채우고, 모아서 한 번에 쏟아붓는다.',
    nick: '불장난금지',
    row: 1,
    caster: true,
    evade: 0.03,
    base: { hp: 140, mp: 130, atk: 16, def: 4, spd: 11 },
    grow: { hp: 18, mp: 19, atk: 2.4, def: 0.9, spd: 0.9 },
    skills: ['fire', 'shock', 'mana', 'hell', 'thunder', 'frost', 'ember', 'meteor'],
    mates: ['warrior', 'taoist', 'rogue'],
    ranks: [[{ name: '술법사', art: 'manaflow' }, { name: '글쟁이', art: 'bloodink' }], [{ name: '대술사', art: 'ember' }, { name: '동장군', art: 'hail' }]],
    rise: { name: '화공', skill: 'dragoneye' },
  },
  taoist: {
    id: 'taoist',
    name: '도사',
    animal: '토끼',
    pitch: '동료를 살리고 적을 무르게 한다',
    play: '누구를 언제 살릴지 정한다. 적을 쇠약하게 만들면 동료의 한 방이 커진다.',
    nick: '동동주한잔',
    row: 1,
    caster: true,
    evade: 0.03,
    base: { hp: 160, mp: 120, atk: 17, def: 6, spd: 9 },
    grow: { hp: 21, mp: 17, atk: 2.4, def: 1.1, spd: 0.8 },
    skills: ['heal', 'curse', 'healall', 'vajra', 'purify', 'revive', 'might', 'judge'],
    mates: ['warrior', 'rogue', 'mage'],
    ranks: [[{ name: '큰도사', art: 'warmth' }, { name: '호랑이 훈장', art: 'cower' }], [{ name: '신선', art: 'care' }, { name: '판관', art: 'karma' }]],
    rise: { name: '산신령', skill: 'favor' },
  },
};

export const CLASS_IDS: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'];
/** 결말 뒤에 한 번 더 승급해야 배우는 기술인지 */
export const isLate = (id: SkillId): boolean => CLASS_IDS.some((c) => CLASSES[c].rise.skill === id);

/** 권하는 짜임 하나. 앞에서부터 배운 것 넷을 끼운다 */
export interface BuildDef {
  name: string;
  desc: string;
  order: SkillId[];
}
const B = (name: string, desc: string, ...order: SkillId[]): BuildDef => ({ name, desc, order });

/**
 * 직업마다 셋. 첫째가 기본이라 동료는 처음에 이대로 끼운다.
 * 셋은 버티는 힘과 빠르기를 서로 맞바꾼다. 고치면 npm run sim으로 앞뒤를 잰다.
 */
export const BUILDS: Record<ClassId, [BuildDef, BuildDef, BuildDef]> = {
  warrior: [
    B('앞장서기', '적의 눈길을 끌고, 때린 만큼 되찾으며 오래 버틴다', 'roar', 'oath', 'double', 'quake', 'skysplit', 'taegeuk', 'pierce', 'last'),
    B('한칼에 걸기', '체력을 걸고 크게 벤다. 도사가 받쳐 주면 더 과감해진다.', 'taegeuk', 'skysplit', 'last', 'oath', 'pierce', 'double', 'quake', 'roar'),
    B('휩쓸기', '앞뒤로 선 적을 한꺼번에 벤다. 주술사가 얼린 적에게 더 세다.', 'quake', 'pierce', 'double', 'oath', 'roar', 'last', 'skysplit', 'taegeuk'),
  ],
  rogue: [
    B('숨어 베기', '숨었다가 등 뒤에서 거듭 벤다. 가장 빨리 끝낸다.', 'backstab', 'hide', 'dance', 'vital', 'shadow', 'venom', 'smoke', 'drain'),
    B('독 바르기', '독을 묻히고 연막으로 버틴다. 주술사가 태우면 독이 터진다.', 'venom', 'backstab', 'shadow', 'smoke', 'dance', 'drain', 'hide', 'vital'),
    B('빨아들이기', '약해진 적을 빨아들여 체력을 불리고 앞에서 버틴다', 'drain', 'smoke', 'dance', 'backstab', 'vital', 'hide', 'venom', 'shadow'),
  ],
  mage: [
    B('몰아 태우기', '마력을 한꺼번에 쏟아붓고 다시 채운다', 'hell', 'meteor', 'mana', 'shock', 'thunder', 'fire', 'ember', 'frost'),
    B('얼려 두기', '묶고 얼려 적의 손발을 늦춘다. 전사가 치면 얼음이 깨진다.', 'frost', 'shock', 'thunder', 'hell', 'fire', 'ember', 'mana', 'meteor'),
    B('불씨 지키기', '불을 붙여 두고 꺼지지 않게 돌본다. 도사의 천벌과 어울린다.', 'ember', 'fire', 'meteor', 'thunder', 'hell', 'mana', 'shock', 'frost'),
  ],
  taoist: [
    B('살려 내기', '쓰러진 사람을 일으키고 모두를 지킨다. 오래 걸려도 잘 버틴다.', 'revive', 'vajra', 'heal', 'healall', 'curse', 'purify', 'might', 'judge'),
    B('북돋기', '동료에게 신을 내리고 적을 무르게 해 모두를 세게 만든다', 'might', 'curse', 'revive', 'heal', 'healall', 'purify', 'vajra', 'judge'),
    B('꾸짖기', '천벌로 적의 자세를 무너뜨려 모두가 크게 치게 한다', 'judge', 'curse', 'revive', 'vajra', 'heal', 'purify', 'healall', 'might'),
  ],
};

export interface ArtDef {
  name: string;
  /** 세기. 뜻은 desc에 적는다 */
  by?: number;
  turns?: number;
  /** 이 자세로 맞을 때 더 막아 내는 몫 */
  eases?: { stance: StanceId; by: number };
  /** 함께 거는 상태. 이 기술에 맞은 적이나, 불을 쓰는 기술에 맞은 적(flame), 적을 쓰러뜨린 나(kill)에게 건다 */
  adds?: { to: SkillId | 'flame' | 'kill'; gives: Give; /** 그 기술의 상태가 이미 걸려 있던 적에게는 덧붙지 않는다 */ fresh?: true };
  /** 선공 자세로 칠 때 더 아프게 때리는 몫 */
  firsts?: number;
  desc: string;
}

/** ticks는 독이 다치게 하는 턴. 거는 턴의 끝까지 친다 */
const A = <D extends ArtDef>(d: D): D => ({ ...d, desc: fill(d.desc, { ...d, ease: d.eases?.by, turns: d.turns ?? d.adds?.gives.turns, ticks: (d.turns ?? 0) + 1 }) });

/** 띠의 신이 나눠 주는 기운. 직업마다 정해져 있다 */
export interface SpiritDef extends ArtDef {
  cls: ClassId;
  icon: string;
}
export const SPIRITS = {
  gallop: A({ cls: 'warrior', icon: 'spirit_gallop', name: '내달린 발굽', by: 0.5, desc: '맹공 자세로 적을 때린 다음 턴에 선공 자세로 때리면 {by%} 더 아프게 때린다. 합격기에는 실리지 않는다.' }),
  snakebite: A({ cls: 'rogue', icon: 'spirit_snakebite', name: '덧나는 이빨', by: 0.9, turns: 3, desc: '기본 공격이나 기술로 때리면 {ticks}턴 동안 중독시킨다. 이미 중독된 적을 맹공 자세로 때리면 독이 그 자리에서 한 번 더 듣는다. 합격기에는 실리지 않는다.' }),
  gustcall: A({ cls: 'mage', icon: 'spirit_gustcall', name: '번갈아 부는 바람', by: 0.2, desc: '앞서 때린 기술과 속성이 다른 기술로 때리면 {by%} 더 아프게 때린다. 속성이 없는 것도 한 속성으로 센다.' }),
  fleece: A({ cls: 'taoist', icon: 'spirit_fleece', name: '포근한 털', by: 0.12, desc: '수비 자세로 있는 동안 곁의 사람들도 {by%} 덜 다친다' }),
  loyal: A({ cls: 'warrior', icon: 'spirit_loyal', name: '의리', by: 0.8, desc: '이번 턴에 동료를 먼저 때린 적을 치면 {by%} 더 아프게 때린다. 합격기에는 실리지 않는다.' }),
  mimicry: A({ cls: 'rogue', icon: 'spirit_mimicry', name: '손버릇 흉내', by: 0.6, desc: '기본 공격이 동료가 마지막으로 쓴 속성을 띠고 {by%} 더 아프다. 아무도 속성을 쓰지 않았으면 그대로다.' }),
  daybreak: A({ cls: 'mage', icon: 'spirit_daybreak', name: '새벽', by: 0.3, turns: 4, desc: '{turns}턴마다 새벽이 온다. 그 턴의 기술은 {by%} 더 아프고 마력이 들지 않는다. 마력을 모두 태우는 기술은 그대로 태우고, 합격기에는 실리지 않는다.' }),
  bighand: A({ cls: 'taoist', icon: 'spirit_bighand', name: '큰손', by: 0.8, desc: '싸울 때 떡과 식혜를 꺼내면 모두에게 돌아간다. 한 사람 몫은 {by%}이고, 혼자면 온전히 듣는다.' }),
  longeye: A({ cls: 'warrior', icon: 'spirit_longeye', name: '잊지 않는 눈', by: 0.25, desc: '지난 턴에 나를 때린 적을 치면 {by%} 더 아프게 때린다. 합격기에는 실리지 않는다.' }),
  skipthree: A({ cls: 'rogue', icon: 'spirit_skipthree', name: '빼먹은 셋', by: 1, firsts: 0.4, desc: '선공 자세로 치면 {firsts%} 더 아프게 때린다. 합격기에는 실리지 않는다. 그 턴이 끝나면 기다리던 기술이 모두 {by}턴 더 빨리 돌아온다.' }),
  cudchew: A({ cls: 'mage', icon: 'spirit_cudchew', name: '되새김', by: 0.8, desc: '기술로 적을 때린 다음 턴에 쉬면, 맞았던 적이 그 피해의 {by%}를 한 번 더 입는다. 별똥별과 합격기는 되새기지 않는다.' }),
  offbeat: A({ cls: 'taoist', icon: 'spirit_offbeat', name: '한 박자 먼저', by: 0.2, desc: '치지 않는 일을 하면, 바로 다음에 나선 동료의 공격이 {by%} 더 아프다. 합격기에는 실리지 않는다.' }),
} satisfies Record<SpiritId, SpiritDef>;
export const SPIRIT_IDS = Object.keys(SPIRITS) as SpiritId[];

/** 승급하면 몸에 배는 재주와, 띠의 신에게서 받은 기운 */
export const ARTS = {
  ...SPIRITS,
  callus: A({ name: '굳은살', eases: { stance: 'guard', by: 0.14 }, desc: '수비 자세로 맞을 때 {ease%}를 더 막아 낸다' }),
  riposte: A({ name: '되갚기', by: 5, eases: { stance: 'counter', by: 0.15 }, desc: '반격 자세로 맞을 때 {ease%}를 더 막아 내고, 한 턴에 {by}번까지 앞줄 모두를 되받아친다' }),
  unyield: A({ name: '불굴', desc: '전투마다 한 번, 쓰러질 피해를 체력 1로 버틴다' }),
  laststand: A({ name: '배수진', by: 0.5, desc: '체력을 거는 기술이 다쳐도 약해지지 않고, 오히려 다칠수록 {by%}까지 더 세진다' }),
  quickfoot: A({ name: '날랜 발', by: 0.08, desc: '{by%} 더 잘 피하고, 전투 첫 턴에 먼저 움직인다' }),
  contagion: A({ name: '번지는 독', by: 2, turns: 3, desc: '독이 {by}겹까지 쌓이고, 중독된 적이 쓰러지면 남은 적에게 옮는다' }),
  keeneye: A({ name: '급소 눈썰미', by: 2, desc: '치명타가 {by}배로 들어간다' }),
  vanish: A({ name: '감쪽같이', adds: { to: 'kill', gives: { status: 'hide', turns: 2 } }, desc: '적을 쓰러뜨리면 {turns}턴 동안 다시 숨는다' }),
  manaflow: A({ name: '마력 순환', by: 0.05, desc: '턴마다 마력이 {by%} 더 돌아온다' }),
  bloodink: A({ name: '혈서', by: 2, desc: '마력이 모자라면 모자란 만큼의 {by}배를 체력으로 낸다. 마력을 모두 태우는 기술에는 듣지 않는다.' }),
  ember: A({ name: '불씨', by: 0.5, adds: { to: 'flame', gives: { status: 'burn', turns: 2 } }, desc: '불을 쓰는 기술이 화상을 남긴다' }),
  hail: A({ name: '우박', adds: { to: 'thunder', gives: { status: 'frost', turns: 1 } }, desc: '벼락에 맞은 적이 다음 턴까지 언다' }),
  warmth: A({ name: '온정', by: 0.4, desc: '고치는 양이 {by%} 늘어난다' }),
  cower: A({ name: '주눅', adds: { to: 'curse', gives: { status: 'fear', turns: 1 }, fresh: true }, desc: '쇠약부에 새로 걸린 적이 다음 턴까지 겁을 먹어 약하게 때린다' }),
  care: A({ name: '보살핌', by: 0.06, desc: '턴이 끝날 때 가장 다친 사람을 {by%}씩 고친다' }),
  karma: A({ name: '인과응보', by: 0.5, desc: '고쳐 준 체력의 {by%}만큼 가장 다친 적이 다친다' }),
} satisfies Record<ArtId, ArtDef>;
