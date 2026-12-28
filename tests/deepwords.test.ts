import { describe, expect, it } from 'vitest';
import type { Orders } from '../src/core/ai/foresee';
import { look } from '../src/core/ai/view';
import { FULL, blockedBy, forecast, has, living, turnOf } from '../src/core/battle';
import { makeRng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, Command, DenMob, Order, StanceId, Unit } from '../src/core/types';
import { CHARMS } from '../src/data/gear';
import { ITEMS } from '../src/data/items';
import { MOBS } from '../src/data/mobs';
import { COMBO_IDS, COMBOS, SKILL_IDS, SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { dialOf } from '../src/ui/BossBar';
import { advice, boon, breaks, readNature, readStance, rebuff, thwarted, urge, wishes } from '../src/ui/advice';
import { beastEntry } from '../src/ui/guide/beasts';
import { arrange, isHit } from '../src/view/battle/order';
import { all, cast, court, damage, does, foe, foes, frail, hardy, hero, hit, marks, PARTY, pit, plan, prey, quick, REST, rule, said, still, turn, used } from './kit';

// 호랑이굴 깊은 층의 귀띔과 예고와 막대가 말하는 대로 되는지, 말한 대로 싸워 보고 확인한다

type Blow = Extract<Command, { kind: 'attack' | 'skill' | 'combo' }>;

describe('종이 호랑이의 글', () => {
  const d = rule('papertiger', 'boast');
  const wait = (f: Unit): Order => hit(f, 'counter');
  /** 겁내지도 때리지도 않고 한 턴을 보낸다 */
  const idle = (b: Battle, more: Orders = {}): BattleEvent[] => turn(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, wait(foe(b))])), ...more });
  const open = (seed = 7): { b: Battle; f: Unit } => {
    const b = hardy(court('papertiger', PARTY));
    b.rng = makeRng(seed);
    return { b, f: foe(b) };
  };
  const read = (b: Battle, cls: ClassId = 'warrior', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  const bluffs = (f: Unit): boolean => d.bluffs.includes(f.tell?.text ?? '');
  /** 앞의 턴까지 똑같고, 이번 턴에만 하나는 척하고 하나는 정말 덮치는 두 싸움 */
  const twins = (late: boolean, more: (b: Battle) => Orders = () => ({})): [Battle, Battle] => {
    const { b } = open();
    if (late) {
      idle(b);
      idle(b);
    }
    const cut = Array.from({ length: 40 }, (_, i) => {
      const c = structuredClone(b);
      c.rng = makeRng(i + 1);
      idle(c, more(c));
      return c;
    });
    const pick = (sham: boolean): Battle => cut.find((c) => bluffs(foe(c)) === sham)!;
    return [pick(true), pick(false)];
  };

  it.each([1, 2, 3, 4])('척하는 말이 뜬 턴에는 아무도 때리지 않고, 나머지 말이 뜬 턴에는 반드시 덮친다(씨앗 %i)', (seed) => {
    const { b, f } = open(seed);
    for (let i = 0; i < 24; i++) {
      const says = f.tell!.text;
      const down = has(f, 'broken');
      const ev = idle(b);
      if (down) expect([says, used(ev, f)]).toEqual([d.down, []]);
      else expect([d.real.includes(says), d.bluffs.includes(says)]).toEqual([used(ev, f).length > 0, used(ev, f).length === 0]);
    }
  });

  it.each([false, true])('척하는 턴과 덮치는 턴의 귀띔과 막대와 단추의 표시가 똑같다(뒤쪽 턴 %s)', (late) => {
    const [sham, real] = twins(late).map((b) => {
      const f = foe(b);
      return PARTY.map((c) => {
        const u = hero(b, c);
        const cmds: Blow[] = [{ kind: 'attack', target: f.uid }, ...u.slots.map((skill) => ({ kind: 'skill', skill, target: f.uid }) as const)];
        return {
          says: [read(b, c), advice(b, u, true), readStance(b, u, f), readNature(b, f, u), breaks(b, f)],
          marks: [urge(b, u), dialOf(f), f.tell!.tone, ...cmds.flatMap((cmd) => [boon(b, u, 'normal', cmd), rebuff(b, u, { stance: 'normal', cmd }), thwarted(b, u, 'normal', cmd, f)])],
        };
      });
    });
    expect(sham).toEqual(real);
  });

  it('척하는 턴에 더 들어가는 몫은 예상 피해에 그대로 보인다', () => {
    const [sham, real] = twins(true).map((b) => PARTY.map((c) => forecast(b, hero(b, c), hit(foe(b)))!));
    sham!.forEach((n, i) => expect(n / real![i]!, PARTY[i]).toBeCloseTo(d.open, 1));
  });

  it('천벌로 무너져 있어도, 척하는 턴인지를 귀띔이 말해 버리지 않는다', () => {
    const [sham, real] = twins(true, (b) => ({ taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) })).map((b) => {
      expect(has(foe(b), 'broken')).toBe(true);
      return read(b);
    });
    expect(sham).toBe(real);
  });

  it('척만 하는 턴에 아무도 겁내지 않으면 말한 칸만큼 풀이 죽고, 한 사람이라도 쉬면 죽지 않는다', () => {
    const [b] = twins(true);
    const f = foe(b);
    f.mem.gauge = d.droops + 1;
    const [, now, by] = /(\d)칸 빳빳하다.*않으면 (\d)칸 풀이 죽는다/.exec(read(b))!.map(Number);
    expect(dialOf(f)).toEqual({ name: '빳빳함', now, most: d.most, hot: true });
    const after = (more: Orders): number => {
      const c = structuredClone(b);
      idle(c, more);
      return dialOf(foe(c))!.now;
    };
    expect(after({})).toBe(now! - by!);
    expect(after({ mage: REST })).toBeGreaterThanOrEqual(now!);
  });

  it('불로 그슬리면 말한 칸만큼 오그라든다', () => {
    const [, b] = twins(true);
    const f = foe(b);
    const m = quick(hero(b, 'mage'));
    m.slots = ['fire'];
    const [, now, by] = /(\d)칸 빳빳하다. 화염부로 그슬리면 (\d)칸 오그라든다/.exec(read(b, 'mage'))!.map(Number);
    idle(b, { mage: cast(m, 'fire', f) });
    expect(dialOf(f)!.now).toBe(now! - by!);
  });

  it('막대가 이미 가득 찼으면, 겁을 내도 더 빳빳해진다고 하지 않는다', () => {
    const b = Array.from({ length: 20 }, (_, i) => {
      const c = hardy(court('papertiger', PARTY));
      c.rng = makeRng(i + 1);
      foe(c).mem.gauge = d.most;
      idle(c);
      foe(c).mem.gauge = d.most;
      return c;
    }).find((c) => bluffs(foe(c)))!;
    const text = read(b);
    const ev = idle(b, { mage: REST });
    expect(dialOf(foe(b))!.now).toBe(d.most);
    expect([text.includes('더 빳빳해진다'), said(ev).includes('빳빳해진다')]).toEqual([false, false]);
  });

  it('다 구겨지면 무너졌다고 하고, 그동안에는 정말 아무것도 하지 않는다', () => {
    const [b] = twins(true);
    const f = foe(b);
    f.mem.gauge = 1;
    idle(b);
    for (let i = 0; i < d.flat; i++) {
      expect([f.tell?.text, read(b).startsWith('종이 호랑이가 무너졌다. ')]).toEqual([d.down, true]);
      expect(used(idle(b), f)).toEqual([]);
    }
    expect(dialOf(f)!.now).toBe(d.rests);
    expect(has(f, 'broken')).toBe(false);
  });
});

