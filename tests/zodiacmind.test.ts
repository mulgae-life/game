import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import type { Orders } from '../src/core/ai/foresee';
import { courtWorth } from '../src/core/ai/kings';
import { look } from '../src/core/ai/view';
import { adjoins, assailants, blowsOf, boardOf, dueIn, fateOf, forecast, has, living, marchOf, nested, pullOf, resolveRound, snaggedTo, solves, threaded, unitOf } from '../src/core/battle';
import { makeRng } from '../src/core/rng';
import { spiritFlag } from '../src/core/party';
import { openBattle } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, DenMob, KingId, MobId, Order, StanceId, StatusId, Unit } from '../src/core/types';
import { ZODIAC } from '../src/data/dens/zodiac';
import { charmOf } from '../src/data/gear';
import type { RiddleId } from '../src/data/kings';
import { followable, helpsOf } from '../src/data/buddies';
import { MOBS } from '../src/data/mobs';
import { comboOf, MOB_SKILLS, STANCE_IDS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { dialOf } from '../src/ui/BossBar';
import { advice, outcome, poseSays, readNature, thwarted } from '../src/ui/advice';
import { all, blow, cast, court, does, EMPTY, fell, foe, foes, freeze, hardy, hero, hit, marks, PARTY, pit, quick, REST, rule, stage, still, turn, used } from './kit';
import { autoAll, outfit, place, squad } from './play';

// 열두 띠의 앞 네 곳에서 동료가 고르는 일과, 화면의 글이 말하는 대로 되는지

describe('네 신 앞에서 동료의 판단', () => {
  const kites = rule('kitedragon', 'kite');
  const quiz = rule('riddlesnake', 'riddle');
  const yuts = rule('yuthorse', 'yut');
  /** 이 사냥터까지 온 일행이 장비를 갖추고 맞선다. 이끄는 사람은 전사다 */
  const open = (mobs: MobId[], seed: number): Battle => {
    const run = outfit(squad('warrior', 36, seed), 6);
    run.loop = 1;
    return openBattle(run, place(run, mobs), false);
  };
  const team = (b: Battle): Unit[] => living(b, 'ally');
  const poses = (b: Battle, o: Orders): StanceId[] => team(b).map((u) => o[u.uid]!.stance);
  /** 이 사람들이 정한 것을 두고 나머지가 고른다 */
  const follow = (b: Battle, given: Orders): Orders => ({ ...given, ...chooseOrders(b, team(b).filter((u) => !given[u.uid]), given) });
  const wind = (b: Battle, at: number, by: number): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { gauge: at, wind: kites.winds.findIndex((w) => w.by === by), blown: b.round });
    return u;
  };
  const ask = (b: Battle, id: RiddleId, again = 0): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { riddle: quiz.quiz.findIndex((q) => q.id === id), phrase: 0, asked: b.round, again });
    return u;
  };
  const board = (b: Battle, theirs: number, by: number): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { gauge: theirs * yuts.cells, cast: by, threw: b.round });
    return u;
  };
  const point = (b: Battle, first: number, second: number): readonly [Unit, Unit] => {
    Object.assign(foe(b).mem, { first, second, asked: b.round });
    return threaded(b, foe(b))!;
  };
  const answered = (b: Battle, id: RiddleId, o: Orders): boolean => solves(id, marchOf(b, o), poses(b, o));

  // ───────── 용 ─────────

  it('이어 싸우는 동안 용의 줄은 대개 가운데에 머물고 끊기지 않는다', () => {
    const fates: ReturnType<typeof fateOf>[] = [];
    for (const seed of [1, 2]) {
      const b = open(['kitedragon'], seed);
      for (let i = 0; i < 5 && !b.over; i++) {
        const u = foe(b);
        const o = autoAll(b);
        const by = u.mem.blown === b.round && !u.mem.down ? kites.winds[u.mem.wind!]!.by : null;
        const fate = by === null ? null : fateOf(kites, u.mem.gauge! + by + pullOf(poses(b, o)));
        // 굳힌 턴에는 줄이 그대로라 자세를 맞추지 않는다
        if (!marks(resolveRound(b, o), 'stun').includes(u.uid) && by !== null) fates.push(fate);
        for (const x of [foe(b), ...team(b)]) Object.assign(x, { hp: x.maxHp, mp: x.maxMp });
      }
    }
    expect(fates).not.toContain('snap');
    expect(fates.filter((x) => x === 'sweet').length / fates.length).toBeGreaterThan(0.5);
  });

  it.each(['normal', 'assault', 'guard'] as StanceId[])('사람이 먼저 %s 자세를 정하면 나머지가 줄을 가운데로 맞춘다', (stance) => {
    for (const [at, by] of [[kites.start, 0], [kites.sweet[1], 1], [kites.sweet[1], -1]] as const) {
      const b = open(['kitedragon'], 3);
      const u = wind(b, at, by);
      const o = follow(b, { me: hit(u, stance) });
      expect(o.me).toEqual(hit(u, stance));
      expect(fateOf(kites, at + by + pullOf(poses(b, o))), `${at}칸에 바람 ${by}`).toBe('sweet');
    }
  });

  it('남은 한 사람이 당기거나 늦춰 줄을 대개 가운데에 둔다', () => {
    const seeds = [1, 2, 3, 4, 5, 6];
    for (const [at, want] of [[kites.sweet[0] - 1, 1], [kites.sweet[1] + 1, -1]] as const) {
      const right = seeds.filter((seed) => {
        const b = open(['kitedragon'], seed);
        const u = wind(b, at, 0);
        const given = { me: hit(u), 'mate-rogue': hit(u), 'mate-mage': hit(u) };
        return pullOf([follow(b, given)['mate-taoist']!.stance]) === want;
      });
      expect(right.length, `${at}칸`).toBeGreaterThan(seeds.length / 2);
    }
  });

  it('곧 쓰러질 사람은 줄에 맞추려고 맹공 자세를 잡지 않는다', () => {
    const pose = (share: number): StanceId => {
      const b = open(['kitedragon'], 2);
      const u = wind(b, kites.sweet[0] - 1, 0);
      const rogue = unitOf(b, 'mate-rogue');
      Object.assign(u, { stance: 'normal', atk: 500, plan: { kind: 'attack', target: rogue.uid }, tell: { text: '', tone: 'warn', target: rogue.uid } });
      Object.assign(rogue, { hp: Math.round(rogue.maxHp * share), evade: 0 });
      // 다른 사람이 살려 주지 않기로 했다
      return follow(b, { me: hit(u), 'mate-mage': hit(u), 'mate-taoist': hit(u) })['mate-rogue']!.stance;
    };
    expect([pose(1), pose(0.25) === 'assault']).toEqual(['assault', false]);
  });

  // ───────── 뱀 ─────────

  it.each(quiz.quiz.map((q) => q.id))('실제 장비의 일행이 함께 고르면 %s 문제에 답한다', (id) => {
    const b = open(['riddlesnake'], 4);
    const mage = unitOf(b, 'mate-mage');
    mage.slots = ['fire', 'frost', 'thunder', 'mana'];
    ask(b, id);
    const o = autoAll(b);
    expect(answered(b, id, o)).toBe(true);
    if (id === 'solo') expect(assailants(marchOf(b, o))).toHaveLength(1);
  });

  it('다른 사람이 이미 답했으면 나까지 답하는 데 값을 매기지 않는다', () => {
    const b = open(['riddlesnake'], 1);
    ask(b, 'rest', 1);
    const u = unitOf(b, 'mate-mage');
    expect(courtWorth(look(b, u, {}), REST, 0)).toBeGreaterThan(0);
    expect(courtWorth(look(b, u, { me: REST }), REST, 0)).toBe(0);
  });

  it('하나만 치라는 문제에서 한 사람이 치기로 했으면 아무도 더 나서지 않는다', () => {
    const b = open(['riddlesnake'], 2);
    const u = ask(b, 'solo', 1);
    const o = follow(b, { me: hit(u) });
    expect(assailants(marchOf(b, o))).toEqual(['me']);
  });

  it('이끄는 사람이 직접 고르면 처음 낸 문제는 맡겨 두고, 다시 낸 문제에는 나서서 답한다', () => {
    const worth = (again: number): number => {
      const b = open(['riddlesnake'], 1);
      ask(b, 'heal', again);
      const u = unitOf(b, 'mate-taoist');
      return courtWorth(look(b, u, {}, undefined, [], false), cast(u, 'heal', u), 0);
    };
    expect(worth(0)).toBe(0);
    expect(worth(1)).toBeGreaterThan(0);
  });

  it('답할 사람을 합격기의 짝으로 데려가 답을 잃지 않는다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const b = open(['riddlesnake'], seed);
      b.momentum = 100;
      Object.assign(ask(b, 'heal'), { stance: 'normal', plan: { kind: 'skill', skill: 'sleeptale' } });
      expect(answered(b, 'heal', autoAll(b)), `씨앗 ${seed}`).toBe(true);
    }
  });

  it('모두에게 묻는 문제에서 합격기에 따라나선 사람은, 처음 낸 문제여도 앞사람들의 자세에 맞춘다', () => {
    for (const seed of [1, 2, 3, 4]) {
      for (const stance of ['normal', 'assault', 'guard'] as const) {
        const b = open(['riddlesnake'], seed);
        b.momentum = 100;
        const u = ask(b, 'alike');
        const given: Orders = { me: { stance, cmd: { kind: 'combo', combo: comboOf('warrior', 'rogue').id, mate: 'mate-rogue', target: u.uid } }, 'mate-mage': hit(u, stance), 'mate-taoist': hit(u, stance) };
        // 화면은 짝에게 묻지 않고 스스로 정하게 한다
        const o = { ...given, ...chooseOrders(b, [unitOf(b, 'mate-rogue')], given) };
        expect(answered(b, 'alike', o), `씨앗 ${seed}, ${stance}`).toBe(true);
      }
    }
  });

  // ───────── 말 ─────────

  it('신의 말을 잡을 수 있으면 잡고, 우리 말이 잡힐 수는 피한다', () => {
    for (const by of [1, 3]) {
      for (let theirs = 1; theirs <= yuts.names.length; theirs++) {
        const b = open(['yuthorse'], theirs);
        board(b, theirs, by);
        const n = assailants(marchOf(b, autoAll(b))).length || yuts.names.length;
        expect(n, `신의 말 ${theirs}칸, 끗 ${by}`).toBe(theirs);
      }
    }
    // 잡을 수는 없고 넷이 모두 치면 잡힌다
    const b = open(['yuthorse'], 1);
    board(b, yuts.cells - 1, yuts.names.length);
    expect(assailants(marchOf(b, autoAll(b)))).not.toHaveLength(4);
  });

  it('사람이 치기로 했든 쉬기로 했든 나머지가 신의 말을 잡을 만큼만 나선다', () => {
    for (const [mine, theirs] of [[true, 4], [true, 2], [true, 1], [false, 3], [false, 2]] as const) {
      const b = open(['yuthorse'], 2);
      const u = board(b, theirs, 4);
      // 보통 자세로 서면 한 대에 쓰러질 수도 있어, 잡는 것보다 살리는 일이 먼저가 된다
      const o = follow(b, { me: mine ? hit(u, 'guard') : does({ kind: 'rest' }, 'guard') });
      expect(assailants(marchOf(b, o)).length, `${mine ? '치고' : '쉬고'} ${theirs}칸`).toBe(theirs);
    }
  });

  it('합격기에 데려갈 사람을 더 나설 사람으로 세지 않는다', () => {
    const b = open(['yuthorse'], 1);
    b.momentum = 100;
    // 넷이 모두 나서도 다섯 칸은 가지 못한다
    const u = board(b, 5, 3);
    const v = look(b, unitOf(b, 'me'), {});
    expect(courtWorth(v, REST, 0)).toBeGreaterThan(0);
    expect(courtWorth(v, does({ kind: 'combo', combo: 'cross', mate: 'mate-rogue', target: u.uid }), 0)).toBeLessThanOrEqual(0);
  });

  it('우리 말이 잡힐 자리에서는 신을 굳혀 윷을 놓치게 하는 것을 낫게 친다', () => {
    const b = open(['yuthorse'], 2);
    const u = board(b, 1, 1);
    // 둘이 치면 우리 말이 2칸에 서고, 신의 말도 2칸으로 온다
    const v = look(b, unitOf(b, 'mate-mage'), { me: hit(u), 'mate-rogue': hit(u), 'mate-taoist': REST });
    expect(courtWorth(v, REST, 0)).toBeLessThan(0);
    expect(courtWorth(v, cast(unitOf(b, 'mate-mage'), 'shock', u), 0)).toBe(0);
  });

  // ───────── 양 ─────────

  it('짚인 두 사람은 거의 늘 잇달아 서고 나머지는 끼지 않는다', () => {
    const list = [1, 2, 3, 4].flatMap((x) => [1, 2, 3, 4].filter((y) => y !== x).map((y) => [x, y] as const));
    const joined = list.filter(([x, y], i) => {
      const b = open(['yarnsheep'], 1 + (i % 3));
      const pair = point(b, x, y);
      return adjoins(marchOf(b, autoAll(b)).map(({ uid }) => uid), pair);
    });
    expect(joined.length / list.length).toBeGreaterThan(0.8);
  });

  it('사람이 먼저 정한 차례에 짚인 짝이 맞추고 남이 비켜선다', () => {
    for (const stance of ['normal', 'first', 'guard'] as const) {
      const b = open(['yarnsheep'], 2);
      const pair = point(b, 1, 4);
      const o = follow(b, { me: hit(foe(b), stance) });
      expect(pair[0].uid).toBe('me');
      expect(adjoins(marchOf(b, o).map(({ uid }) => uid), pair), stance).toBe(true);
    }
  });

  // ───────── 살리기가 먼저다 ─────────

  it.each(Object.values(ZODIAC).map((z) => z.king))('%s 앞에서 곧 쓰러질 사람이 있으면 놀이보다 먼저 살린다', (king) => {
    const b = open([king], 3);
    const u = foe(b);
    if (king === 'kitedragon') wind(b, kites.start, 1);
    // 답이 회복이 아니어도 살려야 한다
    if (king === 'riddlesnake') ask(b, 'solo');
    if (king === 'yuthorse') board(b, 4, 3);
    if (king === 'yarnsheep') point(b, 4, 1);
    const prey = unitOf(b, 'mate-rogue');
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: prey.uid }, tell: { text: '', tone: 'warn', target: prey.uid } });
    for (const x of team(b)) x.evade = 0;
    prey.hp = Math.round(prey.maxHp * 0.1);
    const twin = structuredClone(b);
    expect(fell(resolveRound(twin, Object.fromEntries(team(twin).map((x) => [x.uid, hit(foe(twin))]))), prey)).toBe(true);
    expect(fell(resolveRound(b, autoAll(b)), prey)).toBe(false);
  });
});

