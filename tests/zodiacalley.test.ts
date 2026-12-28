import { describe, expect, it } from 'vitest';
import { BUDDY, blockedBy, canAct, has, living } from '../src/core/battle';
import type { Battle, BattleEvent, CharmId, ClassId, Command, DenMob, ItemId, MobId, Order, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { helpsOf } from '../src/data/buddies';
import { ZODIAC2 } from '../src/data/dens/zodiac2';
import { CHARMS, charmOf } from '../src/data/gear';
import { ITEM_IDS, ITEMS } from '../src/data/items';
import { MOBS } from '../src/data/mobs';
import { MOB_SKILLS, SKILL_IDS, SKILLS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { closeBattle, openBattle } from '../src/core/run';
import { PARTY, all, at, calm, cast, damage, does, fell, foe, foes, frail, freeze, hardy, hero, hit, marks, plan, prey, quick, said, stage, still, sum, tough, traitIn, turn, used, will } from './kit';
import { place, squad } from './play';

// 짚공 골목과 복점 마당의 몹의 성질, 그리고 새 몹 열여섯이 길동무로 거드는 일

type More = Parameters<typeof stage>[0]['more'];
const den = (mobs: DenMob[], heroes: ClassId[] = ['warrior', 'mage'], seed = 7, more: More = {}): Battle => {
  const b = hardy(tough(stage({ heroes, mobs, seed, more })));
  for (const u of living(b, 'ally')) Object.assign(u, { mp: 9_999, maxMp: 9_999 });
  return b;
};
/** 이 적이 이 사람을 기본 공격으로 때리려 한다 */
const eager = (u: Unit, target: ClassId = 'warrior', stance: StanceId = 'normal'): Unit => Object.assign(u, { stance, plan: { kind: 'attack', target } });
/** 이 적이 이번 턴에 누구에게든 덤볐는지 */
const lunged = (ev: BattleEvent[], u: Unit): boolean => prey(ev, u).length > 0;
const eat = (item: ItemId, target: ClassId, stance: StanceId = 'normal'): Order => does({ kind: 'item', item, target }, stance);
const joint = (cmd: Omit<Extract<Command, { kind: 'combo' }>, 'kind'>): Order => does({ kind: 'combo', ...cmd });
/** 저절로 풀리지 않게 오래 굳힌다 */
const jam = (u: Unit): Unit => {
  u.status.stun = 99;
  return u;
};
const each = (list: string[]): string[] => [...new Set(list)];
const healed = (ev: BattleEvent[], side: Unit[]): number => sum(all(ev, 'heal').filter((e) => side.some((u) => u.uid === e.uid)).map((e) => e.amount));

describe('먹을 것 앞에서', () => {
  const yard = (mobs: DenMob[] = ['yellowdog'], heroes: ClassId[] = ['warrior', 'mage', 'taoist'], more: More = {}): Battle => {
    const b = den(mobs, heroes, 7, more);
    for (const u of living(b, 'ally')) u.hp = u.maxHp / 2;
    return b;
  };

  it('저보다 먼저 누가 물건을 쓰면 덤비지 않고, 아무도 쓰지 않으면 덤빈다', () => {
    for (const item of ITEM_IDS) {
      const b = yard();
      const [dog, by] = [eager(foe(b)), quick(hero(b, 'taoist'))];
      if (ITEMS[item].raise) hero(b, 'mage').hp = 0;
      by.mp = 0;
      const ev = turn(b, { taoist: eat(item, item === 'wine' ? 'taoist' : 'mage') });
      expect([all(ev, 'item').length, lunged(ev, dog), damage(ev, hero(b, 'warrior'))], item).toEqual([1, false, []]);
    }
    const b = yard();
    const dog = eager(foe(b));
    expect(lunged(turn(b), dog)).toBe(true);
  });

  it('기술로 물려던 턴에도 쳐다보기만 한다', () => {
    for (const fed of [true, false]) {
      const b = yard();
      const dog = will(foe(b), 'gatebite', 'warrior');
      quick(hero(b, 'taoist'));
      expect(used(turn(b, fed ? { taoist: eat('meat', 'mage') } : {}), dog)).toEqual(fed ? [] : ['gatebite']);
    }
  });

  it('누렁이가 먼저 움직였으면 이미 물었고, 다음 턴까지 이어지지 않는다', () => {
    const b = yard();
    const dog = quick(eager(foe(b)));
    expect(lunged(turn(b, { taoist: eat('meat', 'mage') }), dog)).toBe(true);
    eager(dog);
    expect(lunged(turn(b), dog)).toBe(true);
  });

  it('쳐다본 다음 턴에는 다시 덤빈다', () => {
    const b = yard();
    const dog = eager(foe(b));
    quick(hero(b, 'taoist'));
    expect(lunged(turn(b, { taoist: eat('meat', 'mage') }), dog)).toBe(false);
    eager(dog);
    expect(lunged(turn(b), dog)).toBe(true);
  });

  it('느린 사람도 선공 자세로 먹으면 앞선다', () => {
    for (const [pose, quiet] of [['first', true], ['normal', false], ['guard', false]] as const) {
      const b = yard();
      const dog = Object.assign(eager(foe(b)), { spd: 50 });
      for (const u of living(b, 'ally')) u.spd = 1;
      expect(lunged(turn(b, { taoist: eat('meat', 'mage', pose) }), dog), pose).toBe(!quiet);
    }
  });

  it('가방이 비어 쓰지 못한 물건은 세지 않는다', () => {
    const b = yard();
    b.bag.meat = 0;
    const dog = eager(foe(b));
    quick(hero(b, 'taoist'));
    const ev = turn(b, { taoist: eat('meat', 'mage') });
    expect([all(ev, 'item'), lunged(ev, dog)]).toEqual([[], true]);
  });

  it('여럿이면 물건을 쓰기 전에 움직인 것만 문다. 다른 적은 물건에 끌리지 않는다', () => {
    const b = yard(['yellowdog', 'yellowdog', 'pancake']);
    const [early, late, other] = foes(b).map((u) => eager(u)) as [Unit, Unit, Unit];
    Object.assign(early, { spd: 9_999 });
    Object.assign(hero(b, 'taoist'), { spd: 5_000 });
    late.spd = 10;
    const ev = turn(b, { taoist: eat('meat', 'mage') });
    expect([early, late, other].map((u) => lunged(ev, u))).toEqual([true, false, true]);
  });

  it('곁의 적에게 떡을 건네는 것은 먹는 것이 아니다', () => {
    const b = yard(['yellowdog', 'pancake'], undefined, { feeds: true });
    const dog = eager(foe(b));
    const ev = turn(b, { taoist: does({ kind: 'feed', target: foe(b, 1).uid }) });
    expect([all(ev, 'feed').length, at(ev, { t: 'feed' }) < at(ev, { t: 'melee', uid: dog.uid }), lunged(ev, dog)]).toEqual([1, true, true]);
  });
});

describe('포근함', () => {
  const nest = (heroes: ClassId[], mobs: DenMob[] = ['pillowling', 'pancake']): Battle => den(mobs, heroes);
  const BLOWS = SKILL_IDS.filter((id) => (SKILLS[id].blow || SKILLS[id].follows) && !SKILLS[id].later);

  it('기본 공격과 가까이서 치는 기술은 모두 졸리게 한다', () => {
    const list = BLOWS.filter((id) => SKILLS[id].reach === 'near');
    expect(list.length).toBeGreaterThan(5);
    for (const cls of PARTY) {
      const b = nest([cls]);
      expect(marks(still(b, { [cls]: hit(foe(b)) }), 'drowsy'), cls).toEqual([cls]);
    }
    for (const id of list) {
      const { cls } = SKILLS[id];
      const b = nest([cls]);
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b)) });
      expect([damage(ev, foe(b)).length > 0, each(marks(ev, 'drowsy'))], id).toEqual([true, [cls]]);
    }
  });

  it('멀리서 치는 기술은 졸리게 하지 않는다', () => {
    const list = BLOWS.filter((id) => SKILLS[id].reach === 'any');
    expect(list).toEqual(expect.arrayContaining(['backstab', 'quake', 'fire', 'judge']));
    for (const id of list) {
      const { cls } = SKILLS[id];
      const b = nest([cls]);
      // 마력이 가득하면 운기를 쓰지 못한다
      hero(b, cls).mp = 1_000;
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b)) });
      expect([all(ev, 'skill')[0]?.skill, damage(ev, foe(b)).length > 0, marks(ev, 'drowsy')], id).toEqual([id, true, []]);
    }
  });

  it('곁의 다른 적을 가까이서 치면 졸리지 않고, 치지 않은 사람도 그대로다', () => {
    const b = nest(['warrior', 'rogue']);
    expect(marks(still(b, { warrior: hit(foe(b, 1)) }), 'drowsy')).toEqual([]);
    expect(marks(still(b, { warrior: hit(foe(b)) }), 'drowsy')).toEqual(['warrior']);
  });

  it('빗나가면 졸리지 않는다', () => {
    let missed = 0;
    for (let seed = 1; seed <= 20; seed++) {
      const b = den(['pillowling'], ['warrior'], seed);
      foe(b).evade = 0.6;
      const ev = still(b, { warrior: hit(foe(b)) });
      const off = all(ev, 'miss').some((e) => e.uid === foe(b).uid);
      missed += Number(off);
      expect(marks(ev, 'drowsy'), `${seed}`).toEqual(off ? [] : ['warrior']);
    }
    expect(missed).toBeGreaterThan(3);
    expect(missed).toBeLessThan(20);
  });

  it('되받아쳐도 가까이서 친 것이라 졸리고, 바로 다음 턴에는 움직일 수 있다', () => {
    const b = nest(['warrior', 'mage']);
    const w = hero(b, 'warrior');
    freeze(b);
    eager(foe(b));
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect(all(ev, 'melee').some((e) => e.uid === w.uid && e.counter)).toBe(true);
    expect([has(w, 'drowsy'), canAct(w)]).toEqual([true, true]);
  });

  it('졸린 다음 턴에 쉬거나 막으면 잠들고, 다른 자세로 움직이면 깬다', () => {
    const ways: [string, (b: Battle) => Order, boolean][] = [
      ['쉬기', () => does({ kind: 'rest' }), true],
      ['수비로 치기', (b) => hit(foe(b, 1), 'guard'), true],
      ['보통으로 치기', (b) => hit(foe(b, 1)), false],
      ['맹공으로 치기', (b) => hit(foe(b, 1), 'assault'), false],
      ['선공으로 치기', (b) => hit(foe(b, 1), 'first'), false],
    ];
    for (const [name, order, sleeps] of ways) {
      const b = nest(['warrior', 'mage']);
      const w = hero(b, 'warrior');
      still(b, { warrior: hit(foe(b)) });
      expect([has(w, 'drowsy'), canAct(w)], name).toEqual([true, true]);
      still(b, { warrior: order(b) });
      expect([has(w, 'drowsy'), canAct(w)], name).toEqual([false, !sleeps]);
    }
  });

  it('수비 자세로 친 바로 그 턴에는 잠들지 않는다', () => {
    const b = nest(['warrior', 'mage']);
    const w = hero(b, 'warrior');
    still(b, { warrior: hit(foe(b), 'guard') });
    expect([has(w, 'drowsy'), canAct(w)]).toEqual([true, true]);
  });

  it('졸린 채로 또 가까이서 치면, 깼다가 다시 졸린다', () => {
    const b = nest(['warrior', 'mage']);
    const w = hero(b, 'warrior');
    for (let i = 0; i < 3; i++) {
      still(b, { warrior: hit(foe(b)) });
      expect([has(w, 'drowsy'), canAct(w)], `${i}`).toEqual([true, true]);
    }
    still(b);
    expect(canAct(w)).toBe(false);
  });
});

