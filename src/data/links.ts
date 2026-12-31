import type { ClassId, LinkId, SkillId, StatusId } from '../core/types';
import { fill } from './fill';
import { gap } from './status';

/**
 * 연계. 한 사람이 걸어 둔 것을 다른 사람이 쳐서 터뜨린다.
 * 직업 짝마다 하나씩이고, 더해지는 것이 저마다 다르다. 이름은 속담과 흔한 말에서 가져왔다.
 */
export interface LinkDef {
  id: LinkId;
  name: string;
  /** 거는 사람과 터뜨리는 사람 */
  pair: [ClassId, ClassId];
  /** 걸려 있어야 하는 상태 */
  mark: StatusId;
  /** 그 상태를 지닌 쪽. foe는 맞는 적, giver는 거는 사람, taker는 터뜨리는 사람 */
  on: 'foe' | 'giver' | 'taker';
  /** 거는 기술. 같은 상태를 거는 재주로도 걸린다 */
  from: SkillId[];
  /** 터뜨리는 기술 */
  by: SkillId[];
  /** 터지면 걸어 둔 것이 사라진다 */
  spent?: boolean;
  /** 피해에 곱하는 배율 */
  rate?: number;
  /** 남은 독을 이만큼 곱해 한꺼번에 입힌다 */
  burst?: number;
  /** 거는 체력에 곱하는 배율 */
  thrift?: number;
  /** 준 피해에서 터뜨린 사람 말고 가장 다친 사람을 고치는 몫 */
  share?: number;
  /** 함께 거는 상태가 더 가는 턴 */
  longer?: number;
  /** 언제 터지는지. '…면'으로 맺는다 */
  when: string;
  /** 터지면 무엇이 더해지는지 */
  then: string;
}

const L = (d: LinkDef): LinkDef => ({ ...d, then: fill(d.then, { ...d, thrift: gap(d.thrift) }) });

export const LINKS: Record<LinkId, LinkDef> = {
  shadowed: L({ id: 'shadowed', name: '등잔 밑', pair: ['warrior', 'rogue'], mark: 'taunt', on: 'giver', from: ['roar'], by: ['backstab', 'vital'], rate: 1.5, when: '전사가 호령하는 동안 도적이 베면', then: '적이 전사만 보느라 등이 비어 {rate}배로 들어간다' }),
  shatter: L({ id: 'shatter', name: '얼음깨기', pair: ['mage', 'warrior'], mark: 'frost', on: 'foe', from: ['frost'], by: ['pierce', 'quake'], spent: true, rate: 1.8, when: '주술사가 얼린 적을 전사가 치면', then: '얼음이 깨지며 {rate}배로 들어간다' }),
  wildfire: L({ id: 'wildfire', name: '독불장군', pair: ['rogue', 'mage'], mark: 'poison', on: 'foe', from: ['venom'], by: ['fire', 'hell'], spent: true, burst: 1.5, when: '도적의 독이 묻은 적을 주술사가 태우면', then: '남은 독에 불이 붙어 {burst}배로 한꺼번에 터진다' }),
  spirited: L({ id: 'spirited', name: '신바람', pair: ['taoist', 'warrior'], mark: 'might', on: 'taker', from: ['might'], by: ['taegeuk', 'pierce', 'last', 'oath', 'rout'], thrift: 0.5, when: '강신을 받은 전사가 체력을 거는 기술을 쓰면', then: '신이 나서 거는 체력이 {thrift%} 줄어든다' }),
  sharing: L({ id: 'sharing', name: '십시일반', pair: ['taoist', 'rogue'], mark: 'curse', on: 'foe', from: ['curse'], by: ['dance'], share: 0.3, when: '도사의 쇠약부가 붙은 적을 도적이 회심검무로 베면', then: '준 피해의 {share%}만큼 곁의 가장 다친 사람이 낫는다' }),
  piling: L({ id: 'piling', name: '엎친 데 덮친 격', pair: ['mage', 'taoist'], mark: 'burn', on: 'foe', from: ['ember'], by: ['judge'], longer: 1, when: '주술사의 불이 붙은 적에게 도사가 천벌을 내리면', then: '무너진 자세가 {longer}턴 더 간다' }),
};

export const LINK_IDS = Object.keys(LINKS) as LinkId[];

const table = (key: 'from' | 'by'): Partial<Record<SkillId, LinkDef[]>> => {
  const out: Partial<Record<SkillId, LinkDef[]>> = {};
  for (const l of Object.values(LINKS)) for (const id of l[key]) (out[id] ??= []).push(l);
  return out;
};
/** 기술마다 걸어 두는 연계와 터뜨리는 연계 */
export const LINKS_FROM = table('from');
export const LINKS_BY = table('by');
