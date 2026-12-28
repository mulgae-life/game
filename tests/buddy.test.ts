import { describe, expect, it } from 'vitest';
import { revive as restore } from '../src/app/storage';
import { ATLAS, denSheets, mobSheet } from '../src/assets';
import { chooseOrders } from '../src/core/ai';
import { look, wooed } from '../src/core/ai/view';
import { planOf } from '../src/core/party';
import { BUDDY, distracted, dueIn, feedable, living, oddsOf, plainDamage } from '../src/core/battle';
import {
  befriending, bondOf, buddiesOf, buddyOf, closeBattle, companion, flagged, folkOf, goTown, landsHere, landsOf, leader, openBattle, raiseFlag, takeAlong, tally, type Run,
} from '../src/core/run';
import { markSeen, sceneFor } from '../src/core/story';
import type { Battle, BattleEvent, Hero, MobId, Order } from '../src/core/types';
import { Ledger, openYard, rivalsOf } from '../src/core/yard';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { BOND, FEED, FIRST, NURSE, blowOf, bondStage, everyOf, followable, helpsOf } from '../src/data/buddies';
import { isDen } from '../src/data/floors';
import { MOBS, isBoss } from '../src/data/mobs';
import { MOB_SKILLS } from '../src/data/skills';
import { SHARED } from '../src/data/status';
import { TOWN_YARD } from '../src/data/town';
import { helpLines } from '../src/ui/buddyWindow';
import { REST, all, blow, calm, cast, damage, does, foe, foes, hardy, hero, hit, stage, still, tough, turn } from './kit';
import { copy, place, squad, win } from './play';

const PALS: MobId[] = [...BESTIARY_IDS.filter(followable), FIRST.mob];
const FOUR = ['warrior', 'rogue', 'mage', 'taoist'] as const;

/** 길동무를 데리고 가만히 선 적과 마주한다 */
function beside(mob: MobId, { stage: level = 1, mobs = ['fox', 'fox', 'firefox'] as MobId[], seed = 7 } = {}): Battle {
  const b = stage({ heroes: [...FOUR], mobs, seed, more: { buddy: { mob, stage: level }, feeds: true } });
  calm(b);
  return b;
}
/** 길동무가 뛰어들어 나갈 때까지의 사건 */
function helped(ev: BattleEvent[]): BattleEvent[] {
  const from = ev.findIndex((e) => e.t === 'buddy');
  return from < 0 ? [] : ev.slice(from, ev.findIndex((e, i) => i > from && e.t === 'leave' && e.uid === BUDDY) + 1);
}
const feed = (b: Battle, u = foe(b)): Order => does({ kind: 'feed', target: u.uid });

/** 결말을 본 이튿날의 일행. 길동무를 알기 바로 전이다 */
function second(level = 31): Run {
  const run = squad('warrior', level);
  run.loop = 1;
  raiseFlag(run, 'scene:update');
  return run;
}
function friendly(level = 31): Run {
  const run = second(level);
  markSeen(run, sceneFor(run, { at: 'won' })!);
  return run;
}

