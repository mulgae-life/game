import { describe, expect, it } from 'vitest';
import { BUDDY, distracted, dueIn, feedable, living, plainDamage } from '../src/core/battle';
import { bondOf, buddyOf, folkOf, goTown, openBattle, raiseFlag, takeAlong, tally, type Run } from '../src/core/run';
import type { Battle, BattleEvent, Elem, KingId, MobId, Unit } from '../src/core/types';
import { openYard, rivalsOf } from '../src/core/yard';
import { BESTIARY_IDS } from '../src/data/bestiary';
import { FEED, FIRST, LUNGE, NURSE, blowOf, followable, helpsOf } from '../src/data/buddies';
import { HELPS } from '../src/data/helps';
import { MOBS, escortOf, isBoss, keeperOf, planted } from '../src/data/mobs';
import { MOB_SKILLS } from '../src/data/skills';
import { all, calm, cast, damage, does, foe, foes, hardy, hero, hit, stage, still, turn } from './kit';
import { place, squad } from './play';

// 길동무가 거드는 일을 하나씩 실제 싸움에서 본다

const FOUR = ['warrior', 'rogue', 'mage', 'taoist'] as const;
interface Side {
  mobs?: MobId[];
  seed?: number;
  level?: number;
  boss?: KingId;
}
function beside(mob: MobId | null, { mobs = ['fox', 'fox', 'firefox'], seed = 7, level = 1, boss }: Side = {}): Battle {
  const b = stage({ heroes: [...FOUR], mobs, seed, boss, more: { buddy: mob && { mob, stage: level }, feeds: true } });
  calm(b);
  return hardy(b);
}
function helped(ev: BattleEvent[]): BattleEvent[] {
  const from = ev.findIndex((e) => e.t === 'buddy');
  return from < 0 ? [] : ev.slice(from, ev.findIndex((e, i) => i > from && e.t === 'leave' && e.uid === BUDDY) + 1);
}
const struck = (ev: BattleEvent[]): string[] => all(helped(ev), 'mobskill').flatMap((e) => e.targets).concat(all(helped(ev), 'melee').map((e) => e.target));
/** 이런 일 하나만 할 줄 아는 길동무 */
function only(want: (s: (typeof MOB_SKILLS)[keyof typeof MOB_SKILLS]) => unknown): MobId {
  const mob = BESTIARY_IDS.filter(followable).find((m) => helpsOf(m).length === 1 && want(MOB_SKILLS[helpsOf(m)[0]!]));
  if (!mob) throw new Error('그런 길동무가 없다');
  return mob;
}
const middle = (list: number[]): number => [...list].sort((a, c) => a - c)[Math.floor(list.length / 2)]!;

