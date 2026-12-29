import { describe, expect, it } from 'vitest';
import { living, powerOf, speakerOf } from '../src/core/battle';
import type { Battle, ClassId, KingId, Order, StanceId, Unit } from '../src/core/types';
import { MOB_SKILLS, STANCES, STANCE_IDS } from '../src/data/skills';
import { PARTY, REST, all, cast, court, damage, does, foe, hardy, hero, hit, plan, prey, quick, rule, said, still, sum, turn } from './kit';

// 먼저 뛰는 쥐, 귀 닫은 소, 떡 찾는 호랑이, 떡 찧는 토끼의 규칙

type Orders = Partial<Record<ClassId, Order>>;
const meet = (king: KingId, heroes: ClassId[] = PARTY): Battle => {
  const b = hardy(court(king, heroes, { alone: true }));
  // 빠르기의 차이를 자세가 벌리는 폭보다 작게 두어, 앞뒤가 자세로 갈리게 한다
  heroes.forEach((c, i) => (hero(b, c).spd = 40 - i));
  return b;
};
const guard = does({ kind: 'rest' }, 'guard');
const everyone = (b: Battle, order: Order): Orders => Object.fromEntries(living(b, 'ally').map((u) => [u.cls!, order]));
const down = (u: Unit): boolean => u.mem.down !== undefined && u.mem.down > 0;
/** 마비를 걸어 한 턴을 굳힌다 */
const numb = (b: Battle): void => void (foe(b).status.stun = 1);