describe('지우기', () => {
  const { trait } = MOBS.rubber;
  const RUB = trait?.id === 'rub' ? trait.skill : undefined;
  /** 도사가 이 기술들을 차례로 쓴 뒤, 지우개가 다음 턴을 정한 자리 */
  const board = (ids: SkillId[], seed = 7): Battle => {
    const b = den(['rubber'], ['taoist'], seed);
    const tao = hero(b, 'taoist');
    tao.slots = ['heal', 'curse', 'healall', 'purify'];
    jam(foe(b));
    ids.forEach((id, i) => {
      if (i === ids.length - 1) delete foe(b).status.stun;
      freeze(b);
      tao.hp = tao.maxHp / 2;
      turn(b, { taoist: cast(tao, id, SKILLS[id].target === 'enemy' ? foe(b) : tao) });
    });
    return b;
  };
  const shut = (b: Battle, id: SkillId): boolean => blockedBy(b, hero(b, 'taoist'), id) !== null;
  /** 지우개가 지우려 드는 자리 */
  const rubbing = (ids: SkillId[]): Battle => {
    for (let seed = 1; seed <= 30; seed++) {
      const b = board(ids, seed);
      if (plan(foe(b)) === RUB) return b;
    }
    throw new Error('지우개가 지우려 들지 않는다');
  };

  it('무엇을 지울지 미리 알린다', () => {
    for (const [ids, last] of [[['heal', 'curse'], 'curse'], [['curse', 'heal'], 'heal']] as [SkillId[], SkillId][]) {
      const { tell } = foe(rubbing(ids));
      expect([tell?.target, tell?.text?.includes(SKILLS[last].name)], last).toEqual(['taoist', true]);
    }
  });

  it('물린 다음 턴에 마지막에 쓴 기술만 쓰지 못하고, 그다음 턴에는 풀린다', () => {
    const b = rubbing(['heal', 'curse']);
    expect([shut(b, 'heal'), shut(b, 'curse')]).toEqual([false, false]);
    expect(used(turn(b), foe(b))).toEqual([RUB]);
    expect([shut(b, 'heal'), shut(b, 'curse')]).toEqual([false, true]);
    jam(foe(b));
    expect(all(turn(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) }), 'skill')).toEqual([]);
    expect([shut(b, 'heal'), shut(b, 'curse')]).toEqual([false, false]);
  });

  it('지우개가 먼저 움직여도 그 턴에는 쓸 수 있다', () => {
    const b = rubbing(['heal', 'curse']);
    const tao = hero(b, 'taoist');
    quick(foe(b));
    const ev = turn(b, { taoist: cast(tao, 'curse', foe(b)) });
    expect(at(ev, { t: 'act', uid: foe(b).uid })).toBeLessThan(at(ev, { t: 'act', uid: 'taoist' }));
    expect([used(ev, foe(b)), all(ev, 'skill').map((e) => e.skill), shut(b, 'curse')]).toEqual([[RUB], ['curse'], true]);
  });

  it('반격 자세로 늦게 나서도, 물린 그 턴에 고른 기술은 나간다', () => {
    const b = rubbing(['heal', 'curse']);
    const ev = turn(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b), 1, 'counter') });
    expect([used(ev, foe(b)), all(ev, 'skill').map((e) => e.skill)]).toEqual([[RUB], ['curse']]);
  });

  it('호령한 사람을 물었는데 그 기술이 이미 기다리는 중이면 허탕이다', () => {
    let seen = 0;
    for (let seed = 1; seed <= 10; seed++) {
      const b = den(['rubber'], ['warrior', 'taoist'], seed);
      freeze(b);
      turn(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) });
      if (plan(foe(b)) !== RUB) continue;
      const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'roar') });
      if (!all(ev, 'mobskill').some((e) => e.targets.includes('warrior'))) continue;
      seen++;
      expect(all(ev, 'quirk').filter((e) => e.trait === 'rub'), `${seed}`).toEqual([]);
    }
    expect(seen).toBeGreaterThan(3);
  });

  it('사람이 먼저 같은 기술을 또 써도 지워진다', () => {
    const b = rubbing(['heal', 'curse']);
    quick(hero(b, 'taoist'));
    turn(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) });
    expect(shut(b, 'curse')).toBe(true);
  });

  it('수비로 받으면 지워지지 않는다', () => {
    const b = rubbing(['heal', 'curse']);
    expect(used(turn(b, { taoist: does({ kind: 'rest' }, 'guard') }), foe(b))).toEqual([RUB]);
    expect(shut(b, 'curse')).toBe(false);
  });

  it('쓴 기술이 없으면 아무것도 지우지 못한다', () => {
    for (let seed = 1; seed <= 8; seed++) {
      const b = den(['rubber'], ['taoist'], seed);
      const tao = hero(b, 'taoist');
      for (let i = 0; i < 4; i++) {
        turn(b);
        expect(Object.values(tao.cooldown).filter((n) => n! > 0), `${seed} ${i}`).toEqual([]);
      }
    }
  });

  it('이미 기다리는 기술은 더 늦어지지 않는다', () => {
    const waits = (held: boolean): number[] => {
      const b = board(['healall']);
      if (held) jam(foe(b));
      const list = [hero(b, 'taoist').cooldown.healall ?? 0];
      for (let i = 0; i < 3; i++) {
        turn(b);
        list.push(hero(b, 'taoist').cooldown.healall ?? 0);
        // 다 기다린 뒤에는 다시 지울 수 있다
        if (list.at(-1) === 0) break;
      }
      return list;
    };
    expect(waits(true)[0]).toBeGreaterThan(0);
    expect(waits(false)).toEqual(waits(true));
  });

  it('물기 전에 굳으면 지우지 못한다', () => {
    const b = rubbing(['heal', 'curse']);
    jam(foe(b));
    turn(b);
    expect(shut(b, 'curse')).toBe(false);
  });
});

