import { describe, expect, it } from 'vitest';
import { baneOf, canAct, forecast, has, living } from '../src/core/battle';
import type { Battle, BattleEvent, CharmId, ClassId, ComboId, DenMob, KingId, MobId, MobSkillId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { CHARMS } from '../src/data/gear';
import { MOBS } from '../src/data/mobs';
import { COMBO_IDS, COMBOS, MOB_SKILLS, SKILLS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { traitDef, TRAITS } from '../src/data/traits';
import { advice } from '../src/ui/advice';
import { all, at, blow, cast, court, damage, does, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, pit, plan, prey, quick, REST, said, stage, still, sum, tough, traitIn, turn, until, used, will } from './kit';

// 하늘문 둘레 몹의 성질

describe('기계에 듣지 않는 상태', () => {
  const MOBS_OF: DenMob[] = ['windchick', 'tindog', 'magnetcow', 'bulbfly'];
  const ALL: (DenMob | KingId)[] = [...MOBS_OF, 'clocktiger'];
  const open = (heroes: ClassId[], id: MobId, charm: CharmId | null = null): Battle =>
    hardy(tough(stage({ heroes, mobs: [id], boss: id === 'clocktiger' ? id : undefined, ready: (h) => void (h.charm = charm) })));

  it('독을 바른 칼에 맞아도 중독되지 않는다', () => {
    const struck = (id: MobId): [marks: number, ticks: number] => {
      const b = open(['rogue'], id);
      const u = foe(b);
      const ev = [...still(b, { rogue: cast(hero(b, 'rogue'), 'venom', u) }), ...still(b)];
      expect(damage(ev, u, 'hit'), id).not.toEqual([]);
      return [marks(ev, 'poison').length, damage(ev, u, 'poison').length];
    };
    for (const id of ALL) expect(struck(id), id).toEqual([0, 0]);
    expect(struck('clawdino')).toEqual([1, 2]);
  });

  it('곁의 것이 쓰러져도 겁먹지 않는다', () => {
    const cowed = (id: DenMob): string[] => {
      const b = pit(['warrior'], [id, id]);
      hero(b, 'warrior').charm = 'hyenafang';
      return marks(still(b, { warrior: hit(frail(foe(b))) }), 'fear');
    };
    for (const id of ['windchick', 'tindog', 'magnetcow'] as const) expect(cowed(id), id).toEqual([]);
    expect(cowed('clawdino')).toEqual(['e2']);
  });

  it('싸움이 시작될 때의 울음에도 겁먹지 않는다', () => {
    expect(has(foe(open(['warrior'], 'clawdino', 'croaksac')), 'fear')).toBe(true);
    for (const id of ALL) expect(has(foe(open(['warrior'], id, 'croaksac')), 'fear'), id).toBe(false);
  });

  it('번개에 약하다', () => {
    for (const id of ALL) {
      const b = open(['mage'], id);
      const [m, u] = [quick(hero(b, 'mage')), foe(b)];
      const bane = MOBS[id].bane![0]!.bolt!;
      expect([bane > 1, baneOf(u, 'bolt')], id).toEqual([true, bane]);
      const zapped = all(still(b, { mage: cast(m, 'thunder') }), 'damage').filter((e) => e.uid === u.uid);
      expect(zapped.map((e) => e.edge), id).toEqual(['weak']);
    }
  });
});

describe('늦은 통증', () => {
  const plain = (heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(pit(heroes, ['xhopper', 'xfrog']));

  it('맞은 턴에는 깎이지 않고, 다음 턴이 끝날 때 맞은 만큼이 들어간다', () => {
    const b = plain();
    const u = foe(b);
    const [n] = damage(still(b, { warrior: hit(u) }), u);
    expect([n! > 0, u.hp]).toEqual([true, u.maxHp]);
    const ev = still(b, { warrior: hit(foe(b, 1)) });
    expect([damage(ev, u), u.hp]).toEqual([[n], u.maxHp - n!]);
    // 우리가 모두 움직인 다음이다
    expect(at(ev, { t: 'damage', uid: u.uid })).toBeGreaterThan(at(ev, { t: 'act', uid: 'mage' }));
    expect(damage(still(b), u)).toEqual([]);
  });

  it('두 턴을 이어 때리면 저마다 그다음 턴이 끝날 때 들어간다', () => {
    const b = plain();
    const u = foe(b);
    const left = (): number => u.maxHp - u.hp;
    const [one] = damage(still(b, { warrior: hit(u) }), u);
    const [two] = damage(still(b, { warrior: hit(u) }), u);
    expect(left()).toBe(one);
    still(b);
    expect(left()).toBe(one! + two!);
  });

  it('여러 번 치는 기술, 모두를 때리는 기술, 합격기도 모두 쌓였다가 한꺼번에 들어간다', () => {
    const ways: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['연타', (b, u) => ({ warrior: cast(hero(b, 'warrior'), 'double', u) })],
      ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') })],
      ['십자베기', (_, u) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) })],
    ];
    for (const [name, orders] of ways) {
      const b = plain(['warrior', 'rogue', 'mage']);
      const u = foe(b);
      b.momentum = 100;
      const n = sum(damage(still(b, orders(b, u)), u));
      expect([n > 0, u.hp], name).toEqual([true, u.maxHp]);
      expect(damage(still(b), u), name).toEqual([n]);
    }
  });

  it('독과 화상은 그 턴이 끝날 때 바로 듣는다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = plain();
      const u = Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 500 } });
      const [n] = damage(still(b), u, s);
      expect([n! > 0, u.hp], s).toEqual([true, u.maxHp - n!]);
    }
  });

  it('별똥별도 떨어진 다음 턴이 끝날 때 들어간다', () => {
    const b = plain();
    const u = foe(b);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    const [n] = damage(still(b), u);
    expect([n! > 0, u.hp]).toEqual([true, u.maxHp]);
    still(b);
    expect(u.hp).toBe(u.maxHp - n!);
  });

  it('맞은 뒤에 쇠약해지거나 무너져도 쌓인 만큼만 들어간다', () => {
    const b = plain();
    const u = foe(b);
    const [n] = damage(still(b, { warrior: hit(u) }), u);
    Object.assign(u.status, { curse: 3, broken: 3 });
    expect(damage(still(b), u)).toEqual([n]);
  });

  it('쓰러질 만큼 맞고도 다음 턴까지는 덤비고, 턴이 끝날 때 쓰러진다', () => {
    const b = plain();
    const u = frail(foe(b));
    expect(fell(still(b, { warrior: hit(u) }), u)).toBe(false);
    freeze(b);
    u.plan = { kind: 'attack' };
    const ev = turn(b);
    expect([prey(ev, u).length, fell(ev, u)]).toEqual([1, true]);
    expect(at(ev, { t: 'down', uid: u.uid })).toBeGreaterThan(at(ev, { t: 'melee', uid: u.uid }));
  });

  it('턴이 끝날 때 쓰러져도 경험과 돈이 들어오고, 마지막이었으면 이긴다', () => {
    const b = hardy(pit(['warrior', 'mage'], ['xhopper']));
    const u = frail(foe(b));
    still(b, { warrior: hit(u) });
    expect([b.over, b.slain, b.coins]).toEqual([null, [], 0]);
    const ev = still(b);
    expect([b.over, b.slain, b.coins > 0]).toEqual(['win', ['xhopper'], true]);
    expect(all(ev, 'exp').map((e) => e.uid)).toEqual(['warrior', 'mage']);
  });

  it('때려 둔 사람이 그새 쓰러져도 들어간다', () => {
    const b = plain();
    const u = foe(b);
    const [n] = damage(still(b, { warrior: hit(u) }), u);
    hero(b, 'warrior').hp = 0;
    expect(damage(still(b), u)).toEqual([n]);
  });

  it('흡혈은 때린 그 자리에서 되찾는다', () => {
    const b = plain();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    Object.assign(w, { hp: w.maxHp / 2, status: { vamp: 3 } });
    const ev = still(b, { warrior: hit(u) });
    const back = all(ev, 'heal').find((e) => e.uid === w.uid && e.from === u.uid)!.amount;
    expect(near(back, damage(ev, u)[0]! * STATUSES.vamp.by, 0.02)).toBe(true);
  });

  it('흡기공으로 빨아들이면 그 자리에서 쓰러진다', () => {
    const b = plain(['rogue']);
    const u = frail(foe(b));
    expect(fell(still(b, { rogue: cast(hero(b, 'rogue'), 'drain', u) }), u)).toBe(true);
  });

  /** 메뚜기가 전사를 때리는 턴 */
  const kicked = (b: Battle, order: (u: Unit) => Order): BattleEvent[] => {
    freeze(b);
    Object.assign(foe(b), { atk: 5_000, plan: { kind: 'attack', target: 'warrior' } });
    return turn(b, { warrior: order(foe(b)) });
  };

  it('되받아친 것도 다음 턴이 끝날 때 들어간다', () => {
    const b = plain(['warrior']);
    const u = foe(b);
    const ev = kicked(b, (x) => hit(x, 'counter'));
    expect([all(ev, 'melee').some((e) => e.counter), u.hp]).toEqual([true, u.maxHp]);
    expect(damage(still(b), u)).toEqual(damage(ev, u));
  });

  it('노리개가 되돌려 준 피해도 다음 턴이 끝날 때 들어간다', () => {
    const cut = (['tusk', 'burrthorn'] as const).map((charm) => {
      const b = plain(['warrior']);
      const u = foe(b);
      hero(b, 'warrior').charm = charm;
      const ev = kicked(b, () => does({ kind: 'rest' }, 'guard'));
      return [charm, damage(ev, u).length, u.maxHp - u.hp];
    });
    expect(cut).toEqual([['tusk', 1, 0], ['burrthorn', 1, 0]]);
  });

  it('가시에 찔린 것만으로는 쓰러지지 않는다', () => {
    const b = plain(['warrior']);
    const u = Object.assign(foe(b), { hp: 50 });
    hero(b, 'warrior').charm = 'burrthorn';
    kicked(b, () => does({ kind: 'rest' }));
    still(b);
    expect(u.hp).toBe(1);
  });
});

describe('되돌리기', () => {
  const { at: line } = TRAITS.undo;
  /** 체력이 1000 가운데 hp인 채로 턴이 시작되고, 그 턴이 끝날 때 독으로 꼭 n만큼 깎이는 장끼 */
  const opened = (n: number, hp: number): { b: Battle; u: Unit } => {
    const b = hardy(pit(['warrior'], ['xpheasant', 'xpheasant']));
    const u = Object.assign(foe(b), { maxHp: hp, hp });
    // 바꾼 체력으로 새 턴을 연다. 체력이 가득한 채로 넘겨야 되돌리지 않는다
    still(b);
    return { b, u: Object.assign(u, { maxHp: 1_000, status: { poison: 9 }, sting: { poison: n } }) };
  };

  it('절반 아래로 내려간 턴이 끝나면 그 턴이 시작될 때의 체력으로 되돌아간다', () => {
    const { b, u } = opened(0, 900);
    hero(b, 'warrior').atk = 600;
    const ev = still(b, { warrior: hit(u) });
    const n = damage(ev, u)[0]!;
    expect([900 - n > 0, 900 - n < 1_000 * line]).toEqual([true, true]);
    expect([all(ev, 'quirk').map((e) => e.trait), u.hp]).toEqual([['undo'], 900]);
  });

  it('독으로 내려간 턴에도 되돌아가고, 꼭 절반이면 되돌아가지 않는다', () => {
    const half = 1_000 * line;
    const [below, even] = [opened(half + 1, 1_000), opened(half, 1_000)];
    still(below.b);
    still(even.b);
    expect([below.u.hp, even.u.hp]).toEqual([1_000, half]);
  });

  it('한 번만 되돌아간다', () => {
    const { b, u } = opened(600, 1_000);
    still(b);
    expect(u.hp).toBe(1_000);
    still(b);
    expect(u.hp).toBe(400);
  });

  it('이미 절반 아래였으면 다친 턴에만 되돌아간다', () => {
    const { b, u } = opened(0, 300);
    still(b);
    expect([u.hp, u.spent]).toEqual([300, []]);
    u.sting.poison = 100;
    still(b);
    expect([u.hp, u.spent.length]).toEqual([300, 1]);
  });

  it('한 턴에 쓰러뜨리면 되돌아가지 않는다', () => {
    const { b, u } = opened(1_000, 1_000);
    const ev = still(b);
    expect([fell(ev, u), u.hp, all(ev, 'quirk')]).toEqual([true, 0, []]);
    const c = opened(0, 900);
    expect(fell(still(c.b, { warrior: hit(frail(c.u)) }), c.u)).toBe(true);
    still(c.b);
    expect(c.u.hp).toBe(0);
  });
});

describe('넘침', () => {
  const { by } = TRAITS.overflow;
  const pond = (heroes: ClassId[] = ['warrior', 'mage'], mobs: DenMob[] = ['xfrog', 'xhopper'], seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed })));
  /** 같은 씨앗으로 먼저 잰 피해. 체력은 운을 바꾸지 않는다 */
  const gauge = (seed: number): number => {
    const b = pond(undefined, undefined, seed);
    return damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]!;
  };

  it('남은 체력의 두 배를 넘겨야 넘치고, 꼭 두 배거나 모자라면 쓰러진다', () => {
    for (const seed of [7, 8, 9, 10]) {
      const edge = Math.ceil(gauge(seed) / by);
      const seen = [edge, edge - 1].map((hp) => {
        const b = pond(undefined, undefined, seed);
        const u = Object.assign(foe(b), { hp });
        const ev = still(b, { warrior: hit(u) });
        return [fell(ev, u), u.hp, damage(ev, u).length];
      });
      expect(seen, `${seed}`).toEqual([[true, 0, 1], [false, 1_000_000, 0]]);
    }
  });

  it('한 번 넘치고 나면 다시 넘치지 않는다', () => {
    const b = pond();
    const u = frail(foe(b));
    const first = still(b, { warrior: hit(u) });
    expect([all(first, 'quirk').map((e) => e.trait), u.hp]).toEqual([['overflow'], u.maxHp]);
    expect(fell(still(b, { warrior: hit(frail(u)) }), u)).toBe(true);
  });

  it('여러 번 치면 한 대씩 따로 본다', () => {
    const b = pond();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const double = cast(w, 'double', u);
    const [one] = damage(still(b, { warrior: double }), u);
    // 첫 대에 쓰러지지 않고, 남은 것이 둘째 대의 절반보다 적게 맞춘다
    const c = pond();
    const x = Object.assign(foe(c), { hp: Math.round(one! * 1.2) });
    const ev = still(c, { warrior: cast(hero(c, 'warrior'), 'double', x) });
    expect([damage(ev, x).length, all(ev, 'quirk').map((e) => e.trait), fell(ev, x)]).toEqual([2, ['overflow'], false]);
    expect(x.hp).toBe(x.maxHp - damage(ev, x)[1]!);
  });

  it('독과 화상으로는 넘치지 않고 쓰러진다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = pond();
      const u = Object.assign(frail(foe(b)), { status: { [s]: 3 }, sting: { [s]: 5_000 } });
      expect(fell(still(b), u), s).toBe(true);
    }
  });

  it('모두를 때리는 기술, 합격기, 별똥별도 넘친다', () => {
    const ways: [string, (b: Battle) => BattleEvent[]][] = [
      ['땅울림', (b) => still(b, { warrior: cast(hero(b, 'warrior'), 'quake') })],
      ['불칼', (b) => still(b, { warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) })],
      ['별똥별', (b) => [...still(b, { mage: cast(hero(b, 'mage'), 'meteor') }), ...still(b)]],
    ];
    for (const [name, go] of ways) {
      const b = pond();
      b.momentum = 100;
      const u = frail(foe(b));
      const ev = go(b);
      expect([all(ev, 'quirk').filter((e) => e.trait === 'overflow').length, fell(ev, u)], name).toEqual([1, false]);
    }
  });

  it('등불 곁에서는 먼저 넘치고, 그다음에는 1로 버틴다', () => {
    const b = pond(['warrior'], ['xfrog', 'lotuslamp']);
    const u = frail(foe(b));
    still(b, { warrior: hit(u) });
    expect(u.hp).toBe(u.maxHp);
    u.hp = 2;
    expect([fell(still(b, { warrior: hit(u) }), u), u.hp]).toEqual([false, 1]);
  });

  it('노리개가 되돌려 준 피해에도 넘친다', () => {
    const b = pond(['warrior']);
    const u = Object.assign(frail(foe(b)), { atk: 5_000 });
    hero(b, 'warrior').charm = 'tusk';
    freeze(b);
    u.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    expect([damage(ev, hero(b, 'warrior'))[0]! * CHARMS.tusk.by > by, fell(ev, u)]).toEqual([true, false]);
  });
});

