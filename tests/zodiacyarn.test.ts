import { describe, expect, it } from 'vitest';
import { look } from '../src/core/ai/view';
import { assailants, blockedBy, forecast, has, living, marchOf, poised, ready, resolveRound, skillTargets, threaded } from '../src/core/battle';
import { makeRng, next, pick, type Rng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, Command, Deed, KingId, Order, StanceId, Unit } from '../src/core/types';
import { ARTS } from '../src/data/classes';
import { comboOf, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { outcome } from '../src/ui/advice';
import { all, at, blow, cast, court, damage, does, foe, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, pit, REST, rule, said, still, sum, tough, turn, will } from './kit';

// 실 뜨는 양, 도사의 기운, 우리가 나선 차례의 기록

describe('나선 차례의 기록', () => {
  const crew = (b = court('yarnsheep', PARTY)): Battle => {
    PARTY.forEach((c, i) => (hero(b, c).spd = 400 - 100 * i));
    foe(b).spd = 50;
    return hardy(b);
  };
  const names = (b: Battle): string[] => b.went.map((d) => d.uid);
  const deeds = (b: Battle): string[] => b.went.map(({ uid, cmd }) => `${uid} ${cmd.kind === 'skill' ? cmd.skill : cmd.kind}`);
  const duo = (from: ClassId, mate: ClassId, to: Unit): Order => does({ kind: 'combo', combo: comboOf(from, mate).id, mate, target: to.uid });

  it('칠 적이 없어 거둔 것은 적지 않는다', () => {
    // 전사가 새끼용을 먼저 쓰러뜨리면, 도적은 잠든 판다를 건드리지 않고 거둔다
    const b = crew(pit(PARTY, ['dragonlet', 'panda']));
    frail(foe(b));
    still(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    expect([foe(b).hp, names(b).includes('warrior'), names(b).includes('rogue')]).toEqual([0, true, false]);
  });

  it('명령을 적은 차례가 아니라 나선 차례대로 한 일을 적는다', () => {
    const b = crew();
    const u = foe(b);
    still(b, { warrior: hit(u, 'guard'), rogue: does({ kind: 'item', item: 'meat', target: 'rogue' }), mage: cast(hero(b, 'mage'), 'fire', u), taoist: hit(u, 'first') });
    expect(deeds(b)).toEqual(['taoist attack', 'rogue item', 'mage fire', 'warrior attack']);
  });

  it('먼저 걸리는 기술은 느린 사람이 수비 자세로 써도 맨 앞에 적힌다', () => {
    const b = crew();
    const u = foe(b);
    still(b, { warrior: hit(u, 'first'), rogue: REST, mage: REST, taoist: cast(hero(b, 'taoist'), 'vajra', undefined, 1, 'guard') });
    expect(deeds(b)).toEqual(['taoist vajra', 'warrior attack', 'rogue rest', 'mage rest']);
    still(b, { warrior: cast(hero(b, 'warrior'), 'roar', undefined, 1, 'guard'), rogue: cast(hero(b, 'rogue'), 'hide', u, 1, 'guard'), taoist: hit(u, 'first') });
    expect(deeds(b)).toEqual(['warrior roar', 'rogue hide', 'taoist attack', 'mage rest']);
  });

  it('합격기는 고른 사람과 짝이 잇달아 들고, 짝이 따로 골라 둔 일은 들지 않는다', () => {
    const b = crew();
    const u = foe(b);
    b.momentum = 100;
    still(b, { warrior: hit(u, 'first'), rogue: hit(u, 'first'), mage: hit(u, 'first'), taoist: duo('taoist', 'warrior', u) });
    expect(deeds(b)).toEqual(['taoist combo', 'warrior combo', 'rogue attack', 'mage attack']);
  });

  it('짝이 굳어 합격기를 못 쓰면 고른 사람이 혼자 친 것으로 적는다', () => {
    const b = crew();
    const u = foe(b);
    b.momentum = 100;
    hero(b, 'rogue').status.stun = 2;
    still(b, { warrior: duo('warrior', 'rogue', u) });
    expect(deeds(b)).toEqual(['warrior attack', 'mage rest', 'taoist rest']);
  });

  it('반격 자세로 기다린 사람은 되받아쳤어도 없고, 그 자세로 다른 일을 한 사람은 있다', () => {
    const b = crew();
    const u = foe(b);
    hero(b, 'warrior').status.taunt = 2;
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    const ev = turn(b, { warrior: hit(u, 'counter'), rogue: does({ kind: 'rest' }, 'counter'), mage: hit(u), taoist: cast(hero(b, 'taoist'), 'curse', u, 1, 'counter') });
    expect(all(ev, 'melee').filter((e) => e.uid === 'warrior')).toHaveLength(1);
    expect(deeds(b)).toEqual(['mage attack', 'rogue rest', 'taoist curse']);
  });

  it('겁먹어 자세를 잡지 못하면 반격을 골랐어도 나서서 친 것이다', () => {
    const b = crew();
    hero(b, 'warrior').status.fear = 2;
    still(b, { warrior: hit(foe(b), 'counter') });
    expect(deeds(b)).toEqual(['warrior attack', 'rogue rest', 'mage rest', 'taoist rest']);
  });

  it('굳거나 홀린 사람은 없다', () => {
    const b = crew();
    hero(b, 'warrior').status.stun = 2;
    hero(b, 'mage').status.charm = 2;
    still(b, { warrior: hit(foe(b)), mage: hit(foe(b)) });
    expect(names(b)).toEqual(['rogue', 'taoist']);
  });

  it('나서기 전에 쓰러진 사람은 일으켜도 없고, 나선 뒤에 쓰러진 사람은 있다', () => {
    for (const [spd, want] of [[350, ['warrior', 'mage', 'taoist']], [250, ['warrior', 'rogue', 'mage', 'taoist']]] as const) {
      const b = crew();
      const [u, r, t] = [foe(b), frail(hero(b, 'rogue')), hero(b, 'taoist')];
      Object.assign(will(u, 'hornbump', 'rogue'), { spd, atk: 1000 });
      t.mp = t.maxMp = 999;
      const ev = turn(b, { rogue: hit(u), taoist: cast(t, 'revive', r) });
      expect([all(ev, 'down').map((e) => e.uid), all(ev, 'revive').map((e) => e.uid)]).toEqual([['rogue'], ['rogue']]);
      expect(names(b)).toEqual(want);
    }
  });

  it('하려던 기술을 못 쓰게 되면 대신 한 기본 공격을 적는다', () => {
    const b = crew();
    hero(b, 'mage').mp = 0;
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect(deeds(b)).toEqual(['warrior rest', 'rogue rest', 'mage attack', 'taoist rest']);
  });

  it('턴마다 새로 적는다', () => {
    const b = crew();
    const wait = hit(foe(b), 'counter');
    still(b);
    expect(names(b)).toEqual(PARTY);
    still(b, { warrior: wait, rogue: wait, mage: wait });
    expect(names(b)).toEqual(['taoist']);
    still(b, { warrior: wait, rogue: wait, mage: wait, taoist: wait });
    expect(names(b)).toEqual([]);
  });

  it('직접 치러 나선 사람은 빗나가도 세고, 치는 합격기는 둘이고, 별똥별과 막는 합격기와 고치는 일은 세지 않는다', () => {
    const b = crew();
    const [u, m] = [foe(b), hero(b, 'mage')];
    u.evade = 100;
    const ev = still(b, { warrior: hit(u), rogue: hit(u, 'counter'), taoist: cast(hero(b, 'taoist'), 'healall') });
    expect([all(ev, 'miss').length, assailants(b.went)]).toEqual([1, ['warrior']]);
    u.evade = 0;
    still(b, { mage: cast(m, 'meteor') });
    expect(assailants(b.went)).toEqual([]);
    const falls = still(b);
    expect([damage(falls, u).length, assailants(b.went)]).toEqual([1, []]);
    b.momentum = 100;
    still(b, { warrior: duo('warrior', 'mage', u) });
    expect(assailants(b.went)).toEqual(['warrior', 'mage']);
    b.momentum = 100;
    still(b, { warrior: duo('warrior', 'taoist', u) });
    expect([names(b).slice(0, 2), assailants(b.went)]).toEqual([['warrior', 'taoist'], []]);
  });

  describe('차례의 미리보기', () => {
    const key = (list: readonly Deed[]): string[] => list.map(({ uid, cmd }) => `${uid} ${cmd.kind === 'skill' ? cmd.skill : cmd.kind}`);
    /** 할 수 있는 일 가운데 아무것이나. 명줄잇기는 굳은 사람까지 풀어 주어, 미리 알 수 없는 사람이 나선다 */
    const any = (b: Battle, r: Rng): Record<string, Order> => {
      let paired = false;
      return Object.fromEntries(living(b, 'ally').map((u): [string, Order] => {
        const mates = living(b, 'ally').filter((x) => ready(b, u, x) && comboOf(u.cls!, x.cls!).id !== 'lifeline');
        const target = pick(r, living(b, 'enemy')).uid;
        const skills = u.slots.filter((id) => blockedBy(b, u, id) === null).map((skill): Command => ({ kind: 'skill', skill, target: pick(r, skillTargets(b, u, skill)).uid }));
        let cmd = pick<Command>(r, [{ kind: 'rest' }, { kind: 'attack', target }, { kind: 'attack', target }, { kind: 'item', item: 'meat', target: u.uid }, ...skills]);
        if (!paired && mates.length > 0 && next(r) < 0.4) {
          const mate = pick(r, mates);
          cmd = { kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid, target };
          paired = true;
        }
        return [u.uid, { stance: poised(u) ? pick(r, STANCE_IDS) : 'normal', cmd }];
      }));
    };
    /** 아무렇게나 여러 턴 싸우며 미리 본 것과 실제를 견준다. 합격기와, 기다리느라 빠진 사람이 나온 턴도 센다 */
    const compare = (b: Battle, r: Rng, turns = 12): { duos: number; short: number } => {
      const seen = { duos: 0, short: 0 };
      for (let i = 0; i < turns && !b.over; i++) {
        if (i % 3 === 0) b.momentum = 100;
        for (const x of living(b, 'ally')) x.mp = x.maxMp;
        freeze(b);
        const orders = any(b, r);
        const want = key(marchOf(b, orders));
        resolveRound(b, orders);
        expect(key(b.went), JSON.stringify(orders)).toEqual(want);
        seen.duos += Number(want.some((x) => x.endsWith('combo')));
        seen.short += Number(want.length < living(b, 'ally').length);
      }
      return seen;
    };

    it('양의 싸움에서는 빠르기가 비슷해도 실제로 나선 차례와 언제나 같다', () => {
      const r = makeRng(3);
      for (const spd of [[30, 31, 32, 33], [33, 30, 30, 31], [47, 33, 37, 32]]) {
        const b = hardy(court('yarnsheep', PARTY));
        PARTY.forEach((c, i) => (hero(b, c).spd = spd[i]!));
        const { duos, short } = compare(b, r, 30);
        expect([duos > 0, short > 0]).toEqual([true, true]);
      }
    });

    it('다른 싸움에서도 빠르기가 운보다 크게 벌어져 있으면 실제와 같다', () => {
      const r = makeRng(5);
      const kings: KingId[] = ['kitedragon', 'riddlesnake', 'yuthorse'];
      const fights = [...kings.map((k) => (): Battle => court(k, PARTY)), (): Battle => pit(PARTY, ['stakemask', 'reelspool', 'skein']), (): Battle => pit(PARTY, ['shieldkite', 'onion'])];
      for (const open of fights) {
        for (const spd of [[10, 20, 40, 80], [80, 10, 20, 40]]) {
          const b = hardy(tough(open()));
          PARTY.forEach((c, i) => (hero(b, c).spd = spd[i]!));
          compare(b, r);
        }
      }
    });

    it('겁먹은 사람이 고른 자세는 실제와 같이 차례를 바꾸지 못한다', () => {
      const b = crew();
      hero(b, 'taoist').status.fear = 2;
      const u = foe(b);
      const orders = { warrior: hit(u), rogue: hit(u), mage: hit(u), taoist: hit(u, 'first') };
      const want = key(marchOf(b, orders));
      still(b, orders);
      expect(want).toEqual(key(b.went));
    });
  });
});

describe('실 뜨는 양', () => {
  const d = rule('yarnsheep', 'yarn');
  const open = (heroes: ClassId[] = PARTY): Battle => hardy(court('yarnsheep', heroes));
  const seat = (b: Battle, c: ClassId): number => b.units.indexOf(hero(b, c)) + 1;
  /** 이 차례로 짚게 한다 */
  const ask = (b: Battle, first: ClassId, second: ClassId): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { first: seat(b, first), second: seat(b, second), asked: b.round });
    return u;
  };
  /** 적힌 차례대로 빠르게 한다. 앞에 적을수록 빠르다 */
  const pace = (b: Battle, ...order: (ClassId | 'foe')[]): Battle => {
    order.forEach((c, i) => ((c === 'foe' ? foe(b) : hero(b, c)).spd = 100 * (order.length - i)));
    return b;
  };
  const pairOf = (b: Battle): string[] | undefined => threaded(b, foe(b))?.map((x) => x.uid);
  const coats = (b: Battle): number => foe(b).mem.gauge!;
  const wool = (n: number): number => (1 - d.wool) ** n;
  /** 털과 무너짐을 뺀 피해 */
  const bare = (b: Battle, who: Unit): number => blow(b, who, { ...foe(b), mem: {}, status: {}, stance: 'normal' }, 'normal');
  const rate = (b: Battle, who: Unit): number => blow(b, who, { ...foe(b), stance: 'normal' }, 'normal') / bare(b, who);
  /** 전사 다음 도적을 짚고, 그대로 잇는다 */
  const link = (b: Battle): BattleEvent[] => {
    pace(b, 'warrior', 'rogue', 'mage', 'taoist', 'foe');
    ask(b, 'warrior', 'rogue');
    return still(b);
  };
  const MISSED = '차례가 어긋나';

  describe('잇기', () => {
    it('짚은 차례로 잇달아 나서면 한 겹이 풀리고, 무엇을 했는지는 보지 않는다', () => {
      for (const act of [REST, does({ kind: 'item', item: 'meat', target: 'warrior' }), hit(foe(open()))]) {
        const b = pace(open(), 'mage', 'warrior', 'rogue', 'taoist', 'foe');
        ask(b, 'warrior', 'rogue');
        const ev = still(b, { warrior: act });
        expect([coats(b), all(ev, 'gauge').map((e) => e.now), marks(ev, 'broken')], act.cmd.kind).toEqual([d.coats - 1, [d.coats - 1], []]);
      }
    });

    it('거꾸로 서거나 사이에 우리 편이 끼면 털이 그대로 남고, 다른 벌은 없다', () => {
      for (const order of [['rogue', 'warrior', 'mage', 'taoist'], ['warrior', 'mage', 'rogue', 'taoist'], ['rogue', 'mage', 'taoist', 'warrior']] satisfies ClassId[][]) {
        const b = pace(open(), ...order, 'foe');
        const u = ask(b, 'warrior', 'rogue');
        const ev = still(b);
        expect([coats(b), u.mem.padded, u.form, said(ev).includes(MISSED)], order.join()).toEqual([d.coats, wool(d.coats), 0, true]);
        expect(living(b, 'ally').filter((x) => x.hp < x.maxHp || Object.keys(x.status).length > 0)).toEqual([]);
      }
    });

    it('사이에 낀 것이 양이거나, 기다리거나 굳거나 홀린 사람이면 잇달아 선 것이다', () => {
      const between: Record<string, (b: Battle) => Order> = {
        양: () => REST,
        기다림: (b) => hit(foe(b), 'counter'),
        굳음: (b) => ((hero(b, 'mage').status.stun = 2), REST),
        홀림: (b) => ((hero(b, 'mage').status.charm = 2), REST),
      };
      for (const [name, act] of Object.entries(between)) {
        const b = pace(open(), 'warrior', 'mage', 'foe', 'rogue', 'taoist');
        if (name === '양') pace(b, 'warrior', 'foe', 'rogue', 'mage', 'taoist');
        ask(b, 'warrior', 'rogue');
        const u = foe(b);
        Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'taoist' } });
        const ev = turn(b, { mage: act(b) });
        const [a, x, c] = ['warrior', u.uid, 'rogue'].map((uid) => at(ev, { t: 'act', uid }));
        expect([a! < x! && x! < c!, coats(b)], name).toEqual([true, d.coats - 1]);
      }
    });

    it('짚은 사람이 반격 자세로 기다리면 이어지지 않는다', () => {
      for (const who of ['warrior', 'rogue'] satisfies ClassId[]) {
        const b = pace(open(), 'warrior', 'rogue', 'mage', 'taoist', 'foe');
        ask(b, 'warrior', 'rogue');
        still(b, { [who]: hit(foe(b), 'counter') });
        expect(coats(b), who).toBe(d.coats);
      }
    });

    it('합격기는 고른 사람 다음에 짝이 나선 것이다', () => {
      for (const [from, mate, left] of [['taoist', 'warrior', d.coats - 1], ['warrior', 'taoist', d.coats]] as const) {
        const b = pace(open(), 'warrior', 'rogue', 'mage', 'taoist', 'foe');
        const u = ask(b, 'taoist', 'warrior');
        b.momentum = 100;
        still(b, { [from]: does({ kind: 'combo', combo: 'bulwark', mate, target: u.uid }) });
        expect(coats(b), from).toBe(left);
      }
    });

    it('합격기의 짝과 그다음에 나선 사람도 잇달아 선 것이다', () => {
      const b = pace(open(), 'warrior', 'rogue', 'mage', 'taoist', 'foe');
      const u = ask(b, 'taoist', 'warrior');
      b.momentum = 100;
      still(b, { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist', target: u.uid }) });
      expect(coats(b)).toBe(d.coats - 1);
    });

    it('자세를 고를 때 알리는 말이 실제와 같다', () => {
      const r = makeRng(11);
      const seen = new Set<string | null>();
      const b = open();
      for (let i = 0; i < 40; i++) {
        const u = foe(b);
        if (!threaded(b, u)) {
          turn(b);
          continue;
        }
        const orders = Object.fromEntries(PARTY.map((c) => [c, hit(u, pick(r, STANCE_IDS))]));
        const { taoist, ...given } = orders;
        const text = outcome(b, hero(b, 'taoist'), given, taoist!);
        const before = coats(b);
        turn(b, orders);
        if (text !== null) expect(text.includes('이어진다'), `${i}`).toBe(coats(b) < before);
        seen.add(text);
      }
      expect(seen.size).toBe(3);
    });
  });

  describe('짚는 두 사람', () => {
    const CASES: Record<string, { heroes?: ClassId[]; spd?: number[]; ready?(b: Battle): void }> = {
      '여느 일행': {},
      // 선공과 수비로는 못 뒤집고, 기다리는 반격까지 치면 뒤집히는 것으로 보이는 폭이다
      '빠르기가 크게 벌어진 일행': { spd: [7510, 5010, 2510, 10] },
      '둘만 크게 벌어진 일행': { spd: [9000, 40, 30, 20] },
      '얼음에 걸린 사람': { ready: (b) => (hero(b, 'mage').status.frost = 5) },
      '굳은 사람': { ready: (b) => (hero(b, 'mage').status.stun = 5) },
      '홀린 사람': { ready: (b) => (hero(b, 'rogue').status.charm = 5) },
      '겁먹은 두 사람': { ready: (b) => PARTY.slice(0, 2).forEach((c) => (hero(b, c).status.fear = 5)) },
      '둘만 남음': { heroes: ['mage', 'taoist'] },
      '하나만 겁먹은 둘': { heroes: ['mage', 'taoist'], ready: (b) => (hero(b, 'mage').status.fear = 5) },
    };

    it('저마다 자세만 바꿔 정말 이을 수 있다', () => {
      for (const [name, { heroes = PARTY, spd, ready: set }] of Object.entries(CASES)) {
        const b = open(heroes);
        heroes.forEach((c, i) => (hero(b, c).spd = spd?.[i] ?? hero(b, c).spd));
        const seen = new Set<string>();
        for (let i = 0; i < 16; i++) {
          set?.(b);
          // 우연히 이어져 다 풀리지 않게 한다
          foe(b).mem.gauge = d.coats;
          turn(b);
          const pair = pairOf(b)!;
          seen.add(pair.join());
          // 차례가 다른 자세 셋이면 된다. 반격은 기다리는 것이라 뺀다
          const free = heroes.map((c): StanceId[] => (poised(hero(b, c)) ? ['first', 'normal', 'guard'] : ['normal']));
          const poses = free.reduce<StanceId[][]>((list, some) => list.flatMap((x) => some.map((s) => [...x, s])), [[]]);
          const orders = poses.map((p) => Object.fromEntries(heroes.map((c, k) => [c, does({ kind: 'rest' }, p[k])]))).find((o) => marchOf(b, o).some((x, k, line) => x.uid === pair[0] && line[k + 1]?.uid === pair[1]));
          expect(orders, `${name}: ${pair}`).toBeDefined();
          const c = structuredClone(b);
          const before = coats(c);
          turn(c, orders);
          expect(coats(c), `${name}: ${pair}`).toBe(before - 1);
        }
        expect(seen.size, name).toBeGreaterThan(1);
      }
    });

    it('굳거나 홀린 사람은 짚지 않는다', () => {
      for (const s of ['stun', 'charm'] as const) {
        const b = open();
        for (let i = 0; i < 20; i++) {
          hero(b, 'mage').status[s] = 5;
          foe(b).mem.gauge = d.coats;
          turn(b);
          expect(pairOf(b), s).not.toContain('mage');
        }
      }
    });

    it('다른 짝이 있으면 앞 턴과 같은 짝은 짚지 않고, 하나뿐이면 다시 짚는다', () => {
      for (const seed of [1, 2, 3]) {
        const b = open();
        b.rng = makeRng(seed);
        for (let i = 0, last = pairOf(b); i < 30; i++) {
          turn(b);
          if (!pairOf(b)) continue;
          expect(pairOf(b), `씨앗 ${seed}`).not.toEqual(last);
          last = pairOf(b);
        }
      }
      const b = open(['warrior', 'rogue']);
      hero(b, 'warrior').spd = 9000;
      turn(b);
      const seen = [0, 1, 2].map(() => (still(b, { rogue: hit(foe(b), 'counter') }), pairOf(b)));
      expect(seen).toEqual(Array(3).fill(['warrior', 'rogue']));
    });

    it('움직일 사람이 둘이 안 되면 짚지 않고, 털도 그대로다', () => {
      const alone: ((b: Battle) => void)[] = [
        (b) => Object.assign(hero(b, 'rogue'), { hp: 0 }),
        (b) => (hero(b, 'rogue').status.stun = 9),
        (b) => (hero(b, 'rogue').status.charm = 9),
      ];
      for (const set of alone) {
        const b = open(['warrior', 'rogue']);
        set(b);
        turn(b);
        expect([threaded(b, foe(b)), foe(b).tell]).toEqual([null, null]);
        const ev = still(b, { warrior: hit(foe(b)) });
        expect([coats(b), said(ev).includes(MISSED)]).toEqual([d.coats, false]);
      }
    });

    it('머리 위에 두 사람의 이름을 차례대로 띄운다', () => {
      const b = open();
      for (let i = 0; i < 5; i++) {
        const [a, c] = threaded(b, foe(b))!;
        const text = foe(b).tell!.text;
        expect([text.startsWith(a.name), text.endsWith(c.name)]).toEqual([true, true]);
        turn(b, { warrior: hit(foe(b), 'counter'), rogue: hit(foe(b), 'counter'), mage: hit(foe(b), 'counter'), taoist: hit(foe(b), 'counter') });
      }
    });

    it('양이 굳은 턴에는 짚어 둔 것이 없고 털도 풀리지 않는다', () => {
      const b = pace(open(), 'warrior', 'rogue', 'mage', 'taoist', 'foe');
      const u = ask(b, 'rogue', 'warrior');
      u.status.stun = 4;
      turn(b);
      // 지난 턴에 짚은 두 사람이 이제 와서 잇달아 서도 소용없다
      expect(threaded(b, u)).toBeNull();
      const ev = turn(b, { rogue: does({ kind: 'rest' }, 'first') });
      expect([b.went.slice(0, 2).map((x) => x.uid), all(ev, 'gauge'), said(ev).includes(MISSED), coats(b)]).toEqual([['rogue', 'warrior'], [], false, d.coats]);
    });
  });

  describe('차례의 운', () => {
    /** 빠르기가 한 끗씩 다른 네 사람과 적이 모두 보통 자세로 움직인 차례들 */
    const lines = (king: KingId, seed: number): string[] => {
      const b = hardy(court(king, PARTY, { alone: true }));
      b.rng = makeRng(seed);
      PARTY.forEach((c, i) => (hero(b, c).spd = 30 + i));
      foe(b).spd = 31.5;
      return Array.from({ length: 8 }, () => {
        Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
        const ev = turn(b, Object.fromEntries(PARTY.map((c) => [c, does({ kind: 'item', item: 'meat', target: c })])));
        return all(ev, 'act').map((e) => e.uid).join(' ');
      });
    };

    it('양의 싸움에서는 우리도 양도 빠르기대로만 움직인다', () => {
      for (const seed of [1, 2, 3]) expect(new Set(lines('yarnsheep', seed)), `씨앗 ${seed}`).toEqual(new Set(['taoist mage e1 rogue warrior']));
    });

    it('다른 신의 싸움에서는 비슷한 빠르기가 운에 뒤집힌다', () => {
      for (const king of ['kitedragon', 'yuthorse'] satisfies KingId[]) expect(new Set(lines(king, 1)).size, king).toBeGreaterThan(1);
    });
  });

  describe('털', () => {
    it('처음부터 겹마다 피해를 줄이고, 한 겹 풀릴 때마다 그만큼 더 들어간다', () => {
      const b = open();
      const w = hero(b, 'warrior');
      for (let n = d.coats; n > 0; n--) {
        expect([coats(b), rate(b, w)]).toEqual([n, expect.closeTo(wool(n), 6)]);
        const want = bare(b, w) * wool(n);
        // 쓰는 말이 아니라 실제로 맞은 피해도 본다
        ask(b, 'rogue', 'warrior');
        pace(b, 'warrior', 'mage', 'rogue', 'taoist', 'foe');
        freeze(b);
        const shown = forecast(b, w, hit(foe(b)))!;
        const [dealt] = damage(turn(b, { warrior: hit(foe(b)) }), foe(b));
        expect([near(dealt! * (1000 / w.atk), want, 0.09), near(dealt!, shown, 0.09)], `${n}겹`).toEqual([true, true]);
        link(b);
      }
    });

    it('약점인 불, 모두를 때리는 기술, 별똥별, 합격기에도 털이 똑같이 듣는다', () => {
      const ways: Record<string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>> = {
        화염부: (b, u) => ({ mage: cast(hero(b, 'mage'), 'fire', u) }),
        벼락: (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }),
        별똥별: (b) => ({ mage: cast(hero(b, 'mage'), 'meteor') }),
        십자베기: (_, u) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) }),
      };
      const dealt = (way: string, worn: boolean): number => {
        const b = open();
        b.rng = makeRng(1);
        const u = foe(b);
        b.momentum = 100;
        if (!worn) delete u.mem.padded;
        const orders = ways[way]!(b, u);
        // 짚은 것이 우연히 이어져 털이 풀리지 않게 한다
        u.mem.asked = -1;
        const first = still(b, orders);
        u.mem.asked = -1;
        return sum(damage(way === '별똥별' ? still(b) : first, u, 'skill'));
      };
      for (const way of Object.keys(ways)) expect(near(dealt(way, true) / dealt(way, false), wool(d.coats), 0.01), way).toBe(true);
    });

    it('별똥별은 턴 끝의 판정보다 먼저 떨어져, 그 턴에 풀리기 전의 털을 맞는다', () => {
      const b = open();
      const [u, m] = [foe(b), hero(b, 'mage')];
      ask(b, 'taoist', 'warrior');
      pace(b, 'warrior', 'rogue', 'mage', 'taoist', 'foe');
      still(b, { mage: cast(m, 'meteor') });
      const ev = link(b);
      expect(coats(b)).toBe(d.coats - 1);
      expect(at(ev, { t: 'damage', uid: u.uid })).toBeLessThan(at(ev, { t: 'gauge' }));
      expect(at(ev, { t: 'damage', uid: u.uid })).toBeGreaterThan(-1);
    });

    it('별똥별의 예상 피해에도 남은 털이 든다', () => {
      for (let n = d.coats; n > 0; n--) {
        const b = open();
        const [u, m] = [foe(b), hero(b, 'mage')];
        while (coats(b) > n) link(b);
        const order = cast(m, 'meteor', u);
        const want = forecast(b, m, order)!;
        u.mem.asked = -1;
        still(b, { mage: order });
        u.mem.asked = -1;
        const got = sum(damage(still(b), u, 'skill'));
        expect(near(got, want, 0.09), `${n}겹: 예상 ${want}, 실제 ${got}`).toBe(true);
      }
    });

    it('다 풀리면 무너져 적힌 턴 동안 아무것도 못 하고 더 다친다', () => {
      const b = open();
      const [u, w] = [foe(b), hero(b, 'warrior')];
      const shown: number[][] = [];
      for (let i = 0; i < d.coats; i++) shown.push(forms(link(b), u));
      expect(shown).toEqual([[1], ...Array(d.coats - 2).fill([]), [2]]);
      for (let i = 0; i < d.falls; i++) {
        expect([u.form, coats(b), has(u, 'broken'), threaded(b, u), u.plan?.kind, u.tell?.text], `${i + 1}턴`).toEqual([2, 0, true, null, 'idle', d.down]);
        expect(rate(b, w)).toBeCloseTo(STATUSES.broken.takes, 6);
        const ev = turn(b, { warrior: hit(u) });
        expect([all(ev, 'act').some((e) => e.uid === u.uid), near(damage(ev, u)[0]!, (bare(b, w) * w.atk * STATUSES.broken.takes) / 1000, 0.09)]).toEqual([false, true]);
      }
      expect([u.form, coats(b), has(u, 'broken'), rate(b, w)]).toEqual([0, d.coats, false, expect.closeTo(wool(d.coats), 6)]);
      expect(threaded(b, u)).not.toBeNull();
    });

    it('일어난 뒤에도 처음과 똑같이 한 겹씩 풀린다', () => {
      const b = open();
      const round = (): number[] => Array.from({ length: d.coats }, () => (link(b), coats(b)));
      const first = round();
      for (let i = 0; i < d.falls; i++) turn(b);
      expect(round()).toEqual(first);
    });

    it('천벌로 무너져 있어도 털은 남아 있고, 잇달아 서면 풀린다', () => {
      const b = open();
      const [u, w] = [foe(b), hero(b, 'warrior')];
      pace(b, 'warrior', 'rogue', 'mage', 'taoist', 'foe');
      ask(b, 'rogue', 'warrior');
      still(b, { taoist: cast(hero(b, 'taoist'), 'judge', u) });
      expect([has(u, 'broken'), coats(b), rate(b, w)]).toEqual([true, d.coats, expect.closeTo(wool(d.coats) * STATUSES.broken.takes, 6)]);
      link(b);
      expect(coats(b)).toBe(d.coats - 1);
    });

    it('천벌로 무너뜨린 턴에 마지막 겹이 풀려도 적힌 턴을 다 채운다', () => {
      const b = open();
      const u = foe(b);
      for (let i = 1; i < d.coats; i++) link(b);
      ask(b, 'warrior', 'rogue');
      still(b, { taoist: cast(hero(b, 'taoist'), 'judge', u) });
      const falls: boolean[] = [];
      for (let i = 0; i <= d.falls; i++) {
        falls.push(has(u, 'broken') && u.form === 2);
        turn(b);
      }
      expect(falls).toEqual([...Array(d.falls).fill(true), false]);
    });
  });

  describe('쓰러짐', () => {
    /** 양이 두 사람 사이에서 이 사람을 쓰러뜨린다 */
    const strikes = (b: Battle, who: ClassId): Unit => {
      frail(hero(b, who));
      return will(Object.assign(foe(b), { atk: 1000 }), 'hornbump', who);
    };

    it('짚은 사람이 나서기 전에 쓰러지면 판정하지 않는다', () => {
      const b = pace(open(), 'warrior', 'foe', 'rogue', 'mage', 'taoist');
      ask(b, 'warrior', 'rogue');
      strikes(b, 'rogue');
      const ev = turn(b);
      expect([all(ev, 'down').map((e) => e.uid), coats(b), said(ev).includes(MISSED)]).toEqual([['rogue'], d.coats, false]);
      expect(pairOf(b)).not.toContain('rogue');
    });

    it('잇달아 나선 뒤에 하나가 쓰러져도 판정하지 않는다', () => {
      const b = pace(open(), 'warrior', 'rogue', 'foe', 'mage', 'taoist');
      ask(b, 'warrior', 'rogue');
      strikes(b, 'warrior');
      const ev = turn(b);
      expect([all(ev, 'down').map((e) => e.uid), coats(b)]).toEqual([['warrior'], d.coats]);
    });

    it('짚지 않은 사람이 쓰러지면 그대로 판정한다', () => {
      const b = pace(open(), 'mage', 'foe', 'warrior', 'taoist', 'rogue');
      ask(b, 'mage', 'taoist');
      strikes(b, 'warrior');
      const ev = turn(b);
      expect([all(ev, 'down').map((e) => e.uid), coats(b)]).toEqual([['warrior'], d.coats - 1]);
    });

    it('짚은 사람이 쓰러졌다가 그 턴에 일어나도 판정하지 않는다', () => {
      const raised = (order: (ClassId | 'foe')[], pair: [ClassId, ClassId]): { left: number; missed: boolean } => {
        const b = pace(open(), ...order);
        ask(b, ...pair);
        strikes(b, 'warrior');
        const t = hero(b, 'taoist');
        t.mp = t.maxMp = 999;
        const ev = turn(b, { taoist: cast(t, 'revive', hero(b, 'warrior')) });
        expect(all(ev, 'revive').map((e) => e.uid)).toEqual(['warrior']);
        return { left: coats(b), missed: said(ev).includes(MISSED) };
      };
      // 앞은 나선 뒤에, 뒤는 나서기 전에 쓰러졌다
      expect([raised(['warrior', 'foe', 'taoist', 'rogue', 'mage'], ['warrior', 'taoist']), raised(['foe', 'warrior', 'rogue', 'taoist', 'mage'], ['warrior', 'rogue'])]).toEqual(Array(2).fill({ left: d.coats, missed: false }));
    });

    it('우리가 모두 쓰러진 턴에는 아무 일도 없다', () => {
      const b = pace(open(['warrior', 'rogue']), 'warrior', 'rogue', 'foe');
      const u = ask(b, 'warrior', 'rogue');
      for (const x of living(b, 'ally')) frail(x);
      will(Object.assign(u, { atk: 1000 }), 'warmblanket');
      const ev = turn(b);
      expect([b.over, b.went.map((x) => x.uid), all(ev, 'gauge'), said(ev).includes(MISSED)]).toEqual(['lose', ['warrior', 'rogue'], [], false]);
    });

    it('이어진 턴에 양이 쓰러지면 털 이야기 없이 끝난다', () => {
      const b = pace(open(), 'warrior', 'rogue', 'mage', 'taoist', 'foe');
      const u = frail(ask(b, 'warrior', 'rogue'));
      const ev = still(b, { taoist: hit(u) });
      expect([b.over, all(ev, 'gauge')]).toEqual(['win', []]);
    });
  });
});

