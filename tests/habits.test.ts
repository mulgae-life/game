import { describe, expect, it } from 'vitest';
import { foresee } from '../src/core/ai/foresee';
import { biters, grazed, ideasOf, type Idea } from '../src/core/ai/ideas';
import { PLAIN, look } from '../src/core/ai/view';
import { aimable, blockedBy, blowsOf, forecast, living, missOf, munch, resolveRound, routeOf, skillTargets, startBattle, unitOf } from '../src/core/battle';
import { smite } from '../src/core/battle/bosses/rule';
import { castCombo } from '../src/core/battle/combos';
import { enwrap, hurt, mend } from '../src/core/battle/damage';
import { charmed, heroAct } from '../src/core/battle/heroes';
import { moveNo } from '../src/core/battle/state';
import { gather } from '../src/core/craft';
import { crafted } from '../src/core/loot';
import { equip, heroUnit, makeHero } from '../src/core/party';
import { makeRng, next } from '../src/core/rng';
import type { ArtId, Battle, BattleEvent, BossId, ClassId, HabitId, MobId, MobSkillId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { ARTS, CLASSES, CLASS_IDS } from '../src/data/classes';
import { GRADES, HABITS, HABIT_IDS, SLICK_SKILL, strengthOf, type Grade } from '../src/data/craft';
import { BOSS_IDS, KING_IDS, MOBS, escortOf } from '../src/data/mobs';
import { COMBOS, SKILLS, STANCE_IDS, comboOf, type SkillDef } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS, type Trait } from '../src/data/traits';
import { REST, all, at, calm, cast, does, fell, foe, foes, frail, freeze, hardy, hero, hit, near, stage, still, sum, turn } from './kit';

// 몹의 버릇이 깃든 장비 여섯. 벌어지는 일과, 화면의 예상과, 동료가 그려 보는 싸움이 같아야 한다

const LIST = Object.values(SKILLS);
/** 한 적을 겨눠 치는 기술 */
const SINGLE = LIST.filter((s) => (s.blow || s.follows) && s.target === 'enemy' && !s.later);
const WIDE = LIST.filter((s) => s.blow && s.target === 'foes' && !s.later);
/** 운(±7%)에 반올림을 더한 폭 */
const LUCK = 0.08;

const wear = (u: Unit, id: HabitId, grade: Grade = 3): number => {
  const by = strengthOf(id, grade);
  u.habits = { ...u.habits, [id]: by };
  return by;
};
const split = (ev: BattleEvent[]): number => all(ev, 'habit').filter((e) => e.habit === 'halve').length;
/** 이 적이 입은 피해. 체력을 걸고 잃은 것은 뺀다 */
const taken = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'damage').flatMap((e) => (e.uid === u.uid && e.kind !== 'cost' ? [e.amount] : []));

/** 네 사람과, 가만히 서 있는 적들 */
function scene(mobs: MobId[] = ['lostwarrior', 'lostrogue', 'lostmage'], heroes: ClassId[] = CLASS_IDS, seed = 7): Battle {
  const b = stage({ heroes, mobs, seed });
  calm(b);
  return b;
}
/** 이 사람의 한 수만 벌인다 */
function act(b: Battle, u: Unit, { stance, cmd }: Order): BattleEvent[] {
  const ev: BattleEvent[] = [];
  u.stance = stance;
  u.mem.move = moveNo(cmd, stance);
  heroAct(b, ev, u, cmd as never);
  return ev;
}
/** 같은 판을 버릇 없이와 있게 치른 것. 씨앗이 같아 운도 같다 */
function twice(make: () => Battle, id: HabitId, cls: ClassId, order: (b: Battle, u: Unit) => Order, ready: (b: Battle, u: Unit) => void = () => undefined): { bare: BattleEvent[]; worn: BattleEvent[]; b: Battle; u: Unit } {
  const [was, now] = [make(), make()];
  const [x, u] = [hero(was, cls), hero(now, cls)];
  wear(u, id);
  ready(was, x);
  ready(now, u);
  return { bare: act(was, x, order(was, x)), worn: act(now, u, order(now, u)), b: now, u };
}

describe('장비에 깃든 버릇', () => {
  it('만들어 입은 것의 세기가 싸우는 사람에게 그대로 들어가고, 벗으면 없다', () => {
    for (const cls of CLASS_IDS) for (const id of HABIT_IDS) for (const grade of GRADES) {
      const h = makeHero(cls, 'me', 30);
      expect(heroUnit(h).habits).toBeUndefined();
      equip(h, crafted(id, cls, 1, grade));
      expect(heroUnit(h).habits, `${cls} ${id} ${grade}`).toEqual({ [id]: HABITS[id].by[grade - 1] });
    }
  });
});