describe('길동무가 거드는 일', () => {
  it('데려올 수 있는 것마다 첫 턴 끝에 뛰어들어 한 가지를 하고 나간다', () => {
    expect(PALS.length).toBeGreaterThan(200);
    for (const mob of PALS) {
      const b = beside(mob);
      // 고치고 씻고 채우고 일으킬 것이 모두 있는 자리다
      for (const u of living(b, 'ally')) Object.assign(u, { hp: Math.round(u.maxHp * 0.4), mp: 0 });
      Object.assign(hero(b, 'mage'), { hp: 0 });
      b.momentum = 0;
      const ev = helped(still(b, { warrior: hit(foe(b)) }));
      expect(ev[0], mob).toMatchObject({ t: 'buddy', unit: { mob } });
      expect(ev.at(-1), mob).toMatchObject({ t: 'leave', uid: BUDDY });
      expect(ev.filter((e) => e.t === 'mobskill' || e.t === 'melee').length, mob).toBe(1);
      // 뛰어들어 놓고 아무 일도 하지 않는 것이 없다
      expect(ev.some((e) => ['damage', 'heal', 'status', 'mp', 'momentum', 'revive', 'shell', 'miss', 'block'].includes(e.t) || (e.t === 'log' && e.tone === 'gold')), mob).toBe(true);
    }
  });

  it('쉬는 턴을 세는 수와 실제로 나서는 턴이 같다', () => {
    for (const [mob, level] of [['squirrel', 1], ['squirrel', 3], ['squirrel', 5], ['mini', 2]] as [MobId, number][]) {
      const b = beside(mob, { stage: level });
      const every = everyOf(mob, level);
      const came: number[] = [];
      for (let i = 0; i < every * 2 + 1; i++) {
        const { round } = b;
        const due = dueIn(b);
        if (helped(still(b)).length > 0) came.push(round);
        expect(due === 0, `${mob} ${round}턴`).toBe(came.at(-1) === round);
      }
      expect(came).toEqual([1, 1 + every, 1 + 2 * every]);
    }
  });

  it('기를 모아 크게 치는 것은 한 턴 더 뜸을 들인다', () => {
    const heavy = PALS.filter((m) => helpsOf(m).some((id) => MOB_SKILLS[id].brace));
    expect(heavy.length).toBeGreaterThan(3);
    for (const m of PALS) for (const [i, x] of BOND.entries()) expect(everyOf(m, i + 1), m).toBe(x.every + (heavy.includes(m) ? 1 : 0));
  });

  it('정이 깊을수록 세게 치고, 어디서 데려왔든 세기가 같다', () => {
    const dealt = (mob: MobId, level: number): number => {
      const b = beside(mob, { stage: level });
      return damage(helped(still(b)), foe(b), 'skill').concat(...foes(b).map((x) => damage(helped([]), x)))[0]!;
    };
    const [low, high] = [dealt('fox', 1), dealt('fox', 5)];
    expect(high / low).toBeGreaterThan(1.25);
    expect(high / low).toBeLessThan(1.6);
    // 풀밭의 쥐와 하늘문의 여우가 같은 배율의 기술을 쓰면 같은 만큼 들어간다
    const twins = PALS.filter((m) => helpsOf(m).length === 1 && blowOf(helpsOf(m)[0]!) === blowOf('acornflick') && MOB_SKILLS[helpsOf(m)[0]!].reach !== 'front' && MOB_SKILLS[helpsOf(m)[0]!].elem === undefined);
    expect(twins.length).toBeGreaterThan(1);
    const hits = twins.map((m) => damage(helped(still(beside(m))), foe(beside(m)))[0] ?? 0).filter((n) => n > 0);
    expect(Math.max(...hits) / Math.min(...hits)).toBeLessThan(1.6);
  });

  it('적에게 걸리지 않는 상태만 지닌 것도 치기만 하는 것이다', () => {
    for (const mob of ['talismoth', 'hippo', 'whirligig', 'cupphone'] as const) for (const id of helpsOf(mob)) expect(blowOf(id), mob).toBeGreaterThan(MOB_SKILLS[id].power);
  });

  it('치기만 하는 것은 몹일 때보다 세게 친다. 상태를 남기거나 빨아먹는 것은 몹일 때 그대로다', () => {
    for (const id of new Set(PALS.flatMap(helpsOf))) {
      const { power, gives, drain } = MOB_SKILLS[id];
      if (power === 0 || drain || (gives && SHARED.includes(gives.status))) expect(blowOf(id), id).toBe(power);
      else expect(blowOf(id), id).toBeGreaterThan(power * 1.5);
    }
  });

  it('되받아치는 적을 쳐도 되받아 맞지 않고, 왕은 때린 사람으로 세지 않는다', () => {
    const b = beside('fox');
    for (const x of foes(b)) x.stance = 'counter';
    const before = living(b, 'ally').map((u) => u.hp);
    const ev = turn(b);
    expect(helped(ev).length).toBeGreaterThan(0);
    expect(all(ev, 'melee').filter((e) => e.counter)).toEqual([]);
    expect(living(b, 'ally').map((u, i) => u.hp >= before[i]!)).toEqual([true, true, true, true]);
    expect(b.landed.filter((x) => x.by === BUDDY && !x.bonus)).toEqual([]);
  });

  it('적을 모두 쓰러뜨렸으면 뛰어들지 않는다', () => {
    const b = beside('fox', { mobs: ['fox'] });
    foe(b).hp = 1;
    const ev = still(b, { warrior: hit(foe(b)) });
    expect(b.over).toBe('win');
    expect(helped(ev)).toEqual([]);
  });

  it('길동무가 마지막 적을 쓰러뜨려도 싸움이 끝난다', () => {
    const b = beside('fox', { mobs: ['squirrel'] });
    foe(b).hp = 1;
    still(b);
    expect(b.over).toBe('win');
    expect(b.slain).toEqual(['squirrel']);
  });

  it('자는 적을 깨우지 않고, 많이 다친 사람이 있으면 고치는 것부터 한다', () => {
    const medic = PALS.find((m) => helpsOf(m).length > 1 && helpsOf(m).some((id) => MOB_SKILLS[id].heal) && helpsOf(m).some((id) => !MOB_SKILLS[id].heal))!;
    for (let seed = 1; seed <= 12; seed++) {
      const b = beside(medic, { seed });
      hero(b, 'mage').hp = 1;
      expect(all(helped(still(b)), 'mobskill').map((e) => MOB_SKILLS[e.skill].heal !== undefined), `${medic} ${seed}`).toEqual([true]);
    }
  });
});

