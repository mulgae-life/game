import { describe, expect, it } from 'vitest';
import { stung } from '../src/core/ai/kings';
import { look } from '../src/core/ai/view';
import { blockedBy, counterPower, forecast, has, living, mpCost, partAt, plainDamage, resolveRound, sheetOf, startBattle, stepOf, unitOf } from '../src/core/battle';
import { makeRng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, ComboId, Law, NoteId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { CLASS_IDS } from '../src/data/classes';
import { MOB_SKILLS, SKILL_IDS, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { advice, boon } from '../src/ui/advice';
import { all, at, blow, cast, court, damage, does, EMPTY, fell, foe, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, plan, prey, quick, REST, rule, said, stage, still, sum, tough, turn, until, used, will } from './kit';
import { outfit, squad } from './play';

// 하늘문 둘레 일곱 왕의 규칙. 기대값은 자료의 수로 셈한다

describe('한 박자 늦는 왕', () => {
  const d = rule('xtusk', 'lag');
  const [RUSH, ROLL, WALL, STALL] = [d.acts[0]!, d.acts[1]!, d.acts[2]!, d.acts[3]!];
  const open = (heroes: ClassId[] = ['warrior', 'mage'], seed = 7): Battle => hardy(tough(stage({ heroes, mobs: ['xtusk'], boss: 'xtusk', seed })));
  const charges = (who: Unit): string => `${who.name}${RUSH.says}`;
  /** 이번 턴에 한 일을 예고의 말로 옮긴다. 가만히 있었으면 null */
  const deed = (b: Battle, u: Unit, form: number, ev: BattleEvent[]): string | null => {
    const act = d.acts.find((x) => (x.skill ? used(ev, u).includes(x.skill) : x.form === form));
    if (!act) return null;
    return act.aims ? charges(unitOf(b, prey(ev, u)[0]!)) : act.says;
  };
  /** 여러 턴을 보내며, 턴마다 머리 위에 뜬 말과 실제로 한 일을 적는다 */
  const watch = (b: Battle, turns: number): { shown: (string | undefined)[]; done: (string | null)[] } => {
    const u = foe(b);
    const [shown, done]: [(string | undefined)[], (string | null)[]] = [[], []];
    for (let i = 0; i < turns; i++) {
      shown.push(u.tell?.text);
      const { form } = u;
      done.push(deed(b, u, form, turn(b)));
    }
    return { shown, done };
  };
  /** 이 말이 뜬 턴을 넘겨, 그 일을 하는 턴까지 보낸다 */
  const comes = (b: Battle, text: string): Unit => {
    // 정한 사람을 겨눈 돌진은 드물게 나온다
    const u = until(b, (x) => x.tell?.text === text, foe(b), 300);
    turn(b);
    return u;
  };
  /** 전사에게 오는 돌진을 이만큼 수비로 받아 낸다. 마지막 턴의 일을 돌려준다 */
  const jam = (b: Battle, times: number, others: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    let ev: BattleEvent[] = [];
    for (let i = 0; i < times; i++) {
      comes(b, charges(hero(b, 'warrior')));
      ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard'), ...others });
    }
    return ev;
  };
  /** 하는 일에 따른 배율을 뺀, 보통 자세의 기본 공격 */
  const plain = (b: Battle, who: Unit): number => (blow(b, who, { ...foe(b), mem: {}, status: {} }, 'normal') * who.atk) / 1000;
  const low = (u: Unit): Unit => Object.assign(u, { hp: Math.floor(u.maxHp * d.late) - 1 });

  it('첫 턴에는 가만히 있고, 그 뒤로는 앞 턴에 뜬 대로 움직인다', () => {
    const seen = new Set<string | null>();
    for (const seed of [7, 8, 9]) {
      const { shown, done } = watch(open(['warrior', 'mage'], seed), 24);
      expect(done, `씨앗 ${seed}`).toEqual([null, ...shown.slice(0, -1)]);
      for (const x of done) seen.add(x);
    }
    // 네 가지와 두 사람에게 가는 돌진이 모두 나왔는지
    expect(seen.size).toBe(d.acts.length + 2);
  });

  it('가만히 있는 첫 턴에는 까닭을 적는다', () => {
    const b = open();
    expect([plan(foe(b)), said(turn(b)).includes(d.hint), said(turn(b)).includes(d.hint)]).toEqual(['idle', true, false]);
  });

  it('체력이 절반 아래면 두 턴 뒤의 일을 띄우고, 바뀌는 턴의 다음에는 하던 일을 한 번 되풀이한다', () => {
    for (const seed of [7, 8, 9]) {
      const b = open(['warrior', 'mage'], seed);
      const before = watch(b, 4);
      low(foe(b));
      // 다친 턴의 예고는 이미 떠 있던 것이라 아직 다음 턴의 일이다
      const { shown, done } = watch(b, 16);
      expect(before.done, `씨앗 ${seed}`).toEqual([null, ...before.shown.slice(0, -1)]);
      expect(done, `씨앗 ${seed}`).toEqual([before.shown.at(-1), shown[0], shown[0], ...shown.slice(1, -2)]);
    }
  });

  it('체력이 꼭 절반이면 아직 다음 턴의 일을 띄운다', () => {
    const b = open();
    foe(b).hp = foe(b).maxHp * d.late;
    const { shown, done } = watch(b, 12);
    expect(done).toEqual([null, ...shown.slice(0, -1)]);
  });

  it('다시 절반 위가 되면 다음 턴의 일을 띄우고, 마지막으로 두 턴 앞서 뜬 것은 새로 뜬 것에 밀려난다', () => {
    const b = open();
    low(foe(b));
    const slow = watch(b, 6);
    foe(b).hp = foe(b).maxHp;
    const { shown, done } = watch(b, 10);
    expect(done).toEqual([...slow.shown.slice(-2), ...shown.slice(1, -1)]);
  });

  it('벽에 끼거나 멈칫한 배율은 그 턴 내내 듣고 다음 턴에는 남지 않는다', () => {
    const seen = new Set<number>();
    for (const seed of [7, 8, 9]) {
      const b = open(['warrior', 'mage'], seed);
      const [w, m, u] = [quick(hero(b, 'warrior')), hero(b, 'mage'), foe(b)];
      m.spd = 1;
      let last: string | undefined;
      for (let i = 0; i < 20; i++) {
        const takes = d.acts.find((x) => x.says === last)?.takes ?? 1;
        const want = [w, m].map((x) => plain(b, x) * takes);
        last = u.tell?.text;
        const got = damage(turn(b, { warrior: hit(u), mage: hit(u) }), u);
        expect(got.map((n, k) => near(n, want[k]!, 0.09)), `씨앗 ${seed}, ${i + 1}턴`).toEqual([true, true]);
        seen.add(takes);
      }
    }
    expect([...seen].sort()).toEqual([WALL.takes, 1, STALL.takes]);
  });

  it('느려지며 벽에 끼는 일을 되풀이하면 배율도 이어진다', () => {
    const b = open(['warrior']);
    const u = until(b, (x) => x.tell?.text === WALL.says);
    low(u);
    turn(b);
    const want = plain(b, hero(b, 'warrior')) * WALL.takes!;
    for (let i = 0; i < 2; i++) expect([u.form, near(damage(turn(b, { warrior: hit(u) }), u)[0]!, want, 0.09)], `${i + 1}번째`).toEqual([WALL.form, true]);
  });

  it('벽에 끼거나 멈칫한 턴에는 아무것도 하지 않는다', () => {
    for (const act of [WALL, STALL]) {
      const b = open();
      const u = comes(b, act.says);
      const ev = turn(b);
      expect([used(ev, u), prey(ev, u)], act.says).toEqual([[], []]);
    }
  });

  it('돌진은 이름이 뜬 한 사람만, 구르기는 모두를 때린다', () => {
    const b = open(PARTY);
    const u = comes(b, charges(hero(b, 'taoist')));
    expect(prey(turn(b), u)).toEqual(['taoist']);
    comes(b, ROLL.says);
    expect(prey(turn(b), u)).toEqual(PARTY);
  });

  it('돌진을 수비 자세나 무적으로 받아 낼 때만 오류가 쌓인다', () => {
    const met = (stance: StanceId, vajra = false): [errors: number, hurt: number] => {
      const b = open(['warrior']);
      const [w, u] = [hero(b, 'warrior'), comes(b, charges(hero(b, 'warrior')))];
      if (vajra) w.status.vajra = 1;
      const ev = turn(b, { warrior: does({ kind: 'rest' }, stance) });
      expect(all(ev, 'gauge').map((e) => [e.now, e.up])).toEqual(u.mem.gauge ? [[1, true]] : []);
      return [u.mem.gauge!, damage(ev, w).length];
    };
    for (const stance of STANCE_IDS) expect(met(stance), stance).toEqual([stance === 'guard' ? 1 : 0, 1]);
    expect(met('normal', true)).toEqual([1, 0]);
  });

  it('구르기는 막아 내도 오류가 쌓이지 않는다', () => {
    const b = open(['warrior']);
    const u = comes(b, ROLL.says);
    hero(b, 'warrior').status.vajra = 1;
    const ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    expect([used(ev, u), all(ev, 'gauge'), u.mem.gauge]).toEqual([[ROLL.skill], [], 0]);
  });

  it('오류가 다 쌓이면 그 자리에서 무너지고, 늦게 움직인 사람은 그 턴부터 더 아프게 때린다', () => {
    const b = open();
    const u = foe(b);
    expect([marks(jam(b, d.errors - 1), 'broken'), u.mem.gauge]).toEqual([[], d.errors - 1]);
    const m = Object.assign(hero(b, 'mage'), { spd: 1 });
    const want = plain(b, m) * STATUSES.broken.takes;
    const ev = jam(b, 1, { mage: hit(u) });
    expect([marks(ev, 'broken'), forms(ev, u), all(ev, 'gauge').map((e) => [e.now, e.up])]).toEqual([[u.uid], [d.hangs.form], [[d.errors, true]]]);
    expect(near(damage(ev, u)[0]!, want, 0.09)).toBe(true);
  });

  it('무너지면 정해진 턴만큼 아무것도 하지 않고, 일어나면 눈금이 0이다', () => {
    const b = open(['warrior']);
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    jam(b, d.errors);
    for (let i = 1; i <= d.hangs.turns; i++) {
      expect([has(u, 'broken'), u.form, u.tell?.text], `${i}번째 턴`).toEqual([true, d.hangs.form, d.down]);
      const want = plain(b, w) * STATUSES.broken.takes;
      const ev = turn(b, { warrior: hit(u) });
      // 모습은 멈칫한 것과 같아도 그 배율까지 겹치지는 않는다
      expect([used(ev, u), near(damage(ev, u)[0]!, want, 0.09)], `${i}번째 턴`).toEqual([[], true]);
      expect(all(ev, 'gauge').map((e) => [e.now, e.up]), `${i}번째 턴`).toEqual(i === d.hangs.turns ? [[0, false]] : []);
    }
    expect([has(u, 'broken'), u.form, u.mem.gauge]).toEqual([false, 0, 0]);
  });

  it('천벌로 이미 무너져 있어도 멎는 턴은 같다', () => {
    const b = open(['warrior']);
    const u = foe(b);
    jam(b, d.errors - 1);
    comes(b, charges(hero(b, 'warrior')));
    u.status.broken = 2;
    turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    const down = Array.from({ length: d.hangs.turns + 1 }, () => {
      const now = [has(u, 'broken'), u.tell?.text === d.down];
      turn(b);
      return now;
    });
    expect(down).toEqual([...Array.from({ length: d.hangs.turns }, () => [true, true]), [false, false]]);
  });

  it('일어난 뒤에는 전에 뜬 것이 없어 처음처럼 가만히 있다가, 새로 뜬 대로 움직인다', () => {
    const b = open(['warrior']);
    jam(b, d.errors);
    for (let i = 0; i < d.hangs.turns; i++) turn(b);
    const { shown, done } = watch(b, 6);
    expect(done).toEqual([null, ...shown.slice(0, -1)]);
  });

  it('절반 아래에서 일어나면 두 턴을 가만히 있는다', () => {
    const b = open(['warrior']);
    jam(b, d.errors);
    low(foe(b));
    for (let i = 0; i < d.hangs.turns; i++) turn(b);
    const { shown, done } = watch(b, 7);
    expect(done).toEqual([null, null, ...shown.slice(0, -2)]);
  });

  it('돌진하려던 사람이 쓰러졌거나 숨었으면 다른 사람에게 간다', () => {
    for (const away of ['쓰러짐', '숨음']) {
      const b = open(['warrior', 'rogue']);
      const x = hero(b, 'rogue');
      const u = comes(b, charges(x));
      if (away === '쓰러짐') x.hp = 0;
      else x.status.hide = 2;
      expect(prey(turn(b), u), away).toEqual(['warrior']);
    }
  });

  it('돌진하는 턴에 먼저 숨어도 다른 사람에게 가고, 그 사람이 받아 내면 오류가 쌓인다', () => {
    const b = open(['warrior', 'rogue']);
    const x = hero(b, 'rogue');
    const u = comes(b, charges(x));
    const ev = turn(b, { rogue: cast(x, 'hide', u), warrior: does({ kind: 'rest' }, 'guard') });
    expect([prey(ev, u), u.mem.gauge]).toEqual([['warrior'], 1]);
  });

  it('호령한 사람이 있으면 돌진이 그 사람에게 쏠린다', () => {
    const b = open(['warrior', 'mage']);
    const u = comes(b, charges(hero(b, 'mage')));
    expect([prey(turn(b, { warrior: cast(hero(b, 'warrior'), 'roar', undefined, 1, 'guard') }), u), u.mem.gauge]).toEqual([['warrior'], 1]);
  });

  it('모두 숨어 있으면 돌진은 허탕이고 오류도 쌓이지 않는다', () => {
    const b = open(['rogue']);
    const x = hero(b, 'rogue');
    const u = comes(b, charges(x));
    x.status.hide = 2;
    const ev = turn(b, { rogue: does({ kind: 'rest' }, 'guard') });
    expect([used(ev, u), damage(ev, x), u.mem.gauge]).toEqual([[], [], 0]);
  });

  it('겨눌 사람이 없을 때 이름이 빠진 돌진을 띄우지 않는다', () => {
    const b = open(['rogue']);
    hero(b, 'rogue').status.hide = 99;
    turn(b);
    expect(watch(b, 20).shown).not.toContain(RUSH.says);
  });

  it('마비되면 그 턴의 일만 거르고, 그 턴에 뜬 것은 다음 턴에 그대로 한다', () => {
    const b = open();
    const [w, m] = [hero(b, 'warrior'), quick(hero(b, 'mage'))];
    jam(b, 1);
    const u = comes(b, charges(w));
    const text = u.tell!.text;
    const ev = turn(b, { mage: cast(m, 'shock', u), warrior: does({ kind: 'rest' }, 'guard') });
    expect([marks(ev, 'stun'), used(ev, u), all(ev, 'gauge'), u.mem.gauge]).toEqual([[u.uid], [], [], 1]);
    const { form } = u;
    expect(deed(b, u, form, turn(b))).toBe(text);
  });

  it('벽에 낀 채 마비되어도 덜 다치는 것은 그대로다', () => {
    const b = open();
    const [w, m] = [hero(b, 'warrior'), quick(hero(b, 'mage'))];
    const u = comes(b, WALL.says);
    const want = plain(b, w) * WALL.takes!;
    expect(near(damage(turn(b, { mage: cast(m, 'shock', u), warrior: hit(u) }), u)[0]!, want, 0.09)).toBe(true);
  });

  it('먹물로 돌진을 지우면 다치지 않고, 수비 자세였을 때만 오류가 쌓인다', () => {
    for (const stance of ['normal', 'guard'] as const) {
      const b = open(['warrior']);
      const w = hero(b, 'warrior');
      const u = comes(b, charges(w));
      w.charm = 'inkstone';
      const ev = turn(b, { warrior: does({ kind: 'rest' }, stance) });
      expect([used(ev, u), damage(ev, w), u.mem.gauge], stance).toEqual([[RUSH.skill], [], stance === 'guard' ? 1 : 0]);
      comes(b, charges(w));
      expect(damage(turn(b), w), '두 번째 돌진').toHaveLength(1);
    }
  });

  it('돌진하다 되돌려 받은 피해로 쓰러지면 오류를 세지 않고 끝난다', () => {
    const b = open(['warrior']);
    const w = hero(b, 'warrior');
    w.charm = 'tusk';
    const u = comes(b, charges(w));
    Object.assign(frail(u), { atk: 1_000 });
    const ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    expect([fell(ev, u), all(ev, 'gauge'), b.over]).toEqual([true, [], 'win']);
  });

  it('명령판은 이번 턴에 돌진이나 구르기가 온다고 말하지 않는다', () => {
    const b = open();
    const u = foe(b);
    const came = new Set<string>();
    for (let i = 0; i < 16; i++) {
      const words = living(b, 'ally').map((x) => advice(b, x, false) ?? '').join('\n');
      for (const text of [RUSH.says, ROLL.says, MOB_SKILLS[RUSH.skill!].name]) expect(words, `${b.round}턴`).not.toContain(text);
      for (const id of used(turn(b), u)) came.add(id);
    }
    expect([...came].sort()).toEqual([RUSH.skill, ROLL.skill].sort());
  });
});

describe('차례표대로 움직이는 왕', () => {
  const d = rule('clocktiger', 'program');
  const worst = d.parts.find((x) => x.skill === d.worst)!;
  const open = (heroes: ClassId[] = ['warrior', 'mage'], seed = 7): Battle => hardy(tough(stage({ heroes, mobs: ['clocktiger'], boss: 'clocktiger', seed })));
  /** 차례표에 적힌 것. 빠진 칸은 null */
  const sheet = (u: Pick<Unit, 'mem'>): (string | null)[] => Array.from({ length: d.slots }, (_, i) => partAt(u, d, i)?.name ?? null);
  /** 이 칸의 턴까지 보낸다. 김에 눈이 흐려진 것은 씻는다 */
  const reach = (b: Battle, step: number): Unit => {
    for (let i = 0; i < step; i++) turn(b);
    for (const x of living(b, 'ally')) x.status = {};
    return foe(b);
  };
  /** 다음 칸을 빼는 문턱의 이만큼을 깎는 기본 공격 */
  const dent = (b: Battle, share: number, who: ClassId = 'warrior'): Order => {
    const [x, u] = [hero(b, who), foe(b)];
    u.stance = 'normal';
    x.atk = Math.round((u.maxHp * d.pops * share * 1000) / blow(b, x, u, 'normal'));
    return hit(u);
  };
  const drops = (ev: BattleEvent[]): number => all(ev, 'gauge').filter((e) => !e.up).length;

  it('네 칸에 같은 것이 없고, 가장 아픈 것은 첫 칸이 아닌 곳에 하나 들어간다', () => {
    const [spots, names] = [new Set<number>(), new Set<string | null>()];
    for (let seed = 1; seed <= 40; seed++) {
      const list = sheet(foe(open(['warrior'], seed)));
      expect([list.length, new Set(list).size, list.includes(null)], `씨앗 ${seed}`).toEqual([d.slots, d.slots, false]);
      spots.add(list.indexOf(worst.name));
      for (const x of list) names.add(x);
    }
    expect([...spots].sort()).toEqual([1, 2, 3]);
    expect(names.size).toBe(d.parts.length);
  });

  it('적힌 대로 움직이고, 넷을 마치면 정해진 턴만 멎었다가 새 차례표를 내건다', () => {
    for (const seed of [7, 8, 9]) {
      const b = open(['warrior', 'mage'], seed);
      const u = foe(b);
      const seen: string[] = [];
      for (let round = 0; round < 4; round++) {
        const list = sheet(u);
        seen.push(list.join());
        expect(new Set(list).size).toBe(d.slots);
        for (const [i, name] of list.entries()) {
          expect([stepOf(u, d), u.tell?.text, has(u, 'broken')], `씨앗 ${seed}, ${i + 1}칸`).toEqual([i, name, false]);
          const ev = turn(b);
          expect(used(ev, u), `씨앗 ${seed}, ${i + 1}칸`).toEqual([d.parts.find((x) => x.name === name)!.skill]);
          expect(marks(ev, 'broken')).toEqual(i === d.slots - 1 ? [u.uid] : []);
        }
        for (let i = 0; i < d.winds; i++) {
          expect([has(u, 'broken'), u.tell?.text]).toEqual([true, d.down]);
          expect(used(turn(b), u)).toEqual([]);
        }
      }
      expect(new Set(seen).size, `씨앗 ${seed}`).toBeGreaterThan(1);
    }
  });

  it('태엽을 감는 동안 더 아프게 맞고, 그때 크게 맞아도 새 차례표는 온전하다', () => {
    const b = open(['warrior']);
    const u = reach(b, d.slots);
    const order = dent(b, 2);
    const w = hero(b, 'warrior');
    const want = (blow(b, w, { ...u, status: {} }, 'normal') * w.atk) / 1000;
    const ev = turn(b, { warrior: order });
    expect(near(damage(ev, u)[0]!, want * STATUSES.broken.takes, 0.09)).toBe(true);
    expect([drops(ev), sheet(u).includes(null), stepOf(u, d)]).toEqual([0, false, 0]);
  });

  it('한 턴에 깎인 것이 문턱에 꼭 닿으면 다음 칸이 빠지고, 조금이라도 모자라면 버틴다', () => {
    for (const seed of [7, 8, 9]) {
      const b = open(['warrior'], seed);
      foe(b).stance = 'normal';
      const swing = (atk: number, maxHp: number): BattleEvent[] => {
        const c = structuredClone(b);
        hero(c, 'warrior').atk = atk;
        Object.assign(foe(c), { hp: maxHp, maxHp });
        return turn(c, { warrior: hit(foe(c)) });
      };
      // 같은 씨앗이면 피해도 같다. 문턱과 꼭 같은 피해가 나오는 공격력을 찾는다
      const atk = Array.from({ length: 200 }, (_, i) => 100 + i).find((n) => {
        const [dealt] = damage(swing(n, 1_000_000), foe(b));
        return Math.round(dealt! / d.pops) * d.pops === dealt;
      })!;
      const [dealt] = damage(swing(atk, 1_000_000), foe(b));
      const most = Math.round(dealt! / d.pops);
      expect([damage(swing(atk, most), foe(b)), drops(swing(atk, most)), drops(swing(atk, most + 1))], `씨앗 ${seed}`).toEqual([[dealt], 1, 0]);
    }
  });

  it('빠진 칸에서는 헛돌고, 그다음 칸은 적힌 대로 한다', () => {
    const b = open(['warrior']);
    const u = foe(b);
    const list = sheet(u);
    turn(b, { warrior: dent(b, 1.2) });
    expect([sheet(u), stepOf(u, d)]).toEqual([[list[0], null, list[2], list[3]], 1]);
    expect([u.tell?.text, plan(u)]).toEqual([d.empty, 'idle']);
    const ev = turn(b);
    expect([used(ev, u), prey(ev, u), u.tell?.text]).toEqual([[], [], list[2]]);
  });

  it('가장 아픈 칸이 오기 바로 앞에서 몰아치면 그것이 오지 않는다', () => {
    const b = open(['warrior']);
    const spot = sheet(foe(b)).indexOf(worst.name);
    const u = reach(b, spot - 1);
    const came = [...used(turn(b, { warrior: dent(b, 1.2) }), u)];
    while (!has(u, 'broken')) came.push(...used(turn(b), u));
    expect([came.length, came.includes(d.worst)]).toEqual([d.slots - spot, false]);
  });

  it('아무리 세게, 여럿이 때려도 한 턴에 한 칸만 빠진다', () => {
    const b = open(PARTY);
    const u = foe(b);
    const ev = turn(b, { warrior: dent(b, 1.2), rogue: dent(b, 1.2, 'rogue'), mage: dent(b, 1.2, 'mage'), taoist: dent(b, 1.2, 'taoist') });
    expect([damage(ev, u).length, drops(ev), sheet(u).filter((x) => x === null).length]).toEqual([4, 1, 1]);
  });

  it('여럿이 나눠 때려도 한 턴이면 모이고, 턴을 넘기면 모이지 않는다', () => {
    const b = open(['warrior', 'rogue']);
    const together = turn(b, { warrior: dent(b, 0.6), rogue: dent(b, 0.6, 'rogue') });
    expect(drops(together)).toBe(1);
    const c = open(['warrior', 'rogue']);
    const apart = [turn(c, { warrior: dent(c, 0.6) })];
    reach(c, 0);
    apart.push(turn(c, { rogue: dent(c, 0.6, 'rogue') }));
    expect([apart.map((ev) => damage(ev, foe(c)).length), apart.map(drops)]).toEqual([[1, 1], [0, 0]]);
  });

  it('왕이 움직인 뒤에 때린 것도 그 턴의 몫이라 다음 칸이 빠진다', () => {
    const b = open(['warrior']);
    const [w, u] = [hero(b, 'warrior'), quick(foe(b))];
    // 왕이 먼저 뿜은 김에 눈이 흐려져 빗나가지 않게 한다
    Object.assign(w, { spd: 1, status: { vajra: 1 } });
    const ev = turn(b, { warrior: dent(b, 1.2) });
    expect([used(ev, u).length, drops(ev)]).toEqual([1, 1]);
  });

  it('마지막 칸에서는 빠질 다음 칸이 없고, 새 차례표까지 넘어가지 않는다', () => {
    const b = open(['warrior']);
    const u = reach(b, d.slots - 1);
    const ev = turn(b, { warrior: dent(b, 3) });
    expect([damage(ev, u).length, all(ev, 'gauge'), marks(ev, 'broken')]).toEqual([1, [], [u.uid]]);
    for (let i = 0; i < d.winds; i++) turn(b);
    expect([sheet(u).includes(null), stepOf(u, d)]).toEqual([false, 0]);
  });

  it('턴 끝에 화상으로 깎인 것은 문턱에 들지 않는다', () => {
    const b = open(['warrior']);
    const u = foe(b);
    Object.assign(u, { status: { burn: 2 }, sting: { burn: u.maxHp * d.pops * 1.5 } });
    const ev = turn(b);
    expect([damage(ev, u, 'burn')[0]! >= u.maxHp * d.pops, drops(ev)]).toEqual([true, 0]);
  });

  it('턴 끝에 떨어지는 별똥별로 깎인 것도 문턱에 든다', () => {
    const b = open(['mage']);
    const [m, u] = [hero(b, 'mage'), foe(b)];
    m.atk = (u.maxHp * d.pops * 1.5) / SKILLS.meteor.blow!.spell!;
    turn(b, { mage: cast(m, 'meteor') });
    u.stance = 'normal';
    const ev = turn(b);
    expect([sum(damage(ev, u)) >= u.maxHp * d.pops, drops(ev)]).toEqual([true, 1]);
  });

  /** 이 칸에서 이 사람이 번개를 쓴다. first면 왕보다 먼저다 */
  const zap = (skill: SkillId, who: ClassId, first: boolean, step = 0, seed = 7): { b: Battle; u: Unit; ev: BattleEvent[] } => {
    const b = open(['warrior', who], seed);
    const u = reach(b, step);
    hero(b, who).spd = first ? 9_999 : 1;
    Object.assign(u, { stance: 'normal', spd: 500 });
    return { b, u, ev: turn(b, { [who]: cast(hero(b, who), skill, u) }) };
  };

  it('번개가 왕보다 먼저 닿으면 이번 칸을 건너뛰고, 늦으면 그대로 한다', () => {
    for (const [skill, who] of [['thunder', 'mage'], ['judge', 'taoist']] as const) {
      for (const seed of [7, 8, 9]) {
        const list = sheet(foe(open(['warrior', who], seed)));
        const [early, late] = [zap(skill, who, true, 0, seed), zap(skill, who, false, 0, seed)];
        expect([damage(early.ev, early.u).length, used(early.ev, early.u), used(late.ev, late.u).length], `${skill}, 씨앗 ${seed}`).toEqual([1, [], 1]);
        expect([early, late].map(({ ev }) => said(ev).includes('건너뛴다')), `${skill}, 씨앗 ${seed}`).toEqual([true, false]);
        // 건너뛰어도 칸이 빠지거나 밀리지 않고 다음 칸을 한다
        for (const { u } of [early, late]) expect([sheet(u), stepOf(u, d), u.tell?.text], `${skill}, 씨앗 ${seed}`).toEqual([list, 1, list[1]]);
      }
    }
  });

  it('번개가 아닌 기술로는 건너뛰지 않는다', () => {
    const { u, ev } = zap('fire', 'mage', true);
    expect([damage(ev, u).length, used(ev, u).length]).toEqual([1, 1]);
  });

  it('번개로 마지막 칸을 건너뛰어도 그 턴의 끝에 태엽이 풀린다', () => {
    const { u, ev } = zap('thunder', 'mage', true, d.slots - 1);
    expect([used(ev, u), marks(ev, 'broken'), u.tell?.text]).toEqual([[], [u.uid], d.down]);
  });

  it('두 사람이 부르는 번개도 이번 칸을 건너뛰게 한다', () => {
    const b = open(['mage', 'taoist', 'warrior']);
    const u = foe(b);
    b.momentum = 100;
    const ev = turn(b, { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }) });
    expect([all(ev, 'combo').length, damage(ev, u).length, used(ev, u), stepOf(u, d)]).toEqual([1, 1, [], 1]);
    // 불 합격기는 아니다
    const c = open(['mage', 'taoist', 'warrior']);
    c.momentum = 100;
    const burnt = turn(c, { mage: does({ kind: 'combo', combo: 'flamesword', mate: 'warrior' }) });
    expect([all(burnt, 'combo').length, used(burnt, foe(c)).length]).toEqual([1, 1]);
  });

  it('빠진 칸에 번개를 쳐도 그 칸만 지나가고 다음 칸은 남는다', () => {
    const b = open();
    const [m, u] = [quick(hero(b, 'mage')), foe(b)];
    turn(b, { warrior: dent(b, 1.2) });
    const list = sheet(u);
    const ev = turn(b, { mage: cast(m, 'thunder') });
    expect([damage(ev, u).length, said(ev).includes('건너뛴다'), sheet(u), u.tell?.text]).toEqual([1, false, list, list[2]]);
  });

  it('센 번개 한 번이면 이번 칸을 건너뛰고 다음 칸도 빠진다', () => {
    const b = open();
    const [m, u] = [quick(hero(b, 'mage')), foe(b)];
    m.atk = (u.maxHp * d.pops * 1.5) / SKILLS.thunder.blow!.spell!;
    u.stance = 'normal';
    const ev = turn(b, { mage: cast(m, 'thunder') });
    expect([used(ev, u), drops(ev), u.tell?.text]).toEqual([[], 1, d.empty]);
  });

  it('마비되면 그 칸의 일은 못 하지만 칸은 넘어가고, 크게 맞으면 다음 칸도 빠진다', () => {
    for (const share of [0, 1.2]) {
      const b = open();
      const [m, u] = [quick(hero(b, 'mage')), foe(b)];
      const list = sheet(u);
      const ev = turn(b, { mage: cast(m, 'shock', u), ...(share ? { warrior: dent(b, share) } : {}) });
      expect([marks(ev, 'stun'), used(ev, u), stepOf(u, d), u.tell?.text]).toEqual([[u.uid], [], 1, share ? d.empty : list[1]]);
    }
  });

  interface Told {
    up: boolean;
    step: number;
    list: (string | null)[];
  }
  /** 막대가 눈금 하나만 보고 읽어 내는 것 */
  const told = ({ now, up }: { now: number; up: boolean }): Told => {
    const u = { mem: { gauge: now } };
    return { up, step: stepOf(u, d), list: sheet(u) };
  };

  it('막대에 알리는 눈금이 언제나 지금의 차례표와 칸을 그대로 담는다', () => {
    for (const seed of [7, 8, 9]) {
      const b = open(['warrior'], seed);
      const u = foe(b);
      for (let i = 0; i < 12; i++) {
        const [list, step, down] = [sheet(u), stepOf(u, d), has(u, 'broken')];
        const pops = step % 2 === 0 && !down && step < d.slots - 1;
        reach(b, 0);
        const ev = turn(b, pops ? { warrior: dent(b, 1.2) } : {});
        const left = pops ? list.map((x, k) => (k === step + 1 ? null : x)) : list;
        const want: Told[] = pops ? [{ up: false, step, list: left }] : [];
        if (down) want.push({ up: true, step: 0, list: sheet(u) });
        else if (step < d.slots - 1) want.push({ up: true, step: step + 1, list: left });
        expect(all(ev, 'gauge').map(told), `씨앗 ${seed}, ${i + 1}턴`).toEqual(want);
        expect(all(ev, 'gauge').at(-1)?.now ?? u.mem.gauge).toBe(u.mem.gauge);
        expect(sheetOf(u, d).map((n) => d.parts[n - 1]?.name ?? null)).toEqual(sheet(u));
      }
    }
  });

  it('번개에 쓰러지면 칸을 따지지 않고 끝난다', () => {
    const b = open();
    const u = frail(foe(b));
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'thunder') });
    expect([fell(ev, u), all(ev, 'gauge'), b.over]).toEqual([true, [], 'win']);
  });
});