describe('다칠수록 사나워지는 무기', () => {
  /** 버릇이 얼마나 올랐는지. 절반까지 줄면 다 오른다 */
  const risen = (u: Unit): number => Math.min(1, (1 - u.hp / u.maxHp) * 2);

  it('체력이 줄수록 세져 절반이면 다 오르고, 예상치도 똑같이 커진다', () => {
    for (const cls of CLASS_IDS) for (const grade of GRADES) for (const share of [1, 0.75, 0.5, 0.1]) {
      const b = scene();
      const u = hero(b, cls);
      u.hp = Math.round(u.maxHp * share);
      const plain = forecast(b, u, hit(foe(b)))!;
      const by = wear(u, 'sting', grade);
      const lift = 1 + by * risen(u);
      expect(near(forecast(b, u, hit(foe(b)))! / plain, lift, 0.03), `${cls} ${grade} ${share}`).toBe(true);
      const { bare, worn } = twice(() => scene(), 'sting', cls, (x) => hit(foe(x)), (_, x) => void (x.hp = Math.round(x.maxHp * share)));
      expect(near(taken(worn, foe(b))[0]! / taken(bare, foe(b))[0]!, 1 + strengthOf('sting', 3) * risen(u), 0.03), `${cls} ${share} 실제`).toBe(true);
    }
  });

  it('막 건 체력은 잃은 것으로 치지 않는다. 마력 대신 낸 체력도 같다', () => {
    for (const s of SINGLE.filter((x) => x.hpCost)) {
      const { bare, worn, u } = twice(() => scene(), 'sting', s.cls, (b, x) => cast(x, s.id, foe(b)), (_, x) => void (x.mp = Math.round(x.maxMp / 2)));
      expect(all(worn, 'damage').some((e) => e.kind === 'cost' && e.uid === u.uid && e.amount > 0), s.name).toBe(true);
      expect(taken(worn, foe(scene())), s.name).toEqual(taken(bare, foe(scene())));
      expect(u.mem.since, '다음에 칠 때까지 남지 않는다').toBeUndefined();
    }
    const ink = twice(() => scene(), 'sting', 'mage', (b, x) => cast(x, 'thunder', foe(b)), (_, x) => void Object.assign(x, { arts: ['bloodink'], mp: 0 }));
    expect(ink.u.hp).toBeLessThan(ink.u.maxHp);
    for (const f of foes(ink.b)) expect(taken(ink.worn, f)).toEqual(taken(ink.bare, f));
  });

  it('걸고 난 뒤에 다시 칠 때는 잃은 것이다', () => {
    const b = scene();
    const u = hero(b, 'warrior');
    const by = wear(u, 'sting');
    act(b, u, cast(u, 'last', foe(b)));
    const now = forecast(b, u, hit(foe(b)))!;
    delete u.habits;
    expect(near(now / forecast(b, u, hit(foe(b)))!, 1 + by * risen(u), 0.03)).toBe(true);
  });

  it('치는 기술마다 다친 채로 낸 예상과 실제가 맞는다', () => {
    for (const s of [...SINGLE, ...WIDE]) for (const share of [0.9, 0.4]) for (const echo of [false, true]) {
      // 천벌은 치자마자 자세를 무너뜨려, 버릇이 없어도 분신의 몫이 예상보다 크다
      if (echo && s.id === 'judge') continue;
      const b = scene();
      const u = hero(b, s.cls);
      Object.assign(u, { hp: Math.round(u.maxHp * share), mp: Math.round(u.maxMp / 2), ...(echo ? { status: { echo: 3 } } : {}) });
      wear(u, 'sting');
      const o = cast(u, s.id, foe(b), 2);
      const guess = sum(blowsOf(b, u, { ...o.cmd, target: foe(b).uid } as never, 'normal'));
      const real = sum(taken(act(b, u, o), foe(b)));
      expect(near(real, guess, LUCK), `${s.name} ${share} ${echo}: 예상 ${guess}, 실제 ${real}`).toBe(true);
    }
  });

  it('고치는 힘, 독과 화상, 연계로 터지는 독은 그대로다', () => {
    const wounded = (_: Battle, x: Unit): void => void (x.hp = Math.round(x.maxHp * 0.2));
    const healed = twice(() => scene(), 'sting', 'taoist', (b, x) => cast(x, 'heal', hero(b, 'mage')), (b, x) => (wounded(b, x), void (hero(b, 'mage').hp = 1)));
    expect(all(healed.worn, 'heal').map((e) => e.amount)).toEqual(all(healed.bare, 'heal').map((e) => e.amount));
    const sear = twice(() => scene(), 'sting', 'mage', (b, x) => cast(x, 'ember', foe(b)), wounded);
    const was = scene();
    act(was, Object.assign(hero(was, 'mage'), { hp: hero(sear.b, 'mage').hp }), cast(hero(was, 'mage'), 'ember', foe(was)));
    expect(foe(sear.b).sting).toEqual(foe(was).sting);
    const coat = twice(() => scene(), 'sting', 'rogue', (b, x) => cast(x, 'venom', foe(b)), wounded);
    const dry = scene();
    act(dry, hero(dry, 'rogue'), cast(hero(dry, 'rogue'), 'venom', foe(dry)));
    expect(foe(coat.b).sting).toEqual(foe(dry).sting);
    const burst = twice(() => scene(), 'sting', 'mage', (b, x) => cast(x, 'fire', foe(b)), (b, x) => (wounded(b, x), void Object.assign(foe(b), { status: { poison: 4 }, sting: { poison: 100 } })));
    expect(taken(burst.worn, foe(burst.b))[1]).toBe(taken(burst.bare, foe(burst.b))[1]);
  });

  it('되받아칠 때와 먼저 나선 합격기에도 듣고, 합격기의 예상도 맞는다', () => {
    const [bare, worn] = [false, true].map((on) => {
      const b = scene(['lostwarrior'], ['warrior']);
      const u = hero(b, 'warrior');
      u.hp = Math.round(u.maxHp / 2);
      if (on) wear(u, 'sting');
      const ev: BattleEvent[] = [];
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack', target: u.uid }, tell: { text: '', tone: 'info' } });
      ev.push(...turn(b, { warrior: hit(foe(b), 'counter') }));
      return sum(taken(ev, foe(b)));
    }) as [number, number];
    expect(near(worn / bare, 1 + strengthOf('sting', 3), 0.03)).toBe(true);
    for (const c of Object.values(COMBOS).filter((x) => x.blow && !x.blow.times)) {
      const b = scene();
      const [u, mate] = c.pair.map((cls) => hero(b, cls)) as [Unit, Unit];
      u.hp = Math.round(u.maxHp * 0.3);
      wear(u, 'sting');
      b.momentum = 100;
      const guess = forecast(b, u, does({ kind: 'combo', combo: c.id, mate: mate.uid, target: foe(b).uid }))!;
      const ev: BattleEvent[] = [];
      castCombo(b, ev, u, mate, c.id, foe(b).uid);
      expect(near(sum(taken(ev, foe(b))), guess, LUCK), c.name).toBe(true);
    }
  });

  // 준 피해로 되찾으면 뒤에 맞는 적일수록 덜 아파, 예상과 어긋난다
  it('한 번에 여럿을 치는 동안 체력을 되찾아도, 모두에게 치기 전의 체력으로 셈한 만큼 들어간다', () => {
    for (const s of WIDE) {
      const b = scene();
      const u = hero(b, s.cls);
      Object.assign(u, { hp: Math.round(u.maxHp * 0.15), mp: u.maxMp, leech: 60, atk: u.atk * 3 });
      wear(u, 'sting');
      const guess = foes(b).map((f) => sum(blowsOf(b, u, { ...cast(u, s.id, f).cmd, target: f.uid } as never, 'normal')));
      const ev = act(b, u, cast(u, s.id, foe(b)));
      foes(b).forEach((f, i) => expect(near(sum(taken(ev, f)), guess[i]!, LUCK), `${s.name} ${i}번 적: 예상 ${guess[i]}, 실제 ${sum(taken(ev, f))}`).toBe(true));
    }
  });
});

