import { describe, expect, it } from 'vitest';
import { bossUnit, forecast, has, living, partAt, plainDamage, sheetOf, stepOf } from '../src/core/battle';
import { enterCave } from '../src/core/cave';
import { makeRng } from '../src/core/rng';
import { closeBattle, count, lossesTo, openBattle, tiredOf, type Run } from '../src/core/run';
import type { Battle, BattleEvent, BossId, CharmId, ClassId, KingId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { openYard, rivalsOf } from '../src/core/yard';
import { caveLevel, caveMight, tigerAt } from '../src/data/cave';
import { CHARMS } from '../src/data/gear';
import { BOSS_IDS, escortOf, KING_IDS, MOBS } from '../src/data/mobs';
import { MOB_SKILLS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { advice } from '../src/ui/advice';
import { all, at, blow, cast, court, damage, does, fell, foe, foes, forms, freeze, hardy, hero, hit, marks, near, PARTY, pit, plan, prey, quick, REST, rule, said, stage, still, sum, tough, turn, used, will, type Scene } from './kit';
import { outfit, squad } from './play';

// 굴에만 사는 두 호랑이의 규칙과 노리개. 기대값은 자료의 수로 셈한다

describe('척하는 호랑이', () => {
  const d = rule('papertiger', 'boast');
  const paws = d.moves.paperpaw!;
  const open = (heroes: ClassId[], seed: number, more?: Scene['more']): Battle => hardy(tough(stage({ heroes, mobs: ['papertiger'], boss: 'papertiger', seed, more })));
  /** 머리 위의 말로 가린, 이번 턴이 척인지. 구겨져 있으면 null */
  const sham = (b: Battle): boolean | null => {
    const text = foe(b).tell!.text;
    if (text === d.down) return null;
    expect(d.bluffs.includes(text)).toBe(!d.real.includes(text));
    return d.bluffs.includes(text);
  };
  const stiff = (b: Battle): number => foe(b).mem.gauge!;
  /** 규칙에 걸리지 않고 아무 일도 하지 않는다. 때리지도 겁내지도 않는다 */
  const waits = (b: Battle): Partial<Record<ClassId, Order>> => Object.fromEntries(living(b, 'ally').map((u) => [u.cls, hit(foe(b), 'counter')]));
  const go = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => turn(b, { ...waits(b), ...orders });
  /** 척하거나(bluffs) 정말 덮치는 턴이 이만큼 빳빳한 채로 온 싸움. 씨앗마다 하나씩, 세 판을 돌려준다 */
  const meet = (bluffs: boolean, gauge = d.rests, heroes: ClassId[] = PARTY): Battle[] => {
    const found: Battle[] = [];
    for (let seed = 1; found.length < 3; seed++) {
      if (seed > 200) throw new Error('기다리던 턴이 오지 않는다');
      const b = open(heroes, seed);
      for (let i = 0; i < 8 && stiff(b) >= gauge; i++) {
        if (sham(b) === bluffs && stiff(b) === gauge) {
          for (const u of living(b, 'ally')) Object.assign(u, { hp: u.maxHp, mp: u.maxMp, status: {}, cooldown: {}, stance: 'normal' });
          found.push(b);
          break;
        }
        // 아무도 겁내지 않은 턴에 줄어드는 칸만으로는 닿지 않는 수가 있다
        go(b, (stiff(b) - gauge) % d.droops !== 0 && heroes.includes('mage') ? { mage: cast(hero(b, 'mage'), 'fire', foe(b)) } : {});
      }
    }
    return found;
  };
  /** 규칙을 뺀, 이 왕이 때리는 힘에 견준 배율 */
  const louder = (b: Battle, to: Unit): number => blow(b, foe(b), to) / blow(b, { ...foe(b), mem: {} }, to);
  const combo = (b: Battle, id: 'flamesword' | 'firedance' | 'cross', mate: ClassId): Order => {
    b.momentum = 100;
    return does({ kind: 'combo', combo: id, mate, target: foe(b).uid });
  };

  it('빳빳한 채로 혼자 서서 싸움을 시작한다', () => {
    const b = open(PARTY, 7);
    expect([foes(b).length, escortOf('papertiger'), stiff(b)]).toEqual([1, [], d.rests]);
  });

  it('척하는 턴과 덮치는 턴이 반반으로 섞이고, 같은 것이 세 번 이어지지 않는다', () => {
    let [shams, turns, pairs] = [0, 0, 0];
    for (const seed of [1, 2, 3, 7, 11, 42]) {
      const b = open(['warrior'], seed);
      const seen: boolean[] = [];
      while (seen.length < 60) {
        const now = sham(b);
        if (now !== null) seen.push(now);
        go(b);
      }
      for (let i = 2; i < seen.length; i++) expect(new Set(seen.slice(i - 2, i + 1)).size, `씨앗 ${seed}, ${i}번째`).toBe(2);
      pairs += seen.filter((x, i) => i > 0 && x === seen[i - 1]).length;
      shams += seen.filter(Boolean).length;
      turns += seen.length;
    }
    expect(near(shams / turns, 0.5, 0.15)).toBe(true);
    // 번갈아 나오기만 하면 머리 위를 읽을 까닭이 없다
    expect(pairs / turns).toBeGreaterThan(0.15);
  });

  it('척하는 턴과 덮치는 턴은 머리 위의 말과 모습이 다르고, 적어 둔 말이 모두 나온다', () => {
    const said = new Set<string>();
    for (const seed of [1, 2, 3]) {
      const b = open(['warrior'], seed);
      for (let i = 0; i < 50; i++) {
        const now = sham(b);
        if (now !== null) {
          expect(foe(b).form).toBe(now ? 1 : 0);
          said.add(foe(b).tell!.text);
        }
        go(b);
      }
    }
    expect([...said].sort()).toEqual([...d.real, ...d.bluffs].sort());
  });

  it('정말 덮치는 턴에는 예고에 뜬 한 사람을 앞발로 치거나, 아무도 겨누지 않고 모두에게 포효한다', () => {
    for (const seed of [1, 2, 3]) {
      const b = open(PARTY, seed);
      for (let i = 0; i < 40; i++) {
        const [now, target] = [sham(b), foe(b).tell!.target];
        const ev = go(b);
        if (now === false) expect([used(ev, foe(b)), prey(ev, foe(b))]).toEqual(target ? [['paperpaw'], [target]] : [[d.pounce], PARTY]);
      }
    }
  });

  it('척하는 턴에도 겨누는 사람이 진짜와 똑같이 뜬다', () => {
    const aims = { true: [] as (string | undefined)[], false: [] as (string | undefined)[] };
    for (const seed of [1, 2, 3, 4]) {
      const b = open(PARTY, seed);
      for (let i = 0; i < 150; i++) {
        const now = sham(b);
        if (now !== null) {
          aims[`${now}`].push(foe(b).tell!.target);
          expect(foe(b).tell!.tone).toBe('warn');
        }
        go(b);
      }
    }
    for (const list of Object.values(aims)) {
      const aimed = list.filter((x) => x !== undefined);
      expect(near(aimed.length / list.length, paws, 0.25)).toBe(true);
      expect([...new Set(aimed)].sort()).toEqual([...PARTY].sort());
    }
  });

  it('척하는 턴에도 호령한 사람을 노려보고 숨은 사람은 노려보지 않는다', () => {
    for (const s of ['taunt', 'hide'] as const) {
      const b = open(['warrior', 'mage'], 3);
      const seen = new Set<string>();
      for (let i = 0; i < 80; i++) {
        hero(b, 'warrior').status[s] = 9;
        const now = sham(b);
        const { target } = foe(b).tell!;
        if (i > 0 && now !== null && target) seen.add(`${now} ${target}`);
        go(b);
      }
      const who = s === 'taunt' ? 'warrior' : 'mage';
      expect([...seen].sort(), s).toEqual([`false ${who}`, `true ${who}`]);
    }
  });

  it('척하는 턴에는 아무도 때리지 않고 아무것도 걸지 않는다', () => {
    for (const bluffs of [true, false]) {
      for (const b of meet(bluffs)) {
        foe(b).atk = 500;
        const ev = go(b);
        const hurt = PARTY.flatMap((c) => damage(ev, hero(b, c)));
        expect([used(ev, foe(b)).length, prey(ev, foe(b)).length > 0, hurt.length > 0], `척 ${bluffs}`).toEqual(bluffs ? [0, false, false] : [1, true, true]);
        if (bluffs) expect(marks(ev, 'frost')).toEqual([]);
      }
    }
  });

  it('척하는 턴에만 더 아프게 맞고, 예상 피해도 그렇게 뜬다', () => {
    const seen = new Set<boolean>();
    for (const b of [...meet(true), ...meet(false)]) {
      const [w, m, u] = [hero(b, 'warrior'), hero(b, 'mage'), foe(b)];
      for (let i = 0; i < 4 && sham(b) !== null; i++) {
        const now = sham(b)!;
        const bare = { ...u, mem: {} };
        const orders = { warrior: hit(u), mage: cast(m, 'frost', u) };
        const want = [w, m].map((x) => forecast({ ...b, units: b.units.map((y) => (y === u ? bare : y)) }, x, orders[x.cls as 'warrior' | 'mage'])! * (now ? d.open : 1));
        const told = [forecast(b, w, orders.warrior)!, forecast(b, m, orders.mage)!];
        m.cooldown = {};
        const got = damage(go(b, orders), u);
        expect(want.map((n, k) => near(told[k]!, n, 0.01)), `척 ${now}`).toEqual([true, true]);
        expect(want.map((n) => got.some((x) => near(x, n, 0.08))), `척 ${now}`).toEqual([true, true]);
        seen.add(now);
      }
    }
    expect(seen.size).toBe(2);
  });

  it('부른 별이 척하는 턴의 끝에 떨어지면 그만큼 더 아프다', () => {
    const falls: Record<string, number[]> = { true: [], false: [] };
    for (let seed = 1; seed < 30; seed++) {
      const b = open(['mage'], seed);
      go(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      falls[`${sham(b)}`]!.push(...damage(go(b), foe(b)));
    }
    const mean = (list: number[]): number => sum(list) / list.length;
    expect(near(mean(falls.true!) / mean(falls.false!), d.open, 0.05)).toBe(true);
  });

  it('독과 화상은 척하는 턴에도 똑같이 아프다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const ticks = [true, false].map((bluffs) => {
        const b = meet(bluffs)[0]!;
        Object.assign(foe(b), { status: { [s]: 2 }, sting: { [s]: 1_000 } });
        return damage(go(b), foe(b), s);
      });
      expect(ticks[0], s).toHaveLength(1);
      expect(ticks[0], s).toEqual(ticks[1]);
    }
  });

  describe('겁낸 사람을 세기', () => {
    type Case = [string, (b: Battle) => Partial<Record<ClassId, Order>>];
    const guard = (b: Battle): Order => hit(foe(b), 'guard');
    const cowers: Case[] = [
      ['수비 자세로 친 사람', (b) => ({ warrior: guard(b) })],
      ['수비 자세로 기술을 쓴 사람', (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'taoist'), 1, 'guard') })],
      ['쉰 사람', () => ({ rogue: REST })],
      ['수비 자세로 쉰 사람', () => ({ rogue: does({ kind: 'rest' }, 'guard') })],
      ['선공 자세로 쉰 사람', () => ({ rogue: does({ kind: 'rest' }, 'first') })],
      ['숨은 채 쉰 사람', (b) => ((hero(b, 'rogue').status.hide = 3), { rogue: REST })],
      ['수비 자세로 물건을 쓴 사람', () => ({ warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }, 'guard') })],
      ['수비 자세로 쓰려던 기술이 막혀 그냥 친 사람', (b) => ((hero(b, 'mage').mp = 0), { mage: cast(hero(b, 'mage'), 'fire', foe(b), 1, 'guard') })],
      ['수비 자세로 합격기에 따라나선 사람', (b) => ({ warrior: combo(b, 'cross', 'rogue'), rogue: guard(b) })],
    ];
    it.each(cowers)('%s은 한 칸 빳빳하게 한다', (_, orders) => {
      for (const b of meet(true, 1)) {
        const ev = go(b, orders(b));
        expect([stiff(b), all(ev, 'gauge').map((e) => e.up)]).toEqual([2, [true]]);
      }
    });

    const brave: Case[] = [
      ['반격 자세로 기다린 사람', () => ({})],
      ['맹공 자세로 친 사람', (b) => ({ warrior: hit(foe(b), 'assault') })],
      ['물건을 쓴 사람', () => ({ warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) })],
      ['동료를 고친 사람', (b) => ({ taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue')) })],
      ['막힌 기술 대신 그냥 친 사람', (b) => ((hero(b, 'taoist').mp = 0), { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue')) })],
      ['몸이 굳은 사람', (b) => ((hero(b, 'warrior').status.stun = 1), { warrior: does({ kind: 'rest' }, 'guard') })],
      ['홀린 사람', (b) => ((hero(b, 'warrior').status.charm = 1), { warrior: does({ kind: 'rest' }, 'guard') })],
      ['겁먹어 수비 자세를 잡지 못한 사람', (b) => ((hero(b, 'warrior').status.fear = 1), { warrior: guard(b) })],
      ['쓰러져 있는 사람', (b) => (Object.assign(hero(b, 'warrior'), { hp: 0, stance: 'guard' }), {})],
      ['수비하다 쓰러졌다가 이번 턴에 일어난 사람', (b) => (Object.assign(hero(b, 'warrior'), { hp: 0, stance: 'guard' }), { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'warrior')) })],
      ['쉬려다가 합격기에 따라나선 사람', (b) => ({ warrior: combo(b, 'cross', 'rogue'), rogue: REST })],
    ];
    it.each(brave)('%s은 겁낸 것이 아니라서 풀이 죽는다', (_, orders) => {
      for (const b of meet(true, 3)) {
        const ev = go(b, orders(b));
        expect([stiff(b), all(ev, 'gauge').map((e) => e.up)]).toEqual([3 - d.droops, [false]]);
      }
    });

    it('겁낸 사람의 수만큼 빳빳해지고 끝을 넘지는 않는다', () => {
      const orders = (b: Battle, n: number): Partial<Record<ClassId, Order>> => Object.fromEntries(PARTY.slice(0, n).map((c, i) => [c, i % 2 === 0 ? guard(b) : REST]));
      for (const from of [1, 2, 3, d.most]) {
        for (const n of [1, 2, 3, 4]) {
          const b = meet(true, from)[0]!;
          go(b, orders(b, n));
          expect(stiff(b), `${from}칸에서 ${n}명`).toBe(Math.min(d.most, from + n));
        }
      }
    });

    it('혼자 남아도 겁내면 빳빳해지고 겁내지 않으면 풀이 죽는다', () => {
      for (const [order, want] of [[REST, 4], [null, 1]] as const) {
        const b = meet(true, 3, ['warrior'])[0]!;
        go(b, order ? { warrior: order } : {});
        expect(stiff(b)).toBe(want);
      }
    });

    it('정말 덮치는 턴에는 겁내도 겁내지 않아도 그대로다', () => {
      for (const b of meet(false, 3)) {
        const c = structuredClone(b);
        go(b);
        go(c, { warrior: guard(c), rogue: REST, mage: REST, taoist: does({ kind: 'rest' }, 'guard') });
        expect([stiff(b), stiff(c)]).toEqual([3, 3]);
      }
    });
  });

  it('한 칸마다 적힌 몫만큼 더 아프게 때린다', () => {
    for (let n = 1; n <= d.most; n++) {
      for (const b of meet(false, n)) {
        const [u, { target }] = [foe(b), foe(b).tell!];
        u.atk = 1_000;
        const to = hero(b, target ? living(b, 'ally').find((x) => x.uid === target)!.cls! : 'warrior');
        expect(louder(b, to), `${n}칸`).toBeCloseTo(1 + d.firmer * n);
        const want = blow(b, { ...u, mem: {} }, to) * (1 + d.firmer * n) * MOB_SKILLS[target ? 'paperpaw' : d.pounce].power;
        // 반격 자세로 기다리면 덜 다친다
        const [got] = damage(go(b, { [to.cls!]: hit(u) }), to);
        expect(near(got!, want, 0.08), `${n}칸`).toBe(true);
      }
    }
  });

  describe('불에 데기', () => {
    const u0 = (b: Battle): Unit => foe(b);
    const alight = (b: Battle, turns = 2): void => void Object.assign(u0(b), { status: { ...u0(b).status, burn: turns }, sting: { burn: 10 } });
    type Case = [string, (b: Battle) => Partial<Record<ClassId, Order>>];
    const fires: Case[] = [
      ['불 기술 하나', (b) => ({ mage: cast(hero(b, 'mage'), 'fire', u0(b)) })],
      ['턴 끝의 화상', (b) => (alight(b), {})],
      ['불 기술과 화상', (b) => (alight(b), { mage: cast(hero(b, 'mage'), 'ember', u0(b)) })],
      ['분신까지 두 번 나간 불', (b) => ((hero(b, 'mage').status.echo = 2), { mage: cast(hero(b, 'mage'), 'fire', u0(b)) })],
      ['불칼', (b) => ({ warrior: combo(b, 'flamesword', 'mage') })],
      ['여러 번 터지는 불꽃놀이', (b) => ({ rogue: combo(b, 'firedance', 'mage') })],
      ['불 기술과 떨어지는 별', (b) => (b.pending.push({ from: 'mage', skill: 'meteor', round: b.round, base: 50 }), { mage: cast(hero(b, 'mage'), 'fire', u0(b)) })],
      ['떨어지는 별 하나', (b) => (b.pending.push({ from: 'mage', skill: 'meteor', round: b.round, base: 50 }), {})],
    ];
    it.each(fires)('%s에 데어도 한 턴에 한 번만 준다', (_, orders) => {
      for (const b of meet(false)) {
        const ev = go(b, orders(b));
        expect([stiff(b), all(ev, 'gauge')]).toEqual([d.rests - d.chars, [{ t: 'gauge', uid: u0(b).uid, now: d.rests - d.chars, up: false }]]);
      }
    });

    const colds: Case[] = [
      ['얼음', (b) => ({ mage: cast(hero(b, 'mage'), 'frost', u0(b)) })],
      ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') })],
      ['독', (b) => (Object.assign(u0(b), { status: { poison: 2 }, sting: { poison: 10 } }), {})],
      ['막힌 불', (b) => ((u0(b).status.vajra = 1), { mage: cast(hero(b, 'mage'), 'fire', u0(b)) })],
      ['아직 떨어지지 않은 별', (b) => ({ mage: cast(hero(b, 'mage'), 'meteor') })],
    ];
    it.each(colds)('%s에는 줄지 않는다', (_, orders) => {
      for (const b of meet(false)) {
        go(b, orders(b));
        expect(stiff(b)).toBe(d.rests);
      }
    });

    it('화상은 턴마다 한 번씩 줄인다', () => {
      const b = meet(false)[0]!;
      alight(b, 3);
      const steps: number[] = [];
      for (let i = 0; i < 2; i++) {
        const [was, now] = [stiff(b), sham(b)];
        // 척하는 턴이면 한 사람이 쉬어 도로 채운 만큼을 뺀다
        go(b, now ? { rogue: REST } : {});
        steps.push(stiff(b) - was - (now ? 1 : 0));
      }
      expect(steps).toEqual([-d.chars, -d.chars]);
    });

    it('척하는 턴에 데면 겁내지 않은 몫과 따로 준다', () => {
      for (const b of meet(true)) {
        go(b, { mage: cast(hero(b, 'mage'), 'fire', u0(b)) });
        expect(stiff(b)).toBe(d.rests - d.chars - d.droops);
      }
    });

    it('왕보다 먼저 태우면 그 턴부터 덜 아프게 때린다', () => {
      for (const b of meet(false, 3)) {
        const [u, who] = [u0(b), u0(b).tell!.target ?? 'warrior'];
        u.atk = 1_000;
        const to = living(b, 'ally').find((x) => x.uid === who)!;
        const want = blow(b, { ...u, mem: {} }, { ...to, stance: 'counter' }) * MOB_SKILLS[u.tell!.target ? 'paperpaw' : d.pounce].power;
        const [got] = damage(go(b, { mage: cast(quick(hero(b, 'mage')), 'fire', u, 1, 'counter') }), to);
        expect(near(got! / want, 1 + d.firmer * (3 - d.chars), 0.075)).toBe(true);
        expect(stiff(b)).toBe(3 - d.chars);
      }
    });
  });

  describe('구겨지기', () => {
    /** 구겨진 동안 턴마다 겁도 내고 불도 놓아 본다. 일어날 때까지의 턴 수를 센다 */
    const lies = (b: Battle): number => {
      const u = foe(b);
      let turns = 0;
      while (u.tell?.text === d.down) {
        expect([plan(u), u.form, stiff(b), has(u, 'broken')], `${turns + 1}턴`).toEqual(['idle', 2, 0, true]);
        const ev = go(b, { warrior: hit(u, 'guard'), rogue: REST, mage: cast(hero(b, 'mage'), 'fire', u) });
        expect([used(ev, u), sum(PARTY.flatMap((c) => damage(ev, hero(b, c))))]).toEqual([[], 0]);
        turns += 1;
        if (turns > 9) throw new Error('일어나지 않는다');
      }
      return turns;
    };
    const risen = (b: Battle): void => {
      const u = foe(b);
      expect([stiff(b), has(u, 'broken'), u.form, louder(b, hero(b, 'warrior')).toFixed(3)]).toEqual([d.rests, false, sham(b) ? 1 : 0, (1 + d.firmer * d.rests).toFixed(3)]);
    };

    it('덮치기 전에 불에 데어 구겨지면 그 턴에는 때리지 못하고, 다음 턴부터 정한 턴만큼 무너져 있다', () => {
      for (const b of meet(false, 1)) {
        const u = foe(b);
        const ev = go(b, { mage: cast(quick(hero(b, 'mage')), 'fire', u) });
        expect([used(ev, u), prey(ev, u), forms(ev, u), marks(ev, 'broken')]).toEqual([[], [], [2], [u.uid]]);
        expect(lies(b)).toBe(d.flat);
        risen(b);
      }
    });

    it('구겨진 턴에 이어 때리는 사람은 곧바로 더 아프게 때린다', () => {
      const b = meet(false, 1)[0]!;
      const [w, u] = [hero(b, 'warrior'), foe(b)];
      const want = (blow(b, w, u, 'normal') * w.atk * STATUSES.broken.takes) / 1_000;
      const ev = go(b, { mage: cast(quick(hero(b, 'mage')), 'fire', u), warrior: hit(u) });
      expect(near(damage(ev, u).at(-1)!, want, 0.08)).toBe(true);
    });

    it('턴이 끝날 때 화상으로 구겨져도, 척하다가 풀이 죽어 구겨져도 똑같은 턴만큼 무너져 있다', () => {
      for (const bluffs of [true, false]) {
        for (const b of meet(bluffs, 1)) {
          if (!bluffs) Object.assign(foe(b), { status: { burn: 1 }, sting: { burn: 10 } });
          const ev = go(b);
          expect(forms(ev, foe(b))).toEqual([2]);
          expect(lies(b), `척 ${bluffs}`).toBe(d.flat);
          risen(b);
        }
      }
    });

    it('척하는 턴에 불로 구겨지면 겁낸 사람이 있어도 도로 빳빳해지지 않는다', () => {
      for (const b of meet(true, 1)) {
        go(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)), warrior: REST, rogue: REST });
        expect(lies(b)).toBe(d.flat);
      }
    });
  });

  it('마비되면 그 턴에만 덮치지 못하고 빳빳함은 그대로다', () => {
    for (const b of meet(false, 3)) {
      const u = foe(b);
      const ev = go(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
      expect([used(ev, u), stiff(b), has(u, 'stun'), sham(b) === null]).toEqual([[], 3, false, false]);
    }
  });

  it('척하는 턴에 마비되어도 겁낸 사람을 그대로 센다', () => {
    for (const [orders, want] of [[{}, 3 - d.droops], [{ warrior: REST }, 4]] as const) {
      const b = meet(true, 3)[0]!;
      go(b, { mage: cast(quick(hero(b, 'mage')), 'shock', foe(b)), ...orders });
      expect(stiff(b)).toBe(want);
    }
  });

  it('천벌로 무너져도 하던 대로 덮치고, 척하는 턴에는 풀이 죽는다', () => {
    for (const b of [...meet(false, 3), ...meet(true, 3)]) {
      const [now, u] = [sham(b), foe(b)];
      const ev = go(b, { taoist: cast(quick(hero(b, 'taoist')), 'judge', u) });
      expect([marks(ev, 'broken'), used(ev, u).length, stiff(b), u.form === 2]).toEqual([[u.uid], now ? 0 : 1, now ? 3 - d.droops : 3, false]);
    }
  });

  it('척하는 턴에 쓰러지면 빳빳해지지도 풀이 죽지도 않고 끝난다', () => {
    for (const how of ['hit', 'fire', 'poison'] as const) {
      for (const b of meet(true, 3)) {
        const u = foe(b);
        u.hp = 1;
        if (how === 'poison') Object.assign(u, { status: { poison: 1 }, sting: { poison: 10 } });
        const ev = go(b, { rogue: REST, ...(how === 'hit' ? { warrior: hit(u) } : how === 'fire' ? { mage: cast(hero(b, 'mage'), 'fire', u) } : {}) });
        expect([fell(ev, u), b.over, all(ev, 'gauge'), forms(ev, u)], how).toEqual([true, 'win', [], []]);
      }
    }
  });

  it('굴의 깊은 층에서도 같은 규칙으로 싸운다', () => {
    const b = open(PARTY, 5, { deep: { level: caveLevel(40), might: caveMight(40) } });
    expect([foe(b).level, stiff(b)]).toEqual([caveLevel(40), d.rests]);
    expect(louder(b, hero(b, 'warrior'))).toBeCloseTo(1 + d.firmer * d.rests);
    while (!sham(b)) go(b);
    const was = stiff(b);
    go(b);
    expect(stiff(b)).toBe(was - d.droops);
  });

  it('산군이 둔갑한 모습도 막대에 뜬 칸만큼만 더 아프게 때린다', () => {
    const b = hardy(court('sangun', PARTY));
    const u = foe(b);
    while (b.boss !== 'papertiger') {
      if (u.mem.stage) u.hp = u.mem.brink! + 1;
      go(b, { warrior: hit(u) });
    }
    expect(stiff(b)).toBeLessThan(d.rests);
    expect(louder(b, hero(b, 'warrior'))).toBeCloseTo(1 + d.firmer * stiff(b));
  });

  it('화면의 귀띔은 척하는 턴인지 알려 주지 않는다', () => {
    for (const c of PARTY) {
      const told = [true, false].map((bluffs) => meet(bluffs).map((b) => advice({ ...b, round: 9 }, hero(b, c), true)));
      expect(new Set(told.flat()).size, c).toBe(1);
    }
  });

  it('천벌로 무너져 있을 때도 귀띔은 척하는 턴인지 알려 주지 않는다', () => {
    const told: Record<string, Set<string | null>> = { true: new Set(), false: new Set() };
    for (let seed = 1; seed <= 30; seed++) {
      const b = open(PARTY, seed);
      if (sham(b)) continue;
      go(b, { taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) });
      expect([has(foe(b), 'broken'), stiff(b)]).toEqual([true, d.rests]);
      told[`${sham(b)}`]!.add(advice(b, hero(b, 'warrior'), true));
    }
    expect(told.true!.size).toBeGreaterThan(0);
    expect(told.true).toEqual(told.false);
  });
});