describe('먼저 뛰는 쥐', () => {
  const d = rule('dashrat', 'race');
  /** 이번 턴에 쥐보다 먼저 움직이게 하는 자세와 늦게 움직이게 하는 자세 */
  const ahead = (u: Unit): StanceId => (u.mem.sprint ? 'first' : 'normal');
  const behind = (u: Unit): StanceId => (u.mem.sprint ? 'normal' : 'guard');
  const rest = (s: StanceId): Order => does({ kind: 'rest' }, s);

  it('내달리는 턴의 빠르기는 선공과 보통 사이에, 숨을 고르는 턴은 보통과 수비 사이에 있다', () => {
    expect(d.dash).toBeGreaterThan(STANCES.normal.order);
    expect(d.dash).toBeLessThan(STANCES.first.order);
    expect(d.rest).toBeLessThan(STANCES.normal.order);
    expect(d.rest).toBeGreaterThan(STANCES.guard.order);
  });
  it('앞뒤를 운이 가르지 않는다', () => {
    const seen = new Set<number>();
    for (let seed = 1; seed <= 60; seed++) {
      const b = meet('dashrat', ['warrior']);
      b.rng.s = seed * 7919;
      // 쥐보다 간발의 차로 빠르다
      hero(b, 'warrior').spd = foe(b).spd + d.dash + 1;
      turn(b, { warrior: rest('normal') });
      seen.add(foe(b).mem.gauge!);
    }
    expect([...seen]).toEqual([d.starts - 1]);
  });
  it('첫 턴에는 내달리고, 같은 걸음은 두 번까지만 이어진다', () => {
    const b = meet('dashrat');
    const u = foe(b);
    expect(u.mem.sprint).toBe(1);
    const steps = Array.from({ length: 40 }, () => {
      const s = u.mem.sprint!;
      // 뻗지도 돌지도 않게 거리를 붙들어 둔다
      u.mem.gauge = d.starts;
      turn(b, everyone(b, rest('guard')));
      return s;
    });
    expect(steps.join('')).not.toMatch(/000|111/);
  });
  it('절반이 제치면 한 칸 따라잡고, 아무도 못 제치면 한 칸 벌어지고, 그 사이면 그대로다', () => {
    for (const [n, want] of [[0, 1], [1, 0], [2, -1], [4, -1]] as const) {
      const b = meet('dashrat');
      const u = foe(b);
      turn(b, Object.fromEntries(PARTY.map((c, i) => [c, rest(i < n ? ahead(u) : behind(u))])));
      expect(u.mem.gauge, `${n}명`).toBe(d.starts + want);
    }
  });
  it('이미 앞에 있는 사람은 먼저 움직여도 제친 것이 아니고, 한 번 뒤처지면 다시 제친다', () => {
    const b = meet('dashrat', ['warrior']);
    const u = foe(b);
    turn(b, { warrior: rest(ahead(u)) });
    expect([u.mem.gauge, hero(b, 'warrior').mem.fore]).toEqual([d.starts - 1, 1]);
    turn(b, { warrior: rest(ahead(u)) });
    expect(u.mem.gauge).toBe(d.starts);
    turn(b, { warrior: rest(behind(u)) });
    turn(b, { warrior: rest(ahead(u)) });
    expect(u.mem.gauge).toBe(d.starts - 1);
  });
  it('제치면서 친 공격은 더 아프다', () => {
    const blowOf = (fore: number): number => {
      const b = meet('dashrat', ['warrior']);
      hero(b, 'warrior').mem.fore = fore;
      const u = foe(b);
      return sum(damage(still(b, { warrior: hit(u, 'first') }), u));
    };
    const by = blowOf(0) / blowOf(1);
    expect(by).toBeGreaterThan(d.passes * 0.85);
    expect(by).toBeLessThan(d.passes * 1.15);
  });
  it('합격기로 함께 나선 두 사람도 저마다 제친 것이다', () => {
    const b = meet('dashrat');
    const u = foe(b);
    b.momentum = 100;
    // 넷 가운데 절반을 채우려면 짝까지 세어야 한다
    turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid } as Order['cmd'], 'first'), mage: rest('guard'), taoist: rest('guard') });
    expect(u.mem.gauge).toBe(d.starts - 1);
  });
  it('굳은 사람은 머릿수에 들지 않고, 홀린 사람은 먼저 움직여도 제친 것이 아니다', () => {
    const paced = (set: (b: Battle, u: Unit) => Orders): number => {
      const b = meet('dashrat');
      const u = foe(b);
      // 보통 자세로도 앞서는, 숨을 고르는 턴이다
      Object.assign(u.mem, { sprint: 0, strides: 1, pace: d.rest, paceAt: b.round });
      turn(b, set(b, u));
      return u.mem.gauge! - d.starts;
    };
    const lag = { rogue: rest('guard'), mage: rest('guard'), taoist: rest('guard') };
    expect(paced(() => ({ warrior: rest('normal'), ...lag }))).toBe(0);
    expect(paced((b) => {
      for (const c of ['mage', 'taoist'] as const) hero(b, c).status.stun = 1;
      return { warrior: rest('normal'), ...lag };
    })).toBe(-1);
    expect(paced((b) => {
      for (const c of ['warrior', 'mage'] as const) hero(b, c).status.charm = 1;
      return lag;
    })).toBe(1);
  });
  it('다 따라잡으면 두 턴 뻗고, 일어나면 처음 거리에서 다시 달린다', () => {
    const b = meet('dashrat');
    const u = foe(b);
    u.mem.gauge = 1;
    turn(b, everyone(b, rest(ahead(u))));
    expect(down(u)).toBe(true);
    let n = 0;
    while (down(u)) {
      turn(b);
      n += 1;
    }
    expect([n, u.mem.gauge, living(b, 'ally').every((x) => x.mem.fore === 0)]).toEqual([d.falls, d.starts, true]);
  });
  it('너무 벌어지면 한 바퀴 돌아 모두를 들이받고, 한 사람이라도 제치면 헛돈다', () => {
    for (const passes of [false, true]) {
      const b = meet('dashrat');
      const u = foe(b);
      u.mem.gauge = d.far - 1;
      turn(b, everyone(b, rest(behind(u))));
      expect(plan(u)).toBe(d.laps);
      const ev = turn(b, { ...everyone(b, rest('normal')), warrior: rest(passes ? 'first' : 'normal') });
      expect(prey(ev, u).length > 0, `${passes}`).toBe(!passes);
      expect(u.mem.gauge).toBe(d.starts);
    }
  });
  it('굳은 쥐는 제 차례가 지나면 앞선 것이다', () => {
    const b = meet('dashrat', ['warrior']);
    const u = foe(b);
    numb(b);
    turn(b, { warrior: rest('normal') });
    expect(u.mem.gauge).toBe(d.starts + 1);
  });
});

