import { describe, expect, it } from 'vitest';
import { LEANS, ORB_FULL, brimming, called, has, living, resolveRound, skillTargets } from '../src/core/battle';
import { autoOrders, followOrders } from '../src/core/ai';
import { CLASS_IDS } from '../src/data/classes';
import { DIFFICULTIES } from '../src/data/difficulty';
import { MOBS } from '../src/data/mobs';
import { MOB_SKILLS, STANCES } from '../src/data/skills';
import { CLERK } from '../src/data/town';
import type { Battle, BattleEvent, BossId, ClassId, Order, StanceId, Unit } from '../src/core/types';
import { REST, all, at, cast, chooseOrder, damage, does, foe, foes, hero, hit, near, stage, sum, turn } from './kit';

/** 주인과 끄떡없는 일행. 주인의 규칙만 보려고 일행의 체력을 크게 늘린다 */
function meet(boss: BossId, heroes: ClassId[] = ['warrior'], seed = 7, more: Parameters<typeof stage>[0]['more'] = {}): Battle {
  const b = stage({ heroes, mobs: boss === 'imugi' ? ['imugi', 'orb'] : [boss], boss, seed, more });
  for (const u of living(b, 'ally')) Object.assign(u, { hp: 1_000_000, maxHp: 1_000_000, crit: 0, evade: 0, spd: 900 });
  Object.assign(foe(b), { evade: 0, crit: 0, spd: 10 });
  return b;
}
const skills = (ev: BattleEvent[]): string[] => all(ev, 'mobskill').map((e) => e.skill);
const logs = (ev: BattleEvent[]): string => all(ev, 'log').map((e) => e.text).join('\n');
const guard = does({ kind: 'rest' }, 'guard');
/** 주인의 체력을 최대치의 이만큼으로 맞춘다 */
const wound = (b: Battle, share: number): void => void (foe(b).hp = Math.round(foe(b).maxHp * share));
/** 조건이 맞을 때까지 쉬며 턴을 넘긴다 */
function waitFor(b: Battle, done: (u: Unit) => boolean, orders: Partial<Record<ClassId, Order>> = {}): void {
  for (let i = 0; i < 30; i++) {
    if (done(foe(b))) return;
    turn(b, orders);
  }
  throw new Error('기다리던 때가 오지 않았습니다');
}
const planned = (skill: string) => (u: Unit): boolean => u.plan?.kind === 'skill' && u.plan.skill === skill;

describe('모두에게 쏟아지는 큰 공격', () => {
  it.each([['bulgasari', 'needles'], ['dokkaebi', 'gold']] as const)('%s의 %s는 머리 위에 미리 뜬다', (boss, skill) => {
    const b = meet(boss);
    waitFor(b, planned(skill));
    expect(foe(b).tell).toMatchObject({ text: MOB_SKILLS[skill].name, tone: 'warn' });
  });
});

describe('주황 예고와 수비', () => {
  it.each([['haetae', 'hornrush', 24, 1, 1], ['xtusk', 'lagrush', 29, 7, 2]] as const)('%s의 %s도 수비로 받으면 온전한 사람이 한 대에 쓰러지지 않는다', (boss, skill, level, seed, round) => {
    const b = stage({ heroes: ['mage'], mobs: [boss], boss, level, seed, more: { difficulty: 'normal' } });
    for (let i = 1; i < round; i++) turn(b, { mage: guard });
    const u = hero(b, 'mage');
    expect(foe(b).tell?.tone).toBe('warn');
    const open = structuredClone(b);
    foe(open).tell = null;
    // 예고가 없으면 같은 기술에 쓰러진다
    expect(all(turn(open, { mage: guard }), 'down').map((e) => e.uid)).toContain(u.uid);
    const ev = turn(b, { mage: guard });
    expect(skills(ev)).toContain(skill);
    expect(Math.max(...damage(ev, u))).toBeLessThanOrEqual(u.maxHp * STANCES.guard.holds!);
  });
});

describe('외엄니', () => {
  const rushing = (heroes: ClassId[] = ['warrior']): Battle => {
    const b = meet('tusk', heroes);
    waitFor(b, planned('rush'));
    return b;
  };

  it('땅을 긁은 다음 턴에 예고한 사람에게 돌진한다', () => {
    const b = meet('tusk', ['warrior', 'rogue']);
    waitFor(b, (u) => u.plan?.kind === 'charge');
    const [charge] = all(turn(b), 'charge');
    expect(foe(b).tell).toMatchObject({ tone: 'warn', target: charge!.target });
    expect(all(turn(b), 'mobskill')).toMatchObject([{ skill: 'rush', targets: [charge!.target] }]);
  });

  it('수비로 받으면 엄니가 박혀 다음 턴에 움직이지 못하고 1.5배로 맞는다', () => {
    const b = rushing();
    const u = hero(b, 'warrior');
    const ev = turn(b, { warrior: guard });
    expect(all(ev, 'mobskill')[0]).toMatchObject({ skill: 'rush', note: 'stuck' });
    foe(b).def = 0;
    const later = turn(b, { warrior: hit(foe(b)) });
    expect(near(damage(later, foe(b))[0]! / u.atk, 1.5)).toBe(true);
    expect(all(later, 'act').map((e) => e.uid)).toEqual(['warrior']);
  });

  it('수비가 아니면 크게 다치고 엄니도 박히지 않는다', () => {
    const b = rushing();
    const ev = turn(b);
    expect(sum(damage(ev, hero(b, 'warrior')))).toBeGreaterThan(foe(b).atk * 1.5);
    expect(all(ev, 'mobskill')[0]!.note).toBeUndefined();
    expect(has(foe(b), 'stun')).toBe(false);
  });

  it('체력 40% 아래에서는 돌진이 잦아진다', () => {
    const rushes = (share: number): number => {
      const b = meet('tusk');
      let n = 0;
      for (let i = 0; i < 12; i++) {
        wound(b, share);
        n += skills(turn(b)).filter((s) => s === 'rush').length;
      }
      return n;
    };
    expect(rushes(0.3)).toBeGreaterThan(rushes(0.9));
  });

  it('수비하다 쓰러진 사람을 두고 버텼다고 하지 않는다', () => {
    const b = rushing(['warrior', 'taoist']);
    hero(b, 'warrior').hp = 1;
    const ev = turn(b, { warrior: guard });
    expect(at(ev, { t: 'down', uid: 'warrior' })).toBeGreaterThan(-1);
    expect(logs(ev)).not.toMatch(/버텼다/);
  });
});