describe('앞뒤로 익기', () => {
  const { by, hits } = TRAITS.fry;
  const pan = (mobs: DenMob[] = ['pancake', 'yellowdog'], heroes: ClassId[] = PARTY): Battle => {
    const b = den(mobs, heroes);
    b.momentum = 100;
    for (const u of living(b, 'ally')) u.hp = u.maxHp / 2;
    return b;
  };
  /** 익은 쪽의 수. 화염부로 마저 익혀 보아 센다 */
  const sides = (b: Battle): number => {
    for (let n = 0; n <= hits; n++) {
      if (foe(b).hp <= 0) return hits - n;
      still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    }
    throw new Error('아무리 지져도 익지 않는다');
  };
  const cook = (order: (b: Battle) => Partial<Record<ClassId, Order>>): number => {
    const b = pan();
    still(b, order(b));
    return sides(b);
  };

  it(`불을 쓴 명령 ${hits}번이면 쓰러지고 모두 체력을 되찾는다`, () => {
    const b = pan();
    const m = (): Order => cast(hero(b, 'mage'), 'fire', foe(b));
    const back = (ev: BattleEvent[]): number[] => PARTY.map((c) => sum(all(ev, 'heal').filter((e) => e.uid === c && e.amount === Math.round(hero(b, c).maxHp * by)).map((e) => e.amount)));
    for (let i = 1; i < hits; i++) {
      const ev = still(b, { mage: m() });
      expect([fell(ev, foe(b)), back(ev)]).toEqual([false, [0, 0, 0, 0]]);
    }
    const ev = still(b, { mage: m() });
    expect(fell(ev, foe(b))).toBe(true);
    expect(back(ev)).toEqual(PARTY.map((c) => Math.round(hero(b, c).maxHp * by)));
    expect(b.slain).toEqual(['pancake']);
  });

  it('불 기술은 저마다 한쪽씩, 불이 아닌 것은 익히지 않는다', () => {
    const blows = SKILL_IDS.filter((id) => SKILLS[id].blow && !SKILLS[id].later);
    const hot = blows.filter((id) => SKILLS[id].blow!.elem === 'fire');
    expect(hot).toEqual(expect.arrayContaining(['fire', 'hell', 'ember']));
    for (const id of blows) {
      const { cls } = SKILLS[id];
      expect(cook((b) => ({ [cls]: cast(hero(b, cls), id, foe(b)) })), id).toBe(hot.includes(id) ? 1 : 0);
    }
    expect(cook((b) => ({ warrior: hit(foe(b)) }))).toBe(0);
  });

  it('여러 번 터지는 합격기도 한 명령이다', () => {
    expect(cook((b) => ({ rogue: joint({ combo: 'firedance', mate: 'mage', target: foe(b).uid }) }))).toBe(1);
    expect(cook((b) => ({ warrior: joint({ combo: 'flamesword', mate: 'mage', target: foe(b).uid }) }))).toBe(1);
    expect(cook((b) => ({ mage: joint({ combo: 'stormcall', mate: 'taoist', target: foe(b).uid }) }))).toBe(0);
  });

  it('분신으로 한 번 더 나간 불도 한 명령이다', () => {
    const b = pan();
    hero(b, 'mage').status.echo = 1;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect([damage(ev, foe(b), 'skill').length, fell(ev, foe(b))]).toEqual([2, false]);
    delete hero(b, 'mage').status.echo;
    expect(sides(b)).toBe(1);
  });

  it('화상은 아무리 타도 익히지 않는다', () => {
    const b = pan();
    still(b, { mage: cast(hero(b, 'mage'), 'ember', foe(b)) });
    let burned = 0;
    for (let i = 0; i < 4; i++) burned += damage(still(b), foe(b), 'burn').length;
    expect(burned).toBeGreaterThan(1);
    expect(sides(b)).toBe(1);
  });

  it('별똥별은 부를 때가 아니라 떨어질 때 한쪽을 익힌다', () => {
    const b = pan();
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect(fell(still(b, { mage: cast(hero(b, 'mage'), 'meteor') }), foe(b))).toBe(false);
    expect(fell(still(b), foe(b))).toBe(true);
  });

  it('떨어지는 별과 같은 턴에 쓴 불은 다른 명령이라 저마다 한쪽씩 익힌다', () => {
    const b = pan();
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect(all(ev, 'skill').map((e) => e.skill)).toEqual(['fire', 'meteor']);
    expect(fell(ev, foe(b))).toBe(true);
  });

  it('곁의 적을 태운 불은 익히지 않고, 둘을 함께 태우면 저마다 익는다', () => {
    const c = pan(['pancake', 'pancake']);
    still(c, { mage: cast(hero(c, 'mage'), 'fire', foe(c, 1)) });
    const ev = still(c, { warrior: joint({ combo: 'flamesword', mate: 'mage', target: foe(c).uid }) });
    expect(foes(c).map((u) => fell(ev, u))).toEqual([false, true]);
    expect(sides(c)).toBe(1);
  });

  it('덜 익은 채 쓰러지면 아무도 되찾지 못한다', () => {
    const b = pan();
    frail(foe(b));
    const guard = (): Order => hit(foe(b, 1), 'guard');
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)), warrior: guard(), rogue: guard(), taoist: guard() });
    expect([fell(ev, foe(b)), all(ev, 'heal')]).toEqual([true, []]);
  });

  it('마지막 불에 체력이 다해 쓰러져도 다 익은 것이라 되찾는다', () => {
    const b = pan();
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    frail(foe(b));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    const w = hero(b, 'warrior');
    expect([foe(b).hp, healed(ev, [w])]).toEqual([0, Math.round(w.maxHp * by)]);
    expect(all(ev, 'down').filter((e) => e.uid === foe(b).uid).length).toBe(1);
  });

  it('쓰러져 있는 사람은 되찾지 못한다', () => {
    const b = pan();
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    hero(b, 'rogue').hp = 0;
    still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect([foe(b).hp, hero(b, 'rogue').hp]).toEqual([0, 0]);
  });
});