describe('끊어져도 둘이 되는 무기', () => {
  it('하나만 친 한 대마다 그 몫이 가장 약해진 다른 적에게 한 번씩 들어간다', () => {
    for (const s of [null, ...SINGLE.filter((x) => !x.chains && !x.roams && !x.through)]) for (const grade of GRADES) for (const echo of [false, true]) {
      const b = scene();
      const [to, other, low] = foes(b) as [Unit, Unit, Unit];
      low.hp = low.maxHp / 2;
      const u = hero(b, s?.cls ?? 'rogue');
      Object.assign(u, { mp: Math.round(u.maxMp / 2), ...(echo ? { status: { echo: 3 } } : {}) });
      const by = wear(u, 'halve', grade);
      const ev = act(b, u, s ? cast(u, s.id, to) : hit(to));
      const blows = all(ev, 'damage').filter((e) => e.uid === to.uid);
      expect(taken(ev, low), s?.name ?? '기본 공격').toEqual(blows.map((e) => Math.round(e.amount * by)));
      expect([split(ev), taken(ev, other)]).toEqual([blows.length, []]);
    }
  });

  it('모두 치는 것, 합격기, 고치며 덤으로 들어간 것, 독과 화상, 하늘에서 떨어지는 별은 나뉘지 않는다', () => {
    for (const s of WIDE) {
      const b = scene();
      wear(hero(b, s.cls), 'halve');
      expect(split(act(b, hero(b, s.cls), cast(hero(b, s.cls), s.id, foe(b)))), s.name).toBe(0);
    }
    for (const c of Object.values(COMBOS)) for (const first of [0, 1]) {
      const b = scene();
      const [u, mate] = [hero(b, c.pair[first]!), hero(b, c.pair[1 - first]!)];
      for (const x of [u, mate]) wear(x, 'halve');
      const ev: BattleEvent[] = [];
      castCombo(b, ev, u, mate, c.id, foe(b).uid);
      expect(split(ev), c.name).toBe(0);
    }
    const heal = scene();
    const tao = hero(heal, 'taoist');
    Object.assign(tao, { arts: ['karma'] });
    hero(heal, 'mage').hp = 1;
    wear(tao, 'halve');
    const ev = act(heal, tao, cast(tao, 'heal', hero(heal, 'mage')));
    expect([foes(heal).filter((f) => taken(ev, f).length > 0).length, split(ev)]).toEqual([1, 0]);
    const slow = scene();
    const mage = hero(slow, 'mage');
    wear(mage, 'halve');
    foe(slow).status.poison = 4;
    foe(slow).sting.poison = 100;
    const later = [...still(slow, { mage: cast(mage, 'meteor', foe(slow)) }), ...still(slow)];
    expect([split(later), all(later, 'damage').some((e) => e.kind === 'poison'), taken(later, foe(slow, 1)).length]).toEqual([0, true, 1]);
  });

  it('연계로 터진 독의 덤은 나뉘지 않는다', () => {
    const b = scene();
    const mage = hero(b, 'mage');
    const by = wear(mage, 'halve');
    Object.assign(foe(b), { status: { poison: 4 }, sting: { poison: 1000 } });
    foe(b, 1).hp -= 10;
    const ev = act(b, mage, cast(mage, 'fire', foe(b)));
    expect(taken(ev, foe(b))).toHaveLength(2);
    expect(taken(ev, foe(b, 1))).toEqual([Math.round(taken(ev, foe(b))[0]! * by)]);
  });

  it('앞뒤로 가르는 기술은 겨눈 적의 몫만 나뉜다', () => {
    const b = scene(['lostwarrior', 'lostmage', 'losttaoist']);
    const u = hero(b, 'warrior');
    wear(u, 'halve');
    expect(split(act(b, u, cast(u, 'pierce', foe(b))))).toBe(1);
  });

  // 되갚기는 앞줄을 한꺼번에 베므로 하나만 친 것이 아니다
  it('앞줄을 한꺼번에 되받아 벤 것은 나뉘지 않는다', () => {
    const b = scene(['lostwarrior', 'lostrogue', 'lostmage']);
    const u = hero(b, 'warrior');
    Object.assign(u, { arts: ['riposte'], stance: 'counter' });
    wear(u, 'halve');
    hardy(b);
    for (const f of foes(b)) Object.assign(f, { row: 0, stance: 'normal', plan: { kind: 'idle' }, tell: null });
    Object.assign(foe(b), { plan: { kind: 'attack', target: u.uid }, tell: { text: '', tone: 'info', target: u.uid } });
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect(foes(b).filter((f) => taken(ev, f).length > 0).length).toBe(3);
    expect(split(ev)).toBe(0);
  });

  it('다른 적이 없거나, 물속에 숨었거나, 물려 있거나, 허물이 막아서면 나뉘지 않고, 껍데기는 깎이지 않는다', () => {
    const lone = scene(['lostwarrior'], ['rogue']);
    wear(hero(lone, 'rogue'), 'halve');
    expect(split(act(lone, hero(lone, 'rogue'), hit(foe(lone))))).toBe(0);
    for (const ready of [(b: Battle) => void (foe(b, 1).status.under = 3), (b: Battle) => void (foe(b, 1).status.sprawled = 3), (b: Battle) => void Object.assign(hero(b, 'rogue'), { status: { bitten: 3 }, mem: { biter: Number(foe(b).uid.slice(1)) } })]) {
      const b = scene(['lostwarrior', 'lostrogue'], ['rogue']);
      wear(hero(b, 'rogue'), 'halve');
      ready(b);
      const ev = act(b, hero(b, 'rogue'), hit(foe(b)));
      expect([taken(ev, foe(b)).length, split(ev), taken(ev, foe(b, 1))]).toEqual([1, 0, []]);
    }
    const molt = stage({ heroes: ['rogue'], mobs: ['housesnake', 'slough'], boss: 'housesnake' });
    calm(molt);
    wear(hero(molt, 'rogue'), 'halve');
    expect(split(act(molt, hero(molt, 'rogue'), hit(foes(molt).find((f) => f.mob === 'slough')!)))).toBe(0);
    const clad = scene(['lostwarrior', 'diver'], ['rogue']);
    wear(hero(clad, 'rogue'), 'halve');
    const { shell } = foe(clad, 1).mem;
    act(clad, hero(clad, 'rogue'), hit(foe(clad)));
    expect([shell! > 0, foe(clad, 1).mem.shell]).toEqual([true, shell]);
  });

  it('건드리면 일이 벌어지는 것은 저절로 건드리지 않는다. 겨눈 것이면 친다', () => {
    for (const mob of ['panda', 'alleycat', 'pondsnail'] as MobId[]) {
      const b = scene(['lostwarrior', mob], ['rogue']);
      wear(hero(b, 'rogue'), 'halve');
      foe(b, 1).hp = 10;
      const ev = act(b, hero(b, 'rogue'), hit(foe(b)));
      expect([split(ev), foe(b, 1).hp], mob).toEqual([0, 10]);
    }
  });

  it('떡을 막 받아먹은 적은 저절로 건드리지 않는다', () => {
    const b = scene(['lostwarrior', 'wasp'], ['rogue']);
    wear(hero(b, 'rogue'), 'halve');
    foe(b, 1).hp = 10;
    munch(b, foe(b, 1));
    act(b, hero(b, 'rogue'), hit(foe(b)));
    expect(foe(b, 1).hp).toBe(10);
  });

  it('왕을 친 것이 왕이 지키는 알을 깨뜨려 왕을 성나게 하지 않는다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['eagle', ...escortOf('eagle')], boss: 'eagle' });
    calm(b);
    wear(hero(b, 'rogue'), 'halve');
    for (const f of foes(b)) if (f.mob === 'nestegg') f.hp = 5;
    still(b, { rogue: hit(foe(b)) });
    expect(foe(b).status.rage ?? 0).toBe(0);
  });

  it('겨눈 적이 쓰러지고도 나뉘고, 나뉜 몫에 쓰러진 것도 한 번만 쓰러진다', () => {
    const b = scene(['lostwarrior', 'lostrogue', 'lostmage'], ['rogue']);
    const u = hero(b, 'rogue');
    wear(u, 'halve');
    frail(foe(b));
    frail(foe(b, 1));
    u.spd = 9999;
    const ev = still(b, { rogue: hit(foe(b)) });
    expect(all(ev, 'down').map((e) => e.uid)).toEqual([foe(b).uid, foe(b, 1).uid]);
    const [first, second] = [at(ev, { t: 'down', uid: foe(b).uid }), at(ev, { t: 'down', uid: foe(b, 1).uid })];
    const [mark, blow] = [at(ev, { t: 'habit' }), at(ev, { t: 'damage', uid: foe(b, 1).uid })];
    expect([first < mark, mark < blow, blow < second]).toEqual([true, true, true]);
    expect([b.slain.length, b.downs, b.over]).toEqual([2, 2, null]);
    // 나뉜 몫으로 마지막 하나까지 쓰러지면 이긴다
    const end = scene(['lostwarrior', 'lostrogue'], ['rogue']);
    wear(hero(end, 'rogue'), 'halve');
    foes(end).forEach(frail);
    const over = still(end, { rogue: hit(foe(end)) });
    expect([end.over, all(over, 'down').length, all(over, 'over').length]).toEqual(['win', 2, 1]);
  });

  it('등불 곁에서 1만 남아 더 깎이지 않는 적이 있으면, 깎을 수 있는 다른 적에게 간다', () => {
    const b = scene(['lostwarrior', 'lostrogue', 'lotuslamp'], ['rogue']);
    wear(hero(b, 'rogue'), 'halve');
    frail(foe(b, 1));
    const ev = act(b, hero(b, 'rogue'), hit(foe(b)));
    expect(taken(ev, foe(b, 2)).length).toBe(1);
  });

  it('무적인 적은 나뉜 몫에도 다치지 않는다', () => {
    const b = scene(['lostwarrior', 'lostrogue'], ['rogue']);
    wear(hero(b, 'rogue'), 'halve');
    foe(b, 1).status.vajra = 3;
    act(b, hero(b, 'rogue'), hit(foe(b)));
    expect(foe(b, 1).hp).toBe(foe(b, 1).maxHp);
  });
});

