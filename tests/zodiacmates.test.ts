import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { partnerIn, type Orders } from '../src/core/ai/foresee';
import { look } from '../src/core/ai/view';
import { canAct, forecast, has, living, marchOf, poised, resolveRound, unitOf } from '../src/core/battle';
import { heedFlag, spiritFlag } from '../src/core/party';
import { openBattle, raiseFlag, wearCharm } from '../src/core/run';
import type { Bag, Battle, BattleEvent, CharmId, ClassId, Command, DenMob, KingId, MobId, Order, SkillId, SpiritId, StanceId, StatusId, Unit } from '../src/core/types';
import { SPIRITS } from '../src/data/classes';
import { ZODIAC2 } from '../src/data/dens/zodiac2';
import { ITEMS } from '../src/data/items';
import { loopLord } from '../src/data/mobs';
import { SKILLS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { all, at, cast, damage, does, EMPTY, fell, foe, foes, freeze, hero, hit, PARTY, prey, REST, rule, said, stage, sum, used } from './kit';
import { autoAll, outfit, place, squad } from './play';

// 열두 띠의 가운데 네 곳에서 동료가 고르는 일과, 앞일 그리기가 실제와 같은지. 설계 글만 보고 썼다

const HANDS = rule('rpsmonkey', 'hands');
const TILT = rule('dawncock', 'tilt');
const FETCH = rule('balldog', 'fetch');
const ORACLE = rule('lotpig', 'oracle');
const SEEDS = [1, 2, 3, 4, 5, 6];
/** 결말까지 온 일행이 다는 노리개 */
const CHARMS: Record<ClassId, CharmId> = { warrior: 'ironscale', rogue: 'gamtu', mage: 'foxbead', taoist: 'deathcoin' };
const DENS = Object.values(ZODIAC2);
const levelOf = (mob: MobId): number => DENS.find((z) => z.king === mob || mob in z.mobs)!.advise;

interface Opening {
  spirits?: SpiritId[];
  heed?: SpiritId;
  lead?: ClassId;
  bag?: Partial<Bag>;
  slots?: Partial<Record<ClassId, SkillId[]>>;
}
/** 이 사냥터까지 온 일행이 장비와 노리개를 갖추고 맞선다 */
function open(mobs: MobId[], seed: number, { spirits = [], heed, lead = 'warrior', bag, slots = {} }: Opening = {}): Battle {
  const run = outfit(squad(lead, levelOf(mobs[0]!), seed), 6);
  for (const h of run.party) {
    run.charms.push(CHARMS[h.cls]);
    wearCharm(run, h.uid, CHARMS[h.cls]);
  }
  for (const id of spirits) raiseFlag(run, spiritFlag(id));
  if (heed) raiseFlag(run, heedFlag(heed));
  if (bag) Object.assign(run.bag, EMPTY, bag);
  const b = openBattle(run, place(run, mobs), false);
  for (const u of living(b, 'ally')) u.slots = slots[u.cls!] ?? u.slots;
  return b;
}
const team = (b: Battle): Unit[] => living(b, 'ally');
const who = (b: Battle, cls: ClassId): Unit => b.units.find((u) => u.side === 'ally' && u.cls === cls)!;
/** 이 사람들이 정한 것을 두고 나머지가 고른다 */
const follow = (b: Battle, given: Orders): Orders => ({ ...given, ...chooseOrders(b, team(b).filter((u) => !given[u.uid]), given) });
/** 살리는 일에 매이지 않게 우리 편을 다시 채운다 */
const refill = (b: Battle): void => {
  for (const x of team(b)) Object.assign(x, { hp: x.maxHp, mp: x.maxMp });
};
const share = (list: boolean[]): number => list.filter(Boolean).length / list.length;
const skillOf = (cmd: Command): SkillId | null => (cmd.kind === 'skill' ? cmd.skill : null);
/** 곧바로 때리는 명령인지. 별똥별처럼 나중에 떨어지는 것과 합격기는 아니다 */
const strikes = (cmd: Command): boolean => {
  if (cmd.kind === 'attack') return true;
  const s = skillOf(cmd) ? SKILLS[skillOf(cmd)!] : null;
  return s !== null && !('later' in s && s.later) && (s.blow !== undefined || s.follows === true);
};
/** 멀리서 때리는 명령인지 */
const far = (cmd: Command): boolean => strikes(cmd) && cmd.kind === 'skill' && !SKILLS[cmd.skill].follows && SKILLS[cmd.skill].reach === 'any';
const flash = (cmd: Command): boolean => strikes(cmd) && cmd.kind === 'skill' && ['fire', 'bolt'].includes(SKILLS[cmd.skill].blow?.elem ?? '');
/** 매복처럼 자세와 상관없이 누구보다 먼저 나가는 기술인지 */
const quickest = (cmd: Command): boolean => cmd.kind === 'skill' && SKILLS[cmd.skill].swift === true;
/** 이 적에게 닿는 명령인지 */
const onto = (cmd: Command, f: Unit): boolean => ('target' in cmd && cmd.target === f.uid) || (cmd.kind === 'skill' && SKILLS[cmd.skill].target === 'foes');

describe('원숭이 앞에서 동료의 판단', () => {
  /** 이 자세가 이기는 자세. 맹공은 바위, 선공은 가위, 수비는 보다 */
  const BEATS: Partial<Record<StanceId, StanceId>> = { assault: 'first', first: 'guard', guard: 'assault' };
  const judged = (b: Battle): boolean => !has(foe(b), 'broken') && !has(foe(b), 'stun') && foe(b).tell?.text !== HANDS.hint;
  /** 이 명령대로면 누가 판을 따는지. 자세를 고를 수 있던 사람의 절반을 넘겨야 한다 */
  const taken = (b: Battle, o: Orders): 1 | 0 | -1 => {
    const [hand, list] = [foe(b).stance, team(b).filter((u) => poised(u) && canAct(u)).map((u) => o[u.uid]!.stance)];
    const wins = list.filter((s) => BEATS[s] === hand).length;
    const losses = list.filter((s) => BEATS[hand] === s).length;
    return wins * 2 > list.length ? 1 : losses * 2 > list.length ? -1 : 0;
  };
  const losing = (b: Battle): StanceId => BEATS[foe(b).stance]!;
  const winning = (b: Battle): StanceId => (Object.keys(BEATS) as StanceId[]).find((s) => BEATS[s] === foe(b).stance)!;

  it('이어 싸우는 동안 이기는 자세를 절반 넘게 맞춰 잡는다', () => {
    const seen: Partial<Record<StanceId, boolean[]>> = {};
    const won: boolean[] = [];
    for (const seed of SEEDS) {
      const b = open(['rpsmonkey'], seed);
      for (let i = 0; i < 8 && !b.over; i++) {
        const o = autoAll(b);
        if (judged(b)) {
          won.push(taken(b, o) === 1);
          (seen[foe(b).stance] ??= []).push(won.at(-1)!);
        }
        resolveRound(b, o);
        refill(b);
      }
    }
    expect(Object.keys(seen).sort()).toEqual(HANDS.hands.map((h) => h.pose).sort());
    expect(share(won)).toBeGreaterThan(0.5);
    for (const [hand, list] of Object.entries(seen)) expect(share(list), `원숭이가 ${hand}`).toBeGreaterThan(0.5);
  });

  it('살리고 고치면서도 원숭이보다 먼저 세 판을 따 돌아앉힌다', () => {
    const first = SEEDS.map((seed) => {
      const b = open(['rpsmonkey'], seed);
      for (let i = 0; i < 12 && !b.over; i++) {
        const ev = resolveRound(b, autoAll(b));
        if (has(foe(b), 'broken') && foe(b).tell?.text === HANDS.down) return true;
        if (used(ev, foe(b)).includes(HANDS.gloat)) return false;
      }
      return b.over === 'win';
    });
    expect(share(first)).toBeGreaterThan(0.5);
  });

  it('이끄는 사람이 지는 자세를 골라도 나머지 셋이 이겨 판을 딴다', () => {
    const won: boolean[] = [];
    for (const seed of SEEDS) {
      const b = open(['rpsmonkey'], seed);
      for (let i = 0; i < 3; i++) {
        if (judged(b)) won.push(taken(b, follow(b, { me: hit(foe(b), losing(b)) })) === 1);
        resolveRound(b, Object.fromEntries(team(b).map((u) => [u.uid, does({ kind: 'rest' }, winning(b))])));
        refill(b);
      }
    }
    expect(won.length).toBeGreaterThan(SEEDS.length);
    expect(share(won)).toBeGreaterThan(0.5);
  });

  it('돌아앉은 동안에는 지난 손이 무엇이었든 명령이 같다', () => {
    for (const seed of [1, 2, 3]) {
      const b = open(['rpsmonkey'], seed);
      for (let i = 0; !has(foe(b), 'broken'); i++) {
        if (i > 12) throw new Error('돌아앉지 않는다');
        resolveRound(b, Object.fromEntries(team(b).map((u) => [u.uid, does({ kind: 'rest' }, judged(b) ? winning(b) : 'guard')])));
        refill(b);
      }
      expect(foe(b).tell?.text).toBe(HANDS.down);
      const picks = HANDS.hands.map((_, hand) => {
        const twin = structuredClone(b);
        foe(twin).mem.hand = hand;
        return autoAll(twin);
      });
      expect(picks[1], `씨앗 ${seed}`).toEqual(picks[0]);
      expect(picks[2], `씨앗 ${seed}`).toEqual(picks[0]);
    }
  });

  it('덮치겠다고 예고한 턴에는 손을 겨루지 않고 받아 내 아무도 쓰러지지 않는다', () => {
    const [stood, plain]: [boolean[], boolean[]] = [[], []];
    for (const seed of SEEDS) {
      const b = open(['rpsmonkey'], seed);
      for (let i = 0; foe(b).tell?.text !== HANDS.hint; i++) {
        if (i > 12) throw new Error('덮치지 않는다');
        resolveRound(b, Object.fromEntries(team(b).map((u) => [u.uid, does({ kind: 'rest' }, losing(b))])));
        for (const x of b.units.filter((u) => u.side === 'ally')) Object.assign(x, { hp: x.maxHp, mp: x.maxMp });
      }
      for (const u of team(b)) u.evade = 0;
      // 덮치는 힘을 약한 사람이 보통 자세로 받으면 쓰러질 만큼으로 맞춘다
      const twin = structuredClone(b);
      const downs = (x: Battle, o: Orders): boolean => team(x).some((u) => fell(resolveRound(structuredClone(x), o), u));
      plain.push(!downs(twin, Object.fromEntries(team(twin).map((u) => [u.uid, hit(foe(twin), 'assault')]))));
      stood.push(!downs(b, autoAll(b)));
    }
    expect(share(plain)).toBeLessThan(0.5);
    expect(share(stood)).toBeGreaterThan(share(plain));
    expect(share(stood)).toBeGreaterThan(0.5);
  });
});

describe('외다리 닭 앞에서 동료의 판단', () => {
  /** 이 명령이 미는 칸. 가까이서 치면 뒤(-), 멀리서 치면 앞(+)이고 합격기는 밀지 않는다 */
  const shove = ({ stance, cmd }: Order): number => (strikes(cmd) ? (far(cmd) ? 1 : -1) * (stance === 'assault' ? TILT.shoves : 1) : 0);
  const bracing = (b: Battle): number => (foe(b).tell?.text.includes('버틴다') ? Math.sign(foe(b).mem.gauge!) : 0);
  /** 이 명령대로면 턴이 끝났을 때 서 있을 자리. 설계 글대로 따로 셈한다 */
  const landing = (b: Battle, o: Orders): number => {
    let [held, push] = [bracing(b), 0];
    // 굳은 턴에는 가운데로 돌아오지 못한다
    const stuck = Object.values(o).some(({ cmd }) => skillOf(cmd) === 'shock') && !has(foe(b), 'steady');
    for (const { uid } of marchOf(b, o)) {
      const n = o[uid] ? shove(o[uid]) : 0;
      if (n === 0 || (held !== 0 && Math.sign(n) === held)) continue;
      if (held !== 0) held = 0;
      else push += n;
    }
    const x = foe(b).mem.gauge! + Math.max(-TILT.most, Math.min(TILT.most, push));
    return Math.sign(x) * Math.max(0, Math.abs(x) - (stuck ? 0 : TILT.hops));
  };
  /** 모두 쉬어 이 칸으로 돌아와 서게 한다. 크게 기울어 있으면 버틴다 */
  const lean = (b: Battle, to: number): Battle => {
    foe(b).mem.gauge = to + Math.sign(to) * TILT.hops;
    resolveRound(b, Object.fromEntries(team(b).map((u) => [u.uid, does({ kind: 'rest' }, 'guard')])));
    refill(b);
    for (const u of team(b)) u.cooldown = {};
    expect(foe(b).mem.gauge).toBe(to);
    return b;
  };

  it('이어 싸우면 몇 턴 안에 한쪽으로 몰아 넘어뜨린다', () => {
    const turns = SEEDS.map((seed) => {
      const b = open(['dawncock'], seed);
      for (let i = 1; i <= 10; i++) {
        resolveRound(b, autoAll(b));
        if (b.over || (has(foe(b), 'broken') && foe(b).tell?.text === TILT.down)) return i;
        refill(b);
      }
      return 99;
    });
    // 두 칸, 네 칸, 버팀, 넘어뜨리기까지 빨라야 세 턴이다
    expect(share(turns.map((n) => n <= 5)), turns.join()).toBeGreaterThan(0.5);
    expect(Math.max(...turns), turns.join()).toBeLessThanOrEqual(10);
  });

  it.each([-1, 1])('버티는 쪽이 %i일 때 반대 거리에서 먼저 풀고, 두 턴 안에 그쪽으로 넘어뜨린다', (way) => {
    const [freed, felled]: [boolean[], boolean[]] = [[], []];
    const down = (b: Battle): boolean => has(foe(b), 'broken') && foe(b).tell?.text === TILT.down && Math.sign(foe(b).mem.gauge!) === way;
    for (const seed of SEEDS) {
      const b = lean(open(['dawncock'], seed), way * TILT.braces);
      expect(bracing(b), `씨앗 ${seed}`).toBe(way);
      const o = autoAll(b);
      const signs = marchOf(b, o).map(({ uid }) => Math.sign(o[uid] ? shove(o[uid]) : 0)).filter((n) => n !== 0);
      const key = signs.indexOf(-way);
      freed.push(key >= 0 && signs.slice(key + 1).includes(way));
      const at = landing(b, o);
      resolveRound(b, o);
      // 설계 글대로 셈한 자리에 실제로 가 있다
      if (Math.abs(at) < TILT.edge) expect(foe(b).mem.gauge, `씨앗 ${seed}`).toBe(at);
      if (!down(b)) {
        refill(b);
        resolveRound(b, autoAll(b));
      }
      felled.push(down(b));
    }
    expect(share(freed)).toBeGreaterThan(0.5);
    expect(share(felled)).toBeGreaterThan(0.5);
  });

  it('버티지 않을 때는 밀던 쪽으로 이어 밀고 서로 지우지 않는다', () => {
    for (const to of [-3, -2, 2, 3]) {
      const further = SEEDS.map((seed) => {
        const b = lean(open(['dawncock'], seed), to);
        expect(bracing(b)).toBe(0);
        return Math.abs(landing(b, autoAll(b))) >= Math.abs(to);
      });
      expect(share(further), `${to}칸`).toBeGreaterThan(0.5);
    }
  });

  it('사람이 먼저 반대 거리로 버팀을 풀기로 했으면 나머지는 버티던 쪽으로 민다', () => {
    const right = SEEDS.map((seed) => {
      const b = lean(open(['dawncock'], seed, { lead: 'mage', slots: { mage: ['fire', 'thunder', 'hell', 'mana'] } }), -TILT.braces);
      const o = follow(b, { me: cast(unitOf(b, 'me'), 'fire', foe(b), 1, 'first') });
      return landing(b, o) <= -TILT.edge;
    });
    expect(share(right)).toBeGreaterThan(0.5);
  });

  it('곧 쓰러질 사람은 넘어뜨리려고 맹공 자세를 잡지 않는다', () => {
    const b = lean(open(['dawncock'], 2), -TILT.braces);
    const [u, rogue] = [foe(b), who(b, 'rogue')];
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: rogue.uid }, tell: { text: '', tone: 'warn', target: rogue.uid } });
    // 노리개가 숨겨 준 것을 걷어 내야 노려진다
    Object.assign(rogue, { hp: Math.round(rogue.maxHp * 0.25), evade: 0, status: {} });
    const given = Object.fromEntries(team(b).filter((x) => x !== rogue).map((x) => [x.uid, hit(u)]));
    // 보통 자세로만 받아도 쓰러지고 수비로 받으면 버틸 만큼 때린다
    const stands = (stance: StanceId): boolean => !fell(resolveRound(structuredClone(b), { ...given, [rogue.uid]: does({ kind: 'rest' }, stance) }), rogue);
    for (u.atk = 200; stands('normal') && u.atk < 5_000; u.atk += 25);
    expect([stands('normal'), stands('guard')]).toEqual([false, true]);
    expect(follow(b, given)[rogue.uid]!.stance).not.toBe('assault');
  });
});

