import { describe, expect, it } from 'vitest';
import { ENVIED, aimable, blockedBy, casts, forecast, hangs, has, lineOf, living, placed, remains, resolveRound, skillTargets, surgeOf, waitOf, watched } from '../src/core/battle';
import { foeTarget } from '../src/core/battle/foes';
import { chooseOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { courtWorth, foiled } from '../src/core/ai/kings';
import { incoming, look } from '../src/core/ai/view';
import { openBattle } from '../src/core/run';
import { CHARMS } from '../src/data/gear';
import type { Feast, Hex, Hoard, Queue, Tie, Turncoat } from '../src/data/kings';
import { MOBS, escortOf } from '../src/data/mobs';
import { MOB_SKILLS, SKILLS } from '../src/data/skills';
import { STATUSES, STATUS_IDS, statusOf } from '../src/data/status';
import { TRAITS, traitDef } from '../src/data/traits';
import type { Bag, Battle, BattleEvent, BossId, CharmId, ClassId, DenMob, KingId, MobId, MobSkillId, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { REST, all, at, blow, cast, court, damage, does, foe, foes, freeze, hero, hit, near, pit, plan, prey, rule, said, stage, still, sum, tough, turn, until } from './kit';
import { outfit, place, squad } from './play';

// 달 없는 절 둘레의 사냥터에서 처음 나오는 성질과 왕과 노리개. 수치는 자료(data/traits, data/kings, data/gear, data/status)에서 읽는다

const EMPTY: Bag = { meat: 0, wine: 0, ginseng: 0, talisman: 0, acorn: 0 };
const PARTY: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'];
/** 다른 누구보다 먼저 움직이는 사람 */
const quick = (u: Unit): Unit => Object.assign(u, { spd: 9_999 });
/** 쓰러지지 않는 사람들 */
const hardy = (b: Battle, hp = 100_000): Battle => {
  for (const u of living(b, 'ally')) Object.assign(u, { hp, maxHp: hp });
  return b;
};
/** 이 적이 이 기술을 쓰려 한다 */
const will = (u: Unit, skill: MobSkillId, target?: string): Unit => Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill, target } });
/** 쓰러진 것에 쓰는 기술 */
const TRAIT_SKILL = { vulture: 'gobbleup', burier: 'bierbell' } as const;
/** 한 대에 쓰러질 만큼만 남긴다 */
const frail = (u: Unit): Unit => Object.assign(u, { hp: 1 });
const fell = (ev: BattleEvent[], u: Unit): boolean => all(ev, 'down').some((e) => e.uid === u.uid);
const forms = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'form').filter((e) => e.uid === u.uid).map((e) => e.form);
const marks = (ev: BattleEvent[], s: StatusId, on = true): string[] => all(ev, 'status').filter((e) => e.status === s && e.on === on).map((e) => e.uid);
const used = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'mobskill').filter((e) => e.uid === u.uid).map((e) => e.skill);

describe('비웃음', () => {
  it('곁의 적이 쓰러질 때마다 더 아프게 때리되, 끝이 있다', () => {
    const b = pit(['warrior'], ['hyena', 'dustbug', 'moneybug', 'pupa', 'kaloula']);
    const [u, me] = [foe(b), hero(b, 'warrior')];
    const { by, most } = TRAITS.cackle;
    const bites = (): number => blow(b, u, me, 'normal');
    const first = bites();
    for (let i = 1; i <= 4; i++) {
      still(b, { warrior: hit(frail(foe(b, i))) });
      expect(bites() / first, `${i}마리`).toBeCloseTo(Math.min(most, 1 + by * i));
    }
  });
});

describe('먹어 치우기', () => {
  it('쓰러진 것을 하나씩 먹고, 그만큼 아물고 세진다', () => {
    const b = pit(['warrior'], ['vulture', 'dustbug', 'moneybug']);
    const [u, me] = [foe(b), hero(b, 'warrior')];
    const skill = TRAIT_SKILL.vulture;
    const pecks = (): number => blow(b, u, me, 'normal');
    const first = pecks();
    expect(plan(u)).not.toBe(skill);
    still(b, { warrior: hit(frail(foe(b, 1))) });
    expect([plan(u), u.tell?.tone]).toEqual([skill, 'warn']);
    u.hp = u.maxHp / 2;
    const ev = turn(b);
    expect(used(ev, u)).toEqual([skill]);
    expect(near(all(ev, 'heal').find((e) => e.uid === u.uid)!.amount, u.maxHp * MOB_SKILLS[TRAIT_SKILL.vulture].heal!, 0.01)).toBe(true);
    expect(pecks() / first).toBeCloseTo(1 + TRAITS.feed.by);
    // 먹을 것이 없어졌다
    expect(plan(u)).not.toBe(skill);
    u.mem.fed = 99;
    expect(pecks() / first).toBeCloseTo(TRAITS.feed.most);
  });

  it('다른 것이 먼저 먹었으면 그냥 때린다', () => {
    const b = hardy(pit(['warrior'], ['vulture', 'vulture', 'dustbug']));
    const two = foes(b).slice(0, 2);
    still(b, { warrior: hit(frail(foe(b, 2))) });
    expect(two.map(plan)).toEqual([TRAIT_SKILL.vulture, TRAIT_SKILL.vulture]);
    const ev = turn(b);
    expect([two.flatMap((u) => used(ev, u)), all(ev, 'melee').length]).toEqual([[TRAIT_SKILL.vulture], 1]);
  });

  it('불로 쓰러뜨린 것은 재만 남아 먹지 못한다', () => {
    const b = pit(['mage'], ['vulture', 'dustbug']);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b, 1))) });
    expect([foe(b, 1).hp, remains(b).length, plan(foe(b))]).toEqual([0, 0, expect.not.stringContaining('gobbleup')]);
    // 전에 불에 데었어도 다른 것에 쓰러졌으면 그대로 남는다
    const c = pit(['mage'], ['vulture', 'dustbug']);
    still(c, { mage: cast(hero(c, 'mage'), 'fire', foe(c, 1)) });
    still(c, { mage: hit(frail(foe(c, 1))) });
    expect([foe(c, 1).hp, remains(c)]).toEqual([0, [foe(c, 1)]]);
  });
});

describe('일으키기', () => {
  it('쓰러진 것을 한 번만 다시 일으킨다. 일어난 것에게서는 얻을 것이 없다', () => {
    const b = pit(['warrior'], ['burier', 'dustbug']);
    const u = foe(b);
    still(b, { warrior: hit(frail(foe(b, 1))) });
    const paid = b.coins;
    expect(b.slain).toEqual(['dustbug']);
    const ev = turn(b);
    expect(used(ev, u)).toEqual([TRAIT_SKILL.burier]);
    const risen = living(b, 'enemy').find((x) => x.mob === 'dustbug')!;
    const whole = foe(stage({ heroes: ['warrior'], mobs: ['dustbug'] })).maxHp;
    expect([risen.hp, risen.maxHp]).toEqual([Math.round(whole * TRAITS.raiser.by), Math.round(whole * TRAITS.raiser.by)]);
    still(b, { warrior: hit(frail(risen)) });
    expect([risen.hp, b.slain, b.coins]).toEqual([0, ['dustbug'], paid]);
    expect(used(turn(b), u)).toEqual([]);
  });

  it('불로 쓰러뜨린 것은 일으키지 못하고, 굳어 있으면 요령을 흔들지 못한다', () => {
    const b = pit(['mage', 'warrior'], ['burier', 'dustbug', 'dustbug']);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b, 1))) });
    expect(plan(foe(b))).toBe('attack');
    const c = pit(['mage', 'warrior'], ['burier', 'dustbug', 'moneybug']);
    still(c, { warrior: hit(frail(foe(c, 1))) });
    expect(plan(foe(c))).toBe('bierbell');
    quick(hero(c, 'mage'));
    expect(used(turn(c, { mage: cast(hero(c, 'mage'), 'shock', foe(c)) }), foe(c))).toEqual([]);
  });
});

describe('흉조', () => {
  const { turns } = MOB_SKILLS.earlynotice.gives!;
  /** 부고를 받을 때까지 기다린다 */
  const warned = (heroes: ClassId[], mobs: DenMob[] = ['jackdaw', 'dustbug']): { b: Battle; me: Unit } => {
    const b = hardy(pit(heroes, mobs), 10_000);
    turn(b);
    return { b, me: living(b, 'ally').find((u) => has(u, 'doomed'))! };
  };

  it('부고는 한 번에 한 사람에게만 돌리고, 날이 되면 크게 다친다', () => {
    const { b, me } = warned(['warrior', 'mage']);
    expect(me).toBeDefined();
    const rounds = Array.from({ length: turns }, () => turn(b));
    const day = rounds.at(-1)!;
    expect(rounds.map((ev) => all(ev, 'due').map((e) => e.uid))).toEqual([...Array.from({ length: turns - 1 }, () => []), [me.uid]]);
    // 때가 되었다는 알림이 다치는 것보다 먼저 나온다
    const lost = all(day, 'damage').find((e) => e.uid === me.uid && e.amount > 1_000)!;
    expect(day.indexOf(lost)).toBeGreaterThan(at(day, { t: 'due' }));
    expect(near(lost.amount, me.maxHp * STATUSES.doomed.by, 0.02)).toBe(true);
    expect(rounds.flatMap((ev) => marks(ev, 'doomed'))).toEqual([]);
  });

  it('갈까마귀가 모두 쓰러지거나 정화하면 없던 일이 된다', () => {
    const { b, me } = warned(['warrior'], ['jackdaw', 'jackdaw']);
    const [one, two] = [foe(b), foe(b, 1)];
    still(b, { warrior: hit(frail(one)) });
    expect(has(me, 'doomed')).toBe(true);
    expect(marks(still(b, { warrior: hit(frail(two)) }), 'doomed', false)).toEqual([me.uid]);
    const c = warned(['taoist']);
    expect(marks(turn(c.b, { taoist: cast(hero(c.b, 'taoist'), 'purify') }), 'doomed', false)).toEqual([c.me.uid]);
  });

  it('무적인 날에는 다치지 않는다', () => {
    const { b, me } = warned(['taoist']);
    for (let i = 1; i < turns; i++) turn(b);
    me.status.vajra = 2;
    const ev = turn(b);
    expect([all(ev, 'due').length, all(ev, 'block').some((e) => e.uid === me.uid), me.hp > me.maxHp * 0.9]).toEqual([1, true, true]);
  });
});

describe('뭉치기', () => {
  it('둘이 턴 끝까지 서 있으면 하나로 뭉쳐, 체력을 합치고 더 아프게 때린다', () => {
    const b = pit(['warrior'], ['dustbug', 'dustbug', 'moneybug']);
    const [one, two] = [foe(b), foe(b, 1)];
    const rolls = (): number => blow(b, one, hero(b, 'warrior'), 'normal');
    const first = rolls();
    const ev = still(b);
    expect([one.form, one.maxHp, two.gone, forms(ev, one)]).toEqual([1, 2_000_000, true, [1]]);
    expect(all(ev, 'leave').map((e) => [e.uid, e.fades])).toEqual([[two.uid, true]]);
    expect(rolls() / first).toBeCloseTo(TRAITS.clump.by);
    // 둘을 잡은 것으로 친다
    still(b, { warrior: hit(frail(one)) });
    expect(b.slain).toEqual(['dustbug', 'dustbug']);
  });

  it('뭉친 것을 잡으면 경험치와 돈도 둘만큼 얻는다', () => {
    const { coins } = MOBS.dustbug;
    /** 하나를 잡아 얻은 경험치와 돈 */
    const spoils = (seed: number, ...mobs: DenMob[]): [number, number] => {
      const b = tough(stage({ heroes: ['warrior'], mobs, seed }));
      const me = hero(b, 'warrior');
      still(b);
      me.exp = 0;
      still(b, { warrior: hit(frail(foe(b))) });
      return [me.exp, b.coins];
    };
    const seeds = Array.from({ length: 30 }, (_, i) => i);
    const [one, lump] = [seeds.map((n) => spoils(n, 'dustbug', 'bedbug')), seeds.map((n) => spoils(n, 'dustbug', 'dustbug', 'bedbug'))];
    expect(Math.abs(lump[0]![0] - one[0]![0] * 2)).toBeLessThanOrEqual(1);
    expect([Math.min(...one.map((x) => x[1])), Math.min(...lump.map((x) => x[1]))]).toEqual([coins[0], coins[0] * 2]);
  });

  it('하나를 먼저 잡거나 굳히거나 얼리면 뭉치지 못하고, 셋이면 하나가 남는다', () => {
    const b = pit(['warrior'], ['dustbug', 'dustbug', 'moneybug']);
    still(b, { warrior: hit(frail(foe(b, 1))) });
    expect(foe(b).form).toBe(0);
    for (const s of ['stun', 'frost'] as const) {
      const c = pit(['warrior'], ['dustbug', 'dustbug', 'moneybug']);
      foe(c, 1).status[s] = 2;
      still(c);
      expect(foe(c).form, s).toBe(0);
    }
    const d = pit(['warrior'], ['dustbug', 'dustbug', 'dustbug']);
    still(d);
    still(d);
    expect(living(d, 'enemy').map((x) => x.form)).toEqual([1, 0]);
  });
});