describe('반짝이는 것을 두고 가지 못하는 무기', () => {
  /** 말벌 하나를 1만 남겨 두고, 까치의 무기를 든 사람과 함께 싸운다 */
  const nest = (heroes: ClassId[] = CLASS_IDS): Battle => {
    const b = scene(['wasp', 'lostrogue'], heroes);
    // 뒷줄에 서는 몹이라 앞으로 불러낸다
    Object.assign(frail(foe(b)), { row: 0 });
    return b;
  };
  /** 결말 뒤의 판에서 이 싸움으로 얻는 침 */
  const got = (b: Battle): number => {
    const run = { loop: 1, tally: { 'mat:wasp': 0 } as Record<string, number>, flags: [], party: [makeHero('rogue', 'me', 30)] };
    return gather(run, b).find((x) => x.id === 'sting')?.n ?? 0;
  };

  it('이 무기로 쓰러뜨린 것만 세기만큼 더 준다', () => {
    for (const grade of GRADES) for (const make of [(b: Battle) => hit(foe(b)), (b: Battle, u: Unit) => cast(u, 'vital', foe(b))]) {
      const b = nest();
      const u = hero(b, 'rogue');
      const by = wear(u, 'steal', grade);
      act(b, u, make(b, u));
      expect([foe(b).hp, got(b)]).toEqual([0, 1 + by]);
    }
  });

  it('동료가 쓰러뜨리거나, 독이나 화상에 쓰러지거나, 살려 두면 더 주지 않는다', () => {
    const mate = nest();
    wear(hero(mate, 'rogue'), 'steal');
    act(mate, hero(mate, 'warrior'), hit(foe(mate)));
    expect([foe(mate).hp, got(mate)]).toEqual([0, 1]);
    for (const s of ['poison', 'burn'] as const) {
      const b = nest();
      wear(hero(b, 'rogue'), 'steal');
      Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 50 } });
      still(b);
      expect([foe(b).hp, got(b)], s).toEqual([0, 1]);
    }
    const alive = nest();
    wear(hero(alive, 'rogue'), 'steal');
    foe(alive).hp = 1_000_000;
    act(alive, hero(alive, 'rogue'), hit(foe(alive)));
    expect(got(alive)).toBe(0);
  });

  it('먼저 치고 마무리는 동료가 하면 더 주지 않는다', () => {
    const b = nest();
    wear(hero(b, 'rogue'), 'steal');
    foe(b).hp = 1_000_000;
    act(b, hero(b, 'rogue'), hit(foe(b)));
    frail(foe(b));
    act(b, hero(b, 'warrior'), hit(foe(b)));
    expect(got(b)).toBe(1);
  });

  // 도둑 왕이 훔친 기술을 적는 자리와 같은 이름에 적는다
  it('홀려서 동료를 쓰러뜨려도 동료의 기술을 빼앗지 않는다', () => {
    for (const grade of GRADES) {
      const b = scene(undefined, ['rogue', 'warrior']);
      const [u, mate] = [hero(b, 'rogue'), hero(b, 'warrior')];
      wear(u, 'steal', grade);
      frail(mate);
      const skill = Object.keys(SKILLS)[strengthOf('steal', grade) - 1] as SkillId;
      Object.assign(mate, { slots: [skill], mp: mate.maxMp });
      // 넋을 놓고 서 있을 때도 있어 칠 때까지 되풀이한다
      for (let i = 0; i < 50 && mate.hp > 0; i++) charmed(b, [], u);
      expect(mate.hp).toBe(0);
      mate.hp = mate.maxHp;
      expect(blockedBy(b, mate, skill), SKILLS[skill].name).toBeNull();
    }
  });
});

