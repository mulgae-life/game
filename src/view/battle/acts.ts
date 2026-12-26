import type { ClassId, ComboId, MobId, MobSkillId, SkillId } from '../../core/types';
import type { Rgb } from './Effects';
import type { Pose } from './Fighter';

// 기술마다 어떻게 움직이고 무슨 소리를 내는지

/**
 * close 다가가서 치기, leap 한가운데로 뛰어올라 내려찍기, bolt 날려 보내기,
 * each 대상마다 효과, wide 무리 한가운데에 큰 효과 하나, self 제자리에서 자기에게
 */
export type How = 'close' | 'leap' | 'bolt' | 'each' | 'wide' | 'self';

/** 0 기본 공격, 1 기술, 2 큰 기술, 3 합격기. 무거울수록 앞뒤로 숨을 들이고, 오래 멈추고, 멀리 밀리고, 숫자가 크다 */
export type Weight = 0 | 1 | 2 | 3;

export interface Act {
  how: How;
  /** 때리는 기술이면 가장 크게 울리는 때를 닿는 순간에 맞춘다 */
  sfx: string;
  /** 적지 않으면 1 */
  weight?: Weight;
  /** 그림이 시작될 때 먼저 나는 소리 */
  first?: string;
  /** 치기 전에 쓰는 사람의 몸에 일어나는 효과 */
  rise?: string;
  /** 치는 자세 */
  pose?: Pose;
  /** 화면 흔들림의 길이와 세기 */
  shake?: [number, number];
  /** 화면이 번쩍이는 빛깔 */
  flash?: Rgb;
}

const A = (how: How, sfx: string, more: Omit<Act, 'how' | 'sfx'> = {}): Act => ({ how, sfx, ...more });

export const HERO_ACTS: Record<SkillId, Act> = {
  taegeuk: A('close', 'bigslash', { weight: 2, shake: [260, 0.01] }), double: A('self', 'buff'), pierce: A('close', 'bigslash', { weight: 2, shake: [260, 0.01] }), last: A('close', 'bigslash', { weight: 2, first: 'slash', shake: [420, 0.014], flash: [240, 120, 80] }),
  roar: A('self', 'roar', { shake: [360, 0.006] }), quake: A('leap', 'quake', { shake: [620, 0.012] }), oath: A('close', 'bigslash', { first: 'buff', rise: 'blood', shake: [220, 0.009] }), skysplit: A('close', 'bigslash', { weight: 2, shake: [520, 0.014], flash: [250, 230, 150] }),
  backstab: A('close', 'stab'), hide: A('close', 'stab'), dance: A('close', 'bigslash', { weight: 2, first: 'slash2', shake: [300, 0.01] }), drain: A('each', 'drain', { weight: 2 }), venom: A('self', 'venom'), smoke: A('each', 'smoke'), vital: A('close', 'stab', { shake: [160, 0.008] }), shadow: A('self', 'shadow'),
  fire: A('bolt', 'fire'), shock: A('each', 'shock'), mana: A('bolt', 'fire', { first: 'buff', rise: 'mpup' }), hell: A('each', 'bigfire', { weight: 2, shake: [460, 0.012], flash: [240, 130, 40] }), thunder: A('each', 'thunder', { shake: [420, 0.01], flash: [220, 230, 255] }), frost: A('each', 'frost'), ember: A('each', 'fire'), meteor: A('wide', 'meteor', { weight: 2, shake: [760, 0.016], flash: [250, 200, 120] }),
  heal: A('each', 'heal'), curse: A('each', 'curse'), healall: A('each', 'heal'), vajra: A('each', 'buff'), purify: A('each', 'heal'), revive: A('each', 'revive'), might: A('each', 'buff'), judge: A('each', 'holy', { weight: 2, shake: [420, 0.012], flash: [250, 250, 230] }),
};

export const COMBO_ACTS: Record<ComboId, { fx: string; at: 'target' | 'foes' | 'allies' | 'none'; sfx: string; shake?: [number, number]; flash?: Rgb }> = {
  cross: { fx: 'combo_cross', at: 'target', sfx: 'bigslash', shake: [520, 0.016], flash: [250, 240, 200] },
  flamesword: { fx: 'combo_flame', at: 'foes', sfx: 'bigfire', shake: [560, 0.014], flash: [240, 120, 40] },
  bulwark: { fx: 'combo_ward', at: 'allies', sfx: 'holy' },
  // 불꽃과 벼락은 맞는 자리마다 떨어진다
  firedance: { fx: 'combo_spark', at: 'none', sfx: 'fire' },
  lifeline: { fx: 'combo_life', at: 'allies', sfx: 'revive' },
  stormcall: { fx: 'combo_storm', at: 'foes', sfx: 'thunder', shake: [700, 0.014], flash: [220, 230, 255] },
};