describe('매달림', () => {
  it('가까운 공격은 닿지 않고, 멀리서 맞히면 떨어져 그 턴 동안 무너진다', () => {
    const b = pit(['warrior', 'mage'], ['gecko', 'dustbug']);
    const [u, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    expect([hangs(u), aimable(b, w, 'near'), aimable(b, m, 'any').includes(u)]).toEqual([true, [foe(b, 1)], true]);
    quick(m);
    const ev = still(b, { mage: cast(m, 'fire', u), warrior: hit(u) });
    expect([forms(ev, u), marks(ev, 'broken'), marks(ev, 'broken', false)]).toEqual([[1], [u.uid], [u.uid]]);
    // 떨어진 뒤에 온 가까운 공격은 닿는다
    expect(damage(ev, u, 'hit').length).toBeGreaterThan(0);
  });

  it('땅울림에도 떨어진다', () => {
    const b = pit(['warrior'], ['fruitbat', 'dustbug']);
    expect(forms(still(b, { warrior: cast(hero(b, 'warrior'), 'quake', foe(b)) }), foe(b))).toEqual([1]);
  });

  it('때리러 내려온 턴과 그다음 턴까지 바닥에 있다가 다시 오른다', () => {
    const b = pit(['warrior'], ['gecko', 'dustbug']);
    const u = foe(b);
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
    const [one, two] = [turn(b), still(b)];
    expect([forms(one, u), forms(two, u), hangs(u)]).toEqual([[1], [0], true]);
    // 얼거나 굳어 있으면 오르지 못한다
    for (const s of ['stun', 'frost'] as const) {
      Object.assign(u, { form: 1, status: { [s]: 2 } });
      delete u.mem.low;
      expect(forms(still(b), u), s).toEqual([]);
      u.status = {};
      still(b);
      expect(hangs(u), s).toBe(true);
    }
  });

  it('매달린 것만 남으면 가까운 공격은 헛손질이 되고, 겨눌 수 없다고 나온다', () => {
    const b = pit(['warrior'], ['gecko']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    expect(skillTargets(b, w, 'double')).toEqual([]);
    expect(damage(still(b, { warrior: hit(u) }), u)).toEqual([]);
  });
});

describe('빈대', () => {
  it('붙은 동안에는 되찾는 체력이 정해진 몫만큼 준다', () => {
    const heals = (s?: StatusId): number => {
      const b = hardy(pit(['taoist', 'warrior'], ['bedbug']));
      const w = hero(b, 'warrior');
      w.hp = 1;
      if (s) w.status[s] = 3;
      return all(still(b, { taoist: cast(hero(b, 'taoist'), 'heal', w) }), 'heal').find((e) => e.uid === w.uid)!.amount;
    };
    expect(near(heals('mites') / heals(), 1 - STATUSES.mites.by, 0.02)).toBe(true);
  });

  it('흡기공으로 빨아들인 것도 그 몫만큼만 되찾는다', () => {
    const drains = (s?: StatusId): number => {
      const b = pit(['rogue'], ['bedbug', 'dustbug']);
      const u = Object.assign(hero(b, 'rogue'), { hp: 1 });
      foe(b).hp = 100;
      if (s) u.status[s] = 3;
      return all(still(b, { rogue: cast(u, 'drain', foe(b)) }), 'heal').find((e) => e.uid === u.uid)!.amount;
    };
    expect(near(drains('mites') / drains(), 1 - STATUSES.mites.by, 0.02)).toBe(true);
  });

  it('파고드는 기술에 옮는다', () => {
    const b = pit(['warrior'], ['bedbug']);
    let got = false;
    for (let i = 0; i < 8 && !got; i++) {
      will(foe(b), 'snuggle', 'warrior');
      got = marks(turn(b), 'mites').length > 0;
    }
    expect(got).toBe(true);
  });

  it('정화하면 떨어진다', () => {
    const b = pit(['taoist', 'warrior'], ['bedbug']);
    hero(b, 'warrior').status.mites = 9;
    expect(marks(still(b, { taoist: cast(hero(b, 'taoist'), 'purify') }), 'mites', false)).toEqual(['warrior']);
  });
});

describe('복덩이', () => {
  it('혼자 남으면 돈을 두고 떠난다. 잡은 것으로 치지 않는다', () => {
    const b = pit(['warrior'], ['moneybug', 'dustbug']);
    const u = foe(b);
    still(b);
    expect(b.over).toBeNull();
    const before = b.coins;
    const ev = still(b, { warrior: hit(frail(foe(b, 1))) });
    const drop = b.coins - before;
    expect([b.over, b.slain, u.gone, all(ev, 'leave').map((e) => e.uid)]).toEqual(['win', ['dustbug'], true, [u.uid]]);
    expect(drop).toBeGreaterThanOrEqual(u.level * TRAITS.fortune.by);
    // 저만 있던 것과 견줘, 두고 간 돈은 정해진 만큼이다
    const c = pit(['warrior'], ['moneybug']);
    still(c);
    expect(c.coins).toBe(foe(c).level * TRAITS.fortune.by);
  });
});

describe('감싸기', () => {
  it('실로 감싼 적은 한 대를 덜 다치고, 벗겨져도 무너지지 않는다', () => {
    const b = pit(['warrior'], ['dustbug', 'silkworm']);
    const [u, worm, w] = [foe(b), foe(b, 1), hero(b, 'warrior')];
    const cuts = (): number => blow(b, w, Object.assign(u, { stance: 'normal' }));
    const bare = cuts();
    will(worm, 'silkwrap');
    const wrapped = turn(b);
    expect(all(wrapped, 'shell').map((e) => [e.uid, e.left, e.silk])).toEqual([[u.uid, MOB_SKILLS.silkwrap.wraps, true]]);
    expect(cuts() / bare).toBeCloseTo(TRAITS.shell.by);
    const ev = still(b, { warrior: hit(u) });
    expect([all(ev, 'shell').map((e) => [e.left, e.silk]), marks(ev, 'broken'), cuts() / bare]).toEqual([[[0, true]], [], expect.closeTo(1)]);
  });

  it('감싼 적을 이어 때릴 때의 예상 피해도 실제와 같다', () => {
    const b = pit(['warrior'], ['dustbug', 'silkworm']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    Object.assign(u, { stance: 'normal', mem: { ...u.mem, shell: 1, silk: 1 } });
    const double = cast(w, 'double', u);
    const told = forecast(b, w, double)!;
    expect(near(sum(damage(still(b, { warrior: double }), u)) / told, 1, 0.12)).toBe(true);
  });

  it('왕이 먼저고, 다음은 곁의 적이고, 혼자면 저를 감싼다', () => {
    const first = (mobs: MobId[], boss?: BossId): MobId | undefined => {
      const b = stage({ heroes: ['warrior'], mobs, boss });
      freeze(b);
      will(foe(b), 'silkwrap');
      const [e] = all(turn(b), 'shell');
      return foes(b).find((u) => u.uid === e?.uid)?.mob;
    };
    expect(first(['silkworm', 'dustbug', 'silklady'], 'silklady')).toBe('silklady');
    expect([first(['silkworm', 'dustbug']), first(['silkworm'])]).toEqual(['dustbug', 'silkworm']);
  });

  it('왕이 있으면 왕부터, 이미 감싼 것은 건너뛰고, 모두 감쌌으면 하지 않는다', () => {
    const b = court('silklady', ['warrior']);
    const [king, worm] = [foe(b), foe(b, 1)];
    will(worm, 'silkwrap');
    turn(b);
    expect([king.mem.silk, worm.mem.silk]).toEqual([1, undefined]);
    will(worm, 'silkwrap');
    turn(b);
    expect([king.mem.shell, worm.mem.silk]).toEqual([1, 1]);
    for (let i = 0; i < 12; i++) {
      Object.assign(king.mem, { shell: 1, silk: 1 });
      Object.assign(worm.mem, { shell: 1, silk: 1 });
      still(b);
      expect(plan(worm)).not.toBe('silkwrap');
    }
  });
});

describe('시샘', () => {
  const { turns } = TRAITS.envy;

  it('우리가 얻은 좋은 상태를 저도 정해진 턴 동안 얻는다', () => {
    for (const s of ENVIED) {
      const b = pit(['warrior'], ['pupa', 'dustbug']);
      const u = foe(b);
      still(b);
      expect(plan(u)).not.toBe('metoo');
      hero(b, 'warrior').status[s] = 4;
      still(b);
      expect(plan(u), s).toBe('metoo');
      expect(marks(turn(b), s)).toContain(u.uid);
      expect(u.status[s]).toBe(turns);
    }
  });

  it('그새 우리의 것이 풀렸거나 이미 제게도 있으면 따라 하지 않는다', () => {
    const b = pit(['warrior'], ['pupa', 'dustbug']);
    const u = foe(b);
    hero(b, 'warrior').status.might = 4;
    u.status.might = 5;
    still(b);
    expect(plan(u)).not.toBe('metoo');
    delete u.status.might;
    still(b);
    delete hero(b, 'warrior').status.might;
    expect([plan(u), used(turn(b), u)]).toEqual(['metoo', []]);
  });

  it('따라 하는 것을 적은 글이 실제와 같다', () => {
    const { desc } = traitDef('envy');
    for (const s of STATUS_IDS) expect(desc.includes(statusOf(s).name), s).toBe(ENVIED.includes(s));
  });
});

describe('불나방', () => {
  it('불을 쓴 사람에게 곧바로 온몸을 던지고 진다', () => {
    const b = hardy(pit(['mage', 'warrior'], ['firemoth', 'firemoth', 'dustbug']));
    const moths = foes(b).slice(0, 2);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 2)) });
    expect(moths.map((u) => [fell(ev, u), used(ev, u), prey(ev, u)])).toEqual(moths.map(() => [true, ['lovedive'], ['mage']]));
    expect(b.slain).toEqual(['firemoth', 'firemoth']);
  });

  it('호령한 사람이 있으면 그쪽으로 쏠리고, 굳거나 홀린 것과 불이 아닌 것에는 움직이지 않는다', () => {
    for (const status of ['stun', 'charm'] as const) {
      const b = hardy(pit(['mage', 'warrior'], ['firemoth', 'firemoth', 'dustbug']));
      hero(b, 'warrior').status.taunt = 3;
      foe(b, 1).status[status] = 3;
      const ice = still(b, { mage: cast(hero(b, 'mage'), 'frost', foe(b, 2)) });
      expect([used(ice, foe(b)), used(ice, foe(b, 1))], status).toEqual([[], []]);
      foe(b, 1).status[status] = 3;
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 2)) });
      expect([prey(ev, foe(b)), used(ev, foe(b, 1)), foe(b, 1).hp > 0], status).toEqual([['warrior'], [], true]);
    }
    // 모두 숨어 있으면 던질 곳이 없다
    const b = pit(['mage'], ['firemoth', 'dustbug']);
    hero(b, 'mage').status.hide = 5;
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    expect(foe(b).hp).toBeGreaterThan(0);
  });
});