describe('빠져나가는 옷', () => {
  it('적의 기본 공격에 다 듣고 기술에는 절반만 듣고, 묶이면 빠져나가지 못하고, 확률은 1을 넘지 않는다', () => {
    for (const grade of GRADES) {
      const b = scene(undefined, ['rogue']);
      const [u, f] = [hero(b, 'rogue'), foe(b)];
      u.evade = 0.12;
      const by = wear(u, 'slick', grade);
      expect(missOf(f, u, 'hit')).toBeCloseTo(0.12 + by);
      expect(missOf(f, u, 'skill')).toBeCloseTo(0.12 + by * SLICK_SKILL);
      for (const s of ['stun', 'frost'] as StatusId[]) for (const kind of ['hit', 'skill'] as const) expect(missOf(f, { ...u, status: { [s]: 2 } }, kind), `${s} ${kind}`).toBe(0);
      expect(missOf(f, { ...u, evade: 0.9, status: { dodge: 3 } }, 'hit')).toBe(1);
    }
  });

  it('그만큼 자주 빗나가고, 기술은 그 절반만큼 빗나가고, 반드시 맞는 기술은 그대로 맞는다', () => {
    const N = 3000;
    const by = strengthOf('slick', 3);
    const count = (kind: 'hit' | 'skill', sure = false): number => {
      const b = scene(undefined, ['rogue']);
      const u = hero(b, 'rogue');
      wear(u, 'slick');
      let missed = 0;
      for (let i = 0; i < N; i++) {
        const ev: BattleEvent[] = [];
        u.hp = u.maxHp;
        hurt(b, ev, foe(b), u, 1, { kind, sure });
        missed += all(ev, 'miss').length;
      }
      return missed / N;
    };
    // 표준 편차의 네 배
    for (const [kind, want] of [['hit', by], ['skill', by * SLICK_SKILL]] as const) expect(Math.abs(count(kind) - want), kind).toBeLessThan(4 * Math.sqrt((want * (1 - want)) / N));
    expect(count('skill', true)).toBe(0);
  });

  it('무적이면 막은 것으로 치고, 흘린 공격은 껍데기를 깎지 않는다', () => {
    const b = scene(undefined, ['rogue']);
    const u = hero(b, 'rogue');
    wear(u, 'slick');
    u.status.vajra = 3;
    for (let i = 0; i < 40; i++) {
      const ev: BattleEvent[] = [];
      hurt(b, ev, foe(b), u, 5, { kind: 'hit' });
      expect(ev.map((e) => e.t)).toEqual(['block']);
    }
    Object.assign(u, { status: {}, evade: 1 });
    u.mem.shell = 1;
    hurt(b, [], foe(b), u, 5, { kind: 'hit' });
    expect(u.mem.shell).toBe(1);
  });

  it('동료가 그리는 싸움에서도 기본 공격이 그만큼, 기술은 그 절반만큼 덜 닿는다', () => {
    const b = scene(['wasp'], ['rogue']);
    const u = hero(b, 'rogue');
    foe(b).atk = 50;
    const lands = (): number => look(b, u, {}).threats.find((t) => t.to === u.uid)!.lands;
    Object.assign(foe(b), { plan: { kind: 'attack', target: u.uid }, tell: { text: '', tone: 'info', target: u.uid } });
    expect(lands()).toBe(1);
    const by = wear(u, 'slick');
    expect(lands()).toBeCloseTo(1 - by);
    Object.assign(foe(b), { plan: { kind: 'skill', skill: 'waspdive', target: u.uid } });
    expect(lands()).toBeCloseTo(1 - by * SLICK_SKILL);
  });

  it('삼키거나 감거나 묶거나 씨름하는 기술은 미끄러지지 않고, 동료도 그렇게 그린다', () => {
    const grips = KING_IDS.flatMap((id): [BossId, MobSkillId][] => {
      const r = MOBS[id].rule;
      return r?.kind === 'swallow' ? [[id, r.gulp]] : r?.kind === 'web' ? [[id, r.bind]] : r?.kind === 'tie' ? [[id, r.knot]] : [];
    });
    expect(grips.length).toBeGreaterThan(2);
    for (const [boss, skill] of [...grips, ['dokkaebi', 'wrestle'] as [BossId, MobSkillId]]) {
      const b = stage({ heroes: ['warrior'], mobs: [boss], boss });
      const [f, u] = [foe(b), hero(b, 'warrior')];
      u.evade = 0;
      u.habits = { slick: 2 };
      Object.assign(f, { atk: 1, stance: 'normal', plan: { kind: 'skill', skill, target: u.uid }, tell: { text: '', tone: 'warn', target: u.uid } });
      expect(look(b, u, {}).threats.find((t) => t.from === f.uid && t.to === u.uid)?.lands, skill).toBe(1);
      const slips = (id: MobSkillId): number => {
        const ev: BattleEvent[] = [];
        smite(b, ev, f, u, id);
        return all(ev, 'miss').length;
      };
      expect([slips(skill), slips('waspdive')], skill).toEqual([0, 1]);
    }
  });

  it('홀린 동료가 친 것은 적의 공격이 아니라 흘리지 않는다', () => {
    const b = scene(undefined, ['rogue', 'warrior']);
    const u = hero(b, 'rogue');
    wear(u, 'slick');
    expect(missOf(hero(b, 'warrior'), u, 'hit')).toBe(0);
  });

  it('굳거나 느려지면 흘리지 못하고, 되물릴 것도 그대로 셈한다', () => {
    const b = scene(['lostwarrior'], ['warrior']);
    const u = hero(b, 'warrior');
    const by = wear(u, 'slick');
    expect([missOf(foe(b), u, 'hit') - missOf(foe(b), u), grazed(u)]).toEqual([by * (1 - SLICK_SKILL), 1 - by]);
    for (const s of ['stun', 'frost'] as const) {
      u.status = { [s]: 2 };
      expect([missOf(foe(b), u, 'hit') - missOf(foe(b), u), grazed(u)], s).toEqual([0, 1]);
    }
  });
});

describe('금세 아무는 옷', () => {
  const night = (ready: (u: Unit, b: Battle) => void, grade: Grade = 3): { u: Unit; heals: number[]; ev: BattleEvent[] } => {
    const b = scene(undefined, ['warrior', 'mage']);
    const u = hero(b, 'warrior');
    wear(u, 'mend', grade);
    u.hp = Math.round(u.maxHp / 2);
    ready(u, b);
    const ev = still(b);
    return { u, ev, heals: all(ev, 'heal').flatMap((e) => (e.uid === u.uid ? [e.amount] : [])) };
  };

  it('턴이 끝날 때마다 적힌 몫만큼 한 번 아문다. 가득 차면 넘치지 않는다', () => {
    for (const grade of GRADES) {
      const { u, heals } = night(() => undefined, grade);
      expect(heals, String(grade)).toEqual([Math.round(u.maxHp * strengthOf('mend', grade))]);
    }
    expect(night((u) => void (u.hp = u.maxHp)).heals).toEqual([]);
    const brim = night((u) => void (u.hp = u.maxHp - 3));
    expect([brim.heals, brim.u.hp]).toEqual([[3], brim.u.maxHp]);
  });

  it('쓰러진 사람에게는 듣지 않는다', () => {
    const { u, heals } = night((x) => void (x.hp = 0));
    expect([u.hp, heals]).toEqual([0, []]);
  });

  it('덜 낫게 하는 상태만큼 덜 아물고, 독에 다친 뒤에 아문다', () => {
    const full = strengthOf('mend', 3);
    for (const s of ['mites', 'starved'] as const) {
      const { u, heals } = night((x) => void (x.status[s] = 3));
      // 굶주림은 곁에 굶기는 적이 없으면 턴이 끝나기 전에 풀린다
      const want = [1, 1 - STATUSES[s].by].map((k) => Math.round(u.maxHp * full * k));
      expect(want, s).toContain(heals[0]);
      if (s === 'mites') expect(heals[0]).toBe(want[1]);
    }
    const sick = night((x) => void Object.assign(x, { status: { poison: 3 }, sting: { poison: 10 } }));
    expect(at(sick.ev, { t: 'damage', kind: 'poison' })).toBeLessThan(at(sick.ev, { t: 'heal' }));
    const direct = scene(undefined, ['warrior']);
    const dead = Object.assign(hero(direct, 'warrior'), { hp: 0 });
    mend([], dead, 100);
    expect(dead.hp).toBe(0);
  });
});