describe('띠의 몹 앞에서 동료의 판단', () => {
  const open = (mobs: MobId[], seed: number): Battle => {
    const run = outfit(squad('warrior', 36, seed), 6);
    run.loop = 1;
    return openBattle(run, place(run, mobs), false);
  };
  /** 때릴 뜻이 없고 한 턴에 쓰러지지 않는 적으로 바꾼다 */
  const meek = (b: Battle): Battle => {
    for (const f of foes(b)) Object.assign(f, { hp: 50_000, maxHp: 50_000, stance: 'normal', plan: { kind: 'idle' } });
    return b;
  };
  const aimed = (o: Orders, to: Unit): number => Object.values(o).filter(({ cmd }) => 'target' in cmd && cmd.target === to.uid).length;

  it('딸꾹질하거나 헛디딘 쪽으로 몰아친다', () => {
    for (const seed of [1, 2, 3]) {
      const a = meek(open(['dragonlet', 'dragonlet'], seed));
      foe(a, 1).mem.hic = a.round;
      const c = meek(open(['dicesnake', 'dicesnake'], seed));
      Object.assign(foe(c, 0).mem, { eye: 4, eyeAt: c.round });
      Object.assign(foe(c, 1).mem, { eye: 1, eyeAt: c.round });
      for (const b of [a, c]) {
        const o = autoAll(b);
        expect(aimed(o, foe(b, 1)), `${foe(b).name}, 씨앗 ${seed}`).toBeGreaterThanOrEqual(2);
        // 남는 손으로 다른 쪽을 굳히는 것까지는 괜찮다
        expect(aimed(o, foe(b, 0)), `${foe(b).name}, 씨앗 ${seed}`).toBeLessThanOrEqual(1);
      }
    }
  });

  it('말미잘이 숨긴 것은 겨누지 않는다', () => {
    for (const seed of [1, 2, 3]) {
      const b = meek(open(['anemone', 'pony'], seed));
      // 말미잘을 굳히면 드러나므로 버티게 한다
      foe(b).status.steady = 9;
      expect(nested(b, foe(b, 1))).toBe(true);
      expect(aimed(autoAll(b), foe(b, 1)), `씨앗 ${seed}`).toBe(0);
    }
  });

  it('길고양이는 건드리지 않아 선물을 받는다', () => {
    const b = open(['onion', 'alleycat'], 2);
    const cat = foe(b, 1);
    for (let i = 0; i < TRAITS.aloof.turns; i++) {
      expect(cat.mem.stirred).toBeFalsy();
      resolveRound(b, autoAll(b));
    }
    expect([cat.gone, cat.hp]).toEqual([true, cat.maxHp]);
  });

  it('껍질이 남은 양파에게 전사는 여러 번 치는 수를 쓴다', () => {
    for (const seed of [1, 2, 3]) {
      const b = open(['onion', 'onion'], seed);
      const { stance, cmd } = autoAll(b).me!;
      expect(cmd.kind, `씨앗 ${seed}`).toBe('skill');
      if (cmd.kind === 'skill') expect(blowsOf(b, unitOf(b, 'me'), { ...cmd, target: foe(b).uid }, stance).length, `씨앗 ${seed}`).toBeGreaterThan(1);
    }
  });

  it('조랑말에게는 되도록 차이지 않게 친다', () => {
    const kicks = (choose: (b: Battle) => Orders): number => {
      let n = 0;
      for (const seed of [1, 2]) {
        const b = open(['pony', 'pony'], seed);
        for (let i = 0; i < 3 && !b.over; i++) n += all(resolveRound(b, choose(b)), 'log').filter((e) => e.text.includes('뒷발로')).length;
      }
      return n;
    };
    const plain = kicks((b) => Object.fromEntries(living(b, 'ally').map((u) => [u.uid, hit(living(b, 'enemy')[0]!)])));
    expect(plain).toBeGreaterThan(3);
    expect(kicks(autoAll)).toBeLessThan(plain / 3);
  });

  it('사냥터마다 가장 큰 무리와 네 신 앞에서 싸움을 바꾸지 않고 모두의 명령을 고른다', () => {
    const groups: MobId[][] = Object.values(ZODIAC).flatMap((z) => [[z.king], z.floor.groups.at(-1)!]);
    groups.forEach((mobs, i) => {
      const b = open(mobs, 1 + (i % 5));
      const was = structuredClone(b);
      const o = autoAll(b);
      expect(b, mobs.join()).toEqual(was);
      expect(Object.keys(o).sort(), mobs.join()).toEqual(living(b, 'ally').map((u) => u.uid).sort());
      expect(() => resolveRound(b, o), mobs.join()).not.toThrow();
    });
  });
});

