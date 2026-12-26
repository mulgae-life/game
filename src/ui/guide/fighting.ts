import { BAD, COUNTERS, REST_GAIN, SEEP, SWING_GAIN } from '../../core/battle';
import { met } from '../../core/run';
import type { StanceId, StatusId } from '../../core/types';
import { BESTIARY_IDS } from '../../data/bestiary';
import { ARTS, CLASSES, CLASS_IDS, type ArtDef } from '../../data/classes';
import { LINKS } from '../../data/links';
import { MOBS } from '../../data/mobs';
import { COMBOS, SKILLS, STANCES, STANCE_IDS, type SkillDef } from '../../data/skills';
import { STATUS_IDS, statusOf } from '../../data/status';
import { TRAIT_IDS, traitDef } from '../../data/traits';
import { facing } from '../advice';
import { WASHERS, josa, listed } from '../words';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 둘째 장: 한 턴의 흐름, 자세, 기 끊기, 합격기, 연계, 상태

const ALL = Object.values(SKILLS);
const pick = (want: (s: SkillDef) => boolean): string[] => ALL.filter(want).map((s) => s.name);
const named = (want: (s: SkillDef) => boolean): string => pick(want).join(', ');
const hostile = (s: SkillDef): boolean => s.target === 'enemy' || s.target === 'foes';

const round = (): Block[] => [
  say('명령을 모두 고르면 빠른 사람부터 한 번씩 움직인다. 적은 이번 턴에 잡을 자세를 먼저 보여 준다.'),
  { kind: 'terms', of: [['예고', '적의 머리 위에 자세가 뜬다. 아무것도 없으면 보통 자세다. 큰 기술을 쓰려 할 때는 무엇을 할지도 뜨고, 위험한 사람에게 붉은 느낌표가 붙는다.']] },
  head('두 줄'),
  { kind: 'ranks', ours: [['mage', 'taoist'], ['warrior', 'rogue']], foes: ['squirrel', 'pheasant'] },
  say('앞줄이 하나라도 서 있으면 가까이서 치는 공격은 뒷줄에 닿지 않는다. 앞줄이 모두 쓰러지거나 숨으면 닿는다.'),
  { kind: 'terms', of: [['뒷줄까지 닿는 기술', named((s) => hostile(s) && s.reach === 'any')], ['뒷줄까지 가르는 기술', named((s) => s.through !== undefined)]] },
  head('단단한 적'),
  say('상대의 방어가 높을수록 기본 공격이 덜 들어간다. 아래 기술은 방어를 무시한다.'),
  { kind: 'terms', of: CLASS_IDS.map((c): [string, string] => [CLASSES[c].name, named((s) => s.cls === c && s.blow?.raw === true)]) },
  head('마력'),
  { kind: 'terms', of: [['공격', `기본 공격이 맞을 때마다 ${percent(SWING_GAIN)}가 돌아온다.`], ['쉬기', `${percent(REST_GAIN)}가 돌아온다.`], ['턴이 끝날 때', `저절로 ${percent(SEEP)}가 돌아온다.`]] },
  head('도망'),
  say('빠를수록 잘 달아난다. 달아나면 그 무리는 한동안 쫓아오지 않는다. 사냥터의 주인과 왕에게는 등을 보일 수 없다.'),
];

/** 먼저 움직이는 자세부터. 차례가 같은 것은 한데 묶는다 */
const order = (): string => {
  const steps = [...new Set(STANCE_IDS.map((id) => STANCES[id].order))].sort((a, b) => b - a);
  return steps.map((n) => listed(STANCE_IDS.filter((id) => STANCES[id].order === n).map((id) => STANCES[id].name))).join(', ');
};

const stances = (): Block[] => [
  say('턴마다 한 사람이 하나씩 잡는다. 주고받는 피해와 움직이는 차례가 달라진다.'),
  {
    kind: 'list',
    of: STANCE_IDS.map((id: StanceId): Entry => {
      const s = STANCES[id];
      const foe = facing(id, ALL.map((x) => x.id));
      return { pic: { icon: s.icon }, name: s.name, tag: `주는 피해 ${percent(s.deal)}, 받는 피해 ${percent(s.take)}`, notes: [{ text: s.desc }, ...(foe ? [{ text: `적이 잡으면 ${foe}`, tone: 'tip' as const }] : [])] };
    }),
  },
  head('움직이는 차례'),
  say(`${order()} 차례로 움직인다. 같은 자세끼리는 대체로 빠른 사람이 먼저다.`),
  say(`${josa(named((s) => s.swift === true), '은', '는')} 어떤 자세로 써도 가장 먼저 걸리고, 합격기가 그다음이다. 느려진 사람도 이것만은 먼저 쓰지만, 다른 일은 맨 나중에 한다.`),
  head('되받아치기'),
  say(`반격 자세로 공격을 고르면 먼저 치지 않고 기다린다. 가까이서 때리는 적을 한 턴에 ${COUNTERS}번까지 되받아친다. 멀리서 오는 기술에는 소용이 없다.`),
];

