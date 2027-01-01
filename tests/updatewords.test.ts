import { describe, expect, it } from 'vitest';
import type { Orders } from '../src/core/ai/foresee';
import { look } from '../src/core/ai/view';
import { blockedBy, has, living, readAs, traitOf, turnOf } from '../src/core/battle';
import { josa, subject } from '../src/core/korean';
import { makeRng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, Command, DenMob, KingId, Law, MobId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { BESTIARY } from '../src/data/bestiary';
import { CLASSES } from '../src/data/classes';
import { DEN_IDS, DEN_LORE, denOf } from '../src/data/dens';
import { DIFFICULTIES } from '../src/data/difficulty';
import { CHARMS } from '../src/data/gear';
import { escortOf, MOBS } from '../src/data/mobs';
import { COMBO_IDS, COMBOS, MOB_SKILLS, SKILL_IDS, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { dialOf } from '../src/ui/BossBar';
import { advice, belated, boon, breaks, packed, poseSays, readNature, readStance, startles, stunSays, thwarted, urge } from '../src/ui/advice';
import { beastEntry } from '../src/ui/guide/beasts';
import { arrange } from '../src/view/battle/order';
import { all, at, blow, cast, court, damage, does, fell, foe, foes, hardy, hero, hit, near, PARTY, pit, plan, prey, quick, REST, rule, stage, still, sum, turn, until, used, will } from './kit';

// 하늘문 둘레의 귀띔과 예고와 막대가 말하는 대로 되는지, 말한 대로 싸워 보고 확인한다

describe('한 박자 늦는 왕의 글', () => {
  const d = rule('xtusk', 'lag');
  const RUSH = d.acts.findIndex((a) => a.aims) + 1;
  const WALL = d.acts.findIndex((a) => a.takes !== undefined && a.takes < 1) + 1;
  const PAUSE = d.acts.findIndex((a) => a.takes !== undefined && a.takes > 1) + 1;
  const ROLL = d.acts.findIndex((a) => a.skill && !a.aims) + 1;
  const open = (seed = 7): { b: Battle; f: Unit } => {
    const b = hardy(court('xtusk', PARTY));
    b.rng = makeRng(seed);
    return { b, f: foe(b) };
  };
  /** 한 턴을 보내고, 머리 위에 떠 있던 말과 실제로 한 일을 같은 꼴로 돌려준다 */
  const live = (b: Battle): { says?: string; did?: string } => {
    const f = foe(b);
    const says = f.tell?.text;
    const stuck = d.acts.find((a) => a.form !== undefined && a.form === f.form);
    const ev = turn(b);
    const act = d.acts.find((a) => a.skill !== undefined && used(ev, f).includes(a.skill));
    const to = b.units.find((x) => x.uid === prey(ev, f)[0]);
    return { says, did: stuck?.says ?? (act && `${act.aims ? to!.name : ''}${act.says}`) };
  };
  const read = (b: Battle): string | null => advice(b, hero(b, 'mage'), false);
  /** 이번 턴에 이 일을 하는 턴. 때는 둘째 턴이다 */
  const doing = (act: number): { b: Battle; f: Unit } => {
    const { b, f } = open();
    Object.assign(f.mem, { next: act, nextWho: act === RUSH ? 1 : 0 });
    turn(b);
    return { b, f };
  };

  it.each([1, 2, 3, 4])('머리 위의 말은 다음 턴에, 느려졌다고 한 뒤로는 두 턴 뒤에 그대로 벌어진다(씨앗 %i)', (seed) => {
    const { b, f } = open(seed);
    const slow = 5;
    const log: ReturnType<typeof live>[] = [];
    for (let i = 0; i < 14; i++) {
      if (i < 2) expect(read(b)).toMatch(/다음 턴의 일이다|이번 턴은/);
      if (i === slow - 1) f.hp = f.maxHp * (d.late - 0.1);
      log.push(live(b));
      if (i === slow - 1 && !d.acts[f.mem.now! - 1]!.takes) expect(read(b)).toBe('더 느려졌다. 머리 위의 말은 이제 두 턴 뒤의 일이다');
    }
    expect(log[0]!.did).toBeUndefined();
    for (let i = 0; i < slow; i++) expect(log[i + 1]!.did, `${i}째 말`).toBe(log[i]!.says);
    // 느려지는 턴에는 새로 뜬 것이 없어 하던 일을 되풀이한다
    expect(log[slow + 1]!.did).toBe(log[slow]!.did);
    for (let i = slow; i < log.length - 2; i++) expect(log[i + 2]!.did, `${i}째 말`).toBe(log[i]!.says);
  });

  it('돌진이 오는 턴과 구르기가 오는 턴의 귀띔이 같아, 무엇이 오는지 미리 말하지 않는다', () => {
    for (const late of [false, true]) {
      const texts = [RUSH, ROLL].map((act) => {
        const { b, f } = doing(act);
        expect(plan(f)).toBe(d.acts[act - 1]!.skill);
        if (late) b.round = 9;
        return PARTY.map((c) => advice(b, hero(b, c), false));
      });
      expect(texts[0], late ? '나중 턴' : '첫머리').toEqual(texts[1]);
    }
  });

  it('벽에 끼거나 멈칫한 턴에 말한 배로 듣는다', () => {
    for (const [act, said] of [[WALL, /끼어 (\d+)%만/], [PAUSE, /이번 턴은 ([\d.]+)배로/]] as const) {
      const { b, f } = doing(act);
      const told = Number(said.exec(read(b)!)![1]) / (act === WALL ? 100 : 1);
      const w = hero(b, 'warrior');
      const { soft: _, ...mem } = f.mem;
      expect(blow(b, w, f, 'normal') / blow(b, w, { ...f, mem }, 'normal')).toBeCloseTo(told);
    }
  });

  it('돌진을 말한 번수만큼 수비로 받으면 멎고, 하나 모자라면 멎지 않는다', () => {
    const { b, f } = open();
    const n = Number(/(\d+)번이면 멎는다/.exec(read(b)!)![1]);
    const rush = (order?: Order): void => {
      Object.assign(f.mem, { next: RUSH, nextWho: 1 });
      turn(b, order && { warrior: order });
    };
    rush();
    for (let i = 1; i <= n; i++) {
      rush(does({ kind: 'rest' }, 'guard'));
      expect(dialOf(f)).toEqual({ name: '오류', now: i, most: d.errors });
      expect(has(f, 'broken'), `${i}번`).toBe(i === n);
    }
    expect(f.tell?.text).toBe(d.down);
  });

  it('천벌로 무너져 있어도 벽에 끼어 덜 들으면, 크게 때리라고 하지 않는다', () => {
    const { b, f } = doing(WALL);
    f.status.broken = 1;
    const w = hero(b, 'warrior');
    expect(blow(b, w, f, 'normal')).toBeLessThan(blow(b, w, { ...f, mem: {}, status: {} }, 'normal'));
    expect(read(b)).not.toContain('맹공 자세로');
  });
});

describe('차례표대로 움직이는 왕의 글', () => {
  const d = rule('clocktiger', 'program');
  const open = (): { b: Battle; f: Unit } => {
    const b = hardy(court('clocktiger', PARTY));
    return { b, f: foe(b) };
  };
  const read = (b: Battle, cls: ClassId = 'rogue', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn)!;
  };
  const told = (text: string): number => Number(/모두 (\d+)만큼/.exec(text)![1]);

  it.each([1, 2, 3])('막대에 적힌 칸대로 움직이고, 마지막 칸이라고 한 턴이 끝나면 멎는다(씨앗 %i)', (seed) => {
    const b = stage({ heroes: PARTY, mobs: ['clocktiger'], boss: 'clocktiger', seed });
    const f = Object.assign(foe(hardy(b)), { atk: 1 });
    for (let i = 0; i < d.slots; i++) {
      const { name, now, most, sheet } = dialOf(f)!;
      expect({ name, now, most }).toEqual({ name: '차례', now: i, most: d.slots });
      const part = d.parts.find((p) => p.name === sheet![i]!.name)!;
      expect([f.tell?.text, sheet![i]!.mark, sheet![i]!.worst]).toEqual([part.name, part.mark, part.skill === d.worst]);
      if (part.skill !== d.worst) expect(read(b).startsWith('차례표의 마지막 칸이다')).toBe(i === d.slots - 1);
      expect(used(turn(b), f)).toEqual([part.skill]);
    }
    expect([has(f, 'broken'), f.tell?.text]).toEqual([true, d.down]);
  });

  it('말한 만큼 때리면 다음 칸이 빠지고, 하나 모자라면 빠지지 않는다. 어느 어려움의 체력에서도 그렇다', () => {
    const { b, f } = open();
    const order = { mage: cast(quick(hero(b, 'mage')), 'fire', f) };
    const dealt = sum(damage(still(structuredClone(b), order), f));
    for (const { hp } of Object.values(DIFFICULTIES)) for (const short of [0, 1]) {
      const c = structuredClone(b);
      const maxHp = Math.round(MOBS.clocktiger.hp * hp) * 10;
      Object.assign(foe(c), { hp: maxHp, maxHp });
      foe(c).mem.struck = Math.ceil(maxHp * d.pops) - dealt - short;
      const next = dialOf(foe(c))!.sheet![1]!.name;
      expect(read(c)).toContain(`다음은 ${next} 차례다`);
      expect(told(read(c))).toBe(dealt + short);
      still(c, order);
      expect(dialOf(foe(c))!.sheet![1] === null, `체력 ${maxHp}에서 ${short}만큼 모자람`).toBe(short === 0);
    }
  });

  it('빠졌다고 한 칸에서는 정말 헛돌아, 아무도 다치지 않는다', () => {
    const { b, f } = open();
    f.mem.struck = f.maxHp * d.pops;
    const popped = { warrior: hit(f, 'first') };
    expect(read(b, 'mage', popped)).toBe('다음 칸은 빠졌다. 다음 턴에는 헛돈다');
    turn(b, popped);
    expect([f.tell?.text, read(b)]).toEqual([d.empty, '이 칸은 비어서 헛돈다. 마음 놓고 때린다']);
    const ev = turn(b);
    expect([used(ev, f), prey(ev, f)]).toEqual([[], []]);
  });

  it('나보다 늦게 때리기로 한 사람의 몫까지 빼고 남은 만큼을 말한다', () => {
    const { b, f } = open();
    // 글을 읽을 때와 때릴 때의 자세가 같아야 견줄 수 있다
    f.stance = 'normal';
    quick(hero(b, 'mage'));
    hero(b, 'warrior').spd = 1;
    const given = { warrior: hit(f) };
    const less = told(read(b, 'mage')) - told(read(b, 'mage', given));
    expect(near(less, damage(still(b, given), f)[0]!, 0.08)).toBe(true);
  });

  it.each([['mage', 'thunder'], ['taoist', 'judge']] as const)('%s: 말한 대로 선공 자세로 번개를 쓰면 가장 아픈 칸을 건너뛰고, 쓰지 않으면 모두 맞는다', (cls, skill) => {
    const { b } = open();
    const f = until(b, (u) => plan(u) === d.worst);
    hero(b, cls).slots = [skill];
    expect(read(b, cls)).toBe(`${josa(MOB_SKILLS[d.worst].name, '이', '가')} 모두에게 날아온다. 선공 자세로 ${josa(SKILLS[skill].name, '을', '를')} 쓰면 이 칸을 건너뛴다`);
    const c = structuredClone(b);
    expect(used(turn(c, { [cls]: cast(hero(c, cls), skill, foe(c), 1, 'first') }), foe(c))).toEqual([]);
    expect(prey(turn(b), f).sort()).toEqual([...PARTY].sort());
  });
});

describe('술래가 된 왕의 글', () => {
  const d = rule('tyrant', 'redlight');
  /** 이 수까지 세는 턴. 앞에 적힌 사람부터 움직인다 */
  const counting = (quota: number): { b: Battle; f: Unit } => {
    const b = hardy(court('tyrant', PARTY));
    PARTY.forEach((c, i) => (hero(b, c).spd = 900 - i * 200));
    return { b, f: until(b, (u) => u.mem.quota === quota) };
  };
  const read = (b: Battle, cls: ClassId, given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  const movers = (f: Unit, n: number): Orders => Object.fromEntries(PARTY.slice(0, n).map((c) => [c, hit(f)]));
  const caught = (b: Battle, orders: Orders): string[] => {
    const c = structuredClone(b);
    return all(still(c, orders), 'mobskill').filter((e) => e.skill === d.bite).flatMap((e) => e.targets);
  };

  it('움직일 사람이 다 찼으면 다친 사람이 있어도 나서라고 권하지 않는다', () => {
    const { b, f } = counting(1);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    t.slots = ['heal'];
    w.hp = w.maxHp * 0.2;
    expect([packed(b, t, {}), urge(b, t, {})]).toEqual([false, 'heal']);
    const given = movers(f, 1);
    expect([packed(b, t, given), urge(b, t, given)]).toEqual([true, null]);
    expect(advice(b, t, true, given)).toContain('나까지 움직이면 늦은 쪽이 물린다');
    // 나보다 늦게 굳힐 사람이 있어도 내 차례에는 아직 돌아본다
    t.spd = 950;
    const late = look(b, t, { mage: cast(hero(b, 'mage'), 'shock', f) });
    expect([has(foe(late.b), 'stun'), packed(late.turn, t, late.given), urge(late.b, t, late.given, late.turn)]).toEqual([true, true, null]);
    // 쉬거나 반격으로 기다리는 사람은 세지 않는다
    expect(packed(b, t, { warrior: REST, rogue: hit(f, 'counter') })).toBe(false);
  });

  it.each([1, 2, 3])('%i명까지 움직여도 된다고 하면 그만큼은 들키지 않고, 하나 더 움직이면 그 사람이 물린다', (quota) => {
    const { b, f } = counting(quota);
    expect(f.tell?.text).toBe(d.counts[quota - 1]);
    const n = Number(/(\d)명까지 움직여도 된다/.exec(read(b, 'taoist'))![1]);
    expect(caught(b, movers(f, n))).toEqual([]);
    expect(caught(b, movers(f, n + 1))).toEqual([PARTY[n]]);
  });

  it('앞사람들이 그 수만큼 나서기로 했으면 나는 쉬라고 하고, 나까지 움직이면 정말 물린다', () => {
    const { b, f } = counting(2);
    const given = movers(f, 2);
    expect(read(b, 'taoist', movers(f, 1))).toContain('2명까지 움직여도 된다');
    expect(read(b, 'taoist', given)).toBe('2명이 나서기로 했다. 나까지 움직이면 늦은 쪽이 물린다. 쉬거나 반격 자세로 기다린다');
    expect(caught(b, { ...given, taoist: hit(f) })).toEqual(['taoist']);
    for (const wait of [REST, hit(f, 'counter')]) expect(caught(b, { ...given, taoist: wait })).toEqual([]);
  });

  it('쉬거나 반격 자세로 기다리기로 한 사람은 세지 않고, 합격기는 둘로 센다', () => {
    const { b, f } = counting(2);
    b.momentum = 100;
    const idle = { warrior: REST, rogue: hit(f, 'counter') };
    expect(read(b, 'taoist', idle)).toContain('2명까지 움직여도 된다');
    expect(caught(b, { ...idle, mage: hit(f), taoist: hit(f) })).toEqual([]);
    const both = { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }) };
    expect(read(b, 'taoist', both)).toContain('2명이 나서기로 했다');
    expect(caught(b, { ...both, taoist: hit(f) })).toEqual(['taoist']);
  });

  it('누가 먼저 굳히기로 했으면 들킨다고 하지 않고, 모두 움직여도 물리지 않는다', () => {
    const { b, f } = counting(1);
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first'), rogue: hit(f) };
    expect(read(b, 'taoist', given)).not.toContain('물린다');
    expect(caught(b, { ...given, warrior: hit(f), taoist: hit(f) })).toEqual([]);
  });

  it('굳히기로 한 사람이 나보다 늦으면, 아직 들킬 수 있다고 말한다', () => {
    const { b, f } = counting(1);
    f.spd = 10;
    const given = { warrior: hit(f), taoist: hit(f), mage: cast(hero(b, 'mage'), 'shock', f) };
    expect(caught(b, { ...given, rogue: hit(f) })).toEqual(['rogue']);
    expect(read(b, 'rogue', given)).toContain('물린다');
  });

  it('천벌로 무너져도 그대로 돌아보므로, 몇 명까지 움직일지부터 말한다', () => {
    const { b, f } = counting(1);
    f.status.broken = 2;
    expect(read(b, 'taoist')).toContain('1명까지 움직여도 된다');
    expect(caught(b, movers(f, 2))).toEqual(['rogue']);
  });
});