describe('남은 명령', () => {
  const field = (heroes: ClassId[] = ['warrior', 'mage'], mobs: DenMob[] = ['xwolf', 'xhopper']): Battle => hardy(pit(heroes, mobs));
  /** 늑대가 우리보다 늦게 이 사람을 때리려 한다 */
  const about = (b: Battle, u = foe(b), whom: ClassId = 'warrior'): Unit => {
    freeze(b);
    return Object.assign(u, { atk: 1_000, spd: 1, plan: { kind: 'attack', target: whom } });
  };

  it('움직이기 전에 쓰러지면 하려던 일을 마저 하고 눕는다', () => {
    const b = field();
    const u = frail(about(b));
    const ev = turn(b, { warrior: hit(u) });
    const steps = [{ t: 'quirk', uid: u.uid }, { t: 'melee', uid: u.uid, target: 'warrior' }, { t: 'down', uid: u.uid }] as const;
    const places = steps.map((e) => at(ev, e));
    expect(places[0]).toBeGreaterThan(-1);
    expect(places).toEqual([...places].sort((a, c) => a - c));
    expect(damage(ev, hero(b, 'warrior')).length).toBe(1);
  });

  it('쓰려던 기술도 마저 쓰고, 기를 모으고 있었어도 마찬가지다', () => {
    for (const charging of [null, { skill: 'brushclaw' as const, target: 'warrior' }]) {
      const b = field();
      const u = frail(about(b));
      Object.assign(will(u, 'brushclaw', 'warrior'), { charging });
      const ev = turn(b, { warrior: hit(u) });
      expect([used(ev, u), damage(ev, hero(b, 'warrior')).length, fell(ev, u)]).toEqual([['brushclaw'], 1, true]);
    }
  });

  it('이미 움직였으면 바로 눕는다', () => {
    const b = field();
    const u = quick(frail(about(b)));
    const ev = turn(b, { warrior: hit(u) });
    expect([all(ev, 'melee').filter((e) => e.uid === u.uid).length, all(ev, 'quirk'), fell(ev, u)]).toEqual([1, [], true]);
  });

  it('굳었거나 홀렸거나 가만히 있으려 했거나 반격을 기다렸으면 바로 눕는다', () => {
    const ways: [string, (u: Unit) => void][] = [
      ['마비', (u) => void (u.status.stun = 1)], ['홀림', (u) => void (u.status.charm = 2)],
      ['가만히', (u) => void (u.plan = { kind: 'idle' })], ['반격', (u) => void (u.stance = 'counter')],
    ];
    for (const [name, ready] of ways) {
      const b = field(['mage', 'warrior']);
      const u = frail(about(b));
      ready(u);
      const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
      expect([fell(ev, u), all(ev, 'quirk'), prey(ev, u)], name).toEqual([true, [], []]);
    }
  });

  it('같은 턴에 먼저 마비시키고 잡으면 바로 눕는다', () => {
    const b = field();
    const u = about(b);
    quick(hero(b, 'mage'));
    freeze(b);
    u.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', u), warrior: hit(frail(u)) });
    expect([fell(ev, u), prey(ev, u)]).toEqual([true, []]);
  });

  it('턴 끝에 독으로 쓰러지면 바로 눕는다', () => {
    const b = field();
    const u = Object.assign(frail(about(b)), { status: { poison: 3 }, sting: { poison: 50 } });
    const ev = turn(b);
    expect([all(ev, 'melee').filter((e) => e.uid === u.uid).length, all(ev, 'quirk'), fell(ev, u)]).toEqual([1, [], true]);
  });

  it('마지막 적이면 그 일을 마칠 때까지 싸움이 끝나지 않고, 우리는 더 나서지 않는다', () => {
    const b = hardy(pit(PARTY, ['xwolf']));
    const u = frail(about(b));
    quick(hero(b, 'warrior'));
    // 마력이 모자란 기술, 닿는 기술, 쉬기를 골라 두었다
    hero(b, 'mage').mp = 0;
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u), rogue: cast(hero(b, 'rogue'), 'backstab', u) });
    expect(all(ev, 'act').map((e) => e.uid)).toEqual(['warrior', u.uid]);
    expect([prey(ev, u), b.over]).toEqual([['warrior'], 'win']);
    expect(at(ev, { t: 'over' })).toBeGreaterThan(at(ev, { t: 'down', uid: u.uid }));
  });

  it('합격기로 마지막 것을 쓰러뜨려도 하려던 일을 마친 뒤에 끝난다', () => {
    const b = hardy(pit(PARTY, ['xwolf']));
    const u = frail(about(b));
    b.momentum = 100;
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }), taoist: does({ kind: 'combo', combo: 'stormcall', mate: 'mage' }) });
    expect([all(ev, 'combo').length, prey(ev, u), b.over]).toEqual([1, ['warrior'], 'win']);
  });

  it('다른 적이 남아 있으면 우리는 그대로 나선다', () => {
    const b = field(['warrior', 'mage']);
    const u = frail(about(b));
    quick(hero(b, 'warrior'));
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    expect([damage(ev, foe(b, 1)).length, prey(ev, u)]).toEqual([1, ['warrior']]);
  });

  it('둘이 함께 쓰러져도 저마다 하려던 일을 마친다', () => {
    const b = field(['warrior'], ['xwolf', 'xwolf']);
    about(b);
    for (const u of foes(b)) Object.assign(frail(u), { spd: 1, plan: { kind: 'attack', target: 'warrior' } });
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'quake') });
    expect([foes(b).map((u) => prey(ev, u)), b.over]).toEqual([[['warrior'], ['warrior']], 'win']);
  });

  it('쓰러진 셈은 한 번만 하고, 다시 일어나지 않는다', () => {
    const b = field(['warrior']);
    const u = frail(about(b));
    const ev = turn(b, { warrior: hit(u) });
    expect([b.slain, b.downs, all(ev, 'down').length]).toEqual([['xwolf'], 1, 1]);
    const next = turn(b);
    expect([u.hp, all(next, 'act').some((e) => e.uid === u.uid), all(next, 'down')]).toEqual([0, false, []]);
  });

  it('반격 자세로 받아도 이미 쓰러진 것을 되받아치지 않는다', () => {
    const b = field(['warrior', 'mage']);
    const u = frail(about(b));
    const ev = turn(b, { warrior: hit(foe(b, 1), 'counter'), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([prey(ev, u), all(ev, 'melee').some((e) => e.counter)]).toEqual([['warrior'], false]);
  });

  it('겁먹은 것은 쓰러지면서도 겁먹은 만큼만 때린다', () => {
    const [bold, scared] = [false, true].map((afraid) => {
      const b = field();
      const u = frail(about(b));
      if (afraid) u.status.fear = 3;
      const [n] = damage(turn(b, { warrior: hit(u) }), hero(b, 'warrior'));
      // 눕고 나면 걸린 것도 사라진다
      expect(u.status).toEqual({});
      return n!;
    });
    expect(near(scared! / bold!, STATUSES.fear.deals)).toBe(true);
  });
});

describe('태엽', () => {
  const { most, by, turns } = TRAITS.unwind;
  /** 성질이 없는 것과 견줄 수 있게, 같은 레벨의 강아지를 곁에 세운다 */
  const shop = (seed = 7): Battle => hardy(tough(stage({ heroes: ['warrior', 'mage'], mobs: ['windchick', 'tindog'], seed })));
  const strength = (b: Battle): number => blow(b, foe(b), hero(b, 'warrior'), 'normal') / blow(b, foe(b, 1), hero(b, 'warrior'), 'normal');
  /** 태엽이 다 풀려 멎은 턴 */
  const stopped = (): Battle => {
    const b = shop();
    for (let i = 0; i < turns; i++) still(b);
    return b;
  };

  it('처음에 가장 세고, 턴마다 정해진 만큼 약해진다', () => {
    const b = shop();
    for (let i = 0; i < turns; i++) {
      expect(strength(b), `${i}`).toBeCloseTo(most - by * i);
      still(b);
    }
  });

  it('다 풀리면 한 턴 무너진 채 쉬고, 처음부터 다시 감는다', () => {
    const b = shop();
    const u = foe(b);
    const rounds = Array.from({ length: (turns + 1) * 2 }, () => {
      const down = has(u, 'broken');
      return [all(turn(b), 'act').some((e) => e.uid === u.uid), down];
    });
    const cycle = [...Array.from({ length: turns }, () => [true, false]), [false, true]];
    expect(rounds).toEqual([...cycle, ...cycle]);
    expect(strength(b)).toBeCloseTo(most);
  });

  it('멎은 턴에는 무너진 만큼 더 아프게 맞는다', () => {
    const [fresh, b] = [shop(), stopped()];
    const cut = (x: Battle): number => blow(x, hero(x, 'warrior'), Object.assign(foe(x), { stance: 'normal' }), 'normal');
    expect(cut(b) / cut(fresh)).toBeCloseTo(STATUSES.broken.takes);
    expect([foe(b).form, foe(b).tell?.text]).toEqual([1, '태엽을 감는다']);
  });

  it('마비되거나 언 턴에는 태엽도 풀리지 않는다', () => {
    for (const s of ['stun', 'frost'] as const) {
      const b = shop();
      foe(b).status[s] = 1;
      still(b);
      expect(strength(b), s).toBeCloseTo(most);
      still(b);
      expect(strength(b), s).toBeCloseTo(most - by);
    }
  });

  it('멎은 것을 거듭 얼려도 한 턴만 쉬고 다시 움직인다', () => {
    const b = stopped();
    const [u, m] = [foe(b), hero(b, 'mage')];
    const moved = Array.from({ length: 12 }, () => {
      m.mp = m.maxMp;
      const ev = turn(b, m.cooldown.frost ? {} : { mage: cast(m, 'frost', u) });
      return all(ev, 'act').some((e) => e.uid === u.uid);
    });
    expect(moved).toContain(true);
  });
});

describe('부품', () => {
  const { hits } = TRAITS.scrapon;
  const heap = (mobs: DenMob[] = ['tindog', 'windchick', 'magnetcow'], heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(pit(heroes, mobs));
  /** 껍데기가 붙은 것들 */
  const clad = (ev: BattleEvent[]): string[] => all(ev, 'shell').filter((e) => e.wrap === 'scrap' && e.left === hits).map((e) => e.uid);
  const burnt = (u: Unit): Unit => Object.assign(frail(u), { status: { burn: 3 }, sting: { burn: 50 } });

  it('쓰러지면 가장 약해진 기계에 붙는다', () => {
    for (const i of [1, 2]) {
      const b = heap();
      const [dog, mate] = [frail(foe(b)), foe(b, i)];
      mate.hp = mate.maxHp / 2;
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', dog) });
      expect(clad(ev), mate.name).toEqual([mate.uid]);
      expect(at(ev, { t: 'shell' })).toBeGreaterThan(at(ev, { t: 'down', uid: dog.uid }));
    }
  });

  it('함께 때린 그 한 번은 막지 않는다', () => {
    const [gone, stays] = [true, false].map((dies) => {
      const b = heap(['tindog', 'windchick']);
      if (dies) frail(foe(b));
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder') });
      return { ev, n: damage(ev, foe(b, 1)), chick: foe(b, 1).uid };
    });
    expect(near(gone!.n[0]! / stays!.n[0]!, 1)).toBe(true);
    expect([clad(gone!.ev), clad(stays!.ev)]).toEqual([[gone!.chick], []]);
    expect(at(gone!.ev, { t: 'shell' })).toBeGreaterThan(at(gone!.ev, { t: 'damage', uid: gone!.chick }));
  });

  it('두 번 막고 나면 벗겨지고, 벗겨져도 무너지지 않는다', () => {
    const b = heap(['tindog', 'windchick']);
    const [chick, w] = [foe(b, 1), hero(b, 'warrior')];
    const cuts = (): number => blow(b, w, Object.assign(chick, { stance: 'normal' }), 'normal');
    const bare = cuts();
    still(b, { warrior: hit(frail(foe(b))) });
    const seen = Array.from({ length: hits }, () => {
      const rate = cuts() / bare;
      const ev = still(b, { warrior: hit(chick) });
      return [rate, all(ev, 'shell').map((e) => e.left), marks(ev, 'broken')];
    });
    expect(seen).toEqual(Array.from({ length: hits }, (_, i) => [expect.closeTo(TRAITS.shell.by), [hits - 1 - i], []]));
    expect(cuts() / bare).toBeCloseTo(1);
  });

  it('화상은 막지도 않고 껍데기를 깎지도 않는다', () => {
    const b = heap(['tindog', 'windchick']);
    const chick = foe(b, 1);
    still(b, { warrior: hit(frail(foe(b))) });
    Object.assign(chick, { status: { burn: 3 }, sting: { burn: 1_000 } });
    const ev = still(b);
    expect([damage(ev, chick, 'burn'), all(ev, 'shell')]).toEqual([[1_000], []]);
    expect(all(still(b, { warrior: hit(chick) }), 'shell').map((e) => e.left)).toEqual([hits - 1]);
  });

  it('기계가 아니거나 곁에 아무도 없으면 붙지 않는다', () => {
    for (const mobs of [['tindog', 'xpheasant'], ['tindog']] satisfies DenMob[][]) {
      const b = heap(mobs);
      const ev = still(b, { warrior: hit(frail(foe(b))) });
      expect([fell(ev, foe(b)), all(ev, 'shell')], `${mobs.length}`).toEqual([true, []]);
    }
  });

  it('둘이 함께 쓰러지면 저마다 다른 기계에 붙는다', () => {
    const b = heap(['tindog', 'tindog', 'windchick', 'magnetcow']);
    for (const i of [0, 1]) frail(foe(b, i));
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'quake') });
    expect(clad(ev).sort()).toEqual([foe(b, 2).uid, foe(b, 3).uid]);
  });

  it('이미 껍데기를 두른 기계 말고 다른 기계에 붙는다', () => {
    const b = heap(['tindog', 'tindog', 'windchick', 'magnetcow']);
    const [one, two, chick, cow] = foes(b);
    chick!.hp = chick!.maxHp / 2;
    const fire = (u: Unit): Partial<Record<ClassId, Order>> => ({ mage: cast(hero(b, 'mage'), 'fire', frail(u)) });
    expect([clad(still(b, fire(one!))), clad(still(b, { ...fire(two!) }))]).toEqual([[chick!.uid], [cow!.uid]]);
  });

  it('턴 끝에 화상이나 별똥별로 쓰러져도 붙는다', () => {
    const b = heap(['tindog', 'windchick']);
    burnt(foe(b));
    expect(clad(still(b))).toEqual([foe(b, 1).uid]);
    const c = heap(['tindog', 'windchick']);
    still(c, { mage: cast(hero(c, 'mage'), 'meteor') });
    frail(foe(c));
    const ev = still(c);
    expect([clad(ev), damage(ev, foe(c, 1)).length]).toEqual([[foe(c, 1).uid], 1]);
  });

  it('곁에 기계 왕뿐이면 왕에게 붙는다', () => {
    const b = hardy(court('clocktiger', ['warrior'], { alone: true }));
    const dog = pit(['warrior'], ['tindog']).units.find((u) => u.mob === 'tindog')!;
    b.units.push(Object.assign(dog, { uid: 'e9' }));
    expect(clad(turn(b, { warrior: hit(frail(dog)) }))).toEqual([foe(b).uid]);
  });
});

describe('자석', () => {
  const yard = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['magnetcow', 'windchick']): Battle => {
    const b = hardy(pit(heroes, mobs));
    // 운기는 마력이 가득하면 쓰지 못한다
    for (const u of living(b, 'ally')) Object.assign(u, { maxMp: 2_000, mp: 1_000 });
    return b;
  };
  /** 이 턴에 우리에게 맞은 적들 */
  const struck = (b: Battle, ev: BattleEvent[]): string[] => foes(b).filter((u) => damage(ev, u).length > 0).map((u) => u.uid);
  /** 하나만 치고 끝나는 기술. 옮겨 다니며 치는 것은 고른 적에서 끝나지 않는다 */
  const single = (reach: 'near' | 'any'): SkillId[] => Object.values(SKILLS).filter((s) => s.target === 'enemy' && !s.roams && s.reach === reach && (s.blow || s.follows)).map((s) => s.id);

  it('네 사람의 기본 공격이 모두 자석에게 간다', () => {
    for (const cls of PARTY) {
      const b = yard();
      expect(struck(b, still(b, { [cls]: hit(foe(b, 1)) })), cls).toEqual([foe(b).uid]);
    }
  });

  it('가까운 기술도 모두 자석에게 간다', () => {
    expect(single('near').length).toBeGreaterThan(0);
    for (const id of single('near')) {
      const b = yard();
      const { cls } = SKILLS[id];
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b, 1)) });
      expect([all(ev, 'skill').map((e) => e.skill), struck(b, ev)], id).toEqual([[id], [foe(b).uid]]);
    }
  });

  it('멀리서 치는 기술은 고른 적에게 가고, 모두를 때리는 기술은 모두에게 닿는다', () => {
    for (const id of single('any')) {
      const b = yard();
      const { cls } = SKILLS[id];
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b, 1)) });
      expect([all(ev, 'skill').map((e) => e.skill), struck(b, ev)], id).toEqual([[id], [foe(b, 1).uid]]);
    }
    const b = yard();
    expect(struck(b, still(b, { warrior: cast(hero(b, 'warrior'), 'quake') }))).toEqual(foes(b).map((u) => u.uid));
  });

  it('마력이 모자라 기본 공격으로 바뀐 기술은 자석에게 간다', () => {
    const b = yard();
    hero(b, 'mage').mp = 0;
    expect(struck(b, still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) }))).toEqual([foe(b).uid]);
  });

  it('마비되거나 쓰러지면 그 자리에서 그친다', () => {
    const b = yard();
    quick(hero(b, 'mage'));
    expect(struck(b, still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)), warrior: hit(foe(b, 1)) }))).toEqual([foe(b, 1).uid]);
    const c = yard();
    quick(hero(c, 'mage'));
    const ev = still(c, { mage: cast(hero(c, 'mage'), 'fire', frail(foe(c))), warrior: hit(foe(c, 1)) });
    expect([fell(ev, foe(c)), damage(ev, foe(c, 1)).length]).toEqual([true, 1]);
  });

  it('하나를 겨눈 합격기는 끌리지 않는다', () => {
    const b = yard();
    b.momentum = 100;
    expect(struck(b, still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b, 1).uid }) }))).toEqual([foe(b, 1).uid]);
  });

  it('자석이 둘이면 고른 쪽을 치고, 다른 것을 골랐으면 둘 가운데 하나를 친다', () => {
    const b = yard(['warrior'], ['magnetcow', 'windchick', 'magnetcow']);
    const [one, chick, two] = foes(b);
    expect([one, two].map((u) => struck(b, still(b, { warrior: hit(u!) })))).toEqual([[one!.uid], [two!.uid]]);
    for (let i = 0; i < 6; i++) expect([one!.uid, two!.uid]).toContain(struck(b, still(b, { warrior: hit(chick!) }))[0]);
    // 하나가 굳어도 남은 것이 끌어당긴다
    one!.status.stun = 2;
    expect(struck(b, still(b, { warrior: hit(chick!) }))).toEqual([two!.uid]);
  });

  it('대신 맞는 허물이 있으면 허물이 먼저 맞고, 막아선 것보다는 자석이 먼저 맞는다', () => {
    for (const [mob, i] of [['slough', 1], ['badger', 0]] as const) {
      const b = yard(['warrior'], ['magnetcow', mob, 'bulbfly']);
      expect(struck(b, still(b, { warrior: hit(foe(b, 1)) })), mob).toEqual([foe(b, i).uid]);
    }
  });

  it('자석이 뒷줄에 서 있고 앞줄이 남아 있으면 닿지 않아 끌리지 않는다', () => {
    const b = hardy(tough(stage({ heroes: ['warrior'], mobs: ['magnetcow', 'windchick'], more: { rows: [1, 0] } })));
    expect(struck(b, still(b, { warrior: hit(foe(b, 1)) }))).toEqual([foe(b, 1).uid]);
    expect(canAct(foe(b))).toBe(true);
  });
});