describe('서생원', () => {
  /** 이 직업의 얼굴을 훔친 서생원 */
  const masked = (look: ClassId, heroes: ClassId[] = ['warrior', 'rogue']): Battle => {
    const b = meet('ratlord', heroes);
    Object.assign(foe(b), { look, def: 0, stance: 'normal', plan: { kind: 'idle' } });
    return b;
  };

  it('72%까지 다치면 손톱을 꺼내고, 일행 한 사람의 얼굴이 된다', () => {
    const b = meet('ratlord', ['warrior', 'mage']);
    wound(b, 0.7);
    turn(b);
    expect(foe(b).tell?.text).toBe('손톱을 꺼냈다');
    const [look] = all(turn(b), 'look');
    expect(['warrior', 'mage']).toContain(look!.look);
    expect(foe(b).look).toBe(look!.look);
  });

  it.each([['warrior', 'ratblow'], ['rogue', 'ratstep'], ['mage', 'ratfire'], ['taoist', 'ratheal']] as const)('%s의 얼굴로는 %s를 쓴다', (look, skill) => {
    const b = meet('ratlord', CLASS_IDS);
    foe(b).look = look;
    turn(b);
    expect(foe(b).plan).toMatchObject({ kind: 'skill', skill });
  });

  it('얼굴을 빼앗긴 본인이 때리면 1.5배로 휘청인다', () => {
    const b = masked('warrior');
    const ev = turn(b, { warrior: hit(foe(b)), rogue: hit(foe(b)) });
    const [own, mate] = ['warrior', 'rogue'].map((id) => damage(ev.slice(at(ev, { t: 'melee', uid: id })), foe(b))[0]! / hero(b, id as ClassId).atk);
    expect(near(own! / mate!, 1.5)).toBe(true);
    expect(foe(b).mem.faced).toBe(1);
  });

  it('세 턴을 흉내 낸 뒤 다른 사람의 얼굴로 바꾼다', () => {
    const b = meet('ratlord', ['warrior', 'mage']);
    foe(b).look = 'warrior';
    waitFor(b, planned('nail'));
    expect(all(turn(b), 'look').map((e) => e.look)).toEqual(['mage']);
  });

  it('32%까지 다치면 얼굴을 되돌려 놓고, 새끼 쥐 둘을 서로 다른 자리에 부른다', () => {
    const b = masked('warrior');
    wound(b, 0.33);
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(at(ev, { t: 'look', look: null })).toBeLessThan(at(ev, { t: 'form', form: 1 }));
    expect(foe(b)).toMatchObject({ look: null, form: 1 });
    expect(all(ev, 'join').map((e) => [e.unit.mob, e.unit.row, e.unit.lane])).toEqual([['rat', 0, 1], ['rat', 0, 2]]);
  });
});

describe('서생원과 홀로 남은 도사', () => {
  // 도사의 얼굴은 자기를 고치는 기술만 쓰고, 바꿔 쓸 다른 얼굴도 없다. 주인에게서는 달아날 수도 없어 싸움이 끝나지 않는다
  it('바꿔 쓸 얼굴이 없어도 서생원은 공격한다', () => {
    const b = meet('ratlord', ['taoist']);
    foe(b).look = 'taoist';
    turn(b);
    const ev = Array.from({ length: 30 }, () => turn(b)).flat();
    expect(damage(ev, hero(b, 'taoist')).length).toBeGreaterThan(0);
  });

  it('도사 혼자 남아도 백 턴 안에 끝난다', () => {
    const longest = Math.max(...Array.from({ length: 60 }, (_, seed) => {
      const b = stage({ heroes: ['taoist'], mobs: ['ratlord'], boss: 'ratlord', level: 11, seed: seed + 1 });
      wound(b, 0.6);
      while (!b.over && b.round < 100) resolveRound(b, { taoist: chooseOrder(b, hero(b, 'taoist')) });
      return b.over ? 0 : b.round;
    }));
    expect(longest).toBe(0);
  });
});

