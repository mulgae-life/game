import { describe, expect, it } from 'vitest';
import { strikers } from '../src/core/ai/kings';
import { blankIn, canAct, casts, forecast, has, living, turned } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, ItemId, KingId, MobSkillId, Order, StanceId, Unit } from '../src/core/types';
import type { BanId } from '../src/data/kings';
import { MOB_SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, at, blow, cast, court, damage, does, fell, foe, foes, forms, freeze, hardy, hero, hit, marks, near, PARTY, plan, prey, quick, REST, rule, said, stage, still, sum, tough, turn, until, used, will } from './kit';

// 이무기 늪 둘레 여섯 왕의 규칙. 기대값은 자료의 수로 셈한다

describe('몇 턴마다 다친 사람을 고쳐 주고 빚을 적는 왕', () => {
  const d = rule('bloodrich', 'loan');
  const HP = 10_000;
  const owing = (b: Battle): string[] => living(b, 'ally').filter((x) => has(x, 'owing')).map((x) => x.uid);
  /** 사람마다 남은 체력의 몫을 적은 대로 두고, 왕이 잔을 돌리려는 턴까지 보낸다 */
  const offered = (left: Partial<Record<ClassId, number>>, heroes: ClassId[] = ['warrior', 'mage', 'taoist']): { b: Battle; u: Unit } => {
    const b = hardy(court('bloodrich', heroes, { alone: true }), HP);
    for (let i = 1; i < d.every; i++) {
      for (const x of living(b, 'ally')) x.hp = HP * (left[x.cls!] ?? 1);
      still(b);
    }
    return { b, u: foe(b) };
  };
  /** 빚을 막 진 싸움 */
  const lent = (left: Partial<Record<ClassId, number>>, heroes?: ClassId[]): { b: Battle; u: Unit; ev: BattleEvent[] } => {
    const { b, u } = offered(left, heroes);
    return { b, u, ev: turn(b) };
  };
  /** 이자를 거두려는 턴까지 보낸다 */
  const called = (left: Partial<Record<ClassId, number>>, heroes?: ClassId[]): { b: Battle; u: Unit; ev: BattleEvent[] } => {
    const l = lent(left, heroes);
    for (let i = 1; i < d.due; i++) still(l.b);
    return l;
  };
  /** 장부를 떨어뜨리는 문턱의 이만큼을 깎는 기본 공격 */
  const shake = (b: Battle, share: number, who: ClassId = 'warrior'): Order => {
    const [w, u] = [hero(b, who), foe(b)];
    w.atk = Math.round((u.maxHp * d.drop * share * 1000) / blow(b, w, { ...u, stance: 'normal' }, 'normal'));
    return hit(u);
  };

  it('모기 하나를 데리고 나온다', () => {
    expect(foes(court('bloodrich')).map((x) => x.mob)).toEqual(['bloodrich', 'gnat']);
  });

  it('정해진 턴이 되면 예고하고, 다친 사람만 고쳐 주며 빚을 지운다', () => {
    const { b, u } = offered({ warrior: 0.3, mage: 0.9 });
    expect([b.round, u.tell?.text, plan(u)]).toEqual([d.every, d.hint, d.lend]);
    const ev = turn(b);
    // 조금 다친 사람은 다친 만큼만 낫는다
    expect(all(ev, 'heal').map((e) => [e.uid, e.amount])).toEqual([['warrior', HP * d.heals], ['mage', HP * 0.1]]);
    expect([marks(ev, 'owing'), owing(b)]).toEqual([['warrior', 'mage'], ['warrior', 'mage']]);
  });

  it('다친 사람이 없으면 잔을 돌리지 않는다', () => {
    const { b, u } = offered({});
    expect(plan(u)).not.toBe(d.lend);
    hero(b, 'mage').hp = HP / 2;
    still(b);
    expect(plan(u)).toBe(d.lend);
    // 돌리기 전에 모두 나았으면 빚진 사람이 없다
    hero(b, 'mage').hp = HP;
    expect([marks(turn(b), 'owing'), owing(b)]).toEqual([[], []]);
  });

  it('기한이 되면 나은 만큼에 이자를 얹어 거두고, 그때까지는 새로 꾸어 주지 않는다', () => {
    const { b, u } = lent({ warrior: 0.3, mage: 0.9 });
    for (let i = 1; i < d.due; i++) {
      hero(b, 'taoist').hp = HP / 2;
      expect([d.lend, d.collect]).not.toContain(plan(u));
      still(b);
    }
    expect([plan(u), u.tell?.text, u.tell?.tone]).toEqual([d.collect, d.calling, 'warn']);
    const ev = turn(b);
    expect(['warrior', 'mage', 'taoist'].map((x) => all(ev, 'damage').filter((e) => e.uid === x).map((e) => e.amount))).toEqual([[HP * d.heals * d.interest], [HP * 0.1 * d.interest], []]);
    expect([marks(ev, 'owing', false), owing(b)]).toEqual([['warrior', 'mage'], []]);
  });

  it('빈대가 붙어 덜 나았으면 빚도 그만큼 적다', () => {
    const { b } = offered({ warrior: 0.3 });
    hero(b, 'warrior').status.mites = 2;
    const got = all(turn(b), 'heal')[0]!.amount;
    expect(got).toBe(HP * d.heals * (1 - STATUSES.mites.by));
    for (let i = 1; i < d.due; i++) still(b);
    expect(damage(turn(b), hero(b, 'warrior'))).toEqual([got * d.interest]);
  });

  it('거둘 때 수비는 듣지 않고 무적은 막는다', () => {
    const { b } = called({ warrior: 0.3, mage: 0.3 });
    hero(b, 'mage').status.vajra = 1;
    const ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    expect([damage(ev, hero(b, 'warrior')), damage(ev, hero(b, 'mage'))]).toEqual([[HP * d.heals * d.interest], []]);
    expect([all(ev, 'block').map((e) => e.uid), owing(b)]).toEqual([['mage'], []]);
  });

  it('거두는 것만으로는 쓰러지지 않고 1이 남는다', () => {
    const { b } = called({ warrior: 0.3 });
    const w = hero(b, 'warrior');
    w.hp = 100;
    const ev = turn(b);
    expect([w.hp, damage(ev, w), fell(ev, w)]).toEqual([1, [99], false]);
  });

  it('거둘 때마다 살이 올라 더 아프게 때리되, 끝이 있다', () => {
    const { b, u } = offered({ warrior: 0.3 });
    const w = hero(b, 'warrior');
    const bites = (): number => blow(b, u, w, 'normal');
    const first = bites();
    for (let i = 1; i <= d.most + 1; i++) {
      w.hp = HP * 0.3;
      until(b, (x) => casts(x, d.lend));
      turn(b);
      expect(bites() / first, `${i}번째로 꾸었을 때`).toBeCloseTo(1 + d.fattens * (i - 1));
      until(b, (x) => casts(x, d.collect));
      turn(b);
      expect([bites() / first, u.form], `${i}번째로 거두었을 때`).toEqual([expect.closeTo(1 + d.fattens * Math.min(d.most, i)), 1]);
    }
  });

  it('기한이 되기 전에 크게 때리면 장부를 떨어뜨려 빚이 모두 없던 일이 되고, 오른 살도 빠진다', () => {
    const { b, u } = called({ warrior: 0.3 });
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    const bites = (): number => blow(b, u, w, 'normal');
    const lean = bites();
    turn(b);
    for (const x of [w, m]) x.hp = HP * 0.3;
    until(b, (x) => casts(x, d.lend));
    turn(b);
    expect([has(w, 'owing'), has(m, 'owing'), u.form, bites() > lean]).toEqual([true, true, 1, true]);
    const ev = still(b, { warrior: shake(b, 1.1) });
    expect([owing(b), marks(ev, 'broken'), u.form, u.tell?.text, bites()]).toEqual([[], [u.uid], 0, d.down, lean]);
  });

  it('장부를 떨어뜨리면 정해진 턴 동안 아무것도 하지 않고, 일어나면 눈금이 비어 있다', () => {
    const { b, u } = lent({ warrior: 0.3 });
    still(b, { warrior: shake(b, 1.1) });
    for (let i = 0; i < d.gathers; i++) {
      expect([has(u, 'broken'), u.tell?.text], `${i + 1}번째 턴`).toEqual([true, d.down]);
      const ev = turn(b);
      expect([used(ev, u), prey(ev, u)]).toEqual([[], []]);
    }
    expect([has(u, 'broken'), u.mem.gauge, plan(u)]).toEqual([false, 0, expect.not.stringContaining('idle')]);
  });

  it('문턱에 못 미치면 버티고, 여러 턴에 나눠 때려도 모인다', () => {
    const { b, u } = offered({ mage: 0.3 });
    const blows: string[][] = [];
    // 꾸어 준 뒤에 때린 것부터 센다
    Object.assign(u, { spd: 9_999, stance: 'normal' });
    blows.push(marks(turn(b, { warrior: shake(b, 0.6) }), 'broken'));
    expect(owing(b)).toEqual(['mage']);
    blows.push(marks(still(b, { warrior: shake(b, 0.6) }), 'broken'));
    expect([blows, owing(b)]).toEqual([[[], [u.uid]], []]);
  });

  it('꾸어 주기 전에 때린 것은 세지 않는다', () => {
    const { b, u } = offered({ mage: 0.3 });
    quick(hero(b, 'warrior'));
    const ev = turn(b, { warrior: shake(b, 3) });
    expect([marks(ev, 'broken'), owing(b), u.mem.gauge]).toEqual([[], ['mage'], 0]);
  });

  it('거두기로 한 턴에도 왕보다 먼저 떨어뜨리면 거두지 못하고, 늦으면 거둔 뒤라 소용없다', () => {
    for (const first of [true, false]) {
      const { b, u } = called({ mage: 0.3 });
      hero(b, 'warrior').spd = first ? 9_999 : 1;
      Object.assign(u, { spd: 500, stance: 'normal' });
      const ev = turn(b, { warrior: shake(b, 1.1) });
      expect([used(ev, u), damage(ev, hero(b, 'mage')).length, marks(ev, 'broken').length, owing(b)], first ? '먼저' : '늦게').toEqual(first ? [[], 0, 1, []] : [[d.collect], 1, 0, []]);
    }
  });

  it('별똥별이 턴 끝에 떨어져도 장부를 떨어뜨리고, 무너져 있는 턴은 같다', () => {
    const { b, u } = offered({ warrior: 0.3 });
    const m = hero(b, 'mage');
    m.atk = 200_000;
    turn(b, { mage: cast(m, 'meteor') });
    expect(owing(b)).toEqual(['warrior']);
    expect(marks(still(b), 'broken')).toEqual([u.uid]);
    const down = Array.from({ length: d.gathers + 1 }, () => {
      const now = has(u, 'broken');
      turn(b);
      return now;
    });
    expect(down).toEqual([...Array.from({ length: d.gathers }, () => true), false]);
  });

  it('눈금은 장부가 흔들린 몫을 칸으로 나눠 보이고, 거두면 비운다', () => {
    const { b, u } = lent({ mage: 0.3 });
    expect(u.mem.gauge).toBe(0);
    const ev = still(b, { warrior: shake(b, 2.5 / d.cells) });
    expect([all(ev, 'gauge').map((e) => [e.now, e.up]), u.mem.gauge]).toEqual([[[2, true]], 2]);
    until(b, (x) => casts(x, d.collect));
    expect(all(turn(b), 'gauge').map((e) => [e.now, e.up])).toEqual([[0, false]]);
  });

  it('빚진 사람이 쓰러져 빚이 없어지면 눈금도 빈다', () => {
    const { b, u } = lent({ mage: 0.3 });
    still(b, { warrior: shake(b, 2.5 / d.cells) });
    const m = hero(b, 'mage');
    m.hp = 1;
    Object.assign(u, { atk: 1_000, stance: 'normal', plan: { kind: 'attack' } });
    hero(b, 'warrior').status.hide = 2;
    hero(b, 'taoist').status.hide = 2;
    expect([fell(turn(b), m), owing(b)]).toEqual([true, []]);
    expect(u.mem.gauge).toBe(0);
  });

  it('쓰러졌다가 일어난 사람은 빚이 없다', () => {
    const { b, u } = called({ mage: 0.3, warrior: 0.3 });
    const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
    m.hp = 1;
    Object.assign(u, { atk: 1_000, spd: 9_999, stance: 'normal', plan: { kind: 'attack' } });
    for (const x of [hero(b, 'warrior'), t]) x.status.hide = 2;
    const ev = turn(b, { taoist: cast(t, 'revive', m) });
    expect([fell(ev, m), m.hp > 0, owing(b)]).toEqual([true, true, ['warrior']]);
    until(b, (x) => casts(x, d.collect));
    expect(damage(turn(b), m)).toEqual([]);
  });

  it('정화와 부적으로는 빚을 씻지 못한다', () => {
    const { b } = lent({ warrior: 0.3 });
    const w = hero(b, 'warrior');
    still(b, { taoist: cast(hero(b, 'taoist'), 'purify'), mage: does({ kind: 'item', item: 'talisman', target: 'warrior' }) });
    expect(owing(b)).toEqual(['warrior']);
    expect(damage(turn(b), w)).toEqual([HP * d.heals * d.interest]);
  });

  it('왕이 마비되면 그 턴에는 꾸어 주지도 거두지도 못하고, 풀리면 다시 한다', () => {
    for (const [make, skill] of [[offered, d.lend], [called, d.collect]] as const) {
      const { b, u } = make({ warrior: 0.3 });
      const m = quick(hero(b, 'mage'));
      const ev = turn(b, { mage: cast(m, 'shock', u) });
      expect([used(ev, u), damage(ev, hero(b, 'warrior')), plan(u)], skill).toEqual([[], [], skill]);
      expect(used(turn(b), u), skill).toEqual([skill]);
    }
  });

  it('독으로 깎인 것은 장부를 흔들지 않는다', () => {
    const { b, u } = lent({ warrior: 0.3 });
    Object.assign(u, { status: { poison: 2 }, sting: { poison: u.maxHp * d.drop * 1.5 } });
    const ev = still(b);
    expect([damage(ev, u, 'poison').length, owing(b), u.mem.gauge]).toEqual([1, ['warrior'], 0]);
  });
});

