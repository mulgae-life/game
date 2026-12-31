import { describe, expect, it } from 'vitest';
import { FULL, blockedBy, canAct, has, living, resolveRound, skillTargets, talisman } from '../src/core/battle';
import { chooseOrders } from '../src/core/ai';
import { rouse } from '../src/core/battle/damage';
import { makeHero, planOf, statsOf, wayFlag } from '../src/core/party';
import { newRun, type Run } from '../src/core/run';
import { Ledger, openYard, rivalsOf, type Drill, type Rival } from '../src/core/yard';
import { CLASS_IDS, RANK_LEVELS } from '../src/data/classes';
import { BOSS_IDS, KING_IDS, MOBS } from '../src/data/mobs';
import { DUMMIES } from '../src/data/yard';
import type { Avalanche, Stars } from '../src/data/kings';
import type { Battle, BattleEvent, ClassId, KingId, Order, Rank, Unit } from '../src/core/types';
import { REST, all, does, hit } from './kit';

/** 그 레벨의 일행이 지금까지 만난 주인을 모두 이긴 판 */
function runAt(level: number, party: ClassId[] = CLASS_IDS, build = 0): Run {
  const run = newRun(party[0]!, 1);
  run.party = party.map((c, i) => {
    const h = makeHero(c, i === 0 ? 'me' : `mate-${c}`, level);
    h.rank = RANK_LEVELS.filter((lv) => level >= lv).length as Rank;
    h.slots = planOf(c, level, build);
    return h;
  });
  run.beaten = BOSS_IDS.filter((b) => MOBS[b].level <= level);
  return run;
}

/** 동료의 판단으로 끝까지 겨룬다. 턴마다 each를 부른다 */
function spar(run: Run, r: Rival, seed: number, each?: (b: Battle, ev: BattleEvent[]) => void): { b: Battle; drill: Drill } {
  const b = openYard(run, r, seed);
  const ledger = new Ledger(b);
  while (!b.over && b.round < 80) {
    const able = living(b, 'ally').filter((u) => canAct(u) && !has(u, 'charm'));
    const orders: Record<string, Order> = Object.fromEntries(living(b, 'ally').map((u) => [u.uid, REST]));
    const ev = resolveRound(b, { ...orders, ...chooseOrders(b, able, {}, able[0]) });
    ledger.read(ev);
    each?.(b, ev);
  }
  return { b, drill: ledger.drill };
}