describe('술래가 된 왕', () => {
  const d = rule('tyrant', 'redlight');
  const HP = 10_000;
  /** 빠르기의 운(±10%)이 뒤집지 못하는 차례. quick보다는 모두 느리다 */
  const PACE = [5_000, 3_000, 2_000, 1_300];
  /** 적은 차례대로 움직이고, 왕은 맨 나중이다. 모두 같은 힘으로 때린다 */
  const lined = (heroes: ClassId[] = PARTY): { b: Battle; u: Unit } => {
    const b = hardy(court('tyrant', heroes, { alone: true }), HP);
    heroes.forEach((c, i) => Object.assign(hero(b, c), { spd: PACE[i]!, atk: 1_000 }));
    return { b, u: foe(b) };
  };
  /** 왕이 이만큼 세려는 턴까지 보낸다 */
  const counting = (n: number, heroes?: ClassId[]): { b: Battle; u: Unit } => {
    const { b, u } = lined(heroes);
    until(b, () => u.tell?.text === d.counts[n - 1]);
    return { b, u };
  };
  /** 들켜서 물린 사람을 차례대로 */
  const bitten = (ev: BattleEvent[]): string[] => all(ev, 'mobskill').filter((e) => e.skill === d.bite).flatMap((e) => e.targets);
  /** 모두 왕을 때린다 */
  const charge = (u: Unit, who: ClassId[] = PARTY): Partial<Record<ClassId, Order>> => Object.fromEntries(who.map((c) => [c, hit(u)]));
  /** 왕이 이 사람을 때리려 한다 */
  const after = (b: Battle, u: Unit, who: ClassId): void => {
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: who } });
    hero(b, who).status.taunt = 1;
  };
  /** 여러 턴 동안 왕이 알린 말 */
  const calls = (b: Battle, u: Unit, turns = 24): string[] => {
    const heard = new Set<string>();
    for (let i = 0; i < turns; i++) {
      still(b);
      heard.add(u.tell!.text);
    }
    return [...heard].sort();
  };

  it('턴마다 몇까지 셀지 알린다', () => {
    const { b, u } = lined();
    expect(calls(b, u)).toEqual([...d.counts].sort());
  });

  it('움직일 수 있는 사람 수보다 크게 세지 않는다', () => {
    const alone = lined(['warrior']);
    expect(calls(alone.b, alone.u)).toEqual([d.counts[0]]);
    const stiff = lined();
    for (const c of ['rogue', 'mage', 'taoist'] as const) hero(stiff.b, c).status.stun = 99;
    still(stiff.b);
    expect(calls(stiff.b, stiff.u)).toEqual([d.counts[0]]);
    const fewer = lined();
    for (const c of ['mage', 'taoist'] as const) hero(fewer.b, c).hp = 0;
    still(fewer.b);
    expect(calls(fewer.b, fewer.u)).toEqual(d.counts.slice(0, 2).sort());
  });

  it('홀려서 제 일을 못 하는 사람은 움직일 수 있는 사람으로 치지 않는다', () => {
    const { b, u } = lined(['warrior', 'mage']);
    hero(b, 'mage').status.charm = 99;
    still(b);
    expect(calls(b, u)).toEqual([d.counts[0]]);
  });

  it('모두 굳었어도 하나까지는 센다', () => {
    const { b, u } = lined(['warrior', 'mage']);
    for (const x of living(b, 'ally')) x.status.stun = 99;
    still(b);
    expect(calls(b, u, 6)).toEqual([d.counts[0]]);
  });

  it('정한 수째의 사람까지만 등을 때려 더 크게 다치게 한다', () => {
    for (const n of [1, 2, 3]) {
      const { b, u } = counting(n);
      const dealt = damage(still(b, charge(u)), u);
      expect(dealt.map((x, i) => near(x / 1_000, i < n ? d.open : 1, 0.08)), `${n}까지`).toEqual([true, true, true, true]);
    }
  });

  it('여러 번 이어 치는 사람이 정한 수째면 끝까지 등을 때린다', () => {
    const { b, u } = counting(1);
    const { hits, by } = STATUSES.double;
    const dealt = damage(still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) }), u);
    expect(dealt.map((x) => near(x / 1_000, by * d.open, 0.08))).toEqual(Array.from({ length: hits }, () => true));
  });

  it('정한 수째의 사람까지는 물리지 않고, 그 뒤에 움직인 사람은 저마다 그 자리에서 물린다', () => {
    for (const n of [1, 2, 3]) {
      const { b, u } = counting(n);
      const ev = still(b, charge(u));
      const story = ev.flatMap((e) => (e.t === 'melee' ? [e.uid] : e.t === 'mobskill' ? [`${e.skill} ${e.targets.join()}`] : []));
      expect(story, `${n}까지`).toEqual(PARTY.flatMap((c, i) => (i < n ? [c] : [c, `${d.bite} ${c}`])));
      expect(PARTY.map((c) => damage(ev, hero(b, c)).length), `${n}까지`).toEqual(PARTY.map((_, i) => (i < n ? 0 : 1)));
    }
  });

  it('세는 동안은 등을 보이다가 정한 수째가 움직이면 돌아보고, 다음 턴에 다시 등을 돌린다', () => {
    const { b, u } = counting(2);
    expect(u.form).toBe(0);
    const ev = still(b, charge(u));
    expect([forms(ev, u), u.form]).toEqual([[1, 0], 0]);
    // 둘째 사람이 때린 뒤, 셋째 사람이 때리기 전이다
    const looks = at(ev, { t: 'form', form: 1 });
    expect(looks).toBeGreaterThan(at(ev, { t: 'melee', uid: 'rogue' }));
    expect(looks).toBeLessThan(at(ev, { t: 'melee', uid: 'mage' }));
    // 다 세지 못했으면 돌아보지 않는다
    const c = counting(2);
    expect(forms(still(c.b, charge(c.u, ['warrior'])), c.u)).toEqual([]);
  });

  it('쉬는 사람과 반격 자세로 기다리는 사람은 세지 않는다', () => {
    const { b, u } = counting(1);
    const ev = still(b, { warrior: REST, rogue: hit(u, 'counter'), mage: hit(u), taoist: hit(u) });
    expect(bitten(ev)).toEqual(['taoist']);
    expect(near(damage(ev, u)[0]! / 1_000, d.open, 0.08)).toBe(true);
  });

  it('돌아본 뒤에 쉬거나 반격 자세로 기다리는 사람은 물리지 않는다', () => {
    const { b, u } = counting(1);
    expect(bitten(still(b, { warrior: hit(u), rogue: REST, mage: hit(u, 'counter'), taoist: REST }))).toEqual([]);
  });

  it('반격 자세로 기술을 쓰는 것은 기다리는 것이 아니라 세고, 늦으면 물린다', () => {
    const { b, u } = counting(1);
    expect(bitten(still(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u, 1, 'counter') }))).toEqual(['mage']);
  });

  it('되받아치는 것은 움직인 것으로 세지 않고, 등을 보이는 동안이면 더 크게 다친다', () => {
    /** 왕이 전사를 때리고 전사가 되받아친다. 도적은 그냥 때린다 */
    const answer = (spd: number): { ev: BattleEvent[]; u: Unit; back: number } => {
      const { b, u } = counting(1);
      u.spd = spd;
      after(b, u, 'warrior');
      return { ev: turn(b, { warrior: hit(u, 'counter'), rogue: hit(u) }), u, back: counterPower(hero(b, 'warrior')) * STANCES.counter.deal };
    };
    const first = answer(50_000);
    expect(all(first.ev, 'melee').map((e) => e.uid)).toEqual([first.u.uid, 'warrior', 'rogue']);
    expect(damage(first.ev, first.u).map((x, i) => near(x, (i === 0 ? first.back : 1_000) * d.open, 0.08))).toEqual([true, true]);
    expect(bitten(first.ev)).toEqual([]);
    // 이미 돌아본 뒤에 되받아쳤다
    const late = answer(14);
    expect(all(late.ev, 'melee').map((e) => e.uid)).toEqual(['rogue', late.u.uid, 'warrior']);
    expect(damage(late.ev, late.u).map((x, i) => near(x, i === 0 ? 1_000 * d.open : late.back, 0.08))).toEqual([true, true]);
    expect(bitten(late.ev)).toEqual([]);
  });

  it('굳은 사람과 홀린 사람은 세지 않고, 돌아본 뒤에도 물지 않는다', () => {
    const { b, u } = counting(1);
    hero(b, 'warrior').status.stun = 1;
    hero(b, 'rogue').status.charm = 1;
    const ev = still(b, charge(u));
    expect(bitten(ev)).toEqual(['taoist']);
    const late = counting(1);
    hero(late.b, 'mage').status.stun = 1;
    hero(late.b, 'taoist').status.charm = 1;
    expect(bitten(still(late.b, charge(late.u)))).toEqual(['rogue']);
  });

  it('때리지 않는 일도 움직인 것으로 센다', () => {
    const deeds: Record<string, [ClassId, (b: Battle) => Order]> = {
      물건: ['taoist', () => does({ kind: 'item', item: 'meat', target: 'taoist' })],
      매복: ['rogue', (b) => cast(hero(b, 'rogue'), 'hide', foe(b))],
      연막: ['rogue', (b) => cast(hero(b, 'rogue'), 'smoke')],
      회복: ['taoist', (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist'))],
      호령: ['warrior', (b) => cast(hero(b, 'warrior'), 'roar')],
      별똥별: ['mage', (b) => cast(hero(b, 'mage'), 'meteor')],
    };
    for (const [name, [who, order]] of Object.entries(deeds)) {
      const { b, u } = counting(1);
      const next = who === 'warrior' ? 'rogue' : 'warrior';
      hero(b, who).spd = 20_000;
      const ev = still(b, { [who]: order(b), [next]: hit(u) });
      expect(bitten(ev), name).toEqual([next]);
    }
  });

  it('막힌 기술을 고르면 대신 그냥 친 것이라 움직인 것으로 센다', () => {
    const { b, u } = counting(1);
    const m = quick(hero(b, 'mage'));
    const order = cast(m, 'fire', u);
    m.mp = 0;
    const ev = still(b, { mage: order, warrior: hit(u) });
    expect([all(ev, 'skill').length, all(ev, 'melee').map((e) => e.uid), bitten(ev)]).toEqual([0, ['mage', 'warrior'], ['warrior']]);
  });

  it('합격기는 두 사람이 움직인 것이다', () => {
    for (const [combo, mate] of [['cross', 'rogue'], ['bulwark', 'taoist']] as const) {
      const go = (n: number, more: ClassId[]): string[] => {
        const { b, u } = counting(n);
        b.momentum = 100;
        const ev = still(b, { ...charge(u, more), warrior: does({ kind: 'combo', combo, mate, target: u.uid }) });
        expect(all(ev, 'combo'), combo).toHaveLength(1);
        return bitten(ev);
      };
      expect(go(2, []), combo).toEqual([]);
      expect(go(2, ['mage']), combo).toEqual(['mage']);
      expect(go(3, ['mage']), combo).toEqual([]);
      // 하나까지 세면 함께 나선 사람이 둘째다
      expect(go(1, []), combo).toEqual([mate]);
    }
  });

  it('왕이 제 차례에 때린 뒤에도 이어서 센다', () => {
    const { b, u } = counting(3);
    // 도적과 주술사 사이다
    u.spd = 2_450;
    after(b, u, 'warrior');
    const ev = turn(b, charge(u));
    expect(all(ev, 'melee').map((e) => e.uid)).toEqual(['warrior', 'rogue', u.uid, 'mage', 'taoist']);
    expect(bitten(ev)).toEqual(['taoist']);
  });

  it('돌아본 뒤에 제 차례가 와도 하려던 일을 한다', () => {
    const { b, u } = counting(1);
    will(u, 'countstomp');
    expect(used(turn(b, charge(u, ['warrior', 'rogue'])), u)).toEqual([d.bite, 'countstomp']);
  });

  it('다음 턴에 떨어질 별똥별은 등을 때리는 것으로 셈하지 않는다', () => {
    const { b, u } = counting(1);
    const m = hero(b, 'mage');
    const told = (skill: SkillId): number => forecast(b, m, cast(m, skill, u))!;
    const [now, later] = [told('fire'), told('meteor')];
    u.mem.soft = 0;
    expect([now / told('fire'), later / told('meteor')]).toEqual([expect.closeTo(d.open, 1), 1]);
  });

  it('세기 전에 굳으면 세지도 돌아보지도 못한다', () => {
    const { b, u } = counting(1);
    const m = quick(hero(b, 'mage'));
    const ev = still(b, { ...charge(u), mage: cast(m, 'shock', u) });
    expect([bitten(ev), forms(ev, u), u.form]).toEqual([[], [], 0]);
    expect(damage(ev, u).map((x) => near(x / 1_000, d.open, 0.08))).toEqual([true, true, true]);
  });

  it('돌아본 뒤에 굳으면 그 뒤에 움직인 사람은 물리지 않고, 등을 때린 것도 아니다', () => {
    const { b, u } = counting(1);
    // 전사와 도적 사이다
    hero(b, 'mage').spd = 3_800;
    const ev = still(b, { ...charge(u), mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([bitten(ev), all(ev, 'melee').map((e) => e.uid)]).toEqual([[], ['warrior', 'rogue', 'taoist']]);
    expect(damage(ev, u).map((x, i) => near(x / 1_000, i === 0 ? d.open : 1, 0.08))).toEqual([true, true, true]);
  });

  it('수비 자세로 들키면 덜 다치고, 무적이거나 먹물로 지우면 다치지 않는다', () => {
    const caught = (stance: StanceId, ready: (x: Unit) => void = () => {}): { ev: BattleEvent[]; took: number[] } => {
      const { b, u } = counting(1);
      const x = hero(b, 'rogue');
      ready(x);
      u.atk = 1_000;
      const ev = still(b, { warrior: hit(u), rogue: hit(u, stance) });
      expect(bitten(ev)).toEqual(['rogue']);
      return { ev, took: damage(ev, x) };
    };
    const [plain] = caught('normal').took;
    expect(near(caught('guard').took[0]! / plain!, STANCES.guard.take, 0.16)).toBe(true);
    for (const safe of [caught('normal', (x) => (x.status.vajra = 1)), caught('normal', (x) => (x.charm = 'inkstone'))]) {
      expect([safe.took, all(safe.ev, 'block').map((e) => e.uid)]).toEqual([[], ['rogue']]);
    }
  });

  /** 눈금이 이만큼 쌓인 채로, 하나까지 세는 턴을 보내고 난 눈금 */
  const kept = (gauge: number, orders: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>): number => {
    const { b, u } = counting(1);
    u.mem.gauge = gauge;
    still(b, orders(b, u));
    return u.mem.gauge;
  };

  it('들키지 않고 때린 턴마다 눈금이 하나 오른다', () => {
    expect([0, 1].map((n) => kept(n, (_b, u) => ({ warrior: hit(u) })))).toEqual([1, 2]);
    // 여럿이 때려도 한 턴에 하나다
    const { b, u } = counting(3);
    still(b, charge(u, ['warrior', 'rogue', 'mage']));
    expect(u.mem.gauge).toBe(1);
  });

  it('아무도 때리지 않은 턴에는 눈금이 그대로다', () => {
    expect(kept(1, () => ({}))).toBe(1);
    expect(kept(1, (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist')) }))).toBe(1);
    // 칠 기회가 없었던 반격도 때린 것이 아니다
    expect(kept(1, (_b, u) => ({ warrior: hit(u, 'counter') }))).toBe(1);
  });

  it('누가 들키면 때린 사람이 있든 없든 눈금이 0이 된다', () => {
    expect(kept(2, (_b, u) => ({ warrior: hit(u), rogue: hit(u) }))).toBe(0);
    expect(kept(2, (b) => ({ warrior: cast(hero(b, 'warrior'), 'roar'), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist')) }))).toBe(0);
  });

  it('들켰지만 다치지 않았거나, 들켜서 쓰러졌어도 눈금이 0이 된다', () => {
    expect(kept(2, (b, u) => ((hero(b, 'rogue').status.vajra = 1), { warrior: hit(u), rogue: hit(u) }))).toBe(0);
    expect(kept(2, (b, u) => ((hero(b, 'rogue').charm = 'inkstone'), { warrior: hit(u), rogue: hit(u) }))).toBe(0);
    const { b, u } = counting(1);
    u.mem.gauge = 2;
    hero(b, 'rogue').hp = 1;
    const ev = still(b, charge(u));
    expect([fell(ev, hero(b, 'rogue')), bitten(ev), u.mem.gauge]).toEqual([true, ['rogue', 'mage', 'taoist'], 0]);
  });

  it('되받아쳐 때린 것도 때린 것이라 눈금이 오른다', () => {
    const { b, u } = counting(1);
    after(b, u, 'warrior');
    turn(b, { warrior: hit(u, 'counter') });
    expect(u.mem.gauge).toBe(1);
  });

  it('독과 화상, 뒤늦게 떨어진 별은 때린 것이 아니라 눈금이 그대로다', () => {
    const { b, u } = lined();
    Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 900, poison: 900 } });
    expect([damage(still(b), u).length, u.mem.gauge]).toEqual([2, 0]);
    const star = lined();
    still(star.b, { mage: cast(hero(star.b, 'mage'), 'meteor') });
    expect([damage(still(star.b), star.u).length, star.u.mem.gauge]).toEqual([1, 0]);
  });

  it('굳은 턴에도 때린 사람이 있으면 눈금이 오른다', () => {
    expect(kept(1, (b, u) => ({ ...charge(u), mage: cast(quick(hero(b, 'mage')), 'shock', u) }))).toBe(2);
  });

  it('눈금이 다 차면 정해진 턴 동안 넘어져 있고, 일어나면 등을 돌리고 처음부터 센다', () => {
    const { b, u } = lined();
    for (let i = 1; i <= d.streak; i++) {
      expect([has(u, 'broken'), u.form], `때린 ${i}번째 턴`).toEqual([false, 0]);
      const ev = still(b, { warrior: hit(u) });
      expect(all(ev, 'gauge').map((e) => [e.now, e.up])).toEqual([[i, true]]);
      expect(marks(ev, 'broken')).toEqual(i === d.streak ? [u.uid] : []);
    }
    for (let i = 1; i <= d.falls; i++) {
      expect([has(u, 'broken'), u.form, u.tell?.text, u.mem.gauge], `넘어진 ${i}번째 턴`).toEqual([true, 1, d.down, d.streak]);
      const ev = turn(b);
      expect([used(ev, u), prey(ev, u)]).toEqual([[], []]);
    }
    expect([has(u, 'broken'), u.form, u.mem.gauge]).toEqual([false, 0, 0]);
    expect(d.counts).toContain(u.tell?.text);
  });

  it('넘어져 있는 동안에는 아무도 물리지 않고, 무너진 만큼만 더 다치고, 눈금도 오르지 않는다', () => {
    const { b, u } = lined();
    for (let i = 0; i < d.streak; i++) still(b, { warrior: hit(u) });
    const ev = turn(b, charge(u));
    expect([bitten(ev), forms(ev, u), all(ev, 'gauge')]).toEqual([[], [], []]);
    expect(damage(ev, u).map((x) => near(x / 1_000, STATUSES.broken.takes, 0.08))).toEqual([true, true, true, true]);
  });

  it('한 사람만 남으면 들킬 일이 없어, 때리기만 해도 넘어진다', () => {
    const { b, u } = lined(['mage']);
    for (let i = 0; i < d.streak; i++) expect(bitten(still(b, { mage: hit(u) }))).toEqual([]);
    expect(has(u, 'broken')).toBe(true);
  });

  it('천벌로 무너져 있어도 세고 돌아보고 문다', () => {
    const { b, u } = counting(1);
    const ev = still(b, { taoist: cast(quick(hero(b, 'taoist')), 'judge', u), warrior: hit(u) });
    expect([marks(ev, 'broken'), bitten(ev), forms(ev, u)]).toEqual([[u.uid], ['warrior'], [1, 0]]);
  });

  it('들킨 사람이 마지막으로 쓰러지면 진다', () => {
    const { b, u } = counting(1, ['warrior', 'mage']);
    for (const x of living(b, 'ally')) x.hp = 1;
    // 왕이 전사를 먼저 쓰러뜨리고, 주술사는 움직이다 들킨다
    u.spd = 3_900;
    after(b, u, 'warrior');
    const ev = turn(b, charge(u, ['warrior', 'mage']));
    expect([bitten(ev), b.over]).toEqual([['mage'], 'lose']);
  });

  it('정한 수를 넘긴 사람이 왕을 쓰러뜨리면 물리지 않는다', () => {
    const { b, u } = counting(1);
    Object.assign(u, { hp: 2_000 });
    const ev = still(b, charge(u, ['warrior', 'rogue']));
    expect([bitten(ev), b.over]).toEqual([[], 'win']);
  });
});

describe('때릴수록 산에 눈이 쌓이는 왕', () => {
  const d = rule('mammoth', 'avalanche');
  const HP = 10_000;
  /** 눈이 이만큼 쌓인 산. 왕은 맨 나중에 움직인다 */
  const snowy = (gauge = 0, heroes: ClassId[] = PARTY): { b: Battle; u: Unit } => {
    const b = hardy(court('mammoth', heroes, { alone: true }), HP);
    foe(b).mem.gauge = gauge;
    b.momentum = 100;
    return { b, u: foe(b) };
  };
  /** 한 턴 동안 쌓인 눈 */
  const piled = (orders: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>, ready: (b: Battle) => void = () => {}): number => {
    const { b, u } = snowy();
    ready(b);
    still(b, orders(b, u));
    return u.mem.gauge!;
  };
  const uses = (c: ClassId, id: SkillId) => (b: Battle, u: Unit): Partial<Record<ClassId, Order>> => ({ [c]: cast(hero(b, c), id, u) });
  /** 눈이 무너져 이 사람이 다친 피해 */
  const slid = (ev: BattleEvent[], x: Unit): number[] => damage(ev.slice(at(ev, { t: 'mobskill', skill: d.slide })), x);
  /** 한 칸 모자란 산에서 왕이 발을 굴러 무너뜨린다 */
  const collapse = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    foe(b).mem.gauge = d.top - d.heaps;
    will(foe(b), d.stomp);
    return turn(b, orders);
  };

  it('왕을 때린 사람마다 하나씩 쌓이고, 때리지 않은 사람은 쌓지 않는다', () => {
    expect(piled(() => ({}))).toBe(0);
    expect(piled((_b, u) => ({ warrior: hit(u) }))).toBe(d.packs);
    expect(piled((b, u) => ({ warrior: hit(u), rogue: hit(u, 'guard'), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist')) }))).toBe(2 * d.packs);
    expect(piled((_b, u) => Object.fromEntries(PARTY.map((c) => [c, hit(u)])))).toBe(4 * d.packs);
  });

  it('한 사람이 여러 번 때리거나 모두를 때리는 기술을 써도 하나다', () => {
    const { b, u } = snowy();
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([damage(ev, u).length, u.mem.gauge]).toEqual([STATUSES.double.hits, d.packs]);
    expect(piled(uses('warrior', 'quake'))).toBe(d.packs);
    expect(piled(uses('mage', 'thunder'))).toBe(d.packs);
    expect(piled(uses('rogue', 'backstab'), (x) => (hero(x, 'rogue').status.echo = 2))).toBe(d.packs);
  });

  it('불 기술로 때리면 더 쌓이고, 다른 기술은 그렇지 않다', () => {
    for (const id of ['fire', 'hell', 'ember'] as const) expect(piled(uses('mage', id)), id).toBe(d.melts);
    for (const id of ['frost', 'thunder', 'mana'] as const) expect(piled(uses('mage', id)), id).toBe(d.packs);
    expect(piled(uses('mage', 'fire'), (x) => (hero(x, 'mage').status.echo = 2))).toBe(d.melts);
  });

  it('합격기는 두 사람이 때린 것이고, 불 합격기는 둘 다 불로 때린 것이다', () => {
    const want: [ClassId, ComboId, ClassId, number][] = [
      ['warrior', 'cross', 'rogue', 2 * d.packs],
      ['mage', 'stormcall', 'taoist', 2 * d.packs],
      ['warrior', 'flamesword', 'mage', 2 * d.melts],
      ['rogue', 'firedance', 'mage', 2 * d.melts],
      ['warrior', 'bulwark', 'taoist', 0],
    ];
    for (const [who, combo, mate, n] of want) expect(piled((_b, u) => ({ [who]: does({ kind: 'combo', combo, mate, target: u.uid }) })), combo).toBe(n);
  });

  it('되받아친 사람도 하나를 쌓는다', () => {
    const { b, u } = snowy();
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    hero(b, 'warrior').status.taunt = 1;
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([all(ev, 'melee').filter((e) => e.counter).length, u.mem.gauge]).toEqual([1, d.packs]);
  });

  it('되받아친 뒤에 불로 때린 사람도 불로 때린 만큼 쌓는다', () => {
    const { b, u } = snowy(0, ['mage']);
    Object.assign(u, { spd: 9_999, stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u, 1, 'counter') });
    expect([all(ev, 'melee').filter((e) => e.counter).length, all(ev, 'skill').length]).toEqual([1, 1]);
    expect(u.mem.gauge).toBe(d.melts);
  });

  it('빗나가거나 막힌 공격은 쌓지 않는다', () => {
    expect(piled((_b, u) => ({ warrior: hit(u) }), (b) => (foe(b).evade = 1))).toBe(0);
    expect(piled((_b, u) => ({ warrior: hit(u) }), (b) => (foe(b).status.vajra = 1))).toBe(0);
  });

  it('독과 화상, 뒤늦게 떨어진 별과 인과응보는 세지 않는다', () => {
    const { b, u } = snowy();
    Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 900, poison: 900 } });
    expect([damage(still(b), u).length, u.mem.gauge]).toEqual([2, 0]);
    const star = snowy();
    still(star.b, { mage: cast(hero(star.b, 'mage'), 'meteor') });
    expect(star.u.mem.gauge).toBe(0);
    expect([damage(still(star.b), star.u).length, star.u.mem.gauge]).toEqual([1, 0]);
    const karma = snowy();
    const t = hero(karma.b, 'taoist');
    t.arts = ['karma'];
    hero(karma.b, 'warrior').hp = 100;
    const ev = still(karma.b, { taoist: cast(t, 'heal', hero(karma.b, 'warrior')) });
    expect([damage(ev, karma.u).length, karma.u.mem.gauge]).toEqual([1, 0]);
  });

  it('왕이 발을 구르면 하나 쌓이고, 같은 턴에 때린 사람의 몫과 더한다', () => {
    const { b, u } = snowy();
    will(u, d.stomp);
    const ev = turn(b, { warrior: hit(u) });
    expect([used(ev, u), PARTY.map((c) => damage(ev, hero(b, c)).length), u.mem.gauge]).toEqual([[d.stomp], [1, 1, 1, 1], d.packs + d.heaps]);
    // 다른 기술로는 쌓이지 않는다
    will(u, 'trunkblow');
    turn(b);
    expect(u.mem.gauge).toBe(d.packs + d.heaps);
  });

  it('발을 구르기 전에 굳으면 쌓이지 않는다', () => {
    const { b, u } = snowy();
    will(u, d.stomp);
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([used(ev, u), u.mem.gauge]).toEqual([[], 0]);
  });

  it('다 찰 때까지는 턴을 넘겨 쌓이고, 다 차야 무너진다', () => {
    const { b, u } = snowy();
    for (let i = 1; i < d.top; i++) {
      const ev = still(b, { warrior: hit(u) });
      expect([u.mem.gauge, used(ev, u)], `${i}번째 턴`).toEqual([i, []]);
    }
    expect(used(still(b, { warrior: hit(u) }), u)).toEqual([d.slide]);
  });

  it('넘치게 때려도 끝을 넘어 쌓이지 않고, 모두 움직인 뒤에 한 번만 무너진다', () => {
    const { b, u } = snowy(d.top - 1);
    const ev = still(b, Object.fromEntries(PARTY.map((c) => [c, hit(u)])));
    expect(all(ev, 'gauge').map((e) => e.now)).toEqual([d.top]);
    expect(all(ev, 'mobskill').map((e) => [e.skill, [...e.targets].sort()])).toEqual([[d.slide, [...PARTY].sort()]]);
    expect(at(ev, { t: 'mobskill', skill: d.slide })).toBeGreaterThan(ev.map((e) => e.t).lastIndexOf('melee'));
  });

  it('무너지면 모두가 다치고, 자세마다 다치는 양이 다르다', () => {
    for (const stance of STANCE_IDS) {
      const { b, u } = snowy();
      for (const x of living(b, 'ally')) x.def = 0;
      u.atk = 1_000;
      const ev = collapse(b, Object.fromEntries(PARTY.map((c) => [c, does({ kind: 'rest' }, stance)])));
      const want = 1_000 * MOB_SKILLS[d.slide].power * STANCES[stance].take;
      expect(PARTY.map((c) => slid(ev, hero(b, c)).map((n) => near(n, want, 0.08))), stance).toEqual([[true], [true], [true], [true]]);
    }
  });

  it('숨은 사람도 눈에 덮이고, 삼켜지거나 쓰러진 사람은 덮이지 않는다', () => {
    const { b } = snowy();
    hero(b, 'rogue').status.hide = 3;
    hero(b, 'mage').status.gulped = 3;
    hero(b, 'taoist').hp = 0;
    const ev = collapse(b);
    expect(all(ev, 'mobskill').find((e) => e.skill === d.slide)?.targets).toEqual(['warrior', 'rogue']);
    expect(PARTY.map((c) => slid(ev, hero(b, c)).length)).toEqual([1, 1, 0, 0]);
  });

  it('무적인 사람과 먹물로 지운 사람은 다치지 않아도 왕은 파묻힌다', () => {
    const { b, u } = snowy(d.top - 1);
    hero(b, 'rogue').status.vajra = 1;
    hero(b, 'mage').charm = 'inkstone';
    const ev = still(b, { warrior: hit(u) });
    expect(PARTY.map((c) => slid(ev, hero(b, c)).length)).toEqual([1, 0, 0, 1]);
    expect(marks(ev, 'broken')).toEqual([u.uid]);
  });

  it('무너지면 왕도 정해진 몫을 잃는다', () => {
    const { b, u } = snowy();
    expect(slid(collapse(b), u)).toEqual([Math.round(u.maxHp * d.crash)]);
  });

  it('왕이 눈에 덮여 쓰러지면 이긴다', () => {
    const { b, u } = snowy();
    u.hp = Math.round(u.maxHp * d.crash);
    const ev = collapse(b);
    expect([fell(ev, u), b.over, marks(ev, 'broken')]).toEqual([true, 'win', []]);
    const more = snowy();
    more.u.hp = Math.round(more.u.maxHp * d.crash) + 1;
    collapse(more.b);
    expect([more.u.hp, more.b.over]).toEqual([1, null]);
  });

  it('모두 눈에 덮여 쓰러지면 진다', () => {
    const { b, u } = snowy(d.top - 1);
    for (const x of living(b, 'ally')) Object.assign(x, { hp: 1, evade: 0 });
    still(b, { warrior: hit(u) });
    expect(b.over).toBe('lose');
  });

  it('무너뜨린 뒤 정해진 턴 동안 파묻혀 아무것도 하지 않고, 일어나면 눈이 비어 있다', () => {
    const { b, u } = snowy();
    collapse(b);
    for (let i = 1; i <= d.buried; i++) {
      expect([has(u, 'broken'), u.tell?.text, u.mem.gauge], `${i}번째 턴`).toEqual([true, d.down, d.top]);
      const ev = turn(b);
      expect([used(ev, u), prey(ev, u)]).toEqual([[], []]);
    }
    expect([has(u, 'broken'), u.mem.gauge]).toEqual([false, 0]);
    expect(u.tell?.text).not.toBe(d.down);
  });

  it('파묻혀 있는 동안 때리면 더 크게 다치지만 눈은 쌓이지 않고, 다시 무너지지도 않는다', () => {
    const { b, u } = snowy();
    collapse(b);
    hero(b, 'warrior').atk = 1_000;
    for (let i = 1; i <= d.buried; i++) {
      const ev = turn(b, { warrior: hit(u) });
      expect([near(damage(ev, u)[0]! / 1_000, STATUSES.broken.takes, 0.08), used(ev, u)], `${i}번째 턴`).toEqual([true, []]);
    }
    expect(u.mem.gauge).toBe(0);
  });

  it('왕이 굳은 턴에도 쌓이고 무너진다', () => {
    const { b, u } = snowy(d.top - 2);
    const ev = still(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u), warrior: hit(u) });
    expect([marks(ev, 'stun'), u.mem.gauge, used(ev, u)]).toEqual([[u.uid], d.top - 1, []]);
    const full = snowy(d.top - 1);
    const down = still(full.b, { mage: cast(quick(hero(full.b, 'mage')), 'shock', full.u), warrior: hit(full.u) });
    expect([marks(down, 'stun'), used(down, full.u), marks(down, 'broken')]).toEqual([[full.u.uid], [d.slide], [full.u.uid]]);
  });

  it('천벌로 무너져 있어도 쌓이고, 다 차면 정해진 턴만큼 파묻힌다', () => {
    const { b, u } = snowy(d.top - 3);
    still(b, { taoist: cast(hero(b, 'taoist'), 'judge', u) });
    expect([has(u, 'broken'), u.mem.gauge]).toEqual([true, d.top - 2]);
    expect(used(still(b, { warrior: hit(u), rogue: hit(u) }), u)).toEqual([d.slide]);
    const down = Array.from({ length: d.buried + 1 }, () => {
      const now = has(u, 'broken');
      turn(b);
      return now;
    });
    expect(down).toEqual([...Array.from({ length: d.buried }, () => true), false]);
  });

  it('이 땅에 온 일행이면 체력이 가득할 때 누구든 수비로 받아 버틴다', () => {
    for (const lead of CLASS_IDS) {
      const run = outfit(squad(lead, 30), 6);
      const b = startBattle({ rng: makeRng(7), floor: 'void1', heroes: run.party, mobs: ['mammoth'], bag: EMPTY, boss: 'mammoth' });
      const u = foe(b);
      u.stance = 'normal';
      for (const x of living(b, 'ally')) {
        x.stance = 'guard';
        // 운이 가장 나쁠 때다
        const worst = plainDamage(b, u, x, u.atk * MOB_SKILLS[d.slide].power, { kind: 'skill' }) * 1.07;
        expect(worst, x.name).toBeLessThan(x.maxHp);
      }
    }
  });

  it('눈사태가 치명타로 들어와도, 체력이 가득한 사람은 수비로 받아 버틴다', () => {
    const lost = new Set<string>();
    // 장비와 운이 저마다 다른 일행이다
    for (let seed = 1; seed <= 20; seed++) {
      const run = outfit(squad('warrior', 30, seed), 6);
      const b = startBattle({ rng: makeRng(seed), floor: 'void1', heroes: run.party, mobs: ['mammoth'], bag: EMPTY, boss: 'mammoth' });
      const u = foe(b);
      u.crit = 100;
      u.mem.gauge = d.top;
      freeze(b);
      const team = living(b, 'ally');
      const ev = resolveRound(b, Object.fromEntries(team.map((x) => [x.uid, does({ kind: 'rest' }, 'guard')])));
      expect(used(ev, u)).toEqual([d.slide]);
      for (const x of team) if (fell(ev, x)) lost.add(x.cls!);
    }
    expect([...lost]).toEqual([]);
  });
});

describe('마력의 냄새를 맡는 왕', () => {
  const d = rule('sandwhale', 'thirst');
  const PLENTY = 10_000;
  /** 마력이 넉넉한 사람들과 왕만 있는 싸움 */
  const shore = (heroes: ClassId[] = PARTY): { b: Battle; u: Unit } => {
    const b = hardy(court('sandwhale', heroes, { alone: true }));
    for (const x of living(b, 'ally')) Object.assign(x, { mp: PLENTY, maxMp: PLENTY });
    return { b, u: foe(b) };
  };
  /** 턴 끝에 덮쳐진 사람 */
  const gulped = (ev: BattleEvent[]): string[] => all(ev, 'mobskill').flatMap((e) => (e.skill === d.gulp ? e.targets : []));
  const combo = (id: ComboId, mate: ClassId, u: Unit): Order => does({ kind: 'combo', combo: id, mate, target: u.uid });

  it('턴마다 물 냄새를 맡는다고 알리고, 마력을 가장 많이 쓴 한 사람만 덮친다', () => {
    const { b, u } = shore();
    const pairs: [SkillId, SkillId, ClassId][] = [['skysplit', 'fire', 'warrior'], ['double', 'thunder', 'mage']];
    for (const [mine, yours, top] of pairs) {
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      // 많이 쓴 사람이 먼저 움직여, 나중이라서 덮쳐진 것이 아니게 한다
      Object.assign(w, { spd: top === 'warrior' ? 500 : 1 });
      Object.assign(m, { spd: top === 'mage' ? 500 : 1 });
      expect(mpCost(w, mine) > mpCost(m, yours)).toBe(top === 'warrior');
      expect(u.tell?.text).toBe(d.says);
      const ev = still(b, { warrior: cast(w, mine, u), mage: cast(m, yours, u) });
      expect(gulped(ev)).toEqual([top]);
      expect(PARTY.filter((c) => damage(ev, hero(b, c), 'skill').length > 0)).toEqual([top]);
    }
  });

  it('쓴 마력이 같으면 나중에 움직인 사람을 덮친다', () => {
    for (const last of ['warrior', 'mage'] as const) {
      const { b, u } = shore(['warrior', 'mage']);
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      expect(mpCost(w, 'quake')).toBe(mpCost(m, 'frost'));
      quick(last === 'warrior' ? m : w);
      expect(gulped(still(b, { warrior: cast(w, 'quake'), mage: cast(m, 'frost', u) })), last).toEqual([last]);
    }
    // 빨라도 수비 자세면 나중이다
    const { b, u } = shore(['warrior', 'mage']);
    const [w, m] = [Object.assign(hero(b, 'warrior'), { spd: 100 }), Object.assign(hero(b, 'mage'), { spd: 10 })];
    expect(gulped(still(b, { warrior: cast(w, 'quake', undefined, 1, 'guard'), mage: cast(m, 'frost', u) }))).toEqual(['warrior']);
  });

  it('덮치는 것은 모두가 움직인 뒤에 정해진 힘으로 하고, 수비로 받으면 덜 다친다', () => {
    for (const pose of ['normal', 'guard'] as const) {
      const { b, u } = shore(['warrior', 'mage']);
      const w = hero(b, 'warrior');
      u.atk = 1_000;
      const plain = (blow(b, u, w, 'normal') / 1_000) * u.atk * MOB_SKILLS[d.gulp].power;
      const ev = still(b, { warrior: cast(w, 'skysplit', u, 1, pose), mage: hit(u) });
      expect(near(damage(ev, w, 'skill')[0]!, plain * STANCES[pose].take, 0.08), pose).toBe(true);
      expect(at(ev, { t: 'mobskill', skill: d.gulp })).toBeGreaterThan(at(ev, { t: 'act', uid: 'mage' }));
    }
  });

  it('제 차례에 하는 일과 따로 덮친다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target), gulped(ev)]).toEqual([['warrior'], ['mage']]);
  });

  it('기본 공격, 합격기, 물건, 쉬기, 운기는 마력을 쓴 것이 아니다', () => {
    const deeds: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['기본 공격', (_b, u) => ({ warrior: hit(u), mage: hit(u) })],
      ['합격기', (b, u) => ((b.momentum = 100), { warrior: combo('flamesword', 'mage', u) })],
      ['물건', () => ({ mage: does({ kind: 'item', item: 'meat', target: 'warrior' }) })],
      ['쉬기', () => ({})],
      ['운기', (b, u) => ((hero(b, 'mage').mp = 0), { mage: cast(hero(b, 'mage'), 'mana', u) })],
    ];
    for (const [name, orders] of deeds) {
      const { b, u } = shore();
      const ev = still(b, orders(b, u));
      expect([gulped(ev), u.mem.gauge], name).toEqual([[], 1]);
    }
  });

  it('숙련으로 덜 쓴 만큼 냄새도 덜 난다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    const [w, m] = [quick(hero(b, 'warrior')), hero(b, 'mage')];
    // 숙련이 같으면 쓴 마력이 같아, 나중에 움직인 주술사가 덮쳐진다
    expect(gulped(still(b, { warrior: cast(w, 'quake'), mage: cast(m, 'frost', u, 4) }))).toEqual(['warrior']);
  });

  it('숙련이 올라 마력이 들지 않은 한 번은 냄새가 나지 않는다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    const m = hero(b, 'mage');
    const order = cast(m, 'fire', u);
    m.mastery.fire = { lv: 1, tries: 99 };
    const ev = still(b, { mage: order });
    expect([all(ev, 'mastery').length, gulped(ev), u.mem.gauge]).toEqual([1, [], 1]);
  });

  it('남은 마력을 태우는 기술은 실제로 태운 만큼으로 견준다', () => {
    for (const [mp, top] of [[mpCost(hero(shore().b, 'mage'), 'hell'), 'taoist'], [1_000, 'mage']] as const) {
      const { b, u } = shore();
      const [m, t] = [quick(hero(b, 'mage')), hero(b, 'taoist')];
      m.mp = mp;
      expect(gulped(still(b, { mage: cast(m, 'hell', u), taoist: cast(t, 'healall') })), `${mp}`).toEqual([top]);
    }
  });

  it('체력으로 치른 몫은 마력을 쓴 것이 아니다', () => {
    const pays: [string, (m: Unit) => void][] = [['혈서', (m) => void (m.arts = ['bloodink'])], ['마른 물통', (m) => void (m.charm = 'drycanteen')]];
    for (const [name, give] of pays) {
      for (const [mp, prey, dry] of [[5, ['warrior'], 0], [0, [], 1]] as const) {
        const { b, u } = shore(['warrior', 'mage']);
        const [w, m] = [quick(hero(b, 'warrior')), hero(b, 'mage')];
        give(m);
        m.mp = mp;
        expect(mpCost(m, 'thunder')).toBeGreaterThan(mpCost(w, 'double'));
        // 마력이 하나도 없는 쪽은 주술사 혼자 기술을 쓴다
        const ev = still(b, { warrior: mp > 0 ? cast(w, 'double', u) : REST, mage: cast(m, 'thunder') });
        expect([all(ev, 'skill').some((e) => e.skill === 'thunder'), gulped(ev), u.mem.gauge], `${name} ${mp}`).toEqual([true, prey, dry]);
      }
    }
  });

  it('동료도 체력으로 치를 몫은 냄새로 치지 않는다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    const m = hero(b, 'mage');
    m.charm = 'drycanteen';
    const order = cast(m, 'fire', u);
    expect(stung(look(b, m, {}), order)).toBeGreaterThan(0);
    m.mp = 0;
    expect(stung(look(b, m, {}), order)).toBe(0);
  });

  it('쓰지 못한 기술은 냄새가 나지 않는다', () => {
    const stops: [string, (m: Unit) => void][] = [
      ['기다리는 중', (m) => void (m.cooldown.frost = 3)],
      ['마력이 모자람', (m) => void (m.mp = 1)],
      ['봉인', (m) => void (m.status.sealed = 3)],
      ['마비', (m) => void (m.status.stun = 1)],
      ['홀림', (m) => void (m.status.charm = 1)],
    ];
    for (const [name, stop] of stops) {
      const { b, u } = shore(['warrior', 'mage']);
      const m = hero(b, 'mage');
      const order = cast(m, 'frost', u);
      stop(m);
      const ev = still(b, { mage: order });
      expect([all(ev, 'skill'), gulped(ev), u.mem.gauge], name).toEqual([[], [], 1]);
    }
  });

  it('아무도 쓰지 않은 턴이 정해진 수만큼 이어지면 떠올라, 정해진 턴 동안 아무것도 하지 않고 더 아프게 맞는다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    for (let i = 1; i < d.dry; i++) {
      still(b);
      expect([u.mem.gauge, u.form, has(u, 'broken')]).toEqual([i, 0, false]);
    }
    // 왕의 자세는 운이라 보통으로 묶고 견준다
    freeze(b);
    const plain = blow(b, w, u, 'normal');
    const ev = still(b);
    expect([all(ev, 'gauge').map((e) => [e.now, e.up]), forms(ev, u), marks(ev, 'broken')]).toEqual([[[d.dry, true]], [1], [u.uid]]);
    for (let i = 0; i < d.beached; i++) {
      expect([u.form, u.tell?.text, plan(u)], `${i + 1}번째 턴`).toEqual([1, d.down, 'idle']);
      expect(blow(b, w, u, 'normal') / plain).toBeCloseTo(STATUSES.broken.takes);
      m.cooldown = {};
      const now = turn(b, { mage: cast(m, 'thunder') });
      expect([used(now, u), prey(now, u)]).toEqual([[], []]);
    }
    expect([u.form, u.mem.gauge, u.tell?.text, has(u, 'broken')]).toEqual([0, 0, d.says, false]);
    m.cooldown = {};
    expect(gulped(still(b, { mage: cast(m, 'thunder') }))).toEqual(['mage']);
  });

  it('도중에 누가 마력을 쓰면 처음부터 센다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    still(b);
    expect(u.mem.gauge).toBe(1);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([gulped(ev), all(ev, 'gauge').map((e) => [e.now, e.up])]).toEqual([['mage'], [[0, false]]]);
    still(b);
    expect([u.mem.gauge, has(u, 'broken')]).toEqual([1, false]);
  });

  it('마비되면 덮치지 못하고 눈금도 그대로다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    still(b);
    const ev = still(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), gulped(ev), u.mem.gauge]).toEqual([[u.uid], [], 1]);
    // 눈금이 남았으므로 한 턴만 더 참으면 떠오른다
    expect(marks(still(b), 'broken')).toEqual([u.uid]);
  });

  it('아무도 쓰지 않은 턴은 마비되어 있어도 센다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    for (let i = 1; i <= d.dry; i++) {
      u.status.stun = 1;
      still(b);
      expect(u.mem.gauge).toBe(i);
    }
    expect(has(u, 'broken')).toBe(true);
  });

  it('무적인 사람을 덮치면 다치지 않고, 냄새는 맡은 것이라 처음부터 센다', () => {
    const { b, u } = shore(['warrior', 'taoist']);
    const t = hero(b, 'taoist');
    still(b);
    const ev = still(b, { taoist: cast(t, 'vajra') });
    expect([gulped(ev), damage(ev, t), all(ev, 'block').map((e) => e.uid), u.mem.gauge]).toEqual([['taoist'], [], ['taoist'], 0]);
  });

  it('먹물 벼루는 덮치는 것도 한 번 지운다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    const m = hero(b, 'mage');
    m.charm = 'inkstone';
    const hurts = Array.from({ length: 2 }, () => damage(still(b, { mage: cast(m, 'fire', u) }), m).length);
    expect(hurts).toEqual([0, 1]);
  });

  it('가장 많이 쓴 사람이 쓰러졌으면 그다음으로 많이 쓴 사람을 덮친다', () => {
    const { b, u } = shore(['warrior', 'mage', 'taoist']);
    const [w, m, t] = [hero(b, 'warrior'), hero(b, 'mage'), hero(b, 'taoist')];
    Object.assign(u, { atk: 1_000, spd: -100 });
    m.hp = 1;
    will(u, 'sandspray');
    const ev = turn(b, { warrior: cast(w, 'double', u), mage: cast(m, 'thunder'), taoist: hit(u) });
    expect([fell(ev, m), fell(ev, t), gulped(ev)]).toEqual([true, false, ['warrior']]);
  });

  it('마력을 쓴 사람이 모두 쓰러졌으면 덮치지도 세지도 않는다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    still(b);
    const m = hero(b, 'mage');
    Object.assign(u, { atk: 1_000, spd: -100 });
    m.hp = 1;
    will(u, 'sandspray');
    const ev = turn(b, { mage: cast(m, 'thunder') });
    expect([fell(ev, m), gulped(ev), u.mem.gauge]).toEqual([true, [], 1]);
  });

  it('숨어 있어도 냄새로 찾아 덮친다', () => {
    const { b, u } = shore(['warrior', 'rogue']);
    const r = hero(b, 'rogue');
    const ev = still(b, { rogue: cast(r, 'hide', u) });
    expect([marks(ev, 'hide'), gulped(ev), damage(ev, r).length]).toEqual([['rogue'], ['rogue'], 1]);
  });

  it('턴 끝에 떨어진 별똥별과 독은 마력을 쓴 것이 아니다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    Object.assign(u, { status: { poison: 3 }, sting: { poison: 100 } });
    const ev = still(b);
    expect([damage(ev, u, 'skill').length, damage(ev, u, 'poison').length, gulped(ev), u.mem.gauge]).toEqual([1, 1, [], 1]);
  });

  it('왕의 노래에 마력을 빼앗긴 것은 쓴 것이 아니다', () => {
    const { b, u } = shore(['warrior', 'mage']);
    will(u, 'whalesong');
    const ev = turn(b, { warrior: hit(u), mage: hit(u) });
    expect([hero(b, 'mage').mp < PLENTY, gulped(ev), u.mem.gauge]).toEqual([true, [], 1]);
  });

  it('천벌로 무너져 있어도 냄새를 맡고 덮친다', () => {
    const { b, u } = shore(['warrior', 'taoist']);
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'judge', u) });
    expect([marks(ev, 'broken'), gulped(ev)]).toEqual([[u.uid], ['taoist']]);
  });

  it('턴 끝의 독에 쓰러지면 덮치지 않고, 덮쳐서 마지막 사람이 쓰러지면 진다', () => {
    const { b, u } = shore(['mage']);
    Object.assign(u, { hp: 100_000, status: { poison: 3 }, sting: { poison: 200_000 } });
    const won = still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([gulped(won), b.over]).toEqual([[], 'win']);
    const { b: c, u: x } = shore(['mage']);
    x.atk = 1_000;
    hero(c, 'mage').hp = 1;
    const lost = still(c, { mage: cast(hero(c, 'mage'), 'fire', x) });
    expect([gulped(lost), c.over]).toEqual([['mage'], 'lose']);
  });
});

