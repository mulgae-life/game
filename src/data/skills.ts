import type { ClassId, ComboId, Elem, ItemId, MobId, MobSkillId, SkillId, StanceId, StatusId } from '../core/types';
import { DEN_SKILLS } from './dens';
import { HELP_SKILLS } from './helps';
import { fill } from './fill';
import { gap, statusOf } from './status';

/** 때리는 힘. 적은 것에 배율을 곱해 모두 더한다 */
export interface Blow {
  /** 공격 */
  atk?: number;
  /** 주문의 힘. 공격에 마력을 조금 보탠 것 */
  spell?: number;
  /** 지금 체력 */
  hp?: number;
  /** 지금 마력 */
  mp?: number;
  /** 최대 체력 */
  maxHp?: number;
  /** 방어도를 무시한다 */
  raw?: boolean;
  /** 기술의 성질. 몹마다 잘 듣는 것과 안 듣는 것이 다르다 */
  elem?: Elem;
  /** 반드시 치명타 */
  crit?: boolean;
  /** 숨어 있다가 칠 때 곱하는 배율 */
  hidden?: number;
}

/** 성질의 이름 */
export const ELEMS: Record<Elem, string> = { fire: '불', ice: '얼음', bolt: '번개', venom: '독' };

/** 거는 상태와 턴. each는 숙련이 오를 때마다, ripe는 통달부터 느는 턴이다 */
export interface Give {
  status: StatusId;
  turns: number;
  each?: number;
  ripe?: number;
}

/** 이 단계부터 오래가는 기술이 한 턴 더 간다 */
export const RIPE = 3;
export const givenTurns = (g: Give, lv: number): number => g.turns + (g.each ?? 0) * (lv - 1) + (lv >= RIPE ? (g.ripe ?? 0) : 0);
/** 숙련이 오르면 위력에 곱하는 배율과 드는 값에 곱하는 배율 */
export const masteryBoost = (lv: number): number => 1 + 0.12 * (lv - 1);
export const thrift = (lv: number): number => 1 - 0.1 * (lv - 1);

/** 턴마다 입히는 피해 */
export interface Sting {
  status: 'burn' | 'poison';
  turns: number;
  blow: Blow;
}

/**
 * 기술 이름은 고사성어, 불교·무협의 일반 용어, 평범한 낱말로만 짓는다.
 * 공개 페이지에 올리므로 특정 게임에만 있는 고유 이름은 쓰지 않는다.
 * 여기에 적은 수치를 규칙과 동료의 판단과 설명서가 함께 읽는다.
 */