describe('목어', () => {
  it('맞을 때마다 때린 사람의 마력이 정해진 몫만큼 찬다', () => {
    const b = pit(['warrior'], ['woodfish']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    w.mp = 0;
    const drum = all(still(b, { warrior: hit(u) }), 'mp').filter((e) => e.from === u.uid);
    expect(drum.map((e) => [e.uid, e.gain])).toEqual([['warrior', Math.round(w.maxMp * TRAITS.chime.by)]]);
    w.mp = w.maxMp;
    expect(all(still(b, { warrior: hit(u) }), 'mp').filter((e) => e.from)).toEqual([]);
  });
});

describe('종', () => {
  it('한 턴 기를 모은 뒤 울리면, 곁의 적이 모두 정해진 몫만큼 한 번 더 때린다', () => {
    const { skill } = MOBS.bellrat.windup!;
    const b = hardy(pit(['warrior'], ['bellrat', 'dustbug', 'fruitbat']));
    const u = until(b, (x) => x.plan?.kind === 'charge');
    turn(b);
    expect([plan(u), u.tell?.tone]).toEqual([skill, 'warn']);
    const band = foes(b).slice(1);
    for (const x of band) Object.assign(x, { atk: 1_000, form: 0, stance: 'normal', plan: { kind: 'idle' } });
    const ev = turn(b);
    expect(used(ev, u)).toEqual([skill]);
    // 가만히 있으려던 것까지 한 번씩 때린다. 매달려 있던 것은 내려온다
    expect([band.map((x) => prey(ev, x)), band.map(hangs)]).toEqual([[['warrior'], ['warrior']], [false, false]]);
    const me = hero(b, 'warrior');
    for (const [i, n] of damage(ev, me).entries()) expect(near(n, blow(b, band[i]!, me, 'normal') * MOB_SKILLS.tollbell.rallies!, 0.1), band[i]!.name).toBe(true);
  });

  it('기를 끊거나 굳히면 울리지 않는다', () => {
    const b = pit(['warrior', 'mage'], ['bellrat', 'dustbug']);
    const u = until(b, (x) => x.plan?.kind === 'charge');
    turn(b);
    quick(hero(b, 'mage'));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect(used(ev, u)).toEqual([]);
  });

  it('혼자 남으면 종을 치려 하지 않고, 치려던 참에 혼자 남았으면 아무 일도 없다', () => {
    const b = hardy(pit(['warrior'], ['bellrat', 'dustbug']));
    const u = until(b, (x) => x.plan?.kind === 'charge');
    foe(b, 1).hp = 0;
    turn(b);
    expect(plan(u)).toBe('tollbell');
    const ev = turn(b);
    expect([used(ev, u), damage(ev, hero(b, 'warrior')), said(ev).includes('종소리')]).toEqual([['tollbell'], [], false]);
    for (let i = 0; i < 12; i++) {
      expect(u.plan?.kind).toBe('attack');
      turn(b);
    }
  });
});

describe('연등', () => {
  it('등불이 켜진 동안 곁의 적은 체력 1로 버티고, 끄면 쓰러진다', () => {
    const b = pit(['mage', 'warrior'], ['kaloula', 'lotuslamp']);
    const [u, lamp] = [foe(b), foe(b, 1)];
    Object.assign(u, { hp: 50, maxHp: 1_000 });
    const ev = still(b, { warrior: hit(u) });
    expect([u.hp, all(ev, 'damage').find((e) => e.uid === u.uid)!.edge]).toEqual([1, 'lit']);
    // 1만 남은 것을 더 때려도 막기만 한다
    expect(all(still(b, { warrior: hit(u) }), 'block').map((e) => [e.uid, e.lit])).toEqual([[u.uid, true]]);
    quick(hero(b, 'mage'));
    const off = still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(lamp)), warrior: hit(u) });
    expect([fell(off, lamp), fell(off, u)]).toEqual([true, true]);
  });

  it('등불은 저희끼리 지켜 주지 못하고, 얼리면 꺼진다. 화상과 독에도 쓰러지지 않는다', () => {
    const b = pit(['mage', 'warrior'], ['lotuslamp', 'lotuslamp', 'kaloula']);
    expect(foes(b).map((x) => watched(b, x))).toEqual([false, false, true]);
    const u = foe(b, 2);
    Object.assign(u, { hp: 5, maxHp: 1_000, status: { burn: 3 }, sting: { burn: 500 } });
    still(b);
    expect(u.hp).toBe(1);
    for (const x of foes(b).slice(0, 2)) x.status.frost = 3;
    expect(watched(b, u)).toBe(false);
  });
});

describe('맹과 꽁', () => {
  it('한 턴은 맹공, 한 턴은 수비를 되풀이하고, 둘이면 엇갈린다', () => {
    const b = pit(['warrior'], ['kaloula', 'kaloula']);
    const seen = Array.from({ length: 4 }, () => {
      const now = foes(b).map((u) => u.stance);
      turn(b);
      return now.join(' ');
    });
    expect(new Set(seen)).toEqual(new Set(['assault guard', 'guard assault']));
    expect(seen[0]).toBe(seen[2]);
    expect(seen[0]).not.toBe(seen[1]);
  });
});

describe('줄 세우기', () => {
  it('맨 앞과 맨 뒤에 선 사람만 문다. 호령해도 듣지 않는다', () => {
    const b = hardy(pit(['warrior', 'mage', 'rogue'], ['stoneturtle', 'stonelion']));
    const [first, last] = [foe(b), foe(b, 1)];
    hero(b, 'warrior').status.taunt = 9;
    for (const [orders, ends] of [
      [{ warrior: does({ kind: 'rest' }, 'first'), rogue: does({ kind: 'rest' }, 'guard') }, ['warrior', 'rogue']],
      [{ warrior: does({ kind: 'rest' }, 'guard'), mage: does({ kind: 'rest' }, 'first') }, ['mage', 'warrior']],
    ] as [Partial<Record<ClassId, Order>>, string[]][]) {
      // 둘은 우리가 모두 움직인 다음에 문다
      for (const u of [first, last]) Object.assign(u, { spd: 1, stance: 'normal', plan: { kind: 'attack' } });
      const ev = turn(b, orders);
      expect([first, last].map((u) => prey(ev, u)[0])).toEqual(ends);
    }
  });

  it('그 자리에 선 사람이 숨어도 호령에는 끌리지 않는다', () => {
    const seen = new Set(Array.from({ length: 12 }, (_, seed) => {
      const b = tough(stage({ heroes: ['warrior', 'mage', 'rogue'], mobs: ['stoneturtle'], seed }));
      b.line = ['rogue', 'mage', 'warrior'];
      hero(b, 'rogue').status.hide = 3;
      hero(b, 'warrior').status.taunt = 3;
      return foeTarget(b, foe(b), 'any')!.uid;
    }));
    expect(seen).toEqual(new Set(['warrior', 'mage']));
  });

  it('줄에 선 사람이 쓰러졌으면 그다음 사람을 문다', () => {
    const b = hardy(pit(['warrior', 'mage', 'rogue'], ['stoneturtle', 'moneybug']));
    b.line = ['mage', 'rogue', 'warrior'];
    expect(placed(b, foe(b))?.uid).toBe('mage');
    hero(b, 'mage').hp = 0;
    expect(placed(b, foe(b))?.uid).toBe('rogue');
    expect(placed(b, foe(b, 1))).toBeUndefined();
  });
});

describe('녹아내림', () => {
  const { by, ebbs } = TRAITS.melt;

  it('턴마다 제 체력을 태우며 두 번까지 세지고, 끝내 다 녹는다', () => {
    const b = pit(['warrior'], ['candlesnail', 'moneybug']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const drips = (): number => blow(b, u, w, 'normal');
    const first = drips();
    const seen: [number, number][] = [];
    while (u.hp > 0 && seen.length < 9) {
      still(b);
      seen.push([drips() / first, u.hp / u.maxHp]);
    }
    expect(seen.slice(0, 3).map(([k]) => k)).toEqual([1 + by, 1 + by * 2, 1 + by * 2].map((x) => expect.closeTo(x)));
    expect(seen[0]![1]).toBeCloseTo(1 - ebbs, 2);
    expect(seen).toHaveLength(Math.ceil(1 / ebbs));
    expect(b.slain).toEqual(['candlesnail']);
  });

  it('얼면 녹지 않는다', () => {
    const b = pit(['warrior'], ['candlesnail', 'moneybug']);
    foe(b).status.frost = 3;
    still(b);
    expect([foe(b).form, foe(b).hp]).toEqual([0, foe(b).maxHp]);
  });
});

describe('그림', () => {
  it('불, 얼음, 번개가 깃들지 않은 공격은 정해진 몫만 듣는다', () => {
    const cut = (mob: DenMob, id: SkillId, cls: ClassId): number => {
      const b = pit([cls], [mob]);
      const [u, me] = [foe(b), hero(b, cls)];
      const { bane = [] } = MOBS[mob];
      const { elem } = SKILLS[id].blow!;
      return sum(damage(still(b, { [cls]: cast(me, id, u) }), u, 'skill')) / (elem ? (bane[0]?.[elem] ?? 1) : 1);
    };
    const ratio = (id: SkillId, cls: ClassId): number => cut('papermagpie', id, cls) / cut('bedbug', id, cls);
    expect(near(ratio('skysplit', 'warrior'), TRAITS.paper.by)).toBe(true);
    for (const id of ['fire', 'frost', 'thunder'] as const) expect(near(ratio(id, 'mage'), 1), id).toBe(true);
  });

  it('덜 듣는 공격에는 덜 듣는다고 알린다', () => {
    const b = pit(['warrior'], ['papermagpie', 'bedbug']);
    const edge = (u: Unit): string | undefined => all(still(b, { warrior: hit(Object.assign(u, { stance: 'normal' })) }), 'damage').find((e) => e.uid === u.uid)!.edge;
    expect([edge(foe(b)), edge(foe(b, 1))]).toEqual(['dull', undefined]);
  });
});

describe('액막이', () => {
  it('곁의 적에게 걸릴 나쁜 상태를 모두 대신 받는다', () => {
    const b = pit(['taoist', 'rogue'], ['driedfish', 'dustbug', 'moneybug']);
    const [goat, bug] = [foe(b), foe(b, 1)];
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'curse', bug), rogue: cast(hero(b, 'rogue'), 'venom', bug) });
    expect([marks(ev, 'curse'), marks(ev, 'poison')]).toEqual([[goat.uid], [goat.uid]]);
    expect(damage(ev, bug).length).toBeGreaterThan(0);
    frail(goat);
    still(b, { rogue: hit(goat) });
    expect(marks(still(b, { taoist: cast(hero(b, 'taoist'), 'curse', bug) }), 'curse')).toEqual([bug.uid]);
  });

  it('잔불, 불씨를 익힌 불, 별똥별, 합격기가 남기는 화상도 대신 받는다', () => {
    const ways: [string, (m: Unit, bug: Unit) => Order][] = [
      ['잔불', (m, bug) => cast(m, 'ember', bug)], ['불씨', (m, bug) => cast(m, 'fire', bug)], ['별똥별', (m) => cast(m, 'meteor')],
      ['불칼', () => does({ kind: 'combo', combo: 'flamesword', mate: 'warrior' })],
    ];
    for (const [name, order] of ways) {
      const b = pit(['mage', 'warrior'], ['driedfish', 'dustbug', 'moneybug']);
      const m = hero(b, 'mage');
      b.momentum = 100;
      m.arts = ['ember'];
      const ev = [...still(b, { mage: order(m, foe(b, 1)) }), ...still(b), ...still(b)];
      expect(new Set(marks(ev, 'burn')), name).toEqual(new Set([foe(b).uid]));
    }
  });

  it('우리의 노리개가 거는 것도 대신 받는다', () => {
    const b = hardy(pit(['warrior'], ['driedfish', 'gecko']));
    hero(b, 'warrior').charm = 'torntalisman';
    let got: string[] = [];
    for (let i = 0; i < 12 && got.length === 0; i++) {
      will(foe(b, 1), 'trowelslap', 'warrior');
      got = marks(turn(b), 'frost');
    }
    expect(got).toEqual(['warrior', foe(b).uid]);
    const c = stage({ heroes: ['warrior'], mobs: ['gecko', 'driedfish', 'dustbug'], ready: (h) => void (h.charm = 'croaksac') });
    expect(foes(c).map((x) => has(x, 'fear'))).toEqual([false, true, false]);
    // 하이에나 이빨의 겁, 꽃가루의 홀림, 번지는 독
    const d = pit(['warrior'], ['driedfish', 'dustbug', 'moneybug']);
    hero(d, 'warrior').charm = 'hyenafang';
    expect(new Set(marks(still(d, { warrior: hit(frail(foe(d, 2))) }), 'fear'))).toEqual(new Set([foe(d).uid]));
    const e = pit(['warrior'], ['driedfish', 'dustbug']);
    Object.assign(hero(e, 'warrior'), { charm: 'pollen', crit: 100 });
    expect(marks(still(e, { warrior: hit(foe(e, 1)) }), 'charm')).toEqual([foe(e).uid]);
    const f = pit(['rogue'], ['driedfish', 'dustbug', 'moneybug']);
    hero(f, 'rogue').arts = ['contagion'];
    Object.assign(foe(f, 1), { hp: 1, status: { poison: 4 }, sting: { poison: 50 } });
    expect(new Set(marks(still(f, { rogue: hit(foe(f, 1)) }), 'poison'))).toEqual(new Set([foe(f).uid]));
  });

  it('대신 받을 불씨는 겨눈 적에게 줄 예상 피해에 넣지 않는다', () => {
    const b = pit(['mage'], ['driedfish', 'bedbug']);
    const [m, bug] = [hero(b, 'mage'), foe(b, 1)];
    const ember = cast(m, 'ember', bug);
    const told = forecast(b, m, ember)!;
    expect(near(sum(damage(still(b, { mage: ember }), bug)) / told, 1, 0.12)).toBe(true);
  });
});

