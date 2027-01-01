import { describe, expect, it } from 'vitest';
import type { Orders } from '../src/core/ai/foresee';
import { look } from '../src/core/ai/view';
import { aimable, footing, has, living, ousted, rattled } from '../src/core/battle';
import { subject } from '../src/core/korean';
import { makeRng } from '../src/core/rng';
import type { Battle, ClassId, DenMob, KingId, MobId, Order, StanceId, Unit } from '../src/core/types';
import { DEN_IDS, DEN_LORE, denOf } from '../src/data/dens';
import { DIFFICULTIES } from '../src/data/difficulty';
import { escortOf, MOBS } from '../src/data/mobs';
import { SKILLS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { dialOf } from '../src/ui/BossBar';
import { advice, bolt, breaks, DIZZY, DROWSY, feedsOn, foreseen, readNature, readStance, rebuff, SKIMMED, spurned, urge } from '../src/ui/advice';
import { all, blow, cast, court, damage, does, fell, foe, foes, freeze, hardy, hero, hit, marks, near, PARTY, pit, plan, prey, quick, REST, rule, said, stage, still, sum, turn, until, used, will } from './kit';

// 이무기 늪 둘레의 귀띔과 예고와 막대가 말하는 대로 되는지, 말한 대로 싸워 보고 확인한다

describe('피를 꾸어 주는 왕의 글', () => {
  const d = rule('bloodrich', 'loan');
  /** 모두 반쯤 다친 채 피를 꾼 싸움 */
  const lent = (heroes = PARTY): { b: Battle; f: Unit; w: Unit } => {
    const b = court('bloodrich', heroes, { alone: true });
    const f = until(b, (u) => plan(u) === d.lend);
    for (const x of living(b, 'ally')) x.hp = Math.round(x.maxHp / 2);
    turn(b);
    return { b, f, w: quick(hero(b, 'warrior')) };
  };
  const need = ({ maxHp }: Unit): number => maxHp * d.drop;
  const told = (b: Battle): number => Number(/(\d+)만큼/.exec(advice(b, hero(b, 'warrior'), false)!)![1]);

  it('꾸어 주려는 턴과 거두기 전 턴과 거두는 턴에, 다음에 벌어질 일을 차례로 말한다', () => {
    const b = court('bloodrich', PARTY, { alone: true });
    expect(advice(b, hero(b, 'mage'), false)).toContain(`${d.every}턴마다 다친 사람을 모두 고쳐 주고`);
    const f = until(b, (u) => plan(u) === d.lend);
    expect([b.round, f.tell?.text]).toEqual([d.every, d.hint]);
    expect(advice(b, hero(b, 'mage'), false)).toContain(`${d.due}턴 안에 장부를 떨어뜨리면 갚지 않는다`);
    turn(b);
    expect(advice(b, hero(b, 'mage'), false)).toContain('다음 턴에 이자를 거둔다');
    turn(b);
    expect([plan(f), f.tell?.text]).toEqual([d.collect, d.calling]);
    expect(advice(b, hero(b, 'mage'), false)).toContain('이자를 거두려 한다');
  });

  it.each([['거두기 전 턴', 0], ['거두는 턴', 1]])('%s에 말한 만큼 먼저 때리면 장부를 떨어뜨리고, 하나 모자라면 떨어뜨리지 못한다', (_, wait) => {
    const { b, f } = lent();
    Object.assign(f, { hp: MOBS.bloodrich.hp, maxHp: MOBS.bloodrich.hp });
    for (let i = 0; i < wait; i++) turn(b);
    const order = { warrior: hit(f) };
    const dealt = sum(damage(turn(structuredClone(b), order), f));
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      foe(c).mem.struck = Math.ceil(need(f)) - dealt - short;
      expect(told(c)).toBe(dealt + short);
      turn(c, order);
      expect(has(foe(c), 'broken'), `${short}만큼 모자람`).toBe(short === 0);
      expect(has(hero(c, 'mage'), 'owing')).toBe(short === 1 && wait === 0);
    }
  });

  /** 최대 체력이 이만할 때, 말하는 수가 규칙이 세는 것과 다른 때 */
  const wrongs = (maxHp: number): string[] => {
    const { b, f } = lent(['warrior']);
    Object.assign(f, { hp: maxHp, maxHp });
    const wrong: string[] = [];
    for (let s = 0; s < need(f); s += 7) {
      f.mem.struck = s;
      const n = told(b);
      const drops = (more: number): boolean => rattled({ ...f, mem: { ...f.mem, struck: s + more } }, d) >= 1;
      if (!drops(n) || drops(n - 1)) wrong.push(`${s}만큼 때린 뒤 ${n}`);
    }
    return wrong;
  };

  it('어느 어려움의 체력에서도, 말하는 수가 규칙이 세는 것과 하나도 다르지 않다', () => {
    expect(Object.values(DIFFICULTIES).flatMap(({ hp }) => wrongs(Math.round(MOBS.bloodrich.hp * hp)))).toEqual([]);
  });

  it('문턱이 우수리 없이 떨어지는 체력에서도, 말하는 수가 규칙이 세는 것과 다르지 않다', () => {
    // 바퀴와 어려움에 따라 체력이 쉰의 배수가 되기도 한다
    expect(wrongs(Math.round(MOBS.bloodrich.hp / 50) * 50)).toEqual([]);
  });

  it('왕보다 늦게 때리기로 한 사람의 몫까지 쳐서, 이만하면 장부를 떨어뜨린다고 하지 않는다', () => {
    const { b, f } = lent();
    turn(b);
    f.mem.struck = need(f) - 10;
    const m = hero(b, 'mage');
    const given = { warrior: hit(f, 'guard') };
    hero(b, 'warrior').spd = 1;
    const text = advice(look(b, m, given).b, m, false, given);
    expect(used(turn(b, given), f)).toEqual([d.collect]);
    expect(text).not.toContain('이만하면');
  });

  it('이자는 수비로 막지 못한다', () => {
    const { b, f, w } = lent();
    turn(b);
    const owed = Object.fromEntries(living(b, 'ally').map((x) => [x.uid, x.mem.debt! * d.interest]));
    for (const x of living(b, 'ally')) x.hp = x.maxHp;
    const m = hero(b, 'mage');
    const ev = turn(b, { warrior: does({ kind: 'rest' }, 'guard') });
    expect(used(ev, f)).toEqual([d.collect]);
    for (const x of [w, m]) expect(near(sum(damage(ev, x)), owed[x.uid]!, 0.01), x.name).toBe(true);
  });

  it('막대의 장부는 흔들린 만큼 차고, 빚이 없어지면 빈다', () => {
    const { b, f, w } = lent(['warrior', 'mage']);
    expect(dialOf(f)).toEqual({ name: '장부', now: 0, most: d.cells });
    f.mem.struck = need(f) * 0.5;
    still(b, { warrior: hit(f) });
    expect(dialOf(f)!.now).toBe(Math.floor(rattled(f, d) * d.cells));
    expect(dialOf(f)!.now).toBeGreaterThan(0);
    still(b);
    will(f, d.collect);
    turn(b);
    expect([has(w, 'owing'), dialOf(f)!.now]).toEqual([false, 0]);
  });

  it('빚진 사람이 모두 쓰러져도 막대의 장부가 빈다', () => {
    const { b, f, w } = lent(['warrior', 'mage']);
    f.mem.struck = need(f) * 0.5;
    still(b, { warrior: hit(f) });
    // 빚진 사람만 쓰러뜨리고 빚 없는 사람을 남긴다
    delete hero(b, 'mage').status.owing;
    w.hp = 1;
    Object.assign(f, { atk: 9_999, stance: 'normal', plan: { kind: 'attack', target: w.uid } });
    turn(b);
    expect([w.hp, living(b, 'ally').some((x) => has(x, 'owing'))]).toEqual([0, false]);
    expect(dialOf(f)!.now).toBe(0);
  });
});