describe('껍데기부터 내미는 옷', () => {
  /** 턴마다 시작할 때 두르고 있는지 */
  const shells = (grade: Grade, rounds: number, breaks: boolean): { on: number[]; fresh: number[] } => {
    const b = scene(undefined, ['warrior']);
    const h = makeHero('warrior', 'warrior', 30);
    equip(h, crafted('husk', 'warrior', 1, grade));
    const w = startBattle({ rng: makeRng(3), floor: 'void1', heroes: [h], mobs: ['lostwarrior'], bag: { ...b.bag }, boss: null });
    calm(w);
    hardy(w);
    const u = hero(w, 'warrior');
    const [on, fresh]: [number[], number[]] = [[], []];
    for (let i = 1; i <= rounds; i++) {
      if (u.mem.shell) on.push(w.round);
      if (breaks) delete u.mem.shell;
      if (all(still(w), 'habit').some((e) => e.habit === 'husk')) fresh.push(w.round);
    }
    return { on, fresh };
  };

  it('첫 턴에 두르고, 벗겨졌으면 적힌 턴마다 다시 두른다. 남아 있으면 겹치지 않는다', () => {
    for (const grade of GRADES) {
      const every = strengthOf('husk', grade);
      const want = [1, 2, 3].map((n) => 1 + (n - 1) * every);
      expect(shells(grade, 1 + 2 * every, true), String(grade)).toEqual({ on: want, fresh: want.slice(1) });
      expect(shells(grade, 1 + 2 * every, false).fresh).toEqual([]);
    }
  });

  it('한 대를 막아 주고 벗겨진다. 정해진 만큼 잃는 피해에는 벗겨지지 않는다', () => {
    const b = scene(['lostwarrior'], ['warrior']);
    const u = hero(b, 'warrior');
    hardy(b);
    wear(u, 'husk');
    foe(b).atk = 1000;
    const blows = [1, 0].map((shell) => {
      u.mem.shell = shell;
      const ev: BattleEvent[] = [];
      hurt(b, ev, foe(b), u, 1000, { kind: 'hit', sure: true, crit: false });
      return taken(ev, u)[0]!;
    }) as [number, number];
    expect(near(blows[0] / blows[1], TRAITS.shell.by, 0.16)).toBe(true);
    expect(u.mem.shell).toBe(0);
    u.mem.shell = 1;
    Object.assign(u, { status: { poison: 3 }, sting: { poison: 10 } });
    still(b);
    expect(u.mem.shell).toBe(1);
  });

  it('쓰러진 사람에게는 돋지 않는다', () => {
    const b = scene(undefined, ['warrior', 'mage']);
    const u = hero(b, 'warrior');
    wear(u, 'husk');
    u.hp = 0;
    const ev = Array.from({ length: 7 }, () => still(b)).flat();
    expect(all(ev, 'habit')).toEqual([]);
  });

  it('동료가 그리는 싸움에서도 다음 한 대가 덜 아프다', () => {
    const b = scene(['wasp'], ['warrior']);
    const u = hero(b, 'warrior');
    Object.assign(foe(b), { atk: 50, plan: { kind: 'attack', target: u.uid }, tell: { text: '', tone: 'info', target: u.uid } });
    const blow = (): number => look(b, u, {}).threats.find((t) => t.to === u.uid)!.amount;
    const bare = blow();
    u.mem.shell = 1;
    expect(near(blow() / bare, TRAITS.shell.by, 0.01)).toBe(true);
  });

  it('되무는 적과 덫에 물려 껍데기가 벗겨지는 것까지 동료가 그린다', () => {
    for (const [mob, aim] of [['mousetrap', 1], ['snakehead', 1]] as [MobId, number][]) {
      const b = scene([mob, 'lostwarrior'], ['warrior', 'mage']);
      hardy(b);
      const u = Object.assign(hero(b, 'warrior'), { spd: 9999 });
      wear(u, 'husk');
      u.mem.shell = 1;
      foe(b).atk = 5;
      const o = hit(foe(b, aim));
      const drawn = unitOf(look(b, hero(b, 'mage'), { warrior: o }).b, u.uid).mem.shell;
      freeze(b);
      for (const f of foes(b)) f.tell = { text: '', tone: 'info' };
      // 되무는 것은 사람의 차례가 끝난 자리에서 벌어진다
      const ev = turn(b, { warrior: o });
      expect([taken(ev, u).length, drawn], mob).toEqual([1, unitOf(b, u.uid).mem.shell]);
    }
  });

  it('길동무가 덮어 준 명주가 벗겨진 뒤에 돋은 껍데기는 명주가 아니다', () => {
    const b = scene(undefined, ['warrior']);
    const u = hero(b, 'warrior');
    hardy(b);
    enwrap([], u, 'silk', 1);
    hurt(b, [], foe(b), u, 5, { kind: 'hit', sure: true });
    u.mem.shell = 1;
    const ev: BattleEvent[] = [];
    hurt(b, ev, foe(b), u, 5, { kind: 'hit', sure: true });
    expect(all(ev, 'shell').map((e) => e.wrap)).toEqual([undefined]);
  });
});