describe('충전', () => {
  const { turns } = TRAITS.charger;
  const skill = 'chargeup';
  const shop = (mobs: DenMob[] = ['bulbfly', 'windchick', 'magnetcow'], heroes: ClassId[] = ['warrior', 'mage', 'taoist']): Battle => {
    const b = hardy(pit(heroes, mobs));
    // 첫 턴에는 우리가 모두 움직인 다음에 나선다
    Object.assign(foe(b), { spd: 1, stance: 'normal' });
    b.momentum = 100;
    return b;
  };
  /** 전구가 이 턴에 돋운 것 */
  const boosted = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'mobskill').filter((e) => e.uid === u.uid && e.skill === skill).flatMap((e) => e.targets);

  it('강신이 없는 가장 센 기계부터 돋우고, 이미 걸린 것은 건너뛴다', () => {
    const b = shop();
    const [u, chick, cow] = foes(b);
    cow!.atk = 2;
    expect(u!.tell?.tone).toBe('warn');
    const seen = Array.from({ length: 4 }, () => boosted(turn(b), u!));
    expect(seen).toEqual([[cow!.uid], [chick!.uid], [cow!.uid], [chick!.uid]]);
  });

  it('돋운 기계는 다음 턴에 강신만큼 더 아프게 때린다', () => {
    const b = shop(['bulbfly', 'windchick']);
    const chick = foe(b, 1);
    chick.atk = 1_000;
    const bare = blow(b, chick, hero(b, 'warrior'), 'normal');
    turn(b);
    chick.mem.wound = 0;
    expect(blow(b, chick, hero(b, 'warrior'), 'normal') / bare).toBeCloseTo(STATUSES.might.deals);
    turn(b);
    expect(has(chick, 'might')).toBe(false);
  });

  it('혼자이거나 곁에 기계가 없거나 모두 이미 걸려 있으면 그냥 덤빈다', () => {
    const b = shop(['bulbfly']);
    const c = shop(['bulbfly', 'xhopper']);
    const d = shop(['bulbfly', 'windchick']);
    turn(d);
    for (const [name, x] of [['혼자', b], ['기계 없음', c], ['이미 걸림', d]] as const) {
      const [u] = foes(x);
      expect(plan(u!), name).not.toBe(skill);
      const ev = turn(x);
      expect([boosted(ev, u!), prey(ev, u!).length], name).toEqual([[], 1]);
    }
  });

  it('돋우려던 기계가 그새 쓰러지면 그냥 덤빈다', () => {
    const b = shop(['bulbfly', 'windchick']);
    const u = foe(b);
    const ev = turn(b, { warrior: hit(frail(foe(b, 1))) });
    expect([fell(ev, foe(b, 1)), boosted(ev, u), prey(ev, u).length]).toEqual([true, [], 1]);
  });

  it('번개를 맞으면 그 턴의 남은 동안과 그 뒤로 정해진 턴 동안 꺼진다', () => {
    const ways: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') })],
      ['천벌', (b, u) => ({ taoist: cast(hero(b, 'taoist'), 'judge', u) })],
      ['천둥기도', () => ({ mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }) })],
    ];
    for (const [name, orders] of ways) {
      const b = shop();
      const u = foe(b);
      const first = turn(b, orders(b, u));
      expect([forms(first, u), boosted(first, u)], name).toEqual([[1], []]);
      const seen = Array.from({ length: turns + 1 }, () => boosted(turn(b), u).length);
      expect(seen, name).toEqual([...Array.from({ length: turns }, () => 0), 1]);
    }
  });

  it('꺼져 있을 때 번개를 또 맞으면 그때부터 다시 센다', () => {
    const b = shop();
    const [u, m] = [foe(b), hero(b, 'mage')];
    turn(b, { mage: cast(m, 'thunder') });
    turn(b);
    m.cooldown = {};
    m.mp = m.maxMp;
    turn(b, { mage: cast(m, 'thunder') });
    const seen = Array.from({ length: turns + 1 }, () => boosted(turn(b), u).length);
    expect(seen).toEqual([...Array.from({ length: turns }, () => 0), 1]);
  });

  it('불에 맞아서는 꺼지지 않고, 마비된 턴에는 돋우지 못한다', () => {
    const b = shop();
    const u = foe(b);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([forms(ev, u), boosted(ev, u).length]).toEqual([[], 1]);
    const c = shop();
    const x = foe(c);
    const held = turn(c, { mage: cast(hero(c, 'mage'), 'shock', x) });
    expect([x.form, boosted(held, x)]).toEqual([0, []]);
  });
});

describe('고철 산의 기계', () => {
  const machines: DenMob[] = ['windchick', 'tindog', 'magnetcow', 'bulbfly'];

  it('중독과 겁먹음이 듣지 않는다', () => {
    for (const mob of machines) {
      const b = hardy(pit(['rogue', 'mage'], ['xfrog', mob, 'xhopper']));
      const [frog, u, hopper] = foes(b);
      // 하이에나 이빨은 하나를 쓰러뜨리면 남은 적을 모두 겁먹게 한다
      hero(b, 'mage').charm = 'hyenafang';
      // 이미 한 번 넘쳐, 센 한 방에도 쓰러지게 한다
      frail(frog!).spent.push('overflow');
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', frog) });
      expect([fell(ev, frog!), marks(ev, 'fear')], mob).toEqual([true, [hopper!.uid]]);
      // 독칼을 바른 채 월영보로 베면 뒷줄에도 독이 묻는다
      hero(b, 'rogue').status.venom = 3;
      const cut = still(b, { rogue: cast(hero(b, 'rogue'), 'backstab', u) });
      expect([damage(cut, u!).length, marks(cut, 'poison')], mob).toEqual([1, []]);
    }
  });

  it('번개에 약하다', () => {
    for (const mob of machines) {
      const b = hardy(pit(['mage'], ['xfrog', mob]));
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder') });
      // 피해의 운보다 약점의 배율이 크다
      expect(damage(ev, foe(b, 1))[0]! > damage(ev, foe(b))[0]!, mob).toBe(true);
    }
  });
});

describe('빈틈 찾기', () => {
  const { by } = TRAITS.probe;
  const vale = (heroes: ClassId[] = ['warrior', 'rogue']): Battle => hardy(pit(heroes, ['clawdino', 'pterosaur']));
  const holds = (stance: StanceId): Order => does({ kind: 'rest' }, stance);
  /** 갈퀴발톱이 기본 공격이나 빈틈 긋기로 문다 */
  const probe = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}, hook = false): BattleEvent[] => {
    freeze(b);
    const u = Object.assign(foe(b), { atk: 1_000, spd: 100 });
    if (hook) will(u, 'clawhook');
    else u.plan = { kind: 'attack' };
    return turn(b, orders);
  };
  const poses = ['assault', 'guard', 'first', 'counter'] as const;

  it('보통 자세인 사람을 정해진 배율로 문다', () => {
    for (const hook of [false, true]) {
      const b = vale(['warrior']);
      const w = hero(b, 'warrior');
      // 같은 힘으로 때리는, 성질만 다른 적에 견준다
      const plain = blow(b, Object.assign(foe(b, 1), { atk: 1_000 }), w, 'normal') * (hook ? MOB_SKILLS.clawhook.power : 1);
      expect(near(damage(probe(b, {}, hook), w)[0]! / plain, by, 0.08), String(hook)).toBe(true);
    }
  });

  it('다른 자세를 잡은 사람은 두고 보통 자세인 사람만 고른다', () => {
    for (const pose of poses) {
      const b = vale();
      for (let i = 0; i < 6; i++) expect(prey(probe(b, { warrior: holds(pose) }, i % 2 === 1), foe(b)), `${pose} ${i}`).toEqual(['rogue']);
    }
  });

  it('보통 자세인 사람이 없으면 아무도 물지 않고 맴돈다', () => {
    for (const pose of poses) {
      for (const hook of [false, true]) {
        const b = vale();
        const ev = probe(b, { warrior: holds(pose), rogue: holds(pose) }, hook);
        expect([prey(ev, foe(b)), living(b, 'ally').flatMap((x) => damage(ev, x)), said(ev).includes('맴돈다')], `${pose} ${hook}`).toEqual([[], [], true]);
      }
    }
  });

  it('날갯바람에 자세가 풀린 사람은 그 턴에 바로 문다', () => {
    for (const whom of ['warrior', 'rogue'] as const) {
      const b = vale();
      freeze(b);
      Object.assign(foe(b, 1), { spd: 500, plan: { kind: 'attack', target: whom } });
      Object.assign(foe(b), { spd: 100, plan: { kind: 'attack' } });
      expect(prey(turn(b, { warrior: holds('guard'), rogue: holds('guard') }), foe(b))).toEqual([whom]);
    }
  });

  it('숨은 사람은 보통 자세여도 찾아내지 못한다', () => {
    for (const hook of [false, true]) {
      const b = vale();
      hero(b, 'rogue').status.hide = 3;
      expect(prey(probe(b, { warrior: holds('guard') }, hook), foe(b)), String(hook)).toEqual([]);
    }
  });

  it('굳거나 홀리거나 겁먹어 자세를 잡지 못한 사람은 문다', () => {
    for (const s of ['stun', 'charm', 'fear'] as const) {
      const b = vale();
      hero(b, 'warrior').status[s] = 2;
      expect(prey(probe(b, { warrior: holds('guard'), rogue: holds('guard') }), foe(b)), s).toEqual(['warrior']);
    }
  });

  it('뒷줄의 빈틈에는 기본 공격이 닿지 않고, 빈틈 긋기는 닿는다', () => {
    const b = vale(['warrior', 'mage']);
    const ways = [false, true].map((hook) => prey(probe(b, { warrior: holds('guard') }, hook), foe(b)));
    expect(ways).toEqual([[], ['mage']]);
  });

  it('호령한 사람은 보통 자세가 아니어도 물지만, 그때는 더 아프지 않다', () => {
    const b = vale();
    const ev = probe(b, { warrior: cast(hero(b, 'warrior'), 'roar', undefined, 1, 'guard'), rogue: holds('guard') });
    expect([marks(ev, 'taunt'), prey(ev, foe(b))]).toEqual([['warrior'], ['warrior']]);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    /** 이 자세의 사람에게, 다른 공룡보다 몇 배로 아픈지 */
    const rate = (stance: StanceId): number => blow(b, f, { ...w, stance }, 'normal') / blow(b, { ...f, mob: 'clubdino' }, { ...w, stance }, 'normal');
    expect([rate('guard'), rate('normal')]).toEqual([1, by]);
  });
});

describe('나팔', () => {
  const { skill } = MOBS.crestdino.windup!;
  const { mob, most } = MOB_SKILLS[skill].drops!;
  const camp = (mobs: DenMob[] = ['crestdino', 'clubdino']): Battle => hardy(pit(PARTY, mobs), 1_000_000);
  /** 볏공룡이 볼을 부풀린다. 다음 턴에 분다 */
  const puff = (b: Battle): BattleEvent[] => {
    freeze(b);
    foe(b).plan = { kind: 'charge', skill };
    return turn(b);
  };
  const came = (ev: BattleEvent[]): (string | undefined)[] => all(ev, 'join').map((e) => e.unit.mob);

  it('한 턴 기를 모은 다음 턴에 불고, 그때 갈퀴발톱이 온다', () => {
    const b = camp();
    const first = puff(b);
    expect([used(first, foe(b)), came(first), plan(foe(b)), foe(b).tell?.tone]).toEqual([[], [], skill, 'warn']);
    const ev = turn(b);
    expect([used(ev, foe(b)), new Set(came(ev))]).toEqual([[skill], new Set([mob])]);
  });

  it('한 번 불면 갈퀴발톱이 하나 오고, 둘까지 온다', () => {
    const b = camp();
    const each = [1, 2, 3].map(() => {
      puff(b);
      return came(turn(b)).length;
    });
    expect([each, most]).toEqual([[1, 1, 0], 2]);
  });

  it('마비시키거나 땅을 울리거나 쓰러뜨려 기를 끊으면 불지 못한다', () => {
    const cuts: [ClassId, (b: Battle) => Order][] = [
      ['mage', (b) => cast(hero(b, 'mage'), 'shock', foe(b))], ['warrior', (b) => cast(hero(b, 'warrior'), 'quake')],
      ['rogue', (b) => cast(hero(b, 'rogue'), 'vital', foe(b))], ['taoist', (b) => cast(hero(b, 'taoist'), 'judge', foe(b))],
      ['mage', (b) => cast(hero(b, 'mage'), 'fire', frail(foe(b)))],
    ];
    for (const [i, [cls, order]] of cuts.entries()) {
      const b = camp();
      puff(b);
      quick(hero(b, cls));
      const ev = turn(b, { [cls]: order(b) });
      expect([used(ev, foe(b)), came(ev), foe(b).charging], `${i}`).toEqual([[], [], null]);
    }
  });

  it('기를 끊지 못하는 호령과 기본 기술로는 막지 못한다', () => {
    for (const [cls, id] of [['warrior', 'roar'], ['mage', 'fire']] as const) {
      const b = camp();
      puff(b);
      quick(hero(b, cls));
      expect(used(turn(b, { [cls]: cast(hero(b, cls), id, foe(b)) }), foe(b)), id).toEqual([skill]);
    }
  });

  it('한 볏공룡이 부르는 것은 정해진 수까지다', () => {
    const b = camp();
    const calls = Array.from({ length: most + 2 }, () => {
      puff(b);
      const ev = turn(b);
      expect(used(ev, foe(b))).toEqual([skill]);
      // 자리가 모자라 못 오는 것과 섞이지 않게 비운다
      for (const x of foes(b).slice(2)) x.gone = true;
      return came(ev).length;
    });
    expect([sum(calls), calls.at(-1)]).toEqual([most, 0]);
  });

  it('자리가 꽉 찼으면 불어도 오지 않는다', () => {
    const b = camp(['crestdino', 'clubdino', 'clubdino', 'clubdino', 'clubdino']);
    puff(b);
    const ev = turn(b);
    expect([used(ev, foe(b)), came(ev), living(b, 'enemy').length]).toEqual([[skill], [], 5]);
  });

  it('부를 만큼 불렀거나 자리가 꽉 찼으면 온다고 귀띔하지 않는다', () => {
    const [tired, full] = [camp(), camp(['crestdino', 'clubdino', 'clubdino', 'clubdino', 'clubdino'])];
    for (let i = 0; i < most; i++) {
      puff(tired);
      turn(tired);
      for (const x of foes(tired).slice(2)) x.gone = true;
    }
    const seen = [tired, full].map((b) => {
      puff(b);
      return [plan(foe(b)), (advice(b, hero(b, 'warrior'), true) ?? '').includes(MOBS[mob].name), came(turn(b))];
    });
    expect(seen).toEqual([[skill, false, []], [skill, false, []]]);
  });

  it('불려 온 것은 쓰러뜨려도 얻을 것이 없다', () => {
    const b = camp(['crestdino', 'clawdino']);
    puff(b);
    turn(b);
    const [born, called] = [foe(b, 1), foe(b, 2)];
    const slay = (u: Unit): unknown[] => {
      const { coins } = b;
      const ev = still(b, { warrior: hit(Object.assign(frail(u), { evade: 0 })) });
      return [fell(ev, u), b.slain.length, b.coins > coins, all(ev, 'exp').length > 0];
    };
    expect([slay(called), slay(born)]).toEqual([[true, 0, false, false], [true, 1, true, true]]);
  });
});

