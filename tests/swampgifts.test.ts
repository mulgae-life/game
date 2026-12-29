import { describe, expect, it } from 'vitest';
import { BAD, debtors, forecast, has } from '../src/core/battle';
import { foeTarget } from '../src/core/battle/foes';
import type { Battle, BattleEvent, CharmId, ClassId, DenMob, KingId, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { CHARMS } from '../src/data/gear';
import { KING_IDS, MOBS } from '../src/data/mobs';
import { SKILLS } from '../src/data/skills';
import { STATUS_IDS, statusOf } from '../src/data/status';
import { all, blow, cast, court, damage, does, fell, foe, foes, frail, freeze, hardy, hero, hit, marks, near, PARTY, pit, plan, prey, quick, REST, rule, said, still, turn, until, used, will } from './kit';

// 이무기 늪 둘레의 노리개와 새 상태, 왕의 마비

describe('노리개', () => {
  /** 이 노리개를 단 사람이 끼어 있는 싸움 */
  const wearing = (charm: CharmId, heroes: ClassId[], mobs: DenMob[], who = heroes[0]!): Battle => {
    const b = pit(heroes, mobs);
    hero(b, who).charm = charm;
    return b;
  };
  /** 이 사람이 되찾은 체력을 차례대로 */
  const mends = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'heal').filter((e) => e.uid === u.uid).map((e) => e.amount);
  /** 사람마다 남은 체력의 몫을 정한다 */
  const worn = (b: Battle, share: Partial<Record<ClassId, number>>): void => {
    for (const [cls, n] of Object.entries(share)) {
      const u = b.units.find((x) => x.uid === cls)!;
      u.hp = Math.round(u.maxHp * n);
    }
  };

  it('빨대: 준 피해의 한 몫만큼, 저를 뺀 가장 다친 동료 하나가 낫는다', () => {
    const { pipes } = CHARMS.strawtube;
    const b = hardy(wearing('strawtube', ['warrior', 'rogue', 'mage'], ['dustbug']));
    // 단 사람이 가장 다쳤어도 저는 빠진다
    worn(b, { warrior: 0.1, rogue: 0.5, mage: 0.3 });
    const ev = still(b, { warrior: hit(foe(b)) });
    const [dealt] = damage(ev, foe(b));
    expect(PARTY.slice(0, 3).map((c) => mends(ev, hero(b, c)))).toEqual([[], [], [Math.round(dealt! * pipes!)]]);
  });

  it('빨대: 다른 사람이 준 피해나, 불에 타며 깎인 것으로는 낫지 않는다', () => {
    const b = hardy(wearing('strawtube', ['mage', 'rogue', 'warrior'], ['dustbug']));
    worn(b, { warrior: 0.3 });
    const other = still(b, { rogue: hit(foe(b)) });
    expect([damage(other, foe(b)).length, mends(other, hero(b, 'warrior'))]).toEqual([1, []]);
    Object.assign(foe(b), { status: { burn: 3 }, sting: { burn: 1_000 } });
    const burnt = still(b);
    expect([damage(burnt, foe(b), 'burn').length, mends(burnt, hero(b, 'warrior'))]).toEqual([1, []]);
  });

  it('빨대: 모두를 때리는 기술은 맞은 적마다 낫게 하고, 되받아친 것으로도 낫는다', () => {
    const { pipes } = CHARMS.strawtube;
    const b = hardy(wearing('strawtube', ['mage', 'warrior'], ['dustbug', 'moneybug', 'pupa']));
    worn(b, { warrior: 0.2 });
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    expect(mends(ev, hero(b, 'warrior'))).toEqual(foes(b).map((u) => Math.round(damage(ev, u)[0]! * pipes!)));
    const c = hardy(wearing('strawtube', ['warrior', 'rogue'], ['dustbug']));
    worn(c, { rogue: 0.2 });
    Object.assign(foe(c), { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    hero(c, 'warrior').status.taunt = 1;
    const back = turn(c, { warrior: hit(foe(c), 'counter') });
    expect(mends(back, hero(c, 'rogue'))).toEqual([Math.round(damage(back, foe(c))[0]! * pipes!)]);
  });

  it('빨대: 다친 동료가 없거나 붙들려 있으면 아무도 낫지 않고, 쓰러진 사람을 일으키지 않는다', () => {
    const b = hardy(wearing('strawtube', ['warrior', 'rogue', 'mage'], ['dustbug']));
    expect(all(still(b, { warrior: hit(foe(b)) }), 'heal')).toEqual([]);
    hero(b, 'rogue').hp = 0;
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([all(ev, 'heal'), hero(b, 'rogue').hp]).toEqual([[], 0]);
    worn(b, { mage: 0.2 });
    hero(b, 'mage').status.gulped = 3;
    expect(all(still(b, { warrior: hit(foe(b)) }), 'heal')).toEqual([]);
  });

  /** 이 적이 여러 번 고를 때 노리는 사람들 */
  const picks = (b: Battle, u: Unit, reach: 'near' | 'any' = 'any'): string[] => [...new Set(Array.from({ length: 60 }, () => foeTarget(b, u, reach)!.uid))].sort();

  it('악어 눈물: 체력이 정해진 몫 아래로 내려가면 적이 다른 사람만 노린다', () => {
    const { shies } = CHARMS.croctear;
    const b = hardy(wearing('croctear', ['warrior', 'rogue'], ['dustbug']));
    const me = hero(b, 'warrior');
    me.hp = me.maxHp * shies!;
    expect(picks(b, foe(b), 'near')).toEqual(['rogue', 'warrior']);
    me.hp -= 1;
    expect(picks(b, foe(b), 'near')).toEqual(['rogue']);
    // 실제로 때리는 것도 그렇다. 더 다친 사람을 쫓는 적도 마찬가지다
    for (let i = 0; i < 12; i++) {
      me.hp = me.maxHp * shies! * 0.5;
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
      expect(prey(turn(b), foe(b)), `${i + 1}턴`).toEqual(['rogue']);
    }
    me.charm = null;
    expect(picks(b, foe(b), 'near')).toEqual(['rogue', 'warrior']);
  });

  it('악어 눈물: 노릴 다른 사람이 없거나 모두 울고 있으면 소용없다', () => {
    const b = hardy(wearing('croctear', ['warrior', 'rogue'], ['dustbug']));
    hero(b, 'rogue').charm = 'croctear';
    worn(b, { warrior: 0.2, rogue: 0.2 });
    expect(picks(b, foe(b), 'near')).toEqual(['rogue', 'warrior']);
    // 앞줄에 혼자 서 있으면 뒷줄이 있어도 가까운 공격은 저에게 온다
    const c = hardy(wearing('croctear', ['warrior', 'mage'], ['dustbug']));
    worn(c, { warrior: 0.2 });
    expect([picks(c, foe(c), 'near'), picks(c, foe(c), 'any')]).toEqual([['warrior'], ['mage']]);
  });

  it('악어 눈물: 호령한 사람과 모두를 때리는 기술은 피하지 못한다', () => {
    const b = hardy(wearing('croctear', ['warrior', 'rogue'], ['hippo']));
    worn(b, { warrior: 0.2 });
    hero(b, 'warrior').status.taunt = 3;
    expect(picks(b, foe(b), 'near')).toEqual(['warrior']);
    delete hero(b, 'warrior').status.taunt;
    expect(prey(turn(will(foe(b), 'bigyawn') && b), foe(b)).sort()).toEqual(['rogue', 'warrior']);
  });

  it('악어 눈물: 따로 겨누기로 정한 기술은 막지 못한다', () => {
    const b = hardy(wearing('croctear', ['warrior', 'rogue'], ['longhopper']));
    const u = foe(b);
    // 전사를 겨눈다고 알린 뒤에 전사가 크게 다쳤다
    hero(b, 'warrior').status.taunt = 99;
    until(b, (x) => x.charging !== null);
    expect([plan(u), u.tell?.target]).toEqual(['poledrop', 'warrior']);
    delete hero(b, 'warrior').status.taunt;
    worn(b, { warrior: 0.2 });
    expect(prey(turn(b), u)).toEqual(['warrior']);
  });

  it('악어 눈물: 학 선비는 맞수가 크게 다쳤어도 맞수를 친다', () => {
    const b = hardy(court('cranescholar', ['warrior', 'rogue'], { alone: true }));
    const [me, u] = [quick(hero(b, 'warrior')), foe(b)];
    me.charm = 'croctear';
    me.hp = me.maxHp * 0.2;
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
    expect(prey(turn(b, { warrior: hit(u) }), u)).toEqual(['warrior']);
  });

  it('먹물 벼루: 전투마다 한 번, 처음 오는 적의 기술을 딸린 상태까지 지운다', () => {
    const b = hardy(wearing('inkstone', ['warrior'], ['hippo', 'dustbug']));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    const yawn = (): BattleEvent[] => {
      freeze(b);
      return turn(will(u, 'bigyawn') && b);
    };
    const first = yawn();
    expect([damage(first, me), marks(first, 'drowsy'), all(first, 'block').map((e) => e.uid)]).toEqual([[], [], ['warrior']]);
    for (let i = 0; i < 3; i++) expect(damage(yawn(), me), `${i + 2}번째`).toHaveLength(1);
  });

  it('먹물 벼루: 기본 공격에는 쓰이지 않고 남아 있다', () => {
    const b = hardy(wearing('inkstone', ['warrior'], ['hippo']));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    for (let i = 0; i < 3; i++) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      expect(damage(turn(b), me)).toHaveLength(1);
    }
    expect(damage(turn(will(u, 'bigyawn') && b), me)).toEqual([]);
  });

  it('먹물 벼루: 무적인 동안에는 쓰이지 않고 남아 있다', () => {
    const b = hardy(wearing('inkstone', ['warrior'], ['hippo']));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    me.status.vajra = 1;
    expect(Array.from({ length: 3 }, () => (freeze(b), damage(turn(will(u, 'bigyawn') && b), me).length))).toEqual([0, 0, 1]);
  });

  it('먹물 벼루: 모두를 때리는 기술이면 제 몫만 막는다', () => {
    const b = hardy(wearing('inkstone', ['warrior', 'rogue', 'mage'], ['hippo'], 'rogue'));
    const ev = turn(will(foe(b), 'bigyawn') && b);
    expect((['warrior', 'rogue', 'mage'] as const).map((c) => damage(ev, hero(b, c)).length)).toEqual([1, 0, 1]);
  });

  it('먹물 벼루: 기술로 물고 늘어지거나 끌어내는 것도 지운다', () => {
    const b = hardy(wearing('inkstone', ['warrior'], ['croc']));
    expect(marks(turn(will(foe(b), 'chompdown') && b), 'bitten')).toEqual([]);
    expect(marks(turn(will(foe(b), 'chompdown') && b), 'bitten')).toEqual(['warrior']);
    const c = hardy(wearing('inkstone', ['warrior', 'mage'], ['fishspider'], 'mage'));
    expect(marks(turn(will(foe(c), 'hookpull', 'mage') && c), 'dragged')).toEqual([]);
    expect([hero(c, 'mage').row, marks(turn(will(foe(c), 'hookpull', 'mage') && c), 'dragged')]).toEqual([1, ['mage']]);
  });

  it('먹물 벼루: 누에 부인이 던진 실도 지워 아무도 묶이지 않고, 다음 실에는 묶인다', () => {
    const { knot } = rule('silklady', 'tie');
    const b = hardy(court('silklady', ['warrior', 'mage'], { alone: true }));
    const [u, me] = [foe(b), hero(b, 'warrior')];
    me.charm = 'inkstone';
    const tied = (): string[] => marks(turn(will(u, knot, me.uid) && b), 'tied').sort();
    expect([tied(), tied()]).toEqual([[], ['mage', 'warrior']]);
  });

  it('먹물 벼루: 먹물 선생이 턴 끝에 때리는 회초리도 적의 기술이라 지운다', () => {
    const { bans, cane } = rule('inkmaster', 'lesson');
    const b = hardy(court('inkmaster', ['warrior'], { alone: true }));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    me.charm = 'inkstone';
    until(b, (x) => bans[x.mem.ban!]!.id === 'idle');
    me.spent = [];
    const ev = still(b);
    expect([used(ev, u), damage(ev, me)]).toEqual([[cane], []]);
  });

  it('먹물 벼루: 피 부자가 거두는 이자도 지운다. 아무에게서도 거두지 못하면 살이 오르지 않는다', () => {
    const b = hardy(court('bloodrich', ['warrior', 'mage'], { alone: true }));
    const [rich, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    w.hp = 30_000;
    until(b, (x) => plan(x) === rule('bloodrich', 'loan').lend);
    // 전사 혼자 빚을 진다
    m.hp = m.maxHp;
    until(b, (x) => plan(x) === rule('bloodrich', 'loan').collect);
    w.charm = 'inkstone';
    const ev = turn(b);
    expect([damage(ev, w), debtors(b), rich.mem.fat, said(ev).includes('한 방울도 거두지 못했다')]).toEqual([[], [], 0, true]);
  });

  it('용 비늘: 턴마다 조금씩 더 아프게 때리되 끝이 있고, 첫 턴에는 더하지 않는다', () => {
    const { by, most } = CHARMS.dragonscale.ramps!;
    const b = hardy(wearing('dragonscale', ['warrior'], ['dustbug']));
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    for (let i = 0; i <= most + 2; i++) {
      freeze(b);
      expect(blow(b, me, u, 'normal') / blow(b, { ...me, charm: null }, u, 'normal'), `${i + 1}턴`).toBeCloseTo(1 + by * Math.min(most, i));
      const want = forecast(b, me, hit(u))!;
      expect(near(damage(still(b, { warrior: hit(u) }), u)[0]!, want, 0.08), `${i + 1}턴`).toBe(true);
    }
  });

  it('학 소매: 반격 자세로 되받아칠 때마다 조금 약하게 한 번 더 친다', () => {
    const { echoes } = CHARMS.cranesleeve;
    const b = hardy(wearing('cranesleeve', ['warrior'], ['dustbug', 'moneybug']));
    const [me, u, x] = [hero(b, 'warrior'), foe(b), foe(b, 1)];
    const answer = (): BattleEvent[] => {
      for (const f of [u, x]) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' } });
      return turn(b, { warrior: hit(u, 'counter') });
    };
    const ev = answer();
    for (const f of [u, x]) {
      const [first, second, ...rest] = damage(ev, f);
      expect(near(second! / first!, echoes!, 0.16), f.name).toBe(true);
      expect(rest).toEqual([]);
    }
    me.charm = null;
    expect(damage(answer(), u)).toHaveLength(1);
  });

  it('학 소매: 기본 공격에는 붙지 않고, 첫 대에 쓰러지면 더 치지 않는다', () => {
    const b = hardy(wearing('cranesleeve', ['warrior'], ['dustbug', 'moneybug']));
    const u = foe(b);
    expect(damage(still(b, { warrior: hit(u) }), u)).toHaveLength(1);
    freeze(b);
    Object.assign(frail(u), { stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([fell(ev, u), damage(ev, u).length]).toEqual([true, 1]);
  });

  it('글에 적힌 수가 자료와 같다', () => {
    const pct = (n: number): string => `${Math.round(n * 100)}%`;
    const { strawtube, croctear, dragonscale, cranesleeve, millwheel } = CHARMS;
    expect(strawtube.desc).toContain(pct(strawtube.pipes!));
    expect(croctear.desc).toContain(pct(croctear.shies!));
    expect(dragonscale.desc).toContain(pct(dragonscale.ramps!.by));
    expect(dragonscale.desc).toContain(`${dragonscale.ramps!.most}턴`);
    expect(cranesleeve.desc).toContain(pct(cranesleeve.echoes!));
    expect(millwheel.desc).toContain(pct(millwheel.alters!));
  });

  describe('물레', () => {
    const { alters } = CHARMS.millwheel;
    /** 앞 턴에 before를 하고 이번 턴에 now를 했을 때, 노리개가 없을 때에 견준 피해 */
    const lift = (before: (b: Battle) => Order, now: (b: Battle) => Order): number => {
      const dealt = (charm: CharmId | null): number => {
        const b = hardy(wearing('millwheel', ['rogue'], ['dustbug']));
        const me = hero(b, 'rogue');
        me.charm = charm;
        still(b, { rogue: before(b) });
        me.mp = me.maxMp;
        me.cooldown = {};
        me.status = {};
        // 앞 턴에 묻은 독은 세지 않는다
        return damage(still(b, { rogue: now(b) }), foe(b))[0]!;
      };
      return dealt('millwheel') / dealt(null);
    };
    const swing = (b: Battle): Order => hit(foe(b));
    const uses = (id: SkillId) => (b: Battle): Order => cast(hero(b, 'rogue'), id, foe(b));

    it('기술 다음의 기본 공격과, 기본 공격 다음의 기술이 더 아프다', () => {
      expect(lift(uses('backstab'), swing)).toBeCloseTo(1 + alters!, 1);
      expect(lift(swing, uses('backstab'))).toBeCloseTo(1 + alters!, 1);
      // 때리지 않는 기술도 기술이다
      expect(lift(uses('smoke'), swing)).toBeCloseTo(1 + alters!, 1);
    });

    it('같은 것을 이어 하거나 사이에 쉬면 그대로다', () => {
      expect(lift(swing, swing)).toBeCloseTo(1, 2);
      expect(lift(uses('backstab'), uses('backstab'))).toBeCloseTo(1, 2);
      expect(lift(() => REST, swing)).toBeCloseTo(1, 2);
      expect(lift(() => REST, uses('backstab'))).toBeCloseTo(1, 2);
    });

    it('첫 턴에는 더하지 않고, 두 턴 앞의 일은 보지 않는다', () => {
      const b = hardy(wearing('millwheel', ['rogue'], ['dustbug']));
      const [me, u] = [hero(b, 'rogue'), foe(b)];
      const gain = (): number => blow(b, me, u, 'normal') / blow(b, { ...me, charm: null }, u, 'normal');
      expect(gain()).toBeCloseTo(1);
      still(b, { rogue: uses('backstab')(b) });
      expect(gain()).toBeCloseTo(1 + alters!);
      still(b);
      expect(gain()).toBeCloseTo(1);
    });

    it('독칼처럼 기본 공격을 잇는 기술도 기술이라, 다음의 기본 공격이 더 아프다', () => {
      expect(SKILLS.venom.follows).toBe(true);
      expect(lift(uses('venom'), swing)).toBeCloseTo(1 + alters!, 1);
      expect(lift(swing, uses('venom'))).toBeCloseTo(1 + alters!, 1);
      expect(lift(uses('backstab'), uses('venom'))).toBeCloseTo(1, 2);
    });

    it('인과응보와 뒤늦게 떨어지는 별은 이번 턴에 친 것이 아니라 더하지 않는다', () => {
      const dealt = (charm: CharmId | null): number[] => {
        const b = hardy(wearing('millwheel', ['taoist', 'mage', 'warrior'], ['dustbug']));
        const [t, m, w] = [hero(b, 'taoist'), hero(b, 'mage'), hero(b, 'warrior')];
        Object.assign(t, { charm, arts: ['karma'] });
        m.charm = charm;
        still(b, { taoist: hit(foe(b)), mage: hit(foe(b)) });
        w.hp = 1_000;
        const star = forecast(b, m, cast(m, 'meteor', foe(b)))!;
        return [star, damage(still(b, { taoist: cast(t, 'heal', w) }), foe(b))[0]!];
      };
      const [plain, worn] = [dealt(null), dealt('millwheel')];
      expect(worn.map((n, i) => n / plain[i]!)).toEqual([expect.closeTo(1, 2), expect.closeTo(1, 2)]);
    });
  });
});

describe('새 상태', () => {
  /** 씻기는 것과, 씻기지 않는 것 */
  const LOOSE: StatusId[] = ['bitten', 'drowsy', 'dizzy'];
  const FAST: StatusId[] = ['owing', 'beckoned', 'pinned'];

  it('물림과 졸음과 어지럼은 정화와 부적과 명줄잇기로 씻기고, 빚과 꾀임과 눌림은 씻기지 않는다', () => {
    const washes: Record<string, (b: Battle) => Order> = {
      정화: (b) => cast(hero(b, 'taoist'), 'purify'),
      부적: () => does({ kind: 'item', item: 'talisman', target: 'rogue' }),
      명줄잇기: () => does({ kind: 'combo', combo: 'lifeline', mate: 'rogue' }),
    };
    for (const [name, order] of Object.entries(washes)) {
      for (const s of [...LOOSE, ...FAST]) {
        const b = hardy(pit(['rogue', 'taoist'], ['croc', 'dustbug']));
        b.momentum = 100;
        const me = hero(b, 'rogue');
        me.status[s] = 9;
        still(b, { rogue: hit(foe(b)), taoist: order(b) });
        expect(has(me, s), `${name}: ${statusOf(s).name}`).toBe(FAST.includes(s));
      }
    }
  });

  it('씻어 낼 수 있다는 글과 없다는 글이 실제와 같다', () => {
    expect([...LOOSE, ...FAST].filter((s) => statusOf(s).good)).toEqual([]);
    expect(STATUS_IDS.filter((s) => statusOf(s).desc.includes('씻어 낼 수 없다') && BAD.includes(s))).toEqual([]);
    expect(STATUS_IDS.filter((s) => statusOf(s).desc.includes('씻어 내면') && !BAD.includes(s))).toEqual([]);
  });

  it('빚: 정화해도 남아, 기한이 되면 이자를 얹어 빨린다', () => {
    const { collect, interest } = rule('bloodrich', 'loan');
    const b = hardy(court('bloodrich', ['warrior', 'taoist'], { alone: true }));
    const me = hero(b, 'warrior');
    me.hp = me.maxHp * 0.3;
    until(b, () => has(me, 'owing'));
    const owed = me.mem.debt!;
    turn(b, { taoist: cast(hero(b, 'taoist'), 'purify') });
    expect(has(me, 'owing')).toBe(true);
    until(b, (x) => plan(x) === collect);
    const ev = turn(b);
    expect([damage(ev, me)[0], has(me, 'owing')]).toEqual([Math.round(owed * interest), false]);
  });

  it('꾀임: 꾀인 사람이 스스로 정화해도 풀리지 않고 끌려간다', () => {
    const d = rule('weepcroc', 'lure');
    const b = hardy(court('weepcroc', ['warrior', 'taoist'], { alone: true }));
    const me = hero(b, 'taoist');
    for (let i = 0; !has(me, 'beckoned'); i++) {
      expect(i).toBeLessThan(40);
      turn(b);
    }
    const ev = turn(b, { warrior: hit(foe(b)), taoist: cast(me, 'purify') });
    expect([used(ev, foe(b)).includes(d.drag), has(me, 'pinned')]).toEqual([true, true]);
  });

  it('눌림: 움직이지 못하고, 정화로 풀리지 않고, 세게 때려야 풀린다', () => {
    const b = hardy(court('weepcroc', ['warrior', 'mage', 'taoist'], { alone: true }));
    const [u, me] = [foe(b), hero(b, 'mage')];
    Object.assign(u, { form: 1, mem: { ...u.mem, belly: u.hp } });
    me.status.pinned = 3;
    const ev = still(b, { mage: cast(me, 'fire', u), taoist: cast(hero(b, 'taoist'), 'purify') });
    expect([all(ev, 'skill').some((e) => e.uid === 'mage'), has(me, 'pinned')]).toEqual([false, true]);
    Object.assign(u, { hp: 1_000, maxHp: 1_000 });
    u.mem.belly = 1_000;
    hero(b, 'warrior').atk = 400;
    expect(marks(still(b, { warrior: hit(u) }), 'pinned', false)).toEqual(['mage']);
  });

  it('떼어 낸 부적: 되돌아가지 않는 졸음, 어지럼, 물림이 모두 글에 적혀 있다', () => {
    for (const [s, skill, mob] of [['drowsy', 'bigyawn', 'hippo'], ['dizzy', 'spinbump', 'whirligig'], ['bitten', 'chompdown', 'croc']] as const) {
      const b = hardy(pit(['warrior'], [mob, 'dustbug']));
      const [me, u] = [hero(b, 'warrior'), foe(b)];
      me.charm = 'torntalisman';
      let ev: BattleEvent[] = [];
      for (let i = 0; i < 40 && !marks(ev, s).includes('warrior'); i++) {
        me.status = {};
        freeze(b);
        ev = turn(will(u, skill, 'warrior') && b, { warrior: hit(u) });
      }
      expect(marks(ev, s), statusOf(s).name).toEqual(['warrior']);
      expect(CHARMS.torntalisman.desc.includes(statusOf(s).name), statusOf(s).name).toBe(true);
    }
  });
});

describe('왕의 마비', () => {
  /** 왕보다 먼저 마비를 걸어 한 턴을 보낸다 */
  const numb = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    const me = quick(hero(b, 'mage'));
    delete foe(b).status.steady;
    Object.assign(me, { mp: me.maxMp, cooldown: {} });
    return turn(b, { mage: cast(me, 'shock', foe(b)), ...orders });
  };

  /** 이 땅의 왕 */
  const KINGS: KingId[] = ['bloodrich', 'weepcroc', 'inkmaster', 'carpking', 'cranescholar', 'millotter'];

  it('여섯 왕 모두 마비는 그 턴만 묶고, 한동안 다시 걸리지 않는다', () => {
    for (const id of KINGS) {
      const b = hardy(court(id, ['warrior', 'mage'], { alone: true }));
      const u = foe(b);
      const ev = numb(b);
      expect([marks(ev, 'stun'), has(u, 'stun')], u.name).toEqual([[u.uid], false]);
      const me = hero(b, 'mage');
      Object.assign(me, { cooldown: {}, mp: me.maxMp });
      expect(marks(turn(b, { mage: cast(me, 'shock', u) }), 'stun'), u.name).toEqual([]);
    }
  });

  it('무너져 있던 왕은 굳어도 제때 일어난다', () => {
    for (const id of KINGS) {
      const b = hardy(court(id, ['warrior', 'mage'], { alone: true }));
      const u = foe(b);
      Object.assign(u.mem, { down: 2 });
      numb(b);
      expect(u.mem.down, u.name).toBe(1);
      turn(b);
      expect(u.mem.down, u.name).toBe(0);
    }
  });

  it('다른 땅의 왕은 굳은 턴에도 눈금과 모습이 가만히 있던 턴과 똑같이 바뀐다', () => {
    // 모래판의 왕은 본디 굳으면 다가오지 못한다. 용은 바람을 타지 못하고, 말은 윷을 놓치고, 닭은 가운데로 뛰어 돌아오지 못하고, 호랑이는 떡을 받지도 덮치지도 못한다
    for (const id of KING_IDS.filter((k) => !KINGS.includes(k) && !['shove', 'kite', 'yut', 'tilt', 'toll'].includes(MOBS[k].rule!.kind))) {
      const [idle, stiff] = [false, true].map((stuns) => {
        const b = hardy(court(id, ['warrior', 'rogue'], { alone: true }));
        for (let i = 0; i < 4; i++) turn(b);
        const u = foe(b);
        freeze(b);
        if (stuns) u.status.stun = 1;
        turn(b, { warrior: hit(u) });
        return [u.mem.gauge, u.form, u.mem.down, u.mem.louder];
      });
      expect(stiff, MOBS[id].name).toEqual(idle);
    }
  });
});