describe('버릇이 있는 사람의 한 수를 동료가 그린 것', () => {
  /** 그린 싸움과 치른 싸움에서 저마다 달라진 체력 */
  function both(s: SkillDef | null, cls: ClassId, stance: StanceId, id: HabitId, ready: (b: Battle, u: Unit) => void): { guess: number[]; real: number[]; names: string[] } {
    const b = scene();
    const u = Object.assign(hero(b, cls), { spd: 9999 });
    Object.assign(u, { hp: Math.round(u.maxHp * 0.5), mp: Math.round(u.maxMp * 0.9) });
    for (const x of living(b, 'ally')) if (x !== u) x.hp = Math.round(x.maxHp / 2);
    wear(u, id);
    ready(b, u);
    const o = { ...(s ? cast(u, s.id, s.target === 'ally' ? hero(b, CLASS_IDS.find((c) => c !== cls)!) : foe(b), 2) : hit(foe(b))), stance };
    const was = b.units.map((x) => x.hp);
    const drawn = look(b, hero(b, CLASS_IDS.find((c) => c !== cls)!), { [cls]: o }).b;
    act(b, u, o);
    return { guess: b.units.map((x, i) => unitOf(drawn, x.uid).hp - was[i]!), real: b.units.map((x, i) => x.hp - was[i]!), names: b.units.map((x) => x.name) };
  }
  const agree = (s: SkillDef | null, cls: ClassId, stance: StanceId, id: HabitId, ready: (b: Battle, u: Unit) => void = () => undefined, why = ''): void => {
    const { guess, real, names } = both(s, cls, stance, id, ready);
    guess.forEach((n, i) => expect(Math.abs(n - real[i]!), `${s?.name ?? '기본 공격'} ${stance} ${HABITS[id].desc} ${why} ${names[i]}: 그림 ${Math.round(n)}, 실제 ${real[i]}`).toBeLessThanOrEqual(3 + LUCK * Math.max(Math.abs(n), Math.abs(real[i]!))));
  };

  it('어느 기술을 어느 자세로 쓰든 남는 체력이 같다', () => {
    const hits = [...CLASS_IDS.map((cls) => ({ s: null, cls })), ...LIST.filter((s) => s.target !== 'fallen' && !s.feasts).map((s) => ({ s, cls: s.cls }))];
    for (const { s, cls } of hits) for (const stance of STANCE_IDS.filter((x) => x !== 'counter')) for (const id of ['sting', 'halve', 'husk'] as HabitId[]) {
      agree(s, cls, stance, id, (b, u) => {
        if (id === 'husk') u.mem.shell = 1;
        foe(b, 2).hp = 400_000;
      });
    }
  });

  it('갈래의 재주가 있어도 같다', () => {
    for (const cls of CLASS_IDS) for (const art of CLASSES[cls].ranks.flat().map((w) => w.art) as ArtId[]) for (const s of LIST.filter((x) => x.cls === cls && x.target !== 'fallen' && !x.feasts)) for (const id of ['sting', 'halve'] as HabitId[]) {
      agree(s, cls, 'normal', id, (_, u) => void (u.arts = [art]), ARTS[art].name);
    }
  });

  // 쓰러뜨리면 다음 적으로 옮겨 가는 기술은, 나뉜 몫이 먼저 쓰러뜨린 것을 건너뛴다
  it('옮겨 다니며 치는 기술이 나뉜 몫에 쓰러진 적을 건너뛰는 것까지 같다', () => {
    for (const s of SINGLE.filter((x) => x.chains || x.roams)) {
      agree(s, s.cls, 'normal', 'halve', (b) => void (frail(foe(b)), frail(foe(b, 1))), '둘이 1만 남음');
      const b = scene();
      const u = hero(b, s.cls);
      wear(u, 'halve');
      frail(foe(b));
      frail(foe(b, 1));
      const route = routeOf(b, u, s.id, (cast(u, s.id, foe(b)), foe(b).uid), 'normal').map((x) => x.to.uid);
      const ev = act(b, u, cast(u, s.id, foe(b)));
      expect(route, s.name).toEqual(all(ev, 'skill').flatMap((e) => e.targets));
    }
  });

  it('나뉜 몫에 깨진 토기의 조각은 줍지 않는다. 그린 것도 같다', () => {
    const b = scene(['lostwarrior', 'claypot'], ['warrior', 'mage']);
    const u = Object.assign(hero(b, 'warrior'), { spd: 9999 });
    wear(u, 'halve');
    frail(foe(b, 1));
    const o = hit(foe(b));
    const drawn = look(b, hero(b, 'mage'), { warrior: o }).b;
    const ev = still(b, { warrior: o });
    expect([fell(ev, foe(b, 1)), u.mem.sweeps]).toEqual([true, undefined]);
    expect([unitOf(drawn, foe(b, 1).uid).hp, unitOf(drawn, u.uid).status.stun]).toEqual([0, undefined]);
  });

  it('스스로 고를 때 나뉠 몫까지 친다. 앞뒤로 가르는 기술은 겨눈 적의 몫만 나뉜다', () => {
    const b = scene(['lostwarrior', 'lostmage', 'losttaoist'], ['warrior']);
    const u = hero(b, 'warrior');
    foe(b, 2).hp -= 1000;
    const o = cast(u, 'pierce', foe(b));
    const hits = (kind: string): Map<string, number> => new Map(ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === kind && 'target' in i.cmd && i.cmd.target === foe(b).uid)!.hits.map((h) => [h.to.uid, h.n + (h.split ?? 0)]));
    const [plain, pierced] = [hits('attack'), hits('skill')];
    expect(o.cmd.kind).toBe('skill');
    const by = wear(u, 'halve');
    const swing = hits('attack');
    expect([swing.get(foe(b).uid), swing.get(foe(b, 2).uid)! / plain.get(foe(b).uid)!]).toEqual([plain.get(foe(b).uid), by]);
    const cut = hits('skill');
    expect(cut.get(foe(b, 1).uid)).toBeCloseTo(pierced.get(foe(b, 1).uid)!);
    expect(cut.get(foe(b, 2).uid)).toBeCloseTo(pierced.get(foe(b, 2).uid)! + pierced.get(foe(b).uid)! * by);
  });

  /** 이 성질을 타고난 몹 */
  const born = (id: Trait['id']): MobId => (Object.keys(MOBS) as MobId[]).find((m) => MOBS[m].trait?.id === id)!;
  /** 전사가 첫째 적을 칠 때 셈하는 것 */
  const swinging = (b: Battle): Idea => ideasOf(look(b, hero(b, 'warrior'), {}), false).find((i) => i.cmd.kind === 'attack' && i.cmd.target === foe(b).uid)!;
  /** 버릇이 없을 때와 있을 때의 셈 */
  const weighed = (mobs: MobId[], ready: (b: Battle) => void = () => undefined): [Idea, Idea, Battle] => {
    const [was, now] = [scene(mobs, ['warrior']), scene(mobs, ['warrior'])];
    ready(was);
    ready(now);
    wear(hero(now, 'warrior'), 'halve');
    return [swinging(was), swinging(now), now];
  };

  // 나뉜 몫은 직접 친 것이 아니다. 맞은 적의 버릇은 직접 맞아야 벌어진다
  it('나뉜 몫을 직접 친 것으로 보고 되물리거나, 구멍이 나거나, 조각을 줍거나, 학이 접힌다고 셈하지 않는다', () => {
    const [, bitten, b] = weighed([born('avenge'), 'lostrogue'], (x) => foes(x).forEach((f) => Object.assign(f, { row: 0, hp: 5000, maxHp: 5000 })));
    expect(biters(look(b, hero(b, 'warrior'), {}), bitten)).toEqual([]);
    expect(taken(turn(b, { warrior: hit(foe(b)) }), hero(b, 'warrior'))).toEqual([]);
    const [, holed, pot] = weighed(['lostrogue', born('leaky')], (x) => Object.assign(foe(x, 1), { hp: 9999, maxHp: 20000, mem: { holes: TRAITS.leaky.hits - 1 } }));
    expect(holed.hits.find((h) => h.to.uid === foe(pot, 1).uid)).toMatchObject({ n: 0 });
    expect(holed.hits.some((h) => h.burst)).toBe(false);
    for (const id of ['shards', 'wish'] as const) {
      const [bare, worn] = weighed(['lostrogue', born(id)], (x) => (Object.assign(foe(x), { hp: 5000, maxHp: 5000 }), id === 'shards' && (foe(x, 1).hp = 10)));
      expect(worn.gain, id).toBeCloseTo(bare.gain);
    }
  });

  it('나뉜 몫이 있어도, 쓰러뜨리고 남은 피해가 다음 것에게 넘어간다고 셈한다', () => {
    const [bare, worn, b] = weighed([born('domino'), born('domino'), 'lostrogue'], (x) => {
      hero(x, 'warrior').atk = 500;
      Object.assign(foe(x), { hp: 10 });
      Object.assign(foe(x, 1), { hp: 500, maxHp: 500 });
      Object.assign(foe(x, 2), { hp: 400, maxHp: 1000 });
    });
    const spilled = (i: Idea): number | undefined => i.hits.find((h) => h.to.uid === foe(b, 1).uid)?.n;
    expect(spilled(bare)).toBeGreaterThan(0);
    expect(spilled(worn)).toBeCloseTo(spilled(bare)!);
  });

  it.each(['rise', 'kin'] as const)('옮겨 다니며 칠 때, 나뉜 몫을 맞은 적(%s)이 남는지를 실제와 똑같이 본다', (id) => {
    const mobs: MobId[] = ['lostwarrior', born(id), id === 'kin' ? born(id) : 'lostrogue'];
    const b = scene(mobs, ['rogue']);
    const u = hero(b, 'rogue');
    Object.assign(u, { atk: 300, mp: u.maxMp });
    wear(u, 'halve');
    for (const f of foes(b)) Object.assign(f, { hp: 5000, maxHp: 5000 });
    foe(b, 1).hp = 50;
    const o = cast(u, 'phantom', foe(b));
    const path = routeOf(b, u, 'phantom', foe(b).uid, 'normal').map((r) => r.to.uid);
    const ev = act(b, u, o);
    const [first, ...rest] = all(ev, 'skill').map((e) => e.targets[0]!);
    expect(path).toEqual([first, ...rest]);
    expect([foe(b, 1).hp, (foe(b, 1).status.sprawled ?? 0) > 0]).toEqual(id === 'kin' ? [1, true] : [0, false]);
  });

  it('동료가 그려 보는 싸움에서도, 운이 나쁘면 남을 적은 쓰러진 것으로 보지 않는다', () => {
    const b = scene(['lostwarrior', 'lostrogue'], ['warrior', 'taoist']);
    const [u, me] = [hero(b, 'warrior'), hero(b, 'taoist')];
    [u.spd, me.spd] = [99, 1];
    const by = wear(u, 'halve');
    const half = blowsOf(b, u, { kind: 'attack', target: foe(b).uid }, 'normal')[0]! * by;
    for (const [share, falls] of [[0.97, false], [0.9, true]] as const) {
      foe(b, 1).hp = Math.floor(half * share);
      expect(unitOf(foresee(b, me, { [u.uid]: hit(foe(b)) }, PLAIN).b, foe(b, 1).uid).hp === 0, String(share)).toBe(falls);
    }
  });

  it('둔갑할 문턱에 이르러 더 깎이지 않는 왕에게는 나뉜 몫을 보내지 않는다', () => {
    const b = scene(['lostwarrior', 'lostrogue', 'lostmage'], ['warrior']);
    const u = hero(b, 'warrior');
    wear(u, 'halve');
    Object.assign(foe(b, 1), { hp: 200, maxHp: 1000 });
    foe(b, 1).mem.brink = 200;
    Object.assign(foe(b, 2), { hp: 500, maxHp: 1000 });
    const ev = act(b, u, hit(foe(b)));
    expect([taken(ev, foe(b, 1)).length, taken(ev, foe(b, 2)).length]).toEqual([0, 1]);
  });
});

