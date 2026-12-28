import { describe, expect, it } from 'vitest';
import { BAD, forecast, has, living, veiled } from '../src/core/battle';
import type { Battle, BattleEvent, CharmId, ClassId, ComboId, DenMob, ItemId, MobId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { CHARMS } from '../src/data/gear';
import { LINKS } from '../src/data/links';
import { MOBS } from '../src/data/mobs';
import { COMBO_IDS, COMBOS, SKILLS, STANCES } from '../src/data/skills';
import { lendable, STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { thwarted } from '../src/ui/advice';
import { all, at, blow, cast, chooseOrder, damage, does, EMPTY, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, pit, prey, quick, REST, stage, still, sum, tough, traitIn, turn, until, used, will } from './kit';

// 호랑이굴 깊은 층의 몹의 성질

const combo = (id: ComboId, mate: ClassId, target?: Unit): Order => does({ kind: 'combo', combo: id, mate, target: target?.uid });
const use = (item: ItemId, target: ClassId): Order => does({ kind: 'item', item, target });

describe('소원 접기', () => {
  const { hits, by } = TRAITS.wish;
  const nest = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['ddakji', 'foldcrane']): Battle => hardy(pit(heroes, mobs));
  const cranes = (b: Battle): Unit[] => foes(b).filter((u) => u.mob === 'foldcrane');
  const crane = (b: Battle): Unit => cranes(b)[0]!;
  const folds = (b: Battle): number[] => cranes(b).map((u) => u.mem.folds ?? 0);
  const wishes = (ev: BattleEvent[]): string[] => all(ev, 'quirk').filter((e) => e.trait === 'wish').map((e) => e.uid);
  /** 전사가 앞줄의 것을 n턴 동안 한 대씩 친다 */
  const pile = (b: Battle, n: number): BattleEvent[] => Array.from({ length: n }, () => still(b, { warrior: hit(foe(b)) })).flat();
  const drained = (u: Unit): Unit => Object.assign(u, { hp: u.maxHp * 0.2 });

  it('종이학이 아닌 적을 쳐도, 종이학을 쳐도 하나씩 접는다', () => {
    const b = nest();
    still(b, { warrior: hit(foe(b)) });
    expect(folds(b)).toEqual([1]);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', crane(b)) });
    expect(folds(b)).toEqual([2]);
  });

  it('접은 수를 머리 위에 알린다', () => {
    const b = nest();
    pile(b, 3);
    expect(crane(b).tell?.text).toContain('3');
  });

  it('여러 번 치거나 여럿을 치면 들어간 수만큼 접는다', () => {
    const combo = (id: ComboId, b: Battle): Order => does({ kind: 'combo', combo: id, mate: COMBOS[id].pair[1], target: foe(b).uid });
    const ways: [string, number, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['연타', STATUSES.double.hits, (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)) })],
      ['일도양단', 2, (b) => ({ warrior: cast(hero(b, 'warrior'), 'pierce', foe(b)) })],
      ['벼락', 2, (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') })],
      ['흡기공', 1, (b) => ({ rogue: cast(hero(b, 'rogue'), 'drain', drained(foe(b))) })],
      ['십자베기', 1, (b) => ({ warrior: combo('cross', b) })],
      ['불칼', 2, (b) => ({ warrior: combo('flamesword', b) })],
      ['천둥기도', 2, (b) => ({ mage: combo('stormcall', b) })],
      ['철옹성', 0, (b) => ({ warrior: combo('bulwark', b) })],
      ['마비', 0, (b) => ({ mage: cast(hero(b, 'mage'), 'shock', foe(b)) })],
    ];
    for (const [name, n, orders] of ways) {
      const b = nest();
      b.momentum = 100;
      still(b, orders(b));
      expect(folds(b), name).toEqual([n]);
    }
  });

  it('되받아친 것도 한 대로 센다', () => {
    const b = nest(['warrior']);
    freeze(b);
    foe(b).plan = { kind: 'attack' };
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect([damage(ev, foe(b)).length, folds(b)]).toEqual([1, [1]]);
  });

  it('별똥별은 떨어질 때 맞은 적만큼 접는다', () => {
    const b = nest(['mage']);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(folds(b)).toEqual([0]);
    still(b);
    expect(folds(b)).toEqual([2]);
  });

  it('독과 화상으로 다친 것은 세지 않는다', () => {
    const b = nest();
    for (const u of foes(b)) Object.assign(u, { status: { poison: 9, burn: 9 }, sting: { poison: 500, burn: 500 } });
    const ev = still(b);
    expect([damage(ev, foe(b)).length, folds(b)]).toEqual([2, [0]]);
  });

  it('빗나가거나 막힌 한 대는 세지 않는다', () => {
    const b = nest();
    foe(b).evade = 1;
    expect([all(pile(b, 1), 'miss').length, folds(b)]).toEqual([1, [0]]);
    Object.assign(foe(b), { evade: 0, status: { vajra: 2 } });
    expect([all(pile(b, 1), 'block').length, folds(b)]).toEqual([1, [0]]);
  });

  it('홀려서 저희끼리 친 것은 세지 않는다', () => {
    const b = nest(['warrior', 'taoist']);
    const struck = { ally: 0, enemy: 0 };
    for (let i = 0; i < 12; i++) {
      for (const u of [hero(b, 'warrior'), foe(b)]) u.status.charm = 9;
      const ev = still(b);
      struck.ally += damage(ev, hero(b, 'taoist'), 'hit').length;
      struck.enemy += damage(ev, crane(b), 'hit').length;
    }
    expect([struck.ally > 0, struck.enemy > 0, folds(b)]).toEqual([true, true, [0]]);
  });

  it('정한 수를 채우면 적이 모두 최대 체력의 정한 몫만큼 되찾고, 처음부터 다시 센다', () => {
    const b = nest();
    foes(b).forEach(drained);
    expect(wishes(pile(b, hits - 1))).toEqual([]);
    const ev = pile(b, 1);
    const c = crane(b);
    expect(wishes(ev)).toEqual([c.uid]);
    expect(all(ev, 'heal').filter((e) => e.by === c.uid).map((e) => [e.uid, e.amount])).toEqual(foes(b).map((u) => [u.uid, u.maxHp * by]));
    expect(wishes(pile(b, hits - 1))).toEqual([]);
    expect(wishes(pile(b, 1))).toEqual([c.uid]);
  });

  it('조금만 다쳤으면 가득 찰 만큼만 되찾는다', () => {
    const b = nest();
    pile(b, hits - 1);
    expect(foe(b).hp).toBeLessThan(foe(b).maxHp);
    expect(wishes(pile(b, 1))).toHaveLength(1);
    expect(foes(b).map((u) => u.hp)).toEqual(foes(b).map((u) => u.maxHp));
  });

  it('행동 도중에 채우면 그 행동이 모두 끝난 뒤에 한 번만 빌고, 남은 수는 버린다', () => {
    const b = nest();
    pile(b, hits - 3);
    b.momentum = 100;
    const ev = still(b, { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage' }) });
    expect(sum(foes(b).map((u) => damage(ev, u).length))).toBe(COMBOS.firedance.blow!.times);
    expect(wishes(ev)).toHaveLength(1);
    const when = at(ev, { t: 'quirk', trait: 'wish' });
    expect(when).toBeGreaterThan(ev.map((e) => e.t).lastIndexOf('damage'));
    expect(when).toBeLessThan(at(ev, { t: 'act', uid: 'warrior' }));
    expect(folds(b)).toEqual([0]);
  });

  it('되받아쳐서 채우면 때린 적의 행동이 끝난 뒤에 빈다', () => {
    const b = nest(['warrior']);
    pile(b, hits - 1);
    freeze(b);
    foe(b).plan = { kind: 'attack' };
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect(wishes(ev)).toHaveLength(1);
    expect(at(ev, { t: 'quirk', trait: 'wish' })).toBeGreaterThan(at(ev, { t: 'melee', uid: 'warrior', counter: true }));
  });

  it('별똥별로 채우면 그 턴이 끝날 때 빈다', () => {
    const b = nest(['warrior', 'mage']);
    pile(b, hits - 2);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(wishes(still(b))).toEqual([crane(b).uid]);
  });

  it('채우는 그 한 대에 종이학이 쓰러지면 빌지 못하고, 남은 종이학이 이어받지 않는다', () => {
    const b = nest(PARTY, ['ddakji', 'foldcrane', 'foldcrane']);
    pile(b, hits - 1);
    const first = frail(crane(b));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', first) });
    expect([fell(ev, first), wishes(ev)]).toEqual([true, []]);
    expect(wishes(pile(b, hits - 2))).toEqual([]);
  });

  it('여럿이면 맨 앞의 것만 접고 그것만 빈다', () => {
    const b = nest(PARTY, ['ddakji', 'foldcrane', 'foldcrane']);
    const ev = pile(b, hits - 1);
    expect([wishes(ev), folds(b)]).toEqual([[], [hits - 1, 0]]);
    expect(wishes(pile(b, 1))).toEqual([crane(b).uid]);
    expect(folds(b)).toEqual([0, 0]);
  });

  it('맨 앞의 것이 쓰러지면 다음 것이 접기 시작한다', () => {
    const b = nest(PARTY, ['ddakji', 'foldcrane', 'foldcrane']);
    const [first, next] = cranes(b);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(first!)) });
    const before = next!.mem.folds ?? 0;
    pile(b, 2);
    expect(next!.mem.folds).toBe(before + 2);
  });

  it('굳어 있는 동안 친 것은 세지 않고, 풀리면 접어 둔 것에 이어서 센다', () => {
    const b = nest();
    pile(b, 2);
    crane(b).status.stun = 2;
    pile(b, 2);
    expect(folds(b)).toEqual([2]);
    pile(b, 1);
    expect(folds(b)).toEqual([3]);
  });

  it('다 접었어도 굳어 있으면 풀릴 때까지 빌지 못한다', () => {
    const b = nest();
    Object.assign(crane(b), { status: { stun: 2 } });
    crane(b).mem.folds = hits;
    expect(wishes(still(b))).toEqual([]);
    expect(wishes(still(b))).toEqual([]);
    expect(wishes(still(b))).toEqual([crane(b).uid]);
  });

  it('절반을 채우면 모습이 바뀌고, 빌고 나면 되돌아온다', () => {
    const b = nest();
    const c = crane(b);
    for (let n = 1; n < hits; n++) {
      pile(b, 1);
      expect(c.form, `${n}마리`).toBe(Number(n * 2 >= hits));
    }
    expect(forms(pile(b, 1), c)).toEqual([0]);
  });
});