describe('쓸 데가 있을 때만 쓴다', () => {
  const cheerer = only((s) => s.reach === 'mates' && s.gives);
  const cheer = MOB_SKILLS[helpsOf(cheerer)[0]!].gives!.status;
  /** 할 일이 없는 자리와 있는 자리 */
  const cases: [string, MobId, (b: Battle) => void, (b: Battle) => void][] = [
    ['고치기', only((s) => s.heal && !s.washes), () => {}, (b) => void (hero(b, 'mage').hp = 100)],
    ['일으키기', only((s) => s.raises), () => {}, (b) => void (hero(b, 'mage').hp = 0)],
    ['감싸기', only((s) => s.wraps), (b) => living(b, 'ally').forEach((u) => (u.mem.shell = 3)), () => {}],
    ['마력', only((s) => s.refills), () => {}, (b) => living(b, 'ally').forEach((u) => (u.mp = 0))],
    ['기세', only((s) => s.rouses), (b) => void (b.momentum = 100), (b) => void (b.momentum = 0)],
    ['북돋기', cheerer, (b) => living(b, 'ally').forEach((u) => (u.status[cheer] = 9)), () => {}],
    ['씻기', only((s) => s.washes), () => {}, (b) => void Object.assign(hero(b, 'mage'), { status: { poison: 9 }, sting: { poison: 1 } })],
  ];

  it.each(cases)('%s: 할 일이 없으면 대신 적에게 달려든다', (_, mob, idle, needed) => {
    const calmly = beside(mob);
    idle(calmly);
    const ev = helped(still(calmly));
    expect(all(ev, 'mobskill')).toEqual([]);
    expect(all(ev, 'melee').length).toBe(1);
    const busy = beside(mob);
    needed(busy);
    // 쉬면 체력과 마력이 차므로 지키고 있는다
    const guard = does({ kind: 'attack', target: foe(busy).uid }, 'guard');
    expect(all(helped(still(busy, { warrior: guard, rogue: guard, mage: guard, taoist: guard })), 'mobskill').map((e) => e.skill)).toEqual(helpsOf(mob));
  });

  it('고칠 줄도 칠 줄도 아는 길동무는 조금 다친 정도로는 고치기만 하지 않는다', () => {
    const both = BESTIARY_IDS.filter(followable).find((m) => helpsOf(m).some((id) => MOB_SKILLS[id].heal) && helpsOf(m).some((id) => MOB_SKILLS[id].power > 0))!;
    const heals = (share: number): number => Array.from({ length: 24 }, (_, seed) => {
      const b = beside(both, { seed: seed + 1 });
      for (const u of living(b, 'ally')) u.hp = u.maxHp * share;
      return all(helped(still(b)), 'mobskill').filter((e) => MOB_SKILLS[e.skill].heal).length;
    }).reduce((a, c) => a + c, 0);
    expect(heals(0.3)).toBe(24);
    expect(heals(0.8)).toBeGreaterThan(4);
    expect(heals(0.8)).toBeLessThan(20);
  });
});

