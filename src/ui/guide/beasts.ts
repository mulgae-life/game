import { habitsOf } from '../../core/battle';
import { josa } from '../../core/korean';
import { adviseOf } from '../../core/market';
import { spiritFlag } from '../../core/party';
import { charmFrom, densAt, flagged, knownRegions, loopIn, met, native, ringAt, spiritFrom, type Run } from '../../core/run';
import type { CharmId, MobId, MobSkillId, RegionId, RingId, SpiritId, StanceId } from '../../core/types';
import { BESTIARY } from '../../data/bestiary';
import { CAVE } from '../../data/cave';
import { CLASSES, SPIRITS, SPIRIT_IDS } from '../../data/classes';
import { DEEP_DENS, DEN_IDS, RINGS, RING_IDS } from '../../data/dens';
import { REGIONS, REGION_IDS, dwellers, isDen, landOf, ringOf } from '../../data/floors';
import { CHARMS } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import type { RuleDef } from '../../data/kings';
import { LOOP_LEVELS, MOBS, NUMB_TO, isBoss, isLord, keeperOf, planted, retinue } from '../../data/mobs';
import { MOB_SKILLS, STANCES } from '../../data/skills';
import { statusOf } from '../../data/status';
import { traitDef } from '../../data/traits';
import { tastes } from '../advice';
import type { Note } from '../skillText';
import { ended } from '../words';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 여섯째 장: 사냥터마다 사는 몹과 주인. 만나 본 것만 풀어 쓴다

type Owned = readonly (CharmId | SpiritId)[];

/** 이 사냥터에 사는 것 모두. 주인과 그 곁에 있는 것이 끝에 온다 */
export const folkOf = (r: RegionId): MobId[] => [...dwellers(r), REGIONS[r].boss, ...retinue(REGIONS[r].boss)];

/** 적의 기술 하나를 짧게 */
function trick(id: MobSkillId, slow = false): string {
  const s = MOB_SKILLS[id];
  const traits = [
    slow && '한 턴 기를 모은다',
    s.reach === 'any' && '뒷줄까지', s.reach === 'front' && '앞줄 모두', s.reach === 'all' && '모두', s.reach === 'mates' && '무리 모두',
    s.heal && `체력 ${percent(s.heal)} 회복`, s.drain && '체력을 빼앗는다', s.pulls && '앞줄로 끌어낸다', s.wraps && '곁의 적을 감싸 한 대를 막아 준다', s.rallies && '무리가 모두 한 번 더 때린다', s.gives && statusOf(s.gives.status).name,
  ].filter((x) => typeof x === 'string');
  return traits.length > 0 ? `${s.name}(${traits.join(', ')})` : s.name;
}

/** 자주 잡는 자세. 가장 잦은 것의 셋에 하나는 되는 것만 적는다 */
function habits(id: MobId): string | null {
  const m = MOBS[id];
  if (m.faceless) return '얼굴이 보이지 않아 자세를 알 수 없다';
  if (planted(id)) return null;
  if (m.rule?.kind === 'suitors') return `잡는 자세: ${m.rule.guises.map((g) => `${g.name} 모습은 ${STANCES[g.stance].name}`).join(', ')}`;
  const odds = Object.entries(habitsOf(id)) as [StanceId, number][];
  const most = Math.max(...odds.map(([, n]) => n));
  return `자주 잡는 자세: ${odds.filter(([, n]) => n * 3 >= most).sort((a, b) => b[1] - a[1]).map(([s]) => STANCES[s].name).join(', ')}`;
}

/** owned는 이미 지닌 노리개와 기운. 다시 주지 않는다 */
function drops(id: MobId, owned: Owned): string | null {
  const m = MOBS[id];
  if (isBoss(id)) {
    const [charm, spirit] = [charmFrom(id), spiritFrom(id)];
    return `물러나며 주는 것: ${[...(charm && !owned.includes(charm) ? [CHARMS[charm].name] : []), ...(spirit && !owned.includes(spirit) ? [`${CLASSES[SPIRITS[spirit].cls].name}의 기운`] : []), ...(isLord(id) || native(id) ? [ITEMS.ginseng.name] : []), '장비'].join(', ')}`;
  }
  // 싸우는 도중에 불려 나온 것은 쓰러뜨려도 얻을 것이 없다
  if (keeperOf(id)) return null;
  const odds: [string, number | undefined][] = [['도토리', m.drop?.acorn], ...ITEM_IDS.map((x): [string, number | undefined] => [ITEMS[x].name, m.drop?.[x]]), ['장비', m.gear]];
  const list = odds.flatMap(([name, p]) => (p ? [`${name} ${percent(p)}`] : []));
  return list.length > 0 ? `떨어뜨리는 것: ${list.join(', ')}` : null;
}