describe('뒤집기', () => {
  const { by } = TRAITS.flip;
  /** 납작해지기 전의 피해로 본 문턱 */
  const share = TRAITS.flip.at / by;
  const BIG = 1_000_000;
  const flipped = (ev: BattleEvent[]): boolean => all(ev, 'quirk').some((e) => e.trait === 'flip');
  const sized = (u: Unit, maxHp: number): Unit => Object.assign(u, { hp: Math.round(maxHp), maxHp: Math.round(maxHp) });
  const open = (heroes: ClassId[], mobs: DenMob[] = ['ddakji', 'foldcrane'], seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed }), BIG));
  /** 전사의 보통 한 대가 뒤집을 만한 피해의 part배가 되는 딱지 */
  const board = (part: number): { b: Battle; w: Unit; u: Unit } => {
    const b = open(['warrior']);
    const w = hero(b, 'warrior');
    return { b, w, u: sized(foe(b), w.atk / share / part) };
  };

  it('최대 체력의 정한 몫에 딱 닿으면 뒤집혀 쓰러지고, 하나라도 모자라면 버틴다', () => {
    for (const seed of [7, 8, 9]) {
      const struck = (maxHp: number): { ev: BattleEvent[]; u: Unit } => {
        const b = open(['warrior'], undefined, seed);
        const u = sized(foe(b), maxHp);
        return { ev: still(b, { warrior: hit(u) }), u };
      };
      const probe = struck(BIG);
      const [n] = damage(probe.ev, probe.u);
      // 들어간 n은 납작해서 by만큼만 다친 것이다
      const brim = Math.floor(n! / by / share + 1e-9);
      const over = struck(brim);
      expect([flipped(over.ev), fell(over.ev, over.u), damage(over.ev, over.u)], `씨앗 ${seed}`).toEqual([true, true, [brim]]);
      const short = struck(brim + 1);
      expect([flipped(short.ev), short.u.hp], `씨앗 ${seed}`).toEqual([false, brim + 1 - n!]);
    }
  });

  it('맞은 뒤에 뒤집혔다고 알리고 쓰러진다', () => {
    const { b, u } = board(1.5);
    const ev = still(b, { warrior: hit(u) });
    const order = [at(ev, { t: 'damage', uid: u.uid }), ev.findIndex((e) => e.t === 'quirk' && e.trait === 'flip'), ev.findIndex((e) => e.t === 'log' && e.text.includes('뒤집혔다')), at(ev, { t: 'down', uid: u.uid })];
    expect(order).toEqual([...order].sort((x, y) => x - y));
    expect(order[0]).toBeGreaterThanOrEqual(0);
  });

  it('약하면 정한 몫만 다친다', () => {
    const b = open(PARTY, ['ddakji', 'foldfrog']);
    const [w, u, plain] = [hero(b, 'warrior'), foe(b), foe(b, 1)];
    freeze(b);
    expect(blow(b, w, u, 'normal') / blow(b, w, plain, 'normal')).toBeCloseTo(by, 5);
    const [n] = damage(still(b, { warrior: hit(u) }), u);
    expect(near(n!, w.atk * by, 0.08)).toBe(true);
  });

  it('여러 번 치는 기술은 한 대마다 따로 본다', () => {
    const { b, w, u } = board(0.7 / STATUSES.double.by);
    const ev = still(b, { warrior: cast(w, 'double', u) });
    const list = damage(ev, u);
    expect([list.length, flipped(ev), fell(ev, u)]).toEqual([STATUSES.double.hits, false, false]);
    expect(sum(list) / by).toBeGreaterThan(u.maxHp * share);
  });

  it('여러 대 가운데 센 한 대가 있으면 거기서 뒤집힌다', () => {
    const { b, w, u } = board(0.7 / STATUSES.double.by);
    w.status.hide = 3;
    const ev = still(b, { warrior: cast(w, 'double', u) });
    expect([damage(ev, u), flipped(ev)]).toEqual([[u.maxHp], true]);
  });

  it('자세와 무너짐과 치명타가 얹힌 뒤의 피해로 본다', () => {
    const struck = (part: number, stance: StanceId, ready: (w: Unit, u: Unit) => void = () => undefined): boolean => {
      const { b, w, u } = board(part);
      freeze(b);
      ready(w, u);
      return flipped(turn(b, { warrior: hit(u, stance) }));
    };
    expect(struck(0.87, 'normal')).toBe(false);
    expect(struck(0.87, 'assault')).toBe(true);
    expect(struck(0.87, 'normal', (_, u) => void (u.status.broken = 2))).toBe(true);
    expect(struck(0.87, 'normal', (w) => void (w.crit = 100))).toBe(true);
    expect(struck(1.5, 'normal')).toBe(true);
    expect(struck(1.5, 'normal', (_, u) => void (u.stance = 'guard'))).toBe(false);
  });

  it('이미 다쳐 있어도 남은 체력이 아니라 최대 체력에 견준다', () => {
    const { b, w, u } = board(0.87);
    u.hp = Math.round(u.maxHp * 0.5);
    const ev = still(b, { [w.uid]: hit(u) });
    expect([flipped(ev), fell(ev, u)]).toEqual([false, false]);
  });

  it('독과 화상은 줄지 않고, 아무리 아파도 그것으로는 뒤집히지 않는다', () => {
    for (const [s, bane] of [['poison', 1], ['burn', MOBS.ddakji.bane![0]!.fire!]] as const) {
      const b = open(['warrior']);
      const ache = BIG * share * 1.2;
      const u = Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: ache } });
      const ev = still(b);
      expect([damage(ev, u, s), flipped(ev), u.hp], s).toEqual([[Math.round(ache * bane)], false, BIG - Math.round(ache * bane)]);
    }
  });

  it('연계로 한꺼번에 터지는 독도 줄지 않는다', () => {
    const b = open(['mage']);
    const u = Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: 1000 } });
    const order = cast(hero(b, 'mage'), 'fire', u);
    const guess = forecast(b, hero(b, 'mage'), order)!;
    const ev = still(b, { mage: order });
    expect(damage(ev, u, 'hit')).toEqual([1000 * 3 * LINKS.wildfire.burst!]);
    expect(near(sum(damage(ev, u)), guess, 0.08)).toBe(true);
  });

  it('별똥별도 약하면 정한 몫만 다치고, 세면 뒤집는다', () => {
    const fallen = (maxHp: number): { b: Battle; ev: BattleEvent[] } => {
      const b = open(['mage'], ['ddakji', 'foldfrog']);
      sized(foe(b), maxHp);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return { b, ev: still(b) };
    };
    const weak = fallen(BIG);
    const [mine, plain] = foes(weak.b).map((u) => sum(damage(weak.ev, u)));
    expect(near(mine! / plain!, by, 0.16)).toBe(true);
    const strong = fallen(mine! / by / share / 1.2);
    expect([flipped(strong.ev), fell(strong.ev, foe(strong.b))]).toEqual([true, true]);
  });

  it('흡기공은 남은 체력을 모두 빼앗고 뒤집지 않는다', () => {
    const b = open(['rogue']);
    const [r, u] = [hero(b, 'rogue'), foe(b)];
    r.hp = 100;
    u.hp = BIG * 0.35;
    const ev = still(b, { rogue: cast(r, 'drain', u) });
    expect([damage(ev, u), fell(ev, u), flipped(ev)]).toEqual([[BIG * 0.35], true, false]);
    expect(r.hp).toBeGreaterThan(r.maxHp);
  });

  it('버틸 때의 예상 피해가 실제와 맞는다', () => {
    const guessed = (cls: ClassId, name: string, order: (b: Battle, u: Unit) => Order, turns = 0): void => {
      const b = open(cls === 'warrior' ? ['warrior', 'rogue'] : [cls], ['ddakji']);
      const u = foe(b);
      b.momentum = 100;
      // 적의 자세와 치명타에 흔들리지 않게 하고, 반올림이 묻히게 세게 친다
      freeze(b);
      for (const x of living(b, 'ally')) Object.assign(x, { crit: 0, atk: x.atk * 10 });
      const o = order(b, u);
      const guess = forecast(b, hero(b, cls), o)!;
      const ev = still(b, { [cls]: o });
      for (let i = 0; i < turns; i++) ev.push(...still(b));
      const real = sum([...damage(ev, u, 'hit'), ...damage(ev, u, 'skill'), ...damage(ev, u, 'burn')]);
      expect(near(real, guess, 0.09), `${name}: 예상 ${guess}, 실제 ${real}`).toBe(true);
    };
    for (const stance of ['normal', 'assault', 'guard', 'first'] as const) guessed('warrior', stance, (_, u) => hit(u, stance));
    guessed('warrior', '십자베기', (_, u) => does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }));
    for (const s of Object.values(SKILLS).filter((x) => x.blow || x.follows)) {
      guessed(s.cls, s.name, (b, u) => {
        const x = hero(b, s.cls);
        if (s.refills) x.mp = Math.round(x.maxMp / 2);
        return cast(x, s.id, u);
      }, s.later ? 1 : (s.sting?.turns ?? 0));
    }
  });

  it('뒤집힐 만하면 예상 피해가 남은 체력 전부다', () => {
    const ways: [ClassId, SkillId | null][] = [['warrior', null], ['warrior', 'taegeuk'], ['warrior', 'skysplit'], ['rogue', 'backstab'], ['rogue', 'vital'], ['mage', 'fire'], ['mage', 'thunder'], ['taoist', 'judge']];
    for (const [cls, id] of ways) {
      const b = open([cls], ['ddakji']);
      const [x, u] = [hero(b, cls), foe(b)];
      const order = id ? cast(x, id, u) : hit(u);
      sized(u, forecast(b, x, order)! / by / share / 1.2);
      expect(forecast(b, x, order), id ?? '기본 공격').toBe(u.maxHp);
      expect(damage(still(b, { [cls]: order }), u), id ?? '기본 공격').toEqual([u.maxHp]);
    }
  });

  it('뒤집혀 쓰러져도 경험과 돈이 들어오고, 마지막이었으면 이긴다', () => {
    const { w, u, b } = board(1.5);
    foe(b, 1).gone = true;
    const ev = still(b, { warrior: hit(u) });
    expect([flipped(ev), all(ev, 'exp').map((e) => e.uid), b.coins > 0, b.slain, b.over]).toEqual([true, [w.uid], true, ['ddakji'], 'win']);
  });
});