describe('별을 세는 왕', () => {
  const d = rule('stargazer', 'stars');
  const PLENTY = 10_000;
  /** 기다림과 마력이 넉넉하고, 걸린 것이 없는 때로 되돌린다 */
  const fresh = (b: Battle): void => {
    for (const x of living(b, 'ally')) Object.assign(x, { mp: PLENTY, maxMp: PLENTY, cooldown: {}, status: {} });
  };
  const sky = (heroes: ClassId[] = PARTY): { b: Battle; u: Unit } => {
    const b = hardy(court('stargazer', heroes, { alone: true }));    fresh(b);
    return { b, u: foe(b) };
  };
  const lit = (b: Battle): number => foe(b).mem.gauge!;
  const combo = (b: Battle, id: ComboId, mate: ClassId): Order => {
    b.momentum = 100;
    return does({ kind: 'combo', combo: id, mate, target: foe(b).uid });
  };
  /** 왕이 가만히 선 턴에 이대로 움직인다 */
  const go = (b: Battle, orders: Partial<Record<ClassId, Order>>): BattleEvent[] => {
    fresh(b);
    return still(b, orders);
  };
  /** 별을 켜는 데 쓰는 주술사와 전사의 기술. 켜지는 차례대로다 */
  const MOVES: [ClassId, SkillId][] = [['mage', 'fire'], ['mage', 'thunder'], ['mage', 'frost'], ['warrior', 'quake'], ['warrior', 'skysplit'], ['warrior', 'oath'], ['warrior', 'taegeuk']];
  /** 한 턴에 하나씩 이만큼 켠다 */
  const kindled = (n: number, heroes?: ClassId[]): { b: Battle; u: Unit } => {
    const { b, u } = sky(heroes);
    for (const [who, id] of MOVES.slice(0, n)) go(b, { [who]: cast(hero(b, who), id, u) });
    expect(lit(b)).toBe(n);
    return { b, u };
  };
  /** 다음에 켤 수. 켜 둔 것과 겹치지 않는다 */
  const seventh = (b: Battle): Order => cast(hero(b, 'warrior'), MOVES[d.top - 1]![1], foe(b));
  const crash = (u: Unit): number => Math.round(u.maxHp * d.crash);
  /** 왕이 이 사람을 가까이서 치려 한다 */
  const bites = (b: Battle, who: ClassId = 'warrior'): void => {
    fresh(b);
    hero(b, who).status.taunt = 1;
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
  };

  it('네 사람의 기본 공격은 모두 하나의 수다', () => {
    const { b, u } = sky();
    const ev = go(b, { warrior: hit(u), rogue: hit(u), mage: hit(u), taoist: hit(u) });
    expect([damage(ev, u).length, all(ev, 'gauge').map((e) => [e.now, e.up])]).toEqual([4, [[1, true]]]);
  });

  it('저마다 다른 수로 때리면 한 턴에 여럿이 켜진다', () => {
    const { b, u } = sky();
    const [r, m, t] = [hero(b, 'rogue'), hero(b, 'mage'), hero(b, 'taoist')];
    go(b, { warrior: hit(u), rogue: cast(r, 'backstab', u), mage: cast(m, 'fire', u), taoist: cast(t, 'judge', u) });
    expect(lit(b)).toBe(4);
  });

  it('이미 켜진 수로는 다시 켜지지 않는다', () => {
    const { b, u } = sky();
    const m = hero(b, 'mage');
    go(b, { mage: cast(m, 'fire', u) });
    const ev = go(b, { mage: cast(m, 'fire', u), warrior: hit(u) });
    expect(all(ev, 'gauge').map((e) => e.now)).toEqual([2]);
  });

  it('되받아치기는 기본 공격과 다른 하나의 수고, 다른 사람이 되받아쳐도 같은 수다', () => {
    const { b, u } = sky(['warrior', 'rogue', 'mage']);
    go(b, { mage: hit(u) });
    bites(b);
    const one = turn(b, { warrior: hit(u, 'counter') });
    expect([damage(one, u).length, lit(b)]).toEqual([1, 2]);
    bites(b, 'rogue');
    const other = turn(b, { rogue: hit(u, 'counter'), mage: cast(hero(b, 'mage'), 'fire', u) });
    // 새로 켜진 것은 화염부뿐이다
    expect([damage(other, u).length, lit(b)]).toEqual([2, 3]);
  });

  it('때리는 합격기는 하나하나가 다른 수고, 때리지 않는 합격기는 별을 켜지 않는다', () => {
    const { b } = sky();
    go(b, { warrior: combo(b, 'cross', 'rogue') });
    expect(lit(b)).toBe(1);
    go(b, { warrior: combo(b, 'flamesword', 'mage') });
    expect(lit(b)).toBe(2);
    go(b, { mage: combo(b, 'stormcall', 'taoist') });
    expect(lit(b)).toBe(3);
    const again = go(b, { warrior: combo(b, 'cross', 'rogue'), mage: hit(foe(b)) });
    expect([all(again, 'combo').length, lit(b)]).toEqual([1, 4]);
    for (const [id, mate] of [['bulwark', 'warrior'], ['lifeline', 'rogue']] as const) {
      const c = sky().b;
      const ev = go(c, { taoist: combo(c, id, mate) });
      expect([all(ev, 'combo').length, lit(c)], id).toEqual([1, 0]);
    }
  });

  it('여러 번 때리거나 분신이 따라 때리거나 모두를 때려도 한 수에 하나다', () => {
    const ways: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>, number][] = [
      ['연타', (b, u) => ({ warrior: cast(hero(b, 'warrior'), 'double', u) }), STATUSES.double.hits],
      ['불꽃놀이', (b) => ({ rogue: combo(b, 'firedance', 'mage') }), 8],
      ['분신', (b, u) => ((hero(b, 'rogue').status.echo = 2), { rogue: cast(hero(b, 'rogue'), 'backstab', u) }), 2],
      ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }), 1],
    ];
    for (const [name, orders, blows] of ways) {
      const { b, u } = sky();
      const ev = still(b, orders(b, u));
      expect([damage(ev, u, name === '연타' ? 'hit' : 'skill').length, lit(b)], name).toEqual([blows, 1]);
    }
  });

  it('기본 공격을 잇는 기술은 기본 공격과 다른 수다', () => {
    const { b, u } = sky();
    go(b, { warrior: hit(u) });
    go(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    go(b, { rogue: cast(hero(b, 'rogue'), 'venom', u) });
    expect(lit(b)).toBe(3);
  });

  it('때리지 않는 일은 별을 켜지 않는다', () => {
    const { b, u } = sky();
    const [w, r, m, t] = PARTY.map((c) => hero(b, c)) as [Unit, Unit, Unit, Unit];
    const turns: (() => Partial<Record<ClassId, Order>>)[] = [
      () => ({ warrior: cast(w, 'roar'), rogue: cast(r, 'smoke'), mage: cast(m, 'shock', u), taoist: cast(t, 'curse', u) }),
      () => ({ warrior: does({ kind: 'item', item: 'meat', target: 'mage' }), rogue: cast(r, 'shadow'), taoist: cast(t, 'might', w) }),
      () => ({ taoist: cast(t, 'healall') }),
    ];
    for (const orders of turns) expect([damage(go(b, orders()), u), lit(b)]).toEqual([[], 0]);
  });

  it('별똥별과 독과 화상, 인과응보는 때린 것이 아니라 별을 켜지 못하고, 켜진 별은 가려진다', () => {
    const { b, u } = kindled(3);
    const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
    t.arts = ['karma'];
    // 별을 부르는 턴에는 다른 수로 하나를 켜, 구름이 가리지 않게 한다
    go(b, { mage: cast(m, 'meteor'), warrior: hit(u) });
    expect(lit(b)).toBe(4);
    fresh(b);
    Object.assign(u, { status: { poison: 3, burn: 3 }, sting: { poison: 100, burn: 100 } });
    hero(b, 'warrior').hp = 1_000;
    const ev = still(b, { taoist: cast(t, 'heal', hero(b, 'warrior')) });
    expect([damage(ev, u, 'skill').length, damage(ev, u, 'poison').length, damage(ev, u, 'burn').length]).toEqual([2, 1, 1]);
    expect(lit(b)).toBe(4 - d.veils);
  });

  it('빗나가거나 막힌 공격은 별을 켜지 못한다', () => {
    const { b, u } = sky();
    u.evade = 1;
    const missed = go(b, { warrior: hit(u) });
    expect([all(missed, 'miss').length, lit(b)]).toEqual([1, 0]);
    u.evade = 0;
    u.status.vajra = 1;
    const held = still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(held, 'block').length, lit(b)]).toEqual([1, 0]);
  });

  it('되받아친 뒤에 쓴 기술이 빗나가면 되받아치기만 켜진다', () => {
    let seen = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const { b, u } = sky(['warrior', 'rogue']);
      b.rng.s = seed;
      const r = hero(b, 'rogue');
      hero(b, 'warrior').status.hide = 2;
      // 구름을 맞아 눈이 흐리면 되받아치기도 독칼도 자주 빗나간다
      r.status.sooty = 2;
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      const ev = turn(b, { rogue: cast(r, 'venom', u, 1, 'counter') });
      const cut = at(ev, { t: 'skill', uid: 'rogue' });
      const [back, after] = [damage(ev.slice(0, cut), u, 'hit').length, damage(ev.slice(cut), u, 'hit').length];
      if (back === 0 || after > 0) continue;
      seen += 1;
      expect(lit(b), `씨앗 ${seed}`).toBe(1);
    }
    expect(seen).toBeGreaterThan(0);
  });

  it('되받아친 것이 빗나갔으면, 뒤에 쓴 기술이 맞아도 기술만 켜진다', () => {
    let seen = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const { b, u } = sky(['warrior', 'rogue']);
      b.rng.s = seed;
      const r = hero(b, 'rogue');
      hero(b, 'warrior').status.hide = 2;
      r.status.sooty = 2;
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      const ev = turn(b, { rogue: cast(r, 'backstab', u, 1, 'counter') });
      const cut = at(ev, { t: 'skill', uid: 'rogue' });
      if (damage(ev.slice(0, cut), u).length > 0) continue;
      seen += 1;
      expect([damage(ev.slice(cut), u, 'skill').length, lit(b)], `씨앗 ${seed}`).toEqual([1, 1]);
    }
    expect(seen).toBeGreaterThan(0);
  });

  it('쓰지 못한 기술 대신 그냥 쳤으면 기본 공격으로 센다', () => {
    for (const stance of ['normal', 'counter'] as const) {
      const { b, u } = sky(['warrior', 'mage']);
      const m = hero(b, 'mage');
      const blocked = (): Order => {
        const o = cast(m, 'frost', u, 1, stance);
        m.cooldown.frost = 3;
        return o;
      };
      const ev = still(b, { warrior: hit(u), mage: blocked() });
      expect([all(ev, 'skill').length, damage(ev, u).length, lit(b)], stance).toEqual([0, 2, 1]);
    }
  });

  it('새 별이 켜지지 않은 턴이 끝나면 나중에 켜진 것부터 가려지고, 가려진 수는 다시 켤 수 있다', () => {
    const { b, u } = kindled(3);
    const ev = go(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(ev, 'gauge').map((e) => [e.now, e.up])]).toEqual([[[3 - d.veils, false]]]);
    // 먼저 켠 화염부는 남아 있고, 나중의 벼락과 서릿발은 가려졌다
    go(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(lit(b)).toBe(2);
    go(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    go(b, { mage: cast(hero(b, 'mage'), 'frost', u) });
    expect(lit(b)).toBe(4);
  });

  it('되받아치기로 켠 별도 가려진 턴에 저절로 다시 켜지지 않는다', () => {
    const { b, u } = kindled(2);
    bites(b);
    turn(b, { warrior: hit(u, 'counter') });
    expect(lit(b)).toBe(3);
    // 이번에도 되받아치지만 이미 켜진 수다
    bites(b);
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([damage(ev, u).length, all(ev, 'gauge').map((e) => e.now)]).toEqual([1, [3 - d.veils]]);
  });

  it('켜진 별이 가려질 수보다 적으면 있는 것만 가려지고, 없으면 아무 일도 없다', () => {
    const { b } = kindled(1);
    expect(all(go(b, {}), 'gauge').map((e) => e.now)).toEqual([0]);
    expect(all(go(b, {}), 'gauge')).toEqual([]);
  });

  it('마비되어 있으면 가리지 않고, 때리면 별은 켜진다', () => {
    const { b, u } = kindled(3);
    const ev = go(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([marks(ev, 'stun'), lit(b)]).toEqual([[u.uid], 3]);
    u.status = { stun: 1 };
    fresh(b);
    still(b, { warrior: hit(u) });
    expect(lit(b)).toBe(4);
  });

  it('켜진 별마다 정해진 몫만큼 더 아프게 때리고, 가려지면 도로 준다', () => {
    const { b, u } = sky();
    const w = hero(b, 'warrior');
    const bite = (): number => blow(b, u, w, 'normal');
    const first = bite();
    MOVES.slice(0, d.top - 1).forEach(([who, id], i) => {
      go(b, { [who]: cast(hero(b, who), id, u) });
      expect(bite() / first, `${i + 1}개`).toBeCloseTo(1 + d.fattens * (i + 1));
    });
    go(b, {});
    expect(bite() / first).toBeCloseTo(1 + d.fattens * (d.top - 1 - d.veils));
  });

  it('마지막 별이 켜지는 그 자리에서 별이 쏟아져 정해진 몫을 잃고 주저앉아, 뒤에 때린 것부터 더 아프다', () => {
    const { b, u } = kindled(d.top - 1);
    quick(hero(b, 'warrior'));
    fresh(b);
    // 왕은 아직 움직이지 않았다
    Object.assign(u, { spd: -100, stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { warrior: seventh(b), mage: hit(u) });
    const rain = at(ev, { t: 'mobskill', skill: d.rain });
    expect(rain).toBeLessThan(at(ev, { t: 'act', uid: 'mage' }));
    expect(damage(ev.slice(rain), u)[0]).toBe(crash(u));
    expect(all(ev.slice(rain), 'damage').at(-1)).toMatchObject({ uid: u.uid, edge: 'broken' });
    expect([all(ev, 'gauge').map((e) => e.now), prey(ev, u)]).toEqual([[d.top, 0], [u.uid]]);
  });

  it('별에 맞으면 정해진 턴 동안 아무것도 하지 않고, 그동안 때려도 별이 켜지지 않으며, 일어나면 처음부터 켠다', () => {
    const { b, u } = kindled(d.top - 1);
    const w = hero(b, 'warrior');
    freeze(b);
    const plain = blow(b, w, u, 'normal');
    const first = blow(b, u, w, 'normal') / (1 + d.fattens * (d.top - 1));
    go(b, { warrior: seventh(b) });
    for (let i = 0; i < d.dazed; i++) {
      expect([has(u, 'broken'), u.tell?.text, plan(u), lit(b)], `${i + 1}번째 턴`).toEqual([true, d.down, 'idle', 0]);
      expect(blow(b, w, u, 'normal') / plain).toBeCloseTo(STATUSES.broken.takes);
      fresh(b);
      const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
      expect([damage(ev, u).length, prey(ev, u), lit(b)]).toEqual([1, [], 0]);
    }
    expect([has(u, 'broken'), u.tell?.text === d.down, blow(b, u, w, 'normal')]).toEqual([false, false, expect.closeTo(first)]);
    go(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(lit(b)).toBe(1);
  });

  it('한 턴에 일곱을 넘기면 남은 수는 켜지지 않고, 일어난 뒤에 다시 켤 수 있다', () => {
    const { b, u } = kindled(d.top - 1);
    quick(hero(b, 'warrior'));
    const ev = go(b, { warrior: seventh(b), rogue: cast(hero(b, 'rogue'), 'backstab', u), taoist: hit(u) });
    expect([all(ev, 'mobskill').filter((e) => e.skill === d.rain).length, lit(b)]).toEqual([1, 0]);
    for (let i = 0; i < d.dazed; i++) go(b, {});
    go(b, { rogue: cast(hero(b, 'rogue'), 'backstab', u) });
    expect(lit(b)).toBe(1);
  });

  it('마비된 왕에게도 마지막 별이 켜지면 별이 쏟아진다', () => {
    const { b, u } = kindled(d.top - 1);
    u.status.stun = 1;
    const ev = go(b, { warrior: seventh(b) });
    expect([damage(ev, u).includes(crash(u)), has(u, 'broken')]).toEqual([true, true]);
  });

  it('쏟아진 별에 쓰러진 왕에게는 별이 가려졌다거나 주저앉았다는 일이 뒤따르지 않는다', () => {
    const { b, u } = kindled(d.top - 1);
    u.hp = crash(u);
    const ev = go(b, { warrior: seventh(b) });
    const at = ev.findIndex((e) => e.t === 'down' && e.uid === u.uid);
    expect(at).toBeGreaterThan(0);
    expect(ev.slice(at + 1).filter((e) => 'uid' in e && e.uid === u.uid)).toEqual([]);
  });

  it('쏟아진 별에 왕이 쓰러지면 그 자리에서 이긴다', () => {
    const { b, u } = kindled(d.top - 1);
    u.hp = crash(u);
    quick(hero(b, 'warrior'));
    // 때린 것만으로는 쓰러지지 않게 약하게 친다
    Object.assign(hero(b, 'warrior'), { hp: 1_000 });
    const ev = go(b, { warrior: seventh(b), mage: hit(u) });
    expect([fell(ev, u), b.over, all(ev, 'act').some((e) => e.uid === 'mage'), marks(ev, 'broken')]).toEqual([true, 'win', false, []]);
  });

  it("명령판의 '새 별'은 실제로 별을 켜는 수에만 붙고, 켠 뒤에는 떨어진다", () => {
    for (const id of SKILL_IDS) {
      const { b, u } = sky();
      const x = hero(b, SKILLS[id].cls);
      const o = cast(x, id, u);
      if (id === 'mana') x.mp = 0;
      if (blockedBy(b, x, id)) continue;
      const tag = boon(b, x, o.stance, o.cmd);
      still(b, { [x.uid]: o });
      expect(tag, id).toBe(lit(b) > 0 ? '새 별' : undefined);
      if (tag) expect(boon(b, x, o.stance, o.cmd), id).toBeUndefined();
    }
  });
});

describe('고친 내역을 읽는 왕', () => {
  const d = rule('finalking', 'patch');
  const NOTES = d.notes.map((n) => n.id);
  const SEEDS = [1, 2, 3, 4, 5, 6, 7, 8];
  const open = (seed: number, heroes: ClassId[] = PARTY): Battle => hardy(tough(stage({ heroes, mobs: ['finalking'], boss: 'finalking', seed })));
  /** 자료의 배율로 적은 고친 내역 */
  const law = (id: NoteId, jobs: Pick<Law, 'gains' | 'loses'> = {}): Law => {
    const { up = 1, down = 1 } = d.notes.find((n) => n.id === id)!;
    return { id, up, down, ...jobs };
  };
  const JOB = law('job', { gains: 'mage', loses: 'warrior' });
  /** 이렇게 바뀐 채로 맞서는 싸움. 왕을 가만히 세우면 새로 읽지 않으므로 그대로 간다 */
  const under = (l: Law | null, heroes: ClassId[] = PARTY): Battle => Object.assign(hardy(court('finalking', heroes)), { law: l });
  const bugs = (b: Battle): number => foe(b).mem.gauge ?? 0;
  const spell = (b: Battle, cls: ClassId, skill: SkillId, stance: StanceId = 'normal'): Order => cast(hero(b, cls), skill, foe(b), 1, stance);
  const combo = (b: Battle, id: 'cross' | 'firedance' | 'flamesword' | 'stormcall', mate: ClassId, stance: StanceId = 'normal'): Order => {
    b.momentum = 100;
    return does({ kind: 'combo', combo: id, mate, target: foe(b).uid }, stance);
  };
  /** 왕이 이 사람을 그냥 때리는 턴 */
  const struck = (b: Battle, orders: Partial<Record<ClassId, Order>>, who: ClassId = 'warrior'): BattleEvent[] => {
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack', target: who } });
    return turn(b, orders);
  };

  describe('읽는 때', () => {
    it('첫 턴에 예고하고 읽고, 그 뒤로 셋째 턴마다 다시 읽는다', () => {
      for (const seed of SEEDS) {
        const b = open(seed);
        for (let r = 1; r <= 3 * d.every + 1; r++) {
          const reads = r % d.every === 1;
          expect([b.round, plan(foe(b)) === d.reads, foe(b).tell?.text === d.hint], `씨앗 ${seed}`).toEqual([r, reads, reads]);
          expect(used(turn(b), foe(b)).includes(d.reads)).toBe(reads);
        }
      }
    });

    it('읽은 턴까지는 전의 것이 통하고, 다음 턴부터 다음 내역까지 새것이 통한다', () => {
      for (const seed of SEEDS) {
        const b = open(seed);
        const laws: (NoteId | undefined)[] = [];
        for (let r = 1; r <= 3 * d.every + 1; r++) {
          laws.push(b.law?.id);
          turn(b);
        }
        const [first, second, third] = [laws[1], laws[1 + d.every], laws[1 + 2 * d.every]];
        const held = (id: NoteId | undefined): (NoteId | undefined)[] => new Array<NoteId | undefined>(d.every).fill(id);
        expect([first, second, third].every((x) => x !== undefined)).toBe(true);
        expect(laws, `씨앗 ${seed}`).toEqual([undefined, ...held(first), ...held(second), ...held(third)]);
      }
    });

    it('왕이 먼저 읽어도 그 턴에 뒤이어 치는 것에는 아직 전의 것이 통한다', () => {
      for (const seed of SEEDS) {
        const dealt = (old: Law | null): number => {
          const b = open(seed);
          b.law = old;
          quick(foe(b));
          const ev = turn(b, { warrior: hit(foe(b)) });
          expect([used(ev, foe(b)), bugs(b)]).toEqual([[d.reads], old ? 1 : 0]);
          return sum(damage(ev, foe(b)));
        };
        expect(near(dealt(law('basic')) / dealt(null), law('basic').up, 0.01), `씨앗 ${seed}`).toBe(true);
      }
    });

    it('읽은 턴이 끝날 때 무엇이 바뀌는지 말한다', () => {
      for (const seed of SEEDS) {
        const b = open(seed);
        const words = all(turn(b), 'say').filter((e) => e.uid === foe(b).uid).map((e) => e.text);
        expect(words).toHaveLength(1);
        expect(words[0]).toContain(d.notes.find((n) => n.id === b.law!.id)!.says);
      }
    });

    it('같은 것을 이어 내지 않고, 네 가지가 모두 나온다', () => {
      const met = new Set<NoteId>();
      for (const seed of SEEDS) {
        const b = open(seed);
        let last: NoteId | undefined;
        for (let i = 0; i < 8; i++) {
          turn(b);
          expect(b.law!.id, `씨앗 ${seed}, ${i + 1}번째`).not.toBe(last);
          last = b.law!.id;
          met.add(last);
          for (let k = 1; k < d.every; k++) turn(b);
        }
      }
      expect([...met].sort()).toEqual([...NOTES].sort());
    });

    it('점검을 마치고 처음 읽을 때도 되돌린 것을 이어 내지 않는다', () => {
      for (const seed of [...SEEDS, 9, 10, 11, 12]) {
        const b = open(seed);
        b.law = law('swap');
        foe(b).mem.gauge = d.bugs - 1;
        still(b, { warrior: hit(foe(b), 'guard') });
        for (let i = 0; i < d.maint; i++) turn(b);
        expect(plan(foe(b))).toBe(d.reads);
        turn(b);
        expect(b.law!.id, `씨앗 ${seed}`).not.toBe('swap');
      }
    });

    it('처음 읽으려는 턴에 마비되면 다음 턴에 읽는다', () => {
      const b = open(7);
      quick(hero(b, 'mage'));
      const ev = turn(b, { mage: spell(b, 'mage', 'shock') });
      expect([marks(ev, 'stun'), used(ev, foe(b)), b.law]).toEqual([[foe(b).uid], [], null]);
      expect(plan(foe(b))).toBe(d.reads);
      turn(b);
      expect(b.law).not.toBeNull();
    });

    it('다시 읽으려는 턴에 마비되면 전의 것이 한 턴 더 가고, 읽은 때부터 다시 센다', () => {
      for (const seed of SEEDS) {
        const b = open(seed);
        for (let r = 1; r <= d.every; r++) turn(b);
        const old = b.law!;
        expect(plan(foe(b))).toBe(d.reads);
        foe(b).status.stun = 1;
        turn(b);
        expect([b.law, plan(foe(b))], `씨앗 ${seed}`).toEqual([old, d.reads]);
        turn(b);
        expect(b.law!.id).not.toBe(old.id);
        for (let k = 1; k < d.every; k++) {
          expect(plan(foe(b))).not.toBe(d.reads);
          turn(b);
        }
        expect(plan(foe(b))).toBe(d.reads);
      }
    });

    it('이미 읽은 뒤에 마비되면 그대로 바뀐다', () => {
      const b = open(7);
      quick(foe(b));
      turn(b, { mage: spell(b, 'mage', 'shock') });
      expect(b.law).not.toBeNull();
    });
  });

  describe('느린 사람이 먼저', () => {
    /** 빠르기를 넉넉히 벌려 운으로 뒤집히지 않게 한다. 왕은 셋째다 */
    const spread = (l: Law | null): Battle => {
      const b = under(l);
      ([['warrior', 700], ['rogue', 500], ['mage', 200], ['taoist', 80]] as const).forEach(([cls, spd]) => (hero(b, cls).spd = spd));
      foe(b).spd = 350;
      return b;
    };
    const order = (ev: BattleEvent[]): string[] => all(ev, 'act').map((e) => e.uid);

    it('우리와 적이 움직이는 차례가 거꾸로다', () => {
      const line = ['warrior', 'rogue', 'e1', 'mage', 'taoist'];
      expect(order(struck(spread(null), {}))).toEqual(line);
      expect(order(struck(spread(law('slow')), {}))).toEqual([...line].reverse());
    });

    it('수비 자세가 먼저 움직이고 선공 자세가 나중에 움직인다', () => {
      const poses = (b: Battle): Partial<Record<ClassId, Order>> => ({ warrior: hit(foe(b), 'first'), rogue: hit(foe(b)), taoist: hit(foe(b), 'guard') });
      const plain = spread(null);
      expect(order(still(plain, poses(plain))).filter((x) => x !== 'mage')).toEqual(['warrior', 'rogue', 'taoist']);
      const b = spread(law('slow'));
      expect(order(still(b, poses(b))).filter((x) => x !== 'mage')).toEqual(['taoist', 'rogue', 'warrior']);
    });

    it('재빠른 기술과 합격기도 거꾸로라 나중에 나가고, 느려진 사람이 맨 먼저 움직인다', () => {
      const b = spread(law('slow'));
      hero(b, 'warrior').status.frost = 2;
      expect(order(still(b, { rogue: spell(b, 'rogue', 'hide'), warrior: hit(foe(b)) }))).toEqual(['warrior', 'taoist', 'mage', 'rogue']);
      const c = spread(law('slow'));
      expect(order(still(c, { warrior: combo(c, 'flamesword', 'mage') }))).toEqual(['taoist', 'rogue', 'warrior']);
    });
  });

  describe('바뀐 배율', () => {
    /** 같은 운으로 같은 일을 했을 때 이 적이나 사람이 다친 몫의 비. 고친 내역이 없을 때에 견준다 */
    const ratio = (b: Battle, l: Law, act: (c: Battle) => BattleEvent[], who: string): number => {
      const [was, now] = [null, l].map((x) => {
        const c = Object.assign(structuredClone(b), { law: x });
        // 피해가 작으면 반올림에 비가 흔들린다
        for (const u of living(c, 'ally')) u.atk = 5_000;
        return sum(damage(act(c), c.units.find((u) => u.uid === who)!));
      });
      return now! / was!;
    };

    it('맞바꾸면 맹공은 수비만큼, 수비는 맹공만큼 주고받는다. 우리도 적도 그렇고 다른 자세는 그대로다', () => {
      const b = under(law('swap'));
      const plain = under(null);
      const other: Record<StanceId, StanceId> = { normal: 'normal', assault: 'guard', guard: 'assault', first: 'first', counter: 'counter' };
      for (const pose of STANCE_IDS) {
        for (const [from, to] of [['warrior', 'e1'], ['e1', 'warrior']] as const) {
          const deals = (x: Battle, s: StanceId): number => blow(x, x.units.find((u) => u.uid === from)!, x.units.find((u) => u.uid === to)!, s);
          expect(deals(b, pose) / deals(b, 'normal'), `${from} ${pose} 주는`).toBeCloseTo(STANCES[other[pose]].deal);
          expect(deals(plain, pose) / deals(plain, 'normal')).toBeCloseTo(STANCES[pose].deal);
          const target = b.units.find((u) => u.uid === to)!;
          const calm = deals(b, 'normal');
          target.stance = pose;
          expect(deals(b, 'normal') / calm, `${to} ${pose} 받는`).toBeCloseTo(STANCES[other[pose]].take);
          target.stance = 'normal';
        }
      }
    });

    it('맞바꾸면 왕의 큰 기술을 맹공으로 받아 내고, 수비로는 더 아프게 맞는다', () => {
      const b = under(null, ['warrior', 'mage']);
      foe(b).atk = 3_000;
      const palm = (stance: StanceId) => (c: Battle): BattleEvent[] => {
        will(foe(c), 'bearpalm', 'warrior');
        return turn(c, { warrior: does({ kind: 'rest' }, stance) });
      };
      expect(near(ratio(b, law('swap'), palm('assault'), 'warrior'), STANCES.guard.take / STANCES.assault.take, 0.01)).toBe(true);
      expect(near(ratio(b, law('swap'), palm('guard'), 'warrior'), STANCES.assault.take / STANCES.guard.take, 0.01)).toBe(true);
      expect(ratio(b, law('swap'), palm('counter'), 'warrior')).toBe(1);
    });

    it('맞바꾼 동안에는 맹공으로 덜 맞은 것이 막아 낸 것으로 보인다', () => {
      const edge = (l: Law | null, stance: StanceId): string | undefined => {
        const b = under(l);
        foe(b).atk = 500;
        will(foe(b), 'bearpalm', 'warrior');
        return all(turn(b, { warrior: does({ kind: 'rest' }, stance) }), 'damage').find((e) => e.uid === 'warrior')!.edge;
      };
      expect([edge(null, 'guard'), edge(null, 'assault')]).toEqual(['guard', undefined]);
      expect([edge(law('swap'), 'guard'), edge(law('swap'), 'assault')]).toEqual([undefined, 'guard']);
    });

    it('맞바꾼 동안에는 맹공으로 받아 내야 기세가 더 찬다', () => {
      const roused = (l: Law | null, stance: StanceId): number => {
        const b = Object.assign(under(l), { momentum: 0 });
        will(foe(b), 'bearpalm', 'warrior');
        turn(b, { warrior: does({ kind: 'rest' }, stance) });
        return b.momentum;
      };
      const [braced, bare] = [roused(null, 'guard'), roused(null, 'assault')];
      expect(braced).toBeGreaterThan(bare);
      expect([roused(law('swap'), 'guard'), roused(law('swap'), 'assault')]).toEqual([bare, braced]);
    });

    it('맞바꿔도 수비가 늦게 움직이는 것은 그대로다', () => {
      const b = under(law('swap'), ['warrior', 'rogue']);
      const ev = still(b, { warrior: hit(foe(b), 'guard'), rogue: hit(foe(b), 'assault') });
      expect(all(ev, 'melee').map((e) => e.uid)).toEqual(['rogue', 'warrior']);
    });

    it('기본 공격은 오르고 기술은 내린다. 되받아치기는 기본 공격으로 친다', () => {
      const b = under(null);
      const { up, down } = law('basic');
      expect(near(ratio(b, law('basic'), (c) => still(c, { warrior: hit(foe(c)) }), 'e1'), up, 0.01)).toBe(true);
      expect(near(ratio(b, law('basic'), (c) => still(c, { mage: spell(c, 'mage', 'fire') }), 'e1'), down, 0.01)).toBe(true);
      expect(near(ratio(b, law('basic'), (c) => still(c, { mage: spell(c, 'mage', 'thunder') }), 'e1'), down, 0.01)).toBe(true);
      const back = (c: Battle): BattleEvent[] => {
        hero(c, 'warrior').status.taunt = 1;
        return struck(c, { warrior: hit(foe(c), 'counter') });
      };
      expect(near(ratio(b, law('basic'), back, 'e1'), up, 0.01)).toBe(true);
    });

    it('적의 기본 공격과 기술도 똑같이 오르내린다', () => {
      const b = under(null, ['warrior', 'mage']);
      foe(b).atk = 3_000;
      const { up, down } = law('basic');
      expect(near(ratio(b, law('basic'), (c) => struck(c, {}), 'warrior'), up, 0.01)).toBe(true);
      expect(near(ratio(b, law('basic'), (c) => turn(will(foe(c), 'partsrain') && c), 'mage'), down, 0.01)).toBe(true);
    });

    it('직업을 조정하면 오른 직업과 내린 직업만 달라지고, 나머지와 적은 그대로다', () => {
      const b = under(null);
      const want: Record<ClassId, number> = { warrior: JOB.down, rogue: 1, mage: JOB.up, taoist: 1 };
      for (const cls of PARTY) expect(near(ratio(b, JOB, (c) => still(c, { [cls]: hit(foe(c)) }), 'e1'), want[cls], 0.01), cls).toBe(true);
      expect(near(ratio(b, JOB, (c) => still(c, { mage: spell(c, 'mage', 'fire') }), 'e1'), JOB.up, 0.01)).toBe(true);
      foe(b).atk = 3_000;
      hero(b, 'warrior').status.taunt = 1;
      expect(ratio(b, JOB, (c) => struck(c, {}), 'warrior')).toBe(1);
    });

    it('독과 화상은 무엇이 바뀌어도 그대로다', () => {
      for (const s of ['poison', 'burn'] as const) for (const l of [...NOTES.filter((id) => id !== 'job').map((id) => law(id)), JOB]) {
        const b = under(l);
        Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 1_000 } });
        expect(damage(still(b), foe(b), s), `${s} ${l.id}`).toEqual([1_000]);
      }
    });

    it('예상 피해도 바뀐 세상을 따른다', () => {
      const laws = [law('slow'), law('swap'), law('basic'), JOB, law('job', { gains: 'warrior', loses: 'mage' })];
      const orders: Record<string, (b: Battle) => [ClassId, Order]> = {
        '맹공 기본 공격': (b) => ['warrior', hit(foe(b), 'assault')],
        '수비 기본 공격': (b) => ['warrior', hit(foe(b), 'guard')],
        기술: (b) => ['mage', spell(b, 'mage', 'fire')],
        '모두를 때리는 기술': (b) => ['mage', spell(b, 'mage', 'thunder', 'guard')],
        합격기: (b) => ['warrior', combo(b, 'cross', 'rogue')],
      };
      for (const l of laws) for (const [name, make] of Object.entries(orders)) {
        const b = under(l);
        const [cls, order] = make(b);
        const told = forecast(b, hero(b, cls), order)!;
        const dealt = sum(damage(still(b, { [cls]: order }), foe(b)));
        expect(near(dealt, told, 0.08), `${l.id} ${name}: ${told} ${dealt}`).toBe(true);
      }
    });

    it('반격의 예상 피해도 바뀐 세상을 따른다', () => {
      for (const l of [law('swap'), law('basic'), JOB]) {
        const b = under(l, ['warrior', 'mage']);
        const order = hit(foe(b), 'counter');
        const told = forecast(b, hero(b, 'warrior'), order)!;
        expect(near(sum(damage(struck(b, { warrior: order }), foe(b))), told, 0.08), l.id).toBe(true);
      }
    });
  });

  describe('직업 조정', () => {
    const drawn = (heroes: ClassId[], down: ClassId[] = []): Law[] =>
      Array.from({ length: 60 }, (_, i) => {
        const b = open(i + 1, heroes);
        for (const cls of down) hero(b, cls).hp = 0;
        turn(b);
        return b.law!;
      }).filter((l) => l.id === 'job');

    it('서 있는 직업 가운데 하나를 올리고 다른 하나를 내린다', () => {
      const list = drawn(PARTY, ['rogue']);
      expect(list.length).toBeGreaterThan(5);
      const stood = PARTY.filter((c) => c !== 'rogue').sort();
      expect([...new Set(list.map((l) => l.gains!))].sort()).toEqual(stood);
      expect([...new Set(list.map((l) => l.loses!))].sort()).toEqual(stood);
      expect(list.every((l) => l.gains !== l.loses)).toBe(true);
    });

    it('한 사람만 남았으면 그 사람만 오르고 내리는 직업은 없다', () => {
      const list = drawn(['mage', 'taoist'], ['mage']);
      expect(list.length).toBeGreaterThan(5);
      for (const l of list) expect([l.gains, l.loses]).toEqual(['taoist', undefined]);
      // 내릴 직업이 없다고 직업이 없는 적이 대신 내려가지 않는다
      const [b, plain] = [under(law('job', { gains: 'taoist' }), ['taoist']), under(null, ['taoist'])];
      const deals = (x: Battle, from: number, to: number): number => blow(x, x.units[from]!, x.units[to]!, 'normal');
      expect(deals(b, 0, 1) / deals(plain, 0, 1)).toBeCloseTo(law('job').up);
      expect(deals(b, 1, 0)).toBe(deals(plain, 1, 0));
    });

    it('무엇이 오르고 내리는지 말한다', () => {
      for (const seed of Array.from({ length: 30 }, (_, i) => i + 1)) {
        const b = open(seed, ['warrior', 'mage']);
        const text = all(turn(b), 'say').find((e) => e.uid === foe(b).uid)!.text;
        if (b.law!.id !== 'job') continue;
        const [up, down] = b.law!.gains === 'warrior' ? ['전사', '주술사'] : ['주술사', '전사'];
        expect(text).toMatch(new RegExp(`${up} 상향.*${down} 하향`));
      }
    });
  });

  describe('얼룩', () => {
    /** 고친 내역마다, 왕을 때린 뒤에 쌓여야 하는 얼룩의 수 */
    type Case = [name: string, n: number, act: (b: Battle) => BattleEvent[]];
    const swing = (who: ClassId, stance: StanceId): Case[2] => (b) => still(b, { [who]: hit(foe(b), stance) });
    const parry: Case[2] = (b) => {
      hero(b, 'warrior').status.taunt = 1;
      return struck(b, { warrior: hit(foe(b), 'counter') });
    };
    const check = (l: Law, cases: Case[]): void => {
      for (const [name, n, act] of cases) {
        const b = under(l);
        const ev = act(b);
        expect([damage(ev, foe(b)).length > 0, bugs(b)], `${l.id}: ${name}`).toEqual([true, n]);
      }
    };

    it('느린 사람이 먼저면 수비나 반격 자세로 때린 것만 쌓인다', () => {
      check(law('slow'), [
        ['수비 기본 공격', 1, swing('warrior', 'guard')], ['되받아치기', 1, parry], ['수비 기술', 1, (b) => still(b, { mage: spell(b, 'mage', 'fire', 'guard') })],
        ['반격 자세로 쓴 기술', 1, (b) => still(b, { mage: spell(b, 'mage', 'fire', 'counter') })],
        ['보통', 0, swing('warrior', 'normal')], ['맹공', 0, swing('warrior', 'assault')], ['선공', 0, swing('warrior', 'first')],
      ]);
    });

    it('맞바꿨으면 수비 자세로 때린 것만 쌓인다', () => {
      check(law('swap'), [
        ['수비 기본 공격', 1, swing('warrior', 'guard')], ['수비 기술', 1, (b) => still(b, { mage: spell(b, 'mage', 'thunder', 'guard') })],
        ['맹공', 0, swing('warrior', 'assault')], ['보통', 0, swing('warrior', 'normal')], ['되받아치기', 0, parry],
      ]);
    });

    it('기본 공격이 올랐으면 어느 자세든 기본 공격과 되받아치기가 쌓인다', () => {
      check(law('basic'), [
        ...STANCE_IDS.filter((s) => s !== 'counter').map((s): Case => [s, 1, swing('warrior', s)]), ['되받아치기', 1, parry],
        ['기술을 쓰고 되받아친 것', 1, (b) => {
          hero(b, 'warrior').status.taunt = 1;
          foe(b).spd = 1;
          return struck(b, { warrior: spell(b, 'warrior', 'quake', 'counter') });
        }],
      ]);
    });

    it('기본 공격이 올랐을 때 기술과 합격기로 때린 것은 쌓이지 않는다', () => {
      check(law('basic'), [
        ['맨 나중에 쓴 기술', 0, (b) => still(b, { mage: spell(b, 'mage', 'fire', 'guard') })],
        ['뒤에 다른 사람이 쉬는 기술', 0, (b) => still(b, { mage: spell(b, 'mage', 'fire', 'first') })],
        ['합격기', 0, (b) => still(b, { warrior: combo(b, 'cross', 'rogue') })],
      ]);
    });

    it('직업을 조정했으면 오른 직업이 때린 것만 쌓인다', () => {
      check(JOB, [
        ['오른 직업의 기본 공격', 1, swing('mage', 'normal')], ['오른 직업의 기술', 1, (b) => still(b, { mage: spell(b, 'mage', 'fire') })],
        ['내린 직업', 0, swing('warrior', 'normal')], ['다른 직업', 0, swing('rogue', 'normal')], ['내린 직업의 되받아치기', 0, parry],
      ]);
      check(law('job', { gains: 'warrior', loses: 'mage' }), [['오른 직업의 되받아치기', 1, parry]]);
    });

    it('합격기는 써먹은 사람마다 센다', () => {
      const cross = (stance: StanceId, mate: StanceId) => (b: Battle): BattleEvent[] => still(b, { warrior: combo(b, 'cross', 'rogue', stance), rogue: does({ kind: 'rest' }, mate) });
      check(law('slow'), [['둘 다 수비', 2, cross('guard', 'guard')], ['한 사람만 수비', 1, cross('normal', 'guard')], ['둘 다 보통', 0, cross('normal', 'normal')]]);
      check(law('swap'), [['둘 다 수비', 2, cross('guard', 'guard')], ['한 사람만 수비', 1, cross('guard', 'normal')]]);
      const jobs = (gains: ClassId): Law => law('job', { gains, loses: 'taoist' });
      check(jobs('warrior'), [['오른 직업이 부른 합격기', 1, cross('normal', 'normal')]]);
      check(jobs('rogue'), [['오른 직업이 따라나선 합격기', 1, cross('normal', 'normal')]]);
      check(jobs('mage'), [['오른 직업이 없는 합격기', 0, cross('normal', 'normal')]]);
    });

    /** 전사가 이렇게 치려 할 때 명령판에 붙는 표시와, 치고 나서 쌓인 얼룩 */
    const shown = (l: Law, make: (b: Battle) => Order): [string | undefined, number] => {
      const b = under(l);
      const order = make(b);
      const tag = boon(b, hero(b, 'warrior'), order.stance, order.cmd);
      still(b, { warrior: order });
      return [tag, bugs(b)];
    };
    const jobs = (gains: ClassId): Law => law('job', { gains, loses: 'taoist' });
    const pair = (b: Battle): Order => combo(b, 'cross', 'rogue');

    it('명령판의 표시는 실제로 쌓이는 수에 붙는다', () => {
      expect(shown(law('basic'), (b) => hit(foe(b)))).toEqual(['얼룩', 1]);
      expect(shown(law('swap'), (b) => hit(foe(b), 'guard'))).toEqual(['얼룩', 1]);
      expect(shown(law('swap'), (b) => hit(foe(b), 'assault'))).toEqual([undefined, 0]);
      expect(shown(law('slow'), (b) => hit(foe(b), 'first'))).toEqual([undefined, 0]);
      expect(shown(jobs('mage'), pair)).toEqual([undefined, 0]);
      expect(shown(jobs('warrior'), pair)).toEqual(['얼룩', 1]);
    });

    it('따라나설 사람이 써먹는 합격기에도 표시가 붙는다', () => {
      expect(shown(jobs('rogue'), pair)).toEqual(['얼룩', 1]);
    });

    it('한 사람이 한 턴에 여러 번 때려도 하나다', () => {
      check(law('slow'), [
        ['여러 번 때리는 기술', 1, (b) => still(b, { warrior: spell(b, 'warrior', 'double', 'guard') })],
        ['여러 번 터지는 합격기', 2, (b) => still(b, { rogue: combo(b, 'firedance', 'mage', 'guard'), mage: does({ kind: 'rest' }, 'guard') })],
        ['분신이 따라 친 것', 1, (b) => {
          hero(b, 'warrior').status.echo = 2;
          return still(b, { warrior: hit(foe(b), 'guard') });
        }],
        ['기술을 쓰고 되받아친 것', 1, (b) => {
          hero(b, 'warrior').status.taunt = 1;
          foe(b).spd = 1;
          const ev = struck(b, { warrior: spell(b, 'warrior', 'quake', 'counter') });
          expect(damage(ev, foe(b))).toHaveLength(2);
          return ev;
        }],
      ]);
      // 다음 턴에는 다시 쌓인다
      const b = under(law('slow'));
      for (const n of [1, 2, 3]) {
        still(b, { warrior: hit(foe(b), 'guard') });
        expect(bugs(b)).toBe(n);
      }
    });

    it('독과 화상, 별똥별은 때린 것으로 세지 않는다', () => {
      for (const l of [law('slow'), law('swap'), law('basic'), JOB]) {
        const b = under(l);
        Object.assign(foe(b), { status: { poison: 5, burn: 5 }, sting: { poison: 1_000, burn: 1_000 } });
        still(b, { mage: spell(b, 'mage', 'meteor', 'guard') });
        const ev = still(b, { mage: does({ kind: 'rest' }, 'guard') });
        expect([damage(ev, foe(b), 'skill').length, bugs(b)], l.id).toEqual([1, 0]);
      }
    });

    it('때리지 않거나, 아직 아무것도 고치지 않았으면 쌓이지 않는다', () => {
      const b = under(law('slow'));
      still(b, { warrior: does({ kind: 'rest' }, 'guard'), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior'), 1, 'guard') });
      expect(bugs(b)).toBe(0);
      const c = under(null);
      still(c, { warrior: hit(foe(c), 'guard') });
      expect(bugs(c)).toBe(0);
    });

    it('왕이 마비되어 있어도, 천벌로 무너져 있어도 쌓인다', () => {
      for (const s of ['stun', 'broken'] as const) {
        const b = under(law('swap'));
        foe(b).status[s] = 2;
        still(b, { warrior: hit(foe(b), 'guard') });
        expect(bugs(b), s).toBe(1);
      }
    });

    it('내역이 바뀌어도 쌓인 얼룩은 남는다', () => {
      const b = open(7);
      b.law = law('swap');
      turn(b, { warrior: hit(foe(b), 'guard') });
      expect([b.law!.id !== 'swap', bugs(b)]).toEqual([true, 1]);
    });
  });

  describe('종이를 가는 동안', () => {
    /** 하나만 더 쌓이면 점검에 들어가는 싸움 */
    const brink = (l: Law, heroes: ClassId[] = PARTY): Battle => {
      const b = under(l, heroes);
      foe(b).mem.gauge = d.bugs - 1;
      return b;
    };

    it('다섯이 쌓이는 그 자리에서 무너지고, 고친 것이 곧바로 되돌아간다', () => {
      const after = (l: Law | null): number => {
        const b = brink(l ?? law('basic'));
        if (!l) b.law = null;
        quick(hero(b, 'warrior'));
        const ev = still(b, { warrior: hit(foe(b)), mage: spell(b, 'mage', 'fire', 'guard') });
        expect([marks(ev, 'broken'), b.law]).toEqual([l ? [foe(b).uid] : [], null]);
        return damage(ev, foe(b), 'skill')[0]!;
      };
      // 뒤에 친 기술은 하향이 풀린 채 무너진 틈으로 들어간다
      expect(near(after(law('basic')) / after(null), STATUSES.broken.takes, 0.01)).toBe(true);
    });

    it('적힌 턴만큼 아무것도 하지 않고, 일어난 턴에 눈금이 비어 다시 읽는다', () => {
      for (const seed of SEEDS) {
        const b = open(seed);
        b.law = law('swap');
        foe(b).mem.gauge = d.bugs - 1;
        turn(b, { warrior: hit(quick(foe(b)), 'guard') });
        for (let i = 0; i < d.maint; i++) {
          expect([has(foe(b), 'broken'), foe(b).tell?.text, b.law], `씨앗 ${seed}, ${i + 1}번째 턴`).toEqual([true, d.down, null]);
          const ev = turn(b, { rogue: hit(foe(b), 'guard') });
          expect([used(ev, foe(b)), prey(ev, foe(b)), damage(ev, foe(b)).length]).toEqual([[], [], 1]);
        }
        expect([has(foe(b), 'broken'), bugs(b), plan(foe(b)), foe(b).tell?.text]).toEqual([false, 0, d.reads, d.hint]);
        turn(b);
        expect(b.law).not.toBeNull();
      }
    });

    it('왕이 읽으려던 턴에 먼저 다섯을 채우면 읽지 못한다', () => {
      const b = open(7);
      b.law = law('basic');
      foe(b).mem.gauge = d.bugs - 1;
      quick(hero(b, 'rogue'));
      expect(plan(foe(b))).toBe(d.reads);
      const ev = turn(b, { rogue: hit(foe(b)) });
      expect([used(ev, foe(b)), b.law, foe(b).tell?.text]).toEqual([[], null, d.down]);
    });

    it('읽은 뒤에 다섯을 채우면 그 내역도 없던 일이 된다', () => {
      const b = open(7);
      b.law = law('swap');
      foe(b).mem.gauge = d.bugs - 1;
      quick(foe(b));
      const ev = turn(b, { rogue: hit(foe(b), 'guard') });
      expect([used(ev, foe(b)), b.law, foe(b).tell?.text]).toEqual([[d.reads], null, d.down]);
    });

    it('합격기로 둘이 한꺼번에 채워도 다섯에서 멈춘다', () => {
      const b = brink(law('slow'));
      const ev = still(b, { warrior: combo(b, 'cross', 'rogue', 'guard'), rogue: does({ kind: 'rest' }, 'guard') });
      expect(all(ev, 'gauge').map((e) => e.now)).toEqual([d.bugs]);
      expect(marks(ev, 'broken')).toEqual([foe(b).uid]);
    });

    it('되받아쳐서 다섯을 채워도 무너진다', () => {
      const b = brink(law('slow'), ['warrior', 'mage']);
      const ev = struck(b, { warrior: hit(foe(b), 'counter') });
      expect([marks(ev, 'broken'), b.law]).toEqual([[foe(b).uid], null]);
    });

    it('그 한 대에 왕이 쓰러지면 점검 없이 이긴다', () => {
      const b = brink(law('swap'));
      foe(b).hp = 1;
      const ev = still(b, { warrior: hit(foe(b), 'guard') });
      expect([fell(ev, foe(b)), marks(ev, 'broken'), b.over]).toEqual([true, [], 'win']);
    });

    it('읽어 준 대로 써먹으면 한 턴에 써먹은 사람 수만큼 쌓이고, 다 차면 점검에 들어간다', () => {
      const use = (b: Battle): [number, Partial<Record<ClassId, Order>>] => {
        const f = foe(b);
        const four = (stance: StanceId): Partial<Record<ClassId, Order>> => Object.fromEntries(PARTY.map((c) => [c, hit(f, stance)]));
        if (!b.law) return [0, four('normal')];
        return b.law.id === 'job' ? [1, four('normal')] : b.law.id === 'basic' ? [PARTY.length, four('assault')] : [PARTY.length, four('guard')];
      };
      for (const seed of SEEDS) {
        const b = open(seed);
        let falls = 0;
        for (let r = 0; r < 24; r++) {
          const was = bugs(b);
          const down = foe(b).tell?.text === d.down;
          const [n, orders] = use(b);
          const ev = turn(b, orders);
          const slumped = marks(ev, 'broken').length > 0;
          // 무너져 있는 동안에는 눈금이 찬 채로 남아 있다
          expect(slumped, `씨앗 ${seed}, ${r + 1}턴`).toBe(!down && was + n >= d.bugs);
          if (slumped) falls += 1;
          else if (!down) expect(bugs(b)).toBe(was + n);
        }
        expect(falls).toBeGreaterThan(1);
      }
    });
  });
});