describe('울어서 꾀는 왕의 글', () => {
  const d = rule('weepcroc', 'lure');
  /** 왕이 울려는 턴. 꾀인 사람과 나머지 가운데 하나 */
  const weeping = (): { b: Battle; f: Unit; prey: Unit; mate: Unit } => {
    const b = hardy(court('weepcroc', PARTY));
    const f = until(b, (u) => plan(u) === d.weep);
    // 누구를 꾈지는 운이라 전사로 정해 둔다
    delete living(b, 'ally').find((x) => has(x, 'beckoned'))!.status.beckoned;
    const prey = hero(b, 'warrior');
    prey.status.beckoned = Infinity;
    f.tell!.target = prey.uid;
    return { b, f, prey, mate: hero(b, 'rogue') };
  };
  /** 적힌 사람만 정한 대로 하고 나머지는 왕을 때린다 */
  const but = (b: Battle, f: Unit, orders: Orders): Orders => ({ ...Object.fromEntries(living(b, 'ally').map((x) => [x.uid, hit(f)])), ...orders });

  it('곁에서 쉬거나 꾀인 사람을 고치면 붙잡아 왕이 나뒹굴고, 모두 때리기만 하면 끌려간다', () => {
    const { b, f, prey, mate } = weeping();
    expect(f.tell).toMatchObject({ text: d.hint, target: prey.uid });
    expect(advice(b, mate, false)).toBe(`${subject(prey.name)} 꾀였다. 내가 쉬거나 그 사람을 고치면 붙잡는다. 붙잡으면 왕이 헛물고 나뒹군다`);
    const t = hero(b, 'taoist');
    const ends = (orders: Orders): [boolean, boolean] => {
      const c = structuredClone(b);
      turn(c, but(c, foe(c), orders));
      return [has(foe(c), 'broken'), living(c, 'ally').some((x) => has(x, 'pinned'))];
    };
    expect(ends({})).toEqual([false, true]);
    expect(ends({ [mate.uid]: REST })).toEqual([true, false]);
    // 꾀인 사람이 스스로 쉬는 것은 붙잡는 것이 아니다
    expect(ends({ [prey.uid]: REST })).toEqual([false, true]);
    expect(ends({ [t.uid]: cast(t, 'heal', prey) })).toEqual([true, false]);
  });

  it('꾀인 사람에게는 때려도 된다고 하고, 정말 때려도 붙잡힌다', () => {
    const { b, f, prey, mate } = weeping();
    expect(advice(b, prey, false)).toContain('이번 턴에 동료가 쉬거나 나를 고치면 붙잡는다. 나는 때려도 된다');
    const ev = turn(b, but(b, f, { [mate.uid]: REST }));
    expect(damage(ev, f).length).toBeGreaterThan(0);
    expect(has(f, 'broken')).toBe(true);
  });

  it('앞사람이 붙잡기로 했으면 마음 놓고 때리라고 하고, 그대로 된다', () => {
    const { b, f, prey, mate } = weeping();
    const last = living(b, 'ally').find((x) => x !== prey && x !== mate)!;
    const given = { [mate.uid]: REST };
    expect(advice(look(b, last, given).b, last, false, given)).toBe('붙잡기로 한 사람이 있다. 왕이 헛물고 나뒹굴 차례다. 마음 놓고 때린다');
    turn(b, but(b, f, given));
    expect(has(f, 'broken')).toBe(true);
  });

  it('누르는 동안 말한 만큼 때리면 놓치고, 하나 모자라면 놓치지 않는다', () => {
    const { b, f } = weeping();
    turn(b, but(b, f, {}));
    const free = quick(living(b, 'ally').find((x) => !has(x, 'pinned'))!);
    expect(f.tell?.text).toBe(d.says);
    // 눌린 사람도 안에서 때리므로 함께 센다
    for (const x of living(b, 'ally')) if (x !== free) x.atk = 0;
    const orders = { [free.uid]: hit(f) };
    const c0 = structuredClone(b);
    const pinned = living(b, 'ally').find((x) => has(x, 'pinned'))!;
    const dealt = damage(turn(c0, orders), f)[0]!;
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const lord = foe(c);
      lord.hp = lord.mem.belly! - (lord.maxHp * d.spill - dealt - short);
      expect(advice(c, free, false)).toContain(`물속에 눌려 있다. ${dealt + short}만큼 더 때리면 놓치고 비틀거린다`);
      const ev = turn(c, orders);
      const freed = ev.findIndex((e) => e.t === 'status' && e.status === 'pinned' && !e.on);
      const struggles = ev.findIndex((e) => e.t === 'act' && e.uid === pinned.uid);
      expect(freed >= 0 && (struggles < 0 || freed < struggles), `${short}만큼 모자람`).toBe(short === 0);
    }
  });
});