describe('누구를 얼마나 치는지', () => {
  /** 일행의 평균 공격으로 power배를 친 것의 몇 배가 들어갔는지. 피해의 운이 있어 여러 판의 가운뎃값을 본다 */
  const dealt = (mob: MobId, mobs: MobId[], power: number, elem?: Elem): number =>
    middle(Array.from({ length: 15 }, (_, i) => {
      const b = beside(mob, { mobs, seed: i + 1 });
      const got = damage(helped(still(b)), foe(b))[0]!;
      const mean = living(b, 'ally').reduce((n, u) => n + u.atk, 0) / 4;
      const from: Unit = { ...structuredClone(hero(b, 'warrior')), arts: [], charm: null, power: 0, stance: 'normal', status: {}, atk: mean };
      // 다음 턴의 자세를 벌써 잡고 있다
      return got / plainDamage(b, from, { ...foe(b), stance: 'normal' }, mean * power, { kind: 'skill', sure: true, wide: true, bonus: true, elem });
    }));

  it('힘은 일행의 평균이다', () => {
    const plain = only((s) => s.power > 1 && s.reach === 'near' && !s.elem && !s.gives && !s.drain && !s.brace);
    expect(dealt(plain, ['fox'], blowOf(helpsOf(plain)[0]!))).toBeCloseTo(1, 1);
  });

  it('얼음을 부리는 길동무는 얼음에 약한 적을 그만큼 더 아프게 친다', () => {
    const icy = only((s) => s.power > 0 && s.elem === 'ice');
    const soft = BESTIARY_IDS.filter(followable).find((m) => (MOBS[m].bane?.[0]?.ice ?? 1) >= 1.4 && !MOBS[m].trait)!;
    expect(soft).toBeDefined();
    expect(dealt(icy, [soft], blowOf(helpsOf(icy)[0]!), 'ice')).toBeCloseTo(1, 1);
  });

  it('할 일이 없어 달려들 때는 정해진 힘으로 친다', () => {
    const healer = only((s) => s.heal && !s.washes);
    expect(dealt(healer, ['fox'], LUNGE)).toBeCloseTo(1, 1);
  });

  it('가장 다친 적을 친다', () => {
    const b = beside('fox');
    foe(b, 1).hp *= 0.5;
    expect(struck(still(b))).toEqual([foe(b, 1).uid]);
  });

  it('앞줄을 치는 것은 뒷줄에 닿지 않고, 앞줄이 비었으면 뒷줄을 친다', () => {
    const front = only((s) => s.power > 0 && s.reach === 'front' && !s.gives);
    const b = beside(front);
    const rows = foes(b).map((u) => u.row);
    expect(new Set(rows).size).toBe(2);
    expect(struck(still(b))).toEqual(foes(b).filter((u) => u.row === 0).map((u) => u.uid));
    const bare = beside(front);
    for (const u of foes(bare)) if (u.row === 0) u.hp = 0;
    expect(struck(still(bare))).toEqual(foes(bare).filter((u) => u.row === 1).map((u) => u.uid));
  });

  it('자는 판다를 깨우지 않는다. 하나를 칠 때도 모두를 칠 때도 그렇다', () => {
    const wide = only((s) => s.power > 0 && s.reach === 'all');
    for (const mob of ['fox', wide] as MobId[]) {
      const b = beside(mob, { mobs: ['panda', 'fox'] });
      const [panda, other] = [foe(b), foe(b, 1)];
      panda.hp *= 0.2;
      expect(MOBS.panda.trait?.id).toBe('lazy');
      expect(struck(still(b)), mob).toEqual([other.uid]);
    }
  });

  it('건드리면 안 되는 산삼 잎은 하나를 칠 때도 모두를 칠 때도 두고 간다. 잎만 남으면 나서지 않는다', () => {
    const bait = (Object.keys(MOBS) as MobId[]).find((m) => MOBS[m].trait?.id === 'bait')!;
    const wide = only((s) => s.power > 0 && s.reach === 'all');
    for (const mob of ['fox', wide] as MobId[]) {
      const b = beside(mob, { mobs: [bait, 'fox'] });
      foe(b).hp *= 0.2;
      expect(struck(still(b)), mob).toEqual([foe(b, 1).uid]);
      expect(all(still(beside(mob, { mobs: [bait, bait] })), 'buddy'), mob).toEqual([]);
    }
  });

  it('떡을 먹인 적은 다른 적이 있는 동안 치지 않는다', () => {
    const b = beside('fox');
    Object.assign(foe(b).mem, { treated: 1 });
    foe(b).hp *= 0.2;
    foe(b, 1).hp *= 0.6;
    expect(struck(still(b))).toEqual([foe(b, 1).uid]);
    // 모두를 치는 것도 비켜 간다
    const c = beside(only((s) => s.power > 0 && s.reach === 'all'));
    foe(c).mem.treated = 1;
    expect(struck(still(c)).includes(foe(c).uid)).toBe(false);
    expect(struck(still(beside(only((s) => s.power > 0 && s.reach === 'all')))).length).toBeGreaterThan(1);
  });

  it('편을 드는 왕이 길동무를 앞줄 사람으로 세지 않는다', () => {
    const boss: KingId = 'batlord';
    const side = (mob: MobId | null): unknown => {
      const b = beside(mob, { mobs: [boss], boss, seed: 3 });
      turn(b, { mage: hit(foe(b)), taoist: hit(foe(b)) });
      return foe(b).mem.friend;
    };
    expect(side('fox')).toBe(side(null));
    expect(side(null)).toBeDefined();
  });

  it('나설 차례여도 별똥별이 마지막 적을 쓰러뜨린 턴에는 뛰어들지 않는다', () => {
    // 적이 없어도 할 일이 있는 것으로 본다
    const magpie = only((s) => s.coins);
    let due = 0;
    for (let round = 1; round <= 5; round++) {
      const b = beside(magpie, { mobs: ['fox'] });
      while (b.round < round) still(b);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      let turnNow = false;
      let ev: BattleEvent[] = [];
      while (!b.over && b.round < 12) {
        foe(b).hp = 1;
        turnNow = dueIn(b) === 0;
        ev = still(b);
      }
      expect(b.over, `${round}턴`).toBe('win');
      if (!turnNow) continue;
      due++;
      expect(all(ev, 'buddy'), `${round}턴`).toEqual([]);
    }
    expect(due).toBeGreaterThan(0);
  });

  it('때린 사람 수를 세는 왕들이 길동무를 세지 않는다', () => {
    for (const boss of ['millotter', 'stargazer', 'cranescholar', 'finalking'] as KingId[]) {
      const after = (mob: MobId | null): unknown[] => {
        const b = beside(mob, { mobs: [boss, ...escortOf(boss)], boss, seed: 3 });
        for (const u of foes(b).slice(1)) Object.assign(u, { hp: 0 });
        const was = { ...foe(b).mem };
        turn(b);
        return [foe(b).mem.gauge ?? 0, was.gauge ?? 0, b.landed.filter((x) => x.by === BUDDY && !x.bonus)];
      };
      // 할 줄 아는 것으로 치든 그냥 달려들든 마찬가지다
      for (const mob of ['fox', only((s) => s.heal && !s.washes)] as MobId[]) expect(after(mob), `${boss} ${mob}`).toEqual(after(null));
    }
  });
});