describe('산군의 글', () => {
  const d = rule('sangun', 'guises');
  const [FIRE, CURSE, CLOCK, PAPER] = d.masks.map((_, i) => i) as [number, number, number, number];
  /** 둔갑할 때마다 몸이 새로 만들어지므로, 턴마다 얌전하게 되돌린다 */
  const tame = (b: Battle): Unit => Object.assign(foe(b), { atk: 1, evade: 0, crit: 0 });
  const pass = (b: Battle, more: Orders = {}): BattleEvent[] => {
    tame(b);
    // 쉬면 규칙에 걸리고, 반격 자세로 기다리면 왕이 되받아 맞는다
    b.bag.meat = PARTY.length;
    const ev = turn(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, does({ kind: 'item', item: 'meat', target: u.uid })])), ...more });
    tame(b);
    // 겁이나 화상이 남아 있으면 귀띔이 그것부터 말한다
    for (const u of living(b, 'ally')) u.status = has(u, 'hexed') ? { hexed: u.status.hexed } : {};
    return ev;
  };
  /** 이만큼 둔갑한 싸움. 다섯 번이면 제 모습이다 */
  const turned = (n: number): { b: Battle; f: Unit } => {
    const b = hardy(court('sangun', PARTY, { hp: 200_000 }));
    // 기계 호랑이는 먼저 움직이면 기름칠로 체력을 채운다
    quick(hero(b, 'warrior'));
    for (let i = 0; i < n; i++) {
      const f = foe(b);
      if (f.mem.stage) f.hp = f.mem.brink! + 1;
      const { stage = 0 } = f.mem;
      pass(b, { warrior: hit(f) });
      expect(foe(b).mem.stage).toBe(stage + 1);
    }
    return { b, f: foe(b) };
  };
  /** 제 모습으로 이 그림자를 두른 턴 */
  const cloaked = (i: number): { b: Battle; f: Unit } => {
    const { b, f } = turned(d.masks.length + 1);
    for (let n = 0; f.tell?.text !== d.masks[i]!.says; n++) {
      if (n > 8) throw new Error('기다리던 그림자가 오지 않는다');
      // 종이 그림자가 저절로 벗겨지지 않게 한 사람은 수비한다
      pass(b, { warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }, 'guard') });
    }
    return { b, f };
  };
  const read = (b: Battle, cls: ClassId = 'warrior', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  /** 이렇게 하면 두르고 있던 그림자가 벗겨지는지. 벗겨졌으면 그 턴에는 때리지 않아야 한다 */
  const strips = (b: Battle, more: Orders): boolean => {
    const c = structuredClone(b);
    const was = dialOf(foe(c))!.now;
    const ev = pass(c, more);
    const off = dialOf(foe(c))!.now === was - 1;
    expect(prey(ev, foe(c)).length === 0).toBe(off);
    return off;
  };
  const num = (re: RegExp, text: string): number => Number(re.exec(text)![1]);
  const SHY = '그림자를 빼앗겨 이번 턴은 주춤한다. 마음껏 때린다';

  it('첫 턴에는 건드리는 순간 둔갑한다고 하고, 정말 그렇다. 먼저 걸어 둔 것은 벗겨진다', () => {
    const b = hardy(court('sangun', PARTY, { hp: 200_000 }));
    expect([foe(b).tell?.text, dialOf(foe(b))]).toEqual([d.gaze, null]);
    expect(read(b)).toBe('지켜보기만 한다. 건드리는 순간 둔갑한다. 거는 기술은 둔갑한 뒤로 아낀다');
    quick(hero(b, 'taoist'));
    const ev = pass(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)), warrior: hit(foe(b)) });
    expect(marks(ev, 'curse')).toEqual([foe(b).uid]);
    expect([foe(b).mob, has(foe(b), 'curse'), prey(ev, foe(b))]).toEqual([d.masks[0]!.id, false, []]);
  });

  it('앞사람이 건드리기로 했으면, 아직 모습을 감추고 있다고 하지 않는다', () => {
    const b = hardy(court('sangun', PARTY, { hp: 200_000 }));
    quick(hero(b, 'rogue'));
    expect(read(b, 'warrior', { rogue: hit(foe(b)) })).not.toContain('감추고 있다');
  });

  it.each([1, 2, 3, 4])('%i번째 모습에서 말한 만큼 때리면 다음 모습이 되고, 하나 모자라면 되지 않는다', (n) => {
    const { b, f } = turned(n);
    const order = { warrior: hit(f) };
    f.hp = f.maxHp;
    const [dealt] = damage(pass(structuredClone(b), order), f);
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const g = foe(c);
      g.hp = g.mem.brink! + dealt! + short;
      g.status.curse = 5;
      const g0 = structuredClone(c);
      delete foe(g0).status.curse;
      expect(num(n < 4 ? /^(\d+)만큼 더 때리면 다음 모습이 된다/ : /^(\d+)만큼 더 때리면 제 모습을 드러낸다/, read(g0))).toBe(dealt! + short);
      const ev = pass(g0, order);
      expect([foe(g0).mem.stage! - g.mem.stage!, all(ev, 'become').length], `${short}만큼 모자람`).toEqual(short === 0 ? [1, 1] : [0, 0]);
      if (short === 0) {
        pass(c, order);
        expect(has(foe(c), 'curse')).toBe(false);
      }
    }
  });

  it('기계 호랑이의 다음 칸을 빼는 데 드는 만큼이 둔갑할 때까지 남은 체력보다 많으면, 빠진다고 하지 않는다', () => {
    const { b, f } = turned(CLOCK + 1);
    f.hp = Math.ceil(f.mem.brink! + f.maxHp * 0.07);
    const needs = Number(/(\d+)만큼[^.]*그 칸이 빠진다/.exec(read(b))?.[1] ?? 0);
    expect(needs).toBeLessThanOrEqual(f.hp - f.mem.brink!);
  });

  it('말한 것보다 훨씬 세게 때리면, 피해의 운이 어떻든 다음 모습이 된다', () => {
    const { b, f } = turned(1);
    const room = Math.round(f.maxHp * 0.05);
    f.hp = f.mem.brink! + room;
    expect(num(/^(\d+)만큼 더 때리면/, read(b))).toBe(room);
    hero(b, 'warrior').atk = 9_999_999;
    const after = Array.from({ length: 20 }, (_, i) => {
      const c = structuredClone(b);
      c.rng = makeRng(i + 1);
      pass(c, { warrior: hit(f) });
      return foe(c).mem.stage;
    });
    expect(after).toEqual(after.map(() => 2));
  });

  it('불 그림자: 말한 수의 사람이 쉬면 꺼지고, 하나 모자라면 꺼지지 않는다', () => {
    const { b, f } = cloaked(FIRE);
    hero(b, 'mage').slots = ['fire'];
    const n = num(/^불 그림자를 둘렀다. (\d)명이 쉬면 꺼져서 벗겨진다. 못 벗기면 불바다가 모두를 덮친다$/, read(b));
    const resters = (k: number): Orders => Object.fromEntries(PARTY.slice(0, k).map((c) => [c, REST]));
    expect([strips(b, resters(n)), strips(b, resters(n - 1))]).toEqual([true, false]);
    // 앞사람이 쉬기로 한 몫은 뺀다
    expect(num(/(\d)명이 쉬면/, read(b, 'taoist', resters(1)))).toBe(n - 1);
    expect(read(b, 'taoist', resters(n))).toBe(SHY);
    expect(dialOf(f)).toEqual({ name: '그림자', now: d.masks.length, most: d.masks.length });
  });

  it('불 그림자: 얼음 기술이 있는 사람에게는 그것을 쓰라고 하고, 혼자 써도 꺼진다', () => {
    const { b, f } = cloaked(FIRE);
    const m = hero(b, 'mage');
    m.slots = ['frost'];
    expect(read(b, 'mage')).toBe(`불 그림자를 둘렀다. 왕이 움직이기 전에 ${SKILLS.frost.name}을 쓰면 불이 꺼져 벗겨진다`);
    expect([strips(b, { mage: cast(m, 'frost', f) }), strips(b, { mage: hit(f) })]).toEqual([true, false]);
  });

  it('불 그림자: 쉴 사람이 모자라면, 벗길 수 없는 수를 말하지 않는다', () => {
    const { b } = cloaked(FIRE);
    for (const c of PARTY.slice(1)) hero(b, c).hp = 0;
    expect(strips(b, { warrior: REST })).toBe(false);
    expect(Number(/(\d)명이 쉬면/.exec(read(b))?.[1] ?? 0)).toBeLessThanOrEqual(1);
  });

  it('저주 그림자: 말한 그 사람이 쉬거나 씻기면 벗겨지고, 다른 사람이 쉬어서는 벗겨지지 않는다', () => {
    const { b, f } = cloaked(CURSE);
    const who = hero(b, f.tell!.target as ClassId);
    expect(has(who, 'hexed')).toBe(true);
    for (const c of PARTY) expect(read(b, c)).toContain(`저주에 걸린 ${c === who.uid ? '내가' : who.name}`);
    const other = PARTY.find((c) => c !== who.uid && c !== 'taoist')!;
    b.momentum = FULL;
    const washers: Orders[] = [
      { [who.uid]: REST },
      { taoist: cast(hero(b, 'taoist'), 'purify', who) },
      { [other]: does({ kind: 'item', item: 'talisman', target: who.uid }) },
      { rogue: does({ kind: 'combo', combo: 'lifeline', mate: 'taoist', target: who.uid }) },
    ];
    expect(washers.map((o) => strips(b, o))).toEqual([true, true, true, true]);
    for (const name of [SKILLS.purify.name, ITEMS.talisman.name, COMBOS.lifeline.name]) expect(read(b)).toContain(name);
    expect(strips(b, { [other]: REST })).toBe(false);
    expect(read(b, other, { [who.uid]: REST })).toBe(SHY);
  });

  it('저주 그림자: 저주에 걸린 사람이 주인공이어도 동료에게 주는 글의 조사가 맞다', () => {
    const { b, f } = cloaked(CURSE);
    const who = hero(b, f.tell!.target as ClassId);
    // 이름을 짓지 않은 주인공의 이름이다
    who.name = '나';
    const other = PARTY.find((c) => c !== who.uid)!;
    expect(read(b, other)).not.toContain('나가');
  });

  it('태엽 그림자: 말한 만큼 때리면 멎고, 하나 모자라면 멎지 않는다', () => {
    const { b, f } = cloaked(CLOCK);
    const w = hero(b, 'warrior');
    w.slots = ['quake'];
    const order = { warrior: hit(f) };
    const [dealt] = damage(pass(structuredClone(b), order), f);
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      foe(c).mem.struck = Math.ceil(f.maxHp * d.jams) - dealt! - short;
      expect(num(/모두 (\d+)만큼 때리면 벗겨진다/, read(c))).toBe(dealt! + short);
      expect(strips(c, order), `${short}만큼 모자람`).toBe(short === 0);
    }
  });

  it('태엽 그림자: 앞사람이 때리기로 한 만큼은 빼고 말한다', () => {
    const { b, f } = cloaked(CLOCK);
    const given = { rogue: hit(f) };
    const told = (text: string): number => num(/모두 (\d+)만큼/, text);
    expect(told(read(b)) - told(read(b, 'warrior', given))).toBeCloseTo(forecast(b, hero(b, 'rogue'), hit(f))!, -1);
  });

  it.each([['mage', 'thunder'], ['taoist', 'judge']] as const)('태엽 그림자: %s에게는 번개로 치라고 하고, 치면 벗겨진다. 마비로는 벗겨지지 않는다', (cls, skill) => {
    const { b, f } = cloaked(CLOCK);
    hero(b, cls).slots = [skill];
    expect(read(b, cls)).toMatch(new RegExp(`왕이 움직이기 전에 ${SKILLS[skill].name}(으)?로 치면 멎어서 벗겨진다$`));
    expect(strips(b, { [cls]: cast(hero(b, cls), skill, f) })).toBe(true);
    hero(b, 'mage').slots = ['shock'];
    expect(read(b, 'mage')).not.toContain(SKILLS.shock.name);
  });

  it('종이 그림자: 아무도 겁내지 않으면 벗겨지고, 한 사람이라도 수비하거나 쉬면 벗겨지지 않는다', () => {
    const { b, f } = cloaked(PAPER);
    expect(read(b)).toBe('종이 그림자를 둘렀다. 왕이 움직일 때까지 아무도 수비하거나 쉬지 않으면 벗겨진다');
    expect([strips(b, {}), strips(b, { mage: REST }), strips(b, { mage: hit(f, 'guard') })]).toEqual([true, false, false]);
  });

  it('종이 그림자: 왕을 굳히기로 했을 때에도 귀띔대로 된다', () => {
    const { b, f } = cloaked(PAPER);
    const given = { mage: cast(quick(hero(b, 'mage')), 'shock', f) };
    const says = read(b, 'warrior', given).includes('쉬지 않으면 벗겨진다');
    const was = dialOf(f)!.now;
    pass(b, given);
    expect(dialOf(f)!.now === was - 1).toBe(says);
  });

  it('그림자를 벗긴 다음 턴에는 그림자 이야기를 하지 않고, 왕은 제 기술로 친다', () => {
    const { b, f } = cloaked(PAPER);
    pass(b);
    expect([read(b), dialOf(f)!.now]).toEqual(['', d.masks.length - 1]);
    const ways = [...Object.keys(d.moves), 'attack'];
    expect(ways).toContain(plan(f));
    pass(b);
    expect(d.masks.map((m) => m.says)).toContain(f.tell?.text);
  });

  it('넷을 다 벗기면 무너졌다고 하고, 앞사람이 마지막 것을 벗기기로 했어도 그렇게 말한다', () => {
    const { b, f } = cloaked(PAPER);
    // 앞의 둘은 이미 벗겼다고 친다
    Object.assign(f.mem, { cloaks: 2 ** FIRE + 2 ** PAPER, gauge: 2 });
    pass(b);
    pass(b);
    expect([f.tell?.text, dialOf(f)!.now]).toEqual([d.masks[FIRE]!.says, 1]);
    const given = { warrior: REST, rogue: REST };
    quick(hero(b, 'warrior'));
    quick(hero(b, 'rogue'));
    expect(read(b, 'taoist', given)).toContain('산군이 무너졌다');
    pass(b, given);
    for (let i = 0; i < d.sits; i++) {
      expect([f.tell?.text, read(b).startsWith('산군이 무너졌다. '), dialOf(f)!.now]).toEqual([d.down, true, 0]);
      expect(prey(pass(b), f)).toEqual([]);
    }
    expect(dialOf(f)!.now).toBe(d.masks.length);
  });
});

