import type { TaleCharmId } from '../../core/types';
import type { CharmDef } from '../gear';
import type { Heirloom, HeirloomId } from './def';

// 곁 이야기에서만 얻는 것

type Make = <D extends Omit<CharmDef, 'id' | 'icon'>>(id: TaleCharmId, d: D) => CharmDef;

/** 왕의 노리개와 같은 효과는 그보다 약하게 둘을 묶는다. 굴에서 함께 달면 효과마다 센 쪽 하나만 듣는다 */
export const TALE_CHARMS = (make: Make): Record<TaleCharmId, CharmDef> => ({
  acorntop: make('acorntop', { name: '도토리 팽이', winds: { by: 0.25, ebbs: 0.05 }, desc: '첫 턴에 {winds.by%} 더 아프게 때리고, 턴마다 {winds.ebbs%}씩 줄어든다' }),
  winterstash: make('winterstash', { name: '겨울 곳간', saves: 'meat', resting: 0.04, desc: '전투마다 떡 하나를 따로 지니고 들어간다. 쉬면 모두가 체력 {resting%}를 되찾는다.' }),
  lastcoin: make('lastcoin', { name: '맨 밑의 엽전', draws: 0.05, still: 0.3, desc: '수비 자세로 턴을 넘기면 마력 {draws%}가 돌아온다. 쉬거나 물건을 쓰는 턴에는 {still%} 덜 다친다.' }),
  samecoins: make('samecoins', { name: '다 같은 엽전', resting: 0.05, spills: 0.15, desc: '쉬면 모두가 체력 {resting%}를 되찾는다. 한 사람을 고치면 곁의 사람도 그 {spills%}만큼 낫는다.' }),
  silkshoe: make('silkshoe', { name: '손톱만 한 비단신', firm: true, firsts: 0.1, desc: '선공 자세로 치면 {firsts%} 더 아프게 때린다. 선공 자세를 잡아도 더 아프게 맞지 않는다.' }),
  newstraw: make('newstraw', { name: '손톱만 한 짚신', extra: 0.12, trails: 0.08, desc: '기본 공격을 {extra%} 확률로 한 번 더 한다. 우리 가운데 맨 나중에 움직이면 {trails%} 더 아프게 때린다.' }),
  paperflower: make('paperflower', { name: '종이 어사화', novel: 0.15, draws: 0.04, desc: '한 싸움에서 처음 쓰는 기술은 {novel%} 더 아프다. 수비 자세로 턴을 넘기면 마력 {draws%}가 돌아온다.' }),
  inkstub: make('inkstub', { name: '몽당먹', grudge: { by: 0.025, most: 5 }, shifts: 0.08, desc: '맞을 때마다 주는 피해가 {grudge.by%} 늘고 {grudge.most}번까지 쌓인다. 지난 턴과 다른 자세를 잡으면 {shifts%} 더 아프게 때린다.' }),
  laughmask: make('laughmask', { name: '웃는 탈', packs: 0.1, joins: 0.1, desc: '모두가 같은 자세를 잡은 턴에는 {packs%}, 다른 사람이 친 적은 {joins%} 더 아프게 때린다' }),
  crymask: make('crymask', { name: '우는 탈', bides: 0.15, shies: 0.35, desc: '수비 자세로 맞은 다음 턴에 {bides%} 더 아프게 때린다. 체력이 {shies%} 아래면 적이 다른 사람부터 노린다.' }),
  bowbell: make('bowbell', { name: '세배 방울', fond: 2, pipes: 0.1, desc: '함께 이기면 길동무의 정이 {fond}배로 든다. 준 피해의 {pipes%}만큼 가장 다친 동료가 체력을 되찾는다.' }),
  bentnail: make('bentnail', { name: '굽은 못', bold: 0.06, mauls: 0.12, desc: '겁먹지 않고, 주인과 왕을 {bold%} 더 아프게 때린다. 무너진 적은 {mauls%} 더 아프게 때린다.' }),
  paintbrush: make('paintbrush', { name: '서기의 붓', novel: 0.15, alters: 0.1, desc: '한 싸움에서 처음 쓰는 기술은 {novel%} 더 아프다. 기술과 기본 공격을 번갈아 쓰면 {alters%} 더 아프게 때린다.' }),
});

/** 번호는 저장본에 남으므로 바꾸지 않는다 */
export const HEIRLOOMS: Record<HeirloomId, Heirloom> = {
  ringknife: { no: -1, cls: 'rogue', slot: 'weapon', name: '문고리 비수', affixes: ['crit', 'leech', 'atk'] },
  sillcoat: { no: -2, cls: 'rogue', slot: 'armor', name: '새벽 문턱옷', affixes: ['hp', 'leech', 'crit'] },
  farwhisk: { no: -3, cls: 'taoist', slot: 'weapon', name: '먼 산 불진', affixes: ['mp', 'power', 'hp'] },
  quiltrobe: { no: -4, cls: 'taoist', slot: 'armor', name: '부적 누빈 도포', affixes: ['hp', 'mp', 'power'] },
  lampstaff: { no: -5, cls: 'mage', slot: 'weapon', name: '등잔 지팡이', affixes: ['power', 'crit', 'atk'] },
  rainstaff: { no: -6, cls: 'mage', slot: 'weapon', name: '빗물 지팡이', affixes: ['mp', 'power', 'hp'] },
  sashblade: { no: -7, cls: 'warrior', slot: 'weapon', name: '샅바 감은 칼', affixes: ['atk', 'crit', 'leech'] },
  finalmail: { no: -8, cls: 'warrior', slot: 'armor', name: '결승 갑옷', affixes: ['hp', 'leech', 'atk'] },
};