describe('울어서 한 사람을 꾀는 왕', () => {
  const d = rule('weepcroc', 'lure');
  const HP = 10_000;
  const lost = HP * d.squeeze;
  const lured = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'beckoned'));
  /** 왕이 이 사람을 꾀어 울려는 싸움 */
  const crying = (who: ClassId = 'mage', heroes: ClassId[] = PARTY): { b: Battle; u: Unit; x: Unit } => {
    const b = hardy(court('weepcroc', heroes, { alone: true }), HP);
    for (let i = 1; i < d.every; i++) still(b);
    const x = hero(b, who);
    // 누구를 꾈지는 운이라, 보려는 사람에게 옮겨 둔다
    delete lured(b)!.status.beckoned;
    x.status.beckoned = Infinity;
    return { b, u: foe(b), x };
  };
  /** 적지 않은 사람은 쉬지 않고 왕을 때린다 */
  const busy = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] =>
    turn(b, { ...Object.fromEntries(living(b, 'ally').map((x) => [x.cls!, hit(foe(b))])), ...orders });
  /** 이 사람이 물속에 끌려간 싸움 */
  const drowned = (who?: ClassId, heroes?: ClassId[]): { b: Battle; u: Unit; x: Unit; ev: BattleEvent[] } => {
    const c = crying(who, heroes);
    return { ...c, ev: busy(c.b) };
  };
  /** 놓치는 문턱의 이만큼을 깎는 기본 공격 */
  const slam = (b: Battle, share: number, who: ClassId = 'warrior'): Order => {
    const [w, u] = [hero(b, who), foe(b)];
    w.atk = Math.round((u.maxHp * d.spill * share * 1000) / blow(b, w, { ...u, stance: 'normal' }, 'normal'));
    return hit(u);
  };
  const item = (id: ItemId, target: ClassId): Order => does({ kind: 'item', item: id, target });
  /** 이 일이 꾀인 주술사를 붙잡는지. 붙잡으면 왕이 무너지고, 아니면 끌려간다 */
  const holds = (orders: (b: Battle) => Partial<Record<ClassId, Order>>, who: ClassId = 'mage'): boolean => {
    const { b, u, x } = crying(who);
    b.momentum = 100;
    const ev = busy(b, orders(b));
    expect(has(x, 'beckoned')).toBe(false);
    expect(marks(ev, 'pinned')).toEqual(has(u, 'broken') ? [] : [who]);
    return has(u, 'broken');
  };

  it('정해진 턴마다 한 사람을 꾀어 울고, 울음은 모두를 때린다', () => {
    const b = hardy(court('weepcroc', PARTY, { alone: true }), HP);
    for (let i = 1; i < d.every; i++) {
      expect(lured(b)).toBeUndefined();
      still(b);
    }
    const u = foe(b);
    expect([b.round, plan(u), u.tell]).toEqual([d.every, d.weep, { text: d.hint, tone: 'warn', target: lured(b)!.uid }]);
    expect(living(b, 'ally').filter((x) => has(x, 'beckoned')).length).toBe(1);
    const ev = turn(b);
    expect([used(ev, u), prey(ev, u).sort()]).toEqual([[d.weep], [...PARTY].sort()]);
    expect(PARTY.map((c) => damage(ev, hero(b, c)).length)).toEqual([1, 1, 1, 1]);
  });

  it('혼자 남은 사람은 꾀지 않는다', () => {
    const b = hardy(court('weepcroc', ['warrior'], { alone: true }), HP);
    for (let i = 0; i < d.every * 2; i++) {
      expect([lured(b), plan(foe(b)) === d.weep]).toEqual([undefined, false]);
      turn(b);
    }
  });

  it('다른 사람이 쉬거나, 꾀인 사람을 고치거나 북돋거나, 물건을 쓰거나, 함께 합격기를 쓰면 붙잡는다', () => {
    const holding: Record<string, (b: Battle) => Partial<Record<ClassId, Order>>> = {
      '쉬기': () => ({ warrior: REST }),
      '수비하며 쉬기': () => ({ rogue: does({ kind: 'rest' }, 'guard') }),
      '축원': (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'mage')) }),
      '강신': (b) => ({ taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'mage')) }),
      '대축원': (b) => ({ taoist: cast(hero(b, 'taoist'), 'healall') }),
      '정화': (b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') }),
      '금강불괴': (b) => ({ taoist: cast(hero(b, 'taoist'), 'vajra') }),
      '연막': (b) => ({ rogue: cast(hero(b, 'rogue'), 'smoke') }),
      '떡': () => ({ rogue: item('meat', 'mage') }),
      '식혜': () => ({ warrior: item('wine', 'mage') }),
      '부적': () => ({ taoist: item('talisman', 'mage') }),
      '꾀인 사람을 짝으로 고른 합격기': (b) => ({ warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: foe(b).uid }) }),
      '꾀인 사람이 고른 합격기': (b) => ({ mage: does({ kind: 'combo', combo: 'flamesword', mate: 'warrior', target: foe(b).uid }) }),
    };
    for (const [name, orders] of Object.entries(holding)) expect(holds(orders), name).toBe(true);
  });

  it('때리기, 나를 북돋기, 남을 고치기, 꾀인 사람 스스로 하는 일로는 붙잡지 못한다', () => {
    const letting: Record<string, (b: Battle) => Partial<Record<ClassId, Order>>> = {
      '때리기': () => ({}),
      '반격 자세로 기다리기': (b) => ({ warrior: hit(foe(b), 'counter') }),
      '적에게 쓰는 기술': (b) => ({ taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) }),
      '호령': (b) => ({ warrior: cast(hero(b, 'warrior'), 'roar') }),
      '분신술': (b) => ({ rogue: cast(hero(b, 'rogue'), 'shadow') }),
      '나를 북돋기': (b) => ({ taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'taoist')) }),
      '남을 고치기': (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) }),
      '남에게 쓰는 물건': () => ({ rogue: item('meat', 'warrior') }),
      '꾀인 사람이 쉬기': () => ({ mage: REST }),
      '꾀인 사람이 쓰는 물건': () => ({ mage: item('meat', 'mage') }),
      '저희끼리 때리는 합격기': (b) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) }),
      '마력이 모자라 못 쓴 축원': (b) => {
        hero(b, 'taoist').mp = 0;
        return { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'mage')) };
      },
      '굳어서 못 쉰 사람': (b) => {
        hero(b, 'warrior').status.stun = 1;
        return { warrior: REST };
      },
    };
    for (const [name, orders] of Object.entries(letting)) expect(holds(orders), name).toBe(false);
    for (const skill of ['heal', 'healall'] as const) expect(holds((b) => ({ taoist: cast(hero(b, 'taoist'), skill, hero(b, 'taoist')) }), 'taoist'), skill).toBe(false);
  });

  it('모두를 고치는 합격기는 꾀인 사람이 나서지 않았어도 붙잡는다', () => {
    for (const [combo, mate] of [['bulwark', 'warrior'], ['lifeline', 'rogue']] as const) expect(holds(() => ({ taoist: does({ kind: 'combo', combo, mate }) })), combo).toBe(true);
  });

  it('왕이 울기 전에 붙잡아도, 운 뒤에 붙잡아도 된다', () => {
    for (const spd of [9_999, 1]) {
      const { b, u } = crying();
      Object.assign(hero(b, 'warrior'), { spd });
      u.spd = 500;
      const ev = busy(b, { warrior: REST });
      expect([at(ev, { t: 'status', status: 'beckoned', on: false }) < at(ev, { t: 'mobskill', skill: d.weep }), marks(ev, 'broken')]).toEqual([spd > 500, [u.uid]]);
    }
  });

  it('붙잡으면 헛물고 정해진 턴 동안 무너져 아무것도 하지 않는다', () => {
    const { b, u } = crying();
    const ev = busy(b, { warrior: REST });
    expect([marks(ev, 'broken'), marks(ev, 'beckoned', false), used(ev, u)]).toEqual([[u.uid], ['mage'], [d.weep]]);
    for (let i = 0; i < d.gagged; i++) {
      expect([has(u, 'broken'), u.tell?.text]).toEqual([true, d.down]);
      const idle = busy(b);
      expect([used(idle, u), prey(idle, u)]).toEqual([[], []]);
    }
    expect([has(u, 'broken'), u.tell?.text === d.down]).toEqual([false, false]);
  });

  it('붙잡지 못하면 끌고 가, 정해진 턴 동안 움직이지 못하게 누르며 턴 끝마다 체력을 빼앗는다', () => {
    const { b, u, x, ev } = drowned();
    expect([used(ev, u), marks(ev, 'pinned'), forms(ev, u), damage(ev, x).at(-1)]).toEqual([[d.weep, d.drag], ['mage'], [1], lost]);
    for (let i = 1; i <= d.turns; i++) {
      expect([canAct(x), u.tell?.text], `${i}번째 턴`).toEqual([false, d.says]);
      const next = busy(b, { mage: cast(x, 'fire', u) });
      expect([all(next, 'skill').length, prey(next, u).includes('mage')]).toEqual([0, false]);
      // 놓아주는 턴의 끝에는 빼앗지 않는다
      expect([damage(next, x), marks(next, 'pinned', false)], `${i}번째 턴`).toEqual(i < d.turns ? [[lost], []] : [[], ['mage']]);
    }
    expect([canAct(x), u.form, has(u, 'broken')]).toEqual([true, 0, false]);
  });

  it('때가 되어 놓아주면 그렇게 알린다', () => {
    const { b } = drowned();
    const text = Array.from({ length: d.turns }, () => said(busy(b))).join('\n');
    expect(text).toContain('놓아주었다');
  });

  it('눌려서 쓰러지지는 않는다', () => {
    const { b, x } = crying();
    x.hp = 50;
    const ev = busy(b);
    expect([x.hp, fell(ev, x)]).toEqual([1, false]);
    expect([damage(busy(b), x), x.hp]).toEqual([[], 1]);
  });

  it('누르는 동안 크게 때리면 놓치고 무너진다. 나눠 때려도 모인다', () => {
    const { b, u, x } = drowned();
    const one = still(b, { warrior: slam(b, 0.6) });
    expect([marks(one, 'pinned', false), marks(one, 'broken')]).toEqual([[], []]);
    const two = still(b, { warrior: slam(b, 0.6) });
    expect([marks(two, 'pinned', false), marks(two, 'broken'), u.form, canAct(x), damage(two, x)]).toEqual([['mage'], [u.uid], 0, true, []]);
  });

  it('놓친 다음 턴까지 더 아프게 맞지만, 다음 턴에는 다시 움직인다', () => {
    const { b, u } = drowned();
    still(b, { warrior: slam(b, 1.1) });
    expect([has(u, 'broken'), plan(u) === 'idle']).toEqual([true, false]);
    const ev = busy(b);
    expect([...used(ev, u), ...prey(ev, u)].length).toBeGreaterThan(0);
    expect(has(u, 'broken')).toBe(false);
  });

  it('끌고 가기 전에 때린 것은 세지 않는다', () => {
    const { b } = crying();
    expect(marks(busy(b, { warrior: slam(b, 3) }), 'pinned')).toEqual(['mage']);
    expect(marks(still(b, { warrior: slam(b, 0.5) }), 'pinned', false)).toEqual([]);
  });

  it('왕이 나으면 나은 만큼 더 때려야 놓친다', () => {
    for (const cured of [false, true]) {
      const { b, u } = crying();
      u.hp = u.maxHp / 2;
      busy(b);
      still(b, { warrior: slam(b, 0.6) });
      if (cured) u.hp += u.maxHp * d.spill;
      const ev = still(b, { warrior: slam(b, 0.7) });
      // 때가 되어 놓아주는 것과 달리, 놓치면 무너진다
      expect(marks(ev, 'broken').length, cured ? '나았을 때' : '그대로일 때').toBe(cured ? 0 : 1);
    }
  });

  it('끌고 갔을 때보다 더 나았으면 그 뒤로 깎인 만큼을 센다', () => {
    const { b, u } = crying();
    u.hp = u.maxHp / 2;
    busy(b);
    u.hp += u.maxHp * d.spill;
    // 왕이 나은 것은 누군가 움직인 뒤에 보므로 맨 나중에 때린다
    hero(b, 'warrior').spd = 1;
    const broke = [0.6, 0.6].map((share) => marks(still(b, { warrior: slam(b, share) }), 'broken').length);
    expect(broke).toEqual([0, 1]);
  });

  it('독으로 깎이거나 눌린 사람이 안에서 때린 것도 센다', () => {
    const { b, u } = drowned();
    Object.assign(u, { status: { poison: 2 }, sting: { poison: u.maxHp * d.spill * 1.1 } });
    expect(marks(still(b), 'broken')).toEqual([u.uid]);
    const c = drowned();
    slam(c.b, 1.2, 'mage');
    expect(marks(still(c.b), 'pinned', false)).toEqual(['mage']);
  });

  it('매복 중이면 끌려가지 않고, 왕은 무너지지 않는다', () => {
    const { b, u, x } = crying('rogue');
    const ev = busy(b, { rogue: cast(x, 'hide', u) });
    expect([has(x, 'hide'), marks(ev, 'pinned'), marks(ev, 'broken'), u.form]).toEqual([true, [], [], 0]);
    expect(all(ev, 'block').map((e) => e.uid)).toEqual(['rogue']);
  });

  it('무적인 사람은 끌려가지 않는다', () => {
    const { b, u, x } = crying();
    // 턴 끝에 상태가 한 턴 줄어든 뒤에도 남아 있게 한다
    x.status.vajra = 2;
    const ev = busy(b);
    expect([marks(ev, 'pinned'), damage(ev, x), marks(ev, 'broken'), u.form]).toEqual([[], [], [], 0]);
  });

  it('꾀인 도사가 스스로 건 금강불괴로도 그 턴에는 끌려가지 않는다', () => {
    const { b, u, x } = crying('taoist');
    const ev = busy(b, { taoist: cast(x, 'vajra') });
    expect([marks(ev, 'vajra').includes('taoist'), marks(ev, 'pinned'), damage(ev, x), u.form]).toEqual([true, [], [], 0]);
  });

  it('왕이 울기 전에 굳으면 울지도 끌고 가지도 못하고, 운 뒤에 굳으면 끌고 가지도 헛물지도 못한다', () => {
    for (const [early, holds] of [[true, false], [false, false], [false, true]]) {
      const { b, u, x } = crying('warrior');
      const m = Object.assign(hero(b, 'mage'), { spd: early ? 9_999 : 1 });
      u.spd = 500;
      const ev = busy(b, { mage: cast(m, 'shock', u), ...(holds ? { taoist: REST } : {}) });
      expect([used(ev, u), marks(ev, 'stun'), has(x, 'beckoned'), marks(ev, 'pinned'), marks(ev, 'broken')], `${early ? '울기 전' : '운 뒤'} ${holds ? '붙잡음' : ''}`).toEqual([early ? [] : [d.weep], [u.uid], false, [], []]);
    }
  });

  it('누르던 왕이 굳어도 누르고 조이는 것은 이어진다', () => {
    const { b, u, x } = drowned('warrior');
    const ev = busy(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), damage(ev, x)]).toEqual([[u.uid], [Math.round(x.maxHp * d.squeeze)]]);
  });

  it('눌린 사람 말고 모두 쓰러지면 곧바로 놓고, 무너지지 않는다', () => {
    const { b, u, x } = drowned('mage', ['warrior', 'mage']);
    const w = hero(b, 'warrior');
    w.hp = 1;
    Object.assign(will(u, d.press), { atk: 1_000 });
    const ev = turn(b);
    expect([fell(ev, w), marks(ev, 'pinned', false), damage(ev, x), has(u, 'broken'), b.over]).toEqual([true, ['mage'], [], false, null]);
    expect(canAct(x)).toBe(true);
  });

  it('우는 턴에 혼자 남게 된 사람은 끌고 가지 않는다', () => {
    const { b, u, x } = crying('mage', ['warrior', 'mage']);
    const w = hero(b, 'warrior');
    w.hp = 1;
    Object.assign(u, { atk: 200, spd: 9_999 });
    const ev = busy(b);
    expect([fell(ev, w), x.hp > 0, marks(ev, 'pinned'), has(x, 'beckoned')]).toEqual([true, true, [], false]);
  });

  it('누르던 왕이 쓰러지면 눌린 사람이 풀려난다', () => {
    for (const how of ['칼', '독']) {
      const { b, u, x } = drowned();
      // 깎인 만큼으로 먼저 놓치지 않게 한다
      u.hp = u.mem.belly = 1;
      if (how === '독') Object.assign(u, { status: { poison: 2 }, sting: { poison: 100 } });
      // 눌린 사람도 안에서 때리므로 먼저 쓰러뜨리지 못하게 한다
      x.status.stun = 1;
      const ev = still(b, how === '칼' ? { warrior: hit(u) } : {});
      expect([b.over, marks(ev, 'pinned', false), damage(ev, x)], how).toEqual(['win', ['mage'], []]);
    }
  });

  it('끌고 간 뒤에도 정해진 턴이 지나야 다시 운다', () => {
    const { b, u } = drowned();
    for (let i = 0; i < d.turns; i++) busy(b);
    const wait = Array.from({ length: d.every }, () => {
      const now = casts(u, d.weep);
      still(b);
      return now;
    });
    expect(wait).toEqual([...Array.from({ length: d.every - 1 }, () => false), true]);
  });
});