describe('눈을 쌓는 왕의 글', () => {
  const d = rule('mammoth', 'avalanche');
  /** 이만큼 더 쌓이면 무너지는 턴 */
  const near9 = (left: number): { b: Battle; f: Unit } => {
    const b = hardy(court('mammoth', PARTY));
    foe(b).mem.gauge = d.top - left;
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return { b, f: foe(b) };
  };
  const read = (b: Battle, cls: ClassId = 'taoist', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  const slides = (b: Battle, orders: Orders = {}): boolean => {
    const c = structuredClone(b);
    return used(turn(c, orders), foe(c)).includes(d.slide);
  };
  const strike = (f: Unit, n: number): Orders => Object.fromEntries(PARTY.slice(0, n).map((c) => [c, hit(f)]));
  const FALLS = '이번 턴이 끝나면 눈이 무너져 모두를 덮친다. 수비로 받는다';

  it.each([1, 2, 3, 4])('%i칸 남았다고 하면 그 수의 사람이 때려야 무너지고, 하나 모자라면 무너지지 않는다', (left) => {
    const { b, f } = near9(left);
    const text = read(b);
    const n = left === 1 ? 1 : Number(/(\d)칸 더 쌓이면/.exec(text)![1]);
    if (left === 1) expect(text).toContain('한 번만 더 때리면');
    expect([slides(b, strike(f, n)), slides(b, strike(f, n - 1))]).toEqual([true, false]);
    expect(dialOf(f)).toEqual({ name: '눈', now: d.top - left, most: d.top, hot: true });
  });

  it('불로 때리면 말한 칸만큼 쌓인다', () => {
    const { b, f } = near9(5);
    const n = Number(/불로 때리면 (\d)칸/.exec(read(b))![1]);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', f) });
    expect(dialOf(f)!.now).toBe(d.top - 5 + n);
  });

  it('앞사람들이 고른 것까지 쳐서 이번 턴에 무너진다고 하고, 정말 무너진다', () => {
    const { b, f } = near9(2);
    for (const c of ['warrior', 'rogue'] as const) quick(hero(b, c));
    expect(read(b, 'taoist', strike(f, 1))).toContain('한 번만 더 때리면');
    expect(read(b, 'taoist', strike(f, 2))).toBe(FALLS);
    expect(slides(b, strike(f, 2))).toBe(true);
  });

  it('앞사람이 나보다 늦게 때리기로 했어도, 이번 턴에 무너진다고 말한다', () => {
    const { b, f } = near9(1);
    hero(b, 'warrior').spd = 1;
    quick(hero(b, 'mage'));
    const given = strike(f, 1);
    expect(slides(b, given)).toBe(true);
    expect(read(b, 'mage', given)).toBe(FALLS);
  });

  it('왕이 발을 굴러 다 채우려는 턴에는, 아무도 때리지 않아도 무너진다고 말한다', () => {
    const { b, f } = near9(1);
    will(f, d.stomp);
    expect(slides(b)).toBe(true);
    expect(read(b)).toBe(FALLS);
  });

  it('다 쌓인 뒤에 왕이 굳어도, 이번 턴에 무너진다고 말한다', () => {
    const { b, f } = near9(1);
    const given = { warrior: hit(f, 'first'), mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') };
    expect(slides(b, given)).toBe(true);
    expect(read(b, 'taoist', given)).toBe(FALLS);
  });

  it('한 사람이 이어 세 번 때려도 눈은 한 번만 쌓이므로, 때릴 때마다 쌓인다고 하지 않는다', () => {
    const { b, f } = near9(5);
    const text = read(b);
    expect(damage(still(b, { warrior: cast(hero(b, 'warrior'), 'double', f) }), f)).toHaveLength(STATUSES.double.hits);
    expect(dialOf(f)!.now).toBe(d.top - 5 + d.packs);
    expect(text).not.toContain('때릴 때마다');
  });

  it('천벌로 무너져도 눈은 그대로 쌓이므로, 몇 칸 남았는지부터 말한다', () => {
    const { b, f } = near9(1);
    f.status.broken = 2;
    expect(read(b)).toContain('한 번만 더 때리면');
    expect(slides(b, strike(f, 1))).toBe(true);
  });

  it('발을 구르려 한다고 띄운 턴에 눈이 한 칸 쌓인다', () => {
    const b = hardy(court('mammoth', PARTY));
    const f = until(b, (u) => plan(u) === d.stomp);
    expect(f.tell?.text).toBe('발을 구르려 한다');
    const { now } = dialOf(f)!;
    turn(b);
    expect(dialOf(f)!.now).toBe(now + d.heaps);
  });
});

describe('마력의 냄새를 맡는 왕의 글', () => {
  const d = rule('sandwhale', 'thirst');
  const open = (): { b: Battle; f: Unit } => {
    const b = hardy(court('sandwhale', PARTY));
    b.momentum = 100;
    return { b, f: foe(b) };
  };
  const read = (b: Battle, given: Orders = {}): string => {
    const t = hero(b, 'taoist');
    const v = look(b, t, given);
    return advice(v.b, t, false, given, v.turn) ?? '';
  };
  const gulped = (b: Battle, orders: Orders): string[] => all(still(b, orders), 'mobskill').filter((e) => e.skill === d.gulp).flatMap((e) => e.targets);
  /** 앞사람들이 이렇게 하기로 한 턴 */
  const plans: Record<string, (b: Battle, f: Unit) => Orders> = {
    '비싼 기술과 싼 기술': (b, f) => ({ warrior: cast(hero(b, 'warrior'), 'quake'), mage: cast(hero(b, 'mage'), 'fire', f) }),
    '싼 기술과 비싼 기술': (b, f) => ({ warrior: cast(hero(b, 'warrior'), 'double', f), rogue: cast(hero(b, 'rogue'), 'dance', f), mage: cast(hero(b, 'mage'), 'fire', f) }),
    '같은 마력, 전사가 나중': (b, f) => ({ warrior: cast(Object.assign(hero(b, 'warrior'), { spd: 300 }), 'double', f), mage: cast(Object.assign(hero(b, 'mage'), { spd: 900 }), 'fire', f) }),
    '같은 마력, 주술사가 나중': (b, f) => ({ warrior: cast(Object.assign(hero(b, 'warrior'), { spd: 900 }), 'double', f), mage: cast(Object.assign(hero(b, 'mage'), { spd: 300 }), 'fire', f) }),
    '모두 태우는 기술': (b, f) => ({ rogue: cast(hero(b, 'rogue'), 'backstab', f), mage: cast(hero(b, 'mage'), 'hell', f) }),
    '합격기와 싼 기술': (b, f) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }), mage: cast(hero(b, 'mage'), 'fire', f) }),
  };

  it.each(Object.keys(plans))('지금까지는 누구라고 한 사람이 정말 덮쳐진다: %s', (name) => {
    const { b, f } = open();
    const given = plans[name]!(b, f);
    const text = read(b, given);
    const named = b.units.filter((x) => text.endsWith(`지금까지는 ${josa(x.name, '이다', '다')}`)).map((x) => x.uid);
    expect(named).toHaveLength(1);
    expect(gulped(b, given)).toEqual(named);
  });

  it('아무도 마력을 쓰지 않으면 말한 턴이 지나 떠오르고, 쓰면 떠오르지 않는다', () => {
    const { b, f } = open();
    const n = Number(/턴이 (\d)번 이어지면 떠오른다/.exec(read(b))![1]);
    const free = { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }), mage: hit(f) };
    expect(read(b, free)).toContain(`${n}번 이어지면 떠오른다`);
    for (let i = 1; i < n; i++) still(b, free);
    expect(dialOf(f)).toEqual({ name: '가뭄', now: n - 1, most: d.dry });
    expect(read(b)).toBe('이대로 아무도 마력을 쓰지 않으면 이번 턴 끝에 떠오른다');
    const c = structuredClone(b);
    expect(gulped(c, { mage: cast(hero(c, 'mage'), 'fire', foe(c)) })).toEqual(['mage']);
    still(b);
    expect([has(foe(c), 'broken'), has(f, 'broken'), f.tell?.text]).toEqual([false, true, d.down]);
  });

  it('앞사람이 왕을 굳히기로 했으면, 턴이 끝날 때 덮친다고 하지 않는다', () => {
    const { b, f } = open();
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') };
    const text = read(b, given);
    expect(used(turn(b, given), f)).toEqual([]);
    expect(text).not.toContain('덮친다');
  });
});

