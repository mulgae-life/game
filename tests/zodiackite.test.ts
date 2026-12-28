import { describe, expect, it } from 'vitest';
import { forecast, has, living } from '../src/core/battle';
import { heroUnit, makeHero, spiritFlag } from '../src/core/party';
import { closeBattle, openBattle, raiseFlag, type Run } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, ComboId, Elem, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { ARTS, CLASS_IDS } from '../src/data/classes';
import { SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { all, blow, cast, damage, does, foe, forms, freeze, hardy, hero, hit, marks, near, PARTY, plan, prey, quick, rule, stage, still, tough, turn, used, will, type Scene } from './kit';
import { place, squad } from './play';

describe('연 날리는 용', () => {
  const d = rule('kitedragon', 'kite');
  const [LOW, HIGH] = d.sweet;
  const STILL = '바람이 멎었다';
  const open = (heroes: ClassId[] = PARTY, more: Partial<Scene> = {}): Battle => hardy(tough(stage({ heroes, mobs: ['kitedragon'], boss: 'kitedragon', ...more })));
  /** 이번 턴의 줄과 바람을 정해 둔다 */
  const set = (b: Battle, gauge: number, by = 0): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { gauge, wind: d.winds.findIndex((w) => w.by === by), blown: b.round });
    return u;
  };
  /** 이 사람들이 이 자세로 쉰다 */
  const poses = (stance: StanceId, who: readonly ClassId[] = PARTY): Partial<Record<ClassId, Order>> => Object.fromEntries(who.map((c) => [c, does({ kind: 'rest' }, stance)]));
  const combo = (id: ComboId, mate: ClassId, to: Unit, stance: StanceId = 'normal'): Order => does({ kind: 'combo', combo: id, mate, target: to.uid }, stance);
  /** 머리 위에 뜬 바람. 멎었거나 바람을 알리는 턴이 아니면 없다 */
  const shown = (u: Unit): number | undefined => d.winds.find((w) => u.tell?.text.endsWith(w.name))?.by;
  /** 줄 때문에 곱해 맞는 배율 */
  const softness = (b: Battle): number => blow(b, living(b, 'ally')[0]!, foe(b), 'normal') / blow(b, living(b, 'ally')[0]!, { ...foe(b), mem: {} }, 'normal');
  const reeled = (ev: BattleEvent[]): string[] => all(ev, 'mobskill').filter((e) => e.skill === d.reeled).flatMap((e) => e.targets);
  /** 가운데를 이어서 지켜 무너뜨린다. 마지막 턴의 일을 돌려준다 */
  const topple = (b: Battle): BattleEvent[] => {
    let ev: BattleEvent[] = [];
    for (let i = 0; i < d.holds; i++) {
      set(b, LOW);
      ev = turn(b);
    }
    return ev;
  };

  it('맹공은 한 칸 당기고 수비는 한 칸 늦추고 나머지 자세는 그대로 둔다', () => {
    const moves: Record<StanceId, number> = { normal: 0, assault: 1, guard: -1, first: 0, counter: 0 };
    for (const stance of STANCE_IDS) {
      for (const n of [1, 2]) {
        const b = open();
        const u = set(b, d.start);
        turn(b, poses(stance, PARTY.slice(0, n)));
        expect(u.mem.gauge, `${stance} ${n}명`).toBe(d.start + n * moves[stance]);
      }
    }
  });

  it('바람만으로도 줄이 움직인다', () => {
    for (const { by } of d.winds) {
      const b = open();
      const u = set(b, d.start, by);
      turn(b);
      expect(u.mem.gauge).toBe(d.start + by);
    }
  });

  it('바람과 자세를 한 번에 더해, 따로 더하면 넘칠 줄이 끊기지도 감기지도 않는다', () => {
    const cases: [number, number, StanceId, number][] = [
      [d.top - 1, 2, 'guard', 4],
      [d.top - 2, -2, 'assault', 3],
      [2, -2, 'assault', 3],
      [1, 2, 'guard', 2],
      [d.start, -2, 'assault', 4],
      [d.start, 2, 'guard', 4],
    ];
    for (const [from, by, stance, n] of cases) {
      const b = open();
      const u = set(b, from, by);
      const ev = turn(b, poses(stance, PARTY.slice(0, n)));
      const to = from + by + (stance === 'guard' ? -n : n);
      expect([all(ev, 'gauge').map((e) => e.now), u.mem.gauge, reeled(ev), plan(u) === d.snap], `${from}칸 ${by} ${stance} ${n}명`).toEqual([to === from ? [] : [to], to, [], false]);
    }
  });

  it('무엇을 했는지는 보지 않고 자세만 본다', () => {
    const b = open();
    const u = foe(b);
    const [w, r, m, t] = PARTY.map((c) => hero(b, c)) as [Unit, Unit, Unit, Unit];
    const cases: [string, Partial<Record<ClassId, Order>>, number][] = [
      ['맹공으로 쉬기', { warrior: does({ kind: 'rest' }, 'assault') }, 1],
      ['맹공으로 물건 쓰기', { warrior: does({ kind: 'item', item: 'meat', target: w.uid }, 'assault') }, 1],
      ['맹공으로 고치기', { taoist: cast(t, 'heal', w, 1, 'assault') }, 1],
      ['수비로 치기', { rogue: hit(u, 'guard') }, -1],
      ['수비로 기술 쓰기', { mage: cast(m, 'fire', u, 1, 'guard') }, -1],
      ['반격으로 기다리기', { rogue: hit(u, 'counter') }, 0],
      ['반격으로 기술 쓰기', { rogue: cast(r, 'backstab', u, 1, 'counter') }, 0],
      ['선공으로 치기', { warrior: hit(u, 'first') }, 0],
      ['보통으로 치기', { warrior: hit(u), rogue: hit(u) }, 0],
    ];
    for (const [name, orders, by] of cases) {
      set(b, 2);
      turn(b, orders);
      expect(u.mem.gauge, name).toBe(2 + by);
    }
  });

  it('자세를 잡지 못하는 사람은 고른 자세가 무엇이든 줄을 움직이지 않는다', () => {
    for (const s of ['stun', 'charm', 'fear'] as const) {
      const b = open();
      hero(b, 'warrior').status[s] = 1;
      const u = set(b, d.start);
      turn(b, poses('assault', ['warrior', 'mage']));
      expect(u.mem.gauge, s).toBe(d.start + 1);
    }
  });

  it('합격기에 나선 두 사람은 저마다 제 자세로 센다', () => {
    for (const [mine, mates, by] of [['assault', 'assault', 2], ['assault', 'guard', 0], ['normal', 'guard', -1]] as const) {
      const b = open();
      b.momentum = 100;
      const u = set(b, 2);
      const ev = turn(b, { warrior: combo('cross', 'rogue', u, mine), ...poses(mates, ['rogue']) });
      expect([all(ev, 'combo').length, u.mem.gauge], `${mine}, ${mates}`).toEqual([1, 2 + by]);
    }
  });

  it('숨은 사람의 자세는 세고 쓰러진 사람의 자세는 세지 않는다', () => {
    const b = open();
    hero(b, 'rogue').status.hide = 3;
    const u = set(b, 2);
    turn(b, poses('assault', ['rogue']));
    expect(u.mem.gauge).toBe(3);
    hero(b, 'rogue').hp = 0;
    set(b, 2);
    turn(b, poses('assault', ['warrior']));
    expect(u.mem.gauge).toBe(3);
  });

  it('턴 도중에 쓰러진 사람의 자세는 세지 않고, 그 턴에 다시 일어난 사람은 보통 자세로 친다', () => {
    for (const saved of [false, true]) {
      const b = open();
      const u = quick(will(set(b, 2), 'cloudbite', 'rogue'));
      hero(b, 'rogue').hp = 1;
      hero(b, 'rogue').def = 0;
      u.atk = 500;
      const ev = turn(b, { ...poses('assault', ['rogue', 'warrior']), ...(saved && { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'rogue')) }) });
      expect([all(ev, 'down').map((e) => e.uid), all(ev, 'revive').map((e) => e.uid), u.mem.gauge]).toEqual([['rogue'], saved ? ['rogue'] : [], 3]);
    }
  });

  it('가운데의 두 끝에서는 다음 턴에 더 아프게 맞고, 바로 밖에서는 그대로 맞는다', () => {
    for (const [at, rate] of [[LOW - 1, 1], [LOW, d.soft], [HIGH, d.soft], [HIGH + 1, 1]] as const) {
      const b = open();
      const u = set(b, at);
      const want = blow(b, hero(b, 'warrior'), u, 'normal') * hero(b, 'warrior').atk / 1000;
      const now = damage(turn(b, { warrior: hit(u) }), u)[0]!;
      set(b, 2);
      const next = damage(turn(b, { warrior: hit(u) }), u)[0]!;
      const after = damage(turn(b, { warrior: hit(u) }), u)[0]!;
      expect([near(now, want, 0.08), near(next, want * rate, 0.08), near(after, want, 0.08)], `${at}칸`).toEqual([true, true, true]);
    }
  });

  it('더 아프게 맞는 턴에는 예상 피해도 그만큼 늘고 실제와 맞는다', () => {
    const b = open();
    const u = set(b, LOW);
    turn(b);
    const orders: [ClassId, Order][] = [['warrior', hit(u)], ['rogue', cast(hero(b, 'rogue'), 'backstab', u)], ['mage', cast(hero(b, 'mage'), 'fire', u)], ['taoist', cast(hero(b, 'taoist'), 'judge', u)]];
    // 천벌은 저보다 늦게 치는 사람의 피해를 늘린다
    hero(b, 'taoist').spd = 0;
    const want = orders.map(([c, o]) => forecast(b, hero(b, c), o)!);
    const calm = orders.map(([c, o]) => forecast({ ...b, units: b.units.map((x) => (x === u ? { ...u, mem: {} } : x)) }, hero(b, c), o)!);
    const ev = turn(b, Object.fromEntries(orders));
    const got = orders.map(([c]) => ev.flatMap((e, i) => (e.t === 'damage' && e.uid === u.uid && ev.slice(0, i).findLast((x) => x.t === 'act')?.uid === c ? [e.amount] : []))[0]!);
    expect(got.map((n, i) => near(n, want[i]!, 0.08))).toEqual([true, true, true, true]);
    expect(want.map((n, i) => near(n, calm[i]! * d.soft, 0.02))).toEqual([true, true, true, true]);
  });

  it('줄이 끝 칸에 꼭 닿으면 끊기고, 하나 모자라면 끊기지 않는다', () => {
    for (const [at, snaps] of [[d.top - 1, false], [d.top, true]] as const) {
      const b = open();
      const u = set(b, d.top - 2, at - d.top + 2);
      const ev = turn(b);
      expect([u.mem.gauge, plan(u) === d.snap, u.tell?.text === d.hint, reeled(ev)], `${at}칸`).toEqual([snaps ? d.start : at, snaps, snaps, []]);
    }
  });

  it('한참 넘게 당겨도 끊기고 줄은 처음 칸에서 다시 시작한다', () => {
    const b = open();
    const u = set(b, d.top - 1, 2);
    turn(b, poses('assault'));
    expect([u.mem.gauge, u.tell?.text]).toEqual([d.start, d.hint]);
  });

  it('끊긴 다음 턴에 모두를 덮치고, 그 턴에는 줄이 그대로다가 다시 바람이 분다', () => {
    const b = open();
    const u = set(b, d.top);
    expect(used(turn(b), u)).not.toContain(d.snap);
    const ev = turn(b, poses('assault'));
    expect([used(ev, u), prey(ev, u).sort(), all(ev, 'gauge'), u.mem.gauge]).toEqual([[d.snap], [...PARTY].sort(), [], d.start]);
    expect([plan(u) === d.snap, shown(u) === undefined]).toEqual([false, false]);
  });

  it('용이 굳어 덮치지 못하면 다음 턴에 덮치고 한 번만 덮친다', () => {
    const b = open();
    const u = set(b, d.top);
    turn(b);
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), used(ev, u), plan(u), u.tell?.text]).toEqual([[u.uid], [], d.snap, d.hint]);
    expect(used(turn(b), u)).toEqual([d.snap]);
    expect(plan(u)).not.toBe(d.snap);
  });

  it('줄이 없으면 감기고, 한 칸이라도 남으면 감기지 않는다', () => {
    for (const [by, at] of [[-1, 1], [-2, 0]] as const) {
      const b = open();
      const u = set(b, 2, by);
      const ev = turn(b);
      expect([reeled(ev).length, marks(ev, 'stun').length, u.mem.gauge], `${at}칸`).toEqual(at === 0 ? [1, 1, d.start] : [0, 0, 1]);
    }
  });

  it('감기면 맨 나중에 나선 사람이 다음 한 턴만 움직이지 못한다', () => {
    const order: ClassId[] = ['taoist', 'warrior', 'rogue', 'mage'];
    for (let i = 0; i < order.length; i++) {
      const line = [...order.slice(i), ...order.slice(0, i)];
      const b = open();
      line.forEach((c, k) => Object.assign(hero(b, c), { spd: 900 - 200 * k }));
      const last = line.at(-1)!;
      set(b, 1, -2);
      expect(reeled(turn(b)), last).toEqual([last]);
      expect(has(hero(b, last), 'stun')).toBe(true);
      set(b, 2);
      const acts = all(turn(b), 'act').map((e) => e.uid);
      expect(PARTY.filter((c) => !acts.includes(c)), last).toEqual([last]);
      expect(has(hero(b, last), 'stun')).toBe(false);
    }
  });

  it('빠르기가 아니라 실제로 나선 차례로 고른다', () => {
    const b = open();
    // 수비 자세가 늦추는 것보다는 덜 빠르게 둔다
    hero(b, 'rogue').spd = 500;
    set(b, 1, -2);
    expect(reeled(turn(b, poses('guard', ['rogue'])))).toEqual(['rogue']);
  });

  it('반격으로 기다린 사람과 굳은 사람은 나선 것이 아니라 감기지 않는다', () => {
    const b = open(['warrior', 'rogue', 'mage']);
    const u = set(b, 1, -2);
    hero(b, 'mage').status.stun = 1;
    expect(reeled(turn(b, { rogue: hit(u, 'counter') }))).toEqual(['warrior']);
  });

  it('합격기가 맨 나중이면 짝이 감긴다', () => {
    for (const [by, mate] of [['warrior', 'rogue'], ['rogue', 'warrior']] as const) {
      const b = open();
      b.momentum = 100;
      const u = set(b, 1, -2);
      const ev = turn(b, { [by]: combo('cross', mate, u), mage: hit(u, 'counter'), taoist: hit(u, 'counter') });
      expect([all(ev, 'combo').length, reeled(ev)]).toEqual([1, [mate]]);
    }
  });

  it('맨 나중에 나선 사람이 이미 쓰러졌으면 그 앞에 나선 사람이 감긴다', () => {
    const b = open(['warrior', 'mage']);
    const u = will(set(b, 1, -2), 'cloudbite', 'mage');
    Object.assign(hero(b, 'warrior'), { spd: 900 });
    Object.assign(hero(b, 'mage'), { spd: 500, hp: 1 });
    Object.assign(u, { spd: 0, atk: 500 });
    const ev = turn(b);
    expect([all(ev, 'down').map((e) => e.uid), reeled(ev), marks(ev, 'stun')]).toEqual([['mage'], ['warrior'], ['warrior']]);
  });

  it('금강불괴로 지킨 턴에는 감겨도 굳지 않고, 줄은 처음 칸으로 돌아간다', () => {
    const b = open();
    const u = set(b, 1, -2);
    // 용이 때리면 그것을 막은 것과 섞인다
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect([reeled(ev).length, all(ev, 'block').map((e) => e.uid), marks(ev, 'stun'), u.mem.gauge]).toEqual([1, reeled(ev), [], d.start]);
  });

  it('숨은 사람도 맨 나중에 나섰으면 감긴다', () => {
    const b = open();
    hero(b, 'rogue').status.hide = 3;
    set(b, 1, -2);
    expect(marks(turn(b, poses('guard', ['rogue'])), 'stun')).toEqual(['rogue']);
  });

  it('아무도 나서지 않은 턴에 감기면 줄만 처음 칸으로 돌아간다', () => {
    const b = open(['warrior', 'rogue']);
    const u = set(b, 1, -2);
    const ev = turn(b, { warrior: hit(u, 'counter'), rogue: hit(u, 'counter') });
    expect([reeled(ev), marks(ev, 'stun'), u.mem.gauge]).toEqual([[], [], d.start]);
  });

  it('가운데를 정해진 턴 동안 이어서 지키면 무너진다', () => {
    const b = open();
    const u = foe(b);
    for (let i = 1; i <= d.holds; i++) {
      // 두 칸을 오가도 이어진 것이다
      set(b, i % 2 === 0 ? LOW : HIGH);
      const ev = turn(b);
      expect([forms(ev, u), marks(ev, 'broken')], `${i}턴`).toEqual(i < d.holds ? [[], []] : [[1], [u.uid]]);
    }
  });

  it('도중에 한 번 벗어나면 처음부터 다시 센다', () => {
    // 끊기거나 감기는 것도 벗어난 것이다
    for (const out of [LOW - 1, HIGH + 1, d.top, 0]) {
      const b = open();
      const u = foe(b);
      const hold = (n: number): void => {
        for (let i = 0; i < n; i++) {
          set(b, LOW);
          turn(b);
        }
      };
      hold(d.holds - 1);
      set(b, out);
      turn(b);
      expect(softness(b), `${out}칸`).toBeCloseTo(1);
      if (out === d.top) turn(b);
      hold(d.holds - 1);
      expect(u.form, `${out}칸`).toBe(0);
      hold(1);
      expect(u.form, `${out}칸`).toBe(1);
    }
  });

  it('무너진 동안에는 아무것도 하지 않고 바람도 불지 않으며 자세를 바꿔도 줄이 그대로다', () => {
    const b = open();
    const u = foe(b);
    topple(b);
    const at = u.mem.gauge;
    for (let i = 0; i < d.falls; i++) {
      expect([u.form, u.tell?.text, plan(u), has(u, 'broken')], `${i + 1}번째 턴`).toEqual([1, d.down, 'idle', true]);
      const ev = turn(b, poses('assault'));
      expect([used(ev, u), prey(ev, u), reeled(ev)], `${i + 1}번째 턴`).toEqual([[], [], []]);
      if (i < d.falls - 1) expect(u.mem.gauge).toBe(at);
    }
    expect([u.form, u.mem.gauge, has(u, 'broken'), shown(u) !== undefined]).toEqual([0, d.start, false, true]);
  });

  it('무너진 동안에는 무너진 만큼만 더 아프게 맞고, 줄의 몫은 겹치지 않는다', () => {
    const b = open();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const calm = blow(b, w, { ...u, mem: {} }, 'normal');
    topple(b);
    for (let i = 0; i < d.falls; i++) {
      expect(blow(b, w, u, 'normal') / calm).toBeCloseTo(STATUSES.broken.takes);
      const want = forecast(b, w, hit(u))!;
      expect(near(damage(turn(b, { warrior: hit(u) }), u)[0]!, want, 0.08)).toBe(true);
    }
    expect(blow(b, w, u, 'normal') / calm).toBeCloseTo(1);
  });

  it('일어난 뒤에는 처음부터 다시 지켜야 무너진다', () => {
    const b = open();
    const u = foe(b);
    topple(b);
    for (let i = 0; i < d.falls; i++) turn(b);
    for (let i = 1; i <= d.holds; i++) {
      set(b, LOW);
      turn(b);
      expect(u.form, `${i}턴`).toBe(i < d.holds ? 0 : 1);
    }
  });

  it('자세를 고를 수 있는 사람들이 가운데로 갈 수 있는 바람은 모두 불고, 그렇지 않은 바람은 불지 않는다', () => {
    for (const heroes of [PARTY, ['warrior', 'mage'], ['warrior']] as ClassId[][]) {
      for (let at = 1; at < d.top; at++) {
        const b = open(heroes);
        const u = foe(b);
        const seen = new Set<number | undefined>();
        for (let i = 0; i < 50; i++) {
          set(b, at).mem.held = 0;
          turn(b);
          seen.add(shown(u));
        }
        const n = heroes.length;
        const fair = d.winds.map((w) => w.by).filter((by) => Array.from({ length: 2 * n + 1 }, (_, i) => at + by + i - n).some((x) => x >= LOW && x <= HIGH));
        expect([...seen].sort(), `${n}명, ${at}칸`).toEqual((fair.length > 0 ? fair : [undefined]).sort());
      }
    }
  });

  it('첫 턴의 바람은 한 칸까지만 불고 둘째 턴부터는 두 칸도 분다', () => {
    const [first, second] = [new Set<number>(), new Set<number>()];
    for (let seed = 1; seed <= 40; seed++) {
      const b = open(PARTY, { seed });
      first.add(Math.abs(shown(foe(b))!));
      set(b, d.start);
      turn(b);
      second.add(Math.abs(shown(foe(b))!));
    }
    expect([[...first].sort(), [...second].sort()]).toEqual([[0, 1], [0, 1, 2]]);
  });

  it('자세를 고를 사람이 없으면 바람이 멎고, 그 턴에는 줄과 이어 온 수와 더 아프게 맞는 것이 그대로다', () => {
    for (const s of ['stun', 'fear', 'charm'] as const) {
      const b = open(['warrior', 'mage']);
      const u = foe(b);
      for (let i = 1; i < d.holds; i++) {
        set(b, LOW);
        for (const x of living(b, 'ally')) x.status[s] = 2;
        turn(b);
        expect([u.tell?.text, u.mem.gauge, softness(b) > 1], s).toEqual([STILL, LOW, true]);
        const ev = turn(b, poses('assault', ['warrior', 'mage']));
        expect([all(ev, 'gauge'), u.mem.gauge, u.form], s).toEqual([[], LOW, 0]);
        expect(softness(b), s).toBeCloseTo(d.soft);
      }
      // 멎은 턴을 빼고 세므로 한 번만 더 지키면 무너진다
      set(b, LOW);
      turn(b);
      expect(u.form, s).toBe(1);
    }
  });

  it('용이 굳은 턴에는 줄이 그대로다', () => {
    // 왕은 걸린 턴에만 굳으므로, 바람이 이미 뜬 턴이다
    for (const [from, by, stance] of [[2, 1, 'normal'], [1, -2, 'guard'], [d.top - 1, 2, 'assault']] as const) {
      const b = open();
      const u = set(b, from, by);
      const ev = turn(b, { ...poses(stance), mage: cast(quick(hero(b, 'mage')), 'shock', u) });
      expect(marks(ev, 'stun')).toContain(u.uid);
      expect([u.mem.gauge, reeled(ev), plan(u) === d.snap], `${from}칸 ${by}`).toEqual([from, [], false]);
    }
  });

  it('용이 얼어도 줄은 그대로 움직인다', () => {
    const b = open();
    const u = set(b, d.start, 1);
    turn(b, { mage: cast(hero(b, 'mage'), 'frost', u) });
    expect([has(u, 'frost'), u.mem.gauge]).toEqual([true, d.start + 1]);
  });

  it('천벌로 이미 무너진 턴에 줄에 감겨도 정해진 턴만큼 무너져 있는다', () => {
    const b = open();
    const u = foe(b);
    for (let i = 1; i < d.holds; i++) {
      set(b, LOW);
      turn(b);
    }
    set(b, LOW);
    turn(b, { taoist: cast(hero(b, 'taoist'), 'judge', u) });
    let down = 0;
    for (; u.form === 1; down++) turn(b);
    expect([down, has(u, 'broken')]).toEqual([d.falls, false]);
  });

  it('턴이 끝나며 우리가 모두 쓰러지면 줄도 용도 그대로다', () => {
    for (const [from, by] of [[LOW, 0], [d.top, 0], [1, -2]] as const) {
      const b = open(['warrior']);
      const w = hero(b, 'warrior');
      const u = set(b, from, by);
      u.mem.held = d.holds - 1;
      w.status.doomed = 1;
      w.hp = 1;
      const ev = still(b);
      expect([b.over, all(ev, 'gauge'), reeled(ev), u.form, u.mem.gauge], `${from}칸`).toEqual(['lose', [], [], 0, from]);
    }
  });

  it('용이 쓰러진 턴에는 줄이 움직이지 않고 싸움이 끝난다', () => {
    const b = open();
    const u = set(b, d.top - 1, 2);
    u.hp = 1;
    const ev = turn(b, { warrior: hit(u, 'assault') });
    expect([b.over, all(ev, 'gauge')]).toEqual(['win', []]);
  });

  it('곁의 적이 있어도 우리 자세만 세고, 곁의 적은 감기지 않는다', () => {
    const b = open(PARTY, { mobs: ['kitedragon', 'stingkite', 'dragonlet'] });
    const u = set(b, 2, 1);
    foe(b, 1).stance = 'assault';
    foe(b, 2).stance = 'guard';
    turn(b);
    expect(u.mem.gauge).toBe(3);
    set(b, 1, -2);
    for (const f of [foe(b, 1), foe(b, 2)]) f.spd = -500;
    const ev = turn(b, poses('guard', ['mage']));
    expect([reeled(ev), marks(ev, 'stun')]).toEqual([['mage'], ['mage']]);
  });

  it('굴에서도 연습장에서도 다음 바퀴에서도 같은 규칙으로 싸운다', () => {
    const might = { hp: 2, atk: 2 };
    for (const more of [{ deep: { level: 60, might: { pack: might, boss: might } } }, { yard: { level: 38, tough: 1 } }, { loop: 2 }]) {
      const b = open(PARTY, { more });
      const u = foe(b);
      expect([u.mem.gauge, Math.abs(shown(u)!) < 2]).toEqual([d.start, true]);
      topple(b);
      let down = 0;
      for (; u.form === 1; down++) turn(b);
      expect([down, u.mem.gauge]).toEqual([d.falls, d.start]);
      set(b, d.top);
      turn(b);
      expect(used(turn(b), u)).toEqual([d.snap]);
    }
  });

  it('여러 턴을 되는대로 싸워도 예고한 바람과 자세로 셈한 대로 줄이 움직인다', () => {
    const met = new Set<string>();
    for (let seed = 1; seed <= 12; seed++) {
      const b = open(PARTY, { seed });
      const u = foe(b);
      let [at, kept, down, snapped, dice] = [d.start, 0, 0, false, seed];
      const roll = (n: number): number => (dice = (dice * 48271) % 2147483647) % n;
      for (let i = 1; i <= 40; i++) {
        const by = shown(u);
        expect([u.mem.gauge, u.form, u.tell?.text === d.hint, by === undefined], `씨앗 ${seed}, ${i}턴`).toEqual([at, down > 0 ? 1 : 0, snapped, snapped || down > 0]);
        expect(softness(b), `씨앗 ${seed}, ${i}턴`).toBeCloseTo(kept > 0 ? d.soft : 1);
        const able = PARTY.filter((c) => !has(hero(b, c), 'stun'));
        const need = LOW - at - (by ?? 0);
        // 절반은 가운데로 몰고 절반은 아무 자세나 잡는다
        const pose = (c: ClassId): StanceId => (seed % 2 === 0 ? STANCE_IDS[roll(5)]! : able.indexOf(c) < Math.abs(need) ? (need > 0 ? 'assault' : 'guard') : 'normal');
        const picked = Object.fromEntries(PARTY.map((c) => [c, pose(c)]));
        const pull = able.reduce((n, c) => n + (picked[c] === 'assault' ? 1 : picked[c] === 'guard' ? -1 : 0), 0);
        const ev = turn(b, Object.fromEntries(PARTY.map((c) => [c, does({ kind: 'rest' }, picked[c])])));
        const was = snapped;
        snapped = false;
        if (down > 0) {
          down -= 1;
          if (down === 0) at = d.start;
          continue;
        }
        expect(used(ev, u).includes(d.snap), `씨앗 ${seed}, ${i}턴`).toBe(was);
        if (was) continue;
        const to = at + by! + pull;
        const mid = to >= LOW && to <= HIGH;
        kept = mid ? kept + 1 : 0;
        if (kept === d.holds) [kept, down] = [0, d.falls];
        snapped = to >= d.top;
        expect(reeled(ev).length, `씨앗 ${seed}, ${i}턴`).toBe(to <= 0 ? 1 : 0);
        at = snapped || to <= 0 ? d.start : to;
        met.add(down > 0 ? 'down' : snapped ? 'snap' : to <= 0 ? 'reel' : mid ? 'sweet' : 'off');
      }
    }
    expect([...met].sort()).toEqual(['down', 'off', 'reel', 'snap', 'sweet']);
  });
});