/** 규칙의 자료에서 기술이 아닌데 기술과 이름이 같을 수 있는 칸 */
const ASIDE = ['kind', 'lures'];
/** 왕의 규칙에 든 기술 모두. 칸의 값이거나, 쓸 확률을 적은 표의 이름이다 */
const ruled = (part: object): MobSkillId[] => Object.entries(part).flatMap(([key, x]: [string, unknown]) => {
  if (ASIDE.includes(key)) return [];
  if (typeof x === 'object' && x !== null) return ruled(x);
  const id = typeof x === 'number' ? key : x;
  return typeof id === 'string' && id in MOB_SKILLS ? [id as MobSkillId] : [];
});

/** 왕의 규칙에 든 것은 싸우는 중에만 적는다 */
function tricks(id: MobId, fighting: boolean): string | null {
  const { windup, skills, rule } = MOBS[id];
  const list = [...new Set([...(windup ? [trick(windup.skill, true)] : []), ...(Object.keys(skills) as MobSkillId[]).map((s) => trick(s)), ...(fighting && rule ? ruled(rule) : []).map((s) => trick(s))])];
  return list.length > 0 ? `기술: ${list.join(', ')}` : null;
}

/** 타고난 성질. 싸우는 중이면 맞서는 법까지 적는다 */
function nature(id: MobId, fighting: boolean): string | null {
  const { trait } = MOBS[id];
  if (!trait) return null;
  const { name, desc, tip } = traitDef(trait.id);
  return `성질: ${name}. ${fighting ? `${ended(desc)} ${ended(tip)}` : desc}`;
}

/** 모습마다 약점이 다른 왕이 그 모습일 때를 가리키는 말 */
const WHEN: Partial<Record<RuleDef['kind'], readonly string[]>> = { shove: ['', '뒤집히면 '], turncoat: ['뒷줄 편이면 ', '앞줄 편이면 '] };

/** 잘 듣는 것과 덜 듣는 것. 모습이 바뀌는 왕은 그 모습일 때를 따로 적고, 모습이 바뀌어도 같으면 한 번만 적는다 */
function weakness(id: MobId): string | null {
  const { bane = [], rule } = MOBS[id];
  const list = rule?.kind === 'suitors' ? rule.guises.map((g, i) => [`${g.name} 모습에는 `, bane[i + 1] ?? {}] as const) : bane.map((x, i) => [(rule && WHEN[rule.kind]?.[i]) ?? '', x] as const);
  const said = new Set(list.flatMap(([when, x]) => {
    const how = tastes(x);
    return how ? [`${when}${how}`] : [];
  }));
  return said.size > 0 ? `약점: ${[...said].join('. ')}` : null;
}

/** 기계에게 걸리지 않는 것 */
const DEAF = `기계라 ${josa(NUMB_TO.map((s) => statusOf(s).name).join(', '), '이', '가')} 듣지 않는다`;

/** 성질의 풀이가 요령까지 말해 주는 몹. 무엇으로 깨어나고 피는지는 몹마다 달라 도감 글에만 있다 */
const told = (id: MobId): boolean => {
  const { trait, rule } = MOBS[id];
  return trait !== undefined && !rule && trait.id !== 'hatch' && trait.id !== 'bloom';
};

/** 몹 하나를 풀어 쓴 항목. 싸우는 중(fighting)이면 싸우는 데 쓸 것만 적는다 */
export function beastEntry(id: MobId, level: number, { fighting = false, owned = [] }: { fighting?: boolean; owned?: Owned }): Entry {
  const m = MOBS[id];
  const [looks, tip] = BESTIARY[id]!;
  const facts = [nature(id, fighting), weakness(id), m.numb ? DEAF : null, habits(id), tricks(id, fighting), fighting ? null : drops(id, owned)].filter((x) => x !== null);
  return {
    pic: { mob: id, known: true },
    name: m.name,
    tag: `${level}레벨, ${m.row === 0 ? '앞줄' : '뒷줄'}`,
    notes: [...(fighting ? [] : [{ text: looks }]), ...(fighting && told(id) ? [] : [{ text: tip, tone: 'tip' as const }]), ...facts.map((text): Note => ({ text, tone: 'cost' }))],
  };
}

