import type { ClassId, ComboId, MobSkillId, SkillId, StanceId, StatusId } from '../core/types';

/**
 * 기술 이름은 고사성어, 불교·무협의 일반 용어, 평범한 낱말로만 짓는다.
 * 공개 페이지에 올리므로 특정 게임에만 있는 고유 이름은 쓰지 않는다.
 */
export interface SkillDef {
  id: SkillId;
  cls: ClassId;
  name: string;
  /** 배우는 레벨 */
  learn: number;
  /** fallen은 쓰러진 동료, foes는 적 모두 */
  target: 'enemy' | 'foes' | 'ally' | 'fallen' | 'self' | 'allies';
  /** near는 앞줄이 살아 있는 동안 뒷줄에 닿지 않는다 */
  reach: 'near' | 'any';
  mp: number;
  /** 마력을 모두 쓰는 기술. 이때 mp는 필요한 최소치다 */
  allMp?: boolean;
  /** 현재 체력에서 깎는 비율 */
  hpCost?: number;
  /** 다시 쓸 때까지 기다리는 턴 */
  wait: number;
  /** 누구보다 먼저 걸리는 기술 */
  swift?: boolean;
  icon: string;
  fx: string;
  desc: string;
}

type Raw = Omit<SkillDef, 'id' | 'icon'>;
const S = (id: SkillId, d: Raw): SkillDef => ({ id, icon: `sk_${id}`, ...d });