describe('별을 세는 왕의 글', () => {
  const d = rule('stargazer', 'stars');
  const open = (): { b: Battle; f: Unit } => {
    const b = hardy(court('stargazer', PARTY, { alone: true }));
    b.momentum = 100;
    for (const x of living(b, 'ally')) Object.assign(x, { maxMp: 1000, mp: 500 });
    return { b, f: foe(b) };
  };
  const read = (b: Battle, cls: ClassId = 'mage'): string => advice(b, hero(b, cls), false)!;
  /** 이 명령에 붙은 표시와, 정말 별이 켜졌는지 */
  const tried = (b: Battle, cls: ClassId, order: Order): [boolean, boolean] => {
    const f = foe(b);
    const label = boon(b, hero(b, cls), order.stance, order.cmd);
    if (label !== undefined) expect(label).toBe('새 별');
    b.momentum = 100;
    return [label !== undefined, all(still(b, { [cls]: order }), 'gauge').some((e) => e.uid === f.uid && e.up)];
  };
  /** 별을 이만큼 켜 둔다. 겹치지 않는 번호를 쓴다 */
  const lit = (f: Unit, n: number): void => {
    for (let i = 1; i <= n; i++) f.mem[`star${700 + i}`] = i;
    f.mem.gauge = n;
  };

  it.each(PARTY)('%s: 새 별이라고 표시된 수로 때리면 별이 켜지고, 표시가 없는 수로는 켜지지 않는다', (cls) => {
    const wrong: string[] = [];
    let marked = 0;
    const ids = SKILL_IDS.filter((id) => SKILLS[id].cls === cls);
    for (const id of [null, ...ids]) {
      const { b, f } = open();
      const u = hero(b, cls);
      for (const time of ['처음', '두 번째']) {
        const order = id === null ? hit(f) : cast(u, id, ['ally', 'self'].includes(SKILLS[id].target) ? u : f);
        const aimed = id === null ? order : does({ kind: 'skill', skill: id, target: f.uid });
        if (id !== null && blockedBy(b, u, id) !== null) break;
        const label = boon(b, u, 'normal', aimed.cmd) !== undefined;
        const [, up] = tried(b, cls, order);
        if (label !== up) wrong.push(`${id ?? '공격'} ${time}`);
        if (up) marked += 1;
        if (time === '두 번째' && up) wrong.push(`${id ?? '공격'} 또 켜짐`);
        Object.assign(u, { cooldown: {}, mp: 500, hp: u.maxHp });
      }
    }
    expect(wrong).toEqual([]);
    expect(marked).toBeGreaterThan(1);
  });

  it('합격기도 때리는 것만 새 별이라 하고, 하나마다 한 번만 켜진다', () => {
    for (const combo of COMBO_IDS) {
      const { b, f } = open();
      const [a, mate] = COMBOS[combo].pair;
      const order = does({ kind: 'combo', combo, mate, target: f.uid });
      const hits = COMBOS[combo].blow !== undefined;
      expect([tried(b, a, order), tried(b, a, order)], combo).toEqual([[hits, hits], [false, false]]);
    }
  });

  it('되받아치는 것은 기본 공격과 다른 별이다', () => {
    const { b, f } = open();
    const w = hero(b, 'warrior');
    still(b, { warrior: hit(f) });
    expect([boon(b, w, 'normal', hit(f).cmd), boon(b, w, 'counter', hit(f).cmd)]).toEqual([undefined, '새 별']);
    w.status.taunt = 2;
    Object.assign(f, { stance: 'normal', plan: { kind: 'attack' } });
    turn(b, { warrior: hit(f, 'counter') });
    expect(dialOf(f)).toEqual({ name: '별', now: 2, most: d.top });
  });

  it('내게 남았다고 한 수에서, 켠 것과 때리지 않는 것이 빠진다', () => {
    const { b, f } = open();
    hero(b, 'mage').slots = ['fire', 'frost', 'meteor', 'shock'];
    expect(read(b)).toBe('아직 쓰지 않은 수로 때리면 별이 켜진다. 나는 공격, 화염부, 서릿발이 남았다');
    still(b, { mage: does({ kind: 'skill', skill: 'fire', target: f.uid }) });
    expect(read(b)).toContain('나는 공격과 서릿발이 남았다');
    still(b, { taoist: hit(f) });
    expect(read(b)).toContain('나는 서릿발이 남았다');
  });

  it('별 하나만 더 켜면 쏟아진다고 한 턴에 새 수로 때리면 쏟아지고, 쓴 수로 때리면 쏟아지지 않는다', () => {
    const { b, f } = open();
    still(b, { warrior: hit(f) });
    lit(f, d.top - 1);
    f.mem[`star${700 + d.top - 1}`] = 0;
    hero(b, 'mage').slots = ['fire'];
    expect(read(b)).toBe('별 하나만 더 켜면 쏟아진다. 나는 화염부가 남았다');
    const rains = (order: Order): boolean => {
      const c = structuredClone(b);
      const ev = still(c, { mage: order });
      return used(ev, foe(c)).includes(d.rain) && has(foe(c), 'broken');
    };
    expect([rains(does({ kind: 'skill', skill: 'fire', target: f.uid })), rains(hit(f))]).toEqual([true, false]);
  });

  it('켤 별이 없을 때 말한 수만큼 구름이 가리고, 이미 켜졌다고 하면 가리지 않는다', () => {
    const { b, f } = open();
    const m = hero(b, 'mage');
    m.slots = [];
    still(b, { warrior: hit(f) });
    lit(f, 4);
    f.mem.star704 = 0;
    const n = Number(/구름이 (\d)개를 가린다/.exec(read(b))![1]);
    const c = structuredClone(b);
    still(c, { mage: hit(foe(c)) });
    expect(dialOf(foe(c))!.now).toBe(4 - n);
    const given = { warrior: cast(quick(hero(b, 'warrior')), 'quake') };
    const v = look(b, m, given);
    expect(advice(v.b, m, false, given, v.turn)).toBe('내가 켤 별은 없다. 이번 턴에는 이미 새 별이 켜졌다');
    still(b, given);
    expect(dialOf(f)!.now).toBe(5);
  });

  it('켜진 별이 하나뿐이면 구름이 둘을 가린다고 하지 않는다', () => {
    const { b, f } = open();
    hero(b, 'mage').slots = [];
    still(b, { warrior: hit(f) });
    const text = read(b);
    still(b);
    expect(dialOf(f)!.now).toBe(0);
    expect(text).not.toContain(`${d.veils}개를 가린다`);
  });

  it('왕이 굳어 있으면 구름이 가리지 못하므로, 가린다고 하지 않는다', () => {
    const { b, f } = open();
    hero(b, 'mage').slots = [];
    still(b, { warrior: hit(f) });
    lit(f, 3);
    f.mem.star703 = 0;
    f.status.stun = 1;
    const text = read(b);
    still(b);
    expect(dialOf(f)!.now).toBe(3);
    expect(text).not.toContain('가린다');
  });
});