describe('하지 말라는 것이 있는 왕', () => {
  const d = rule('inkmaster', 'lesson');
  const banOf = (u: Unit): BanId | undefined => d.bans.find((x) => x.says === u.tell?.text)?.id;
  /** 첫 턴에 이 말을 하는 싸움 */
  const told = (ban: BanId, heroes: ClassId[]): { b: Battle; u: Unit } => {
    for (let seed = 1; seed < 200; seed++) {
      const b = stage({ heroes, mobs: ['inkmaster'], boss: 'inkmaster', seed });
      if (banOf(foe(b)) !== ban) continue;
      freeze(b);
      return { b: hardy(tough(b)), u: foe(b) };
    }
    throw new Error(`${ban}을 말하지 않는다`);
  };
  /** 회초리를 맞은 사람들 */
  const caned = (ev: BattleEvent[]): string[] => all(ev, 'mobskill').filter((e) => e.skill === d.cane).flatMap((e) => e.targets).sort();
  const stamped = (ev: BattleEvent[], u: Unit): number => used(ev, u).filter((s) => s === d.stamp).length;
  /** 혼자서 이 일을 했을 때 어긴 것인지. 어기지 않았으면 도장을 받는다 */
  const breaks = (ban: BanId, order: (me: Unit, u: Unit) => Order): boolean => {
    const { b, u } = told(ban, ['warrior']);
    const ev = still(b, { warrior: order(hero(b, 'warrior'), u) });
    expect(stamped(ev, u) + caned(ev).length).toBe(1);
    return caned(ev).length === 1;
  };
  const skill = (stance?: StanceId) => (me: Unit, u: Unit): Order => cast(me, 'pierce', u, 1, stance);
  const swing = (stance?: StanceId) => (_: Unit, u: Unit): Order => hit(u, stance);
  const eats = (stance?: StanceId) => (me: Unit): Order => does({ kind: 'item', item: 'meat', target: me.uid }, stance);
  const rests = (stance?: StanceId) => (): Order => does({ kind: 'rest' }, stance);
  const poses = (what: (stance: StanceId) => (me: Unit, u: Unit) => Order, ban: BanId): StanceId[] => STANCE_IDS.filter((s) => breaks(ban, what(s)));
  /** 두 사람이 무슨 말이든 지키거나 어긴다 */
  const keep = (u: Unit): Partial<Record<ClassId, Order>> => ({ warrior: hit(u), mage: hit(u, 'counter') });
  const sin = (b: Battle, u: Unit): Partial<Record<ClassId, Order>> => {
    const me = hero(b, 'warrior');
    Object.assign(me, { cooldown: {}, mp: me.maxMp });
    return banOf(u) === 'idle' ? {} : { warrior: cast(me, 'roar', undefined, 1, 'assault'), mage: hit(u, 'assault') };
  };
  const combo = (u: Unit, stance: StanceId = 'normal'): Order => does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: u.uid }, stance);

  it('턴마다 하나씩 말하고, 같은 말을 이어서 하지 않는다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    const heard = [banOf(u)];
    for (let i = 0; i < 40; i++) {
      still(b, sin(b, u));
      heard.push(banOf(u));
    }
    expect(heard.every((x, i) => x !== undefined && x !== heard[i - 1])).toBe(true);
    expect(new Set(heard).size).toBe(d.bans.length);
  });

  it('기술을 쓰지 말라고 하면 기술만 어긴 것이다. 기본 공격과 쉬기와 물건은 괜찮다', () => {
    expect(poses(skill, 'craft')).toEqual(STANCE_IDS);
    expect([poses(swing, 'craft'), poses(rests, 'craft'), poses(eats, 'craft')]).toEqual([[], [], []]);
  });

  it('쉬지도 막지도 말라고 하면 쉬기와 수비 자세가 어긴 것이다. 반격 자세로 기다리는 것은 괜찮다', () => {
    expect(breaks('idle', () => REST)).toBe(true);
    expect([poses(swing, 'idle'), poses(skill, 'idle'), poses(eats, 'idle')]).toEqual([['guard'], ['guard'], ['guard']]);
  });

  it('덤비지 말라고 하면 무엇을 하든 맹공과 선공 자세가 어긴 것이다', () => {
    const rash: StanceId[] = ['assault', 'first'];
    expect([poses(swing, 'rash'), poses(skill, 'rash'), poses(eats, 'rash'), poses(rests, 'rash')]).toEqual([rash, rash, rash, rash]);
  });

  it('남을 따라 하지 말라고 하면 같은 자세를 잡은 사람이 모두 맞는다', () => {
    const { b, u } = told('alike', PARTY);
    const me = hero(b, 'warrior');
    const ev = still(b, { warrior: cast(me, 'roar', undefined, 1, 'guard'), rogue: hit(u, 'assault'), mage: does({ kind: 'rest' }, 'guard'), taoist: hit(u) });
    expect([caned(ev), stamped(ev, u)]).toEqual([['mage', 'warrior'], 0]);
  });

  it('두 자세로 둘씩 겹치면 넷이 모두 맞고, 모두 다르면 도장을 받는다', () => {
    const pairs = told('alike', PARTY);
    expect(caned(still(pairs.b, { warrior: hit(pairs.u), rogue: hit(pairs.u), mage: hit(pairs.u, 'counter'), taoist: hit(pairs.u, 'counter') }))).toEqual([...PARTY].sort());
    const { b, u } = told('alike', PARTY);
    const ev = still(b, { warrior: hit(u), rogue: hit(u, 'assault'), mage: hit(u, 'guard'), taoist: hit(u, 'counter') });
    expect([caned(ev), stamped(ev, u)]).toEqual([[], 1]);
  });

  it('혼자 남은 사람은 따라 할 남이 없다', () => {
    expect(poses(swing, 'alike')).toEqual([]);
  });

  it('어긴 사람만 회초리를 맞고, 한 사람이라도 어기면 도장은 없다', () => {
    const { b, u } = told('craft', PARTY);
    const ev = still(b, { warrior: hit(u), rogue: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([caned(ev), damage(ev, hero(b, 'mage')).length, stamped(ev, u), u.mem.gauge]).toEqual([['mage'], 1, 0, 0]);
    expect(PARTY.filter((c) => c !== 'mage').flatMap((c) => damage(ev, hero(b, c)))).toEqual([]);
  });

  it('회초리는 모두가 움직인 뒤에 정해진 힘으로 때린다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    const me = hero(b, 'warrior');
    u.atk = 1_000;
    const want = (blow(b, u, me, 'normal') / 1_000) * u.atk * MOB_SKILLS[d.cane].power;
    const ev = still(b, { warrior: cast(me, 'roar'), mage: hit(u) });
    expect(at(ev, { t: 'mobskill', skill: d.cane })).toBeGreaterThan(at(ev, { t: 'act', uid: 'mage' }));
    // 호령한 사람은 그만큼 덜 다친다
    expect(near(sum(damage(ev, me)), want * STATUSES.taunt.takes)).toBe(true);
  });

  it('못 쓰게 된 기술 대신 그냥 쳤으면 기술을 쓴 것이 아니다', () => {
    const { b, u } = told('craft', ['warrior']);
    const order = cast(hero(b, 'warrior'), 'pierce', u);
    hero(b, 'warrior').mp = 0;
    expect(caned(still(b, { warrior: order }))).toEqual([]);
  });

  it('합격기는 기술이라, 함께 나선 두 사람이 모두 어긴 것이다', () => {
    const { b, u } = told('craft', ['warrior', 'rogue', 'mage']);
    b.momentum = 100;
    const ev = still(b, { warrior: combo(u), rogue: hit(u), mage: hit(u) });
    expect([all(ev, 'combo').length, caned(ev)]).toEqual([1, ['mage', 'warrior']]);
  });

  it('합격기에 나선 두 사람은 저마다 잡은 자세로 본다. 짝은 쉬기로 했어도 쉰 것이 아니다', () => {
    const caught = (ban: BanId, mine: StanceId, mate: StanceId): string[] => {
      const { b, u } = told(ban, ['warrior', 'mage']);
      b.momentum = 100;
      const ev = still(b, { warrior: combo(u, mine), mage: does({ kind: 'rest' }, mate) });
      expect(all(ev, 'combo')).toHaveLength(1);
      return caned(ev);
    };
    expect([caught('idle', 'normal', 'normal'), caught('idle', 'normal', 'guard'), caught('idle', 'guard', 'normal')]).toEqual([[], ['mage'], ['warrior']]);
    expect([caught('rash', 'normal', 'counter'), caught('rash', 'normal', 'first'), caught('rash', 'assault', 'normal')]).toEqual([[], ['mage'], ['warrior']]);
    expect([caught('alike', 'assault', 'assault'), caught('alike', 'assault', 'normal')]).toEqual([['mage', 'warrior'], []]);
  });

  it('굳거나 홀려 아무것도 하지 못한 사람은 세지 않는다', () => {
    for (const s of ['stun', 'charm'] as const) {
      for (const ban of ['craft', 'idle', 'alike'] as const) {
        const { b, u } = told(ban, ['warrior', 'mage']);
        const me = hero(b, 'warrior');
        me.status[s] = 1;
        const ev = still(b, { warrior: ban === 'craft' ? cast(me, 'pierce', u) : REST, mage: hit(u) });
        expect([caned(ev), stamped(ev, u)], `${s} ${ban}`).toEqual([[], 1]);
      }
    }
  });

  it('아무도 움직이지 못한 턴에는 벌도 도장도 없다', () => {
    const { b, u } = told('idle', ['warrior', 'mage']);
    for (const c of ['warrior', 'mage'] as const) hero(b, c).status.stun = 1;
    expect(used(still(b), u)).toEqual([]);
  });

  it('선생이 굳은 턴에는 벌도 도장도 없다', () => {
    for (const order of [keep, () => ({})]) {
      const { b, u } = told('idle', ['warrior', 'mage']);
      u.status.stun = 1;
      const ev = still(b, order(u));
      expect([used(ev, u), u.mem.gauge, banOf(u) !== undefined]).toEqual([[], 0, true]);
    }
  });

  it('턴 도중에 마비시켜도 벌을 주지 못한다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    const ev = still(b, { warrior: hit(u), mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), used(ev, u)]).toEqual([[u.uid], []]);
  });

  it('어겨도 모은 도장은 줄지 않는다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    still(b, keep(u));
    expect(u.mem.gauge).toBe(1);
    for (let i = 0; i < 4; i++) expect(caned(still(b, sin(b, u))).length).toBeGreaterThan(0);
    expect(u.mem.gauge).toBe(1);
    still(b, keep(u));
    expect(u.mem.gauge).toBe(2);
  });

  it('도장이 다 모이면 정해진 턴 동안 무너져 차를 마시고, 일어나면 도장을 처음부터 모은다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    const me = hero(b, 'warrior');
    const usual = blow(b, me, u, 'normal');
    for (let i = 1; i < d.marks; i++) expect(marks(still(b, keep(u)), 'broken')).toEqual([]);
    expect(marks(still(b, keep(u)), 'broken')).toEqual([u.uid]);
    for (let i = 0; i < d.rests; i++) {
      expect([has(u, 'broken'), plan(u), u.tell?.text], `${i}턴`).toEqual([true, 'idle', d.down]);
      expect(blow(b, me, u, 'normal') / usual).toBeCloseTo(STATUSES.broken.takes);
      // 차를 마시는 동안에는 무엇을 해도 벌도 도장도 없다
      expect(used(turn(b, i === 0 ? {} : keep(u)), u)).toEqual([]);
    }
    expect([has(u, 'broken'), u.mem.gauge, banOf(u) !== undefined]).toEqual([false, 0, true]);
    still(b, keep(u));
    expect(u.mem.gauge).toBe(1);
  });

  it('턴 도중에 쓰러지면 벌도 도장도 없이 끝난다', () => {
    const { b, u } = told('craft', ['warrior']);
    u.hp = 1;
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'pierce', u) });
    expect([b.over, used(ev, u)]).toEqual(['win', []]);
  });

  it('회초리에 마지막 사람이 쓰러지면 진다', () => {
    const { b, u } = told('craft', ['warrior']);
    const me = hero(b, 'warrior');
    Object.assign(u, { atk: 1e7 });
    const ev = still(b, { warrior: cast(me, 'pierce', u) });
    expect([fell(ev, me), b.over]).toEqual([true, 'lose']);
  });

  it('움직이기 전에 쓰러진 사람은 세지 않는다', () => {
    const { b, u } = told('alike', ['warrior', 'mage']);
    Object.assign(hero(b, 'warrior'), { hp: 1, spd: 0 });
    Object.assign(quick(will(u, 'legslap', 'warrior')), { atk: 1_000 });
    const ev = turn(b, { warrior: hit(u), mage: hit(u) });
    expect([fell(ev, hero(b, 'warrior')), caned(ev), stamped(ev, u)]).toEqual([true, [], 1]);
  });

  it('어긴 사람이 그 턴에 쓰러졌어도 어긴 것이라 도장은 없다', () => {
    const { b, u } = told('craft', ['warrior', 'mage']);
    const me = quick(hero(b, 'warrior'));
    me.hp = 1;
    Object.assign(will(u, 'legslap', 'warrior'), { atk: 1_000, spd: 500 });
    // 체력을 거는 기술은 막혀서 기본 공격이 되므로, 마력만 드는 기술로 어긴다
    const ev = turn(b, { warrior: cast(me, 'roar'), mage: hit(u) });
    expect([fell(ev, me), stamped(ev, u)]).toEqual([true, 0]);
  });

  it('남과 같은 자세로 움직였으면, 그 남이 쓰러졌어도 어긴 것이다', () => {
    const { b, u } = told('alike', ['warrior', 'mage']);
    const me = quick(hero(b, 'warrior'));
    me.hp = 1;
    Object.assign(will(u, 'legslap', 'warrior'), { atk: 1_000, spd: 500 });
    const ev = turn(b, { warrior: hit(u), mage: hit(u) });
    expect([fell(ev, me), caned(ev), stamped(ev, u)]).toEqual([true, ['mage'], 0]);
  });

  it('쓰러졌다 일어난 사람은 움직일 때 잡았던 자세로 본다', () => {
    const { b, u } = told('alike', ['warrior', 'rogue', 'taoist']);
    const me = quick(hero(b, 'warrior'));
    me.hp = 1;
    Object.assign(will(u, 'legslap', 'warrior'), { atk: 1_000, spd: 500 });
    // 셋이 잡은 자세는 모두 다르다
    const ev = turn(b, { warrior: hit(u, 'assault'), rogue: hit(u), taoist: cast(hero(b, 'taoist'), 'revive', me, 1, 'guard') });
    expect([fell(ev, me), all(ev, 'revive').length]).toEqual([true, 1]);
    expect(caned(ev)).toEqual([]);
  });

  it('금강불괴를 건 턴에는 어겨도 다치지 않는다', () => {
    const { b, u } = told('rash', ['warrior', 'taoist']);
    const ev = still(b, { warrior: hit(u, 'assault'), taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect([caned(ev), damage(ev, hero(b, 'warrior'))]).toEqual([['warrior'], []]);
  });

  it('회초리도 적의 기술이라 먹물 벼루가 지운다', () => {
    const { b } = told('craft', ['warrior']);
    const me = Object.assign(hero(b, 'warrior'), { charm: 'inkstone' as const });
    const ev = still(b, { warrior: cast(me, 'roar') });
    expect([caned(ev), damage(ev, me)]).toEqual([['warrior'], []]);
  });
});

