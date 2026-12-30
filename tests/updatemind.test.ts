import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { comboIdeas, ideasOf } from '../src/core/ai/ideas';
import { courtWorth, movers, strikers } from '../src/core/ai/kings';
import { blowWorth, incoming, leftOf, look } from '../src/core/ai/view';
import { blockedBy, forecast, has, living, partAt, reachable, resolveRound, scented, skillTargets, snowLeft, starOf, stepOf, turnOf, unitOf } from '../src/core/battle';
import { exploits } from '../src/core/battle/bosses/patch';
import { openBattle } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, Command, DenMob, KingId, Law, MobId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { DEN_IDS, DENS } from '../src/data/dens';
import { escortOf, MOBS } from '../src/data/mobs';
import { comboOf, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { all, cast, court, damage, does, EMPTY, fell, foe, foes, freeze, hero, hit, marks, PARTY, prey, quick, REST, rule, said, stage, sum, used, will } from './kit';
import { autoAll, noviceAll, outfit, place, squad } from './play';

// 하늘문 둘레에서 동료가 고르는 일

describe('동료의 판단', () => {
  const LEVEL = 30;
  const aimOf = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);
  const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);
  /** 적의 예고와 자세를 지우고 세워 둔 싸움. 물건은 없다 */
  const scene = (heroes: ClassId[], mobs: DenMob[], seed = 1): Battle => {
    const b = stage({ heroes, mobs, level: LEVEL, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, evade: 0 });
    for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
    return b;
  };
  /** 때릴 뜻이 없는 적으로 바꾼다 */
  const meek = (b: Battle, hp = 20_000): Battle => {
    for (const f of foes(b)) Object.assign(f, { hp, maxHp: hp, plan: { kind: 'idle' } });
    return b;
  };
  /** 실제만큼 아프게 때리는 왕과 홀로 맞서는 싸움 */
  const facing = (king: KingId, heroes: ClassId[] = PARTY): Battle => {
    const b = court(king, heroes, { alone: true, hp: 40_000 });
    Object.assign(foe(b), { atk: 700, stance: 'normal', plan: { kind: 'attack' }, tell: null });
    return b;
  };
  const choose = (b: Battle): Record<string, Order> => chooseOrders(b, living(b, 'ally'));
  /** 네 사람이 장비를 갖추고 맞선다 */
  const party = (mobs: MobId[], seed: number): Battle => {
    const run = outfit(squad('warrior', LEVEL, seed), 6);
    return openBattle(run, place(run, mobs), false);
  };
  const armed = (king: KingId, seed: number): Battle => party([king, ...escortOf(king)], seed);
  /** 네 사람이 왕과 이어서 싸운다. 모두 턴마다 기운을 되찾는다 */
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
  /** 이 적을 이만큼 때리는 값 */
  const worth = (b: Battle, by: ClassId, to: Unit, amount: number): number => {
    const v = look(b, hero(b, by), {});
    return blowWorth(v, v.foes.find((f) => f.uid === to.uid)!, amount);
  };
  /** 이 사람이 이번 턴에 왕에게 넣을 수 있는 가장 큰 피해 */
  const top = (b: Battle, u: Unit): number => {
    const to = foe(b);
    const cmds: Command[] = u.slots.filter((id) => (SKILLS[id].blow || SKILLS[id].follows) && !SKILLS[id].later && blockedBy(b, u, id) === null && skillTargets(b, u, id).includes(to)).map((skill) => ({ kind: 'skill', skill, target: to.uid }));
    if (reachable(b, u, 'near').includes(to)) cmds.push({ kind: 'attack', target: to.uid });
    return Math.max(0, ...cmds.map((cmd) => forecast(b, u, { stance: 'assault', cmd }) ?? 0));
  };

  // ───────── 몹 ─────────

  it('넉넉히 맞고 뒤늦게 아파할 적은 그만 치고 다른 적을 친다', () => {
    for (const cls of PARTY) {
      const b = meek(scene([cls], ['xhopper', 'xwolf']));
      const [late] = foes(b) as [Unit, Unit];
      const aim = (): string | undefined => aimOf(choose(b)[cls]!);
      Object.assign(late, { hp: 1_000 });
      hero(b, cls).slots = [];
      late.mem.due = 999;
      expect(worth(b, cls, late, 500), cls).toBeGreaterThan(0);
      late.mem.due = 1_000;
      expect([worth(b, cls, late, 500), aim()], cls).toEqual([0, 'e2']);
    }
  });

  it('앞사람이 이번 턴에 넉넉히 때리기로 한 늦은 적도 그만 친다', () => {
    const b = meek(scene(['warrior', 'mage'], ['xhopper', 'xwolf']));
    const [late] = foes(b) as [Unit, Unit];
    late.hp = Math.round(forecast(b, quick(hero(b, 'warrior')), hit(late))! * 0.8);
    const v = look(b, hero(b, 'mage'), { warrior: hit(late) });
    expect(leftOf(unitOf(v.b, late.uid))).toBe(0);
    expect(aimOf(chooseOrders(b, [hero(b, 'mage')], { warrior: hit(late) }).mage!)).toBe('e2');
  });

  it('부품이 붙을 기계가 곁에 있으면 깡통 강아지를 미룬다', () => {
    const value = (mate: DenMob, shell = 0): number => {
      const b = meek(scene(['warrior'], ['tindog', mate]), 300);
      if (shell) foe(b, 1).mem.shell = shell;
      return worth(b, 'warrior', foe(b), 1_000);
    };
    expect(value('magnetcow')).toBeLessThan(value('magnetcow', TRAITS.scrapon.hits));
    expect(value('dungbeetle')).toBeCloseTo(value('dungbeetle', TRAITS.scrapon.hits));
  });

  it('둘 다 한 대에 쓰러지면 깡통 강아지보다 곁의 기계를 먼저 친다', () => {
    for (const cls of PARTY) {
      const b = meek(scene([cls], ['tindog', 'windchick']), 30);
      for (const f of foes(b)) Object.assign(f, { atk: 100, def: 0 });
      expect(aimOf(choose(b)[cls]!), cls).toBe('e2');
    }
  });

  it('갈퀴발톱 앞에서는 보통 자세로 서지 않는다', () => {
    for (const cls of PARTY) {
      for (let seed = 1; seed <= 4; seed++) {
        const b = scene([cls], ['clawdino'], seed);
        expect(choose(b)[cls]!.stance, `${cls}, 씨앗 ${seed}`).not.toBe('normal');
      }
    }
    const seen = (stance: StanceId): number => {
      const b = scene(['warrior'], ['clawdino']);
      return incoming(look(b, hero(b, 'warrior'), {}, does({ kind: 'rest' }, stance)), 'warrior');
    };
    expect(seen('normal')).toBeGreaterThan(0);
    for (const stance of STANCE_IDS.filter((s) => s !== 'normal')) expect(seen(stance), stance).toBe(0);
  });

  it('네 사람이 이어 싸우는 동안 갈퀴발톱은 거의 물지 못한다', () => {
    let [bites, turns] = [0, 0];
    for (let seed = 1; seed <= 3; seed++) {
      const b = party(['clawdino', 'clawdino'], seed);
      for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => id !== 'vajra' && id !== 'shock' && id !== 'roar');
      for (let i = 0; i < 4 && !b.over; i++) {
        turns += 1;
        const ev = resolveRound(b, choose(b));
        bites += sum(foes(b).map((f) => prey(ev, f).length));
      }
    }
    expect(turns).toBeGreaterThan(6);
    expect(bites / turns).toBeLessThan(0.3);
  });

  it('굳어서 자세를 잡지 못하는 동료는 보통 자세로 물린다고 본다', () => {
    const b = scene(['warrior', 'rogue'], ['clawdino']);
    Object.assign(foe(b), { hp: 50_000, maxHp: 50_000, crit: 0, plan: { kind: 'attack', target: 'warrior' } });
    hero(b, 'warrior').status.stun = 2;
    const orders = { ...chooseOrders(b, [hero(b, 'warrior')]), rogue: does({ kind: 'rest' }, 'guard') };
    const guess = incoming(look(b, hero(b, 'rogue'), orders, orders.rogue), 'warrior');
    const real = sum(damage(resolveRound(b, orders), hero(b, 'warrior')));
    expect(real).toBeGreaterThan(0);
    expect(guess).toBeGreaterThan(real * 0.8);
  });

  it('나그네쥐에게는 넘어갈 피해까지 셈해 한 번에 줄줄이 넘어뜨린다', () => {
    for (const cls of ['warrior', 'rogue'] as ClassId[]) {
      const b = meek(scene([cls], ['lemming', 'lemming', 'lemming']), 1_000);
      for (const f of foes(b)) f.hp = 60;
      const { hits } = ideasOf(look(b, hero(b, cls), {}), false).find((i) => i.cmd.kind === 'attack')!;
      const n = forecast(b, hero(b, cls), hit(foe(b)))!;
      expect(hits.map((h) => Math.round(h.n)), cls).toEqual([n, n - 60, n - 120].filter((x) => x > 0).map(Math.round));
      const ev = resolveRound(b, choose(b));
      expect(foes(b).filter((f) => fell(ev, f)).length, cls).toBeGreaterThanOrEqual(2);
    }
  });

  it('합격기 하나로 나그네쥐를 줄줄이 넘어뜨릴 것도 셈한다', () => {
    const b = meek(scene(['warrior', 'rogue'], ['lemming', 'lemming', 'lemming']), 500);
    b.momentum = 100;
    const { cmd, hits } = comboIdeas(look(b, hero(b, 'warrior'), {}), hero(b, 'rogue'))[0]!;
    resolveRound(b, { warrior: does(cmd), rogue: REST });
    expect(foes(b).map((f) => f.hp)).toEqual([0, 0, 0]);
    expect(hits).toHaveLength(3);
  });

  it('순록 앞에서는 모두를 때리는 기술을 아낀다', () => {
    const picks = (mob: DenMob): (SkillId | null)[] =>
      [1, 2, 3].map((seed) => {
        const b = meek(scene(PARTY, [mob, mob, mob], seed));
        for (const f of foes(b)) f.atk = 300;
        hero(b, 'mage').slots = ['thunder'];
        return skillOf(chooseOrders(b, [hero(b, 'mage')]).mage!);
      });
    expect(picks('penguin')).toEqual(['thunder', 'thunder', 'thunder']);
    expect(picks('reindeer')).toEqual([null, null, null]);
  });

  it('순록이 놀라 들이받을 몫만큼 합격기를 낮게 친다. 이미 들이받은 턴이면 그렇지 않다', () => {
    const idea = (spent: boolean) => {
      const b = meek(scene(['warrior', 'rogue'], ['reindeer', 'reindeer']));
      b.momentum = 100;
      if (spent) for (const f of foes(b)) f.mem.bit = b.round;
      return comboIdeas(look(b, hero(b, 'warrior'), {}), hero(b, 'rogue'))[0]!;
    };
    expect(idea(false).gain).toBeLessThan(idea(true).gain);
    expect([idea(false).draws > 0, idea(true).draws]).toEqual([true, 0]);
  });

  it('신기루보다 늦게 움직이는 자세를 골라 헛것을 치지 않는다', () => {
    // 한 방이면 쓰러질 것도 서두르지 않는다
    for (const cls of PARTY) for (const hp of [20_000, 60]) {
      for (let seed = 1; seed <= 4; seed++) {
        const b = meek(scene([cls], ['fennec'], seed), hp);
        const [u, f] = [hero(b, cls), foe(b)];
        // 제 차례가 와야 신기루가 걷힌다
        Object.assign(f, { form: 1, spd: 20, atk: 1, plan: { kind: 'attack' } });
        Object.assign(u, { spd: 30, slots: [] });
        const orders = choose(b);
        expect(turnOf(b, u, orders[cls]!.stance), cls).toBeLessThan(turnOf(b, f, 'normal'));
        expect(sum(damage(resolveRound(b, orders), f)), cls).toBeGreaterThan(0);
      }
    }
  });

  it('신기루가 걷힌 뒤에는 늦게 움직이려 하지 않는다', () => {
    for (const cls of PARTY) {
      const b = meek(scene([cls], ['fennec']));
      foe(b).form = 0;
      hero(b, cls).slots = [];
      expect(choose(b)[cls]!.stance, cls).toBe('assault');
    }
  });

  it('신기루를 쳐서는 망보기의 눈길을 돌리지 못한다고 본다', () => {
    const haste = (form: number): number => {
      const b = meek(scene(['warrior', 'mage'], ['fennec', 'meerkat']));
      foe(b).form = form;
      return ideasOf(look(b, hero(b, 'warrior'), {}), false).find((i) => i.cmd.kind === 'attack')!.haste.length;
    };
    expect([haste(0) > 0, haste(1)]).toEqual([true, 0]);
  });

  it('등딱지에 튕길 자세로는 치지 않는다', () => {
    const b = scene(['mage'], ['clubdino']);
    const m = Object.assign(hero(b, 'mage'), { slots: [] });
    // 보통 자세의 기본 공격이 가까스로 뚫는다. 수비 자세로는 튕긴다
    const f = Object.assign(foe(b), { hp: 100_000, maxHp: 1_000 });
    f.hp = f.maxHp = Math.round(forecast(b, m, hit(f))! / 1.2 / TRAITS.thick.by);
    expect([forecast(b, m, hit(f))! > 0, forecast(b, m, hit(f, 'guard'))]).toEqual([true, 0]);
    const o = choose(b).mage!;
    if (o.cmd.kind === 'attack' && o.stance !== 'counter') expect(forecast(b, m, o)).toBeGreaterThan(0);
  });

  it('보통 자세로는 튕겨도 맹공이면 뚫리는 등딱지를 친다', () => {
    const b = scene(['warrior'], ['clubdino']);
    const w = Object.assign(hero(b, 'warrior'), { slots: [] });
    const f = Object.assign(foe(b), { hp: 100_000, maxHp: 1_000, plan: { kind: 'idle' } });
    f.hp = f.maxHp = Math.round((forecast(b, w, hit(f))! * 1.15) / TRAITS.thick.by);
    expect([forecast(b, w, hit(f)), forecast(b, w, hit(f, 'assault'))! > 0]).toEqual([0, true]);
    expect(choose(b).warrior).toEqual(hit(f, 'assault'));
  });

  it('보통 자세로 치면 넘칠 적은 약하게 쳐서 쓰러뜨린다', () => {
    const b = meek(scene(['warrior'], ['xfrog']), 5_000);
    const w = Object.assign(hero(b, 'warrior'), { slots: [] });
    const f = foe(b);
    f.hp = Math.round(forecast(b, w, hit(f))! / (TRAITS.overflow.by * 1.25));
    expect([forecast(b, w, hit(f)), forecast(b, w, hit(f, 'guard'))! > f.hp]).toEqual([0, true]);
    expect(fell(resolveRound(b, choose(b)), f)).toBe(true);
  });

  // ───────── 기계 호랑이 ─────────

  /** 이번 칸 다음에 이 일이 적힌 차례표를 건다 */
  const sheet = (b: Battle, next: string | null): Unit => {
    const d = rule('clocktiger', 'program');
    const u = foe(b);
    const no = d.parts.findIndex((p) => p.skill === next) + 1;
    const now = d.parts.findIndex((p) => p.skill !== next && p.skill !== d.worst) + 1;
    u.mem.gauge = now + no * 8;
    will(u, d.parts[now - 1]!.skill).tell = { text: '', tone: 'info' };
    return u;
  };

  it('다음 칸이 불화살이면 몰아쳐서 빼 버린다', () => {
    const d = rule('clocktiger', 'program');
    const popped = [1, 2, 3, 4, 5, 6].map((seed) => {
      const b = armed('clocktiger', seed);
      const u = sheet(b, d.worst);
      expect(partAt(u, d, stepOf(u, d) + 1)?.skill).toBe(d.worst);
      // 넷이 가장 세게 때린 것의 절반이면 빠진다
      u.hp = u.maxHp = (sum(living(b, 'ally').map((x) => top(b, x))) * 0.5) / d.pops;
      resolveRound(b, choose(b));
      return u.mem.popped !== undefined;
    });
    expect(popped.filter(Boolean).length).toBeGreaterThanOrEqual(5);
  });

  it('칸을 빼는 값은 아픈 칸일수록 크고, 빠질 칸이 없거나 이미 뺐으면 치지 않는다', () => {
    const d = rule('clocktiger', 'program');
    const value = (next: string | null, popped = false): number => {
      const b = facing('clocktiger');
      const u = sheet(b, next);
      if (popped) u.mem.popped = b.round;
      return courtWorth(look(b, hero(b, 'mage'), {}), hit(u), u.maxHp * d.pops * 1.2);
    };
    expect(value(d.worst)).toBeGreaterThan(value('ironpaw'));
    expect(value('ironpaw')).toBeGreaterThan(0);
    expect([value(null), value(d.worst, true)]).toEqual([0, 0]);
  });

  // ───────── 폭군 도마뱀 ─────────

  /** 이만큼까지 세고 돌아보려는 술래 */
  const counts = (b: Battle, quota: number, gauge = 1): Unit => Object.assign(foe(b), { mem: { ...foe(b).mem, quota, moved: 0, gauge } });

  it('술래가 정한 수를 넘는 사람은 가만히 있는다', () => {
    for (const quota of [1, 2, 3]) {
      for (let seed = 1; seed <= 3; seed++) {
        const b = armed('tyrant', seed);
        for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => id !== 'vajra' && id !== 'shock');
        const u = counts(b, quota);
        const orders = choose(b);
        const moved = sum(Object.values(orders).map(movers));
        expect(moved, `${quota}까지, 씨앗 ${seed}`).toBeLessThanOrEqual(quota);
        expect(moved).toBeGreaterThan(0);
        expect(used(resolveRound(b, orders), u)).not.toContain(rule('tyrant', 'redlight').bite);
      }
    }
  });

  it('들키면 쓰러질 사람은 수가 다 찬 턴에 움직이지 않는다', () => {
    for (const cls of PARTY) {
      const b = facing('tyrant');
      const u = counts(b, 1);
      const mate = PARTY.find((c) => c !== cls)!;
      quick(hero(b, mate));
      const h = Object.assign(hero(b, cls), { hp: 100 });
      h.slots = h.slots.filter((id) => id !== 'vajra' && id !== 'shock');
      const given = Object.fromEntries(PARTY.filter((c) => c !== cls).map((c) => [c, c === mate ? hit(u) : REST]));
      expect(movers(chooseOrders(b, [h], given)[cls]!), cls).toBe(0);
    }
  });

  it('술래를 때리는 첫 사람의 몫만 값지게 본다', () => {
    const b = facing('tyrant');
    const u = counts(b, 3);
    const value = (given: Record<string, Order>): number => courtWorth(look(b, hero(b, 'warrior'), given), hit(u), 500);
    const rest = { rogue: REST, mage: REST, taoist: REST };
    expect(value(rest)).toBeGreaterThan(0);
    expect(value({ ...rest, rogue: hit(u) })).toBe(0);
    expect(value({ rogue: hit(u), mage: hit(u), taoist: hit(u) })).toBeLessThan(0);
  });

  it('뒤늦게 술래를 굳힐 사람이 있어도, 그 전에 수를 넘겨 움직이지 않는다', () => {
    for (let seed = 1; seed <= 4; seed++) {
      const b = facing('tyrant');
      b.rng.s = seed;
      const u = counts(b, 1);
      const [w, r, m, t] = PARTY.map((c) => hero(b, c)) as [Unit, Unit, Unit, Unit];
      [w, r, t, m, u].forEach((x, i) => (x.spd = 100 - i * 15));
      const given = { mage: cast(m, 'shock', u) };
      const orders = { ...given, ...chooseOrders(b, [w, r, t], given) };
      expect(used(resolveRound(b, orders), u), `씨앗 ${seed}`).not.toContain(rule('tyrant', 'redlight').bite);
    }
  });

  // ───────── 매머드 ─────────

  /** 이만큼 더 쌓이면 무너지는 산 */
  const snowy = (b: Battle, left: number): Unit => {
    foe(b).mem.gauge = rule('mammoth', 'avalanche').top - left;
    return foe(b);
  };

  it('눈을 무너뜨리는 사람은 수비 자세로 때리고, 아무도 쓰러지지 않는다', () => {
    for (let seed = 1; seed <= 4; seed++) {
      const b = facing('mammoth');
      b.rng.s = seed;
      const u = snowy(b, 1);
      u.plan = { kind: 'idle' };
      for (const x of living(b, 'ally')) x.slots = [];
      const orders = choose(b);
      expect(strikers(b, u, orders).length).toBeGreaterThanOrEqual(snowLeft(u, rule('mammoth', 'avalanche')));
      for (const x of strikers(b, u, orders)) expect(orders[x.uid]!.stance).toBe('guard');
      resolveRound(b, orders);
      expect([living(b, 'ally').length, u.mem.down! > 0]).toEqual([PARTY.length, true]);
    }
  });

  it('무너지면 쓰러질 사람이 있을 때는 마지막 눈을 채우지 않는다', () => {
    const strikes = (share: number): number => {
      const b = facing('mammoth');
      const u = snowy(b, 1);
      u.plan = { kind: 'idle' };
      for (const x of living(b, 'ally')) Object.assign(x, { hp: Math.round(x.maxHp * share), slots: [] });
      return strikers(b, u, choose(b)).length;
    };
    expect([strikes(1) > 0, strikes(0.25)]).toEqual([true, 0]);
  });

  it('눈을 채우는 값은 무너뜨릴 만할 때만 있고, 불로 때리면 두 겹으로 친다', () => {
    const value = (share: number, order: (b: Battle) => Order, left = 5): number => {
      const b = facing('mammoth');
      snowy(b, left);
      for (const x of living(b, 'ally')) x.hp = Math.round(x.maxHp * share);
      return courtWorth(look(b, hero(b, 'mage'), {}), order(b), 300);
    };
    const [plain, fire] = [(b: Battle) => hit(foe(b)), (b: Battle) => cast(hero(b, 'mage'), 'fire', foe(b))];
    const d = rule('mammoth', 'avalanche');
    expect(value(1, plain)).toBeGreaterThan(0);
    expect(value(1, fire) / value(1, plain)).toBeCloseTo(d.melts / d.packs);
    expect(value(0.2, plain)).toBe(0);
    expect(value(0.2, plain, 1)).toBeLessThan(0);
  });

  it('반격 자세로 되받아쳐 무너질 눈도 셈한다', () => {
    for (let seed = 1; seed <= 4; seed++) {
      const b = facing('mammoth');
      b.rng.s = seed;
      const u = snowy(b, 1);
      Object.assign(u, { atk: 500, plan: { kind: 'attack', target: 'warrior' }, tell: { text: '', tone: 'warn', target: 'warrior' } });
      const w = Object.assign(hero(b, 'warrior'), { slots: [] });
      for (const x of living(b, 'ally')) if (x !== w) x.hp = Math.round(x.maxHp * 0.6);
      const rest = does({ kind: 'rest' }, 'normal');
      const given = { rogue: rest, mage: rest, taoist: rest };
      const ev = resolveRound(b, { ...given, ...chooseOrders(b, [w], given) });
      expect(living(b, 'ally').length, `씨앗 ${seed}: ${used(ev, u)}`).toBe(PARTY.length);
    }
  });

  // ───────── 모래 고래 ─────────

  it('아무도 마력을 쓰지 않았으면 아끼는 것을 값지게 보고, 이미 썼으면 그렇지 않다', () => {
    const b = facing('sandwhale');
    const u = foe(b);
    const value = (order: Order, given: Record<string, Order> = {}): number => courtWorth(look(b, hero(b, 'warrior'), given), order, 300);
    expect(value(hit(u))).toBeGreaterThan(0);
    expect(value(cast(hero(b, 'warrior'), 'skysplit', u))).toBe(0);
    expect(value(hit(u), { mage: cast(quick(hero(b, 'mage')), 'fire', u) })).toBe(0);
    const once = value(hit(u));
    u.mem.gauge = 1;
    expect(value(hit(u))).toBeCloseTo(once * 2);
  });

  it('덮쳐지면 쓰러질 사람은 마력을 가장 많이 쓰지 않는다', () => {
    for (let seed = 1; seed <= 4; seed++) {
      const b = facing('sandwhale');
      b.rng.s = seed;
      const m = hero(b, 'mage');
      Object.assign(foe(b), { plan: { kind: 'idle' } });
      m.hp = Math.round(m.maxHp * 0.3);
      m.slots = ['fire', 'thunder', 'frost', 'ember'];
      const orders = { ...chooseOrders(b, [m], { warrior: REST, rogue: REST, taoist: REST }), warrior: REST, rogue: REST, taoist: REST };
      const ev = resolveRound(b, orders);
      expect([used(ev, foe(b)), fell(ev, m)], `씨앗 ${seed}`).toEqual([[], false]);
    }
  });

  it('이어 싸우는 동안 고래는 아무도 덮쳐 쓰러뜨리지 못하고, 몇 번은 모래 위로 떠오른다', () => {
    const d = rule('sandwhale', 'thirst');
    let [slain, broken] = [0, 0];
    duel('sandwhale', 6, (b, _, ev) => {
      const gulped = all(ev, 'mobskill').filter((e) => e.skill === d.gulp).flatMap((e) => e.targets);
      slain += gulped.filter((uid) => fell(ev, unitOf(b, uid))).length;
      broken += marks(ev, 'broken').filter((uid) => uid === foe(b).uid).length;
    }, ['vajra']);
    expect([slain, broken > 0]).toEqual([0, true]);
  });

  it('체력으로 치른 기술은 마력을 쓴 것으로 보지 않는다', () => {
    const b = facing('sandwhale', ['mage', 'warrior']);
    const m = Object.assign(hero(b, 'mage'), { charm: 'drycanteen', mp: 0 });
    foe(b).mem.gauge = 1;
    const orders = { mage: cast(m, 'fire', foe(b)), warrior: hit(foe(b)) };
    const value = courtWorth(look(b, m, { warrior: orders.warrior }), orders.mage, 300);
    freeze(b);
    expect(marks(resolveRound(b, orders), 'broken')).toEqual([foe(b).uid]);
    expect(value).toBeGreaterThan(0);
  });

  // ───────── 별 세는 기린 ─────────

  it('별 세는 기린 앞에서는 저마다 다른 수로 때린다', () => {
    const d = rule('stargazer', 'stars');
    let [news, hits] = [0, 0];
    duel('stargazer', 7, (b, orders) => {
      const u = foe(b);
      if (u.mem.down) return;
      const nos = strikers(b, u, orders).map((x) => starOf(orders[x.uid]!.cmd, orders[x.uid]!.stance)).filter((n) => n > 0);
      hits += nos.length;
      news += new Set(nos).size;
    });
    expect(d.top).toBeGreaterThan(PARTY.length);
    expect(news / hits).toBeGreaterThan(0.9);
  });

  it('이미 켜진 별과 앞사람이 켤 별에는 값을 치지 않고, 새 별이 없는 턴에는 가려질 몫까지 친다', () => {
    const b = facing('stargazer');
    const u = foe(b);
    const no = starOf(hit(u).cmd, 'normal');
    const value = (given: Record<string, Order> = {}): number => courtWorth(look(b, hero(b, 'taoist'), given), hit(u), 100);
    const fresh = value();
    expect(fresh).toBeGreaterThan(0);
    quick(hero(b, 'warrior'));
    expect(value({ warrior: hit(u) })).toBe(0);
    u.mem.gauge = 2;
    expect(value()).toBeGreaterThan(fresh);
    u.mem[`star${no}`] = 1;
    expect(value()).toBe(0);
  });

  // ───────── 보스_최종_진짜최종 ─────────

  const lawOf = (id: Law['id']): Law => {
    const note = rule('finalking', 'patch').notes.find((n) => n.id === id)!;
    return { id, up: note.up ?? 1, down: note.down ?? 1, ...(id === 'job' ? { gains: 'mage', loses: 'warrior' } : {}) };
  };

  it('얼룩이 지는 수에만 값을 친다', () => {
    for (const id of ['slow', 'swap', 'basic', 'job'] as const) {
      const b = facing('finalking');
      b.law = lawOf(id);
      for (const cls of PARTY) {
        for (const stance of STANCE_IDS) {
          const order = hit(foe(b), stance);
          const value = courtWorth(look(b, hero(b, cls), {}), order, 300);
          expect(value > 0, `${id} ${cls} ${stance}`).toBe(exploits(b.law, hero(b, cls), stance, order.cmd));
        }
      }
    }
  });

  it('맹공과 수비를 맞바꿨으면 수비 자세로 치고, 되돌아가면 맹공으로 친다', () => {
    for (const cls of PARTY) {
      const pose = (law: Law | null): StanceId => {
        const b = facing('finalking', [cls]);
        Object.assign(foe(b), { plan: { kind: 'idle' } });
        hero(b, cls).slots = [];
        b.law = law;
        return choose(b)[cls]!.stance;
      };
      expect([pose(lawOf('swap')), pose(null)], cls).toEqual(['guard', 'assault']);
    }
  });

  it('맞바꾼 동안에는 자세마다 뒤바뀐 만큼 때린다고 셈한다', () => {
    for (const cls of PARTY) {
      const pose = (law: Law | null): StanceId => {
        const b = meek(scene([cls], ['dummy']));
        hero(b, cls).slots = [];
        b.law = law;
        return choose(b)[cls]!.stance;
      };
      expect([pose(lawOf('swap')), pose(null)], cls).toEqual(['guard', 'assault']);
    }
  });

  it('느린 사람이 먼저 움직이는 동안에는 다 맞은 뒤에 걸릴 금강불괴를 걸지 않는다', () => {
    const shields = (law: Law | null): number => [1, 2, 3, 4, 5, 6].filter((seed) => {
      const b = facing('finalking', ['taoist', 'warrior', 'rogue']);
      b.rng.s = seed;
      Object.assign(foe(b), { spd: 60, plan: { kind: 'skill', skill: 'partsrain' } });
      for (const u of living(b, 'ally')) Object.assign(u, { hp: Math.round(u.maxHp * 0.3), slots: ['heal', 'vajra', 'curse', 'judge'].filter((id) => u.slots.includes(id as SkillId) || u.cls === 'taoist') });
      b.law = law;
      const { cmd } = choose(b).taoist!;
      return cmd.kind === 'skill' && cmd.skill === 'vajra';
    }).length;
    expect(shields(null)).toBeGreaterThan(0);
    expect(shields(lawOf('slow'))).toBe(0);
  });

  it('기본 공격을 올렸으면 기술보다 기본 공격을 더 자주 쓴다', () => {
    const basics = (law: Law | null): number =>
      sum([1, 2, 3, 4].map((seed) => {
        const b = armed('finalking', seed);
        Object.assign(foe(b), { plan: { kind: 'idle' }, tell: null });
        b.law = law;
        return Object.values(choose(b)).filter((o) => o.cmd.kind === 'attack').length;
      }));
    expect(basics(lawOf('basic'))).toBeGreaterThan(basics(null));
  });

  // ───────── 멈추지 않는지 ─────────

  it('곁 사냥터의 어느 무리 앞에서도 판단이 멈추지 않고, 고르는 동안 싸움을 바꾸지 않는다', () => {
    const met = new Set<MobId>();
    // 아직 만나지 않은 몹이 든 무리만 고른다
    const groups = DEN_IDS.filter((id) => DENS[id].since === 1).flatMap((id): (readonly MobId[])[] => [...DENS[id].floor.groups]).filter((mobs) => {
      const fresh = mobs.some((m) => !met.has(m));
      for (const m of mobs) met.add(m);
      return fresh;
    });
    expect(met.size).toBeGreaterThanOrEqual(28);
    for (const [i, mobs] of groups.entries()) {
      const b = party([...mobs], 1);
      const was = structuredClone(b);
      const orders = i % 2 === 0 ? autoAll(b) : noviceAll(b);
      expect(b, mobs.join()).toEqual(was);
      expect(Object.keys(orders).sort()).toEqual(living(b, 'ally').map((u) => u.uid).sort());
      resolveRound(b, orders);
    }
  });

  it('혼자 남아도 왕마다 명령을 고른다', () => {
    const kings = DEN_IDS.filter((id) => DENS[id].since === 1).map((id) => DENS[id].king);
    for (const king of kings) {
      for (const cls of PARTY) {
        const b = stage({ heroes: [cls], mobs: [king], boss: king, level: LEVEL, seed: 3 });
        for (let i = 0; i < 6 && !b.over; i++) {
          Object.assign(hero(b, cls), { hp: 20_000, maxHp: 20_000 });
          const order = choose(b)[cls];
          expect(order, `${king} ${cls}`).toBeDefined();
          resolveRound(b, { [cls]: order! });
        }
      }
    }
  });
});