describe('저금통', () => {
  const { by, hits } = TRAITS.piggy;
  const [low, high] = MOBS.piggybank.coins;
  const RICH = 1_000_000;
  const vault = (purse: number, seed = 7, more: More = {}): Battle => den(['piggybank', 'ricesieve'], ['warrior'], seed, { purse, ...more });
  /** 저금통이 전사를 때리게 하며 이만큼의 턴을 보낸다 */
  const feedPig = (b: Battle, turns: number): number[] => Array.from({ length: turns }, () => {
    freeze(b);
    eager(foe(b));
    turn(b);
    return b.coins;
  });
  /** 실컷 삼킨 뒤의 몫 */
  const FULL = -feedPig(vault(RICH), hits + 3).at(-1)!;

  it(`때릴 때마다 삼키다가 ${hits}번이면 배가 부르고, 한 마리 벌이의 절반을 넘지 않는다`, () => {
    for (const seed of [7, 8, 9]) {
      const seen = [0, ...feedPig(vault(RICH, seed), hits + 4)];
      for (let i = 1; i <= hits; i++) expect(seen[i], `${seed} ${i}`).toBeLessThan(seen[i - 1]!);
      expect(new Set(seen.slice(hits)).size, `${seed}`).toBe(1);
      expect(-seen.at(-1)!).toBe(FULL);
    }
    expect(FULL).toBeGreaterThanOrEqual(Math.floor(low / 2));
    expect(FULL).toBeLessThanOrEqual(Math.floor(high / 2));
    expect(FULL).toBe(Math.floor((low + high) / 2 / 2));
  });

  it('다음 바퀴에는 벌이가 느는 만큼 더 삼킨다', () => {
    expect(-feedPig(vault(RICH, 7, { loop: 1 }), hits + 3).at(-1)!).toBe(Math.floor(((low + high) / 2) * 2 * 0.5));
  });

  it('기술로 때려도 삼키고, 때리지 않은 턴에는 삼키지 않는다', () => {
    const b = vault(RICH);
    freeze(b);
    will(foe(b), 'coingulp', 'warrior');
    turn(b);
    const { coins } = b;
    expect(coins).toBeLessThan(0);
    still(b);
    expect(b.coins).toBe(coins);
  });

  it('가진 돈보다 많이 삼키지 않는다', () => {
    for (const purse of [0, 1, FULL - 1, FULL, FULL + 1]) expect(feedPig(vault(purse), hits + 3).at(-1), `${purse}냥`).toBe(0 - Math.min(purse, FULL));
  });

  it('배가 부르면 부르다고 보인다. 아직 덜 찼을 때는 보이지 않는다', () => {
    const b = vault(RICH);
    const told: boolean[] = [];
    for (let i = 0; i < hits; i++) {
      freeze(b);
      eager(foe(b));
      told.push(/배가 부르|배가 불/.test(said(turn(b))));
    }
    expect(told).toEqual(Array.from({ length: hits }, (_, i) => i === hits - 1));
  });

  it('깨뜨리면 삼킨 것에 절반(내림)을 더해 준다', () => {
    for (const purse of [1, 2, 5, 8, FULL, RICH]) for (const turns of [1, hits]) {
      const gain = (held: number): [number, number] => {
        const b = vault(held);
        const swallowed = -feedPig(b, turns).at(-1)!;
        frail(foe(b));
        still(b, { warrior: hit(foe(b)) });
        expect(foe(b).hp).toBe(0);
        return [swallowed, b.coins];
      };
      const [[loot, rich], [, poor]] = [gain(purse), gain(0)];
      expect(poor).toBeGreaterThanOrEqual(low);
      // 삼킨 것이 그대로 돌아오고 덤만 남는다
      expect(rich - poor, `${purse}냥 ${turns}턴 ${loot}`).toBe(Math.floor(loot * by));
    }
  });

  it('독으로 쓰러져도 돌려준다', () => {
    const b = vault(RICH);
    feedPig(b, hits);
    const u = frail(foe(b));
    Object.assign(u, { status: { poison: 3 }, sting: { poison: 50 } });
    still(b);
    expect(u.hp).toBe(0);
    expect(b.coins).toBeGreaterThanOrEqual(Math.floor(FULL * by) + low);
  });

  it('떡으로 사귀면 덤 없이 삼킨 것만 돌아온다', () => {
    const tamed = (purse: number, seed: number): number | null => {
      const b = vault(purse, seed, { feeds: true });
      feedPig(b, hits);
      foe(b).hp = 1;
      still(b, { warrior: does({ kind: 'feed', target: foe(b).uid }) });
      return b.tamed.includes('piggybank') ? b.coins : null;
    };
    let seen = 0;
    for (let seed = 1; seed <= 30; seed++) {
      const [rich, poor] = [tamed(RICH, seed), tamed(0, seed)];
      expect(rich, `${seed}`).toBe(poor);
      if (rich !== null) seen++;
    }
    expect(seen).toBeGreaterThan(5);
  });

  it('연습장에서는 삼키지 않는다', () => {
    const b = vault(RICH, 7, { yard: { level: MOBS.piggybank.level, tough: 1 } });
    expect(new Set(feedPig(b, hits + 2))).toEqual(new Set([0]));
  });

  it('깨지 못하고 달아나면 삼킨 만큼 줄고, 이기면 덤까지 들어온다', () => {
    for (const over of ['flee', 'win'] as const) {
      const run = squad('warrior', 40);
      run.coins = 1_000;
      const g = place(run, ['piggybank']);
      const b = hardy(tough(openBattle(run, g, false)));
      feedPig(b, hits);
      expect(b.coins).toBe(-FULL);
      if (over === 'win') still(b, { warrior: hit(frail(foe(b))) });
      b.over ??= over;
      expect(b.over).toBe(over);
      const { coins } = b;
      closeBattle(run, b, g);
      expect(run.coins, over).toBeGreaterThanOrEqual(1_000 + coins);
      if (over === 'flee') expect(run.coins).toBe(1_000 - FULL);
      else expect(coins).toBeGreaterThanOrEqual(low + Math.floor(FULL * by));
    }
  });
});