describe('세상을 고치는 왕의 글', () => {
  const d = rule('finalking', 'patch');
  const note = (id: Law['id'], more: Partial<Law> = {}): Law => {
    const { up = 1, down = 1 } = d.notes.find((n) => n.id === id)!;
    return { id, up, down, ...more };
  };
  const LAWS: Law[] = [note('slow'), note('swap'), note('basic'), note('job', { gains: 'mage', loses: 'warrior' })];
  /** 이렇게 고쳐진 턴 */
  const under = (law: Law | null): { b: Battle; f: Unit } => {
    const b = hardy(court('finalking', PARTY));
    turn(b);
    b.law = law;
    b.momentum = 100;
    return { b, f: foe(b) };
  };
  const read = (b: Battle, cls: ClassId = 'taoist', given: Orders = {}): string => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn) ?? '';
  };
  /** 고치기 전에 견준 피해의 배율 */
  const rate = (law: Law, order: (b: Battle) => Orders): number => {
    const [now, then] = [law, null].map((x) => {
      const { b, f } = under(x);
      return sum(damage(still(b, order(b)), f));
    });
    return now! / then!;
  };

  it.each([1, 2, 3, 4])('읽은 턴까지는 그대로고, 말풍선에 적힌 대로 다음 턴부터 바뀐다(씨앗 %i)', (seed) => {
    const b = hardy(court('finalking', PARTY));
    b.rng = makeRng(seed);
    const f = foe(b);
    for (let i = 0; i < 4; i++) {
      until(b, (u) => plan(u) === d.reads);
      expect(f.tell?.text).toBe(d.hint);
      if (i === 0) expect(read(b)).toBe('고친 내역을 읽는다. 다음 턴부터 세상이 바뀐다. 이번 턴은 마음 놓고 때린다');
      const hp = sum(living(b, 'ally').map((x) => x.hp));
      const [says] = all(turn(b), 'say').filter((e) => e.uid === f.uid);
      expect(sum(living(b, 'ally').map((x) => x.hp))).toBeGreaterThanOrEqual(hp);
      const { id, gains, loses } = b.law!;
      expect(says!.text).toContain(d.notes.find((n) => n.id === id)!.says);
      if (id === 'job') expect(says!.text).toMatch(new RegExp(`${CLASSES[gains!].name} 상향, ${CLASSES[loses!].name} 하향$`));
    }
  });

  it('기본 공격과 기술이 말한 배로 들어간다', () => {
    const law = note('basic');
    const [, up, down] = /공격은 ([\d.]+)배, 기술은 (\d+)%로/.exec(read(under(law).b))!;
    expect(near(rate(law, (b) => ({ warrior: hit(foe(b)) })), Number(up), 0.02)).toBe(true);
    expect(near(rate(law, (b) => ({ mage: cast(hero(b, 'mage'), 'fire', foe(b)) })), Number(down) / 100, 0.02)).toBe(true);
  });

  it('조정된 두 직업이 말한 배로 때리고, 나머지는 그대로다', () => {
    const law = note('job', { gains: 'mage', loses: 'warrior' });
    const [, up, down] = /주술사는 ([\d.]+)배, 전사는 (\d+)%로 들어간다. 주술사가 때리면/.exec(read(under(law).b))!;
    for (const [cls, want] of [['mage', Number(up)], ['warrior', Number(down) / 100], ['rogue', 1]] as const) expect(near(rate(law, (b) => ({ [cls]: hit(foe(b)) })), want, 0.02), cls).toBe(true);
  });

  it('느린 사람이 먼저라고 하면 차례가 거꾸로고, 맞바뀌었다고 하면 수비가 맹공처럼 들어간다', () => {
    const { b, f } = under(note('slow'));
    expect(read(b)).toContain('느린 사람이 먼저 움직인다');
    PARTY.forEach((c, i) => (hero(b, c).spd = 900 - i * 200));
    expect(all(still(b, Object.fromEntries(PARTY.map((c) => [c, hit(f)]))), 'act').map((e) => e.uid)).toEqual([...PARTY].reverse());
    const law = note('swap');
    expect(read(under(law).b)).toContain('맹공과 수비가 맞바뀌었다');
    const plain = under(null);
    const assault = sum(damage(still(plain.b, { warrior: hit(plain.f, 'assault') }), plain.f));
    const swapped = under(law);
    expect(near(sum(damage(still(swapped.b, { warrior: hit(swapped.f, 'guard') }), swapped.f)), assault, 0.02)).toBe(true);
  });

  it.each(LAWS)('$id: 얼룩이라고 표시된 수로 때리면 얼룩이 쌓이고, 표시가 없는 수로는 쌓이지 않는다', (law) => {
    const wrong: string[] = [];
    let marked = 0;
    for (const stance of ['normal', 'assault', 'guard', 'first'] as const) for (const [cls, skill] of [['warrior', null], ['mage', null], ['warrior', 'quake'], ['mage', 'fire'], ['mage', 'meteor'], ['taoist', 'heal']] as const) {
      const { b, f } = under(law);
      const u = hero(b, cls);
      const order = skill ? cast(u, skill, skill === 'heal' ? u : f, 1, stance) : hit(f, stance);
      const label = boon(b, u, stance, order.cmd.kind === 'skill' ? { ...order.cmd, target: f.uid } : order.cmd);
      if (label !== undefined) expect(label).toBe('얼룩');
      still(b, { [cls]: order });
      const up = dialOf(f)!.now;
      if (up !== Number(label !== undefined)) wrong.push(`${stance} ${cls} ${skill ?? '공격'}: 표시 ${label ?? '없음'}, 얼룩 ${up}`);
      marked += Number(label !== undefined);
    }
    expect(marked).toBeGreaterThan(1);
    expect(wrong).toEqual([]);
  });

  it('반격 자세로 기다렸다가 되받아쳐도 표시대로다', () => {
    for (const law of LAWS) {
      const { b, f } = under(law);
      const w = hero(b, 'warrior');
      const label = boon(b, w, 'counter', hit(f).cmd);
      w.status.taunt = 2;
      Object.assign(f, { stance: 'normal', plan: { kind: 'attack' } });
      const ev = turn(b, { warrior: hit(f, 'counter') });
      expect(damage(ev, f)).toHaveLength(1);
      expect(dialOf(f)!.now, law.id).toBe(Number(label !== undefined));
    }
  });

  it('함께 나설 짝이 바뀐 것을 써먹어도 얼룩이 쌓이므로, 그 합격기에도 얼룩을 표시한다', () => {
    const { b, f } = under(note('job', { gains: 'rogue', loses: 'taoist' }));
    const cmd: Command = { kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid };
    const label = boon(b, hero(b, 'warrior'), 'normal', cmd);
    still(b, { warrior: does(cmd) });
    expect(dialOf(f)!.now).toBe(1);
    expect(label).toBe('얼룩');
  });

  it('앞사람이 왕을 굳히기로 했으면, 고친 내역을 읽는다고 하지 않는다', () => {
    const b = hardy(court('finalking', PARTY));
    const f = foe(b);
    const given = { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') };
    const text = read(b, 'warrior', given);
    expect(used(turn(b, given), f)).toEqual([]);
    expect(b.law).toBeNull();
    expect(text).not.toContain('다음 턴부터 세상이 바뀐다');
  });

  it('맞바뀐 동안에는 왕의 자세를 풀어 쓴 말도 뒤바뀐다', () => {
    const { b, f } = under(note('swap'));
    const w = hero(b, 'warrior');
    f.stance = 'guard';
    expect(blow(b, w, f, 'normal')).toBeGreaterThan(blow(b, w, { ...f, stance: 'normal' }, 'normal'));
    expect(readStance(b, w, f)).not.toContain('반만 들어간다');
  });

  it('천벌로 무너져도 세상은 바뀐 그대로라, 고친 내역부터 말한다', () => {
    const { b, f } = under(note('basic'));
    f.status.broken = 2;
    expect(read(b)).toContain('기본 공격으로 때리면 얼룩이 진다');
  });
});