describe('두꺼운 등딱지', () => {
  const { by } = TRAITS.thick;
  const forge = (heroes: ClassId[] = ['warrior', 'mage']): Battle => {
    const b = pit(heroes, ['clubdino', 'clawdino']);
    // blow가 셈하는 힘과 맞춘다
    for (const u of living(b, 'ally')) u.atk = 1_000;
    b.momentum = 100;
    return b;
  };
  /** 운을 뺀 이만큼의 한 대가 튕기는 문턱의 이 몫이 되게 최대 체력을 맞춘다 */
  const sized = (u: Unit, n: number, part: number): Unit => Object.assign(u, { hp: n / part / by, maxHp: n / part / by });
  const blocks = (ev: BattleEvent[], u: Unit): number => all(ev, 'block').filter((e) => e.uid === u.uid && e.thick).length;
  const swing = (b: Battle): number => blow(b, hero(b, 'warrior'), foe(b), 'normal');

  it('문턱에 딱 닿으면 들어가고, 하나라도 모자라면 튕긴다', () => {
    const limit = 600;
    /** 운까지 똑같은 싸움에서 이 공격력으로 친 한 대 */
    const strike = (atk: number, maxHp: number): { ev: BattleEvent[]; u: Unit } => {
      const b = forge(['warrior']);
      const u = Object.assign(foe(b), { hp: maxHp, maxHp });
      hero(b, 'warrior').atk = atk;
      return { ev: still(b, { warrior: hit(u) }), u };
    };
    const big = strike(1_000_000, 1);
    const rate = damage(big.ev, big.u)[0]! / 1_000_000;
    const seen = [limit, limit - 1].map((n) => {
      const { ev, u } = strike(n / rate, limit / by);
      return [damage(ev, u), blocks(ev, u), limit / by - u.hp];
    });
    expect(seen).toEqual([[[limit], 0, limit], [[], 1, 0]]);
  });

  it('여러 번 때리는 기술은 더하지 않고 한 대씩 본다', () => {
    const b = forge();
    freeze(b);
    const u = sized(foe(b), swing(b) * STATUSES.double.by, 0.9);
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([damage(ev, u), blocks(ev, u)]).toEqual([[], STATUSES.double.hits]);
  });

  it('자세와 걸린 상태가 바꾼 뒤의 피해로 본다', () => {
    const ways: [string, number, boolean, (b: Battle, u: Unit) => Order][] = [
      ['그대로', 0.9, false, (_, u) => hit(u)],
      ['맹공', 0.9, true, (_, u) => hit(u, 'assault')],
      ['쇠약', 0.9, true, (_, u) => (Object.assign(u.status, { curse: 3 }), hit(u))],
      ['강신', 0.9, true, (b, u) => (Object.assign(hero(b, 'warrior').status, { might: 3 }), hit(u))],
      ['세게', 1.2, true, (_, u) => hit(u)],
      ['수비로 친 것', 1.2, false, (_, u) => hit(u, 'guard')],
    ];
    for (const [name, part, lands, order] of ways) {
      const b = forge();
      freeze(b);
      const u = sized(foe(b), swing(b), part);
      const ev = still(b, { warrior: order(b, u) });
      expect([damage(ev, u).length, blocks(ev, u)], name).toEqual(lands ? [1, 0] : [0, 1]);
    }
  });

  it('적이 수비 자세로 받아 줄어든 피해도 문턱에 못 미치면 튕긴다', () => {
    const b = forge();
    freeze(b);
    const u = sized(foe(b), swing(b), 1.2);
    u.stance = 'guard';
    const ev = turn(b, { warrior: hit(u) });
    expect([damage(ev, u), blocks(ev, u)]).toEqual([[], 1]);
  });

  it('무너져 있으면 약한 공격도 튕기지 않는다', () => {
    const b = forge();
    freeze(b);
    const u = sized(foe(b), swing(b), 0.3);
    u.status.broken = 2;
    expect(damage(still(b, { warrior: hit(u) }), u)).toHaveLength(1);
  });

  it('독과 화상은 아무리 약해도 듣는다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = forge();
      const u = Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 10 } });
      const ev = still(b);
      expect([damage(ev, u, s).length, blocks(ev, u)], s).toEqual([1, 0]);
    }
  });

  it('튕긴 칼에서는 독이 묻지 않는다', () => {
    for (const [part, sticks] of [[0.5, []], [2, ['e1']]] as const) {
      const b = forge(['rogue']);
      freeze(b);
      const r = hero(b, 'rogue');
      r.status.venom = 3;
      const u = sized(foe(b), blow(b, r, foe(b), 'normal'), part);
      expect(marks(still(b, { rogue: hit(u) }), 'poison'), `${part}`).toEqual(sticks);
    }
  });

  it('튕긴 잔불도 불은 남긴다', () => {
    const b = forge();
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'ember', foe(b)) });
    expect([damage(ev, foe(b), 'skill'), blocks(ev, foe(b)), marks(ev, 'burn'), damage(ev, foe(b), 'burn').length]).toEqual([[], 1, ['e1'], 1]);
  });

  it('튕긴 공격은 연계를 터뜨리지 않아 얼음이 그대로 남는다', () => {
    const b = forge();
    const u = foe(b);
    u.status.frost = 5;
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'quake', u) });
    expect([damage(ev, u), all(ev, 'link'), has(u, 'frost')]).toEqual([[], [], true]);
  });

  it('튕겨도 묻어 있던 독은 한꺼번에 탄다', () => {
    const b = forge();
    const u = Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: 100 } });
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([blocks(ev, u), all(ev, 'link').map((e) => e.link), damage(ev, u, 'hit').length, has(u, 'poison')]).toEqual([1, ['wildfire'], 1, false]);
  });

  it('모두를 때리는 기술과 합격기도 약하면 저만 튕겨 내고 곁의 것은 맞는다', () => {
    const ways: [string, Partial<Record<ClassId, (b: Battle) => Order>>][] = [
      ['벼락', { mage: (b) => cast(hero(b, 'mage'), 'thunder') }], ['불칼', { warrior: () => does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) }],
    ];
    for (const [name, orders] of ways) {
      const b = forge();
      const ev = still(b, Object.fromEntries(Object.entries(orders).map(([cls, order]) => [cls, order(b)])));
      expect([damage(ev, foe(b)), blocks(ev, foe(b)), damage(ev, foe(b, 1), 'skill').length], name).toEqual([[], 1, 1]);
    }
  });
});

describe('날갯바람', () => {
  const cliff = (heroes: ClassId[] = ['warrior', 'rogue', 'mage']): Battle => hardy(pit(heroes, ['pterosaur', 'clubdino']), 1_000_000);
  const poses = ['assault', 'guard', 'first', 'counter'] as const;
  /** 익룡이 전사를 먼저 치고, 이어서 갑옷공룡이 친다. swoops가 아니면 익룡은 가만히 있는다 */
  const raid = (b: Battle, orders: Partial<Record<ClassId, Order>>, swoops = true): BattleEvent[] => {
    freeze(b);
    if (swoops) Object.assign(foe(b), { atk: 1_000, spd: 500, plan: { kind: 'attack', target: 'warrior' } });
    Object.assign(foe(b, 1), { atk: 1_000, spd: 400, plan: { kind: 'attack', target: 'warrior' } });
    return turn(b, orders);
  };
  const loosed = (ev: BattleEvent[]): string[] => all(ev, 'quirk').filter((e) => e.trait === 'gale').map((e) => e.uid);
  /** 보통 자세로 맞을 때에 견준 두 대의 배율 */
  const depths = (b: Battle, ev: BattleEvent[]): number[] => {
    const w = hero(b, 'warrior');
    const bare = blow(b, foe(b, 1), Object.assign(w, { stance: 'normal' }), 'normal');
    return damage(ev, w).map((n) => n / bare);
  };

  it('그 한 대는 잡은 자세로 받고, 그 뒤의 적에게는 보통 자세로 맞는다', () => {
    for (const pose of poses) {
      const b = cliff();
      const ev = raid(b, { warrior: does({ kind: 'rest' }, pose) });
      const [one, two] = depths(b, ev);
      expect([loosed(ev), near(one!, STANCES[pose].take, 0.08), near(two!, 1, 0.08)], pose).toEqual([['warrior'], true, true]);
    }
  });

  it('다음 턴에는 다시 자세를 잡는다', () => {
    const b = cliff();
    const guard = { warrior: does({ kind: 'rest' }, 'guard') };
    raid(b, guard);
    expect(depths(b, raid(b, guard, false)).map((n) => near(n, STANCES.guard.take, 0.08))).toEqual([true]);
  });

  it('기술로 치면 앞줄에서 맞은 사람이 모두 풀리고 뒷줄은 그대로다', () => {
    const b = cliff();
    freeze(b);
    will(Object.assign(foe(b), { spd: 500 }), 'winggust');
    const guard = does({ kind: 'rest' }, 'guard');
    expect(loosed(turn(b, { warrior: guard, rogue: guard, mage: guard })).sort()).toEqual(['rogue', 'warrior']);
  });

  it('반격 자세가 풀리면 되받아치지 못하고, 제 차례에 보통 자세로 친다', () => {
    const b = cliff();
    const ev = raid(b, { warrior: hit(foe(b, 1), 'counter') });
    expect(all(ev, 'melee').filter((e) => e.uid === 'warrior').map((e) => [e.target, e.counter ?? false])).toEqual([[foe(b, 1).uid, false]]);
  });

  it('맹공이 풀린 사람은 보통 자세의 힘으로 친다', () => {
    const b = cliff();
    freeze(b);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    Object.assign(w, { atk: 1_000, spd: 1 });
    const plain = blow(b, w, u, 'normal');
    expect(near(damage(raid(b, { warrior: hit(u, 'assault') }), u)[0]! / plain, 1, 0.08)).toBe(true);
  });

  it('무적이거나 피했으면 풀리지 않고, 이미 보통 자세면 알리지 않는다', () => {
    const wards: [string, (w: Unit) => void, StanceId][] = [['무적', (w) => void (w.status.vajra = 2), 'guard'], ['회피', (w) => void (w.evade = 1), 'guard'], ['보통', () => undefined, 'normal']];
    for (const [name, ward, pose] of wards) {
      const b = cliff();
      ward(hero(b, 'warrior'));
      const ev = raid(b, { warrior: does({ kind: 'rest' }, pose) });
      expect([loosed(ev), hero(b, 'warrior').stance], name).toEqual([[], pose]);
    }
  });
});

describe('체온 나누기', () => {
  const herd = (mobs: DenMob[] = ['penguin', 'penguin', 'penguin'], hp = [900_000, 600_000, 300_000]): Battle => {
    const b = hardy(pit(['warrior', 'mage'], mobs));
    foes(b).forEach((u, i) => (u.hp = hp[i] ?? u.hp));
    return b;
  };
  const left = (b: Battle): number[] => foes(b).map((u) => u.hp);

  it('턴이 끝나면 같은 것들끼리 체력을 고르게 나누고, 합은 그대로다', () => {
    const b = herd();
    const ev = still(b);
    expect(left(b)).toEqual([600_000, 600_000, 600_000]);
    expect(all(ev, 'even').map((e) => e.shares)).toEqual([foes(b).map((u) => ({ uid: u.uid, hp: 600_000 }))]);
  });

  it('나누어떨어지지 않아도 반올림한 만큼만 어긋나고, 다음 턴에 또 어긋나지 않는다', () => {
    for (const odd of [1, 2, 4, 5]) {
      const b = herd(undefined, [900_000 + odd, 600_000, 300_000]);
      const whole = sum(left(b));
      still(b);
      const after = left(b);
      expect([new Set(after).size, Math.abs(sum(after) - whole) <= after.length / 2], `${odd}`).toEqual([1, true]);
      expect([all(still(b), 'even'), left(b)], `${odd}`).toEqual([[], after]);
    }
  });

  it('그 턴에 쓰러진 것은 빼고 살아 있는 것끼리 나눈다', () => {
    const b = herd();
    const ev = still(b, { warrior: hit(frail(foe(b))) });
    expect([fell(ev, foe(b)), left(b)]).toEqual([true, [0, 450_000, 450_000]]);
  });

  it('때린 것과 독으로 깎인 것까지 그 턴에 나눈다', () => {
    const b = herd(undefined, [600_000, 600_000, 600_000]);
    Object.assign(foe(b, 1), { status: { poison: 3 }, sting: { poison: 30_000 } });
    const ev = still(b, { warrior: hit(foe(b)) });
    const lost = sum(damage(ev, foe(b))) + 30_000;
    expect(left(b)).toEqual(new Array<number>(3).fill(Math.round((1_800_000 - lost) / 3)));
  });

  it('다른 몹은 끼지 않는다', () => {
    const b = herd(['penguin', 'seal', 'penguin', 'reindeer'], [900_000, 100_000, 300_000, 200_000]);
    still(b);
    expect(left(b)).toEqual([600_000, 100_000, 600_000, 200_000]);
  });

  it('하나뿐이거나 이미 고르면 나누지 않는다', () => {
    for (const b of [herd(['penguin', 'seal'], [500_000, 900_000]), herd(undefined, [500_000, 500_000, 500_000])]) {
      const before = left(b);
      expect([all(still(b), 'even'), left(b)]).toEqual([[], before]);
    }
  });

  it('굳은 것은 끼지 못한다', () => {
    const b = herd();
    foe(b).status.stun = 3;
    still(b);
    expect(left(b)).toEqual([900_000, 450_000, 450_000]);
  });
});

describe('찬 입김', () => {
  const { turns } = TRAITS.chiller;
  const shore = (heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, ['seal', 'reindeer']));
    b.momentum = 100;
    return b;
  };
  /** 물범이 이 사람에게 입김을 분다. 적지 않으면 우리가 모두 움직인 다음이다 */
  const puff = (b: Battle, whom: ClassId, orders: Partial<Record<ClassId, Order>> = {}, spd = 1): BattleEvent[] => {
    freeze(b);
    will(Object.assign(foe(b), { spd }), 'frostbreath', whom);
    return turn(b, orders);
  };
  /** 쉬지 않고 순록을 친다 */
  const busy = (b: Battle, cls: ClassId): Partial<Record<ClassId, Order>> => ({ [cls]: hit(foe(b, 1)) });
  const chill = (u: Unit, n: number): Unit => {
    u.status.chilled = Infinity;
    u.mem.chilled = n;
    return u;
  };
  const layers = (ev: BattleEvent[]): (number | undefined)[] => all(ev, 'status').filter((e) => e.status === 'chilled' && e.on).map((e) => e.n);

  it('맞을 때마다 한 겹씩 쌓이고, 다 차면 턴이 끝날 때 얼어 다음 턴에만 움직이지 못한다', () => {
    const b = shore(['warrior']);
    const w = hero(b, 'warrior');
    const seen = Array.from({ length: turns }, () => {
      const n = layers(puff(b, 'warrior', busy(b, 'warrior')));
      return [n, canAct(w)];
    });
    expect(seen).toEqual(Array.from({ length: turns }, (_, i) => [[i + 1], i < turns - 1]));
    expect(has(w, 'chilled')).toBe(false);
    const swings = Array.from({ length: 2 }, () => all(still(b, busy(b, 'warrior')), 'melee').length);
    expect(swings).toEqual([0, 1]);
  });

  it('한참 맞지 않아도 저절로 녹지 않는다', () => {
    const b = shore(['warrior']);
    puff(b, 'warrior', busy(b, 'warrior'));
    for (let i = 0; i < 5; i++) still(b, busy(b, 'warrior'));
    expect(layers(puff(b, 'warrior', busy(b, 'warrior')))).toEqual([2]);
  });

  it('기본 공격에 맞거나 수비로 받아도 쌓인다', () => {
    const b = shore(['warrior']);
    freeze(b);
    Object.assign(foe(b), { spd: 1, plan: { kind: 'attack' } });
    expect(layers(turn(b, busy(b, 'warrior')))).toEqual([1]);
    expect(layers(puff(b, 'warrior', { warrior: hit(foe(b, 1), 'guard') }, 500))).toEqual([2]);
  });

  it('마지막 겹이 먼저 쌓여도 그 턴에는 움직이고, 그때 쉬면 얼지 않는다', () => {
    for (const [rests, frozen] of [[false, true], [true, false]] as const) {
      const b = shore(['warrior']);
      const w = chill(hero(b, 'warrior'), turns - 1);
      const ev = puff(b, 'warrior', rests ? {} : busy(b, 'warrior'), 500);
      expect([layers(ev), all(ev, 'melee').length, canAct(w)], String(rests)).toEqual([[turns], rests ? 0 : 1, !frozen]);
    }
  });

  it('쉬거나 불 기술을 쓰면 모두 녹고, 다른 일로는 녹지 않는다', () => {
    const ways: [string, boolean, (b: Battle, m: Unit) => Order][] = [
      ['쉬기', true, () => REST], ['화염부', true, (b, m) => cast(m, 'fire', foe(b))], ['지옥업화', true, (b, m) => cast(m, 'hell', foe(b))], ['잔불', true, (b, m) => cast(m, 'ember', foe(b))], ['별똥별', true, (_, m) => cast(m, 'meteor')],
      ['기본 공격', false, (b) => hit(foe(b, 1))], ['벼락', false, (_, m) => cast(m, 'thunder')], ['서릿발', false, (b, m) => cast(m, 'frost', foe(b))], ['고기', false, () => does({ kind: 'item', item: 'meat', target: 'mage' })],
    ];
    for (const [name, melts, order] of ways) {
      const b = shore();
      const m = chill(hero(b, 'mage'), turns - 1);
      still(b, { mage: order(b, m) });
      expect(has(m, 'chilled'), name).toBe(!melts);
    }
  });

  it('불 합격기에 함께 나선 두 사람은 모두 녹고, 다른 합격기로는 녹지 않는다', () => {
    for (const id of COMBO_IDS.filter((c) => !COMBOS[c].washes)) {
      const b = shore();
      const [lead, mate] = COMBOS[id].pair;
      const pair = [lead, mate].map((cls) => chill(hero(b, cls), turns - 1));
      const other = chill(hero(b, PARTY.find((c) => c !== lead && c !== mate)!), turns - 1);
      const ev = still(b, { [lead]: does({ kind: 'combo', combo: id, mate, target: foe(b).uid }), [other.uid]: hit(foe(b, 1)) });
      const fiery = COMBOS[id].blow?.elem === 'fire';
      expect([all(ev, 'combo').length, ...pair.map((u) => has(u, 'chilled')), has(other, 'chilled')], id).toEqual([1, !fiery, !fiery, true]);
    }
  });

  it('정화와 부적과 명줄잇기로 씻긴다', () => {
    const ways: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['정화', (b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') })], ['부적', () => ({ taoist: does({ kind: 'item', item: 'talisman', target: 'warrior' }) })],
      ['명줄잇기', () => ({ rogue: does({ kind: 'combo', combo: 'lifeline', mate: 'taoist' }) })],
    ];
    for (const [name, orders] of ways) {
      const b = shore();
      const w = chill(hero(b, 'warrior'), turns - 1);
      still(b, { ...busy(b, 'warrior'), ...orders(b) });
      expect(has(w, 'chilled'), name).toBe(false);
    }
  });

  it('무적에 막히거나 피했으면 쌓이지 않는다', () => {
    const wards: ((w: Unit) => void)[] = [(w) => void (w.status.vajra = 2), (w) => void (w.evade = 1)];
    for (const ward of wards) {
      const b = shore(['warrior']);
      const w = chill(hero(b, 'warrior'), turns - 1);
      ward(w);
      expect([layers(puff(b, 'warrior', busy(b, 'warrior'))), canAct(w)]).toEqual([[], true]);
    }
  });

  it('마비를 버티는 동안에는 다 차도 얼지 않는다', () => {
    const b = shore(['warrior']);
    const w = chill(hero(b, 'warrior'), turns - 1);
    w.status.steady = 3;
    const ev = puff(b, 'warrior', busy(b, 'warrior'));
    expect([layers(ev), canAct(w), said(ev).includes('얼었다')]).toEqual([[turns], true, false]);
  });

  it('얼어 있는 동안 맞은 것은 첫 겹부터 다시 쌓인다', () => {
    const b = shore(['warrior']);
    chill(hero(b, 'warrior'), turns - 1);
    puff(b, 'warrior', busy(b, 'warrior'));
    expect(canAct(hero(b, 'warrior'))).toBe(false);
    const ev = puff(b, 'warrior', busy(b, 'warrior'));
    expect([layers(ev), canAct(hero(b, 'warrior'))]).toEqual([[1], true]);
  });
});