describe('포근한 털', () => {
  const { by } = ARTS.fleece;
  const OTHERS: ClassId[] = ['warrior', 'rogue', 'mage'];
  const open = (b = pit(PARTY, ['sock']), art = true): Battle => {
    hardy(b);
    hero(b, 'taoist').arts = art ? ['fleece'] : [];
    return b;
  };
  /** 도사가 이렇게 있을 때 저마다 맞는 피해의 몫. 도사의 자세만 바꾼 것과 견준다 */
  const share = (who: ClassId, set: (t: Unit) => void, art = true): number => {
    const b = open(undefined, art);
    const [t, x] = [hero(b, 'taoist'), hero(b, who)];
    const plainly = blow(b, foe(b), x);
    set(t);
    return blow(b, foe(b), x) / plainly;
  };
  const guard = (t: Unit): void => void (t.stance = 'guard');
  /** 도사의 기운만 있고 없는 두 싸움에서, 이 턴에 저마다 다친 만큼 */
  const wounds = (act: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>, mobs = (): Battle => pit(PARTY, ['sock'])): Record<ClassId, number>[] =>
    [true, false].map((art) => {
      const b = open(mobs(), art);
      // 두 싸움의 운을 똑같이 맞춘다
      b.rng = makeRng(1);
      const u = foe(b);
      u.atk = 3000;
      const orders = act(b, u);
      const ev = turn(b, { warrior: hit(u, 'counter'), rogue: hit(u, 'counter'), mage: hit(u, 'counter'), taoist: does({ kind: 'rest' }, 'guard'), ...orders });
      return Object.fromEntries(PARTY.map((c) => [c, sum(damage(ev, hero(b, c)))])) as Record<ClassId, number>;
    });

  it('도사가 수비 자세면 곁의 세 사람이 덜 다치고, 저 자신은 수비의 몫만 덜 다친다', () => {
    for (const c of OTHERS) expect(share(c, guard), c).toBeCloseTo(1 - by, 6);
    expect(share('taoist', guard)).toBeCloseTo(share('taoist', guard, false), 6);
  });

  it('다른 자세이거나 기운이 없으면 듣지 않는다', () => {
    for (const s of STANCE_IDS.filter((x) => x !== 'guard')) expect(share('warrior', (t) => (t.stance = s)), s).toBe(1);
    expect(share('warrior', guard, false)).toBe(1);
  });

  it('숨거나 굳어도 자세가 남아 있으면 듣고, 쓰러지면 듣지 않는다', () => {
    expect(share('warrior', (t) => (guard(t), (t.status.hide = 2)))).toBeCloseTo(1 - by, 6);
    expect(share('warrior', (t) => (guard(t), (t.status.stun = 2)))).toBeCloseTo(1 - by, 6);
    expect(share('warrior', (t) => (guard(t), (t.hp = 0)))).toBe(1);
  });

  it('굳은 채 턴을 맞은 도사는 수비를 골라도 자세를 잡지 못해 듣지 않는다', () => {
    const [on, off] = wounds((b, u) => {
      hero(b, 'taoist').status.stun = 2;
      will(u, 'heelkick', 'warrior');
      return {};
    });
    expect(on!.warrior).toBeGreaterThan(0);
    expect(on).toEqual(off);
  });

  it('도사가 아직 움직이지 않았어도 턴 처음부터 듣는다', () => {
    const [on, off] = wounds((b, u) => {
      hero(b, 'taoist').spd = 1;
      u.spd = 9999;
      will(u, 'heelkick', 'warrior');
      return {};
    });
    expect(near(on!.warrior / off!.warrior, 1 - by, 0.001)).toBe(true);
  });

  it('왕이 모두를 덮치는 큰 기술도 사람마다 덜 아프다', () => {
    const { snap } = rule('kitedragon', 'kite');
    const [on, off] = wounds((_, u) => {
      will(u, snap);
      return {};
    }, () => court('kitedragon', PARTY, { alone: true }));
    for (const c of OTHERS) expect(near(on![c] / off![c], 1 - by, 0.001), c).toBe(true);
    expect(on!.taoist).toBe(off!.taoist);
    expect(on!.taoist).toBeGreaterThan(0);
  });

  it('독과 화상으로 깎이는 것은 줄지 않는다', () => {
    const [on, off] = wounds((b, u) => {
      Object.assign(hero(b, 'warrior'), { status: { poison: 2 }, sting: { poison: 300 } });
      Object.assign(hero(b, 'mage'), { status: { burn: 2 }, sting: { burn: 200 } });
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
      return {};
    });
    expect([on!.warrior, on!.mage]).toEqual([300, 200]);
    expect(on).toEqual(off);
  });

  it('엮인 사람은 덜 다친 만큼에서 나눠 받고, 한 번 더 덜지는 않는다', () => {
    const b = open(pit(PARTY, ['skein']));
    const u = Object.assign(foe(b), { atk: 3000 });
    for (const c of PARTY) delete hero(b, c).status.snagged;
    for (const c of ['warrior', 'mage'] satisfies ClassId[]) hero(b, c).status.snagged = 2;
    will(u, 'heelkick', 'warrior');
    const wait = hit(u, 'counter');
    const ev = turn(b, { warrior: wait, rogue: wait, mage: wait, taoist: does({ kind: 'rest' }, 'guard') });
    const [first] = damage(ev, hero(b, 'warrior'));
    expect(damage(ev, hero(b, 'mage'))).toEqual([Math.round(first! * TRAITS.snarl.by)]);
  });

  it('맞는 사람의 수비, 철옹성, 호령과 곱해서 겹친다', () => {
    const ways: Record<string, (x: Unit) => void> = {
      수비: (x) => (x.stance = 'guard'),
      철옹성: (x) => (x.status.ward = 2),
      호령: (x) => (x.status.taunt = 2),
    };
    for (const [name, set] of Object.entries(ways)) {
      const b = open();
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      const plainly = blow(b, foe(b), w);
      set(w);
      const own = blow(b, foe(b), w);
      t.stance = 'guard';
      expect(own, name).toBeLessThan(plainly);
      expect(blow(b, foe(b), w) / own, name).toBeCloseTo(1 - by, 6);
    }
  });

  it('우리가 적을 때리는 피해는 그대로다', () => {
    const b = open();
    const before = blow(b, hero(b, 'warrior'), foe(b), 'normal');
    hero(b, 'taoist').stance = 'guard';
    expect(blow(b, hero(b, 'warrior'), foe(b), 'normal')).toBe(before);
  });

  it('미리 보는 피해도 도사가 이번 턴에 고른 자세를 따르고, 지난 턴의 자세에는 속지 않는다', () => {
    const b = open();
    const u = Object.assign(foe(b), { atk: 3000 });
    will(u, 'heelkick', 'warrior');
    const seen = (stance?: StanceId): number => sum(look(b, hero(b, 'warrior'), stance ? { taoist: does({ kind: 'rest' }, stance) } : {}).threats.filter((x) => x.to === 'warrior').map((x) => x.blow));
    const plainly = seen('normal');
    expect(plainly).toBeGreaterThan(0);
    expect(seen('guard') / plainly).toBeCloseTo(1 - by, 6);
    hero(b, 'taoist').stance = 'guard';
    expect([seen('normal'), seen()]).toEqual([plainly, plainly]);
  });
});
