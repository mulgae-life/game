import type { CharmId, ClassId, ItemId, Rarity, StatusId } from '../core/types';
import { DEN_CHARMS } from './dens';
import { fill } from './fill';
import type { Blow } from './skills';
import { TALE_CHARMS } from './tales/goods';

/** 사냥터 순서대로. 뒤로 갈수록 좋다 */
export const WEAPONS: Record<ClassId, string[]> = {
  warrior: ['목검', '철검', '고리자루칼', '쌍룡검', '사인검', '용천검', '별무리검'],
  rogue: ['돌칼', '단도', '쌍비수', '초승칼', '귀면비수', '교룡아', '그믐칼'],
  mage: ['대나무 지팡이', '향나무 지팡이', '산호 지팡이', '벽조목 지팡이', '백골 지팡이', '수정 지팡이', '별빛 지팡이'],
  taoist: ['총채', '말총 불진', '백옥 불진', '달무리 불진', '보리수 불진', '진주 불진', '은하 불진'],
};

export const ARMORS: Record<ClassId, string[]> = {
  warrior: ['가죽갑옷', '찰갑', '명광개', '두정갑', '용린갑', '현무갑', '천문갑'],
  rogue: ['무명옷', '가죽조끼', '야행복', '반달옷', '그늘옷', '물비늘옷', '그믐옷'],
  mage: ['베 도포', '무명 도포', '비단 도포', '달빛 도포', '먹물 도포', '물결 도포', '별빛 도포'],
  taoist: ['베 도포', '무명 도포', '비단 도포', '학창의', '가사', '용포', '구름옷'],
};

/** 다음 바퀴부터 이름 앞에 붙는 날. 여기에 없는 날은 숫자로 센다 */
export const DAYS = ['', '이튿날의', '사흗날의', '나흗날의', '닷샛날의', '엿샛날의', '이렛날의'];

export const RARITY: Record<Rarity, { name: string; color: string; affixes: number; mult: number }> = {
  0: { name: '흔한', color: '#f0e8d8', affixes: 0, mult: 1 },
  1: { name: '쓸 만한', color: '#90b4e8', affixes: 1, mult: 1.12 },
  2: { name: '귀한', color: '#f0d870', affixes: 2, mult: 1.25 },
  3: { name: '신령한', color: '#f07c18', affixes: 3, mult: 1.45 },
};

export type AffixId = 'atk' | 'hp' | 'mp' | 'leech' | 'power' | 'crit';

export const AFFIX: Record<AffixId, { prefix: string; label: string; unit: string }> = {
  atk: { prefix: '힘찬', label: '공격', unit: '' },
  hp: { prefix: '튼튼한', label: '체력', unit: '' },
  mp: { prefix: '맑은', label: '마력', unit: '' },
  leech: { prefix: '핏빛', label: '흡혈', unit: '%' },
  power: { prefix: '영험한', label: '기술 위력', unit: '%' },
  crit: { prefix: '번뜩이는', label: '치명타', unit: '%' },
};

/** 장비에 적히는 능력. 보이는 순서대로 */
export const GEAR_STATS = ['atk', 'def', 'hp', 'mp', 'crit', 'leech', 'power'] as const;
export type GearStat = (typeof GEAR_STATS)[number];
export type StatId = GearStat | 'spd';

/** 능력의 이름과 단위 */
export const STAT: Record<StatId, { label: string; unit: string }> = { ...AFFIX, def: { label: '방어', unit: '' }, spd: { label: '빠르기', unit: '' } };