describe('줄줄이 넘어지기', () => {
  /** 이만큼씩 남은 나그네쥐들 앞의 힘센 사람들 */
  const file = (hp: number[], mobs: DenMob[] = hp.map(() => 'lemming')): Battle => {
    const b = hardy(pit(PARTY, mobs));
    foes(b).forEach((u, i) => (u.hp = hp[i]!));
    for (const x of living(b, 'ally')) x.atk = 10_000;
    b.momentum = 100;
    return b;
  };
  const FULL_HP = 1_000_000;
  const tripped = (ev: BattleEvent[]): string[] => all(ev, 'quirk').filter((e) => e.trait === 'domino').map((e) => e.uid);
  const singles: [string, ClassId, (b: Battle, u: Unit) => Order][] = [
    ['기본 공격', 'warrior', (_, u) => hit(u)], ['하늘베기', 'warrior', (b, u) => cast(hero(b, 'warrior'), 'skysplit', u)], ['화염부', 'mage', (b, u) => cast(hero(b, 'mage'), 'fire', u)],
    ['십자베기', 'warrior', (_, u) => does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid })],
  ];

  it('하나를 겨눠 쓰러뜨리고 남은 피해만큼 다음 것이 다친다', () => {
    for (const [name, cls, order] of singles) {
      const b = file([1_000, FULL_HP, FULL_HP]);
      const ev = still(b, { [cls]: order(b, foe(b)) });
      const rest = damage(ev, foe(b))[0]! - 1_000;
      expect(rest, name).toBeGreaterThan(0);
      expect([tripped(ev), foe(b, 1).hp, foe(b, 2).hp], name).toEqual([[foe(b, 1).uid], FULL_HP - rest, FULL_HP]);
    }
  });

  it('다음 것도 쓰러지면 그러고도 남은 만큼이 셋째에게 넘어간다', () => {
    const b = file([1_000, 700, FULL_HP]);
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([fell(ev, foe(b)), fell(ev, foe(b, 1)), foe(b, 2).hp]).toEqual([true, true, FULL_HP - (damage(ev, foe(b))[0]! - 1_700)]);
  });

  it('쓰러지지 않았거나 다음 것이 없으면 넘어가지 않는다', () => {
    const b = file([FULL_HP, FULL_HP]);
    const c = file([1_000, FULL_HP], ['lemming', 'penguin']);
    expect([b, c].map((x) => [tripped(still(x, { warrior: hit(foe(x)) })), foe(x, 1).hp])).toEqual([[[], FULL_HP], [[], FULL_HP]]);
  });

  it('사이에 선 다른 몹은 건너뛴다', () => {
    const b = file([1_000, FULL_HP, FULL_HP], ['lemming', 'reindeer', 'lemming']);
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([tripped(ev), foe(b, 1).hp, foe(b, 2).hp < FULL_HP]).toEqual([[foe(b, 2).uid], FULL_HP, true]);
  });

  it('다음 것이 수비 자세여도 줄지 않고 그대로 넘어간다', () => {
    const b = file([1_000, FULL_HP]);
    freeze(b);
    foe(b, 1).stance = 'guard';
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(foe(b, 1).hp).toBe(FULL_HP - (damage(ev, foe(b))[0]! - 1_000));
  });

  it('모두를 때린 것으로 쓰러지면 남은 피해가 넘어가지 않는다', () => {
    const ways: [string, ClassId, (b: Battle) => Order][] = [
      ['벼락', 'mage', (b) => cast(hero(b, 'mage'), 'thunder')], ['땅울림', 'warrior', (b) => cast(hero(b, 'warrior'), 'quake')],
      ['불칼', 'warrior', () => does({ kind: 'combo', combo: 'flamesword', mate: 'mage' })], ['별똥별', 'mage', (b) => cast(hero(b, 'mage'), 'meteor')],
    ];
    const seen = ways.map(([name, cls, order]) => {
      const b = file([1_000, FULL_HP]);
      const first = still(b, { [cls]: order(b) });
      const ev = name === '별똥별' ? still(b) : first;
      expect(fell(ev, foe(b)), name).toBe(true);
      return [name, tripped(ev), damage(ev, foe(b, 1)).filter((n) => n > 0).length - damage(ev, foe(b, 1), 'burn').length];
    });
    expect(seen).toEqual(ways.map(([name]) => [name, [], 1]));
  });

  it('독과 화상으로 쓰러지면 남은 피해가 넘어가지 않는다', () => {
    const seen = (['poison', 'burn'] as const).map((s) => {
      const b = file([1_000, FULL_HP]);
      Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 5_000 } });
      const ev = still(b);
      return [s, fell(ev, foe(b)), tripped(ev), foe(b, 1).hp];
    });
    expect(seen).toEqual([['poison', true, [], FULL_HP], ['burn', true, [], FULL_HP]]);
  });
});

describe('놀람', () => {
  const { skill } = traitIn('reindeer', 'skittish');
  const plains = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['reindeer', 'penguin']): Battle => {
    const b = hardy(pit(heroes, mobs), 1_000_000);
    b.momentum = 100;
    return b;
  };
  const thunder = (b: Battle): Partial<Record<ClassId, Order>> => ({ mage: cast(hero(b, 'mage'), 'thunder') });
  const clash = (id: ComboId, b: Battle): Partial<Record<ClassId, Order>> => ({ [COMBOS[id].pair[0]]: does({ kind: 'combo', combo: id, mate: COMBOS[id].pair[1], target: foe(b).uid }) });

  it('모두를 때리는 기술과 합격기 여섯에 놀라 우리 모두를 들이받는다', () => {
    const ways: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['벼락', thunder], ['땅울림', (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake') })], ...COMBO_IDS.map((id): [string, (b: Battle) => Partial<Record<ClassId, Order>>] => [id, (b) => clash(id, b)]),
    ];
    for (const [name, orders] of ways) {
      const b = plains();
      const ev = still(b, orders(b));
      expect([used(ev, foe(b)), prey(ev, foe(b)).sort()], name).toEqual([[skill], [...PARTY].sort()]);
    }
  });

  it('하나를 겨눈 기술과 우리에게 쓰는 기술과 쉬기에는 놀라지 않는다', () => {
    const quiet: [ClassId, SkillId][] = [
      ['warrior', 'double'], ['warrior', 'pierce'], ['warrior', 'skysplit'], ['warrior', 'roar'], ['rogue', 'smoke'], ['rogue', 'vital'], ['mage', 'fire'], ['mage', 'hell'], ['mage', 'shock'],
      ['taoist', 'heal'], ['taoist', 'healall'], ['taoist', 'purify'], ['taoist', 'vajra'], ['taoist', 'judge'],
    ];
    for (const [cls, id] of quiet) {
      const b = plains();
      const u = hero(b, cls);
      const ev = still(b, { [cls]: cast(u, id, id === 'heal' ? u : foe(b, 1)) });
      expect([all(ev, 'skill').some((e) => e.skill === id), used(ev, foe(b))], id).toEqual([true, []]);
    }
    const b = plains();
    expect(used(still(b, { warrior: hit(foe(b)), rogue: does({ kind: 'item', item: 'meat', target: 'rogue' }) }), foe(b))).toEqual([]);
  });

  it('별똥별은 부를 때에도 떨어질 때에도 놀라지 않는다', () => {
    const b = plains();
    const rounds = [still(b, { mage: cast(hero(b, 'mage'), 'meteor') }), still(b)];
    expect([damage(rounds[1]!, foe(b)).length, rounds.map((ev) => used(ev, foe(b)))]).toEqual([1, [[], []]]);
  });

  it('놀란 그 자리에서, 다음 사람이 움직이기 전에 들이받는다', () => {
    const b = plains();
    quick(hero(b, 'mage'));
    const ev = still(b, { ...thunder(b), warrior: hit(foe(b)) });
    const order = [at(ev, { t: 'skill', skill: 'thunder' }), at(ev, { t: 'mobskill', skill }), at(ev, { t: 'melee', uid: 'warrior' })];
    expect([order.includes(-1), [...order].sort((x, y) => x - y)]).toEqual([false, order]);
  });

  it('한 턴에 두 번 요란해도 한 번만 놀라고, 다음 턴에는 다시 놀란다', () => {
    const b = plains();
    const first = still(b, { ...thunder(b), warrior: cast(hero(b, 'warrior'), 'quake') });
    expect([all(first, 'skill').length, used(first, foe(b))]).toEqual([2, [skill]]);
    expect(used(still(b, clash('cross', b)), foe(b))).toEqual([skill]);
  });

  it('굳거나 홀렸으면 놀라지 않는다', () => {
    for (const s of ['stun', 'charm'] as const satisfies StatusId[]) {
      const b = plains();
      foe(b).status[s] = 3;
      expect(used(still(b, thunder(b)), foe(b)), s).toEqual([]);
    }
  });

  it('그 기술에 쓰러진 것은 들이받지 못한다', () => {
    const b = plains();
    frail(foe(b));
    const ev = still(b, thunder(b));
    expect([fell(ev, foe(b)), used(ev, foe(b))]).toEqual([true, []]);
  });

  it('순록이 둘이면 저마다 한 번씩 들이받는다', () => {
    const b = plains(PARTY, ['reindeer', 'reindeer']);
    const ev = still(b, { ...thunder(b), warrior: cast(hero(b, 'warrior'), 'quake') });
    expect(foes(b).map((u) => used(ev, u))).toEqual([[skill], [skill]]);
  });

  it('들이받아 우리가 모두 쓰러지면 싸움에 지고, 둘째 순록은 나서지 않는다', () => {
    const b = plains(PARTY, ['reindeer', 'reindeer']);
    for (const u of living(b, 'ally')) u.hp = 1;
    for (const u of foes(b)) u.atk = 100_000;
    // 다른 사람이 쉬어 체력을 되찾기 전에 놀라게 한다
    quick(hero(b, 'mage'));
    const ev = still(b, thunder(b));
    expect([b.over, foes(b).map((u) => all(ev, 'act').some((e) => e.uid === u.uid))]).toEqual(['lose', [true, false]]);
  });
});