describe('기를 모으는 사이에 노리던 사람이 사라지면', () => {
  it.each([['tusk', 'rush'], ['dokkaebi', 'wrestle']] as const)('%s: 예고할 때 다른 사람으로 고쳐 가리킨다', (boss, skill) => {
    const b = meet(boss, ['warrior', 'rogue']);
    waitFor(b, (u) => u.plan?.kind === 'charge');
    const first = (foe(b).plan as { target?: string }).target!;
    // 기를 모으는 턴에 노리던 사람이 숨는다
    b.units.find((u) => u.uid === first)!.status.hide = 9;
    turn(b);
    const told = foe(b).tell?.target;
    expect(told).toBeDefined();
    expect(told).not.toBe(first);
    expect(all(turn(b), 'mobskill')).toMatchObject([{ skill, targets: [told] }]);
  });
});

describe('구미호', () => {
  const beast = (): Battle => {
    const b = meet('gumiho');
    wound(b, 0.5);
    turn(b);
    return b;
  };

  it('55%까지 다치면 나쁜 상태를 떨치고 본모습이 된다. 한 번뿐이다', () => {
    const b = meet('gumiho');
    wound(b, 0.5);
    Object.assign(foe(b).status, { curse: 5, frost: 5 });
    expect(all(turn(b), 'form')).toMatchObject([{ form: 1 }]);
    expect([has(foe(b), 'curse'), has(foe(b), 'frost')]).toEqual([false, false]);
    expect(all(turn(b), 'form')).toEqual([]);
  });

  it('본모습은 한 턴에 두 번 움직인다', () => {
    const b = beast();
    foe(b).plan = { kind: 'skill', skill: 'scratch' };
    const ev = turn(b);
    expect(skills(ev)).toEqual(['scratch']);
    expect(all(ev, 'melee')).toHaveLength(1);
  });

  it('불을 모은 다음 턴에 모두를 덮치고, 그 턴에는 한 번만 움직인다', () => {
    const b = beast();
    waitFor(b, (u) => u.plan?.kind === 'charge');
    expect(all(turn(b), 'charge')).toMatchObject([{ skill: 'foxstorm' }]);
    const ev = turn(b);
    expect(skills(ev)).toEqual(['foxstorm']);
    expect(all(ev, 'melee')).toEqual([]);
  });

  it('혼자 남으면 여우 둘을 부르고, 구미호가 쓰러지면 여우도 흩어진다', () => {
    const b = meet('gumiho');
    waitFor(b, planned('callfox'));
    const ev = turn(b);
    expect(all(ev, 'join').map((e) => e.unit.mob)).toEqual(['fox', 'firefox']);
    Object.assign(foe(b), { hp: 1, stance: 'normal' });
    foe(b).spent.push('beast');
    const end = turn(b, { warrior: cast(hero(b, 'warrior'), 'skysplit', foe(b)) });
    expect(all(end, 'leave')).toHaveLength(2);
    expect(b.over).toBe('win');
  });
});

describe('반달 장사', () => {
  /** 몸이 이쪽으로 쏠린 채 전사의 샅바를 잡은 대장 */
  const grapple = (lean: number, heroes: ClassId[] = ['warrior']): Battle => {
    const b = meet('dokkaebi', heroes);
    waitFor(b, planned('wrestle'));
    Object.assign(foe(b), { plan: { kind: 'skill', skill: 'wrestle', target: 'warrior' } });
    foe(b).mem.lean = lean;
    return b;
  };

  it.each([0, 1, 2])('쏠린 쪽 %i번에 맞는 자세 하나만 이긴다', (lean) => {
    const won = (['normal', 'assault', 'guard', 'first', 'counter'] as StanceId[]).filter((s) => all(turn(grapple(lean), { warrior: does({ kind: 'rest' }, s) }), 'mobskill')[0]!.note === 'win');
    expect(won).toEqual([LEANS[lean]!.beat]);
  });

  it('이기면 다치지 않고, 대장은 다음 턴에 넘어져 있다', () => {
    const b = grapple(2);
    const ev = turn(b, { warrior: guard });
    expect(damage(ev, hero(b, 'warrior'))).toEqual([]);
    expect(has(foe(b), 'broken')).toBe(true);
    expect(all(turn(b), 'act').map((e) => e.uid)).toEqual(['warrior']);
  });

  it('지면 메다꽂혀 크게 다친다', () => {
    const b = grapple(2);
    const ev = turn(b, { warrior: REST });
    expect(all(ev, 'mobskill')[0]).toMatchObject({ note: 'lose' });
    expect(damage(ev, hero(b, 'warrior'))[0]!).toBeGreaterThan(foe(b).atk);
  });

  it('잡을 사람이 보이지 않아 놓치면 모으던 기운도 풀렸다고 알린다', () => {
    const b = grapple(1);
    hero(b, 'warrior').status.hide = 3;
    const ev = turn(b);
    expect(foe(b).charging).toBeNull();
    expect(all(ev, 'interrupt')).toHaveLength(1);
  });

  it('쏠린 쪽을 머리 위에 알린다', () => {
    const b = meet('dokkaebi');
    waitFor(b, planned('wrestle'));
    expect(foe(b).tell).toMatchObject({ text: LEANS[foe(b).mem.lean!]!.text, target: 'warrior' });
  });

  const fires = (): BattleEvent[] => {
    const b = meet('dokkaebi');
    wound(b, 0.45);
    waitFor(b, planned('calldokbul'));
    return turn(b);
  };

  it('절반 아래에서 불반디 둘을 부른다', () => {
    expect(all(fires(), 'join').map((e) => e.unit.mob)).toEqual(['dokbul', 'dokbul']);
  });

  it('불려 온 불반디 둘은 서로 다른 자리에 선다', () => {
    expect(new Set(all(fires(), 'join').map((e) => `${e.unit.row}/${e.unit.lane}`)).size).toBe(2);
  });
});

