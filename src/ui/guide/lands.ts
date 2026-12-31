import { caveOpen, kingsFor } from '../../core/cave';
import { PEDDLER_MARKUP } from '../../core/market';
import { beaten, count, knownRegions } from '../../core/run';
import { CAVE } from '../../data/cave';
import { CLASS_IDS } from '../../data/classes';
import { RINGS } from '../../data/dens';
import { REGIONS, REGION_IDS, floorsOf, landOf, ringOf } from '../../data/floors';
import { RARITY } from '../../data/gear';
import { ITEMS } from '../../data/items';
import { MOBS } from '../../data/mobs';
import { NOTES } from '../../data/story/notes';
import { WISH } from '../../data/wishes';
import { MARKS } from '../Minimap';
import { josa } from '../words';
import { tollSays } from './basics';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';
import { around, crowdOf, lure, ringed } from './beasts';

// 설명서의 다섯째 장: 사냥터, 길에서 만나는 것, 작은 지도 보는 법

const lands = (reader: Reader): Block[] => {
  const { run, region } = reader;
  const ring = ringOf(region);
  const courts = ring && ringed(ring)(reader);
  if (courts) return [{ kind: 'map', of: 'world', beside: [head(RINGS[ring].name), ...courts] }];
  const at = landOf(region);
  const r = REGIONS[at];
  const notes = NOTES.filter((n) => n.region === at);
  const got = notes.filter((n) => run?.notes.includes(n.id)).length;
  const floors = floorsOf(at).length;
  const about: Block[] = [
    head(r.name, lure(at, run)),
    {
      kind: 'terms',
      of: [
        ['층', floors > 1 ? `${floors}층까지 있다.` : '한 층뿐이다.'],
        ['주인', run && beaten(run, at) ? `${MOBS[r.boss].name}. 이미 물러났다.` : `${floors > 1 ? '마지막 층 끝' : '맨 안쪽'}에서 ${josa(MOBS[r.boss].name, '이', '가')} 기다린다.`],
        ['쪽지', got === 0 ? `${notes.length}장이 떨어져 있다.` : got === notes.length ? `${got}장을 모두 주웠다.` : `${notes.length}장 가운데 ${got}장을 주웠다.`],
      ],
    },
    crowdOf(at, run, '사는 몹을 자세히 본다'),
    ...around(at, run),
  ];
  return [{ kind: 'map', of: 'world', beside: about }];
};

const road = ({ run }: Reader): Block[] => {
  const snappy = run ? knownRegions(run).filter((id) => REGIONS[id].mimic).map((id) => REGIONS[id].name) : [];
  const tame = REGION_IDS.filter((id) => !REGIONS[id].hostile).map((id) => REGIONS[id].name);
  const each = NOTES.length / REGION_IDS.length;
  const of: Entry[] = [
    { pic: { thing: 'shrine0' }, name: '서낭당', notes: [{ text: '층마다 입구에 있다. 층에 들어설 때마다 한 번, 모두의 체력과 마력을 채워 준다. 여기서 마을로 돌아간다.' }] },
    { pic: { thing: 'gate0' }, name: '문', notes: [{ text: '다음 층으로 간다. 무리를 모두 잡지 않아도 된다.' }] },
    { pic: { icon: 'ui_user' }, name: '함께 갈 사람', notes: [{ text: `일행이 ${CLASS_IDS.length}명이 될 때까지 새 사냥터의 첫 층에서 한 사람씩 만난다. 말을 걸면 일행이 된다. 만나기 전에는 그 층의 문이 열리지 않는다. 둘레의 사냥터에는 없다.` }] },
    { pic: { thing: 'altar0' }, name: '제단', notes: [{ text: '마지막 층 끝에 있다. 그 앞에서 사냥터의 주인이 기다린다.' }] },
    { pic: { thing: 'chest0' }, name: '상자', notes: [{ text: `장비 하나와 돈이 들어 있다. 떡이나 식혜, 부적이 나오기도 한다.${snappy.length > 0 ? ` ${snappy.join(', ')}의 상자는 가끔 덤벼든다.` : ''}` }] },
    { pic: { thing: 'spring0' }, name: '옹달샘', notes: [{ text: '한 번 마시면 모두의 체력과 마력이 가득 찬다.' }] },
    { pic: { thing: 'cairn0' }, name: '돌탑', notes: [{ text: `돌을 얹고 소원을 하나 빈다. ${WISH.fights}번 싸우는 동안 공격이 ${percent(WISH.by)} 오르거나, 받는 피해가 ${percent(WISH.by)} 줄거나, 경험치를 ${percent(WISH.by)} 더 얻는다.` }] },
    { pic: { npc: 'peddler' }, name: '떠돌이 장수', notes: [{ text: `먹을 것과 부적, 산삼을 판다. 주막의 ${PEDDLER_MARKUP}배를 받는다.${run && run.loop > 0 ? ` ${RARITY[2].name} 장비가 든 보따리도 하나 판다.` : ''}` }] },
    { pic: { thing: 'note0' }, name: '쪽지', notes: [{ text: `길에 묶인 이웃이 남긴 글이다. 사냥터마다 ${each}장씩 있다. 한 층에 한 장씩 놓이고, 다시 들어가면 다른 쪽지가 있다. 마을 버드나무 아래에서 답장하면 그 사람이 돌아온다. 둘레의 사냥터에는 없다.` }] },
  ];
  return [
    say(`층은 들어설 때마다 새로 생긴다. ${tame.join(', ')}의 몹은 먼저 덤비지 않지만, 그 밖의 곳에서는 가까이 가면 쫓아온다.`),
    { kind: 'list', of },
  ];
};