describe('접어 둔 방 몹의 글', () => {
  const quiet = (mobs: DenMob[], heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const read = (b: Battle, cls: ClassId = 'mage', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  const wait = (f: Unit): Order => hit(f, 'counter');
  const pass = (b: Battle, more: Orders): BattleEvent[] => still(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, wait(foe(b))])), ...more });
  const heals = (ev: BattleEvent[]): boolean => all(ev, 'quirk').some((e) => e.trait === 'wish');
  const name = (mob: DenMob): string => MOBS[mob].name;

  it.each([1, 2, 3, 4])('%i대만 더 치면 낫는다고 하면 그만큼 쳐야 낫고, 하나 모자라면 낫지 않는다', (left) => {
    const b = quiet(['ddakji', 'foldcrane']);
    const crane = foe(b, 1);
    crane.mem.folds = TRAITS.wish.hits - left;
    const n = Number(/(\d)대만 더 치면 적이 모두 낫는다/.exec(readNature(b, crane)!)![1]);
    expect(read(b)).toContain(`작은 학을 ${crane.mem.folds}마리 접었다. ${n}대만 더 치면 적이 모두 낫는다`);
    const strike = (k: number): Orders => Object.fromEntries(PARTY.slice(0, k).map((c) => [c, hit(foe(b))]));
    const tried = (k: number): boolean => {
      const c = structuredClone(b);
      for (const f of foes(c)) f.hp = f.maxHp / 2 - 1;
      const ev = pass(c, strike(k));
      expect(all(ev, 'heal').filter((e) => e.uid.startsWith('e')).length).toBe(heals(ev) ? 2 : 0);
      return heals(ev);
    };
    expect([tried(n), tried(n - 1)]).toEqual([true, false]);
  });

  it.each(PARTY)('%s: 어느 수로 몇 마리째에 치든, 소원이 이루어진다고 한 때에만 적이 낫는다', (cls) => {
    const wrong: string[] = [];
    let warned = 0;
    for (const own of [undefined, 'echo', 'double'] as const) for (const id of [null, ...SKILL_IDS.filter((x) => SKILLS[x].cls === cls && !SKILLS[x].later)]) for (let folds = TRAITS.wish.hits - 6; folds < TRAITS.wish.hits; folds++) {
      const b = quiet(['ddakji', 'foldcrane', 'cupphone']);
      foe(b, 1).mem.folds = folds;
      const u = hero(b, cls);
      if (own) u.status[own] = 3;
      u.mp = u.maxMp * 0.9;
      const to = id && ['ally', 'self', 'allies', 'fallen'].includes(SKILLS[id].target) ? u : foe(b);
      const order = id ? cast(u, id, to) : hit(to);
      if (id && blockedBy(b, u, id) !== null) continue;
      const told = wishes(b, u, 'normal', order.cmd as Blow) !== null;
      const did = heals(pass(b, { [cls]: order }));
      warned += Number(told);
      if (told !== did) wrong.push(`${id ?? '공격'}${own ? `(${STATUSES[own].name})` : ''} ${folds}마리: 말 ${told}, 실제 ${did}`);
    }
    expect(warned).toBeGreaterThan(0);
    expect(wrong).toEqual([]);
  });

  it('합격기도 소원이 이루어진다고 한 때에만 적이 낫는다', () => {
    const wrong: string[] = [];
    for (const combo of COMBO_IDS) for (let folds = 0; folds < TRAITS.wish.hits; folds++) {
      const b = quiet(['ddakji', 'foldcrane', 'cupphone']);
      foe(b, 1).mem.folds = folds;
      b.momentum = FULL;
      const [a, mate] = COMBOS[combo].pair;
      const cmd = { kind: 'combo', combo, mate, target: foe(b).uid } as const;
      const told = wishes(b, hero(b, a), 'normal', cmd) !== null;
      const did = heals(pass(b, { [a]: does(cmd) }));
      if (told !== did) wrong.push(`${combo} ${folds}마리: 말 ${told}, 실제 ${did}`);
    }
    expect(wrong).toEqual([]);
  });

  it('종이학 하나가 굳어도 곁의 종이학이 접으면, 여러 번 쳐도 된다고 하지 않는다', () => {
    const b = quiet(['ddakji', 'foldcrane', 'foldcrane']);
    foe(b, 1).status.stun = 2;
    const text = readNature(b, foe(b, 1))!;
    still(b, { warrior: cast(hero(b, 'warrior'), 'quake') });
    expect(foe(b, 2).mem.folds).toBe(3);
    expect(text).not.toContain('여러 번 쳐도 된다');
  });

  it('굳은 종이학은 접지 못한다고 하고, 정말 접지 못한다', () => {
    const b = quiet(['ddakji', 'foldcrane']);
    const crane = foe(b, 1);
    Object.assign(crane.mem, { folds: TRAITS.wish.hits - 1 });
    crane.status.stun = 2;
    expect(readNature(b, crane)).toBe(`${TRAITS.wish.name}. 굳어 있어 접지 못한다. 지금은 여러 번 쳐도 된다`);
    expect(heals(pass(b, { warrior: cast(hero(b, 'warrior'), 'quake') }))).toBe(false);
  });

  it('딱지는 말한 만큼 들어가면 뒤집히고, 하나 모자라면 뒤집히지 않는다', () => {
    const b = quiet(['ddakji', 'cupphone']);
    const order = { mage: cast(hero(b, 'mage'), 'fire', foe(b)) };
    const [dealt] = damage(pass(structuredClone(b), order), foe(b));
    // 문턱을 읽으려고, 뒤집지 못할 만큼 약한 사람을 세운다
    hero(b, 'warrior').atk = 1;
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const f = foe(c);
      f.maxHp = Math.floor((dealt! + short) / TRAITS.flip.at);
      f.hp = f.maxHp;
      const cmd = { kind: 'attack', target: f.uid } as const;
      const why = thwarted(c, hero(c, 'warrior'), 'normal', cmd, f)!.why;
      expect([why, readNature(c, f)].map((x) => Number(/한 대에 (\d+)만큼/.exec(x!)![1]))).toEqual([dealt! + short, dealt! + short]);
      pass(c, order);
      expect(f.hp === 0, `${short}만큼 모자람`).toBe(short === 0);
    }
  });

  it.each(PARTY)('%s: 어느 수로 치든, 딱지가 덜 다친다는 말이 없을 때에만 뒤집혀 쓰러진다', (cls) => {
    const wrong: string[] = [];
    let [over, under] = [0, 0];
    for (const id of [null, ...SKILL_IDS.filter((x) => SKILLS[x].cls === cls && SKILLS[x].blow && !SKILLS[x].later)]) {
      const b = quiet(['ddakji', 'cupphone']);
      const f = foe(b);
      const u = hero(b, cls);
      // 운기는 마력이 가득하면 쓸 수 없다
      u.mp = u.maxMp * 0.9;
      const order = id ? cast(u, id, f) : hit(f);
      // 회심검무처럼 내 체력으로 때리는 것도 뒤집지 못하게 넉넉히 둔다
      f.hp = f.maxHp = 1e9;
      const dealt = Math.max(...damage(pass(structuredClone(b), { [cls]: order }), f));
      for (const times of [0.8, 1.25]) {
        const c = structuredClone(b);
        const g = foe(c);
        g.hp = g.maxHp = Math.round((dealt * times) / TRAITS.flip.at);
        const told = thwarted(c, hero(c, cls), 'normal', order.cmd as Blow, g)?.why.startsWith('납작 엎드려') ?? false;
        pass(c, { [cls]: order });
        if (g.hp === 0) over++;
        else under++;
        if (told !== g.hp > 0) wrong.push(`${id ?? '공격'} ${times}: 말 ${told}, 남은 체력 ${g.hp}`);
      }
    }
    expect([over > 0, under > 0]).toEqual([true, true]);
    expect(wrong).toEqual([]);
  });

  it('종이개구리는 말한 그 사람을 덮치고, 멀리서 치거나 한 번에 쓰러뜨리면 덮치지 않는다', () => {
    const b = quiet(['foldfrog', 'cupphone']);
    const f = foe(b);
    for (const low of ['mage', 'taoist'] as const) {
      const c = structuredClone(b);
      hero(c, low).hp /= 2;
      const text = thwarted(c, hero(c, 'warrior'), 'normal', { kind: 'attack', target: f.uid }, foe(c))!.why;
      expect(text).toBe(`튕겨 올라 ${hero(c, low).name}${low === 'mage' ? '를' : '을'} 덮친다. 멀리서 치거나 한 번에 쓰러뜨린다`);
      expect(prey(pass(c, { warrior: hit(f) }), foe(c))).toEqual([low]);
    }
    const far = { kind: 'skill', skill: 'backstab', target: f.uid } as const;
    cast(hero(b, 'rogue'), 'backstab');
    expect([thwarted(b, hero(b, 'rogue'), 'normal', far, f), prey(pass(structuredClone(b), { rogue: does(far) }), f)]).toEqual([null, []]);
    frail(f);
    expect([thwarted(b, hero(b, 'warrior'), 'normal', { kind: 'attack', target: f.uid }, f), prey(pass(b, { warrior: hit(f) }), f)]).toEqual([null, []]);
  });

  it.each([['뒷줄이 있으면', PARTY], ['뒷줄이 비었으면', ['warrior', 'rogue']]] as [string, ClassId[]][])('%s 어느 가까운 수로 치든, 덮친다고 한 사람이 맞는다', (_, heroes) => {
    const wrong: string[] = [];
    let seen = 0;
    for (const cls of ['warrior', 'rogue'] as const) for (const [w, r] of [[1, 0.9], [0.9, 1], [0.6, 0.5]] as const) for (const id of [null, ...SKILL_IDS.filter((x) => SKILLS[x].cls === cls && SKILLS[x].reach === 'near')]) {
      const b = quiet(['foldfrog', 'cupphone'], heroes);
      const f = foe(b);
      hero(b, 'warrior').hp *= w;
      hero(b, 'rogue').hp *= r;
      if (heroes.length > 2) hero(b, 'mage').hp *= 0.8;
      const u = hero(b, cls);
      const order = id ? cast(u, id, f) : hit(f);
      f.hp = f.maxHp = 1e9;
      const why = thwarted(b, u, 'normal', order.cmd as Blow, f)?.why ?? '';
      const told = living(b, 'ally').filter((x) => why.includes(`${x === u ? '나' : x.name}를 덮친다`) || why.includes(`${x.name}을 덮친다`)).map((x) => x.uid);
      const did = prey(pass(b, { [cls]: order }), f);
      seen += did.length;
      if (told.join() !== did.join()) wrong.push(`${cls} ${id ?? '공격'} ${w}/${r}: 말 ${told}, 실제 ${did}`);
    }
    expect(seen).toBeGreaterThan(0);
    expect(wrong).toEqual([]);
  });

  it('겁먹은 종이개구리도 튕겨 오르므로, 덮친다고 알린다', () => {
    const b = quiet(['foldfrog', 'cupphone']);
    const f = foe(b);
    f.status.fear = 2;
    const why = thwarted(b, hero(b, 'warrior'), 'normal', { kind: 'attack', target: f.uid }, f)?.why ?? '';
    const did = prey(pass(b, { warrior: hit(f) }), f);
    expect(why.includes('덮친다')).toBe(did.length > 0);
  });

  it('앞사람 때문에 이미 튀었으면 가까이서 쳐도 된다고 하고, 정말 다시 튀지 않는다', () => {
    const b = quiet(['foldfrog', 'cupphone']);
    const f = foe(b);
    const given = { rogue: hit(f) };
    quick(hero(b, 'rogue'));
    const v = look(b, hero(b, 'warrior'), given);
    expect(readNature(v.turn, foe(v.turn))).toBe(`${TRAITS.spring.name}. 지금은 튀지 못한다. 가까이서 쳐도 된다`);
    expect(thwarted(v.turn, v.me, 'normal', { kind: 'attack', target: f.uid }, foe(v.turn))).toBeNull();
    expect(used(pass(b, { ...given, warrior: hit(f) }), f)).toHaveLength(1);
  });

  it('실 전화기에게 걸라고 한 독, 화상, 마비가 곁의 적 모두에게 옮는다', () => {
    const [phone, a, c] = ['cupphone', 'ddakji', 'foldfrog'] as const;
    for (const [cls, skill, s] of [['mage', 'shock', 'stun'], ['mage', 'ember', 'burn'], ['taoist', 'curse', 'curse']] as const) {
      const b = quiet([phone, a, c]);
      const ev = pass(b, { [cls]: cast(hero(b, cls), skill, foe(b)) });
      expect([...new Set(marks(ev, s))].sort(), s).toEqual(foes(b).map((x) => x.uid).sort());
    }
    expect(TRAITS.wired.tip).toContain(STATUSES.burn.name);
  });

  it('모두를 때리는 기술에 딱지가 뒤집혀도, 다른 적과 한꺼번에 맞는 것으로 보인다', () => {
    const b = quiet(['foldfrog', 'ddakji', 'foldcrane']);
    Object.assign(foe(b, 1), { hp: 10, maxHp: 10 });
    const ev = arrange(pass(b, { warrior: cast(hero(b, 'warrior'), 'quake') }));
    const at = ev.flatMap((e, i) => (isHit(e) ? [i] : []));
    expect(at).toHaveLength(3);
    expect(at.at(-1)! - at[0]!).toBe(2);
  });

  it('소원을 비는 것은 때린 기술이 다 끝난 뒤에 보인다', () => {
    const b = quiet(['foldfrog', 'foldcrane']);
    foe(b, 1).mem.folds = TRAITS.wish.hits - 2;
    for (const f of foes(b)) f.hp /= 4;
    const ev = arrange(pass(b, { warrior: cast(hero(b, 'warrior'), 'quake') }));
    const wish = ev.findIndex((e) => e.t === 'quirk' && e.trait === 'wish');
    expect(wish).toBeGreaterThan(ev.findLastIndex(isHit));
    expect(ev.findIndex((e) => e.t === 'heal' && e.uid === foe(b).uid)).toBeGreaterThan(wish);
  });

  it('접어 둔 방의 이름을 도감과 귀띔이 같이 쓴다', () => {
    for (const mob of ['foldcrane', 'ddakji', 'foldfrog', 'cupphone'] as const) expect(beastEntry(mob, 48, {}).name).toBe(name(mob));
  });
});