describe('폭포를 오르는 왕', () => {
  const d = rule('carpking', 'climb');
  type Orders = Partial<Record<ClassId, Order>>;
  /** 아무도 때리지 않아 이만큼 오른 왕 */
  const risen = (step: number, heroes: ClassId[] = ['warrior', 'mage']): { b: Battle; u: Unit } => {
    const b = hardy(court('carpking', heroes));
    for (let i = 0; i < step; i++) still(b);
    return { b, u: foe(b) };
  };
  const burns = (b: Battle, u: Unit): Orders => ({ mage: cast(quick(hero(b, 'mage')), 'fire', u) });
  /** 이만큼 오른 왕을 때린다. 떨어지는 문턱의 share배만큼 깎이도록 왕의 체력을 맞춘다 */
  const knock = (step: number, { share = 1, orders = burns, heroes }: { share?: number; orders?: (b: Battle, u: Unit) => Orders; heroes?: ClassId[] } = {}): { b: Battle; u: Unit; ev: BattleEvent[]; dealt: number[] } => {
    const play = (room?: number): { b: Battle; u: Unit; ev: BattleEvent[] } => {
      const { b, u } = risen(step, heroes);
      if (room) Object.assign(u, { hp: room, maxHp: room });
      return { b, u, ev: still(b, orders(b, u)) };
    };
    const dry = play();
    const dealt = damage(dry.ev, dry.u);
    return { ...play(Math.floor(sum(dealt) / (d.hold * share))), dealt };
  };
  /** 떨어지며 다친 피해 */
  const crash = (u: Unit, step: number): number => Math.round(u.maxHp * d.crash * step);
  /** 몇 턴 동안 무너져 아무것도 하지 않는지 */
  const lies = (b: Battle, u: Unit): number => {
    let n = 0;
    for (; has(u, 'broken'); n++) {
      expect([plan(u), u.tell?.text]).toEqual(['idle', d.down]);
      expect(used(turn(b), u)).toEqual([]);
    }
    return n;
  };
  /** 떨어뜨릴 수 있는 칸 가운데 날아오른 칸 */
  const HIGH = Array.from({ length: d.top - d.clear }, (_, i) => d.clear + i);

  it('턴이 끝날 때마다 한 칸 오르고, 정해진 칸부터 떠 있다', () => {
    const { b, u } = risen(0);
    expect([u.mem.gauge, has(u, 'aloft'), u.form]).toEqual([0, false, 0]);
    for (let step = 1; step < d.top; step++) {
      const ev = still(b);
      expect(all(ev, 'gauge').map((e) => [e.now, e.up])).toEqual([[step, true]]);
      expect([has(u, 'aloft'), u.form > 0], `${step}칸`).toEqual([step >= d.clear, step >= d.clear]);
    }
  });

  it('용이 되기 바로 앞 칸에서는 모습이 다르고 조심하라고 알린다', () => {
    const [low, high] = [risen(d.top - 2).u, risen(d.top - 1).u];
    expect([low.tell?.tone, high.tell?.tone, low.form === high.form]).toEqual(['info', 'warn', false]);
  });

  it('떠 있으면 가까운 공격은 닿지 않고 멀리서 치는 것만 닿는다', () => {
    const swings = (step: number): number => {
      const { b, u } = risen(step);
      return damage(still(b, { warrior: hit(u) }), u).length;
    };
    expect([swings(d.clear - 1), ...HIGH.map(swings)]).toEqual([1, ...HIGH.map(() => 0)]);
    const { b, u } = risen(d.clear);
    expect(damage(still(b, burns(b, u)), u)).toHaveLength(1);
  });

  it('떠 있어도 왕은 가까이서 때린다', () => {
    const { b, u } = risen(d.clear);
    expect(prey(turn(b, (will(u, 'finslap'), {})), u)).toEqual(['warrior']);
  });

  it('한 턴에 문턱만큼 깎이면 떨어지고, 조금이라도 모자라면 계속 오른다', () => {
    for (const step of HIGH) {
      const down = knock(step);
      expect([down.u.mem.gauge, has(down.u, 'aloft'), down.u.form], `${step}칸`).toEqual([0, false, 0]);
      const up = knock(step, { share: 0.995 });
      expect([up.u.mem.gauge, damage(up.ev, up.u).length], `${step}칸`).toEqual([step + 1, 1]);
    }
  });

  it('한 턴에 여럿이 때린 것은 더하고, 지난 턴에 때린 것은 더하지 않는다', () => {
    const heroes: ClassId[] = ['mage', 'taoist'];
    const orders = (b: Battle, u: Unit): Orders => ({ ...burns(b, u), taoist: cast(hero(b, 'taoist'), 'judge', u) });
    const both = knock(d.clear, { orders, heroes });
    expect(both.dealt.length).toBeGreaterThan(1);
    expect(both.u.mem.gauge).toBe(0);
    const { b, u } = knock(d.clear, { share: 0.8 });
    hero(b, 'mage').cooldown = {};
    const ev = still(b, burns(b, u));
    expect([damage(ev, u).length, u.mem.gauge]).toEqual([1, d.clear + 2]);
  });

  it('높은 데서 떨어질수록 크게 다치고 오래 뒤집혀 있다', () => {
    for (const step of HIGH) {
      const { b, u, ev, dealt } = knock(step);
      expect(damage(ev, u), `${step}칸`).toEqual([...dealt, crash(u, step)]);
      expect([marks(ev, 'broken'), lies(b, u)], `${step}칸`).toEqual([[u.uid], d.flips[step]]);
      // 일어나면 바닥에서 다시 오른다
      expect([u.mem.gauge, plan(u) === 'idle']).toEqual([0, false]);
      still(b);
      expect(u.mem.gauge).toBe(1);
    }
  });

  it('첫 칸에서는 떨어지며 한 칸만큼만 더 다친다', () => {
    const { u, ev, dealt } = knock(1);
    expect(all(ev, 'gauge')[0]).toMatchObject({ now: 0, up: false });
    expect(damage(ev, u)).toEqual([...dealt, crash(u, 1)]);
  });

  it('첫 칸에서는 떨어지기만 한다. 무너지지 않아 하려던 일을 그대로 하되, 그 턴에는 오르지 못한다', () => {
    const room = knock(1).u.maxHp;
    const { b, u } = risen(1);
    Object.assign(will(u, 'finslap'), { hp: room, maxHp: room });
    const ev = turn(b, burns(b, u));
    expect([all(ev, 'gauge').map((e) => e.now), marks(ev, 'broken'), used(ev, u)]).toEqual([[0], [], ['finslap']]);
  });

  it('바닥에서는 아무리 크게 맞아도 떨어질 것이 없다', () => {
    const { u, ev, dealt } = knock(0, { share: 4 });
    expect([damage(ev, u), marks(ev, 'broken'), u.mem.gauge]).toEqual([dealt, [], 1]);
  });

  it('떨어지면 하려던 일을 하지 못하고, 뒤이어 가까이서 때리면 무너진 만큼 더 다친다', () => {
    const { b, u } = risen(d.clear);
    const me = hero(b, 'warrior');
    const usual = (blow(b, me, will(u, 'finslap'), 'normal') * me.atk) / 1_000;
    const room = knock(d.clear).u.maxHp;
    Object.assign(u, { hp: room, maxHp: room, spd: 1 });
    const ev = turn(b, { ...burns(b, u), warrior: hit(u) });
    expect([used(ev, u), marks(ev, 'broken')]).toEqual([[], [u.uid]]);
    expect(near(damage(ev, u, 'hit').at(-1)!, usual * STATUSES.broken.takes)).toBe(true);
  });

  it('여러 번 때리는 기술과 합격기에도 한 번만 떨어진다', () => {
    const heroes: ClassId[] = ['rogue', 'mage'];
    const { ev, u, dealt } = knock(d.clear, {
      heroes, share: 2,
      orders: (b, x) => ((b.momentum = 100), { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage', target: x.uid }) }),
    });
    expect(dealt.length).toBeGreaterThan(1);
    expect([damage(ev, u).filter((n) => n === crash(u, d.clear)).length, marks(ev, 'broken').length]).toEqual([1, 1]);
  });

  it('되받아친 것으로도 떨어진다', () => {
    const { b, u } = risen(d.top - 1, ['warrior']);
    const me = hero(b, 'warrior');
    const room = Math.floor((blow(b, me, will(u, 'finslap'), 'counter') * me.atk) / 1_000 / d.hold);
    Object.assign(u, { hp: room, maxHp: room });
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([all(ev, 'melee').some((e) => e.counter), marks(ev, 'broken'), u.mem.gauge]).toEqual([true, [u.uid], 0]);
  });

  it('턴 끝에 떨어진 별에 맞아도 떨어지고, 그 턴에는 오르지 못한다', () => {
    const step = d.clear + 1;
    const star = (room?: number): { b: Battle; u: Unit; ev: BattleEvent[] } => {
      const { b, u } = risen(d.clear);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      if (room) Object.assign(u, { hp: room, maxHp: room });
      return { b, u, ev: still(b) };
    };
    const dry = star();
    const { b, u, ev } = star(Math.floor(sum(damage(dry.ev, dry.u)) / d.hold));
    expect([damage(ev, u).at(-1), u.mem.gauge]).toEqual([crash(u, step), 0]);
    expect(lies(b, u)).toBe(d.flips[step]);
  });

  it('독과 화상으로 깎인 것은 때린 것이 아니라 떨어뜨리지 못한다', () => {
    const { b, u } = risen(d.clear);
    Object.assign(u.status, { poison: 2 });
    u.sting.poison = u.maxHp * d.hold * 2;
    const ev = still(b);
    expect([damage(ev, u, 'poison').length, u.mem.gauge]).toEqual([1, d.clear + 1]);
  });

  it('떨어지는 피해로도 쓰러진다', () => {
    const { b, u } = risen(d.top - 1);
    const room = knock(d.top - 1).u.maxHp;
    Object.assign(u, { maxHp: room, hp: Math.ceil(room * d.hold) + 2 });
    const ev = still(b, burns(b, u));
    expect([damage(ev, u).length, marks(ev, 'broken'), fell(ev, u), b.over]).toEqual([2, [], true, 'win']);
  });

  it('굳은 턴에는 오르지 못하고, 오른 칸은 그대로다', () => {
    for (const step of [0, 1, d.clear, d.top - 1]) {
      const { b, u } = risen(step);
      u.status.stun = 1;
      still(b);
      expect([u.mem.gauge, has(u, 'aloft')], `${step}칸`).toEqual([step, step >= d.clear]);
      still(b);
      expect(u.mem.gauge).toBe(step + 1);
    }
  });

  it('굳은 턴에도 크게 때리면 떨어진다', () => {
    const { b, u } = knock(d.clear, { orders: (b, x) => ((x.status.stun = 1), burns(b, x)) });
    expect([u.mem.gauge, lies(b, u)]).toEqual([0, d.flips[d.clear]]);
  });

  it('마지막 칸에서 떨어지면 용이 되지 못한다', () => {
    const { b, u, ev } = knock(d.top - 1);
    expect(all(ev, 'gauge').map((e) => e.now)).toEqual([0]);
    expect(lies(b, u)).toBe(d.flips[d.top - 1]);
    expect(Object.keys(d.storms)).not.toContain(plan(u));
  });

  it('끝까지 오르면 용이 되어, 정해진 턴 동안 두 기술만 쓰고 지쳐 무너진다', () => {
    const { b, u } = risen(d.top);
    const roars: string[] = [];
    let n = 0;
    for (; !has(u, 'broken') && n < 20; n++) {
      expect([u.mem.gauge, u.tell?.tone]).toEqual([d.top, 'warn']);
      roars.push(...used(turn(b), u));
    }
    expect([n, roars.length]).toEqual([d.reign, d.reign]);
    expect(roars.filter((s) => !Object.keys(d.storms).includes(s))).toEqual([]);
    expect([lies(b, u), u.mem.gauge, u.form]).toEqual([d.spent, 0, 0]);
    still(b);
    expect(u.mem.gauge).toBe(1);
  });

  it('용이 되어 굳은 턴에는 날뛰지 못한다', () => {
    const { b, u } = risen(d.top);
    expect(Object.keys(d.storms)).toContain(plan(u));
    const ev = still(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), used(ev, u)]).toEqual([[u.uid], []]);
  });

  it('용일 때만 정해진 몫만큼 더 아프게 때린다', () => {
    const bites = ({ b, u }: { b: Battle; u: Unit }): number => blow(b, u, hero(b, 'warrior'), 'normal');
    const usual = bites(risen(0));
    const dragon = risen(d.top);
    expect([bites(risen(d.top - 1)) / usual, bites(dragon) / usual]).toEqual([1, expect.closeTo(1 + d.fattens)]);
    for (let i = 0; i < d.reign + d.spent; i++) still(dragon.b);
    expect(bites(dragon) / usual).toBeCloseTo(1);
  });

  it('용일 때는 가까운 공격이 닿고, 아무리 크게 맞아도 떨어지지 않는다', () => {
    const { b, u, ev, dealt } = knock(d.top, { share: 2, orders: (b, x) => ({ ...burns(b, x), warrior: hit(x) }) });
    expect(dealt).toHaveLength(2);
    expect([damage(ev, u), marks(ev, 'broken'), u.mem.gauge]).toEqual([dealt, [], d.top]);
    expect([has(u, 'aloft'), b.over]).toEqual([false, null]);
  });
});