export const MOB_ACTS: Record<MobSkillId, Act> = {
  kick: A('close', 'blunt'), gust: A('close', 'wind'), leech: A('close', 'drain'), venom: A('close', 'bite'), gnaw: A('close', 'bite'),
  wisp: A('bolt', 'fire'), scratch: A('close', 'claw'), charm: A('each', 'curse'), liver: A('close', 'drain'), sweep: A('each', 'claw'), foxstorm: A('wide', 'bigfire', { weight: 2, shake: [620, 0.014], flash: [120, 230, 230] }), callfox: A('self', 'foxcry'), foxrain: A('each', 'heal'),
  catchfire: A('each', 'fire'), broomsweep: A('wide', 'wind'), merry: A('each', 'buff'), stomp: A('close', 'quake', { weight: 2, shake: [360, 0.012] }),
  facesteal: A('each', 'curse'), wail: A('wide', 'wail'), hairbind: A('each', 'debuff'), shadowclaw: A('close', 'claw'),
  drag: A('each', 'water'), pinch: A('close', 'claw'), latch: A('close', 'bite'),
  lostblow: A('close', 'bigslash', { shake: [200, 0.008] }), loststep: A('close', 'stab'), lostfire: A('bolt', 'fire'), lostheal: A('each', 'heal'),
  gore: A('close', 'blunt', { shake: [160, 0.006] }), rush: A('close', 'rush', { weight: 2, shake: [420, 0.016] }), howl: A('wide', 'roar'),
  nail: A('self', 'smoke'), callrat: A('self', 'squeak'), ratblow: A('close', 'bigslash', { weight: 2, shake: [200, 0.008] }), ratstep: A('close', 'stab'), ratfire: A('bolt', 'fire'), ratheal: A('self', 'heal'),
  club: A('close', 'blunt', { shake: [200, 0.008] }), wrestle: A('close', 'wrestle', { weight: 2, shake: [420, 0.014] }), gold: A('wide', 'coins', { shake: [420, 0.008] }), calldokbul: A('self', 'laugh'),
  rope: A('each', 'chain'), deathwind: A('wide', 'wind', { first: 'wail', shake: [600, 0.008] }), callname: A('each', 'name'),
  waterbite: A('close', 'bite', { shake: [180, 0.008] }), coil: A('each', 'hiss', { shake: [300, 0.008] }), tailswipe: A('wide', 'water', { pose: 'tail', shake: [260, 0.008] }), tidal: A('wide', 'wave', { weight: 2, pose: 'cast', shake: [820, 0.016], flash: [150, 220, 220] }), dive: A('self', 'water'), surge: A('wide', 'wave', { weight: 2, shake: [620, 0.014] }), neworb: A('self', 'orb', { pose: 'cast' }),
  devour: A('each', 'iron', { pose: 'eat' }), needles: A('wide', 'iron', { pose: 'cast', shake: [420, 0.008] }), trample: A('close', 'quake', { weight: 2, shake: [420, 0.014] }), inferno: A('wide', 'bigfire', { weight: 2, pose: 'cast', shake: [820, 0.016], flash: [240, 120, 40] }),
};

/** 효과가 실제로 닿는 때(ms). 숫자, 흔들림, 번쩍임, 멈춤, 소리의 가장 큰 순간을 여기에 맞춘다 */
export const IMPACT: Record<string, number> = {
  cut: 68, nick: 60, amulet: 148, bash: 72, slash: 75, claw: 75, bite: 185,
  taegeuk: 338, lastblow: 255, skysplit: 82, bigslash: 147, dance: 433, vital: 147, drain: 275,
  firebolt: 80, hellfire: 252, thunder: 75, frost: 390, ember: 40, meteor: 158, shock: 150, curse: 180, judgement: 88,
  combo_cross: 158, combo_flame: 158, combo_spark: 10, combo_storm: 80,
  slam: 75, quake: 80, gust: 80, broomdust: 145, foxfire: 275, foxstorm: 368, darkclaw: 75, wail: 335, hairbind: 420, splash: 220, roar: 170,
  coins: 310, chain: 390, deathwind: 235, ledger: 240, coil: 335, tidal: 458, devour: 160, ironrain: 300, inferno: 240,
  heal: 220, mpup: 200, vajra: 240, purify: 300, revive: 230, might: 150, healrain: 350, combo_ward: 190, combo_life: 190,
};