export interface CharmDef {
  id: CharmId;
  name: string;
  icon: string;
  /** 세기와 턴. 뜻은 desc에 적는다 */
  by?: number;
  turns?: number;
  /** 기술이 세지는 몫 */
  drives?: number;
  /** 단 사람이 쉬면 모두가 되찾는 체력의 몫 */
  resting?: number;
  /** 싸움이 시작될 때 적 모두에게 거는 상태 */
  opens?: { status: StatusId; turns: number };
  /** 이번 턴에 다른 사람이 친 적을 더 아프게 때리는 몫 */
  joins?: number;
  /** 수비 자세로 턴을 넘기면 껍데기가 생긴다 */
  guards?: true;
  /** 선공 자세로 칠 때 더 아프게 때리는 몫 */
  firsts?: number;
  /** 쉬거나 물건을 쓰는 턴에 덜 다치는 몫 */
  still?: number;
  /** 전투마다 한 번, 처음 걸리는 나쁜 상태를 벗어 버린다 */
  molts?: true;
  /** 기본 공격을 한 번 더 할 확률 */
  extra?: number;
  /** 적을 쓰러뜨리면 남은 적 모두에게 뿌리는 독 */
  spores?: { turns: number; blow: Blow };
  /** 수비 자세로 턴을 넘기면 돌아오는 마력의 몫 */
  draws?: number;
  /** 맞을 때마다 세지는 몫과, 쌓이는 수 */
  grudge?: { by: number; most: number };
  /** 모두 같은 자세를 잡은 턴에 더 세게 때리는 몫 */
  packs?: number;
  /** 한 사람을 고치면 곁의 사람도 함께 낫는 몫 */
  spills?: number;
  /** 느려진 적을 더 아프게 때리는 몫 */
  snares?: number;
  /** 가까이서 맞으면 되돌려 주는 몫 */
  pricks?: number;
  /** 치명타를 맞은 적에게 거는 상태. 주인과 왕에게는 걸리지 않는다 */
  dazes?: { status: StatusId; turns: number };
  /** 멀리서 치는 기술이 더 세지는 몫 */
  afar?: number;
  /** 산삼을 쓰면 모두가 되찾는 체력의 몫 */
  broth?: number;
  /** 공격이 빗나가지 않고, 가려진 예고도 보인다 */
  trues?: true;
  /** 쓰러질 공격을 이만큼의 돈으로 막는다. 레벨에 곱한다. times는 한 싸움에 막는 수다 */
  owes?: { fee: number; times: number };
  /** 지난 턴과 다른 자세를 잡으면 더 아프게 때리는 몫 */
  shifts?: number;
  /** 수비 자세와 껍데기가 막는 피해에서 뚫고 들어가는 몫 */
  bores?: number;
  /** 합격기를 쓰고도 남는 기세 */
  keeps?: number;
  /** 불이 더 아픈 몫과, 화상이 더 가는 턴 */
  fires?: { by: number; turns: number };
  /** 적을 쓰러뜨리면 남은 적 모두에게 거는 상태 */
  scares?: { status: StatusId; turns: number };
  /** 받은 피해에서 다음 턴의 끝으로 미루는 몫 */
  defers?: number;
  /** 기술로 얻는 좋은 상태를 가장 약해진 동료와 나누는 턴 */
  binds?: number;
  /** 가까이서 치는 공격이 앞줄을 넘어 뒷줄까지 닿는다. 그때 약해지는 몫이다 */
  spans?: number;
  /** 두 턴 이상 기다리는 기술이 일찍 돌아오는 턴 */
  hastes?: number;
  /** 적의 기술로 나쁜 상태에 걸리면 그 적도 함께 걸린다. 무엇이 되돌아가는지는 foes.ts의 MIRRORED에 있다 */
  mirrors?: true;
  /** 준 피해에서 가장 다친 동료에게 돌아가는 몫 */
  pipes?: number;
  /** 체력이 이 비율 아래면 적이 다른 사람부터 노린다 */
  shies?: number;
  /** 전투마다 한 번, 처음 오는 적의 기술을 지운다 */
  blots?: true;
  /** 턴마다 더 아프게 때리는 몫과, 쌓이는 수 */
  ramps?: { by: number; most: number };
  /** 되받아칠 때 한 번 더 치는 힘 */
  echoes?: number;
  /** 지난 턴에 쓴 기술 다음의 기본 공격과, 기본 공격 다음의 기술이 더 아픈 몫 */
  alters?: number;
  /** 준 피해에서 다음 턴의 끝에 한 번 더 들어가는 몫 */
  lags?: number;
  /** 첫 턴에 더 아프게 때리는 몫과, 턴마다 줄어드는 몫 */
  winds?: { by: number; ebbs: number };
  /** 우리 가운데 맨 나중에 움직이면 더 아프게 때리는 몫 */
  trails?: number;
  /** 수비 자세로 맞은 다음 턴에 더 아프게 때리는 몫 */
  bides?: number;
  /** 마력이 모자라면 모자란 만큼의 이만큼 배를 체력으로 치른다 */
  dries?: number;
  /** 한 싸움에서 처음 쓰는 기술이 더 아픈 몫 */
  novel?: number;
  /** 이만큼의 턴마다 기다리던 기술이 모두 돌아온다 */
  renews?: number;
  /** 겁먹지 않고, 주인과 왕을 더 아프게 때리는 몫 */
  bold?: number;
  /** 무너진 적을 더 아프게 때리는 몫 */
  mauls?: number;
  /** 전투마다 봇짐과 따로 하나씩 지니고 들어가는 물건 */
  saves?: ItemId;
  /** 선공 자세를 잡아도 더 아프게 맞지 않는다 */
  firm?: true;
  /** 함께 이길 때 길동무의 정이 드는 배수 */
  fond?: number;
  desc: string;
}