describe('튕기기', () => {
  const { skill } = traitIn('foldfrog', 'spring');
  const den = (mobs: DenMob[] = ['foldfrog'], heroes: ClassId[] = PARTY): Battle => hardy(pit(heroes, mobs));
  const worn = (u: Unit, share: number): Unit => Object.assign(u, { hp: Math.round(u.maxHp * share) });
  const attacks = (u: Unit): Unit => Object.assign(u, { plan: { kind: 'attack' } });
  const DAMAGING = Object.values(SKILLS).filter((s) => s.blow || s.follows);

  it('가까이서 맞으면 뒷줄에서 가장 약해진 사람을 제 기술로 덮친다', () => {
    const b = den();
    const u = foe(b);
    worn(hero(b, 'warrior'), 0.1);
    worn(hero(b, 'mage'), 0.5);
    // 남은 체력은 도사가 더 적지만, 덜 다쳤다
    Object.assign(hero(b, 'taoist'), { maxHp: 40_000, hp: 36_000 });
    const ev = still(b, { warrior: hit(u) });
    expect([used(ev, u), prey(ev, u)]).toEqual([[skill], ['mage']]);
    expect(damage(ev, hero(b, 'mage'))).toHaveLength(1);
  });

  it('그 사람의 행동이 모두 끝난 뒤, 다음 사람이 움직이기 전에 튕긴다', () => {
    const b = den();
    const u = foe(b);
    const ev = still(b, { warrior: cast(quick(hero(b, 'warrior')), 'double', u) });
    expect([damage(ev, u).length, used(ev, u).length]).toEqual([STATUSES.double.hits, 1]);
    const when = at(ev, { t: 'mobskill', uid: u.uid });
    expect(when).toBeGreaterThan(ev.map((e) => (e.t === 'damage' && e.uid === u.uid ? 1 : 0)).lastIndexOf(1));
    for (const cls of ['rogue', 'mage', 'taoist']) expect(when).toBeLessThan(at(ev, { t: 'act', uid: cls }));
  });

  it('가까이서 치는 기술에는 모두 튕긴다', () => {
    for (const s of DAMAGING.filter((x) => x.reach === 'near')) {
      const b = den();
      const u = foe(b);
      const ev = still(b, { [s.cls]: cast(hero(b, s.cls), s.id, u) });
      expect([damage(ev, u).length > 0, used(ev, u)], s.name).toEqual([true, [skill]]);
    }
  });

  it('멀리서 치는 기술에는 튕기지 않는다', () => {
    for (const s of DAMAGING.filter((x) => x.reach === 'any')) {
      const b = den();
      const u = foe(b);
      const x = hero(b, s.cls);
      if (s.refills) x.mp = Math.round(x.maxMp / 2);
      const ev = [...still(b, { [s.cls]: cast(x, s.id, u) }), ...still(b)];
      expect([damage(ev, u).length > 0, used(ev, u)], s.name).toEqual([true, []]);
    }
  });

  it('합격기에는 튕기지 않는다', () => {
    for (const id of COMBO_IDS.filter((x) => COMBOS[x].blow)) {
      const b = den();
      const [u, [cls, mate]] = [foe(b), COMBOS[id].pair];
      b.momentum = 100;
      const ev = still(b, { [cls]: does({ kind: 'combo', combo: id, mate, target: u.uid }) });
      expect([damage(ev, u).length > 0, used(ev, u)], COMBOS[id].name).toEqual([true, []]);
    }
  });

  it('빗나가면 튕기지 않는다', () => {
    const b = den();
    foe(b).evade = 1;
    expect(used(still(b, { warrior: hit(foe(b)) }), foe(b))).toEqual([]);
  });

  it('그 한 번에 쓰러지면 튕기지 않는다', () => {
    const b = den(['foldfrog', 'ddakji']);
    const u = frail(foe(b));
    const ev = still(b, { warrior: hit(u) });
    expect([fell(ev, u), used(ev, u)]).toEqual([true, []]);
  });

  it('굳거나 홀렸으면 튕기지 않고, 얼거나 겁먹은 것으로는 막지 못한다', () => {
    const leaps = (s: StatusId): number => {
      const b = den();
      foe(b).status[s] = 3;
      return used(still(b, { warrior: hit(foe(b)) }), foe(b)).length;
    };
    expect((['stun', 'charm', 'frost', 'fear'] as const).map(leaps)).toEqual([0, 0, 1, 1]);
  });

  it('겁먹은 개구리를 가까이서 치려 할 때도 튕긴다고 귀띔한다', () => {
    const hint = (s: StatusId | null): boolean => {
      const b = den();
      if (s) foe(b).status[s] = 3;
      return thwarted(b, hero(b, 'warrior'), 'normal', { kind: 'attack', target: foe(b).uid }, foe(b)) !== null;
    };
    expect([hint(null), hint('stun'), hint('fear')]).toEqual([true, false, true]);
  });

  it('튕긴 것에 뒷사람이 쓰러질 만하면, 겁먹은 개구리라도 동료가 가까이서 치지 않는다', () => {
    const picks = (s: StatusId | null): string => {
      const b = stage({ heroes: ['rogue', 'mage'], mobs: ['foldfrog'] });
      const [r, m, u] = [hero(b, 'rogue'), hero(b, 'mage'), foe(b)];
      freeze(b);
      worn(m, 0.3);
      Object.assign(u, { hp: 1_000_000, maxHp: 1_000_000, atk: m.maxHp });
      r.slots = [];
      if (s) u.status[s] = 3;
      return chooseOrder(b, r).cmd.kind;
    };
    expect([picks(null), picks('stun'), picks('fear')]).toEqual(['rest', 'attack', 'rest']);
  });

  it('턴마다 한 번만 튕기고, 다음 턴에는 또 튕긴다', () => {
    const b = den();
    const both = (): number => used(still(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) }), foe(b)).length;
    expect([both(), both()]).toEqual([1, 1]);
  });

  it('둘이면 저마다 맞았을 때 튕긴다', () => {
    const b = den(['foldfrog', 'foldfrog']);
    const one = still(b, { warrior: hit(foe(b)) });
    expect(foes(b).map((u) => used(one, u).length)).toEqual([1, 0]);
    const two = still(b, { warrior: hit(foe(b)), rogue: hit(foe(b, 1)) });
    expect(foes(b).map((u) => used(two, u).length)).toEqual([1, 1]);
  });

  it('뒷줄이 비었으면 앞줄에서 가장 약해진 사람을 덮친다', () => {
    const b = den();
    for (const cls of ['mage', 'taoist'] as const) hero(b, cls).hp = 0;
    worn(hero(b, 'rogue'), 0.5);
    expect(prey(still(b, { warrior: hit(foe(b)) }), foe(b))).toEqual(['rogue']);
  });

  it('호령한 사람이 있으면 그 사람을 덮친다', () => {
    const b = den();
    worn(hero(b, 'mage'), 0.3);
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'roar'), rogue: hit(foe(b)) });
    expect([used(ev, foe(b)), prey(ev, foe(b))]).toEqual([[skill], ['warrior']]);
  });

  it('숨은 사람은 덮치지 못하고, 모두 숨었으면 아무도 다치지 않는다', () => {
    const b = den();
    worn(hero(b, 'mage'), 0.3).status.hide = 3;
    expect(prey(still(b, { warrior: hit(foe(b)) }), foe(b))).toEqual(['taoist']);
    const lone = den(['foldfrog'], ['rogue']);
    const r = hero(lone, 'rogue');
    const ev = still(lone, { rogue: cast(r, 'hide', foe(lone)) });
    expect([damage(ev, foe(lone)).length, has(r, 'hide'), prey(ev, foe(lone)), damage(ev, r)]).toEqual([1, true, [], []]);
  });

  it('무적인 사람은 다치지 않고, 수비 자세면 덜 다친다', () => {
    const struck = (ready: (m: Unit) => void, stance: StanceId = 'normal'): number => {
      const b = den();
      const m = worn(hero(b, 'mage'), 0.5);
      foe(b).atk = 1000;
      ready(m);
      const ev = still(b, { warrior: hit(foe(b)), mage: does({ kind: 'rest' }, stance) });
      expect(prey(ev, foe(b))).toEqual(['mage']);
      return sum(damage(ev, m));
    };
    const plain = struck(() => undefined);
    expect(struck((m) => void (m.status.vajra = 1))).toBe(0);
    expect(near(struck(() => undefined, 'guard') / plain, STANCES.guard.take)).toBe(true);
  });

  it('개구리가 때리다가 되받아 맞은 것에는 튕기지 않는다', () => {
    const b = den(['foldfrog'], ['warrior']);
    freeze(b);
    const u = attacks(foe(b));
    // 다음 턴에 뒤늦게 튕기지도 않는다
    const ev = [...turn(b, { warrior: hit(u, 'counter') }), ...still(b)];
    expect([damage(ev, u).length, used(ev, u)]).toEqual([1, []]);
  });

  it('이미 움직인 개구리도 튕기고, 먼저 튕긴 개구리도 제 차례를 갖는다', () => {
    const order = (spd: number): string[] => {
      const b = den();
      freeze(b);
      const u = Object.assign(attacks(foe(b)), { spd });
      return turn(b, { warrior: hit(u) }).flatMap((e) => ((e.t === 'melee' || e.t === 'mobskill') && e.uid === u.uid ? [e.t] : []));
    };
    expect(order(900)).toEqual(['melee', 'mobskill']);
    expect(order(1)).toEqual(['mobskill', 'melee']);
  });

  it('튕긴 것에 우리가 모두 쓰러지면 그대로 진다', () => {
    const b = den(['foldfrog'], ['warrior']);
    const [w, u] = [frail(hero(b, 'warrior')), foe(b)];
    u.atk = 1000;
    const ev = still(b, { warrior: hit(u) });
    expect([used(ev, u), fell(ev, w), b.over]).toEqual([[skill], true, 'lose']);
  });
});