describe('앞일을 그린 것', () => {
  type Make = (b: Battle) => Partial<Record<ClassId, Order>>;
  /** 전사, 도적, 주술사가 차례로 움직이고 도사가 그 뒤를 그려 본다. 적은 맨 나중에 움직인다 */
  const scene = (mobs: MobId[], king?: KingId): Battle => {
    const b = stage({ heroes: PARTY, mobs, boss: king, level: 30, seed: 3, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { hp: 9_000, maxHp: 9_000, atk: 60, def: 0, evade: 0, crit: 0, spd: 1, stance: 'normal', plan: { kind: 'idle' }, tell: null });
    PARTY.forEach((cls, i) => Object.assign(hero(b, cls), { spd: 90_000 / 5 ** i, crit: 0, evade: 0, leech: 0, mp: Math.round(hero(b, cls).maxMp * 0.7) }));
    return b;
  };
  interface Trace {
    hp: number;
    mp: number;
    shell: number;
    gauge: number;
    status: string[];
  }
  /** 도사의 차례가 오기 직전까지 벌어진 일을 되짚은 모습 */
  const played = (was: Battle, ev: BattleEvent[]): Record<string, Trace> => {
    const out: Record<string, Trace> = Object.fromEntries(was.units.map((u) => [u.uid, traced(u)]));
    for (const e of ev) {
      if (e.t === 'act' && e.uid === 'taoist') break;
      if (e.t === 'damage' || e.t === 'heal') out[e.uid]!.hp = e.hp;
      if (e.t === 'down') out[e.uid] = { ...out[e.uid]!, hp: 0, status: [] };
      if (e.t === 'mp') out[e.uid]!.mp = e.mp;
      if (e.t === 'shell') out[e.uid]!.shell = e.left;
      if (e.t === 'gauge') out[e.uid]!.gauge = e.now;
      if (e.t === 'status') out[e.uid]!.status = [...out[e.uid]!.status.filter((s) => s !== e.status), ...(e.on ? [e.status] : [])].sort();
    }
    return out;
  };
  const traced = (u: Unit): Trace => ({ hp: u.hp, mp: u.mp, shell: u.mem.shell ?? 0, gauge: u.mem.gauge ?? 0, status: Object.keys(u.status).sort() });
  /** 그린 것과 치른 것을 견준다. 피해는 운에 따라 7%까지 달라진다. 치른 뒤의 싸움과 사건을 돌려준다 */
  const alike = (b: Battle, make: Make, slack = 0.08): { b: Battle; ev: BattleEvent[]; drawn: Battle } => {
    const given: Record<string, Order> = { warrior: REST, rogue: REST, mage: REST, ...make(b) };
    const was = structuredClone(b);
    // 그려 보는 사람은 보통 자세로 맞는다고 친다
    const drawn = look(b, hero(b, 'taoist'), given, REST).b;
    const ev = resolveRound(b, { ...given, taoist: REST });
    const real = played(was, ev);
    for (const u of was.units) {
      const [guess, done] = [traced(unitOf(drawn, u.uid)), real[u.uid]!];
      const [g, n] = [guess.hp - u.hp, done.hp - u.hp];
      expect(Math.abs(g - n), `${u.name}의 체력이 ${Math.round(g)} 달라진다고 보았는데 ${n} 달라졌다`).toBeLessThanOrEqual(3 + slack * Math.max(Math.abs(g), Math.abs(n)));
      if (done.hp > 0) expect({ ...guess, hp: 0 }, u.name).toEqual({ ...done, hp: 0 });
    }
    return { b, ev, drawn };
  };
  const strike = (at = 0): Make => (b) => ({ warrior: hit(foe(b, at)), rogue: hit(foe(b, at)), mage: cast(hero(b, 'mage'), 'fire', foe(b, at)) });

  it.each(['xhopper', 'xpheasant', 'xwolf', 'windchick', 'magnetcow', 'bulbfly', 'crestdino', 'penguin', 'seal', 'dungbeetle', 'cloudsheep', 'wildgoose', 'cloudjelly', 'thunderbare', 'noname', 'copypaste'] as DenMob[])('%s: 셋이 차례로 때린 뒤가 실제와 같다', (mob) => {
    expect(MOBS[mob].trait).toBeDefined();
    const { ev, b } = alike(scene([mob, mob]), strike());
    expect(all(ev, 'melee').some((e) => e.target === foe(b).uid)).toBe(true);
  });

  it('늦게 아파할 적에게 미뤄진 피해가 실제로 쌓인 것과 같다', () => {
    const { b, drawn } = alike(scene(['xhopper']), strike());
    const [put, due] = [foe(drawn).mem.put ?? 0, foe(b).mem.due ?? 0];
    expect(due).toBeGreaterThan(0);
    expect(Math.abs(put - due) / due).toBeLessThan(0.08);
  });

  it('숫자가 넘쳐 체력이 가득 차는 것까지 그린다', () => {
    const b = scene(['xfrog']);
    foe(b).hp = 20;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
    expect(foe(drawn).hp).toBe(foe(drawn).maxHp);
  });

  it('쓰러진 깡통 강아지의 부품이 곁의 기계에 붙는 것까지 그린다', () => {
    const b = scene(['tindog', 'magnetcow']);
    foe(b).hp = 1;
    // 자석이 서 있으면 가까운 공격이 닿지 않는다
    const { drawn } = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
    expect(foe(drawn, 1).mem.shell).toBe(TRAITS.scrapon.hits);
  });

  it('줄줄이 넘어지는 것까지 그린다', () => {
    const b = scene(['lemming', 'lemming', 'lemming', 'penguin']);
    for (const f of foes(b).slice(0, 3)) f.hp = 40;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
    expect(living(drawn, 'enemy').length).toBeLessThan(3);
    expect(foe(drawn, 3).hp).toBe(9_000);
  });

  it('모두를 때리면 앞의 것들이 쓰러져도 남은 피해가 넘어가지 않는 것까지 그린다', () => {
    const b = scene(['lemming', 'lemming', 'lemming']);
    for (const f of foes(b).slice(0, 2)) f.hp = 5;
    const { drawn } = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'thunder') }));
    expect(living(drawn, 'enemy')).toHaveLength(1);
  });

  it('등딱지에 튕기면 얼음은 남고, 묻은 독은 그래도 타는 것까지 그린다', () => {
    const hard = (status: Unit['status']): Battle => {
      const b = scene(['clubdino']);
      Object.assign(foe(b), { hp: 900_000, maxHp: 900_000, status, sting: { poison: 100 } });
      return b;
    };
    const iced = alike(hard({ frost: 9 }), (x) => ({ warrior: cast(hero(x, 'warrior'), 'quake') }));
    expect([all(iced.ev, 'link'), has(foe(iced.drawn), 'frost')]).toEqual([[], true]);
    const stung = alike(hard({ poison: 9 }), (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
    expect([all(stung.ev, 'link').map((e) => e.link), has(foe(stung.drawn), 'poison')]).toEqual([['wildfire'], false]);
  });

  it('놀란 순록이 들이받는 것까지 그린다', () => {
    const { drawn, ev } = alike(scene(['reindeer', 'penguin']), (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }));
    expect(said(ev)).toContain('놀라');
    expect(hero(drawn, 'taoist').hp).toBeLessThan(hero(drawn, 'taoist').maxHp);
  });

  it('신기루에는 닿지 않고, 모두를 때리는 기술은 닿는 것까지 그린다', () => {
    const lost = (make: Make): number => {
      const b = scene(['fennec']);
      foe(b).form = 1;
      const { drawn } = alike(b, make);
      return 9_000 - foe(drawn).hp;
    };
    expect(lost(strike())).toBe(0);
    expect(lost((b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }))).toBeGreaterThan(0);
  });

  it('망보기가 첫 공격만 피하게 하는 것까지 그린다', () => {
    const { drawn, ev } = alike(scene(['camel', 'meerkat']), strike());
    expect(all(ev, 'miss')).toHaveLength(1);
    expect(foe(drawn).hp).toBeLessThan(9_000);
  });

  it('신기루를 친 것은 망보기가 알려 주지 않으므로, 그다음 공격이 빗나가는 것까지 그린다', () => {
    const b = scene(['fennec', 'camel', 'meerkat']);
    foe(b).form = 1;
    alike(b, (x) => ({ warrior: hit(foe(x)), rogue: hit(foe(x, 1)) }));
  });

  it('낙타의 물통이 터져 마력이 차는 것까지 그린다', () => {
    const b = scene(['camel', 'dungbeetle']);
    foe(b).hp = 1;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
    expect(hero(drawn, 'taoist').mp).toBeGreaterThan(Math.round(hero(drawn, 'taoist').maxMp * 0.7));
  });

  it('한기는 쉬거나 불을 쓴 사람에게서만 녹는 것까지 그린다', () => {
    const b = scene(['seal']);
    for (const u of living(b, 'ally')) Object.assign(u, { status: { chilled: Infinity }, mem: { ...u.mem, chilled: 1 } });
    const { drawn } = alike(b, (x) => ({ warrior: REST, rogue: hit(foe(x)), mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
    expect(PARTY.slice(0, 3).map((c) => has(hero(drawn, c), 'chilled'))).toEqual([false, true, false]);
  });

  it('기계 호랑이의 칸이 빠지는 것까지 그린다', () => {
    const b = scene(['clocktiger'], 'clocktiger');
    const d = rule('clocktiger', 'program');
    foe(b).hp = foe(b).maxHp = 1_000;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
    expect(partAt(foe(drawn), d, stepOf(foe(drawn), d) + 1)).toBeUndefined();
  });

  it('수를 넘겨 움직인 사람이 술래에게 물리는 것까지 그린다', () => {
    const b = scene(['tyrant'], 'tyrant');
    Object.assign(foe(b).mem, { quota: 2, moved: 0 });
    // 그려 볼 때 무는 것도 운을 탄다
    const { drawn } = alike(b, strike(), 0.16);
    expect(PARTY.map((c) => hero(drawn, c).hp < hero(drawn, c).maxHp)).toEqual([false, false, true, false]);
  });

  it('산에 쌓이는 눈이 실제와 같다', () => {
    const d = rule('mammoth', 'avalanche');
    const { drawn } = alike(scene(['mammoth'], 'mammoth'), strike());
    expect(foe(drawn).mem.gauge).toBe(2 * d.packs + d.melts);
  });

  it('마력을 쓴 사람의 냄새까지 그린다. 가장 많이 쓴 사람이 덮쳐진다고 본다', () => {
    for (const skill of ['fire', 'thunder'] as SkillId[]) {
      const { drawn, ev } = alike(scene(['sandwhale'], 'sandwhale'), (b) => ({ warrior: cast(hero(b, 'warrior'), 'skysplit', foe(b)), mage: cast(hero(b, 'mage'), skill, foe(b)) }));
      const gulped = all(ev, 'mobskill').filter((e) => e.skill === rule('sandwhale', 'thirst').gulp).flatMap((e) => e.targets);
      expect(gulped, skill).toEqual([scented(drawn)?.uid]);
    }
  });

  it('켜지는 별과, 다 켜져 쏟아지는 것까지 그린다', () => {
    const d = rule('stargazer', 'stars');
    const first = alike(scene(['stargazer'], 'stargazer'), strike());
    // 기본 공격 둘은 한 수다
    expect(foe(first.drawn).mem.gauge).toBe(2);
    const b = scene(['stargazer'], 'stargazer');
    foe(b).mem.gauge = d.top - 1;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
    expect(foe(drawn).hp).toBeLessThan(9_000 * (1 - d.crash));
  });

  it('얼룩이 다 져서 고친 것이 되돌아가는 것까지 그린다', () => {
    const d = rule('finalking', 'patch');
    const b = scene(['finalking'], 'finalking');
    const note = d.notes.find((n) => n.id === 'basic')!;
    b.law = { id: 'basic', up: note.up ?? 1, down: note.down ?? 1 };
    foe(b).mem.gauge = d.bugs - 1;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)), rogue: hit(foe(x)) }));
    expect(drawn.law).toBeNull();
  });

  it('맞바꾼 자세와 조정된 직업의 피해까지 그린다', () => {
    const lost = (law: Law | null, cls: ClassId, stance: StanceId): number => {
      const b = scene(['finalking'], 'finalking');
      b.law = law;
      const { drawn } = alike(b, (x) => ({ [cls]: hit(foe(x), stance) }));
      return 9_000 - foe(drawn).hp;
    };
    const swap: Law = { id: 'swap', up: 1, down: 1 };
    expect(lost(swap, 'warrior', 'guard') / lost(null, 'warrior', 'normal')).toBeCloseTo(STANCES.assault.deal, 1);
    const note = rule('finalking', 'patch').notes.find((n) => n.id === 'job')!;
    const job: Law = { id: 'job', up: note.up ?? 1, down: note.down ?? 1, gains: 'rogue', loses: 'warrior' };
    expect(lost(job, 'rogue', 'normal') / lost(null, 'rogue', 'normal')).toBeCloseTo(job.up, 1);
    expect(lost(job, 'warrior', 'normal') / lost(null, 'warrior', 'normal')).toBeCloseTo(job.down, 1);
  });

  it('합격기로 술래의 수를 넘기면 함께 나선 사람이 물리는 것까지 그린다', () => {
    const b = scene(['tyrant'], 'tyrant');
    b.momentum = 100;
    Object.assign(foe(b).mem, { quota: 1, moved: 0 });
    const { ev } = alike(b, (x) => ({ warrior: does({ kind: 'combo', combo: comboOf('warrior', 'rogue').id, mate: 'rogue', target: foe(x).uid }), rogue: REST }), 0.16);
    expect(all(ev, 'mobskill').filter((e) => e.skill === rule('tyrant', 'redlight').bite).flatMap((e) => e.targets)).toEqual(['rogue']);
  });
});