describe('하늘문 둘레 몹의 글', () => {
  /** 그냥 때리려는 적들과 선 싸움 */
  const quiet = (mobs: DenMob[], heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const read = (b: Battle, cls: ClassId = 'mage', given: Orders = {}): string | null => {
    const v = look(b, hero(b, cls), given);
    return advice(v.b, hero(b, cls), false, given, v.turn);
  };
  const num = (re: RegExp, text: string | null): number => Number(re.exec(text!)![1]);
  /** 자세를 잡고 가만히 있는다 */
  const pose = (stance: StanceId): Order => does({ kind: 'rest' }, stance);

  it('밀려 있다고 한 뒤로 말한 만큼 더 때려 두면 쓰러지고, 하나 모자라면 쓰러지지 않는다', () => {
    const b = quiet(['xhopper', 'xfrog'], ['warrior']);
    const order = { warrior: hit(foe(b)) };
    const dealt = [0, 0];
    const c0 = structuredClone(b);
    for (const i of [0, 1]) dealt[i] = damage(still(c0, order), foe(c0)).at(0)!;
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const f = foe(c);
      f.hp = sum(dealt) + short;
      still(c, order);
      expect(readNature(c, f)).toBe(`${TRAITS.late.name}. ${dealt[0]}만큼 밀려 있다. ${dealt[1]! + short}만큼 더 때려 두면 쓰러진다`);
      still(c, order);
      if (short === 0) expect(readNature(c, f)).toContain('넉넉히 때려 두었다. 곧 쓰러지니');
      still(c);
      expect(f.hp > 0, `${short}만큼 모자람`).toBe(short === 1);
    }
  });

  it('말한 수를 넘기는 한 방에만 도로 가득 찬다', () => {
    const b = quiet(['xfrog', 'xhopper'], ['warrior']);
    const order = { warrior: hit(foe(b)) };
    const [dealt] = damage(still(structuredClone(b), order), foe(b));
    for (const over of [false, true]) {
      const c = structuredClone(b);
      const f = foe(c);
      f.hp = Math.ceil(dealt! / TRAITS.overflow.by) - Number(over);
      expect(dealt! > num(/한 방에 (\d+)/, readNature(c, f))).toBe(over);
      still(c, order);
      expect(f.hp).toBe(over ? f.maxHp : 0);
    }
  });

  it('말한 만큼은 되는 한 대만 등딱지에 들어간다', () => {
    const b = quiet(['clubdino'], ['warrior', 'mage']);
    const order = { mage: cast(hero(b, 'mage'), 'fire', foe(b)) };
    foe(b).maxHp = 1;
    const [dealt] = damage(still(structuredClone(b), order), foe(b));
    // 문턱을 읽으려고, 반드시 튕길 만큼 약한 사람을 세운다
    hero(b, 'warrior').atk = 1;
    for (const short of [0, 1]) {
      const c = structuredClone(b);
      const f = foe(c);
      f.maxHp = Math.floor((dealt! + short) / TRAITS.thick.by);
      const weak = thwarted(c, hero(c, 'warrior'), 'guard', { kind: 'attack', target: f.uid }, f)!;
      expect([weak.sum, num(/한 대에 (\d+)만큼/, weak.why)]).toEqual(['튕긴다', dealt! + short]);
      expect(damage(still(c, order), f).length, `${short}만큼 모자람`).toBe(1 - short);
    }
  });

  it('미어캣이 알려 준다고 하면 첫 공격이 빗나가고, 앞사람이 먼저 치기로 했으면 그 말을 하지 않는다', () => {
    const b = quiet(['camel', 'meerkat'], ['warrior', 'rogue']);
    quick(hero(b, 'rogue'));
    const [f, w] = [foe(b), hero(b, 'warrior')];
    const cmd = { kind: 'attack', target: f.uid } as const;
    expect(thwarted(b, w, 'normal', cmd, f)).toMatchObject({ sum: '피한다' });
    expect(damage(still(structuredClone(b), { warrior: hit(f) }), f)).toEqual([]);
    const given = { rogue: hit(f) };
    const v = look(b, w, given);
    expect(thwarted(v.turn, v.me, 'normal', cmd, foe(v.turn))).toBeNull();
    expect(readNature(v.turn, foe(v.turn, 1))).toContain('이번 턴에는 이미 알렸다');
    expect(damage(still(b, { ...given, warrior: hit(f) }), f)).toHaveLength(1);
  });

  it('신기루만 친다고 한 공격은 빗나가고, 말한 대로 수비 자세로 늦게 치면 맞는다', () => {
    const b = quiet(['fennec'], ['warrior']);
    const f = foe(b);
    hero(b, 'warrior').spd = 500;
    const tried = (stance: StanceId): [boolean, boolean] => {
      const c = structuredClone(b);
      const hazed = thwarted(c, hero(c, 'warrior'), stance, { kind: 'attack', target: f.uid }, foe(c));
      return [hazed?.why.includes('신기루만 친다') ?? false, damage(turn(c, { warrior: hit(f, stance) }), foe(c)).length > 0];
    };
    expect([tried('normal'), tried('first'), tried('guard')]).toEqual([[true, false], [true, false], [false, true]]);
  });

  it('늘 먼저 나가는 합격기와 매복에는, 수비 자세로 늦게 움직이라고 하지 않는다', () => {
    const b = quiet(['fennec']);
    b.momentum = 100;
    const f = foe(b);
    const moves: [ClassId, Extract<Command, { kind: 'skill' | 'combo' }>][] = [['warrior', { kind: 'combo', combo: 'cross', mate: 'rogue', target: f.uid }], ['rogue', { kind: 'skill', skill: 'hide', target: f.uid }]];
    for (const [cls, cmd] of moves) {
      if (cmd.kind === 'skill') cast(hero(b, cls), cmd.skill);
      const c = structuredClone(b);
      expect(damage(turn(c, { [cls]: does(cmd, 'guard') }), foe(c))).toEqual([]);
      expect(thwarted(b, hero(b, cls), 'guard', cmd, f)!.why, cmd.kind).not.toContain('수비나 반격 자세로');
    }
  });

  it('덮친다고 한 줄이 맞고, 그 줄이 모두 수비로 받으면 말한 대로 공이 부서진다', () => {
    const b = hardy(pit(PARTY, ['dungbeetle']));
    for (const [row, name] of [[0, '앞줄'], [1, '뒷줄']] as const) {
      const f = foe(b);
      const line = PARTY.filter((c) => hero(b, c).row === row);
      const rest = PARTY.filter((c) => hero(b, c).row !== row);
      expect(f.tell?.text).toBe(`${name}을 덮친다`);
      for (const c of line) expect(read(b, c)).toContain(`${name}을 덮치려 한다. 그 줄이 모두 수비로 받으면 공이 부서진다`);
      for (const c of rest) expect(read(b, c)).toBeNull();
      const breaks = (guards: ClassId[]): boolean => {
        const c = structuredClone(b);
        const ev = turn(c, Object.fromEntries(guards.map((x) => [x, pose('guard')])));
        expect(prey(ev, foe(c)).sort()).toEqual([...line].sort());
        return has(foe(c), 'broken');
      };
      expect([breaks(line), breaks(line.slice(1)), breaks(rest)]).toEqual([true, false, false]);
      turn(b);
    }
  });

  it('덮칠 줄에 선 사람이 없어 다른 줄이 맞을 때에도, 맞을 사람에게 알린다', () => {
    const b = hardy(pit(['warrior', 'rogue'], ['dungbeetle']));
    turn(b);
    const text = read(b, 'warrior') ?? '';
    expect(prey(turn(b), foe(b)).sort()).toEqual(['rogue', 'warrior']);
    expect(text).toContain('덮치려 한다');
  });

  it('기습에 허를 찔려 가만히 있는 턴에는, 쇠똥구리가 덮친다고 하지 않는다', () => {
    const b = stage({ heroes: PARTY, mobs: ['dungbeetle'], more: { ambush: true } });
    const text = readNature(b, foe(b));
    expect(prey(turn(b), foe(b))).toEqual([]);
    expect(text).not.toContain('이번에는');
  });

  it('몇 번째로 움직이는 사람이 잠든다고 하면, 그 번째 사람만 잠든다', () => {
    for (let count = 1; count < TRAITS.counting.turns; count++) {
      const b = quiet(['cloudsheep']);
      foe(b).mem.count = count;
      PARTY.forEach((c, i) => (hero(b, c).spd = 900 - i * 200));
      const text = readNature(b, foe(b))!;
      const n = text.includes('바로 다음에') ? 1 : num(/앞으로 (\d)번째로/, text);
      still(b, Object.fromEntries(PARTY.map((c) => [c, hit(foe(b))])));
      expect(PARTY.filter((c) => has(hero(b, c), 'stun')), `${count}마리를 센 뒤`).toEqual([PARTY[n - 1]]);
    }
  });

  it('앞사람까지 세어 지금 움직이면 잠든다고 하고, 말한 대로 쉬면 잠들지 않는다', () => {
    const b = quiet(['cloudsheep']);
    foe(b).mem.count = TRAITS.counting.turns - 2;
    quick(hero(b, 'rogue'));
    const given = { rogue: hit(foe(b)) };
    expect(read(b, 'warrior') ?? '').not.toContain('지금 움직이면');
    expect(read(b, 'warrior', given)).toContain(`지금 움직이면 ${TRAITS.counting.turns}마리째라 잠든다`);
    const sleeps = (order: Order): boolean => {
      const c = structuredClone(b);
      still(c, { ...given, warrior: order });
      return has(hero(c, 'warrior'), 'stun');
    };
    expect([sleeps(hit(foe(b))), sleeps(REST)]).toEqual([true, false]);
  });

  it.each([['cloudjelly', 'raincloud'], ['thunderbare', 'drumbolt']] as const)('곁의 %s가 일을 벌이려 해도, 내가 잠들 차례인 것부터 알린다', (mob, skill) => {
    const b = quiet(['cloudsheep', mob]);
    Object.assign(will(foe(b, 1), skill, 'warrior'), { charging: skill === 'drumbolt' });
    const u = hero(b, 'warrior');
    const drowsy = (slots: SkillId[]): (string | null)[] => {
      u.slots = slots;
      return [0, TRAITS.counting.turns - 1].map((count) => {
        foe(b).mem.count = count;
        return read(b, 'warrior');
      });
    };
    const [before, after] = drowsy(['pierce']);
    expect(before).toMatch(/비를 뿌리려|벼락/);
    expect(after).toContain('지금 움직이면');
    // 모은 기를 끊을 수 있으면 그것부터 알린다
    if (skill === 'drumbolt') expect(drowsy(['quake'])[1]).toContain('쓰면 끊긴다');
  });

  it('비가 내리려 해도, 내가 곧 쓰러질 사람을 살릴 수 있으면 그것부터 알린다', () => {
    const b = quiet(['cloudsheep', 'cloudjelly']);
    will(foe(b, 1), 'raincloud');
    hero(b, 'mage').hp = 1;
    foe(b).mem.count = TRAITS.counting.turns - 1;
    expect([read(b, 'taoist'), read(b, 'warrior')]).toEqual([expect.stringContaining('위험하다'), expect.stringContaining('지금 움직이면')]);
  });

  it('금강불괴를 걸기로 했으면 다섯째로 움직여도 잠들지 않으므로, 잠든다고 하지 않는다', () => {
    const b = quiet(['cloudsheep']);
    foe(b).mem.count = TRAITS.counting.turns - 2;
    const given = { taoist: cast(hero(b, 'taoist'), 'vajra') };
    const text = read(b, 'warrior', given) ?? '';
    still(b, { ...given, warrior: hit(foe(b)) });
    expect([foe(b).mem.count, has(hero(b, 'warrior'), 'stun')]).toEqual([0, false]);
    expect(text).not.toContain('잠든다');
  });

  it('시험 표적은 말한 번수만큼만 도로 가득 찬다', () => {
    const b = quiet(['dummy'], ['warrior']);
    const f = foe(b);
    for (let left = TRAITS.testrun.turns; left > 0; left--) {
      expect(num(/앞으로 (\d)번 더 가득 찬다/, readNature(b, f))).toBe(left);
      still(b, { warrior: hit(f) });
      expect(f.hp).toBe(f.maxHp);
    }
    expect(readNature(b, f)).toContain('더는 채우지 못한다');
    still(b, { warrior: hit(f) });
    expect(f.hp).toBeLessThan(f.maxHp);
  });

  it('이미 맞아 본 수와 맞바람을 맞는 기술은 말한 만큼만 듣는다', () => {
    const b = quiet(['noname'], ['mage', 'warrior']);
    const [f, m] = [foe(b), hero(b, 'mage')];
    m.maxMp = m.mp = 9_999;
    const order = { mage: cast(m, 'fire', f) };
    const fire = { kind: 'skill', skill: 'fire', target: f.uid } as const;
    expect(thwarted(b, m, 'normal', fire, f)).toBeNull();
    const [first] = damage(still(b, order), f);
    const told = num(/맞아 본 수라 (\d+)%만/, thwarted(b, m, 'normal', fire, f)!.why) / 100;
    expect(near(damage(still(b, order), f)[0]! / first!, told)).toBe(true);

    const c = quiet(['cloudjelly', 'wildgoose'], ['mage', 'warrior']);
    const at0 = { ...fire, target: foe(c).uid };
    const windy = num(/맞바람에 (\d+)%만/, thwarted(c, hero(c, 'mage'), 'normal', at0, foe(c))!.why) / 100;
    const dealt = (daze: boolean): number => {
      const x = structuredClone(c);
      if (daze) foe(x, 1).status.stun = 2;
      return damage(still(x, { mage: cast(hero(x, 'mage'), 'fire', foe(x)) }), foe(x))[0]!;
    };
    expect(dealt(false) / dealt(true)).toBeCloseTo(windy, 1);
    // 가까이서 치면 바람을 타지 않는다
    expect(thwarted(c, hero(c, 'warrior'), 'normal', { kind: 'attack', target: foe(c, 1).uid }, foe(c, 1))).toBeNull();
  });

  it('놀란다고 한 기술을 쓰면 말한 만큼 다치고, 한 번에 쓰러뜨리거나 조용한 기술이면 놀라지 않는다', () => {
    const b = quiet(['reindeer', 'reindeer']);
    for (const f of foes(b)) f.atk = 1000;
    b.momentum = 100;
    const m = quick(hero(b, 'mage'));
    m.slots = ['thunder', 'fire', 'meteor'];
    const thunder = { kind: 'skill', skill: 'thunder' } as const;
    const n = num(/나는 약 (\d+)만큼 다친다/, startles(b, m, 'normal', thunder));
    const ev = still(structuredClone(b), { mage: does(thunder) });
    expect(near(sum(damage(ev, m)), n, 0.08)).toBe(true);
    for (const skill of ['fire', 'meteor'] as const) {
      const calm = { kind: 'skill', skill, target: foe(b).uid } as const;
      expect(startles(b, m, 'normal', calm), skill).toBeNull();
      const quietly = still(structuredClone(b), { mage: does(calm) });
      expect([all(quietly, 'skill').map((e) => e.skill), used(quietly, foe(b))]).toEqual([[skill], []]);
    }
    // 때리지 않는 합격기에도 놀란다
    const ward = { kind: 'combo', combo: 'bulwark', mate: 'taoist' } as const;
    expect(startles(b, hero(b, 'warrior'), 'normal', ward)).toContain('놀란다');
    expect(used(still(structuredClone(b), { warrior: does(ward) }), foe(b))).toHaveLength(1);
    for (const f of foes(b)) f.hp = 1;
    expect(startles(b, m, 'normal', thunder)).toBeNull();
    expect(damage(still(b, { mage: does(thunder) }), m)).toEqual([]);
  });

  it('나팔을 불면 하나 온다고 하고, 말한 대로 기를 끊으면 오지 않는다', () => {
    const b = quiet(['crestdino']);
    const f = foe(b);
    Object.assign(f, { plan: { kind: 'charge', skill: 'hornblast' } });
    hero(b, 'mage').slots = ['shock'];
    expect(read(b)).toContain(`다음 턴에 갈퀴발톱이 하나 온다. ${SKILLS.shock.name}를 아껴 두었다가 그때 끊는다`);
    turn(b);
    expect(read(b)).toBe(`나팔을 불면 갈퀴발톱이 하나 온다. 선공 자세로 ${SKILLS.shock.name}를 쓰면 끊긴다`);
    expect(breaks(b, f)).toBe(`지금 쓰면 ${subject(f.name)} 모은 기를 끊는다`);
    const comes = (orders: Partial<Record<ClassId, Order>>): MobId[] => all(turn(structuredClone(b), orders), 'join').flatMap((e) => e.unit.mob ?? []);
    expect(comes({})).toEqual(['clawdino']);
    expect(comes({ mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') })).toEqual([]);
  });

  it('올 수 있는 만큼 다 왔으면, 나팔을 불어도 하나 온다고 하지 않는다', () => {
    const b = quiet(['crestdino']);
    const f = foe(b);
    const { most } = MOB_SKILLS.hornblast.drops!;
    for (let i = 0; i <= most; i++) {
      Object.assign(f, { stance: 'normal', charging: null, plan: { kind: 'charge', skill: 'hornblast' } });
      const text = read(b);
      turn(b);
      expect(all(turn(b), 'join').length, `${i + 1}번째 나팔`).toBe(i < most ? 1 : 0);
      if (i === most) expect(text).not.toContain('하나 온다');
      else expect(text).toContain('하나 온다');
    }
  });

  it('벼락은 말한 대로 젖은 것부터 맞고, 기를 끊으면 떨어지지 않는다', () => {
    const b = quiet(['thunderbare', 'cloudjelly']);
    const [f, wet] = [foe(b), foe(b, 1)];
    Object.assign(f, { plan: { kind: 'charge', skill: 'drumbolt' } });
    expect(read(b)).toBe(`${subject(f.name)} 북을 치려 한다. 다음 턴에 아무에게나 벼락이 떨어진다. 젖은 것부터 맞는다`);
    turn(b);
    for (const x of b.units) delete x.status.wet;
    wet.status.wet = 3;
    Object.assign(wet, { plan: { kind: 'idle' } });
    hero(b, 'mage').slots = ['shock'];
    expect(read(b)).toBe(`아무에게나 벼락이 떨어진다. 젖은 것부터 맞는다. 선공 자세로 ${SKILLS.shock.name}를 쓰면 끊긴다`);
    for (let seed = 1; seed <= 6; seed++) expect(prey(turn({ ...structuredClone(b), rng: makeRng(seed) }), f)).toEqual([wet.uid]);
    expect(used(turn(b, { mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') }), f)).toEqual([]);
  });

  it('전기를 나눠 주려는 것을, 말한 대로 번개로 치면 전구가 나가고 마비시키면 막는다', () => {
    const b = quiet(['bulbfly', 'windchick']);
    const f = foe(b);
    will(f, 'chargeup');
    const m = hero(b, 'mage');
    m.slots = ['thunder'];
    expect(read(b)).toContain(`선공 자세로 ${josa(SKILLS.thunder.name, '을', '를')} 쓰면 전구가 나간다`);
    const c = structuredClone(b);
    expect(used(turn(c, { mage: cast(hero(c, 'mage'), 'thunder', undefined, 1, 'first') }), f)).toEqual([]);
    expect(readNature(c, foe(c))).toContain('전구가 나가 있다');
    m.slots = ['shock'];
    expect(read(b)).toContain(`움직이기 전에 ${SKILLS.shock.name}를 걸면 막는다`);
    expect(used(turn(structuredClone(b), { mage: cast(m, 'shock', f, 1, 'first') }), f)).toEqual([]);
    expect(used(turn(b), f)).toEqual(['chargeup']);
  });

  it('베껴 붙이려는 것을 말한 대로 마비시키면 막고, 두면 하나가 붙는다', () => {
    const b = quiet(['copypaste', 'noname']);
    const f = will(foe(b), 'pastebox');
    hero(b, 'mage').slots = ['shock'];
    expect(read(b)).toContain(`베껴 붙이려 한다. 움직이기 전에 ${SKILLS.shock.name}를 걸면 막는다`);
    const joins = (orders: Partial<Record<ClassId, Order>>): number => all(turn(structuredClone(b), orders), 'join').length;
    expect([joins({}), joins({ mage: cast(hero(b, 'mage'), 'shock', f, 1, 'first') })]).toEqual([1, 0]);
  });

  it('비에 젖으면 적힌 배로 번개는 더 아프고 불은 덜 듣는다', () => {
    const b = quiet(['cloudjelly'], ['mage', 'warrior']);
    will(foe(b), 'raincloud');
    expect(read(b)).toContain('젖으면 번개는 더 아프고 불은 덜 듣는다');
    const c = structuredClone(b);
    turn(c);
    expect(c.units.every((x) => has(x, 'wet'))).toBe(true);
    const [bolt, fire] = [...STATUSES.wet.desc.matchAll(/([\d.]+)배/g)].map((x) => Number(x[1]));
    const dealt = (x: Battle, id: SkillId, wet: boolean): number => {
      const y = structuredClone(x);
      if (wet) foe(y).status.wet = 2;
      return damage(still(y, { mage: cast(hero(y, 'mage'), id, foe(y)) }), foe(y))[0]!;
    };
    expect(dealt(b, 'thunder', true) / dealt(b, 'thunder', false)).toBeCloseTo(bolt!, 1);
    expect(dealt(b, 'fire', true) / dealt(b, 'fire', false)).toBeCloseTo(fire!, 1);
  });

  it('태엽을 감느라 멎었다고 한 턴에는 가만히 있고, 붙은 부품은 말한 번수만 막는다', () => {
    const b = hardy(pit(['warrior'], ['windchick', 'tindog']));
    const f = until(b, (u) => u.form === 1);
    expect([f.tell?.text, readNature(b, f)]).toEqual(['태엽을 감는다', `${TRAITS.unwind.name}. 도로 감느라 멎어 있다. 지금 몰아친다`]);
    const dog = foe(b, 1);
    Object.assign(dog, { hp: 1, plan: { kind: 'idle' } });
    const ev = turn(b, { warrior: hit(dog) });
    expect([prey(ev, f), fell(ev, dog)]).toEqual([[], true]);
    const n = num(/앞으로 (\d)대를 막는다/, readNature(b, f));
    for (let i = 0; i < n; i++) {
      expect(readNature(b, f)).toContain(`앞으로 ${n - i}대를 막는다`);
      still(b, { warrior: hit(f) });
    }
    expect(readNature(b, f)).not.toContain('막는다.');
  });

  it('한 번 더 맞으면 언다고 하면 그대로 되고, 말한 대로 쉬거나 불을 쓰면 얼지 않는다', () => {
    const b = quiet(['seal'], ['mage', 'warrior']);
    const [f, m] = [foe(b), hero(b, 'mage')];
    m.status.chilled = Infinity;
    m.mem.chilled = TRAITS.chiller.turns - 1;
    expect(read(b)).toContain('한 번 더 맞으면 언다');
    const iced = (order: Order): boolean => {
      const c = structuredClone(b);
      Object.assign(foe(c), { plan: { kind: 'skill', skill: 'frostbreath', target: m.uid } });
      turn(c, { mage: order });
      return has(hero(c, 'mage'), 'stun');
    };
    expect([iced(hit(f, 'first')), iced(does({ kind: 'rest' }, 'first')), iced(cast(m, 'fire', f, 1, 'first'))]).toEqual([true, false, false]);
  });

  it('방금 얼었다 풀려 버티는 사람에게는, 이대로 두면 언다고 하지 않는다', () => {
    const b = quiet(['seal'], ['warrior', 'mage']);
    const w = hero(b, 'warrior');
    Object.assign(w.status, { chilled: Infinity, steady: 3 });
    w.mem.chilled = TRAITS.chiller.turns;
    const text = read(b, 'warrior') ?? '';
    still(b, { warrior: hit(foe(b)) });
    expect(has(w, 'stun')).toBe(false);
    expect(text).not.toContain('이대로 턴이 끝나면 언다');
  });

  it('버티는 사람은 한 번 더 맞아도 얼지 않으므로, 한 번 더 맞으면 언다고 하지 않는다', () => {
    const b = quiet(['seal'], ['mage']);
    const [f, m] = [foe(b), hero(b, 'mage')];
    Object.assign(m.status, { chilled: Infinity, steady: 3 });
    m.mem.chilled = TRAITS.chiller.turns - 1;
    const text = read(b) ?? '';
    will(f, 'frostbreath', m.uid);
    turn(b, { mage: hit(f, 'first') });
    expect([m.mem.chilled, has(m, 'stun')]).toEqual([TRAITS.chiller.turns, false]);
    expect(text).not.toContain('한 번 더 맞으면 언다');
  });

  it('모두 보통이 아닌 자세를 잡으면, 적힌 대로 갈퀴발톱이 맴돌기만 한다', () => {
    const b = quiet(['clawdino']);
    const bitten = (c: Battle, stance: StanceId): string[] => prey(turn(c, Object.fromEntries(PARTY.map((x) => [x, pose(stance)]))), foe(c));
    expect([bitten(structuredClone(b), 'normal').length, bitten(structuredClone(b), 'guard')]).toEqual([1, []]);
    // 호령한 사람이 있으면 그 사람을 문다
    hero(b, 'warrior').status.taunt = 3;
    expect(bitten(b, 'guard')).toEqual(['warrior']);
  });

  it('꺼진 전구 반딧불은 돋우지만 못할 뿐 그대로 때리므로, 턴을 쉰다고 적지 않는다', () => {
    const b = quiet(['bulbfly', 'windchick']);
    const f = foe(b);
    turn(b, { mage: cast(quick(hero(b, 'mage')), 'thunder') });
    expect(f.form).toBe(1);
    expect(prey(turn(b), f)).toHaveLength(1);
    expect(BESTIARY.bulbfly![1]).not.toContain('쉰다');
  });

  it('미정은 턴마다 지금의 성질을 알리고, 지난 턴과 같은 것은 나오지 않는다', () => {
    const b = hardy(pit(PARTY, ['todo']));
    const f = foe(b);
    const seen: string[] = [];
    for (let i = 0; i < 24; i++) {
      const { name } = TRAITS[traitOf(f)!.id];
      expect(readNature(b, f)!.startsWith(`지금은 ${name}. `)).toBe(true);
      // 날쌘 턴에는 날쌘 몹처럼 피할 수 있는지를 띄운다
      if (name !== TRAITS.nimble.name) expect(f.tell?.text).toBe(`지금은 ${name}`);
      expect(name).not.toBe(seen.at(-1));
      seen.push(name);
      turn(b);
    }
    expect(new Set(seen).size).toBeGreaterThan(3);
  });

  it('미정이 날쌘 턴에 앞사람의 공격을 피하기로 되어 있으면, 가벼운 공격부터 보내라고 하지 않는다', () => {
    const b = quiet(['todo'], ['warrior', 'rogue']);
    const [f, w] = [foe(b), hero(b, 'warrior')];
    const todo = MOBS.todo.trait;
    f.mem.guise = todo?.id === 'todo' ? todo.draws.findIndex((t) => t.id === 'nimble') : -1;
    const given = { rogue: hit(f, 'first') };
    const v = look(b, w, given);
    const text = readNature(v.turn, foe(v.turn), v.me);
    expect(damage(still(b, { ...given, warrior: hit(f) }), f)).toHaveLength(1);
    expect(text).not.toContain('가벼운 공격을 먼저 보낸다');
  });
});

describe('새 사건을 보여 주는 차례', () => {
  const kinds = (ev: BattleEvent[], want: BattleEvent['t'][]): string[] => ev.filter((e) => want.includes(e.t)).map((e) => ('uid' in e ? `${e.t} ${e.uid}` : e.t));
  /** 한 사람이나 한 적에게 벌어진 일의 앞뒤 */
  const lives = (ev: BattleEvent[]): Record<string, string[]> => {
    const out: Record<string, string[]> = {};
    for (const e of ev) if ('uid' in e) (out[e.uid] ??= []).push(e.t);
    return out;
  };

  it('넘치거나 마저 하려는 것은, 함께 맞은 것이 모두 다친 뒤에 보인다', () => {
    const b = hardy(pit(['mage'], ['xfrog', 'xpheasant', 'xwolf', 'xpheasant']));
    foe(b).hp = 10;
    foe(b, 2).hp = 10;
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'thunder') });
    const shown = arrange(ev);
    const cut = shown.slice(at(shown, { t: 'skill' }) + 1, at(shown, { t: 'exp' }));
    expect(kinds(cut, ['damage', 'quirk', 'heal'])).toEqual(['damage e2', 'damage e3', 'damage e4', 'quirk e1', 'heal e1', 'quirk e3']);
    expect(lives(shown)).toEqual(lives(ev));
  });

  it('날갯바람은 줄이 모두 맞은 뒤에 자세가 풀린다', () => {
    const b = hardy(pit(PARTY, ['pterosaur']));
    will(quick(foe(b)), 'winggust');
    const shown = arrange(turn(b, Object.fromEntries(PARTY.map((c) => [c, hit(foe(b), 'guard')]))));
    expect(kinds(shown.slice(0, at(shown, { t: 'momentum' })), ['damage', 'quirk'])).toEqual(['damage warrior', 'damage rogue', 'quirk warrior', 'quirk rogue']);
  });

  it('줄줄이 넘어질 때, 넘어왔다는 말이 그 피해보다 먼저 보인다', () => {
    const b = hardy(pit(['mage'], ['lemming', 'lemming', 'lemming']));
    for (const i of [0, 1]) foe(b, i).hp = 10;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    const shown = arrange(ev);
    expect(kinds(shown, ['damage', 'quirk'])).toEqual(['damage e1', 'quirk e2', 'damage e2', 'quirk e3', 'damage e3']);
    expect(lives(shown)).toEqual(lives(ev));
  });

  it('별똥별이 떨어진 턴에도, 턴이 끝날 때 벌어지는 일은 벌어진 차례대로 보인다', () => {
    const b = hardy(pit(['mage'], ['dummy', 'xhopper', 'penguin', 'penguin']));
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    foe(b, 1).mem.due = 50;
    foe(b, 2).hp = 5_000;
    const ev = still(b);
    const [shown, from] = [arrange(ev), at(ev, { t: 'quirk' })];
    expect(kinds(ev.slice(from), ['quirk', 'damage', 'heal', 'even'])).toEqual(['quirk e2', 'damage e2', 'quirk e1', 'heal e1', 'even']);
    expect(shown.slice(from)).toEqual(ev.slice(from));
  });
});

describe('자세의 설명', () => {
  it.each([null, 'slow', 'swap', 'basic', 'job'] as const)('그 세상에서 벌어지는 일과 같은 말을 한다: %s', (id) => {
    const b = stage({ heroes: ['warrior'], mobs: ['finalking'], boss: 'finalking' });
    b.law = id && { id, up: 1.5, down: 0.6, gains: 'warrior' };
    const u = hero(b, 'warrior');
    for (const pose of STANCE_IDS) {
      const says = poseSays(b, pose, u);
      const [mine, plain, deal] = [turnOf(b, u, pose), turnOf(b, u, 'normal'), STANCES[readAs(b, pose)].deal];
      expect([/먼저 움직/.test(says), /늦게 움직|기다렸다가/.test(says)], `${pose} 차례`).toEqual([mine > plain, mine < plain]);
      expect([/더 세게 때리/.test(says), /약하게 때/.test(says)], `${pose} 힘`).toEqual([deal > 1, deal < STANCES.counter.deal]);
    }
  });
});

it.each([null, 'slow'] as const)('왕에게 거는 마비는 말한 자세로 걸어야 그 턴을 막는다: %s', (id) => {
  const b = hardy(court('finalking', ['mage']));
  b.law = id && { id, up: 1, down: 1 };
  const stops = (pose: StanceId): boolean => {
    const c = structuredClone(b);
    will(foe(c), 'partsrain');
    return used(turn(c, { mage: cast(hero(c, 'mage'), 'shock', foe(c), 1, pose) }), foe(c)).length === 0;
  };
  const says = stunSays(b, foe(b));
  for (const pose of ['first', 'guard'] as const) expect(stops(pose), pose).toBe(says.includes(STANCES[pose].name));
});

it.each([null, 'slow', 'swap'] as const)('왕보다 늦게 걸리는 먼저 걸리는 기술은 이번 턴에 덕이 없다고 알린다: %s', (id) => {
  const b = stage({ heroes: PARTY, mobs: ['finalking'], boss: 'finalking' });
  b.law = id && { id, up: 1, down: 1 };
  for (const skill of SKILL_IDS.filter((x) => SKILLS[x].swift)) {
    const last = turnOf(b, hero(b, SKILLS[skill].cls), 'normal', { kind: 'skill', skill }) < turnOf(b, foe(b), 'normal');
    expect(belated(b, skill)?.includes('맨 나중에') ?? false, skill).toBe(last);
  }
  expect(SKILL_IDS.filter((x) => !SKILLS[x].swift && belated(b, x))).toEqual([]);
});

it('기계에게 듣지 않는 상태를 도감과 정보 창에 적는다', () => {
  for (const id of Object.keys(BESTIARY) as MobId[]) {
    const told = (fighting: boolean): string => JSON.stringify(beastEntry(id, MOBS[id].level, { fighting }).notes);
    for (const f of [true, false]) expect(told(f).includes('중독, 겁먹음, 홀림이 듣지 않는다'), id).toBe(MOBS[id].numb === true);
  }
});

describe('하늘문 둘레의 글의 꼴', () => {
  const dens = DEN_IDS.map(denOf).filter((x) => x.land === 'void' && !x.ring);
  const groups: { king?: KingId; mobs: MobId[] }[] = dens.flatMap((x) => [...x.floor.groups.map((mobs) => ({ mobs })), { king: x.king, mobs: [x.king, ...escortOf(x.king)] }]);

  it('두 문장부터는 끝에도 마침표를 찍는다. 자료와 머리 위의 예고', () => {
    expect(dens).toHaveLength(7);
    const texts = new Set<string>([...Object.values(TRAITS).flatMap((t) => [t.desc, t.tip]), ...Object.values(STATUSES).map((s) => s.desc), ...Object.values(CHARMS).map((c) => c.desc), ...Object.values(DEN_LORE).flat()]);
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