export const SKILLS: Record<SkillId, SkillDef> = {
  taegeuk: S('taegeuk', { cls: 'warrior', name: '건곤일척', learn: 5, target: 'enemy', reach: 'near', mp: 6, hpCost: 0.66, wait: 2, fx: 'taegeuk', desc: '체력 66%를 써서 지금 체력만큼 때린다' }),
  double: S('double', { cls: 'warrior', name: '이중공격', learn: 5, target: 'self', reach: 'any', mp: 8, wait: 5, fx: 'mpup', desc: '4턴 동안 기본 공격을 두 번 한다' }),
  pierce: S('pierce', { cls: 'warrior', name: '어검술', learn: 7, target: 'enemy', reach: 'near', mp: 8, hpCost: 0.5, wait: 4, fx: 'bigslash', desc: '체력 50%를 써서 앞뒤로 선 적을 함께 꿰뚫는다' }),
  last: S('last', { cls: 'warrior', name: '동귀어진', learn: 9, target: 'enemy', reach: 'near', mp: 12, hpCost: 1, wait: 6, fx: 'lastblow', desc: '체력 10을 남기고 모두 걸어 두 배로 때린다' }),
  roar: S('roar', { cls: 'warrior', name: '호령', learn: 12, target: 'self', reach: 'any', mp: 10, wait: 4, swift: true, fx: 'roar', desc: '먼저 외쳐 2턴 동안 적이 나만 노리게 한다. 그동안 덜 다친다' }),
  quake: S('quake', { cls: 'warrior', name: '땅울림', learn: 15, target: 'foes', reach: 'any', mp: 16, wait: 3, fx: 'quake', desc: '땅을 내리쳐 적 모두를 때린다' }),
  oath: S('oath', { cls: 'warrior', name: '피의맹세', learn: 19, target: 'self', reach: 'any', mp: 12, hpCost: 0.2, wait: 6, fx: 'blood', desc: '체력 20%를 내고, 4턴 동안 준 피해의 35%를 되찾는다' }),
  skysplit: S('skysplit', { cls: 'warrior', name: '하늘베기', learn: 23, target: 'enemy', reach: 'near', mp: 30, wait: 6, fx: 'skysplit', desc: '체력을 깎지 않고 하늘을 가르듯 크게 벤다' }),

  backstab: S('backstab', { cls: 'rogue', name: '월영보', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 1, fx: 'slash', desc: '뒷줄까지 넘어가 등 뒤에서 두 배로 벤다' }),
  hide: S('hide', { cls: 'rogue', name: '투명', learn: 5, target: 'self', reach: 'any', mp: 12, wait: 4, fx: 'smoke', desc: '3턴 동안 적이 따로 노리지 못한다. 다음 기본 공격이나 월영보가 세 배가 된다' }),
  dance: S('dance', { cls: 'rogue', name: '회심검무', learn: 7, target: 'enemy', reach: 'near', mp: 20, allMp: true, hpCost: 0.5, wait: 4, fx: 'dance', desc: '체력 50%와 마력 전부를 써서 둘을 합친 만큼 벤다' }),
  drain: S('drain', { cls: 'rogue', name: '흡기공', learn: 9, target: 'enemy', reach: 'any', mp: 14, wait: 4, fx: 'drain', desc: '체력 40% 이하인 적을 빨아들여 내 체력을 두 배까지 불린다' }),
  venom: S('venom', { cls: 'rogue', name: '독칼', learn: 12, target: 'self', reach: 'any', mp: 10, wait: 5, fx: 'venom', desc: '4턴 동안 기본 공격과 월영보에 독이 묻는다' }),
  smoke: S('smoke', { cls: 'rogue', name: '연막', learn: 15, target: 'allies', reach: 'any', mp: 18, wait: 5, swift: true, fx: 'smokescreen', desc: '먼저 터뜨려 2턴 동안 모두가 공격을 훨씬 잘 피한다' }),
  vital: S('vital', { cls: 'rogue', name: '급소베기', learn: 19, target: 'enemy', reach: 'any', mp: 14, wait: 3, fx: 'vital', desc: '반드시 치명타로 벤다. 적이 모으던 기도 끊는다' }),
  shadow: S('shadow', { cls: 'rogue', name: '분신술', learn: 23, target: 'self', reach: 'any', mp: 30, wait: 7, fx: 'shadow', desc: '3턴 동안 공격과 기술이 절반 힘으로 한 번 더 나간다' }),

  fire: S('fire', { cls: 'mage', name: '화염부', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 0, fx: 'firebolt', desc: '어느 줄이든 적 하나를 태운다' }),
  shock: S('shock', { cls: 'mage', name: '마비', learn: 5, target: 'enemy', reach: 'any', mp: 12, wait: 3, fx: 'shock', desc: '적 하나를 다음 턴까지 묶는다. 모으던 기도 끊는다' }),
  mana: S('mana', { cls: 'mage', name: '운기', learn: 7, target: 'self', reach: 'any', mp: 0, hpCost: 0.4, wait: 4, fx: 'mpup', desc: '체력 40%를 써서 마력을 가득 채운다' }),
  hell: S('hell', { cls: 'mage', name: '지옥업화', learn: 9, target: 'enemy', reach: 'any', mp: 40, allMp: true, wait: 3, fx: 'hellfire', desc: '마력을 모두 태워 그 1.5배로 때린다' }),
  thunder: S('thunder', { cls: 'mage', name: '벼락', learn: 12, target: 'foes', reach: 'any', mp: 26, wait: 2, fx: 'thunder', desc: '적 모두에게 벼락을 떨어뜨린다' }),
  frost: S('frost', { cls: 'mage', name: '서릿발', learn: 15, target: 'enemy', reach: 'any', mp: 16, wait: 2, fx: 'frost', desc: '적을 얼려 2턴 동안 맨 나중에 움직이고 피하지 못하게 한다' }),
  ember: S('ember', { cls: 'mage', name: '잔불', learn: 19, target: 'enemy', reach: 'any', mp: 14, wait: 1, fx: 'ember', desc: '4턴 동안 꺼지지 않는 불을 붙인다' }),
  meteor: S('meteor', { cls: 'mage', name: '별똥별', learn: 23, target: 'foes', reach: 'any', mp: 45, wait: 5, fx: 'meteor', desc: '다음 턴이 끝날 때 적 모두에게 별이 떨어진다' }),

  heal: S('heal', { cls: 'taoist', name: '기원', learn: 5, target: 'ally', reach: 'any', mp: 15, wait: 0, fx: 'heal', desc: '동료 하나의 체력을 크게 채운다' }),
  curse: S('curse', { cls: 'taoist', name: '쇠약부', learn: 5, target: 'enemy', reach: 'any', mp: 12, wait: 0, fx: 'curse', desc: '5턴 동안 적 하나가 받는 피해를 30% 늘린다' }),
  healall: S('healall', { cls: 'taoist', name: '대기원', learn: 7, target: 'allies', reach: 'any', mp: 36, wait: 2, fx: 'heal', desc: '모두의 체력을 채운다' }),
  vajra: S('vajra', { cls: 'taoist', name: '금강불괴', learn: 9, target: 'allies', reach: 'any', mp: 26, wait: 5, swift: true, fx: 'vajra', desc: '이번 턴 동안 모두가 다치지 않는다. 가장 먼저 걸린다' }),
  purify: S('purify', { cls: 'taoist', name: '정화', learn: 12, target: 'ally', reach: 'any', mp: 12, wait: 1, fx: 'purify', desc: '동료 하나의 나쁜 상태를 씻어 내고 체력을 조금 채운다' }),
  revive: S('revive', { cls: 'taoist', name: '소생', learn: 15, target: 'fallen', reach: 'any', mp: 34, wait: 4, fx: 'revive', desc: '쓰러진 동료를 체력 40%로 일으킨다' }),
  might: S('might', { cls: 'taoist', name: '강신', learn: 19, target: 'ally', reach: 'any', mp: 18, wait: 3, fx: 'might', desc: '3턴 동안 동료 하나가 주는 피해를 40% 늘린다' }),
  judge: S('judge', { cls: 'taoist', name: '천벌', learn: 23, target: 'enemy', reach: 'any', mp: 36, wait: 4, fx: 'judgement', desc: '하늘의 빛으로 때리고 적의 자세를 무너뜨린다' }),
};