/** 기본 공격 */
export interface Blow {
  /** cast는 제자리에서 상대 몸에 바로 터뜨린다 */
  how: 'close' | 'bolt' | 'cast';
  fx: string;
  sfx: string;
  rate?: number;
  volume?: number;
  /** 두 번 그을 때, 둘째로 긋기까지 걸리는 시간(ms) */
  again?: number;
  /** 맞는 순간의 멈춤(ms) */
  stop: number;
}

const HERO_BLOWS: Record<ClassId, Blow> = {
  warrior: { how: 'close', fx: 'cut', sfx: 'slash', stop: 45 },
  rogue: { how: 'close', fx: 'nick', sfx: 'slash2', rate: 1.35, again: 90, stop: 25 },
  mage: { how: 'bolt', fx: 'firebolt', sfx: 'fire', volume: 0.6, stop: 30 },
  taoist: { how: 'cast', fx: 'amulet', sfx: 'holy', rate: 1.4, volume: 0.45, stop: 30 },
};
/** 주인과 여의주마다 다른 연출. 적지 않은 것은 누구나 같은 것을 쓴다 */
export interface Flair {
  /** 큰 기술을 쓸 때 모이는 기운의 빛깔 */
  aura?: number;
  /** 몸에서 튀는 불티 */
  spark?: string;
  /** 기를 모을 때 내는 소리 */
  growl?: string;
  /** 자세가 무너졌을 때 뜨는 말과 주저앉는 자세 */
  broken?: { word?: string; pose?: Pose };
  /** 쓰러지며 터지는 빛깔과 그 뒤의 그림 */
  burst?: number;
  last?: string;
}
export const FLAIR: Partial<Record<MobId, Flair>> = {
  tusk: { growl: 'snort', last: 'slam' },
  ratlord: { last: 'smokescreen' },
  gumiho: { aura: 0x88f0f0, spark: 'foxfire', burst: 0xa8f4f4, last: 'foxstorm' },
  dokkaebi: { broken: { pose: 'fall' }, last: 'coins' },
  reaper: { aura: 0xd0b0f0, broken: { word: '붓을 놓았다!' }, last: 'deathwind' },
  imugi: { aura: 0x90c8ff, burst: 0xa8d0ff, last: 'splash' },
  orb: { aura: 0x90c8ff },
  bulgasari: { spark: 'ember', last: 'coins' },
};
export const flairOf = ({ mob }: { mob?: MobId }): Flair => (mob && FLAIR[mob]) || {};

/** 별명이 지워진 이용자들은 옛 직업대로 싸운다 */
const LOST: Partial<Record<MobId, ClassId>> = { lostwarrior: 'warrior', lostrogue: 'rogue', lostmage: 'mage', losttaoist: 'taoist' };
const BITERS: MobId[] = ['squirrel', 'rabbit', 'rat', 'bat', 'snake', 'xsquirrel', 'xbat', 'turtle', 'imugi'];
const BASHERS: MobId[] = ['broom', 'onefoot', 'egg', 'tusk', 'dokkaebi', 'bulgasari', 'pheasant'];

/** cls는 직업. 얼굴을 훔친 적은 훔친 얼굴의 직업이다. 적어 두지 않은 몹은 할퀸다 */
export function strikeOf(mob: MobId | undefined, cls: ClassId | undefined): Blow {
  const as = cls ?? (mob && LOST[mob]);
  if (as) return HERO_BLOWS[as];
  const near = (fx: string, sfx: string): Blow => ({ how: 'close', fx, sfx, stop: 30 });
  if (mob && BITERS.includes(mob)) return near('bite', 'bite');
  if (mob && BASHERS.includes(mob)) return near('bash', 'blunt');
  if (mob === 'reaper') return near('slash', 'slash');
  return mob === 'dokbul' ? near('ember', 'fire') : near('claw', 'claw');
}

/** 발밑을 기준으로 놓는 효과와, 그림의 아래 끝이 발바닥에서 내려가는 길이. 나머지는 몸 한가운데에 놓는다 */
export const GROUNDED: Record<string, number> = {
  hellfire: 8, heal: 14, mpup: 8, vajra: 8, shock: 8, curse: 8, quake: 8,
  blood: 4, skysplit: 4, smokescreen: 4, thunder: 4, frost: 4, ember: 4, meteor: 4, purify: 4, revive: 4, might: 4, judgement: 4, shadow: 4,
  combo_flame: 4, combo_ward: 4, combo_storm: 4, broomdust: 4,
  levelup: 14, slam: 14, splash: 11, tidal: 7, inferno: 8, ironrain: 20, coins: 18, healrain: 14, burst: 8,
};