describe('저승 까마귀', () => {
  /** 이름이 불린 전사 */
  const calledOut = (heroes: ClassId[] = ['warrior'], named = 0): Battle => {
    const b = meet('reaper', heroes);
    for (const u of living(b, 'ally')) u.mem.called = u.uid === 'warrior' ? b.round : 0;
    if (named) hero(b, 'warrior').mem.named = named;
    // 규칙만 보려고 저승 까마귀는 세워 둔다
    foe(b).plan = { kind: 'idle' };
    return b;
  };
  const counts = (ev: BattleEvent[]): number[] => all(ev, 'named').map((e) => e.count);

  it('불린 사람의 이름과 이번에 쓸 기술을 머리 위에 알린다', () => {
    const b = meet('reaper', ['warrior', 'rogue']);
    const who = living(b, 'ally').find((u) => u.mem.called === b.round)!;
    const { plan, tell } = foe(b);
    expect(tell).toMatchObject({ text: `"${who.name}" ${MOB_SKILLS[plan?.kind === 'skill' ? plan.skill : 'rope'].name}`, tone: 'warn' });
    expect(called(b, who)).toBe(true);
  });

  it('불린 사람이 때리거나 기술을 쓰면 한 획이 그어진다', () => {
    const strike = calledOut();
    expect(counts(turn(strike, { warrior: hit(foe(strike)) }))).toEqual([1]);
    const skill = calledOut();
    expect(counts(turn(skill, { warrior: cast(hero(skill, 'warrior'), 'roar') }))).toEqual([1]);
  });

  it('쉬거나 물건을 쓰거나 반격을 기다리면 대답한 것이 아니다', () => {
    const b = calledOut();
    const quiet: Order[] = [REST, does({ kind: 'item', item: 'meat', target: 'warrior' }), hit(foe(b), 'counter')];
    for (const o of quiet) expect(counts(turn(calledOut(), { warrior: o })), JSON.stringify(o)).toEqual([]);
  });

  it('금강불괴를 건 턴에는 움직여도 들키지 않는다', () => {
    const b = calledOut(['warrior', 'taoist']);
    expect(counts(turn(b, { warrior: hit(foe(b)), taoist: cast(hero(b, 'taoist'), 'vajra') }))).toEqual([]);
  });

  it('직접 모는 동안 맡긴 주인공은 조용히 넘기고, 자동으로 싸우는 주인공은 한 번 대답해 본다', () => {
    const lent = (orders: (b: Battle) => Record<string, Order>): number[] => {
      const b = stage({ heroes: ['warrior'], mobs: ['reaper'], boss: 'reaper' });
      Object.assign(hero(b, 'warrior'), { uid: 'me', mem: { called: b.round } });
      foe(b).plan = { kind: 'idle' };
      return counts(resolveRound(b, orders(b)));
    };
    expect(lent((b) => followOrders(b, {}))).toEqual([]);
    expect(lent((b) => autoOrders(b, living(b, 'ally')))).toEqual([1]);
  });

  it('불리지 않은 사람은 움직여도 괜찮다', () => {
    const b = calledOut(['warrior', 'rogue']);
    expect(counts(turn(b, { rogue: hit(foe(b)) }))).toEqual([]);
  });

  it('세 획이면 체력이 남았어도 끌려가고, 명부는 다시 비워진다', () => {
    const b = calledOut(['warrior', 'taoist'], 2);
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(at(ev, { t: 'named', count: 3 })).toBeLessThan(at(ev, { t: 'down', uid: 'warrior' }));
    expect(hero(b, 'warrior')).toMatchObject({ hp: 0 });
    expect(hero(b, 'warrior').mem.named ?? 0).toBe(0);
  });

  it('40% 아래에서는 두 사람을 부른다', () => {
    const b = meet('reaper', CLASS_IDS);
    wound(b, 0.35);
    turn(b);
    expect(living(b, 'ally').filter((u) => u.mem.called === b.round)).toHaveLength(2);
  });

  it('합격기를 쓰면 불린 짝도 대답한 것이 된다', () => {
    const b = calledOut(['warrior', 'rogue']);
    b.momentum = 100;
    expect(all(turn(b, { rogue: does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: foe(b).uid }) }), 'named').map((e) => e.uid)).toEqual(['warrior']);
  });

  it('두 번 이어서 대답이 없으면 붓을 놓고, 그 한 턴은 아무도 부르지 않으며 크게 다친다', () => {
    const b = meet('reaper', ['warrior', 'rogue']);
    const before = b.momentum;
    expect(logs(turn(b))).toContain('대답이 없다');
    expect(b.momentum).toBeGreaterThan(before);
    expect(has(foe(b), 'broken')).toBe(false);
    turn(b);
    expect(has(foe(b), 'broken')).toBe(true);
    expect(living(b, 'ally').filter((u) => called(b, u))).toEqual([]);
    const u = hero(b, 'warrior');
    expect(near(damage(turn(b, { warrior: hit(foe(b)) }), foe(b))[0]! / (u.atk * ((20 + 4 * u.level) / (20 + 4 * u.level + foe(b).def))), 1.5)).toBe(true);
    expect(has(foe(b), 'broken')).toBe(false);
    expect(living(b, 'ally').filter((x) => called(b, x))).toHaveLength(1);
  });

  it('사이에 한 번이라도 대답하면 처음부터 다시 센다', () => {
    const b = meet('reaper', ['warrior', 'rogue']);
    const speak = (): Partial<Record<ClassId, Order>> => ({ [living(b, 'ally').find((u) => called(b, u))!.cls!]: hit(foe(b)) });
    turn(b);
    turn(b, speak());
    turn(b);
    expect(has(foe(b), 'broken')).toBe(false);
    turn(b);
    expect(has(foe(b), 'broken')).toBe(true);
  });

  it('혼자 남으면 한 턴 걸러 부른다', () => {
    const b = meet('reaper');
    const mine: boolean[] = [];
    for (let i = 0; i < 4; i++) {
      mine.push(called(b, hero(b, 'warrior')));
      // 붓을 놓지 않게 불릴 때마다 대답한다
      turn(b, { warrior: hit(foe(b)) });
      hero(b, 'warrior').mem.named = 0;
    }
    expect(mine).toEqual([true, false, true, false]);
  });

  it('동료는 이름이 불리면 스스로 조용히 넘긴다', () => {
    for (let seed = 1; seed <= 12; seed++) {
      const b = meet('reaper', CLASS_IDS, seed);
      const u = living(b, 'ally').find((x) => called(b, x))!;
      expect(['rest', 'vajra', 'hide']).toContain(((o) => (o.cmd.kind === 'skill' ? o.cmd.skill : o.cmd.kind))(chooseOrder(b, u)));
    }
  });

  it('굳어서 합격기에 함께하지 못한 짝에게는 획을 긋지 않는다', () => {
    const b = calledOut(['warrior', 'rogue']);
    b.momentum = 100;
    hero(b, 'warrior').status.stun = 2;
    expect(counts(turn(b, { rogue: does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: foe(b).uid }) }))).toEqual([]);
  });
});