describe('주고 얻는 것', () => {
  it('까치는 돈을, 족제비는 떡을 가져온다. 연습장에서는 얻는 것이 없다', () => {
    const rich = only((s) => s.coins);
    const b = beside(rich);
    const { coins } = b;
    const ev = still(b);
    expect(b.coins).toBeGreaterThan(coins);
    expect(all(helped(ev), 'log').some((e) => e.text.includes(String(b.coins - coins)))).toBe(true);
    const thief = only((s) => s.brings);
    const c = beside(thief);
    const { meat } = c.bag;
    still(c);
    expect(c.bag.meat).toBe(meat + 1);

    for (const mob of [rich, thief]) {
      const run = squad('warrior', 31);
      raiseFlag(run, 'scene:buddy');
      tally(run, `buddy:${mob}`);
      takeAlong(run, mob);
      const y = openYard(run, rivalsOf(run)[0]!, 3);
      const before = [y.coins, y.bag.meat];
      const evs = turn(y);
      expect(all(evs, 'mobskill').some((e) => e.uid === BUDDY), mob).toBe(true);
      expect([y.coins, y.bag.meat], mob).toEqual(before);
    }
  });

  it('나쁜 상태를 씻는다', () => {
    const b = beside(only((s) => s.washes));
    for (const u of living(b, 'ally')) Object.assign(u, { status: { curse: 9 } });
    still(b);
    expect(living(b, 'ally').map((u) => u.status.curse ?? 0)).toEqual([0, 0, 0, 0]);
  });

  it('빨아먹은 것은 가장 다친 사람이 받는다', () => {
    const b = beside(only((s) => s.drain));
    hero(b, 'mage').hp = 10;
    const ev = helped(still(b));
    const { drain } = MOB_SKILLS[all(ev, 'mobskill')[0]!.skill];
    const got = all(ev, 'heal');
    expect(got.map((e) => e.uid)).toEqual(['mage']);
    expect(got[0]!.amount / (damage(ev, foe(b))[0]! * drain! * NURSE)).toBeCloseTo(1, 1);
  });

  it('상태를 적힌 확률만큼 남긴다', () => {
    const mob = only((s) => s.power > 0 && s.reach !== 'all' && s.gives?.chance === 0.5);
    const { status } = MOB_SKILLS[helpsOf(mob)[0]!].gives!;
    let left = 0;
    for (let seed = 1; seed <= 200; seed++) {
      const b = beside(mob, { mobs: ['fox'], seed });
      left += all(helped(still(b)), 'status').filter((e) => e.uid === foe(b).uid && e.status === status && e.on).length;
    }
    expect(left).toBeGreaterThan(70);
    expect(left).toBeLessThan(130);
  });

  it('왕은 홀리지 않는다', () => {
    const lurer = BESTIARY_IDS.filter(followable).find((m) => helpsOf(m).some((id) => MOB_SKILLS[id].gives?.status === 'charm'))!;
    const charmed = (boss: KingId | undefined): number => Array.from({ length: 40 }, (_, seed) => {
      const b = beside(lurer, { mobs: boss ? [boss] : ['fox'], boss, seed: seed + 1 });
      const ev = helped(boss ? turn(b) : still(b));
      return all(ev, 'status').filter((e) => e.status === 'charm' && e.on).length;
    }).reduce((a, c) => a + c, 0);
    expect(charmed(undefined)).toBeGreaterThan(5);
    expect(charmed('bullfrog')).toBe(0);
    // 헛걸음하지 않고 대신 달려든다
    const b = beside(lurer, { mobs: ['bullfrog'], boss: 'bullfrog' });
    expect(all(helped(turn(b)), 'melee').length).toBe(1);
  });
});