describe('내달린 발굽을 단 전사의 판단', () => {
  it('한 번 버티는 적은 달려온 기세가 있어도 한 대로 끝내려 하지 않고 이어 친다', () => {
    for (const mob of ['lizard', 'roach'] as const) {
      const b = stage({ heroes: ['warrior'], mobs: [mob], level: 33, seed: 10, more: { loop: 4, flags: [spiritFlag('gallop')] } });
      const [w, f] = [hero(b, 'warrior'), foe(b)];
      w.mem.ran = 1;
      Object.assign(w, { spd: 200, crit: 0, hp: Math.round(w.maxHp * 0.6) });
      const [n] = blowsOf(b, w, { kind: 'attack', target: f.uid }, 'normal');
      Object.assign(f, { hp: Math.round(n! * 0.08), atk: Math.round(w.maxHp * 0.1), evade: 0, stance: 'normal', plan: { kind: 'attack' }, tell: null });
      const ev = resolveRound(b, chooseOrders(b, [w], {}, w));
      expect([fell(ev, f), w.hp], mob).toEqual([true, Math.round(w.maxHp * 0.6)]);
    }
  });
});

describe('내달린 발굽을 단 전사가 고르는 자세', () => {
  const ready = (seed: number, flags: string[], momentum: number): { b: Battle; w: Unit } => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['silkpython'], level: 36, seed, more: { loop: 1, flags } });
    const [w, f] = [hero(b, 'warrior'), foe(b)];
    w.mem.ran = 1;
    // 짝의 필살기가 합격기보다 나은 턴이 섞이지 않게 한다
    hero(b, 'rogue').slots = ['backstab', 'hide'];
    Object.assign(f, { hp: 1e6, maxHp: 1e6, atk: Math.round(w.maxHp * 0.3), evade: 0, stance: 'normal', plan: { kind: 'attack' } });
    b.momentum = momentum;
    return { b, w };
  };
  const picks = (seed: number, flags: string[], momentum = 0): Order => (({ b, w }) => chooseOrders(b, [w], {}, w).warrior!)(ready(seed, flags, momentum));

  it('기세가 실리면 선공으로 치고, 실리지 않으면 선공을 고집하지 않는다', () => {
    const FLAG = [spiritFlag('gallop')];
    expect(picks(3, FLAG).stance).toBe('first');
    expect(picks(3, []).stance).not.toBe('first');
  });

  it('합격기에는 실리지 않으므로, 합격기를 고를 때의 자세는 기운이 없을 때와 같다', () => {
    const FLAG = [spiritFlag('gallop')];
    const duos = Array.from({ length: 12 }, (_, i) => [picks(i, FLAG, 100), picks(i, [], 100)] as const).filter(([a, z]) => a.cmd.kind === 'combo' && z.cmd.kind === 'combo');
    expect(duos.length).toBeGreaterThan(3);
    for (const [a, z] of duos) expect(a).toEqual(z);
  });
});

