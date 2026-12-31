import { describe, expect, it } from 'vitest';
import { dueIn, has, living, unitOf } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, MobId, Order, SkillId, Unit } from '../src/core/types';
import { SKILL_IDS, SKILLS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, at, cast, damage, does, fell, foe, frail, hardy, hero, hit, marks, near, PARTY, plan, quick, rule, stage, sum, tough, turn, used } from './kit';
import { autoAll } from './play';

describe('공 무는 개', () => {
  const d = rule('balldog', 'fetch');
  const open = (mobs: MobId[] = ['balldog', 'yellowdog'], seed = 7, heroes: ClassId[] = PARTY): Battle => hardy(tough(stage({ heroes, mobs, boss: 'balldog', seed })));
  const dogOf = (b: Battle): Unit => foe(b);
  /** 개의 자세가 피해를 흔들지 않게 하고 한 턴을 보낸다. 하려던 일은 그대로다 */
  const go = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    dogOf(b).stance = 'normal';
    for (const c of PARTY) Object.assign(hero(b, c), { mp: hero(b, c).maxMp });
    return turn(b, orders);
  };
  /** 개보다 먼저, 또는 나중에 던진다 */
  const early = (b: Battle, who: ClassId, id: SkillId, to = dogOf(b)): Order => cast(quick(hero(b, who)), id, to);
  const late = (b: Battle, who: ClassId, id: SkillId, to = dogOf(b)): Order => (quick(dogOf(b)), cast(hero(b, who), id, to));
  const caught = (ev: BattleEvent[], b: Battle): number => used(ev, dogOf(b)).filter((s) => s === d.catches).length;
  /** 개가 덤빈 수. 받아 무는 것은 뺀다 */
  const lunges = (ev: BattleEvent[], b: Battle): number => all(ev, 'melee').filter((e) => e.uid === dogOf(b).uid).length + used(ev, dogOf(b)).filter((s) => s !== d.catches).length;
  const waiting = (b: Battle): boolean => dogOf(b).tell?.text === d.waits;
  /** 공 하나를 던져 물고 돌아오게 한다 */
  function fetched(b: Battle): Battle {
    const ev = go(b, { mage: early(b, 'mage', 'fire') });
    if (caught(ev, b) !== 1) throw new Error('개가 공을 물지 않았다');
    return b;
  }
  /** 이 수만큼 물어 온 개. 마지막으로 돌아온 턴의 첫머리다 */
  function trips(n: number, b = open()): Battle {
    for (let i = 0; i < n; i++) {
      if (i > 0) go(b);
      fetched(b);
    }
    return b;
  }
  /** 여느 턴에 이 명령이 개에게 주는 피해 */
  const plain = (who: ClassId, order: (b: Battle) => Order): number => {
    const b = open();
    return sum(damage(go(b, { [who]: order(b) }), dogOf(b)));
  };

  // 설계의 '즉시 피해를 주는 먼 기술'
  const BALLS: SkillId[] = ['quake', 'backstab', 'vital', 'fire', 'mana', 'hell', 'thunder', 'frost', 'ember', 'judge', 'phantom', 'dragoneye'];
  const NEAR: SkillId[] = ['rout', 'taegeuk', 'double', 'pierce', 'last', 'oath', 'skysplit', 'hide', 'dance', 'venom'];
  const QUIET: SkillId[] = ['favor', 'roar', 'smoke', 'shadow', 'shock', 'curse', 'heal', 'healall', 'vajra', 'purify', 'might'];

  // ───────── 공이 되는 것 ─────────

  it('처음에는 던져 주기를 기다린다', () => {
    const b = open();
    expect([waiting(b), dogOf(b).mem.gauge ?? 0]).toEqual([true, 0]);
  });

  it('즉시 피해를 주는 먼 기술은 모두 공이 되어 개를 다치게 하지 못한다', () => {
    // 별똥별은 따로 본다. 소생은 우리에게 쓰고, 흡기공은 왕에게 통하지 않는다
    expect([...BALLS, ...NEAR, ...QUIET, 'meteor', 'revive', 'drain'].sort()).toEqual([...SKILL_IDS].sort());
    for (const id of BALLS) {
      const b = open();
      const order = early(b, SKILLS[id].cls, id);
      // 운기는 마력이 비어야 쓴다
      Object.assign(hero(b, SKILLS[id].cls), { mp: hero(b, SKILLS[id].cls).maxMp * (SKILLS[id].refills ? 0.5 : 1) });
      dogOf(b).stance = 'normal';
      const ev = turn(b, { [SKILLS[id].cls]: order });
      expect([caught(ev, b), damage(ev, dogOf(b)), dogOf(b).tell?.text], id).toEqual([1, [], d.back]);
    }
  });

  it('가까운 기술은 공이 아니라 그대로 들어간다', () => {
    for (const id of NEAR) {
      const b = open();
      const ev = go(b, { [SKILLS[id].cls]: early(b, SKILLS[id].cls, id) });
      expect([caught(ev, b), damage(ev, dogOf(b)).length > 0, waiting(b)], id).toEqual([0, true, true]);
    }
  });

  it('기본 공격과 피해가 없는 기술은 공이 아니다', () => {
    for (const cls of PARTY) {
      const b = open();
      const ev = go(b, { [cls]: hit(dogOf(b)) });
      expect([caught(ev, b), damage(ev, dogOf(b)).length, waiting(b)], cls).toEqual([0, 1, true]);
    }
    for (const id of QUIET) {
      const b = open();
      const { cls, target } = SKILLS[id];
      const ev = go(b, { [cls]: early(b, cls, id, target === 'enemy' ? dogOf(b) : hero(b, 'warrior')) });
      expect([caught(ev, b), waiting(b)], id).toEqual([0, true]);
    }
  });

  it('마비와 쇠약부는 여느 때처럼 걸리고, 뒤에 던진 것이 공이 된다', () => {
    const b = open();
    const ev = go(b, { taoist: early(b, 'taoist', 'curse'), mage: cast(hero(b, 'mage'), 'fire', dogOf(b)) });
    expect([marks(ev, 'curse').includes(dogOf(b).uid), has(dogOf(b), 'curse'), caught(ev, b), damage(ev, dogOf(b))]).toEqual([true, true, 1, []]);
    const c = open();
    const numb = go(c, { mage: early(c, 'mage', 'shock') });
    expect([marks(numb, 'stun').includes(dogOf(c).uid), caught(numb, c)]).toEqual([true, 0]);
  });

  it('마력이 모자라 기본 공격으로 바뀌면 공이 아니다', () => {
    const b = open();
    const order = early(b, 'mage', 'fire');
    hero(b, 'mage').mp = 0;
    const ev = turn(b, { mage: order });
    expect([all(ev, 'skill').length, caught(ev, b), damage(ev, dogOf(b)).length]).toEqual([0, 0, 1]);
  });

  it('별똥별은 부른 턴에도 떨어지는 턴에도 공이 아니다', () => {
    const b = open();
    const called = go(b, { mage: early(b, 'mage', 'meteor') });
    expect([caught(called, b), waiting(b)]).toEqual([0, true]);
    const falls = go(b);
    expect([caught(falls, b), damage(falls, dogOf(b)).length]).toEqual([0, 1]);
  });

  it('앞서 부른 별똥별은, 부른 사람이 던진 공을 문 턴에도 그대로 떨어진다', () => {
    const star = (order: (b: Battle) => Partial<Record<ClassId, Order>>): number[] => {
      const b = open(['balldog']);
      go(b, { mage: early(b, 'mage', 'meteor') });
      const ev = go(b, order(b));
      expect(caught(ev, b)).toBe(1);
      return damage(ev, dogOf(b));
    };
    const [own, other] = [star((b) => ({ mage: early(b, 'mage', 'fire') })), star((b) => ({ rogue: early(b, 'rogue', 'backstab') }))];
    expect(other).toHaveLength(1);
    expect(own).toHaveLength(1);
    expect(near(own[0]!, other[0]!), `${own[0]} / ${other[0]}`).toBe(true);
  });

  it('합격기는 공이 아니라 그대로 들어간다', () => {
    for (const [combo, x, y] of [['cross', 'warrior', 'rogue'], ['flamesword', 'warrior', 'mage'], ['firedance', 'rogue', 'mage'], ['stormcall', 'mage', 'taoist']] as const) {
      const b = open(['balldog']);
      b.momentum = 100;
      const ev = go(b, { [x]: does({ kind: 'combo', combo, mate: y, target: dogOf(b).uid }) });
      expect([all(ev, 'combo').length, caught(ev, b), damage(ev, dogOf(b)).length > 0, dogOf(b).tell?.text === d.back], combo).toEqual([1, 0, true, false]);
    }
  });

  it('합격기 뒤에 던진 먼 기술은 공이 된다', () => {
    const b = open(['balldog']);
    b.momentum = 100;
    const ev = go(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: dogOf(b).uid }), mage: early(b, 'mage', 'fire') });
    expect([all(ev, 'combo').length, caught(ev, b), dogOf(b).tell?.text]).toEqual([1, 1, d.back]);
  });

  it('맨 먼저 던진 것 하나만 물고, 뒤의 것은 온전히 들어간다', () => {
    for (const [first, second] of [['backstab', 'fire'], ['fire', 'backstab']] as const) {
      const b = open();
      const [x, y] = [SKILLS[first].cls, SKILLS[second].cls];
      const ev = go(b, { [x]: early(b, x, first), [y]: cast(hero(b, y), second, dogOf(b)) });
      expect(all(ev, 'skill').map((e) => e.skill)).toEqual([first, second]);
      expect([caught(ev, b), damage(ev, dogOf(b)).length], first).toEqual([1, 1]);
    }
  });

  it('가까이서 친 뒤에 던져도 맨 먼저 던진 먼 기술이 공이다', () => {
    const b = open();
    const ev = go(b, { warrior: early(b, 'warrior', 'skysplit'), mage: cast(hero(b, 'mage'), 'fire', dogOf(b)) });
    expect([all(ev, 'skill').map((e) => e.skill), caught(ev, b), damage(ev, dogOf(b)).length]).toEqual([['skysplit', 'fire'], 1, 1]);
  });

  // ───────── 물린 기술 ─────────

  it('모두를 때리는 기술은 개에게 간 몫만 물리고, 다른 적은 그대로 다친다', () => {
    for (const id of ['quake', 'thunder'] as const) {
      const b = open();
      const pal = foe(b, 1);
      const ev = go(b, { [SKILLS[id].cls]: early(b, SKILLS[id].cls, id) });
      expect([caught(ev, b), damage(ev, dogOf(b)), damage(ev, pal).length], id).toEqual([1, [], 1]);
    }
  });

  it('물린 기술은 느려짐도 무너짐도 화상도 남기지 않는다', () => {
    for (const [id, mark] of [['frost', 'frost'], ['judge', 'broken'], ['ember', 'burn']] as const) {
      const b = open();
      const { cls } = SKILLS[id];
      const ev = go(b, { [cls]: early(b, cls, id) });
      expect([marks(ev, mark), has(dogOf(b), mark), damage(ev, dogOf(b), 'burn')], id).toEqual([[], false, []]);
      // 먼저 물 것을 던져 두면 여느 때처럼 걸린다
      const c = open();
      const after = go(c, { rogue: early(c, 'rogue', 'backstab'), [cls]: cast(hero(c, cls), id, dogOf(c)) });
      expect([caught(after, c), marks(after, mark)], id).toEqual([1, [dogOf(c).uid]]);
    }
  });

  it('칼에 바른 독도 물리면 묻지 않는다', () => {
    const b = open();
    hero(b, 'rogue').status.venom = 3;
    const ev = go(b, { rogue: early(b, 'rogue', 'backstab') });
    expect([caught(ev, b), marks(ev, 'poison'), has(dogOf(b), 'poison')]).toEqual([1, [], false]);
  });

  it('물린 기술로는 연계가 터지지 않고, 걸어 둔 것이 남는다', () => {
    const cold = open();
    dogOf(cold).status.frost = 4;
    const ev = go(cold, { warrior: early(cold, 'warrior', 'quake') });
    expect([caught(ev, cold), all(ev, 'link').length, has(dogOf(cold), 'frost')]).toEqual([1, 0, true]);
    const next = open();
    dogOf(next).status.frost = 4;
    const both = go(next, { rogue: early(next, 'rogue', 'backstab'), warrior: cast(hero(next, 'warrior'), 'quake') });
    expect([caught(both, next), all(both, 'link').map((e) => e.link), has(dogOf(next), 'frost')]).toEqual([1, ['shatter'], false]);
  });

  it('호령하는 동안 등 뒤로 친 것도 물리면 연계가 아니다', () => {
    const b = open();
    const ev = go(b, { warrior: cast(hero(b, 'warrior'), 'roar'), rogue: early(b, 'rogue', 'vital') });
    expect([caught(ev, b), all(ev, 'link').length, damage(ev, dogOf(b))]).toEqual([1, 0, []]);
  });

  it('분신이 따라 한 것까지 한 명령으로 물린다', () => {
    const b = open();
    hero(b, 'rogue').status.echo = 3;
    const ev = go(b, { rogue: early(b, 'rogue', 'backstab') });
    expect([caught(ev, b), damage(ev, dogOf(b)), dogOf(b).mem.gauge]).toEqual([1, [], 1]);
  });

  it('물려도 비용과 대기는 쓴다', () => {
    for (const id of ['frost', 'judge', 'quake'] as const) {
      const [b, c] = [open(), open()];
      const { cls } = SKILLS[id];
      const spent = (x: Battle, order: Order, more: Partial<Record<ClassId, Order>> = {}): [number, number] => {
        const u = hero(x, cls);
        go(x, { [cls]: order, ...more });
        return [u.mp, u.cooldown[id] ?? 0];
      };
      const got = spent(b, early(b, cls, id));
      // 견줄 쪽은 다른 사람이 먼저 던져 물리지 않는다
      const want = spent(c, cast(hero(c, cls), id, dogOf(c)), { rogue: early(c, 'rogue', 'backstab') });
      expect(got, id).toEqual(want);
      expect([got[0] < hero(b, cls).maxMp, got[1] > 0], id).toEqual([true, true]);
    }
  });

  it('물린 운기도 저에게 듣는 것은 그대로다', () => {
    const b = open();
    const m = hero(b, 'mage');
    const order = early(b, 'mage', 'mana');
    m.mp = 1;
    const ev = turn(b, { mage: order });
    expect([caught(ev, b), damage(ev, dogOf(b)), has(m, 'might'), damage(ev, m, 'cost').length]).toEqual([1, [], true, 1]);
    expect(Math.max(...all(ev, 'mp').filter((e) => e.uid === m.uid).map((e) => e.gain))).toBe(Math.round(m.maxMp * SKILLS.mana.refills!));
  });

  it('한 대에 쓰러질 개도 물면 쓰러지지 않는다', () => {
    const b = open();
    const u = frail(dogOf(b));
    const ev = go(b, { mage: early(b, 'mage', 'fire') });
    expect([caught(ev, b), fell(ev, u), u.hp, b.over]).toEqual([1, false, 1, null]);
  });

  // ───────── 먼저와 나중 ─────────

  it('개보다 먼저 던지면 그 턴에는 덤비지 않는다', () => {
    for (const seed of [7, 8, 9, 10]) {
      const b = open(['balldog'], seed);
      const ev = go(b, { mage: early(b, 'mage', 'fire') });
      expect([caught(ev, b), lunges(ev, b), PARTY.flatMap((c) => damage(ev, hero(b, c)))], `씨앗 ${seed}`).toEqual([1, 0, []]);
    }
  });

  it('늦게 던지면 물기는 하지만 이미 덤볐다', () => {
    for (const seed of [7, 8, 9, 10]) {
      const b = open(['balldog'], seed);
      const ev = go(b, { mage: late(b, 'mage', 'fire') });
      expect([caught(ev, b), lunges(ev, b), damage(ev, dogOf(b)), dogOf(b).tell?.text], `씨앗 ${seed}`).toEqual([1, 1, [], d.back]);
    }
  });

  it('공이 아닌 것으로 먼저 치면 여느 때처럼 덤빈다', () => {
    const b = open(['balldog']);
    const ev = go(b, { warrior: hit(dogOf(b)), rogue: early(b, 'rogue', 'dance'), taoist: early(b, 'taoist', 'curse') });
    expect([caught(ev, b), lunges(ev, b)]).toEqual([0, 1]);
  });

  // ───────── 돌아온 턴 ─────────

  it('돌아온 턴의 첫 공격만 배로 듣는다', () => {
    const b = trips(1);
    expect([dogOf(b).tell?.text, dogOf(b).mem.gauge]).toEqual([d.back, 1]);
    const ev = go(b, { warrior: hit(dogOf(b)), rogue: hit(dogOf(b)), taoist: hit(dogOf(b)) });
    const order = all(ev, 'melee').filter((e) => e.target === dogOf(b).uid).map((e) => e.uid as ClassId);
    const dealt = damage(ev, dogOf(b));
    expect(order).toHaveLength(3);
    order.forEach((c, i) => {
      const want = plain(c, (x) => hit(dogOf(x))) * (i === 0 ? d.soft : 1);
      expect(near(dealt[i]!, want), `${i + 1}번째 ${c}: ${dealt[i]} / ${want}`).toBe(true);
    });
  });

  it('이어 치기는 모두 배로 듣고, 다음 사람은 여느 때와 같다', () => {
    const twin = open();
    hero(twin, 'warrior').status.double = 5;
    const base = damage(go(twin, { warrior: hit(dogOf(twin)) }), dogOf(twin));
    const b = trips(1);
    hero(b, 'warrior').status.double = 5;
    quick(hero(b, 'warrior'));
    hero(b, 'rogue').spd = 1;
    const dealt = damage(go(b, { warrior: hit(dogOf(b)), rogue: hit(dogOf(b)) }), dogOf(b));
    expect(dealt).toHaveLength(STATUSES.double.hits + 1);
    dealt.slice(0, -1).forEach((n, i) => expect(near(n, (sum(base) / base.length) * d.soft), `${i + 1}대`).toBe(true));
    expect(near(dealt.at(-1)!, plain('rogue', (x) => hit(dogOf(x))))).toBe(true);
  });

  it('돌아온 턴에는 새 공을 받지 않아, 먼 기술도 첫 공격이면 배로 듣는다', () => {
    // 여느 턴에는 물리므로, 견줄 것은 다른 사람이 먼저 던진 턴이다
    const twin = open();
    const base = damage(go(twin, { rogue: early(twin, 'rogue', 'backstab'), mage: cast(hero(twin, 'mage'), 'fire', dogOf(twin)) }), dogOf(twin));
    const b = trips(1);
    const ev = go(b, { mage: early(b, 'mage', 'fire') });
    expect([base.length, caught(ev, b), damage(ev, dogOf(b)).length]).toEqual([1, 0, 1]);
    expect(near(damage(ev, dogOf(b))[0]!, base[0]! * d.soft)).toBe(true);
    expect([waiting(b), dogOf(b).mem.gauge]).toEqual([true, 1]);
  });

  it('돌아온 턴에는 먼저 던져도 여느 때처럼 덤빈다', () => {
    const b = trips(1, open(['balldog']));
    const ev = go(b, { mage: early(b, 'mage', 'fire') });
    expect([caught(ev, b), lunges(ev, b)]).toEqual([0, 1]);
  });

  it('곁의 적을 친 것은 첫 공격으로 치지 않는다', () => {
    const b = trips(1);
    const pal = foe(b, 1);
    hero(b, 'warrior').spd = 1;
    const ev = go(b, { mage: early(b, 'mage', 'fire', pal), warrior: hit(dogOf(b)) });
    const [got, want] = [damage(ev, dogOf(b)), plain('warrior', (x) => hit(dogOf(x))) * d.soft];
    expect([got.length, damage(ev, pal).length, at(ev, { t: 'act', uid: 'mage' }) < at(ev, { t: 'act', uid: 'warrior' })]).toEqual([1, 1, true]);
    expect(near(got[0]!, want), `${got[0]} / ${want}`).toBe(true);
  });

  it('모두를 때리는 기술은 개에게 간 몫만 배로 듣는다', () => {
    const ratio = (b: Battle): number => {
      const ev = go(b, { rogue: early(b, 'rogue', 'backstab', foe(b, 1)), mage: cast(hero(b, 'mage'), 'thunder') });
      const [x, y] = [damage(ev, dogOf(b)), damage(ev, foe(b, 1)).at(-1)!];
      return x.length === 1 ? x[0]! / y : NaN;
    };
    // 다른 적은 배로 듣지 않으므로 둘의 비가 그대로 배율이다. 두 적의 약한 성질은 번개와 상관없다
    expect(near(ratio(trips(1)), d.soft)).toBe(true);
  });

  it('빗나간 공격은 첫 공격으로 치지 않는다', () => {
    let seen = 0;
    const want = plain('rogue', (x) => hit(dogOf(x))) * d.soft;
    for (let seed = 1; seed <= 40; seed++) {
      const b = trips(1, open(['balldog'], seed));
      dogOf(b).evade = 0.5;
      quick(hero(b, 'warrior'));
      const ev = go(b, { warrior: hit(dogOf(b)), rogue: hit(dogOf(b)) });
      const swings = all(ev, 'melee').filter((e) => e.target === dogOf(b).uid);
      const miss = at(ev, { t: 'miss', uid: dogOf(b).uid });
      const dealt = damage(ev, dogOf(b));
      if (dealt.length !== 1 || swings.length !== 2 || miss < 0 || miss > at(ev, { t: 'damage', uid: dogOf(b).uid })) continue;
      seen += 1;
      expect(near(dealt[0]!, want), `씨앗 ${seed}: ${dealt[0]} / ${want}`).toBe(true);
    }
    expect(seen).toBeGreaterThan(3);
  });

  it('합격기도 첫 공격이면 배로 듣는다', () => {
    const cross = (b: Battle): number => {
      b.momentum = 100;
      return sum(damage(go(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: dogOf(b).uid }) }), dogOf(b)));
    };
    expect(near(cross(trips(1)), cross(open()) * d.soft)).toBe(true);
  });

  it('독은 배로 듣지 않는다', () => {
    const sick = (b: Battle): number[] => {
      dogOf(b).status.poison = 5;
      dogOf(b).sting.poison = 1000;
      return damage(go(b), dogOf(b), 'poison');
    };
    const [soft, base] = [sick(trips(1)), sick(open())];
    expect(base).toHaveLength(1);
    expect(near(soft[0]!, base[0]!)).toBe(true);
  });

  it('돌아온 턴에 떨어진 별똥별은 배로 듣지 않는다', () => {
    const star = (throws: boolean): number => {
      const b = open(['balldog']);
      const ev = go(b, { mage: early(b, 'mage', 'meteor'), ...(throws && { rogue: early(b, 'rogue', 'backstab') }) });
      expect(caught(ev, b)).toBe(Number(throws));
      return sum(damage(go(b), dogOf(b)));
    };
    const [soft, base] = [star(true), star(false)];
    expect(base).toBeGreaterThan(0);
    expect(near(soft, base), `${soft} / ${base}`).toBe(true);
  });

  it('길동무의 공격은 배로 듣지 않고 첫 공격도 쓰지 않는다', () => {
    const due = (back: boolean): { pal: number; mate: number } => {
      const b = hardy(tough(stage({ heroes: PARTY, mobs: ['balldog'], boss: 'balldog', more: { buddy: { mob: 'fox', stage: 1 } } })));
      // 던지지 않고 보내면 돌아온 턴이 끼지 않는다
      while (dueIn(b) !== 1) go(b);
      if (dogOf(b).tell?.text === d.back) throw new Error('던질 수 없는 턴이다');
      go(b, back ? { mage: early(b, 'mage', 'fire') } : { warrior: hit(dogOf(b)) });
      expect([dueIn(b), dogOf(b).tell?.text === d.back]).toEqual([0, back]);
      const ev = go(b, { warrior: hit(dogOf(b)) });
      expect(all(ev, 'buddy')).toHaveLength(1);
      const own = at(ev, { t: 'melee', uid: 'warrior', target: dogOf(b).uid });
      const mate = ev.slice(own).find((e) => e.t === 'damage' && e.uid === dogOf(b).uid) as Extract<BattleEvent, { t: 'damage' }>;
      return { mate: mate.amount, pal: sum(damage(ev, dogOf(b))) - mate.amount };
    };
    const [soft, base] = [due(true), due(false)];
    expect(base.pal).toBeGreaterThan(0);
    expect([near(soft.pal, base.pal), near(soft.mate, base.mate * d.soft)], JSON.stringify([soft, base])).toEqual([true, true]);
  });

  it('돌아온 턴에 아무도 치지 않으면 다음 턴에는 배로 듣지 않고, 다시 공을 받는다', () => {
    const b = trips(1);
    go(b);
    expect(waiting(b)).toBe(true);
    const ev = go(b, { warrior: hit(dogOf(b)) });
    expect(near(damage(ev, dogOf(b))[0]!, plain('warrior', (x) => hit(dogOf(x))))).toBe(true);
    expect(caught(go(b, { mage: early(b, 'mage', 'fire') }), b)).toBe(1);
  });

  // ───────── 지치기 ─────────

  it('정해진 수만큼 물어 와야 지친다', () => {
    const almost = trips(d.tires - 1);
    expect([dogOf(almost).mem.gauge, dogOf(almost).tell?.text, has(dogOf(almost), 'broken')]).toEqual([d.tires - 1, d.back, false]);
    const b = trips(d.tires);
    expect([dogOf(b).tell?.text, has(dogOf(b), 'broken'), plan(dogOf(b))]).toEqual([d.down, true, 'idle']);
  });

  it('지친 동안에는 덤비지도 받지도 않고, 무너진 만큼만 더 아프게 맞는다', () => {
    const b = trips(d.tires);
    const want = plain('warrior', (x) => hit(dogOf(x))) * STATUSES.broken.takes;
    for (let i = 0; i < d.falls; i++) {
      expect([dogOf(b).tell?.text, has(dogOf(b), 'broken')], `${i + 1}턴`).toEqual([d.down, true]);
      const ev = go(b, { warrior: hit(dogOf(b)), mage: cast(Object.assign(hero(b, 'mage'), { spd: 1 }), 'fire', dogOf(b)) });
      const dealt = damage(ev, dogOf(b));
      expect([caught(ev, b), lunges(ev, b), dealt.length], `${i + 1}턴`).toEqual([0, 0, 2]);
      expect(near(dealt[0]!, want), `${i + 1}턴: ${dealt[0]} / ${want}`).toBe(true);
    }
    expect([waiting(b), has(dogOf(b), 'broken'), dogOf(b).form, dogOf(b).mem.gauge]).toEqual([true, false, 0, 0]);
  });

  it('일어나면 물어 온 수를 처음부터 센다', () => {
    const b = trips(d.tires);
    for (let i = 0; i < d.falls; i++) go(b);
    trips(d.tires - 1, b);
    expect([dogOf(b).mem.gauge, has(dogOf(b), 'broken')]).toEqual([d.tires - 1, false]);
    go(b);
    fetched(b);
    expect(has(dogOf(b), 'broken')).toBe(true);
  });

  it('늦게 던진 것도 물어 온 것으로 센다', () => {
    const b = open();
    for (let i = 0; i < d.tires; i++) {
      if (i > 0) go(b);
      expect(caught(go(b, { mage: late(b, 'mage', 'fire') }), b)).toBe(1);
    }
    expect([dogOf(b).tell?.text, has(dogOf(b), 'broken')]).toEqual([d.down, true]);
  });

  // ───────── 심심하기 ─────────

  it('던져 주지 않은 턴이 이어서 차면 다음 턴에 모두를 문다고 예고한다', () => {
    const b = open();
    for (let i = 0; i < d.bored; i++) {
      expect(plan(dogOf(b)), `${i + 1}턴`).not.toBe(d.bites);
      go(b);
    }
    expect([plan(dogOf(b)), dogOf(b).tell?.text, dogOf(b).tell?.tone]).toEqual([d.bites, d.hint, 'warn']);
    const ev = go(b);
    expect([used(ev, dogOf(b)), PARTY.filter((c) => damage(ev, hero(b, c)).length > 0)]).toEqual([[d.bites], PARTY]);
  });

  it('공이 아닌 것만 던진 턴도 빈 턴이다', () => {
    const b = open(['balldog']);
    go(b, { mage: early(b, 'mage', 'meteor'), warrior: hit(dogOf(b)) });
    go(b, { taoist: early(b, 'taoist', 'curse'), warrior: cast(hero(b, 'warrior'), 'skysplit', dogOf(b)) });
    expect(plan(dogOf(b))).toBe(d.bites);
  });

  it('물려는 턴에 먼저 던져 주면 풀리고 물고 돌아온다', () => {
    const b = open();
    for (let i = 0; i < d.bored; i++) go(b);
    const ev = go(b, { mage: early(b, 'mage', 'fire') });
    expect([caught(ev, b), lunges(ev, b), PARTY.filter((c) => damage(ev, hero(b, c)).some((n) => n > 5)), dogOf(b).tell?.text]).toEqual([1, 0, [], d.back]);
    // 풀렸으므로 빈 턴을 처음부터 센다
    go(b);
    for (let i = 0; i < d.bored; i++) {
      expect(plan(dogOf(b)), `${i + 1}턴`).not.toBe(d.bites);
      go(b);
    }
    expect(plan(dogOf(b))).toBe(d.bites);
  });

  it('물려는 턴에 늦게 던지면 물린 뒤다', () => {
    const b = open();
    for (let i = 0; i < d.bored; i++) go(b);
    const ev = go(b, { mage: late(b, 'mage', 'fire') });
    expect([used(ev, dogOf(b)).includes(d.bites), caught(ev, b), dogOf(b).tell?.text]).toEqual([true, 1, d.back]);
  });

  it('물려는 턴에 공이 아닌 것을 먼저 던지면 풀리지 않는다', () => {
    const b = open();
    for (let i = 0; i < d.bored; i++) go(b);
    const ev = go(b, { taoist: early(b, 'taoist', 'curse'), warrior: early(b, 'warrior', 'skysplit') });
    expect(used(ev, dogOf(b))).toEqual([d.bites]);
  });

  it('수비 자세면 덜 물린다', () => {
    const b = open();
    dogOf(b).atk = 1000;
    for (let i = 0; i < d.bored; i++) go(b);
    const w = hero(b, 'warrior');
    const twin = JSON.parse(JSON.stringify(b)) as Battle;
    const [guarded, bare] = [turn(b, { warrior: does({ kind: 'rest' }, 'guard') }), turn(twin)].map((ev) => sum(damage(ev, w)));
    expect(guarded!).toBeLessThan(bare! * 0.8);
  });

  it('돌아온 턴은 빈 턴으로 세지 않는다', () => {
    const b = trips(1);
    go(b);
    for (let i = 0; i < d.bored; i++) {
      expect(plan(dogOf(b)), `${i + 1}턴`).not.toBe(d.bites);
      go(b);
    }
    expect(plan(dogOf(b))).toBe(d.bites);
  });

  it('공을 물면 앞서 빈 턴은 잊는다', () => {
    const b = open();
    for (let i = 0; i < d.bored - 1; i++) go(b);
    fetched(b);
    go(b);
    for (let i = 0; i < d.bored; i++) {
      expect(plan(dogOf(b)), `${i + 1}턴`).not.toBe(d.bites);
      go(b);
    }
    expect(plan(dogOf(b))).toBe(d.bites);
  });

  it('지쳐 누운 턴은 빈 턴으로 세지 않는다', () => {
    const b = trips(d.tires);
    for (let i = 0; i < d.falls; i++) go(b);
    for (let i = 0; i < d.bored; i++) {
      expect(plan(dogOf(b)), `${i + 1}턴`).not.toBe(d.bites);
      go(b);
    }
    expect(plan(dogOf(b))).toBe(d.bites);
  });

  // ───────── 저절로 싸울 때 ─────────

  it('자동으로 싸워도 받기, 돌아오기, 지치기의 차례가 어긋나지 않는다', () => {
    const seen = { back: 0, down: 0 };
    for (let seed = 1; seed <= 6; seed++) {
      const b = open(['balldog'], seed);
      // 체력을 크게 늘린 판이라 체력을 거는 필살기가 왕을 몇 번에 눕힌다
      for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => !SKILLS[id].finisher);
      let [trip, empty] = [0, 0];
      for (let i = 1; i <= 40 && !b.over; i++) {
        const [text, was] = [dogOf(b).tell?.text, plan(dogOf(b))];
        const where = `씨앗 ${seed}, ${i}턴, ${text}`;
        for (const c of PARTY) Object.assign(hero(b, c), { hp: hero(b, c).maxHp, mp: hero(b, c).maxMp });
        const ev = turn(b, Object.fromEntries(Object.entries(autoAll(b)).map(([uid, o]) => [unitOf(b, uid).cls!, o])));
        const n = caught(ev, b);
        const next = dogOf(b).tell?.text;
        if (text === d.back || text === d.down) expect(n, where).toBe(0);
        else {
          expect(n, where).toBeLessThanOrEqual(1);
          empty = n ? 0 : empty + 1;
          trip += n;
          if (n) {
            expect(next, where).toBe(trip === d.tires ? d.down : d.back);
            expect(has(dogOf(b), 'broken'), where).toBe(trip === d.tires || has(dogOf(b), 'broken'));
            seen[trip === d.tires ? 'down' : 'back'] += 1;
          }
          if (was === d.bites) empty = 0;
        }
        if (trip === d.tires) trip = 0;
        else if (next !== d.down) expect(dogOf(b).mem.gauge ?? 0, where).toBe(trip);
        const last = all(ev, 'gauge').at(-1);
        if (last) expect(last.now, where).toBe(dogOf(b).mem.gauge);
      }
    }
    expect([seen.back > 10, seen.down > 3], JSON.stringify(seen)).toEqual([true, true]);
  });
});
