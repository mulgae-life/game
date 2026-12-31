import type { Elem, StatusId } from '../core/types';
import { fill } from './fill';
import { TRAITS } from './traits';

export interface StatusDef {
  name: string;
  /** 머리 위와 얼굴 옆에 붙는 그림. 화면에 보이지 않는 상태에는 없다 */
  icon: string | null;
  /** 걸린 사람에게 이로운 것 */
  good: boolean;
  /** 주는 피해와 받는 피해에 곱하는 배율 */
  deals?: number;
  takes?: number;
  /** 그 밖의 세기. 뜻은 desc에 적는다 */
  by?: number;
  /** 기본 공격이 이어지는 수 */
  hits?: number;
  /** 겹쳐 쌓이는 수. 겹마다 배율을 거듭 곱한다 */
  stacks?: number;
  /** 기술의 성질마다 듣는 정도. 1보다 크면 더 아프다 */
  bane?: Partial<Record<Elem, number>>;
  /** 자세를 잡지 못한다. drop은 걸리는 순간 잡고 있던 것까지 풀리고, lock은 다음 턴부터다 */
  pose?: 'drop' | 'lock';
  /** 남에게 옮지 않는다. 좋은 상태를 나누는 노리개와 실이 본다 */
  own?: true;
  /** 걸리는 순간 머리 위에 띄우는 말. 이름과 다를 때만 적는다 */
  shout?: string;
  /** 우리 모두에게 한꺼번에 걸리는지. 글은 한 사람에게만 띄운다 */
  whole?: true;
  desc: string;
}

/** 배율이 1에서 벗어난 크기 */
export const gap = (rate: number | undefined): number | undefined => (rate === undefined ? undefined : Math.abs(rate - 1));
const T = <D extends Omit<StatusDef, 'icon'> & { icon?: null }>(id: StatusId, d: D): Omit<D, 'icon'> & { icon: string | null } => ({ ...d, icon: d.icon === null ? null : `s_${id}`, desc: fill(d.desc, { ...d, deals: gap(d.deals), takes: gap(d.takes) }) });