describe('하지 말라는 것을 말하는 왕의 글', () => {
  const d = rule('inkmaster', 'lesson');
  const bans = d.bans.map((x) => x.id);
  type Ban = (typeof bans)[number];
  /** 이것을 하지 말라고 한 턴 */
  const under = (ban: Ban): { b: Battle; f: Unit } => {
    const b = hardy(court('inkmaster', PARTY));
    const f = foe(b);
    Object.assign(f.mem, { ban: bans.indexOf(ban), said: b.round });
    Object.assign(f, { stance: 'normal', plan: { kind: 'attack' } });
    return { b, f };
  };
  const pose = (f: Unit, ...list: StanceId[]): Orders => Object.fromEntries(PARTY.map((c, i) => [c, hit(f, list[i] ?? 'normal')]));

  it('기술을 쓰지 말라는 턴에는 위험하거나 쓰러진 사람이 있어도 기술로 살리라고 하지 않는다', () => {
    for (const hp of [0, 0.2]) for (const ban of ['craft', 'rash'] as const) {
      const { b } = under(ban);
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      t.slots = ['heal', 'revive'];
      w.hp = w.maxHp * hp;
      const free = ban !== 'craft';
      expect(urge(b, t), `${ban} ${hp}`).toBe(!free ? null : hp === 0 ? 'revive' : 'heal');
      expect(/살린다|일으킨다/.test(advice(b, t, true) ?? ''), `${ban} ${hp}`).toBe(free);
    }
  });

  it('기술을 쓰지 말라는 턴에는 터뜨릴 연계도 권하지 않는다', () => {
    const links = (ban: Ban): number => {
      const { b, f } = under(ban);
      f.status.burn = 3;
      const t = hero(b, 'taoist');
      t.slots = ['judge'];
      return foreseen(b, t, {}, 'normal').links.length;
    };
    expect([links('craft'), links('rash')]).toEqual([0, 1]);
  });

  it('턴마다 하지 말라는 것을 머리 위에 띄우고, 같은 것을 귀띔한다', () => {
    const b = hardy(court('inkmaster', PARTY));
    const f = foe(b);
    const seen = new Set<string>();
    for (let i = 0; i < 16; i++) {
      if (f.mem.down) {
        expect(f.tell?.text).toBe(d.down);
        turn(b);
        continue;
      }
      const { id, says } = d.bans[f.mem.ban!]!;
      expect(f.tell?.text).toBe(says);
      const word = { craft: '기술을 쓰지 말라고', idle: '쉬지도 막지도 말라고', rash: '덤비지 말라고', alike: '남을 따라 하지 말라고' }[id];
      expect(advice(b, hero(b, 'mage'), false)).toContain(word);
      seen.add(id);
      turn(b, pose(f, 'assault', 'assault'));
    }
    expect(seen.size).toBe(bans.length);
  });

  it.each([
    ['craft', '기본 공격으로 때리거나 쉰다', (f: Unit) => ({ ...pose(f, 'assault', 'first'), taoist: REST })],
    ['idle', '쉬기와 수비 자세만 피한다', (f: Unit) => pose(f, 'assault', 'first', 'normal', 'counter')],
    ['rash', '맹공과 선공 자세만 피한다', (f: Unit) => ({ ...pose(f, 'guard', 'counter'), taoist: REST })],
    ['alike', '모두 다른 자세를 잡는다', (f: Unit) => pose(f, 'assault', 'first', 'normal', 'guard')],
  ] as const)('%s: 말한 대로 하면 도장을 받고 아무도 맞지 않는다', (ban, how, orders) => {
    const { b, f } = under(ban);
    expect(advice(b, hero(b, 'mage'), false)).toContain(`${how}. 모두 지키면 도장을 받는다`);
    const ev = turn(b, orders(f));
    expect(used(ev, f)).toContain(d.stamp);
    expect(used(ev, f)).not.toContain(d.cane);
    expect(dialOf(f)).toEqual({ name: '도장', now: 1, most: d.marks });
  });

  it.each([
    ['craft', (b: Battle) => cast(hero(b, 'warrior'), 'pierce', foe(b))],
    ['idle', () => REST],
    ['idle', (b: Battle) => hit(foe(b), 'guard')],
    ['rash', (b: Battle) => hit(foe(b), 'assault')],
    ['rash', (b: Battle) => hit(foe(b), 'first')],
  ] as const)('%s: 피하라고 한 것을 하면 그 사람만 맞는다', (ban, order) => {
    const { b, f } = under(ban);
    const ev = turn(b, { ...pose(f), warrior: order(b) });
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.cane).map((e) => e.targets)).toEqual([['warrior']]);
  });

  it('이미 나왔다고 한 자세를 잡으면 둘이 함께 맞고, 다른 자세를 잡으면 도장을 받는다', () => {
    const { b, f } = under('alike');
    const given = { warrior: hit(f, 'assault'), rogue: hit(f, 'first') };
    const m = hero(b, 'mage');
    expect(advice(look(b, m, given).b, m, false, given)).toContain(`${STANCES.assault.name}과 ${STANCES.first.name}은 이미 나왔다`);
    const rest = { ...given, taoist: hit(f, 'guard') };
    const caned = (stance: StanceId): string[] => all(turn(structuredClone(b), { ...rest, mage: hit(f, stance) }), 'mobskill').filter((e) => e.skill === d.cane).flatMap((e) => e.targets);
    expect([caned('assault').sort(), caned('normal')]).toEqual([['mage', 'warrior'], []]);
  });

  it('앞사람이 왕을 묶기로 했으면 도장을 받는다고 하지 않는다', () => {
    const { b, f } = under('craft');
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') };
    const w = hero(b, 'warrior');
    const text = advice(look(b, w, given).b, w, false, given) ?? '';
    const ev = turn(b, { ...pose(f), ...given });
    expect(used(ev, f)).toEqual([]);
    expect(text).not.toContain('도장을 받는다');
  });

  it('천벌로 무너져도 벌은 그대로 주므로, 하지 말라는 것부터 말하고 어길 기술은 권하지 않는다', () => {
    const { b, f } = under('craft');
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    m.slots = ['fire'];
    f.status.broken = 2;
    expect(advice(b, w, false)).toContain('기술을 쓰지 말라고');
    expect([urge(b, w), bolt(b, m)]).toEqual([null, null]);
    const c = structuredClone(b);
    expect(used(turn(c, { ...pose(foe(c)), warrior: cast(hero(c, 'warrior'), 'pierce', foe(c)) }), foe(c))).toContain(d.cane);
    // 차를 마시느라 무너진 동안에는 벌이 없다
    Object.assign(f, { plan: { kind: 'idle' } }).mem.down = 2;
    expect(advice(b, w, false)).toContain('무너졌다');
    expect([urge(b, w), bolt(b, m)]).not.toContain(null);
  });
});

describe('폭포를 오르는 왕의 글', () => {
  const d = rule('carpking', 'climb');
  /** 이만큼 오른 왕 */
  const up = (step: number): { b: Battle; f: Unit; m: Unit } => {
    const b = hardy(court('carpking', PARTY));
    const f = foe(b);
    for (let i = 0; i < step; i++) turn(b);
    return { b, f, m: quick(hero(b, 'mage')) };
  };

  it.each([1, 2, 3, 4])('%i칸에서 말한 만큼 때리면 떨어지고, 하나 모자라면 도로 오른다', (step) => {
    const { b, f, m } = up(step);
    expect(f.tell?.text).toBe(`${step}칸 올랐다`);
    expect(dialOf(f)).toMatchObject({ name: '폭포', now: step, most: d.top });
    freeze(b);
    const order = { mage: cast(m, 'fire', f) };
    const dealt = sum(damage(turn(structuredClone(b), order), f, 'skill'));
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      foe(c).mem.struck = f.maxHp * d.hold - dealt - short;
      expect(advice(c, hero(c, 'mage'), false)).toContain(`이번 턴에 모두 ${dealt + short}만큼 때리면 떨어진다`);
      turn(c, order);
      expect(foe(c).mem.gauge, `${short}만큼 모자람`).toBe(short === 0 ? 0 : step + 1);
    }
  });

  it('어느 어려움의 체력에서도, 말하는 수가 규칙이 세는 것과 하나도 다르지 않다', () => {
    const wrong: string[] = [];
    const { b, f, m } = up(1);
    freeze(b);
    for (const { hp } of Object.values(DIFFICULTIES)) {
      f.maxHp = Math.round(MOBS.carpking.hp * hp);
      f.hp = f.maxHp;
      for (let s = 0; s < f.maxHp * d.hold; s += 7) {
        f.mem.struck = s;
        const n = Number(/(\d+)만큼/.exec(advice(b, m, false)!)![1]);
        const falls = (more: number): boolean => footing({ ...f, mem: { ...f.mem, struck: s + more } }, d) === 0;
        if (!falls(n) || falls(n - 1)) wrong.push(`체력 ${f.maxHp}에서 ${s}만큼 때린 뒤 ${n}`);
      }
    }
    expect(wrong).toEqual([]);
  });

  it('높은 데서 떨어질수록 크게 다친다', () => {
    const hurts = [1, 2, 3, 4].map((step) => {
      const { b, f, m } = up(step);
      freeze(b);
      f.mem.struck = f.maxHp * d.hold;
      return damage(turn(b, { mage: cast(m, 'fire', f) }), f, 'hit')[0]!;
    });
    expect(hurts).toEqual([1, 2, 3, 4].map((n) => Math.round(1_000_000 * d.crash * n)));
  });

  it('말한 칸부터 가까운 공격이 닿지 않고, 용이 되면 다시 닿는다', () => {
    const low = up(0);
    expect(advice(low.b, low.m, false)).toBe(`턴마다 폭포를 한 칸 오른다. ${d.clear}칸부터는 가까운 공격이 닿지 않는다`);
    for (let step = 0; step <= d.top; step++) {
      const { b, f } = up(step);
      expect(aimable(b, hero(b, 'warrior'), 'near').includes(f), `${step}칸`).toBe(step < d.clear || step === d.top);
    }
  });

  it('한 칸만 더 오르면 용이 된다고 한 다음 턴에 용이 되고, 남았다고 한 턴이 지나면 지쳐 떨어진다', () => {
    const { b, f, m } = up(d.top - 1);
    expect(advice(b, m, false)).toContain('한 칸만 더 오르면 용이 된다');
    turn(b);
    for (let left = d.reign; left > 0; left--) {
      expect(f.tell?.text).toContain(`${left}턴 남았다`);
      expect(advice(b, m, false)).toContain(`${left}턴을 버티면 지쳐 떨어진다`);
      expect(has(f, 'broken')).toBe(false);
      turn(b);
    }
    expect(has(f, 'broken')).toBe(true);
  });

  it('한 칸에서 떨어지면 배를 뒤집었다고 하지 않는다', () => {
    const { b, f, m } = up(1);
    freeze(b);
    f.mem.struck = f.maxHp * d.hold;
    const ev = turn(b, { mage: cast(m, 'fire', f) });
    expect(said(ev)).toContain('미끄러져 떨어졌다');
    expect(d.flips[1]).toBe(0);
    expect(said(ev)).not.toContain('배를 뒤집고');
  });
});