describe('한 사람하고만 겨루는 왕', () => {
  const d = rule('cranescholar', 'bout');
  const KING: KingId = 'cranescholar';
  /** 적힌 차례대로 움직이고 왕은 맨 나중에 움직인다. 빠르기가 운에 흔들려도 뒤집히지 않게 벌린다 */
  const ordered = (b: Battle, heroes: ClassId[]): { b: Battle; u: Unit } => {
    heroes.forEach((c, i) => (hero(b, c).spd = 900 - i * 200));
    foe(b).spd = 1;
    return { b: hardy(b), u: foe(b) };
  };
  const ring = (heroes: ClassId[] = PARTY): { b: Battle; u: Unit } => ordered(court(KING, heroes, { alone: true }), heroes);
  const blocks = (ev: BattleEvent[], u: Unit): number => all(ev, 'block').filter((e) => e.uid === u.uid).length;
  /** 규칙이 멎은 왕을 똑같이 때린 피해. 무너져서 더 다친 몫은 도로 뺀다 */
  const usual = (c: ClassId, order: (b: Battle, u: Unit) => Order): number => {
    const { b, u } = ring([c]);
    u.status.broken = 2;
    return sum(damage(still(b, { [c]: order(b, u) }), u)) / STATUSES.broken.takes;
  };
  /** 정해진 판을 다 겨루어 절하고 있는 왕 */
  const bowing = (): { b: Battle; u: Unit } => {
    const { b, u } = ring();
    u.mem.gauge = d.bouts - 1;
    still(b, { warrior: hit(u) });
    return { b, u };
  };

  it('맨 먼저 때린 사람의 공격은 정해진 배로 듣고, 맞수라고 알린다', () => {
    const { b, u } = ring();
    const ev = still(b, { warrior: hit(u) });
    expect(near(sum(damage(ev, u)) / usual('warrior', (_, x) => hit(x)), d.honors)).toBe(true);
    expect([blocks(ev, u), used(ev, u), all(ev, 'damage').map((e) => e.edge)]).toEqual([0, [], ['rival']]);
  });

  it('맞수의 예상 피해는 실제와 같고, 방금 겨룬 사람의 예상 피해는 0이다', () => {
    const { b, u } = ring();
    const w = hero(b, 'warrior');
    const want = forecast(b, w, hit(u))!;
    expect(near(sum(damage(still(b, { warrior: hit(u) }), u)) / want, 1)).toBe(true);
    freeze(b);
    expect([forecast(b, w, hit(u)), forecast(b, hero(b, 'rogue'), hit(u))]).toEqual([0, expect.any(Number)]);
    expect(forecast(b, hero(b, 'rogue'), hit(u))).toBeGreaterThan(0);
  });

  it('나중에 때린 사람은 피해를 주지 못하고 되갚음을 당한다', () => {
    const { b, u } = ring();
    u.atk = 1_000;
    const ev = still(b, { warrior: hit(u), rogue: hit(u) });
    expect([damage(ev, u).length, blocks(ev, u), used(ev, u), prey(ev, u)]).toEqual([1, 1, [d.flow], ['rogue']]);
    expect(damage(ev, hero(b, 'warrior'))).toEqual([]);
    expect(near(sum(damage(ev, hero(b, 'rogue'))) / blow(b, u, hero(b, 'rogue')), MOB_SKILLS[d.flow].power)).toBe(true);
  });

  it('끼어든 사람마다 되갚고, 이어 친 사람에게도 한 번만 되갚는다', () => {
    const { b, u } = ring(['rogue', 'warrior', 'mage', 'taoist']);
    const ev = still(b, { rogue: hit(u), warrior: cast(hero(b, 'warrior'), 'double', u), mage: cast(hero(b, 'mage'), 'fire', u), taoist: hit(u) });
    expect([damage(ev, u).length, prey(ev, u), used(ev, u).length]).toEqual([1, ['warrior', 'mage', 'taoist'], 3]);
  });

  it('이어 치는 공격은 모두 맞수의 것으로 듣고, 한 판으로 친다', () => {
    const { b, u } = ring();
    const double = (x: Battle, to: Unit): Order => cast(hero(x, 'warrior'), 'double', to);
    const ev = still(b, { warrior: double(b, u) });
    expect(damage(ev, u).length).toBe(STATUSES.double.hits);
    expect(near(sum(damage(ev, u)) / usual('warrior', double), d.honors)).toBe(true);
    expect([blocks(ev, u), used(ev, u), u.mem.gauge]).toEqual([0, [], 1]);
  });

  it('분신이 따라 하는 것도 맞수의 것으로 듣는다', () => {
    const { b, u } = ring();
    hero(b, 'rogue').status.echo = 3;
    const ev = still(b, { rogue: cast(hero(b, 'rogue'), 'backstab', u) });
    expect([damage(ev, u).length, used(ev, u)]).toEqual([2, []]);
  });

  it('모두를 때리는 기술로 끼어들면 왕에게만 막히고 곁의 적은 다친다', () => {
    const { b, u } = ordered(tough(stage({ heroes: ['warrior', 'mage'], mobs: [KING, 'strider'], boss: KING })), ['warrior', 'mage']);
    const ev = still(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'thunder') });
    expect([damage(ev, u).length, damage(ev, foe(b, 1)).length, prey(ev, u)]).toEqual([1, 1, ['mage']]);
  });

  it('모두를 때리는 기술로 맨 먼저 나서도 맞수다', () => {
    const { b, u } = ring(['mage', 'warrior']);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder'), warrior: hit(u) });
    expect([damage(ev, u).length, prey(ev, u)]).toEqual([1, ['warrior']]);
  });

  it('곁의 적만 때린 사람은 맞수가 아니다', () => {
    const { b, u } = ordered(tough(stage({ heroes: ['warrior', 'mage'], mobs: [KING, 'strider'], boss: KING })), ['warrior', 'mage']);
    const ev = still(b, { warrior: hit(foe(b, 1)), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([damage(ev, u).length, used(ev, u), u.mem.gauge]).toEqual([1, [], 1]);
  });

  it('끼어든 기술은 상태도 걸지 못한다', () => {
    const { b, u } = ring();
    const ev = still(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'frost', u), taoist: cast(hero(b, 'taoist'), 'judge', u) });
    expect([damage(ev, u).length, marks(ev, 'frost'), marks(ev, 'broken')]).toEqual([1, [], []]);
  });

  it('때리지 않고 상태만 거는 것과 고치는 것은 끼어든 것이 아니다', () => {
    const { b, u } = ring();
    const ev = still(b, { warrior: hit(u), taoist: cast(hero(b, 'taoist'), 'curse', u) });
    expect([marks(ev, 'curse'), used(ev, u), u.mem.gauge]).toEqual([[u.uid], [], 1]);
  });

  it('합격기는 맨 먼저 써도 끼어든 것이라 막히고 되갚음을 당한다', () => {
    const { b, u } = ring();
    b.momentum = 100;
    u.mem.gauge = 1;
    const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([all(ev, 'combo').length, damage(ev, u), used(ev, u), u.mem.gauge]).toEqual([1, [], [d.flow], 0]);
  });

  it('합격기가 막힌 뒤에도 다른 사람이 맞수로 나선다', () => {
    const { b, u } = ring();
    b.momentum = 100;
    const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }), mage: hit(u) });
    expect([damage(ev, u).length, u.mem.gauge]).toEqual([1, 0]);
  });

  it('때리지 않는 합격기는 끼어든 것이 아니다', () => {
    const { b, u } = ring();
    b.momentum = 100;
    const ev = still(b, { rogue: hit(u), warrior: does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' }) });
    expect([all(ev, 'combo').length, damage(ev, u).length, used(ev, u), u.mem.gauge]).toEqual([1, 1, [], 1]);
  });

  it('방금 겨룬 사람은 다음 턴에 받아 주지 않고, 한 턴 거르면 다시 받아 준다', () => {
    const { b, u } = ring();
    still(b, { warrior: hit(u) });
    const ev = still(b, { warrior: hit(u) });
    expect([damage(ev, u), prey(ev, u), u.mem.gauge]).toEqual([[], ['warrior'], 0]);
    expect(damage(still(b, { warrior: hit(u) }), u).length).toBe(1);
  });

  it('방금 겨룬 사람이 막힌 뒤에 나선 다른 사람은 맞수가 되지만, 판은 0이 된다', () => {
    const { b, u } = ring();
    still(b, { warrior: hit(u) });
    const ev = still(b, { warrior: hit(u), rogue: hit(u) });
    expect([damage(ev, u).length, prey(ev, u), u.mem.gauge]).toEqual([1, ['warrior'], 0]);
  });

  it('혼자 남았으면 방금 겨룬 사람도 이어서 겨뤄 준다', () => {
    for (const heroes of [['warrior'], ['warrior', 'mage']] as ClassId[][]) {
      const { b, u } = ring(heroes);
      still(b, { warrior: hit(u) });
      if (heroes.length > 1) hero(b, 'mage').hp = 0;
      const ev = still(b, { warrior: hit(u) });
      expect([damage(ev, u).length, used(ev, u), u.mem.gauge], heroes.join()).toEqual([1, [], 2]);
    }
  });

  it('한 사람하고만 겨룬 턴이 정해진 수만큼 쌓이면 절하며 무너지고, 일어나면 처음부터다', () => {
    const { b, u } = ring();
    for (let i = 0; i < d.bouts; i++) {
      expect([u.mem.gauge, has(u, 'broken')]).toEqual([i, false]);
      const ev = still(b, { [PARTY[i % 2]!]: hit(u) });
      expect(marks(ev, 'broken')).toEqual(i === d.bouts - 1 ? [u.uid] : []);
    }
    for (let i = 0; i < d.bows; i++) {
      expect([has(u, 'broken'), u.tell?.text]).toEqual([true, d.down]);
      expect([used(turn(b), u), u.stance]).toEqual([[], 'normal']);
    }
    expect([has(u, 'broken'), u.mem.gauge]).toEqual([false, 0]);
  });

  it('누가 끼어들면 판이 0이 되고, 아무도 때리지 않으면 그대로다', () => {
    const { b, u } = ring();
    still(b, { warrior: hit(u) });
    still(b);
    expect(u.mem.gauge).toBe(1);
    still(b, { rogue: hit(u), mage: hit(u) });
    expect(u.mem.gauge).toBe(0);
    // 끼어든 턴이 지나면 다시 쌓인다
    still(b, { warrior: hit(u) });
    expect(u.mem.gauge).toBe(1);
  });

  it('무너져 있는 동안에는 누구나 때리고, 맞수의 배율도 없다', () => {
    const { b, u } = bowing();
    const ev = turn(b, { warrior: hit(u), rogue: hit(u), mage: cast(hero(b, 'mage'), 'fire', u), taoist: hit(u) });
    expect([damage(ev, u).length, blocks(ev, u), used(ev, u)]).toEqual([4, 0, []]);
    expect(near(damage(ev, u)[0]! / STATUSES.broken.takes / usual('warrior', (_, x) => hit(x)), 1)).toBe(true);
  });

  it('무너져 있는 동안에는 합격기도 듣는다', () => {
    const { b, u } = bowing();
    b.momentum = 100;
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([damage(ev, u).length, used(ev, u)]).toEqual([1, []]);
  });

  it('무너진 동안 때린 사람도 일어나자마자 겨룬다', () => {
    const { b, u } = bowing();
    for (let i = 0; i < d.bows; i++) turn(b, { warrior: hit(u) });
    expect(has(u, 'broken')).toBe(false);
    expect(damage(still(b, { warrior: hit(u) }), u).length).toBe(1);
  });

  it('천벌로 무너져도 그동안 규칙이 멎는다', () => {
    const { b, u } = ring(['taoist', 'warrior', 'rogue']);
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'judge', u), warrior: hit(u), rogue: hit(u) });
    expect([damage(ev, u).length, used(ev, u)]).toEqual([3, []]);
  });

  it('굳은 왕은 사람을 가리지 못한다. 누구든 그냥 때리고, 크게 듣지도 되갚음을 당하지도 않는다', () => {
    const { b, u } = ring();
    u.status.stun = 1;
    const ev = turn(b, { warrior: hit(u), rogue: hit(u) });
    expect([damage(ev, u).length, blocks(ev, u), used(ev, u)]).toEqual([2, 0, []]);
    expect(near(damage(ev, u)[0]! / usual('warrior', (_, x) => hit(x)), 1)).toBe(true);
  });

  it('맞수가 정해진 뒤에 굳으면 그 뒤에 끼어든 공격도 들어가고, 판은 쌓이지 않는다', () => {
    const { b, u } = ordered(court(KING, ['warrior', 'mage', 'rogue'], { alone: true }), ['warrior', 'mage', 'rogue']);
    u.mem.gauge = d.bouts - 1;
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'shock', u), rogue: hit(u) });
    expect([marks(ev, 'stun'), damage(ev, u).length, blocks(ev, u), used(ev, u)]).toEqual([[u.uid], 2, 0, []]);
    expect([u.mem.gauge, u.mem.down ?? 0]).toEqual([d.bouts - 1, 0]);
  });

  it('독과 화상은 겨루는 것이 아니라 그대로 들어간다', () => {
    /** 맞수가 있거나 없는 턴에 독과 화상으로 다친 만큼 */
    const ticks = (orders: (u: Unit) => Partial<Record<ClassId, Order>>): number[][] => {
      const { b, u } = ring();
      Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 900, poison: 900 } });
      const ev = still(b, orders(u));
      expect([used(ev, u), blocks(ev, u)]).toEqual([[], 0]);
      return [damage(ev, u, 'burn'), damage(ev, u, 'poison'), [u.mem.gauge!]];
    };
    const [burn, poison] = ticks(() => ({}));
    expect([burn!.length, poison!.length]).toEqual([1, 1]);
    expect(ticks(() => ({}))).toEqual([burn, poison, [0]]);
    expect(ticks((u) => ({ warrior: hit(u) }))).toEqual([burn, poison, [1]]);
  });

  it('별똥별은 맞수가 있든 없든 그대로 들어가고, 배율도 되갚음도 판도 없다', () => {
    /** 별을 부른 다음 턴에 별로 다친 만큼 */
    const star = (after: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>): { n: number; gauge: number; back: string[] } => {
      const { b, u } = ring(['mage', 'warrior', 'rogue']);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      const ev = still(b, after(b, u));
      return { n: damage(ev, u).at(-1)!, gauge: u.mem.gauge!, back: used(ev, u) };
    };
    const lone = star(() => ({}));
    const fought = star((_, u) => ({ warrior: hit(u) }));
    const fallen = star((_, u) => ((u.status.broken = 2), {}));
    expect([lone.gauge, lone.back, fought.gauge, fought.back]).toEqual([0, [], 1, []]);
    expect([near(fought.n / lone.n, 1), near(fallen.n / STATUSES.broken.takes / lone.n, 1)]).toEqual([true, true]);
  });

  it('인과응보로 다치는 것은 끼어든 것이 아니고, 맞수의 배율도 없다', () => {
    /** 고친 만큼에 견준 인과응보의 피해 */
    const karma = (fights: boolean): number => {
      const { b, u } = ring(['warrior', 'taoist', 'mage']);
      hero(b, 'taoist').arts = ['karma'];
      hero(b, 'mage').hp = 10;
      const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'mage')), ...(fights ? { warrior: hit(u) } : {}) });
      expect([damage(ev, u).length, used(ev, u), blocks(ev, u), u.mem.gauge]).toEqual(fights ? [2, [], 0, 1] : [1, [], 0, 0]);
      return damage(ev, u).at(-1)! / all(ev, 'heal').find((e) => e.uid === 'mage')!.amount;
    };
    expect(near(karma(true) / karma(false), 1)).toBe(true);
    // 배율이 붙었으면 고친 것보다 더 다친다
    expect(karma(false)).toBeLessThan(1);
  });

  it('왕은 맞수가 있으면 노리던 사람 대신 그 사람을 친다', () => {
    for (const c of PARTY) {
      const { b, u } = ring();
      will(u, 'reedthrust', c === 'warrior' ? 'mage' : 'warrior');
      expect(prey(turn(b, { [c]: hit(u) }), u), c).toEqual([c]);
    }
  });

  it('왕은 기본 공격으로도 뒷줄의 맞수를 친다', () => {
    for (const c of ['mage', 'taoist'] as const) {
      const { b, u } = ring();
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      expect(prey(turn(b, { [c]: hit(u) }), u), c).toEqual([c]);
    }
  });

  it('맞수가 따로 있거나 방금 겨룬 사람이 받아친 것은 흘려 내지만, 되갚지 않고 판도 깨지 않는다', () => {
    for (const how of ['other', 'past'] as const) {
      const { b, u } = ring();
      if (how === 'past') still(b, { warrior: hit(u) });
      const was = u.mem.gauge!;
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
      // 맞수가 있어도 왕이 이 사람을 치게 한다
      hero(b, 'warrior').status.taunt = 2;
      const ev = turn(b, { warrior: hit(u, 'counter'), ...(how === 'other' ? { rogue: hit(u) } : {}) });
      expect(all(ev, 'melee').filter((e) => e.counter).length, how).toBe(1);
      expect([damage(ev, u).length, blocks(ev, u), used(ev, u), u.mem.gauge], how).toEqual(how === 'other' ? [1, 1, [], was + 1] : [0, 1, [], was]);
    }
  });

  it('되갚음에 쓰러진 사람이 있어도 다음 사람까지 되갚고 싸움이 이어진다', () => {
    const { b, u } = ring();
    u.atk = 1_000;
    hero(b, 'rogue').hp = 1;
    const ev = still(b, { warrior: hit(u), rogue: hit(u), mage: hit(u) });
    expect([fell(ev, hero(b, 'rogue')), prey(ev, u), b.over]).toEqual([true, ['rogue', 'mage'], null]);
  });

  it('무적인 사람은 끼어들어도 되갚음에 다치지 않는다', () => {
    const { b, u } = ring();
    u.atk = 1_000;
    hero(b, 'rogue').status.vajra = 2;
    const ev = still(b, { warrior: hit(u), rogue: hit(u) });
    expect([used(ev, u), damage(ev, hero(b, 'rogue'))]).toEqual([[d.flow], []]);
  });

  it('먹물 벼루는 되갚는 기술도 지워 막는다', () => {
    const { b, u } = ring();
    u.atk = 1_000;
    hero(b, 'rogue').charm = 'inkstone';
    expect(damage(still(b, { warrior: hit(u), rogue: hit(u) }), hero(b, 'rogue'))).toEqual([]);
  });

  it('맞수에게 쓰러지면 되갚지 않고 싸움이 끝난다', () => {
    const { b, u } = ring();
    u.hp = 1;
    const ev = still(b, { warrior: hit(u), rogue: hit(u) });
    expect([used(ev, u), b.over]).toEqual([[], 'win']);
  });
});