describe('길동무 창의 글', () => {
  /** 글에 적힌 배수나 비율 */
  const numbers = (text: string): number[] => [...text.matchAll(/([\d.]+)(배|%)/g)].map(([, n, unit]) => (unit === '%' ? Number(n) / 100 : Number(n)));

  it('모든 길동무에게 언제 무엇을 하는지 적혀 있다', () => {
    for (const mob of PALS) for (const level of [1, BOND.length]) {
      const lines = helpLines(mob, level);
      expect(lines.length, mob).toBeGreaterThan(1);
      for (const x of lines) {
        expect(x, mob).not.toMatch(/undefined|NaN|null|: $|, $/);
        expect(x.length, `${mob} ${x}`).toBeGreaterThan(8);
      }
      expect(lines[0]).toContain(`${everyOf(mob, level)}턴마다`);
    }
  });

  it('치는 힘을 실제로 치는 만큼 적는다', () => {
    const fighters = PALS.filter((m) => helpsOf(m).length === 1 && MOB_SKILLS[helpsOf(m)[0]!].power > 0);
    expect(fighters.length).toBeGreaterThan(50);
    for (const mob of fighters) for (const [i, { force }] of BOND.entries()) {
      // 창에는 소수 한 자리까지 적는다
      expect(Math.abs(numbers(helpLines(mob, i + 1)[1]!)[0]! - blowOf(helpsOf(mob)[0]!) * force), mob).toBeLessThan(0.051);
    }
  });

  it('적힌 만큼 고친다', () => {
    const medics = PALS.filter((m) => helpsOf(m).length === 1 && MOB_SKILLS[helpsOf(m)[0]!].heal);
    expect(medics.length).toBeGreaterThan(2);
    for (const mob of medics) for (const level of [1, BOND.length]) {
      const b = beside(mob, { stage: level });
      hardy(b);
      for (const u of living(b, 'ally')) u.hp = 1000;
      const { heal } = MOB_SKILLS[helpsOf(mob)[0]!];
      const got = all(helped(still(b)), 'heal').map((e) => e.amount / 100_000);
      expect(got.length, mob).toBe(4);
      const want = heal! * NURSE * BOND[level - 1]!.force;
      for (const x of got) expect(x).toBeCloseTo(want, 3);
      expect(numbers(helpLines(mob, level)[1]!)[0], mob).toBeCloseTo(want, 1);
    }
  });
});

