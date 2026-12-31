import { planOf, spiritsOf } from '../../core/party';
import { leader } from '../../core/run';
import type { ClassId } from '../../core/types';
import { ARTS, BUILDS, CLASSES, CLASS_IDS, RANK_LEVELS, SPIRITS, START_LEVEL } from '../../data/classes';
import { SKILLS } from '../../data/skills';
import { skillNotes } from '../skillText';
import { ended, riseGains } from '../words';
import { dawned, head, say, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 셋째 장: 직업마다의 기술, 승급, 권하는 짜임

/** 모두 배운 뒤의 레벨 */
const GROWN = Math.max(...Object.values(SKILLS).map((s) => s.learn));

function about(cls: ClassId, r: Reader): Block[] {
  const { run } = r;
  const c = CLASSES[cls];
  const h = run?.party.find((x) => x.cls === cls);
  const { hp, mp, atk, def, spd } = c.base;
  return [
    { kind: 'dress', cls, late: dawned(r) },
    say(`${c.pitch}. ${c.play}`),
    { kind: 'terms', of: [['서는 줄', c.row === 0 ? '앞줄' : '뒷줄'], [`${START_LEVEL}레벨`, Object.entries({ 체력: hp, 마력: mp, 공격: atk, 방어: def, 빠르기: spd }).map(([k, v]) => `${k}\u00a0${v}`).join(', ')]] },
    head('기술', h ? `${h.name}의 레벨과 숙련으로 셈한 값` : undefined),
    { kind: 'list', of: c.skills.map((id): Entry => ({ pic: { icon: SKILLS[id].icon }, name: SKILLS[id].name, tag: `${SKILLS[id].learn}레벨`, notes: skillNotes(id, h, dawned(r)) })) },
    ...c.ranks.flatMap((pair, step): Block[] => [
      head(step === 0 ? '첫 승급' : '둘째 승급', `${RANK_LEVELS[step as 0 | 1]}레벨부터`),
      { kind: 'terms', of: pair.map((w) => [w.name, `${ARTS[w.art].name}: ${ended(ARTS[w.art].desc)}`]) },
    ]),
    // 결말을 본 사람에게만 알린다
    ...(dawned(r) ? [
      head('새해의 승급', '주인공만 한다'),
      { kind: 'list' as const, of: [{ pic: { icon: SKILLS[c.rise.skill].icon }, name: SKILLS[c.rise.skill].name, tag: c.rise.name, notes: [...skillNotes(c.rise.skill, h), { text: riseGains(cls) }] }] },
    ] : []),
    ...(run && spiritsOf(cls, run.flags).length > 0 ? [head('띠 신의 기운', spiritsOf(cls, run.flags).length > 1 ? '하나만 듣는다. 인물 창에서 고른다' : '몸에 밴 것'), { kind: 'terms', of: spiritsOf(cls, run.flags).map((id) => [SPIRITS[id].name, ended(SPIRITS[id].desc)]) } satisfies Block] : []),
    head('권하는 짜임'),
    ...BUILDS[cls].map((b, i): Block => ({ kind: 'list', of: [{ pic: { icon: SKILLS[b.order[0]!].icon }, name: b.name, notes: [{ text: b.desc }, { text: planOf(cls, GROWN, i).map((id) => SKILLS[id].name).join(', '), tone: 'cost' }] }] })),
  ];
}

export const TRADES: Chapter = { id: 'skill', name: '기술', home: ({ run }) => (run ? leader(run).cls : CLASS_IDS[0]!), leaves: CLASS_IDS.map((cls) => ({ id: cls, name: CLASSES[cls].name, fill: (r) => about(cls, r) })) };