describe('떡을 받는 것과 받지 않는 것', () => {
  it('왕, 불려 나온 것, 숨은 것에게는 건넬 수 없다', () => {
    const b = beside(null, { mobs: ['bullfrog', 'fox', 'fox', 'fox'] });
    const [king, plain, called, under] = foes(b) as [Unit, Unit, Unit, Unit];
    called.mem.hollow = 1;
    under.status.under = 3;
    expect(isBoss(king.mob)).toBe(true);
    expect(feedable(b).map((u) => u.uid)).toEqual([plain.uid]);
  });

  it('기를 모으는 적과 이미 움직인 적은 하던 일을 잊지 않는다', () => {
    const b = beside(null);
    const u = foe(b);
    expect(distracted(b, u)).toBe(true);
    u.charging = { skill: 'slam' as never, target: null as never } as never;
    expect(distracted(b, u)).toBe(false);
    u.charging = null;
    u.mem.acted = b.round;
    expect(distracted(b, u)).toBe(false);
  });

  it('떡을 먹는 적은 반격 자세도 푼다', () => {
    let seen = 0;
    for (let seed = 1; seed <= 20; seed++) {
      const b = beside(null, { mobs: ['fox', 'fox'], seed });
      for (const u of foes(b)) Object.assign(u, { stance: 'counter', plan: { kind: 'idle' } });
      const ev = turn(b, { warrior: does({ kind: 'feed', target: foe(b).uid }), rogue: hit(foe(b)) });
      if (b.tamed.length > 0) continue;
      seen++;
      expect(all(ev, 'melee').filter((e) => e.counter)).toEqual([]);
    }
    expect(seen).toBeGreaterThan(5);
  });

  it('따라올 수 있는 것은 218종이고, 저만 아는 기술로 거드는 것은 없다', () => {
    const pals = BESTIARY_IDS.filter(followable);
    expect(pals.length).toBe(218);
    for (const id of BESTIARY_IDS) if (isBoss(id) || planted(id) || keeperOf(id) || MOBS[id].was) expect(followable(id), id).toBe(false);
    for (const id of pals) if (!HELPS[id]) for (const s of helpsOf(id)) expect([MOB_SKILLS[s].reach === 'self', MOB_SKILLS[s].needs, MOB_SKILLS[s].rallies], `${id} ${s}`).toEqual([false, undefined, undefined]);
  });
});

describe('마을과 가방', () => {
  it('작은 불가살이는 제자리가 따로 있어 두고 와도 놀이터에는 없다', () => {
    const run: Run = squad('warrior', 31);
    raiseFlag(run, 'scene:buddy');
    tally(run, `buddy:${FIRST.mob}`);
    tally(run, 'buddy:fox');
    takeAlong(run, 'fox');
    goTown(run);
    expect(folkOf(run).filter((f) => f.kind === 'buddy')).toEqual([]);
    expect([buddyOf(run), bondOf(run, FIRST.mob)]).toEqual(['fox', 1]);
  });

  it('싸움에서 쓴 떡만큼 줄고, 길동무가 가져온 것은 는다', () => {
    const run = squad('warrior', 31);
    raiseFlag(run, 'scene:buddy');
    run.bag[FEED.item] = 5;
    const b = openBattle(run, place(run, ['fox', 'fox']), false);
    calm(b);
    still(b, { warrior: does({ kind: 'feed', target: foe(b).uid }) });
    expect(b.bag[FEED.item]).toBe(4);
  });
});
