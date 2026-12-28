import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { courtWorth, strikers } from '../src/core/ai/kings';
import { blowWorth, danger, incoming, look, peril, taking } from '../src/core/ai/view';
import { blockedBy, casts, debtors, forecast, has, holdsOn, living, reachable, resolveRound, seatOf, skillTargets, strays, wooed } from '../src/core/battle';
import { bannedBy, flouts } from '../src/core/battle/bosses/lesson';
import { openBattle } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, Command, DenMob, KingId, Order, SkillId, Unit } from '../src/core/types';
import type { BanId } from '../src/data/kings';
import { escortOf } from '../src/data/mobs';
import { comboOf, SKILLS, STANCES } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { all, cast, court, damage, does, EMPTY, foe, foes, freeze, hardy, hero, hit, marks, near, PARTY, pit, quick, REST, rule, stage, still, sum, used, will } from './kit';
import { outfit, place, squad } from './play';

// 이무기 늪 둘레에서 동료가 고르는 일

describe('동료의 판단', () => {
  const LEVEL = 26;
  const WARN = { text: '', tone: 'warn' } as const;
  const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);
  const aimOf = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);
  /** 적의 예고와 자세를 지우고 세워 둔 싸움. 물건은 없다 */
  const scene = (heroes: ClassId[], mobs: DenMob[], seed = 1): Battle => {
    const b = stage({ heroes, mobs, level: LEVEL, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, evade: 0 });
    return b;
  };
  /** 실제만큼 아프게 때리는 왕과 홀로 맞서는 싸움 */
  const facing = (king: KingId, heroes: ClassId[] = PARTY): Battle => {
    const b = court(king, heroes, { alone: true, hp: 40_000 });
    Object.assign(foe(b), { atk: 700, stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const choose = (b: Battle): Record<string, Order> => chooseOrders(b, living(b, 'ally'));
  /** 때릴 뜻이 없는 단단한 적으로 바꾼다. 맞을 것이 없으면 맹공이 가장 낫다 */
  const meek = (b: Battle): Battle => {
    for (const f of foes(b)) Object.assign(f, { hp: 20_000, maxHp: 20_000, plan: { kind: 'idle' } });
    return b;
  };
  const gainOf = (b: Battle, u: Unit, kind: Command['kind']): number => ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === kind)!.gain;
  /** 이 적을 이만큼 때리는 값 */
  const worth = (b: Battle, by: ClassId, to: Unit, amount: number): number => {
    const v = look(b, hero(b, by), {});
    return blowWorth(v, v.foes.find((f) => f.uid === to.uid)!, amount);
  };
  /** 네 사람이 장비를 갖추고 왕과 맞선다 */
  const armed = (king: KingId, seed: number): Battle => {
    const run = outfit(squad('warrior', LEVEL, seed), 3);
    return openBattle(run, place(run, [king, ...escortOf(king)]), false);
  };
  /** 네 사람이 왕과 이어서 싸운다. 턴마다 고른 것과 벌어진 일을 본다. 모두 턴마다 기운을 되찾는다 */
  const duel = (king: KingId, turns: number, each: (b: Battle, orders: Record<string, Order>, ev: BattleEvent[]) => void, bare: SkillId[] = []): void => {
    for (let seed = 1; seed <= 3; seed++) {
      const b = armed(king, seed);
      for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => !bare.includes(id));
      for (let i = 0; i < turns && !b.over; i++) {
        const orders = choose(b);
        const was = structuredClone(b);
        each(was, orders, resolveRound(b, orders));
        for (const u of [foe(b), ...living(b, 'ally')]) Object.assign(u, { hp: u.maxHp, mp: u.maxMp });
      }
    }
  };
  /** 이 사람이 이번 턴에 왕에게 넣을 수 있는 가장 큰 피해 */
  const top = (b: Battle, u: Unit): number => {
    const to = foe(b);
    const cmds: Command[] = u.slots.filter((id) => (SKILLS[id].blow || SKILLS[id].follows) && !SKILLS[id].later && blockedBy(b, u, id) === null && skillTargets(b, u, id).includes(to)).map((skill) => ({ kind: 'skill', skill, target: to.uid }));
    if (reachable(b, u, 'near').includes(to)) cmds.push({ kind: 'attack', target: to.uid });
    return Math.max(0, ...cmds.map((cmd) => forecast(b, u, { stance: 'assault', cmd }) ?? 0));
  };
  /** 넷이 가장 세게 때린 것의 여덟 할이면 문턱을 넘는 왕으로 바꾼다. share는 최대 체력에 견준 문턱이다 */
  const brink = (b: Battle, share: number): void => {
    const hp = (sum(living(b, 'ally').map((u) => top(b, u))) * 0.8) / share;
    Object.assign(foe(b), { hp, maxHp: hp });
  };

  // ───────── 피 부자 ─────────

  /** 모두 꾸었고, 이만큼의 턴 뒤에 거둔다 */
  const owe = (b: Battle, term = 0): Battle => {
    const d = rule('bloodrich', 'loan');
    const u = foe(b);
    for (const x of living(b, 'ally')) {
      x.mem.debt = x.maxHp * d.heals;
      x.status.owing = Infinity;
    }
    Object.assign(u.mem, { clock: 0, term, struck: 0 });
    if (term === 0) will(u, d.collect).tell = WARN;
    return b;
  };

  it('빚을 거두기 전에 함께 몰아쳐, 떨어뜨릴 수 있는 장부는 떨어뜨린다', () => {
    for (const term of [1, 0]) {
      const dropped = Array.from({ length: 6 }, (_, i) => {
        const b = owe(armed('bloodrich', i + 1), term);
        brink(b, rule('bloodrich', 'loan').drop);
        const ev = Array.from({ length: term + 1 }, () => resolveRound(b, choose(b))).flat();
        return marks(ev, 'broken').includes(foe(b).uid);
      });
      expect(dropped.filter(Boolean).length, `${term}턴 뒤`).toBeGreaterThanOrEqual(5);
    }
  });

  it('장부를 떨어뜨리는 값은 빚이 있을 때만 친다', () => {
    const value = (b: Battle): number => courtWorth(look(b, hero(b, 'mage'), {}), hit(foe(b)), foe(b).maxHp * rule('bloodrich', 'loan').drop * 1.1);
    expect([value(facing('bloodrich')), value(owe(facing('bloodrich'), 1)) > 0]).toEqual([0, true]);
  });

  it('거두는 이자는 수비로 받아도 줄지 않는다고 본다. 무적이면 빨리지 않는다', () => {
    const b = owe(facing('bloodrich'));
    const due = (): number[] => [1, STANCES.guard.take].map((brace) => incoming(look(b, hero(b, 'mage'), {}), 'mage', taking(brace)));
    const [plain, guarded] = due();
    expect(plain).toBeCloseTo(hero(b, 'mage').mem.debt! * rule('bloodrich', 'loan').interest);
    expect(guarded).toBeCloseTo(plain!);
    hero(b, 'mage').status.vajra = 1;
    expect(due()).toEqual([0, 0]);
  });

  it('왕이 이자만 거두는 턴에는 자세로 더 다칠 것이 없으니 맹공으로 친다', () => {
    const poses = PARTY.map((cls) => {
      const b = owe(facing('bloodrich', [cls]));
      hero(b, cls).slots = [];
      return choose(b)[cls]!.stance;
    });
    expect(poses).toEqual(['assault', 'assault', 'assault', 'assault']);
  });

  it('이자가 남은 체력보다 많아도 그것으로 쓰러지지는 않는다고 본다', () => {
    const b = owe(facing('bloodrich'));
    const m = hero(b, 'mage');
    m.hp = Math.round(m.maxHp * 0.3);
    expect(peril(look(b, m, {}), 'mage', m.hp)).toBe(0);
  });

  it('이자를 빼고 남을 체력으로, 곁의 적에게 쓰러질지를 본다', () => {
    const b = owe(court('bloodrich', PARTY));
    for (const f of foes(b).slice(1)) Object.assign(f, { atk: 400, stance: 'normal', plan: { kind: 'attack' }, tell: null });
    const v = look(b, hero(b, 'warrior'), {});
    const owed = v.threats.find((x) => x.flat && x.to === 'warrior')!.amount;
    const free = { ...v, threats: v.threats.filter((x) => !x.flat) };
    expect([owed > 0, peril(free, 'warrior', 50) > 0]).toEqual([true, true]);
    for (const hp of [50, 100, 200, 400]) expect(peril(v, 'warrior', hp + owed)).toBeCloseTo(peril(free, 'warrior', hp));
  });

  it('거두는 턴에 왕보다 먼저 장부를 떨어뜨리면, 이자를 내지 않는 것까지 본다', () => {
    const value = (spd: number, debt: number): number => {
      const b = owe(facing('bloodrich'));
      for (const x of living(b, 'ally')) x.mem.debt = debt;
      const m = Object.assign(hero(b, 'mage'), { spd });
      return courtWorth(look(b, m, {}), hit(foe(b)), foe(b).maxHp * rule('bloodrich', 'loan').drop * 1.1);
    };
    expect([value(9_999, 200) > value(9_999, 20), value(1, 200)]).toEqual([true, 0]);
  });

  it('꾸어 주려는 턴에 고칠 것이면 왕보다 먼저 고쳐 빚을 막는다', () => {
    const b = facing('bloodrich');
    const d = rule('bloodrich', 'loan');
    for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp * 0.75);
    will(foe(b), d.lend).tell = WARN;
    const orders = choose(b);
    const mends = SKILLS[skillOf(orders.taoist!) ?? 'curse'].mend !== undefined;
    const ev = resolveRound(b, orders);
    // 왕이 먼저 채워 주고 나면 고칠 것이 남지 않는다
    expect([mends, all(ev, 'heal').map((e) => e.uid), debtors(b)]).toEqual([true, PARTY, []]);
  });

  // ───────── 강 건너 악어 ─────────

  /** 이 사람을 꾀며 울려고 한다 */
  const woo = (heroes: ClassId[], who: ClassId): Battle => {
    const b = facing('weepcroc', heroes);
    const u = will(foe(b), rule('weepcroc', 'lure').weep, who);
    u.tell = { ...WARN, target: who };
    u.mem.clock = 0;
    hero(b, who).status.beckoned = Infinity;
    return b;
  };
  const holders = (b: Battle, orders: Record<string, Order>): string[] => Object.entries(orders).filter(([uid, o]) => holdsOn(hero(b, uid as ClassId), o.cmd, wooed(b)!)).map(([uid]) => uid);

  it('꾀인 사람은 다른 한 사람만 나서서 붙잡는다. 왕을 굳혔으면 붙잡지 않는다', () => {
    let [wept, dragged] = [0, 0];
    duel('weepcroc', 13, (b, orders, ev) => {
      const who = wooed(b);
      dragged += marks(ev, 'pinned').length;
      if (!who) return;
      wept += 1;
      const held = Object.entries(orders).filter(([uid, o]) => holdsOn(living(b, 'ally').find((u) => u.uid === uid)!, o.cmd, who));
      expect(held.length).toBe(marks(ev, 'stun').includes(foe(b).uid) ? 0 : 1);
    });
    expect([wept > 8, dragged]).toEqual([true, 0]);
  });

  it('쉬면서 붙잡는 일은 때리는 힘이 가장 약한 사람이 맡는다', () => {
    const b = woo(PARTY, 'rogue');
    for (const u of living(b, 'ally')) u.slots = [];
    const [weak, strong] = [hero(b, 'taoist'), hero(b, 'warrior')];
    Object.assign(weak, { atk: 20 });
    expect(holders(b, choose(b))).toEqual(['taoist']);
    // 약한 사람이 다른 일을 하기로 했으면 나라도 붙잡는다
    const value = (given: Record<string, Order>): number => courtWorth(look(b, strong, given), REST, 0);
    expect([value({}), value({ mage: hit(foe(b)), taoist: hit(foe(b)) }) > 0]).toEqual([0, true]);
  });

  it('둘만 남았으면 꾀이지 않은 사람이 붙잡아, 끌려가지 않는다', () => {
    for (const pair of [['warrior', 'rogue'], ['rogue', 'mage'], ['mage', 'taoist']] as ClassId[][]) {
      for (const who of pair) {
        const b = woo(pair, who);
        expect(marks(resolveRound(b, choose(b)), 'pinned'), `${pair} ${who}`).toEqual([]);
      }
    }
  });

  it('우는 왕을 마비시키기로 했으면 끌려갈 일이 없으니 따로 붙잡지 않는다', () => {
    const b = woo(['warrior', 'rogue', 'mage'], 'rogue');
    const m = quick(hero(b, 'mage'));
    const given = { mage: cast(m, 'shock', foe(b)) };
    expect(chooseOrders(b, [hero(b, 'warrior'), hero(b, 'rogue')], given).warrior!.cmd.kind).not.toBe('rest');
  });

  it('우는 왕을 마비시키면 끌려가지 않고, 누가 붙잡기로 했으면 헛물 왕을 말리는 셈이라고 본다', () => {
    const b = woo(['warrior', 'rogue', 'mage'], 'rogue');
    const m = hero(b, 'mage');
    const value = (given: Record<string, Order>): number => courtWorth(look(b, m, given), cast(m, 'shock', foe(b)), 0);
    expect([value({ warrior: hit(foe(b)) }) > 0, value({ warrior: REST }) < 0]).toEqual([true, true]);
  });

  // ───────── 먹물 선생 ─────────

  const banning = (b: Battle, id: BanId): Battle => {
    Object.assign(foe(b).mem, { ban: rule('inkmaster', 'lesson').bans.findIndex((x) => x.id === id), said: b.round });
    return b;
  };

  it('하지 말라는 것을 피해 할 일을 고르고, 도장을 모아 차를 마시게 한다', () => {
    const d = rule('inkmaster', 'lesson');
    const [flouted, seen] = [new Set<string>(), new Set<string>()];
    let [turns, wrong, tea] = [0, 0, 0];
    // 마비가 없으면 언제나 벌을 준다
    duel('inkmaster', 14, (b, orders, ev) => {
      const ban = bannedBy(foe(b), d);
      tea += marks(ev, 'broken').includes(foe(b).uid) ? 1 : 0;
      if (!ban) return;
      turns += 1;
      seen.add(ban);
      const breaks = Object.entries(orders).some(([uid, o]) => flouts(ban, o.stance, o.cmd, Object.entries(orders).filter(([x]) => x !== uid).map(([, x]) => x.stance)));
      if (breaks) flouted.add(ban);
      wrong += breaks ? 1 : 0;
    }, ['shock']);
    expect(seen.size).toBe(d.bans.length);
    expect(wrong / turns, [...flouted].join()).toBeLessThan(0.15);
    expect(tea).toBeGreaterThanOrEqual(6);
  });

  it('선생이 굳을 턴에는 하지 말라는 것도 꺼리지 않는다', () => {
    const value = (stuns: boolean): number => {
      const b = banning(facing('inkmaster'), 'craft');
      if (stuns) foe(b).status.stun = 1;
      return courtWorth(look(b, hero(b, 'warrior'), {}), cast(hero(b, 'warrior'), 'double', foe(b)), 0);
    };
    expect([value(false) < 0, value(true)]).toEqual([true, 0]);
  });

  it('쉬지도 막지도 말라는 턴에 합격기를 따라나선 사람은 막는 자세를 잡지 않는다', () => {
    const d = rule('inkmaster', 'lesson');
    const caned = (['rogue', 'mage', 'taoist'] as const).map((mate) => {
      const b = banning(facing('inkmaster', ['warrior', mate]), 'idle');
      b.momentum = 100;
      const given = { warrior: does({ kind: 'combo', combo: comboOf('warrior', mate).id, mate, target: foe(b).uid }) };
      return used(resolveRound(b, { ...given, ...chooseOrders(b, [hero(b, mate)], given) }), foe(b)).includes(d.cane);
    });
    expect(caned).toEqual([false, false, false]);
  });

  it('합격기에 따라나선 사람은 쉬는 것이 아니므로, 남은 사람은 도장을 받으려고 하지 말라는 것을 지킨다', () => {
    const b = banning(facing('inkmaster'), 'idle');
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const value = (rogue: Order, cmd: Command): number => courtWorth(look(b, w, { mage: does(cmd), rogue }), hit(u, 'normal'), 0);
    const led = { kind: 'combo', combo: comboOf('mage', 'rogue').id, mate: 'rogue', target: u.uid } as const;
    expect(value(does({ kind: 'rest' }), led)).toBeGreaterThan(0);
    // 따라나서도 수비 자세를 잡으면 어긴 것이다. 정말 쉬는 사람이 있으면 도장은 이미 글렀다
    expect([value({ stance: 'guard', cmd: { kind: 'rest' } }, led), value(does({ kind: 'rest' }), { kind: 'attack', target: u.uid })]).toEqual([0, 0]);
  });

  it('합격기로 어기면 둘이 함께 맞는 것까지 친다', () => {
    const b = banning(facing('inkmaster', ['warrior', 'rogue']), 'craft');
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const value = (o: Order): number => courtWorth(look(b, w, {}), o, 0);
    expect(value(does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }))).toBeLessThan(value(cast(w, 'double', u)));
  });

  // ───────── 등용문 잉어 ─────────

  /** 이만큼 오른 잉어 */
  const risen = (b: Battle, step: number): Battle => {
    const { clear, top: peak } = rule('carpking', 'climb');
    foe(b).mem.gauge = step;
    if (step >= clear && step < peak) foe(b).status.aloft = Infinity;
    return b;
  };

  it('높이 오른 잉어는 함께 때려 떨어뜨린다', () => {
    const d = rule('carpking', 'climb');
    for (let step = d.clear; step < d.top; step++) {
      const fell = Array.from({ length: 5 }, (_, i) => {
        const b = risen(armed('carpking', i + 1), step);
        brink(b, d.hold);
        resolveRound(b, choose(b));
        // 떨어지지 않았으면 턴이 끝날 때 한 칸 더 올라 있다
        return foe(b).mem.gauge === 0;
      });
      expect(fell.filter(Boolean).length, `${step}칸`).toBeGreaterThanOrEqual(4);
    }
  });

  it('높이 올랐을수록 떨어뜨리는 값을 크게 친다. 바닥에 있거나 용이 되었으면 치지 않는다', () => {
    const d = rule('carpking', 'climb');
    const value = (step: number): number => {
      const b = risen(facing('carpking'), step);
      if (step === d.top) foe(b).mem.reign = d.reign;
      return courtWorth(look(b, hero(b, 'mage'), {}), hit(foe(b)), foe(b).maxHp * d.hold * 1.1);
    };
    const list = Array.from({ length: d.top - 1 }, (_, i) => value(i + 1));
    expect([value(0), value(d.top)]).toEqual([0, 0]);
    expect(list).toEqual([...list].sort((a, c) => a - c));
    expect(list[0]).toBeGreaterThan(0);
    expect(new Set(list).size).toBe(list.length);
  });

  it('앞사람이 때려 문턱에 다가선 만큼, 마저 때려 떨어뜨리는 값을 더 친다', () => {
    const d = rule('carpking', 'climb');
    const value = (struck: number): number => {
      const b = risen(facing('carpking'), d.clear);
      const u = foe(b);
      u.mem.struck = u.maxHp * d.hold * struck;
      return courtWorth(look(b, hero(b, 'mage'), {}), hit(u), u.maxHp * d.hold * 0.5);
    };
    expect([value(0), value(0.6) > 0]).toEqual([0, true]);
  });

  it('앞사람이 장부를 떨어뜨리거나 잉어를 떨어뜨리고 나면, 뒷사람은 무너진 왕을 본다', () => {
    const { hold, top: peak } = rule('carpking', 'climb');
    for (const [b, share] of [[owe(facing('bloodrich'), 1), rule('bloodrich', 'loan').drop], [risen(facing('carpking'), peak - 1), hold]] as const) {
      const u = foe(b);
      u.mem.struck = u.maxHp * share * 0.999;
      const seen = look(b, hero(b, 'taoist'), { mage: cast(quick(hero(b, 'mage')), 'fire', u) }).foes[0]!;
      expect([has(u, 'broken'), has(seen, 'broken')], u.name).toEqual([false, true]);
    }
  });

  // ───────── 학 선비 ─────────

  it('한 턴에 한 사람만 나서서 겨루고, 다음 턴에는 다른 사람이 나선다', () => {
    let [barged, bows] = [0, 0];
    const rivals: string[] = [];
    duel('cranescholar', 12, (b, orders, ev) => {
      const u = foe(b);
      if (used(ev, u).includes(rule('cranescholar', 'bout').flow)) barged += 1;
      bows += marks(ev, 'broken').includes(u.uid) ? 1 : 0;
      if (!u.mem.down) rivals.push(strikers(b, u, orders).map((x) => x.uid).join());
    }, ['shock']);
    expect(barged).toBe(0);
    expect(bows).toBeGreaterThanOrEqual(5);
    expect(new Set(rivals.filter((x) => x && !x.includes(','))).size).toBeGreaterThan(1);
  });

  it('겨루는 데에 끼어드는 것은 잃는 것으로 본다', () => {
    const b = facing('cranescholar', ['warrior', 'rogue']);
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const value = (given: Record<string, Order>): number => courtWorth(look(b, w, given), hit(u), 300);
    expect([value({ rogue: REST }) > 0, value({ rogue: hit(u) }) < 0]).toEqual([true, true]);
    // 방금 겨룬 사람도 받아 주지 않는다
    u.mem.past = seatOf(b, w);
    expect(value({ rogue: REST })).toBeLessThan(0);
  });

  it('맞수로는 먼저 고르는 사람이 아니라 크게 때릴 사람이 나선다', () => {
    const b = facing('cranescholar', ['taoist', 'warrior', 'rogue', 'mage']);
    Object.assign(quick(hero(b, 'taoist')), { atk: 20 });
    expect(strikers(b, foe(b), choose(b)).map((x) => x.uid)).toEqual([expect.not.stringMatching('taoist')]);
    const value = (given: Record<string, Order>): number => courtWorth(look(b, hero(b, 'taoist'), given), hit(foe(b)), 50);
    expect([value({}) < 0, value({ warrior: REST, rogue: REST, mage: REST }) > 0]).toEqual([true, true]);
  });

  it('누가 뒤이어 마비시키기로 했어도, 그 전에 치는 사람은 하나만 나선다', () => {
    const b = facing('cranescholar', ['warrior', 'rogue', 'mage']);
    const [w, r, m] = [hero(b, 'warrior'), hero(b, 'rogue'), hero(b, 'mage')];
    [w, r, m, foe(b)].forEach((u, i) => (u.spd = 60 - i * 10));
    const given = { mage: cast(m, 'shock', foe(b)) };
    const ev = resolveRound(b, { ...given, ...chooseOrders(b, [w, r], given) });
    expect(all(ev, 'block').filter((e) => e.read)).toEqual([]);
  });

  it('뒤이어 굳더라도 맞수의 공격은 정해진 배로 듣고, 방금 겨룬 사람의 공격은 듣지 않는다. 굳는 턴은 판으로 치지 않는다', () => {
    const b = facing('cranescholar', ['warrior', 'rogue', 'mage']);
    const [w, m, u] = [quick(hero(b, 'warrior')), hero(b, 'mage'), foe(b)];
    const [numb, plain] = [{ rogue: REST, mage: cast(m, 'shock', u) }, { rogue: REST, mage: REST }];
    const swing = (given: Record<string, Order>): number => ideasOf(look(b, w, given), false).find((i) => i.cmd.kind === 'attack')!.hits[0]?.n ?? 0;
    const step = (given: Record<string, Order>): number => courtWorth(look(b, w, given), hit(u), 300);
    expect([swing(numb) / swing(plain), step(numb), step(plain) > 0]).toEqual([expect.closeTo(1), expect.closeTo(0), true]);
    u.mem.past = seatOf(b, w);
    expect(swing(numb)).toBe(0);
  });

  it('방금 겨룬 사람은 왕의 공격을 되받아쳐도 흘려 내므로, 반격 대신 막는다', () => {
    const b = facing('cranescholar', ['warrior', 'rogue']);
    const w = hero(b, 'warrior');
    Object.assign(w, { slots: [], status: { taunt: 1 } });
    Object.assign(foe(b), { atk: 300 }).mem.past = seatOf(b, w);
    expect(chooseOrders(b, [w], { rogue: REST }).warrior).toEqual({ stance: 'guard', cmd: { kind: 'rest' } });
  });

  // ───────── 물레방아 수달 ─────────

  it('앞사람의 인과응보로 깎일 체력을 볼 때, 맞수의 배나 물레의 덤을 얹지 않는다', () => {
    /** 도사가 고치기 전에 내다본 피해와 실제로 들어간 피해 */
    const seen = (b: Battle): number[] => {
      const [f, t, w] = [foe(b), hero(b, 'taoist'), hero(b, 'warrior')];
      t.arts = ['karma'];
      w.hp = 1_000;
      const given = { taoist: cast(quick(t), 'heal', w) };
      freeze(b);
      return [f.hp - foe(look(b, w, given).b).hp, sum(damage(still(b, given), f))];
    };
    const crane = hardy(court('cranescholar', ['warrior', 'taoist'], { alone: true }));
    const mill = hardy(pit(['warrior', 'taoist'], ['dustbug']));
    hero(mill, 'taoist').charm = 'millwheel';
    still(mill, { taoist: hit(foe(mill)) });
    for (const [name, b] of [['학 선비 앞', crane], ['물레를 단 도사', mill]] as const) {
      const [guess, real] = seen(b);
      expect(near(real! / guess!, 1, 0.08), `${name}: 예상 ${guess}, 실제 ${real}`).toBe(true);
    }
  });

  it('빈칸까지 남은 칸만큼의 사람이 때려 굴러떨어뜨린다', () => {
    const d = rule('millotter', 'wheel');
    const blank = d.slots.findIndex((s) => !s.skill);
    for (let slot = blank - PARTY.length; slot < blank; slot++) {
      const b = facing('millotter');
      foe(b).mem.gauge = slot;
      const orders = choose(b);
      expect(strikers(b, foe(b), orders).length, `${slot}칸`).toBe(blank - slot);
      expect(marks(resolveRound(b, orders), 'broken'), `${slot}칸`).toEqual([foe(b).uid]);
    }
  });

  it('두 턴이면 빈칸에 세우도록 이어서 맞춘다', () => {
    let falls = 0;
    duel('millotter', 12, (b, _o, ev) => void (falls += marks(ev, 'broken').includes(foe(b).uid) ? 1 : 0));
    // 세 번을 열두 턴씩 겨룬다. 두 턴에 떨어뜨리고 한 턴을 쉬게 하면 네 번씩이다
    expect(falls).toBeGreaterThanOrEqual(9);
  });

  it('왕이 굳을 턴에는 멈춘 칸의 일이 벌어지지 않는다고 본다', () => {
    const b = facing('millotter');
    foe(b).status.stun = 1;
    const v = look(b, hero(b, 'warrior'), { rogue: REST, mage: REST, taoist: REST });
    // 첫 칸에서 셋까지 때려도 빈칸에는 닿지 않는다
    expect(courtWorth(v, REST, 0)).toBeCloseTo(0);
    expect(courtWorth(v, hit(foe(b)), 300)).toBeCloseTo(0);
  });

  // ───────── 곁 사냥터의 몹 ─────────

  it('졸린 사람은 아무리 아프게 맞을 것 같아도 쉬거나 막지 않는다', () => {
    const idle = (drowsy: boolean): number => sum([1, 2, 3].map((seed) => {
      const b = scene(PARTY, ['hippo', 'plover'], seed);
      for (const f of foes(b)) f.atk = 700;
      if (drowsy) for (const u of living(b, 'ally')) u.status.drowsy = 1;
      return Object.values(choose(b)).filter((o) => o.cmd.kind === 'rest' || o.stance === 'guard').length;
    }));
    expect([idle(true), idle(false) > 0]).toEqual([0, true]);
  });

  it('어지러운 사람은 하나를 겨누는 대신 모두를 때린다', () => {
    const spell = (dizzy: boolean): SkillId | null => {
      const b = meek(scene(['mage'], ['donkey', 'donkey', 'donkey']));
      for (const f of foes(b)) f.atk = 50;
      const m = hero(b, 'mage');
      m.slots = ['fire', 'thunder'];
      // 하나만 화염부 한 대에 쓰러질 만큼 다쳤다
      foe(b).hp = forecast(b, m, cast(m, 'fire', foe(b), 1, 'assault'))! * 0.9;
      if (dizzy) m.status.dizzy = 1;
      return skillOf(choose(b).mage!);
    };
    expect([spell(false), spell(true)]).toEqual(['fire', 'thunder']);
  });

  it('어지러운 사람의 한 대는 누구에게 갈지 모르므로, 뒷사람은 그 피해를 셈에 넣지 않는다', () => {
    const left = (dizzy: boolean): number => {
      const b = scene(['mage', 'warrior'], ['donkey', 'whirligig']);
      const m = quick(hero(b, 'mage'));
      if (dizzy) m.status.dizzy = 1;
      const order = cast(m, 'fire', foe(b));
      expect(strays(b, m, order.cmd)).toBe(dizzy);
      return look(b, hero(b, 'warrior'), { mage: order }).foes[0]!.hp / foe(b).maxHp;
    };
    expect([left(false) < 1, left(true)]).toEqual([true, 1]);
  });

  it('물린 사람은 문 것을 친다', () => {
    const aim = (cls: ClassId, bitten: boolean): string | undefined => {
      const b = meek(scene([cls], ['croc', 'piranha']));
      const u = hero(b, cls);
      u.slots = [];
      // 물리지 않았으면 다 죽어 가는 것부터 친다
      foe(b, 1).hp = 1;
      if (bitten) Object.assign(u, { status: { bitten: 2 }, mem: { ...u.mem, biter: Number(foe(b).uid.slice(1)) } });
      return foes(b).find((f) => f.uid === aimOf(choose(b)[cls]!))?.mob;
    };
    for (const cls of PARTY) expect([aim(cls, false), aim(cls, true)], cls).toEqual(['piranha', 'croc']);
  });

  it('우렁이는 다쳐 있어도 건드리지 않고, 모두를 때리는 기술도 아낀다', () => {
    for (const cls of PARTY) {
      const b = scene([cls], ['pondsnail', 'donkey']);
      foe(b).hp = 1;
      expect(aimOf(choose(b)[cls]!), cls).not.toBe(foe(b).uid);
    }
    const spell = (mob: DenMob): SkillId | null => {
      const b = scene(['mage'], [mob, 'donkey']);
      const m = hero(b, 'mage');
      // 밥을 얻어먹을 만큼 다쳤다
      Object.assign(m, { slots: ['thunder', 'fire'], hp: Math.round(m.maxHp * 0.6) });
      return skillOf(choose(b).mage!);
    };
    expect([spell('whirligig'), spell('pondsnail')]).toEqual(['thunder', 'fire']);
    const b = scene(['mage'], ['pondsnail', 'donkey']);
    expect(worth(b, 'mage', foe(b), 300)).toBe(0);
  });

  it('번개는 전기뱀장어를 피해 쓰고, 불이 켜진 것은 가까이서 치기를 꺼린다', () => {
    const spell = (mob: DenMob): SkillId | null => {
      const b = scene(['mage'], [mob, 'mandarin']);
      hero(b, 'mage').slots = ['thunder', 'fire'];
      return skillOf(choose(b).mage!);
    };
    expect([spell('salmon'), spell('eel')]).toEqual(['thunder', 'fire']);
    /** 뱀장어에게 천벌을 내릴 때 들어갈 피해와, 피해 말고 얻는 것 */
    const bolt = (form: number): number[] => {
      const b = scene(['taoist'], ['eel']);
      foe(b).form = form;
      hero(b, 'taoist').slots = ['judge'];
      const i = ideasOf(look(b, hero(b, 'taoist'), {}), false).find((x) => x.cmd.kind === 'skill')!;
      return [sum(i.hits.map((h) => h.n)), i.gain];
    };
    const [dark, lit] = [bolt(0), bolt(1)];
    expect([dark[0], lit[0], dark[1]! < lit[1]!]).toEqual([0, 0, true]);
    const touch = (form: number): number => {
      const x = scene(['warrior'], ['eel']);
      foe(x).form = form;
      return gainOf(x, hero(x, 'warrior'), 'attack');
    };
    expect(touch(1)).toBeLessThan(touch(0));
  });

  it('소금쟁이에게는 맹공하지 않고, 얼었으면 맹공한다', () => {
    const poses = (frozen: boolean): string[] => (['warrior', 'rogue', 'mage'] as const).map((cls) => {
      const b = meek(scene([cls], ['strider']));
      if (frozen) foe(b).status.frost = 3;
      hero(b, cls).slots = [];
      return choose(b)[cls]!.stance;
    });
    expect(poses(false)).not.toContain('assault');
    expect(poses(true)).toEqual(['assault', 'assault', 'assault']);
  });

  it('소금쟁이를 누가 뒤이어 마비시키기로 했어도, 그 전에 치는 사람은 맹공하지 않는다', () => {
    const b = meek(scene(['warrior', 'mage'], ['strider']));
    [hero(b, 'warrior'), hero(b, 'mage'), foe(b)].forEach((u, i) => (u.spd = 60 - i * 10));
    const given = { mage: cast(hero(b, 'mage'), 'shock', foe(b)) };
    expect(chooseOrders(b, [hero(b, 'warrior')], given).warrior!.stance).not.toBe('assault');
  });

  it('고집스러운 나귀는 번갈아 때린다', () => {
    for (const cls of ['warrior', 'rogue', 'mage'] as const) {
      const b = meek(scene([cls], ['donkey', 'donkey']));
      const u = hero(b, cls);
      u.slots = [];
      for (const i of [0, 1]) {
        foes(b).forEach((f, j) => Object.assign(f.mem, { knew: i === j ? seatOf(b, u) : 0 }));
        expect(aimOf(choose(b)[cls]!), cls).toBe(foe(b, 1 - i).uid);
      }
    }
  });

  it('등에가 들러붙은 사람은 수비로 받아 떼어 낸다', () => {
    const pose = (deep: number): string => {
      const b = scene(['warrior'], ['horsefly']);
      const [f, w] = [foe(b), hero(b, 'warrior')];
      Object.assign(f, { hp: 9_000, maxHp: 9_000, atk: 250, plan: { kind: 'attack', target: w.uid }, tell: { ...WARN, target: w.uid } });
      if (deep > 0) Object.assign(f.mem, { latch: seatOf(b, w), deep });
      w.slots = [];
      return choose(b).warrior!.stance;
    };
    expect([pose(0), pose(3)]).toEqual([expect.not.stringMatching('guard'), 'guard']);
  });

  it('잠자리보다 느리면 선공으로 앞서고, 이미 빠르면 그러지 않는다', () => {
    const pose = (spd: number): string => {
      const b = scene(['warrior'], ['dragonfly']);
      Object.assign(foe(b), { spd, atk: 600, hp: 9_000, maxHp: 9_000 });
      return choose(b).warrior!.stance;
    };
    expect([pose(hero(scene(['warrior'], ['gnat']), 'warrior').spd * 2), pose(1)]).toEqual(['first', 'assault']);
  });

  it('장대로 뛰어오른 것은 멀리서 기를 끊는다. 끊지 못하면 막는다', () => {
    const vaulted = (heroes: ClassId[]): Battle => {
      const b = scene(heroes, ['longhopper']);
      const f = will(foe(b), 'poledrop', heroes[0]!);
      Object.assign(f, { form: 1, charging: { skill: 'poledrop', target: heroes[0] }, atk: 500, hp: 9_000, maxHp: 9_000, tell: { ...WARN, target: heroes[0] } });
      f.status.aloft = Infinity;
      return b;
    };
    const b = vaulted(['rogue']);
    hero(b, 'rogue').slots = ['vital', 'backstab'];
    expect(skillOf(choose(b).rogue!)).toBe('vital');
    const c = vaulted(['warrior']);
    hero(c, 'warrior').slots = [];
    expect(choose(c).warrior!.stance).toBe('guard');
  });

  it('이빨송사리 떼에게는 한 대에 깎이는 만큼만 들어간다고 본다', () => {
    const b = scene(['rogue'], ['piranha']);
    const [r, f] = [hero(b, 'rogue'), foe(b)];
    r.slots = ['vital'];
    r.atk = 5_000;
    const n = forecast(b, r, cast(r, 'vital', f))!;
    expect(n).toBeCloseTo(f.maxHp * TRAITS.shoal.by, 0);
  });

  it('배가 부른 모기, 오르던 연어, 앙갚음하는 가물치부터 친다', () => {
    /** 둘 가운데 먼저 치는 것 */
    const first = (mobs: DenMob[], ready: (b: Battle) => void): string | undefined => {
      const b = scene(['mage'], mobs);
      for (const f of foes(b)) Object.assign(f, { hp: 3_000, maxHp: 3_000, atk: 200, def: 0 });
      const m = hero(b, 'mage');
      Object.assign(m, { slots: ['ember'], hp: Math.round(m.maxHp * 0.7) });
      ready(b);
      return aimOf(choose(b).mage!);
    };
    const full = (b: Battle): void => {
      for (const f of foes(b)) f.hp = 1;
      Object.assign(foe(b, 1), { form: 1 }).mem.sac = 300;
    };
    expect(first(['gnat', 'gnat'], full), '모기').toBe('e2');
    expect(first(['salmon', 'salmon'], (b) => void (foe(b, 1).mem.steps = 2)), '연어').toBe('e2');
    expect(first(['fishspider', 'snakehead'], () => {}), '가물치').toBe('e2');
  });

  it('곁을 닦고 고쳐 주는 악어새는 여느 적보다 먼저 없앨 값이 있다고 본다', () => {
    const value = (mob: DenMob): number => {
      const b = scene(['mage'], [mob, 'hippo']);
      for (const f of foes(b)) Object.assign(f, { hp: 900, maxHp: 900, atk: 200, def: 0 });
      return worth(b, 'mage', foe(b), 1_000);
    };
    expect(value('plover')).toBeGreaterThan(value('fishspider'));
  });

  it('깨어나며 센 것을 밀어낼 알은 서둘러 깨지 않는다', () => {
    const haste = (mobs: DenMob[]): number => {
      const b = scene(['mage'], mobs);
      const v = look(b, hero(b, 'mage'), {});
      return danger(v, v.foes[0]!);
    };
    expect(haste(['cuckooegg', 'donkey'])).toBeLessThan(haste(['cuckooegg']) * 0.5);
  });

  it('맡긴 알 둘이 서로를 밀어낼 참이어도 고른다', () => {
    // 굴에서는 다른 곳의 뻐꾸기나 붙여넣기가 끼어 알이 둘이 된다
    const b = stage({ heroes: PARTY, mobs: ['cuckooegg', 'cuckooegg'], level: 26 });
    expect(Object.keys(chooseOrders(b, living(b, 'ally')))).toHaveLength(PARTY.length);
  });

  it('알을 맡기고 떠날 뻐꾸기는 떠나기 전에 잡는 값을 더 친다', () => {
    const value = (mob: DenMob): number => {
      const b = scene(['mage', 'warrior'], [mob, 'strider']);
      const f = foe(b);
      Object.assign(f, { hp: 900, maxHp: 900, atk: 100, def: 0, spd: 1 });
      if (mob === 'cuckoo') will(f, 'leaveegg').tell = WARN;
      return worth(b, 'mage', f, 1_000);
    };
    expect(value('cuckoo')).toBeGreaterThan(value('strider'));
  });

  it('낙지는 다리를 떨어뜨리는 만큼, 물린 사람은 씻어 주는 만큼 값을 더 친다', () => {
    const chop = (arms: number): number => {
      const b = scene(['warrior'], ['octolet']);
      foe(b).mem.arms = arms;
      return gainOf(b, hero(b, 'warrior'), 'attack');
    };
    expect(chop(TRAITS.arms.hits)).toBeGreaterThan(chop(1));
    const wash = (bitten: boolean): number => {
      const b = scene(['taoist', 'warrior'], ['croc']);
      const w = hero(b, 'warrior');
      hero(b, 'taoist').slots = ['purify'];
      if (bitten) Object.assign(w, { status: { bitten: TRAITS.grip.turns }, mem: { ...w.mem, biter: Number(foe(b).uid.slice(1)) } });
      return gainOf(b, hero(b, 'taoist'), 'skill');
    };
    expect(wash(true)).toBeGreaterThan(wash(false));
  });

  it('물거미가 끌어내려는 뒷줄 사람은 막는 자세를 잡는다', () => {
    const b = scene(['warrior', 'mage'], ['fishspider']);
    for (const u of living(b, 'ally')) u.slots = [];
    const f = will(foe(b), 'hookpull', 'mage');
    Object.assign(f, { atk: 400, hp: 9_000, maxHp: 9_000, tell: { ...WARN, target: 'mage' } });
    expect(choose(b).mage!.stance).toBe('guard');
  });

  it('왕이 이자를 거둘 뜻을 띄운 턴에만 이자가 올 것으로 본다', () => {
    const d = rule('bloodrich', 'loan');
    const b = owe(facing('bloodrich'), 1);
    const due = (): number => incoming(look(b, hero(b, 'taoist'), {}), 'taoist');
    const before = due();
    will(foe(b), d.collect).tell = WARN;
    expect(casts(foe(b), d.collect)).toBe(true);
    expect(due()).toBeCloseTo(hero(b, 'taoist').mem.debt! * d.interest);
    expect(before).not.toBeCloseTo(due());
  });
});