export interface SkillDef {
  id: SkillId;
  cls: ClassId;
  name: string;
  /** 배우는 레벨. 드는 마력은 이 레벨부터 는다. 결말 뒤에 승급하며 배우는 것은 레벨이 차도 저절로 배우지 않는다 */
  learn: number;
  /** fallen은 쓰러진 동료, foes는 적 모두 */
  target: 'enemy' | 'foes' | 'ally' | 'fallen' | 'self' | 'allies';
  /** near는 앞줄이 살아 있는 동안 뒷줄에 닿지 않는다 */
  reach: 'near' | 'any';
  mp: number;
  /** 지금 마력에서 태우는 비율. 이때 mp는 필요한 최소치다 */
  mpShare?: number;
  /** 현재 체력에서 깎는 비율. 1이면 조금만 남기고 모두 건다 */
  hpCost?: number;
  /** 다시 쓸 때까지 기다리는 턴 */
  wait: number;
  /** 필살기. 건 체력을 이 기술로는 되찾지 못해, 다시 쓰려면 누가 채워 주어야 한다 */
  finisher?: boolean;
  /** 마력이 최대치의 이만큼은 있어야 쓴다 */
  least?: number;
  /** 누구보다 먼저 걸리는 기술 */
  swift?: boolean;
  blow?: Blow;
  /** 쓰러뜨리면 멈추지 않고, 남은 적 가운데 가장 약한 것을 같은 힘으로 이어 벤다 */
  chains?: true;
  /** 고른 적부터 차례로 옮겨 다니며 이만큼 나눠 친다. 남은 적이 하나면 모두 그 적에게 간다 */
  roams?: number;
  /** 맞는 적에게 걸린 것마다 by만큼 더 세지고, 맞히면 그것들이 사라진다 */
  bursts?: { of: readonly StatusId[]; by: number };
  /** 이 기술로 상태가 걸린 사람을 때린 적에게 떨어지는 벼락의 힘 */
  smites?: Blow;
  /** 겨눈 적 말고 뒷줄에 선 적에게도 들어가는 힘 */
  through?: Blow;
  /** 맞은 적이 턴마다 입는 피해 */
  sting?: Sting;
  /** 칼에 발라 두는 것. 기본 공격이나 coats가 붙은 기술에 맞은 적이 턴마다 다친다 */
  coat?: Sting;
  /** 대상에게 거는 상태 */
  gives?: Give;
  /** 상태를 대상이 아니라 제 몸에 건다. first면 치기 전에 걸어 이번 한 방부터 덕을 보고, last면 친 뒤에 건다 */
  own?: 'first' | 'last';
  /** 고른 적을 곧바로 기본 공격으로 친다 */
  follows?: boolean;
  /** 채우는 체력. 레벨마다 level만큼 는다 */
  mend?: { base: number; level: number };
  /** 쓰러진 사람을 일으킬 때의 체력 비율 */
  raise?: number;
  /** 마력을 최대치의 이만큼 채운다 */
  refills?: number;
  /** 다른 사람에게 쓰면 그 사람의 마력도 최대치의 이만큼 채운다. 제 마력을 불리는 고리가 되지 않게 저에게는 듣지 않는다 */
  pours?: number;
  /** 나쁜 상태를 씻어 낸다 */
  washes?: boolean;
  /** 체력이 이 비율 이하인 적에게만 쓴다. 주인에게는 통하지 않는다 */
  prey?: number;
  /** 남은 체력을 모두 빼앗아 내 체력을 최대치의 이 배까지 불린다 */
  feasts?: number;
  /** 모으던 기를 끊는다 */
  cuts?: boolean;
  /** 땅을 흔든다. 땅속에 숨은 적을 끌어내고, 떠 있는 적에게는 닿지 않는다 */
  shakes?: boolean;
  /** 다음 턴이 끝날 때 떨어진다 */
  later?: boolean;
  /** 등 뒤로 넘어가 칼로 벤다. 근접 공격의 연출로 보여 주고, 칼에 바른 독도 묻는다 */
  coats?: boolean;
  /** 숨어 있던 것이 드러난다 */
  shows?: boolean;
  icon: string;
  fx: string;
  /** 처음 배웠을 때의 설명 */
  desc: string;
  /** 숙련에 따라 달라지는 턴과 비율로 다시 쓴 설명 */
  tell(lv: number): string;
}

/** 배운 뒤로 레벨이 하나 오를 때마다 드는 마력이 느는 몫. 최대 마력이 늘어도 아껴 쓰게 한다 */
export const MP_GROWTH = 0.08;

/** 거는 체력의 비율. 마력이 들지 않는 기술은 숙련하면 마력 대신 체력을 덜 쓴다 */
export const costAt = ({ mp, hpCost = 0 }: Pick<SkillDef, 'mp' | 'hpCost'>, lv: number): number => hpCost * (mp === 0 ? thrift(lv) : 1);

/** 쓰러진 사람을 일으킬 때 채우는 체력의 비율 */
export const raisedAt = ({ raise = 0 }: Pick<SkillDef, 'raise'>, lv: number): number => raise * masteryBoost(lv);

/** 설명에 적는 턴. 먼저 걸리는 기술은 이번 턴까지, 턴마다 입히는 피해는 이번 턴 끝까지 친다 */
const shownTurns = (d: Raw, lv: number): number | undefined => (d.gives ? givenTurns(d.gives, lv) + (d.swift || d.own ? 1 : 0) : d.sting ? d.sting.turns + 1 : undefined);

/** 거는 상태의 세기. 설명에 함께 적는다 */
const effect = (s: StatusId): { hits?: number; by?: number; deals?: number; takes?: number } => {
  const { hits, by, deals, takes } = statusOf(s);
  return { hits, by, deals: gap(deals), takes: gap(takes) };
};

type Raw = Omit<SkillDef, 'id' | 'icon' | 'tell'>;
const S = (id: SkillId, d: Raw): SkillDef => {
  const tell = (lv: number): string => fill(d.desc, { ...d, ...d.blow, turns: shownTurns(d, lv), cost: costAt(d, lv), raise: raisedAt(d, lv), ...(d.gives && effect(d.gives.status)) });
  return { id, icon: `sk_${id}`, ...d, desc: tell(1), tell };
};

/** 화룡점정이 터뜨리는 것 */
const INK: readonly StatusId[] = ['burn', 'frost', 'poison', 'curse'];