describe('실 전화', () => {
  const line = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['cupphone', 'foldcrane']): Battle => hardy(pit(heroes, mobs));
  const wires = (ev: BattleEvent[]): number => all(ev, 'quirk').filter((e) => e.trait === 'wired').length;
  const left = (b: Battle, s: StatusId): number[] => foes(b).map((u) => u.status[s] ?? 0);
  const cursed = (b: Battle, u: Unit): BattleEvent[] => still(b, { taoist: cast(hero(b, 'taoist'), 'curse', u) });

  it('저에게 걸린 나쁜 상태가 곁의 적 모두에게 같은 턴 수로 옮는다', () => {
    const ways: [StatusId, ClassId, (u: Unit, phone: Unit) => Order][] = [
      ['curse', 'taoist', (u, phone) => cast(u, 'curse', phone)],
      ['broken', 'taoist', (u, phone) => cast(u, 'judge', phone)],
      ['fear', 'taoist', (u, phone) => cast(Object.assign(u, { arts: ['cower'] }), 'curse', phone)],
      ['frost', 'mage', (u, phone) => cast(u, 'frost', phone)],
      ['stun', 'mage', (u, phone) => cast(u, 'shock', phone)],
      ['burn', 'mage', (u, phone) => cast(u, 'ember', phone)],
      ['poison', 'rogue', (u, phone) => cast(u, 'venom', phone)],
      ['charm', 'warrior', (u, phone) => (Object.assign(u, { charm: 'pollen', crit: 100 }), hit(phone))],
    ];
    for (const [s, cls, order] of ways) {
      const b = line(PARTY, ['cupphone', 'foldcrane', 'foldcrane']);
      const ev = still(b, { [cls]: order(hero(b, cls), foe(b)) });
      expect(marks(ev, s), s).toEqual(foes(b).map((u) => u.uid));
      const [mine, ...rest] = left(b, s);
      expect([mine! > 0, rest], s).toEqual([true, [mine, mine]]);
    }
  });

  it('독과 화상은 아픈 정도도, 아픈 횟수도 그대로다', () => {
    const aches = (cls: ClassId, id: SkillId, s: 'poison' | 'burn'): [number, number][] => {
      const b = line();
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b)) });
      for (let i = 0; i < 5; i++) ev.push(...still(b));
      // 종이학과 실 전화기는 불에 똑같이 약하다
      return foes(b).map((u) => [sum(damage(ev, u, s)), damage(ev, u, s).length]);
    };
    for (const [phone, crane] of [aches('rogue', 'venom', 'poison'), aches('mage', 'ember', 'burn')]) {
      expect(phone![1]).toBeGreaterThan(1);
      expect(crane).toEqual(phone);
    }
  });

  it('곁의 적에게 이미 더 오래갈 것이 걸려 있으면 줄이지 않는다', () => {
    const b = line();
    foe(b, 1).status.curse = 20;
    cursed(b, foe(b));
    expect(left(b, 'curse')[1]).toBe(19);
  });

  it('곁의 적이 더 오래 갈 약한 독에 걸려 있었어도, 옮은 독만큼 아파진다', () => {
    const b = line(['rogue']);
    Object.assign(foe(b, 1), { status: { poison: 20 }, sting: { poison: 1 } });
    still(b, { rogue: cast(hero(b, 'rogue'), 'venom', foe(b)) });
    const ev = still(b);
    expect(damage(ev, foe(b, 1), 'poison')).toEqual(damage(ev, foe(b), 'poison'));
    expect(left(b, 'poison')[1]).toBe(18);
  });

  it('둘이어도 한 번만 옮고 되돌아오지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'cupphone', 'foldcrane']);
    const ev = cursed(b, foe(b));
    expect([wires(ev), marks(ev, 'curse')]).toEqual([1, foes(b).map((u) => u.uid)]);
    const after = Array.from({ length: 8 }, () => still(b)).flat();
    expect([wires(after), marks(after, 'curse'), left(b, 'curse')]).toEqual([0, [], [0, 0, 0]]);
  });

  it('곁의 적에게 건 것은 옮지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'foldcrane', 'foldcrane']);
    const u = foe(b, 1);
    expect(marks(cursed(b, u), 'curse')).toEqual([u.uid]);
  });

  it('우리에게 걸린 좋은 것은 옮지 않는다', () => {
    const b = line();
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'warrior')), warrior: cast(hero(b, 'warrior'), 'roar') });
    expect([wires(ev), foes(b).map((u) => Object.keys(u.status))]).toEqual([0, [[], []]]);
  });

  it('걸고 그 자리에서 쓰러뜨리면 옮지 않는다', () => {
    const b = line(['rogue']);
    const [r, phone, crane] = [hero(b, 'rogue'), foe(b), foe(b, 1)];
    // 첫 칼에 중독되고, 따라 나가는 분신의 칼에 쓰러진다
    r.status.echo = 3;
    phone.hp = Math.round(r.atk * 1.3);
    const ev = still(b, { rogue: cast(r, 'venom', phone) });
    expect([marks(ev, 'poison'), fell(ev, phone), has(crane, 'poison')]).toEqual([[phone.uid], true, false]);
  });

  it('전화기가 버텨서 걸리지 않은 마비는 옮지 않는다', () => {
    const b = line();
    foe(b).status.steady = 5;
    expect(marks(still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) }), 'stun')).toEqual([]);
  });

  it('곁의 적이 버티는 중이면 그것만 굳지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'foldcrane', 'foldcrane']);
    foe(b, 1).status.steady = 5;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect(marks(ev, 'stun')).toEqual([foe(b).uid, foe(b, 2).uid]);
  });

  it('기계에게는 듣는 것만 옮는다', () => {
    const b = line(PARTY, ['cupphone', 'tindog', 'foldcrane']);
    hero(b, 'taoist').arts = ['cower'];
    const ev = cursed(b, foe(b));
    const [phone, dog, crane] = foes(b).map((u) => u.uid);
    expect(marks(ev, 'curse').sort()).toEqual([phone, dog, crane].sort());
    expect(marks(ev, 'fear')).toEqual([phone, crane]);
  });

  it('아무에게도 옮지 않았으면 옮았다고 알리지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'tindog']);
    hero(b, 'taoist').arts = ['cower'];
    const ev = cursed(b, foe(b));
    // 쇠약은 기계에게도 듣고 겁은 듣지 않는다
    expect([marks(ev, 'curse').length, marks(ev, 'fear').length, wires(ev)]).toEqual([2, 1, 1]);
  });

  it('땅속에 숨은 적에게는 옮지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'foldcrane', 'foldcrane']);
    foe(b, 1).status.under = 3;
    expect(marks(cursed(b, foe(b)), 'curse')).toEqual([foe(b).uid, foe(b, 2).uid]);
  });

  it('액막이가 대신 받은 것은 실을 타지 않는다', () => {
    const b = line(PARTY, ['cupphone', 'driedfish', 'foldcrane']);
    const ev = cursed(b, foe(b));
    expect([wires(ev), marks(ev, 'curse')]).toEqual([0, [foe(b, 1).uid]]);
  });
});

describe.each([['허기', 'gulgak', 'starved'], ['끈 풀기', 'iol', 'unstrung']] as const)('%s: 걸리고 걷히는 때', (_, mob, s) => {
  const open = (heroes: ClassId[] = PARTY, mobs: MobId[] = [mob, 'gotgam', 'yukhon'], ready?: (h: { charm: CharmId | null }) => void): Battle => hardy(tough(stage({ heroes, mobs, ready })));
  const hung = (b: Battle): string[] => living(b, 'ally').filter((u) => has(u, s)).map((u) => u.uid);

  it('싸움이 시작되자마자 우리 모두에게 걸리고, 턴이 지나도 그대로다', () => {
    const b = open();
    expect(hung(b)).toEqual(PARTY);
    for (let i = 0; i < 5; i++) {
      const ev = still(b);
      expect([hung(b), marks(ev, s), marks(ev, s, false)], `${i + 1}턴`).toEqual([PARTY, [], []]);
    }
  });

  it('적에게는 걸리지 않는다', () => {
    const b = open();
    still(b);
    expect(foes(b).filter((u) => has(u, s))).toEqual([]);
  });

  it('쓰러뜨리면 그 자리에서 걷히고, 다시 걸리지 않는다', () => {
    const b = open();
    const u = frail(foe(b));
    quick(hero(b, 'mage'));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([fell(ev, u), marks(ev, s, false)]).toEqual([true, PARTY]);
    expect(at(ev, { t: 'status', status: s, on: false })).toBeLessThan(at(ev, { t: 'act', uid: 'warrior' }));
    still(b);
    expect(hung(b)).toEqual([]);
  });

  it('마비시키면 그 자리에서 걷히고, 풀리면 다시 걸린다', () => {
    const b = open();
    const u = foe(b);
    quick(hero(b, 'mage'));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect(at(ev, { t: 'status', status: s, on: false })).toBeLessThan(at(ev, { t: 'act', uid: 'warrior' }));
    expect([has(u, 'stun'), hung(b)]).toEqual([true, []]);
    while (has(u, 'stun')) {
      expect(hung(b)).toEqual([]);
      still(b);
    }
    expect(hung(b)).toEqual(PARTY);
  });

  it('느려지기만 한 것은 움직일 수 있으므로 걷히지 않는다', () => {
    const b = open();
    still(b, { mage: cast(hero(b, 'mage'), 'frost', foe(b)) });
    expect([has(foe(b), 'frost'), hung(b)]).toEqual([true, PARTY]);
  });

  it('둘이 서 있으면 하나를 치워도 남고, 둘 다 치워야 걷힌다', () => {
    const b = open(PARTY, [mob, mob, 'gotgam']);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b))) });
    expect(hung(b)).toEqual(PARTY);
    still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b, 1)) });
    expect(hung(b)).toEqual([]);
  });

  it('숨은 사람과 무적인 사람에게도 걸린다', () => {
    const b = open();
    foe(b).status.stun = 1;
    Object.assign(hero(b, 'rogue').status, { hide: 9 });
    for (const u of living(b, 'ally')) delete u.status[s];
    still(b, { taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect(hung(b)).toEqual(PARTY);
    // 무적인 동안에도 걸려 있다
    const ev = still(b, { taoist: use('meat', 'taoist') });
    expect(marks(ev, s, false)).toEqual([]);
  });

  it('도중에 일어선 사람에게도 걸린다', () => {
    const b = open();
    Object.assign(hero(b, 'warrior'), { hp: 0, status: {} });
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'warrior')) });
    expect([marks(ev, s), hung(b)]).toEqual([['warrior'], PARTY]);
  });

  it('턴이 끝날 때 노잣돈으로 일어선 사람에게도 걸린다', () => {
    // 끈이 풀리면 노잣돈도 듣지 않으므로 그 턴에만 굳어 있게 한다
    const b = open(PARTY, undefined, (h) => void (h.charm = 'deathcoin'));
    foe(b).status.stun = 1;
    Object.assign(hero(b, 'warrior'), { hp: 0, status: {} });
    still(b);
    expect([hero(b, 'warrior').hp > 0, hung(b)]).toEqual([mob === 'gulgak', mob === 'gulgak' ? PARTY : PARTY.slice(1)]);
  });

  it('정화, 부적, 명줄잇기로 씻기지 않는다', () => {
    const washes: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['정화', (b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') })],
      ['부적', () => ({ taoist: use('talisman', 'taoist') })],
      ['명줄잇기', () => ({ taoist: combo('lifeline', 'rogue') })],
    ];
    for (const [name, orders] of washes) {
      const b = open();
      b.momentum = 100;
      for (const u of living(b, 'ally')) u.status.curse = 5;
      const ev = still(b, orders(b));
      expect([marks(ev, 'curse', false).length > 0, marks(ev, s, false), hung(b)], name).toEqual([true, [], PARTY]);
    }
  });

  it('허물을 단 사람도 벗지 못하고, 허물은 아껴 둔다', () => {
    const b = open(['warrior', 'mage'], ['gulgak', 'iol'], (h) => void (h.charm = 'moltskin'));
    still(b);
    expect([hung(b), hero(b, 'warrior').spent]).toEqual([['warrior', 'mage'], []]);
  });

  it('남에게 옮는 상태가 아니다', () => {
    expect([lendable(s), BAD.includes(s)]).toEqual([false, false]);
  });
});

