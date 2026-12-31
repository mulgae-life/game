import { BAD, COUNTERS, REST_GAIN, SEEP, SWING_GAIN } from '../../core/battle';
import { befriending, met } from '../../core/run';
import type { StanceId, StatusId } from '../../core/types';
import { BESTIARY_IDS } from '../../data/bestiary';
import { BOND, FEED } from '../../data/buddies';
import { ARTS, CLASSES, CLASS_IDS, type ArtDef } from '../../data/classes';
import { ITEMS } from '../../data/items';
import { LINKS } from '../../data/links';
import { MOBS } from '../../data/mobs';
import { COMBOS, SKILLS, STANCES, STANCE_IDS, type SkillDef } from '../../data/skills';
import { STATUS_IDS, statusOf } from '../../data/status';
import { TOWN_YARD } from '../../data/town';
import { TRAIT_IDS, traitDef } from '../../data/traits';
import { facing } from '../advice';
import { WASHERS, josa, listed } from '../words';
import { change, head, percent, say, skillsFor, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 둘째 장: 한 턴의 흐름, 자세, 기 끊기, 합격기, 연계, 상태, 성질, 길동무

const pick = (r: Reader, want: (s: SkillDef) => boolean): string[] => skillsFor(r).filter(want).map((s) => s.name);
const named = (r: Reader, want: (s: SkillDef) => boolean): string => pick(r, want).join(', ');
const hostile = (s: SkillDef): boolean => s.target === 'enemy' || s.target === 'foes';

const round = (r: Reader): Block[] => [
  say('명령을 모두 고르면 빠른 사람부터 한 번씩 움직인다. 적은 이번 턴에 잡을 자세를 먼저 보여 준다.'),
  { kind: 'terms', of: [['예고', '적의 머리 위에 자세가 뜬다. 아무것도 없으면 보통 자세다. 큰 기술을 쓰려 할 때는 무엇을 할지도 뜨고, 위험한 사람에게 붉은 느낌표가 붙는다.']] },
  head('두 줄'),
  { kind: 'ranks', ours: [['mage', 'taoist'], ['warrior', 'rogue']], foes: ['squirrel', 'pheasant'] },
  say('앞줄이 하나라도 서 있으면 가까이서 치는 공격은 뒷줄에 닿지 않는다. 앞줄이 모두 쓰러지거나 숨으면 닿는다.'),
  { kind: 'terms', of: [['뒷줄까지 닿는 기술', named(r, (s) => hostile(s) && s.reach === 'any')], ['뒷줄까지 가르는 기술', named(r, (s) => s.through !== undefined)]] },
  head('단단한 적'),
  say('상대의 방어가 높을수록 기본 공격이 덜 들어간다. 아래 기술은 방어를 무시한다.'),
  { kind: 'terms', of: CLASS_IDS.map((c): [string, string] => [CLASSES[c].name, named(r, (s) => s.cls === c && s.blow?.raw === true)]) },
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

const stances = (r: Reader): Block[] => [
  say('턴마다 한 사람이 하나씩 잡는다. 주고받는 피해와 움직이는 차례가 달라진다.'),
  {
    kind: 'list',
    of: STANCE_IDS.map((id: StanceId): Entry => {
      const s = STANCES[id];
      const foe = facing(id, skillsFor(r).map((x) => x.id));
      return { pic: { icon: s.icon }, name: s.name, tag: `주는 피해 ${percent(s.deal)}, 받는 피해 ${percent(s.take)}`, notes: [{ text: s.desc }, ...(foe ? [{ text: `적이 잡으면 ${foe}`, tone: 'tip' as const }] : [])] };
    }),
  },
  head('움직이는 차례'),
  say(`${order()} 차례로 움직인다. 같은 자세끼리는 대체로 빠른 사람이 먼저다.`),
  say(`${josa(named(r, (s) => s.swift === true), '은', '는')} 어떤 자세로 써도 가장 먼저 걸리고, 합격기가 그다음이다. 느려진 사람도 이것만은 먼저 쓰지만, 다른 일은 맨 나중에 한다.`),
  head('되받아치기'),
  say(`반격 자세로 공격을 고르면 먼저 치지 않고 기다린다. 가까이서 때리는 적을 한 턴에 ${COUNTERS}번까지 되받아친다. 멀리서 오는 기술에는 소용이 없다.`),
];

const cutting = (r: Reader): Block[] => [
  say('어떤 적은 한 턴 동안 기를 모으고 다음 턴에 크게 때린다. 모으는 턴에는 머리 위에 ‘기를 모은다’가 뜬다. 주인과 왕은 저마다 다른 몸짓을 한다.'),
  say(`기를 모은 다음 턴, 적이 때리기 전에 끊는다. 그래서 먼저 움직이는 선공 자세가 좋다. ${josa(listed(pick(r, (s) => s.gives?.status === 'stun')), '은', '는')} 모으려는 턴에 먼저 걸어도 막는다.`),
  {
    kind: 'list',
    of: [
      ...skillsFor(r).filter((s) => s.cuts).map((s): Entry => ({ pic: { icon: s.icon }, name: s.name, tag: CLASSES[s.cls].name, notes: [{ text: s.desc }] })),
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

const links = (r: Reader): Block[] => [
  say('한 사람이 걸어 둔 것을 다른 사람이 쳐서 터뜨린다. 지금 이을 수 있는 기술에는 고리 표시가 붙는다.'),
  {
    kind: 'list',
    of: Object.values(LINKS).map((l): Entry => {
      const from = [...l.from.map((id) => SKILLS[id].name), ...artsFor(l.mark).map((name) => `재주 ‘${name}’`)].join(', ');
      return { pic: { faces: l.pair }, name: l.name, tag: l.pair.map((x) => CLASSES[x].name).join(', '), notes: [{ text: `${l.when} ${l.then}` }, { text: `${from} 다음에 ${named(r, (s) => l.by.includes(s.id))}`, tone: 'link' }] };
    }),
  },
];

/** 이 상태를 거는 우리 편의 기술과 재주. 이름이 같은 기술 하나뿐이면 적지 않는다 */
function givers(r: Reader, s: StatusId): string | undefined {
  const list = [
    ...skillsFor(r).filter((x) => [x.gives, x.sting, x.coat].some((g) => g?.status === s)).map((x) => x.name),
    ...Object.values(COMBOS).filter((c) => c.gives?.status === s || (s === 'burn' && c.sears)).map((c) => c.name),
    ...artsFor(s),
  ];
  return list.length > 1 || (list.length === 1 && list[0] !== statusOf(s).name) ? list.join(', ') : undefined;
}

const statuses = (r: Reader): Block[] => {
  const known = skillsFor(r);
  const late = Object.values(SKILLS).filter((s) => !known.includes(s)).map((s) => s.gives?.status);
  // 그림이 없는 상태는 화면에 보이지 않는다
  const shown = STATUS_IDS.filter((id) => statusOf(id).icon && !late.includes(id));
  const stuck = shown.filter((id) => !statusOf(id).good && !BAD.includes(id));
  const list = (good: boolean): Block => ({
    kind: 'list',
    of: shown.filter((id) => statusOf(id).good === good).map((id): Entry => ({ pic: { icon: statusOf(id).icon! }, name: statusOf(id).name, tag: givers(r, id), notes: [{ text: statusOf(id).desc }] })),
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

/** 길동무. 떡을 나눠 먹는 장면을 본 사람에게만 편다 */
function buddies({ run }: Reader): Block[] | null {
  if (!run || !befriending(run)) return null;
  const treat = ITEMS[FEED.item].name;
  return [
    say(`싸우다 적에게 ${josa(treat, '을', '를')} 건네면 길동무로 사귈 수 있다. 하나를 데리고 다니면 첫 턴부터 몇 턴마다 뛰어들어 한 번 거든다.`),
    say('힘의 바탕은 우리 네 사람의 공격을 고르게 나눈 만큼이다. 어디서 만났든 같다. 거들 일이 없으면 적에게 달려들고, 많이 다친 사람이 있으면 고치는 것부터 한다.'),
    {
      kind: 'terms',
      of: [
        ['건네기', `가방에서 ${josa(treat, '을', '를')} 고르고 적을 누르면 확률이 뜬다. 한 번 더 누르면 건넨다. 다른 일보다 먼저 건넨다.`],
        ['지휘', `켜면 네 사람이 함께 건넨다. 끄면 동료는 ${josa(treat, '을', '를')} 먹인 적을 나중에 친다.`],
        ['따라올 확률', `멀쩡한 적은 ${percent(FEED.base)}다. 크게 다칠수록, 나쁜 상태가 많을수록, 앞선 턴에 얻어먹었을수록 오른다.`],
        ['안 따라오면', '처음 한 번은 받아먹느라 하려던 일을 잊는다. 기를 모으던 적은 받아먹고도 멈추지 않는다.'],
        ['따라오면', '그 자리에서 싸움을 그만둔다. 경험치와 돈은 쓰러뜨린 것과 같다. 지거나 달아나도 길동무는 남는다. 길동무가 집어 온 것은 이겨야 남는다.'],
        ['사귈 수 없는 적', '주인과 왕, 그 곁의 적, 한자리에 심긴 것, 사람이던 것, 불려 나온 것은 받아먹지 않는다. 연습장에서는 건넬 수 없다.'],
        ['바꾸기', `인물 창에서 일행 옆의 길동무를 누른다. 버들골에는 정이 깊은 것부터 ${TOWN_YARD.length}마리가 나와 있고, 누르면 데리고 갈 수 있다.`],
      ],
    },
    head('정'),
    say(`함께 이길 때마다 정이 든다. 이미 사귄 것이 또 따라오면 ${FEED.again}번 이긴 만큼 든다. 기를 모아 크게 치는 길동무는 한 턴 더 뜸을 들인다.`),
    say('힘은 때리는 피해와 채우는 체력에 듣는다.'),
    { kind: 'table', head: ['정', '나서는 때', '힘'], rows: BOND.map((x, i) => [`${i + 1}단계`, `${x.every}턴마다`, x.force > 1 ? change(x.force) : '그대로']) },
  ];
}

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
    { id: 'buddy', name: '길동무', fill: buddies },
  ],
};