describe('무엇이 나올까', () => {
  const { item } = traitIn('luckybag', 'lucky');
  const [low, high] = MOBS.luckybag.coins;
  const [COIN, CAKE, BLANK] = [0, 1, 2];
  const stall = (seed = 7, more: More = {}): Battle => den(['luckybag', 'ricesieve'], ['warrior', 'mage'], seed, more);
  /** 이 그림이 뜬 턴까지 기다린다 */
  const showing = (form: number, seed = 7, more: More = {}): Battle => {
    const b = stall(seed, more);
    for (let i = 0; foe(b).form !== form; i++) {
      if (i > 5) throw new Error('그 그림이 뜨지 않는다');
      still(b);
    }
    return b;
  };
  /** 나온 돈과 떡 */
  const spoils = (b: Battle, end: (b: Battle, u: Unit) => void): [number, number] => {
    const was = b.bag[item];
    end(b, frail(foe(b)));
    expect(foe(b).hp).toBe(0);
    return [b.coins, b.bag[item] - was];
  };
  const slay = (b: Battle, u: Unit): void => void still(b, { warrior: hit(u) });

  it('그림이 턴마다 돈, 떡, 꽝의 차례로 바뀐다', () => {
    for (const seed of [7, 8, 9]) {
      const b = stall(seed);
      const first = foe(b).form;
      for (let i = 1; i <= 7; i++) {
        turn(b);
        expect(foe(b).form, `${seed} ${i}`).toBe((first + i) % 3);
      }
    }
  });

  it('쓰러뜨린 턴의 그림대로 나온다', () => {
    for (const seed of [7, 8, 9]) {
      const [coin, cake, blank] = [COIN, CAKE, BLANK].map((f) => spoils(showing(f, seed), slay)) as [[number, number], [number, number], [number, number]];
      expect([coin[1], cake[1], blank[1]], `${seed}`).toEqual([0, 1, 0]);
      for (const [c] of [cake, blank]) expect(c >= low && c <= high, `${seed} ${c}`).toBe(true);
      expect(coin[0], `${seed}`).toBeGreaterThan(low * (1 + TRAITS.lucky.by) - 1);
      expect(coin[0], `${seed}`).toBeLessThanOrEqual(high * (1 + TRAITS.lucky.by));
    }
  });

  it('턴 끝에 독이나 별똥별로 쓰러져도 그 턴의 그림대로다', () => {
    const poisoned = (b: Battle, u: Unit): void => {
      Object.assign(u, { status: { poison: 3 }, sting: { poison: 50 } });
      still(b);
    };
    for (const [form, cakes] of [[COIN, 0], [CAKE, 1], [BLANK, 0]] as const) {
      const [coins, got] = spoils(showing(form), poisoned);
      expect([got, coins > high], `독 ${form}`).toEqual([cakes, form === COIN]);
      // 별은 부른 다음 턴 끝에 떨어진다
      const b = showing((form + 2) % 3);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      expect(foe(b).form).toBe(form);
      const [money, cake] = spoils(b, (x) => void still(x));
      expect([cake, money > high], `별똥별 ${form}`).toEqual([cakes, form === COIN]);
    }
  });

  it('쓰러뜨리지 않으면 아무것도 나오지 않는다', () => {
    const b = stall();
    const was = b.bag[item];
    for (let i = 0; i < 6; i++) still(b, { warrior: hit(foe(b)) });
    expect([b.coins, b.bag[item]]).toEqual([0, was]);
  });

  it('연습장에서는 떡 그림이어도 떡이 늘지 않는다', () => {
    expect(spoils(showing(CAKE, 7, { yard: { level: MOBS.luckybag.level, tough: 1 } }), slay)[1]).toBe(0);
  });
});

