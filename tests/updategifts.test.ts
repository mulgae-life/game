import { describe, expect, it } from 'vitest';
import { blockedBy, forecast, hitters, inkCost, living, mpCost } from '../src/core/battle';
import type { Battle, BattleEvent, CharmId, ClassId, DenMob, KingId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { ARTS } from '../src/data/classes';
import { CHARMS } from '../src/data/gear';
import { SKILL_IDS, SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, at, blow, cast, court, damage, does, fell, foe, foes, freeze, hardy, hero, hit, near, pit, REST, rule, said, still, sum, turn, used } from './kit';

// 하늘문 둘레의 노리개

describe('늦은 엄니와 태엽', () => {
  const wearing = (charm: CharmId | null, heroes: ClassId[] = ['warrior'], mobs: DenMob[] = ['clawdino'], who = heroes[0]!): Battle => {
    const b = hardy(pit(heroes, mobs));
    hero(b, who).charm = charm;
    return b;
  };
  const lags = CHARMS.lagtusk.lags!;
  const { by, ebbs } = CHARMS.mainspring.winds!;

  it('늦은 엄니: 준 피해의 한 몫이 다음 턴이 끝날 때 한 번만 더 들어간다', () => {
    const b = wearing('lagtusk');
    const u = foe(b);
    const first = still(b, { warrior: hit(u) });
    expect(damage(first, u)).toHaveLength(1);
    // 들어갈 때 무너져 있어도 더 아프지 않다
    u.status.broken = 2;
    const rest = [still(b), still(b), still(b)].map((ev) => damage(ev, u));
    expect(rest).toEqual([[Math.round(damage(first, u)[0]! * lags)], [], []]);
  });

  it('늦은 엄니: 이어서 때리면 턴마다 앞 턴의 몫이 들어간다', () => {
    const b = wearing('lagtusk');
    const u = foe(b);
    let last = 0;
    for (let i = 0; i < 4; i++) {
      const [dealt, ...late] = damage(still(b, { warrior: hit(u) }), u);
      expect(late, `${i + 1}턴`).toEqual(last ? [Math.round(last * lags)] : []);
      last = dealt!;
    }
  });

  it('늦은 엄니: 여러 번 때린 것은 모아서, 여럿을 때린 것은 저마다 들어간다', () => {
    const b = wearing('lagtusk');
    const u = foe(b);
    const many = damage(still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) }), u);
    expect(many).toHaveLength(STATUSES.double.hits);
    expect(damage(still(b), u)).toEqual([Math.round(sum(many) * lags)]);
    const c = wearing('lagtusk', ['mage'], ['clawdino', 'pterosaur']);
    const wide = still(c, { mage: cast(hero(c, 'mage'), 'thunder') });
    const after = still(c);
    for (const x of foes(c)) expect(damage(after, x), x.name).toEqual([Math.round(damage(wide, x)[0]! * lags)]);
  });

  it('늦은 엄니: 되받아친 것에도 붙고, 다른 사람이 준 피해와 불에 타며 깎인 것에는 붙지 않는다', () => {
    const b = wearing('lagtusk', ['warrior', 'rogue']);
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    w.status.taunt = 1;
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    const back = damage(turn(b, { warrior: hit(u, 'counter') }), u);
    expect(back).toHaveLength(1);
    expect(damage(still(b, { rogue: hit(u) }), u)[1]).toBe(Math.round(back[0]! * lags));
    expect(damage(still(b), u)).toEqual([]);
    Object.assign(u, { status: { burn: 2 }, sting: { burn: 1_000 } });
    expect([still(b), still(b), still(b)].map((ev) => damage(ev, u, 'hit'))).toEqual([[], [], []]);
  });

  it('늦은 엄니: 늦게 들어간 피해로 적이 쓰러지고 싸움도 이긴다', () => {
    const b = wearing('lagtusk');
    const u = foe(b);
    const [dealt] = damage(still(b, { warrior: hit(u) }), u);
    u.hp = Math.round(dealt! * lags);
    const ev = still(b);
    expect([fell(ev, u), b.over, b.slain]).toEqual([true, 'win', ['clawdino']]);
    expect(at(ev, { t: 'down', uid: u.uid })).toBeGreaterThan(at(ev, { t: 'damage', uid: u.uid }));
  });

  it.each(['under', 'sprawled'] as const)('늦은 엄니: 숨거나 뻗은 적은 다시 나온 뒤에 아파한다: %s', (s) => {
    const b = wearing('lagtusk');
    const u = foe(b);
    const [dealt] = damage(still(b, { warrior: hit(u) }), u);
    u.status[s] = 3;
    const gone = still(b);
    expect([damage(gone, u), said(gone).includes('아파한다')]).toEqual([[], false]);
    delete u.status[s];
    const [late] = damage(still(b), u);
    expect(near(late!, dealt! * lags, 0.02)).toBe(true);
    expect(damage(still(b), u)).toEqual([]);
  });

  it('늦은 엄니: 늦게 들어간 것은 그 턴에 왕을 때린 것으로 세지 않는다', () => {
    const lagged = (king: KingId): [Battle, number, number] => {
      const b = hardy(court(king, ['warrior'], { alone: true }));
      hero(b, 'warrior').charm = 'lagtusk';
      still(b, { warrior: hit(foe(b)) });
      const now = foe(b).mem.gauge!;
      const ev = still(b);
      expect(damage(ev, foe(b)), king).toHaveLength(1);
      return [b, now, foe(b).mem.gauge!];
    };
    // 때린 사람을 세는 왕들: 눈이 쌓이는 왕과, 들키지 않고 때린 턴을 세는 왕
    for (const king of ['mammoth', 'tyrant'] as const) {
      const [b, before, after] = lagged(king);
      expect([before > 0, after - before, hitters(b, foe(b))], king).toEqual([true, 0, []]);
    }
  });

  it('태엽: 첫 턴에 가장 아프게 때리고 턴마다 줄다가 여느 때와 같아지면 멈춘다', () => {
    const b = wearing('mainspring');
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const turns = Math.ceil(by / ebbs);
    for (let i = 0; i < turns + 3; i++) {
      freeze(b);
      const bare = blow(b, { ...w, charm: null }, u, 'normal');
      const want = blow(b, w, u, 'normal');
      expect(want / bare, `${i + 1}턴`).toBeCloseTo(i < turns ? 1 + by - ebbs * i : 1);
      expect(near(damage(still(b, { warrior: hit(u) }), u)[0]!, (want * w.atk) / 1000, 0.08), `${i + 1}턴`).toBe(true);
    }
  });

  /** 같은 싸움에서 노리개가 있을 때와 없을 때를 견준 비율 */
  const lift = (who: ClassId, act: (b: Battle) => number): number => {
    const [worn, bare] = (['mainspring', null] as const).map((charm) => act(wearing(charm, [who])));
    return worn! / bare!;
  };

  it('태엽: 기술에도 똑같이 듣는다', () => {
    for (const [who, id] of [['mage', 'fire'], ['rogue', 'backstab'], ['taoist', 'judge']] as const) {
      expect(lift(who, (b) => damage(still(b, { [who]: cast(hero(b, who), id, foe(b)) }), foe(b))[0]!), id).toBeCloseTo(1 + by, 1);
    }
  });

  it('태엽: 별똥별의 예상 피해는 별이 떨어질 때의 태엽으로 셈한다', () => {
    const told = lift('mage', (b) => forecast(b, hero(b, 'mage'), cast(hero(b, 'mage'), 'meteor', foe(b)))!);
    const real = lift('mage', (b) => {
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return damage(still(b, { mage: REST }), foe(b))[0]!;
    });
    expect([near(real, 1 + by - ebbs, 0.02), near(told, real, 0.02)]).toEqual([true, true]);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    const pct = (n: number): string => `${Math.round(n * 100)}%`;
    expect(CHARMS.lagtusk.desc).toContain(pct(lags));
    for (const n of [by, ebbs]) expect(CHARMS.mainspring.desc).toContain(pct(n));
  });
});