describe('이마의 부적', () => {
  it('붙은 동안에는 기술을 쓰지 못하고, 쉬면 떨어진다', () => {
    const b = pit(['mage', 'warrior'], ['talismoth', 'dustbug']);
    const m = hero(b, 'mage');
    m.slots = ['fire'];
    m.status.sealed = 3;
    expect(blockedBy(b, m, 'fire')).toBe('부적이 붙었다');
    expect(marks(still(b, { warrior: hit(foe(b, 1)) }), 'sealed', false)).toEqual(['mage']);
    expect(blockedBy(b, m, 'fire')).toBeNull();
  });

  it('치는 동안에는 그대로 붙어 있고, 정화하면 씻긴다', () => {
    const b = pit(['mage', 'taoist'], ['talismoth', 'dustbug']);
    const m = hero(b, 'mage');
    m.status.sealed = 5;
    expect(marks(still(b, { mage: hit(foe(b, 1)) }), 'sealed', false)).toEqual([]);
    expect(marks(still(b, { mage: hit(foe(b, 1)), taoist: cast(hero(b, 'taoist'), 'purify') }), 'sealed', false)).toEqual(['mage']);
  });
});

// ───────── 왕 ─────────

/** 왕을 가만히 세워 두고 한 턴. 왕의 자세와 할 일만 지우고 규칙은 그대로 돈다 */
const calmly = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => still(b, orders);
/** 왕의 체력에서 이만한 몫을 이번 턴에 깎은 것으로 친다 */
const batter = (u: Unit, share: number): void => void (u.mem.struck = u.maxHp * share);

describe('쓰러진 것을 먹는 왕', () => {
  const d = rule('laughing', 'feast') as Feast;
  /** 곁의 것 하나가 쓰러져, 왕이 다음 턴에 먹으러 가는 싸움 */
  const hungry = (heroes: ClassId[] = ['warrior', 'mage']): { b: Battle; u: Unit } => {
    const b = hardy(court('laughing', heroes));
    calmly(b, { warrior: hit(frail(foe(b, 1))) });
    return { b, u: foe(b) };
  };

  it('먹으러 가는 턴에는 빈틈투성이고, 먹고 나면 아물고 세진다', () => {
    const { b, u } = hungry();
    expect([casts(u, d.eat), u.tell?.text, has(u, 'broken'), u.stance]).toEqual([true, d.hint, true, 'normal']);
    u.hp = u.maxHp / 2;
    const was = u.mem.louder ?? 1;
    const ev = turn(b);
    expect([used(ev, u), u.mem.gauge, u.mem.louder! / was, has(u, 'broken')]).toEqual([[d.eat], 1, expect.closeTo(1 + d.fattens), false]);
    expect(near(all(ev, 'heal').find((e) => e.uid === u.uid)!.amount, u.maxHp * d.heals, 0.02)).toBe(true);
  });

  it('먹기 전에 크게 맞으면 도로 뱉는다. 늦게 맞으면 이미 먹은 뒤다', () => {
    for (const [share, eats] of [[d.spits, false], [d.spits * 0.9, true]] as const) {
      const { b, u } = hungry();
      batter(u, share);
      const ev = turn(b);
      expect([u.mem.gauge, said(ev).includes('뱉었다')], `${share}`).toEqual(eats ? [1, false] : [0, true]);
      // 뱉은 것은 다시 먹지 못한다
      expect(casts(u, d.eat)).toBe(false);
    }
  });

  it('먹으러 가기 전에 맞은 것은 치지 않는다', () => {
    const b = hardy(court('laughing', ['warrior', 'mage']));
    batter(foe(b), 1);
    calmly(b, { warrior: hit(frail(foe(b, 1))) });
    turn(b);
    expect(foe(b).mem.gauge).toBe(1);
  });

  it('배가 부르면 모습이 바뀌고, 쌓이는 수에는 끝이 있다', () => {
    const b = hardy(court('laughing', ['warrior']));
    const u = foe(b);
    const seen: [number, number][] = [];
    for (let i = 0; i < d.most + 2; i++) {
      const snack = foe(b, 1);
      Object.assign(snack, { hp: 0, mem: {} });
      Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill: d.eat } });
      u.mem.struck = 0;
      turn(b);
      seen.push([u.mem.gauge!, u.form]);
    }
    expect(seen).toEqual(Array.from({ length: d.most + 2 }, (_, i) => [Math.min(i + 1, d.most), i >= 1 ? 1 : 0]));
  });

  it('불로 쓰러뜨린 것은 먹지 못하고, 곁이 비면 정해진 수만큼 웃어서 부른다', () => {
    const b = hardy(court('laughing', ['mage', 'warrior']));
    const u = foe(b);
    calmly(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b, 1))) });
    expect(casts(u, d.eat)).toBe(false);
    let calls = 0;
    for (let i = 0; i < 12; i++) {
      for (const x of living(b, 'enemy')) if (x !== u) Object.assign(x, { hp: 0, mem: { ashes: 1 } });
      Object.assign(u, { plan: { kind: 'idle' } });
      turn(b);
      if (!casts(u, d.call)) continue;
      expect(u.tell?.text).toBe(d.calling);
      calls += 1;
      const ev = turn(b);
      expect(all(ev, 'join').map((e) => e.unit.mob)).toEqual(escortOf('laughing'));
    }
    expect(calls).toBe(d.calls);
  });
});

describe('맞은 것을 배에 담는 왕', () => {
  const d = rule('beamtoad', 'hoard') as Hoard;

  it('맞은 만큼 눈금이 차고, 절반이 넘으면 배가 부푼다', () => {
    const b = court('beamtoad', ['warrior']);
    const u = foe(b);
    for (const share of [0, 0.3, 0.55, 0.9]) {
      batter(u, d.holds * share);
      calmly(b);
      expect([u.mem.gauge, u.form], `${share}`).toEqual([Math.floor(share * d.cells), share >= 0.5 ? 1 : 0]);
      u.mem.clock = 0;
    }
  });

  it('정해진 턴마다 모두에게 게워 내고, 담은 만큼 세다. 게워 내면 배가 빈다', () => {
    /** 배를 이만큼 채우고 게워 낸 피해 */
    const spill = (share: number): number => {
      const b = hardy(court('beamtoad', ['warrior', 'mage']));
      const u = until(b, (x) => casts(x, d.belch));
      expect([u.tell?.text, u.stance]).toEqual([d.hint, 'normal']);
      u.atk = 1_000;
      batter(u, d.holds * share);
      // 배가 찬 만큼 세지는 것은 누가 움직일 때마다 맞춘다
      living(b, 'ally').forEach(quick);
      const ev = turn(b);
      expect([all(ev, 'mobskill').find((e) => e.uid === u.uid)!.targets.length, u.mem.struck, u.mem.gauge, u.form]).toEqual([2, 0, 0, 0]);
      return sum(damage(ev, hero(b, 'mage')));
    };
    const { power } = MOB_SKILLS[d.belch];
    expect(near(spill(0.8) / spill(0), 1 + (d.full * 0.8) / power)).toBe(true);
  });

  it('다 차면 터져서 정해진 턴 동안 늘어지고, 누워서 맞은 것은 담지 않는다', () => {
    const b = court('beamtoad', ['warrior']);
    const u = foe(b);
    batter(u, d.holds);
    const ev = calmly(b, { warrior: hit(u) });
    expect([forms(ev, u).at(-1), marks(ev, 'broken'), u.tell?.text]).toEqual([1, [u.uid], d.down]);
    for (let i = 1; i < d.bursts; i++) {
      expect(used(turn(b, { warrior: hit(u) }), u)).toEqual([]);
      expect(u.tell?.text).toBe(d.down);
    }
    turn(b, { warrior: hit(u) });
    expect([u.mem.down ?? 0, u.mem.struck, u.form]).toEqual([0, 0, 0]);
  });

  it('별에 맞아 턴 끝에 터져도, 무너짐은 누워 있는 동안만 이어진다', () => {
    const b = court('beamtoad', ['mage']);
    const u = foe(b);
    calmly(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    batter(u, d.holds * 0.999);
    const ev = calmly(b);
    expect([marks(ev, 'broken'), u.mem.down]).toEqual([[u.uid], d.bursts]);
    for (let i = 0; i < d.bursts; i++) {
      expect(has(u, 'broken')).toBe(true);
      calmly(b);
    }
    expect([u.mem.down, has(u, 'broken')]).toEqual([0, false]);
  });

  it('독과 화상은 배에 담기지 않는다', () => {
    const b = court('beamtoad', ['warrior']);
    const u = foe(b);
    Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 9_000, poison: 9_000 } });
    const ev = calmly(b);
    expect([damage(ev, u).length, u.mem.struck ?? 0]).toEqual([2, 0]);
  });
});