describe('허기', () => {
  const left = 1 - TRAITS.famine.by;
  type Act = (b: Battle) => Partial<Record<ClassId, Order>>;
  /** 많이 다친 네 사람이 굴각과 맞선 싸움. fed면 굴각이 굳어 있어 배고프지 않다 */
  const scene = (fed: boolean, act: Act, ready?: (b: Battle) => void): BattleEvent[] => {
    const b = hardy(pit(PARTY, ['gulgak', 'yukhon']));
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 1_000, atk: 3_000 });
    b.momentum = 100;
    ready?.(b);
    if (fed) {
      foe(b).status.stun = 9;
      for (const u of living(b, 'ally')) delete u.status.starved;
    }
    return still(b, act(b));
  };
  const healed = (ev: BattleEvent[]): [string, number][] => all(ev, 'heal').map((e) => [e.uid, e.amount]);
  /** 배고픈 채 되찾은 것을, 같은 싸움에서 배고프지 않을 때에 견준 몫 */
  const shares = (act: Act, ready?: (b: Battle) => void): number[] => {
    const [full, hungry] = [healed(scene(true, act, ready)), healed(scene(false, act, ready))];
    expect(hungry.map(([uid]) => uid)).toEqual(full.map(([uid]) => uid));
    return hungry.map(([, n], i) => n / full[i]![1]);
  };
  const wears = (who: ClassId, charm: CharmId) => (b: Battle): void => void (hero(b, who).charm = charm);

  const ways: [string, number, Act, ((b: Battle) => void)?][] = [
    ['축원', 1, (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) })],
    ['대축원', 4, (b) => ({ taoist: cast(hero(b, 'taoist'), 'healall') })],
    ['정화', 4, (b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') })],
    ['강신', 1, (b) => ({ taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'warrior')) })],
    ['떡', 1, () => ({ taoist: use('meat', 'warrior') })],
    ['부적', 1, () => ({ taoist: use('talisman', 'warrior') })],
    ['흡혈', 1, (b) => ({ warrior: hit(foe(b)) }), (b) => void (hero(b, 'warrior').status.vamp = 3)],
    ['핏빛 장비', 1, (b) => ({ warrior: hit(foe(b)) }), (b) => void (hero(b, 'warrior').leech = 30)],
    ['흡기공', 1, (b) => ({ rogue: cast(hero(b, 'rogue'), 'drain', foe(b, 1)) }), (b) => void frail(foe(b, 1))],
    ['십시일반', 1, (b) => ({ rogue: cast(hero(b, 'rogue'), 'dance', foe(b)) }), (b) => void (foe(b).status.curse = 5)],
    ['철옹성', 4, () => ({ warrior: combo('bulwark', 'taoist') })],
    ['명줄잇기', 4, () => ({ rogue: combo('lifeline', 'taoist') })],
    ['보살핌', 1, () => ({}), (b) => void hero(b, 'taoist').arts.push('care')],
    ['꿀단지', 4, () => ({ taoist: REST }), wears('taoist', 'honeypot')],
    ['빨대', 1, (b) => ({ warrior: hit(foe(b)) }), wears('warrior', 'strawtube')],
    ['꽃가지', 4, (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) }), wears('taoist', 'blossom')],
    ['산삼 뿌리', 3, () => ({ taoist: use('ginseng', 'warrior') }), (b) => (Object.assign(hero(b, 'warrior'), { hp: 0, status: {} }), wears('taoist', 'oldroot')(b))],
  ];

  it.each(ways)('되찾는 체력이 정한 몫만큼 준다: %s', (_, count, act, ready) => {
    const got = shares(act, ready);
    expect(got).toHaveLength(count);
    for (const n of got) expect(n).toBeCloseTo(left, 2);
  });

  it('명줄잇기로 일어선 사람이 이어서 되찾는 체력도 준다', () => {
    const got = shares(() => ({ rogue: combo('lifeline', 'taoist') }), (b) => void Object.assign(hero(b, 'warrior'), { hp: 0, status: {} }));
    expect(got).toEqual(PARTY.map(() => expect.closeTo(left, 2)));
  });

  it('노잣돈으로 일어선 사람을 다음 턴에 맨 먼저 고쳐도 준다', () => {
    const [low, full] = (['deathcoin', null] as const).map((charm) => {
      const b = hardy(pit(PARTY, ['gulgak', 'yukhon']));
      const w = hero(b, 'warrior');
      w.charm = charm;
      Object.assign(w, charm ? { hp: 0, status: {} } : { hp: 1_000 });
      still(b);
      if (!charm) foe(b).status.stun = 9;
      if (!charm) for (const u of living(b, 'ally')) delete u.status.starved;
      quick(hero(b, 'taoist'));
      return healed(still(b, { taoist: cast(hero(b, 'taoist'), 'heal', w) }))[0]![1];
    });
    expect(low! / full!).toBeCloseTo(left, 2);
  });

  it('굴각을 먼저 잡고 고치면 그 턴부터 모두 되찾고, 고치고 나서 잡으면 이미 준 뒤다', () => {
    const heals = (first: ClassId, starve = true): number => {
      const b = hardy(pit(PARTY, ['gulgak', 'yukhon']));
      if (!starve) for (const u of living(b, 'ally')) delete u.status.starved;
      hero(b, 'warrior').hp = 1_000;
      quick(hero(b, first));
      return healed(still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b))), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) }))[0]![1];
    };
    const full = heals('taoist', false);
    expect([heals('mage') / full, heals('taoist') / full]).toEqual([1, expect.closeTo(left, 2)]);
  });

  it('빈대까지 붙어 있으면 둘 다 듣는다', () => {
    const heal: Act = (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) });
    const amount = (mites: boolean, fed: boolean): number => healed(scene(fed, heal, (b) => void (mites && (hero(b, 'warrior').status.mites = 5))))[0]![1];
    expect(amount(true, false) / amount(false, true)).toBeCloseTo(left * (1 - STATUSES.mites.by), 2);
  });

  it('마력을 되찾는 것과 적이 되찾는 것은 그대로다', () => {
    const drunk = (fed: boolean): number[] => all(scene(fed, () => ({ taoist: use('wine', 'mage') }), (b) => void (hero(b, 'mage').mp = 0)), 'mp').map((e) => e.gain);
    expect(drunk(false)).toEqual(drunk(true));
    const b = hardy(pit(['warrior'], ['gulgak', 'yukhon']));
    foe(b, 1).hp = 1_000;
    freeze(b);
    const ev = turn(b, { warrior: hit(will(foe(b), 'lostheal'), 'counter') });
    expect(all(ev, 'heal').find((e) => e.uid === foe(b, 1).uid)!.amount).toBeGreaterThan(100_000);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    const pct = `${Math.round(TRAITS.famine.by * 100)}%`;
    expect([TRAITS.famine.desc, STATUSES.starved.desc].map((t) => t.includes(pct))).toEqual([true, true]);
  });
});