describe('도로 꽂기', () => {
  const table = (heroes: ClassId[] = PARTY, more: More = {}): Battle => {
    const b = den(['lotjar', 'yellowdog'], heroes, 7, more);
    b.momentum = 100;
    return b;
  };
  /** 이 상태가 걸린 이들 */
  const bearing = (b: Battle, s: StatusId): string[] => b.units.filter((u) => has(u, s)).map((u) => u.uid);

  it('나쁜 상태를 거는 기술은 모두 건 사람에게 돌아가고, 저에게는 남지 않는다', () => {
    const cases: [SkillId, StatusId][] = [['curse', 'curse'], ['shock', 'stun'], ['frost', 'frost'], ['ember', 'burn'], ['venom', 'poison'], ['judge', 'broken']];
    for (const [id, s] of cases) {
      const { cls } = SKILLS[id];
      // 뒷줄에 서므로, 가까이서 치는 독칼이 닿게 혼자 세운다
      const b = den(['lotjar'], PARTY);
      const ev = still(b, { [cls]: cast(hero(b, cls), id, foe(b)) });
      expect([marks(ev, s).includes(cls), has(foe(b), s)], id).toEqual([true, false]);
    }
  });

  it('마비를 걸면 통은 움직이고, 건 사람이 다음 턴에 굳는다', () => {
    const b = table();
    freeze(b);
    quick(hero(b, 'mage'));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', eager(foe(b))) });
    expect([lunged(ev, foe(b)), canAct(hero(b, 'mage')), canAct(foe(b))]).toEqual([true, false, true]);
    still(b);
    expect(canAct(hero(b, 'mage'))).toBe(true);
  });

  it('곁의 다른 적에게 건 상태는 그대로 걸린다', () => {
    const b = table();
    still(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b, 1)) });
    expect(bearing(b, 'curse')).toEqual([foe(b, 1).uid]);
  });

  it('피해는 돌려주지 않고, 상태를 걸지 않은 공격에는 아무 일도 없다', () => {
    const b = table();
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'frost', foe(b)), warrior: cast(hero(b, 'warrior'), 'quake') });
    expect([damage(ev, foe(b)).length, damage(ev, hero(b, 'mage')), damage(ev, hero(b, 'warrior'))]).toEqual([2, [], []]);
    expect(b.units.filter((u) => u.cls !== 'mage' && Object.values(u.status).some((n) => n! > 0)).map((u) => u.uid)).toEqual([]);
  });

  it('돌아온 쇠약은 저에게 건 만큼 이어진다', () => {
    const b = table();
    still(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) });
    const c = table();
    still(c, { taoist: cast(hero(c, 'taoist'), 'curse', foe(c, 1)) });
    expect(hero(b, 'taoist').status.curse).toBe(foe(c, 1).status.curse);
  });

  it('돌아온 화상은 건 사람을 태운다', () => {
    const b = table();
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'ember', foe(b)) });
    expect([damage(ev, hero(b, 'mage'), 'burn').length, damage(ev, foe(b), 'burn')]).toEqual([1, []]);
  });

  /** 치명타에 상태를 거는 노리개를 단 전사가 이 자세로 통을 쳤을 때, 그 상태가 걸린 이들 */
  const dazing = (pose: StanceId): string[][] => {
    const charm = (Object.keys(CHARMS) as CharmId[]).find((id) => charmOf({ charm: id })?.dazes)!;
    const { status } = charmOf({ charm })!.dazes!;
    return Array.from({ length: 10 }, (_, seed) => {
      const b = den(['lotjar'], ['warrior'], seed + 1);
      Object.assign(hero(b, 'warrior'), { charm, crit: 100 });
      freeze(b);
      quick(eager(foe(b)));
      const ev = turn(b, { warrior: hit(foe(b), pose) });
      return marks(ev, status).slice(-1);
    });
  };
  it('노리개로 건 상태도 건 사람에게 돌아간다', () => {
    for (const last of dazing('normal')) expect(last).toEqual(['warrior']);
  });
  it('되받아치다 건 상태도 되받아친 사람에게 돌아간다', () => {
    for (const last of dazing('counter')) expect(last).toEqual(['warrior']);
  });

  it('통이 둘이어도 되돌린 것은 사람에게 머문다', () => {
    const b = den(['lotjar', 'lotjar'], ['taoist', 'mage']);
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) });
    expect([marks(ev, 'curse').filter((id) => id === 'taoist').length, bearing(b, 'curse')]).toEqual([1, ['taoist']]);
  });

  it('누가 걸었는지 모르면 그대로 걸린다', () => {
    const mob = (Object.keys(MOBS) as MobId[]).find((m) => helpsOf(m).length === 1 && MOB_SKILLS[helpsOf(m)[0]!].gives?.status === 'curse' && MOB_SKILLS[helpsOf(m)[0]!].gives!.chance === 1)!;
    const b = den(['lotjar'], ['warrior'], 7, { buddy: { mob, stage: 1 } });
    const ev = still(b);
    expect(all(ev, 'mobskill').some((e) => e.uid === BUDDY)).toBe(true);
    expect(bearing(b, 'curse')).toEqual([foe(b).uid]);
  });
});