describe('술래 깃발', () => {
  const by = CHARMS.tagflag.trails!;
  /** 이 노리개를 단 사람이 준 피해를, 같은 운으로 달지 않았을 때에 견준 배율. 적은 가만히 서 있다 */
  const lift = (heroes: ClassId[], play: (b: Battle, me: Unit) => BattleEvent[], who: ClassId = 'warrior'): number[] => {
    const dealt = (charm: CharmId | null): number[] => {
      const b = hardy(pit(heroes, ['dustbug']));
      heroes.forEach((c, i) => (hero(b, c).spd = [9_000, 6_000, 4_000, 2_500][i]!));
      const me = hero(b, who);
      me.charm = charm;
      freeze(b);
      return damage(play(b, me), foe(b));
    };
    const plain = dealt(null);
    return dealt('tagflag').map((n, i) => n / plain[i]!);
  };
  const LAST = expect.closeTo(1 + by, 1);
  const PLAIN = expect.closeTo(1, 2);
  const swing = (b: Battle): BattleEvent[] => still(b, { warrior: hit(foe(b)) });

  it('우리 가운데 맨 나중에 움직이는 사람만 더 아프게 때린다', () => {
    const busy = (b: Battle): BattleEvent[] => still(b, { warrior: hit(foe(b)), rogue: cast(hero(b, 'rogue'), 'shadow'), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist')) });
    expect(lift(['rogue', 'taoist', 'warrior'], busy)).toEqual([LAST]);
    expect(lift(['rogue', 'warrior', 'taoist'], busy)).toEqual([PLAIN]);
    expect(lift(['warrior', 'rogue', 'taoist'], busy)).toEqual([PLAIN]);
    // 느려도 선공 자세로 앞서면 맨 나중이 아니다
    expect(lift(['mage', 'warrior'], (b, me) => ((me.spd = 100), (hero(b, 'mage').spd = 200), still(b, { warrior: hit(foe(b), 'first') })))).toEqual([PLAIN]);
    expect(lift(['mage', 'warrior'], (b, me) => ((me.spd = 200), (hero(b, 'mage').spd = 100), still(b, { warrior: hit(foe(b), 'guard') })))).toEqual([LAST]);
  });

  it('적이 더 늦게 움직이는 것은 상관없다', () => {
    expect(lift(['mage', 'warrior'], (b) => ((foe(b).spd = 1), swing(b)))).toEqual([LAST]);
    expect(lift(['mage', 'warrior'], (b) => ((foe(b).spd = 50_000), swing(b)))).toEqual([LAST]);
  });

  it('혼자 남았으면 늘 맨 나중이다', () => {
    expect(lift(['warrior'], swing)).toEqual([LAST]);
  });

  it('쓰러졌거나 굳은 사람은 기다리지 않는다', () => {
    expect(lift(['warrior', 'mage'], (b) => ((hero(b, 'mage').hp = 0), swing(b)))).toEqual([LAST]);
    for (const s of ['stun', 'gulped'] as StatusId[]) expect(lift(['warrior', 'mage'], (b) => ((hero(b, 'mage').status[s] = 2), swing(b))), s).toEqual([LAST]);
  });

  it('이번 턴에 막 일어난 사람은 움직일 차례가 없으므로 기다리지 않는다', () => {
    const rises = (b: Battle): BattleEvent[] => {
      const m = hero(b, 'mage');
      m.hp = 0;
      return still(b, { taoist: cast(hero(b, 'taoist'), 'revive', m), warrior: hit(foe(b)) });
    };
    expect(lift(['taoist', 'warrior', 'mage'], rises)).toEqual([LAST]);
  });

  it('굳어서 차례를 놓친 사람은, 그 뒤에 풀려도 기다리지 않는다', () => {
    const thaws = (b: Battle): BattleEvent[] => {
      hero(b, 'mage').status.stun = 1;
      return still(b, { taoist: cast(hero(b, 'taoist'), 'purify'), warrior: hit(foe(b)) });
    };
    expect(lift(['mage', 'taoist', 'warrior'], thaws)).toEqual([LAST]);
  });

  it('먼저 쉰 사람은 이미 제 차례를 보낸 것이고, 나중에 쉴 사람이 있으면 맨 나중이 아니다', () => {
    expect(lift(['mage', 'warrior'], swing)).toEqual([LAST]);
    expect(lift(['warrior', 'mage'], swing)).toEqual([PLAIN]);
  });

  it('여러 번 치는 기술은 모두 더 아프다', () => {
    expect(lift(['mage', 'warrior'], (b, me) => still(b, { warrior: cast(me, 'double', foe(b)) }))).toEqual(Array.from({ length: STATUSES.double.hits }, () => LAST));
  });

  it('합격기는 먼저 나가므로 남은 사람이 있으면 더하지 않는다', () => {
    const cross = (b: Battle): BattleEvent[] => ((b.momentum = 100), still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), mage: REST }));
    expect(lift(['mage', 'rogue', 'warrior'], cross)).toEqual([PLAIN]);
  });

  it('합격기에 함께 나선 사람은 이미 움직인 것이다', () => {
    const cross = (b: Battle): BattleEvent[] => ((b.momentum = 100), still(b, { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage', target: foe(b).uid }), warrior: hit(foe(b)) }));
    expect(lift(['warrior', 'rogue', 'mage'], cross).at(-1)).toEqual(LAST);
  });

  it('반격으로 되받아칠 때도, 남들이 모두 움직인 뒤라야 더 아프다', () => {
    const answer = (spd: number) => (b: Battle, me: Unit): BattleEvent[] => {
      Object.assign(foe(b), { spd, stance: 'normal', plan: { kind: 'attack', target: me.uid } });
      me.status.taunt = 1;
      return turn(b, { warrior: hit(foe(b), 'counter') });
    };
    expect(lift(['mage', 'warrior'], answer(1))).toEqual([LAST]);
    expect(lift(['mage', 'warrior'], answer(50_000))).toEqual([PLAIN]);
  });

  it('맨 먼저 움직인 사람이 부른 별은, 모두 움직인 뒤에 떨어져도 더하지 않는다', () => {
    expect(lift(['mage', 'warrior'], (b, me) => (still(b, { mage: cast(me, 'meteor') }), still(b)), 'mage')).toEqual([PLAIN]);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    expect(CHARMS.tagflag.desc).toContain(`${Math.round(by * 100)}%`);
  });
});

describe('눈 목도리', () => {
  const by = CHARMS.snowscarf.bides!;
  /** 적이 이 사람을 때리는 턴을 보낸다. 적이 먼저 움직인다 */
  const struck = (b: Battle, stance: StanceId, order: (b: Battle) => Order = () => REST): BattleEvent[] => {
    Object.assign(foe(b), { spd: 9_999, atk: 100, stance: 'normal', plan: { kind: 'attack' } });
    return turn(b, { warrior: { ...order(b), stance } });
  };
  /** 앞의 턴들을 보내고 이번 턴에 준 피해를, 같은 운으로 달지 않았을 때에 견준 배율 */
  const lift = (before: (b: Battle, me: Unit) => void, now: (b: Battle, me: Unit) => BattleEvent[] = (b) => still(b, { warrior: hit(foe(b)) })): number => {
    const dealt = (charm: CharmId | null): number => {
      const b = hardy(pit(['warrior'], ['dustbug']));
      const me = hero(b, 'warrior');
      me.charm = charm;
      before(b, me);
      return damage(now(b, me), foe(b))[0]!;
    };
    return dealt('snowscarf') / dealt(null);
  };

  it('수비 자세로 맞은 다음 턴에 더 아프게 때린다', () => {
    expect(lift((b) => struck(b, 'guard'))).toBeCloseTo(1 + by, 1);
  });

  it('맞지 않았거나 다른 자세로 맞았으면 그대로다', () => {
    expect(lift(() => {})).toBeCloseTo(1, 2);
    expect(lift((b) => still(b, { warrior: does({ kind: 'rest' }, 'guard') }))).toBeCloseTo(1, 2);
    for (const stance of STANCE_IDS.filter((s) => s !== 'guard')) expect(lift((b) => struck(b, stance)), stance).toBeCloseTo(1, 2);
  });

  it('다음 턴까지만 가고, 맞은 그 턴에는 더하지 않는다', () => {
    expect(lift((b) => (struck(b, 'guard'), still(b)))).toBeCloseTo(1, 2);
    expect(lift(() => {}, (b) => struck(b, 'guard', (x) => hit(foe(x))))).toBeCloseTo(1, 2);
  });

  it('한 턴에 여러 번 맞아도 한 번 맞은 것과 같다', () => {
    const dealt = (charm: CharmId | null): number[] => {
      const b = hardy(pit(['warrior'], ['dustbug', 'moneybug', 'pupa']));
      const me = hero(b, 'warrior');
      me.charm = charm;
      freeze(b);
      for (const f of [foe(b), foe(b, 1)]) Object.assign(f, { atk: 100, plan: { kind: 'attack' } });
      const blows = damage(turn(b, { warrior: does({ kind: 'rest' }, 'guard') }), me).length;
      return [blows, damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]!];
    };
    const [worn, plain] = [dealt('snowscarf'), dealt(null)];
    expect([worn[0], worn[1]! / plain[1]!]).toEqual([2, expect.closeTo(1 + by, 1)]);
  });

  it('이어서 수비로 맞는 턴에도 앞 턴에 맞은 덕을 본다', () => {
    // 수비 자세는 늦게 움직여, 적에게 먼저 맞고 나서 때린다
    expect(lift((b) => struck(b, 'guard'), (b) => struck(b, 'guard', (x) => hit(foe(x))))).toBeCloseTo(1 + by, 1);
  });

  it('막거나 피해서 다치지 않았으면 맞은 것이 아니다', () => {
    expect(lift((b, me) => ((me.status.vajra = 1), struck(b, 'guard')))).toBeCloseTo(1, 2);
    expect(lift((b, me) => ((me.evade = 1), struck(b, 'guard'), (me.evade = 0)))).toBeCloseTo(1, 2);
  });

  it('독으로 다친 것은 맞은 것이 아니다', () => {
    expect(lift((b, me) => (Object.assign(me, { status: { poison: 1 }, sting: { poison: 50 } }), still(b, { warrior: does({ kind: 'rest' }, 'guard') })))).toBeCloseTo(1, 2);
  });

  it('턴 끝의 눈사태를 수비로 받아도 다음 턴에 더 아프게 때린다', () => {
    const { top, slide } = rule('mammoth', 'avalanche');
    const b = hardy(court('mammoth', ['warrior', 'mage'], { alone: true }));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    me.charm = 'snowscarf';
    u.mem.gauge = top - 1;
    expect(used(still(b, { mage: hit(u), warrior: does({ kind: 'rest' }, 'guard') }), u)).toEqual([slide]);
    expect(blow(b, me, u, 'normal') / blow(b, { ...me, charm: null }, u, 'normal')).toBeCloseTo(1 + by);
  });

  /** 부른 별이 떨어질 때의 피해를, 부를 때 본 예상 피해에 견준 배율. 부르기 앞 턴이나 부르는 턴에 수비로 맞는다 */
  const star = (hurts: 'before' | 'while'): number => {
    const b = hardy(pit(['mage'], ['dustbug']));
    const me = hero(b, 'mage');
    me.charm = 'snowscarf';
    const goes = (strikes: boolean, order: Order): BattleEvent[] => {
      Object.assign(foe(b), { spd: 9_999, atk: 100, stance: 'normal', plan: { kind: strikes ? 'attack' : 'idle' } });
      return turn(b, { mage: { ...order, stance: 'guard' } });
    };
    goes(hurts === 'before', REST);
    const order = cast(me, 'meteor', foe(b));
    const want = forecast(b, me, { ...order, stance: 'guard' })!;
    goes(hurts === 'while', order);
    return damage(goes(false, REST), foe(b))[0]! / want;
  };

  it('수비로 맞은 다음 턴에 부르는 별의 예상 피해는, 떨어질 때와 같다', () => {
    expect(near(star('before'), 1, 0.08)).toBe(true);
  });

  it('별을 부르는 턴에 수비로 맞아도, 별은 예상 피해만큼 떨어진다', () => {
    expect(near(star('while'), 1, 0.08)).toBe(true);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    expect(CHARMS.snowscarf.desc).toContain(`${Math.round(by * 100)}%`);
  });
});

describe('마른 물통과 별자리 지도', () => {
  /** 이 노리개를 단 사람 혼자 끄떡없는 적과 맞서는 싸움 */
  const wearing = (charm: CharmId | null, cls: ClassId): { b: Battle; me: Unit; u: Unit } => {
    const b = hardy(pit([cls], ['dustbug']));
    const me = Object.assign(hero(b, cls), { charm });
    return { b, me, u: foe(b) };
  };
  const paid = (ev: BattleEvent[], me: Unit): number => sum(damage(ev, me, 'cost'));

  describe('마른 물통', () => {
    const dries = CHARMS.drycanteen.dries!;

    it('마력이 모자라면 모자란 만큼의 정해진 배를 체력으로 치르고 기술을 쓴다', () => {
      for (const mp of [0, 5]) {
        const { b, me, u } = wearing('drycanteen', 'mage');
        const o = cast(me, 'fire', u);
        me.mp = mp;
        expect(blockedBy(b, me, 'fire')).toBeNull();
        const want = (mpCost(me, 'fire') - mp) * dries;
        const ev = still(b, { mage: o });
        expect([all(ev, 'skill').map((e) => e.skill), paid(ev, me), all(ev, 'mp')[0]?.mp]).toEqual([['fire'], want, 0]);
        me.charm = null;
        me.mp = mp;
        expect(blockedBy(b, me, 'fire')).toBe('마력 부족');
      }
    });

    it('마력이 넉넉하면 체력을 치르지 않는다', () => {
      const { b, me, u } = wearing('drycanteen', 'mage');
      const o = cast(me, 'fire', u);
      me.mp = mpCost(me, 'fire');
      expect(paid(still(b, { mage: o }), me)).toBe(0);
    });

    it('치를 체력이 모자라면 쓰지 못하고 그냥 친다. 치르고 1이라도 남으면 쓴다', () => {
      for (const left of [0, 1]) {
        const { b, me, u } = wearing('drycanteen', 'mage');
        const o = cast(me, 'fire', u);
        me.mp = 0;
        me.hp = mpCost(me, 'fire') * dries + left;
        expect(blockedBy(b, me, 'fire')).toBe(left ? null : '체력 부족');
        const ev = still(b, { mage: o });
        expect([all(ev, 'skill').length, all(ev, 'melee').length, me.hp > 0], `${left}`).toEqual([left, 1 - left, true]);
      }
    });

    it('체력을 거는 기술은 모자란 마력을 메우고 남은 체력에서 건다', () => {
      const { b, me, u } = wearing('drycanteen', 'warrior');
      const o = cast(me, 'taegeuk', u);
      me.mp = 0;
      const ink = mpCost(me, 'taegeuk') * dries;
      const rest = (me.hp - ink) * (1 - SKILLS.taegeuk.hpCost!);
      expect(paid(still(b, { warrior: o }), me)).toBeCloseTo(me.maxHp - rest, -1);
    });

    it('숙련으로 드는 마력이 줄면 치르는 체력도 준다', () => {
      const cost = (lv: number): number => {
        const { b, me, u } = wearing('drycanteen', 'mage');
        const o = cast(me, 'fire', u, lv);
        me.mp = 0;
        return paid(still(b, { mage: o }), me);
      };
      const { me } = wearing(null, 'mage');
      me.mastery.fire = { lv: 4, tries: 0 };
      expect(cost(4)).toBe(mpCost(me, 'fire') * dries);
      expect(cost(4)).toBeLessThan(cost(1));
    });

    it('혈서를 익힌 사람이 달아도 두 번 치르지 않는다', () => {
      const { b, me, u } = wearing('drycanteen', 'mage');
      me.arts = ['bloodink'];
      const o = cast(me, 'fire', u);
      me.mp = 0;
      expect(paid(still(b, { mage: o }), me)).toBe(mpCost(me, 'fire') * ARTS.bloodink.by);
    });

    it('때리지 않는 기술에도 듣는다', () => {
      const { b, me } = wearing('drycanteen', 'taoist');
      const o = cast(me, 'healall');
      me.mp = 0;
      const ev = still(b, { taoist: o });
      expect([all(ev, 'skill').map((e) => e.skill), paid(ev, me)]).toEqual([['healall'], mpCost(me, 'healall') * dries]);
    });

    it('듣지 않는 기술이 있으면 설명에 적혀 있다', () => {
      const { b, me } = wearing('drycanteen', 'mage');
      cast(me, 'hell', foe(b));
      me.mp = 0;
      // 혈서의 설명에는 마력을 모두 태우는 기술에 듣지 않는다고 적혀 있다
      expect(inkCost(me, 'hell') !== null || CHARMS.drycanteen.desc.includes('태우는 기술')).toBe(true);
    });
  });

  describe('별자리 지도', () => {
    const lift = 1 + CHARMS.starchart.novel!;
    /** 같은 싸움을 노리개만 달리해 치러, 마지막 턴에 준 피해가 몇 배인지 */
    const gain = (cls: ClassId, turns: ((b: Battle, me: Unit, u: Unit) => Order)[]): number[] => {
      const dealt = (charm: CharmId | null): number[] => {
        const { b, me, u } = wearing(charm, cls);
        let ev: BattleEvent[] = [];
        for (const make of turns) {
          Object.assign(me, { mp: me.maxMp, cooldown: {}, hp: me.maxHp });
          ev = still(b, { [cls]: make(b, me, u) });
        }
        return [...damage(ev, u, 'hit'), ...damage(ev, u, 'skill')];
      };
      const [worn, plain] = [dealt('starchart'), dealt(null)];
      expect(worn).toHaveLength(plain.length);
      return worn.map((n, i) => n / plain[i]!);
    };
    const uses = (id: SkillId) => (_b: Battle, me: Unit, u: Unit): Order => cast(me, id, u);
    const swing = (_b: Battle, _me: Unit, u: Unit): Order => hit(u);

    it('처음 쓰는 기술만 정해진 몫만큼 더 아프고, 다른 기술은 또 처음이다', () => {
      expect(gain('mage', [uses('fire')])).toEqual([expect.closeTo(lift, 1)]);
      expect(gain('mage', [uses('fire'), uses('fire')])).toEqual([expect.closeTo(1, 2)]);
      expect(gain('mage', [uses('fire'), uses('frost')])).toEqual([expect.closeTo(lift, 1)]);
      expect(gain('mage', [uses('fire'), uses('frost'), uses('fire')])).toEqual([expect.closeTo(1, 2)]);
    });

    it('기본 공격과 되받아치기, 합격기에는 듣지 않는다', () => {
      expect(gain('warrior', [swing])).toEqual([expect.closeTo(1, 2)]);
      const others = (charm: CharmId | null, act: (b: Battle, u: Unit) => Order): number => {
        const b = hardy(pit(['warrior', 'rogue'], ['dustbug']));
        for (const x of living(b, 'ally')) x.charm = charm;
        const u = foe(b);
        hero(b, 'warrior').status.taunt = 1;
        b.momentum = 100;
        Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
        return sum(damage(turn(b, { warrior: act(b, u) }), u));
      };
      const deeds: ((b: Battle, u: Unit) => Order)[] = [(_b, u) => hit(u, 'counter'), (_b, u) => does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid })];
      for (const act of deeds) {
        expect(others(null, act)).toBeGreaterThan(0);
        expect(others('starchart', act)).toBe(others(null, act));
      }
    });

    it('여러 번 때리는 기술은 처음 쓴 턴의 모든 대가 더 아프고, 그 뒤에 이어지는 기본 공격은 그대로다', () => {
      const { hits } = STATUSES.double;
      expect(gain('warrior', [uses('double')])).toEqual(Array.from({ length: hits }, () => expect.closeTo(lift, 1)));
      expect(gain('warrior', [uses('double'), swing])).toEqual(Array.from({ length: hits }, () => expect.closeTo(1, 2)));
    });

    it('분신이 따라 한 것과 모두를 때리는 기술의 적마다에도 듣는다', () => {
      const echoed = (b: Battle, me: Unit, u: Unit): Order => ((me.status.echo = 2), uses('backstab')(b, me, u));
      expect(gain('rogue', [echoed])).toEqual([expect.closeTo(lift, 1), expect.closeTo(lift, 1)]);
      const dealt = (charm: CharmId | null): number[] => {
        const b = hardy(pit(['mage'], ['dustbug', 'moneybug', 'pupa']));
        const me = Object.assign(hero(b, 'mage'), { charm });
        const ev = still(b, { mage: cast(me, 'thunder') });
        return foes(b).map((x) => damage(ev, x)[0]!);
      };
      const plain = dealt(null);
      expect(dealt('starchart').map((n, i) => n / plain[i]!)).toEqual(plain.map(() => expect.closeTo(lift, 1)));
    });

    it('막히거나 굳어서 쓰지 못한 기술은 아직 처음이다', () => {
      const stops: ((me: Unit) => void)[] = [(me) => void (me.cooldown.fire = 3), (me) => void (me.mp = 0), (me) => void (me.status.stun = 1)];
      for (const stop of stops) {
        const stopped = (b: Battle, me: Unit, u: Unit): Order => {
          const o = uses('fire')(b, me, u);
          stop(me);
          return o;
        };
        expect(gain('mage', [stopped, uses('fire')])).toEqual([expect.closeTo(lift, 1)]);
      }
    });

    it('처음 쓸 때도 다시 쓸 때도 예상 피해가 실제와 같다', () => {
      // 화상을 함께 셈하는 잔불과, 약해진 적에게만 쓰는 흡기공은 뺀다
      for (const id of SKILL_IDS.filter((x) => (SKILLS[x].blow || SKILLS[x].follows) && !SKILLS[x].sting && !SKILLS[x].later)) {
        const { b, me, u } = wearing('starchart', SKILLS[id].cls);
        for (const nth of ['처음', '다시']) {
          Object.assign(me, { mp: id === 'mana' ? 0 : me.maxMp, cooldown: {}, hp: me.maxHp, status: {} });
          Object.assign(u, { status: {}, sting: {} });
          freeze(b);
          const o = cast(me, id, u);
          const want = forecast(b, me, o)!;
          const ev = turn(b, { [me.uid]: o });
          expect(near(sum([...damage(ev, u, 'hit'), ...damage(ev, u, 'skill')]), want, 0.08), `${id} ${nth}`).toBe(true);
        }
      }
    });

    it('별똥별도 처음 쓰면 더 아프고, 예상 피해도 그렇게 셈한다', () => {
      const [worn, plain] = (['starchart', null] as const).map((charm) => {
        const { b, me, u } = wearing(charm, 'mage');
        me.mp = me.maxMp;
        const told = forecast(b, me, cast(me, 'meteor', u))!;
        still(b, { mage: cast(me, 'meteor') });
        return [damage(still(b), u, 'skill')[0]!, told];
      });
      expect(worn!.map((n, i) => n / plain![i]!)).toEqual([expect.closeTo(lift, 1), expect.closeTo(lift, 1)]);
    });

    it('고치는 기술은 더 고치지 않는다', () => {
      const healed = (charm: CharmId | null): number => {
        const { b, me } = wearing(charm, 'taoist');
        me.hp = 1_000;
        return all(still(b, { taoist: cast(me, 'heal', me) }), 'heal')[0]!.amount;
      };
      expect(healed('starchart')).toBe(healed(null));
    });
  });
});