describe('공 무는 개 앞에서 동료의 판단', () => {
  const waiting = (b: Battle): boolean => !has(foe(b), 'broken') && [FETCH.waits, FETCH.hint].includes(foe(b).tell?.text ?? '');
  const returned = (b: Battle): boolean => !has(foe(b), 'broken') && foe(b).tell?.text === FETCH.back;
  /** 개에게 줄 피해. 규칙이 얹히지 않게 던져 주기를 기다리지도 돌아오지도 않은 개로 잰다 */
  const bareForce = (b: Battle, uid: string, o: Order): number => {
    const twin = structuredClone(b);
    Object.assign(foe(twin).mem, { waits: 0, back: 0 });
    // 모두를 치는 기술은 겨눈 적이 적혀 있지 않다
    const cmd = o.cmd.kind === 'skill' ? { ...o.cmd, target: foe(twin).uid } : o.cmd;
    return forecast(twin, unitOf(twin, uid), { ...o, cmd }) ?? 0;
  };
  /** 개를 직접 치는 명령을 나서는 차례대로 */
  const blows = (b: Battle, o: Orders): { uid: string; order: Order; force: number }[] =>
    marchOf(b, o).flatMap(({ uid }) => (o[uid] && strikes(o[uid].cmd) && uid !== partnerIn(o) ? [{ uid, order: o[uid], force: bareForce(b, uid, o[uid]) }] : []));

  /** 여러 씨앗으로 싸우며 고른 명령을 모두 모은다 */
  const log = (turns = 9): { b: Battle; o: Orders; ev: BattleEvent[] }[] =>
    SEEDS.flatMap((seed) => {
      const b = open(['balldog'], seed);
      const out: { b: Battle; o: Orders; ev: BattleEvent[] }[] = [];
      for (let i = 0; i < turns && !b.over; i++) {
        const o = autoAll(b);
        const was = structuredClone(b);
        out.push({ b: was, o, ev: resolveRound(b, o) });
        refill(b);
      }
      return out;
    });
  const fights = log();

  it('기다리는 턴에는 대개 하나를 던져 주고, 심심해서 모두를 무는 일이 없다', () => {
    const turns = fights.filter(({ b }) => waiting(b));
    expect(turns.length).toBeGreaterThan(SEEDS.length * 2);
    expect(share(turns.map(({ b, o }) => blows(b, o).some((x) => far(x.order.cmd))))).toBeGreaterThan(0.5);
    expect(fights.filter(({ b, ev }) => used(ev, foe(b)).includes(FETCH.bites))).toHaveLength(0);
  });

  it('한 턴에 먼 기술이 둘 넘게 나가면 가장 센 것을 물리지 않고, 마력을 모두 태우는 기술은 결코 물리지 않는다', () => {
    const light: boolean[] = [];
    for (const { b, o } of fights.filter((x) => waiting(x.b))) {
      const throws = blows(b, o).filter((x) => far(x.order.cmd));
      if (throws.length === 0) continue;
      expect(SKILLS[skillOf(throws[0]!.order.cmd)!].blow?.mp ?? 0, '지옥업화를 먼저 던졌다').toBe(0);
      if (throws.length > 1) light.push(throws[0]!.force < Math.max(...throws.map((x) => x.force)));
    }
    expect(light.length).toBeGreaterThan(2);
    expect(share(light)).toBeGreaterThan(0.8);
  });

  it('돌아온 턴에는 가장 센 사람을 선공으로 앞세우는 것보다 못하지 않게 첫 공격을 고른다', () => {
    const good: boolean[] = [];
    const total = (list: { force: number }[]): number => list.reduce((n, x, i) => n + x.force * (i === 0 ? FETCH.soft : 1), 0);
    for (const { b, o } of fights.filter((x) => returned(x.b))) {
      const list = blows(b, o);
      if (list.length < 2) continue;
      const top = list.reduce((a, c) => (c.force > a.force ? c : a));
      const swapped: Orders = { ...o, [top.uid]: { ...top.order, stance: 'first' } };
      good.push(total(list) >= total(blows(b, swapped)) * 0.95);
      // 가장 약한 것으로 배율을 날리지 않는다
      expect(list[0]!.force, `${b.round}턴`).toBeGreaterThan(Math.min(...list.map((x) => x.force)));
    }
    expect(good.length).toBeGreaterThan(SEEDS.length);
    expect(share(good)).toBeGreaterThan(0.8);
  });

  it('사람이 가벼운 것을 먼저 던지기로 했으면 나머지는 그보다 앞서 먼 기술을 던지지 않는다', () => {
    const slots: Opening['slots'] = { mage: ['fire', 'thunder', 'hell', 'mana'] };
    const second = SEEDS.map((seed) => {
      const b = open(['balldog'], seed, { lead: 'mage', slots });
      // 첫 턴에는 날랜 발이 있는 도적이 자세와 상관없이 앞선다
      resolveRound(b, Object.fromEntries(team(b).map((u) => [u.uid, does({ kind: 'rest' }, 'guard')])));
      refill(b);
      expect(waiting(b)).toBe(true);
      const o = follow(b, { me: cast(unitOf(b, 'me'), 'fire', foe(b), 1, 'first') });
      return marchOf(b, o).map((d) => d.uid).filter((uid) => o[uid] && far(o[uid].cmd))[0] === 'me';
    });
    expect(share(second), second.join()).toBeGreaterThan(0.8);
  });
});