export const SKILLS: Record<SkillId, SkillDef> = {
  taegeuk: S('taegeuk', { cls: 'warrior', name: '건곤일척', learn: 5, target: 'enemy', reach: 'near', mp: 6, hpCost: 0.5, wait: 2, blow: { hp: 1, raw: true }, fx: 'taegeuk', desc: '체력 {cost%}를 써서 지금 체력만큼 때린다' }),
  double: S('double', { cls: 'warrior', name: '연타', learn: 5, target: 'enemy', reach: 'near', mp: 8, wait: 5, gives: { status: 'double', turns: 3, each: 1 }, own: 'first', follows: true, fx: 'mpup', desc: '적을 {by}배 힘으로 {hits}번 이어 친다. {turns}턴 동안 기본 공격이 모두 이렇게 나간다.' }),
  pierce: S('pierce', { cls: 'warrior', name: '일도양단', learn: 7, target: 'enemy', reach: 'near', mp: 8, hpCost: 0.4, wait: 4, blow: { hp: 1, raw: true }, through: { hp: 0.6, raw: true }, fx: 'bigslash', desc: '체력 {cost%}를 써서 앞뒤로 선 적을 한칼에 가른다' }),
  last: S('last', { cls: 'warrior', name: '사생결단', learn: 9, target: 'enemy', reach: 'near', mp: 12, hpCost: 1, wait: 6, finisher: true, blow: { hp: 3, raw: true }, fx: 'lastblow', desc: '체력을 조금만 남기고 모두 거는 필살기다. 지금 체력의 {hp}배로 때린다.' }),
  roar: S('roar', { cls: 'warrior', name: '호령', learn: 12, target: 'self', reach: 'any', mp: 14, wait: 5, swift: true, gives: { status: 'taunt', turns: 1 }, fx: 'roar', desc: '먼저 외쳐 {turns}턴 동안 적이 나만 노리게 한다. 그동안 {takes%} 덜 다친다.' }),
  quake: S('quake', { cls: 'warrior', name: '땅울림', learn: 15, target: 'foes', reach: 'any', mp: 16, wait: 3, blow: { atk: 3 }, cuts: true, shakes: true, fx: 'quake', desc: '땅을 내리쳐 적 모두를 때리고, 모으던 기를 끊는다. 땅속에 숨은 적은 튀어나온다.' }),
  oath: S('oath', { cls: 'warrior', name: '피의맹세', learn: 19, target: 'enemy', reach: 'near', mp: 12, hpCost: 0.15, wait: 6, blow: { hp: 0.7, raw: true }, gives: { status: 'vamp', turns: 3, ripe: 1 }, own: 'first', fx: 'bigslash', desc: '체력 {cost%}를 써서 벤다. {turns}턴 동안 준 피해의 {by%}를 체력으로 되찾는다. 필살기로는 되찾지 못한다.' }),
  skysplit: S('skysplit', { cls: 'warrior', name: '하늘베기', learn: 23, target: 'enemy', reach: 'near', mp: 28, wait: 6, blow: { maxHp: 1, atk: 2.5, raw: true }, fx: 'skysplit', desc: '체력을 깎지 않고 하늘을 가르듯 크게 벤다' }),

  backstab: S('backstab', { cls: 'rogue', name: '월영보', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 1, blow: { atk: 1.8, hidden: 5 }, coats: true, shows: true, fx: 'slash', desc: '뒷줄까지 넘어가 등 뒤에서 {atk}배로 벤다. 숨어 있었으면 그 {hidden}배다.' }),
  hide: S('hide', { cls: 'rogue', name: '매복', learn: 5, target: 'enemy', reach: 'near', mp: 12, wait: 4, swift: true, blow: { atk: 2.5 }, gives: { status: 'hide', turns: 2 }, own: 'last', coats: true, fx: 'smoke', desc: '먼저 베고 {turns}턴 숨는다. 적이 따로 노리지 못하고, 다음 기본 공격과 월영보, 급소베기가 훨씬 세다.' }),
  dance: S('dance', { cls: 'rogue', name: '회심검무', learn: 7, target: 'enemy', reach: 'near', mp: 20, mpShare: 1, least: 0.5, hpCost: 0.5, wait: 5, finisher: true, blow: { hp: 2.6, mp: 2.6, raw: true }, shows: true, fx: 'dance', desc: '체력 {cost%}와 마력을 모두 거는 필살기다. 지금 체력과 마력을 더한 것의 {hp}배로 벤다.' }),
  drain: S('drain', { cls: 'rogue', name: '흡기공', learn: 9, target: 'enemy', reach: 'any', mp: 14, wait: 4, prey: 0.4, feasts: 2, fx: 'drain', desc: '체력 {prey%} 이하인 적을 빨아들여 내 체력을 {feasts}배까지 불린다. 주인과 왕에게는 통하지 않는다.' }),
  venom: S('venom', { cls: 'rogue', name: '독칼', learn: 12, target: 'enemy', reach: 'near', mp: 10, wait: 5, gives: { status: 'venom', turns: 3, ripe: 1 }, coat: { status: 'poison', turns: 3, blow: { atk: 1.8 } }, own: 'first', follows: true, fx: 'venom', desc: '독을 바른 칼로 벤다. {turns}턴 동안 기본 공격과 월영보, 매복에 독이 묻는다.' }),
  smoke: S('smoke', { cls: 'rogue', name: '연막', learn: 15, target: 'allies', reach: 'any', mp: 18, wait: 6, swift: true, gives: { status: 'dodge', turns: 1, ripe: 1 }, fx: 'smokescreen', desc: '먼저 터뜨려 {turns}턴 동안 모두가 공격을 {by%} 더 피한다' }),
  vital: S('vital', { cls: 'rogue', name: '급소베기', learn: 19, target: 'enemy', reach: 'any', mp: 14, wait: 3, blow: { atk: 2.8, hidden: 2, raw: true, crit: true }, cuts: true, shows: true, fx: 'vital', desc: '반드시 치명타로 벤다. 숨어 있었으면 그 {hidden}배다. 적이 모으던 기를 끊는다.' }),
  shadow: S('shadow', { cls: 'rogue', name: '분신술', learn: 23, target: 'self', reach: 'any', mp: 30, wait: 7, gives: { status: 'echo', turns: 3, ripe: 1 }, fx: 'shadow', desc: '{turns}턴 동안 공격과 기술이 {by%} 힘으로 한 번 더 나간다' }),

  fire: S('fire', { cls: 'mage', name: '화염부', learn: 5, target: 'enemy', reach: 'any', mp: 8, wait: 0, blow: { spell: 1.8, raw: true, elem: 'fire' }, fx: 'firebolt', desc: '어느 줄이든 적 하나를 태운다' }),
  shock: S('shock', { cls: 'mage', name: '마비', learn: 5, target: 'enemy', reach: 'any', mp: 16, wait: 5, gives: { status: 'stun', turns: 1 }, cuts: true, fx: 'shock', desc: '적 하나를 다음 턴까지 묶고, 모으던 기를 끊는다. 주인과 왕은 이번 턴만 묶인다.' }),
  mana: S('mana', { cls: 'mage', name: '운기', learn: 7, target: 'enemy', reach: 'any', mp: 0, hpCost: 0.12, wait: 4, blow: { spell: 1.9, raw: true }, refills: 0.5, gives: { status: 'might', turns: 1 }, own: 'first', fx: 'foxfire', desc: '체력 {cost%}를 태워 마력을 {refills%} 채우며 적을 친다. 다음 턴까지 {deals%} 더 세게 때린다.' }),
  hell: S('hell', { cls: 'mage', name: '지옥업화', learn: 9, target: 'enemy', reach: 'any', mp: 40, mpShare: 1, wait: 5, finisher: true, blow: { mp: 3, raw: true, elem: 'fire' }, fx: 'hellfire', desc: '마력을 모두 태우는 필살기다. 태운 마력의 {mp}배로 때린다.' }),
  thunder: S('thunder', { cls: 'mage', name: '벼락', learn: 12, target: 'foes', reach: 'any', mp: 26, wait: 2, blow: { spell: 1.6, raw: true, elem: 'bolt' }, fx: 'thunder', desc: '적 모두에게 벼락을 떨어뜨린다' }),
  frost: S('frost', { cls: 'mage', name: '서릿발', learn: 15, target: 'enemy', reach: 'any', mp: 16, wait: 2, blow: { spell: 2.3, raw: true, elem: 'ice' }, gives: { status: 'frost', turns: 2, ripe: 1 }, fx: 'frost', desc: '적을 얼려 {turns}턴 동안 맨 나중에 움직이고 피하지 못하게 한다' }),
  ember: S('ember', { cls: 'mage', name: '잔불', learn: 19, target: 'enemy', reach: 'any', mp: 14, wait: 1, blow: { spell: 1.2, raw: true, elem: 'fire' }, sting: { status: 'burn', turns: 3, blow: { spell: 1.5 } }, fx: 'ember', desc: '불덩이를 던져 {turns}턴 동안 꺼지지 않는 불을 붙인다' }),
  meteor: S('meteor', { cls: 'mage', name: '별똥별', learn: 23, target: 'foes', reach: 'any', mp: 45, wait: 5, blow: { spell: 3.2, raw: true, elem: 'fire' }, later: true, fx: 'meteor', desc: '다음 턴이 끝날 때 적 모두에게 별이 떨어진다' }),

  heal: S('heal', { cls: 'taoist', name: '축원', learn: 5, target: 'ally', reach: 'any', mp: 15, wait: 0, mend: { base: 95, level: 20 }, pours: 0.25, fx: 'heal', desc: '한 사람의 체력을 크게 채운다. 다른 사람이면 마력도 {pours%} 채운다.' }),
  curse: S('curse', { cls: 'taoist', name: '쇠약부', learn: 5, target: 'enemy', reach: 'any', mp: 12, wait: 0, gives: { status: 'curse', turns: 5, each: 1 }, fx: 'curse', desc: '{turns}턴 동안 적 하나를 쇠약하게 만들어 {takes%} 더 아프게 맞게 한다' }),
  healall: S('healall', { cls: 'taoist', name: '대축원', learn: 7, target: 'allies', reach: 'any', mp: 38, wait: 2, mend: { base: 85, level: 18 }, fx: 'heal', desc: '모두의 체력을 채운다' }),
  vajra: S('vajra', { cls: 'taoist', name: '금강불괴', learn: 9, target: 'allies', reach: 'any', mp: 26, wait: 7, swift: true, gives: { status: 'vajra', turns: 0 }, fx: 'vajra', desc: '이번 턴 동안 모두가 다치지 않는다. 가장 먼저 걸린다.' }),
  purify: S('purify', { cls: 'taoist', name: '정화', learn: 12, target: 'allies', reach: 'any', mp: 22, wait: 1, mend: { base: 70, level: 13 }, washes: true, fx: 'purify', desc: '모두의 나쁜 상태를 씻어 내고 체력을 조금 채운다' }),
  revive: S('revive', { cls: 'taoist', name: '소생', learn: 15, target: 'fallen', reach: 'any', mp: 34, wait: 5, raise: 0.35, fx: 'revive', desc: '쓰러진 동료를 체력 {raise%}로 일으킨다' }),
  might: S('might', { cls: 'taoist', name: '강신', learn: 19, target: 'ally', reach: 'any', mp: 18, wait: 3, mend: { base: 35, level: 7 }, pours: 0.4, gives: { status: 'might', turns: 3, ripe: 1 }, fx: 'might', desc: '{turns}턴 동안 한 사람을 {deals%} 더 세게 만든다. 체력을 조금, 다른 사람이면 마력도 {pours%} 채운다.' }),
  judge: S('judge', { cls: 'taoist', name: '천벌', learn: 23, target: 'enemy', reach: 'any', mp: 36, wait: 4, blow: { spell: 3.6, raw: true, elem: 'bolt' }, gives: { status: 'broken', turns: 1 }, cuts: true, fx: 'judgement', desc: '하늘의 빛으로 때려 적의 자세를 무너뜨리고, 모으던 기를 끊는다' }),

  // 결말 뒤에 한 번 더 승급하며 배우는 것. 전투가 기술의 번호를 적어 두므로 새 기술은 맨 뒤에만 붙인다
  rout: S('rout', { cls: 'warrior', name: '파죽지세', learn: 23, target: 'enemy', reach: 'near', mp: 14, hpCost: 0.35, wait: 4, blow: { hp: 1.8, raw: true }, chains: true, fx: 'rout', desc: '체력 {cost%}를 써서 크게 벤다. 쓰러뜨리면 멈추지 않고 다음 적까지 이어서 벤다.' }),
  phantom: S('phantom', { cls: 'rogue', name: '신출귀몰', learn: 23, target: 'enemy', reach: 'any', mp: 26, wait: 4, blow: { atk: 2 }, roams: 4, fx: 'phantom', desc: '고른 적부터 차례로 옮겨 다니며 {roams}번 벤다. 숨어 있었으면 그대로 숨어 있다.' }),
  dragoneye: S('dragoneye', { cls: 'mage', name: '화룡점정', learn: 23, target: 'foes', reach: 'any', mp: 40, wait: 4, blow: { spell: 2.4, raw: true }, bursts: { of: INK, by: 1 }, fx: 'dragoneye', desc: `적마다 걸린 ${INK.map((s) => statusOf(s).name).join(', ')}을 터뜨려 없앤다. 하나에 {bursts.by%}씩 더 아프다.` }),
  favor: S('favor', { cls: 'taoist', name: '천우신조', learn: 23, target: 'allies', reach: 'any', mp: 34, wait: 6, swift: true, gives: { status: 'favor', turns: 2 }, smites: { spell: 3 }, fx: 'favor', desc: '먼저 모두에게 부적을 붙인다. {turns}턴 동안 누가 맞으면 때린 적에게 벼락이 떨어진다.' }),
};