describe('신기루', () => {
  const { hint } = traitIn('fennec', 'mirage');
  const dune = (heroes: ClassId[] = ['warrior', 'mage'], mobs: DenMob[] = ['fennec', 'camel']): Battle => hardy(pit(heroes, mobs));
  /** 여우가 때리는 턴. 이름을 적은 사람만 여우보다 빠르다 */
  const chase = (b: Battle, fast: ClassId[], orders: Partial<Record<ClassId, Order>>): BattleEvent[] => {
    for (const u of living(b, 'ally')) u.spd = fast.includes(u.cls!) ? 500 : 1;
    Object.assign(foe(b), { spd: 100, stance: 'normal', plan: { kind: 'attack' } });
    return turn(b, orders);
  };

  it('싸움의 첫 턴부터, 저보다 먼저 움직인 사람의 공격은 빗나가고 늦게 움직인 사람의 공격은 맞는다', () => {
    const b = dune();
    const u = foe(b);
    expect([b.round, u.tell?.text]).toEqual([1, hint]);
    const early = chase(b, ['mage'], { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(early, 'miss').map((e) => e.uid), damage(early, u)]).toEqual([[u.uid], []]);
    const tardy = chase(b, [], { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(tardy, 'miss'), damage(tardy, u).length]).toEqual([[], 1]);
  });

  it('걷혔다가도 다음 턴이 되면 다시 헛것이 된다', () => {
    const b = dune();
    for (let i = 0; i < 4; i++) {
      expect(foe(b).form, `${i}`).toBe(1);
      expect(forms(chase(b, [], {}), foe(b))).toEqual([0, 1]);
    }
  });

  it('빠른 사람도 수비나 반격 자세로 늦게 나서면 맞힌다', () => {
    const b = dune();
    const u = foe(b);
    expect(damage(chase(b, ['warrior'], { warrior: hit(u, 'guard') }), u).length).toBe(1);
    expect(damage(chase(b, ['mage'], { mage: cast(hero(b, 'mage'), 'fire', u, 1, 'counter') }), u).length).toBe(1);
  });

  it('여우를 되받아치는 것은 맞는다', () => {
    const b = dune(['warrior']);
    const u = foe(b);
    const ev = chase(b, ['warrior'], { warrior: hit(u, 'counter') });
    expect([all(ev, 'melee').some((e) => e.counter), damage(ev, u).length]).toEqual([true, 1]);
  });

  it('여우가 선공 자세면 보통 자세로도 맞히고, 더 빠른 사람의 선공은 빗나간다', () => {
    for (const [stance, blows] of [['normal', 1], ['first', 0]] as const) {
      const b = dune(['warrior']);
      const u = foe(b);
      hero(b, 'warrior').spd = 500;
      Object.assign(u, { spd: 100, stance: 'first', plan: { kind: 'attack' } });
      expect(damage(turn(b, { warrior: hit(u, stance) }), u).length, stance).toBe(blows);
    }
  });

  it('먼저 움직여도 모두를 때리는 기술과 합격기는 닿고, 하나만 겨눈 합격기는 빗나간다', () => {
    const b = dune(['warrior', 'mage']);
    const u = foe(b);
    expect(damage(chase(b, ['mage'], { mage: cast(hero(b, 'mage'), 'thunder') }), u).length).toBe(1);
    expect(damage(chase(b, ['warrior'], { warrior: cast(hero(b, 'warrior'), 'quake') }), u).length).toBe(1);
    b.momentum = 100;
    expect(damage(chase(b, [], { warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) }), u, 'skill').length).toBe(1);
    const c = dune(['warrior', 'rogue']);
    c.momentum = 100;
    const cross = chase(c, [], { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(c).uid }) });
    expect([all(cross, 'combo').length, damage(cross, foe(c))]).toEqual([1, []]);
  });

  it('여러 번 때리는 기술은 모두 빗나가고, 앞뒤를 가르는 기술은 뒤에 선 것에만 닿는다', () => {
    const b = dune(['warrior'], ['fennec', 'meerkat']);
    const [u, back] = [foe(b), foe(b, 1)];
    // 망보기와 섞이지 않게 굳혀 둔다
    back.status.stun = 9;
    const double = chase(b, ['warrior'], { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([all(double, 'melee').filter((e) => e.uid === 'warrior').length, damage(double, u)]).toEqual([STATUSES.double.hits, []]);
    const through = chase(b, ['warrior'], { warrior: cast(hero(b, 'warrior'), 'pierce', u) });
    expect([damage(through, u), damage(through, back).length]).toEqual([[], 1]);
  });

  it('곁의 적을 겨눈 공격은 그대로 맞는다', () => {
    const b = dune();
    const camel = foe(b, 1);
    expect(damage(chase(b, ['warrior'], { warrior: hit(camel) }), camel).length).toBe(1);
  });

  it('굳으면 걷히고, 얼기만 하면 제 차례가 올 때까지 그대로다', () => {
    const b = dune();
    const u = foe(b);
    // 늦게 걸어 다음 턴까지 굳힌다
    chase(b, [], { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([canAct(u), u.form]).toEqual([false, 0]);
    expect(damage(turn(b, { warrior: hit(u, 'first') }), u).length).toBe(1);
    const c = dune();
    foe(c).status.frost = 3;
    expect(damage(chase(c, [], { warrior: hit(foe(c)) }), foe(c))).toEqual([]);
  });

  it('빠르기가 같아 운으로 먼저 나섰어도 헛것이라, 마비도 걸리지 않는다', () => {
    const seen = new Set<boolean>();
    for (let seed = 1; seed <= 20; seed++) {
      const b = dune(['mage']);
      const [m, u] = [hero(b, 'mage'), foe(b)];
      b.rng.s = seed;
      m.spd = 100;
      Object.assign(u, { spd: 100, stance: 'normal', plan: { kind: 'attack' } });
      const ev = turn(b, { mage: cast(m, 'shock', u) });
      const first = at(ev, { t: 'skill', uid: m.uid }) < at(ev, { t: 'act', uid: u.uid });
      seen.add(first);
      expect(marks(ev, 'stun'), `씨앗 ${seed}`).toEqual(first ? [] : [u.uid]);
    }
    expect(seen.size).toBe(2);
  });

  it('독과 별똥별은 헛것에도 듣는다', () => {
    const b = dune();
    const u = foe(b);
    Object.assign(u, { status: { poison: 9 }, sting: { poison: 50 } });
    const first = still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    const second = still(b);
    expect([u.form, damage(first, u), damage(second, u, 'poison'), damage(second, u, 'skill').length]).toEqual([1, [50], [50], 1]);
  });

  /** 먼저 움직인 사람이 헛것에 때리지 않는 기술을 거는 턴들 */
  const jinx = (): [BattleEvent[], Unit][] =>
    ([['mage', 'shock'], ['taoist', 'curse']] as const).map(([cls, id]) => {
      const b = dune(['mage', 'taoist']);
      return [chase(b, [cls], { [cls]: cast(hero(b, cls), id, foe(b)) }), foe(b)];
    });

  it('헛것에 건 마비와 쇠약부는 걸리지 않는다', () => {
    for (const [ev, u] of jinx()) expect([marks(ev, 'stun'), marks(ev, 'curse'), prey(ev, u).length]).toEqual([[], [], 1]);
  });

  it('헛것에 건 마비와 쇠약부도 빗나갔다고 알린다', () => {
    for (const [ev, u] of jinx()) expect(all(ev, 'miss').map((e) => e.uid)).toEqual([u.uid]);
  });

  it('홀려서 제 차례를 흘려보내도 걷힌다', () => {
    const b = dune();
    const u = foe(b);
    // 앞선 사람의 꽃가루에 홀린 것과 같다
    u.status.charm = 3;
    for (let i = 0; i < 2; i++) expect(damage(chase(b, [], { warrior: hit(u) }), u).length, `${i}`).toBe(1);
  });
});

describe('물주머니', () => {
  const { by } = TRAITS.waterskin;
  const oasis = (mobs: DenMob[] = ['camel', 'dungbeetle'], heroes = PARTY): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const u of living(b, 'ally')) u.mp = 0;
    return b;
  };
  /** 이 낙타가 터져서 저마다 되찾은 마력 */
  const drunk = (ev: BattleEvent[], camel: Unit): Record<string, number> =>
    Object.fromEntries(all(ev, 'mp').filter((e) => e.from === camel.uid).map((e) => [e.uid, e.gain]));
  const share = (u: Unit): number => Math.round(u.maxMp * by);

  it('쓰러뜨리면 서 있는 사람 모두가 최대 마력의 정해진 몫을 되찾고, 때리기만 하면 되찾지 못한다', () => {
    const b = oasis();
    const camel = foe(b);
    hero(b, 'rogue').hp = 0;
    expect(drunk(still(b, { warrior: hit(camel) }), camel)).toEqual({});
    for (const u of living(b, 'ally')) u.mp = 0;
    const ev = still(b, { warrior: hit(frail(camel)) });
    expect(drunk(ev, camel)).toEqual(Object.fromEntries(living(b, 'ally').map((u) => [u.uid, share(u)])));
    expect(hero(b, 'rogue').mp).toBe(0);
  });

  it('최대 마력을 넘지 않는다', () => {
    const b = oasis();
    const m = quick(hero(b, 'warrior'));
    const t = hero(b, 'taoist');
    t.mp = t.maxMp - 1;
    expect(drunk(still(b, { warrior: hit(frail(foe(b))) }), foe(b)).taoist).toBe(1);
    expect([m.mp <= m.maxMp, t.mp]).toEqual([true, t.maxMp]);
  });

  it('둘을 한꺼번에 쓰러뜨리면 두 번 되찾는다', () => {
    const b = oasis(['camel', 'camel', 'dungbeetle']);
    const [one, two, w] = [frail(foe(b)), frail(foe(b, 1)), hero(b, 'warrior')];
    w.mp = w.maxMp;
    const ev = still(b, { warrior: cast(w, 'quake') });
    expect([drunk(ev, one).mage, drunk(ev, two).mage]).toEqual([share(hero(b, 'mage')), share(hero(b, 'mage'))]);
  });

  it('독과 합격기로 쓰러뜨려도, 마지막 적이어도 되찾는다', () => {
    const b = oasis();
    const camel = Object.assign(frail(foe(b)), { status: { poison: 3 }, sting: { poison: 50 } });
    expect(Object.keys(drunk(still(b), camel)).sort()).toEqual([...PARTY].sort());
    const c = oasis(['camel']);
    c.momentum = 100;
    const ev = still(c, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: frail(foe(c)).uid }) });
    expect([c.over, Object.keys(drunk(ev, foe(c))).sort()]).toEqual(['win', [...PARTY].sort()]);
  });

  it('마력이 모자란 사람이 없으면 되찾았다고 알리지 않는다', () => {
    const b = oasis();
    for (const u of living(b, 'ally')) u.mp = u.maxMp;
    const ev = still(b, { warrior: hit(frail(foe(b))) });
    expect([fell(ev, foe(b)), drunk(ev, foe(b)), said(ev).includes('되찾는다')]).toEqual([true, {}, false]);
  });
});

describe('망보기', () => {
  /** 낙타는 앞줄, 미어캣은 뒷줄이다. 전사, 도적, 주술사, 도사의 차례로 나선다 */
  const post = (heroes = PARTY, mobs: DenMob[] = ['camel', 'meerkat']): Battle => {
    const b = hardy(pit(heroes, mobs));
    living(b, 'ally').forEach((u, i) => (u.spd = 900 - 200 * i));
    freeze(b);
    return b;
  };
  /** 이 턴에 이 적을 피하게 한 횟수와 맞은 횟수 */
  const tale = (ev: BattleEvent[], u: Unit): [number, number] => [all(ev, 'miss').filter((e) => e.uid === u.uid).length, damage(ev, u).length];

  it('턴마다 하나만 겨눈 첫 공격은 누구를 겨눴든 피하고, 둘째부터는 맞는다', () => {
    for (const i of [0, 1]) {
      const b = post();
      const to = foe(b, i);
      const both = (): BattleEvent[] => still(b, { rogue: cast(hero(b, 'rogue'), 'backstab', to), mage: cast(hero(b, 'mage'), 'fire', to) });
      for (let n = 0; n < 3; n++) {
        Object.assign(hero(b, 'rogue'), { cooldown: {} });
        expect(tale(both(), to), `${to.name} ${n}`).toEqual([1, 1]);
      }
    }
  });

  it('하나를 피하고 나면 다른 적을 겨눈 것도 맞는다', () => {
    const b = post();
    const [camel, cat] = foes(b) as [Unit, Unit];
    const ev = still(b, { warrior: hit(camel), mage: cast(hero(b, 'mage'), 'fire', cat) });
    expect([tale(ev, camel), tale(ev, cat)]).toEqual([[1, 0], [0, 1]]);
  });

  it('하나만 겨눈 합격기도 피한다', () => {
    const b = post();
    b.momentum = 100;
    const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect([all(ev, 'combo').length, tale(ev, foe(b))]).toEqual([1, [1, 1]]);
  });

  it('여러 번 치면 첫 대만 피한다. 예상 피해도 그렇게 셈한다', () => {
    const b = post();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const double = cast(w, 'double', u);
    const told = forecast(b, w, double)!;
    const ev = still(b, { warrior: double });
    expect(tale(ev, u)).toEqual([1, STATUSES.double.hits - 1]);
    expect(near(sum(damage(ev, u)), told, 0.08)).toBe(true);
  });

  it('모두를 때리는 기술은 피하지 못하고, 그것으로는 알린 것이 되지 않는다', () => {
    const b = post();
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'quake'), mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    const next = at(ev, { t: 'skill', uid: 'mage' });
    expect(foes(b).map((u) => tale(ev.slice(0, next), u))).toEqual([[0, 1], [0, 1]]);
    expect(tale(ev.slice(next), foe(b))).toEqual([1, 0]);
  });

  it('치지 않는 기술은 첫 공격이 아니다', () => {
    const b = post();
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'roar'), taoist: cast(quick(hero(b, 'taoist')), 'curse', foe(b)), mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect([marks(ev, 'curse').length, tale(ev, foe(b))]).toEqual([1, [1, 0]]);
  });

  it('미어캣이 굳거나 쓰러지면 첫 공격부터 맞는다', () => {
    for (const how of ['stun', 'fall'] as const) {
      const b = post();
      const [camel, cat] = foes(b) as [Unit, Unit];
      if (how === 'stun') cat.status.stun = 2;
      else cat.hp = 0;
      expect(tale(still(b, { warrior: hit(camel) }), camel), how).toEqual([0, 1]);
    }
  });
});

describe('공 굴리기', () => {
  const { by, most } = TRAITS.rolling;
  const { skill }: { skill: MobSkillId } = traitIn('dungbeetle', 'rolling');
  const ROWS: [ClassId[], ClassId[]] = [['warrior', 'rogue'], ['mage', 'taoist']];
  const slope = (heroes = PARTY): Battle => {
    const b = pit(heroes, ['dungbeetle', 'camel']);
    foe(b).atk = 1_000;
    return b;
  };
  /** 쇠똥구리가 우리가 모두 움직인 다음에 보통 자세로 한 번 구른다. 적지 않은 사람은 쉰다 */
  const roll = (b: Battle, poses: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    hardy(b);
    Object.assign(foe(b), { spd: 1, stance: 'normal' });
    foe(b, 1).plan = { kind: 'idle' };
    return turn(b, poses);
  };
  const guard = does({ kind: 'rest' }, 'guard');
  const guards = (list: ClassId[]): Partial<Record<ClassId, Order>> => Object.fromEntries(list.map((c) => [c, guard]));
  /** 굴린 적 없는 공에 견준 세기 */
  const depth = (b: Battle, ev: BattleEvent[], whom: ClassId, bare: number): number => sum(damage(ev, hero(b, whom))) / (bare * MOB_SKILLS[skill].power);

  it('앞줄과 뒷줄을 번갈아 덮치고, 어느 줄인지 미리 알린다', () => {
    const b = slope();
    const u = foe(b);
    for (let i = 0; i < 6; i++) {
      expect([plan(u), u.tell?.text], `${i}`).toEqual([skill, i % 2 ? '뒷줄을 덮친다' : '앞줄을 덮친다']);
      expect(prey(roll(b), u), `${i}`).toEqual(ROWS[i % 2]);
    }
  });

  it('구를 때마다 정해진 몫씩 세지되, 끝이 있다', () => {
    const b = slope();
    const bare = Object.fromEntries(PARTY.map((c) => [c, blow(b, foe(b), hero(b, c), 'normal')]));
    for (let i = 0; i < 9; i++) {
      const whom = ROWS[i % 2]![0]!;
      expect(near(depth(b, roll(b), whom, bare[whom]!), Math.min(most, 1 + by * i), 0.08), `${i}번 굴린 뒤`).toBe(true);
    }
  });

  it('덮칠 줄이 모두 막으면 공이 부서져 한 턴 무너지고, 처음 세기로 돌아간다', () => {
    const b = slope();
    const u = foe(b);
    const bare = blow(b, u, hero(b, 'mage'), 'normal');
    for (let i = 0; i < 4; i++) roll(b);
    expect(u.form).toBe(1);
    const ev = roll(b, guards(ROWS[0]));
    expect([marks(ev, 'broken'), has(u, 'broken'), u.form]).toEqual([[u.uid], true, 0]);
    expect(near(depth(b, roll(b), 'mage', bare), 1, 0.08)).toBe(true);
    expect(has(u, 'broken')).toBe(false);
  });

  it('하나만 막거나 덮치지 않을 줄만 막으면 부서지지 않는다', () => {
    for (const list of [['warrior'], ['rogue'], ['warrior', 'mage', 'taoist'], ROWS[1]] as ClassId[][]) {
      const b = slope();
      expect(marks(roll(b, guards(list)), 'broken'), list.join()).toEqual([]);
    }
  });

  it('무적도 막은 것이고, 반격 자세는 막은 것이 아니다', () => {
    const b = slope();
    hero(b, 'rogue').status.vajra = 1;
    expect(marks(roll(b, guards(['warrior'])), 'broken')).toEqual([foe(b).uid]);
    const c = slope();
    expect(marks(roll(c, { ...guards(['rogue']), warrior: hit(foe(c), 'counter') }), 'broken')).toEqual([]);
  });

  it('숨은 사람도 덮치므로, 그 사람까지 막아야 부서진다', () => {
    for (const [list, broke] of [[['warrior'], false], [ROWS[0], true]] as [ClassId[], boolean][]) {
      const b = slope();
      hero(b, 'rogue').status.hide = 9;
      const ev = roll(b, guards(list));
      expect([prey(ev, foe(b)), marks(ev, 'broken').length > 0], list.join()).toEqual([ROWS[0], broke]);
    }
  });

  it('덮칠 줄이 비었으면 남은 줄을 덮치고, 그 줄이 모두 막으면 부서진다', () => {
    const b = slope();
    for (const c of ROWS[0]) hero(b, c).hp = 0;
    const ev = roll(b, guards(ROWS[1]));
    expect([prey(ev, foe(b)), marks(ev, 'broken')]).toEqual([ROWS[1], [foe(b).uid]]);
  });

  it('남은 줄을 덮칠 때에는 비어 있는 줄을 덮친다고 알리지 않는다', () => {
    const b = slope(['mage', 'taoist']);
    const u = foe(b);
    for (let i = 0; i < 4; i++) {
      expect(u.tell?.text, `${i}`).toBe('뒷줄을 덮친다');
      expect(prey(roll(b), u)).toEqual(ROWS[1]);
    }
  });

  it('이번에 덮쳐 맞을 사람에게는 줄이 비었어도 수비로 받으라고 귀띔한다', () => {
    const b = slope(['mage', 'taoist']);
    for (let i = 0; i < 2; i++) {
      for (const c of ROWS[1]) expect(advice(b, hero(b, c), true), `${i} ${c}`).toContain('모두 수비로 받으면 공이 부서진다');
      roll(b);
    }
  });

  it('굳은 턴에는 구르지 않고, 풀리면 덮칠 차례이던 줄부터 잇는다', () => {
    const b = slope();
    const u = foe(b);
    roll(b);
    u.status.stun = 2;
    expect(used(roll(b), u)).toEqual([]);
    roll(b);
    expect(u.tell?.text).toBe('앞줄을 덮친다');
  });
});