describe('점 보는 돼지 앞에서 동료의 판단', () => {
  const drawn = (b: Battle, s: 'blessed' | 'jinxed'): Unit | undefined => team(b).find((u) => has(u, s));
  /** 흉이나 대길이 이 사람에게 온 싸움 */
  const drew = (cls: ClassId, s: 'blessed' | 'jinxed', most = 40): Battle => {
    for (let seed = 1; seed <= most; seed++) {
      const b = open(['lotpig'], seed);
      if (drawn(b, s)?.cls === cls) return b;
    }
    throw new Error(`${cls}에게 ${s}가 오지 않는다`);
  };

  it('여느 때에는 흉인 사람이 대개 쉬어 액땜하고, 배를 불려 눕힌다', () => {
    const rests: boolean[] = [];
    const full = SEEDS.map((seed) => {
      const b = open(['lotpig'], seed);
      let down = false;
      for (let i = 0; i < 8 && !b.over; i++) {
        const [u, o] = [drawn(b, 'jinxed'), autoAll(b)];
        if (u && canAct(u) && u.uid !== partnerIn(o)) rests.push(o[u.uid]!.cmd.kind === 'rest');
        resolveRound(b, o);
        down ||= has(foe(b), 'broken') && foe(b).tell?.text === ORACLE.down;
        refill(b);
      }
      return down;
    });
    expect(rests.length).toBeGreaterThan(SEEDS.length * 2);
    expect(share(rests)).toBeGreaterThan(0.5);
    expect(share(full)).toBeGreaterThan(0.5);
  });

  it('흉인 사람도 저만 움직일 수 있고 한 대면 끝날 때는 쉬지 않고 친다', () => {
    for (const cls of PARTY) {
      const b = drew(cls, 'jinxed');
      for (const u of team(b)) if (u.cls !== cls) u.status.stun = 2;
      Object.assign(foe(b), { hp: 1, evade: 0 });
      const ev = resolveRound(b, autoAll(b));
      expect(b.over, `${cls}: ${said(ev)}`).toBe('win');
    }
  });

  it('흉인 도사는 곧 쓰러질 동료가 있으면 쉬지 않고 살린다', () => {
    const b = drew('taoist', 'jinxed');
    const [pig, rogue] = [foe(b), who(b, 'rogue')];
    Object.assign(pig, { stance: 'normal', plan: { kind: 'attack', target: rogue.uid }, tell: { text: '', tone: 'warn', target: rogue.uid } });
    Object.assign(rogue, { hp: Math.round(rogue.maxHp * 0.1), status: {} });
    // 살려 두면 버틸 만큼만 때린다
    pig.atk = Math.round(pig.atk / loopLord('lotpig', 0).atk);
    b.bag = { ...EMPTY };
    for (const u of team(b)) u.evade = 0;
    // 다른 사람은 막아 줄 수 없게 이미 치기로 했다
    const given = Object.fromEntries(team(b).filter((u) => u.cls !== 'taoist').map((u) => [u.uid, hit(pig)]));
    const cmd = follow(b, given)[who(b, 'taoist').uid]!.cmd;
    expect(cmd.kind).toBe('skill');
    expect(['heal', 'healall', 'vajra']).toContain(skillOf(cmd));
  });

  it('치면 제가 쓰러질 만큼 다친 흉인 사람은 치지 않는다', () => {
    for (const cls of ['warrior', 'rogue', 'mage'] as const) {
      const b = drew(cls, 'jinxed');
      const u = drawn(b, 'jinxed')!;
      u.hp = Math.floor(u.maxHp * STATUSES.jinxed.by * 0.5);
      const others = Object.fromEntries(team(b).filter((x) => x !== u).map((x) => [x.uid, REST]));
      expect(strikes(follow(b, others)[u.uid]!.cmd), cls).toBe(false);
    }
  });

  it('대길인 사람은 대개 치고, 점괘를 지웠을 때보다 덜 치거나 약하게 치지 않는다', () => {
    const n = { blessed: [] as boolean[], plain: [] as boolean[], harder: [] as boolean[] };
    for (let seed = 1; seed <= 12; seed++) {
      const b = open(['lotpig'], seed);
      for (let i = 0; i < 6 && !b.over; i++) {
        const [u, o] = [drawn(b, 'blessed'), autoAll(b)];
        // 고치는 것이 일인 도사와, 짝에게 끌려 나선 사람은 뺀다
        if (u && u.cls !== 'taoist' && canAct(u) && u.uid !== partnerIn(o)) {
          const twin = structuredClone(b);
          delete unitOf(twin, u.uid).status.blessed;
          const [mine, plain] = [o[u.uid]!, autoAll(twin)[u.uid]!];
          const hits = ({ cmd }: Order): boolean => strikes(cmd) || cmd.kind === 'combo';
          n.blessed.push(hits(mine));
          n.plain.push(hits(plain));
          if (hits(mine) && hits(plain)) n.harder.push((forecast(b, u, mine) ?? 0) >= (forecast(b, u, plain) ?? 0) - 1);
        }
        resolveRound(b, o);
        refill(b);
      }
    }
    expect(n.blessed.length).toBeGreaterThan(20);
    expect(share(n.blessed)).toBeGreaterThan(0.5);
    expect(share(n.blessed)).toBeGreaterThanOrEqual(share(n.plain));
    expect(share(n.harder)).toBeGreaterThan(0.8);
  });
});