describe('한 사람하고만 겨루는 왕의 글', () => {
  const d = rule('cranescholar', 'bout');
  const duel = (heroes = PARTY): { b: Battle; f: Unit } => {
    const b = hardy(court('cranescholar', heroes));
    Object.assign(foe(b), { atk: 100 });
    return { b, f: foe(b) };
  };
  const refused = (b: Battle, u: Unit, order: Order, given: Orders = {}): string | undefined => {
    const v = look(b, u, given, order);
    return rebuff(v.turn, v.me, order)?.why;
  };

  it('맨 먼저 때린 사람의 공격이 말한 배로 듣는다', () => {
    const { b, f } = duel();
    const w = quick(hero(b, 'warrior'));
    expect(f.tell?.text).toBe('한 분만 나오십시오');
    expect(advice(b, w, false)).toBe(`한 턴에 맨 먼저 때린 한 사람하고만 겨룬다. 그 공격은 ${d.honors}배로 듣는다. 나머지는 때리지 않는다`);
    const plain = blow(b, w, { ...f, mem: { ...f.mem, calm: 1 } }, 'normal') * (w.atk / 1000);
    const ev = still(b, { warrior: hit(f) });
    expect(near(damage(ev, f)[0]! / plain, d.honors)).toBe(true);
    expect(dialOf(f)).toEqual({ name: '판', now: 1, most: d.bouts });
  });

  it('끼어들면 말한 대로 때리지 못하고 되갚음을 당한다', () => {
    const { b, f } = duel();
    const [w, m] = [quick(hero(b, 'warrior')), hero(b, 'mage')];
    const given = { warrior: hit(f) };
    const order = cast(m, 'fire', f);
    // 처음부터 공격을 골라 두지 않는다
    expect([spurned(b, w), spurned(b, m), spurned(look(b, m, given).b, m)]).toEqual([false, false, true]);
    // 나보다 늦게 나설 사람과 겨루기로 했어도 그렇다
    const late = look(b, w, { mage: order });
    expect(spurned(late.b, w, late.turn)).toBe(true);
    expect(advice(look(b, m, given).b, m, false, given)).toBe(`이번 턴은 ${subject(w.name)} 겨룬다. 나까지 때리면 늦은 쪽이 되갚음을 당한다. 고치거나 쉰다`);
    expect(refused(b, m, order, given)).toBe(`이번 턴은 ${subject(w.name)} 겨룬다. 끼어들면 때리지 못하고 되갚음을 당한다`);
    const ev = still(b, { ...given, mage: order });
    expect(damage(ev, f)).toHaveLength(1);
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.flow).map((e) => e.targets)).toEqual([['mage']]);
    expect(damage(ev, m).length).toBeGreaterThan(0);
  });

  it('방금 겨룬 사람은 말한 대로 받아 주지 않고, 다른 사람은 받아 준다', () => {
    const { b, f } = duel();
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    still(b, { warrior: hit(f) });
    expect(f.tell?.text).toBe(`${w.name} 말고 한 분`);
    expect([spurned(b, w), spurned(b, m)]).toEqual([true, false]);
    expect(advice(b, w, false)).toContain('방금 겨룬 나는 받아 주지 않는다');
    expect(refused(b, w, hit(f))).toBe('방금 겨룬 사람은 받아 주지 않는다. 치면 때리지 못하고 되갚음을 당한다');
    expect(refused(b, m, cast(m, 'fire', f))).toBeUndefined();
    const c = structuredClone(b);
    const ev = still(c, { warrior: hit(f) });
    expect([damage(ev, f), used(ev, f)]).toEqual([[], [d.flow]]);
    const next = still(b, { mage: cast(m, 'fire', f) });
    expect([damage(next, f).length, used(next, f)]).toEqual([1, []]);
  });

  it('둘이 함께 나서면 말한 대로 되갚음을 당한다', () => {
    const { b, f } = duel();
    b.momentum = 100;
    const order = does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid });
    expect(refused(b, hero(b, 'warrior'), order)).toBe('한 사람하고만 겨룬다. 둘이 나서면 때리지 못하고 되갚음을 당한다');
    const ev = still(b, { warrior: order });
    expect([damage(ev, f), used(ev, f)]).toEqual([[], [d.flow]]);
  });

  it('혼자 남으면 방금 겨뤘어도 받아 준다', () => {
    const { b, f } = duel(['warrior']);
    const w = hero(b, 'warrior');
    still(b, { warrior: hit(f) });
    expect(f.tell?.text).toBe('한 분만 나오십시오');
    expect(advice(b, w, false)).not.toContain('받아 주지 않는다');
    expect(damage(still(b, { warrior: hit(f) }), f)).toHaveLength(1);
  });

  it('방금 겨룬 사람이 또 때리기로 했으면, 그 사람이 겨룬다고 하지 않는다', () => {
    const { b, f } = duel();
    quick(hero(b, 'warrior'));
    still(b, { warrior: hit(f) });
    const m = hero(b, 'mage');
    const given = { warrior: hit(f) };
    const text = advice(look(b, m, given).b, m, false, given);
    // 전사는 되갚음을 당하고 주술사가 맞수가 된다
    const ev = still(b, { ...given, mage: cast(m, 'fire', f) });
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.flow).map((e) => e.targets)).toEqual([['warrior']]);
    expect(damage(ev, f)).toHaveLength(1);
    expect(text).not.toContain('겨룬다. 끼어들면');
  });

  it('둘이 합격기로 나서기로 했으면, 그 사람이 겨룬다고 하지 않는다', () => {
    const { b, f } = duel();
    b.momentum = 100;
    const m = hero(b, 'mage');
    const given = { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }) };
    const text = advice(look(b, m, given).b, m, false, given);
    // 합격기는 되갚음을 당하고 주술사가 맞수가 된다
    expect(damage(still(b, { ...given, mage: cast(m, 'fire', f) }), f)).toHaveLength(1);
    expect(text).not.toContain('겨룬다. 끼어들면');
  });

  it('앞사람보다 내가 먼저 움직이면, 끼어들어 되갚음을 당한다고 하지 않는다', () => {
    const { b, f } = duel();
    const m = quick(hero(b, 'mage'));
    const given = { warrior: hit(f) };
    const order = cast(m, 'fire', f);
    const text = advice(look(b, m, given, order).b, m, false, given);
    const ev = still(b, { ...given, mage: order });
    // 단추의 표시는 차례까지 보지만 귀띔은 보지 않는다
    expect(all(ev, 'mobskill').filter((e) => e.skill === d.flow).map((e) => e.targets)).toEqual([['warrior']]);
    expect(text).not.toContain('끼어들면 되갚음을 당한다');
  });

  it('앞사람이 왕을 묶기로 했으면 한 사람만 때리라고 하지 않는다', () => {
    const { b, f } = duel();
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first'), rogue: hit(f) };
    const w = hero(b, 'warrior');
    const text = advice(look(b, w, given).b, w, false, given) ?? '';
    const ev = turn(b, { ...given, warrior: hit(f) });
    // 굳은 왕은 되갚지 못한다
    expect(used(ev, f)).toEqual([]);
    expect(text).not.toContain('되갚음');
  });

  it('왕을 묶기로 한 사람이 나보다 늦으면, 아직 한 사람만 받아 준다고 말한다', () => {
    const { b, f } = duel();
    const [w, r, m] = [hero(b, 'warrior'), hero(b, 'rogue'), hero(b, 'mage')];
    [w, r, m, f].forEach((u, i) => (u.spd = 900 - i * 200));
    const given = { rogue: hit(f), mage: cast(m, 'shock', f) };
    const v = look(b, w, given);
    expect(advice(v.b, w, false, given, v.turn)).toContain('되갚음을 당한다');
    // 둘 다 때리면 늦은 도적이 되갚음을 당한다
    expect(all(turn(b, { ...given, warrior: hit(f) }), 'mobskill').filter((e) => e.skill === d.flow).map((e) => e.targets)).toEqual([['rogue']]);
  });

  it('앞사람이 왕을 묶기로 했으면 말한 대로 모두 때릴 수 있다', () => {
    const { b, f } = duel();
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') };
    expect(advice(look(b, hero(b, 'rogue'), given).b, hero(b, 'rogue'), false, given)).toBe('동료가 굳힌 뒤에 때리면 모두 들어간다. 그보다 먼저 나서면 한 사람만 받아 준다');
    const ev = turn(b, { ...given, rogue: hit(f), warrior: hit(f) });
    expect([used(ev, f), damage(ev, f).length]).toEqual([[], 2]);
    // 이미 굳어 있으면 누가 먼저든 모두 들어간다
    f.status.stun = 1;
    expect(advice(b, hero(b, 'rogue'), false)).toBe('굳어 있어 겨룰 사람을 가리지 못한다. 이번 턴은 모두 마음껏 때린다');
  });

  it('천벌로 무너져 있으면 사람을 가리지 않으므로, 한 사람만 때리라고 하지 않는다', () => {
    const { b, f } = duel();
    f.status.broken = 2;
    expect(advice(b, hero(b, 'rogue'), false)).toContain('무너졌다');
    const ev = turn(b, { rogue: hit(f), warrior: hit(f) });
    expect([used(ev, f).includes(d.flow), damage(ev, f).length]).toEqual([false, 2]);
  });
});