describe('끈 풀기', () => {
  const IDS = Object.keys(CHARMS) as CharmId[];
  /** 노리개가 들을 만한 일을 두루 벌이는 싸움. 두 번째 적은 이올이거나, 견줄 때는 끈을 풀지 않는 것이다 */
  const saga = (charm: CharmId | null, second: 'iol' | 'gotgam', { seed = 7, strung = [] }: { seed?: number; strung?: CharmId[] } = {}): string => {
    const b = tough(stage({
      seed, heroes: PARTY, mobs: ['gulgak', second, 'clawdino', 'foldfrog'], ready: (h) => void (h.charm = charm),
      more: { strung: Object.fromEntries(PARTY.map((c) => [c, strung])), purse: 1_000_000 },
    }));
    hardy(b, 10_000);
    const [w, r, m, t] = PARTY.map((c) => hero(b, c)) as [Unit, Unit, Unit, Unit];
    const [g, s, y, f] =foes(b) as [Unit, Unit, Unit, Unit];
    for (const u of foes(b)) Object.assign(u, { atk: 400, evade: 0.3 });
    const log: BattleEvent[][] = [structuredClone(b.units).map((u): BattleEvent => ({ t: 'join', unit: { ...u, charm: null, strung: undefined, power: 0, mem: {} } }))];
    const rests = does({ kind: 'rest' }, 'guard');
    const turns: (() => Partial<Record<ClassId, Order>>)[] = [
      () => ({ warrior: rests, rogue: hit(g, 'first'), mage: cast(m, 'ember', g), taoist: cast(t, 'might', t) }),
      // 앞줄 너머를 가까이서 치고, 막는 적을 치고, 독이 오르고, 적을 쓰러뜨린다
      () => {
        will(g, 'facesteal', 'warrior').stance = 'guard';
        will(f, 'venom', 'warrior');
        r.crit = 100;
        return { warrior: hit(s), rogue: hit(g), mage: cast(m, 'thunder'), taoist: cast(t, 'heal', w) };
      },
      () => ({ warrior: hit(g, 'assault'), rogue: cast(r, 'backstab', frail(y)), mage: cast(m, 'fire', g), taoist: use('meat', 'warrior') }),
      // 앞의 벼락이 일찍 돌아왔으면 다시 쓴다
      () => {
        // 겁먹은 채로는 반격 자세를 잡지 못한다
        delete w.status.fear;
        w.status.taunt = 1;
        will(g, 'potswing', 'warrior');
        return { warrior: hit(g, 'counter'), rogue: hit(f), mage: cast(m, 'thunder'), taoist: cast(t, 'judge', g) };
      },
      // 느려지고 무너진 적을 친다. 크게 다친 사람이 있다
      () => {
        Object.assign(g.status, { frost: 2, broken: 2 });
        b.momentum = 100;
        m.hp = 3_000;
        return { warrior: combo('cross', 'rogue', g), mage: hit(g), taoist: REST };
      },
      () => {
        r.hp = 1;
        r.status.marked = 2;
        will(g, 'pinch', 'rogue');
        return { warrior: hit(g), rogue: REST, mage: cast(m, 'frost', g), taoist: hit(g) };
      },
      () => {
        Object.assign(r, { hp: 0, status: {} });
        return { warrior: rests, mage: hit(g), taoist: REST };
      },
      () => ({ warrior: hit(g), rogue: hit(g), mage: hit(g), taoist: use('ginseng', 'rogue') }),
      // 마력이 모자란 채로 쓴다
      () => {
        m.mp = 0;
        return { warrior: hit(g), rogue: hit(g), mage: cast(m, 'fire', g), taoist: hit(g) };
      },
    ];
    for (const orders of turns) {
      for (const u of living(b, 'ally')) u.mp = Math.round(u.maxMp * 0.6);
      log.push(turn(b, orders()));
    }
    return JSON.stringify(log);
  };

  it('어느 노리개를 달아도 달지 않은 것과 똑같은 싸움이 된다', () => {
    const fights = [7, 8, 9, 10].map((seed) => ({ seed, bare: saga(null, 'iol', { seed }), free: saga(null, 'gotgam', { seed }) }));
    const idle: CharmId[] = [];
    const alive: CharmId[] = [];
    for (const id of IDS) {
      // 이올이 없을 때 싸움이 달라지는 운을 골라야, 그 노리개를 정말로 써 본 것이다
      const fight = fights.find(({ seed, free }) => saga(id, 'gotgam', { seed }) !== free);
      if (!fight) idle.push(id);
      else if (saga(id, 'iol', { seed: fight.seed }) !== fight.bare) alive.push(id);
    }
    expect({ idle, alive }).toEqual({ idle: [], alive: [] });
  });

  it('굴에서 여러 개를 달아도 하나도 듣지 않는다', () => {
    const strung = IDS.filter((id) => id !== 'gat');
    for (const seed of [7, 8, 9]) expect(saga('gat', 'iol', { seed, strung }) === saga(null, 'iol', { seed }), `${seed}`).toBe(true);
  });

  /** 우리 노리개를 푸는 이올이 뒷줄에 선 싸움 */
  const tied = (charm: CharmId | null, { heroes = PARTY, mobs = ['gulgak', 'iol'], strung = [], seed = 7 }: { heroes?: ClassId[]; mobs?: MobId[]; strung?: CharmId[]; seed?: number } = {}): Battle =>
    hardy(tough(stage({ heroes, mobs, seed, ready: (h) => void (h.charm = charm), more: { strung: Object.fromEntries(heroes.map((c) => [c, strung])) } })));
  const iolOf = (b: Battle): Unit => foes(b).find((u) => u.mob === 'iol')!;
  /** 주술사가 이올을 쓰러뜨린다 */
  const burns = (b: Battle): Order => cast(hero(b, 'mage'), 'fire', frail(iolOf(b)));

  it('이올을 잡으면 그 턴에 뒤이어 치는 것부터 다시 듣는다', () => {
    const first = 1 + CHARMS.mainspring.winds!.by;
    const lift = (killer: ClassId, strung: CharmId[] = []): number => {
      const dealt = (charm: CharmId | null, more: CharmId[]): number => {
        const b = tied(charm, { strung: more });
        quick(hero(b, killer));
        return damage(still(b, { mage: burns(b), warrior: hit(foe(b)) }), foe(b), 'hit')[0]!;
      };
      return dealt(strung.length > 0 ? null : 'mainspring', strung) / dealt(null, []);
    };
    expect([lift('mage'), lift('mage', ['gat', 'mainspring']), lift('warrior')]).toEqual([expect.closeTo(first, 1), expect.closeTo(first, 1), 1]);
  });

  it('이올이 굳어 있는 동안에만 듣는다', () => {
    const b = tied('ironscale');
    const eased = (): number => blow(b, foe(b), hero(b, 'warrior')) / blow(b, foe(b), { ...hero(b, 'warrior'), charm: null });
    const seen = [eased()];
    still(b, { mage: cast(hero(b, 'mage'), 'shock', iolOf(b)) });
    seen.push(eased());
    while (has(iolOf(b), 'stun')) still(b);
    seen.push(eased());
    expect(seen).toEqual([1, expect.closeTo(1 - CHARMS.ironscale.by), 1]);
  });

  /** 전사가 쓰러질 만큼 맞는 턴 */
  const slain = (b: Battle): boolean => {
    freeze(b);
    const w = Object.assign(hero(b, 'warrior'), { hp: 1 });
    Object.assign(foe(b), { atk: 5_000, plan: { kind: 'attack', target: 'warrior' } });
    w.status.taunt = 1;
    return fell(turn(b, { warrior: use('wine', 'warrior') }), w);
  };

  it('한 번만 막아 주는 갓은 풀려 있는 동안 듣지도, 써 버리지도 않는다', () => {
    expect(slain(tied('gat'))).toBe(true);
    const b = tied('gat');
    still(b);
    still(b, { mage: burns(b) });
    expect([slain(b), slain(b)]).toEqual([false, true]);
  });

  it('이미 써 버린 갓은 풀렸다가 다시 매여도 되살아나지 않는다', () => {
    const b = tied('gat');
    iolOf(b).status.stun = 3;
    still(b);
    expect(slain(b)).toBe(false);
    while (!has(hero(b, 'warrior'), 'unstrung')) still(b);
    still(b, { mage: burns(b) });
    expect([has(hero(b, 'warrior'), 'unstrung'), slain(b)]).toEqual([false, true]);
  });

  it('노잣돈을 쥐고 쓰러진 사람은 이올이 서 있는 동안 일어나지 못하고, 이올을 잡은 턴이 끝날 때 일어난다', () => {
    const b = tied('deathcoin');
    Object.assign(hero(b, 'warrior'), { hp: 0, status: {} });
    still(b);
    expect(hero(b, 'warrior').hp).toBe(0);
    still(b, { mage: burns(b) });
    expect(hero(b, 'warrior').hp).toBeGreaterThan(0);
  });

  it('모두 쓰러졌을 때도 이올이 서 있으면 노잣돈이 듣지 않는다', () => {
    const over = (mobs: MobId[]): string | null => {
      const b = tied('deathcoin', { heroes: ['warrior'], mobs });
      slain(b);
      return b.over;
    };
    expect([over(['gulgak', 'iol']), over(['gulgak', 'gotgam'])]).toEqual(['lose', null]);
  });

  it('방울을 단 사람도 끈이 풀린 동안에는 겁먹는다', () => {
    const cowed = (second: MobId): number => {
      let n = 0;
      for (let seed = 1; seed <= 12; seed++) {
        const b = tied('pupbell', { mobs: ['gulgak', second], seed });
        freeze(b);
        will(foe(b), 'facesteal', 'warrior');
        n += marks(turn(b), 'fear').length;
      }
      return n;
    };
    expect(cowed('iol')).toBeGreaterThan(0);
    expect(cowed('gotgam')).toBe(0);
  });

  it('여우구슬을 단 사람도 끈이 풀린 동안에는 이름에 대답하면 홀린다', () => {
    const lured = (second: MobId): string[] => {
      const b = tied('foxbead', { heroes: ['warrior'], mobs: ['yukhon', second] });
      freeze(b);
      return marks(turn(b, { warrior: hit(foe(b)) }), 'charm');
    };
    expect([lured('iol'), lured('gotgam')]).toEqual([['warrior'], []]);
  });

  it('부엉이 눈을 달아도 끈이 풀린 동안에는 가려진 예고가 보이지 않고, 이올을 잡으면 보인다', () => {
    const b = tied('owleye', { mobs: ['egg', 'iol'] });
    const before = veiled(foe(b));
    still(b, { mage: burns(b) });
    expect([before, veiled(foe(b))]).toEqual([true, false]);
  });

  it.each(['tigerember', 'foxbead'] as const)('별을 부르고 쓰러진 사람의 노리개도 이올이 서 있으면 듣지 않는다: %s', (id) => {
    const star = (charm: CharmId | null): number => {
      const b = tied(charm);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      Object.assign(hero(b, 'mage'), { hp: 0, status: {} });
      return damage(still(b), foe(b))[0]!;
    };
    expect(star(id) / star(null)).toBeCloseTo(1, 2);
  });

  it('돌부처 조각도 이올을 잡으면 그 턴에 맞는 것부터 듣는다', () => {
    const hurts = (charm: CharmId | null): number => {
      const b = tied(charm);
      quick(hero(b, 'mage'));
      freeze(b);
      will(foe(b), 'trapsnap', 'taoist').atk = 1_000;
      return damage(turn(b, { mage: burns(b), taoist: REST }), hero(b, 'taoist'))[0]!;
    };
    expect(hurts('stonebuddha') / hurts(null)).toBeCloseTo(1 - CHARMS.stonebuddha.still!, 1);
  });

  it('눈 목도리도 이올을 잡으면, 지난 턴에 수비로 맞은 덕을 그 턴부터 본다', () => {
    const dealt = (charm: CharmId | null): number => {
      const b = tied(charm);
      iolOf(b).status.stun = 2;
      still(b);
      freeze(b);
      hero(b, 'warrior').status.taunt = 1;
      Object.assign(foe(b), { atk: 100, plan: { kind: 'attack', target: 'warrior' } });
      turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
      expect(has(hero(b, 'warrior'), 'unstrung')).toBe(true);
      quick(hero(b, 'mage'));
      return damage(still(b, { mage: burns(b), warrior: hit(foe(b)) }), foe(b), 'hit')[0]!;
    };
    expect(dealt('snowscarf') / dealt(null)).toBeCloseTo(1 + CHARMS.snowscarf.bides!, 1);
  });
});