describe('때린 사람 수만큼 도는 물레를 탄 왕', () => {
  const d = rule('millotter', 'wheel');
  const blank = d.slots.findIndex((s) => !s.skill);
  const slot = (id: MobSkillId): number => d.slots.findIndex((s) => s.skill === id);
  /** 물레가 이 칸에 서 있는 싸움. 왕은 맨 나중에 움직인다 */
  const mill = (heroes: ClassId[] = PARTY, from = 0): { b: Battle; u: Unit } => {
    const b = hardy(court('millotter', heroes, { alone: true }));
    for (const c of heroes) hero(b, c).spd = 900;
    foe(b).spd = 1;
    foe(b).mem.gauge = from;
    return { b, u: foe(b) };
  };
  /** 앞의 n명이 왕을 때린다 */
  const first = (n: number, u: Unit): Partial<Record<ClassId, Order>> => Object.fromEntries(PARTY.slice(0, n).map((c) => [c, hit(u)]));

  it('첫 칸에서 시작해, 턴이 끝날 때 왕을 때린 사람 수만큼 돌고 그 칸의 일을 한다', () => {
    expect(foe(court('millotter', PARTY, { alone: true })).mem.gauge).toBe(0);
    for (let n = 0; n <= PARTY.length; n++) {
      const { b, u } = mill();
      const ev = still(b, first(n, u));
      expect([u.mem.gauge, used(ev, u)], `${n}명`).toEqual([n, [d.slots[n]!.skill]]);
    }
  });

  it('아무도 때리지 않으면 그 자리에서 그 칸의 일을 또 한다', () => {
    const { b, u } = mill(PARTY, 1);
    for (let i = 0; i < 2; i++) expect([used(still(b), u), u.mem.gauge]).toEqual([[d.slots[1]!.skill], 1]);
  });

  it('제 차례에 하는 일과 따로, 모두가 움직인 뒤에 칸의 일이 벌어진다', () => {
    const { b, u } = mill();
    will(u, 'malletblow');
    const ev = turn(b, first(1, u));
    expect(used(ev, u)).toEqual(['malletblow', d.slots[1]!.skill]);
    expect(at(ev, { t: 'mobskill', skill: d.slots[1]!.skill })).toBeGreaterThan(ev.map((e) => e.t).lastIndexOf('melee'));
  });

  it('한 사람이 여러 번 때려도 하나로 센다', () => {
    const { b, u } = mill();
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([damage(ev, u).length, u.mem.gauge]).toEqual([STATUSES.double.hits, 1]);
  });

  it('때리는 합격기는 두 사람이 때린 것으로 세고, 때리지 않는 합격기는 세지 않는다', () => {
    for (const [combo, mate, n] of [['cross', 'rogue', 2], ['bulwark', 'taoist', 0]] as const) {
      const { b, u } = mill();
      b.momentum = 100;
      const ev = still(b, { warrior: does({ kind: 'combo', combo, mate, target: u.uid }) });
      expect([all(ev, 'combo').length, u.mem.gauge], combo).toEqual([1, n]);
    }
  });

  it('모두를 때리는 기술도 왕을 맞히면 한 사람으로 센다', () => {
    const { b, u } = mill();
    still(b, { mage: cast(hero(b, 'mage'), 'thunder'), warrior: cast(hero(b, 'warrior'), 'quake') });
    expect(u.mem.gauge).toBe(2);
  });

  it('곁의 적만 때린 사람은 세지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['millotter', 'pondsnail'], boss: 'millotter' })));
    still(b, { warrior: hit(foe(b)), mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    expect(foe(b).mem.gauge).toBe(1);
  });

  it('반격으로 되받아친 사람도 센다', () => {
    const { b, u } = mill();
    will(u, 'malletblow', 'warrior');
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([all(ev, 'melee').filter((e) => e.counter).length, u.mem.gauge]).toEqual([1, 1]);
  });

  it('독과 화상은 사람이 때린 것이 아니라 세지 않는다', () => {
    const { b, u } = mill();
    Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 900, poison: 900 } });
    expect([damage(still(b), u).length, u.mem.gauge]).toEqual([2, 0]);
  });

  it('별똥별이 떨어지는 턴에도 명령판이 센 사람 수만큼 돈다', () => {
    const { b, u } = mill();
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(u.mem.gauge).toBe(0);
    const given = Object.fromEntries(PARTY.map((c) => [c, REST]));
    const want = turned(u, d, strikers(b, u, given).length);
    expect([damage(still(b), u).length, u.mem.gauge]).toEqual([1, want]);
  });

  it('인과응보가 왕에게 들어가는 턴에도 명령판이 센 사람 수만큼 돈다', () => {
    const { b, u } = mill();
    const t = hero(b, 'taoist');
    t.arts = ['karma'];
    hero(b, 'warrior').hp = 10;
    const heal = cast(t, 'heal', hero(b, 'warrior'));
    const want = turned(u, d, strikers(b, u, { ...Object.fromEntries(PARTY.map((c) => [c, REST])), taoist: heal }).length);
    expect([damage(still(b, { taoist: heal }), u).length, u.mem.gauge]).toEqual([1, want]);
  });

  it('빗나가거나 막힌 공격은 세지 않는다', () => {
    const { b, u } = mill();
    u.evade = 9;
    expect([all(still(b, { warrior: hit(u) }), 'miss').length, u.mem.gauge]).toEqual([1, 0]);
    Object.assign(u, { evade: 0, status: { vajra: 2 } });
    expect([all(still(b, { warrior: hit(u) }), 'block').length, u.mem.gauge]).toEqual([1, 0]);
  });

  it('때리지 않고 상태만 건 사람은 세지 않는다', () => {
    const { b, u } = mill();
    still(b, { taoist: cast(hero(b, 'taoist'), 'curse', u) });
    expect([has(u, 'curse'), u.mem.gauge]).toEqual([true, 0]);
  });

  it('빈칸을 지나쳐 돌면 떨어지지 않고 첫 칸부터 이어 센다', () => {
    const { b, u } = mill(PARTY, blank - 1);
    const ev = still(b, first(2, u));
    expect([u.mem.gauge, used(ev, u), marks(ev, 'broken')]).toEqual([0, [d.slots[0]!.skill], []]);
  });

  it('빈칸에 멈추면 굴러떨어져 정해진 턴 동안 무너지고, 그동안 물레도 멎고, 첫 칸에서 다시 시작한다', () => {
    const { b, u } = mill(PARTY, blank - 1);
    const ev = still(b, first(1, u));
    expect([marks(ev, 'broken'), used(ev, u)]).toEqual([[u.uid], []]);
    for (let i = 0; i < d.falls; i++) {
      expect([has(u, 'broken'), u.tell?.text]).toEqual([true, d.down]);
      expect(used(turn(b, first(2, u)), u)).toEqual([]);
    }
    expect([has(u, 'broken'), u.mem.gauge]).toEqual([false, 0]);
    expect([used(still(b, first(1, u)), u), u.mem.gauge]).toEqual([[d.slots[1]!.skill], 1]);
  });

  it('굳은 턴에는 물레만 돌고 그 칸의 일은 벌어지지 않는다', () => {
    const { b, u } = mill();
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', u), warrior: hit(u), rogue: hit(u) });
    expect([marks(ev, 'stun'), used(ev, u), u.mem.gauge]).toEqual([[u.uid], [], 2]);
  });

  it('굳은 턴에도 빈칸이면 굴러떨어진다', () => {
    const { b, u } = mill(PARTY, blank - 1);
    u.status.stun = 1;
    expect(marks(turn(b, first(1, u)), 'broken')).toEqual([u.uid]);
  });

  it('방아는 한 사람을, 물벼락과 쌀겨와 맷돌은 모두를 정해진 힘으로 때린다', () => {
    for (const [id, many] of [['millpestle', false], ['sluice', true], ['branblow', true], ['grindstone', true]] as const) {
      const { b, u } = mill(PARTY, slot(id));
      u.atk = 1_000;
      const ev = still(b);
      const struck = prey(ev, u);
      expect([used(ev, u), struck.length], id).toEqual([[id], many ? PARTY.length : 1]);
      for (const uid of struck) {
        const x = living(b, 'ally').find((v) => v.uid === uid)!;
        // 금은 때린 뒤에 가므로, 견줄 때는 없던 것으로 본다
        delete x.status.cracked;
        expect(near(sum(damage(ev, x)) / blow(b, u, x, 'normal'), MOB_SKILLS[id].power), `${id} ${uid}`).toBe(true);
      }
    }
  });

  it('떡은 제 체력을 정해진 몫만큼 고친다', () => {
    const { b, u } = mill(PARTY, slot('eatcake'));
    u.hp = u.maxHp / 2;
    const got = all(still(b), 'heal').filter((e) => e.uid === u.uid).map((e) => e.amount);
    expect(near(sum(got), u.maxHp * MOB_SKILLS.eatcake.heal!, 0.01)).toBe(true);
  });

  it('쌀겨는 눈을 흐리게 하고 맷돌은 갑옷에 금을 낸다', () => {
    for (const [id, status] of [['branblow', 'sooty'], ['grindstone', 'cracked']] as const) {
      const { b } = mill(PARTY, slot(id));
      expect(sum(Array.from({ length: 4 }, () => marks(still(b), status).length)), id).toBeGreaterThan(0);
    }
  });

  it('칸의 일로 걸린 상태는 제 차례에 건 것과 같은 턴만큼 간다', () => {
    for (const [id, status] of [['branblow', 'sooty'], ['grindstone', 'cracked']] as const) {
      /** 걸린 턴이 지난 뒤에 남은 턴 */
      const left = (acts: boolean): number => {
        const { b, u } = mill(PARTY, acts ? slot('eatcake') : slot(id));
        freeze(b);
        if (acts) will(u, id);
        turn(b);
        return Math.max(...PARTY.map((c) => hero(b, c).status[status] ?? 0));
      };
      expect(left(true), id).toBe(MOB_SKILLS[id].gives!.turns);
      expect(left(false), id).toBe(left(true));
    }
  });

  it('금강불괴를 쓴 턴에는 칸의 일에도 다치지 않는다', () => {
    const { b, u } = mill(PARTY, slot('sluice'));
    u.atk = 1_000;
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect([marks(ev, 'vajra').length, used(ev, u)]).toEqual([PARTY.length, ['sluice']]);
    expect(PARTY.flatMap((c) => damage(ev, hero(b, c)))).toEqual([]);
  });

  it('방아는 숨은 사람을 노리지 못하고, 수비로 받으면 덜 다친다', () => {
    const { b, u } = mill(['warrior', 'rogue'], slot('millpestle'));
    u.atk = 1_000;
    hero(b, 'rogue').status.hide = 4;
    const w = hero(b, 'warrior');
    const [open, braced] = [REST, does({ kind: 'rest' }, 'guard')].map((o) => {
      const ev = still(b, { warrior: o });
      expect(prey(ev, u)).toEqual(['warrior']);
      return sum(damage(ev, w));
    });
    expect(braced! / open!).toBeLessThan(0.8);
  });

  it('왕이 턴 도중이나 턴 끝의 독에 쓰러지면 물레의 일은 벌어지지 않는다', () => {
    for (const how of ['hit', 'poison'] as const) {
      const { b, u } = mill();
      u.hp = 1;
      if (how === 'poison') Object.assign(u, { status: { poison: 3 }, sting: { poison: 900 } });
      const ev = still(b, how === 'hit' ? first(1, u) : {});
      expect([used(ev, u), b.over], how).toEqual([[], 'win']);
    }
  });

  it('예고에 빈칸까지 남은 칸 수가 뜬다', () => {
    const { b, u } = mill();
    for (const n of [1, 2, 0]) {
      still(b, first(n, u));
      const left = blank - u.mem.gauge!;
      expect([blankIn(u, d), u.tell?.text], `${n}명`).toEqual([left, expect.stringContaining(`${left}칸`)]);
    }
  });

  it('몇 명이 때리면 멈추는 칸으로 미리 본 것이 실제와 같다', () => {
    for (let from = 0; from < blank; from++) {
      for (let n = 0; n <= PARTY.length; n++) {
        const { b, u } = mill(PARTY, from);
        const want = turned(u, d, n);
        const ev = still(b, first(n, u));
        expect([marks(ev, 'broken').length, used(ev, u)], `${from}에서 ${n}명`).toEqual(want === blank ? [1, []] : [0, [d.slots[want]!.skill]]);
      }
    }
  });
});