describe('이무기', () => {
  const orb = (b: Battle): Unit => foes(b).findLast((u) => u.mob === 'orb')!;
  /** 여의주가 깨지게 한다 */
  const shatter = (b: Battle): BattleEvent[] => {
    orb(b).hp = 1;
    return turn(b, { mage: cast(hero(b, 'mage'), 'fire', orb(b)) });
  };

  it('여의주의 빛은 턴마다 한 칸씩 차고, 다 차면 해일을 예고한다', () => {
    const b = meet('imugi');
    const light = [orb(b).mem.light];
    while (light.length < ORB_FULL) {
      expect(foe(b).tell?.text).not.toBe('해일');
      turn(b);
      light.push(orb(b).mem.light);
    }
    expect(light).toEqual([1, 2, 3, 4, 5]);
    expect(foe(b).tell?.text).toBe('해일');
  });

  it('여의주에 마비를 걸면 빛이 한 턴 멎는다', () => {
    const b = meet('imugi', ['mage']);
    turn(b);
    expect(orb(b).mem.light).toBe(2);
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', orb(b)) });
    expect([orb(b).mem.light, orb(b).tell?.text]).toEqual([2, '빛이 멎었다']);
    turn(b);
    expect(orb(b).mem.light).toBe(3);
  });

  it('빛이 다 차기 직전에는 마비로 해일을 늦추지만, 다 찬 뒤에는 걸어도 온다', () => {
    const waves = (light: number): string[] => {
      const b = meet('imugi', ['mage']);
      waitFor(b, () => orb(b).mem.light === light);
      expect(brimming(orb(b))).toBe(light < ORB_FULL);
      const shock = { mage: cast(hero(b, 'mage'), 'shock', orb(b), 1, 'first') };
      const now = skills(turn(b, shock));
      return [...now, foe(b).tell?.text ?? ''];
    };
    expect(waves(ORB_FULL - 1)).not.toContain('해일');
    expect(waves(ORB_FULL)).toContain('tidal');
  });

  it('해일은 모두를 덮치고 상처를 씻고, 빛은 처음부터 다시 찬다', () => {
    const b = meet('imugi', ['warrior', 'mage']);
    waitFor(b, planned('tidal'));
    foe(b).hp = 1000;
    foe(b).spent.push('dive');
    const ev = turn(b);
    expect(all(ev, 'mobskill')[0]!.targets).toEqual(['warrior', 'mage']);
    expect(all(ev, 'heal')).toMatchObject([{ uid: foe(b).uid, amount: Math.round(foe(b).maxHp * 0.12) }]);
    expect(orb(b).mem.light).toBe(1);
  });

  it('여의주를 깨면 예고한 해일도 멎고 비늘이 들뜬다', () => {
    const b = meet('imugi', ['mage']);
    waitFor(b, planned('tidal'));
    const ev = shatter(b);
    expect(skills(ev)).toEqual([]);
    expect(foe(b).def).toBe(0);
    expect(has(foe(b), 'broken')).toBe(true);
  });

  it('깨진 뒤 세 번째 턴에 새 여의주를 빚고 비늘이 단단해진다', () => {
    const b = meet('imugi', ['mage']);
    shatter(b);
    const joined = [turn(b), turn(b), turn(b)].map((ev) => all(ev, 'join').map((e) => e.unit.mob));
    expect(joined).toEqual([[], [], ['orb']]);
    expect(foe(b).def).toBe(MOBS.imugi.def);
    expect(orb(b).hp).toBeGreaterThan(0);
  });

  it('45% 아래에서 물속에 숨었다가 다음 턴에 솟구친다', () => {
    const b = meet('imugi', ['mage']);
    wound(b, 0.4);
    waitFor(b, planned('dive'));
    turn(b);
    expect(has(foe(b), 'under')).toBe(true);
    expect(foe(b).tell?.text).toBe('물이 부푼다');
    const ev = turn(b);
    expect(skills(ev)).toEqual(['surge']);
    expect(has(foe(b), 'under')).toBe(false);
  });

  it('물속에 있는 동안에는 노릴 수도 없고 독도 돌지 않는다', () => {
    const b = meet('imugi', ['mage']);
    wound(b, 0.4);
    Object.assign(foe(b), { status: { poison: 9 }, sting: { poison: 50 } });
    waitFor(b, planned('dive'));
    const ev = turn(b);
    expect(damage(ev, foe(b))).toEqual([]);
    expect(skillTargets(b, hero(b, 'mage'), 'fire').map((u) => u.mob)).toEqual(['orb']);
  });

  it('여의주의 빛을 여의주 머리 위에 알린다', () => {
    const b = meet('imugi');
    turn(b);
    expect(orb(b).tell?.text).toBe(`빛 2/${ORB_FULL}`);
  });

  it('빚으려던 턴에 마비를 맞아도 나중에는 여의주를 빚는다', () => {
    const b = meet('imugi', ['mage']);
    shatter(b);
    waitFor(b, planned('neworb'));
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    for (let i = 0; i < 10; i++) turn(b);
    expect(living(b, 'enemy').map((u) => u.mob)).toContain('orb');
  });
});