describe('이름 부르기', () => {
  type Orders = Partial<Record<ClassId, Order>>;
  const wood = (heroes: ClassId[] = PARTY, mobs: MobId[] = ['yukhon', 'gulgak'], seed = 7): Battle => {
    const b = hardy(tough(stage({ heroes, mobs, seed })));
    b.momentum = 100;
    return b;
  };
  const named = (b: Battle, u = foe(b)): string | undefined => u.tell?.target;
  /** 모두가 부르지 않은 적을 기본 공격으로 친다 */
  const everyone = (b: Battle, to = foe(b, 1)): Orders => Object.fromEntries(PARTY.map((c) => [c, hit(to)]));
  /** 이 사람의 이름이 불린 턴까지 보낸다. 그 사람은 맨 먼저 움직인다 */
  const calls = (who: ClassId, b = wood()): Battle => {
    until(b, (u) => named(b, u) === who);
    quick(hero(b, who));
    return b;
  };
  /** 불린 사람이 이 일을 한 턴에 홀린 사람들 */
  const lured = (who: ClassId, act: (b: Battle) => Orders, ready?: (b: Battle) => void): string[] => {
    const b = calls(who);
    ready?.(b);
    return marks(still(b, act(b)), 'charm');
  };
  const casts = (who: ClassId, id: SkillId, on: (b: Battle) => Unit | undefined = (b) => foe(b, 1)) => (b: Battle): Orders => ({ [who]: cast(hero(b, who), id, on(b)) });

  it('턴마다 한 사람을 부르고, 그 사람이 예고에 보인다', () => {
    const b = wood();
    for (let i = 0; i < 6; i++) {
      expect([PARTY.some((c) => c === named(b)), foe(b).tell?.text], `${i + 1}턴`).toEqual([true, '이름을 부른다']);
      still(b);
    }
  });

  it('부른 사람이 뒷줄에 있어도 그 사람을 친다', () => {
    // 이름표 뿌리기는 본디 뒷줄까지 닿으므로 기본 공격으로 본다
    const b = calls('taoist');
    expect(foe(b).plan?.kind).not.toBe('idle');
    foe(b).plan = { kind: 'attack', target: 'taoist' };
    expect(prey(turn(b), foe(b))).toEqual(['taoist']);
  });

  const HITS: [ClassId, SkillId][] = [
    ['warrior', 'taegeuk'], ['warrior', 'double'], ['warrior', 'pierce'], ['warrior', 'last'], ['warrior', 'quake'], ['warrior', 'oath'], ['warrior', 'skysplit'],
    ['rogue', 'backstab'], ['rogue', 'hide'], ['rogue', 'dance'], ['rogue', 'venom'], ['rogue', 'vital'],
    ['mage', 'fire'], ['mage', 'hell'], ['mage', 'thunder'], ['mage', 'frost'], ['mage', 'ember'], ['mage', 'meteor'], ['taoist', 'judge'],
  ];
  it.each(HITS)('피해를 주는 기술은 대답이다: %s %s', (who, id) => {
    expect(lured(who, casts(who, id))).toEqual([who]);
  });

  it('마력을 채우며 치는 운기와, 빨아들이는 흡기공도 대답이다', () => {
    expect(lured('mage', casts('mage', 'mana'), (b) => void (hero(b, 'mage').mp = 0))).toEqual(['mage']);
    expect(lured('rogue', casts('rogue', 'drain'), (b) => void frail(foe(b, 1)))).toEqual(['rogue']);
  });

  it('기본 공격은 반격 자세만 빼고 모두 대답이다', () => {
    const got = (['normal', 'assault', 'guard', 'first', 'counter'] as const).map((s) => lured('warrior', (b) => ({ warrior: hit(foe(b, 1), s) })).length);
    expect(got).toEqual([1, 1, 1, 1, 0]);
  });

  it('반격 자세로 기다리다 되받아친 것은 대답이 아니고, 반격 자세로 기술을 쓰면 대답이다', () => {
    const b = calls('warrior');
    freeze(b);
    hero(b, 'warrior').status.taunt = 1;
    foe(b, 1).plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(foe(b, 1), 'counter') });
    expect([all(ev, 'melee').some((e) => e.counter), marks(ev, 'charm')]).toEqual([true, []]);
    expect(lured('mage', (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x, 1), 1, 'counter') }))).toEqual(['mage']);
  });

  const QUIET: [ClassId, SkillId][] = [
    ['warrior', 'roar'], ['rogue', 'smoke'], ['rogue', 'shadow'], ['taoist', 'heal'], ['taoist', 'healall'], ['taoist', 'purify'], ['taoist', 'vajra'], ['taoist', 'might'],
  ];
  it.each(QUIET)('고치거나 제 몸에 쓰는 기술은 대답이 아니다: %s %s', (who, id) => {
    expect(lured(who, casts(who, id, (b) => hero(b, who)))).toEqual([]);
  });

  it('소생과, 고치면서 덤으로 적을 다치게 하는 것도 대답이 아니다', () => {
    const wounded = (b: Battle): void => void Object.assign(hero(b, 'warrior'), { hp: 0, status: {} });
    expect(lured('taoist', casts('taoist', 'revive', (b) => hero(b, 'warrior')), wounded)).toEqual([]);
    const b = calls('taoist');
    hero(b, 'taoist').arts.push('karma');
    hero(b, 'warrior').hp = 1;
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) });
    expect([foes(b).some((u) => damage(ev, u).length > 0), marks(ev, 'charm')]).toEqual([true, []]);
  });

  it('쉬거나 물건을 쓰는 것은 대답이 아니다', () => {
    expect(lured('taoist', () => ({}))).toEqual([]);
    for (const item of ['meat', 'wine', 'talisman'] as const) expect(lured('taoist', () => ({ taoist: use(item, 'taoist') })), item).toEqual([]);
  });

  it.each([['mage', 'shock'], ['taoist', 'curse']] as const)('피해 없이 적에게 거는 기술은 대답이 아니다: %s %s', (who, id) => {
    expect(lured(who, casts(who, id))).toEqual([]);
  });

  it('기술이 막혀 기본 공격으로 나가면 대답이다', () => {
    expect(lured('taoist', casts('taoist', 'heal', (b) => hero(b, 'taoist')), (b) => void (hero(b, 'taoist').mp = 0))).toEqual(['taoist']);
  });

  it('칠 것이 닿지 않아 아무도 치지 못했으면 대답이 아니다', () => {
    const b = calls('warrior');
    for (const u of foes(b)) u.status.aloft = 3;
    const ev = still(b, { warrior: hit(foe(b, 1)) });
    expect([all(ev, 'melee'), marks(ev, 'charm')]).toEqual([[], []]);
  });

  it('때리는 합격기에 나서면 먼저 나선 사람이든 짝이든 불린 사람만 홀린다', () => {
    for (const id of ['cross', 'flamesword', 'firedance', 'stormcall'] as const) {
      const [a, c] = COMBOS[id].pair;
      for (const who of [a, c]) expect(lured(who, (b) => ({ [a]: combo(id, c, foe(b, 1)) })), `${id} ${who}`).toEqual([who]);
      const other = PARTY.find((x) => x !== a && x !== c)!;
      expect(lured(other, (b) => ({ [a]: combo(id, c, foe(b, 1)) })), id).toEqual([]);
    }
  });

  it('고치는 합격기는 대답이 아니다', () => {
    for (const id of ['bulwark', 'lifeline'] as const) {
      const [a, c] = COMBOS[id].pair;
      for (const who of [a, c]) expect(lured(who, () => ({ [a]: combo(id, c) })), `${id} ${who}`).toEqual([]);
    }
  });

  it('불리지 않은 사람은 쳐도 홀리지 않는다', () => {
    expect(lured('taoist', (b) => ({ warrior: hit(foe(b, 1)), rogue: hit(foe(b, 1)), mage: hit(foe(b, 1)) }))).toEqual([]);
  });

  it('지난 턴에 부른 별은, 불린 턴에 떨어져도 대답이 아니다', () => {
    const b = wood(['mage']);
    foe(b).status.stun = 1;
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(named(b)).toBe('mage');
    const ev = still(b, { mage: use('meat', 'mage') });
    expect([damage(ev, foe(b, 1)).length, marks(ev, 'charm')]).toEqual([1, []]);
  });

  it('대답하면 적힌 턴만큼 넋을 잃고, 그 뒤에는 멀쩡하다', () => {
    const b = calls('warrior');
    still(b, { warrior: hit(foe(b, 1)) });
    const lost = Array.from({ length: TRAITS.namecall.turns + 1 }, () => {
      const dazed = has(hero(b, 'warrior'), 'charm');
      const obeyed = all(still(b, { warrior: use('talisman', 'warrior') }), 'item').some((e) => e.uid === 'warrior');
      b.bag.talisman = 3;
      return [dazed, obeyed];
    });
    expect(lost).toEqual([...Array.from({ length: TRAITS.namecall.turns }, () => [true, false]), [false, true]]);
  });

  it('부른 것을 먼저 잡거나 굳히면 부르지 않은 것이 되고, 대답한 뒤에 잡으면 늦다', () => {
    const after = (first: ClassId, id: SkillId): string[] => {
      const b = calls('warrior');
      hero(b, 'warrior').spd = 1_000;
      hero(b, 'mage').spd = first === 'mage' ? 9_999 : 1;
      if (id === 'fire') frail(foe(b));
      return marks(still(b, { mage: cast(hero(b, 'mage'), id, foe(b)), warrior: hit(foe(b, 1)) }), 'charm');
    };
    expect([after('mage', 'fire'), after('mage', 'shock'), after('warrior', 'fire'), after('warrior', 'shock')]).toEqual([[], [], ['warrior'], ['warrior']]);
  });

  it('불린 사람이 부른 것을 그 한 번에 쓰러뜨리면 홀리지 않는다', () => {
    const ready = (b: Battle): void => void frail(foe(b));
    expect(lured('mage', casts('mage', 'fire', (b) => foe(b)), ready)).toEqual([]);
    expect(lured('mage', casts('mage', 'thunder'), ready)).toEqual([]);
    expect(lured('rogue', (b) => ({ warrior: combo('cross', 'rogue', foe(b)) }), ready)).toEqual([]);
  });

  it('굳어 있던 것은 그 턴에 아무도 부르지 않는다', () => {
    const b = calls('warrior');
    still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect([has(foe(b), 'stun'), named(b)]).toEqual([true, undefined]);
    expect(marks(still(b, everyone(b)), 'charm')).toEqual([]);
  });

  it('굳어 있던 것을 곁의 적이 닦아 깨워도, 부르지 않은 턴에는 아무도 홀리지 않는다', () => {
    const b = calls('warrior', wood(PARTY, ['yukhon', 'gulgak', 'plover']));
    still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect([has(foe(b), 'stun'), named(b)]).toEqual([true, undefined]);
    foe(b, 2).spd = 99_999;
    const ev = turn(b, everyone(b));
    expect([marks(ev, 'stun', false), marks(ev, 'charm')]).toEqual([[foe(b).uid], []]);
  });

  it('뒤를 잡힌 첫 턴에는 부르지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['yukhon', 'gulgak'], more: { ambush: true } })));
    expect(named(b)).toBeUndefined();
    expect(marks(still(b, everyone(b)), 'charm')).toEqual([]);
  });

  it('무적이거나 여우구슬을 단 사람은 대답해도 홀리지 않고, 허물은 홀림을 벗는다', () => {
    const swings = (b: Battle): Orders => ({ warrior: hit(foe(b, 1)) });
    expect(lured('warrior', (b) => ({ ...swings(b), taoist: cast(hero(b, 'taoist'), 'vajra') }))).toEqual([]);
    for (const id of ['foxbead', 'moltskin'] as const) expect(lured('warrior', swings, (b) => void (hero(b, 'warrior').charm = id)), id).toEqual([]);
  });

  it('숨었거나 굳었거나 홀린 사람은 부르지 않는다', () => {
    for (const s of ['hide', 'stun', 'charm'] as const) {
      for (const seed of [3, 4, 5]) {
        const b = wood(undefined, undefined, seed);
        const seen = Array.from({ length: 6 }, () => {
          for (const c of ['warrior', 'mage'] as const) hero(b, c).status[s] = 3;
          still(b);
          return named(b);
        });
        expect(new Set(seen), `${s} ${seed}`).toEqual(new Set(['rogue', 'taoist']));
      }
    }
  });

  it('부를 만한 사람이 하나도 없으면 부르지 않는다', () => {
    const b = wood();
    for (const u of living(b, 'ally')) u.status.hide = 3;
    still(b);
    expect(named(b)).toBeUndefined();
  });

  it('지난 턴에 부른 사람은 거르고, 혼자 남으면 그 사람을 거듭 부른다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const b = wood(['warrior', 'mage'], undefined, seed);
      const list = Array.from({ length: 6 }, () => (still(b), named(b)));
      expect(list.every((x, i) => x !== undefined && x !== list[i - 1]), `${seed}`).toBe(true);
    }
    const b = wood(['warrior']);
    expect(Array.from({ length: 3 }, () => (still(b), named(b)))).toEqual(['warrior', 'warrior', 'warrior']);
  });

  it('둘이 부르면 서로 다른 사람을 부르고, 저마다 대답한 사람이 홀린다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const b = wood(PARTY, ['yukhon', 'yukhon', 'gulgak'], seed);
      for (let i = 0; i < 8; i++) {
        expect(new Set([named(b), named(b, foe(b, 1))]).size, `${seed}: ${i + 1}턴`).toBe(2);
        still(b);
      }
      const both = [named(b), named(b, foe(b, 1))];
      const ev = still(b, everyone(b, foe(b, 2)));
      expect(new Set(marks(ev, 'charm'))).toEqual(new Set(both));
    }
  });

  it('둘이 불러도, 부를 사람이 넉넉하면 지난 턴에 불린 사람은 모두 거른다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const b = wood(PARTY, ['yukhon', 'yukhon', 'gulgak'], seed);
      let last: (string | undefined)[] = [];
      for (let i = 0; i < 8; i++) {
        const now = [named(b), named(b, foe(b, 1))];
        expect(now.filter((x) => last.includes(x)), `${seed}: ${i + 1}턴`).toEqual([]);
        last = now;
        still(b);
      }
    }
  });

  it('호령한 사람이 있으면 지난 턴에 불렀어도, 둘이 불러도 그 사람을 부른다', () => {
    const b = calls('warrior', wood(PARTY, ['yukhon', 'yukhon', 'gulgak']));
    still(b, { warrior: cast(hero(b, 'warrior'), 'roar') });
    expect([named(b), named(b, foe(b, 1))]).toEqual(['warrior', 'warrior']);
  });

  it('이름이 불린 뒤에 다른 사람이 호령해도, 불린 사람은 그대로다', () => {
    expect(lured('mage', (b) => ({ warrior: cast(hero(b, 'warrior'), 'roar'), mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) }))).toEqual(['mage']);
  });
});