describe('네 신 앞에서 살리는 일', () => {
  it.each(DENS.map((z) => z.king))('%s 앞에서 곧 쓰러질 사람이 있으면 놀이보다 먼저 살린다', (king) => {
    const [saved, lost]: [boolean[], boolean[]] = [[], []];
    for (const seed of SEEDS) {
      const b = open([king], seed);
      const [u, rogue] = [foe(b), who(b, 'rogue')];
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: rogue.uid }, tell: { text: '', tone: 'warn', target: rogue.uid } });
      for (const x of team(b)) x.evade = 0;
      Object.assign(rogue, { hp: Math.round(rogue.maxHp * 0.1), status: {} });
      const twin = structuredClone(b);
      lost.push(fell(resolveRound(twin, Object.fromEntries(team(twin).map((x) => [x.uid, hit(foe(twin))]))), rogue));
      saved.push(!fell(resolveRound(b, autoAll(b)), rogue));
    }
    expect(share(lost)).toBe(1);
    expect(share(saved)).toBeGreaterThan(0.8);
  });
});

describe('가운데 네 마당의 몹 앞에서 동료의 판단', () => {
  /** 이 무리와 몇 턴 싸우며 고른 명령 */
  const watch = (mobs: DenMob[], turns: number, opening: Opening = {}, seeds = SEEDS): { b: Battle; o: Orders; ev: BattleEvent[]; after: Battle }[] =>
    seeds.flatMap((seed) => {
      const b = open(mobs, seed, opening);
      const out: { b: Battle; o: Orders; ev: BattleEvent[]; after: Battle }[] = [];
      for (let i = 0; i < turns && !b.over; i++) {
        const [was, o] = [structuredClone(b), autoAll(b)];
        const ev = resolveRound(b, o);
        out.push({ b: was, o, ev, after: structuredClone(b) });
        refill(b);
      }
      return out;
    });
  /** 때리는 힘은 거의 없고 나쁜 상태만 거는 기술과, 때리며 거는 기술 */
  const AILS: SkillId[] = ['shock', 'curse'];

  it('점괘통에게는 마비도 쇠약부도 걸지 않는다. 다른 몹에게는 건다', () => {
    const slots: Opening['slots'] = { mage: ['shock', 'thunder', 'hell', 'fire'], taoist: ['curse', 'heal', 'healall', 'vajra'] };
    const cursed = (mob: DenMob): number => watch([mob, 'luckybag'], 4, { slots }).flatMap(({ b, o }) => Object.values(o).filter(({ cmd }) => AILS.includes(skillOf(cmd)!) && onto(cmd, foe(b)))).length;
    expect(cursed('ricesieve')).toBeGreaterThan(0);
    expect(cursed('lotjar')).toBe(0);
  });

  it('점괘통이 혼자 남아도 상태를 걸어 되돌려 받지 않는다', () => {
    const slots: Opening['slots'] = { mage: ['shock', 'frost', 'fire', 'thunder'], taoist: ['curse', 'heal', 'healall', 'vajra'] };
    for (const { b, o } of watch(['lotjar'], 3, { slots })) {
      expect(Object.values(o).map(({ cmd }) => skillOf(cmd)).filter((id) => id && AILS.includes(id)), `${b.round}턴`).toEqual([]);
    }
  });

  it('오골계에게는 불이나 번개로 먼저 비춘 뒤에 친다', () => {
    const lit: boolean[] = [];
    for (const { b, o } of watch(['silkie', 'silkie'], 4, { slots: { mage: ['fire', 'thunder', 'hell', 'mana'] } })) {
      const first = marchOf(b, o).map(({ uid }) => o[uid]!).filter(({ cmd }) => cmd.kind === 'combo' || (strikes(cmd) && !quickest(cmd)));
      if (first.length < 2 || !canAct(who(b, 'mage'))) continue;
      lit.push(flash(first[0]!.cmd));
    }
    expect(lit.length).toBeGreaterThan(SEEDS.length);
    expect(share(lit)).toBeGreaterThan(0.5);
  });

  it('주술사가 선공으로 먼저 비추기만 해도 훨씬 아프게 칠 수 있으면 먼저 비춘다', () => {
    const missed: string[] = [];
    let n = 0;
    const lost = (b: Battle, o: Orders): number => {
      const list = [1, 2, 3, 4, 5].map((k) => {
        const twin = structuredClone(b);
        twin.rng.s = k * 7919;
        resolveRound(twin, structuredClone(o));
        return sum(foes(b).map((f, i) => f.hp - foe(twin, i).hp));
      });
      return sum(list) / list.length;
    };
    for (const { b, o } of watch(['silkie', 'silkie'], 3, { slots: { mage: ['fire', 'thunder', 'hell', 'mana'] } })) {
      const mage = who(b, 'mage');
      if (!canAct(mage) || !flash(o[mage.uid]!.cmd)) continue;
      n++;
      const [mine, early] = [lost(b, o), lost(b, { ...o, [mage.uid]: { ...o[mage.uid]!, stance: 'first' } })];
      if (early > mine * 1.2) missed.push(`${b.round}턴 ${Math.round(mine)}→${Math.round(early)}`);
    }
    expect(n).toBeGreaterThan(SEEDS.length);
    expect(missed.length / n, missed.join(', ')).toBeLessThan(0.2);
  });

  it('꼭두각시 하나와 흉내원숭이 하나면 꼭두각시부터 멈춘다', () => {
    const first = SEEDS.map((seed) => {
      const b = open(['stringdoll', 'mockape'], seed);
      const doll = foe(b);
      for (let i = 0; i < 10 && !b.over; i++) {
        const o = autoAll(b);
        // 굳히는 것도 멈추는 것이다
        if (Object.values(o).some(({ cmd }) => skillOf(cmd) === 'shock' && onto(cmd, doll))) return true;
        resolveRound(b, o);
        refill(b);
        if (doll.hp <= 0) return true;
        if (foes(b).some((f) => f.hp <= 0)) return false;
      }
      return false;
    });
    expect(share(first), first.join()).toBeGreaterThan(0.5);
  });

  it('마비는 줄을 쥔 꼭두각시나 그 줄에 매인 적에게 건다', () => {
    const shocks = watch(['stringdoll', 'jegi', 'mockape'], 5).flatMap(({ b, o }) =>
      Object.values(o).flatMap(({ cmd }) => {
        const to = skillOf(cmd) === 'shock' ? foes(b).find((f) => onto(cmd, f)) : undefined;
        return to && foe(b).hp > 0 ? [to === foe(b) || to.mem.pulled !== undefined] : [];
      }));
    expect(shocks.length).toBeGreaterThan(3);
    expect(share(shocks)).toBeGreaterThan(0.5);
  });

  it('부침개는 불로 두 번 지져, 체력이 많이 남았어도 쓰러뜨린다', () => {
    const slots: Opening['slots'] = { mage: ['fire', 'frost', 'mana', 'shock'] };
    const cooked = SEEDS.map((seed) => {
      const b = open(['pancake', 'pancake'], seed, { slots });
      for (let i = 0; i < 4; i++) {
        const left = new Map(foes(b).map((f) => [f.uid, f.hp]));
        const ev = resolveRound(b, autoAll(b));
        refill(b);
        const done = foes(b).find((f) => fell(ev, f));
        if (done) return left.get(done.uid)! > done.maxHp * 0.4;
      }
      return false;
    });
    expect(share(cooked), cooked.join()).toBeGreaterThan(0.5);
  });

  it('주술사는 부침개에게 얼음보다 불을 먼저 쓴다', () => {
    const slots: Opening['slots'] = { mage: ['fire', 'frost', 'mana', 'shock'] };
    const fires = SEEDS.map((seed) => {
      const b = open(['pancake', 'yellowdog'], seed, { slots });
      const cmds: Command[] = [];
      for (let i = 0; i < 3 && foe(b).hp > 0; i++) {
        const o = autoAll(b);
        cmds.push(o[who(b, 'mage').uid]!.cmd);
        resolveRound(b, o);
        refill(b);
      }
      return cmds.filter((c) => flash(c) && onto(c, foe(b))).length >= 2;
    });
    expect(share(fires), fires.join()).toBeGreaterThan(0.5);
  });

  it('고칠 기술이 없는 큰손 도사는 누렁이보다 먼저 먹을 것을 꺼내 덤비지 못하게 한다', () => {
    const calmed = SEEDS.map((seed) => {
      const b = open(['yellowdog', 'yellowdog'], seed, { spirits: ['bighand'], bag: { meat: 5 }, slots: { taoist: ['curse', 'revive', 'vajra', 'judge'] } });
      const t = who(b, 'taoist');
      Object.assign(t.cooldown, { vajra: 3, judge: 3 });
      for (const u of team(b)) Object.assign(u, { hp: Math.round(u.maxHp * 0.6), evade: 0 });
      for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' } });
      // 가방은 이 도사가 맡았다고 친다
      const given = Object.fromEntries(team(b).filter((u) => u !== t).map((u) => [u.uid, hit(foe(b))]));
      const o = { ...given, ...chooseOrders(b, [t], given, t) };
      const ev = resolveRound(b, o);
      return o[t.uid]!.cmd.kind === 'item' && foes(b).every((f) => prey(ev, f).length === 0);
    });
    expect(share(calmed), calmed.join()).toBeGreaterThan(0.5);
  });
});

