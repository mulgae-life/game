import { BESTIARY } from '../data/bestiary';
import { ALL_FLOORS, REGIONS } from '../data/floors';
import { charmOf } from '../data/gear';
import { BOSS_IDS, KING_IDS, MOBS, escortOf } from '../data/mobs';
import { SKILLS } from '../data/skills';
import { DUMMIES, YARD_FLOOR } from '../data/yard';
import { BUDDY, FULL, startBattle } from './battle';
import { statsOf } from './party';
import { makeRng } from './rng';
import { companion, count, leader, loopIn, type Run } from './run';
import type { Battle, BattleEvent, BattleResult, BossId, ClassId, FloorId, LinkId, MobId, MobSkillId } from './types';

// 서당의 연습장. 판에는 손대지 않고 싸워 보고, 저마다 한 일을 센다

/** 연습장에서 겨루는 상대 */
export interface Rival {
  id: string;
  name: string;
  desc: string;
  mobs: MobId[];
  rows?: (0 | 1)[];
  tough: number;
  lordly?: boolean;
  floor: FloorId;
  boss: BossId | null;
}

/** 마지막 주인은 와 준 사람들과 함께 싸우는 이야기라 부르지 않는다 */
const LORDS = BOSS_IDS.filter((id) => id !== 'bulgasari');
const lairOf = (id: BossId): FloorId => ALL_FLOORS.find((f) => f.last && REGIONS[f.region].boss === id)!.id;

/** 한 번이라도 이긴 주인과 왕 */
const humbled = (run: Run): BossId[] => [...LORDS.filter((id) => run.loop > 0 || run.beaten.includes(id)), ...KING_IDS.filter((id) => count(run, `kill:${id}`) > 0)];

/** 허수아비와, 이긴 적이 있는 상대 */
export const rivalsOf = (run: Run): Rival[] => [
  ...DUMMIES.map((d) => ({ id: d.id, name: d.name, desc: d.desc, mobs: d.rows.map(() => d.mob), rows: d.rows, tough: d.tough, lordly: d.lordly, floor: YARD_FLOOR, boss: null })),
  ...humbled(run).map((id) => ({ id, name: MOBS[id].name, desc: BESTIARY[id]![1], mobs: [id, ...escortOf(id)], tough: 1, floor: lairOf(id), boss: id })),
];

/** 모두 기운이 가득한 채, 기세까지 채우고 시작한다. 적은 주인공의 레벨에 맞춰 세진다 */
export const openYard = (run: Run, r: Rival, seed: number): Battle =>
  startBattle({
    rng: makeRng(seed), floor: r.floor, mobs: r.mobs, rows: r.rows, boss: r.boss, bag: { ...run.bag }, loop: loopIn(run, ALL_FLOORS.find((f) => f.id === r.floor)!.region), difficulty: run.difficulty, momentum: FULL, flags: run.flags,
    heroes: run.party.map((h) => ({ ...h, hp: statsOf(h).maxHp, mp: statsOf(h).maxMp })),
    buddy: companion(run), yard: { level: leader(run).level, tough: r.tough, lordly: r.lordly },
  });

/** 한 사람이 한 일 */
export interface Deed {
  dealt: number;
  taken: number;
  mended: number;
}

/** 연습 한 판의 결과 */
export interface Drill {
  result: BattleResult;
  rounds: number;
  people: Record<string, Deed>;
  /** 연계마다 터뜨린 턴 수 */
  links: Partial<Record<LinkId, number>>;
}

/** 턴마다 다치는 상태가 누구의 몫인지. 그 상태를 거는 기술을 가진 직업이다 */
const STINGER: Partial<Record<string, ClassId>> = Object.fromEntries(Object.values(SKILLS).flatMap((s) => [s.sting, s.coat].flatMap((g) => (g ? [[g.status, s.cls]] : []))));

/** 우리가 함께 일으켜 왕까지 다치는 기술 */
const TOPPLING: ReadonlySet<MobSkillId> = new Set(KING_IDS.flatMap((id) => {
  const { rule } = MOBS[id];
  return rule?.kind === 'avalanche' ? [rule.slide] : rule?.kind === 'stars' ? [rule.rain] : [];
}));