const cutting = (): Block[] => [
  say('어떤 적은 한 턴 동안 기를 모으고 다음 턴에 크게 때린다. 모으는 턴에는 머리 위에 ‘기를 모은다’가 뜬다. 주인과 왕은 저마다 다른 몸짓을 한다.'),
  say(`기를 모은 다음 턴, 적이 때리기 전에 끊는다. 그래서 먼저 움직이는 선공 자세가 좋다. ${josa(listed(pick((s) => s.gives?.status === 'stun')), '은', '는')} 모으려는 턴에 먼저 걸어도 막는다.`),
  {
    kind: 'list',
    of: [
      ...ALL.filter((s) => s.cuts).map((s): Entry => ({ pic: { icon: s.icon }, name: s.name, tag: CLASSES[s.cls].name, notes: [{ text: s.desc }] })),
      ...Object.values(COMBOS).filter((c) => c.cuts).map((c): Entry => ({ pic: { icon: c.icon }, name: c.name, tag: '합격기', notes: [{ text: c.desc }] })),
    ],
  },
  head('오기'),
  say('한 번 끊긴 적은 이를 악문다. 그다음에 모으는 기는 끊기지 않으니 수비로 받아 낸다.'),
];

const combos = (): Block[] => [
  say('때리고 맞을 때마다 기세가 찬다. 수비로 받아 내거나 적을 쓰러뜨리면 더 차고, 주인이나 왕과 싸울 때는 훨씬 빨리 찬다.'),
  say('가득 차면 두 사람이 제 차례를 함께 써서 합격기를 펼친다. 쓰고 나면 기세는 비워진다.'),
  { kind: 'list', of: Object.values(COMBOS).map((c): Entry => ({ pic: { faces: c.pair }, name: c.name, tag: c.pair.map((x) => CLASSES[x].name).join(', '), notes: [{ text: c.desc }] })) },
];

/** 이 상태를 거는 재주 */
const artsFor = (s: StatusId): string[] => Object.values(ARTS as Record<string, ArtDef>).filter((a) => a.adds?.gives.status === s).map((a) => a.name);

const links = (): Block[] => [
  say('한 사람이 걸어 둔 것을 다른 사람이 쳐서 터뜨린다. 지금 이을 수 있는 기술에는 고리 표시가 붙는다.'),
  {
    kind: 'list',
    of: Object.values(LINKS).map((l): Entry => {
      const from = [...l.from.map((id) => SKILLS[id].name), ...artsFor(l.mark).map((name) => `재주 ‘${name}’`)].join(', ');
      return { pic: { faces: l.pair }, name: l.name, tag: l.pair.map((x) => CLASSES[x].name).join(', '), notes: [{ text: `${l.when} ${l.then}` }, { text: `${from} 다음에 ${l.by.map((id) => SKILLS[id].name).join(', ')}`, tone: 'link' }] };
    }),
  },
];

/** 이 상태를 거는 우리 편의 기술과 재주. 이름이 같은 기술 하나뿐이면 적지 않는다 */
function givers(s: StatusId): string | undefined {
  const list = [
    ...ALL.filter((x) => [x.gives, x.sting, x.coat].some((g) => g?.status === s)).map((x) => x.name),
    ...Object.values(COMBOS).filter((c) => c.gives?.status === s || (s === 'burn' && c.sears)).map((c) => c.name),
    ...artsFor(s),
  ];
  return list.length > 1 || (list.length === 1 && list[0] !== statusOf(s).name) ? list.join(', ') : undefined;
}

const statuses = (): Block[] => {
  // 그림이 없는 상태는 화면에 보이지 않는다
  const shown = STATUS_IDS.filter((id) => statusOf(id).icon);
  const stuck = shown.filter((id) => !statusOf(id).good && !BAD.includes(id));
  const list = (good: boolean): Block => ({
    kind: 'list',
    of: shown.filter((id) => statusOf(id).good === good).map((id): Entry => ({ pic: { icon: statusOf(id).icon! }, name: statusOf(id).name, tag: givers(id), notes: [{ text: statusOf(id).desc }] })),
  });
  return [
    say('머리 위와 얼굴 옆에 작은 그림으로 뜬다. 싸우는 동안에는 ‘정보’에서 걸린 것만 모아 본다.'),
    head('해로운 것'),
    say(`${josa(WASHERS, '으로', '로')} 씻는다.${stuck.length > 0 ? ` ${josa(stuck.map((id) => statusOf(id).name).join(', '), '은', '는')} 씻기지 않는다.` : ''}`),
    list(false),
    head('이로운 것'),
    list(true),
  ];
};

/** 만나 본 몹의 성질만 적는다 */
const natures = ({ run }: Reader): Block[] | null => {
  const seen = BESTIARY_IDS.filter((id) => run && met(run, id));
  const of = TRAIT_IDS.flatMap((id): Entry[] => {
    const who = seen.filter((m) => MOBS[m].trait?.id === id);
    const { name, desc, tip } = traitDef(id);
    return who[0] ? [{ pic: { mob: who[0], known: true }, name, tag: who.map((m) => MOBS[m].name).join(', '), notes: [{ text: desc }, { text: tip, tone: 'tip' }] }] : [];
  });
  return of.length > 0 ? [say('둘레의 사냥터에는 성질을 타고난 몹이 많다. 만나 본 것만 적는다.'), { kind: 'list', of }] : null;
};

export const FIGHTING: Chapter = {
  id: 'fight',
  name: '싸움',
  leaves: [
    { id: 'round', name: '한 턴', fill: round },
    { id: 'stance', name: '자세', fill: stances },
    { id: 'cut', name: '기 끊기', fill: cutting },
    { id: 'combo', name: '합격기', fill: combos },
    { id: 'link', name: '연계', fill: links },
    { id: 'status', name: '상태', fill: statuses },
    { id: 'nature', name: '성질', fill: natures },
  ],
};