describe('양 세기', () => {
  const { turns } = TRAITS.counting;
  /** 전사, 도적, 주술사, 도사의 차례로 나선다 */
  const meadow = (heroes = PARTY, mobs: DenMob[] = ['cloudsheep', 'thunderbare']): Battle => {
    const b = hardy(pit(heroes, mobs));
    living(b, 'ally').forEach((u, i) => (u.spd = 900 - 200 * i));
    b.momentum = 100;
    return b;
  };
  /** 앞으로 이만큼 움직이면 잠들게 세어 둔다 */
  const primed = (left: number, heroes?: ClassId[], mobs?: DenMob[]): Battle => {
    const b = meadow(heroes, mobs);
    foe(b).mem.count = turns - left;
    return b;
  };
  const bleats = (ev: BattleEvent[]): string[] => all(ev, 'say').filter((e) => e.text.endsWith('마리')).map((e) => e.uid);
  const hits = (b: Battle, who: ClassId[] = PARTY): Partial<Record<ClassId, Order>> => Object.fromEntries(who.map((c) => [c, hit(foe(b, 1))]));

  it('턴을 넘겨 이어 세고, 다섯째로 움직인 사람만 다음 턴 내내 잔다', () => {
    const b = meadow();
    const one = still(b, hits(b));
    expect([bleats(one).length, marks(one, 'stun')]).toEqual([PARTY.length, []]);
    const two = still(b, hits(b, ['warrior', 'rogue']));
    expect([bleats(two).length, marks(two, 'stun')]).toEqual([2, ['warrior']]);
    const asleep = still(b, hits(b, ['warrior', 'rogue']));
    expect(all(asleep, 'melee').map((e) => e.uid)).toEqual(['rogue']);
    expect(all(still(b, hits(b, ['warrior'])), 'melee').map((e) => e.uid)).toEqual(['warrior']);
  });

  it('몇 번째가 잠드는지 머리 위에 띄운다', () => {
    const b = meadow();
    const said = ['다섯 번째가 잠든다', '네 번째가 잠든다', '세 번째가 잠든다', '두 번째가 잠든다', '첫 번째가 잠든다', '다섯 번째가 잠든다'];
    for (const text of said) {
      expect(foe(b).tell?.text).toBe(text);
      still(b, hits(b, ['rogue']));
    }
  });

  it('기본 공격과 기술과 물건과 막힌 기술은 센다', () => {
    const acts: [string, (b: Battle) => Order][] = [
      ['기본 공격', (b) => hit(foe(b, 1))], ['수비 자세로 친 것', (b) => hit(foe(b, 1), 'guard')], ['때리는 기술', (b) => cast(hero(b, 'warrior'), 'quake')], ['때리지 않는 기술', (b) => cast(hero(b, 'warrior'), 'roar')],
      ['반격 자세로 쓴 기술', (b) => cast(hero(b, 'warrior'), 'quake', undefined, 1, 'counter')],
      ['물건', () => does({ kind: 'item', item: 'meat', target: 'warrior' })], ['마력이 모자라 막힌 기술', (b) => (hero(b, 'warrior').mp = 0, cast(hero(b, 'warrior'), 'skysplit', foe(b, 1)))],
    ];
    for (const [name, order] of acts) {
      const b = primed(1, ['warrior', 'mage']);
      const ev = still(b, { warrior: order(b) });
      expect([bleats(ev).length, marks(ev, 'stun')], name).toEqual([1, ['warrior']]);
    }
  });

  it('쉬기와, 반격 자세로 기다리다 되받아친 것과, 굳거나 홀린 것은 세지 않는다', () => {
    const idle: [string, (b: Battle) => Order][] = [
      ['쉬기', () => REST], ['수비 자세로 쉬기', () => does({ kind: 'rest' }, 'guard')], ['반격', (b) => (Object.assign(foe(b, 1), { plan: { kind: 'attack', target: 'warrior' } }), hit(foe(b, 1), 'counter'))],
      ['굳음', (b) => (hero(b, 'warrior').status.stun = 1, hit(foe(b, 1)))], ['홀림', (b) => (hero(b, 'warrior').status.charm = 1, hit(foe(b, 1)))],
    ];
    for (const [name, order] of idle) {
      const b = primed(1, ['warrior', 'mage']);
      freeze(b);
      const ev = turn(b, { warrior: order(b) });
      expect([bleats(ev), marks(ev, 'stun')], name).toEqual([[], []]);
      if (name === '반격') expect(all(ev, 'melee').some((e) => e.counter)).toBe(true);
    }
  });

  it('합격기는 둘로 세고, 다섯째가 짝이면 짝이 잠든다', () => {
    const bulwark = does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' });
    for (const [left, sleeper] of [[1, 'warrior'], [2, 'taoist'], [3, undefined]] as const) {
      const b = primed(left);
      const ev = still(b, { warrior: bulwark });
      expect([bleats(ev).length, marks(ev, 'stun')], `${left}`).toEqual([2, sleeper ? [sleeper] : []]);
    }
  });

  it('무적이거나 버티는 사람은 다섯째여도 잠들지 않고, 처음부터 다시 센다', () => {
    for (const s of ['vajra', 'steady'] as StatusId[]) {
      const b = primed(1);
      hero(b, 'warrior').status[s] = 5;
      expect(marks(still(b, hits(b)), 'stun'), s).toEqual([]);
      expect(living(b, 'ally').every(canAct), s).toBe(true);
      // 뒤이은 셋이 벌써 셋을 세었다
      expect(marks(still(b, hits(b, ['rogue', 'mage'])), 'stun'), s).toEqual(['mage']);
    }
  });

  it('양이 둘이면 맨 앞의 것만 세고, 그것이 굳거나 쓰러지면 다음 것이 센다', () => {
    const b = meadow(PARTY, ['cloudsheep', 'cloudsheep']);
    const [one, two] = foes(b) as [Unit, Unit];
    const act = { warrior: hit(two) };
    expect(bleats(still(b, act))).toEqual([one.uid]);
    one.status.stun = 1;
    expect(bleats(still(b, act))).toEqual([two.uid]);
    expect(bleats(still(b, act))).toEqual([one.uid]);
    one.hp = 0;
    expect(bleats(still(b, act))).toEqual([two.uid]);
  });

  it('양이 모두 굳으면 아무도 세지 않는다', () => {
    const b = primed(1);
    foe(b).status.stun = 1;
    expect(marks(still(b, hits(b)), 'stun')).toEqual([]);
  });
});

describe('맞바람', () => {
  const { by } = TRAITS.headwind;
  const sky = (heroes: ClassId[], mobs: DenMob[] = ['thunderbare', 'wildgoose']): Battle => {
    const b = hardy(pit(heroes, mobs));
    b.momentum = 100;
    return b;
  };
  /** 천둥벌거숭이를 치는 피해가, 기러기가 모두 굳었을 때에 견주어 얼마인지. 같은 씨앗이라 운도 같다 */
  const rate = (heroes: ClassId[], order: (b: Battle) => Partial<Record<ClassId, Order>>, mobs?: DenMob[]): number => {
    const [windy, calm] = [false, true].map((held) => {
      const b = sky(heroes, mobs);
      if (held) for (const x of foes(b).slice(1)) x.status.stun = 9;
      return sum(damage(still(b, order(b)), foe(b)));
    });
    return windy! / calm!;
  };

  it('서 있는 동안 멀리서 치는 기술이 정해진 몫만 듣고, 굳으면 그친다', () => {
    for (const [cls, id] of [['mage', 'fire'], ['mage', 'thunder'], ['taoist', 'judge'], ['rogue', 'backstab'], ['warrior', 'quake']] as [ClassId, SkillId][]) {
      expect(near(rate([cls], (b) => ({ [cls]: cast(hero(b, cls), id, foe(b)) })), by), id).toBe(true);
    }
  });

  it('기본 공격과 가까이서 치는 기술과 합격기는 그대로 듣는다', () => {
    const ways: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['기본 공격', (b) => ({ warrior: hit(foe(b)) })], ['주술사의 기본 공격', (b) => ({ mage: hit(foe(b)) })], ['하늘베기', (b) => ({ warrior: cast(hero(b, 'warrior'), 'skysplit', foe(b)) })], ['연타', (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)) })],
      ['불칼', () => ({ warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) })], ['십자베기', (b) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) })],
    ];
    for (const [name, order] of ways) expect(near(rate(['warrior', 'rogue', 'mage'], order), 1), name).toBe(true);
  });

  it('기러기가 둘이어도 거듭 약해지지 않고, 쓰러지면 그친다', () => {
    expect(near(rate(['mage'], (b) => ({ mage: cast(hero(b, 'mage'), 'fire', foe(b)) }), ['thunderbare', 'wildgoose', 'wildgoose']), by)).toBe(true);
    const b = sky(['mage']);
    const [u, goose, m] = [foe(b), foe(b, 1), hero(b, 'mage')];
    const fire = cast(m, 'fire', u);
    const windy = forecast(b, m, fire)!;
    goose.hp = 0;
    expect(windy / forecast(b, m, fire)!).toBeCloseTo(by, 2);
  });

  it('별똥별은 떨어질 때 부는 바람에 약해진다', () => {
    const fall = (held: boolean): number => {
      const b = sky(['mage']);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      if (held) foe(b, 1).status.stun = 9;
      return sum(damage(still(b), foe(b)));
    };
    expect(near(fall(false) / fall(true), by)).toBe(true);
  });

  it('독과 화상은 그대로 듣고, 적이 멀리서 치는 것도 그대로다', () => {
    const b = sky(['warrior']);
    Object.assign(foe(b), { status: { poison: 3, burn: 3 }, sting: { poison: 1_000, burn: 1_000 } });
    expect(sum(damage(still(b), foe(b)))).toBe(2_000);
    const shoved = (held: boolean): number => {
      const c = sky(['warrior']);
      if (held) foe(c, 1).status.stun = 9;
      freeze(c);
      will(Object.assign(foe(c), { atk: 1_000 }), 'bootkick');
      return sum(damage(turn(c), hero(c, 'warrior')));
    };
    expect(near(shoved(false) / shoved(true), 1)).toBe(true);
  });
});