describe('하룻강아지 방울', () => {
  const bold = CHARMS.pupbell.bold!;
  /** 방울을 달았을 때와 달지 않았을 때 한 대의 배율 */
  const gain = (b: Battle, who: Unit, to: Unit): number => blow(b, { ...who, charm: 'pupbell' }, to, 'normal') / blow(b, { ...who, charm: null }, to, 'normal');

  it('겁먹지 않는다. 더 단 노리개여도 그렇다', () => {
    const wear: ((u: Unit) => void)[] = [(u) => (u.charm = 'pupbell'), (u) => Object.assign(u, { charm: 'foxbead', strung: ['pupbell'] satisfies CharmId[] })];
    for (const on of wear) {
      const b = hardy(pit(['warrior', 'rogue'], ['gulgak']));
      on(hero(b, 'warrior'));
      const scared = new Set<string>();
      for (let i = 0; i < 40; i++) {
        will(foe(b), 'wail');
        for (const uid of marks(turn(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) }), 'fear')) scared.add(uid);
      }
      expect([...scared]).toEqual(['rogue']);
    }
  });

  it('주인과 왕이면 누구든 적힌 몫만큼 더 아프게 때린다', () => {
    for (const id of [...BOSS_IDS, ...KING_IDS] as BossId[]) {
      const b = tough(stage({ heroes: ['warrior'], mobs: [id], boss: id }));
      expect(gain(b, hero(b, 'warrior'), foe(b)), id).toBeCloseTo(1 + bold);
    }
  });

  it('곁의 적과 여느 몹에게는 그대로다', () => {
    const kings = KING_IDS.filter((id) => escortOf(id).length > 0);
    expect(kings.length).toBeGreaterThan(0);
    for (const id of kings) {
      const b = court(id, ['warrior']);
      for (const u of foes(b).slice(1)) expect(gain(b, hero(b, 'warrior'), u), `${id} 곁의 ${MOBS[u.mob!].name}`).toBeCloseTo(1);
    }
    const c = pit(['warrior'], ['gulgak', 'iol']);
    for (const u of foes(c)) expect(gain(c, hero(c, 'warrior'), u)).toBeCloseTo(1);
  });

  it('산군이 무엇으로 둔갑해도 듣는다', () => {
    const b = hardy(court('sangun', ['warrior', 'mage']));
    const u = foe(b);
    const faces: KingId[] = [];
    for (let i = 0; i < 12 && faces.length < 6; i++) {
      const mob = u.mob as KingId;
      if (faces.at(-1) !== mob) faces.push(mob);
      expect(gain(b, hero(b, 'warrior'), u), mob).toBeCloseTo(1 + bold);
      if (u.mem.stage) u.hp = u.mem.brink! + 1;
      u.evade = 0;
      turn(b, { warrior: hit(u), mage: hit(u, 'counter') });
    }
    expect(faces).toEqual(['sangun', ...rule('sangun', 'guises').masks.map((m) => m.id), 'sangun']);
  });

  it('예상 피해가 그만큼 늘고 실제로도 그만큼 다친다', () => {
    const acts: [string, ClassId, (b: Battle) => Order][] = [
      ['기본 공격', 'warrior', (b) => hit(foe(b))],
      ['연타', 'warrior', (b) => cast(hero(b, 'warrior'), 'double', foe(b))],
      ['맹공 자세의 급소베기', 'rogue', (b) => cast(hero(b, 'rogue'), 'vital', foe(b), 1, 'assault')],
      ['화염부', 'mage', (b) => cast(hero(b, 'mage'), 'fire', foe(b))],
      ['십자베기', 'warrior', (b) => ((b.momentum = 100), does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }))],
    ];
    for (const [name, who, act] of acts) {
      const [bare, belled] = [null, 'pupbell' as const].map((charm) => {
        const b = hardy(court('papertiger', ['warrior', 'rogue', 'mage'], { alone: true }));
        hero(b, who).charm = charm;
        const order = act(b);
        const told = forecast(b, hero(b, who), order)!;
        const wait = hit(foe(b), 'counter');
        const got = sum(damage(still(b, { warrior: wait, rogue: wait, mage: wait, [who]: order }), foe(b)));
        expect(near(got, told, 0.08), name).toBe(true);
        return told;
      });
      expect(near(belled! / bare!, 1 + bold, 0.01), name).toBe(true);
    }
  });

  it('붙여 둔 화상에는 보태지 않는다', () => {
    const [bare, belled] = [null, 'pupbell' as const].map((charm) => {
      const b = hardy(court('papertiger', ['mage'], { alone: true }));
      hero(b, 'mage').charm = charm;
      return damage(still(b, { mage: cast(hero(b, 'mage'), 'ember', foe(b)) }), foe(b), 'burn');
    });
    expect(bare).toHaveLength(1);
    expect(belled).toEqual(bare);
  });

  it('노리개의 끈이 풀리면 듣지 않는다', () => {
    const b = court('papertiger', ['warrior'], { alone: true });
    const w = hero(b, 'warrior');
    w.status.unstrung = 2;
    expect(gain(b, w, foe(b))).toBeCloseTo(1);
  });
});