describe('두 사람을 묶는 왕', () => {
  const d = rule('silklady', 'tie') as Tie;
  const tied = (b: Battle): Unit[] => living(b, 'ally').filter((x) => has(x, 'tied'));
  /** 두 사람을 막 묶은 싸움 */
  const bound = (heroes: ClassId[] = PARTY): { b: Battle; u: Unit; two: Unit[] } => {
    const b = hardy(court('silklady', heroes, { alone: true }), 10_000);
    until(b, () => tied(b).length === 2);
    return { b, u: foe(b), two: tied(b) };
  };

  it('정해진 턴마다 두 사람을 정해진 턴 동안 묶는다', () => {
    const b = hardy(court('silklady', PARTY, { alone: true }));
    const u = until(b, (x) => casts(x, d.knot));
    expect([u.tell?.text, u.stance, b.round]).toEqual([d.hint, 'normal', d.every]);
    const ev = turn(b);
    expect([marks(ev, 'tied').length, new Set(marks(ev, 'tied')).size]).toEqual([2, 2]);
    // 그 턴이 지나면 정해진 만큼 남는다
    expect(tied(b).map((x) => x.status.tied)).toEqual([d.turns, d.turns]);
    for (let i = 0; i < d.turns; i++) calmly(b);
    expect(tied(b)).toEqual([]);
  });

  it('굳어서 던지지 못했으면 다음 턴에 다시 던지고, 혼자 남은 사람은 묶지 못한다', () => {
    const b = hardy(court('silklady', PARTY, { alone: true }));
    const u = until(b, (x) => casts(x, d.knot));
    u.status.stun = 1;
    expect([used(turn(b), u), casts(u, d.knot)]).toEqual([[], true]);
    expect(used(turn(b), u)).toEqual([d.knot]);
    const c = hardy(court('silklady', ['warrior'], { alone: true }));
    for (let i = 0; i < d.every * 2; i++) {
      expect(casts(foe(c), d.knot)).toBe(false);
      turn(c);
    }
  });

  it('한 사람이 다치면 다른 사람도 정해진 몫만큼 다치되, 그것만으로 쓰러지지는 않는다', () => {
    const { b, u, two: [a, c] } = bound();
    Object.assign(u, { atk: 400, spd: 9_999, stance: 'normal', plan: { kind: 'skill', skill: 'longneedle', target: a!.uid } });
    const ev = turn(b);
    const [hurt, shared] = [damage(ev, a!), damage(ev, c!)];
    expect([hurt.length, shared.length]).toEqual([1, 1]);
    expect(near(shared[0]! / hurt[0]!, STATUSES.tied.by, 0.02)).toBe(true);
    c!.hp = 2;
    Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill: 'longneedle', target: a!.uid } });
    turn(b);
    expect(c!.hp).toBeGreaterThan(0);
  });

  it('낫는 것과 좋은 상태는 함께 받는다', () => {
    const { b, two: [a, c] } = bound(['warrior', 'taoist']);
    for (const x of [a!, c!]) Object.assign(x, { hp: 2_000, mem: { ...x.mem, knot: 2_000 } });
    const t0 = hero(b, 'taoist');
    const w = hero(b, 'warrior');
    const ev = calmly(b, { taoist: cast(t0, 'might', w), warrior: REST });
    const got = all(ev, 'heal').filter((e) => e.amount > 100);
    expect(new Set(got.map((e) => e.uid))).toEqual(new Set(['warrior', 'taoist']));
    expect(new Set(marks(ev, 'might'))).toEqual(new Set(['warrior', 'taoist']));
    // 호령처럼 저만 얻는 것은 나누지 않는다
    expect(marks(calmly(b, { warrior: cast(w, 'roar') }), 'taunt')).toEqual(['warrior']);
  });

  it('제 손으로 건 체력은 나누지 않는다', () => {
    const { b, u } = bound(['warrior', 'mage']);
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    freezeKing(u);
    const ev = resolveRound(b, { warrior: cast(w, 'taegeuk', u), mage: does({ kind: 'item', item: 'wine', target: 'mage' }) });
    expect([damage(ev, w, 'cost').length, damage(ev, m)]).toEqual([1, []]);
  });

  it('묶이기 전부터 무적이던 사람은 함께 다치지 않고, 그 무적은 나누지 않는다', () => {
    const b = hardy(court('silklady', ['warrior', 'mage'], { alone: true }));
    const u = until(b, (x) => casts(x, d.knot));
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    m.status.vajra = 3;
    turn(b);
    Object.assign(u, { atk: 400, stance: 'normal', plan: { kind: 'skill', skill: 'longneedle', target: 'warrior' } });
    const ev = turn(b);
    expect([tied(b).length, has(w, 'vajra'), damage(ev, w).length, damage(ev, m)]).toEqual([2, false, 1, []]);
  });

  it('새로 얻은 것만 나눈다. 써서 풀린 매복은 되돌아오지 않는다', () => {
    const { b, u } = bound(['rogue', 'mage']);
    const [r, m] = [hero(b, 'rogue'), hero(b, 'mage')];
    calmly(b, { rogue: cast(r, 'hide') });
    expect([r, m].map((x) => has(x, 'hide'))).toEqual([true, true]);
    calmly(b, { rogue: hit(u) });
    expect([r, m].map((x) => has(x, 'hide'))).toEqual([false, true]);
  });

  it('앞의 실이 남아 있을 때 또 묶으면 앞의 것부터 풀려, 어느 순간에도 두 사람만 묶여 있다', () => {
    const b = hardy(court('silklady', PARTY, { alone: true }));
    const now = new Set<string>();
    let most = 0;
    for (let i = 0; i < d.every * 4; i++) {
      for (const e of all(turn(b), 'status').filter((x) => x.status === 'tied')) {
        if (e.on) now.add(e.uid);
        else now.delete(e.uid);
        most = Math.max(most, now.size);
      }
    }
    expect(most).toBe(2);
  });

  it('묶인 둘이 한 턴에 함께 왕을 때리면 실이 끊겨 정해진 턴 동안 엉킨다', () => {
    for (const how of ['both', 'one', 'other'] as const) {
      const { b, u, two: [a, c] } = bound(['mage', 'warrior', 'rogue']);
      const third = living(b, 'ally').find((x) => x !== a && x !== c)!;
      freezeKing(u);
      const orders = { both: [hit(u), hit(u), REST], one: [hit(u), REST, REST], other: [hit(u), REST, hit(u)] }[how];
      const ev = resolveRound(b, Object.fromEntries([a!, c!, third].map((x, i) => [x.uid, orders[i]!])));
      expect([marks(ev, 'tied', false).length, marks(ev, 'broken').length, tied(b).length, u.tell?.text === d.down], how).toEqual(how === 'both' ? [2, 1, 0, true] : [0, 0, 2, false]);
    }
  });

  it('묶기 전에 때린 것으로는 끊기지 않는다', () => {
    const b = hardy(court('silklady', ['mage', 'warrior'], { alone: true }));
    const u = until(b, (x) => casts(x, d.knot));
    living(b, 'ally').forEach(quick);
    const ev = turn(b, { mage: hit(u), warrior: hit(u) });
    expect([damage(ev, u).length, tied(b).length, marks(ev, 'broken')]).toEqual([2, 2, []]);
  });

  it('묶인 둘이 합격기를 써도 함께 때린 것이다', () => {
    const { b, u, two: [a, c] } = bound(['mage', 'warrior']);
    b.momentum = 100;
    freezeKing(u);
    const ev = resolveRound(b, { [a!.uid]: does({ kind: 'combo', combo: 'flamesword', mate: c!.uid, target: u.uid }), [c!.uid]: REST });
    expect([all(ev, 'combo').length, marks(ev, 'broken')]).toEqual([1, [u.uid]]);
  });

  it('한 사람이 쓰러지면 실은 그냥 풀린다', () => {
    const { b, u, two: [a, c] } = bound();
    a!.hp = 0;
    const ev = calmly(b);
    expect([has(c!, 'tied'), marks(ev, 'broken').includes(u.uid), u.mem.knots]).toEqual([false, false, 0]);
  });
});
/** 왕이 이번 턴에 아무것도 하지 않는다 */
function freezeKing(u: Unit): void {
  Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
}