export const SKILL_IDS = Object.keys(SKILLS) as SkillId[];

export const MASTERY_NAMES = ['', '', '숙련', '통달', '극의'] as const;

// ───────── 합격기 ─────────

/** 두 사람의 힘을 더한 것으로 때린다 */
export interface ComboBlow {
  /** 더한 힘에 곱하는 배율. 주인 하나를 칠 때 두 사람이 따로 큰 기술을 쓴 합과 비슷하게 맞춘다 */
  rate: number;
  times?: number;
  /** 상대의 자세를 보지 않는다 */
  pure?: boolean;
  elem?: Elem;
  /** 적이 적을수록 한 몸에 몰린다 */
  gather?: boolean;
}

export interface ComboDef {
  id: ComboId;
  pair: [ClassId, ClassId];
  name: string;
  target: 'enemy' | 'foes' | 'allies';
  blow?: ComboBlow;
  /** 맞은 적에게 붙는 화상. share는 주술사의 잔불에 견준 힘이다 */
  sears?: { share: number; turns: number };
  gives?: Give;
  cuts?: boolean;
  /** 채우는 체력의 비율. prays면 도사의 대축원만큼 더 채운다 */
  heals?: number;
  prays?: boolean;
  raise?: number;
  washes?: boolean;
  icon: string;
  desc: string;
}