/** 팻말에 적힌 권장 레벨 */
export const lure = (r: RegionId, run: Run | null): string => `권장 ${run ? adviseOf(run, r) : REGIONS[r].advise}레벨`;

/** 사냥터에 사는 것을 나란히 세우고, 누르면 그곳의 쪽을 편다 */
export const crowdOf = (r: RegionId, run: Run | null, text: string): Block => ({ kind: 'crowd', mobs: folkOf(r).map((id) => ({ id, known: run !== null && met(run, id) })), to: `beast/${r}`, text });

/** 이 큰 사냥터에 딸린 곳. 아직 열리지 않았으면 여는 법만 적는다 */
export function around(r: RegionId, run: Run | null): Block[] {
  const all = densAt(run, r);
  if (all.length === 0) return [];
  const open = all.filter((id) => run && knownRegions(run).includes(id));
  return [
    head('둘레의 사냥터', `${open.length}/${all.length}`),
    ...(open.length === 0 ? [say(`${MOBS[REGIONS[r].boss].name}, 이 사냥터의 주인을 이기면 둘레의 사냥터 ${all.length}곳이 열린다.`)] : open.map((id) => crowdOf(id, run, `${REGIONS[id].name}, ${lure(id, run)}`))),
  ];
}

function den(r: RegionId, { run }: Reader): Block[] | null {
  if (r !== REGION_IDS[0] && !(run && knownRegions(run).includes(r))) return null;
  const all = folkOf(r);
  const seen = all.filter((id) => run && met(run, id));
  const plain = dwellers(r);
  const list = (ids: MobId[]): Block => ({ kind: 'list', of: ids.map((id) => (run && seen.includes(id) ? beastEntry(id, MOBS[id].level + loopIn(run, r) * LOOP_LEVELS, { owned: [...run.charms, ...SPIRIT_IDS.filter((s) => flagged(run, spiritFlag(s)))] }) : { pic: { mob: id, known: false }, name: '아직 만나지 못한 것', notes: [] })) });
  return [
    ...(isDen(r) ? [head(REGIONS[r].name, lure(r, run))] : []),
    say(seen.length === 0 ? '아직 하나도 만나지 못했다. 만나 본 것만 풀어 적는다.' : seen.length < all.length ? `${all.length}가지 가운데 ${seen.length}가지를 만났다. 만나 본 것만 풀어 적는다.` : `${REGIONS[r].name}에 사는 것을 모두 만났다.`),
    list(plain),
    head(ringOf(r) ? '이곳의 신' : isDen(r) ? '이곳의 왕' : '사냥터의 주인'),
    list(all.filter((id) => !plain.includes(id))),
    ...around(r, run),
  ];
}

/** 따로 묶은 사냥터. 열린 곳만 적는다 */
export const ringed = (ring: RingId) => ({ run }: Reader): Block[] | null => {
  const open = run ? ringAt(run, ring) : [];
  if (open.length === 0) return null;
  return [say('띠의 신들이 저마다 지키는 마당이다. 하나를 이기면 다음 마당이 열린다.'), ...open.map((id) => crowdOf(id, run, `${REGIONS[id].name}, ${lure(id, run)}`))];
};

/** 호랑이굴에만 있는 사냥터. 닿아 본 곳만 적는다 */
function deep({ run }: Reader): Block[] | null {
  const open = run ? DEEP_DENS.filter((id) => knownRegions(run).includes(id)) : [];
  if (open.length === 0) return null;
  return [say(`${CAVE.name}의 깊은 층에만 있는 사냥터다. 지도에는 없다.`), ...open.map((id) => crowdOf(id, run, REGIONS[id].name))];
}

const leaf = (r: RegionId, under?: string): Chapter['leaves'][number] => ({ id: r, name: REGIONS[r].name, under, fill: (x) => den(r, x) });
export const BEASTS: Chapter = {
  id: 'beast',
  name: '몹',
  home: ({ region }) => region,
  leaves: [...REGION_IDS.map((r) => leaf(r)), ...RING_IDS.map((id) => ({ id, name: RINGS[id].name, fill: ringed(id) })), { id: 'cave', name: CAVE.name, fill: deep }, ...DEN_IDS.map((id) => leaf(id, ringOf(id) ?? landOf(id))), ...DEEP_DENS.map((id) => leaf(id, 'cave'))],
};