describe('연습장의 상대', () => {
  it('허수아비는 늘 있고, 주인은 이긴 만큼 는다. 마지막 주인은 부르지 않는다', () => {
    const run = newRun('warrior', 1);
    const ids = (): string[] => rivalsOf(run).map((r) => r.id);
    const dummies = DUMMIES.map((d) => d.id);
    expect(ids()).toEqual(dummies);
    run.beaten = ['tusk'];
    expect(ids()).toEqual([...dummies, 'tusk']);
    run.beaten = [...BOSS_IDS];
    expect(ids()).toEqual([...dummies, ...BOSS_IDS.filter((b) => b !== 'bulgasari')]);
    // 다음 바퀴에는 이긴 기록이 비지만 한 번씩은 다 이겨 보았다
    Object.assign(run, { beaten: [], loop: 1 });
    expect(ids()).toHaveLength(dummies.length + BOSS_IDS.length - 1);
  });

  it('적은 주인공의 레벨에 맞춰 세지고, 제 레벨보다 약해지지는 않는다', () => {
    for (const level of [5, 14, 27, 60]) {
      const run = runAt(level);
      run.beaten = [...BOSS_IDS];
      for (const r of rivalsOf(run)) {
        for (const f of living(openYard(run, r, 1), 'enemy')) expect(f.level, `${r.name} ${level}`).toBe(Math.max(level, MOBS[f.mob!].level));
      }
    }
    const hpAt = (level: number): number => living(openYard(runAt(level), rivalsOf(runAt(level))[0]!, 1), 'enemy')[0]!.maxHp;
    expect(hpAt(20)).toBeGreaterThan(hpAt(10) * 2);
  });

  it('허수아비는 적힌 줄에 서서 때리지도 피하지도 않는다', () => {
    const run = runAt(19);
    for (const [i, d] of DUMMIES.entries()) {
      const { b, drill } = spar(run, rivalsOf(run)[i]!, 3, (at) => {
        for (const f of at.units.filter((u) => u.side === 'enemy' && u.hp > 0)) expect(f.stance).toBe('normal');
      });
      expect(b.units.filter((u) => u.side === 'enemy').map((u) => u.row)).toEqual(d.rows);
      expect(drill.result).toBe('win');
      for (const p of Object.values(drill.people)) expect(p.taken).toBe(0);
    }
  });

  it('주인을 대신하는 허수아비는 주인처럼 빨아들일 수 없고, 나머지는 졸개처럼 빨려 든다', () => {
    const run = runAt(19, ['rogue']);
    for (const [i, d] of DUMMIES.entries()) {
      const b = openYard(run, rivalsOf(run)[i]!, 1);
      const u = b.units.find((x) => x.cls === 'rogue')!;
      u.slots = ['drain'];
      for (const f of living(b, 'enemy')) f.hp = 1;
      expect(skillTargets(b, u, 'drain').length > 0, d.name).toBe(!d.lordly);
      expect(blockedBy(b, u, 'drain') === null, d.name).toBe(!d.lordly);
    }
    expect(DUMMIES.map((d) => d.lordly === true).sort()).toEqual([false, true]);
  });

  it('주인을 대신하는 허수아비와 겨루면 기세도 주인과 싸울 때만큼 빨리 찬다', () => {
    const run = runAt(19);
    const gain = (r: Rival): number => {
      const b = openYard(run, r, 1);
      b.momentum = 0;
      rouse(b, 1);
      return b.momentum;
    };
    const lord = gain(rivalsOf(run).find((r) => r.boss)!);
    for (const [i, d] of DUMMIES.entries()) expect(gain(rivalsOf(run)[i]!) === lord, d.name).toBe(d.lordly === true);
  });

  it('어느 레벨에서나 허수아비가 너무 쉽지도 지루하지도 않다', () => {
    for (const [level, party] of [[6, ['warrior', 'taoist']], [12, ['warrior', 'taoist', 'mage']], [19, CLASS_IDS], [26, CLASS_IDS]] as [number, ClassId[]][]) {
      const run = runAt(level, party);
      // 장비 없이 재므로 실제보다 두세 배 오래 걸린다
      for (const r of rivalsOf(run).filter((x) => !x.boss)) {
        const { drill } = spar(run, r, 5);
        expect(drill.rounds, `${r.name} ${level}`).toBeGreaterThanOrEqual(3);
        expect(drill.rounds, `${r.name} ${level}`).toBeLessThan(45);
      }
    }
  });
});

describe('연습장의 규칙', () => {
  it('모두 기운이 가득하고 기세도 찬 채 시작한다', () => {
    const run = runAt(19);
    for (const h of run.party) Object.assign(h, { hp: 1, mp: 0 });
    const b = openYard(run, rivalsOf(run)[0]!, 1);
    expect(b.momentum).toBe(FULL);
    for (const h of run.party) expect(b.units.find((u) => u.uid === h.uid)).toMatchObject({ hp: statsOf(h).maxHp, mp: statsOf(h).maxMp });
  });

  it('겨루어도 판이 바뀌지 않는다. 물건과 노리개, 숙련, 경험치, 돈이 모두 그대로다', () => {
    const run = runAt(24);
    Object.assign(run.bag, { meat: 3, wine: 3, ginseng: 1, talisman: 1 });
    run.party.forEach((h, i) => (h.charm = (['gat', 'gamtu', 'pearl', 'deathcoin'] as const)[i]!));
    const before = structuredClone(run);
    for (const r of rivalsOf(run)) {
      const { b } = spar(run, r, 7, (_, ev) => {
        expect(all(ev, 'exp')).toEqual([]);
        expect(all(ev, 'level')).toEqual([]);
        expect(all(ev, 'mastery')).toEqual([]);
      });
      expect(b.over, r.name).not.toBeNull();
    }
    expect(run).toEqual(before);
  });

  it('주인 앞에서도 언제든 그만둔다', () => {
    const run = runAt(27);
    for (const r of rivalsOf(run)) {
      for (let seed = 1; seed <= 5; seed++) {
        const b = openYard(run, r, seed);
        // 먼저 움직이는 적이 있어도 아무 일도 벌어지지 않는다
        for (const u of living(b, 'enemy')) u.spd = 9999;
        const ev = resolveRound(b, Object.fromEntries(living(b, 'ally').map((u, i) => [u.uid, i === 0 ? does({ kind: 'flee' }) : REST])));
        expect(b.over, r.name).toBe('flee');
        expect(ev.map((e) => e.t), r.name).toEqual(['over']);
      }
    }
  });
});