describe('둔갑하는 산군', () => {
  const d = rule('sangun', 'guises');
  const IDS = d.masks.map((m) => m.id);
  /** 산군이 싸우는 동안 하고 나오는 모습들. 0은 둔갑하기 전이다 */
  const FACES: KingId[] = ['sangun', ...IDS, 'sangun'];
  const LAST = FACES.length - 1;
  const nameOf = (n: number): string => MOBS[FACES[n]!].name;
  const nthOf = (id: KingId): number => IDS.indexOf(id) + 1;
  /** n번째 모습이 끝나는 체력의 몫 */
  const edge = (n: number): number => 1 - n / LAST;
  const EVEN = { pack: { hp: 1, atk: 1 }, boss: { hp: 1, atk: 1 } };

  /** 저절로 빗나가거나 치명타가 나지 않게 한다. 둔갑할 때마다 몸이 새것이 되므로 턴마다 부른다 */
  const tame = (b: Battle): Unit => {
    for (const u of b.units) Object.assign(u, { crit: 0, evade: 0 });
    // 겁먹은 사람은 반격 자세로 기다리지 못하고 나서서 친다
    for (const x of living(b, 'ally')) delete x.status.fear;
    return foe(b);
  };
  /** 그 턴에 막 둔갑한 새 몸도 피하지 못한다 */
  const sure = (u: Unit): Unit => Object.assign(u, { charm: 'owleye' });
  const sturdy = (b: Battle): Battle => hardy(b, 10_000_000);
  const open = (heroes: ClassId[] = PARTY, seed = 7, more = {}): Battle => {
    const b = sturdy(stage({ heroes, mobs: ['sangun'], boss: 'sangun', seed, more }));
    tame(b);
    return b;
  };
  /** 적지 않은 사람은 반격 자세로 기다린다. 쉬면 불길이 꺼지고 저주가 풀리고 겁낸 것이 된다 */
  const go = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    const u = tame(b);
    return turn(b, { ...Object.fromEntries(living(b, 'ally').map((x) => [x.cls!, hit(u, 'counter')])), ...orders });
  };
  const turned = (ev: BattleEvent[]): string[] => all(ev, 'become').map((e) => e.unit.name);
  /** 이번 모습에서 이만큼만 더 깎이면 다음 모습이 되게 한다 */
  const brim = (b: Battle, left = 1): Unit => {
    const u = foe(b);
    return Object.assign(u, { hp: u.mem.brink! + left });
  };
  /** 턴이 끝날 때 불에 데어 문턱에 닿게 한다 */
  const singe = (b: Battle): Unit => Object.assign(brim(b), { status: { burn: 2 }, sting: { burn: 100_000 } });
  /** n번째 모습까지 정식으로 간다. 맨 앞사람이 한 대씩 친다 */
  const reach = (n: number, b = open()): Battle => {
    const lead = quick(living(b, 'ally')[0]!);
    for (let i = 0; i < n; i++) {
      if (i > 0) brim(b);
      go(b, { [lead.cls!]: hit(foe(b)) });
    }
    return b;
  };
  /** quick으로 세운 사람보다도 먼저 움직인다. 빠르기가 운에 흔들려도 뒤집히지 않는다 */
  const swift = (u: Unit): Unit => Object.assign(u, { spd: 99_999 });
  const strong = (u: Unit): Unit => Object.assign(quick(u), { atk: 100_000_000 });
  /** 전사가 맨 먼저 한 대 친다 */
  const poke = (b: Battle): BattleEvent[] => {
    quick(hero(b, 'warrior'));
    return go(b, { warrior: hit(foe(b)) });
  };
  const share = (u: Unit): number => u.hp / u.maxHp;
  /** 꼭 이 문턱의 몫만큼 남았는지. 문턱과 새 몸의 체력이 저마다 반올림된다 */
  const sits = (u: Unit, n: number): boolean => Math.abs(u.hp - u.maxHp * edge(n)) <= 2;

  describe('첫 턴', () => {
    it('내려다보기만 하고, 맞아도 때리지 않는다', () => {
      for (const seed of [7, 8, 9, 10]) {
        for (const struck of [false, true]) {
          const b = open(PARTY, seed);
          const u = foe(b);
          // 산군의 차례가 지난 뒤에 맞게 한다
          hero(b, 'warrior').spd = 1;
          expect([u.name, u.tell?.text, has(u, 'broken')], `씨앗 ${seed}`).toEqual([MOBS.sangun.name, d.gaze, false]);
          const ev = go(b, struck ? { warrior: hit(u) } : {});
          expect([used(ev, u), prey(ev, u), living(b, 'ally').every((x) => x.hp === x.maxHp)], `씨앗 ${seed}`).toEqual([[], [], true]);
        }
      }
    });

    it('처음 맞으면 그 사람의 행동이 모두 끝난 뒤에 첫 호랑이로 둔갑한다', () => {
      const b = open();
      const ev = go(b, { warrior: cast(quick(hero(b, 'warrior')), 'double', foe(b)), mage: does({ kind: 'item', item: 'wine', target: 'mage' }) });
      const last = ev.findLastIndex((e) => e.t === 'damage' && e.uid === foe(b).uid);
      expect([damage(ev, foe(b)).length, turned(ev)]).toEqual([3, [nameOf(1)]]);
      expect(at(ev, { t: 'become' })).toBeGreaterThan(last);
      expect(at(ev, { t: 'become' })).toBeLessThan(at(ev, { t: 'item' }));
    });

    it('다치지 않는 것만 걸리면 턴이 끝날 때 둔갑하고, 걸린 것은 걷힌다', () => {
      const b = open();
      const ev = go(b, { taoist: cast(quick(hero(b, 'taoist')), 'curse', foe(b)), warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) });
      expect([marks(ev, 'curse'), turned(ev), foe(b).status]).toEqual([[foe(b).uid], [nameOf(1)], {}]);
      expect(at(ev, { t: 'become' })).toBeGreaterThan(at(ev, { t: 'item' }));
    });

    it('아무도 때리지 않으면 턴이 끝날 때 둔갑한다', () => {
      const b = open();
      expect(turned(go(b))).toEqual([nameOf(1)]);
      expect([foe(b).mob, share(foe(b))]).toEqual([FACES[1], 1]);
    });

    it('독에 처음 다쳐도 그 턴에 한 번만 둔갑한다', () => {
      const b = open();
      Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: 100 } });
      const ev = go(b);
      expect([damage(ev, foe(b), 'poison'), turned(ev)]).toEqual([[100], [nameOf(1)]]);
    });

    it('아무리 세게 맞아도 첫 문턱 아래로 내려가지 않는다', () => {
      const b = open();
      strong(hero(b, 'warrior'));
      go(b, { warrior: hit(foe(b)) });
      expect([b.over, share(foe(b)) >= edge(1), foe(b).mob]).toEqual([null, true, FACES[1]]);
    });

    it('여러 번 나누어 맞아도 첫 문턱 아래로 내려가지 않는다', () => {
      const b = open();
      const [w, u] = [quick(hero(b, 'warrior')), foe(b)];
      // 연타의 한 대가 최대 체력의 15%쯤이라 두 대면 문턱을 넘는다
      w.atk = (u.maxHp * 0.15) / (blow(b, w, u, 'normal') / 1000) / 2;
      go(b, { warrior: cast(w, 'double', u) });
      expect(share(foe(b))).toBeGreaterThanOrEqual(edge(1));
    });
  });

  describe('문턱', () => {
    it('자료에 적힌 차례로 바뀌고, 제 모습을 쓰러뜨려야 이긴다', () => {
      const b = open();
      go(b);
      const seen = [foe(b).mob];
      quick(hero(b, 'warrior'));
      for (let n = 1; n < LAST; n++) {
        brim(b);
        const ev = go(b, { warrior: hit(foe(b)) });
        expect([b.over, fell(ev, foe(b)), sits(foe(b), n)], `${n}번째 문턱`).toEqual([null, false, true]);
        seen.push(foe(b).mob);
      }
      expect(seen).toEqual(FACES.slice(1));
      foe(b).hp = 1;
      const ev = go(b, { warrior: hit(foe(b)) });
      expect([b.over, fell(ev, foe(b)), b.slain]).toEqual(['win', true, ['sangun']]);
    });

    /** 산군을 다치게 하는 길마다, 문턱을 훌쩍 넘을 만큼 세게 다치게 한다 */
    const WAYS: Record<string, (b: Battle) => BattleEvent[]> = {
      '기본 공격': (b) => {
        strong(hero(b, 'warrior'));
        return go(b, { warrior: hit(foe(b)) });
      },
      '모두를 때리는 기술': (b) => go(b, { warrior: cast(strong(hero(b, 'warrior')), 'quake') }),
      합격기: (b) => {
        strong(hero(b, 'warrior'));
        b.momentum = 100;
        return go(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) });
      },
      되받아치기: (b) => {
        strong(hero(b, 'warrior'));
        Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
        return go(b);
      },
      별똥별: (b) => {
        const m = strong(hero(b, 'mage'));
        go(b, { mage: cast(m, 'meteor') });
        // 떨어지는 턴에 되받아친 것이 섞이지 않게 한다
        m.atk = 1;
        return go(b);
      },
      '여러 번 때리는 기술': (b) => go(b, { warrior: cast(strong(hero(b, 'warrior')), 'double', foe(b)) }),
      '분신과 함께 친 기술': (b) => {
        const r = strong(hero(b, 'rogue'));
        r.status.echo = 3;
        return go(b, { rogue: cast(r, 'vital', foe(b)) });
      },
      '여러 번 터지는 합격기': (b) => {
        strong(hero(b, 'rogue'));
        b.momentum = 100;
        return go(b, { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage' }) });
      },
      화상: (b) => {
        Object.assign(foe(b), { status: { burn: 3 }, sting: { burn: 1_000_000_000 } });
        return go(b);
      },
      독: (b) => {
        Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: 1_000_000_000 } });
        return go(b);
      },
    };
    /** 문턱까지 최대 체력의 10%를 남기고, 이 길로 다치게 한다 */
    const push = (name: string, n: number, seed = 7): { b: Battle; ev: BattleEvent[] } => {
      const b = reach(n, open(PARTY, seed));
      foe(b).hp = Math.round(foe(b).maxHp * (edge(n) + 0.1));
      return { b, ev: WAYS[name]!(b) };
    };
    // 기계에게는 독이 듣지 않는다
    const works = (name: string, n: number): boolean => name !== '독' || !MOBS[FACES[n]!].numb;

    for (const name of Object.keys(WAYS)) {
      it(`${name}: 한 번에 다음 문턱을 넘지 못한다`, () => {
        for (let n = 1; n < LAST; n++) {
          if (!works(name, n)) continue;
          const { b, ev } = push(name, n);
          expect(damage(ev, foe(b)).length, FACES[n]).toBeGreaterThan(0);
          expect([turned(ev).length <= 1, foe(b).hp >= foe(b).maxHp * edge(n) - 2, b.over], FACES[n]).toEqual([true, true, null]);
        }
      });
    }

    it('문턱을 넘을 만큼 세게 치면, 운이 나빠도 문턱까지 깎이고 바로 둔갑한다', () => {
      for (const name of Object.keys(WAYS)) {
        for (const seed of [7, 8, 9, 10]) {
          for (let n = 1; n < LAST; n++) {
            if (!works(name, n)) continue;
            const { b, ev } = push(name, n, seed);
            expect([foe(b).mob, turned(ev), sits(foe(b), n)], `${name}, 씨앗 ${seed}, ${FACES[n]}`).toEqual([FACES[n + 1], [nameOf(n + 1)], true]);
          }
        }
      }
    });

    it('되돌아온 저주가 제 몸을 깎아도 문턱에 멈춰 둔갑한다', () => {
      const n = nthOf('cursetiger');
      const b = reach(n);
      go(b, { warrior: hit(foe(b)) });
      expect(has(hero(b, 'warrior'), 'hexed')).toBe(true);
      const u = brim(b, 5);
      expect(u.maxHp * rule('cursetiger', 'hex').backlash).toBeGreaterThan(5);
      const ev = go(b, { warrior: REST });
      expect([foe(b).mob, damage(ev, foe(b))[0], sits(foe(b), n)]).toEqual([FACES[n + 1], 5, true]);
    });

    it('문턱에 꼭 닿으면 둔갑하고, 하나라도 남으면 그대로다', () => {
      for (let n = 1; n < LAST; n++) {
        for (const left of [0, 1]) {
          const b = reach(n);
          Object.assign(brim(b, 1 + left), { stance: 'normal', plan: { kind: 'idle' } });
          // 힘이 하나도 없는 사람의 한 대는 꼭 1이다
          hero(b, 'warrior').atk = 0;
          const ev = go(b, { warrior: hit(foe(b)) });
          expect([damage(ev, foe(b)), foe(b).mob], `${FACES[n]}, ${left} 남음`).toEqual([[1], FACES[left ? n : n + 1]]);
        }
      }
    });

    it('한 턴에 두 사람이 차례로 문턱까지 때리면 두 번 둔갑한다', () => {
      const b = reach(1);
      swift(hero(b, 'warrior'));
      brim(b);
      const ev = go(b, { warrior: hit(foe(b)), rogue: cast(sure(strong(hero(b, 'rogue'))), 'vital', foe(b)) });
      expect([turned(ev), sits(foe(b), 2)]).toEqual([[nameOf(2), nameOf(3)], true]);
    });

    it('예상 피해도 문턱까지만 뜬다', () => {
      for (let n = 1; n < LAST; n++) {
        const b = reach(n);
        const u = brim(b, 20);
        const w = strong(hero(b, 'warrior'));
        expect(forecast(b, w, hit(u)), FACES[n]).toBe(20);
        expect(forecast(b, w, cast(w, 'double', u)), FACES[n]).toBe(20);
      }
    });

    it('문턱에 닿지 않으면 맞아도 그대로다', () => {
      for (let n = 1; n < LAST; n++) {
        const b = reach(n);
        expect([turned(go(b, { warrior: hit(foe(b)) })), foe(b).mob]).toEqual([[], FACES[n]]);
      }
    });

    it('되받아쳐 넘긴 문턱은 그 호랑이의 차례가 끝난 뒤에 둔갑한다', () => {
      const b = reach(1);
      Object.assign(brim(b), { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
      const ev = go(b);
      expect([prey(ev, foe(b)), foe(b).mob]).toEqual([['warrior'], FACES[2]]);
      expect(at(ev, { t: 'become' })).toBeGreaterThan(at(ev, { t: 'melee', uid: 'warrior' }));
    });
  });

  describe('둔갑한 몸', () => {
    it('이름과 능력치는 그 호랑이의 것이고, 레벨은 산군의 것이다', () => {
      const deep = { level: caveLevel(50), might: caveMight(50) };
      const body = ({ name, mob, level, maxHp, atk, def, spd }: Unit): Partial<Unit> => ({ name, mob, level, maxHp, atk, def, spd });
      for (const [where, more, might] of [['굴', { deep }, deep.might], ['굴 밖', {}, EVEN]] as const) {
        const b = open(PARTY, 7, more);
        const { level } = foe(b);
        for (let n = 1; n <= LAST; n++) {
          if (n > 1) brim(b);
          const ev = poke(b);
          const real = foe(stage({ heroes: ['warrior'], mobs: [FACES[n]!], boss: FACES[n]!, more: { deep: { level, might } } }));
          expect(body(all(ev, 'become')[0]!.unit), `${where}, ${FACES[n]}`).toEqual(body(real));
        }
      }
    });

    it('체력의 비율이 이어진다', () => {
      for (const part of [1, 0.95, 0.83]) {
        const b = open();
        const u = foe(b);
        const was = u.maxHp;
        u.hp = Math.round(was * part);
        const ev = poke(b);
        const left = all(ev, 'damage')[0]!.hp / was;
        expect(all(ev, 'become')[0]!.unit.maxHp).not.toBe(was);
        expect(Math.abs(foe(b).hp - foe(b).maxHp * left), `${part}`).toBeLessThanOrEqual(1);
      }
    });

    it('걸려 있던 상태를 모두 벗고, 다음 턴에는 제대로 움직인다', () => {
      const BADS: StatusId[] = ['poison', 'burn', 'curse', 'stun', 'frost', 'broken', 'fear'];
      for (let n = 1; n < LAST; n++) {
        const b = reach(n);
        Object.assign(brim(b), { status: Object.fromEntries(BADS.map((s) => [s, 5])), sting: { poison: 100, burn: 100 }, plan: { kind: 'idle' } });
        const ev = go(b, { warrior: hit(foe(b)) });
        expect([all(ev, 'become')[0]!.unit.status, foe(b).status, foe(b).sting], FACES[n]).toEqual([{}, {}, {}]);
        expect(foe(b).tell?.text, FACES[n]).not.toBe('몸이 굳었다');
      }
    });

    it('마비된 채 문턱에 닿으면 마비가 풀리고, 새 모습에는 마비가 다시 듣는다', () => {
      const b = reach(1);
      brim(b);
      const ev = go(b, { mage: cast(swift(hero(b, 'mage')), 'shock', foe(b)), warrior: hit(foe(b)) });
      expect([marks(ev, 'stun'), foe(b).mob, has(foe(b), 'stun')]).toEqual([[foe(b).uid], FACES[2], false]);
      hero(b, 'mage').cooldown = {};
      const next = go(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
      expect([marks(next, 'stun'), used(next, foe(b)), prey(next, foe(b))]).toEqual([[foe(b).uid], [], []]);
    });

    it('우리에게 옮은 저주도 걷힌다', () => {
      const b = reach(nthOf('cursetiger'));
      const cursed = (): boolean[] => PARTY.map((c) => has(hero(b, c), 'hexed'));
      go(b, Object.fromEntries(PARTY.map((c) => [c, hit(foe(b))])));
      expect(cursed()).toEqual([true, true, true, true]);
      brim(b);
      const ev = go(b, { warrior: hit(foe(b)) });
      expect([turned(ev).length, cursed()]).toEqual([1, [false, false, false, false]]);
      expect(new Set(marks(ev, 'hexed', false))).toEqual(new Set(PARTY));
    });

    it('둔갑한 턴에는 때리지 않는다', () => {
      for (const seed of [7, 8, 9]) {
        for (let n = 1; n < LAST; n++) {
          const b = reach(n, open(PARTY, seed));
          Object.assign(brim(b), { stance: 'normal', plan: { kind: 'attack' } });
          // 문턱에 닿지 않은 같은 싸움에서는 때린다
          const same = structuredClone(b);
          const ev = go(b, { warrior: hit(foe(b)) });
          expect([turned(ev).length, used(ev, foe(b)), prey(ev, foe(b))], FACES[n]).toEqual([1, [], []]);
          expect(prey(go(same), foe(same)), FACES[n]).toHaveLength(1);
        }
      }
    });

    it('턴이 끝날 때 둔갑해도 다음 턴의 예고는 새 모습의 것이다', () => {
      const [flame, curse, clock, paper] = [rule('flametiger', 'blaze'), rule('cursetiger', 'hex'), rule('clocktiger', 'program'), rule('papertiger', 'boast')];
      const fits: Partial<Record<KingId, (u: Unit) => boolean>> = {
        flametiger: (u) => ['attack', ...Object.keys(flame.moves)].includes(plan(u)!),
        cursetiger: (u) => ['attack', ...Object.keys(curse.moves)].includes(plan(u)!),
        clocktiger: (u) => u.tell?.text === partAt(u, clock, 0)?.name && plan(u) === partAt(u, clock, 0)?.skill,
        papertiger: (u) => [...paper.real, ...paper.bluffs].includes(u.tell!.text),
        sangun: (u) => u.tell?.text === d.masks[0]!.says && plan(u) === d.masks[0]!.skill,
      };
      for (const seed of [7, 8, 9]) {
        const b = open(PARTY, seed);
        for (let n = 1; n <= LAST; n++) {
          if (n > 1) singe(b);
          const ev = go(b);
          expect([turned(ev).length, foe(b).mob, fits[FACES[n]!]!(foe(b))], `씨앗 ${seed}`).toEqual([1, FACES[n], true]);
        }
      }
    });

    it('무너진 채 문턱에 닿으면 바로 서서 새 모습으로 움직인다', () => {
      const b = reach(1);
      // 넷이 쉬면 불길이 커지는 것보다 빨리 꺼진다
      for (let i = 0; !has(foe(b), 'broken'); i++) {
        if (i > 9) throw new Error('불이 꺼지지 않는다');
        tame(b);
        turn(b);
      }
      expect([foe(b).mob, foe(b).tell?.text]).toEqual([FACES[1], rule('flametiger', 'blaze').down]);
      brim(b);
      const ev = go(b, { warrior: hit(foe(b)) });
      expect([turned(ev), has(foe(b), 'broken'), foe(b).form, foe(b).mem.gauge]).toEqual([[nameOf(2)], false, 0, rule('cursetiger', 'hex').layers]);
      expect(plan(foe(b))).not.toBe('idle');
    });
  });

  describe('새 모습의 눈금', () => {
    const body = (ev: BattleEvent[]): Unit => all(ev, 'become')[0]!.unit;

    it('자료에 적힌 칸이나 그 호랑이가 싸움을 시작할 때의 칸으로 시작한다', () => {
      const wants: Partial<Record<KingId, number>> = { cursetiger: rule('cursetiger', 'hex').layers, sangun: d.masks.length };
      for (const m of d.masks) if (m.gauge !== undefined) wants[m.id] = m.gauge;
      const b = open();
      for (let n = 1; n <= LAST; n++) {
        if (n > 1) brim(b);
        const u = body(poke(b));
        if (FACES[n] === 'clocktiger') expect(sheetOf(u, rule('clocktiger', 'program')).every((x) => x > 0)).toBe(true);
        else expect(u.mem.gauge, FACES[n]).toBe(wants[FACES[n]!]);
      }
    });

    it('불타는 호랑이가 되게 한 얼음은 불길을 끄지 않는다', () => {
      const b = open();
      const ev = go(b, { mage: cast(quick(hero(b, 'mage')), 'frost', foe(b)) });
      // 턴이 바뀌며 한 칸 커진 것만 있다
      expect([body(ev).mem.gauge, all(ev, 'gauge').map((e) => e.now)]).toEqual([d.masks[0]!.gauge, [d.masks[0]!.gauge! + 1]]);
    });

    it('저주에 걸린 호랑이가 되기 전에 때린 사람에게는 저주가 옮지 않고, 된 뒤에 때린 사람에게만 옮는다', () => {
      const b = reach(nthOf('cursetiger') - 1);
      const [r, w, m, u] = [swift(hero(b, 'rogue')), hero(b, 'warrior'), Object.assign(sure(hero(b, 'mage')), { spd: 3000 }), foe(b)];
      // 도적의 한 대로는 모자라고, 전사의 하늘베기까지 맞으면 문턱에 닿는다
      brim(b, Math.ceil((blow(b, r, u, 'normal') * r.atk * 1.1) / 1000));
      const ev = go(b, { rogue: hit(u), warrior: cast(w, 'skysplit', u), mage: hit(u) });
      expect(turned(ev)).toEqual([MOBS.cursetiger.name]);
      expect(b.line).toEqual(['rogue', 'warrior', 'mage', 'taoist']);
      expect([marks(ev, 'hexed'), foe(b).mem.gauge]).toEqual([[m.uid], rule('cursetiger', 'hex').layers - 1]);
    });

    it('기계 호랑이가 되게 한 큰 한 방은 차례표의 칸을 빼지 않고, 다음 턴에 첫 칸부터 움직인다', () => {
      const clock = rule('clocktiger', 'program');
      const b = reach(nthOf('clocktiger') - 1);
      foe(b).hp = Math.round(foe(b).maxHp * edge(1));
      // 급소베기는 반드시 치명타라 문턱까지 꼭 깎는다
      const ev = go(b, { rogue: cast(strong(hero(b, 'rogue')), 'vital', foe(b)), mage: does({ kind: 'item', item: 'wine', target: 'mage' }) });
      expect(turned(ev)).toEqual([MOBS.clocktiger.name]);
      expect([sheetOf(foe(b), clock).filter((x) => x > 0).length, stepOf(foe(b), clock)]).toEqual([clock.slots, 0]);
    });

    it('기계 호랑이로 둔갑한 턴에 맞은 것은 다음 턴에 맞은 것과 합치지 않는다', () => {
      const clock = rule('clocktiger', 'program');
      const jab = clock.pops * 0.7;
      const b = reach(nthOf('clocktiger') - 1);
      const r = Object.assign(sure(hero(b, 'rogue')), { spd: 3000 });
      const real = foe(stage({ heroes: ['rogue'], mobs: ['clocktiger'], boss: 'clocktiger', more: { deep: { level: foe(b).level, might: EVEN } } }));
      // 한 대로는 칸이 빠지지 않고, 두 대를 합치면 빠질 만큼이다
      r.atk = Math.round((real.maxHp * jab) / (blow(b, r, { ...real, stance: 'normal' }, 'normal') / 1000));
      brim(b);
      const first = damage(go(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) }), foe(b)).at(-1)!;
      expect([foe(b).mob, near(first / foe(b).maxHp, jab, 0.1)]).toEqual(['clocktiger', true]);
      foe(b).stance = 'normal';
      const second = damage(go(b, { rogue: hit(foe(b)) }), foe(b))[0]!;
      expect(near(second / foe(b).maxHp, jab, 0.1)).toBe(true);
      expect(sheetOf(foe(b), clock).filter((x) => x > 0)).toHaveLength(clock.slots);
    });

    it('종이 호랑이가 되게 한 불은 빳빳함을 줄이지 않는다', () => {
      const b = reach(nthOf('papertiger') - 1);
      brim(b);
      const ev = go(b, { mage: cast(swift(hero(b, 'mage')), 'ember', foe(b)) });
      expect([body(ev).mem.gauge, all(ev, 'gauge'), foe(b).mem.gauge]).toEqual([d.masks[3]!.gauge, [], d.masks[3]!.gauge]);
    });

    /** 규칙을 뺀 같은 몸에 견주어 몇 배로 때리는지 */
    const louder = (b: Battle): number => blow(b, foe(b), hero(b, 'warrior'), 'normal') / blow(b, { ...foe(b), mem: {} }, hero(b, 'warrior'), 'normal');

    it('종이 호랑이는 막대에 보이는 칸만큼만 더 아프게 때린다', () => {
      const b = reach(nthOf('papertiger'));
      expect(foe(b).mem.gauge).toBe(d.masks[3]!.gauge);
      expect(louder(b)).toBeCloseTo(1 + rule('papertiger', 'boast').firmer * d.masks[3]!.gauge!);
    });

    it('저주에 걸린 호랑이는 지고 있는 겹만큼 더 아프게 때린다', () => {
      const { layers, heavier } = rule('cursetiger', 'hex');
      expect(louder(reach(nthOf('cursetiger')))).toBeCloseTo(1 + heavier * layers);
    });
  });

  describe('밖에서 만난 호랑이와 견주기', () => {
    const face = ({ stance, form, plan: p, tell, mem }: Unit): string => JSON.stringify([stance, form, p, tell, mem.gauge]);
    /** 같은 예고로 서 있는 밖의 호랑이. 첫 예고는 운에 따라 다르므로 씨앗을 바꿔 가며 찾는다. waits는 눈금이 같아질 때까지 기다리는 턴이다 */
    const twin = (id: KingId, u: Unit, waits: number): Battle => {
      for (let seed = 1; seed < 3000; seed++) {
        const b = sturdy(stage({ heroes: PARTY, mobs: [id], boss: id, seed, more: { deep: { level: u.level, might: EVEN } } }));
        for (let i = 0; i < waits; i++) go(b);
        if (face(foe(b)) === face(u)) return b;
      }
      throw new Error(`같은 예고로 선 ${id}를 찾지 못했다`);
    };
    /** 네 직업이 여러 일을 섞어 한다 */
    const script = (b: Battle, i: number): Partial<Record<ClassId, Order>> => {
      const u = foe(b);
      const list: Partial<Record<ClassId, Order>>[] = [
        { warrior: hit(u), rogue: hit(u, 'first') },
        { warrior: REST, mage: cast(hero(b, 'mage'), 'frost', u) },
        { rogue: hit(u, 'assault'), taoist: hit(u, 'guard') },
        { warrior: hit(u, 'guard'), mage: cast(hero(b, 'mage'), 'thunder') },
        { mage: cast(hero(b, 'mage'), 'fire', u), taoist: REST },
        { warrior: REST, rogue: REST, mage: REST, taoist: REST },
      ];
      return list[i % list.length]!;
    };
    const shown = (ev: BattleEvent[]): BattleEvent[] => ev.filter((e) => e.t !== 'exp' && e.t !== 'momentum');

    for (const [i, id] of IDS.entries()) {
      it(`${MOBS[id].name}: 같은 예고에서 시작하면 여러 턴 동안 똑같이 움직인다`, () => {
        const become = (seed: number): Battle => {
          const b = open(PARTY, seed);
          for (let n = 1; n <= i + 1; n++) {
            if (n > 1) singe(b);
            go(b);
          }
          return b;
        };
        let mine = become(7);
        // 밖의 종이 호랑이는 한 번 척하고 난 뒤라, 이번에는 정말 덮치는 턴이어야 앞으로 이어지는 수까지 같다
        for (let seed = 8; seed < 40 && id === 'papertiger' && foe(mine).form > 0; seed++) mine = become(seed);
        expect(foe(mine).mob).toBe(id);
        // 불은 한 턴 만에 커지고, 종이는 척하는 턴에 아무도 겁내지 않아 풀이 죽으면 둔갑했을 때의 칸이 된다
        const other = twin(id, foe(mine), d.masks[i]!.gauge === undefined ? 0 : 1);
        for (const b of [mine, other]) {
          Object.assign(b, { rng: makeRng(5), momentum: 0 });
          for (const x of living(b, 'ally')) Object.assign(x, { hp: x.maxHp, mp: x.maxMp, status: {}, sting: {}, cooldown: {} });
        }
        expect(foe(other).maxHp).toBe(foe(mine).maxHp);
        foe(other).hp = foe(mine).hp;
        for (let t = 0; t < 12; t++) {
          expect(shown(go(mine, script(mine, t))), `${t + 1}턴`).toEqual(shown(go(other, script(other, t))));
          expect(foe(mine).mob).toBe(id);
        }
      });
    }
  });

  describe('이기고 진 기록', () => {
    const digger = (gate: number): Run => {
      const run = outfit(squad('warrior', 44), 6);
      run.loop = 1;
      run.tally['cave:gate'] = gate;
      return run;
    };
    const lead = (b: Battle): Unit => living(b, 'ally').find((x) => x.cls === 'warrior')!;
    const tigers = (run: Run, ...keys: string[]): number[] => keys.flatMap((key) => IDS.map((id) => count(run, `${key}:${id}`))).filter((n) => n > 0);
    /** 문턱마다 한 대씩 쳐서 이긴다. 지나온 모습을 돌려준다 */
    const win = (b: Battle): (string | undefined)[] => {
      const seen: (string | undefined)[] = [];
      sturdy(b);
      go(b);
      quick(lead(b));
      while (!b.over) {
        if (b.round > LAST + 1) throw new Error('싸움이 끝나지 않는다');
        seen.push(foe(b).mob);
        brim(b);
        go(b, { warrior: hit(foe(b)) });
      }
      return seen;
    };

    it('어느 모습에서 지든 산군에게 진 것으로 세고, 다시 붙으면 지친 만큼 모든 모습이 약해진다', () => {
      for (let n = 1; n < LAST; n++) {
        const run = enterCave(digger(40), 50);
        const g = run.field.groups[0]!;
        const b = reach(n, sturdy(openBattle(run, g, false)));
        const fresh = foe(b).maxHp;
        for (let i = 0; !b.over; i++) {
          if (i > 60) throw new Error('지지 않는다');
          for (const x of living(b, 'ally')) Object.assign(x, { hp: 1, arts: [], evade: 0 });
          turn(b);
        }
        expect([b.over, b.self, foe(b).mob], FACES[n]).toEqual(['lose', 'sangun', FACES[n]]);
        closeBattle(run, b, g);
        expect([lossesTo(run, 'sangun'), count(run, 'cave:lose'), count(run, 'meet:sangun')], FACES[n]).toEqual([1, 1, 1]);
        expect(tigers(run, 'lose', 'meet', 'kill'), FACES[n]).toEqual([]);
        expect(tiredOf(run, 'sangun')).toBeGreaterThan(0);
        const next = reach(n, sturdy(openBattle(run, g, false)));
        expect(near(foe(next).maxHp / fresh, 1 - tiredOf(run, 'sangun'), 0.001), FACES[n]).toBe(true);
      }
    });

    it('이기면 산군 하나만 이긴 것으로 세고, 노리개와 다음 문을 연다', () => {
      const run = enterCave(digger(40), 50);
      const g = run.field.groups[0]!;
      const b = openBattle(run, g, false);
      expect(win(b)).toEqual(FACES.slice(1));
      expect([b.over, b.slain, b.self, bossUnit(b)?.name]).toEqual(['win', ['sangun'], 'sangun', MOBS.sangun.name]);
      closeBattle(run, b, g);
      expect([count(run, 'kill:sangun'), count(run, 'meet:sangun'), count(run, 'cave:gate')]).toEqual([1, 1, 50]);
      expect([tigers(run, 'kill', 'meet'), run.charms]).toEqual([[], ['tigerclaw']]);
    });

    it('연습장에서도 산군 하나로 서서 차례로 둔갑한다', () => {
      const run = digger(50);
      const rivals = (): string[] => rivalsOf(run).filter((r) => FACES.some((id) => id === r.boss)).map((r) => r.name);
      expect(rivals()).toEqual([]);
      run.tally['kill:sangun'] = 1;
      expect(rivals()).toEqual([MOBS.sangun.name]);
      const b = openYard(run, rivalsOf(run).find((r) => r.boss === 'sangun')!, 3);
      const { level, tell } = foe(b);
      expect([tell?.text, win(b), b.over, foe(b).level]).toEqual([d.gaze, FACES.slice(1), 'win', level]);
    });

    it('굴의 다른 층에서 만난 네 호랑이는 둔갑하지 않고, 한 번에 쓰러진다', () => {
      for (const floor of [40, 60, 70, 80]) {
        const run = enterCave(digger(floor - 10), floor);
        const b = sturdy(openBattle(run, run.field.groups[0]!, false));
        const id = tigerAt(floor);
        const seen: BattleEvent[] = [];
        for (let n = 0; n < LAST; n++) {
          foe(b).hp = Math.round(foe(b).maxHp * (edge(n) - 0.01));
          seen.push(...go(b, { warrior: hit(foe(b)) }));
          expect([foe(b).mob, foe(b).name], `${floor}층`).toEqual([id, MOBS[id].name]);
        }
        expect([all(seen, 'become').length, said(seen).includes('둔갑')], `${floor}층`).toEqual([0, false]);
        foe(b).hp = foe(b).maxHp;
        strong(lead(b));
        go(b, { warrior: hit(foe(b)) });
        expect([b.over, b.slain], `${floor}층`).toEqual(['win', [id]]);
      }
    });
  });
});