describe('물레를 탄 왕의 글', () => {
  const d = rule('millotter', 'wheel');
  /** 물레가 이 칸에 선 싸움 */
  const at = (slot: number): { b: Battle; f: Unit } => {
    const b = hardy(court('millotter', PARTY));
    foe(b).mem.gauge = slot;
    return { b, f: foe(b) };
  };

  it('어느 칸에서든, 말한 수의 사람이 때리면 말한 칸에 멈춘다', () => {
    for (let slot = 0; slot < d.slots.length - 1; slot++) {
      const { b } = at(slot);
      const text = advice(b, hero(b, 'mage'), false)!;
      for (let n = 0; n <= PARTY.length; n++) {
        const name = new RegExp(`${n}명 ([^,]+)`).exec(text)![1]!;
        const c = structuredClone(b);
        const ev = turn(c, Object.fromEntries(PARTY.slice(0, n).map((x) => [x, hit(foe(c))])));
        expect(d.slots[foe(c).mem.gauge!]!.name, `${slot}칸에서 ${n}명`).toBe(name);
        expect(said(ev)).toContain(n > 0 ? `물레가 ${n}칸 돌아 ${name}에 멈췄다` : `물레가 ${name}에 그대로 서 있다`);
      }
    }
  });

  it('예고한 칸만큼의 사람이 때리면 굴러떨어지고, 하나 모자라면 떨어지지 않는다', () => {
    const b = hardy(court('millotter', PARTY));
    still(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    const f = foe(b);
    const left = Number(/빈칸까지 (\d+)칸/.exec(f.tell!.text)![1]);
    expect(advice(b, hero(b, 'mage'), false)).toContain(`빈칸까지 ${left}칸`);
    expect(dialOf(f)).toEqual({ name: '물레', now: 2, most: 2 + left });
    const falls = (n: number): boolean => {
      const c = structuredClone(b);
      turn(c, Object.fromEntries(PARTY.slice(0, n).map((x) => [x, hit(foe(c))])));
      return has(foe(c), 'broken');
    };
    expect([falls(left), falls(left - 1)]).toEqual([true, false]);
  });

  it('때리기로 한 사람을 세어, 나까지 때리면 어디에 멈추는지 말한다. 합격기는 둘로 센다', () => {
    const { b, f } = at(0);
    const m = hero(b, 'mage');
    const one = { warrior: hit(f), taoist: REST };
    expect(advice(look(b, m, one).b, m, false, one)).toContain(`1명이 때리기로 했다. 1명 ${d.slots[1]!.name}, 2명 ${d.slots[2]!.name}`);
    b.momentum = 100;
    const both = { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }) };
    expect(advice(look(b, m, both).b, m, false, both)).toContain(`2명이 때리기로 했다. 2명 ${d.slots[2]!.name}, 3명 ${d.slots[3]!.name}`);
    turn(b, both);
    expect(f.mem.gauge).toBe(2);
  });

  it('이번 턴에 별이 떨어질 사람까지 세어, 때리기로 한 수대로 멈춘다', () => {
    const { b, f } = at(0);
    const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
    still(b, { mage: cast(m, 'meteor') });
    const given = { warrior: hit(f), rogue: REST, mage: REST };
    const text = advice(look(b, t, given).b, t, false, given)!;
    const n = Number(/^(\d+)명이 때리기로 했다/.exec(text)![1]);
    still(b, given);
    expect(f.mem.gauge).toBe(n);
  });

  it('반격 자세로 기다리는 사람이 있으면, 말한 대로 되받아친 만큼 한 칸 더 돈다', () => {
    const { b, f } = at(0);
    const m = hero(b, 'mage');
    const given: Orders = { warrior: hit(f), rogue: { stance: 'counter', cmd: { kind: 'rest' } } };
    const text = advice(look(b, m, given).b, m, false, given);
    expect(text).toContain('1명이 때리기로 했다');
    expect(text).toContain('되받아치면 한 칸 더 돈다');
    const round = (to: ClassId): number => {
      const c = structuredClone(b);
      Object.assign(foe(c), { stance: 'normal', plan: { kind: 'attack' } });
      hero(c, to).status.taunt = 2;
      turn(c, given);
      return foe(c).mem.gauge!;
    };
    expect([round('warrior'), round('rogue')]).toEqual([1, 2]);
    // 아직 아무도 때리기로 하지 않았어도 설명 칸의 두 줄에 담긴다
    const wait: Orders = { rogue: given.rogue! };
    expect(advice(look(b, m, wait).b, m, false, wait)).toMatch(/^빈칸까지 \d칸\. .*\. 되받아치면 한 칸 더 돈다$/);
    // 때리는 기술을 쓰는 사람은 이미 센 것이다
    const busy: Orders = { warrior: hit(f), rogue: cast(hero(b, 'rogue'), 'vital', f, 1, 'counter') };
    expect(advice(look(b, m, busy).b, m, false, busy)).not.toContain('되받아치면');
  });

  it('천벌로 무너져도 물레는 그대로 돌므로, 몇 사람이 때릴지부터 말한다', () => {
    const { b, f } = at(3);
    f.status.broken = 2;
    expect(advice(b, hero(b, 'mage'), false)).toContain(`빈칸까지 ${d.slots.findIndex((s) => !s.skill) - 3}칸`);
    turn(b, { warrior: hit(f) });
    expect(f.mem.gauge).toBe(4);
  });
});