describe('앞일 그리기가 띠의 규칙과 맞는지', () => {
  interface Trace {
    hp: number;
    shell: number;
    status: StatusId[];
  }
  type Make = (b: Battle) => Partial<Record<ClassId, Order>>;
  const scene = (mobs: DenMob[], seed = 7): Battle => {
    const b = stage({ heroes: PARTY, mobs, level: 36, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { hp: 50_000, maxHp: 50_000, evade: 0 });
    freeze(b);
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 50_000, maxHp: 50_000, crit: 0, evade: 0 });
    // 도사가 맨 나중에 움직여야 앞의 셋이 한 일을 모두 되짚는다
    hero(b, 'taoist').spd = 1;
    return b;
  };
  const traced = (u: Unit): Trace => ({ hp: u.hp, shell: u.mem.shell ?? 0, status: Object.keys(u.status).sort() as StatusId[] });
  /** 도사의 차례가 오기 직전까지 벌어진 일을 되짚은 모습 */
  const played = (was: Battle, ev: BattleEvent[]): Record<string, Trace> => {
    const out: Record<string, Trace> = Object.fromEntries(was.units.map((u) => [u.uid, traced(u)]));
    for (const e of ev) {
      if (e.t === 'act' && e.uid === 'taoist') break;
      if (e.t === 'damage' || e.t === 'heal') out[e.uid]!.hp = e.hp;
      if (e.t === 'shell') out[e.uid]!.shell = e.left;
      if (e.t === 'status') out[e.uid]!.status = [...out[e.uid]!.status.filter((s) => s !== e.status), ...(e.on ? [e.status] : [])].sort();
    }
    return out;
  };
  /** 그린 것과 치른 것을 견준다. 피해는 운에 따라 7%까지 달라진다 */
  const alike = (b: Battle, make: Make): BattleEvent[] => {
    const given: Record<string, Order> = { warrior: REST, rogue: REST, mage: REST, ...make(b) };
    const was = structuredClone(b);
    const drawn = look(b, hero(b, 'taoist'), given, REST).b;
    const ev = resolveRound(b, { ...given, taoist: REST });
    const real = played(was, ev);
    for (const u of was.units) {
      const [guess, done] = [traced(unitOf(drawn, u.uid)), real[u.uid]!];
      const [g, n] = [guess.hp - u.hp, done.hp - u.hp];
      expect(Math.abs(g - n), `${u.name}의 체력이 ${Math.round(g)} 달라진다고 보았는데 ${n} 달라졌다`).toBeLessThanOrEqual(3 + 0.08 * Math.max(Math.abs(g), Math.abs(n)));
      expect({ ...guess, hp: 0 }, u.name).toEqual({ ...done, hp: 0 });
    }
    return ev;
  };
  const strike: Make = (b) => ({ warrior: hit(foe(b)), rogue: hit(foe(b), 'assault'), mage: cast(hero(b, 'mage'), 'thunder') });

  it.each(Object.values(ZODIAC).flatMap((z) => Object.keys(z.mobs)).filter((m) => m !== 'onion') as DenMob[])('%s: 셋이 차례로 때린 뒤가 실제와 같다', (mob) => {
    for (const seed of [1, 7]) {
      const b = scene([mob, mob], seed);
      const ev = alike(b, strike);
      expect(all(ev, 'damage').some((e) => e.uid === foe(b).uid)).toBe(true);
    }
  });

  it('먼저 움직인 조랑말을 가까이서 치면 차일 것까지 그린다', () => {
    const b = scene(['pony']);
    quick(foe(b));
    Object.assign(foe(b), { atk: 500 });
    const ev = alike(b, () => ({ warrior: hit(foe(b)) }));
    expect(all(ev, 'melee').some((e) => e.uid === foe(b).uid && e.target === 'warrior')).toBe(true);
  });

  it('멀리서 벗긴 양파의 껍질이 실제와 같다', () => {
    const b = scene(['onion']);
    alike(b, () => ({ mage: cast(hero(b, 'mage'), 'fire', foe(b)) }));
    expect(foe(b).mem.shell).toBe(TRAITS.peel.hits - 1);
  });

  it('양파를 가까이서 벗긴 사람의 앞이 흐려지는 것까지 그린다', () => {
    alike(scene(['onion']), (b) => ({ warrior: hit(foe(b)) }));
  });
});