describe('번갈아 부는 바람', () => {
  const { by } = ARTS.gustcall;
  const FLAG = spiritFlag('gustcall');
  /** 속성마다 하나씩. 운기는 속성 없이 때린다 */
  const SPELLS: SkillId[] = ['fire', 'frost', 'thunder', 'mana'];
  const elem = (id: SkillId): Elem | undefined => SKILLS[id].blow!.elem;
  type Step = (b: Battle, m: Unit, u: Unit) => BattleEvent[];
  const open = (flags: string[], heroes: ClassId[] = PARTY): Battle => hardy(tough(stage({ heroes, mobs: ['kitedragon'], boss: 'kitedragon', more: { flags } })));
  /** 용의 줄이 끼어들지 않게 하고, 마력과 기다림도 걸리지 않게 한다 */
  const calm = (b: Battle): void => {
    freeze(b);
    Object.assign(foe(b).mem, { gauge: 1, blown: 0, snapped: 0, held: 0 });
    Object.assign(hero(b, 'mage'), { mp: hero(b, 'mage').maxMp / 2, cooldown: {} });
  };
  const spell = (id: SkillId): Step => (b, m, u) => turn(b, { mage: cast(m, id, u) });
  const orders = (make: (b: Battle, m: Unit, u: Unit) => Partial<Record<ClassId, Order>>): Step => (b, m, u) => turn(b, make(b, m, u));
  /** 이 일들을 차례로 한 뒤, 마지막 턴에 용이 다친 만큼을 하나씩 */
  const play = (flags: string[], steps: readonly Step[], kind?: 'hit' | 'skill' | 'burn'): number[] => {
    const b = open(flags);
    let ev: BattleEvent[] = [];
    for (const step of steps) {
      calm(b);
      ev = step(b, hero(b, 'mage'), foe(b));
    }
    return damage(ev, foe(b), kind);
  };
  /** 기운이 있을 때와 없을 때, 마지막 턴의 피해가 몇 배인지. 운은 같은 씨앗이라 같다 */
  const gains = (steps: readonly Step[], kind: 'hit' | 'skill' | 'burn' = 'skill'): number[] => {
    const [on, off] = [play([FLAG], steps, kind), play([], steps, kind)];
    expect(on.length).toBe(off.length);
    return on.map((n, i) => Math.round((n / off[i]!) * 100) / 100);
  };
  const UP = [1 + by];
  const SAME = [1];

  it('바로 앞에 쓴 것과 속성이 다르면 더 아프고 같으면 그대로다', () => {
    for (const a of SPELLS) for (const z of [...SPELLS, 'hell', 'ember'] as SkillId[]) expect(gains([spell(a), spell(z)]), `${a} 다음 ${z}`).toEqual(elem(a) === elem(z) ? SAME : UP);
  });

  it('싸움의 첫 기술은 오르지 않는다', () => {
    for (const id of SPELLS) expect(gains([spell(id)]), id).toEqual(SAME);
  });

  it('맨 처음이 아니라 바로 앞의 것과 견준다', () => {
    expect(gains([spell('fire'), spell('frost'), spell('fire')])).toEqual(UP);
    expect(gains([spell('frost'), spell('fire'), spell('fire')])).toEqual(SAME);
  });

  it('때리지 않는 기술과 쉬기, 기본 공격, 물건, 굳은 턴은 사이에 끼어도 세지 않는다', () => {
    const between: [string, Step][] = [
      ['마비', spell('shock')],
      ['쉬기', orders(() => ({}))],
      ['기본 공격', orders((_b, _m, u) => ({ mage: hit(u) }))],
      ['물건', orders((_b, m) => ({ mage: does({ kind: 'item', item: 'meat', target: m.uid }) }))],
      ['굳은 턴', (b, m, u) => ((m.status.stun = 1), turn(b, { mage: cast(m, 'frost', u) }))],
      ['홀린 턴', (b, m, u) => ((m.status.charm = 1), turn(b, { mage: cast(m, 'frost', u) }))],
      ['막힌 기술', (b, m, u) => ((m.cooldown.frost = 3), turn(b, { mage: cast(m, 'frost', u) }))],
      ['모자란 마력', (b, m, u) => ((m.mp = 0), turn(b, { mage: cast(m, 'frost', u) }))],
    ];
    for (const [name, step] of between) {
      expect(gains([spell('fire'), step, spell('fire')]), name).toEqual(SAME);
      expect(gains([spell('fire'), step, spell('frost')]), name).toEqual(UP);
    }
  });

  it('때리지 않는 기술로 시작했으면 그다음이 첫 기술이다', () => {
    expect(gains([spell('shock'), spell('frost')])).toEqual(SAME);
  });

  it('기본 공격과, 막혀서 대신 나간 기본 공격은 오르지 않는다', () => {
    expect(gains([spell('fire'), orders((_b, _m, u) => ({ mage: hit(u) }))], 'hit')).toEqual(SAME);
    expect(gains([spell('fire'), (b, m, u) => ((m.cooldown.frost = 3), turn(b, { mage: cast(m, 'frost', u) }))], 'hit')).toEqual(SAME);
  });

  /** 기운이 곱하는 몫만 본다 */
  const blowRate = (b: Battle, m: Unit, u: Unit, e: Elem): number => {
    const id = SPELLS.find((x) => elem(x) === e)!;
    const order = cast(m, id, u);
    return Math.round((forecast(b, m, order)! / forecast(b, { ...m, arts: [] }, order)!) * 100) / 100;
  };

  it('다른 적을 겨눠도 앞에 쓴 것과 견준다', () => {
    const b = hardy(tough(stage({ heroes: ['mage'], mobs: ['stingkite', 'dragonlet'], more: { flags: [FLAG] } })));
    const m = hero(b, 'mage');
    still(b, { mage: cast(m, 'fire', foe(b)) });
    expect([foe(b), foe(b, 1)].map((u) => blowRate(b, m, u, 'ice'))).toEqual([1 + by, 1 + by]);
    expect([foe(b), foe(b, 1)].map((u) => blowRate(b, m, u, 'fire'))).toEqual([1, 1]);
  });

  it('모두를 때리는 기술은 맞은 적마다 오른다', () => {
    const wide = (flags: string[], first: SkillId): number[] => {
      const b = hardy(tough(stage({ heroes: ['mage'], mobs: ['stingkite', 'dragonlet', 'dragonlet'], more: { flags } })));
      const m = hero(b, 'mage');
      // 딸꾹질은 두 쪽에서 똑같이 하므로 견주는 데에 걸리지 않는다
      for (const id of [first, 'thunder'] as const) {
        Object.assign(m, { mp: m.maxMp, cooldown: {} });
        const ev = still(b, { mage: cast(m, id, foe(b)) });
        if (id === 'thunder') return [foe(b), foe(b, 1), foe(b, 2)].map((u) => damage(ev, u, 'skill')[0]!);
      }
      return [];
    };
    const [on, off] = [wide([FLAG], 'fire'), wide([], 'fire')];
    expect(on.map((n, i) => near(n, off[i]! * (1 + by), 0.01))).toEqual([true, true, true]);
  });

  it('별똥별은 부를 때 정하고, 떨어지기 전에 다른 기술을 써도 바뀌지 않는다', () => {
    const rest = orders(() => ({}));
    // 별은 다음 턴이 끝날 때 떨어지므로 마지막 턴의 끝 피해가 별이다
    const star = (steps: Step[]): number => gains(steps).at(-1)!;
    expect(star([spell('meteor'), rest])).toBe(1);
    expect(star([spell('fire'), spell('meteor'), rest])).toBe(1);
    expect(star([spell('frost'), spell('meteor'), rest])).toBe(1 + by);
    expect(star([spell('meteor'), spell('frost')])).toBe(1);
    expect(star([spell('fire'), spell('meteor'), spell('thunder')])).toBe(1);
    expect(star([spell('frost'), spell('meteor'), spell('fire')])).toBe(1 + by);
  });

  it('별똥별은 부른 때에 불을 쓴 것이고, 떨어질 때는 새로 쓴 것이 아니다', () => {
    expect(gains([spell('frost'), spell('meteor'), spell('fire')])[0]).toBe(1);
    expect(gains([spell('fire'), spell('meteor'), spell('frost')])[0]).toBe(1 + by);
    expect(gains([spell('meteor'), spell('frost'), spell('frost')])).toEqual(SAME);
    expect(gains([spell('meteor'), spell('frost'), spell('fire')])).toEqual(UP);
  });

  it('화상에는 붙지 않는다', () => {
    const steps = [spell('frost'), spell('ember')];
    expect([gains(steps), gains(steps, 'burn')]).toEqual([UP, SAME]);
  });

  it('연계로 터지는 독에는 붙지 않는다', () => {
    const poisoned: Step = (b, m, u) => {
      u.status.poison = 3;
      u.sting.poison = 1_000;
      return turn(b, { mage: cast(m, 'fire', u) });
    };
    expect([gains([spell('frost'), poisoned]), gains([spell('frost'), poisoned], 'hit')]).toEqual([UP, SAME]);
  });

  it('합격기는 오르지도 않고 앞에 쓴 것으로 세지도 않는다', () => {
    const combo = (id: ComboId, mate: ClassId): Step => (b, _m, u) => ((b.momentum = 100), turn(b, { mage: does({ kind: 'combo', combo: id, mate, target: u.uid }) }));
    expect(gains([spell('fire'), combo('stormcall', 'taoist')])).toEqual(SAME);
    expect(gains([spell('frost'), combo('flamesword', 'warrior')])).toEqual(SAME);
    expect(gains([spell('fire'), combo('stormcall', 'taoist'), spell('fire')])).toEqual(SAME);
    expect(gains([spell('frost'), combo('flamesword', 'warrior'), spell('fire')])).toEqual(UP);
  });

  it('분신이 따라 하는 한 번도 본래의 것과 똑같이 오른다', () => {
    const echoed = (id: SkillId): Step => (b, m, u) => ((m.status.echo = 3), turn(b, { mage: cast(m, id, u) }));
    expect(gains([spell('fire'), echoed('frost')])).toEqual([1 + by, 1 + by]);
    expect(gains([spell('fire'), echoed('fire')])).toEqual([1, 1]);
  });

  it('예상 피해에도 들어 있어 실제와 맞는다', () => {
    for (const [a, z] of [['frost', 'fire'], ['fire', 'fire'], ['fire', 'frost'], ['frost', 'thunder'], ['thunder', 'mana']] as [SkillId, SkillId][]) {
      const b = open([FLAG]);
      const [m, u] = [hero(b, 'mage'), foe(b)];
      calm(b);
      turn(b, { mage: cast(m, a, u) });
      calm(b);
      const order = cast(m, z, u);
      const want = forecast(b, m, order)!;
      expect(near(want, forecast(b, { ...m, arts: [] }, order)! * (elem(a) === elem(z) ? 1 : 1 + by), 0.01), `${a} 다음 ${z}`).toBe(true);
      expect(near(damage(turn(b, { mage: order }), u, 'skill')[0]!, want, 0.08), `${a} 다음 ${z}`).toBe(true);
    }
  });

  it('별똥별의 예상 피해도 떨어진 피해와 맞는다', () => {
    for (const a of ['fire', 'frost'] as const) {
      const b = open([FLAG]);
      const [m, u] = [hero(b, 'mage'), foe(b)];
      calm(b);
      turn(b, { mage: cast(m, a, u) });
      calm(b);
      const order = cast(m, 'meteor', u);
      const want = forecast(b, m, order)!;
      turn(b, { mage: order });
      calm(b);
      const got = damage(turn(b), u, 'skill')[0]!;
      expect(near(got, want, 0.08), `${a} 다음 별똥별: 예상 ${want}, 실제 ${got}`).toBe(true);
    }
  });

  it('칠 적이 없어 쓰지 못한 기술은 앞에 쓴 것으로 세지 않는다', () => {
    // 겨눈 적이 먼저 쓰러지고 잠든 판다만 남으면, 판다를 깨우지 않고 기술을 거둔다
    const b = hardy(tough(stage({ heroes: ['warrior', 'mage'], mobs: ['dragonlet', 'panda'], more: { flags: [FLAG] } })));
    const [w, m, prey] = [quick(hero(b, 'warrior')), hero(b, 'mage'), foe(b)];
    still(b, { mage: cast(m, 'fire', prey) });
    prey.hp = 1;
    const ev = still(b, { warrior: hit(prey), mage: cast(m, 'frost', prey) });
    expect([w.hp > 0, all(ev, 'skill'), m.cooldown.frost]).toEqual([true, [], undefined]);
    expect([blowRate(b, m, foe(b, 1), 'fire'), blowRate(b, m, foe(b, 1), 'ice')]).toEqual([1, 1 + by]);
  });

  it('주술사에게만 깃들고, 깃발이 없으면 없다', () => {
    for (const cls of CLASS_IDS) expect(heroUnit(makeHero(cls, cls, 30), [FLAG]).arts.includes('gustcall'), cls).toBe(cls === 'mage');
    expect(heroUnit(makeHero('mage', 'mage', 30), []).arts).not.toContain('gustcall');
  });

  it('다음 싸움에서는 첫 기술부터 다시 시작한다', () => {
    const second = (flags: string[]): number => {
      const run: Run = squad('mage', 36);
      for (const f of flags) raiseFlag(run, f);
      let got = 0;
      for (const id of ['fire', 'frost'] as const) {
        const g = place(run, ['dragonlet']);
        const b = hardy(tough(openBattle(run, g, false)));
        const [m, u] = [living(b, 'ally').find((x) => x.cls === 'mage')!, foe(b)];
        freeze(b);
        const order = cast(m, id, u);
        got = forecast(b, m, order)!;
        turn(b, { mage: order });
        b.over = 'win';
        closeBattle(run, b, g);
      }
      return got;
    };
    expect(second([FLAG])).toBe(second([]));
  });
});