describe('자동 전투의 가방', () => {
  const eaters = (opening: Opening, mobs: DenMob[] = ['luckybag', 'luckybag']): (ClassId | undefined)[] =>
    SEEDS.flatMap((seed) => {
      // 고치는 기술이 없어야 먹을 것을 찾는다
      const b = open(mobs, seed, { bag: { meat: 9, wine: 9 }, slots: { taoist: ['curse', 'revive', 'vajra', 'judge'] }, ...opening });
      const out: (ClassId | undefined)[] = [];
      for (let i = 0; i < 4 && !b.over; i++) {
        for (const u of team(b)) Object.assign(u, { hp: Math.round(u.maxHp * 0.3), mp: Math.round(u.maxMp * 0.1) });
        const o = autoAll(b);
        for (const [uid, { cmd }] of Object.entries(o)) if (cmd.kind === 'item') out.push(unitOf(b, uid).cls);
        resolveRound(b, o);
      }
      return out;
    });

  it('큰손이 듣는 도사가 있으면 그 도사만 가방을 연다', () => {
    for (const lead of ['warrior', 'mage'] as const) {
      const list = eaters({ spirits: ['bighand'], lead });
      expect(list.length, lead).toBeGreaterThan(0);
      expect(new Set(list), lead).toEqual(new Set(['taoist']));
    }
  });

  it('큰손이 없거나 다른 기운을 듣고 있으면 맨 앞사람이 연다', () => {
    for (const opening of [{}, { spirits: ['fleece', 'bighand'] }, { spirits: ['bighand', 'fleece'], heed: 'fleece' }] as Opening[]) {
      const list = eaters(opening);
      expect(list.length, JSON.stringify(opening)).toBeGreaterThan(0);
      expect(new Set(list), JSON.stringify(opening)).toEqual(new Set(['warrior']));
    }
  });

  it('두 기운 가운데 큰손을 고르면 도사가 연다', () => {
    const list = eaters({ spirits: ['fleece', 'bighand'], heed: 'bighand' });
    expect(new Set(list)).toEqual(new Set(['taoist']));
  });

  it('도사가 쓰러져 있거나 굳어 있으면 맨 앞사람이 대신 연다', () => {
    for (const state of ['down', 'stun'] as const) {
      const list = SEEDS.flatMap((seed) => {
        const b = open(['luckybag', 'luckybag'], seed, { spirits: ['bighand'], bag: { meat: 9, wine: 9 } });
        for (const u of team(b)) Object.assign(u, { hp: Math.round(u.maxHp * 0.3), mp: Math.round(u.maxMp * 0.1) });
        const t = who(b, 'taoist');
        if (state === 'down') t.hp = 0;
        else t.status.stun = 2;
        return Object.entries(autoAll(b)).filter(([, { cmd }]) => cmd.kind === 'item').map(([uid]) => uid);
      });
      expect(list.length, state).toBeGreaterThan(0);
      expect(new Set(list), state).toEqual(new Set(['me']));
    }
  });

  it('직접 고르는 싸움에서는 큰손 도사도 물건을 쓰지 않는다', () => {
    for (const seed of SEEDS) {
      const b = open(['luckybag', 'luckybag'], seed, { spirits: ['bighand'], bag: { meat: 9, wine: 9 } });
      for (const u of team(b)) Object.assign(u, { hp: Math.round(u.maxHp * 0.4), mp: Math.round(u.maxMp * 0.2) });
      const o = follow(b, { me: hit(foe(b)) });
      expect(Object.values(o).filter(({ cmd }) => cmd.kind === 'item')).toEqual([]);
    }
  });
});