describe('주인과 왕 앞에서', () => {
  // 고른 명령을 무작위로 낸다. 규칙을 따르지 않는 사람의 손에서도 멈추거나 어긋나지 않아야 한다
  it.each([['sting', 'slick'], ['halve', 'husk'], ['steal', 'mend']] as [HabitId, HabitId][])('%s와 %s를 입고 싸워도 막히는 싸움이 없다', (weapon, armor) => {
    [...BOSS_IDS, ...KING_IDS].forEach((boss: BossId, k) => {
      const cls = CLASS_IDS[k % 4]!;
      const heroes = CLASS_IDS.map((c) => makeHero(c, c, 40));
      const me = heroes.find((h) => h.cls === cls)!;
      for (const id of [weapon, armor]) equip(me, crafted(id, cls, 1, 3));
      const g = makeRng(k + 1);
      const of = <T,>(l: readonly T[]): T => l[Math.floor(next(g) * l.length)]!;
      const b = startBattle({ rng: makeRng(k + 1), floor: 'void1', heroes, mobs: [boss, ...escortOf(boss)], boss, bag: { meat: 2, wine: 2, ginseng: 1, talisman: 1, acorn: 0 } });
      const dead = new Set<string>();
      const why = `${boss} ${cls}`;
      for (let i = 0; i < 40 && !b.over; i++) {
        const order = (u: Unit): Order => {
          const stance = of(STANCE_IDS);
          const mate = living(b, 'ally').find((x) => x !== u && b.momentum >= 100);
          if (mate && next(g) < 0.5) return does({ kind: 'combo', combo: comboOf(u.cls!, mate.cls!).id, mate: mate.uid, target: of(living(b, 'enemy')).uid }, stance);
          const able = u.slots.filter((id) => blockedBy(b, u, id) === null);
          if (able.length > 0 && next(g) < 0.7) {
            const skill = of(able);
            return does({ kind: 'skill', skill, target: of(skillTargets(b, u, skill)).uid }, stance);
          }
          const to = aimable(b, u, 'near');
          return to.length > 0 ? hit(of(to), stance) : REST;
        };
        const ev = resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, order(u)])));
        for (const e of ev) {
          if (e.t === 'down') {
            expect(dead.has(e.uid), `${why} ${b.round}턴에 두 번 쓰러짐`).toBe(false);
            dead.add(e.uid);
          }
          if (e.t === 'revive') dead.delete(e.uid);
          if (e.t === 'heal' || e.t === 'shell') expect(dead.has(e.uid), `${why} ${b.round}턴에 쓰러진 것에 ${e.t}`).toBe(false);
        }
        for (const u of b.units) expect(Number.isInteger(u.hp) && u.hp >= 0, `${why} ${u.name} ${u.hp}`).toBe(true);
      }
    });
  });
});