describe('늪 둘레 몹의 글', () => {
  /** 그냥 때리려는 적들과 선 싸움 */
  const quiet = (mobs: DenMob[], heroes: ClassId[] = ['warrior', 'mage']): Battle => {
    const b = pit(heroes, mobs);
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const read = (b: Battle, cls: ClassId = 'mage'): string | null => advice(b, hero(b, cls), false);

  it('배부른 모기를 잡으면 말한 만큼 가장 다친 사람이 되찾는다', () => {
    const b = quiet(['gnat', 'gnat']);
    const [f, w] = [foe(b), quick(hero(b, 'warrior'))];
    Object.assign(f, { atk: 300, plan: { kind: 'attack', target: w.uid } });
    turn(b);
    const n = Number(/피를 (\d+)만큼 모았다/.exec(read(b)!)![1]);
    f.hp = 1;
    w.hp = 1;
    const ev = still(b, { warrior: hit(f) });
    expect(fell(ev, f)).toBe(true);
    expect(all(ev, 'heal').filter((e) => e.uid === w.uid).map((e) => e.amount)).toEqual([n]);
  });

  it('들러붙은 등에는 이어서 물수록 더 아프고, 말한 대로 수비로 받으면 떨어진다', () => {
    const b = hardy(quiet(['horsefly'], ['warrior']));
    const [f, w] = [foe(b), hero(b, 'warrior')];
    f.atk = 1000;
    const bites = (stance: StanceId = 'normal'): number => {
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack', target: w.uid } });
      return sum(damage(turn(b, { warrior: does({ kind: 'rest' }, stance) }), w));
    };
    const first = bites();
    expect(read(b, 'warrior')).toBe(`${f.name}가 나에게 들러붙었다. 이어서 물수록 더 아프다. 수비로 받으면 떨어진다`);
    expect(near(bites() / first, 1 + TRAITS.stick.by)).toBe(true);
    bites('guard');
    expect(read(b, 'warrior')).toBeNull();
    expect(near(bites() / first, 1)).toBe(true);
  });

  it('물린 사람을 두고 말한 만큼 한 번에 때리면 놓고, 하나 모자라면 놓지 않는다', () => {
    const b = quiet(['croc', 'hippo'], ['warrior', 'rogue']);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    quick(hero(b, 'rogue'));
    Object.assign(w.status, { bitten: 9 });
    w.mem.biter = Number(f.uid.slice(1));
    expect(read(b, 'warrior')).toContain(`${f.name}에게 물려`);
    expect(aimable(b, w, 'near')).toEqual([f]);
    freeze(b);
    const dealt = damage(turn(structuredClone(b), { rogue: hit(f) }), f)[0]!;
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const x = foe(c);
      Object.assign(x, { maxHp: (dealt + short) / TRAITS.grip.at, hp: (dealt + short) / TRAITS.grip.at });
      expect(advice(c, hero(c, 'rogue'), false)).toContain(`다른 사람이 한 번에 ${dealt + short}만큼 때리면 놓는다`);
      turn(c, { rogue: hit(x) });
      expect(has(hero(c, 'warrior'), 'bitten'), `${short}만큼 모자람`).toBe(short === 1);
    }
  });

  it('물려도 모두를 때리는 기술은 다른 적에게 닿으므로, 문 것만 칠 수 있다고 하지 않는다', () => {
    const b = quiet(['croc', 'hippo']);
    const m = hero(b, 'mage');
    m.status.bitten = 9;
    m.mem.biter = Number(foe(b).uid.slice(1));
    const text = read(b);
    expect(damage(still(b, { mage: cast(m, 'thunder') }), foe(b, 1))).toHaveLength(1);
    expect(text).not.toContain('그것만 칠 수 있다');
  });

  it('졸린 턴에 쉬었으면 또 하품에 걸려도 말한 대로 잠든다', () => {
    const b = hardy(quiet(['hippo'], ['warrior']));
    hero(b, 'warrior').status.drowsy = 1;
    expect(read(b, 'warrior')).toBe(DROWSY);
    will(foe(b), 'bigyawn');
    // 하품은 걸리지 않을 때도 있어 여러 번 해 본다
    const naps = Array.from({ length: 8 }, (_, i) => {
      const c = { ...structuredClone(b), rng: makeRng(i + 1) };
      return { yawned: marks(turn(c), 'drowsy').length > 0, slept: has(hero(c, 'warrior'), 'stun') };
    });
    expect([naps.some((x) => x.yawned), naps.every((x) => x.slept)]).toEqual([true, true]);
  });

  it('어지러우면 겨눈 적이 아닌 적도 치고, 모두를 때리는 기술은 그대로다', () => {
    const b = quiet(['whirligig', 'pondsnail', 'longhopper'], ['mage']);
    const m = hero(b, 'mage');
    m.status.dizzy = 9;
    expect(read(b)).toBe(DIZZY);
    const hits = new Set<string>();
    for (let i = 0; i < 12; i++) for (const e of all(still(b, { mage: hit(foe(b)) }), 'melee')) if (e.uid === m.uid) hits.add(e.target);
    expect([...hits].sort()).toEqual([foe(b).uid, foe(b, 2).uid].sort());
    const ev = still(b, { mage: cast(m, 'thunder') });
    expect(foes(b).every((f) => damage(ev, f).length === 1)).toBe(true);
    // 칠 만한 적이 하나뿐이면 어지러워도 그것을 친다
    foe(b, 2).hp = 0;
    m.status.dizzy = 9;
    expect(read(b)).not.toBe(DIZZY);
  });

  it('고집을 부리는 적은 말한 만큼만 듣고, 다른 사람이 때리면 제대로 듣는다', () => {
    const b = quiet(['donkey'], ['warrior', 'rogue']);
    const [f, w, r] = [foe(b), hero(b, 'warrior'), hero(b, 'rogue')];
    expect(readNature(b, f, w)).toContain('번갈아 때린다');
    const first = damage(still(b, { warrior: hit(f) }), f)[0]!;
    freeze(b);
    expect(readNature(b, f, w)).toContain(`마지막에 때린 것이 나라서 ${TRAITS.stubborn.by * 100}%만 듣는다`);
    expect(readNature(b, f, r)).not.toContain('나라서');
    // 쉬었다가 때려도 마지막에 때린 사람이다
    turn(b);
    expect(readNature(b, f, w)).toContain('마지막에 때린 것이 나라서');
    expect(near(damage(still(b, { warrior: hit(f) }), f)[0]! / first, TRAITS.stubborn.by)).toBe(true);
    still(b, { rogue: hit(f) });
    expect(near(damage(still(b, { warrior: hit(f) }), f)[0]! / first, 1)).toBe(true);
  });

  it('적이 뛰어올라 닿지 않아서 못 쳤으면, 더 칠 적이 없다고 하지 않는다', () => {
    const b = quiet(['longhopper', 'pondsnail'], ['warrior']);
    const [f, snail, w] = [quick(foe(b)), foe(b, 1), hero(b, 'warrior')];
    Object.assign(f, { stance: 'normal', plan: { kind: 'charge', skill: MOBS.longhopper.windup!.skill, target: w.uid } });
    const ev = turn(b, { warrior: hit(f) });
    expect([damage(ev, f), damage(ev, snail)]).toEqual([[], []]);
    expect(said(ev)).toContain(`${w.name}, 닿는 적이 없다`);
    expect(said(ev)).toContain(`${f.name}, 장대를 짚고 뛰어올랐다. 다음 턴이 위험하다!`);
    f.hp = 0;
    expect(said(turn(b, { warrior: hit(f) }))).toContain(`${w.name}, 더 칠 적이 없다`);
  });

  it('번개를 쓰면 불이 켜져 더 아프게 때리고, 켜진 뒤에 가까이서 때리면 저린다', () => {
    const b = quiet(['eel']);
    const [f, m, w] = [foe(b), hero(b, 'mage'), hero(b, 'warrior')];
    const fed = `${f.name}가 번개를 먹고 불이 켜진다. 켜지면 더 아프게 때린다. 다른 기술로 친다`;
    expect([feedsOn(b, m, { kind: 'skill', skill: 'thunder' }), feedsOn(b, m, { kind: 'combo', combo: 'stormcall', mate: 'taoist' })]).toEqual([fed, fed]);
    expect(feedsOn(b, m, { kind: 'skill', skill: 'fire', target: f.uid })).toBeNull();
    const before = blow(b, f, w, 'normal');
    const ev = still(b, { mage: cast(m, 'thunder') });
    expect(damage(ev, f)).toEqual([]);
    expect(blow(b, f, w, 'normal') / before).toBeCloseTo(1 + TRAITS.battery.by);
    expect(readNature(b, f)).toContain('가까이서 때리면 저려서 움직이지 못한다');
    still(b, { mage: cast(m, 'fire', f), warrior: hit(f) });
    expect([has(w, 'stun'), has(m, 'stun')]).toEqual([true, false]);
  });

  it('이미 불이 켜진 적에게 번개를 겨누면 불이 켜진다고 하지 않는다', () => {
    const b = quiet(['eel']);
    foe(b).form = 1;
    const text = feedsOn(b, hero(b, 'mage'), { kind: 'skill', skill: 'thunder' });
    expect(text).toContain('번개로는 다치지 않는다');
    expect(text).not.toContain('불이 켜진다');
  });

  it('곧 다 오른다고 한 연어는 두면 붉게 물들고, 말한 대로 한 대라도 때리면 내려온다', () => {
    const b = quiet(['salmon']);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    for (let i = 0; i < TRAITS.upstream.turns - 1; i++) still(b);
    freeze(b);
    expect(read(b, 'warrior')).toContain('곧 폭포를 다 올라 붉게 물든다. 한 대라도 때리면 내려온다');
    const c = structuredClone(b);
    still(c, { warrior: hit(f) });
    expect([foe(c).form, foe(c).mem.steps! < TRAITS.upstream.turns - 1]).toEqual([0, true]);
    still(b);
    expect(f.form).toBe(1);
    expect(readNature(b, f, w)).toContain('한 대라도 때리면 도로 내려온다');
    still(b, { warrior: hit(f) });
    expect(f.form).toBe(0);
  });

  it('껍데기가 벗겨진 소라게를 맨몸이라고 하고, 새 집을 쓰면 그치게 한다', () => {
    const b = quiet(['hermit']);
    const f = foe(b);
    f.mem.shell = 1;
    still(b, { warrior: hit(f) });
    for (let i = 0; i < TRAITS.rehome.turns; i++) {
      expect(f.tell === null || f.tell.text === '맨몸이다').toBe(true);
      expect(readNature(b, f)).toContain('지금은 맨몸이다. 새 집을 쓰기 전에 몰아친다');
      still(b);
    }
    expect(readNature(b, f)).not.toContain('맨몸이다');
    expect(f.form).toBe(0);
  });

  it('깨어나며 밀어낸다고 한 적이 정말 떠난다', () => {
    const b = quiet(['cuckooegg', 'strider', 'bittern']);
    foe(b, 2).hp = 500_000;
    foe(b).mem.hatch = 1;
    const out = ousted(b, foe(b))!;
    expect(out).toBe(foe(b, 1));
    expect(read(b)).toContain(`깨어나며 ${out.name}를 밀어낸다. 그쪽이 더 세면 둔다`);
    still(b);
    expect(foes(b).filter((f) => f.gone)).toEqual([out]);
  });

  it('장대를 짚으려는 방아깨비를 두고, 뜬 뒤에도 닿는 기술만 아껴 두라고 한다', () => {
    const b = quiet(['longhopper']);
    const [f, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    Object.assign(f, { plan: { kind: 'charge', skill: 'poledrop' } });
    w.slots = ['quake'];
    m.slots = ['shock'];
    const text = { quake: read(b, 'warrior'), shock: read(b) };
    expect(text.shock).toContain(`${SKILLS.shock.name}를 아껴 두었다가 그때 끊는다`);
    turn(b);
    for (const x of [w, m]) quick(x);
    /** 이 명령에 기가 끊겨 내려찍지 못했는지 */
    const cuts = (orders: Partial<Record<ClassId, Order>>): boolean => used(turn(structuredClone(b), orders), f).length === 0;
    expect(cuts({ mage: cast(m, 'shock', f) })).toBe(true);
    // 땅울림은 떠 있는 적에게 닿지 않는다
    expect(cuts({ warrior: cast(w, 'quake') })).toBe(false);
    expect(text.quake).not.toContain(SKILLS.quake.name);
  });

  it('지금 쓰면 끊는다고 한 기술로 치면 장대를 놓치고 떨어진다', () => {
    const b = quiet(['longhopper']);
    const [f, m] = [foe(b), quick(hero(b, 'mage'))];
    Object.assign(f, { plan: { kind: 'charge', skill: 'poledrop' } });
    turn(b);
    expect(breaks(b, f)).toBe(`지금 쓰면 ${f.name}가 모은 기를 끊는다`);
    const ev = turn(b, { mage: cast(m, 'shock', f) });
    expect(said(ev)).toContain('장대를 놓치고 떨어졌다');
    expect([f.charging, has(f, 'aloft')]).toEqual([null, false]);
  });

  it('밀려 빗나간다고 한 대로 맹공은 연타까지 모두 빗나가고, 다른 자세는 맞는다', () => {
    expect(SKIMMED).toContain(STANCES.assault.name);
    const b = quiet(['strider']);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    const dealt = (o: Order): number => sum(damage(still(structuredClone(b), { warrior: o }), f));
    expect([dealt(hit(f, 'assault')), dealt(cast(w, 'double', f, 1, 'assault'))]).toEqual([0, 0]);
    for (const s of ['normal', 'first', 'guard'] as const) expect(dealt(hit(f, s)), s).toBeGreaterThan(0);
  });

  it('닦아 주거나 자르거나 떠나려는 것을, 말한 대로 움직이기 전에 마비시키면 막는다', () => {
    for (const [mob, skill, text] of [['plover', 'toothscrub', '씻기고 고치려 한다'], ['fiddler', 'snipoff', '좋은 상태를 자르려 한다'], ['cuckoo', 'leaveegg', '알을 맡기고 떠나려 한다']] as const) {
      const b = quiet([mob, 'croc']);
      const [f, m] = [foe(b), quick(hero(b, 'mage'))];
      m.slots = ['shock'];
      foe(b, 1).status.curse = 5;
      hero(b, 'warrior').status.might = 5;
      will(f, skill, 'warrior');
      expect(read(b), mob).toContain(text);
      expect(read(b), mob).toContain(`움직이기 전에 ${SKILLS.shock.name}를 걸면 막는다`);
      expect(used(turn(structuredClone(b)), f), mob).toEqual([skill]);
      const c = structuredClone(b);
      expect(used(turn(c, { mage: cast(quick(hero(c, 'mage')), 'shock', f) }), f), mob).toEqual([]);
    }
  });

  it('하품하려 하면 다음 턴에 모두에게 졸음을 건다고 하고, 그대로 된다', () => {
    const b = quiet(['hippo'], PARTY);
    const f = foe(b);
    Object.assign(f, { plan: { kind: 'charge', skill: 'bigyawn' } });
    hero(b, 'mage').slots = ['fire'];
    expect(read(b)).toContain(`다음 턴에 모두에게 ${STATUSES.drowsy.name}을 건다`);
    turn(b);
    expect(plan(f)).toBe('bigyawn');
    expect(marks(turn(b), 'drowsy').length).toBeGreaterThan(0);
  });

  it('들러붙었던 사람이 쓰러졌으면 다른 사람에게 들러붙었다고 띄우지 않는다', () => {
    const b = hardy(quiet(['horsefly', 'croc']));
    const [f, w] = [foe(b), hero(b, 'warrior')];
    Object.assign(f, { atk: 10, plan: { kind: 'attack', target: w.uid } });
    turn(b);
    expect(f.mem.latch).toBeDefined();
    w.hp = 1;
    Object.assign(foe(b, 1), { spd: 9_999, atk: 100_000, stance: 'normal', plan: { kind: 'attack', target: w.uid } });
    Object.assign(f, { plan: { kind: 'idle' } });
    turn(b);
    expect(w.hp).toBe(0);
    expect(f.tell?.text).not.toBe('들러붙었다');
  });

  it('말한 대로 수비로 받으면 악어가 물지 못한다', () => {
    const b = hardy(quiet(['croc'], ['warrior']));
    const [f, w] = [foe(b), hero(b, 'warrior')];
    const bitten = (stance: StanceId): boolean => {
      const c = structuredClone(b);
      Object.assign(foe(c), { plan: { kind: 'attack', target: w.uid } });
      turn(c, { warrior: does({ kind: 'rest' }, stance) });
      return has(hero(c, 'warrior'), 'bitten');
    };
    expect(readNature(b, f)).toContain('수비로 받으면 물지 못한다');
    expect([bitten('normal'), bitten('guard')]).toEqual([true, false]);
  });

  it('말한 대로 선공으로 먼저 움직이거나 얼리면 잠자리가 허탕을 친다', () => {
    const b = hardy(quiet(['dragonfly'], ['warrior']));
    const f = foe(b);
    expect(readNature(b, f)).toContain('선공 자세로 먼저 움직이거나, 얼려서 늦춘다');
    const bites = (stance: StanceId, frozen: boolean): boolean => {
      const c = structuredClone(b);
      Object.assign(foe(c), { stance: 'normal', plan: { kind: 'attack' } });
      if (frozen) foe(c).status.frost = 2;
      return prey(turn(c, { warrior: does({ kind: 'rest' }, stance) }), foe(c)).length > 0;
    };
    f.spd = 60;
    expect([bites('normal', false), bites('first', false), bites('normal', true)]).toEqual([true, false, false]);
  });

  it('되받아치는 적은 가까이서 치지 말라고 하고, 치면 되받아 맞는다', () => {
    const b = quiet(['bittern', 'strider']);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    delete f.mem.lurk;
    f.stance = 'counter';
    w.slots = [];
    expect(readStance(b, w, f)).toContain('가까이서 때리는 사람을 되받아친다');
    const ev = turn(b, { warrior: hit(f) });
    expect(prey(ev, f)).toContain(w.uid);
  });
});

describe('늪 둘레의 글의 꼴', () => {
  const dens = DEN_IDS.map(denOf).filter((x) => x.land === 'lake');
  const groups: { king?: KingId; mobs: MobId[] }[] = dens.flatMap((x) => [...x.floor.groups.map((mobs) => ({ mobs })), { king: x.king, mobs: [x.king, ...escortOf(x.king)] }]);

  it('두 문장부터는 끝에도 마침표를 찍는다. 자료와 머리 위의 예고', () => {
    const texts = new Set<string>([...Object.values(TRAITS).flatMap((t) => [t.desc, t.tip]), ...Object.values(STATUSES).map((s) => s.desc), ...Object.values(DEN_LORE).flat()]);
    for (const { king, mobs } of groups) {
      const b = hardy(stage({ heroes: PARTY, mobs, boss: king }));
      for (let i = 0; i < 12 && !b.over; i++) {
        turn(b);
        for (const f of living(b, 'enemy')) if (f.tell) texts.add(f.tell.text);
      }
    }
    expect([...texts].filter((x) => x.includes('. ') && !/[.!?]$/.test(x))).toEqual([]);
  });
});