export const STATUSES = {
  double: T('double', { name: '연타', good: true, hits: 3, by: 2, desc: '기본 공격을 {by}배 힘으로 {hits}번 이어 한다' }),
  hide: T('hide', { name: '매복', good: true, by: 5, desc: '적이 따로 노리지 못한다. 숨어 있다가 치는 기본 공격은 {by}배로 들어간다.' }),
  taunt: T('taunt', { name: '호령', good: true, own: true, takes: 0.8, desc: '적이 이 사람만 노린다. 받는 피해가 {takes%} 줄어든다.' }),
  dodge: T('dodge', { name: '연막', good: true, by: 0.35, desc: '적의 공격을 {by%} 더 피한다' }),
  vamp: T('vamp', { name: '흡혈', good: true, by: 0.4, desc: '준 피해의 {by%}를 체력으로 되찾는다. 필살기로는 되찾지 못한다.' }),
  venom: T('venom', { name: '독칼', good: true, desc: '기본 공격과 월영보, 매복에 독이 묻는다' }),
  echo: T('echo', { name: '분신', good: true, by: 0.75, desc: '공격과 기술이 {by%} 힘으로 한 번 더 나간다' }),
  might: T('might', { name: '강신', good: true, deals: 1.4, desc: '주는 피해가 {deals%} 늘어난다' }),
  vajra: T('vajra', { name: '무적', good: true, desc: '무엇에도 다치지 않는다' }),
  ward: T('ward', { name: '철옹성', good: true, takes: 0.5, desc: '받는 피해가 {takes%} 줄어든다' }),
  curse: T('curse', { name: '쇠약', good: false, takes: 1.2, desc: '받는 피해가 {takes%} 늘어난다' }),
  broken: T('broken', { name: '무너짐', good: false, takes: 1.5, pose: 'drop', shout: '무너짐!', desc: '받는 피해가 {takes%} 늘고 자세를 잡지 못한다' }),
  stun: T('stun', { name: '마비', good: false, pose: 'lock', desc: '움직이지 못한다. 풀린 뒤 한동안은 다시 걸리지 않는다.' }),
  frost: T('frost', { name: '느려짐', good: false, desc: '맨 나중에 움직이고 피하지 못한다' }),
  burn: T('burn', { name: '화상', good: false, desc: '턴이 끝날 때마다 불에 데어 다친다' }),
  poison: T('poison', { name: '중독', good: false, desc: '턴이 끝날 때마다 독이 퍼져 다친다' }),
  fear: T('fear', { name: '겁먹음', good: false, deals: 0.7, pose: 'lock', desc: '주는 피해가 {deals%} 줄고 보통 자세밖에 잡지 못한다' }),
  charm: T('charm', { name: '홀림', good: false, pose: 'lock', desc: '넋을 놓고 서 있거나 동료를 친다' }),
  dragged: T('dragged', { name: '끌려 나옴', good: false, desc: '뒷줄에서 앞줄로 끌려 나와 가까이서 때리는 적에게 맞는다' }),
  eaten: T('eaten', { name: '빈손', good: false, deals: 0.5, shout: '무기를 뺏겼다', desc: '무기를 빼앗겨, 주는 피해가 {deals%} 줄어든다' }),
  steady: T('steady', { name: '버팀', icon: null, good: true, own: true, desc: '한동안 마비가 듣지 않는다' }),
  grit: T('grit', { name: '오기', good: true, own: true, desc: '모으던 기를 한 번 끊겨 이를 악물었다. 다음 한 번은 끊기지 않는다.' }),
  rage: T('rage', { name: '성남', good: true, own: true, deals: TRAITS.enrage.by, desc: '성이 나서 주는 피해가 {deals%} 늘어난다' }),
  under: T('under', { name: '숨음', icon: null, good: true, own: true, desc: '물속이나 땅속에 있어 아무것도 닿지 않는다' }),
  aloft: T('aloft', { name: '날아오름', icon: null, good: true, own: true, desc: '하늘에 떠 있어 가까이서 치는 공격이 닿지 않는다' }),
  gulped: T('gulped', { name: '삼켜짐', good: false, pose: 'drop', shout: '삼켜졌다!', desc: '산 채로 삼켜져 움직이지 못한다. 세게 때리면 뱉는다.' }),
  wrapped: T('wrapped', { name: '감김', good: false, pose: 'drop', shout: '감겼다!', desc: '실에 감겨 움직이지 못한다. 실뭉치를 깨뜨리면 풀려난다.' }),
  sprawled: T('sprawled', { name: '뻗음', icon: null, good: false, pose: 'drop', desc: '뻗어 있어 아무도 건드리지 않는다. 형제가 서 있으면 곧 다시 일어난다.' }),
  marked: T('marked', { name: '표적', good: false, shout: '표적!', desc: '적이 모두 이 사람을 노린다. 호령한 사람이 있으면 그쪽으로 쏠린다.' }),
  moonlit: T('moonlit', { name: '달빛', good: true, own: true, desc: '달빛이 비춘다. 왕이 이 사람을 노리고, 이 사람도 왕을 또렷이 보아 더 아프게 때린다. 숨지는 못한다.' }),
  cracked: T('cracked', { name: '금', good: false, takes: 1.15, stacks: 3, shout: '금이 갔다', desc: '갑옷에 금이 갔다. 한 겹마다 받는 피해가 {takes%} 늘고, {stacks}겹까지 쌓인다.' }),
  sooty: T('sooty', { name: '흐린 눈', good: false, by: 0.4, shout: '앞이 안 보인다!', desc: '눈앞이 흐려 기본 공격이 {by%} 더 빗나간다' }),
  doomed: T('doomed', { name: '부고', good: false, by: 0.35, shout: '부고를 받았다', desc: '턴이 다하면 체력의 {by%}를 잃는다. 갈까마귀를 잡거나 씻어 내면 없던 일이 된다.' }),
  mites: T('mites', { name: '빈대', good: false, by: 0.5, shout: '빈대가 붙었다', desc: '빈대가 붙어 되찾는 체력이 {by%} 줄어든다' }),
  sealed: T('sealed', { name: '봉인', good: false, shout: '부적이 붙었다', desc: '이마에 부적이 붙어 기술을 쓰지 못한다. 한 턴 쉬면 떨어진다.' }),
  tied: T('tied', { name: '묶임', good: false, own: true, by: 0.6, shout: '묶였다!', desc: '두 사람이 한 실에 묶였다. 한 사람이 다치면 다른 사람도 그 {by%}만큼 다치고, 낫거나 북돋우면 함께 받는다.' }),
  snagged: T('snagged', { name: '엮임', good: false, own: true, by: TRAITS.snarl.by, shout: '엮였다!', desc: '두 사람이 털실에 엮였다. 한 사람이 맞으면 다른 사람도 그 {by%}만큼 다친다. 엮은 적을 잡거나 굳히면 풀린다.' }),
  blessed: T('blessed', { name: '대길', good: true, own: true, deals: 1.5, shout: '대길!', desc: '점괘가 좋다. 이번 턴에 주는 피해가 {deals%} 늘어난다.' }),
  jinxed: T('jinxed', { name: '흉', good: false, own: true, deals: 0.6, by: 0.08, shout: '흉!', desc: '점괘가 나쁘다. 이번 턴에 주는 피해가 {deals%} 줄고, 치면 저도 체력의 {by%}를 다친다. 쉬면 액땜이 되어 다음 점괘에 대길이 오고, 쉬지 않으면 신이 다음 턴에 노린다.' }),
  hexed: T('hexed', { name: '저주', good: false, takes: 1.07, stacks: 3, shout: '저주가 옮았다', desc: '한 겹마다 받는 피해가 {takes%} 늘고, {stacks}겹이 되면 홀린다. 쉬거나 씻으면 되돌아간다.' }),
  owing: T('owing', { name: '빚', good: false, own: true, shout: '빚을 졌다', desc: '체력을 꾸었다. 기한이 되면 이자를 얹어 빨린다. 씻어 낼 수 없다.' }),
  beckoned: T('beckoned', { name: '꾀임', good: false, own: true, shout: '꾀였다!', desc: '울음소리에 끌린다. 이번 턴 안에 동료가 붙잡지 않으면 물속으로 끌려간다.' }),
  pinned: T('pinned', { name: '눌림', good: false, pose: 'drop', shout: '끌려갔다!', desc: '물속에 눌려 움직이지 못한다. 세게 때리면 놓친다.' }),
  bitten: T('bitten', { name: '물림', good: false, shout: '물렸다!', desc: '문 것만 겨눌 수 있다. 그것을 잡거나 씻어 내면 풀려난다.' }),
  drowsy: T('drowsy', { name: '졸음', good: false, shout: '졸음이 온다', desc: '쉬거나 수비 자세를 잡으면 잠들어 다음 턴에 움직이지 못한다. 다른 자세로 움직이면 깬다.' }),
  dizzy: T('dizzy', { name: '어지럼', good: false, shout: '어지럽다!', desc: '하나만 겨눈 공격이 아무 적에게나 간다. 모두를 때리는 기술은 그대로다.' }),
  chilled: T('chilled', { name: '한기', good: false, stacks: TRAITS.chiller.turns, shout: '오싹하다', desc: '{stacks}겹이 쌓이면 얼어서 다음 턴에 움직이지 못한다. 쉬거나 불 기술을 쓰면 녹는다.' }),
  wet: T('wet', { name: '젖음', good: false, own: true, bane: { bolt: 1.6, fire: 0.6 }, shout: '젖었다', desc: '번개는 {bane.bolt}배로, 불은 {bane.fire}배로 듣는다' }),
  starved: T('starved', { name: '허기', good: false, own: true, whole: true, by: TRAITS.famine.by, shout: '배가 고프다', desc: '배가 고파 되찾는 체력이 {by%} 줄어든다. 허기를 부르는 적을 잡거나 굳히면 가신다.' }),
  favor: T('favor', { name: '천우신조', good: true, own: true, whole: true, desc: '맞으면 때린 적에게 벼락이 떨어진다' }),
  unstrung: T('unstrung', { name: '풀린 끈', good: false, own: true, whole: true, shout: '노리개가 풀렸다', desc: '노리개의 끈이 풀려 듣지 않는다. 끈을 푸는 적을 잡거나 굳히면 다시 매인다.' }),
} satisfies Record<StatusId, StatusDef>;

export const statusOf = (s: StatusId): StatusDef => STATUSES[s];
export const STATUS_IDS = Object.keys(STATUSES) as StatusId[];
/** 사람에게도 적에게도 뜻이 있는 나쁜 상태. 빈손, 부고, 빈대, 봉인, 졸음, 어지럼, 물림, 끌려 나옴은 사람에게만 뜻이 있어 뺀다 */
export const SHARED: readonly StatusId[] = ['curse', 'stun', 'poison', 'charm', 'burn', 'frost', 'fear', 'cracked', 'sooty'];
/** 다른 사람과 나눌 수 있는 좋은 상태인지 */
export const lendable = (s: StatusId): boolean => statusOf(s).good && !statusOf(s).own;
