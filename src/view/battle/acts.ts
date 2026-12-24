import type { ComboId, MobId, MobSkillId, SkillId } from '../../core/types';
import type { Pose } from './Fighter';

// 기술마다 어떻게 움직이고 무슨 소리를 내는지

/**
 * close 다가가서 치기, bolt 날려 보내기, each 대상마다 효과, wide 무리 한가운데에 큰 효과 하나, self 제자리에서 자기에게
 */
export type How = 'close' | 'bolt' | 'each' | 'wide' | 'self';

export interface Act {
  how: How;
  sfx: string;
  /** 치는 자세 */
  pose?: Pose;
  /** 화면 흔들림의 길이와 세기 */
  shake?: [number, number];
  /** 화면이 번쩍이는 빛깔 */
  flash?: [number, number, number];
}

const A = (how: How, sfx: string, more: Omit<Act, 'how' | 'sfx'> = {}): Act => ({ how, sfx, ...more });

export const HERO_ACTS: Record<SkillId, Act> = {
  taegeuk: A('close', 'bigslash', { shake: [220, 0.008] }), double: A('self', 'buff'), pierce: A('close', 'bigslash', { shake: [180, 0.006] }), last: A('close', 'bigslash', { shake: [420, 0.014], flash: [240, 120, 80] }),
  roar: A('self', 'roar', { shake: [360, 0.006] }), quake: A('wide', 'quake', { shake: [620, 0.012] }), oath: A('self', 'buff'), skysplit: A('close', 'bigslash', { shake: [520, 0.014], flash: [250, 230, 150] }),
  backstab: A('close', 'stab'), hide: A('self', 'smoke'), dance: A('close', 'slash2', { shake: [260, 0.008] }), drain: A('each', 'drain'), venom: A('self', 'venom'), smoke: A('each', 'smoke'), vital: A('close', 'stab', { shake: [160, 0.008] }), shadow: A('self', 'shadow'),
  fire: A('bolt', 'fire'), shock: A('each', 'shock'), mana: A('self', 'buff'), hell: A('each', 'bigfire', { shake: [460, 0.01], flash: [240, 130, 40] }), thunder: A('each', 'thunder', { shake: [420, 0.01], flash: [220, 230, 255] }), frost: A('each', 'frost'), ember: A('each', 'fire'), meteor: A('wide', 'meteor', { shake: [760, 0.016], flash: [250, 200, 120] }),
  heal: A('each', 'heal'), curse: A('each', 'curse'), healall: A('each', 'heal'), vajra: A('each', 'buff'), purify: A('each', 'heal'), revive: A('each', 'revive'), might: A('each', 'buff'), judge: A('each', 'holy', { shake: [420, 0.01], flash: [250, 250, 230] }),
};

export const COMBO_ACTS: Record<ComboId, { fx: string; at: 'target' | 'foes' | 'allies' | 'none'; sfx: string; shake?: [number, number]; flash?: [number, number, number] }> = {
  cross: { fx: 'combo_cross', at: 'target', sfx: 'bigslash', shake: [520, 0.016], flash: [250, 240, 200] },
  flamesword: { fx: 'combo_flame', at: 'foes', sfx: 'bigfire', shake: [560, 0.014], flash: [240, 120, 40] },
  bulwark: { fx: 'combo_ward', at: 'allies', sfx: 'holy' },
  // 불꽃은 맞는 자리마다 터진다
  firedance: { fx: 'combo_spark', at: 'none', sfx: 'fire' },
  lifeline: { fx: 'combo_life', at: 'allies', sfx: 'revive' },
  stormcall: { fx: 'combo_storm', at: 'foes', sfx: 'thunder', shake: [700, 0.014], flash: [220, 230, 255] },
};