describe('산군의 뜰 몹의 글', () => {
  const quiet = (mobs: DenMob[], heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const read = (b: Battle, cls: ClassId, given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  const wait = (f: Unit): Order => hit(f, 'counter');
  const pass = (b: Battle, more: Orders): BattleEvent[] => still(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, wait(foe(b))])), ...more });
  /** 육혼이 이 사람의 이름을 부르는 싸움 */
  const calling = (cls: ClassId, mobs: DenMob[] = ['gulgak', 'yukhon']): { b: Battle; f: Unit } => {
    const b = quiet(mobs);
    const f = foes(b).find((x) => x.mob === 'yukhon')!;
    f.mem.victim = b.units.findIndex((u) => u.uid === cls) + 1;
    return { b, f };
  };

  it.each([['gulgak', 'starved', '제대로 낫는다'], ['iol', 'unstrung', '노리개가 듣는다']] as const)('굳은 %s 때문이라고 한 것은 곁에 같은 것이 서 있어도 참이다', (mob, s, says) => {
    for (const mobs of [[mob, 'yukhon'], [mob, mob]] as DenMob[][]) {
      const b = quiet(mobs);
      expect(has(hero(b, 'warrior'), s)).toBe(true);
      const c = structuredClone(b);
      still(c, { mage: cast(quick(hero(c, 'mage')), 'shock', foe(c)) });
      expect(readNature(c, foe(c))!.includes(says), mobs.join()).toBe(!has(hero(c, 'warrior'), s));
    }
  });

  it('배가 고픈 동안에는 회복의 예상치도 줄어든 만큼으로 보인다', () => {
    const b = quiet(['gulgak', 'yukhon']);
    const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
    w.hp = 1;
    const order = cast(t, 'heal', w);
    const told = forecast(b, t, order)!;
    const [healed] = all(pass(b, { taoist: order }), 'heal').filter((e) => e.uid === 'warrior').map((e) => e.amount);
    expect(Math.abs(told / healed! - 1)).toBeLessThan(0.05);
  });

  it('되찾는 체력이 말한 만큼 줄고, 굳히면 곧바로 제대로 낫는다', () => {
    const healed = (stun: boolean, mobs: DenMob[]): number => {
      const b = quiet(mobs);
      hero(b, 'warrior').hp = 1;
      const f = foe(b);
      const shock = { mage: cast(quick(hero(b, 'mage')), 'shock', f) };
      return all(pass(b, { ...(stun && shock), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) }), 'heal').find((e) => e.uid === 'warrior')!.amount;
    };
    const plain = healed(false, ['yukhon']);
    expect(healed(false, ['gulgak', 'yukhon']) / plain).toBeCloseTo(1 - TRAITS.famine.by, 1);
    expect(healed(true, ['gulgak', 'yukhon'])).toBe(plain);
  });

  it('이름이 불렸다고 한 사람만, 나서서 치면 홀리고 말한 대로 기다리면 홀리지 않는다', () => {
    const { b, f } = calling('taoist');
    expect(read(b, 'taoist')).toBe(`${f.name}이 내 이름을 부른다. 나서서 치면 홀린다. 고치거나 쉬거나 반격 자세로 기다린다`);
    expect(readNature(b, f)).toBe(`${TRAITS.namecall.name}. 이번에는 ${hero(b, 'taoist').name}을 부른다. 그 사람이 나서서 치면 홀린다`);
    for (const c of ['warrior', 'rogue', 'mage'] as const) expect(read(b, c)).not.toContain('내 이름');
    const charmed = (cls: ClassId, order: Order): boolean => {
      const c = structuredClone(b);
      pass(c, { [cls]: order });
      return has(hero(c, cls), 'charm');
    };
    const front = foe(b);
    expect([charmed('taoist', hit(front)), charmed('taoist', cast(hero(b, 'taoist'), 'judge', front)), charmed('warrior', hit(front))]).toEqual([true, true, false]);
    for (const order of [REST, hit(front, 'counter'), cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')), does({ kind: 'item', item: 'meat', target: 'taoist' })]) expect(charmed('taoist', order)).toBe(false);
  });

  it.each([['taoist', 'curse'], ['mage', 'shock']] as const)('%s가 피해를 주지 않는 %s를 거는 것은 치는 것이 아니라 대답이 되지 않는다', (cls, skill) => {
    const { b } = calling(cls);
    pass(b, { [cls]: cast(hero(b, cls), skill, foe(b)) });
    expect(has(hero(b, cls), 'charm')).toBe(false);
  });

  it('이름이 불린 사람을 짝으로 합격기를 쓰면, 나선 사람은 멀쩡하고 불린 짝이 홀린다', () => {
    const { b } = calling('rogue');
    b.momentum = FULL;
    pass(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) });
    expect([has(hero(b, 'warrior'), 'charm'), has(hero(b, 'rogue'), 'charm')]).toEqual([false, true]);
  });

  it('앞사람이 부르는 것을 먼저 잡거나 굳히기로 했으면, 이름이 불렸다고 하지 않는다', () => {
    const { b, f } = calling('warrior');
    const m = quick(hero(b, 'mage'));
    const stun = { mage: cast(m, 'shock', f) };
    const hitting = { warrior: hit(foe(b)) };
    expect(read(b, 'warrior', stun)).not.toContain('내 이름을 부른다');
    const c = structuredClone(b);
    pass(c, { ...stun, ...hitting });
    expect(has(hero(c, 'warrior'), 'charm')).toBe(false);
    // 나보다 늦게 굳히면 막지 못한다
    m.spd = 1;
    expect(turnOf(b, m, 'normal')).toBeLessThan(turnOf(b, hero(b, 'warrior'), 'normal'));
    expect(read(b, 'warrior', stun)).toContain('내 이름을 부른다');
    pass(b, { ...stun, ...hitting });
    expect(has(hero(b, 'warrior'), 'charm')).toBe(true);
  });

  it('머리 위에 뜬 이름의 사람이 정말 불린 사람이다', () => {
    const b = hardy(pit(PARTY, ['gulgak', 'yukhon']));
    for (let i = 0; i < 12; i++) {
      const f = foe(b, 1);
      const who = f.tell!.target as ClassId;
      expect(f.tell!.text).toBe('이름을 부른다');
      expect(read(b, who)).toContain('내 이름을 부른다');
      const c = structuredClone(b);
      turn(c, Object.fromEntries(PARTY.map((x) => [x, hit(foe(c))])));
      expect(PARTY.filter((x) => has(hero(c, x), 'charm'))).toEqual([who]);
      turn(b);
    }
  });

  it('혼자 남으면 떡을 두고 떠난다고 하고, 정말 그렇다', () => {
    const b = quiet(['gulgak', 'gotgam']);
    const { meat } = b.bag;
    pass(b, { warrior: hit(frail(foe(b))) });
    expect([b.over, b.bag.meat - meat]).toEqual(['win', 1]);
    expect(TRAITS.dread.tip).toContain(ITEMS.meat.name);
  });
});