describe('앞일 그리기가 가운데 네 마당의 규칙과 맞는지', () => {
  interface Trace {
    hp: number;
    mp: number;
    status: StatusId[];
  }
  type Make = (b: Battle) => Partial<Record<ClassId, Order>>;
  const HP = 50_000;
  /** 최대 체력만큼 베는 기술에도 쓰러지지 않는 적의 체력 */
  const FOE = 400_000;
  /** 넷이 치명타도 회피도 없이 선다. last는 맨 나중에 움직이며, 앞의 셋이 한 일을 되짚는다 */
  const scene = (mobs: (DenMob | KingId)[], { seed = 7, spirits = [] as SpiritId[], boss = false, last = 'taoist' as ClassId } = {}): Battle => {
    const b = stage({ heroes: PARTY, mobs, level: levelOf(mobs[0]!), seed, boss: boss ? (mobs[0] as KingId) : undefined, more: { bag: { ...EMPTY, meat: 3, wine: 3 }, flags: spirits.map(spiritFlag) } });
    for (const f of foes(b)) Object.assign(f, { hp: FOE, maxHp: FOE, evade: 0, crit: 0 });
    level(b, last);
    return b;
  };
  /** 앞의 세 사람은 늘 정해진 차례로 나선다 */
  const level = (b: Battle, last: ClassId): void => {
    PARTY.filter((c) => c !== last).forEach((c, i) => (hero(b, c).spd = 900 - i * 200));
    // 수비 자세로 늦게 나서는 사람보다도 늦다
    hero(b, last).spd = -9_999;
    for (const u of living(b, 'ally')) Object.assign(u, { hp: HP / 2, maxHp: HP, crit: 0, evade: 0 });
  };
  /** 화면에 뜨지 않는 상태는 사건으로도 알리지 않는다 */
  const shown = (s: StatusId): boolean => STATUSES[s].icon !== null;
  const traced = (u: Unit): Trace => ({ hp: u.hp, mp: u.mp, status: (Object.keys(u.status) as StatusId[]).filter(shown).sort() });
  const played = (was: Battle, ev: BattleEvent[], last: ClassId): Record<string, Trace> => {
    const out: Record<string, Trace> = Object.fromEntries(was.units.map((u) => [u.uid, traced(u)]));
    for (const e of ev) {
      if (e.t === 'act' && e.uid === last) break;
      if (e.t === 'damage' || e.t === 'heal') out[e.uid]!.hp = e.hp;
      if (e.t === 'down') out[e.uid]!.hp = 0;
      if (e.t === 'mp') out[e.uid]!.mp = e.mp;
      if (e.t === 'status') out[e.uid]!.status = [...out[e.uid]!.status.filter((s) => s !== e.status), ...(e.on && shown(e.status) ? [e.status] : [])].sort();
    }
    return out;
  };
  /** 그린 것과 치른 것을 견준다. 피해는 운에 따라 7%까지 달라진다. 적은 가만히 서 있다 */
  const alike = (b: Battle, make: Make, { last = 'taoist' as ClassId, name = '', still = true, skip = (_: Unit): boolean => false } = {}): BattleEvent[] => {
    if (still) freeze(b);
    const given = Object.fromEntries(PARTY.filter((c) => c !== last).map((c) => [c, REST])) as Orders;
    Object.assign(given, make(b));
    const was = structuredClone(b);
    const drawn = look(b, hero(b, last), given, REST).b;
    const ev = resolveRound(b, { ...given, [last]: REST });
    const real = played(was, ev, last);
    for (const u of was.units) {
      const [guess, done] = [traced(unitOf(drawn, u.uid)), real[u.uid]!];
      const [g, n] = [guess.hp - u.hp, done.hp - u.hp];
      if (!skip(u)) expect(Math.abs(g - n), `${name} ${u.name}의 체력이 ${Math.round(g)} 달라진다고 보았는데 ${n} 달라졌다`).toBeLessThanOrEqual(4 + 0.08 * Math.max(Math.abs(g), Math.abs(n)));
      expect(guess.status, `${name} ${u.name}의 상태`).toEqual(done.status);
    }
    return ev;
  };
  const volley: Record<string, Make> = {
    '가까이서 치고 벼락': (b) => ({ warrior: hit(foe(b)), rogue: hit(foe(b), 'assault'), mage: cast(hero(b, 'mage'), 'thunder') }),
    '먼 기술만': (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake', undefined, 1, 'assault'), rogue: cast(hero(b, 'rogue'), 'backstab', foe(b), 1, 'first'), mage: cast(hero(b, 'mage'), 'fire', foe(b)) }),
    '이어 치고 연달아': (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)), rogue: cast(hero(b, 'rogue'), 'venom', foe(b)), mage: cast(hero(b, 'mage'), 'ember', foe(b)) }),
    '수비로 치고 얼리기': (b) => ({ warrior: hit(foe(b), 'guard'), rogue: hit(foe(b), 'first'), mage: cast(hero(b, 'mage'), 'frost', foe(b), 1, 'assault') }),
    '합격기 뒤에 벼락': (b) => {
      b.momentum = 100;
      return { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), rogue: REST, mage: cast(hero(b, 'mage'), 'thunder') };
    },
    '굳히고 치기': (b) => ({ mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, 'first'), rogue: hit(foe(b)), warrior: cast(hero(b, 'warrior'), 'skysplit', foe(b)) }),
  };
  /** 흉인 사람이 치고 저도 다치는 것은 아래에서 따로 본다 */
  const hexed = (u: Unit): boolean => has(u, 'jinxed');
  const MOBS4 = DENS.flatMap((z) => Object.keys(z.mobs)) as DenMob[];

  it.each(MOBS4)('%s: 셋이 차례로 움직인 뒤가 실제와 같다', (mob) => {
    for (const [name, make] of Object.entries(volley)) {
      for (const seed of [1, 7]) {
        const b = scene([mob, mob], { seed });
        const ev = alike(b, make, { name });
        expect(damage(ev, foe(b)).length + Number(fell(ev, foe(b)))).toBeGreaterThan(0);
      }
    }
  });

  // 복조리가 거르는 몫은 아래에서 따로 본다
  it.each(MOBS4.filter((m) => m !== 'ricesieve'))('%s: 도사가 고치고 저주를 건 뒤가 실제와 같다', (mob) => {
    const make: Make = (b) => ({ taoist: cast(hero(b, 'taoist'), 'curse', foe(b), 1, 'first'), rogue: hit(foe(b)), mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    alike(scene([mob, mob], { last: 'warrior' }), make, { last: 'warrior' });
    const mend: Make = (b) => {
      foe(b, 1).hp = FOE / 2;
      return { taoist: cast(hero(b, 'taoist'), 'healall'), rogue: hit(foe(b)), mage: hit(foe(b)) };
    };
    alike(scene([mob, mob], { last: 'warrior' }), mend, { last: 'warrior' });
  });

  it('복조리가 거른 몫만큼 다친 적이 낫는 것까지 그린다', () => {
    const b = scene(['ricesieve', 'luckybag'], { last: 'warrior' });
    foe(b, 1).hp = FOE / 4;
    const ev = alike(b, (x) => ({ taoist: cast(hero(x, 'taoist'), 'heal', hero(x, 'mage')) }), { last: 'warrior' });
    const mended = sum(all(ev, 'heal').filter((e) => e.uid === 'mage').map((e) => e.amount));
    expect(sum(all(ev, 'heal').filter((e) => e.uid === foe(b, 1).uid).map((e) => e.amount)) / mended).toBeCloseTo(TRAITS.sieve.by, 1);
  });

  it('두 번 지져 쓰러진 부침개가 모두를 먹이는 것까지 그린다', () => {
    const b = scene(['pancake', 'yellowdog'], { last: 'warrior' });
    // 한쪽을 먼저 익혀 둔다
    freeze(b);
    resolveRound(b, { warrior: REST, rogue: REST, taoist: REST, mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    level(b, 'warrior');
    const ev = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }), { last: 'warrior' });
    expect(fell(ev, foe(b))).toBe(true);
    expect(at(ev, { t: 'heal' })).toBeGreaterThan(-1);
  });

  // ───────── 네 신 ─────────

  it.each(DENS.map((z) => z.king))('%s: 첫 턴에 셋이 움직인 뒤가 실제와 같다', (king) => {
    for (const [name, make] of Object.entries(volley)) {
      for (const seed of [1, 4, 7]) alike(scene([king], { seed, boss: true }), make, { name, skip: hexed });
    }
  });

  it.each(DENS.map((z) => z.king))('%s: 몇 턴을 싸운 뒤에도 그린 것이 실제와 같다', (king) => {
    const list = Object.entries(volley);
    for (const seed of [2, 5]) {
      const b = scene([king], { seed, boss: true });
      foe(b).atk = 1;
      for (let i = 0; i < 8; i++) {
        const [name, make] = list[(i + seed) % list.length]!;
        // 원숭이의 자세는 곧 손이라 그대로 두고 일만 멈춘다
        foe(b).plan = { kind: 'idle' };
        alike(b, make, { name: `${i + 1}턴 ${name}`, still: false, skip: hexed });
        for (const u of living(b, 'ally')) Object.assign(u, { hp: HP / 2, mp: u.maxMp, cooldown: {} });
        foe(b).hp = FOE;
      }
    }
  });

  it('개가 받아 문 기술은 다치게도 얼리지도 못하고, 그 뒤의 것은 온전히 듣는 것까지 그린다', () => {
    const b = scene(['balldog'], { boss: true });
    const ev = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'frost', foe(x), 1, 'first'), rogue: cast(hero(x, 'rogue'), 'backstab', foe(x)) }));
    expect(all(ev, 'damage').filter((e) => e.uid === foe(b).uid)).toHaveLength(1);
    expect(all(ev, 'status').filter((e) => e.uid === foe(b).uid && e.status === 'frost')).toHaveLength(0);
  });

  it('물고 돌아온 개를 먼저 친 한 사람만 더 아프게 치는 것까지 그린다', () => {
    const b = scene(['balldog'], { boss: true });
    foe(b).atk = 1;
    freeze(b);
    resolveRound(b, { warrior: REST, rogue: REST, taoist: REST, mage: cast(hero(b, 'mage'), 'fire', foe(b), 1, 'first') });
    expect(foe(b).tell?.text).toBe(FETCH.back);
    level(b, 'taoist');
    const ev = alike(b, (x) => ({ warrior: hit(foe(x)), rogue: hit(foe(x)), mage: REST }));
    expect(damage(ev, foe(b))).toHaveLength(2);
  });

  it('흉인 사람이 치면 저도 다치고, 쉬면 다치지 않는 것까지 그린다', () => {
    for (const cls of ['warrior', 'rogue', 'mage'] as const) {
      const b = Array.from({ length: 40 }, (_, i) => scene(['lotpig'], { seed: i + 1, boss: true })).find((x) => has(hero(x, cls), 'jinxed'))!;
      const twin = structuredClone(b);
      const ev = alike(b, (x) => ({ [cls]: hit(foe(x)) }), { name: cls });
      expect(sum(damage(ev, hero(b, cls))), cls).toBe(Math.round(HP * STATUSES.jinxed.by));
      expect(damage(alike(twin, () => ({}), { name: cls }), hero(twin, cls))).toEqual([]);
    }
  });

  // ───────── 기운 ─────────

  it('바로 앞 동료의 속성이 실린 도적의 기본 공격이 실제와 같다', () => {
    for (const spirits of [[], ['mimicry']] as SpiritId[][]) {
      // 오골계는 번쩍이기 전에는 덜 다쳐 섞이므로 불에 약한 베개로 본다
      const b = scene(['pillowling'], { spirits });
      [hero(b, 'mage').spd, hero(b, 'rogue').spd] = [900, 500];
      hero(b, 'warrior').spd = 100;
      alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)), rogue: hit(foe(x)), warrior: hit(foe(x)) }), { name: spirits.join() });
    }
  });

  it('새벽에 쓴 기술의 세기와 마력이 실제와 같다', () => {
    const b = scene(['luckybag'], { spirits: ['daybreak'] });
    for (let i = 1; i <= SPIRITS.daybreak.turns * 2; i++) {
      const was = hero(b, 'mage').mp;
      const [plan, o] = [structuredClone(b), { warrior: REST, rogue: REST, mage: cast(hero(b, 'mage'), 'thunder') }];
      const drawn = look(plan, hero(plan, 'taoist'), { ...o, mage: cast(hero(plan, 'mage'), 'thunder') }, REST).b;
      const paid = was - hero(drawn, 'mage').mp;
      const ev = alike(b, () => o, { name: `${i}턴` });
      const spent = all(ev, 'mp').find((e) => e.uid === 'mage' && e.gain <= 0);
      if (spent) expect(paid, `${i}턴`).toBe(was - spent.mp);
      for (const u of living(b, 'ally')) Object.assign(u, { mp: u.maxMp, cooldown: {} });
      foe(b).hp = FOE;
    }
  });

  it('큰손 도사가 꺼낸 떡이 모두에게 돌아가는 것이 실제와 같다', () => {
    for (const spirits of [[], ['bighand']] as SpiritId[][]) {
      const b = scene(['luckybag'], { spirits, last: 'warrior' });
      const ev = alike(b, () => ({ taoist: does({ kind: 'item', item: 'meat', target: 'mage' }) }), { last: 'warrior', name: spirits.join() });
      const got = all(ev, 'heal').filter((e) => e.uid === 'mage')[0]!.amount;
      expect(got / HP).toBeCloseTo(ITEMS.meat.hp! * (spirits.length ? SPIRITS.bighand.by : 1), 2);
    }
  });
});