export const MOB_ACTS: Record<MobSkillId, Act> = {
  kick: A('close', 'blunt'), gust: A('close', 'wind'), leech: A('close', 'drain'), venom: A('close', 'bite'), gnaw: A('close', 'bite'),
  wisp: A('bolt', 'fire'), scratch: A('close', 'claw'), charm: A('each', 'curse'), liver: A('close', 'drain'), sweep: A('each', 'claw'), foxstorm: A('wide', 'bigfire', { shake: [620, 0.012] }), callfox: A('self', 'foxcry'), foxrain: A('each', 'heal'),
  catchfire: A('each', 'fire'), broomsweep: A('wide', 'wind'), merry: A('each', 'buff'), stomp: A('close', 'quake', { shake: [360, 0.012] }),
  facesteal: A('each', 'curse'), wail: A('wide', 'wail'), hairbind: A('each', 'debuff'), shadowclaw: A('close', 'claw'),
  drag: A('each', 'water'), pinch: A('close', 'claw'), latch: A('close', 'bite'),
  lostblow: A('close', 'bigslash', { shake: [200, 0.008] }), loststep: A('close', 'stab'), lostfire: A('bolt', 'fire'), lostheal: A('each', 'heal'),
  gore: A('close', 'blunt', { shake: [160, 0.006] }), rush: A('close', 'rush', { shake: [420, 0.016] }), howl: A('wide', 'roar'),
  nail: A('self', 'smoke'), callrat: A('self', 'squeak'), ratblow: A('close', 'bigslash', { shake: [200, 0.008] }), ratstep: A('close', 'stab'), ratfire: A('bolt', 'fire'), ratheal: A('self', 'heal'),
  club: A('close', 'blunt', { shake: [200, 0.008] }), wrestle: A('close', 'wrestle', { shake: [420, 0.014] }), gold: A('wide', 'coins'), calldokbul: A('self', 'laugh'),
  rope: A('each', 'chain'), deathwind: A('wide', 'wind'), callname: A('each', 'name'),
  waterbite: A('close', 'bite', { shake: [180, 0.008] }), coil: A('each', 'hiss'), tailswipe: A('wide', 'water', { pose: 'tail', shake: [260, 0.008] }), tidal: A('wide', 'wave', { pose: 'cast', shake: [820, 0.016] }), dive: A('self', 'water'), surge: A('wide', 'wave', { shake: [620, 0.014] }), neworb: A('self', 'orb', { pose: 'cast' }),
  devour: A('each', 'iron', { pose: 'eat' }), needles: A('wide', 'iron', { pose: 'cast', shake: [420, 0.008] }), trample: A('close', 'quake', { shake: [420, 0.014] }), inferno: A('wide', 'bigfire', { pose: 'cast', shake: [820, 0.016], flash: [240, 120, 40] }),
};

/** 기본 공격의 소리와 효과. 적어 두지 않은 몹은 할퀸다 */
const BITERS: MobId[] = ['squirrel', 'rabbit', 'rat', 'bat', 'snake', 'xsquirrel', 'xbat', 'turtle', 'imugi'];
const BASHERS: MobId[] = ['broom', 'onefoot', 'egg', 'tusk', 'dokkaebi', 'bulgasari', 'pheasant'];
const BLADES: MobId[] = ['lostwarrior', 'lostrogue', 'lostmage', 'losttaoist', 'reaper'];

export function strikeOf(mob: MobId | undefined, cls: string | undefined): { sfx: string; fx: string } {
  if (cls) return { sfx: cls === 'warrior' ? 'slash' : cls === 'rogue' ? 'slash2' : 'blunt', fx: 'slash' };
  if (!mob) return { sfx: 'claw', fx: 'claw' };
  if (BITERS.includes(mob)) return { sfx: 'bite', fx: 'bite' };
  if (BASHERS.includes(mob)) return { sfx: 'blunt', fx: 'slash' };
  if (BLADES.includes(mob)) return { sfx: 'slash2', fx: 'slash' };
  if (mob === 'dokbul') return { sfx: 'fire', fx: 'ember' };
  return { sfx: 'claw', fx: 'claw' };
}

/** 발밑을 기준으로 놓는 효과와, 그림의 아래 끝이 발바닥에서 내려가는 길이. 나머지는 몸 한가운데에 놓는다 */
export const GROUNDED: Record<string, number> = {
  hellfire: 8, heal: 8, mpup: 8, vajra: 8, shock: 8, curse: 8, quake: 8,
  blood: 4, skysplit: 4, smokescreen: 4, thunder: 4, frost: 4, ember: 4, meteor: 4, purify: 4, revive: 4, might: 4, judgement: 4, shadow: 4,
  combo_flame: 4, combo_ward: 4, combo_storm: 4, broomdust: 4,
  levelup: 14, slam: 14, splash: 11, tidal: 7, inferno: 8, ironrain: 20, coins: 18, healrain: 14,
};

/** 상태가 걸릴 때 띄우는 말. 좋은 것은 초록, 나쁜 것은 보라로 쓴다 */
export const STATUS_TEXT: Record<string, { text: string; good: boolean }> = {
  double: { text: '이중공격', good: true }, hide: { text: '투명', good: true }, curse: { text: '쇠약', good: false }, stun: { text: '마비', good: false }, poison: { text: '중독', good: false }, vajra: { text: '무적', good: true }, charm: { text: '홀림', good: false },
  burn: { text: '화상', good: false }, frost: { text: '느려짐', good: false }, taunt: { text: '호령', good: true }, dodge: { text: '연막', good: true }, vamp: { text: '흡혈', good: true }, venom: { text: '독칼', good: true }, echo: { text: '분신', good: true }, might: { text: '강신', good: true },
  fear: { text: '겁먹음', good: false }, dragged: { text: '끌려 나옴', good: false }, eaten: { text: '무기를 뺏겼다', good: false }, ward: { text: '철옹성', good: true }, broken: { text: '무너짐!', good: false },
};