describe('산군의 제 모습과 그림자', () => {
  const d = rule('sangun', 'guises');
  const [FIRE, CURSE, CLOCK, PAPER] = [0, 1, 2, 3] as const;
  const EACH = d.masks.map((_, i) => i);
  /** 반격 자세로 기다린다. 쉰 것도 막은 것도 아니라 어느 그림자의 답도 아니다(모두 그러면 종이만 벗겨진다) */
  const waits = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    // 저주 그림자의 울음에 겁먹으면 자세를 잡지 못해, 기다리지 않고 나서서 친다
    for (const x of living(b, 'ally')) delete x.status.fear;
    return turn(b, { ...Object.fromEntries(living(b, 'ally').map((x) => [x.cls!, hit(foe(b), 'counter')])), ...orders });
  };
  /** 머리 위의 말로 가려낸, 지금 두른 그림자. 없으면 -1 */
  const worn = (b: Battle): number => d.masks.findIndex((m) => m.says === foe(b).tell?.text);
  const left = (b: Battle): number => foe(b).mem.gauge!;
  const steel = (b: Battle): Unit => Object.assign(foe(b), { hp: 1_000_000, maxHp: 1_000_000, atk: 1, def: 0, evade: 0, crit: 0 });
  /** 네 모습을 차례로 넘겨 제 모습을 드러내게 한다. 첫 그림자를 막 두른 때다 */
  const bared = (heroes: ClassId[] = PARTY, seed = 7): Battle => {
    const b = hardy(stage({ heroes, mobs: ['sangun'], boss: 'sangun', seed }));
    const [first, u] = [hero(b, heroes[0]!), foe(b)];
    const { spd } = first;
    for (const x of living(b, 'ally')) Object.assign(x, { crit: 0, evade: 0 });
    quick(first);
    for (let i = 0; i <= d.masks.length; i++) {
      Object.assign(u, { evade: 0, ...(i > 0 && { hp: u.mem.brink! + 1 }) });
      waits(b, { [first.cls!]: hit(u, 'first') });
    }
    if (u.mob !== 'sangun' || worn(b) !== FIRE) throw new Error('제 모습이 아니다');
    first.spd = spd;
    for (const x of living(b, 'ally')) x.status = {};
    steel(b);
    return b;
  };
  /** 아무도 벗기지 않고 이 그림자를 두를 때까지 보낸다 */
  const wearing = (i: number, heroes: ClassId[] = PARTY, seed = 7): Battle => {
    const b = bared(heroes, seed);
    for (let n = 0; n < i; n++) waits(b);
    if (worn(b) !== i) throw new Error(`${d.masks[i]!.says}가 아니다`);
    return b;
  };
  const victim = (b: Battle): Unit => living(b, 'ally').find((x) => has(x, 'hexed'))!;
  const fresh = (u: Unit): Unit => Object.assign(u, { mp: u.maxMp, cooldown: {} });
  const spell = (b: Battle, cls: ClassId, skill: SkillId, stance?: StanceId): Order => cast(fresh(hero(b, cls)), skill, foe(b), 1, stance);
  /** 지금 두른 것을 저마다의 답으로 벗긴다. 주술사 혼자서도 된다 */
  const peel = (b: Battle): BattleEvent[] => {
    const i = worn(b);
    if (i === FIRE) return waits(b, { mage: spell(b, 'mage', 'frost') });
    if (i === CURSE) return waits(b, { [victim(b).cls!]: REST });
    if (i === CLOCK) return waits(b, { mage: spell(b, 'mage', 'thunder') });
    return waits(b);
  };
  /** 넷을 모두 벗긴다. 마지막 턴의 일을 돌려준다 */
  const stripAll = (b: Battle): BattleEvent[] => {
    let ev: BattleEvent[] = [];
    for (let n = 0; left(b) > 0; n++) {
      if (n > 20) throw new Error('다 벗겨지지 않는다');
      ev = worn(b) < 0 ? waits(b) : peel(b);
    }
    return ev;
  };
  const acts = (ev: BattleEvent[]): string[] => all(ev, 'act').map((e) => e.uid);

  it('막대는 남은 그림자의 수이고, 하나를 벗길 때마다 한 칸씩 준다', () => {
    const b = bared();
    expect(left(b)).toBe(d.masks.length);
    for (const i of EACH) {
      expect(worn(b), `${i}`).toBe(i);
      peel(b);
      expect(left(b), d.masks[i]!.says).toBe(d.masks.length - i - 1);
      if (left(b) > 0) waits(b);
    }
  });

  it('벗기지 못하면 다음 그림자로 넘어가고, 다 두르면 처음부터 다시 두른다', () => {
    for (const seed of [7, 8, 9]) {
      const b = bared(PARTY, seed);
      const seen: number[] = [];
      for (let n = 0; n < EACH.length * 2 + 1; n++) {
        seen.push(worn(b));
        // 겁낸 사람이 하나 있으면 종이 그림자도 벗겨지지 않는다
        waits(b, { warrior: hit(foe(b), 'guard') });
      }
      expect([seen, left(b)], `씨앗 ${seed}`).toEqual([[...EACH, ...EACH, FIRE], d.masks.length]);
    }
  });

  it('그림자마다 모습이 다르다', () => {
    const b = bared();
    const looks = new Set([0]);
    for (const _ of EACH) {
      looks.add(foe(b).form);
      waits(b, { warrior: hit(foe(b), 'guard') });
    }
    expect(looks.size).toBe(EACH.length + 1);
  });

  it.each(['normal', 'guard', 'counter'] as const)('그림자를 두른 턴에는 가장 느린 사람이 이 자세로 쉬어도 그보다 늦게 움직인다: %s', (stance) => {
    for (const seed of [7, 8, 9]) {
      const b = wearing(CLOCK, PARTY, seed);
      for (const x of living(b, 'ally')) x.spd = 1;
      const ev = waits(b, Object.fromEntries(PARTY.map((c) => [c, does({ kind: 'rest' }, stance)])));
      expect([acts(ev).length, acts(ev).at(-1)], `씨앗 ${seed}`).toEqual([PARTY.length + 1, foe(b).uid]);
    }
  });

  it.each(['normal', 'counter'] as const)('느려진 사람이 있어도 그림자를 두른 턴에는 맨 나중에 움직인다: %s', (stance) => {
    for (const seed of [7, 8, 9]) {
      const b = wearing(CLOCK, PARTY, seed);
      Object.assign(hero(b, 'rogue'), { spd: 1, status: { frost: 3 } });
      const ev = waits(b, { rogue: does({ kind: 'rest' }, stance) });
      expect(acts(ev).at(-1), `씨앗 ${seed}`).toBe(foe(b).uid);
    }
  });

  it('느려진 사람이 쉬어서 끈 것도 불 그림자에 센다', () => {
    const b = bared();
    Object.assign(hero(b, 'rogue'), { spd: 1, status: { frost: 3 } });
    waits(b, { rogue: REST, taoist: REST });
    expect(left(b)).toBe(d.masks.length - 1);
  });

  it('산군이 얼어 느려져도 그림자를 두른 턴에는 맨 나중에 한 번만 움직인다', () => {
    const b = wearing(CLOCK);
    for (const x of living(b, 'ally')) x.spd = 1;
    foe(b).status.frost = 3;
    const ev = waits(b, { warrior: does({ kind: 'rest' }, 'counter'), rogue: REST });
    expect(acts(ev).filter((x) => x === foe(b).uid)).toHaveLength(1);
    expect(acts(ev).at(-1)).toBe(foe(b).uid);
  });

  it.each(EACH)('벗기지 못하면 그 호랑이의 기술로 모두를 제 힘만큼 때린다: %i', (i) => {
    const { skill } = d.masks[i]!;
    const b = wearing(i);
    const u = Object.assign(foe(b), { atk: 1_000 });
    const front = MOB_SKILLS[skill].reach === 'front';
    const marked = living(b, 'ally').filter((x) => !front || x.row === 0);
    const orders = { warrior: hit(u, 'guard') };
    hero(b, 'warrior').stance = 'guard';
    for (const x of marked) if (x.cls !== 'warrior') x.stance = 'counter';
    const want = marked.map((x) => plainDamage(b, u, x, u.atk * MOB_SKILLS[skill].power, { kind: 'skill' }));
    const ev = waits(b, orders);
    expect([used(ev, u), prey(ev, u).sort()]).toEqual([[skill], marked.map((x) => x.uid).sort()]);
    expect(marked.map((x, n) => near(damage(ev, x, 'skill')[0]!, want[n]!, 0.09))).toEqual(marked.map(() => true));
  });

  it('그 호랑이의 기술에 딸린 상태도 건다', () => {
    for (const i of EACH) {
      const { gives } = MOB_SKILLS[d.masks[i]!.skill];
      if (!gives) continue;
      let hits = 0;
      for (let seed = 1; seed <= 12; seed++) {
        const b = wearing(i, PARTY, seed);
        hits += marks(waits(b, { warrior: hit(foe(b), 'guard') }), gives.status).length;
      }
      expect(hits, d.masks[i]!.says).toBeGreaterThan(0);
    }
  });

  describe('불 그림자', () => {
    const ways: [string, boolean, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['한 사람만 쉰다', false, () => ({ rogue: REST })],
      ['두 사람이 쉰다', true, () => ({ rogue: REST, taoist: REST })],
      ['얼음 기술 하나', true, (b) => ({ mage: spell(b, 'mage', 'frost') })],
      ['얼음 기술과 쉬기', true, (b) => ({ mage: spell(b, 'mage', 'frost'), rogue: REST })],
      ['불 기술과 쉬기 하나', false, (b) => ({ mage: spell(b, 'mage', 'fire'), rogue: REST })],
      ['번개 기술', false, (b) => ({ mage: spell(b, 'mage', 'thunder') })],
      ['수비 자세 둘', false, (b) => ({ warrior: hit(foe(b), 'guard'), rogue: hit(foe(b), 'guard') })],
    ];
    it.each(ways)('%s: 벗겨지는지 %s', (_, off, orders) => {
      for (const seed of [7, 8, 9]) {
        const b = wearing(FIRE, PARTY, seed);
        const ev = waits(b, orders(b));
        expect([left(b), used(ev, foe(b))], `씨앗 ${seed}`).toEqual([d.masks.length - Number(off), off ? [] : [d.masks[FIRE]!.skill]]);
      }
    });

    it('넷이 모두 쉬거나 분신이 얼음을 한 번 더 써도 하나만 벗겨진다', () => {
      const b = bared();
      turn(b);
      const c = bared();
      hero(c, 'mage').status.echo = 3;
      const ev = waits(c, { mage: spell(c, 'mage', 'frost') });
      expect([left(b), left(c), damage(ev, foe(c)).length]).toEqual([3, 3, 2]);
    });

    it('굳어서 쉬지 못한 사람은 끈 것으로 치지 않는다', () => {
      const b = bared();
      hero(b, 'rogue').status.stun = 1;
      waits(b, { rogue: REST, taoist: REST });
      expect(left(b)).toBe(d.masks.length);
    });

    it('하나 모자라게 끈 것은 다음에 불 그림자를 두를 때까지 이어지지 않는다', () => {
      const b = bared();
      for (let n = 0; n < EACH.length; n++) waits(b, { warrior: hit(foe(b), 'guard'), ...(n === 0 && { rogue: REST }) });
      expect(worn(b)).toBe(FIRE);
      waits(b, { rogue: REST });
      expect(left(b)).toBe(d.masks.length);
    });
  });

  describe('저주 그림자', () => {
    it('두를 때 한 사람에게만 한 겹 걸고, 예고가 그 사람을 가리킨다', () => {
      const seen = new Set<string>();
      for (let seed = 1; seed <= 12; seed++) {
        const b = wearing(CURSE, PARTY, seed);
        const who = living(b, 'ally').filter((x) => has(x, 'hexed'));
        expect([who.length, foe(b).tell?.target], `씨앗 ${seed}`).toEqual([1, who[0]!.uid]);
        seen.add(who[0]!.uid);
      }
      expect(seen.size).toBeGreaterThan(1);
    });

    it('호령한 사람이 있으면 그 사람에게, 숨은 사람은 빼고 건다', () => {
      for (let seed = 1; seed <= 8; seed++) {
        const b = bared(PARTY, seed);
        waits(b, { warrior: cast(fresh(hero(b, 'warrior')), 'roar') });
        const c = bared(['warrior', 'rogue'], seed);
        hero(c, 'warrior').status.hide = 3;
        waits(c);
        expect([worn(b), victim(b).uid, worn(c), victim(c).uid], `씨앗 ${seed}`).toEqual([CURSE, 'warrior', CURSE, 'rogue']);
      }
    });

    it('모두 숨어 있어도 한 사람에게는 걸고, 그 사람이 쉬면 벗겨진다', () => {
      const b = bared();
      for (const x of living(b, 'ally')) x.status.hide = 3;
      waits(b);
      expect([worn(b), living(b, 'ally').filter((x) => has(x, 'hexed')).length, foe(b).tell?.target]).toEqual([CURSE, 1, victim(b).uid]);
      waits(b, { [victim(b).cls!]: REST });
      expect(left(b)).toBe(d.masks.length - 1);
    });

    const cures: [string, boolean, (b: Battle, who: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['그 사람이 쉰다', true, (_, who) => ({ [who.cls!]: REST })],
      ['다른 사람이 모두 쉰다', false, (_, who) => Object.fromEntries(PARTY.filter((c) => c !== who.cls).map((c) => [c, REST]))],
      ['정화', true, (b) => ({ taoist: spell(b, 'taoist', 'purify') })],
      ['그 사람에게 부적', true, (_, who) => ({ warrior: does({ kind: 'item', item: 'talisman', target: who.uid }) })],
      ['다른 사람에게 부적', false, (_, who) => ({ warrior: does({ kind: 'item', item: 'talisman', target: PARTY.find((c) => c !== who.cls)! }) })],
      ['명줄잇기', true, (b) => ((b.momentum = 100), { rogue: does({ kind: 'combo', combo: 'lifeline', mate: 'taoist' }) })],
      ['축원', false, (b, who) => ({ taoist: cast(fresh(hero(b, 'taoist')), 'heal', who) })],
      ['금강불괴', false, (b) => ({ taoist: cast(fresh(hero(b, 'taoist')), 'vajra') })],
      ['그 사람이 수비 자세로 친다', false, (b, who) => ({ [who.cls!]: hit(foe(b), 'guard') })],
    ];
    it.each(cures)('%s: 벗겨지는지 %s', (_, off, orders) => {
      for (const seed of [2, 3, 4, 7]) {
        const b = wearing(CURSE, PARTY, seed);
        const ev = waits(b, orders(b, victim(b)));
        expect([left(b), used(ev, foe(b))], `씨앗 ${seed}`).toEqual([d.masks.length - Number(off), off ? [] : [d.masks[CURSE]!.skill]]);
      }
    });

    it('벗기지 못해도 턴이 끝나면 저주가 걷히고, 여러 번 두르는 동안 겹이 쌓이거나 홀리지 않는다', () => {
      // 혼자면 늘 같은 사람이 저주를 진다
      const b = bared(['warrior']);
      const ev: BattleEvent[] = [];
      for (let n = 0; n < EACH.length * 5; n++) {
        ev.push(...waits(b, { warrior: hit(foe(b), 'guard') }));
        expect(has(hero(b, 'warrior'), 'hexed'), `${n + 1}턴`).toBe(worn(b) === CURSE);
      }
      expect(all(ev, 'status').filter((e) => e.status === 'hexed' && e.on).map((e) => e.n)).toEqual([1, 1, 1, 1, 1]);
      expect(marks(ev, 'charm')).toEqual([]);
    });
  });

  describe('태엽 그림자', () => {
    /** 보통 자세의 기본 공격 하나로 이만큼의 몫을 깎는 몸집. 셋이 똑같이 때리게 해 둔다 */
    const sized = (b: Battle, blows: number): Unit => {
      for (const x of living(b, 'ally')) {
        x.atk = 1_000;
        // 저주 그림자에게 겁을 먹은 채면 몸집을 약하게 잰다
        delete x.status.fear;
      }
      const hp = (blow(b, hero(b, 'warrior'), foe(b), 'normal') * blows) / d.jams;
      return Object.assign(foe(b), { hp, maxHp: hp });
    };

    it('한 사람으로는 모자라도 모두가 한 턴에 깎은 것을 더해 닿으면 벗겨진다', () => {
      for (const seed of [7, 8, 9]) {
        const [one, two] = [wearing(CLOCK, PARTY, seed), wearing(CLOCK, PARTY, seed)];
        for (const b of [one, two]) sized(b, 1.5);
        waits(one, { warrior: hit(foe(one)) });
        const ev = waits(two, { warrior: hit(foe(two)), rogue: hit(foe(two)) });
        expect([left(one), left(two), used(ev, foe(two))], `씨앗 ${seed}`).toEqual([4, 3, []]);
      }
    });

    it('이어서 때린 것도 모두 더한다', () => {
      const b = wearing(CLOCK, ['warrior']);
      const u = sized(b, 1);
      const w = fresh(hero(b, 'warrior'));
      const swing = blow(b, w, u, 'normal') * STATUSES.double.by;
      Object.assign(u, { hp: (swing * 2.5) / d.jams, maxHp: (swing * 2.5) / d.jams });
      const ev = waits(b, { warrior: cast(w, 'double', u) });
      expect([damage(ev, u).length, left(b)]).toEqual([STATUSES.double.hits, 3]);
    });

    it('문턱에 꼭 닿으면 벗겨지고, 하나 모자라면 벗겨지지 않는다', () => {
      const b = wearing(CLOCK, ['warrior']);
      const probe = structuredClone(b);
      const dealt = damage(waits(probe, { warrior: hit(foe(probe)) }), foe(probe))[0]!;
      const after = (most: number): number => {
        const c = structuredClone(b);
        Object.assign(foe(c), { hp: most, maxHp: most });
        const ev = waits(c, { warrior: hit(foe(c)) });
        expect(damage(ev, foe(c))[0]).toBe(dealt);
        return left(c);
      };
      expect([after(Math.floor(dealt / d.jams)), after(Math.floor((dealt + 1) / d.jams))]).toEqual([3, 4]);
    });

    it('앞 턴에 크게 깎은 것은 세지 않는다', () => {
      const b = wearing(CURSE);
      sized(b, 0.5);
      waits(b, { warrior: hit(foe(b)) });
      expect(worn(b)).toBe(CLOCK);
      waits(b);
      expect(left(b)).toBe(d.masks.length);
    });

    const bolts: [string, boolean, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['벼락', true, (b) => ({ mage: spell(b, 'mage', 'thunder') })],
      ['천벌', true, (b) => ({ taoist: spell(b, 'taoist', 'judge') })],
      ['천둥기도', true, (b) => ((b.momentum = 100), { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist', target: foe(b).uid }) })],
      ['화염부', false, (b) => ({ mage: spell(b, 'mage', 'fire') })],
      ['불칼', false, (b) => ((b.momentum = 100), { warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: foe(b).uid }) })],
      ['모두 쉰다', false, () => ({ warrior: REST, rogue: REST, mage: REST, taoist: REST })],
    ];
    it.each(bolts)('조금만 깎아도 번개로 치면 벗겨진다. %s: %s', (_, off, orders) => {
      const b = wearing(CLOCK);
      const u = foe(b);
      Object.assign(u, { hp: 1e9, maxHp: 1e9 });
      const ev = waits(b, orders(b));
      expect(sum(damage(ev, u))).toBeLessThan(u.maxHp * d.jams);
      expect([left(b), used(ev, u)]).toEqual([d.masks.length - Number(off), off ? [] : [d.masks[CLOCK]!.skill]]);
    });

    it('피해가 없는 마비로는 벗겨지지 않는다. 그 턴은 굳어서 쉬고 다음 그림자로 넘어간다', () => {
      const b = wearing(CLOCK);
      const ev = waits(b, { mage: spell(b, 'mage', 'shock') });
      expect([marks(ev, 'stun'), used(ev, foe(b)), left(b), worn(b)]).toEqual([[foe(b).uid], [], 4, PAPER]);
    });

    it.each(['burn', 'poison'] as const)('턴이 끝날 때의 %s로 크게 깎이는 것은 이미 늦다', (s) => {
      const b = wearing(CLOCK);
      const u = foe(b);
      Object.assign(u, { status: { [s]: 2 }, sting: { [s]: u.maxHp * d.jams * 2 } });
      const ev = waits(b);
      expect(sum(damage(ev, u, s))).toBeGreaterThan(u.maxHp * d.jams);
      expect([used(ev, u), left(b), worn(b)]).toEqual([[d.masks[CLOCK]!.skill], 4, PAPER]);
    });

    it('턴이 끝날 때 떨어지는 별똥별로 크게 깎이는 것도 이미 늦다', () => {
      const b = wearing(CURSE);
      const u = foe(b);
      waits(b, { mage: spell(b, 'mage', 'meteor') });
      Object.assign(u, { hp: 5_000, maxHp: 5_000 });
      const ev = waits(b);
      expect(sum(damage(ev, u))).toBeGreaterThan(u.maxHp * d.jams);
      expect([used(ev, u), left(b), worn(b)]).toEqual([[d.masks[CLOCK]!.skill], 4, PAPER]);
    });
  });

  describe('종이 그림자', () => {
    const nerves: [string, boolean, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['모두 친다', true, (b) => ({ warrior: hit(foe(b)), rogue: hit(foe(b), 'first'), mage: spell(b, 'mage', 'fire'), taoist: hit(foe(b), 'assault') })],
      ['모두 반격 자세로 기다린다', true, () => ({})],
      ['한 사람이 고기를 먹는다', true, () => ({ warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) })],
      ['한 사람이 수비 자세로 친다', false, (b) => ({ warrior: hit(foe(b), 'guard') })],
      ['한 사람이 쉰다', false, () => ({ taoist: REST })],
      ['한 사람이 반격 자세로 쉰다', false, () => ({ taoist: does({ kind: 'rest' }, 'counter') })],
      ['숨은 사람이 쉰다', false, (b) => ((hero(b, 'rogue').status.hide = 2), { rogue: REST })],
      ['숨은 사람이 친다', true, (b) => ((hero(b, 'rogue').status.hide = 2), { rogue: hit(foe(b)) })],
      ['굳은 사람이 쉬려 했다', true, (b) => ((hero(b, 'rogue').status.stun = 1), { rogue: REST })],
      ['굳은 사람이 막으려 했다', true, (b) => ((hero(b, 'rogue').status.stun = 1), { rogue: hit(foe(b), 'guard') })],
      ['철옹성', true, (b) => ((b.momentum = 100), { warrior: does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' }) })],
    ];
    it.each(nerves)('%s: 벗겨지는지 %s', (_, off, orders) => {
      for (const seed of [7, 8, 9]) {
        const b = wearing(PAPER, PARTY, seed);
        const ev = waits(b, orders(b));
        expect([left(b), used(ev, foe(b))], `씨앗 ${seed}`).toEqual([d.masks.length - Number(off), off ? [] : [d.masks[PAPER]!.skill]]);
      }
    });

    it('느려진 사람이 맨 나중에 쉬어도 겁낸 것이다', () => {
      const b = wearing(PAPER);
      Object.assign(hero(b, 'rogue'), { spd: 1, status: { frost: 3 } });
      waits(b, { rogue: REST });
      expect(left(b)).toBe(d.masks.length);
    });

    it.each([[true, {}], [false, { rogue: REST }]] as [boolean, Partial<Record<ClassId, Order>>][])('산군이 굳어 제 차례를 거른 턴에도 가린다: 벗겨지는지 %s', (off, orders) => {
      const b = wearing(PAPER);
      const ev = waits(b, { mage: spell(b, 'mage', 'shock'), ...orders });
      expect([marks(ev, 'stun'), used(ev, foe(b)), left(b)]).toEqual([[foe(b).uid], [], d.masks.length - Number(off)]);
    });

    it('쓰러진 사람이 잡고 있던 자세는 보지 않는다', () => {
      const b = wearing(PAPER);
      Object.assign(hero(b, 'rogue'), { hp: 0, stance: 'guard' });
      waits(b);
      expect(left(b)).toBe(d.masks.length - 1);
    });
  });

  it.each(EACH)('벗긴 턴에는 맨몸이 되어 아무것도 하지 않고, 다음 턴에는 그림자 없이 제 기술이나 기본 공격으로 친다: %i', (i) => {
    const seen = new Set<string>();
    for (let seed = 1; seed <= 12; seed++) {
      const b = wearing(i, PARTY, seed);
      const u = foe(b);
      const ev = peel(b);
      expect([forms(ev, u), used(ev, u), prey(ev, u), worn(b), u.tell], `씨앗 ${seed}`).toEqual([[0], [], [], -1, null]);
      const next = waits(b);
      const done = used(next, u)[0] ?? 'attack';
      expect(prey(next, u).length, `씨앗 ${seed}`).toBeGreaterThan(0);
      seen.add(done);
    }
    const mine = ['attack', ...Object.keys(d.moves)];
    expect([...seen].every((x) => mine.includes(x))).toBe(true);
    expect(seen.size).toBeGreaterThan(1);
  });

  it('그림자 없이 치는 턴에는 제 빠르기대로 움직인다', () => {
    for (const seed of [7, 8, 9]) {
      const b = bared(PARTY, seed);
      peel(b);
      // 불을 끄느라 뿌린 서릿발에 몸이 굳어 있으면 어차피 늦다
      foe(b).status = {};
      for (const x of living(b, 'ally')) x.spd = 1;
      const ev = turn(b);
      expect([acts(ev).length, acts(ev)[0]], `씨앗 ${seed}`).toEqual([PARTY.length + 1, foe(b).uid]);
    }
  });

  it('제 기술로 친 다음에는 남은 그림자만 이어서 두른다', () => {
    const b = wearing(CURSE);
    peel(b);
    const seen: number[] = [];
    for (let n = 0; n < 6; n++) {
      waits(b, { warrior: hit(foe(b), 'guard') });
      seen.push(worn(b));
    }
    expect([seen, left(b)]).toEqual([[CLOCK, PAPER, FIRE, CLOCK, PAPER, FIRE], 3]);
  });

  it('넷을 다 벗기면 정한 턴만큼 주저앉아 무너지고, 일어나면 네 그림자를 다시 두른다', () => {
    for (const seed of [7, 8, 9]) {
      const b = bared(PARTY, seed);
      const u = foe(b);
      const last = stripAll(b);
      expect([marks(last, 'broken'), forms(last, u), used(last, u)], `씨앗 ${seed}`).toEqual([[u.uid], [1], []]);
      for (let n = 0; n < d.sits; n++) {
        expect([u.form, u.tell?.text, has(u, 'broken'), left(b)], `씨앗 ${seed}, ${n + 1}턴`).toEqual([1, d.down, true, 0]);
        const ev = waits(b);
        expect([used(ev, u), prey(ev, u)]).toEqual([[], []]);
      }
      expect([has(u, 'broken'), left(b)], `씨앗 ${seed}`).toEqual([false, d.masks.length]);
      const seen: number[] = [];
      for (const _ of EACH) {
        seen.push(worn(b));
        waits(b, { warrior: hit(u, 'guard') });
      }
      expect(seen.sort(), `씨앗 ${seed}`).toEqual(EACH);
    }
  });

  it('주저앉아 있는 턴마다 무너진 만큼 더 아프게 맞는다', () => {
    const b = bared();
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const before = blow(b, w, u, 'normal');
    stripAll(b);
    const full = before * STATUSES.broken.takes;
    for (let n = 0; n < d.sits; n++) {
      expect(blow(b, w, u, 'normal'), `${n + 1}턴`).toBeCloseTo(full);
      expect(near(damage(waits(b, { warrior: hit(u) }), u)[0]!, (full * w.atk) / 1_000, 0.09)).toBe(true);
    }
    expect(blow(b, w, u, 'normal')).toBeCloseTo(before);
  });

  it('주저앉아 있는 동안에만 범 발톱이 듣는다', () => {
    const b = bared();
    const [w, u] = [hero(b, 'warrior'), foe(b)];
    const gain = (): number => blow(b, { ...w, charm: 'tigerclaw' }, u) / blow(b, { ...w, charm: null }, u);
    expect(gain()).toBeCloseTo(1);
    stripAll(b);
    for (let n = 0; n < d.sits; n++) {
      expect(gain(), `${n + 1}턴`).toBeCloseTo(1 + CHARMS.tigerclaw.mauls!);
      waits(b);
    }
    expect(gain()).toBeCloseTo(1);
  });

  it('마지막 그림자를 벗긴 뒤에 치는 사람부터 더 아프게 때린다', () => {
    const b = bared();
    const u = foe(b);
    for (const _ of [FIRE, CURSE]) {
      peel(b);
      waits(b);
    }
    // 종이를 태엽보다 먼저 벗겨, 턴 도중에 벗길 수 있는 태엽을 남긴다
    waits(b, { warrior: hit(u, 'guard') });
    peel(b);
    waits(b, { warrior: hit(u, 'guard') });
    expect([left(b), worn(b)]).toEqual([1, CLOCK]);
    const w = hero(b, 'warrior');
    const plain = (blow(b, w, u, 'normal') * w.atk) / 1_000;
    quick(hero(b, 'mage'));
    const ev = waits(b, { mage: spell(b, 'mage', 'thunder'), warrior: hit(u) });
    expect(near(damage(ev, u, 'hit')[0]!, plain * STATUSES.broken.takes, 0.09)).toBe(true);
  });

  it('마비된 턴에도 답을 하면 벗겨지고, 다음 턴에는 제 기술로 친다', () => {
    const b = bared();
    const ev = waits(b, { mage: spell(b, 'mage', 'shock'), rogue: REST, taoist: REST });
    expect([marks(ev, 'stun'), left(b), worn(b), foe(b).form]).toEqual([[foe(b).uid], 3, -1, 0]);
    const next = waits(b);
    expect(prey(next, foe(b)).length).toBeGreaterThan(0);
    expect(worn(b)).toBe(CURSE);
  });

  it('맨몸으로 치려던 턴에 마비되면 그 턴만 쉬고 다음 그림자를 두른다', () => {
    const b = bared();
    peel(b);
    const ev = waits(b, { mage: spell(b, 'mage', 'shock') });
    expect([prey(ev, foe(b)), worn(b), left(b)]).toEqual([[], CURSE, 3]);
  });

  it('천벌로 무너져도 번개로 벗기는 태엽이 아니면 그림자는 그대로다', () => {
    const b = bared();
    const ev = waits(b, { taoist: spell(b, 'taoist', 'judge') });
    expect([marks(ev, 'broken'), used(ev, foe(b)), left(b), worn(b)]).toEqual([[foe(b).uid], [d.masks[FIRE]!.skill], 4, CURSE]);
  });

  it('무너져 있을 때 마지막 그림자를 벗겨도 주저앉는 턴은 그대로다', () => {
    const b = bared();
    const u = foe(b);
    for (const _ of [FIRE, CURSE, CLOCK]) {
      peel(b);
      waits(b);
    }
    expect([left(b), worn(b)]).toEqual([1, PAPER]);
    const ev = waits(b, { taoist: spell(b, 'taoist', 'judge') });
    expect([marks(ev, 'broken').length, left(b)]).toEqual([2, 0]);
    let rests = 0;
    for (; u.form === 1; rests++) waits(b);
    expect([rests, has(u, 'broken')]).toEqual([d.sits, false]);
  });

  it('벗길 만한 한 방에 쓰러지면 그림자가 벗겨졌다고 하지 않고 이긴다', () => {
    const b = wearing(CLOCK);
    const u = Object.assign(foe(b), { hp: 1 });
    const ev = waits(b, { mage: spell(b, 'mage', 'thunder') });
    expect([fell(ev, u), b.over, all(ev, 'gauge'), said(ev).includes('벗겨졌다')]).toEqual([true, 'win', [], false]);
  });

  it('주술사 혼자 남아도 넷을 모두 벗긴다', () => {
    const b = bared(['mage']);
    expect(marks(stripAll(b), 'broken')).toEqual([foe(b).uid]);
  });

  it('네 사람 가운데 셋이 쓰러져도 저주와 종이 그림자는 혼자 벗긴다', () => {
    for (const i of [CURSE, PAPER]) {
      const b = bared();
      for (const c of PARTY.slice(1)) Object.assign(hero(b, c), { hp: 0, status: {} });
      for (let n = 0; n < i; n++) waits(b);
      peel(b);
      expect([worn(b), left(b)], d.masks[i]!.says).toEqual([-1, 3]);
    }
  });
});

describe('범 발톱', () => {
  const { mauls } = CHARMS.tigerclaw;
  const MORE = 1 + mauls!;
  const facing = (charm: CharmId | null, broken = true, heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, ['clawdino']));
    for (const x of living(b, 'ally')) x.charm = charm;
    if (broken) foe(b).status.broken = 9;
    freeze(b);
    return b;
  };

  it('무너진 적을 정한 몫만큼 더 아프게 때리고, 무너지지 않은 적은 그대로 때린다', () => {
    const power = (charm: CharmId | null, broken: boolean, s: StanceId): number => ((b) => blow(b, hero(b, 'warrior'), foe(b), s))(facing(charm, broken));
    for (const s of ['normal', 'assault', 'guard', 'first'] as const) {
      expect(power('tigerclaw', true, s) / power(null, true, s), s).toBeCloseTo(MORE);
      expect(power('tigerclaw', false, s) / power(null, false, s), s).toBeCloseTo(1);
    }
  });

  it('쇠약하거나 굳거나 느려진 것은 무너진 것이 아니다', () => {
    const power = (charm: CharmId | null): number => {
      const b = facing(charm, false);
      Object.assign(foe(b).status, { curse: 3, stun: 3, frost: 3, burn: 3 });
      return blow(b, hero(b, 'rogue'), foe(b));
    };
    expect(power('tigerclaw')).toBeCloseTo(power(null));
  });

  const ways: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
    ['기본 공격', (b) => ({ warrior: hit(foe(b)) })],
    ['연타', (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)) })],
    ['월영보', (b) => ({ rogue: cast(hero(b, 'rogue'), 'backstab', foe(b)) })],
    ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder', foe(b)) })],
    ['천벌', (b) => ({ taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) })],
    ['십자베기', (b) => ((b.momentum = 100), { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) })],
  ];
  it.each(ways)('예상 피해에도 똑같이 보태고, 실제로도 그만큼 들어간다: %s', (_, orders) => {
    const run = (charm: CharmId | null, broken: boolean): { told: number; dealt: number } => {
      const b = facing(charm, broken);
      const mine = orders(b);
      const [cls, order] = Object.entries(mine)[0]! as [ClassId, Order];
      const told = forecast(b, hero(b, cls), order)!;
      const idle = Object.fromEntries(PARTY.map((c) => [c, hit(foe(b), 'counter')]));
      return { told, dealt: sum(damage(still(b, { ...idle, ...mine }), foe(b))) };
    };
    const [worn, plain, sound, bare] = [run('tigerclaw', true), run(null, true), run('tigerclaw', false), run(null, false)];
    expect(near(worn.told / plain.told, MORE, 0.01)).toBe(true);
    // 씨앗이 같아 운도 같다
    expect(near(worn.dealt / plain.dealt, MORE, 0.01)).toBe(true);
    expect(near(worn.dealt, worn.told, 0.09)).toBe(true);
    expect([sound.told, sound.dealt]).toEqual([bare.told, bare.dealt]);
  });

  it('천벌로 막 무너뜨린 적은 그다음 사람부터 더 아프게 때린다', () => {
    const run = (charm: CharmId | null): number[] => {
      const b = facing(charm, false, ['warrior', 'taoist']);
      quick(hero(b, 'taoist'));
      return damage(still(b, { taoist: cast(hero(b, 'taoist'), 'judge', foe(b)), warrior: hit(foe(b)) }), foe(b));
    };
    const [worn, plain] = [run('tigerclaw'), run(null)];
    expect(worn[0]).toBe(plain[0]);
    expect(near(worn[1]! / plain[1]!, MORE, 0.01)).toBe(true);
  });

  it('무너진 적에게 떨어지는 별똥별에도 듣는다', () => {
    const run = (charm: CharmId | null): number => {
      const b = facing(charm, true, ['mage']);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return sum(damage(still(b), foe(b)));
    };
    expect(near(run('tigerclaw') / run(null), MORE, 0.01)).toBe(true);
  });

  it('단 사람이 때릴 때만 듣는다', () => {
    const b = facing(null);
    hero(b, 'warrior').charm = 'tigerclaw';
    const [w, r] = [hero(b, 'warrior'), hero(b, 'rogue')];
    const before = facing(null);
    expect([blow(b, w, foe(b)) / blow(before, hero(before, 'warrior'), foe(before)), blow(b, r, foe(b)) / blow(before, hero(before, 'rogue'), foe(before))].map((x) => Math.round(x * 100) / 100)).toEqual([MORE, 1]);
  });

  it('설명에 정한 몫을 적는다', () => {
    expect(CHARMS.tigerclaw.desc).toContain(`${Math.round(mauls! * 100)}%`);
  });
});
