import { habitsOf } from '../../core/battle';
import { CHARM_OF, knownRegions, met } from '../../core/run';
import type { CharmId, MobId, MobSkillId, RegionId, StanceId } from '../../core/types';
import { BESTIARY } from '../../data/bestiary';
import { REGIONS, REGION_IDS, dwellers } from '../../data/floors';
import { CHARMS } from '../../data/gear';
import { ITEMS, ITEM_IDS } from '../../data/items';
import { BOSS_SIDE, LOOP_LEVELS, MOBS, isBoss } from '../../data/mobs';
import { MOB_SKILLS, STANCES } from '../../data/skills';
import { statusOf } from '../../data/status';
import type { Note } from '../skillText';
import { head, percent, say, type Block, type Chapter, type Entry, type Reader } from './block';

// 설명서의 여섯째 갈래: 사냥터마다 사는 몹과 주인. 만나 본 것만 풀어 쓴다

/** 이 사냥터에 사는 것 모두. 주인과 그 곁에 있는 것이 끝에 온다 */
export const folkOf = (r: RegionId): MobId[] => [...dwellers(r), REGIONS[r].boss, ...(BOSS_SIDE[REGIONS[r].boss] ?? [])];

/** 적의 기술 하나를 짧게 */
function trick(id: MobSkillId, slow = false): string {
  const s = MOB_SKILLS[id];
  const traits = [
    slow && '한 턴 기를 모은다',
    s.reach === 'any' && '뒷줄까지', s.reach === 'front' && '앞줄 모두', s.reach === 'all' && '모두', s.reach === 'mates' && '무리 모두',
    s.heal && `체력 ${percent(s.heal)} 회복`, s.drain && '체력을 빼앗는다', s.pulls && '앞줄로 끌어낸다', s.gives && statusOf(s.gives.status).name,
  ].filter((x) => typeof x === 'string');
  return traits.length > 0 ? `${s.name}(${traits.join(', ')})` : s.name;
}

/** 자주 잡는 자세. 가장 잦은 것의 셋에 하나는 되는 것만 적는다 */
function habits(id: MobId): string | null {
  const m = MOBS[id];
  if (m.faceless) return '얼굴이 없어 자세를 알 수 없다';
  if (m.still) return null;
  const odds = Object.entries(habitsOf(id)) as [StanceId, number][];
  const most = Math.max(...odds.map(([, n]) => n));
  return `자주 잡는 자세: ${odds.filter(([, n]) => n * 3 >= most).sort((a, b) => b[1] - a[1]).map(([s]) => STANCES[s].name).join(', ')}`;
}

/** owned는 이미 지닌 노리개. 주인은 다시 주지 않는다 */
function drops(id: MobId, owned: readonly CharmId[]): string | null {
  const m = MOBS[id];
  if (isBoss(id)) return `물러나며 주는 것: ${[...(owned.includes(CHARM_OF[id]) ? [] : [CHARMS[CHARM_OF[id]].name]), ITEMS.ginseng.name, '장비'].join(', ')}`;
  const odds: [string, number | undefined][] = [['도토리', m.drop?.acorn], ...ITEM_IDS.map((x): [string, number | undefined] => [ITEMS[x].name, m.drop?.[x]]), ['장비', m.gear]];
  const list = odds.flatMap(([name, p]) => (p ? [`${name} ${percent(p)}`] : []));
  return list.length > 0 ? `떨어뜨리는 것: ${list.join(', ')}` : null;
}

function tricks(id: MobId): string | null {
  const { windup, skills } = MOBS[id];
  const list = [...(windup ? [trick(windup.skill, true)] : []), ...(Object.keys(skills) as MobSkillId[]).map((s) => trick(s))];
  return list.length > 0 ? `기술: ${list.join(', ')}` : null;
}

/** 몹 하나를 풀어 쓴 항목. 싸우는 중(fighting)이면 싸우는 데 쓸 것만 적는다 */
export function beastEntry(id: MobId, level: number, { fighting = false, owned = [] }: { fighting?: boolean; owned?: readonly CharmId[] }): Entry {
  const m = MOBS[id];
  const [looks, tip] = BESTIARY[id]!;
  const facts = [habits(id), tricks(id), fighting ? null : drops(id, owned)].filter((x) => x !== null);
  return {
    pic: { mob: id, known: true },
    name: m.name,
    tag: `${level}레벨, ${m.row === 0 ? '앞줄' : '뒷줄'}`,
    notes: [...(fighting ? [] : [{ text: looks }]), { text: tip, tone: 'tip' }, ...facts.map((text): Note => ({ text, tone: 'cost' }))],
  };
}

function den(r: RegionId, { run }: Reader): Block[] | null {
  if (r !== REGION_IDS[0] && !(run && knownRegions(run).includes(r))) return null;
  const all = folkOf(r);
  const seen = all.filter((id) => run && met(run, id));
  const plain = dwellers(r);
  const list = (ids: MobId[]): Block => ({ kind: 'list', of: ids.map((id) => (run && seen.includes(id) ? beastEntry(id, MOBS[id].level + run.loop * LOOP_LEVELS, { owned: run.charms }) : { pic: { mob: id, known: false }, name: '아직 만나지 못한 것', notes: [] })) });
  return [
    say(seen.length === 0 ? '아직 하나도 만나지 못했다. 만나 본 것만 풀어 적는다.' : seen.length < all.length ? `${all.length}가지 가운데 ${seen.length}가지를 만났다. 만나 본 것만 풀어 적는다.` : `${REGIONS[r].name}에 사는 것을 모두 만났다.`),
    list(plain),
    head('사냥터의 주인'),
    list(all.filter((id) => !plain.includes(id))),
  ];
}

export const BEASTS: Chapter = { id: 'beast', name: '몹', home: ({ region }) => region, leaves: REGION_IDS.map((r) => ({ id: r, name: REGIONS[r].name, fill: (x) => den(r, x) })) };