/** 턴의 사건을 읽어 저마다 한 일을 센다 */
export class Ledger {
  private readonly people: Record<string, Deed> = {};
  private readonly links: Drill['links'] = {};
  private readonly hp = new Map<string, number>();
  /** 지금 움직이는 사람. 합격기면 둘이다 */
  private by: string[] = [];
  /** 방금 맞은 우리 편. 노리개로 되돌려 준 피해는 이 사람의 몫이다 */
  private struck: string | null = null;
  /** 방금 부적에서 튄 벼락을 맞은 적과, 그 앞에 움직이던 사람 */
  private bolt: { foe: string; by: string[] } | null = null;
  /** 길동무가 나와 있는 동안인지 */
  private helping = false;
  /** 걸려 있는 독과 불마다 우리가 걸었는지. 길동무가 건 것은 누구의 몫도 아니다 */
  private readonly ours = new Map<string, boolean>();

  constructor(private readonly b: Battle) {
    for (const u of b.units) this.enter(u.uid, u.side, u.hp);
  }

  private enter(uid: string, side: 'ally' | 'enemy', hp: number): void {
    this.hp.set(uid, hp);
    if (side === 'ally') this.people[uid] = { dealt: 0, taken: 0, mended: 0 };
  }

  private credit(uids: string[], key: 'dealt' | 'mended', amount: number): void {
    const mine = uids.flatMap((id) => this.people[id] ?? []);
    for (const p of mine) p[key] += amount / mine.length;
  }

  read(events: BattleEvent[]): void {
    const { b, hp, people } = this;
    const fired = new Set<LinkId>();
    for (const e of events) {
      switch (e.t) {
        case 'act':
        case 'melee':
        case 'skill':
        case 'mobskill':
        case 'item':
          this.by = e.t === 'mobskill' && TOPPLING.has(e.skill) ? Object.keys(people) : [e.uid];
          this.bolt = null;
          break;
        case 'smite':
          this.bolt = { foe: e.uid, by: this.bolt?.by ?? this.by };
          this.by = [e.by];
          break;
        case 'combo':
          this.by = [...e.uids];
          break;
        case 'quirk':
          // 뒤늦게 들어가는 피해는 그 노리개를 단 사람의 몫이다
          if (e.trait === 'late') this.by = b.units.filter((u) => charmOf(u)?.lags).map((u) => u.uid);
          break;
        case 'link':
          fired.add(e.link);
          break;
        case 'join':
          this.enter(e.unit.uid, e.unit.side, e.unit.hp);
          break;
        case 'buddy':
          // 길동무가 친 것은 누구의 몫도 아니다
          this.struck = null;
          this.helping = true;
          break;
        case 'leave':
          if (e.uid === BUDDY) this.helping = false;
          break;
        case 'status': {
          if (e.status !== 'burn' && e.status !== 'poison') break;
          const key = `${e.uid}:${e.status}`;
          if (e.on) this.ours.set(key, !this.helping || this.ours.get(key) === true);
          else this.ours.delete(key);
          break;
        }
        case 'become':
          hp.set(e.uid, e.unit.hp);
          break;
        case 'damage': {
          const lost = Math.max(0, (hp.get(e.uid) ?? 0) - e.hp);
          hp.set(e.uid, e.hp);
          const me = people[e.uid];
          if (e.kind === 'cost') break;
          // 벼락에 이어 우리가 또 맞거나 그 적이 벼락 아닌 것에 다치면, 벼락이 떨어지기 전의 일이 이어지는 것이다
          if (this.bolt && (me || (e.uid === this.bolt.foe && e.kind === 'hit'))) {
            this.by = this.bolt.by;
            this.bolt = null;
          }
          if (me) {
            me.taken += lost;
            this.struck = e.uid;
          } else if (e.kind === 'burn' || e.kind === 'poison') {
            if (this.ours.get(`${e.uid}:${e.kind}`) !== false) this.credit(b.units.filter((u) => u.cls === STINGER[e.kind]).map((u) => u.uid), 'dealt', lost);
          } else this.credit(this.by.some((id) => people[id]) || !this.struck ? this.by : [this.struck], 'dealt', lost);
          break;
        }
        case 'heal':
          hp.set(e.uid, e.hp);
          if (people[e.uid]) this.credit(e.by ? [e.by] : e.from ? [e.uid] : this.by, 'mended', e.amount);
          break;
        case 'revive':
        case 'maxhp':
        case 'level':
          hp.set(e.uid, e.hp);
          break;
        default:
      }
    }
    for (const id of fired) this.links[id] = (this.links[id] ?? 0) + 1;
  }

  get drill(): Drill {
    const people = Object.fromEntries(Object.entries(this.people).map(([id, p]) => [id, { dealt: Math.round(p.dealt), taken: Math.round(p.taken), mended: Math.round(p.mended) }]));
    return { result: this.b.over ?? 'flee', rounds: this.b.round, people, links: { ...this.links } };
  }
}