const C = (id: ComboId, d: Omit<ComboDef, 'id' | 'icon'>): ComboDef => ({ id, icon: `cb_${id}`, ...d, desc: fill(d.desc, { ...d, ...d.blow, turns: d.gives && d.gives.turns + 1, ...(d.gives && effect(d.gives.status)) }) });

export const COMBOS: Record<ComboId, ComboDef> = {
  cross: C('cross', { pair: ['warrior', 'rogue'], name: '십자베기', target: 'enemy', blow: { rate: 14, pure: true }, desc: '앞뒤에서 함께 베어 적 하나를 크게 가른다. 적의 자세도 방어도 소용없다.' }),
  flamesword: C('flamesword', { pair: ['warrior', 'mage'], name: '불칼', target: 'foes', blow: { rate: 4.2, elem: 'fire', gather: true }, sears: { share: 0.8, turns: 3 }, desc: '불붙은 칼로 적 모두를 휩쓸고 화상을 남긴다. 적이 적을수록 세다.' }),
  bulwark: C('bulwark', { pair: ['warrior', 'taoist'], name: '철옹성', target: 'allies', heals: 0.35, gives: { status: 'ward', turns: 1 }, desc: '모두 체력을 {heals%} 채우고, {turns}턴 동안 받는 피해가 {takes%} 줄어든다' }),
  firedance: C('firedance', { pair: ['rogue', 'mage'], name: '불꽃놀이', target: 'foes', blow: { rate: 1.7, times: 8, elem: 'fire' }, desc: '적들 사이로 불꽃이 {times}번 터진다' }),
  lifeline: C('lifeline', { pair: ['rogue', 'taoist'], name: '명줄잇기', target: 'allies', raise: 0.5, washes: true, heals: 0.25, prays: true, desc: '쓰러진 동료를 모두 일으키고, 체력을 채우고, 나쁜 상태를 씻는다' }),
  stormcall: C('stormcall', { pair: ['mage', 'taoist'], name: '천둥기도', target: 'foes', blow: { rate: 3.4, elem: 'bolt', gather: true }, cuts: true, gives: { status: 'curse', turns: 4 }, desc: '적 모두에게 벼락을 내려 쇠약하게 만들고, 모으던 기를 끊는다. 적이 적을수록 세다.' }),
};