export const MASTERY_NAMES = ['', '', '숙련', '통달', '극의'] as const;

// ───────── 합격기 ─────────

export interface ComboDef {
  id: ComboId;
  pair: [ClassId, ClassId];
  name: string;
  target: 'enemy' | 'foes' | 'allies';
  icon: string;
  desc: string;
}

export const COMBOS: Record<ComboId, ComboDef> = {
  cross: { id: 'cross', pair: ['warrior', 'rogue'], name: '십자베기', target: 'enemy', icon: 'cb_cross', desc: '앞뒤에서 함께 베어 적 하나를 크게 가른다. 적의 자세도 방어도 소용없다' },
  flamesword: { id: 'flamesword', pair: ['warrior', 'mage'], name: '불칼', target: 'foes', icon: 'cb_flamesword', desc: '불붙은 칼로 적 모두를 휩쓸고 화상을 남긴다. 적이 적을수록 세다' },
  bulwark: { id: 'bulwark', pair: ['warrior', 'taoist'], name: '철옹성', target: 'allies', icon: 'cb_bulwark', desc: '모두 체력을 절반 채우고, 3턴 동안 받는 피해가 절반이 된다' },
  firedance: { id: 'firedance', pair: ['rogue', 'mage'], name: '불꽃놀이', target: 'foes', icon: 'cb_firedance', desc: '적들 사이로 불꽃이 여덟 번 터진다' },
  lifeline: { id: 'lifeline', pair: ['rogue', 'taoist'], name: '명줄잇기', target: 'allies', icon: 'cb_lifeline', desc: '쓰러진 동료를 모두 일으키고, 체력을 채우고, 나쁜 상태를 씻는다' },
  stormcall: { id: 'stormcall', pair: ['mage', 'taoist'], name: '천둥기도', target: 'foes', icon: 'cb_stormcall', desc: '적 모두에게 벼락을 내리고 쇠약하게 만든다. 모으던 기도 끊는다. 적이 적을수록 세다' },
};

export function comboOf(a: ClassId, b: ClassId): ComboDef {
  const c = Object.values(COMBOS).find((x) => x.pair.includes(a) && x.pair.includes(b));
  if (!c || a === b) throw new Error(`합격기가 없는 짝입니다: ${a}, ${b}`);
  return c;
}

// ───────── 적의 기술 ─────────