describe('귀 닫은 소', () => {
  const d = rule('deafox', 'deaf');
  const POSES: StanceId[] = ['normal', 'assault', 'guard', 'first', 'counter'];
  const asks = (u: Unit): StanceId => (Object.keys(d.asks) as StanceId[]).find((p) => u.tell!.text.includes(d.asks[p]!))!;
  const other = (p: StanceId): StanceId => POSES.find((x) => x !== p && x !== 'normal')!;
  const rest = (s: StanceId): Order => does({ kind: 'rest' }, s);

  it('물은 자세로 새로 바꾼 사람 가운데 맨 먼저 움직인 사람에게 귀를 세우고, 다음 턴에 그 사람을 들이받는다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const p = asks(u);
    turn(b, { ...everyone(b, rest('normal')), rogue: rest(p), mage: rest(p) });
    expect([plan(u), u.tell!.target, u.form]).toEqual([d.answers, 'rogue', 1]);
    expect(prey(turn(b), u)).toEqual(['rogue']);
  });
  it('받히고도 같은 자세로 서 있으면 한 마디, 자세를 바꿨으면 알아듣지 못한다', () => {
    for (const keep of [true, false]) {
      const b = meet('deafox');
      const u = foe(b);
      const p = asks(u);
      turn(b, { rogue: rest(p) });
      turn(b, { rogue: rest(keep ? p : 'normal') });
      expect(u.mem.gauge, `${keep}`).toBe(keep ? 1 : 0);
    }
  });
  it('이미 그 자세였던 사람은 말을 건 것이 아니다', () => {
    const b = meet('deafox', ['warrior', 'rogue']);
    const u = foe(b);
    const p = asks(u);
    turn(b, { warrior: rest(p) });
    // 같은 자세를 거듭 묻게 한다
    u.mem.ask = STANCE_IDS.indexOf(p);
    turn(b, { warrior: rest(p), rogue: rest('normal') });
    expect(u.mem.heard).toBe(0);
    // 듣던 말이 없는 턴에도 그렇다
    Object.assign(u.mem, { ask: STANCE_IDS.indexOf(p), askAt: b.round, heard: 0 });
    turn(b, { warrior: rest(p), rogue: rest('normal') });
    expect(u.mem.heard).toBe(0);
  });
  it('홀린 사람의 말은 듣지 않는다', () => {
    const b = meet('deafox', ['warrior', 'rogue']);
    const u = foe(b);
    hero(b, 'warrior').status.charm = 1;
    turn(b, { warrior: rest(asks(u)), rogue: rest('normal') });
    expect(u.mem.heard).toBe(0);
  });
  it('아무도 말을 걸지 않으면 다음 턴에 모두를 쓸어 친다', () => {
    const b = meet('deafox');
    const u = foe(b);
    turn(b, everyone(b, rest(other(asks(u)))));
    expect(plan(u)).toBe(d.sweeps);
    expect(prey(turn(b), u)).toHaveLength(4);
  });
  it('바로 앞에 물은 자세는 다시 묻지 않고, 물은 자세로 새로 바꿀 수 있는 사람이 언제나 있다', () => {
    const b = meet('deafox', ['warrior', 'rogue']);
    const u = foe(b);
    let last = '';
    for (let i = 0; i < 40; i++) {
      const p = asks(u);
      expect(p).not.toBe(last);
      last = p;
      turn(b, everyone(b, rest(POSES[i % 5]!)));
    }
  });
  it('두 마디를 알아들으면 두 턴 주저앉고, 처음부터 다시 듣는다', () => {
    const b = meet('deafox');
    const u = foe(b);
    expect(d.words).toBe(2);
    /** 주저앉기 바로 앞까지 알아들은 말 */
    let had = 0;
    for (let i = 0; i < 40 && !down(u); i++) {
      had = u.mem.gauge!;
      const p = asks(u);
      const heard = u.tell!.target as ClassId | undefined;
      const speaker = PARTY.find((c) => c !== heard)!;
      const orders: Orders = everyone(b, rest(p === 'guard' ? 'normal' : 'guard'));
      for (const c of PARTY) orders[c] = rest(hero(b, c).stance === p ? p : 'normal');
      if (heard) orders[heard] = rest(hero(b, heard).stance);
      orders[speaker] = rest(p);
      turn(b, orders);
    }
    expect([down(u), had]).toEqual([true, d.words - 1]);
    let n = 0;
    while (down(u)) {
      turn(b);
      n += 1;
    }
    expect([n, u.mem.gauge]).toEqual([d.falls, 0]);
  });
  it('하던 말을 잇는 사람은 새 말을 걸지 못하고, 혼자면 들이받히는 턴에는 묻지 않는다', () => {
    const b = meet('deafox', ['warrior']);
    const u = foe(b);
    const p = asks(u);
    turn(b, { warrior: rest(p) });
    expect([plan(u), asks(u)]).toEqual([d.answers, undefined]);
    turn(b, { warrior: rest(p) });
    expect([u.mem.gauge, plan(u) === d.sweeps]).toEqual([1, false]);
  });
  it('굳은 턴에는 듣던 말이 그대로 다음 턴으로 넘어간다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const p = asks(u);
    turn(b, { rogue: rest(p) });
    numb(b);
    expect(prey(turn(b, { rogue: rest(p) }), u)).toEqual([]);
    expect([u.mem.gauge, speakerOf(b, u)?.cls]).toEqual([0, 'rogue']);
    while (u.status.stun !== undefined) turn(b, { rogue: rest(p) });
    turn(b, { rogue: rest(p) });
    expect(u.mem.gauge).toBe(1);
  });
  it('굳은 턴에는 묻지 않으므로 말을 건 사람도, 쓸어 칠 일도 없다', () => {
    const b = meet('deafox');
    const u = foe(b);
    u.status.stun = 2;
    turn(b);
    turn(b, everyone(b, rest('guard')));
    expect([speakerOf(b, u), plan(u) === d.sweeps]).toEqual([undefined, false]);
  });
});