describe('깊은 층 글의 맺음', () => {
  /** 두 도막부터는 끝에도 마침표를 찍고, 한 도막이면 찍지 않는다 */
  const loose = (text: string): boolean => (/[.!?] /.test(text) ? !/[.!?]$/.test(text) : /\.$/.test(text));

  it('성질과 상태와 노리개의 글이 도막 수에 맞게 맺는다', () => {
    const { wish, flip, spring, wired, famine, unstring, namecall, dread } = TRAITS;
    const texts = [wish, flip, spring, wired, famine, unstring, namecall, dread].flatMap((t) => [t.desc, t.tip]);
    expect([...texts, STATUSES.starved.desc, STATUSES.unstrung.desc, CHARMS.pupbell.desc, CHARMS.tigerclaw.desc].filter(loose)).toEqual([]);
  });

  it.each([['papertiger'], ['sangun'], ['foldcrane', 'foldfrog', 'cupphone'], ['ddakji', 'foldcrane'], ['gulgak', 'iol', 'yukhon'], ['gotgam', 'gulgak', 'yukhon']] as const)('%s: 싸우는 동안 뜨는 기록이 도막 수에 맞게 맺는다', (...mobs) => {
    const [king] = mobs;
    const logs = new Set<string>();
    for (const seed of [1, 2, 3]) {
      const b = hardy(king === 'papertiger' || king === 'sangun' ? court(king, PARTY) : pit(PARTY, [...mobs] as DenMob[]));
      b.rng = makeRng(seed);
      for (let i = 0; i < 16 && !b.over; i++) {
        const f = foe(b);
        if (f.mem.stage) f.hp = Math.min(f.hp, f.mem.brink! + 1);
        const o = i % 5 === 4 ? REST : hit(living(b, 'enemy')[0]!, STANCE_IDS[i % 3] as StanceId);
        for (const e of turn(b, Object.fromEntries(PARTY.map((c) => [c, o])))) if (e.t === 'log') logs.add(e.text);
      }
    }
    expect(logs.size).toBeGreaterThan(3);
    expect([...logs].filter((x) => loose(x) || /undefined|NaN/.test(x))).toEqual([]);
  });
});