export const COMBO_IDS = Object.keys(COMBOS) as ComboId[];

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
  /** 맞은 사람을 앞줄로 끌어내는 턴 */
  pulls?: number;
  /** 이 몹이 곁에 있어야 쓴다. 쓰기 전에 사라지면 그냥 때린다 */
  needs?: MobId;
  /** 한 사람을 노리는 큰 한 방. 수비로 받아 낸다 */
  brace?: true;
  /** 잡은 자세로 이기고 진다. 끊기보다 자세로 맞선다 */
  duel?: true;
  /** 땅속으로 숨는다 */
  buries?: true;
  /** 왕이 제 규칙대로 몸을 숨기는 곳. 이 기술을 쓰고 나면 닿지 않는다 */
  hides?: 'under' | 'aloft';
  /** 맞은 사람의 돈이나 가방의 물건을 훔친다 */
  steals?: true;
  /** 맞은 사람의 마력을 최대치의 이만큼 떠 간다 */
  sips?: number;
  /** 치고 나서 곁에 떨구는 것과, 한 싸움에 떨구는 수 */
  drops?: { mob: MobId; most: number };
  /** 곁의 적 하나를 감싸 막아 주는 수 */
  wraps?: number;
  /** 곁의 적이 모두 이 힘으로 한 번 더 때린다 */
  rallies?: number;
  /** 맞은 사람에게 걸린 좋은 상태를 하나 잘라 낸다 */
  snips?: true;
  /** 깃든 성질. 젖은 것에게 벼락이 더 아프다 */
  elem?: Elem;
  /** 길동무가 우리에게 해 주는 것. 나쁜 상태를 씻고, 쓰러진 사람을 이만큼의 체력으로 일으키고, 기세를 올리고, 최대 마력의 이만큼을 채우고, 레벨마다 엽전을 물어 오고, 물건을 집어 온다 */
  washes?: true;
  raises?: number;
  /** 길동무가 한 싸움에 쓸 수 있는 수. 적지 않으면 얼마든지 쓴다 */
  uses?: number;
  rouses?: number;
  refills?: number;
  coins?: number;
  brings?: ItemId;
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
  stomp: { name: '내리찍기', fx: 'slam', reach: 'near', power: 2.3, brace: true },

  facesteal: { name: '얼굴 훔치기', fx: 'curse', reach: 'any', power: 0.95, gives: { status: 'fear', turns: 2, chance: 0.7 } },
  wail: { name: '곡소리', fx: 'wail', reach: 'all', power: 0.5, gives: { status: 'fear', turns: 1, chance: 0.35 } },
  hairbind: { name: '깃 감기', fx: 'hairbind', reach: 'any', power: 0.8, gives: { status: 'frost', turns: 2, chance: 0.7 } },
  shadowclaw: { name: '어둠 할퀴기', fx: 'darkclaw', reach: 'near', power: 1.15 },

  drag: { name: '끌어당기기', fx: 'splash', reach: 'any', power: 0.85, pulls: 2 },
  pinch: { name: '집게 조르기', fx: 'claw', reach: 'near', power: 1.2, gives: { status: 'frost', turns: 1, chance: 0.6 } },
  latch: { name: '물고 늘어지기', fx: 'bite', reach: 'near', power: 1.1, gives: { status: 'stun', turns: 1, chance: 0.3 } },

  lostblow: { name: '건곤일척', fx: 'taegeuk', reach: 'near', power: 1.9 },
  loststep: { name: '월영보', fx: 'slash', reach: 'any', power: 1.4 },
  lostfire: { name: '화염부', fx: 'firebolt', reach: 'any', power: 1.2 },
  lostheal: { name: '축원', fx: 'heal', reach: 'mates', power: 0, heal: 0.12 },

  gore: { name: '들이받기', fx: 'slam', reach: 'near', power: 1.35 },
  rush: { name: '돌진', fx: 'slam', reach: 'near', power: 2.9, brace: true },
  howl: { name: '울부짖기', fx: 'roar', reach: 'all', power: 0.6 },

  nail: { name: '손톱 삼키기', fx: 'poof', reach: 'self', power: 0 },
  callrat: { name: '새끼 부르기', fx: 'poof', reach: 'self', power: 0 },
  ratblow: { name: '흉내 낸 건곤일척', fx: 'taegeuk', reach: 'near', power: 2.1 },
  ratstep: { name: '흉내 낸 월영보', fx: 'slash', reach: 'any', power: 1.7 },
  ratfire: { name: '흉내 낸 화염부', fx: 'firebolt', reach: 'any', power: 1.4 },
  ratheal: { name: '흉내 낸 축원', fx: 'heal', reach: 'self', power: 0, heal: 0.07 },

  club: { name: '떡메치기', fx: 'slam', reach: 'near', power: 1.55 },
  wrestle: { name: '씨름 한판', fx: 'slam', reach: 'any', power: 1.9, brace: true, duel: true },
  gold: { name: '판돈 뿌리기', fx: 'coins', reach: 'all', power: 0.8 },
  calldokbul: { name: '불반디 부르기', fx: 'poof', reach: 'self', power: 0 },

  rope: { name: '포승줄', fx: 'chain', reach: 'any', power: 1.05, gives: { status: 'stun', turns: 1, chance: 0.35 } },
  deathwind: { name: '저승 바람', fx: 'deathwind', reach: 'all', power: 0.9 },
  callname: { name: '이름 부르기', fx: 'ledger', reach: 'any', power: 0 },

  waterbite: { name: '물어뜯기', fx: 'bite', reach: 'near', power: 1.5 },
  coil: { name: '몸 조이기', fx: 'coil', reach: 'any', power: 0.95, gives: { status: 'stun', turns: 1, chance: 0.6 } },
  tailswipe: { name: '꼬리치기', fx: 'splash', reach: 'front', power: 1.1 },
  tidal: { name: '해일', fx: 'tidal', reach: 'all', power: 2.6, needs: 'orb' },
  dive: { name: '물속으로', fx: 'splash', reach: 'self', power: 0, hides: 'under' },
  surge: { name: '솟구치기', fx: 'tidal', reach: 'all', power: 1.35 },
  neworb: { name: '여의주 빚기', fx: 'orbglow', reach: 'self', power: 0 },

  devour: { name: '쇠 삼키기', fx: 'devour', reach: 'any', power: 0.8, gives: { status: 'eaten', turns: 3, chance: 1 } },
  needles: { name: '쇠바늘 비', fx: 'ironrain', reach: 'all', power: 1.05 },
  trample: { name: '짓밟기', fx: 'quake', reach: 'near', power: 1.8, brace: true },
  inferno: { name: '달궈진 숨', fx: 'inferno', reach: 'all', power: 2.4, gives: { status: 'burn', turns: 2, chance: 0.5 } },

  burrow: { name: '땅으로 숨기', fx: 'broomdust', reach: 'self', power: 0, buries: true },
  ...HELP_SKILLS,
  ...DEN_SKILLS,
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
  /** 경고를 띄운 적의 기술을 이 자세로 받으면, 한 대가 최대 체력의 이만큼을 넘지 못한다 */
  holds?: number;
  /** 다른 글 뒤에 이어 적을 때의 짧은 설명 */
  brief?: string;
  /** 행동 순서 보정 */
  order: number;
  desc: string;
}