describe('편을 바꾸는 왕', () => {
  const d = rule('batlord', 'turncoat') as Turncoat;
  /** 이 줄에서 더 아프게 때린 턴 */
  const struck = (b: Battle, row: 0 | 1): BattleEvent[] => {
    const u = foe(b);
    freezeKing(u);
    Object.assign(u.mem, row === 0 ? { fore: 500, rear: 100 } : { fore: 100, rear: 500 });
    return resolveRound(b, { warrior: REST, mage: REST });
  };

  it('더 아프게 때린 줄의 편이 되어, 다음 턴에는 그 줄의 공격이 덜 듣는다', () => {
    const b = court('batlord');
    const [u, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    const cut = (x: Unit): number => blow(b, x, Object.assign(u, { stance: 'normal' }), 'normal');
    const [cw, cm] = [cut(w), cut(m)];
    expect(u.tell?.text).toBe('눈치를 본다');
    const ev = struck(b, 0);
    expect([u.mem.friend, forms(ev, u), u.tell?.text]).toEqual([0, [1], d.says[0]]);
    expect([cut(w) / cw, cut(m) / cm]).toEqual([expect.closeTo(d.favors), expect.closeTo(1)]);
    struck(b, 1);
    expect([u.mem.friend, u.form, cut(w) / cw, cut(m) / cm]).toEqual([1, 0, expect.closeTo(1), expect.closeTo(d.favors)]);
    const edge = (x: Unit): string | undefined => {
      freezeKing(u);
      return all(resolveRound(b, { warrior: REST, mage: REST, [x.uid]: hit(u) }), 'damage').find((e) => e.uid === u.uid)!.edge;
    };
    expect([edge(m), edge(w)]).toEqual(['dull', undefined]);
  });

  it('편을 들어 덜 다친 몫은 도로 쳐서 견준다. 아무도 때리지 않으면 그대로다', () => {
    const b = court('batlord');
    const [u, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    struck(b, 0);
    // 앞줄이 뒷줄보다 조금 더 세다. 절반만 듣는 채로 견주면 뒷줄이 이긴다
    Object.assign(w, { atk: m.atk * 1.4 });
    freezeKing(u);
    const ev = resolveRound(b, { warrior: hit(u), mage: hit(u) });
    expect([sum(damage(ev, u).slice(0, 1)) > 0, u.mem.friend]).toEqual([true, 0]);
    freezeKing(u);
    resolveRound(b, { warrior: REST, mage: REST });
    expect(u.mem.friend).toBe(0);
  });

  it('터진 연계와 되돌려 준 피해도 그 사람의 줄에 친다', () => {
    const b = court('batlord');
    const u = foe(b);
    struck(b, 0);
    // 때리기만 한 것은 앞줄이 더 아프다. 독이 터진 몫까지 치면 뒷줄이다
    Object.assign(hero(b, 'warrior'), { atk: hero(b, 'mage').atk * 9 });
    Object.assign(u, { status: { poison: 4 }, sting: { poison: 50_000 } });
    freezeKing(u);
    const ev = resolveRound(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([all(ev, 'link').length, u.mem.friend]).toEqual([1, 1]);

    // 앞줄은 때리지 않고 되돌려 주기만 한다. 뒷줄이 때린 것보다 많으면 앞줄 편이다
    for (const charm of ['tusk', 'burrthorn'] as const) {
      const c = court('batlord', ['warrior', 'mage']);
      const king = foe(c);
      for (const x of [hero(c, 'warrior'), hero(c, 'mage')]) Object.assign(x, { hp: 1e6, maxHp: 1e6 });
      hero(c, 'warrior').charm = charm;
      Object.assign(king, { atk: 20_000, spd: 9_999, stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
      const [thrown, given] = damage(resolveRound(c, { warrior: { ...REST, stance: 'guard' }, mage: hit(king) }), king) as [number, number];
      expect([thrown > given, king.mem.friend]).toEqual([true, 0]);
    }
  });

  it('편을 들어도 줄지 않는 피해는 도로 치지 않는다', () => {
    /** 뒷줄 편인 왕을 앞줄이 이만큼 때리고, 뒷줄은 불로 독을 터뜨린다 */
    const clash = (front: number): { friend: number | undefined; cuts: number[] } => {
      const b = court('batlord');
      const [u, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
      struck(b, 1);
      Object.assign(u, { stance: 'normal', status: { poison: 4 }, sting: { poison: 5_000 } });
      w.atk = front;
      freezeKing(u);
      const ev = resolveRound(b, { warrior: hit(u), mage: cast(m, 'fire', u) });
      return { friend: u.mem.friend, cuts: damage(ev, u).sort((x, y) => x - y) };
    };
    // 뒷줄이 때린 것은 절반만 듣지만, 터진 독은 그대로 들어간다
    const [, cut, burst] = clash(1).cuts as [number, number, number];
    const rear = cut / d.favors + burst;
    expect([clash(rear * 0.8).friend, clash(rear * 1.25).friend]).toEqual([1, 0]);
  });

  it('이어서 정해진 수만큼 갈아타면 고꾸라지고, 같은 편이 되풀이되면 처음부터다', () => {
    const b = court('batlord');
    const u = foe(b);
    struck(b, 0);
    struck(b, 1);
    expect(u.mem.gauge).toBe(1);
    struck(b, 1);
    expect(u.mem.gauge).toBe(0);
    for (let i = 1; i < d.flips; i++) {
      struck(b, i % 2 === 1 ? 0 : 1);
      expect(u.mem.gauge).toBe(i);
    }
    const ev = struck(b, d.flips % 2 === 1 ? 0 : 1);
    expect([marks(ev, 'broken'), u.tell?.text, u.mem.friend]).toEqual([[u.uid], d.down, undefined]);
    for (let i = 0; i < d.dizzy; i++) turn(b);
    expect([u.mem.down ?? 0, u.mem.gauge]).toEqual([0, 0]);
  });
});

describe('줄을 세우는 왕', () => {
  const d = rule('haetae', 'queue') as Queue;
  const FAST = does({ kind: 'rest' }, 'first');
  const SLOW = does({ kind: 'rest' }, 'guard');
  /** 들이받으려는 턴까지 간다. 모두 움직인 다음에 받는다 */
  const ready = (heroes: ClassId[] = ['warrior', 'mage', 'rogue']): { b: Battle; u: Unit } => {
    const b = hardy(court('haetae', heroes));
    const u = foe(b);
    u.spd = 1;
    return { b, u: until(b, (x) => casts(x, d.charge), u) };
  };

  it('맨 앞에 선 사람과 맨 뒤에 선 사람을 번갈아 받는다', () => {
    const { b, u } = ready();
    const seen: [string | undefined, string | undefined][] = [];
    for (let i = 0; i < 4; i++) {
      until(b, (x) => casts(x, d.charge), u);
      const tell = u.tell?.text;
      const ev = turn(b, { warrior: FAST, rogue: SLOW });
      seen.push([tell, prey(ev, u)[0]]);
    }
    expect(seen).toEqual([[d.says[0], 'warrior'], [d.says[1], 'rogue'], [d.says[0], 'warrior'], [d.says[1], 'rogue']]);
  });

  it('숨거나 무적인 사람이 그 자리에 서 있으면 뿔이 박혀 정해진 턴 동안 움직이지 못한다', () => {
    for (const s of ['hide', 'vajra'] as const) {
      const { b, u } = ready();
      const me = hero(b, 'warrior');
      me.status[s] = 3;
      const ev = turn(b, { warrior: FAST, rogue: SLOW });
      expect([damage(ev, me), all(ev, 'mobskill').map((e) => e.note), marks(ev, 'broken'), u.tell?.text], s).toEqual([[], ['stuck'], [u.uid], d.down]);
      for (let i = 0; i < d.stuck; i++) expect(used(turn(b), u), s).toEqual([]);
      expect(u.mem.down ?? 0).toBe(0);
    }
  });

  it('줄에 선 다른 사람이 숨어 있는 것으로는 박히지 않는다', () => {
    const { b, u } = ready();
    hero(b, 'mage').status.hide = 3;
    const ev = turn(b, { warrior: FAST, rogue: SLOW });
    expect([prey(ev, u), marks(ev, 'broken')]).toEqual([['warrior'], []]);
  });
});

describe('저주를 여러 겹 진 왕', () => {
  const d = rule('cursetiger', 'hex') as Hex;
  const { stacks } = STATUSES.hexed;
  const layers = (b: Battle, cls: ClassId): number => (has(hero(b, cls), 'hexed') ? (hero(b, cls).mem.hexed ?? 1) : 0);
  /** 왕을 가만히 두고 이 사람들이 때린다 */
  const beat = (b: Battle, ...who: ClassId[]): BattleEvent[] => {
    freezeKing(foe(b));
    // 쉬면 털어 내므로, 때리지 않는 사람은 헛손질만 한다
    return resolveRound(b, Object.fromEntries(living(b, 'ally').map((x) => [x.uid, who.includes(x.cls!) ? hit(foe(b)) : does({ kind: 'item', item: 'meat', target: x.uid })])));
  };
  const curse = (cls: ClassId[] = PARTY): Battle => {
    const b = hardy(court('cursetiger', cls));
    b.bag.meat = 99;
    return b;
  };

  it('때린 사람마다 한 턴에 한 겹씩 옮고, 왕은 그만큼 약해진다', () => {
    const b = curse();
    const u = foe(b);
    const claws = (cls: ClassId = 'taoist'): number => blow(b, u, hero(b, cls), 'normal');
    const [first, bare] = [claws(), claws('warrior')];
    const ev = beat(b, 'warrior', 'mage');
    expect([u.mem.gauge, PARTY.map((c) => layers(b, c))]).toEqual([d.layers - 2, [1, 0, 1, 0]]);
    const eased = (1 + d.heavier * (d.layers - 2)) / (1 + d.heavier * d.layers);
    expect(claws() / first).toBeCloseTo(eased);
    // 저주를 진 사람은 겹마다 더 다친다
    const { takes } = STATUSES.hexed;
    expect(takes).toBeGreaterThan(1);
    expect(claws('warrior') / bare).toBeCloseTo(eased * takes);
    hero(b, 'warrior').mem.hexed = 2;
    expect(claws('warrior') / bare).toBeCloseTo(eased * takes ** 2);
    expect(all(ev, 'status').filter((e) => e.status === 'hexed').map((e) => e.n)).toEqual([1, 1]);
  });

  it('정해진 겹을 지면 홀리고, 지고 있던 것이 모두 되돌아간다', () => {
    const b = curse(['warrior', 'mage']);
    const u = foe(b);
    for (let i = 1; i < stacks; i++) beat(b, 'warrior');
    expect([layers(b, 'warrior'), u.mem.gauge]).toEqual([stacks - 1, d.layers - stacks + 1]);
    const ev = beat(b, 'warrior');
    expect([marks(ev, 'charm'), layers(b, 'warrior'), u.mem.gauge]).toEqual([['warrior'], 0, d.layers]);
    // 털어 낸 것이 아니라서 왕은 다치지 않는다
    expect(damage(ev, u)).toHaveLength(1);
    // 홀리지 않는 구슬을 지녔거나 무적이면 되돌아가기만 한다
    for (const proof of ['foxbead', 'vajra'] as const) {
      const c = curse(['warrior', 'mage']);
      const w = hero(c, 'warrior');
      if (proof === 'foxbead') w.charm = 'foxbead';
      for (let i = 1; i < stacks; i++) beat(c, 'warrior');
      if (proof === 'vajra') w.status.vajra = 3;
      expect([marks(beat(c, 'warrior'), 'charm'), foe(c).mem.gauge], proof).toEqual([[], d.layers]);
    }
  });

  it('턴 끝에 떨어진 별로 마지막 겹을 져도 다음 한 턴만 홀린다', () => {
    const b = curse(['mage', 'warrior']);
    const m = hero(b, 'mage');
    for (let i = 1; i < stacks; i++) beat(b, 'mage');
    freezeKing(foe(b));
    resolveRound(b, { mage: cast(m, 'meteor'), warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) });
    expect([marks(beat(b), 'charm'), m.status.charm]).toEqual([['mage'], 1]);
  });

  it('쉬거나 씻으면 되돌아가며, 겹마다 왕이 정해진 몫만큼 다친다', () => {
    for (const way of ['rest', 'purify'] as const) {
      const b = curse(['warrior', 'taoist']);
      const u = foe(b);
      beat(b, 'warrior');
      beat(b, 'warrior');
      u.hp = u.maxHp;
      freezeKing(u);
      const t0 = hero(b, 'taoist');
      const orders = way === 'rest' ? { warrior: REST, taoist: does({ kind: 'item', item: 'meat', target: 'taoist' }) } : { warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }), taoist: cast(t0, 'purify') };
      const ev = resolveRound(b, orders as Record<string, Order>);
      expect([layers(b, 'warrior'), u.mem.gauge], way).toEqual([0, d.layers]);
      expect(near(sum(damage(ev, u)), u.maxHp * d.backlash * 2, 0.02), way).toBe(true);
    }
  });

  it('모두 옮겨 가면 제정신이 들어 정해진 턴 동안 주저앉고, 일어나면 다시 뒤집어쓴다', () => {
    const b = curse();
    const u = foe(b);
    beat(b, ...PARTY);
    expect([u.mem.gauge, u.form]).toEqual([d.layers - 4, 0]);
    const ev = beat(b, ...PARTY);
    expect([u.mem.gauge, forms(ev, u).at(-1), marks(ev, 'broken'), u.tell?.text]).toEqual([0, 2, [u.uid], d.down]);
    expect(PARTY.map((c) => layers(b, c))).toEqual([0, 0, 0, 0]);
    for (let i = 0; i < d.sane; i++) turn(b);
    expect([u.mem.gauge, u.form]).toEqual([d.layers, 0]);
  });

  it('절반 아래로 줄면 모습이 바뀌고, 되돌아오면 본디 모습이 된다', () => {
    const b = curse();
    const u = foe(b);
    beat(b, ...PARTY);
    expect(u.form).toBe(0);
    expect(forms(beat(b, 'warrior'), u)).toEqual([1]);
    freezeKing(u);
    expect(forms(turn(b), u).at(-1)).toBe(0);
  });

  it('쓰러진 사람이 지고 있던 저주도 되돌아간다', () => {
    const b = curse();
    beat(b, 'warrior', 'mage');
    hero(b, 'mage').hp = 0;
    beat(b);
    expect(foe(b).mem.gauge).toBe(d.layers - 1);
  });
});

// ───────── 노리개 ─────────

describe('노리개', () => {
  /** 이 노리개를 단 사람이 끼어 있는 싸움 */
  const wearing = (charm: CharmId, heroes: ClassId[], mobs: DenMob[], who = heroes[0]!): Battle => {
    const b = pit(heroes, mobs);
    hero(b, who).charm = charm;
    return b;
  };

  it('하이에나 이빨: 적을 쓰러뜨리면 남은 적이 모두 겁먹는다', () => {
    const { status, turns } = CHARMS.hyenafang.scares!;
    const b = wearing('hyenafang', ['warrior', 'rogue'], ['dustbug', 'moneybug', 'pupa']);
    const ev = still(b, { warrior: hit(frail(foe(b))) });
    expect(new Set(marks(ev, status))).toEqual(new Set(foes(b).slice(1).map((u) => u.uid)));
    expect(foe(b, 1).status[status]).toBe(turns);
    // 다른 사람이 쓰러뜨리면 겁먹지 않는다
    const c = wearing('hyenafang', ['warrior', 'rogue'], ['dustbug', 'moneybug', 'pupa']);
    expect(marks(still(c, { rogue: hit(frail(foe(c))) }), status)).toEqual([]);
  });

  it('두꺼비 배: 받은 피해의 한 몫을 다음 턴이 끝날 때로 미루고, 그것만으로 쓰러지지는 않는다', () => {
    const { defers } = CHARMS.toadbelly;
    const b = wearing('toadbelly', ['warrior'], ['dustbug']);
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    Object.assign(me, { hp: 10_000, maxHp: 10_000, mp: me.maxMp });
    Object.assign(u, { atk: 2_000, stance: 'normal', plan: { kind: 'attack' } });
    const [now] = damage(turn(b), me);
    const later = damage(still(b), me);
    expect(later).toHaveLength(1);
    expect(near(later[0]! / (now! + later[0]!), defers!, 0.02)).toBe(true);
    // 미룬 것까지 더하면 본디 다칠 만큼이다
    const whole = u.atk * (blow(b, u, Object.assign(me, { charm: null }), 'normal') / 1_000);
    expect(near(now! + later[0]!, whole, 0.1)).toBe(true);
    me.charm = 'toadbelly';
    expect(damage(still(b), me)).toEqual([]);
    Object.assign(me.mem, { due: 5_000 });
    me.hp = 10;
    still(b);
    expect(me.hp).toBeGreaterThan(0);
  });

  it('두꺼비 배: 쓰러졌다 일어나면 미뤄 둔 것이 사라지고, 무적인 턴에는 막아 낸다', () => {
    const b = wearing('toadbelly', ['warrior', 'taoist'], ['dustbug']);
    const me = hero(b, 'warrior');
    Object.assign(me, { hp: 0, mem: { ...me.mem, due: 50, put: 50 } });
    const ev = [...still(b, { taoist: cast(hero(b, 'taoist'), 'revive', me) }), ...still(b), ...still(b)];
    expect([all(ev, 'revive').length, damage(ev, me)]).toEqual([1, []]);
    me.mem.due = 50;
    me.status.vajra = 1;
    const back = still(b);
    expect([damage(back, me), all(back, 'block').map((e) => e.uid)]).toEqual([[], ['warrior']]);
    expect(damage(still(b), me)).toEqual([]);
  });

  it('붉은 실: 내가 기술로 얻는 좋은 상태를 가장 약해진 동료도 잠깐 얻는다', () => {
    const { binds } = CHARMS.redstring;
    const b = hardy(wearing('redstring', ['warrior', 'taoist', 'mage'], ['dustbug']));
    hero(b, 'mage').hp = 100;
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'warrior')) });
    expect(marks(ev, 'might')).toEqual(['warrior', 'mage']);
    expect(hero(b, 'mage').status.might).toBe(binds);
    // 이미 제게 있던 것은 덮지 않고, 모두가 얻는 것은 더 나눌 것이 없다
    hero(b, 'mage').status.might = 5;
    hero(b, 'taoist').cooldown = {};
    const again = still(b, { taoist: cast(hero(b, 'taoist'), 'might', hero(b, 'warrior')) });
    expect([marks(again, 'might'), hero(b, 'mage').status.might]).toEqual([['warrior'], 4]);
    // 호령처럼 저만 얻는 것은 나누지 않는다
    hero(b, 'warrior').charm = 'redstring';
    expect(marks(still(b, { warrior: cast(hero(b, 'warrior'), 'roar') }), 'taunt')).toEqual(['warrior']);
  });

  it('두 얼굴 부채: 앞줄이 있어도 가까이서 뒷줄까지 닿되, 뒷줄에는 조금 약하다', () => {
    const { spans } = CHARMS.twofacefan;
    const b = wearing('twofacefan', ['warrior', 'rogue'], ['dustbug', 'silkworm']);
    const [w, front, back] = [hero(b, 'warrior'), foe(b), foe(b, 1)];
    expect([aimable(b, w, 'near'), aimable(b, hero(b, 'rogue'), 'near')]).toEqual([[front, back], [front]]);
    expect(damage(still(b, { warrior: hit(back) }), back, 'hit')).toHaveLength(1);
    freezeKing(back);
    const cut = blow(b, w, back);
    front.hp = 0;
    expect(cut / blow(b, w, back)).toBeCloseTo(1 - spans!);
  });

  it('염주: 두 턴 이상 기다려야 하는 기술만 일찍 돌아온다', () => {
    const { hastes } = CHARMS.beads;
    const b = wearing('beads', ['taoist', 'warrior'], ['dustbug']);
    const t0 = hero(b, 'taoist');
    for (const id of ['healall', 'vajra', 'purify', 'heal'] as const) expect(waitOf(t0, id), id).toBe(SKILLS[id].wait >= 2 ? SKILLS[id].wait - hastes! : SKILLS[id].wait);
    const left = (charm: CharmId | null): number => {
      const c = pit(['taoist'], ['dustbug']);
      hero(c, 'taoist').charm = charm;
      still(c, { taoist: cast(hero(c, 'taoist'), 'healall') });
      let n = 0;
      while (blockedBy(c, hero(c, 'taoist'), 'healall')) {
        still(c);
        n += 1;
      }
      return n;
    };
    expect(left(null) - left('beads')).toBe(hastes);
  });

  it('떼어 낸 부적: 나쁜 상태를 건 적도 함께 걸린다', () => {
    const b = hardy(wearing('torntalisman', ['warrior', 'mage'], ['gecko', 'dustbug']));
    const u = foe(b);
    let back = 0;
    for (let i = 0; i < 12 && back === 0; i++) {
      Object.assign(will(u, 'trowelslap', 'warrior'), { status: {} });
      const ev = turn(b);
      const got = marks(ev, 'frost');
      expect(got.includes(u.uid)).toBe(got.includes('warrior'));
      back += got.includes(u.uid) ? 1 : 0;
    }
    expect(back).toBe(1);
    // 다른 사람이 걸린 것은 되돌아가지 않는다
    for (let i = 0; i < 8; i++) {
      Object.assign(will(u, 'trowelslap', 'mage'), { status: {} });
      expect(marks(turn(b), 'frost')).not.toContain(u.uid);
    }
    // 되돌아간 화상도 턴마다 다치게 한다
    const w = hardy(wearing('torntalisman', ['warrior'], ['candlesnail', 'dustbug']));
    const snail = Object.assign(foe(w), { atk: 1_000 });
    for (let i = 0; i < 40 && !has(snail, 'burn'); i++) turn(will(snail, 'hotwax', 'warrior') && w);
    expect([snail.sting.burn, damage(still(w), snail, 'burn').length > 0]).toEqual([hero(w, 'warrior').sting.burn, true]);
    // 주인과 왕은 저를 홀리지 않는다
    const c = hardy(tough(stage({ heroes: ['warrior'], mobs: ['gumiho'], boss: 'gumiho' })));
    hero(c, 'warrior').charm = 'torntalisman';
    const lured: string[] = [];
    for (let i = 0; i < 12 && lured.length === 0; i++) {
      will(foe(c), 'charm', 'warrior');
      lured.push(...marks(turn(c), 'charm'));
    }
    expect(lured).toEqual(['warrior']);
  });

  it('떼어 낸 부적: 되돌리지 못하는 것을 적은 글이 실제와 같다', () => {
    const gives = Object.entries(MOB_SKILLS).flatMap(([id, s]) => (s.gives && !statusOf(s.gives.status).good ? [[s.gives.status, id as MobSkillId] as const] : []));
    for (const [s, skill] of new Map(gives)) {
      const b = hardy(wearing('torntalisman', ['warrior'], ['gecko', 'dustbug']));
      const u = foe(b);
      let ev: BattleEvent[] = [];
      for (let i = 0; i < 40 && !marks(ev, s).includes('warrior'); i++) {
        Object.assign(hero(b, 'warrior'), { status: {} });
        ev = turn(will(u, skill, 'warrior') && b);
      }
      expect(marks(ev, s), skill).toContain('warrior');
      expect(CHARMS.torntalisman.desc.includes(statusOf(s).name), statusOf(s).name).toBe(!marks(ev, s).includes(u.uid));
    }
  });
});

