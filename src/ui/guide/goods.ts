import { ACORN_PRICE, FORGE_COST, PEDDLER_MARKUP, forgeTop } from '../../core/market';
import { crafting, madeOf } from '../../core/craft';
import { befriending, charmFrom, knownRegions, leader, madeRegions } from '../../core/run';
import type { CharmId, Rarity, RegionId } from '../../core/types';
import { FEED } from '../../data/buddies';
import { CAVE } from '../../data/cave';
import { CLASS_IDS } from '../../data/classes';
import { REGIONS, REGION_IDS, isDen } from '../../data/floors';
import { HABITS, HABIT_IDS, ODD, craftIcon, craftName, habitText, matName } from '../../data/craft';
import { AFFIX, ARMORS, CHARMS, FORGE_MAX, FORGE_STEP, RARITY, WEAPONS } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import { MOBS } from '../../data/mobs';
import { TALES, TALE_CHARM_IDS } from '../../data/tales';
import { jeon, josa } from '../words';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 넷째 장: 먹을 것, 장비, 벼리기, 노리개

const bag = ({ run }: Reader): Block[] => [
  say('싸울 때는 가방에서 꺼내 쓴다. 걸을 때는 인물 창에서 떡과 식혜를 먹인다.'),
  { kind: 'list', of: ITEM_IDS.map((id): Entry => ({ pic: { icon: ITEMS[id].icon }, name: ITEMS[id].name, tag: `주막에서 ${jeon(ITEMS[id].price)}`, notes: [{ text: ITEMS[id].desc }, ...(id === FEED.item && run && befriending(run) ? [{ text: '싸울 때 적에게 건네면 길동무로 사귀기도 한다' }] : [])] })) },
  {
    kind: 'list',
    of: [
      { pic: { icon: 'it_acorn' }, name: '도토리', notes: [{ text: `다람쥐가 떨어뜨린다. 주막에서 하나에 ${jeon(ACORN_PRICE)}씩 사 준다.` }] },
      { pic: { icon: 'it_coin' }, name: '돈', notes: [{ text: '적과 상자, 부탁에서 얻는다. 주막에서 쉬고 대장간에서 벼리는 데 쓴다.' }] },
    ],
  },
  say(`사냥터에서 만나는 떠돌이 장수는 주막의 ${PEDDLER_MARKUP}배를 받는다.`),
];

const RARITIES = Object.keys(RARITY).map(Number) as Rarity[];

const gear = ({ run }: Reader): Block[] => [
  say('적과 상자에서 나온다. 직업마다 쓰는 무기와 옷이 다르다. 더 나은 것을 주우면 그 자리에서 바꿀지 묻고, 쓰던 것은 판다. 하나뿐인 장비는 벗어도 넣어 두었다가 인물 창에서 다시 꺼낸다.'),
  { kind: 'table', head: ['등급', '세기', '덧붙는 힘'], rarity: RARITIES, rows: RARITIES.map((r) => [RARITY[r].name, percent(RARITY[r].mult), RARITY[r].affixes > 0 ? `${RARITY[r].affixes}가지` : '없음']) },
  head('덧붙는 힘', '이름 앞에는 하나만 적힌다'),
  { kind: 'terms', of: Object.values(AFFIX).map((a) => [a.prefix, a.label]) },
  head('사냥터마다 나오는 것', '깊은 곳일수록 좋다'),
  ...(run && knownRegions(run).some(isDen) ? [say('둘레의 사냥터에서는 그 땅의 것이 나오되 조금 더 좋다.')] : []),
  {
    kind: 'terms',
    of: (run ? knownRegions(run).filter((id) => !isDen(id)) : REGION_IDS.slice(0, 1)).map((id) => {
      const names = (from: typeof WEAPONS): string => [...new Set(CLASS_IDS.map((c) => from[c][REGIONS[id].tier]!))].join(', ');
      return [REGIONS[id].name, `무기는 ${names(WEAPONS)}. 옷은 ${names(ARMORS)}.`];
    }),
  },
];

/** 재료를 모아 만드는 장비. 결말 뒤에만 있어, 끝까지 본 사람에게만 알린다 */
function crafts({ run }: Reader): Block[] | null {
  if (!run || !crafting(run)) return null;
  const { cls, name } = leader(run);
  const renews = HABIT_IDS.map((id) => HABITS[id].renew);
  return [
    say(`대장간 벽에 그려진 몹은 저마다 버릇이 하나씩 있다. 그 몹의 재료를 모아 대장간에 가져가면, 버릇이 깃든 장비를 만들어 준다. ${josa(name, '이', '가')} 입는다.`),
    { kind: 'terms', of: [
      ['찜', '대장간 벽에서 하나를 골라 찜한다. 그 재료를 주는 몹의 머리 위에 별이 뜨고, 들어갈 때마다 꼭 서 있다. 만들고 나면 풀린다.'],
      ['재료', `재료를 주는 몹은 이길 때마다 하나씩 꼭 준다. ${josa(HABIT_IDS.filter((id) => HABITS[id].sheds).map((id) => MOBS[HABITS[id].mob].name).join(', '), '은', '는')} 달아나도 하나를 떨어뜨린다. 지금 드는 만큼만 모인다.`],
      ['흰 몹', `가끔 흰 것이 섞여 있다. 이기면 ${ODD.more}개를 더 준다.`],
      ['키우기', '재료를 다시 모으면 버릇이 한 단 짙어진다. 하루가 지나면 숫자도 오늘 것으로 오른다.'],
      ['새날', `다 키운 것은 재료 ${Math.min(...renews)}~${Math.max(...renews)}개로 숫자만 오늘 것에 맞춘다. 찜한 것이 없으면, 입고 있는 것 가운데 어제 것이 저절로 찜된다.`],
      ['갈아입기', '만든 것은 팔리지 않는다. 벗으면 넣어 두고, 인물 창에서 언제든 꺼내 입는다.'],
    ] },
    head('벽에 걸린 그림'),
    { kind: 'list', of: HABIT_IDS.map((id): Entry => ({ pic: { icon: craftIcon(id, cls) }, name: craftName(id, cls), tag: matName(id), notes: [{ text: habitText(id, madeOf(run, id)?.grade ?? 1) }, { text: `${REGIONS[HABITS[id].den].name}에 산다` }] })) },
  ];
}