const cave = ({ run }: Reader): Block[] | null => {
  if (!run || !caveOpen(run)) return null;
  const best = count(run, 'cave:best');
  const worn = CAVE.charms.map((n, i) => `${i < CAVE.charms.length - 1 ? `${(i + 1) * CAVE.stretch}층까지` : '그 아래로는'} ${n}개`).join(', ');
  return [
    head(CAVE.name, best > 0 ? `${best}층까지 내려가 보았다` : '아직 내려가 보지 않았다'),
    say('갈림길마다 길이 셋이고, 길마다 무리가 하나씩 막고 있다. 한 무리를 이기면 그 길만 열리고 나머지 둘은 무너진다. 길을 누르면 먼저 그 앞에 서서 길 끝에 무엇이 있는지 본다. 한 번 더 누르면 덤빈다.'),
    {
      kind: 'list',
      of: [
        { pic: { thing: 'chest0' }, name: '상자', notes: [{ text: `장비 하나와 돈이 들어 있다. ${RARITY[2].name} 것이나 ${RARITY[3].name} 것만 나오고, 깊을수록 세다.` }] },
        { pic: { thing: 'spring0' }, name: '옹달샘', notes: [{ text: '한 번 마시면 모두의 체력과 마력이 가득 찬다.' }] },
        { pic: { thing: 'cairn0' }, name: '돌탑', notes: [{ text: '돌을 얹고 소원을 하나 빈다. 쉬는 층에서 빈 소원은 그 아래 호랑이까지 이어진다.' }] },
        { pic: { npc: 'peddler' }, name: '떠돌이 장수', notes: [{ text: `먹을 것과 부적, 산삼을 판다. ${RARITY[2].name} 장비가 든 보따리도 하나 판다.` }] },
        { pic: { thing: 'maw1' }, name: '혀를 내민 문', notes: [{ text: `미끄러져 ${CAVE.slide}층을 한 번에 내려간다. 호랑이가 있는 층은 지나치지 못한다.` }] },
        ...kingsFor(run).slice(0, 1).map((mob): Entry => ({ pic: { mob, known: true }, name: '왕이 막은 길', notes: [{ text: '이겨 본 왕이 막고 있다. 왕과 상자에서 장비를 하나씩 얻는다. 노리개는 나오지 않는다.' }] })),
      ],
    },
    head('알아 둘 것'),
    {
      kind: 'terms',
      of: [
        ['노리개', `굴에서는 여러 개 단다. 한 사람이 다는 수는 ${worn}다.`],
        ['기운', '걸어도 체력과 마력이 차지 않는다.'],
        ['깊은 층', '내려갈수록 적의 레벨이 오르고, 같은 레벨이라도 바깥의 적보다 더 세다. 막히면 자란 뒤에 다시 온다.'],
        ['쉬는 층', `${CAVE.rest}층, ${CAVE.stretch + CAVE.rest}층처럼 ${CAVE.stretch}층마다 하나씩 있다. 적이 없고 서낭당과 돌탑, 떠돌이 장수가 있다. 여기까지 내려가면 다음에는 이 층부터 내려간다.`],
        ['호랑이', `${CAVE.stretch}층마다 기다린다. 이기면 ${josa(ITEMS.ginseng.name, '을', '를')} 얻고 ${RARITY[3].name} 장비 셋 가운데 하나를 고른다. 다음부터 그 아래층에서 시작한다.${run.difficulty === 'spicy' ? '' : ' 거듭 지면 호랑이도 조금씩 지친다.'}`],
        ['동아줄', '층마다 내려와 있다. 잡으면 잃는 것 없이 마을로 올라간다.'],
        ['쓰러지면', `${run.difficulty === 'story' ? '같은 층' : '굴 밖'}에서 눈을 뜬다. ${tollSays(run)}, 장비와 경험은 그대로다.`],
      ],
    },
  ];
};

const small = ({ inside }: Reader): Block[] => {
  const key: Block[] = [say('화면 오른쪽 위의 작은 지도에 찍히는 점들이다.'), { kind: 'list', of: Object.values(MARKS).map((mark): Entry => ({ pic: { mark }, name: mark.name, notes: [] })) }];
  return inside ? [{ kind: 'map', of: 'here', beside: key }] : key;
};

export const LANDS: Chapter = {
  id: 'land',
  name: '사냥터',
  leaves: [
    { id: 'world', name: '사냥터', fill: lands },
    { id: 'road', name: '길에서', fill: road },
    { id: 'cave', name: CAVE.name, fill: cave },
    { id: 'map', name: '작은 지도', fill: small },
  ],
};
