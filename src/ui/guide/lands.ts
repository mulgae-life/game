import { PEDDLER_MARKUP, adviseOf } from '../../core/market';
import { beaten, knownRegions, met } from '../../core/run';
import { CLASS_IDS } from '../../data/classes';
import { FLOORS, REGIONS, REGION_IDS } from '../../data/floors';
import { MOBS } from '../../data/mobs';
import { NOTES } from '../../data/story/notes';
import { WISH } from '../../data/wishes';
import { MARKS } from '../Minimap';
import { josa } from '../words';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';
import { folkOf } from './beasts';

// 설명서의 다섯째 장: 사냥터, 길에서 만나는 것, 작은 지도 보는 법

const lands = ({ run, region }: Reader): Block[] => {
  const r = REGIONS[region];
  const notes = NOTES.filter((n) => n.region === region);
  const got = notes.filter((n) => run?.notes.includes(n.id)).length;
  const floors = FLOORS.filter((f) => f.region === region).length;
  const about: Block[] = [
    head(r.name, `권장 ${run ? adviseOf(run, region) : r.advise}레벨`),
    {
      kind: 'terms',
      of: [
        ['층', floors > 1 ? `${floors}층까지 있다.` : '한 층뿐이다.'],
        ['주인', run && beaten(run, region) ? `${MOBS[r.boss].name}. 이미 물러났다.` : `${floors > 1 ? '마지막 층 끝' : '맨 안쪽'}에서 ${josa(MOBS[r.boss].name, '이', '가')} 기다린다.`],
        ['쪽지', got === 0 ? `${notes.length}장이 떨어져 있다.` : got === notes.length ? `${got}장을 모두 주웠다.` : `${notes.length}장 가운데 ${got}장을 주웠다.`],
      ],
    },
    { kind: 'crowd', mobs: folkOf(region).map((id) => ({ id, known: run !== null && met(run, id) })), to: `beast/${region}` },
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
    { pic: { icon: 'ui_user' }, name: '함께 갈 사람', notes: [{ text: `일행이 ${CLASS_IDS.length}명이 될 때까지 새 사냥터의 첫 층에서 한 사람씩 만난다. 말을 걸면 일행이 된다. 만나기 전에는 그 층의 문이 열리지 않는다.` }] },
    { pic: { thing: 'altar0' }, name: '제단', notes: [{ text: '마지막 층 끝에 있다. 그 앞에서 사냥터의 주인이 기다린다.' }] },
    { pic: { thing: 'chest0' }, name: '상자', notes: [{ text: `장비 하나와 돈이 들어 있다. 떡이나 식혜, 부적이 나오기도 한다.${snappy.length > 0 ? ` ${snappy.join(', ')}의 상자는 가끔 덤벼든다.` : ''}` }] },
    { pic: { thing: 'spring0' }, name: '옹달샘', notes: [{ text: '한 번 마시면 모두의 체력과 마력이 가득 찬다.' }] },
    { pic: { thing: 'cairn0' }, name: '돌탑', notes: [{ text: `돌을 얹고 소원을 하나 빈다. ${WISH.fights}번 싸우는 동안 공격이 ${percent(WISH.by)} 오르거나, 받는 피해가 ${percent(WISH.by)} 줄거나, 경험치를 ${percent(WISH.by)} 더 얻는다.` }] },
    { pic: { npc: 'peddler' }, name: '떠돌이 장수', notes: [{ text: `먹을 것과 부적, 산삼을 판다. 주막의 ${PEDDLER_MARKUP}배를 받는다.` }] },
    { pic: { thing: 'note0' }, name: '쪽지', notes: [{ text: `옛 이용자가 남긴 글이다. 사냥터마다 ${each}장씩 있다. 한 층에 한 장씩 놓이고, 다시 들어가면 다른 쪽지가 있다. 마을 버드나무 아래에서 답장한다.` }] },
  ];
  return [
    say(`층은 들어설 때마다 새로 생긴다. ${tame.join(', ')}의 몹은 먼저 덤비지 않지만, 그 밖의 곳에서는 가까이 가면 쫓아온다.`),
    { kind: 'list', of },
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
    { id: 'map', name: '작은 지도', fill: small },
  ],
};