const forging = ({ run }: Reader): Block[] => {
  const top = run ? Math.max(forgeTop(run, 'weapon'), forgeTop(run, 'armor')) : FORGE_MAX;
  return [
  say(`대장간에서 돈을 주고 벼린다. 한 단마다 ${percent(FORGE_STEP)}씩 세지고, 장비를 바꿔도 벼린 단계는 그 자리에 남는다.`),
  { kind: 'terms', of: [['무기', '공격과 마력이 는다.'], ['옷', '체력과 방어가 는다.'], ['단계가 풀리는 때', `사냥터가 하나 열릴 때마다 한 단씩 더 벼릴 수 있다. ${FORGE_MAX}단이 끝이다.`], ...(run && top > FORGE_MAX ? [['새긴 이름', `이름을 새긴 ${forgeTop(run, 'weapon') > FORGE_MAX ? '무기' : '옷'} 쪽은 ${top}단까지 벼린다.`] as [string, string]] : [])] },
  { kind: 'table', head: ['단계', '값', '늘어난 힘'], rows: FORGE_COST.slice(0, top).map((cost, i) => [`${i + 1}단`, jeon(cost), `+${percent(FORGE_STEP * (i + 1))}`]) },
  ];
};

/** 얻은 노리개만 풀어 쓴다. 나머지는 누가 갖고 있는지만 적는다 */
function charms({ run }: Reader): Block[] {
  const known = run ? knownRegions(run) : [];
  const entry = (r: RegionId): Entry => {
    const { boss, name } = REGIONS[r];
    const id = charmFrom(boss);
    if (id && run?.charms.includes(id)) return { pic: { icon: CHARMS[id].icon }, name: CHARMS[id].name, tag: MOBS[boss].name, notes: [{ text: CHARMS[id].desc }] };
    return { pic: { icon: 'ui_lock' }, name: '아직 얻지 못한 것', notes: [{ text: known.includes(r) ? `${name}의 ${josa(MOBS[boss].name, '이', '가')} 갖고 있다.` : '아직 모르는 곳에 있다.' }] };
  };
  const all = madeRegions(run).filter(isDen).filter((id) => charmFrom(REGIONS[id].boss) !== null);
  const open = all.filter((id) => known.includes(id));
  const [dens, deep] = [open.filter((id) => !REGIONS[id].deep), open.filter((id) => REGIONS[id].deep)];
  const left = all.length - open.length;
  const told = (run?.charms ?? []).filter((id) => (TALE_CHARM_IDS as CharmId[]).includes(id));
  const most = TALES.filter((t) => t.gifts.some(({ gift }) => 'charm' in gift)).length;
  return [
    say('사냥터의 주인과 왕을 이기거나 곁 이야기를 마치면 얻는다. 한 사람이 하나를 달고, 인물 창에서 바꿔 단다.'),
    { kind: 'list', of: REGION_IDS.map(entry) },
    head('왕의 노리개', '둘레의 사냥터마다 하나씩'),
    ...(dens.length > 0 ? [{ kind: 'list', of: dens.map(entry) } satisfies Block] : []),
    ...(left > 0 ? [say(`아직 가 보지 못한 곳에 ${left}개${dens.length > 0 ? '가 더' : '가'} 있다.`)] : []),
    ...(deep.length > 0 ? [head(`${CAVE.name}의 노리개`, '깊은 층의 호랑이가 하나씩'), { kind: 'list', of: deep.map(entry) } satisfies Block] : []),
    head('곁 이야기의 노리개', '고른 답에 따라 다른 것을 얻는다'),
    ...(told.length > 0 ? [{ kind: 'list', of: told.map((id): Entry => ({ pic: { icon: CHARMS[id].icon }, name: CHARMS[id].name, notes: [{ text: CHARMS[id].desc }] })) } satisfies Block] : []),
    ...(told.length < most ? [say(`곁 이야기를 마치면 ${told.length > 0 ? `${most - told.length}개를 더` : `${most}개를`} 얻는다. 어디에 이야기가 있는지는 일지에 적힌다.`)] : []),
  ];
}

export const GOODS: Chapter = {
  id: 'goods',
  name: '물건',
  leaves: [
    { id: 'bag', name: '먹을 것', fill: bag },
    { id: 'gear', name: '장비', fill: gear },
    { id: 'forge', name: '벼리기', fill: forging },
    { id: 'craft', name: '버릇', fill: crafts },
    { id: 'charm', name: '노리개', fill: charms },
  ],
};