/** ticks는 독이 다치게 하는 턴. 거는 턴의 끝까지 친다 */
const H = <D extends Omit<CharmDef, 'id' | 'icon'>>(id: CharmId, d: D): D & { id: CharmId; icon: string } => ({ ...d, id, icon: `ch_${id}`, desc: fill(d.desc, { ...d, ...(d.spores && { ticks: d.spores.turns + 1 }) }) });

/** 사냥터의 주인과 왕, 곁 이야기가 주는 노리개. 누구나 하나 달 수 있다 */
export const CHARMS = {
  tusk: H('tusk', { name: '부러진 엄니', by: 0.8, desc: '수비나 반격 자세로 맞으면 받은 피해의 {by%}를 되돌려 준다' }),
  gat: H('gat', { name: '서생원의 갓', desc: '전투마다 한 번, 쓰러질 공격을 피한다' }),
  foxbead: H('foxbead', { name: '여우구슬', drives: 0.25, desc: '기술이 {drives%} 세지고, 홀리지 않는다' }),
  gamtu: H('gamtu', { name: '겨울잠 이불', turns: 2, desc: '뒤집어쓰고 숨은 채로 전투를 시작한다. {turns}턴 동안 이어진다.' }),
  deathcoin: H('deathcoin', { name: '저승 노잣돈', by: 0.3, desc: '전투마다 한 번, 쓰러져도 턴이 끝날 때 체력 {by%}로 일어난다' }),
  pearl: H('pearl', { name: '여의주 조각', by: 1.4, desc: '기세가 {by}배로 찬다' }),
  ironscale: H('ironscale', { name: '불가살이 비늘', by: 0.15, desc: '받는 피해가 {by%} 줄어든다' }),
  ...DEN_CHARMS(H),
  ...TALE_CHARMS(H),
} satisfies Record<CharmId, CharmDef>;

type Worn = { charm: CharmId | null; strung?: CharmId[]; status?: Partial<Record<StatusId, number>> };
/** 끈이 풀려 단 노리개가 하나도 듣지 않는지 */
const unstrung = (u: Worn): boolean => (u.status?.unstrung ?? 0) > 0;
export const wears = (u: Worn, id: CharmId): boolean => !unstrung(u) && (u.charm === id || u.strung?.includes(id) === true);
/** 끈이 묶여 있을 때 노리개가 기술에 더하는 몫 */
export const drivesOf = (ids: readonly (CharmId | null)[]): number => ids.reduce((n, id) => n + (id === null ? 0 : ((CHARMS[id] as CharmDef).drives ?? 0)), 0);

type Effect = number | true | string | { by?: number };
/** 같은 효과가 둘이면 센 쪽 하나만 듣는다. 다는 차례에 따라 달라지지 않는다 */
const weigh = (e: Effect): number => (typeof e === 'number' ? e : typeof e === 'object' ? (e.by ?? 0) : 0);
function merge(all: readonly CharmDef[]): CharmDef {
  const out: Record<string, Effect> = {};
  for (const c of all) for (const [k, v] of Object.entries(c) as [string, Effect][]) if (out[k] === undefined || weigh(v) > weigh(out[k])) out[k] = v;
  return out as unknown as CharmDef;
}

const merged = new Map<string, CharmDef>();
/** 달고 있는 노리개의 효과. 여러 개를 달았으면 하나로 합친다. by와 turns, desc는 노리개마다 뜻이 달라 합친 것에서 읽지 않는다 */
export function charmOf(u: Worn): CharmDef | null {
  if (unstrung(u)) return null;
  const one = u.charm ? CHARMS[u.charm] : null;
  if (!u.strung?.length) return one;
  const key = `${u.charm} ${u.strung.join(' ')}`;
  const known = merged.get(key);
  if (known) return known;
  const all = merge([...(one ? [one] : []), ...u.strung.map((id) => CHARMS[id])]);
  merged.set(key, all);
  return all;
}

/** 대장간에서 한 단계 벼릴 때마다 능력치가 느는 비율. 무기는 공격과 마력, 옷은 체력과 방어 */
export const FORGE_STEP = 0.04;
export const FORGE_MAX = 7;