describe('용과 뱀과 말과 양의 글', () => {
  const kites = rule('kitedragon', 'kite');
  const quiz = rule('riddlesnake', 'riddle');
  const yuts = rule('yuthorse', 'yut');
  const open = (king: KingId): Battle => hardy(court(king, PARTY));
  /** 화면이 귀띔을 부르는 꼴. 앞사람이 정한 일이 벌어진 뒤를 본다 */
  const guide = (b: Battle, cls: ClassId, given: Orders = {}, stance: StanceId = 'normal', command = true): string | null => {
    const soon = look(b, hero(b, cls), given, { ...REST, stance });
    return advice(soon.b, hero(b, cls), command, given, soon.turn, stance);
  };
  const wind = (b: Battle, at: number, i: number): Unit => Object.assign(foe(b), { mem: { ...foe(b).mem, gauge: at, wind: i, blown: b.round } });
  const board = (b: Battle, ours: number, theirs: number, by: number): Unit => Object.assign(foe(b), { mem: { ...foe(b).mem, gauge: ours + theirs * yuts.cells, cast: by, threw: b.round } });
  /** 당기는 칸의 합이 n이 되는 네 사람의 자세 */
  const pulling = (n: number): StanceId[] => PARTY.map((_, i) => (i < Math.abs(n) ? (n > 0 ? 'assault' : 'guard') : 'normal'));
  const orders = (b: Battle, poses: readonly StanceId[]): Orders => Object.fromEntries(PARTY.map((c, i) => [c, hit(foe(b), poses[i])]));

  it('자세를 고를 때 말한 칸으로 줄이 가고, 끊기거나 감긴다고 하면 그렇게 된다', () => {
    for (let at = 1; at < kites.top; at++) {
      for (let i = 0; i < kites.winds.length; i++) {
        for (const n of [-2, 0, 1, 3]) {
          const b = open('kitedragon');
          const u = wind(b, at, i);
          const o = orders(b, pulling(n));
          const { taoist, ...given } = o;
          const says = outcome(b, hero(b, 'taoist'), given, taoist!);
          const ev = resolveRound(b, o);
          const real = u.tell?.text === kites.hint ? '이대로면 줄이 끊긴다' : used(ev, u).includes(kites.reeled) ? '이대로면 줄이 감긴다' : `이대로면 줄이 ${u.mem.gauge}칸이다`;
          expect(says, `${at}칸, ${kites.winds[i]!.name}, 당김 ${n}`).toBe(real);
        }
      }
    }
  });

  it('골라 둔 자세가 있으면 첫 안내부터 그 자세를 넣어 셈한다', () => {
    for (let at = 1; at < kites.top; at++) {
      for (const stance of STANCE_IDS) {
        const b = open('kitedragon');
        wind(b, at, kites.winds.findIndex((w) => w.by === 1));
        const given = { warrior: hit(foe(b), 'assault') };
        const [first, then] = [guide(b, 'rogue', given, stance)!, outcome(b, hero(b, 'rogue'), given, { ...REST, stance })!];
        const seen = (s: string): string => (/끊긴다|감긴다|\d+칸이다/.exec(s) ?? [''])[0];
        expect(seen(first), `${at}칸, ${stance}: ${first}`).toBe(seen(then));
        expect(seen(first)).not.toBe('');
      }
    }
  });

  it('줄이 끊기거나 감길 때 권하는 자세는, 그대로 하면 줄이 산다', () => {
    const at = (gauge: number, by: number, poses: readonly StanceId[], stance: StanceId, command = true): string => {
      const b = open('kitedragon');
      wind(b, gauge, kites.winds.findIndex((w) => w.by === by));
      const given = Object.fromEntries(poses.map((s, i) => [PARTY[i]!, { ...REST, stance: s }]));
      return guide(b, PARTY[poses.length]!, given, stance, command)!;
    };
    const most = kites.top - 1;
    expect(at(most, 1, ['normal', 'normal', 'normal'], 'normal')).toContain('끊긴다. 수비 자세로 늦춘다');
    expect(at(1, -1, ['normal', 'normal', 'normal'], 'guard')).toContain('감긴다. 맹공 자세로 당긴다');
    // 마지막 사람이 바꿔도 늦었으면 앞사람을 물러야 한다. 이미 잡은 자세를 다시 권하지 않는다
    expect(at(most, 2, ['normal', 'normal', 'normal'], 'guard')).toContain('끊긴다. 무르기로 앞사람의 자세를 바꾼다');
    expect(at(1, -2, ['normal', 'normal', 'normal'], 'assault')).toContain('감긴다. 무르기로 앞사람의 자세를 바꾼다');
    expect(at(most, 2, ['normal'], 'guard')).toContain('끊긴다. 뒷사람까지 수비 자세로 늦춘다');
    expect(at(most, 2, [], 'normal', false)).toContain('끊긴다. 수비 자세면 나머지는 동료가 맞춘다');
  });

  it('길동무가 굳힐 수도 있는 턴에는 줄과 윷이 멈출 수도 있다고 말한다', () => {
    const numbers = (Object.keys(MOBS) as MobId[]).filter((m) => followable(m) && helpsOf(m).some((s) => MOB_SKILLS[s].gives?.status === 'stun'));
    expect(numbers.length).toBeGreaterThan(0);
    for (const [mob, due] of [[numbers[0]!, true], [numbers[0]!, false], ['piglet', true]] as const) {
      const may = mob !== 'piglet' && due;
      const k = open('kitedragon');
      wind(k, 3, kites.winds.findIndex((w) => w.by === 1));
      const y = open('yuthorse');
      board(y, 0, 2, 3);
      for (const b of [k, y]) {
        b.buddy = { mob, stage: 1 };
        // 나서는 턴으로 옮긴다. 바람과 윷은 이 턴에 난 것이어야 한다
        const at = b.round + dueIn(b)! + (due ? 0 : 1);
        for (const key of ['blown', 'threw'] as const) if (foe(b).mem[key] !== undefined) foe(b).mem[key] = at;
        b.round = at;
      }
      expect(guide(k, 'warrior')!.startsWith('길동무가 안 굳히면'), `${mob} ${due}`).toBe(may);
      expect(outcome(k, hero(k, 'warrior'), {}, REST)).toBe(`${may ? '길동무가 안 굳히면' : '이대로면'} 줄이 4칸이다`);
      expect(guide(y, 'warrior')!.includes('길동무가 굳히면 신의 말은 선다'), `${mob} ${due}`).toBe(may);
      // 버티고 있는 신은 길동무도 굳히지 못한다
      foe(k).status.steady = 2;
      expect(guide(k, 'warrior')).not.toContain('길동무');
    }
  });

  it('신이 움직인 뒤에야 굳히기로 했어도, 턴 끝의 줄과 윷은 멈춘다고 말한다', () => {
    const late = (b: Battle): Orders => ({ mage: cast(Object.assign(hero(b, 'mage'), { spd: 1 }), 'shock', foe(b), 1, 'guard') });
    const k = open('kitedragon');
    const line = foe(k);
    wind(k, 3, kites.winds.findIndex((w) => w.by === 1));
    expect(guide(k, 'warrior', late(k))).toContain('줄이 그대로다');
    resolveRound(k, { ...orders(k, pulling(0)), warrior: hit(line, 'assault'), ...late(k) });
    expect([has(line, 'stun') || has(line, 'steady'), line.mem.gauge]).toEqual([true, 3]);

    const y = open('yuthorse');
    const u = board(y, 4, 8, 1);
    const rest: Orders = { warrior: { ...REST, stance: 'guard' }, rogue: { ...REST, stance: 'guard' }, taoist: { ...REST, stance: 'guard' } };
    expect(guide(y, 'warrior')).toContain('우리 말이 잡힌다');
    expect(guide(y, 'warrior', late(y))).not.toContain('잡힌다');
    resolveRound(y, { ...rest, ...late(y) });
    expect([boardOf(u, yuts), u.mem.tread]).toEqual([{ ours: 4 + yuts.names.length, theirs: 8 }, undefined]);
  });

  it('동료도 늦게 굳히는 것까지 헤아려 줄과 윷의 값어치를 셈한다', () => {
    const late = (b: Battle): Orders => ({ mage: cast(Object.assign(hero(b, 'mage'), { spd: 1 }), 'shock', foe(b), 1, 'guard') });
    const early = (b: Battle): Orders => ({ mage: cast(quick(hero(b, 'mage')), 'shock', foe(b)) });
    const worth = (b: Battle, given: Orders, stance: StanceId): number => courtWorth(look(b, hero(b, 'warrior'), { rogue: REST, taoist: REST, ...given }), { ...REST, stance }, 0);
    const taut = court('kitedragon', PARTY);
    wind(taut, 6, kites.winds.findIndex((w) => w.by === 1));
    expect(worth(taut, {}, 'assault')).toBeLessThan(0);
    for (const s of ['assault', 'guard'] as const) expect(worth(taut, late(taut), s), s).toBe(0);
    const yard = court('yuthorse', PARTY);
    board(yard, 4, 8, 1);
    expect(worth(yard, { mage: REST }, 'guard')).toBeLessThan(-0.001);
    expect(worth(yard, late(yard), 'guard')).toBeCloseTo(worth(yard, early(yard), 'guard'), 6);
  });

  it('버티고 있는 왕은 굳지 않으므로 줄이 그대로라고 하지 않는다', () => {
    const b = open('kitedragon');
    const u = wind(b, 3, kites.winds.findIndex((w) => w.by === 1));
    u.status.steady = 2;
    expect(outcome(b, hero(b, 'mage'), {}, cast(quick(hero(b, 'mage')), 'shock', u))).toBe('이대로면 줄이 4칸이다');
  });

  it('신의 말이 나면 다음 턴에 더 세게 때린다고 알리고, 굳은 턴에는 알리지 않는다', () => {
    const b = open('yuthorse');
    const u = board(b, 0, yuts.cells - 1, 3);
    const plain = blow(b, u, hero(b, 'warrior'), 'normal');
    const ev = turn(b, { warrior: hit(u) });
    expect(all(ev, 'log').some((e) => e.text.includes('더 세게 때린다'))).toBe(true);
    expect(blow(b, u, hero(b, 'warrior'), 'normal') / plain).toBeCloseTo(yuts.laps);
    board(b, 1, 9, 1);
    expect(guide(b, 'warrior')).toContain('더 세게 때린다');
    u.status.stun = 2;
    expect(guide(b, 'warrior')).not.toContain('더 세게 때린다');
  });

  it('굳히기로 한 사람을 합격기에 데려가면 줄은 자세대로 움직인다고 말한다', () => {
    const b = open('kitedragon');
    b.momentum = 100;
    const u = wind(b, 3, kites.winds.findIndex((w) => w.by === 1));
    const given: Orders = { mage: cast(quick(hero(b, 'mage')), 'shock', u) };
    const duo: Order = { stance: 'assault', cmd: { kind: 'combo', combo: comboOf('warrior', 'mage').id, mate: 'mage', target: u.uid } };
    expect(outcome(b, hero(b, 'warrior'), given, duo)).toBe('이대로면 줄이 5칸이다');
    expect(guide(b, 'rogue', { ...given, warrior: duo })).toContain('줄이 5칸이다');
    still(b, { ...given, warrior: duo, rogue: hit(u), taoist: hit(u) });
    expect(u.mem.gauge).toBe(5);
  });

  it('지휘를 꺼 두었는데 여럿에게 묻는 문제면 그 까닭을 말한다', () => {
    const ask = (id: RiddleId): Battle => {
      const b = open('riddlesnake');
      Object.assign(foe(b).mem, { riddle: quiz.quiz.findIndex((q) => q.id === id), phrase: 0, asked: b.round, again: 0 });
      return b;
    };
    for (const round of [1, 9]) {
      for (const [id, given, says] of [['solo', false, '모두에게 묻는다'], ['alike', true, '모두에게 묻는다'], ['fire', true, '함께 묻는다'], ['rest', false, null]] as const) {
        const b = ask(id);
        b.round = round;
        foe(b).mem.asked = round;
        const before: Orders = given ? { warrior: REST } : {};
        const [off, on] = [false, true].map((command) => guide(b, 'mage', before, 'normal', command)!);
        expect(on, id).not.toContain('묻는다');
        if (says) expect(off, id).toContain(says);
        else expect(off, id).toBe(on);
      }
    }
  });

  it('앞사람이 말을 굳히기로 했으면, 신의 말이 서 있는 것으로 보고 말한다', () => {
    const says = (given: Orders): string => {
      const b = open('yuthorse');
      board(b, 3, 1, 4);
      return guide(b, 'taoist', given)!;
    };
    const b = open('yuthorse');
    const u = board(b, 3, 1, 4);
    expect(says({})).toContain('우리 말이 잡힌다');
    const shock = { mage: cast(quick(hero(b, 'mage')), 'shock', u) };
    expect(says(shock)).not.toContain('우리 말이 잡힌다');
    turn(b, { ...shock, warrior: hit(u), rogue: hit(u) });
    expect(boardOf(u, yuts)).toEqual({ ours: 5, theirs: 1 });
  });

  it('앞사람이 치기로 한 것보다 적은 수는 말하지 않는다', () => {
    const b = open('yuthorse');
    const u = board(b, 0, 1, 4);
    expect(guide(b, 'taoist', {})).toContain('1명이 직접 치면 신의 말을 잡는다');
    expect(guide(b, 'taoist', { warrior: hit(u), rogue: hit(u) })).not.toContain('신의 말을 잡는다');
  });

  it('앞사람이 용을 굳히기로 했을 때도 말한 칸이 실제와 같다', () => {
    const b = open('kitedragon');
    const u = wind(b, kites.start, kites.winds.findIndex((w) => w.by === 1));
    const given: Orders = { ...orders(b, pulling(0)), mage: cast(quick(hero(b, 'mage')), 'shock', u) };
    const says = outcome(b, hero(b, 'taoist'), given, hit(u));
    resolveRound(b, given);
    expect([says, u.mem.gauge]).toEqual(['굳히면 줄이 그대로다', kites.start]);
  });

  it('용의 머리 위에 뜬 바람만큼 줄이 간다', () => {
    const b = open('kitedragon');
    let seen = 0;
    for (let i = 0; i < 12; i++) {
      const u = foe(b);
      const blown = u.mem.blown === b.round && !u.mem.down;
      const was = u.mem.gauge!;
      const by = Number(/^[+-]\d+/.exec(u.tell!.text)?.[0] ?? 0);
      const ev = turn(b, orders(b, pulling(0)));
      if (!blown || fateOf(kites, was + by) === 'snap' || fateOf(kites, was + by) === 'reel' || u.mem.down) continue;
      seen += 1;
      expect(all(ev, 'gauge').at(-1)?.now ?? was).toBe(was + by);
    }
    expect(seen).toBeGreaterThan(3);
  });

  it('줄을 몇 턴 더 지키면 감긴다고 한 만큼 지키면 무너진다', () => {
    const b = open('kitedragon');
    const calm = kites.winds.findIndex((w) => w.by === 0);
    b.round = 9;
    wind(b, kites.sweet[0], calm);
    turn(b, orders(b, pulling(0)));
    wind(b, kites.sweet[0], calm);
    const left = Number(/(\d+)턴 더 지키면/.exec(guide(b, 'mage')!)![1]);
    for (let i = 1; i <= left; i++) {
      wind(b, kites.sweet[0], calm);
      turn(b, orders(b, pulling(0)));
      expect(has(foe(b), 'broken'), `${i}턴`).toBe(i === left);
    }
  });

  it('막대에 칠한 가운데 칸에서만 다음 턴에 더 아프게 맞는다', () => {
    const calm = kites.winds.findIndex((w) => w.by === 0);
    const { zone, most } = dialOf(foe(open('kitedragon')))!;
    for (let at = 1; at < most; at++) {
      const b = open('kitedragon');
      const w = hero(b, 'warrior');
      const plain = blow(b, w, foe(b), 'normal');
      turn(b, orders(wind(b, at, calm) && b, pulling(0)));
      const soft = blow(b, w, { ...foe(b), stance: 'normal' }, 'normal') / plain;
      expect(soft, `${at}칸`).toBeCloseTo(at >= zone![0] && at <= zone![1] ? kites.soft : 1);
    }
  });

  /** 도움말이 시키는 대로 한 명령. 나머지는 답이 되지 않는 일을 한다 */
  const doing: Record<RiddleId, (b: Battle, o: Record<ClassId, Order>) => Partial<Record<ClassId, Order>>> = {
    rest: () => ({ rogue: REST }),
    guard: (b) => ({ rogue: hit(foe(b), 'guard') }),
    counter: (b) => ({ rogue: hit(foe(b), 'counter') }),
    first: (b) => ({ rogue: hit(foe(b), 'first') }),
    heal: (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue')) }),
    fire: (b) => ({ mage: cast(hero(b, 'mage'), 'fire', foe(b)) }),
    ice: (b) => ({ mage: cast(hero(b, 'mage'), 'frost', foe(b)) }),
    bolt: (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }),
    solo: (b) => ({ rogue: REST, mage: REST, taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue')) }),
    alike: (_b, o) => ({ warrior: { ...o.warrior, stance: 'normal' } }),
  };
  it.each(quiz.quiz.map((q) => q.id))('%s 문제는 다시 낼 때의 도움말대로 하면 맞고, 안 하면 틀린다', (id) => {
    for (const does of [true, false]) {
      const b = open('riddlesnake');
      const u = foe(b);
      Object.assign(u.mem, { riddle: quiz.quiz.findIndex((q) => q.id === id), phrase: 0, asked: b.round, again: 1 });
      expect(guide(b, 'warrior')).toContain(quiz.quiz.find((q) => q.id === id)!.hint);
      // 맹공 한 사람과 보통 셋이 모두 치는 것은 어느 문제의 답도 아니다
      const plain: Record<ClassId, Order> = { warrior: hit(u, 'assault'), rogue: hit(u), mage: hit(u), taoist: hit(u) };
      turn(b, { ...plain, ...(does ? doing[id](b, plain) : {}) });
      expect(u.mem.gauge, does ? '도움말대로' : '딴 일').toBe(does ? 1 : 0);
    }
  });

  it('몇 개만 더 맞히라고 한 만큼 맞히면 무너진다', () => {
    const b = open('riddlesnake');
    const u = foe(b);
    b.round = 9;
    const answer = (): void => {
      Object.assign(u.mem, { riddle: quiz.quiz.findIndex((q) => q.id === 'rest'), phrase: 0, asked: b.round, again: 0 });
      turn(b);
    };
    answer();
    u.mem.again = 0;
    const left = Number(/(\d+)개만 더/.exec(guide(b, 'warrior')!)![1]);
    for (let i = 1; i <= left; i++) {
      expect(dialOf(u)).toMatchObject({ now: i, most: quiz.marks });
      answer();
      expect(has(u, 'broken'), `${i}번`).toBe(i === left);
    }
  });

  it('못 맞힌 문제를 다시 낼 때는 한 번 더 묻는다고 알린다', () => {
    const b = open('riddlesnake');
    const u = foe(b);
    Object.assign(u.mem, { riddle: quiz.quiz.findIndex((q) => q.id === 'rest'), phrase: 0, asked: b.round, again: 0 });
    turn(b, orders(b, pulling(1)));
    expect(u.mem.again).toBe(1);
    expect(u.tell?.text).toBe(quiz.says.both);
  });

  it('몇 명이 직접 치면 잡거나 잡힌다고 한 말이 그대로 맞는다', () => {
    const sayN = (text: string, tail: string): number | null => {
      const found = text.split('. ').find((x) => x.endsWith(tail));
      return found === undefined ? null : Number(/^(\d+)명/.exec(found)?.[1] ?? 0);
    };
    for (const [ours, theirs, by] of [[0, 2, 1], [0, 3, 1], [0, 4, 5], [0, 5, 2], [10, 1, 2], [0, yuts.cells - 1, 5], [3, 1, 5], [6, 9, 1], [0, 9, 3]] as const) {
      const shown = open('yuthorse');
      board(shown, ours, theirs, by);
      const text = guide(shown, 'warrior')!;
      const [win, lose] = [sayN(text, '신의 말을 잡는다'), sayN(text, '우리 말이 잡힌다')];
      for (let n = 0; n <= PARTY.length; n++) {
        const b = open('yuthorse');
        const u = board(b, ours, theirs, by);
        turn(b, Object.fromEntries(PARTY.slice(0, n).map((c) => [c, hit(u)])));
        expect([has(u, 'broken'), u.mem.tread === 1], `${ours}, ${theirs}, ${by}에 ${n}명: ${text}`).toEqual([win === n, lose === n]);
      }
    }
  });

  it('앞사람이 치기로 했으면 그 사람까지 센 수를 말한다', () => {
    const b = open('yuthorse');
    const u = board(b, 0, 2, 5);
    expect(guide(b, 'mage', { warrior: hit(u) })).toContain('2명이 직접 치면 신의 말을 잡는다');
    // 이미 셋이 나섰으면 두 칸에는 설 수 없다
    expect(guide(b, 'taoist', { warrior: hit(u), rogue: hit(u), mage: hit(u) })).not.toContain('신의 말을 잡는다');
  });

  it('홀려서 나설 수 없는 사람은 칠 수 있는 수에 넣지 않는다', () => {
    const b = open('yuthorse');
    board(b, 0, 4, 1);
    for (const c of ['rogue', 'mage', 'taoist'] as const) hero(b, c).status.charm = 3;
    expect(guide(b, 'warrior')).not.toContain('4명이 직접 치면');
  });

  it('윷판의 막대는 우리 말과 신의 말이 있는 칸을 보인다', () => {
    const b = open('yuthorse');
    const u = board(b, 1, 8, 2);
    turn(b, { warrior: hit(u), mage: hit(u) });
    expect(dialOf(u)).toMatchObject({ now: 3, rival: 10, most: yuts.cells });
    expect(boardOf(u, yuts)).toEqual({ ours: 3, theirs: 10 });
  });

  it('말한 두 사람이 말한 차례로 움직이면 털이 풀리고, 이어진다거나 어긋난다는 말도 맞는다', () => {
    for (let x = 1; x <= 4; x++) {
      for (let y = 1; y <= 4; y++) {
        if (x === y) continue;
        for (const right of [true, false]) {
          const b = open('yarnsheep');
          const u = foe(b);
          Object.assign(u.mem, { first: x, second: y, asked: b.round });
          const [a, c] = [PARTY[x - 1]!, PARTY[y - 1]!];
          const [head, next] = /^(.+) 바로 다음에 (.+?)(?:이|가) 움직이면 털이 풀린다/.exec(guide(b, 'warrior')!)!.slice(1);
          expect([head, next]).toEqual([hero(b, a).name, hero(b, c).name]);
          const o: Record<string, Order> = Object.fromEntries(PARTY.map((z) => [z, hit(u, 'guard')]));
          o[right ? a : c] = hit(u, 'first');
          o[right ? c : a] = hit(u);
          const { [c]: last, ...given } = o;
          const says = outcome(b, hero(b, c), given, last!);
          const was = dialOf(u)!.now;
          resolveRound(b, o);
          expect([says, was - dialOf(u)!.now], `${a} ${c}`).toEqual(right ? ['이대로면 실이 이어진다', 1] : ['이대로면 차례가 어긋난다', 0]);
        }
      }
    }
  });

  it('두 문장이 넘는 기록에는 끝에도 마침표가 있다', () => {
    const texts = new Set<string>();
    for (const king of Object.values(ZODIAC).map((z) => z.king)) {
      const b = open(king);
      b.rng = makeRng(3);
      for (let i = 0; i < 25; i++) {
        const some = PARTY.slice(0, i % 5);
        const o = Object.fromEntries(PARTY.map((c) => [c, some.includes(c) ? hit(foe(b), STANCE_IDS[i % 3]) : REST]));
        for (const e of all(resolveRound(b, o), 'log')) texts.add(e.text);
      }
    }
    const loose = [...texts].filter((t) => t.includes('. ') && !/[.!?…]$/.test(t));
    expect(loose).toEqual([]);
  });
});

describe('띠의 몹을 읽는 글', () => {
  it('뱀딸기는 말한 턴이 지나면 익고, 익은 것을 쓰러뜨리면 모두 체력을 되찾는다', () => {
    const b = pit(['warrior', 'mage'], ['snakeberry', 'skein']);
    const f = foe(b);
    const left = Number(/(\d+)턴이 지나면/.exec(readNature(b, f)!)![1]);
    for (let i = 1; i <= left; i++) {
      still(b);
      expect(f.form, `${i}턴`).toBe(i === left ? 1 : 0);
    }
    expect(readNature(b, f)).toContain('지금 쓰러뜨리면');
    f.hp = 1;
    for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp / 2);
    const item = does({ kind: 'item', item: 'meat', target: 'warrior' }, 'guard');
    const ev = still(b, { warrior: hit(f, 'first'), mage: { ...item, cmd: { kind: 'skill', skill: 'mana' } } });
    expect(all(ev, 'heal').filter((e) => e.uid === 'mage').map((e) => e.amount)).toContain(Math.round(hero(b, 'mage').maxHp * TRAITS.mellow.by));
  });

  it('길고양이만 남게 되면 그 턴이 끝날 때 떠난다고 말한다', () => {
    const b = pit(['warrior', 'taoist'], ['onion', 'alleycat']);
    const cat = foe(b, 1);
    Object.assign(foe(b), { hp: 1, evade: 0, mem: { ...foe(b).mem, shell: 0 } });
    expect(readNature(b, cat)).toMatch(/\d+턴 뒤에/);
    const kill = { warrior: hit(foe(b), 'first') };
    const soon = look(b, hero(b, 'taoist'), kill, REST).turn;
    expect(readNature(soon, unitOf(soon, cat.uid))).toContain('이번 턴이 끝나면 선물을 두고 떠난다');
    turn(b, kill);
    expect(cat.gone).toBe(true);
  });

  it('길고양이는 말한 턴 뒤에 선물을 두고 떠난다', () => {
    const b = pit(['warrior'], ['alleycat', 'skein']);
    const f = foe(b);
    const left = Number(/(\d+)턴 뒤에/.exec(readNature(b, f)!)![1]);
    const count = (): number => Object.values(b.bag).reduce((n, x) => n + x, 0);
    const was = count();
    for (let i = 1; i <= left; i++) {
      still(b);
      expect(f.gone ?? false, `${i}턴`).toBe(i === left);
    }
    expect(count()).toBe(was + 1);
  });

  it('지금 몰아치라고 한 턴에만 새끼용과 뱀주사위가 더 아프게 맞는다', () => {
    for (const mob of ['dragonlet', 'dicesnake'] as const) {
      const b = hardy(pit(['warrior'], [mob]));
      const f = foe(b);
      const seen = new Set<boolean>();
      for (let i = 0; i < 14; i++) {
        const open = readNature(b, f)!.includes('몰아친다') && readNature(b, f)!.includes('지금');
        const base = blow(b, hero(b, 'warrior'), { ...f, stance: 'normal', mem: {} }, 'normal');
        expect(blow(b, hero(b, 'warrior'), { ...f, stance: 'normal' }, 'normal') > base * 1.2, `${f.name} ${i}턴`).toBe(open);
        seen.add(open);
        turn(b);
      }
      expect(seen.size, f.name).toBe(2);
    }
  });

  it('바람막이 뒤에서 적 모두를 때리면 말한 만큼만 듣고, 하나만 치면 막힌다고 하지 않는다', () => {
    const b = pit(['mage'], ['shieldkite', 'stingkite']);
    const m = hero(b, 'mage');
    m.slots = ['fire', 'thunder'];
    const [wall, to] = foes(b) as [Unit, Unit];
    const swept = { kind: 'skill', skill: 'thunder', target: to.uid } as const;
    expect(thwarted(b, m, 'normal', swept, to)?.why).toContain(`${Math.round(TRAITS.windguard.by * 100)}%`);
    expect(thwarted(b, m, 'normal', { kind: 'skill', skill: 'fire', target: to.uid }, to)).toBeNull();
    const shut = forecast(b, m, does(swept))!;
    wall.status.stun = 2;
    expect(thwarted(b, m, 'normal', swept, to)).toBeNull();
    expect(shut / forecast(b, m, does(swept))!).toBeCloseTo(TRAITS.windguard.by, 1);
  });

  /** 윷가락들이 이 쪽으로 굴린 턴 */
  const tossed = (forms: number[]): Battle => {
    const b = pit(['warrior'], forms.map(() => 'yutstick'));
    const same = forms.length > 1 && forms.every((x) => x === forms[0]);
    foes(b).forEach((f, i) => Object.assign(f, { form: forms[i], mem: { ...f.mem, alike: Number(same) } }));
    return b;
  };

  it('모두 젖혀진 윷가락은 한 번씩 더 때린다고 알린다', () => {
    const b = tossed([0, 0]);
    expect(readNature(b, foe(b))).toContain('한 번씩 더 때린다');
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    expect(all(turn(b), 'melee').filter((e) => e.uid === foe(b).uid)).toHaveLength(2);
  });

  it('모두 엎어진 윷가락도 한 번씩 더 때린다고 알린다', () => {
    const b = tossed([1, 1]);
    expect(readNature(b, foe(b))).toContain('한 번씩 더 때린다');
  });

  it('젖혀진 것이 없으면 젖혀진 것부터 치라고 하지 않는다', () => {
    for (const forms of [[1], [1, 1]]) {
      const b = tossed(forms);
      expect(readNature(b, foe(b)), `${forms.length}개`).not.toContain('젖혀진 것부터');
      expect(thwarted(b, hero(b, 'warrior'), 'normal', { kind: 'attack', target: foe(b).uid }, foe(b))!.why, `${forms.length}개`).not.toContain('젖혀진 것부터');
    }
  });

  it('선공의 빈틈을 메우는 노리개를 달면, 고삐를 잡혀도 빈틈이 보인다고 하지 않는다', () => {
    const b = pit(['warrior'], ['stakemask']);
    const w = hero(b, 'warrior');
    const took = (u: Unit): number => blow(b, foe(b), { ...u, stance: 'first' }, 'normal') / blow(b, foe(b), { ...u, stance: 'normal' }, 'normal');
    const wore: Unit = { ...w, charm: 'silkshoe' };
    expect(charmOf(wore)?.firm).toBe(true);
    expect([took(w) > 1, poseSays(b, 'first', w).includes('빈틈은 그대로 보인다')]).toEqual([true, true]);
    expect([took(wore) > 1, poseSays(b, 'first', wore).includes('빈틈은 그대로 보인다')]).toEqual([false, false]);
  });

  it('혼자 남은 양말은 떠난다고 한 턴에 떠나고, 굳어서 못 떠날 때는 떠난다고 하지 않는다', () => {
    for (const stuck of [false, true]) {
      const b = pit(['warrior'], ['sock', 'sock', 'skein']);
      foe(b).hp = 0;
      const f = foe(b, 1);
      if (stuck) f.status.stun = 3;
      const says = readNature(b, f)!.includes('이번 턴이 끝나면 떠난다');
      turn(b);
      expect(says, stuck ? '굳은 턴' : '여느 턴').toBe(f.gone ?? false);
    }
  });

  it('뜨개실이 엮은 두 사람은 설명한 만큼 나눠 다친다', () => {
    const b = hardy(pit(PARTY, ['skein', 'pony']));
    const [a, c] = living(b, 'ally').filter((u) => has(u, 'snagged')) as [Unit, Unit];
    expect(snaggedTo(b, a)?.uid).toBe(c.uid);
    const f = foe(b, 1);
    Object.assign(f, { atk: 2_000, stance: 'normal', plan: { kind: 'attack', target: a.uid } });
    foe(b).plan = { kind: 'idle' };
    const lost = (u: Unit, ev: BattleEvent[]): number => all(ev, 'damage').filter((e) => e.uid === u.uid).reduce((n, e) => n + e.amount, 0);
    const ev = turn(b);
    expect(lost(a, ev)).toBeGreaterThan(0);
    expect(lost(c, ev) / lost(a, ev)).toBeCloseTo(TRAITS.snarl.by, 1);
  });

  it('껍질은 말한 겹수만큼 치면 다 벗겨진다', () => {
    const b = pit(['mage'], ['onion', 'skein']);
    const f = foe(b);
    const left = Number(/(\d+)겹/.exec(readNature(b, f)!)![1]);
    for (let i = 1; i <= left; i++) {
      expect(f.mem.shell, `${i}번째`).toBe(left - i + 1);
      still(b, { mage: cast(hero(b, 'mage'), 'fire', f) });
      Object.assign(hero(b, 'mage'), { mp: hero(b, 'mage').maxMp, cooldown: {} });
    }
    expect(f.mem.shell).toBeFalsy();
    expect(readNature(b, f)).toBeNull();
  });
});