describe('복 거르기', () => {
  const { by } = TRAITS.sieve;
  const hall = (mobs: DenMob[] = ['yellowdog', 'ricesieve', 'pancake'], heroes: ClassId[] = ['taoist', 'warrior']): Battle => {
    const b = den(mobs, heroes);
    for (const u of foes(b)) u.hp = u.maxHp * 0.8;
    foe(b).hp = foe(b).maxHp * 0.3;
    return b;
  };
  /** 고치지 않는 사람은 지키며 적을 친다 */
  const guard = (b: Battle): Order => hit(living(b, 'enemy').at(-1)!, 'guard');
  const mend = (b: Battle, id: SkillId = 'heal', to: ClassId = 'warrior'): BattleEvent[] => still(b, { taoist: cast(hero(b, 'taoist'), id, hero(b, to)), warrior: guard(b) });
  const sifted = (ev: BattleEvent[]): { uid: string; amount: number }[] => all(ev, 'heal').filter((e) => e.uid.startsWith('e') || !PARTY.some((c) => c === e.uid)).map(({ uid, amount }) => ({ uid, amount }));

  it('되찾은 체력의 몫만큼 가장 다친 적 하나를 고친다', () => {
    const b = hall();
    hero(b, 'warrior').hp = 1_000;
    const ev = mend(b);
    const got = healed(ev, living(b, 'ally'));
    expect(got).toBeGreaterThan(0);
    const back = sifted(ev);
    expect(back.map((x) => x.uid)).toEqual([foe(b).uid]);
    expect(Math.abs(back[0]!.amount - got * by)).toBeLessThanOrEqual(1);
  });

  it('가장 다친 적은 남은 수가 아니라 비율로 고르고, 저도 고친다', () => {
    const b = hall();
    foe(b).hp = foe(b).maxHp * 0.9;
    foe(b, 1).hp = foe(b, 1).maxHp * 0.2;
    hero(b, 'warrior').hp = 1_000;
    expect(sifted(mend(b)).map((x) => x.uid)).toEqual([foe(b, 1).uid]);
  });

  it('실제로 찬 만큼만 센다. 가득 찬 사람을 고치면 거를 것이 없다', () => {
    const b = hall();
    const w = hero(b, 'warrior');
    expect(sifted(mend(b))).toEqual([]);
    w.hp = w.maxHp - 40;
    const ev = mend(b);
    const back = sum(sifted(ev).map((x) => x.amount));
    expect(healed(ev, [w])).toBeLessThanOrEqual(41);
    expect(Math.abs(back - healed(ev, [w]) * by)).toBeLessThanOrEqual(1);
  });

  it('모두를 고치면 모두의 몫을 더해 거른다', () => {
    const b = hall();
    for (const u of living(b, 'ally')) u.hp = 1_000;
    const ev = mend(b, 'healall');
    expect(all(ev, 'heal').filter((e) => PARTY.some((c) => c === e.uid)).length).toBe(2);
    const back = sum(sifted(ev).map((x) => x.amount));
    expect(Math.abs(back - healed(ev, living(b, 'ally')) * by)).toBeLessThanOrEqual(2);
  });

  it('떡과 부적으로 채운 것도 거른다', () => {
    for (const order of [eat('meat', 'warrior'), eat('talisman', 'warrior')]) {
      const b = hall();
      hero(b, 'warrior').hp = 1_000;
      const ev = still(b, { warrior: order, taoist: guard(b) });
      const got = healed(ev, living(b, 'ally'));
      expect(got, order.cmd.kind).toBeGreaterThan(0);
      expect(Math.abs(sum(sifted(ev).map((x) => x.amount)) - got * by), order.cmd.kind).toBeLessThanOrEqual(1);
    }
  });

  it('저희끼리 고친 것은 거르지 않는다', () => {
    const healer = (Object.keys(MOBS) as MobId[]).find((m) => MOBS[m].skills && !MOBS[m].trait && Object.keys(MOBS[m].skills).some((s) => MOB_SKILLS[s as keyof typeof MOB_SKILLS].heal))!;
    const skill = (Object.keys(MOBS[healer].skills) as (keyof typeof MOB_SKILLS)[]).find((s) => MOB_SKILLS[s].heal)!;
    const heal = (mobs: MobId[]): number => {
      const b = hardy(tough(stage({ heroes: ['warrior'], mobs })));
      for (const u of foes(b)) u.hp = u.maxHp * 0.3;
      freeze(b);
      will(foe(b), skill as never);
      return healed(turn(b, { warrior: hit(foe(b), 'guard') }), foes(b).slice(0, 2));
    };
    const plain = heal([healer, 'yellowdog', 'yellowdog']);
    expect(plain).toBeGreaterThan(0);
    expect(heal([healer, 'yellowdog', 'ricesieve'])).toBe(plain);
  });

  it('굳었거나 먼저 쓰러지면 거르지 못한다', () => {
    const stuck = hall();
    hero(stuck, 'warrior').hp = 1_000;
    jam(foe(stuck, 1));
    expect(sifted(mend(stuck))).toEqual([]);
    const gone = hall();
    hero(gone, 'warrior').hp = 1_000;
    frail(foe(gone, 1));
    quick(hero(gone, 'warrior'));
    const ev = still(gone, { warrior: cast(hero(gone, 'warrior'), 'quake'), taoist: cast(hero(gone, 'taoist'), 'heal', hero(gone, 'warrior'), 1, 'guard') });
    expect([fell(ev, foe(gone, 1)), healed(ev, living(gone, 'ally')) > 0, sifted(ev)]).toEqual([true, true, []]);
  });

  it('다친 적이 없으면 고칠 것도 없다', () => {
    const b = hall();
    for (const u of foes(b)) u.hp = u.maxHp;
    hero(b, 'warrior').hp = 1_000;
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')), warrior: eat('wine', 'warrior') });
    expect([healed(ev, living(b, 'ally')) > 0, sifted(ev)]).toEqual([true, []]);
  });

  it('사건에 적힌 체력과 실제 체력이 맞는다', () => {
    const b = hall();
    hero(b, 'warrior').hp = 1_000;
    const ev = mend(b);
    const last = all(ev, 'heal').filter((e) => e.uid === foe(b).uid).at(-1)!;
    expect(last.hp).toBe(foe(b).hp);
  });
});