export interface MobSkillDef {
  name: string;
  fx: string;
  /** mates는 자기편 모두, self는 자기 */
  reach: 'near' | 'any' | 'front' | 'all' | 'mates' | 'self';
  power: number;
  /** 맞은 사람에게 거는 상태 */
  gives?: { status: StatusId; turns: number; chance: number };
  /** 준 피해에 견준 회복 비율 */
  drain?: number;
  /** 자기편의 최대 체력에 견준 회복 비율 */
  heal?: number;
}

export const MOB_SKILLS: Record<MobSkillId, MobSkillDef> = {
  kick: { name: '뒷발차기', fx: 'slash', reach: 'near', power: 1.5 },
  gust: { name: '홰치기', fx: 'gust', reach: 'near', power: 1.2 },
  leech: { name: '피 빨기', fx: 'bite', reach: 'any', power: 1.1, drain: 0.5 },
  venom: { name: '독니', fx: 'bite', reach: 'near', power: 0.9, gives: { status: 'poison', turns: 3, chance: 1 } },
  gnaw: { name: '갉기', fx: 'bite', reach: 'near', power: 1.3 },
  wisp: { name: '여우불', fx: 'foxfire', reach: 'any', power: 1.15 },
  scratch: { name: '할퀴기', fx: 'claw', reach: 'near', power: 1.35 },
  charm: { name: '홀리기', fx: 'curse', reach: 'any', power: 0, gives: { status: 'charm', turns: 1, chance: 0.7 } },
  liver: { name: '기운 빼먹기', fx: 'drain', reach: 'any', power: 1.5, drain: 1.5 },
  sweep: { name: '아홉 꼬리', fx: 'slash', reach: 'front', power: 1.05 },
  foxstorm: { name: '여우불 난무', fx: 'foxstorm', reach: 'all', power: 2.5 },
  callfox: { name: '부르는 소리', fx: 'poof', reach: 'self', power: 0 },
  foxrain: { name: '여우비', fx: 'healrain', reach: 'mates', power: 0, heal: 0.14 },

  catchfire: { name: '옮겨붙기', fx: 'ember', reach: 'any', power: 0.85, gives: { status: 'burn', turns: 3, chance: 0.8 } },
  broomsweep: { name: '쓸어치기', fx: 'broomdust', reach: 'front', power: 0.75 },
  merry: { name: '덩실덩실', fx: 'mpup', reach: 'mates', power: 0, gives: { status: 'might', turns: 1, chance: 1 } },
  stomp: { name: '내리찍기', fx: 'slam', reach: 'near', power: 2.3 },

  facesteal: { name: '얼굴 훔치기', fx: 'curse', reach: 'any', power: 0.95, gives: { status: 'fear', turns: 2, chance: 0.7 } },
  wail: { name: '곡소리', fx: 'wail', reach: 'all', power: 0.5, gives: { status: 'fear', turns: 1, chance: 0.35 } },
  hairbind: { name: '머리카락 감기', fx: 'hairbind', reach: 'any', power: 0.8, gives: { status: 'frost', turns: 2, chance: 0.7 } },
  shadowclaw: { name: '어둠 할퀴기', fx: 'darkclaw', reach: 'near', power: 1.15 },

  drag: { name: '끌어당기기', fx: 'splash', reach: 'any', power: 0.85 },
  pinch: { name: '집게 조르기', fx: 'claw', reach: 'near', power: 1.2, gives: { status: 'frost', turns: 1, chance: 0.6 } },
  latch: { name: '물고 늘어지기', fx: 'bite', reach: 'near', power: 1.1, gives: { status: 'stun', turns: 1, chance: 0.3 } },

  lostblow: { name: '건곤일척', fx: 'taegeuk', reach: 'near', power: 1.9 },
  loststep: { name: '월영보', fx: 'slash', reach: 'any', power: 1.4 },
  lostfire: { name: '화염부', fx: 'firebolt', reach: 'any', power: 1.2 },
  lostheal: { name: '기원', fx: 'heal', reach: 'mates', power: 0, heal: 0.12 },

  gore: { name: '들이받기', fx: 'slam', reach: 'near', power: 1.35 },
  rush: { name: '돌진', fx: 'slam', reach: 'near', power: 2.9 },
  howl: { name: '울부짖기', fx: 'roar', reach: 'all', power: 0.6 },

  nail: { name: '손톱 삼키기', fx: 'poof', reach: 'self', power: 0 },
  callrat: { name: '새끼 부르기', fx: 'poof', reach: 'self', power: 0 },
  ratblow: { name: '흉내 낸 건곤일척', fx: 'taegeuk', reach: 'near', power: 2.1 },
  ratstep: { name: '흉내 낸 월영보', fx: 'slash', reach: 'any', power: 1.7 },
  ratfire: { name: '흉내 낸 화염부', fx: 'firebolt', reach: 'any', power: 1.4 },
  ratheal: { name: '흉내 낸 기원', fx: 'heal', reach: 'self', power: 0, heal: 0.07 },

  club: { name: '방망이질', fx: 'slam', reach: 'near', power: 1.55 },
  wrestle: { name: '씨름 한판', fx: 'slam', reach: 'any', power: 1.9 },
  gold: { name: '금 나와라 뚝딱', fx: 'coins', reach: 'all', power: 0.8 },
  calldokbul: { name: '도깨비불 부르기', fx: 'poof', reach: 'self', power: 0 },

  rope: { name: '포승줄', fx: 'chain', reach: 'any', power: 1.05, gives: { status: 'stun', turns: 1, chance: 0.35 } },
  deathwind: { name: '저승 바람', fx: 'deathwind', reach: 'all', power: 0.9 },
  callname: { name: '이름 부르기', fx: 'ledger', reach: 'any', power: 0 },

  waterbite: { name: '물어뜯기', fx: 'bite', reach: 'near', power: 1.5 },
  coil: { name: '몸 조이기', fx: 'coil', reach: 'any', power: 0.95, gives: { status: 'stun', turns: 1, chance: 0.6 } },
  tailswipe: { name: '꼬리치기', fx: 'splash', reach: 'front', power: 1.1 },
  tidal: { name: '해일', fx: 'tidal', reach: 'all', power: 2.6 },
  dive: { name: '물속으로', fx: 'splash', reach: 'self', power: 0 },
  surge: { name: '솟구치기', fx: 'tidal', reach: 'all', power: 1.35 },
  neworb: { name: '여의주 빚기', fx: 'orbglow', reach: 'self', power: 0 },

  devour: { name: '쇠 삼키기', fx: 'devour', reach: 'any', power: 0.8, gives: { status: 'eaten', turns: 3, chance: 1 } },
  needles: { name: '쇠바늘 비', fx: 'ironrain', reach: 'all', power: 1.05 },
  trample: { name: '짓밟기', fx: 'quake', reach: 'near', power: 1.8 },
  inferno: { name: '달궈진 숨', fx: 'inferno', reach: 'all', power: 2.4, gives: { status: 'burn', turns: 2, chance: 0.5 } },
};