describe('비구름과 젖음', () => {
  const { turns } = TRAITS.rainy;
  const { skill } = traitIn('cloudjelly', 'rainy');
  const { bane } = STATUSES.wet;
  const cloud = (heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(pit(heroes, ['cloudjelly', 'cloudsheep']));

  it('비를 뿌리면 우리도 적도 저도 젖는다. 숨은 사람도 젖는다', () => {
    const b = cloud(PARTY);
    hero(b, 'rogue').status.hide = 3;
    const u = foe(b);
    expect([plan(u), u.tell?.text]).toEqual([skill, '비를 뿌리려 한다']);
    expect(marks(turn(b), 'wet').sort()).toEqual(b.units.map((x) => x.uid).sort());
  });

  it('정해진 턴 동안 젖어 있고, 모두 마른 다음 턴에 다시 뿌린다', () => {
    const b = cloud();
    const seen = Array.from({ length: 2 * (turns + 1) }, () => {
      const now = [has(hero(b, 'warrior'), 'wet'), has(foe(b, 1), 'wet'), plan(foe(b)) === skill];
      turn(b);
      return now;
    });
    expect(seen).toEqual(Array.from({ length: seen.length }, (_, i) => (i % (turns + 1) === 0 ? [false, false, true] : [true, true, false])));
  });

  it('젖지 않은 사람이 하나라도 있으면 뿌리고, 마른 것이 적뿐이면 뿌리지 않는다', () => {
    const b = cloud();
    for (const u of b.units) u.status.wet = 9;
    delete hero(b, 'mage').status.wet;
    still(b);
    expect(plan(foe(b))).toBe(skill);
    const c = cloud();
    for (const u of living(c, 'ally')) u.status.wet = 9;
    still(c);
    expect(plan(foe(c))).not.toBe(skill);
  });

  it('굳으면 뿌리지 못한다', () => {
    const b = cloud();
    quick(hero(b, 'mage'));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect([used(ev, foe(b)), marks(ev, 'wet')]).toEqual([[], []]);
  });

  /** 젖었을 때 들어간 피해가 마른 때의 몇 배인지. 같은 씨앗이라 운도 같다 */
  const soak = (strike: (wet: boolean) => number): number => strike(true) / strike(false);

  it('젖은 적에게는 번개가 더 듣고 불이 덜 듣는다. 다른 것은 그대로다', () => {
    const ways: [ClassId, SkillId, number][] = [['mage', 'thunder', bane.bolt], ['taoist', 'judge', bane.bolt], ['mage', 'fire', bane.fire], ['mage', 'frost', 1], ['rogue', 'backstab', 1]];
    for (const [cls, id, want] of ways) {
      const n = soak((wet) => {
        const b = cloud([cls]);
        if (wet) foe(b).status.wet = 9;
        return sum(damage(still(b, { [cls]: cast(hero(b, cls), id, foe(b)) }), foe(b)));
      });
      expect(near(n, want), id).toBe(true);
    }
  });

  it('젖은 우리에게도 같은 배율로 듣는다', () => {
    const ways: [MobSkillId, number][] = [['bulbbump', bane.bolt], ['rocketfire', bane.fire], ['bootkick', 1]];
    for (const [id, want] of ways) {
      const n = soak((wet) => {
        const b = cloud(['warrior']);
        const w = hero(b, 'warrior');
        if (wet) w.status.wet = 9;
        freeze(b);
        will(Object.assign(foe(b), { atk: 1_000 }), id);
        return sum(damage(turn(b), w));
      });
      expect(near(n, want), id).toBe(true);
    }
  });

  it('합격기의 번개와 불에도 같은 배율로 듣는다', () => {
    for (const [combo, lead, mate, want] of [['stormcall', 'mage', 'taoist', bane.bolt], ['flamesword', 'warrior', 'mage', bane.fire]] as const) {
      const n = soak((wet) => {
        const b = cloud(['warrior', 'mage', 'taoist']);
        b.momentum = 100;
        if (wet) foe(b).status.wet = 9;
        return sum(damage(still(b, { [lead]: does({ kind: 'combo', combo, mate }) }), foe(b), 'skill'));
      });
      expect(near(n, want), combo).toBe(true);
    }
  });

  it('화상도 젖어 있는 동안 덜 아프고, 독은 그대로다', () => {
    const b = hardy(pit(['warrior'], ['noname']));
    const [u, w] = [foe(b), hero(b, 'warrior')];
    for (const x of [u, w]) Object.assign(x, { status: { wet: 9, burn: 9, poison: 9 }, sting: { burn: 1_000, poison: 1_000 } });
    const ev = still(b);
    for (const x of [u, w]) expect([damage(ev, x, 'burn'), damage(ev, x, 'poison')], x.name).toEqual([[1_000 * bane.fire], [1_000]]);
  });

  it('정화와 부적으로 씻기지 않는다', () => {
    const wash: ((b: Battle) => Partial<Record<ClassId, Order>>)[] = [(b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') }), () => ({ taoist: does({ kind: 'item', item: 'talisman', target: 'warrior' }) })];
    for (const orders of wash) {
      const b = cloud(['warrior', 'taoist']);
      const w = hero(b, 'warrior');
      Object.assign(w.status, { wet: 9, curse: 9 });
      still(b, orders(b));
      expect([has(w, 'curse'), has(w, 'wet')]).toEqual([false, true]);
    }
  });
});

describe('아무 데나 벼락', () => {
  const { skill, hint } = MOBS.thunderbare.windup!;
  const storm = (heroes: ClassId[] = ['warrior', 'rogue'], mobs: DenMob[] = ['thunderbare', 'cloudsheep']): Battle => hardy(pit(heroes, mobs));
  /** 북을 치는 턴 */
  const drum = (b: Battle): BattleEvent[] => {
    freeze(b);
    foe(b).charging = { skill };
    will(foe(b), skill);
    return turn(b);
  };
  /** 북을 여러 번 쳐서 벼락이 떨어진 곳 */
  const struck = (b: Battle, times = 60): string[] => [...new Set(Array.from({ length: times }, () => prey(drum(b), foe(b))).flat())].sort();
  const uids = (list: Unit[]): string[] => list.map((u) => u.uid).sort();

  it('한 턴 기를 모으고, 다음 턴에 벼락을 하나만 떨어뜨린다', () => {
    const b = storm();
    const u = until(b, (x) => x.plan?.kind === 'charge');
    expect([u.tell?.text, u.tell?.target]).toEqual([hint, undefined]);
    expect(used(turn(b), u)).toEqual([]);
    expect([plan(u), u.tell?.target]).toEqual([skill, undefined]);
    const ev = turn(b);
    expect([used(ev, u), prey(ev, u).length]).toEqual([[skill], 1]);
  });

  it('젖은 것이 없으면 누구에게든 떨어진다. 저와 저희끼리도 맞는다', () => {
    const b = storm();
    expect(struck(b)).toEqual(uids(b.units));
  });

  it('젖은 것이 있으면 어느 쪽이든 젖은 것 가운데 하나가 맞는다', () => {
    const b = storm();
    const soaked = [hero(b, 'rogue'), foe(b), foe(b, 1)];
    for (const u of soaked) u.status.wet = 999;
    expect(struck(b)).toEqual(uids(soaked));
  });

  it('호령해도 끌려오지 않고, 숨어 있어도 맞는다', () => {
    const b = storm();
    hero(b, 'warrior').status.taunt = 9;
    Object.assign(hero(b, 'rogue').status, { hide: 9, wet: 9 });
    const ev = drum(b);
    expect([prey(ev, foe(b)), damage(ev, hero(b, 'rogue')).length]).toEqual([['rogue'], 1]);
  });

  it('무적인 사람에게 떨어지면 막힌다', () => {
    const b = storm();
    const w = hero(b, 'warrior');
    Object.assign(w.status, { vajra: 2, wet: 9 });
    const ev = drum(b);
    expect([prey(ev, foe(b)), damage(ev, w), all(ev, 'block').map((e) => e.uid)]).toEqual([['warrior'], [], ['warrior']]);
  });

  it('기를 끊으면 벼락이 떨어지지 않는다', () => {
    for (const [cls, id] of [['mage', 'shock'], ['warrior', 'quake']] as const) {
      const b = storm(['warrior', 'mage']);
      const u = foe(b);
      freeze(b);
      u.charging = { skill };
      will(u, skill);
      const ev = turn(b, { [cls]: cast(quick(hero(b, cls)), id, u) });
      expect([all(ev, 'interrupt').map((e) => e.uid), used(ev, u)], id).toEqual([[u.uid], []]);
    }
  });

  it('저희끼리 맞아 쓰러져도 우리가 이긴 것이고 얻을 것도 얻는다', () => {
    const b = storm();
    const [u, sheep] = foes(b) as [Unit, Unit];
    Object.assign(u, { atk: 1_000 });
    frail(sheep).status.wet = 9;
    const ev = drum(b);
    expect([fell(ev, sheep), b.slain, all(ev, 'exp').length > 0, b.over]).toEqual([true, ['cloudsheep'], true, null]);
    frail(u).status.wet = 9;
    const last = drum(b);
    expect([fell(last, u), b.slain, b.over]).toEqual([true, ['cloudsheep', 'thunderbare'], 'win']);
  });
});

describe('시험 표적', () => {
  const { turns } = TRAITS.testrun;
  const range = (): Battle => hardy(pit(['warrior', 'mage'], ['dummy', 'noname']));
  /** 때린 턴이 끝났을 때 가득 차 있는지 */
  const refilled = (b: Battle): boolean => {
    still(b, { warrior: hit(foe(b)) });
    return foe(b).hp === foe(b).maxHp;
  };

  it('다친 턴이 끝나면 정해진 번수까지만 가득 차고, 남은 번수를 머리 위에 띄운다', () => {
    const b = range();
    const u = foe(b);
    const told = (n: number): string => (n > 0 ? `${n}번 더 채운다` : '더는 못 채운다');
    for (let i = 0; i < turns; i++) {
      expect(u.tell?.text).toBe(told(turns - i));
      expect(refilled(b), `${i}`).toBe(true);
    }
    expect(u.tell?.text).toBe(told(0));
    expect([refilled(b), refilled(b)]).toEqual([false, false]);
  });

  it('다치지 않은 턴은 세지 않는다', () => {
    const b = range();
    const seen: boolean[] = [];
    for (let i = 0; i < turns; i++) {
      still(b, { warrior: hit(foe(b, 1)) });
      seen.push(refilled(b));
    }
    expect([...seen, refilled(b)]).toEqual([...Array<boolean>(turns).fill(true), false]);
  });

  it('턴이 끝날 때 퍼진 독까지 채우고, 그 독으로 다해 버리면 채우지 못한다', () => {
    const b = range();
    const u = foe(b);
    Object.assign(u, { status: { poison: 9 }, sting: { poison: 100 } });
    expect([damage(still(b), u, 'poison'), u.hp]).toEqual([[100], u.maxHp]);
    frail(u);
    expect([fell(still(b), u), u.hp]).toEqual([true, 0]);
  });

  it('턴이 끝날 때 떨어진 별똥별까지 채운다', () => {
    const b = range();
    const u = foe(b);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect([damage(still(b), u, 'skill').length, u.hp]).toEqual([1, u.maxHp]);
  });

  it('한 턴 안에 쓰러뜨리면 다시 일어나지 않는다', () => {
    const b = range();
    frail(foe(b));
    expect([refilled(b), foe(b).hp]).toEqual([false, 0]);
  });
});

describe('적응', () => {
  const { by } = TRAITS.adapt;
  const lab = (heroes = PARTY, mobs: DenMob[] = ['noname', 'noname']): Battle => {
    const b = hardy(pit(heroes, mobs));
    freeze(b);
    return b;
  };
  /** 이 사람이 이 수로 쳐서 넣은 피해들. 다시 쓸 때까지 기다리지 않게 한다 */
  const land = (b: Battle, cls: ClassId, order: Order, to = foe(b)): number[] => {
    const u = hero(b, cls);
    Object.assign(u, { cooldown: {}, mp: u.maxMp });
    return damage(still(b, { [cls]: order }), to);
  };
  /** 아무것도 익히지 않은 것이 주술사의 이 기술에 다치는 만큼 */
  const anew = (id: SkillId): number => {
    const b = lab();
    return land(b, 'mage', cast(hero(b, 'mage'), id, foe(b)))[0]!;
  };

  it('한 번 맞은 기술은 그 뒤로 정해진 몫만 듣고, 다른 기술은 그대로 듣는다', () => {
    const b = lab();
    const [u, m] = [foe(b), hero(b, 'mage')];
    const fire = cast(m, 'fire', u);
    const [first, second, third] = [land(b, 'mage', fire), land(b, 'mage', fire), land(b, 'mage', fire)];
    expect([second, third].map((n) => near(n[0]! / first[0]!, by))).toEqual([true, true]);
    expect(near(land(b, 'mage', cast(m, 'thunder'))[0]! / anew('thunder'), 1)).toBe(true);
  });

  it('기본 공격은 누가 치든 같은 수고, 같은 턴에 이어 쳐도 둘째부터 덜 듣는다', () => {
    const b = lab();
    const [u, w, r] = [foe(b), quick(hero(b, 'warrior')), hero(b, 'rogue')];
    const [mine, yours] = [blow(b, w, u, 'normal') * (w.atk / 1000), blow(b, r, u, 'normal') * (r.atk / 1000)];
    const [one, two] = damage(still(b, { warrior: hit(u), rogue: hit(u) }), u);
    expect([near(one! / mine, 1, 0.1), near(two! / yours, by, 0.1)]).toEqual([true, true]);
  });

  it('이어 때리는 기술의 둘째 대까지는 처음 맞는 것이다', () => {
    const b = lab();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const double = cast(w, 'double', u);
    const first = land(b, 'warrior', double);
    expect(first.map((n) => near(n / first[0]!, 1))).toEqual([true, true, true]);
    delete w.status.double;
    expect(land(b, 'warrior', double).map((n) => near(n / first[0]!, by))).toEqual([true, true, true]);
    // 연타가 걸린 채 치는 기본 공격은 연타와 다른 수다
    expect(land(b, 'warrior', hit(u)).map((n) => near(n / first[0]!, 1))).toEqual([true, true, true]);
  });

  it('되받아치기는 기본 공격과 다른 수로 익힌다', () => {
    const b = lab(['warrior']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const back = (): number => {
      freeze(b);
      u.plan = { kind: 'attack', target: 'warrior' };
      return damage(turn(b, { warrior: hit(u, 'counter') }), u)[0]!;
    };
    const bare = blow(b, w, u, 'normal') * (w.atk / 1000);
    land(b, 'warrior', hit(u));
    const [one, two] = [back(), back()];
    expect(near(two / one, by)).toBe(true);
    expect(near(land(b, 'warrior', hit(u))[0]! / bare, by)).toBe(true);
  });

  it('곁의 이름 없음은 저마다 따로 익힌다', () => {
    const b = lab();
    const [one, two, m] = [foe(b), foe(b, 1), hero(b, 'mage')];
    const first = land(b, 'mage', cast(m, 'fire', one));
    expect(near(land(b, 'mage', cast(m, 'fire', two), two)[0]! / first[0]!, 1)).toBe(true);
    expect(near(land(b, 'mage', cast(m, 'fire', two), two)[0]! / first[0]!, by)).toBe(true);
  });

  it('막히거나 빗나간 수는 익히지 않는다', () => {
    const b = lab();
    const [u, m] = [foe(b), hero(b, 'mage')];
    const fire = cast(m, 'fire', u);
    u.status.vajra = 1;
    expect(land(b, 'mage', fire)).toEqual([]);
    const first = land(b, 'mage', fire);
    expect(near(land(b, 'mage', fire)[0]! / first[0]!, by)).toBe(true);
    // 마비는 때리지 않으므로 익힐 것이 없다
    land(b, 'mage', cast(m, 'shock', u));
    expect(near(land(b, 'mage', cast(m, 'thunder'))[0]! / anew('thunder'), 1)).toBe(true);
  });

  it('합격기와 별똥별은 거듭 써도 그대로 듣는다', () => {
    const b = lab();
    const cross = (): number => {
      b.momentum = 100;
      return sum(damage(still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) }), foe(b)));
    };
    const [one, two] = [cross(), cross()];
    expect(near(two / one, 1)).toBe(true);
    const star = (): number => (land(b, 'mage', cast(hero(b, 'mage'), 'meteor')), sum(damage(still(b), foe(b), 'skill')));
    const [far, again] = [star(), star()];
    expect(near(again / far, 1)).toBe(true);
  });

  it('익숙해진 수의 예상 피해도 줄어든다', () => {
    const b = lab();
    const [u, m] = [foe(b), hero(b, 'mage')];
    const fire = cast(m, 'fire', u);
    const fresh = forecast(b, m, fire)!;
    land(b, 'mage', fire);
    freeze(b);
    expect(forecast(b, m, fire)! / fresh).toBeCloseTo(by, 2);
  });
});

describe('붙여넣기', () => {
  const { by, turns } = TRAITS.paste;
  const { skill } = traitIn('copypaste', 'paste');
  const desk = (mobs: DenMob[] = ['copypaste', 'dummy']): Battle => hardy(pit(['warrior', 'mage'], mobs));
  const joined = (ev: BattleEvent[]): Unit[] => all(ev, 'join').map((e) => e.unit);
  /** 베껴 붙인 첫 사본 */
  const copied = (mobs?: DenMob[]): { b: Battle; u: Unit } => {
    const b = desk(mobs);
    until(b, () => plan(foe(b)) === skill);
    turn(b);
    return { b, u: foes(b).at(-1)! };
  };

  it('정해진 턴마다 하나씩 붙이고, 그 턴에는 미리 알린다. 자리가 다 차면 그냥 때린다', () => {
    const b = desk();
    const u = foe(b);
    const seen = Array.from({ length: 4 * turns }, () => {
      const now = [plan(u) === skill, u.tell?.text === '베껴 붙이려 한다'];
      return [...now, joined(turn(b)).length];
    });
    const room = 5 - 2;
    expect(seen).toEqual(Array.from({ length: seen.length }, (_, i) => ((i + 1) % turns === 0 && (i + 1) / turns <= room ? [true, true, 1] : [false, false, 0])));
    expect(living(b, 'enemy').length).toBe(5);
  });

  it('붙이려던 참에 자리가 다 차면 그냥 때린다', () => {
    const b = desk(['copypaste', 'dummy', 'dummy', 'dummy']);
    const u = until(b, (x) => plan(x) === skill);
    b.units.push({ ...structuredClone(foe(b, 1)), uid: 'e99' });
    const ev = turn(b);
    expect([used(ev, u), joined(ev), all(ev, 'melee').some((e) => e.uid === u.uid)]).toEqual([[], [], true]);
  });

  it('사본은 가장 튼튼한 것을 정해진 몫의 체력으로 베낀 것이고, 다친 것도 가득 찬 몫으로 베낀다', () => {
    const b = desk(['copypaste', 'dummy', 'noname']);
    const stout = Object.assign(foe(b, 2), { hp: 10, maxHp: 2_000_000 });
    until(b, () => plan(foe(b)) === skill);
    const [copy] = joined(turn(b)) as [Unit];
    expect([copy.mob, copy.name, copy.hp, copy.maxHp, copy.row]).toEqual(['noname', `${stout.name} 사본`, stout.maxHp * by, stout.maxHp * by, stout.row]);
  });

  it('사본도 타고난 성질을 지닌다', () => {
    const { b, u } = copied();
    for (let i = 0; i < TRAITS.testrun.turns; i++) {
      Object.assign(u, { def: 0, evade: 0 });
      expect(damage(still(b, { warrior: hit(u) }), u).length).toBe(1);
      expect(u.hp).toBe(u.maxHp);
    }
  });

  it('저 자신과 사본은 베끼지 않는다', () => {
    const alone = desk(['copypaste']);
    const { b, u } = copied();
    // 처음 것이 쓰러져 사본만 남았다
    foe(b, 1).hp = 0;
    Object.assign(u, { hp: 9_000_000, maxHp: 9_000_000 });
    for (const x of [alone, b]) for (let i = 0; i < 3 * turns; i++) expect(joined(turn(x))).toEqual([]);
  });

  it('사본을 쓰러뜨려도 얻을 것이 없다', () => {
    const { b, u } = copied();
    const had = [b.coins, ...b.slain];
    const ev = still(b, { warrior: hit(Object.assign(frail(u), { evade: 0 })) });
    expect([fell(ev, u), all(ev, 'exp'), [b.coins, ...b.slain]]).toEqual([true, [], had]);
    expect(all(still(b, { warrior: hit(frail(foe(b, 1))) }), 'exp').length).toBeGreaterThan(0);
  });

  it('굳거나 먼저 쓰러지면 붙이지 못한다', () => {
    for (const id of ['shock', 'fire'] as const) {
      const b = desk();
      const u = until(b, (x) => plan(x) === skill);
      if (id === 'fire') frail(u);
      expect(joined(turn(b, { mage: cast(quick(hero(b, 'mage')), id, u) })), id).toEqual([]);
    }
  });
});

describe('미정', () => {
  const { draws } = traitIn('todo', 'todo');
  const page = (heroes = PARTY, seed = 7): Battle => {
    const b = hardy(tough(stage({ heroes, mobs: ['todo', 'dummy'], seed })));
    foe(b).atk = 1_000;
    return b;
  };
  /** 이번 턴의 성질을 이것으로 정해 둔다 */
  const drawn = (id: (typeof draws)[number]['id'], heroes?: ClassId[], seed?: number): { b: Battle; u: Unit } => {
    const b = page(heroes, seed);
    freeze(b);
    const u = Object.assign(foe(b), { spd: 100 });
    u.mem.guise = draws.findIndex((d) => d.id === id);
    return { b, u };
  };

  it('턴마다 여섯 가운데 하나로 바뀌고, 지난 턴과 같은 것은 나오지 않는다', () => {
    for (const seed of [1, 2, 3, 7]) {
      const b = page(PARTY, seed);
      const seen = Array.from({ length: 60 }, () => {
        const { text } = foe(b).tell!;
        hardy(b);
        turn(b);
        return text;
      });
      expect(new Set(seen).size).toBe(draws.length);
      expect(seen.some((x, i) => x === seen[i - 1])).toBe(false);
    }
  });

  it('어느 성질이 나와도 머리 위에 그 이름을 띄운다', () => {
    const b = page();
    const seen = new Set<string>();
    for (let i = 0; i < 60; i++) {
      seen.add(foe(b).tell!.text);
      hardy(b);
      turn(b);
    }
    expect([...seen].sort()).toEqual(draws.map((d) => `지금은 ${traitDef(d.id).name}`).sort());
  });

  it('가시면 가까이서 때린 사람만 되돌려 받는다', () => {
    const { b, u } = drawn('thorns');
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([damage(ev, hero(b, 'warrior')), damage(ev, hero(b, 'mage'))]).toEqual([[Math.round(damage(ev, u, 'hit')[0]! * TRAITS.thorns.by)], []]);
  });

  it('여러 발이면 기본 공격을 이어 한다', () => {
    const { b, u } = drawn('flurry', ['warrior']);
    u.plan = { kind: 'attack' };
    expect(damage(turn(b), hero(b, 'warrior')).length).toBe(TRAITS.flurry.hits);
  });

  it('미끄러지기면 맹공으로 친 것만 빗나간다', () => {
    const { b, u } = drawn('skate');
    const ev = turn(b, { warrior: hit(u, 'assault'), rogue: hit(u) });
    expect([all(ev, 'miss').length, damage(ev, u).length]).toEqual([1, 1]);
  });

  it('뛰어넘기면 앞줄을 두고 뒷줄을 때린다', () => {
    const seen = [1, 2, 3, 4, 5, 6, 7, 8].flatMap((seed) => {
      const { b, u } = drawn('leap', PARTY, seed);
      u.plan = { kind: 'attack' };
      return prey(turn(b), u);
    });
    expect([...new Set(seen)].sort()).toEqual(['mage', 'taoist']);
  });

  it('날쌤이면 처음 온 공격 하나만 피한다', () => {
    const { b, u } = drawn('nimble');
    const ev = turn(b, { warrior: hit(u), rogue: hit(u) });
    expect([all(ev, 'miss').length, damage(ev, u).length]).toEqual([1, 1]);
  });

  it('뚫기면 수비로 받아도 덜 다치지 않는다', () => {
    const taken = (id: 'pierce' | 'thorns', order: Order): number => {
      const { b, u } = drawn(id, ['warrior']);
      u.plan = { kind: 'attack' };
      return sum(damage(turn(b, { warrior: order }), hero(b, 'warrior')));
    };
    const guard = does({ kind: 'rest' }, 'guard');
    expect(near(taken('pierce', guard) / taken('pierce', REST), 1)).toBe(true);
    expect(taken('thorns', guard) / taken('thorns', REST)).toBeLessThan(0.8);
  });

  it('바뀌고 나면 지난 턴의 성질은 듣지 않는다', () => {
    // 날쌤으로 바뀌면 둘째 사람만 맞히므로 둘이 함께 친다
    for (const seed of [1, 2, 3, 4, 5]) {
      const { b, u } = drawn('thorns', PARTY, seed);
      turn(b);
      const ev = still(b, { warrior: hit(u), rogue: hit(u) });
      expect(damage(ev, u).length, `${seed}`).toBeGreaterThan(0);
      expect(living(b, 'ally').flatMap((x) => damage(ev, x)), `${seed}`).toEqual([]);
    }
  });
});