describe('저마다 한 일', () => {
  /** 모두 이겨 본 판 */
  const veteran = (build: number): Run => {
    const run = runAt(27, CLASS_IDS, build);
    run.flags = CLASS_IDS.map((c) => wayFlag(c, 0));
    for (const id of KING_IDS) run.tally[`kill:${id}`] = 1;
    return run;
  };

  // 겨룰 왕이 늘어도 한 시험이 길어지지 않게 상대마다 나눈다
  it.each([0, 1, 2].flatMap((build) => rivalsOf(veteran(build)).map((r) => ({ build, r, name: r.name }))))('준 피해를 모두 더하면 적이 잃은 체력과 같다. 짜임 $build, $name', ({ build, r }) => {
    const run = veteran(build);
    const hp = new Map<string, number>();
    let lost = 0;
    const b0 = openYard(run, r, build + 1);
    for (const u of b0.units) if (u.side === 'enemy') hp.set(u.uid, u.hp);
    const { drill } = spar(run, r, build + 1, (_, ev) => {
      for (const e of ev) {
        if (e.t === 'join' || e.t === 'become') hp.set(e.unit.uid, e.unit.hp);
        else if (e.t === 'heal' || e.t === 'maxhp') hp.has(e.uid) && hp.set(e.uid, e.hp);
        else if (e.t === 'damage' && hp.has(e.uid)) {
          lost += Math.max(0, hp.get(e.uid)! - e.hp);
          hp.set(e.uid, e.hp);
        }
      }
    });
    const dealt = Object.values(drill.people).reduce((a, p) => a + p.dealt, 0);
    // 사람마다 반올림한 만큼은 어긋난다
    expect(Math.abs(dealt - lost)).toBeLessThanOrEqual(CLASS_IDS.length);
  });

  it('배 속에서 발버둥 친 피해는 삼켜진 사람의 몫이다', () => {
    const run = runAt(12, ['warrior', 'rogue', 'mage']);
    run.tally['kill:bullfrog'] = 1;
    const b = openYard(run, rivalsOf(run).find((r) => r.id === 'bullfrog')!, 1);
    const [f, u] = [living(b, 'enemy')[0]!, living(b, 'ally')[2]!];
    u.status.gulped = 3;
    Object.assign(f, { form: 1, plan: { kind: 'idle' } });
    f.mem.belly = f.hp;
    const ledger = new Ledger(b);
    ledger.read(resolveRound(b, Object.fromEntries(living(b, 'ally').map((x) => [x.uid, REST]))));
    expect(Object.entries(ledger.drill.people).map(([id, p]) => [id, p.dealt > 0])).toEqual(living(b, 'ally').map((x) => [x.uid, x === u]));
  });

  /** 왕 하나와 맞선 연습장. 명령을 주지 않은 사람은 쉰다 */
  const facing = (king: KingId): { b: Battle; f: Unit; go: (orders?: Partial<Record<ClassId, Order>>) => Record<string, number> } => {
    const run = Object.assign(runAt(30), { loop: 1 });
    run.tally[`kill:${king}`] = 1;
    const b = openYard(run, rivalsOf(run).find((r) => r.id === king)!, 1);
    const ledger = new Ledger(b);
    const go = (orders: Partial<Record<ClassId, Order>> = {}): Record<string, number> => {
      for (const u of living(b, 'ally')) u.hp = u.maxHp;
      ledger.read(resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, orders[u.cls!] ?? REST]))));
      return Object.fromEntries(b.units.flatMap((u) => (u.cls ? [[u.cls, ledger.drill.people[u.uid]!.dealt]] : [])));
    };
    return { b, f: living(b, 'enemy')[0]!, go };
  };

  it.each(CLASS_IDS)('늦은 엄니로 뒤늦게 들어간 피해는 단 사람(%s)의 몫이다', (cls) => {
    const { b, f, go } = facing('tyrant');
    b.units.find((u) => u.cls === cls)!.charm = 'lagtusk';
    const first = go({ [cls]: hit(f) });
    const lost = f.hp;
    const next = go();
    expect(lost).toBeGreaterThan(f.hp);
    expect(next).toEqual({ ...first, [cls]: first[cls]! + lost - f.hp });
  });

  it.each(['mammoth', 'stargazer'] as const)('우리가 함께 일으킨 일에 %s까지 다친 것은 고르게 나눈다', (king) => {
    const { f, go } = facing(king);
    const rule = MOBS[king].rule as Avalanche | Stars;
    f.mem.gauge = rule.top - 1;
    const lost = f.hp;
    const { mage, ...rest } = go({ mage: hit(f) });
    const each = Math.round((f.maxHp * rule.crash) / 4);
    expect(rest).toEqual({ warrior: each, rogue: each, taoist: each });
    expect(Math.abs(lost - f.hp - each * 3 - mage!)).toBeLessThanOrEqual(2);
  });

  it('부적에서 튄 벼락이 섞여도 함께 일으킨 일은 고르게 나눈다', () => {
    const { b, f, go } = facing('mammoth');
    const rule = MOBS.mammoth.rule as Avalanche;
    f.mem.gauge = rule.top - 1;
    for (const u of living(b, 'ally')) Object.assign(u, { status: { favor: 3 }, mem: { ...u.mem, ...talisman(b, b.units.find((x) => x.cls === 'taoist')!, 'favor') } });
    const each = Math.round((f.maxHp * rule.crash) / 4);
    const { warrior, rogue, taoist } = go({ mage: hit(f) });
    expect([warrior, rogue]).toEqual([each, each]);
    expect(taoist).toBeGreaterThan(each);
  });

  it('화상과 독은 그 상태를 거는 직업의 몫이고, 고친 체력은 고친 사람의 몫이다', () => {
    const run = runAt(24);
    const [one] = rivalsOf(run);
    const b = openYard(run, one!, 1);
    const f = living(b, 'enemy')[0]!;
    const ledger = new Ledger(b);
    const [w, r, m, t] = run.party.map((h) => h.uid) as [string, string, string, string];
    ledger.read([
      { t: 'act', uid: w },
      { t: 'damage', uid: f.uid, amount: 100, hp: f.hp - 100, kind: 'hit' },
      { t: 'damage', uid: f.uid, amount: 30, hp: f.hp - 130, kind: 'poison' },
      { t: 'damage', uid: f.uid, amount: 50, hp: f.hp - 180, kind: 'burn' },
      { t: 'act', uid: f.uid },
      { t: 'damage', uid: w, amount: 40, hp: statsOf(run.party[0]!).maxHp - 40, kind: 'hit' },
      { t: 'act', uid: t },
      { t: 'heal', uid: w, amount: 40, hp: statsOf(run.party[0]!).maxHp },
      { t: 'combo', uids: [w, m], combo: 'flamesword' } as BattleEvent,
      { t: 'damage', uid: f.uid, amount: 200, hp: f.hp - 380, kind: 'skill' },
    ]);
    const { people } = ledger.drill;
    // 노리개로 되돌려 준 피해는 맞은 사람의 몫이다
    ledger.read([
      { t: 'act', uid: f.uid },
      { t: 'damage', uid: r, amount: 10, hp: statsOf(run.party[1]!).maxHp - 10, kind: 'hit' },
      { t: 'damage', uid: f.uid, amount: 25, hp: f.hp - 405, kind: 'hit' },
    ]);
    expect(ledger.drill.people[r]).toEqual({ dealt: 55, taken: 10, mended: 0 });
    expect(people[w]).toEqual({ dealt: 200, taken: 40, mended: 0 });
    expect(people[r]).toEqual({ dealt: 30, taken: 0, mended: 0 });
    expect(people[m]).toEqual({ dealt: 150, taken: 0, mended: 0 });
    expect(people[t]).toEqual({ dealt: 0, taken: 0, mended: 40 });
  });
});