// ───────── 자세 ─────────

export interface StanceDef {
  id: StanceId;
  name: string;
  icon: string;
  /** 주는 피해 배율 */
  deal: number;
  /** 받는 피해 배율 */
  take: number;
  /** 행동 순서 보정 */
  order: number;
  desc: string;
}

export const STANCES: Record<StanceId, StanceDef> = {
  normal: { id: 'normal', name: '보통', icon: 'st_normal', deal: 1, take: 1, order: 0, desc: '치우치지 않는다' },
  assault: { id: 'assault', name: '맹공', icon: 'st_assault', deal: 1.25, take: 1.25, order: 0, desc: '더 세게 때리고 더 아프게 맞는다' },
  guard: { id: 'guard', name: '수비', icon: 'st_guard', deal: 0.6, take: 0.5, order: -1000, desc: '절반만 맞는 대신 약하게 때리고 늦게 움직인다' },
  first: { id: 'first', name: '선공', icon: 'st_first', deal: 0.9, take: 1.15, order: 1000, desc: '먼저 움직이고 빈틈을 보인다' },
  counter: { id: 'counter', name: '반격', icon: 'st_counter', deal: 1, take: 0.85, order: -2000, desc: '기다렸다가 맞는 순간 되받아친다' },
};

export const STANCE_IDS: StanceId[] = ['normal', 'assault', 'guard', 'first', 'counter'];