describe('동료의 판단', () => {
  const LEVEL = 23;
  const aimOf = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);
  /** 적의 예고와 자세를 지우고 세워 둔 싸움. 물건은 없다 */
  const scene = (heroes: ClassId[], mobs: DenMob[], seed = 1): Battle => {
    const b = stage({ heroes, mobs, level: LEVEL, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, evade: 0 });
    return b;
  };
  const choose = (b: Battle): Record<string, Order> => chooseOrders(b, living(b, 'ally'));
  const thought = (b: Battle, u: Unit, id: SkillId, to: Unit): ReturnType<typeof ideasOf>[number] => ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === 'skill' && i.cmd.skill === id && i.cmd.target === to.uid)!;

  it('매달린 적은 멀리서 맞혀 떨어뜨리면, 뒤이어 가까이서 치는 사람도 닿는다고 본다', () => {
    const b = scene(['mage', 'warrior'], ['gecko', 'dustbug']);
    const [m, w, up, down] = [hero(b, 'mage'), hero(b, 'warrior'), foe(b), foe(b, 1)];
    quick(m);
    const reach = (order: Order): string[] => aimable(look(b, w, { mage: order }).b, w, 'near').map((f) => f.uid);
    expect([reach(REST), reach(cast(m, 'fire', up))]).toEqual([[down.uid], [up.uid, down.uid]]);
  });

  it('불을 쓰면 불나방이 달려들어 지는 것과, 그만큼 다치는 것을 함께 본다', () => {
    const b = scene(['mage', 'warrior'], ['firemoth', 'dustbug']);
    const [m, moth, bug] = [hero(b, 'mage'), foe(b), foe(b, 1)];
    m.slots = ['fire', 'frost'];
    const [fire, frost] = [thought(b, m, 'fire', bug), thought(b, m, 'frost', bug)];
    expect([fire, frost].map((i) => i.hits.map((h) => [h.to.mob, h.burst]))).toEqual([[['dustbug', expect.anything()], ['firemoth', Infinity]], [['dustbug', expect.anything()]]]);
    expect(fire.draws).toBeGreaterThan(frost.draws);
    // 앞사람이 불을 쓰기로 했으면 불나방은 없는 셈 친다
    quick(m);
    expect(look(b, hero(b, 'warrior'), { mage: cast(m, 'fire', bug) }).foes.map((f) => f.uid)).toEqual([bug.uid]);
    expect(look(b, hero(b, 'warrior'), { mage: cast(m, 'frost', bug) }).foes.map((f) => f.uid)).toEqual([moth.uid, bug.uid]);
  });

  it('불을 보고 달려드는 것에 곧바로 쓰러질 것 같으면 불을 쓰지 않는다', () => {
    const spell = (hp: number): string | undefined => {
      const b = scene(['mage', 'warrior'], ['mulberry', 'firemoth', 'firemoth']);
      const m = Object.assign(hero(b, 'mage'), { hp, maxHp: hp });
      m.slots = ['hell', 'frost'];
      const { cmd } = choose(b).mage!;
      return cmd.kind === 'skill' ? cmd.skill : cmd.kind;
    };
    expect(spell(20_000)).toBe('hell');
    expect(spell(700)).not.toBe('hell');
  });

  it('등불부터 끄고, 등불 곁의 적은 쓰러뜨릴 수 있다고 보지 않는다', () => {
    const b = scene(['mage', 'rogue'], ['kaloula', 'lotuslamp']);
    const [toad, lamp] = [foe(b), foe(b, 1)];
    // 둘 다 한 대면 쓰러질 만큼 다쳤다
    for (const f of [toad, lamp]) f.hp = 1;
    hero(b, 'mage').slots = ['fire'];
    expect(aimOf(choose(b).mage!)).toBe(lamp.uid);
    // 앞사람이 때려도 1이 남고, 등불을 끄기로 했으면 다음 사람이 쓰러뜨린다
    const after = (order: Order): number[] => look(b, hero(b, 'rogue'), { mage: order }).foes.map((f) => f.hp);
    quick(hero(b, 'mage'));
    expect([after(cast(hero(b, 'mage'), 'fire', toad)), after(cast(hero(b, 'mage'), 'fire', lamp))]).toEqual([[1, 1], [1]]);
    expect(aimOf(choose(b).rogue!)).toBe(toad.uid);
  });

  it('종이 울리는 턴과 배가 부른 왕이 게워 내는 턴에는 그만큼 더 맞을 것으로 본다', () => {
    const bell = (rings: boolean): number => {
      const b = scene(['warrior', 'mage'], ['bellrat', 'dustbug', 'moneybug']);
      if (rings) will(foe(b), 'tollbell').tell = { text: '', tone: 'warn' };
      return sum(living(b, 'ally').map((u) => incoming(look(b, u, {}), u.uid)));
    };
    expect(bell(true)).toBeGreaterThan(bell(false));
    const { belch, full } = rule('beamtoad', 'hoard') as Hoard;
    const spill = (surge: number): number => {
      const b = court('beamtoad', ['warrior', 'mage']);
      Object.assign(will(foe(b), belch), { atk: 500, tell: { text: '', tone: 'warn' } }).mem.surge = surge;
      return incoming(look(b, hero(b, 'mage'), {}), 'mage');
    };
    expect(spill(1 + full) / spill(1)).toBeCloseTo(1 + full);
  });

  it('뿔을 받을 자리에 숨은 사람이 서 있으면 아무도 맞지 않는다고 본다', () => {
    const { charge } = rule('haetae', 'queue') as Queue;
    const hurts = (hides: boolean): number => {
      const b = court('haetae', ['rogue', 'warrior'], { alone: true });
      Object.assign(will(foe(b), charge), { atk: 500, tell: { text: '', tone: 'warn' } }).mem.back = 0;
      quick(hero(b, 'rogue'));
      if (hides) hero(b, 'rogue').status.hide = 3;
      return sum(living(b, 'ally').map((u) => incoming(look(b, hero(b, 'warrior'), { rogue: REST }), u.uid)));
    };
    expect([hurts(true), hurts(false) > 0]).toEqual([0, true]);
  });

  it('부고를 받은 사람을 씻어 주면 그날 다칠 만큼을 덜 것으로 본다. 싸움이 먼저 끝날 것 같으면 치지 않는다', () => {
    const gain = (doomed: number | null, hp: number): number => {
      const b = scene(PARTY, ['jackdaw', 'hyena']);
      for (const f of foes(b)) Object.assign(f, { hp, maxHp: hp });
      if (doomed) hero(b, 'mage').status.doomed = doomed;
      const t0 = hero(b, 'taoist');
      t0.slots = ['purify'];
      return ideasOf(look(b, t0, {}), false).find((i) => i.cmd.kind === 'skill')!.gain;
    };
    expect(gain(2, 9_000)).toBeGreaterThan(gain(null, 9_000) * 1.4);
    expect(gain(4, 300)).toBeCloseTo(gain(null, 300));
  });

  it('복덩이는 쓰러뜨리지 않아도 싸움이 끝나는 것으로 본다', () => {
    const long = (mob: DenMob): number => {
      const b = scene(['warrior'], ['dustbug', mob]);
      for (const f of foes(b)) Object.assign(f, { hp: 5_000, maxHp: 5_000 });
      return look(b, hero(b, 'warrior'), {}).long;
    };
    expect(long('moneybug')).toBeLessThan(long('bedbug'));
  });

  it('게워 내려는 왕의 배가 거의 찼으면, 막지 않고 먼저 때려 터뜨린다', () => {
    const d = rule('beamtoad', 'hoard') as Hoard;
    // 넷이 함께 때리면 터지고, 한 사람이라도 막으면 모자라는 만큼이다
    const share = 0.94;
    const burst = Array.from({ length: 8 }, (_, i) => {
      const run = outfit(squad('warrior', LEVEL, i + 1), 3);
      const b = openBattle(run, place(run, ['beamtoad']), false);
      const u = will(foe(b), d.belch);
      Object.assign(u.mem, { clock: d.every, struck: u.maxHp * d.holds * share, surge: surgeOf(d, share) });
      return marks(resolveRound(b, choose(b)), 'broken').includes(u.uid);
    });
    expect(burst.filter(Boolean).length).toBeGreaterThan(5);
    // 다음 턴 끝에야 떨어지는 별로는 막지 못한다
    const b = court('beamtoad');
    const [u, m] = [will(foe(b), d.belch), quick(hero(b, 'mage'))];
    Object.assign(u.mem, { clock: d.every, struck: u.maxHp * d.holds * share, surge: surgeOf(d, share) });
    const halts = (id: SkillId): boolean => foiled(look(b, m, {}), cast(m, id, u), u.maxHp) !== null;
    expect([halts('fire'), halts('meteor')]).toEqual([true, false]);
  });

  it('게워 내기 직전의 배를 제가 크게 채우면, 그만큼 세게 맞을 것까지 본다', () => {
    const d = rule('beamtoad', 'hoard') as Hoard;
    /** 채우지 않으면 맹공으로 쳐도 넉넉히 버틸 체력으로, 이만큼 담는 배에 맞서 고른 자세 */
    const pose = (need: number): string => {
      const b = court('beamtoad', ['rogue']);
      const [u, r] = [will(foe(b), d.belch), quick(hero(b, 'rogue'))];
      Object.assign(r, { slots: ['vital'], mp: r.maxMp, level: LEVEL });
      Object.assign(u, { atk: 300, maxHp: need / d.holds, hp: need / d.holds, tell: { text: '', tone: 'warn' } });
      Object.assign(u.mem, { clock: d.every, struck: 0, surge: 1 });
      const spill = incoming(look(b, r, {}), 'rogue');
      Object.assign(r, { hp: spill * 5, maxHp: spill * 5 });
      return choose(b).rogue!.stance;
    };
    // 작은 배는 한 번에 크게 차지만, 큰 배는 좀처럼 차지 않는다
    expect([pose(3_000), pose(400_000)]).toEqual(['guard', 'assault']);
  });

  it('복덩이는 맨 나중까지 남겨 둔다', () => {
    for (const cls of ['warrior', 'rogue', 'mage'] as const) {
      const b = scene([cls], ['moneybug', 'dustbug']);
      // 복덩이가 더 다쳐 있다
      foe(b).hp = Math.round(foe(b).maxHp * 0.3);
      expect(aimOf(choose(b)[cls]!), cls).not.toBe(foe(b).uid);
    }
  });

  it('액막이가 이미 쇠약하면, 다른 적을 겨눈 쇠약부도 얻을 것이 없다고 본다', () => {
    const gain = (mob: DenMob): number => {
      const b = scene(['taoist', 'warrior'], ['kaloula', mob]);
      for (const f of foes(b)) Object.assign(f, { hp: 20_000, maxHp: 20_000, atk: 500 });
      foe(b, 1).status.curse = 5;
      hero(b, 'taoist').slots = ['curse'];
      return thought(b, hero(b, 'taoist'), 'curse', foe(b)).gain;
    };
    expect(gain('bedbug')).toBeGreaterThan(0);
    expect(gain('driedfish')).toBeLessThan(gain('bedbug') * 0.3);
  });

  it('액막이가 서 있으면 불씨는 그것이 받을 것으로 셈하고, 겨눈 적에게는 때린 만큼만 친다', () => {
    const ember = (mob: DenMob): number => {
      const b = scene(['mage'], ['papermagpie', mob]);
      for (const f of foes(b)) Object.assign(f, { hp: 90_000, maxHp: 90_000 });
      const m = hero(b, 'mage');
      m.slots = ['ember'];
      return thought(b, m, 'ember', foe(b)).hits[0]!.n;
    };
    expect(ember('bedbug')).toBeGreaterThan(0);
    expect(near(ember('driedfish') / ember('bedbug'), 1, 0.02)).toBe(true);
  });

  it('줄의 끝을 무는 적이 있으면, 다친 사람을 비켜 세우고 튼튼한 사람이 대신 선다', () => {
    const SLOTS: Partial<Record<ClassId, SkillId[]>> = { warrior: ['double'], mage: ['fire', 'frost'], taoist: ['curse'] };
    /** 줄의 이 끝에 선 사람 */
    const ends = (mob: DenMob, at0: 0 | -1): (string | undefined)[] => Array.from({ length: 6 }, (_, i) => {
      const b = scene(['warrior', 'mage', 'taoist'], [mob, mob, mob], i + 1);
      for (const f of foes(b)) Object.assign(f, { atk: 300, spd: 1, hp: 30_000, maxHp: 30_000 });
      for (const u of living(b, 'ally')) u.slots = SLOTS[u.cls!]!;
      const m = hero(b, 'mage');
      // 여느 때라면 맨 먼저 움직인다
      Object.assign(m, { hp: Math.round(m.maxHp * 0.7), spd: 40 });
      return lineOf(b, choose(b)).at(at0);
    });
    expect([ends('stoneturtle', 0), ends('stonelion', -1)]).toEqual([Array(6).fill('warrior'), Array(6).fill('warrior')]);
  });

  it('한 실에 묶인 사람을 고치면 둘이 함께 낫는 것까지 친다', () => {
    const gain = (tied: boolean): number => {
      const b = court('silklady', PARTY, { alone: true, hp: 40_000 });
      Object.assign(foe(b), { atk: 700, stance: 'normal', plan: { kind: 'attack' }, tell: null });
      for (const cls of ['warrior', 'rogue'] as const) {
        const u = hero(b, cls);
        u.hp = Math.round(u.maxHp * 0.3);
        if (tied) Object.assign(u, { status: { tied: 3 }, mem: { ...u.mem, knot: u.hp } });
      }
      hero(b, 'taoist').slots = ['heal'];
      return thought(b, hero(b, 'taoist'), 'heal', hero(b, 'warrior')).gain;
    };
    expect(gain(true)).toBeGreaterThan(gain(false) * 1.3);
  });

  /** 네 사람이 장비를 갖추고 왕과 싸우며 벌어진 일을 모두 모은다. 왕도 사람도 턴마다 기운을 되찾는다 */
  const spar = (king: KingId): { u: Unit; ev: BattleEvent[] } => {
    const ev: BattleEvent[] = [];
    let u!: Unit;
    for (let seed = 1; seed <= 4; seed++) {
      const run = outfit(squad('warrior', LEVEL, seed), 3);
      const b = openBattle(run, place(run, [king, ...escortOf(king)]), false);
      u = foe(b);
      for (let i = 0; i < 16 && !b.over; i++) {
        ev.push(...resolveRound(b, choose(b)));
        for (const x of [u, ...living(b, 'ally')]) Object.assign(x, { hp: x.maxHp, mp: x.maxMp });
      }
    }
    return { u, ev };
  };

  it('한 실에 묶이면 둘이 함께 때려 끊는다', () => {
    const { u, ev } = spar('silklady');
    // 저마다 제 할 일만 하면 셋에 둘도 끊지 못한다
    expect(marks(ev, 'broken').filter((x) => x === u.uid).length / (marks(ev, 'tied').length / 2)).toBeGreaterThan(0.75);
  });

  it('줄에 붙는 왕은 다른 줄이 더 때려 이어서 갈아타게 한다', () => {
    const { u, ev } = spar('batlord');
    expect(marks(ev, 'broken').filter((x) => x === u.uid).length).toBeGreaterThan(6);
  });

  it('저주를 진 사람이 쉬는 것은 털어 낼 겹만큼 값을 친다', () => {
    const rests = (mine: number): number => {
      const b = court('cursetiger');
      const m = hero(b, 'mage');
      if (mine > 0) m.status.hexed = 9;
      m.mem.hexed = mine;
      return courtWorth(look(b, m, {}), REST, 0);
    };
    expect([rests(0), rests(1) > 0, rests(2) / rests(1)]).toEqual([0, true, expect.closeTo(2)]);
  });

  it('저주는 나눠 져서, 거의 홀리지 않고 제정신이 들게 한다', () => {
    const { u, ev } = spar('cursetiger');
    expect([marks(ev, 'charm').length <= 2, forms(ev, u).filter((x) => x === 2).length > 7]).toEqual([true, true]);
  });
});