/** 경고를 띄운 적의 기술을 수비로 받은 한 대가 넘지 못하는 몫. 온전한 사람은 예고를 보고 막으면 쓰러지지 않는다 */
const HOLDS = 0.8;

export const STANCES: Record<StanceId, StanceDef> = {
  normal: { id: 'normal', name: '보통', icon: 'st_normal', deal: 1, take: 1, order: 0, desc: '치우치지 않는다' },
  assault: { id: 'assault', name: '맹공', icon: 'st_assault', deal: 1.3, take: 1.3, order: 0, desc: '더 세게 때리고 더 아프게 맞는다' },
  guard: { id: 'guard', name: '수비', icon: 'st_guard', deal: 0.55, take: 0.55, holds: HOLDS, order: -1000, desc: fill('덜 맞는 대신 약하게 때리고 늦게 움직인다. 주황 예고의 기술에는 최대 체력의 {holds%}까지만 다친다.', { holds: HOLDS }), brief: fill('덜 맞는다. 주황 예고에는 체력의 {holds%}까지', { holds: HOLDS }) },
  first: { id: 'first', name: '선공', icon: 'st_first', deal: 0.9, take: 1.15, order: 1000, desc: '먼저 움직이고 빈틈을 보인다' },
  counter: { id: 'counter', name: '반격', icon: 'st_counter', deal: 0.85, take: 0.85, order: -2000, desc: '기다렸다가, 가까이서 맞으면 되받아친다' },
};

export const STANCE_IDS: StanceId[] = ['normal', 'assault', 'guard', 'first', 'counter'];
