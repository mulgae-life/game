import { describe, expect, it } from 'vitest';
import { forecast, has, living, unitOf } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, ComboId, MobId, Order, StatusId, Unit } from '../src/core/types';
import { SKILLS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, blow, cast, damage, does, fell, foe, frail, hardy, hero, hit, near, PARTY, plan, prey, quick, REST, rule, stage, sum, tough, turn, until } from './kit';
import { autoAll } from './play';

describe('점 보는 돼지', () => {
  const d = rule('lotpig', 'oracle');
  const { blessed, jinxed, broken } = STATUSES;
  const open = (heroes: ClassId[] = PARTY, seed = 7, mobs: MobId[] = ['lotpig']): Battle => hardy(tough(stage({ heroes, mobs, boss: 'lotpig', seed })));
  const pig = (b: Battle): Unit => foe(b);
  /** 이 점괘를 받은 사람들 */
  const drew = (b: Battle, s: StatusId): ClassId[] => living(b, 'ally').filter((u) => has(u, s)).map((u) => u.cls!);
  const bad = (b: Battle): ClassId => drew(b, 'jinxed')[0]!;
  const good = (b: Battle): ClassId => drew(b, 'blessed')[0]!;
  const bags = (b: Battle): number => pig(b).mem.gauge ?? 0;
  /** 이 사람이 이 점괘를 받은 판 */
  function dealt(cls: ClassId, s: StatusId, heroes = PARTY, mobs?: MobId[]): Battle {
    for (let seed = 1; seed < 200; seed++) {
      const b = open(heroes, seed, mobs);
      if (drew(b, s)[0] === cls) return b;
    }
    throw new Error(`${cls}에게 ${s}가 오는 판이 없다`);
  }
  /** 돼지의 자세가 피해를 흔들지 않게 하고 가만히 세워 한 턴을 보낸다 */
  const calmly = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    Object.assign(pig(b), { stance: 'normal', plan: { kind: 'idle' } });
    return turn(b, orders);
  };
  /** 적힌 사람 말고는 모두 돼지를 친다 */
  const swing = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): Partial<Record<ClassId, Order>> => ({ ...Object.fromEntries(living(b, 'ally').map((u) => [u.cls!, hit(pig(b))])), ...orders });
  /** 흉인 사람은 쉬고 나머지는 친다 */
  const ward = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => calmly(b, swing(b, { [bad(b)]: REST, ...orders }));
  /** 주머니를 이만큼 채운다 */
  function filled(n: number, b = open()): Battle {
    for (let i = 0; i < n; i++) ward(b);
    return b;
  }
  /** 돼지가 때린 사람들. 점괘를 뽑아 주는 것은 저를 겨눈 기술이라 뺀다 */
  const struck = (ev: BattleEvent[], b: Battle): string[] => prey(ev, pig(b)).filter((uid) => uid !== pig(b).uid);
  /** 모두 온전히 낫는다. 흉인 채로 여러 번 치면 쓰러지기 때문이다 */
  const healed = (b: Battle): void => living(b, 'ally').forEach((u) => (u.hp = u.maxHp));
  /** 흉이라서 저도 다친 값 */
  const toll = (u: Unit): number => u.maxHp * jinxed.by;

  // ───────── 점괘 ─────────

  it('턴마다 한 사람은 대길, 다른 한 사람은 흉이고 나머지는 소길이다', () => {
    for (const heroes of [PARTY, ['warrior', 'rogue', 'mage'], ['mage', 'taoist']] as ClassId[][]) {
      const b = open(heroes, 3);
      for (let i = 0; i < 30; i++) {
        const [g, j] = [drew(b, 'blessed'), drew(b, 'jinxed')];
        expect([g.length, j.length, g[0] === j[0]], `${heroes.length}명, ${i + 1}턴`).toEqual([1, 1, false]);
        healed(b);
        turn(b, swing(b));
      }
    }
  });

  it('같은 사람이 이어서 흉을 뽑지 않고, 모두에게 두루 온다', () => {
    const seen = new Set<string>();
    for (const seed of [1, 2, 3]) {
      const b = open(PARTY, seed);
      for (let i = 0, last = ''; i < 40; i++) {
        const now = bad(b);
        expect(now, `씨앗 ${seed}, ${i + 1}턴`).not.toBe(last);
        seen.add(`흉 ${now}`).add(`대길 ${good(b)}`);
        last = now;
        healed(b);
        turn(b, swing(b));
      }
    }
    expect(seen.size).toBe(PARTY.length * 2);
  });

  it('대길은 더 아프게, 흉은 덜 아프게 때린다', () => {
    for (const [s, rate] of [['blessed', blessed.deals], ['jinxed', jinxed.deals]] as const) {
      const b = dealt('warrior', s);
      const w = hero(b, 'warrior');
      const order = hit(pig(b));
      pig(b).stance = 'normal';
      const [on, seen] = [blow(b, w, pig(b), 'normal'), forecast(b, w, order)!];
      const left = w.status[s];
      delete w.status[s];
      const [off, base] = [blow(b, w, pig(b), 'normal'), forecast(b, w, order)!];
      w.status[s] = left;
      expect([near(on, off * rate, 0.01), near(seen, base * rate, 0.02)], s).toEqual([true, true]);
      expect(near(sum(damage(calmly(b, { warrior: order }), pig(b))), base * rate), s).toBe(true);
    }
  });

  it('소길인 사람은 여느 때와 같다', () => {
    const b = dealt('warrior', 'blessed');
    const c = PARTY.find((x) => !has(hero(b, x), 'blessed') && !has(hero(b, x), 'jinxed'))!;
    const want = forecast(b, hero(b, c), hit(pig(b)))!;
    const ev = calmly(b, { [c]: hit(pig(b)) });
    expect([near(sum(damage(ev, pig(b))), want), damage(ev, hero(b, c))]).toEqual([true, []]);
  });

  // ───────── 흉인 사람이 칠 때 ─────────

  it('흉인 사람이 치면 저도 정해진 몫을 한 번 다친다', () => {
    for (const cls of PARTY) {
      const b = dealt(cls, 'jinxed');
      const u = hero(b, cls);
      const was = u.hp;
      const hurts = damage(calmly(b, { [cls]: hit(pig(b)) }), u);
      expect(hurts, cls).toHaveLength(1);
      expect(Math.abs(hurts[0]! - toll(u)), cls).toBeLessThanOrEqual(1);
      expect(was - u.hp, cls).toBe(hurts[0]);
    }
  });

  it('대길인 사람과 소길인 사람은 쳐도 다치지 않는다', () => {
    const b = open();
    const j = bad(b);
    const ev = calmly(b, swing(b, { [j]: REST }));
    expect(PARTY.flatMap((c) => damage(ev, hero(b, c)))).toEqual([]);
  });

  it('이어 치기도, 분신이 따라 해도, 여럿을 때려도 명령마다 한 번이다', () => {
    const w = dealt('warrior', 'jinxed');
    hero(w, 'warrior').status.double = 5;
    const chain = calmly(w, { warrior: hit(pig(w)) });
    expect([damage(chain, pig(w)).length, damage(chain, hero(w, 'warrior')).length]).toEqual([STATUSES.double.hits, 1]);

    const r = dealt('rogue', 'jinxed');
    hero(r, 'rogue').status.echo = 3;
    const twice = calmly(r, { rogue: cast(hero(r, 'rogue'), 'backstab', pig(r)) });
    expect([damage(twice, pig(r)).length, damage(twice, hero(r, 'rogue')).length]).toEqual([2, 1]);

    const m = dealt('mage', 'jinxed', PARTY, ['lotpig', 'luckybag']);
    foe(m, 1).plan = { kind: 'idle' };
    const wide = calmly(m, { mage: cast(hero(m, 'mage'), 'thunder') });
    expect([damage(wide, pig(m)).length, damage(wide, foe(m, 1)).length]).toEqual([1, 1]);
    const own = damage(wide, hero(m, 'mage')).filter((n) => near(n, toll(hero(m, 'mage')), 0.01));
    expect(own).toHaveLength(1);
  });

  it('쉬거나 고치거나 물건을 쓰면 다치지 않는다', () => {
    const orders: ((b: Battle) => Order)[] = [() => REST, (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')), () => does({ kind: 'item', item: 'wine', target: 'mage' })];
    for (const order of orders) {
      const b = dealt('taoist', 'jinxed');
      expect(damage(calmly(b, { taoist: order(b) }), hero(b, 'taoist'))).toEqual([]);
    }
  });

  // ───────── 액땜 ─────────

  it('흉인 사람이 쉬면 다음 턴에 대길이고 주머니가 하나 찬다', () => {
    for (const cls of PARTY) {
      const b = dealt(cls, 'jinxed');
      const ev = calmly(b, swing(b, { [cls]: REST }));
      expect([good(b), bad(b) === cls, bags(b), all(ev, 'gauge').map((e) => [e.now, e.up])], cls).toEqual([cls, false, 1, [[1, true]]]);
      expect(pig(b).tell?.text, cls).not.toBe(d.says.aims);
    }
  });

  it('어느 자세로 쉬어도, 가장 늦게 쉬어도 액땜이다', () => {
    for (const stance of ['normal', 'assault', 'guard', 'first', 'counter'] as const) {
      const b = dealt('mage', 'jinxed');
      hero(b, 'mage').spd = 1;
      calmly(b, swing(b, { mage: does({ kind: 'rest' }, stance) }));
      expect([good(b), bags(b)], stance).toEqual(['mage', 1]);
    }
  });

  it('흉이 아닌 사람이 쉬는 것은 액땜이 아니다', () => {
    const b = open();
    const j = bad(b);
    calmly(b, { [j]: hit(pig(b)) });
    expect([bags(b), pig(b).tell?.target]).toEqual([0, j]);
  });

  it('쉬지 않으면 주머니가 차지 않고 돼지가 다음 턴에 그 사람을 노린다', () => {
    const orders: ((b: Battle) => Order)[] = [
      (b) => hit(pig(b)),
      (b) => hit(pig(b), 'counter'),
      (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')),
      (b) => cast(hero(b, 'taoist'), 'curse', pig(b)),
      () => does({ kind: 'item', item: 'meat', target: 'warrior' }),
    ];
    for (const [i, order] of orders.entries()) {
      const b = dealt('taoist', 'jinxed');
      calmly(b, swing(b, { taoist: order(b) }));
      expect([bags(b), pig(b).tell], `${i}`).toEqual([0, { text: d.says.aims, tone: 'warn', target: 'taoist' }]);
      // 도사는 뒷줄에 있어도 노린 대로 맞는다
      expect(struck(turn(b, { taoist: REST }), b), `${i}`).toEqual(['taoist']);
    }
  });

  it('노리는 것은 그다음 한 턴뿐이다', () => {
    const b = open();
    const j = bad(b);
    calmly(b, swing(b));
    expect(pig(b).tell?.target).toBe(j);
    // 이번에 흉인 사람은 쉰다
    calmly(b, swing(b, { [bad(b)]: REST }));
    expect([pig(b).tell?.target, pig(b).tell?.text]).toEqual([undefined, d.says.fresh]);
  });

  it('흉인 사람이 합격기에 나서면 쉬라고 했어도 쉰 것이 아니다', () => {
    const pairs: [ComboId, ClassId, ClassId][] = [['cross', 'warrior', 'rogue'], ['cross', 'rogue', 'warrior'], ['stormcall', 'mage', 'taoist'], ['stormcall', 'taoist', 'mage']];
    for (const [combo, who, mate] of pairs) {
      for (const j of [who, mate]) {
        const b = dealt(j, 'jinxed');
        b.momentum = 100;
        const ev = calmly(b, { [who]: does({ kind: 'combo', combo, mate, target: pig(b).uid }), [mate]: REST });
        expect([all(ev, 'combo').length, bags(b), pig(b).tell?.target, damage(ev, hero(b, j)).length], `${combo}, ${who}, 흉은 ${j}`).toEqual([1, 0, j, 1]);
      }
    }
  });

  it('기세가 모자라 합격기를 못 하면, 쉬라고 한 짝은 쉰 것이다', () => {
    const b = dealt('rogue', 'jinxed');
    b.momentum = 0;
    const ev = calmly(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: pig(b).uid }), rogue: REST });
    expect([all(ev, 'combo').length, bags(b), good(b)]).toEqual([0, 1, 'rogue']);
  });

  // ───────── 무너짐 ─────────

  it('주머니가 다 차기 바로 앞까지는 멀쩡하고, 차면 무너진다', () => {
    const b = filled(d.bags - 1);
    expect([bags(b), has(pig(b), 'broken'), pig(b).form]).toEqual([d.bags - 1, false, 0]);
    ward(b);
    expect([has(pig(b), 'broken'), pig(b).tell?.text, plan(pig(b))]).toEqual([true, d.down, 'idle']);
  });

  it('이어서 쉬지 않아도 주머니는 남는다', () => {
    const b = filled(d.bags - 1);
    calmly(b, swing(b));
    expect(bags(b)).toBe(d.bags - 1);
    ward(b);
    expect(has(pig(b), 'broken')).toBe(true);
  });

  it('무너진 턴에는 점괘가 없고 쉬어도 주머니가 차지 않는다', () => {
    const b = filled(d.bags);
    for (let i = 0; i < d.falls; i++) {
      expect([has(pig(b), 'broken'), drew(b, 'blessed'), drew(b, 'jinxed')], `${i + 1}턴`).toEqual([true, [], []]);
      const ev = turn(b);
      expect([struck(ev, b), all(ev, 'gauge').filter((e) => e.up).length], `${i + 1}턴`).toEqual([[], 0]);
    }
    expect([has(pig(b), 'broken'), bags(b), pig(b).form]).toEqual([false, 0, 0]);
  });

  it('마지막 대길은 무너진 턴이 아니라 일어나 처음 점치는 턴에 온다', () => {
    for (const seed of [1, 2, 3, 4, 5, 6]) {
      const b = filled(d.bags - 1, open(PARTY, seed));
      const last = bad(b);
      ward(b);
      for (let i = 0; i < d.falls; i++) {
        // 무너진 몫만 듣고 대길은 겹치지 않는다
        const w = hero(b, last);
        const on = blow(b, w, pig(b), 'normal');
        const left = pig(b).status.broken;
        delete pig(b).status.broken;
        expect(near(on, blow(b, w, pig(b), 'normal') * broken.takes, 0.01), `씨앗 ${seed}`).toBe(true);
        pig(b).status.broken = left;
        turn(b, swing(b));
      }
      expect([good(b), bad(b) === last, drew(b, 'jinxed').length], `씨앗 ${seed}`).toEqual([last, false, 1]);
    }
  });

  it('일어나면 주머니를 처음부터 채운다', () => {
    const b = filled(d.bags);
    for (let i = 0; i < d.falls; i++) turn(b);
    filled(d.bags - 1, b);
    expect([bags(b), has(pig(b), 'broken')]).toEqual([d.bags - 1, false]);
    ward(b);
    expect(has(pig(b), 'broken')).toBe(true);
  });

  it('천벌로 이미 무너져 있어도 배가 부르면 적힌 턴만큼 눕는다', () => {
    const b = filled(d.bags - 1, open(PARTY, 3));
    until(b, () => bad(b) !== 'taoist' || bags(b) === d.bags);
    if (bags(b) === d.bags) throw new Error('도사가 흉이 아닌 판이 아니다');
    ward(b, { taoist: cast(quick(hero(b, 'taoist')), 'judge', pig(b)) });
    for (let i = 0; i < d.falls; i++) {
      expect([pig(b).tell?.text, has(pig(b), 'broken')], `${i + 1}턴`).toEqual([d.down, true]);
      turn(b);
    }
    expect(pig(b).tell?.text).not.toBe(d.down);
  });

  // ───────── 사람이 쓰러질 때 ─────────

  it('혼자면 처음부터 소길뿐이고, 쉬어도 주머니가 차지 않는다', () => {
    const b = open(['warrior']);
    for (let i = 0; i < 4; i++) {
      expect([drew(b, 'blessed'), drew(b, 'jinxed')], `${i + 1}턴`).toEqual([[], []]);
      const ev = calmly(b, i % 2 ? { warrior: hit(pig(b)) } : {});
      expect([bags(b), damage(ev, hero(b, 'warrior'))], `${i + 1}턴`).toEqual([0, []]);
    }
  });

  it('싸우다 혼자 남아도 소길뿐이다', () => {
    const b = open(['warrior', 'mage']);
    const j = bad(b);
    const other = j === 'warrior' ? 'mage' : 'warrior';
    hero(b, other).hp = 0;
    calmly(b, { [j]: REST });
    expect([drew(b, 'blessed'), drew(b, 'jinxed')]).toEqual([[], []]);
  });

  it('대길을 받기로 한 사람이 쓰러지면 남은 사람 가운데 다시 뽑는다', () => {
    const b = open();
    const j = bad(b);
    // 부고는 모두 움직이고 턴이 끝날 때 온다
    Object.assign(hero(b, j), { hp: 1 }).status.doomed = 1;
    const ev = ward(b);
    expect(fell(ev, hero(b, j))).toBe(true);
    const [g, k] = [drew(b, 'blessed'), drew(b, 'jinxed')];
    expect([g.length, k.length, g[0] === k[0], g[0] === j, k[0] === j]).toEqual([1, 1, false, false, false]);
  });

  it('무너진 턴에 그 사람이 쓰러져도 일어나 다시 뽑는다', () => {
    const b = filled(d.bags - 1);
    const j = bad(b);
    ward(b);
    hero(b, j).hp = 0;
    for (let i = 0; i < d.falls; i++) turn(b);
    const [g, k] = [drew(b, 'blessed'), drew(b, 'jinxed')];
    expect([g.length, k.length, g[0] === k[0], g[0] === j]).toEqual([1, 1, false, false]);
  });

  it('노리던 사람이 쓰러지면 쓰러진 사람을 노리지 않는다', () => {
    const b = open();
    const j = bad(b);
    frail(hero(b, j)).status.doomed = 1;
    calmly(b, swing(b, { [j]: does({ kind: 'item', item: 'talisman', target: 'mage' }) }));
    expect(hero(b, j).hp).toBe(0);
    expect([pig(b).tell?.text, pig(b).tell?.target]).toEqual([d.says.fresh, undefined]);
  });

  // ───────── 저절로 싸울 때 ─────────

  it('자동으로 싸워도 점괘, 주머니, 무너짐이 설계의 차례대로 간다', () => {
    let slumps = 0;
    for (let seed = 1; seed <= 6; seed++) {
      const b = open(PARTY, seed);
      // 체력을 크게 늘린 판이라 체력을 거는 필살기가 왕을 몇 번에 눕힌다
      for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => !SKILLS[id].finisher);
      let [n, owed, down, last] = [0, '', 0, ''];
      for (let i = 1; i <= 40 && !b.over; i++) {
        const where = `씨앗 ${seed}, ${i}턴`;
        const [g, j] = [drew(b, 'blessed'), drew(b, 'jinxed')];
        expect([g.length, j.length, has(pig(b), 'broken') && pig(b).tell?.text === d.down], where).toEqual(down ? [0, 0, true] : [1, 1, false]);
        if (!down) {
          expect(j[0], where).not.toBe(last);
          if (owed) expect(g[0], where).toBe(owed);
          [last, owed] = [j[0]!, ''];
        }
        for (const c of PARTY) Object.assign(hero(b, c), { hp: hero(b, c).maxHp, mp: hero(b, c).maxMp });
        const orders = Object.fromEntries(Object.entries(autoAll(b)).map(([uid, o]) => [unitOf(b, uid).cls!, o])) as Record<ClassId, Order>;
        // 흉인 사람은 두 번에 한 번 꼴로 쉬게 해 두 길을 모두 지난다
        if (j[0] && (seed + i) % 2) orders[j[0]] = REST;
        const ev = turn(b, orders);
        const pulled = all(ev, 'combo').flatMap((e) => e.uids);
        if (down) {
          down -= 1;
          expect(bags(b), where).toBe(down ? d.bags : 0);
          continue;
        }
        const rested = orders[j[0]!].cmd.kind === 'rest' && !pulled.includes(hero(b, j[0]!).uid);
        if (rested) [n, owed] = [n + 1, j[0]!];
        expect(bags(b), where).toBe(n);
        expect(pig(b).tell?.target === j[0], where).toBe(!rested);
        if (n === d.bags) [n, down, slumps] = [0, d.falls, slumps + 1];
      }
    }
    expect(slumps).toBeGreaterThan(5);
  });
});