describe('무서운 곶감', () => {
  const timid = 1 - TRAITS.dread.by;
  /** 굴각이 이 일을 할 때 우리가 다치는 것을, 같은 싸움에서 곶감이 없을 때에 견준 배율 */
  const eased = (act: (u: Unit) => void, mobs: DenMob[] = ['gulgak', 'gotgam'], ready?: (b: Battle) => void): number[] => {
    const dealt = (scared: boolean): number[] => {
      const b = hardy(pit(PARTY, mobs));
      for (const u of foes(b).slice(1)) if (!scared) Object.assign(u, { hp: 0, status: {} });
      freeze(b);
      if (scared) ready?.(b);
      act(Object.assign(foe(b), { atk: 5_000 }));
      const ev = turn(b);
      return PARTY.flatMap((c) => damage(ev, hero(b, c)));
    };
    const [soft, full] = [dealt(true), dealt(false)];
    expect(soft).toHaveLength(full.length);
    return soft.map((n, i) => n / full[i]!);
  };
  const SOFT = expect.closeTo(timid, 2);

  it('곁의 적이 기본 공격과 기술, 모두를 때리는 기술로 덜 아프게 때린다', () => {
    expect(eased((u) => void (u.plan = { kind: 'attack', target: 'warrior' }))).toEqual([SOFT]);
    expect(eased((u) => void will(u, 'potswing', 'warrior'))).toEqual([SOFT]);
    expect(eased((u) => void will(u, 'mountainroar'))).toEqual([SOFT, SOFT, SOFT, SOFT]);
  });

  it('곶감이 둘이어도 겹치지 않는다', () => {
    expect(eased((u) => void will(u, 'potswing', 'warrior'), ['gulgak', 'gotgam', 'gotgam'])).toEqual([SOFT]);
  });

  it('곶감이 굳어 있어도 서 있는 동안에는 겁낸다', () => {
    expect(eased((u) => void will(u, 'potswing', 'warrior'), undefined, (b) => void (foe(b, 1).status.stun = 3))).toEqual([SOFT]);
  });

  it('곶감 저 자신은 겁내지 않는다', () => {
    // 레벨이 같은 굴각이 겁내지 않을 때의 힘과 견준다
    const b = pit(PARTY, ['gulgak', 'gotgam']);
    const power = (u: Unit): number => blow(b, u, hero(b, 'warrior'), 'normal');
    const own = power(foe(b, 1));
    foe(b, 1).hp = 0;
    expect([foe(b).level, power(foe(b))]).toEqual([foe(b, 1).level, own]);
  });

  it('곶감을 잡으면 그 턴에 뒤이어 때리는 것부터 도로 아프다', () => {
    const [with_, without] = [true, false].map((there) => {
      const b = hardy(pit(PARTY, ['gulgak', 'gotgam']));
      quick(hero(b, 'mage'));
      if (!there) Object.assign(foe(b, 1), { hp: 0, status: {} });
      freeze(b);
      will(foe(b), 'potswing', 'warrior').atk = 5_000;
      const ev = turn(b, there ? { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b, 1))) } : {});
      return damage(ev, hero(b, 'warrior'))[0]!;
    });
    expect(near(with_! / without!, 1, 0.15)).toBe(true);
  });

  const parting = traitIn('gotgam', 'dread').leaves.item;
  /** 곶감들만 남기고 나머지를 쓰러뜨리는 턴 */
  const alone = (mobs: MobId[]): { b: Battle; ev: BattleEvent[]; had: number } => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs, more: { bag: { ...EMPTY } } })));
    const had = b.bag[parting];
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b))) });
    return { b, ev, had };
  };

  it('저희만 남은 턴이 끝날 때 떡을 하나씩 두고 떠나고, 싸움은 이긴다', () => {
    for (const mobs of [['gulgak', 'gotgam'], ['gulgak', 'gotgam', 'gotgam']] as MobId[][]) {
      const { b, ev, had } = alone(mobs);
      const persimmons = foes(b).slice(1);
      expect([all(ev, 'leave').map((e) => e.uid), b.bag[parting] - had, b.over]).toEqual([persimmons.map((u) => u.uid), persimmons.length, 'win']);
      // 쓰러뜨린 것이 아니다
      expect([b.slain, persimmons.some((u) => fell(ev, u))]).toEqual([['gulgak'], false]);
      expect(at(ev, { t: 'over' })).toBeGreaterThan(at(ev, { t: 'leave' }));
    }
  });

  it('다른 적이 하나라도 서 있으면 떠나지 않는다', () => {
    const { b, ev, had } = alone(['gulgak', 'gotgam', 'iol']);
    expect([all(ev, 'leave'), b.bag[parting] - had, b.over]).toEqual([[], 0, null]);
  });

  it('떠나기 전에 잡으면 쓰러뜨린 것이고, 떡을 두고 가지 않는다', () => {
    const b = hardy(pit(PARTY, ['gotgam', 'gulgak']));
    const had = b.bag[parting];
    for (const u of foes(b)) frail(u);
    still(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    expect([b.over, new Set(b.slain), b.bag[parting] - had]).toEqual(['win', new Set(['gotgam', 'gulgak']), 0]);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    expect(TRAITS.dread.desc).toContain(`${Math.round(TRAITS.dread.by * 100)}%`);
  });
});