describe('떡 건네기', () => {
  it('멀쩡한 적보다 다친 적, 나쁜 상태에 걸린 적, 이미 먹은 적이 잘 따라온다', () => {
    const b = beside('mini');
    const u = foe(b);
    expect(oddsOf(b, u)).toBeCloseTo(FEED.base);
    u.hp = Math.round(u.maxHp / 2);
    expect(oddsOf(b, u)).toBeCloseTo(FEED.base + FEED.hurt / 2, 2);
    u.status.poison = 3;
    expect(oddsOf(b, u)).toBeCloseTo(FEED.base + FEED.hurt / 2 + FEED.ill, 2);
    u.mem.treated = 1;
    expect(oddsOf(b, u)).toBeCloseTo(FEED.base + FEED.hurt / 2 + FEED.ill + FEED.fed, 2);
    u.mem.treated = 50;
    expect(oddsOf(b, u)).toBe(FEED.most);
  });

  it('적힌 확률만큼 따라온다', () => {
    let came = 0;
    let want = 0;
    for (let seed = 1; seed <= 400; seed++) {
      const b = beside('mini', { seed, mobs: ['fox', 'fox'] });
      foe(b).hp = foe(b).maxHp * (seed % 10) * 0.1 + 1;
      want += oddsOf(b, foe(b));
      still(b, { warrior: feed(b) });
      came += b.tamed.length;
    }
    expect(Math.abs(came - want)).toBeLessThan(40);
  });

  /** 반드시 따라오거나 반드시 안 따라올 때까지 씨앗을 바꾼다 */
  function until(joins: boolean, ready: (b: Battle) => void = () => {}, mobs: MobId[] = ['fox', 'fox']): { b: Battle; ev: BattleEvent[] } {
    for (let seed = 1; seed < 200; seed++) {
      const b = beside('mini', { seed, mobs });
      ready(b);
      const ev = still(b, { warrior: feed(b) });
      if ((b.tamed.length > 0) === joins) return { b, ev };
    }
    throw new Error('그런 판이 없다');
  }

  it('따라온 적은 싸움에서 빠지고, 얻는 것은 쓰러뜨린 것과 같다', () => {
    const { b, ev } = until(true);
    expect(b.tamed).toEqual(['fox']);
    expect(living(b, 'enemy').length).toBe(1);
    expect(b.bag.meat).toBe(1);
    expect(all(ev, 'feed')).toMatchObject([{ uid: 'warrior', joins: true }]);
    const { b: other } = until(false);
    foe(other).hp = 1;
    other.coins = 0;
    const slay = still(other, { warrior: hit(foe(other)) });
    const gains = (list: BattleEvent[]): number[] => all(list, 'exp').filter((e) => e.uid === 'warrior').map((e) => e.gain);
    expect(gains(ev)).toEqual(gains(slay));
    expect(b.slain).toEqual(other.slain);
  });

  it('마지막 하나가 따라와도 이긴 것이다', () => {
    const { b } = until(true, () => {}, ['fox']);
    expect(b.over).toBe('win');
  });

  it('다른 누구보다 먼저 건넨다', () => {
    const { ev } = until(false, (b) => foes(b).forEach((u) => Object.assign(u, { spd: 9_999 })));
    const first = ev.findIndex((e) => e.t === 'act' && e.uid !== 'warrior');
    expect(ev.findIndex((e) => e.t === 'feed')).toBeLessThan(first < 0 ? ev.length : first);
  });

  it('느린 사람이 수비 자세로 건네도 먼저 베는 기술보다 앞선다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = beside('mini', { seed, mobs: ['fox', 'fox'] });
      const to = foe(b);
      to.hp = 1;
      const ev = still(b, { warrior: does({ kind: 'feed', target: to.uid }, 'guard'), rogue: cast(hero(b, 'rogue'), 'hide', to, 1, 'first') });
      expect(all(ev, 'feed').map((e) => e.target), `씨앗 ${seed}`).toEqual([to.uid]);
    }
  });

  it('지휘를 끄면 동료는 이번 턴에 떡을 먹이는 적을 살려 두고 다른 적을 친다', () => {
    let stayed = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const b = stage({ heroes: [...FOUR], mobs: ['fox', 'whitefox'], level: 31, seed, more: { feeds: true } });
      const to = foe(b);
      to.hp = Math.ceil(to.maxHp * 0.02);
      const orders = { warrior: feed(b, to) };
      const mates = chooseOrders(b, living(b, 'ally').filter((u) => u.uid !== 'warrior'), orders);
      const ev = turn(b, { ...orders, ...mates });
      expect(all(ev, 'feed').length, `씨앗 ${seed}`).toBe(1);
      // 사귀려는 적만 두고 다른 적은 그대로 친다
      expect(damage(ev, foe(b, 1)).length, `씨앗 ${seed}`).toBeGreaterThan(0);
      if (b.tamed.length > 0) continue;
      stayed++;
      expect(to.hp, `씨앗 ${seed}`).toBeGreaterThan(0);
    }
    expect(stayed).toBeGreaterThan(5);
  });

  /** 앞 턴에 떡을 먹고도 따라오지 않아, 이번에는 떡을 먹고도 하려던 일을 하는 적. 도적을 노린다 */
  function again(seed: number, mobs: MobId[], level = 31, ready?: (h: Hero) => void): Battle {
    const b = stage({ heroes: [...FOUR], mobs, level, seed, ready, more: { feeds: true } });
    b.round = 2;
    Object.assign(foe(b).mem, { treated: 1, treatAt: 1 });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack', target: 'rogue' }, tell: null });
    return b;
  }
  const mates = (b: Battle): Record<string, Order> => ((given) => ({ ...given, ...chooseOrders(b, living(b, 'ally').filter((u) => u.uid !== 'warrior'), given) }))({ warrior: feed(b) });

  it('떡으로 막지 못할 공격에 쓰러질 사람이 있으면, 떡을 건네는 적이라도 먼저 쓰러뜨린다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const spare = (hp: number): boolean => {
        const b = again(seed, ['squirrel']);
        foe(b).hp = 60;
        for (const id of ['mage', 'taoist'] as const) hero(b, id).hp = 0;
        const me = hero(b, 'rogue');
        me.hp = hp;
        me.mp = 0;
        const { cmd } = mates(b).rogue!;
        return !('target' in cmd && cmd.target === foe(b).uid);
      };
      expect([spare(1), spare(hero(again(seed, ['squirrel']), 'rogue').maxHp)], `씨앗 ${seed}`).toEqual([false, true]);
    }
  });

  it('떡을 건네는 적이 저를 노리면 동료는 반격 자세를 잡지 않는다', () => {
    for (let seed = 1; seed <= 40; seed++) {
      const b = again(seed, ['rat', 'rat']);
      foe(b).hp = 60;
      const orders = mates(b);
      expect(orders.rogue!.stance, `씨앗 ${seed}`).not.toBe('counter');
      const ev = turn(b, orders);
      if (b.tamed.length === 0) expect(damage(ev, foe(b)).length, `씨앗 ${seed}`).toBe(0);
    }
  });

  it('다른 적에게 맞을 몫을 빼고 한 대를 버티지 못할 사람이 있을 때만 위험하다고 본다', () => {
    /** 네 사람의 체력이 여우의 한 대의 몇 배일 때, 떡을 건네는 여우를 살려 두는지 */
    const spared = (blows: number, foxes: number): boolean => {
      const b = again(7, Array.from({ length: foxes }, () => 'fox' as const));
      for (const f of foes(b)) f.plan = { kind: 'attack' };
      for (const u of living(b, 'ally')) Object.assign(u, { evade: 0, hp: Math.round(plainDamage(b, foe(b), u, foe(b).atk, { kind: 'hit' }) * blows) });
      const v = look(b, hero(b, 'rogue'), { warrior: feed(b) });
      return wooed(v, v.foes.find((f) => f.uid === foe(b).uid)!);
    };
    expect(spared(1, 1), '한 마리가 한 대에 쓰러뜨린다').toBe(false);
    expect(spared(1.5, 1), '한 마리의 한 대는 버틴다').toBe(true);
    // 여우 넷이 앞줄의 둘을 반반으로 노린다. 다른 셋에게 한 대 반을 맞을 몫이다
    expect(spared(2.4, 4), '다른 셋에게 맞고 나면 한 대를 못 버틴다').toBe(false);
    expect(spared(3, 4), '네 대를 다 맞아야 쓰러진다').toBe(true);
  });

  it('먹물로 지울 기술까지 더해 위험하다고 보지 않는다', () => {
    for (let seed = 1; seed <= 40; seed++) {
      const b = again(seed, ['dhole', 'wilddog'], 31, (h) => void (h.charm = 'inkstone'));
      const [fed, other] = foes(b);
      fed!.hp = 60;
      Object.assign(other!, { plan: { kind: 'skill', skill: 'anklebite', target: 'rogue' }, tell: { text: MOB_SKILLS.anklebite.name, tone: 'warn' } });
      for (const id of ['mage', 'taoist'] as const) hero(b, id).hp = 0;
      const me = hero(b, 'rogue');
      const [bite, erased] = [plainDamage(b, fed!, me, fed!.atk, { kind: 'hit' }), plainDamage(b, other!, me, other!.atk * MOB_SKILLS.anklebite.power, { kind: 'skill' })];
      me.hp = Math.min(me.maxHp, Math.round(bite * 1.3 + erased * 0.3));
      expect(me.hp, '둘을 더하면 쓰러질 체력').toBeLessThan(bite + erased);
      const ev = turn(b, mates(b));
      if (b.tamed.length === 0) expect(damage(ev, fed!).length, `씨앗 ${seed}`).toBe(0);
    }
  });

  it('떡을 건네는 적이 앙갚음할 줄 알면, 동료는 반격 자세로 그 곁을 치지 않는다', () => {
    for (let seed = 1; seed <= 60; seed++) {
      const b = again(seed, ['snakehead', 'salmon'], 45, (h) => void Object.assign(h, { charm: 'cranesleeve' }, h.cls === 'rogue' && { slots: planOf('rogue', h.level, 2) }));
      const [fed] = foes(b);
      fed!.hp = 60;
      fed!.plan = { kind: 'idle' };
      for (const id of ['mage', 'taoist'] as const) hero(b, id).hp = 0;
      const ev = turn(b, mates(b));
      if (b.tamed.length === 0) expect(damage(ev, fed!).length, `씨앗 ${seed}`).toBe(0);
    }
  });

  it('어지러워도 고른 적에게 건넨다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = beside('mini', { seed, mobs: ['fox', 'fox', 'fox'] });
      hero(b, 'warrior').status.dizzy = 3;
      expect(all(still(b, { warrior: feed(b, foe(b, 2)) }), 'feed').map((e) => e.target)).toEqual([foe(b, 2).uid]);
    }
  });

  it('숨어 있어 겨눌 수 없는 적에게는 건넬 수 없다', () => {
    const hider = PALS.find((id) => MOBS[id].trait?.id === 'lurk')!;
    const b = beside('mini', { mobs: [hider, 'fox'] });
    expect(foe(b).mem.lurk).toBeTruthy();
    expect(feedable(b).map((x) => x.uid)).toEqual([foe(b, 1).uid]);
  });

  it('안 따라와도 처음 한 번은 하려던 일을 잊고, 두 번째에는 잊지 않는다', () => {
    let calm1 = 0;
    let bites = 0;
    for (let seed = 1; seed <= 60; seed++) {
      const b = stage({ heroes: [...FOUR], mobs: ['fox'], seed, more: { feeds: true } });
      tough(b);
      b.bag.meat = 9;
      const acts = (ev: BattleEvent[]): boolean => ev.some((e) => (e.t === 'melee' || e.t === 'mobskill') && e.uid === foe(b).uid);
      expect(distracted(b, foe(b))).toBe(true);
      const one = turn(b, { warrior: feed(b) });
      if (b.tamed.length > 0) continue;
      expect(acts(one)).toBe(false);
      calm1++;
      expect(distracted(b, foe(b))).toBe(false);
      const two = turn(b, { warrior: feed(b) });
      if (b.tamed.length === 0 && acts(two)) bites++;
    }
    expect(calm1).toBeGreaterThan(20);
    expect(bites).toBeGreaterThan(5);
  });

  it('쓰러진 것을 먹고 세지는 독수리에게 떡을 주어도 세지지 않고, 세진 독수리가 떡을 더 잘 받는 것도 아니다', () => {
    const { b } = until(false, () => {}, ['vulture', 'fox']);
    const fresh = beside('mini', { mobs: ['vulture', 'fox'] });
    expect(blow(b, foe(b), hero(b, 'warrior'), 'normal')).toBe(blow(fresh, foe(fresh), hero(fresh, 'warrior'), 'normal'));
    foe(fresh).mem.fed = 2;
    expect(oddsOf(fresh, foe(fresh))).toBeCloseTo(FEED.base);
    expect(distracted(fresh, foe(fresh))).toBe(true);
  });

  it('한 턴에 여럿이 건네도 저마다 고를 때 적힌 확률로 따라오고, 그 턴에 먹인 몫은 다음 턴부터 듣는다', () => {
    const b = beside('mini', { mobs: ['fox', 'fox'] });
    const u = foe(b);
    const odds = oddsOf(b, u);
    let third = 0;
    for (let seed = 1; seed <= 300; seed++) {
      const c = beside('mini', { seed, mobs: ['fox', 'fox'] });
      c.bag.meat = 9;
      const ev = still(c, { warrior: feed(c), rogue: feed(c), mage: feed(c) });
      const fed = all(ev, 'feed');
      if (fed.length < 3) continue;
      third += fed[2]!.joins ? 1 : 0;
      if (c.tamed.length === 0) {
        expect(foe(c).mem.treated).toBe(1);
        expect(oddsOf(c, foe(c))).toBeCloseTo(odds + FEED.fed);
      }
    }
    // 앞의 둘이 실패한 판 가운데 셋째가 데려온 몫
    const reached = 300 * (1 - odds) ** 2;
    expect(third / reached).toBeGreaterThan(odds * 0.5);
    expect(third / reached).toBeLessThan(odds * 1.6);
  });

  it('건네려던 적이 앞사람을 따라나섰으면 다른 적에게 건네지 않고 아낀다', () => {
    let saved = 0;
    for (let seed = 1; seed <= 80; seed++) {
      const b = beside('mini', { seed, mobs: ['fox', 'fox'] });
      foe(b).hp = 1;
      b.bag.meat = 5;
      const to = foe(b).uid;
      const ev = still(b, { warrior: feed(b), rogue: feed(b) });
      expect(all(ev, 'feed').every((e) => e.target === to)).toBe(true);
      if (all(ev, 'feed').length > 1) continue;
      saved++;
      expect(b.bag.meat).toBe(4);
    }
    expect(saved).toBeGreaterThan(20);
  });

  it('떡이 하나뿐이면 둘이 건네도 하나만 먹인다', () => {
    const b = beside('mini', { mobs: ['fox', 'fox'] });
    b.bag.meat = 1;
    const ev = still(b, { warrior: feed(b), rogue: feed(b, foe(b, 1)) });
    expect(all(ev, 'feed').length).toBe(1);
    expect(b.bag.meat).toBe(0);
  });

  it('왕과 그 곁의 것, 심긴 것, 사람이던 것은 받지 않는다', () => {
    for (const id of BESTIARY_IDS.filter(isBoss)) expect(followable(id), id).toBe(false);
    for (const id of ['orb', 'ginsengleaf', 'husk', 'mini', 'straw'] as MobId[]) if (id in MOBS) expect(followable(id), id).toBe(false);
    for (const id of BESTIARY_IDS) if (MOBS[id].was) expect(followable(id), id).toBe(false);
  });
});