describe('새 몹이 길동무로 거든다', () => {
  const NEW = Object.values(ZODIAC2).flatMap((d) => Object.keys(d.mobs) as MobId[]);
  const beside = (mob: MobId, seed = 7): Battle => {
    const b = stage({ heroes: PARTY, mobs: ['fox', 'fox', 'firefox'], seed, more: { buddy: { mob, stage: 1 } } });
    calm(b);
    hardy(b);
    // 고칠 사람도, 채울 마력도, 씻을 것도, 올릴 기세도 있다
    for (const u of living(b, 'ally')) Object.assign(u, { hp: u.maxHp * 0.3, mp: 0, status: { curse: 9 } });
    b.momentum = 0;
    return b;
  };
  /** 길동무가 나와 있는 동안의 사건 */
  const helped = (ev: BattleEvent[]): BattleEvent[] => {
    const from = ev.findIndex((e) => e.t === 'buddy');
    return from < 0 ? [] : ev.slice(from, ev.findIndex((e, i) => i > from && e.t === 'leave' && e.uid === BUDDY) + 1);
  };

  it('열여섯이고 저마다 거들 기술이 있다', () => {
    expect(NEW.length).toBe(16);
    for (const mob of NEW) {
      expect(helpsOf(mob).length, mob).toBeGreaterThan(0);
      for (const id of helpsOf(mob)) expect(MOB_SKILLS[id]?.name, `${mob} ${id}`).toBeTruthy();
    }
  });

  it('나서서 그 기술을 쓰고, 기술에 적힌 일이 실제로 벌어진다', () => {
    for (const mob of NEW) {
      const seen = new Set<string>();
      for (let seed = 1; seed <= 12; seed++) {
        const b = beside(mob, seed);
        const [coins, bag, team] = [b.coins, { ...b.bag }, living(b, 'ally')];
        const ev = helped(still(b, Object.fromEntries(PARTY.map((c) => [c, hit(foe(b), 'guard')]))));
        const skills = all(ev, 'mobskill').map((e) => e.skill);
        expect(skills.length, `${mob} ${seed}`).toBe(1);
        const id = skills[0]!;
        seen.add(id);
        expect(helpsOf(mob), mob).toContain(id);
        const s = MOB_SKILLS[id];
        const name = `${mob} ${id}`;
        if (s.power > 0) expect(sum(foes(b).flatMap((u) => damage(ev, u))), name).toBeGreaterThan(0);
        if (s.heal) expect(healed(ev, team), name).toBeGreaterThan(0);
        if (s.refills) expect(all(ev, 'mp').length, name).toBeGreaterThan(0);
        if (s.washes) expect(marks(ev, 'curse', false).sort(), name).toEqual([...PARTY].sort());
        if (s.rouses) expect(all(ev, 'momentum').length, name).toBeGreaterThan(0);
        if (s.coins) expect(b.coins, name).toBeGreaterThan(coins);
        if (s.brings) expect(b.bag[s.brings], name).toBe(bag[s.brings] + 1);
        if (s.gives && s.reach === 'mates') expect(marks(ev, s.gives.status).length, name).toBe(PARTY.length);
      }
      expect([...seen].sort(), mob).toEqual([...helpsOf(mob)].sort());
    }
  });
});