describe('떡 찾는 호랑이', () => {
  const d = rule('tolltiger', 'toll');
  const paw = (u: Unit): ClassId => u.tell!.target as ClassId;
  /** 짚인 사람은 막고, 나머지 가운데 n명은 쉬고 남은 사람은 친다 */
  const give = (b: Battle, n: number): Orders => {
    const u = foe(b);
    const rest = PARTY.filter((c) => c !== paw(u) && hero(b, c)?.hp > 0);
    return { [paw(u)]: guard, ...Object.fromEntries(rest.map((c, i) => [c, i < n ? REST : hit(u)])) };
  };

  it('떡은 하나, 둘, 셋으로 늘고 셋에서 멈춘다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    const calls: number[] = [];
    for (let i = 0; i < 5; i++) {
      calls.push(u.mem.calls!);
      turn(b, give(b, u.mem.calls!));
    }
    expect([calls, u.mem.gauge]).toEqual([[1, 2, 3, 3, 3], d.most]);
  });
  it('모자라면 짚은 사람을 덮치고, 받아먹은 수만큼의 턴 동안 주저앉는다', () => {
    for (const fed of [1, 2, 3]) {
      const b = meet('tolltiger');
      const u = foe(b);
      for (let i = 0; i < fed; i++) turn(b, give(b, u.mem.calls!));
      const to = paw(u);
      const ev = turn(b, give(b, 0));
      expect(all(ev, 'mobskill').filter((e) => e.skill === d.pounce).flatMap((e) => e.targets)).toEqual([to]);
      let n = 0;
      while (down(u)) {
        turn(b);
        n += 1;
      }
      expect([n, u.mem.gauge], `${fed}`).toEqual([fed, 0]);
    }
  });
  it('많이 먹인 뒤에 덮칠수록 아프다', () => {
    const { power } = MOB_SKILLS[d.pounce];
    const u = foe(meet('tolltiger'));
    expect([0, 1, 2, 3].map((fed) => powerOf({ ...u, mem: { ...u.mem, gauge: fed } }, d.pounce))).toEqual([0, 1, 2, 3].map((fed) => power + d.swells * fed));
    // 셋을 먹은 뒤의 것은 하나도 못 먹었을 때보다 눈에 띄게 아프다
    const hurt = (fed: number): number => {
      const b = meet('tolltiger', ['warrior', 'taoist']);
      Object.assign(foe(b).mem, { gauge: fed, calls: 1 });
      return sum(damage(turn(b, everyone(b, hit(foe(b)))), hero(b, paw(foe(meet('tolltiger', ['warrior', 'taoist']))))));
    };
    expect(hurt(3)).toBeGreaterThan(hurt(0) * 1.2);
  });
  it('하나도 못 먹었으면 덮치기만 하고 주저앉지 않는다', () => {
    const b = meet('tolltiger');
    const ev = turn(b, give(b, 0));
    expect([said(ev).includes('어흥'), down(foe(b)), said(ev).includes('무릎이 풀렸다')]).toEqual([true, false, false]);
  });
  it('짚인 사람이 쉰 것은 떡이 아니다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    turn(b, { ...everyone(b, hit(u)), [paw(u)]: REST });
    expect(u.mem.gauge).toBe(0);
  });
  it('쉬거나 물건을 쓴 것만 떡이다. 고치거나, 늦게 떨어질 별을 부르거나, 되받아치려고 기다린 것은 아니다', () => {
    /** 전사가 짚였을 때 나머지 하나가 이 일을 하면 떡이 되는지 */
    const counts = (c: ClassId, order: (b: Battle) => Order): number => {
      const b = meet('tolltiger', ['warrior', c]);
      const u = foe(b);
      u.mem.pawed = b.units.filter((x) => x.side === 'ally').indexOf(hero(b, 'warrior')) + 1;
      turn(b, { warrior: guard, [c]: order(b) });
      return u.mem.gauge!;
    };
    expect([counts('mage', () => REST), counts('mage', () => does({ kind: 'item', item: 'wine', target: 'mage' }))]).toEqual([1, 1]);
    expect(counts('taoist', (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')))).toBe(0);
    expect(counts('mage', (b) => cast(hero(b, 'mage'), 'meteor'))).toBe(0);
    expect(counts('rogue', (b) => hit(foe(b), 'counter'))).toBe(0);
  });
  it('혼자 남으면 하나만 부르고 짚인 사람의 떡도 받는다', () => {
    const b = meet('tolltiger', ['warrior']);
    const u = foe(b);
    for (let i = 0; i < 3; i++) {
      expect(u.mem.calls).toBe(1);
      turn(b);
    }
    expect(u.mem.gauge).toBe(3);
  });
  it('맨 나중에 움직여, 수비로 늦게 쉰 사람의 떡도 받는다', () => {
    const b = meet('tolltiger');
    turn(b, everyone(b, guard));
    expect(foe(b).mem.gauge).toBe(1);
  });
  it('굳은 턴에는 받지도 덮치지도 않고 먹은 수가 그대로다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    turn(b, give(b, 1));
    u.status.stun = 1;
    const ev = turn(b, everyone(b, hit(u)));
    expect([u.mem.gauge, all(ev, 'mobskill').some((e) => e.skill === d.pounce)]).toEqual([1, false]);
  });
  it('같은 사람을 잇달아 짚지 않는다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    let last = 0;
    for (let i = 0; i < 30; i++) {
      if (!down(u)) {
        expect(u.mem.pawed).not.toBe(last);
        last = u.mem.pawed!;
      }
      turn(b);
    }
  });
  it('쓰러진 사람을 짚지 않고, 부르는 수는 줄 수 있는 사람을 넘지 않는다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    hero(b, 'rogue').hp = 0;
    hero(b, 'taoist').hp = 0;
    turn(b);
    for (let i = 0; i < 6; i++) {
      expect([hero(b, paw(u)).hp > 0, u.mem.calls]).toEqual([true, 1]);
      turn(b, give(b, 1));
    }
  });
});