describe('사귀고 데리고 다니기', () => {
  it('이튿날의 소식을 들은 뒤 처음 이기면 작은 불가살이가 첫 길동무가 된다', () => {
    const run = squad('warrior', 31);
    expect(sceneFor(run, { at: 'won' })).toBeNull();
    run.loop = 1;
    expect(sceneFor(run, { at: 'won' })).toBeNull();
    raiseFlag(run, 'scene:update');
    const { meat } = run.bag;
    expect(befriending(run)).toBe(false);
    expect(openBattle(run, place(run, ['fox']), false)).toMatchObject({ buddy: null, feeds: false });
    markSeen(run, sceneFor(run, { at: 'won' })!);
    expect(befriending(run)).toBe(true);
    expect([buddyOf(run), bondOf(run, FIRST.mob), run.bag.meat]).toEqual([FIRST.mob, 1, meat + FIRST.treat]);
    expect(sceneFor(run, { at: 'won' })).toBeNull();
    expect(openBattle(run, place(run, ['fox']), false)).toMatchObject({ buddy: { mob: FIRST.mob, stage: 1 }, feeds: true });
  });

  it('첫 바퀴에는 떡을 건넬 수 없고, 길동무도 없다', () => {
    const run = squad('warrior', 12);
    const b = openBattle(run, place(run, ['fox', 'fox']), false);
    expect([b.buddy, b.feeds, feedable(b)]).toEqual([null, false, []]);
  });

  it('왕과 주인에게는 건넬 수 없지만 길동무는 거든다', () => {
    const run = friendly();
    const b = openBattle(run, { ...place(run, ['gumiho']), boss: true }, false);
    expect(b.feeds).toBe(false);
    expect(b.buddy?.mob).toBe(FIRST.mob);
  });

  it('다시 커진 불가살이와 싸울 때는 작은 불가살이가 없다', () => {
    const run = friendly();
    const facing = (): Battle => openBattle(run, { ...place(run, ['bulgasari']), boss: true }, false);
    expect(facing().buddy).toBeNull();
    tally(run, 'buddy:fox');
    takeAlong(run, 'fox');
    expect(facing().buddy?.mob).toBe('fox');
  });

  it('함께 이길 때마다 정이 들고, 적힌 수가 되면 깊어진다', () => {
    const run = friendly();
    for (const [i, x] of BOND.entries()) {
      while (bondOf(run, FIRST.mob) < x.at) win(run, place(run, ['squirrel']));
      expect(companion(run)?.stage).toBe(i + 1);
      expect(bondStage(x.at - 1)).toBe(i);
    }
    // 두고 간 것과는 정이 들지 않는다
    tally(run, 'buddy:fox');
    takeAlong(run, 'fox');
    const was = bondOf(run, FIRST.mob);
    win(run, place(run, ['squirrel']));
    expect([bondOf(run, FIRST.mob), bondOf(run, 'fox')]).toEqual([was, 2]);
  });

  it('처음 따라온 것과는 정이 1이고, 이미 사귄 것에게 또 주면 더 든다. 져도 남는다', () => {
    const run = friendly();
    takeAlong(run, null);
    const g = place(run, ['fox', 'fox']);
    const b = openBattle(run, g, false);
    Object.assign(b, { over: 'lose', tamed: ['fox', 'fox'] });
    closeBattle(run, b, g);
    expect(bondOf(run, 'fox')).toBe(1 + FEED.again);
    expect(buddiesOf(run)).toEqual([FIRST.mob, 'fox']);
  });

  it('싸우다 얻은 먹을 것은 이겨야 남는다. 들고 간 것과 그 사이에 먹은 것은 그대로 셈한다', () => {
    const run = friendly();
    const fetcher = PALS.find((id) => helpsOf(id).some((s) => MOB_SKILLS[s].brings === FEED.item))!;
    tally(run, `buddy:${fetcher}`);
    takeAlong(run, fetcher);
    const left = (over: 'win' | 'flee' | 'lose', eaten: number): number => {
      const r = copy(run);
      r.bag[FEED.item] = 3;
      const g = place(r, ['squirrel']);
      const b = openBattle(r, g, false);
      calm(b);
      still(b);
      expect(b.bag[FEED.item]).toBe(4);
      b.bag[FEED.item] -= eaten;
      b.over = over;
      const got = closeBattle(r, b, g);
      return r.bag[FEED.item] - (got?.items[FEED.item] ?? 0);
    };
    expect([left('win', 0), left('flee', 0), left('lose', 0), left('flee', 1), left('flee', 2)]).toEqual([4, 3, 3, 3, 2]);
  });

  it('깨진 길동무가 든 저장본은 잇지 않고, 길동무를 모르는 판과 제대로 사귄 판은 잇는다', () => {
    const run = friendly();
    const with_ = (change: (r: Run) => void): Run | null => {
      const r = copy(run);
      change(r);
      return restore(r);
    };
    expect(restore(copy(second()))).not.toBeNull();
    expect(with_(() => {})).not.toBeNull();
    expect(with_((r) => ((r.tally['buddy:fox'] = 3), takeAlong(r, 'fox')))).not.toBeNull();
    expect(with_((r) => takeAlong(r, null))).not.toBeNull();
    expect(with_((r) => (takeAlong(r, null), delete r.tally[`buddy:${FIRST.mob}`]))).toBeNull();
    expect(with_((r) => (r.tally['buddy:oops'] = 1))).toBeNull();
    expect(with_((r) => (r.tally['buddy:gumiho'] = 1))).toBeNull();
    expect(with_((r) => (r.tally['buddy:fox'] = 0))).toBeNull();
    expect(with_((r) => (r.tally['buddy:fox'] = 1.5))).toBeNull();
    expect(with_((r) => takeAlong(r, 'fox'))).toBeNull();
    expect(with_((r) => ((r.tally['buddy:fox'] = 1), r.flags.push('buddy:fox')))).toBeNull();
  });

  it('한 번에 하나만 데리고 다닌다', () => {
    const run = friendly();
    tally(run, 'buddy:fox');
    takeAlong(run, 'fox');
    expect(run.flags.filter((f) => f.startsWith('buddy:'))).toEqual(['buddy:fox']);
    takeAlong(run, null);
    expect([buddyOf(run), companion(run)]).toEqual([null, null]);
    expect(flagged(run, 'scene:buddy')).toBe(true);
  });

  it('두고 온 것은 정이 깊은 것부터 마을에 나와 있고, 그림을 모두 받는다', () => {
    const run = friendly();
    const pals = PALS.filter((m) => m !== FIRST.mob).slice(40, 52);
    pals.forEach((m, i) => tally(run, `buddy:${m}`, i + 1));
    takeAlong(run, pals.at(-1)!);
    goTown(run);
    const out = folkOf(run).filter((f) => f.kind === 'buddy');
    expect(out.map((f) => f.id)).toEqual(pals.slice(0, -1).reverse().slice(0, TOWN_YARD.length));
    expect(new Set(out.map((f) => `${f.x},${f.y}`)).size).toBe(TOWN_YARD.length);
    const lands = landsHere(run);
    for (const m of [...out.map((f) => f.id as MobId), pals.at(-1)!]) for (const land of landsOf([m])) expect(lands).toContain(land);
  });

  it('어느 땅에서 데려온 것이든 거드는 효과의 그림을 함께 받는다', () => {
    const common = new Set(['fx', 'fx2', 'fx3', 'fx4', 'fx5', 'fx6']);
    for (const mob of PALS) {
      expect(mobSheet(mob)).toBeDefined();
      const got = new Set(landsOf([mob]).filter(isDen).flatMap((d) => denSheets(d)));
      for (const id of helpsOf(mob)) {
        const { sheet } = ATLAS.fx[MOB_SKILLS[id].fx]!;
        expect(common.has(sheet) || got.has(sheet), `${mob} ${id}`).toBe(true);
      }
    }
  });

  it('연습장에서도 거들지만 떡은 건넬 수 없고, 정도 들지 않는다', () => {
    const run = friendly();
    const b = openYard(run, rivalsOf(run)[0]!, 3);
    expect(b.buddy?.mob).toBe(FIRST.mob);
    expect(feedable(b)).toEqual([]);
    expect(leader(run).uid).toBe('me');
  });

  it('연습장에서 길동무가 건 독과 불은 누구의 몫도 아니다', () => {
    const run = friendly();
    for (const status of ['poison', 'burn'] as const) {
      let stung = 0;
      for (const mob of PALS.filter((id) => helpsOf(id).some((x) => MOB_SKILLS[x].gives?.status === status))) {
        run.tally[`buddy:${mob}`] = 1;
        takeAlong(run, mob);
        const b = openYard(run, rivalsOf(run)[0]!, 3);
        const ledger = new Ledger(b);
        for (let i = 0; i < 5; i++) {
          const ev = turn(b, { warrior: REST, rogue: REST, mage: REST, taoist: REST });
          ledger.read(ev);
          stung += all(ev, 'damage').filter((e) => e.kind === status).length;
        }
        expect(Object.values(ledger.drill.people).map((p) => p.dealt), mob).toEqual([0, 0, 0, 0]);
      }
      expect(stung, status).toBeGreaterThan(0);
    }
  });
});
