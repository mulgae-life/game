import { describe, expect, it } from 'vitest';
import { boardOf, dueIn, forecast, has, living, played, unitOf } from '../src/core/battle';
import type { Board } from '../src/core/battle/bosses/yut';
import { rouse } from '../src/core/battle/damage';
import { spiritFlag } from '../src/core/party';
import { closeBattle, openBattle, raiseFlag } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, ComboId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { SPIRITS } from '../src/data/classes';
import { MOB_SKILLS, SKILL_IDS, SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { advice } from '../src/ui/advice';
import { dialOf } from '../src/ui/BossBar';
import { all, at, blow, calm, cast, damage, does, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, near, PARTY, plan, quick, REST, rule, stage, still, sum, tough, turn, used } from './kit';
import { autoAll, outfit, place, squad } from './play';

describe('윷 던지는 말', () => {
  const d = rule('yuthorse', 'yut');
  const MO = d.names.length;
  const { cells, start } = d;
  const open = (heroes: ClassId[] = PARTY, seed = 7): Battle => hardy(tough(stage({ heroes, mobs: ['yuthorse', 'pony'], boss: 'yuthorse', seed })));
  const board = (b: Battle): Board => boardOf(foe(b), d);
  /** 두 말의 자리와 신이 이번 턴에 낼 끗을 정해 둔다 */
  const set = (b: Battle, ours: number, theirs: number, throws = 1): Battle => {
    Object.assign(foe(b).mem, { gauge: ours + theirs * cells, cast: throws });
    return b;
  };
  /** 적힌 사람만 나서고 나머지는 반격 자세로 기다린다 */
  const go = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] =>
    still(b, { ...Object.fromEntries(living(b, 'ally').map((u) => [u.uid, hit(foe(b), 'counter')])), ...orders });
  /** 두 말이 만나지 않는 자리에서 우리 말이 간 칸 */
  const moved = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): number => {
    set(b, 0, MO + 2);
    go(b, orders);
    return board(b).ours;
  };
  /** 설계의 말대로 그린 한 턴. 잡은 쪽의 말은 선 자리에 남는다 */
  const drawn = (from: Board, ours: number, theirs: number): Board & { caught: 'ours' | 'theirs' | null; laps: { ours: boolean; theirs: boolean } } => {
    const o = (from.ours + ours) % cells;
    const wins = ours > 0 && o === from.theirs;
    const t = wins ? 0 : (from.theirs + theirs) % cells;
    const falls = !wins && t === o;
    const next = { ours: falls ? 0 : o, theirs: t };
    return {
      ours: next.ours, theirs: next.ours === next.theirs ? start : next.theirs, caught: wins ? 'theirs' : falls ? 'ours' : null,
      laps: { ours: !falls && from.ours + ours >= cells, theirs: !wins && from.theirs + theirs >= cells },
    };
  };
  /** 두 말의 모든 자리와 두 쪽의 모든 끗. 우리는 움직이지 못하는 때까지 본다 */
  const EVERY = Array.from({ length: cells * cells * (MO + 1) * MO }, (_, n) => {
    const [theirs, ours, a, c] = [n % cells, Math.floor(n / cells) % cells, Math.floor(n / cells / cells) % (MO + 1), Math.floor(n / cells / cells / (MO + 1)) + 1];
    return { from: { ours, theirs }, a, c, want: drawn({ ours, theirs }, a, c), got: played(d, { ours, theirs }, a, c) };
  }).filter(({ from }) => from.ours !== from.theirs);
  /** 이 말에 들어맞는 판의 수와 첫 판 */
  const wrong = (bad: (x: (typeof EVERY)[number]) => boolean): { count: number; first?: (typeof EVERY)[number] } => ((list) => ({ count: list.length, first: list[0] }))(EVERY.filter(bad));
  const NONE = { count: 0 };
  /** 이 적이 이 사람을 치려 한다 */
  const swing = (u: Unit, target: Unit): void => void Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: target.uid } });
  /** 누구보다 먼저 이 기술을 쓴다 */
  const rush = (b: Battle, who: ClassId, id: SkillId, to: Unit): Order => cast(quick(hero(b, who)), id, to);
  /** 네 사람이 모두 쳐서, 신의 말이 닿을 칸에 우리 말을 세운다 */
  const caughtOut = (b: Battle): BattleEvent[] => go(set(b, 1, 3, 2), Object.fromEntries(PARTY.map((c) => [c, hit(foe(b))])));
  /** 자동으로 싸우는 한 턴 */
  const auto = (b: Battle): BattleEvent[] => turn(b, Object.fromEntries(Object.entries(autoAll(b)).map(([uid, o]) => [unitOf(b, uid).cls!, o])));
  const strikesNow = (id: SkillId): boolean => SKILLS[id].blow !== undefined && !SKILLS[id].later;

  // ───────── 말판 ─────────

  it('우리 말은 0에서, 신의 말은 처음 칸에서 시작한다', () => {
    expect(board(open())).toEqual({ ours: 0, theirs: start });
  });

  it('두 말은 늘 고리 안의 다른 칸에서 턴을 마친다', () => {
    expect(EVERY).toHaveLength(cells * (cells - 1) * (MO + 1) * MO);
    expect(wrong(({ got }) => got.ours === got.theirs || [got.ours, got.theirs].some((n) => n < 0 || n >= cells || !Number.isInteger(n)))).toEqual(NONE);
  });

  it('같은 칸에 선 쪽만 잡고, 지나치면 잡지 않는다', () => {
    expect(wrong(({ got, want }) => got.caught !== want.caught)).toEqual(NONE);
    expect(new Set(EVERY.map(({ want }) => want.caught)).size).toBe(3);
  });

  it('우리 말은 끗만큼 가고, 잡히면 0으로 돌아간다', () => {
    expect(wrong(({ got, want }) => got.ours !== want.ours)).toEqual(NONE);
  });

  it('신의 말은 끗만큼 가고, 잡히면 0으로 밀려난다. 우리가 거기 서 있으면 처음 칸으로 간다', () => {
    expect(wrong(({ got, want }) => want.caught !== 'ours' && got.theirs !== want.theirs)).toEqual(NONE);
  });

  it('신이 우리를 잡으면 신의 말은 잡은 칸에 그대로 선다', () => {
    expect(wrong(({ got, want }) => want.caught === 'ours' && got.theirs !== want.theirs)).toEqual(NONE);
  });

  it('우리 말은 0을 지나거나 닿으면 나고, 잡히면 나지 못한다', () => {
    expect(wrong(({ got, want }) => got.laps.ours !== want.laps.ours)).toEqual(NONE);
    expect(EVERY.some(({ want }) => want.laps.ours && want.caught === 'theirs')).toBe(true);
    expect(EVERY.some(({ want }) => want.laps.ours && want.laps.theirs)).toBe(true);
  });

  it('신의 말도 0을 지나거나 닿으면 나고, 잡히면 나지 못한다', () => {
    expect(wrong(({ got, want }) => want.caught !== 'ours' && got.laps.theirs !== want.laps.theirs)).toEqual(NONE);
  });

  it('신이 0을 지나며 우리를 잡아도 난 것이다', () => {
    expect(wrong(({ got, want }) => want.caught === 'ours' && got.laps.theirs !== want.laps.theirs)).toEqual(NONE);
  });

  it('신은 예고한 끗만큼 간다', () => {
    for (const seed of [7, 8, 9]) {
      const b = open(PARTY, seed);
      const u = foe(b);
      const seen = new Set<number>();
      for (let i = 0; i < 30; i++) {
        const n = d.names.findIndex((x, k) => u.tell?.text.startsWith(`${x} ${k + 1}칸`)) + 1;
        // 우리가 한 칸을 가도 잡거나 잡히지 않는 자리
        u.mem.gauge = (MO + 1) * cells;
        const from = board(b);
        go(b, { warrior: hit(u) });
        expect([n > 0, board(b).theirs], `씨앗 ${seed}, ${i + 1}턴`).toEqual([true, (from.theirs + n) % cells]);
        seen.add(n);
      }
      expect(seen.size, `씨앗 ${seed}`).toBe(MO);
    }
  });

  // ───────── 우리 끗 ─────────

  it('직접 친 사람마다 한 칸씩 간다', () => {
    const b = open();
    const order = hit(foe(b));
    expect(moved(b, { warrior: order })).toBe(1);
    expect(moved(b, { warrior: order, taoist: order })).toBe(2);
    expect(moved(b, { warrior: order, rogue: order, taoist: order })).toBe(3);
    expect(moved(b, { warrior: order, rogue: order, mage: order, taoist: order })).toBe(4);
  });

  it('아무도 치지 않으면 모가 나온다', () => {
    const b = open();
    expect(moved(b)).toBe(MO);
    expect(moved(b, Object.fromEntries(PARTY.map((c) => [c, REST])))).toBe(MO);
  });

  it('피해를 주는 기술은 몇 번을 치든 한 사람이고, 피해가 없거나 나중에 떨어지는 기술은 세지 않는다', () => {
    const strikes: SkillId[] = ['rout', 'phantom', 'dragoneye', 'taegeuk', 'double', 'pierce', 'last', 'quake', 'oath', 'skysplit', 'backstab', 'hide', 'dance', 'drain', 'venom', 'vital', 'fire', 'mana', 'hell', 'thunder', 'frost', 'ember', 'judge'];
    const quiet: SkillId[] = ['favor', 'roar', 'smoke', 'shadow', 'shock', 'meteor', 'heal', 'curse', 'healall', 'vajra', 'purify', 'revive', 'might'];
    expect([...strikes, ...quiet].sort()).toEqual([...SKILL_IDS].sort());
    for (const id of [...strikes, ...quiet]) {
      const b = open();
      const pony = foe(b, 1);
      const { cls, target } = SKILLS[id];
      const other = cls === 'warrior' ? 'rogue' : 'warrior';
      if (id === 'revive') hero(b, 'mage').hp = 0;
      if (id === 'drain') pony.hp = pony.maxHp * SKILLS.drain.prey!;
      const to = target === 'enemy' ? pony : target === 'fallen' ? hero(b, 'mage') : hero(b, other);
      // 아무도 치지 않은 모와 헷갈리지 않게 한 사람은 늘 친다
      const n = moved(b, { [cls]: cast(hero(b, cls), id, to), [other]: hit(foe(b)) });
      expect(n, id).toBe(strikes.includes(id) ? 2 : 1);
    }
  });

  it('분신이 따라 해도 한 사람이다', () => {
    const b = open();
    hero(b, 'rogue').status.echo = 3;
    expect(moved(b, { rogue: cast(hero(b, 'rogue'), 'backstab', foe(b)) })).toBe(1);
  });

  it('곁의 적을 쳐도, 빗나가도, 숨은 채 쳐도 센다', () => {
    const b = open();
    const pony = Object.assign(foe(b, 1), { evade: 1 });
    hero(b, 'rogue').status.hide = 3;
    set(b, 0, MO + 2);
    const ev = go(b, { warrior: hit(pony), rogue: hit(foe(b)) });
    expect([all(ev, 'miss').length, board(b).ours]).toEqual([1, 2]);
  });

  it('겨눈 적이 먼저 쓰러져 다른 적을 쳐도 센다', () => {
    const b = open();
    const pony = frail(foe(b, 1));
    quick(hero(b, 'warrior'));
    set(b, 0, MO + 2);
    const ev = go(b, { warrior: hit(pony), rogue: hit(pony) });
    expect([fell(ev, pony), damage(ev, foe(b)).length, board(b).ours]).toEqual([true, 1, 2]);
  });

  it('막힌 기술 대신 기본 공격을 하면 센다', () => {
    const b = open();
    hero(b, 'taoist').mp = 0;
    expect(moved(b, { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) })).toBe(1);
  });

  it('때리는 합격기는 두 사람, 막거나 고치는 합격기는 아무도 아니다', () => {
    const pairs: [ComboId, ClassId, ClassId, number][] = [
      ['cross', 'warrior', 'rogue', 2], ['flamesword', 'warrior', 'mage', 2], ['firedance', 'rogue', 'mage', 2],
      ['stormcall', 'mage', 'taoist', 2], ['bulwark', 'warrior', 'taoist', 0], ['lifeline', 'rogue', 'taoist', 0],
    ];
    for (const [combo, x, y, n] of pairs) {
      for (const [who, mate] of [[x, y], [y, x]] as const) {
        const b = open();
        b.momentum = 100;
        const third = PARTY.find((c) => c !== x && c !== y)!;
        // 짝이 저 혼자 하려던 일은 세지 않는다
        const orders = { [who]: does({ kind: 'combo', combo, mate, target: foe(b).uid }), [mate]: hit(foe(b)), [third]: hit(foe(b)) };
        expect(moved(b, orders), `${combo}, ${who}`).toBe(n + 1);
      }
    }
  });

  it('기세가 모자라 합격기를 못 쓰면 저마다 한 일로 센다', () => {
    const b = open();
    const cross = does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid });
    expect(moved(b, { warrior: cross, rogue: hit(foe(b)) })).toBe(2);
    expect(moved(b, { warrior: cross, rogue: REST, mage: hit(foe(b)) })).toBe(2);
  });

  it('별똥별은 부른 턴에도 떨어지는 턴에도 세지 않는다', () => {
    const b = open();
    expect(moved(b, { mage: cast(hero(b, 'mage'), 'meteor'), warrior: hit(foe(b)) })).toBe(1);
    set(b, 0, MO + 2);
    const ev = go(b, { warrior: hit(foe(b)) });
    expect([all(ev, 'skill').some((e) => e.skill === 'meteor' && e.echo), board(b).ours]).toEqual([true, 1]);
  });

  it('되받아친 것은 세지 않는다', () => {
    const b = open();
    set(b, 0, MO + 2);
    swing(foe(b, 1), hero(b, 'warrior'));
    Object.assign(foe(b), { plan: { kind: 'idle' } });
    const wait = hit(foe(b), 'counter');
    const ev = turn(b, { warrior: wait, rogue: hit(foe(b)), mage: wait, taoist: wait });
    expect([all(ev, 'melee').some((e) => e.uid === 'warrior' && e.counter), board(b).ours]).toEqual([true, 1]);
  });

  it('쉬기, 물건, 떡, 달아나기는 세지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['yuthorse', 'pony'], boss: 'yuthorse', more: { feeds: true } })));
    const base = hit(foe(b));
    const rest: Order[] = [REST, does({ kind: 'item', item: 'meat', target: 'mage' }), does({ kind: 'feed', target: foe(b, 1).uid }), does({ kind: 'flee' })];
    for (const order of rest) expect(moved(b, { warrior: base, rogue: order }), order.cmd.kind).toBe(1);
  });

  it('길동무가 거든 것은 세지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['yuthorse', 'pony'], boss: 'yuthorse', more: { buddy: { mob: 'fox', stage: 1 } } })));
    while (dueIn(b) !== 0) go(set(b, 0, MO + 2));
    set(b, 0, MO + 2);
    const ev = go(b, { warrior: hit(foe(b)) });
    expect([all(ev, 'buddy').length, board(b).ours]).toEqual([1, 1]);
  });

  it('홀려서 우리 편을 친 사람은 세지 않는다', () => {
    let struck = 0;
    for (const seed of [7, 8, 9, 10, 11]) {
      const b = open(PARTY, seed);
      hero(b, 'rogue').status.charm = 2;
      set(b, 0, MO + 2);
      const ev = go(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) });
      struck += all(ev, 'melee').filter((e) => e.uid === 'rogue').length;
      expect(board(b).ours, `씨앗 ${seed}`).toBe(1);
    }
    expect(struck).toBeGreaterThan(0);
  });

  it('모두 굳거나 홀리면 우리 말은 그대로고 신의 말만 간다', () => {
    const cases: ('stun' | 'charm')[][] = [['stun', 'stun'], ['charm', 'charm'], ['stun', 'charm']];
    for (const [x, y] of cases) {
      const b = open(['warrior', 'mage']);
      hero(b, 'warrior').status[x!] = 2;
      hero(b, 'mage').status[y!] = 2;
      set(b, 2, MO + 3, 2);
      go(b, { warrior: hit(foe(b)), mage: hit(foe(b)) });
      expect(board(b), `${x}, ${y}`).toEqual({ ours: 2, theirs: MO + 5 });
    }
  });

  it('한 사람이라도 제 차례에 치지 않기로 했으면 모가 나온다', () => {
    const b = open(['warrior', 'mage']);
    hero(b, 'warrior').status.stun = 2;
    expect(moved(b, { mage: REST })).toBe(MO);
  });

  it('치고 나서 쓰러진 사람도 센다', () => {
    const b = open(['warrior', 'mage']);
    const [w, u] = [frail(quick(hero(b, 'warrior'))), foe(b)];
    u.atk = 10_000;
    set(b, 0, MO + 2);
    swing(u, w);
    foe(b, 1).plan = { kind: 'idle' };
    const ev = turn(b, { warrior: hit(u), mage: hit(u) });
    expect([fell(ev, w), board(b).ours]).toEqual([true, 2]);
  });

  it('치기 전에 쓰러진 사람은 세지 않는다', () => {
    const b = open(['warrior', 'mage']);
    const [w, u] = [frail(hero(b, 'warrior')), quick(foe(b))];
    u.atk = 10_000;
    set(b, 0, MO + 2);
    swing(u, w);
    foe(b, 1).plan = { kind: 'idle' };
    const ev = turn(b, { warrior: hit(u), mage: hit(u) });
    expect([fell(ev, w), board(b).ours]).toEqual([true, 1]);
  });

  it('친 사람이 쓰러지고 굳은 사람만 남아도, 친 만큼 간다', () => {
    const b = open(['warrior', 'mage']);
    const [w, u] = [frail(quick(hero(b, 'warrior'))), foe(b)];
    hero(b, 'mage').status.stun = 2;
    u.atk = 10_000;
    set(b, 0, MO + 2);
    swing(u, w);
    foe(b, 1).plan = { kind: 'idle' };
    const ev = turn(b, { warrior: hit(u) });
    expect([fell(ev, w), board(b).ours]).toEqual([true, 1]);
  });

  it('일으킨 사람이 쓰러지고 막 일어난 사람만 남아도, 아무도 치지 않았으니 모가 나온다', () => {
    const b = open(['warrior', 'rogue']);
    const [r, u] = [frail(quick(hero(b, 'rogue'))), foe(b)];
    hero(b, 'warrior').hp = 0;
    u.atk = 10_000;
    set(b, 0, MO + 2);
    swing(u, r);
    foe(b, 1).plan = { kind: 'idle' };
    const ev = turn(b, { rogue: does({ kind: 'item', item: 'ginseng', target: 'warrior' }) });
    expect([fell(ev, r), hero(b, 'warrior').hp > 0, board(b).ours]).toEqual([true, true, MO]);
  });

  it('우리가 모두 쓰러진 턴에는 두 말이 가지 않는다', () => {
    const b = open(['warrior']);
    set(b, 0, MO + 2);
    // 부고는 턴이 끝날 때 온다
    Object.assign(hero(b, 'warrior'), { hp: 1 }).status.doomed = 1;
    const ev = go(b, { warrior: hit(foe(b)) });
    expect([b.over, all(ev, 'gauge').length, board(b)]).toEqual(['lose', 0, { ours: 0, theirs: MO + 2 }]);
  });

  // ───────── 잡기 ─────────

  it('신의 말을 잡으면 신은 무너지고, 신의 말은 이번 턴에 가지 않고 밀려난다', () => {
    const b = open();
    const u = foe(b);
    set(b, 1, 3, 4);
    const ev = go(b, { warrior: hit(u), rogue: hit(u) });
    expect([board(b), forms(ev, u), u.form, has(u, 'broken')]).toEqual([{ ours: 3, theirs: 0 }, [1], 1, true]);
  });

  it('무너진 동안에는 아무것도 하지 않고 더 아프게 맞으며 두 말이 멈춘다', () => {
    const b = open();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    freeze(b);
    const plain = blow(b, w, u, 'normal');
    set(b, 1, 3, 4);
    go(b, { warrior: hit(u), rogue: hit(u) });
    for (let i = 0; i < d.falls; i++) {
      const was = board(b);
      expect([plan(u), u.tell?.text, near(blow(b, w, u, 'normal'), plain * STATUSES.broken.takes, 0.001)]).toEqual(['idle', d.down, true]);
      const ev = turn(b, { warrior: hit(u) });
      expect([board(b), damage(ev, u).length]).toEqual([was, 1]);
    }
    expect([u.form, has(u, 'broken'), u.tell?.text === d.down]).toEqual([0, false, false]);
    const from = board(b);
    turn(b, { warrior: hit(u) });
    expect(board(b)).not.toEqual(from);
  });

  it('천벌로 이미 무너져 있어도 말은 가고, 잡으면 같은 턴만큼 무너진다', () => {
    const b = open();
    const u = foe(b);
    set(b, 1, 3, 4);
    const ev = go(b, { taoist: rush(b, 'taoist', 'judge', u), rogue: hit(u) });
    expect([board(b), forms(ev, u)]).toEqual([{ ours: 3, theirs: 0 }, [1]]);
    for (let i = 0; i < d.falls; i++) {
      expect([plan(u), has(u, 'broken')], `${i + 1}턴`).toEqual(['idle', true]);
      turn(b);
    }
    expect([u.form, has(u, 'broken')]).toEqual([0, false]);
  });

  it('우리 말이 잡히면 0으로 가고, 다음 턴에 예고한 대로 모두를 밟는다', () => {
    const b = open();
    const u = foe(b);
    const ev = caughtOut(b);
    expect([board(b).ours, forms(ev, u), plan(u), u.tell]).toEqual([0, [], d.trample, { text: d.hint, tone: 'warn' }]);
    const was = board(b);
    const next = turn(b);
    expect([used(next, u), PARTY.filter((c) => damage(next, hero(b, c)).length > 0), board(b)]).toEqual([[d.trample], PARTY, was]);
    expect(plan(u)).not.toBe(d.trample);
  });

  it('밟으려던 턴에 굳으면 다음 턴에 밟는다', () => {
    const b = open();
    const u = foe(b);
    caughtOut(b);
    const was = board(b);
    const numb = turn(b, { mage: rush(b, 'mage', 'shock', u) });
    expect([used(numb, u), board(b), plan(u)]).toEqual([[], was, d.trample]);
    expect(used(turn(b), u)).toEqual([d.trample]);
  });

  it('신이 굳으면 윷을 놓쳐 신의 말만 서고 우리 말은 간다', () => {
    const b = open();
    const u = foe(b);
    set(b, 1, MO + 2, 2);
    const ev = turn(b, { mage: rush(b, 'mage', 'shock', u), warrior: hit(u) });
    expect(at(ev, { t: 'act', uid: u.uid })).toBe(-1);
    expect(board(b)).toEqual({ ours: 2, theirs: MO + 2 });
  });

  // ───────── 나기 ─────────

  it('우리 말이 나면 서 있는 사람 모두 체력을 되찾고 기세가 찬다', () => {
    const b = open();
    for (const u of living(b, 'ally')) u.hp = u.maxHp / 2;
    hero(b, 'rogue').hp = 0;
    set(b, cells - 1, start);
    const ev = go(b);
    const twin = open();
    rouse(twin, d.home.momentum);
    const healed = all(ev, 'heal').map((e) => [e.uid, e.amount]);
    expect(healed).toEqual(['warrior', 'mage', 'taoist'].map((c) => [c, Math.round(unitOf(b, c).maxHp * d.home.heal)]));
    expect([b.momentum, hero(b, 'rogue').hp]).toEqual([twin.momentum, 0]);
    expect(all(ev, 'momentum').at(-1)?.value).toBe(Math.floor(twin.momentum));
  });

  it('0에 꼭 닿아도 난다', () => {
    const b = open();
    hero(b, 'mage').hp = 1000;
    const ev = go(set(b, cells - 1, start), { warrior: hit(foe(b)) });
    expect([board(b).ours, all(ev, 'heal').map((e) => e.uid)]).toEqual([0, ['mage']]);
  });

  it('되찾는 체력과 기세는 가득 찬 데서 멈추고, 빈대가 붙은 사람은 덜 되찾는다', () => {
    const b = open();
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    w.hp = w.maxHp - 1;
    m.hp = m.maxHp / 2;
    m.status.mites = 3;
    b.momentum = 99;
    const ev = go(set(b, cells - 1, start));
    expect(all(ev, 'heal').map((e) => [e.uid, e.amount])).toEqual([['warrior', 1], ['mage', Math.round(m.maxHp * d.home.heal * (1 - STATUSES.mites.by))]]);
    expect([w.hp, b.momentum]).toEqual([w.maxHp, 100]);
  });

  it('나면서 잡으면 되찾고 무너뜨리기를 함께 한다', () => {
    const b = open();
    hero(b, 'mage').hp = 1000;
    const ev = go(set(b, cells - 1, 1), { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    expect([all(ev, 'heal').length, forms(ev, foe(b)), board(b)]).toEqual([1, [1], { ours: 1, theirs: 0 }]);
  });

  it('0에서 잡으면 신의 말이 처음 칸으로 간다', () => {
    const b = open();
    go(set(b, cells - 1, 0), { warrior: hit(foe(b)) });
    expect([foe(b).form, board(b)]).toEqual([1, { ours: 0, theirs: start }]);
  });

  it('나는 칸에서 잡히면 되찾지 못한다', () => {
    const b = open();
    hero(b, 'mage').hp = 1000;
    const ev = go(set(b, cells - 1, cells - 2, 3), { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    expect([plan(foe(b)), all(ev, 'heal').length]).toEqual([d.trample, 0]);
  });

  it('신의 말이 나면 다음 턴 한 번만 더 아프게 때린다', () => {
    const b = open();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const rate = (): number => blow(b, u, w);
    const order = { warrior: hit(u) };
    Object.assign(u, { stance: 'normal' });
    const plain = rate();
    go(set(b, 0, cells - 1, 3), order);
    u.stance = 'normal';
    expect([near(rate(), plain * d.laps, 0.001), u.tell?.tone]).toEqual([true, 'warn']);
    go(set(b, 0, MO + 2), order);
    u.stance = 'normal';
    expect([near(rate(), plain, 0.001), u.tell?.tone]).toEqual([true, 'info']);
  });

  it('신이 난 다음 턴에는 기본 공격도 기술도 예상한 만큼 더 아프다', () => {
    for (const skill of [undefined, 'snortbutt'] as const) {
      const strike = (lapped: boolean): { dealt: number; guess: number } => {
        const b = open();
        const [u, w] = [foe(b), hero(b, 'warrior')];
        u.atk = 1000;
        go(set(b, 0, lapped ? cells - 1 : MO + 2, 3), { warrior: hit(u) });
        Object.assign(u, { stance: 'normal', plan: skill ? { kind: 'skill', skill, target: w.uid } : { kind: 'attack', target: w.uid } });
        w.stance = 'normal';
        foe(b, 1).plan = { kind: 'idle' };
        const guess = blow(b, u, w) * (skill ? MOB_SKILLS[skill].power : 1);
        return { dealt: sum(damage(turn(b, { warrior: hit(u) }), w)), guess };
      };
      const [loud, calmly] = [strike(true), strike(false)];
      expect([near(loud.dealt, loud.guess, 0.08), near(calmly.dealt, calmly.guess, 0.08), near(loud.guess, calmly.guess * d.laps, 0.001)], skill ?? '기본 공격').toEqual([true, true, true]);
    }
  });

  it('신이 난 것은 쓰지 못한 채 지나가도 다음다음 턴까지 남지 않는다', () => {
    const b = open();
    const u = foe(b);
    go(set(b, 0, cells - 1, 3), { warrior: hit(u) });
    const was = u.mem.louder;
    set(b, 0, MO + 2);
    turn(b, { mage: rush(b, 'mage', 'shock', u), warrior: hit(u) });
    expect([was, u.mem.louder ?? 1]).toEqual([d.laps, 1]);
  });

  it('두 말이 함께 나면 우리는 되찾고 신은 신이 난다', () => {
    const b = open();
    hero(b, 'mage').hp = 1000;
    const ev = go(set(b, cells - 1, cells - 2, 5), { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    expect([all(ev, 'heal').length, foe(b).mem.louder, board(b)]).toEqual([1, d.laps, { ours: 1, theirs: 3 }]);
  });

  // ───────── 화면과 실제 싸움 ─────────

  it('막대에 두 말의 자리가 그대로 보인다', () => {
    const b = open();
    for (const [ours, theirs] of [[0, start], [cells - 1, 0], [3, cells - 1]] as const) {
      expect(dialOf(foe(set(b, ours, theirs)))).toMatchObject({ now: ours, rival: theirs, most: cells });
    }
  });

  it('귀띔이 말하는 사람 수만큼 치면 정말 잡거나 잡힌다', () => {
    const words = (n: number): string => (n > 0 ? `${n}명이 직접 치면` : '아무도 직접 안 치면');
    let told = 0;
    for (const { from, a, c, want } of EVERY.filter((x) => x.a > 0 && x.c === 2)) {
      const b = set(open(), from.ours, from.theirs, c);
      const text = advice(b, hero(b, 'warrior'), true) ?? '';
      const n = a === MO ? 0 : a;
      const where = `${from.ours}, ${from.theirs}, ${a}`;
      expect(text.includes(`${words(n)} 신의 말을 잡는다`), where).toBe(want.caught === 'theirs');
      expect(text.includes(`${words(n)} 우리 말이 잡힌다`), where).toBe(want.caught === 'ours');
      if (want.caught) told += 1;
    }
    expect(told).toBeGreaterThan(0);
  });

  it('귀띔은 홀려서 칠 수 없는 사람까지 넣어 세지 않는다', () => {
    const b = set(open(['warrior', 'mage']), 0, 2);
    hero(b, 'mage').status.charm = 2;
    expect(advice(b, hero(b, 'warrior'), true)).not.toContain('2명이 직접 치면');
  });

  it('실제 싸움에서도 나선 사람 수와 예고한 끗만큼 간다', () => {
    let turns = 0;
    for (const seed of [3, 4]) {
      const run = outfit(squad('warrior', 36, seed), 6);
      run.loop = 1;
      const b = openBattle(run, place(run, ['yuthorse']), false);
      const u = foe(b);
      for (let i = 0; i < 8 && !b.over; i++) {
        const text = u.tell?.text ?? '';
        const n = d.names.findIndex((x, k) => text.startsWith(`${x} ${k + 1}칸`)) + 1;
        const from = board(b);
        const ev = auto(b);
        if (b.over) break;
        if (n === 0) {
          expect(board(b), `씨앗 ${seed}, ${i + 1}턴`).toEqual(from);
          continue;
        }
        if (all(ev, 'log').some((e) => e.text.startsWith(u.name) && e.text.includes('움직이지 못한다'))) continue;
        const names = [
          ...all(ev, 'melee').filter((e) => !e.counter).map((e) => e.uid),
          ...all(ev, 'skill').filter((e) => !e.echo && strikesNow(e.skill)).map((e) => e.uid),
          ...all(ev, 'combo').flatMap((e) => (e.combo === 'bulwark' || e.combo === 'lifeline' ? [] : e.uids)),
        ];
        const want = drawn(from, new Set(names.filter((x) => unitOf(b, x).side === 'ally')).size || MO, n);
        expect([board(b).ours, plan(u) === d.trample, u.form === 1], `씨앗 ${seed}, ${i + 1}턴`).toEqual([want.ours, want.caught === 'ours', want.caught === 'theirs']);
        turns += 1;
      }
    }
    expect(turns).toBeGreaterThan(4);
  });
});

describe('내달린 발굽', () => {
  const { by } = SPIRITS.gallop;
  const FLAG = [spiritFlag('gallop')];
  const open = (flags: string[], heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(stage({ heroes, mobs: ['anemone', 'anemone'], more: { flags } }));
    calm(b);
    return b;
  };
  type Play = (b: Battle) => Partial<Record<ClassId, Order>>;
  const swing = (stance: StanceId): Play => (b) => ({ warrior: hit(foe(b), stance) });
  const use = (id: SkillId, stance: StanceId): Play => (b) => ({ warrior: cast(hero(b, 'warrior'), id, foe(b), 1, stance) });
  /** 이 턴들을 보낸 뒤 이 자세로 치는 힘이, 기운이 없을 때의 몇 배인지 */
  const lift = (plays: Play[], stance: StanceId = 'first', ready: (b: Battle) => void = () => undefined): number => {
    const [x, y] = [FLAG, []].map((flags) => {
      const b = open(flags);
      ready(b);
      for (const p of plays) still(b, p(b));
      return blow(b, hero(b, 'warrior'), foe(b), stance);
    });
    return Number((x! / y!).toFixed(4));
  };
  /** 맹공으로 친 다음 턴에 이 일을 해서 입힌 피해가, 기운이 없을 때의 몇 배인지 */
  const gain = (play: Play, count = 1, ready: (b: Battle) => void = () => undefined): boolean[] => {
    const [x, y] = [FLAG, []].map((flags) => {
      const b = open(flags);
      still(b, swing('assault')(b));
      ready(b);
      const ev = still(b, play(b));
      return foes(b).flatMap((u) => damage(ev, u));
    });
    expect([x!.length, y!.length]).toEqual([count, count]);
    return x!.map((n, i) => near(n, y![i]! * (1 + by)));
  };

  it('맹공으로 때린 다음 턴에 선공으로 칠 때만 더 아프다', () => {
    for (const stance of STANCE_IDS) expect(lift([swing('assault')], stance), stance).toBe(stance === 'first' ? 1 + by : 1);
  });

  it('맹공이 아닌 자세로 때리면 실리지 않는다', () => {
    for (const stance of STANCE_IDS.filter((s) => s !== 'assault')) expect(lift([swing(stance)]), stance).toBe(1);
  });

  it('맹공으로 쓴 기술도 싣고, 피해가 없는 기술은 싣지 않는다', () => {
    for (const id of ['taegeuk', 'double', 'quake', 'skysplit'] as const) expect(lift([use(id, 'assault')]), id).toBe(1 + by);
    expect(lift([use('roar', 'assault')])).toBe(1);
  });

  it('한 턴이라도 건너뛰면 사라진다', () => {
    expect(lift([swing('assault'), swing('normal')])).toBe(1);
    expect(lift([swing('assault'), () => ({})])).toBe(1);
    expect(lift([swing('assault'), use('roar', 'assault')])).toBe(1);
  });

  it('선공으로 친 턴에는 새로 실리지 않고, 맹공을 이으면 이어진다', () => {
    expect(lift([swing('assault'), swing('first')])).toBe(1);
    expect(lift([swing('assault'), swing('assault')])).toBe(1 + by);
    expect(lift([swing('assault'), swing('first'), swing('assault')])).toBe(1 + by);
  });

  it('빗나간 맹공은 싣지 못한다', () => {
    expect(lift([swing('assault')], 'first', (b) => foes(b).forEach((u) => (u.evade = 1)))).toBe(1);
  });

  it('홀려서 우리 편을 친 턴에는 실리지 않는다', () => {
    expect(lift([swing('assault')], 'first', (b) => (hero(b, 'warrior').status.charm = 2))).toBe(1);
  });

  it('맹공 자세로 함께 쓴 합격기는 싣지 않는다', () => {
    const cross = does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: 'e1' }, 'assault');
    const back = does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: 'e1' }, 'assault');
    const flame = does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }, 'assault');
    const full = (b: Battle): void => void (b.momentum = 100);
    const plays: Play[] = [() => ({ warrior: cross }), (b) => ({ rogue: back, warrior: hit(foe(b), 'assault') }), () => ({ warrior: flame })];
    expect(plays.map((p) => lift([p], 'first', full))).toEqual([1, 1, 1]);
  });

  it('기본 공격과 기술의 모든 한 대에 실린다', () => {
    expect(gain(swing('first'))).toEqual([true]);
    expect(gain(use('skysplit', 'first'))).toEqual([true]);
    expect(gain(use('double', 'first'), 3)).toEqual([true, true, true]);
    expect(gain(use('quake', 'first'), 2)).toEqual([true, true]);
  });

  it('선공 자세로 쓴 합격기에는 실리지 않는다', () => {
    const cross = does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: 'e1' }, 'first');
    expect(gain(() => ({ warrior: cross }), 1, (b) => (b.momentum = 100))).toEqual([false]);
  });

  it('되받아치기에는 실리지 않는다', () => {
    const struck = (flags: string[]): number => {
      const b = open(flags);
      still(b, swing('assault')(b));
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
      foe(b, 1).plan = { kind: 'idle' };
      return sum(damage(turn(b, { warrior: hit(foe(b), 'counter') }), foe(b)));
    };
    expect(near(struck(FLAG), struck([]))).toBe(true);
  });

  it('예상 피해도 같은 만큼 오른다', () => {
    for (const id of [undefined, 'skysplit', 'double'] as const) {
      const guess = (flags: string[]): { want: number; got: number } => {
        const b = open(flags);
        still(b, swing('assault')(b));
        freeze(b);
        const order = id ? cast(hero(b, 'warrior'), id, foe(b), 1, 'first') : hit(foe(b), 'first');
        const want = forecast(b, hero(b, 'warrior'), order)!;
        return { want, got: sum(damage(still(b, { warrior: order }), foe(b))) };
      };
      const [x, y] = [guess(FLAG), guess([])];
      expect([near(x.want, y.want * (1 + by), 0.005), near(x.got, x.want, 0.08)], id ?? '기본 공격').toEqual([true, true]);
    }
  });

  it('다른 직업에게는 배지 않는다', () => {
    const b = open(FLAG);
    expect(PARTY.filter((c) => hero(b, c).arts.includes('gallop'))).toEqual(['warrior']);
  });

  it('다음 싸움까지 이어지지 않는다', () => {
    const run = squad('warrior', 36);
    raiseFlag(run, FLAG[0]!);
    const g = place(run, ['anemone']);
    const b = openBattle(run, g, false);
    const w = living(b, 'ally').find((u) => u.cls === 'warrior')!;
    turn(b, { warrior: hit(foe(b), 'assault') });
    const [ready, plain] = [blow(b, w, foe(b), 'first'), blow(b, { ...w, arts: [] }, foe(b), 'first')];
    b.over = 'win';
    closeBattle(run, b, g);
    const c = openBattle(run, place(run, ['anemone']), false);
    const x = living(c, 'ally').find((u) => u.cls === 'warrior')!;
    expect([ready > plain, blow(c, x, foe(c), 'first') / blow(c, { ...x, arts: [] }, foe(c), 'first')]).toEqual([true, 1]);
  });
});