describe('떡 찧는 토끼', () => {
  const d = rule('moonhare', 'beat');
  /** 부른 박자. 쿵이면 참이다 */
  const beats = (u: Unit): boolean[] => u.tell!.text.split(' ').map((w) => w === d.names.hit);
  /** 빠른 사람부터 박자대로 치거나 쉰다. flip번째 사람만 거꾸로 한다 */
  const play = (b: Battle, flip = -1): Orders => {
    const line = living(b, 'ally').sort((a, c) => c.spd - a.spd);
    return Object.fromEntries(line.map((u, i) => [u.cls!, beats(foe(b))[i] !== (i === flip) ? hit(foe(b)) : REST]));
  };

  it('나설 사람 수만큼 부르고, 같은 박자를 거듭 부르지 않고, 떡은 절반을 넘지 않는다', () => {
    for (const heroes of [PARTY, PARTY.slice(0, 3), PARTY.slice(0, 2), PARTY.slice(0, 1)]) {
      const b = meet('moonhare', heroes);
      let last = '';
      for (let i = 0; i < 30; i++) {
        const text = foe(b).tell!.text;
        const list = beats(foe(b));
        expect(list).toHaveLength(heroes.length);
        expect(text).not.toBe(last);
        expect(list.filter((x) => !x).length).toBeLessThanOrEqual(Math.max(1, Math.floor(heroes.length / 2)));
        last = text;
        turn(b, everyone(b, guard));
        while (down(foe(b))) {
          turn(b);
          last = '';
        }
      }
    }
  });
  it('모두 맞으면 한 판이고, 세 판이면 두 턴 주저앉는다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    for (let i = 1; i <= d.rounds; i++) {
      turn(b, play(b));
      expect(u.mem.gauge).toBe(i);
    }
    expect(down(u)).toBe(true);
    let n = 0;
    while (down(u)) {
      turn(b);
      n += 1;
    }
    expect([n, u.mem.gauge]).toEqual([d.falls, 0]);
  });
  it('틀린 사람만 턴 끝에 찧이고, 맞춘 판은 줄지 않는다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    turn(b, play(b));
    const ev = turn(b, play(b, 2));
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.misses).flatMap((e) => e.targets)).toEqual([PARTY[2]]);
    expect(u.mem.gauge).toBe(1);
  });
  it('떡을 맞춘 바로 다음의 쿵은 더 아프다', () => {
    const b = meet('moonhare', ['warrior', 'rogue']);
    const u = foe(b);
    while (beats(u).join() !== 'false,true') turn(b, everyone(b, guard));
    const lifted = turn(b, { warrior: REST, rogue: hit(u) });
    expect(said(lifted)).toContain('힘이 실린다');
    while (beats(u).join() !== 'true,true') turn(b, everyone(b, guard));
    const plain = turn(b, { warrior: hit(u), rogue: hit(u) });
    const by = damage(lifted, u)[0]! / damage(plain, u)[1]!;
    expect(by).toBeGreaterThan(d.lifts * 0.85);
    expect(by).toBeLessThan(d.lifts * 1.15);
  });
  it('떡에 치거나 다음도 떡이면 힘이 실리지 않고, 되받아치려고 기다린 떡은 힘을 싣는다', () => {
    const lifted = (beatsNow: boolean[], set: (u: Unit) => Orders): string[] => {
      const b = meet('moonhare');
      const u = foe(b);
      // 어느 자세로든 전사가 맨 먼저 나선다
      quick(hero(b, 'warrior'));
      Object.assign(u.mem, { score: beatsNow.reduce((n, x, i) => n | (x ? 1 << i : 0), 0), beats: beatsNow.length, beatAt: b.round });
      return all(turn(b, set(u)), 'log').flatMap((e) => (e.text.includes('힘이 실린다') ? [e.text.split(',')[0]!] : []));
    };
    const b = meet('moonhare');
    expect(lifted([false, true, true, true], (u) => everyone(b, hit(u)))).toEqual([]);
    expect(lifted([false, false, true, true], (u) => ({ warrior: REST, rogue: REST, mage: hit(u), taoist: hit(u) }))).toEqual([hero(b, 'rogue').name]);
    expect(lifted([false, true, true, true], (u) => ({ ...everyone(b, hit(u)), warrior: hit(u, 'counter') }))).toEqual([hero(b, 'warrior').name]);
  });
  it('굳거나 홀린 사람의 박자는 부르지 않는다', () => {
    for (const s of ['stun', 'charm'] as const) {
      const b = meet('moonhare');
      hero(b, 'warrior').status[s] = 3;
      turn(b, everyone(b, guard));
      expect(beats(foe(b)), s).toHaveLength(3);
    }
  });
  it('토끼가 굳어 있으면 틀려도 찧이지 않는다', () => {
    const missed = (stun: number): string[] => {
      const b = meet('moonhare');
      const u = foe(b);
      if (stun) u.status.stun = stun;
      return all(turn(b, play(b, 0)), 'mobskill').filter((e) => e.skill === d.misses).flatMap((e) => e.targets);
    };
    expect([missed(0), missed(2)]).toEqual([[PARTY[0]], []]);
  });
  it('쓰러져 있다가 이번 턴에 일어난 사람은 틀린 것이 아니다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    turn(b, play(b));
    hero(b, 'rogue').hp = 0;
    // 도적이 앞 턴에 맡았던 둘째 박자가 이번에는 쿵이다
    Object.assign(u.mem, { score: 0b011, beats: 3, beatAt: b.round });
    const t = hero(b, 'taoist');
    const ev = turn(b, { warrior: hit(u), mage: hit(u), taoist: cast(t, 'revive', hero(b, 'rogue')) });
    expect(hero(b, 'rogue').hp).toBeGreaterThan(0);
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.misses)).toEqual([]);
  });
  it('자세로 차례가 바뀌면 박자를 맡는 사람도 바뀐다', () => {
    const b = meet('moonhare', ['warrior', 'rogue']);
    const u = foe(b);
    while (beats(u).join() !== 'false,true') turn(b, everyone(b, guard));
    // 느린 도적이 선공으로 먼저 나서 떡을 맡는다
    turn(b, { warrior: hit(u), rogue: does({ kind: 'rest' }, 'first') });
    expect(u.mem.gauge).toBeGreaterThan(0);
  });
  it('되받아치려고 기다리는 것은 떡으로 센다', () => {
    const b = meet('moonhare', ['warrior', 'rogue']);
    const u = foe(b);
    while (beats(u).join() !== 'true,false') turn(b, everyone(b, guard));
    const before = u.mem.gauge!;
    turn(b, { warrior: hit(u), rogue: hit(u, 'counter') });
    expect(u.mem.gauge).toBe(before + 1);
  });
  it('합격기는 두 사람이 잇달아 쿵을 맡는다', () => {
    const b = meet('moonhare', ['warrior', 'rogue']);
    const u = foe(b);
    while (beats(u).join() !== 'true,true') turn(b, everyone(b, guard));
    const before = u.mem.gauge!;
    b.momentum = 100;
    turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid } as Order['cmd']) });
    expect(u.mem.gauge).toBe(before + 1);
  });
  it('굳은 턴에는 박자를 부르지 않아 아무도 찧이지 않는다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    u.status.stun = 2;
    turn(b);
    const ev = turn(b, everyone(b, guard));
    expect(all(ev, 'mobskill').filter((e) => e.uid === u.uid)).toEqual([]);
  });
  it('찧는 힘은 자세로 덜 수 있다', () => {
    const hurt = (order: Order): number => {
      const b = meet('moonhare', ['warrior']);
      const u = foe(b);
      Object.assign(u, { atk: 1_000, plan: { kind: 'idle' } });
      Object.assign(u.mem, { score: 1, beats: 1, beatAt: b.round });
      return sum(damage(turn(b, { warrior: order }), hero(b, 'warrior')));
    };
    expect(hurt(guard)).toBeGreaterThan(0);
    expect(hurt(guard)).toBeLessThan(hurt(REST) * 0.8);
  });
  it('쓰러졌다 일어난 사람에게 남은 박자가 다음 사람의 힘을 가로채지 않는다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    turn(b, everyone(b, hit(u)));
    const [r, m, t] = [hero(b, 'rogue'), hero(b, 'mage'), hero(b, 'taoist')];
    Object.assign(r, { hp: 0, status: {} });
    r.mem.beat = 2;
    Object.assign(t, { spd: 400 });
    Object.assign(m, { spd: 200 });
    // 도사가 일으키는 것이 떡이고, 다음에 나선 주술사가 쿵이다
    Object.assign(u.mem, { score: 0b110, beats: 3, beatAt: b.round });
    turn(b, { taoist: cast(t, 'revive', r), mage: hit(u), warrior: hit(u) });
    expect([m.mem.lift, r.mem.lift]).toEqual([b.round - 1, undefined]);
  });
});