describe('고친 내역', () => {
  const { renews } = CHARMS.patchnote;
  const wearing = (who: ClassId = 'mage'): Battle => {
    const b = hardy(pit(['mage', 'warrior'], ['dummy']));
    hero(b, who).charm = 'patchnote';
    return b;
  };

  it('넷째 턴마다 기다리던 기술이 모두 돌아오고, 다른 턴과 다른 사람은 그대로 기다린다', () => {
    const b = wearing();
    const [m, w] = [hero(b, 'mage'), hero(b, 'warrior')];
    for (let r = 1; r <= 3 * renews!; r++) {
      m.cooldown = { shock: 5, meteor: 3 };
      w.cooldown = { quake: 3 };
      const ev = still(b);
      expect([m.cooldown, said(ev).includes('기다리던 기술이 모두 돌아왔다')], `${r}턴`).toEqual(r % renews! === 0 ? [{}, true] : [{ shock: 4, meteor: 2 }, false]);
      expect(w.cooldown).toEqual({ quake: 2 });
    }
  });

  it('넷째 턴에 쓴 기술은 다음 턴에 또 쓴다', () => {
    const b = wearing();
    const m = hero(b, 'mage');
    for (let r = 1; r < renews!; r++) still(b);
    for (const again of [true, false]) {
      m.mp = m.maxMp;
      const ev = still(b, { mage: cast(m, 'meteor') });
      expect(all(ev, 'skill').some((e) => e.uid === m.uid && e.skill === 'meteor' && !e.echo)).toBe(true);
      expect(m.cooldown.meteor).toBe(again ? undefined : SKILLS.meteor.wait);
    }
  });

  it('기다리던 기술이 없으면 아무 말도 하지 않는다', () => {
    const b = wearing();
    for (let r = 1; r <= renews!; r++) expect(said(still(b))).not.toContain('기다리던 기술');
  });
});