/** 보통 난이도에서 만나는 불가살이의 체력 */
const FULL_HP = Math.round(MOBS.bulgasari.hp * DIFFICULTIES.normal.hp);
describe('불가살이', () => {
  const scenes = (ev: BattleEvent[]): string[] => all(ev, 'scene').map((e) => e.id);
  const real = (heroes?: ClassId[]): Battle => meet('bulgasari', heroes, 7, { mended: true });

  it('첫 판에는 체력에 0이 하나 더 붙어 있고, 상처가 턴마다 아문다', () => {
    const b = meet('bulgasari');
    expect(foe(b).maxHp).toBe(FULL_HP * 10);
    foe(b).hp -= 5000;
    const ev = turn(b);
    expect(all(ev, 'heal').at(-1)).toEqual({ t: 'heal', uid: foe(b).uid, amount: 5000, hp: foe(b).maxHp });
  });

  it('장면은 정해진 턴에 정해진 차례로 나온다', () => {
    const b = meet('bulgasari');
    const seen = Array.from({ length: 5 }, () => scenes(turn(b)));
    expect(seen).toEqual([[], ['void-confess'], ['void-names'], ['void-lords'], ['void-fixed', 'void-go']]);
    wound(b, 0.2);
    expect(scenes(turn(b))).toEqual(['void-last']);
    expect(scenes(turn(b))).toEqual([]);
  });

  it('다섯째 턴 끝에 0 하나가 지워지고 둘째 판이 시작된다', () => {
    const b = meet('bulgasari');
    let ev: BattleEvent[] = [];
    for (let i = 0; i < 5; i++) ev = turn(b);
    const hp = FULL_HP;
    const order = [at(ev, { t: 'scene', id: 'void-fixed' }), at(ev, { t: 'maxhp', hp, maxHp: hp }), at(ev, { t: 'form', form: 1 }), at(ev, { t: 'scene', id: 'void-go' })];
    expect(order[0]).toBeGreaterThan(-1);
    expect(order).toEqual([...order].sort((a, c) => a - c));
    expect(foe(b)).toMatchObject({ hp, maxHp: hp, form: 1 });
  });

  it('첫 판에서는 모두 쓰러져도 돌아온 도사들이 일으킨다', () => {
    const b = meet('bulgasari', ['warrior', 'mage']);
    for (const u of living(b, 'ally')) u.hp = 1;
    foe(b).plan = { kind: 'skill', skill: 'needles' };
    const ev = turn(b);
    expect(all(ev, 'revive').map((e) => e.uid)).toEqual(['warrior', 'mage']);
    expect(b.over).toBeNull();
  });

  it('둘째 판에서 모두 쓰러지면 진다', () => {
    const b = real(['warrior', 'mage']);
    for (const u of living(b, 'ally')) u.hp = 1;
    foe(b).plan = { kind: 'skill', skill: 'needles' };
    expect(turn(b).at(-1)).toEqual({ t: 'over', result: 'lose' });
  });

  it('돌아온 사람이 많을수록 더 많이 고쳐 준다', () => {
    const healed = (helpers: number): number => {
      const b = meet('bulgasari', ['warrior'], 7, { helpers });
      turn(b);
      Object.assign(foe(b), { plan: { kind: 'idle' }, tell: null });
      hero(b, 'warrior').hp = 1;
      return sum(all(turn(b), 'heal').filter((e) => e.uid === 'warrior').map((e) => e.amount));
    };
    expect(healed(21) / healed(0)).toBeCloseTo(2, 1);
  });

  it('한 번 고친 뒤로는 곧바로 둘째 판이고 고백 장면이 없다', () => {
    const b = real();
    expect(foe(b)).toMatchObject({ form: 1, maxHp: FULL_HP });
    expect(Array.from({ length: 6 }, () => scenes(turn(b))).flat()).toEqual([]);
  });

  it('둘째 판에서만 불에 1.5배로 다친다', () => {
    const burnt = (b: Battle): number => {
      Object.assign(foe(b), { stance: 'normal' });
      return damage(turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) }), foe(b))[0]!;
    };
    expect(near(burnt(real(['mage'])) / burnt(meet('bulgasari', ['mage'])), 1.5)).toBe(true);
  });

  it('몸을 달군 다음 턴에 숨을 내뿜고 식는다', () => {
    const b = real();
    waitFor(b, (u) => u.plan?.kind === 'charge');
    expect(all(turn(b), 'form')).toMatchObject([{ form: 2 }]);
    const ev = turn(b);
    expect(skills(ev)).toEqual(['inferno']);
    expect(all(ev, 'form')).toMatchObject([{ form: 1 }]);
  });

  it('달구던 몸을 마비로 끊으면 식은 모습으로 돌아간다', () => {
    const b = real(['mage']);
    waitFor(b, (u) => u.charging !== null);
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect(foe(b).form).toBe(1);
  });

  describe('버티는 세 턴', () => {
    const praised = (ev: BattleEvent[]): boolean => all(ev, 'cheer').some((e) => e.name === CLERK);
    const party: ClassId[] = ['warrior', 'mage'];
    const until = (round: number, heroes: ClassId[] = party): Battle => {
      const b = meet('bulgasari', heroes);
      while (b.round < round) turn(b);
      return b;
    };

    it('짓밟기, 달구기, 숨을 차례로 예고한다', () => {
      const b = until(3);
      expect(foe(b).tell).toMatchObject({ text: '짓밟기', target: 'warrior' });
      turn(b);
      expect(foe(b).plan).toMatchObject({ kind: 'charge', skill: 'inferno' });
      turn(b);
      expect(foe(b).tell).toMatchObject({ text: '달궈진 숨' });
    });

    it('밟히는 사람이 수비로 받으면 서기가 답하고 기세가 더 오른다', () => {
      const [good, bad] = [until(3), until(3)];
      const [yes, no] = [turn(good, { warrior: guard }), turn(bad, { warrior: does({ kind: 'rest' }) })];
      expect([praised(yes), praised(no)]).toEqual([true, false]);
      expect(good.momentum).toBeGreaterThan(bad.momentum);
    });

    it('호령한 사람이 대신 밟혀도 수비로 받으면 답한다', () => {
      const shield = (stance: StanceId): boolean => {
        const b = until(3, ['warrior', 'rogue']);
        foe(b).plan = { kind: 'skill', skill: 'trample', target: 'rogue' };
        const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'roar', hero(b, 'warrior'), 1, stance) });
        expect(all(ev, 'mobskill').find((e) => e.skill === 'trample')?.targets).toEqual(['warrior']);
        return praised(ev);
      };
      expect([shield('guard'), shield('normal')]).toEqual([true, false]);
    });

    it('숨은 한 사람을 뺀 모두가 수비로 받아야 한다', () => {
      const three: ClassId[] = ['warrior', 'mage', 'rogue'];
      expect(praised(turn(until(5, three), { warrior: guard, mage: guard, rogue: does({ kind: 'rest' }) }))).toBe(true);
      expect(praised(turn(until(5, three), { warrior: guard, mage: does({ kind: 'rest' }), rogue: does({ kind: 'rest' }) }))).toBe(false);
    });

    it('숨을 뿜기 전에 기를 끊어도 받아 낸 것으로 친다', () => {
      const cut = until(5, ['rogue', 'mage']);
      expect(praised(turn(cut, { rogue: cast(hero(cut, 'rogue'), 'vital', foe(cut), 1, 'first') }))).toBe(true);
      const storm = until(5, ['mage', 'taoist']);
      storm.momentum = 100;
      expect(praised(turn(storm, { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }, 'first') }))).toBe(true);
    });

    it('턴마다 고친 만큼을 알리고, 고친 뒤에는 모두 온전한 몸으로 시작한다', () => {
      const b = meet('bulgasari', party);
      const seen = Array.from({ length: 5 }, () => all(turn(b), 'mend').map((e) => e.share)).flat();
      expect(seen).toEqual([0.05, 0.33, 0.67, 0.99]);
      for (const u of living(b, 'ally')) expect(u).toMatchObject({ hp: u.maxHp, mp: u.maxMp });
    });
  });

  describe('와 준 사람들', () => {
    const cheers = (b: Battle, turns: number): string[] => Array.from({ length: turns }, () => all(turn(b), 'cheer').map((e) => e.name)).flat();
    const aids = (ev: BattleEvent[]): string[] => all(ev, 'aid').map((e) => e.kind);
    const joined = (more: Parameters<typeof stage>[0]['more'], heroes?: ClassId[]): Battle => meet('bulgasari', heroes, 7, { mended: true, ...more });

    it('답장한 사람이 제 이름으로 외치고, 같은 사람이 두 번 외치지 않는다', () => {
      const names = cheers(joined({ helpers: 2, friends: ['m3', 'h3'] }), 9);
      expect(names).toEqual(expect.arrayContaining(['메뚜기는죄없다', '할머니옆자리', '돌주먹']));
      expect(new Set(names).size).toBe(names.length);
    });

    it('일곱이 넘으면 화살비를 쏘지만 마지막 한 방은 남겨 둔다', () => {
      expect(aids([1, 2, 3].flatMap(((b) => () => turn(b))(joined({ helpers: 6 }))))).toEqual([]);
      const b = joined({ helpers: 7 });
      turn(b);
      turn(b);
      foe(b).hp = 5;
      expect(aids(turn(b))).toEqual(['arrows']);
      expect(foe(b).hp).toBe(1);
      expect(b.over).toBeNull();
    });

    it('결말 뒤에는 세 턴마다 고치고 화살을 쏘지만, 쓰러진 사람을 거저 일으키지는 않는다', () => {
      const third = (loop: number): { ev: BattleEvent[]; b: Battle } => {
        const b = joined({ helpers: 7, loop }, ['warrior', 'mage']);
        while (b.round < 3) {
          Object.assign(foe(b), { plan: { kind: 'idle' }, tell: null, charging: null });
          turn(b);
        }
        Object.assign(foe(b), { plan: { kind: 'idle' }, tell: null, charging: null });
        hero(b, 'mage').hp = 0;
        hero(b, 'warrior').hp = 1;
        return { ev: turn(b), b };
      };
      const [story, after] = [third(0), third(1)];
      expect([story, after].map(({ ev }) => all(ev, 'revive').map((e) => e.uid))).toEqual([['mage'], []]);
      for (const { ev, b } of [story, after]) expect([aids(ev), hero(b, 'warrior').hp > 1]).toEqual([['arrows'], true]);
    });

    it('열넷이 넘으면 모두 쓰러졌을 때 한 번만 일으킨다', () => {
      const b = joined({ helpers: 14 }, ['warrior', 'mage']);
      const fell = (): BattleEvent[] => {
        for (const u of living(b, 'ally')) u.hp = 1;
        foe(b).plan = { kind: 'skill', skill: 'needles' };
        return turn(b);
      };
      expect(all(fell(), 'revive').map((e) => e.uid)).toEqual(['warrior', 'mage']);
      expect(fell().at(-1)).toEqual({ t: 'over', result: 'lose' });
    });

    it('용은 처음 달아오른 몸을 한 번 식혀 준다', () => {
      const b = joined({ dragon: true });
      waitFor(b, (u) => u.plan?.kind === 'charge');
      expect(aids(turn(b))).toEqual(['rain']);
      expect(foe(b)).toMatchObject({ form: 1, charging: null });
      waitFor(b, (u) => u.plan?.kind === 'charge');
      expect(aids(turn(b))).not.toContain('rain');
      expect(foe(b).charging).not.toBeNull();
    });
  });

  it('고친 뒤에도 밟을 사람을 미리 알리고, 숨은 사람은 겨누지 않는다', () => {
    const b = meet('bulgasari', ['warrior', 'rogue'], 7, { mended: true });
    for (let i = 0; i < 12; i++) {
      hero(b, 'warrior').status.hide = 9;
      const aimed = foe(b).tell?.text === '짓밟기' ? foe(b).tell!.target : null;
      const trod = all(turn(b), 'mobskill').find((e) => e.skill === 'trample');
      expect(trod?.targets ?? null).toEqual(aimed ? [aimed] : null);
      expect(foe(b).tell?.target).not.toBe('warrior');
    }
  });

  it('호령하는 사람이 있으면 그 사람을 밟겠다고 알린다', () => {
    const b = meet('bulgasari', ['warrior', 'rogue'], 7, { mended: true });
    const aimed = new Set<string | undefined>();
    for (let i = 0; i < 12; i++) {
      hero(b, 'rogue').status.taunt = 9;
      turn(b);
      if (foe(b).tell?.text === '짓밟기') aimed.add(foe(b).tell!.target);
    }
    expect([...aimed]).toEqual(['rogue']);
  });

  it('마지막에는 한 턴에 두 번 움직인다', () => {
    const b = real();
    wound(b, 0.2);
    turn(b);
    foe(b).plan = { kind: 'skill', skill: 'needles' };
    const ev = turn(b);
    expect(skills(ev)).toEqual(['needles']);
    expect(all(ev, 'melee')).toHaveLength(1);
  });
});

it('주인에게서는 달아나지 못한다', () => {
  const b = meet('tusk');
  turn(b, { warrior: does({ kind: 'flee' }) });
  expect(b.over).toBeNull();
});
