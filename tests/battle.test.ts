import { describe, expect, it } from 'vitest';
import { blockedBy, forecast, living, resolveRound, startBattle, unitOf } from '../src/core/battle';
import { chooseOrder } from '../src/core/ai';
import { makeHero } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import type { Battle, BattleEvent, ClassId, Command, MobId, Order, StanceId, Unit } from '../src/core/types';

const bag = () => ({ meat: 2, wine: 2, acorn: 0 });

function setup(classes: ClassId[], mobs: MobId[], level = 9, seed = 7, boss = false): Battle {
  return startBattle({ rng: makeRng(seed), floor: 'meadow', heroes: classes.map((c) => makeHero(c, c, level)), mobs, bag: bag(), boss });
}
const order = (cmd: Command, stance: StanceId = 'normal'): Order => ({ stance, cmd });
const rest = order({ kind: 'rest' }, 'normal');
const ally = (b: Battle, uid: string): Unit => unitOf(b, uid);
const foe = (b: Battle, i = 0): Unit => b.units.filter((u) => u.side === 'enemy')[i]!;
/** 적을 허수아비로 만들어 기술 효과만 본다 */
function dummy(b: Battle, hp = 100000): void {
  for (const u of living(b, 'enemy')) Object.assign(u, { hp, maxHp: hp, atk: 0, evade: 0, stance: 'normal', plan: { kind: 'attack' }, def: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0 });
}
const dealt = (ev: BattleEvent[], uid: string): number[] => ev.flatMap((e) => (e.t === 'damage' && e.uid === uid ? [e.amount] : []));

describe('체력을 깎아 치는 기술', () => {
  it('건곤일척은 현재 체력만큼 때리고 체력 66%를 쓴다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b);
    const u = ally(b, 'warrior');
    const hp = u.hp;
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'taegeuk', target: foe(b).uid }) });
    const [hit] = dealt(ev, foe(b).uid);
    expect(hit! / hp).toBeGreaterThan(0.92);
    expect(hit! / hp).toBeLessThan(1.08 * 1.18);
    const cost = ev.find((e) => e.t === 'damage' && e.kind === 'cost');
    expect(cost).toMatchObject({ uid: 'warrior', hp: Math.round(hp * (1 - 0.66)) });
  });

  it('체력이 적으면 건곤일척도 약해진다', () => {
    const power = (ratio: number): number => {
      const b = setup(['warrior'], ['rat']);
      dummy(b);
      const u = ally(b, 'warrior');
      u.hp = Math.round(u.maxHp * ratio);
      return dealt(resolveRound(b, { warrior: order({ kind: 'skill', skill: 'taegeuk', target: foe(b).uid }) }), foe(b).uid)[0]!;
    };
    expect(power(0.5)).toBeLessThan(power(1) * 0.6);
  });

  it('동귀어진은 체력 10을 남기고 두 배로 때린다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b);
    const u = ally(b, 'warrior');
    const hp = u.hp;
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'last', target: foe(b).uid }) });
    expect(ev.find((e) => e.t === 'damage' && e.kind === 'cost')).toMatchObject({ hp: 10 });
    expect(dealt(ev, foe(b).uid)[0]! / hp).toBeGreaterThan(1.85);
  });

  it('회심검무는 체력 절반과 마력 전부를 쓰고 둘을 합친 만큼 벤다', () => {
    const b = setup(['rogue'], ['rat']);
    dummy(b);
    const u = ally(b, 'rogue');
    const sum = u.hp + u.mp;
    const ev = resolveRound(b, { rogue: order({ kind: 'skill', skill: 'dance', target: foe(b).uid }) });
    expect(dealt(ev, foe(b).uid)[0]! / sum).toBeGreaterThan(0.92);
    expect(ev.find((e) => e.t === 'mp')).toMatchObject({ mp: 0 });
  });
});

describe('줄과 자세', () => {
  it('앞줄이 살아 있으면 근접 공격은 뒷줄에 닿지 않는다', () => {
    const b = setup(['warrior'], ['rat', 'bat']);
    dummy(b);
    const back = b.units.find((u) => u.mob === 'bat')!;
    const ev = resolveRound(b, { warrior: order({ kind: 'attack', target: back.uid }) });
    expect(dealt(ev, back.uid)).toHaveLength(0);
    expect(dealt(ev, b.units.find((u) => u.mob === 'rat')!.uid)).toHaveLength(1);
  });

  it('월영보는 뒷줄까지 닿는다', () => {
    const b = setup(['rogue'], ['rat', 'bat']);
    dummy(b);
    const back = b.units.find((u) => u.mob === 'bat')!;
    expect(dealt(resolveRound(b, { rogue: order({ kind: 'skill', skill: 'backstab', target: back.uid }) }), back.uid)).toHaveLength(1);
  });

  it('어검술은 뒷줄까지 꿰뚫는다', () => {
    const b = setup(['warrior'], ['rat', 'bat']);
    dummy(b);
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'pierce', target: foe(b).uid }) });
    const [front, back] = [dealt(ev, foe(b, 0).uid)[0]!, dealt(ev, foe(b, 1).uid)[0]!];
    expect(back).toBeGreaterThan(0);
    expect(front).toBeGreaterThan(back);
  });

  it('맹공은 더 때리고 수비는 덜 맞는다', () => {
    const swing = (stance: StanceId): number => {
      const b = setup(['warrior'], ['rat']);
      dummy(b);
      return dealt(resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }, stance) }), foe(b).uid)[0]!;
    };
    expect(swing('assault')).toBeGreaterThan(swing('guard') * 1.5);
    const taken = (stance: StanceId): number => {
      const b = setup(['warrior'], ['rat']);
      dummy(b);
      Object.assign(foe(b), { atk: 200, crit: 0 });
      ally(b, 'warrior').evade = 0;
      return dealt(resolveRound(b, { warrior: order({ kind: 'rest' }, stance) }), 'warrior')[0]!;
    };
    expect(taken('guard')).toBeLessThan(taken('assault') * 0.5);
  });

  it('반격 자세는 맞은 만큼 되받아친다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b);
    foe(b).atk = 10;
    ally(b, 'warrior').evade = 0;
    const ev = resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }, 'counter') });
    expect(ev.some((e) => e.t === 'melee' && e.counter && e.uid === 'warrior')).toBe(true);
    expect(dealt(ev, foe(b).uid)).toHaveLength(1);
  });

  it('반격 자세인 적은 기본 공격만 되받아치고 기술에는 반격하지 못한다', () => {
    const counters = (cmd: (target: string) => Command): number => {
      const b = setup(['warrior'], ['snake']);
      dummy(b);
      foe(b).stance = 'counter';
      return resolveRound(b, { warrior: order(cmd(foe(b).uid)) }).filter((e) => e.t === 'melee' && e.counter).length;
    };
    expect(counters((target) => ({ kind: 'attack', target }))).toBe(1);
    expect(counters((target) => ({ kind: 'skill', skill: 'taegeuk', target }))).toBe(0);
  });

  it('뒤를 잡힌 적은 첫 턴에 반격 자세를 잡지 못한다', () => {
    const stances = (ambush: boolean): Set<StanceId> => {
      const seen = new Set<StanceId>();
      for (let seed = 1; seed <= 60; seed++) seen.add(foe(startBattle({ rng: makeRng(seed), floor: 'ratden', heroes: [makeHero('warrior', 'warrior', 9)], mobs: ['snake'], bag: bag(), ambush })).stance);
      return seen;
    };
    expect(stances(false)).toContain('counter');
    expect(stances(true)).not.toContain('counter');
  });
});

describe('상태와 보조', () => {
  it('투명 상태의 첫 공격은 세 배이고 바로 드러난다', () => {
    const b = setup(['rogue'], ['rat']);
    dummy(b);
    const plain = dealt(resolveRound(b, { rogue: order({ kind: 'attack', target: foe(b).uid }) }), foe(b).uid)[0]!;
    resolveRound(b, { rogue: order({ kind: 'skill', skill: 'hide' }) });
    const ev = resolveRound(b, { rogue: order({ kind: 'attack', target: foe(b).uid }) });
    expect(dealt(ev, foe(b).uid)[0]! / plain).toBeGreaterThan(2.5);
    expect(ally(b, 'rogue').status.hide).toBeUndefined();
  });

  it('투명한 사람은 한 명을 노리는 공격은 피하지만 여럿을 때리는 기술에는 맞는다', () => {
    const targets = (skill: 'liver' | 'sweep'): string[] => {
      const b = setup(['rogue', 'warrior'], ['gumiho'], 12, 3, true);
      Object.assign(foe(b), { form: 0, plan: { kind: 'skill', skill }, stance: 'normal' });
      ally(b, 'rogue').status.hide = 3;
      return resolveRound(b, { rogue: rest, warrior: rest }).flatMap((e) => (e.t === 'mobskill' ? e.targets : []));
    };
    expect(targets('liver')).toEqual(['warrior']);
    expect(targets('sweep').sort()).toEqual(['rogue', 'warrior']);
  });

  it('도적은 투명을 살리지 못하는 기술로 투명을 날리지 않는다', () => {
    for (let seed = 1; seed <= 40; seed++) {
      const b = setup(['rogue'], ['fox', 'firefox'], 12, seed);
      dummy(b);
      ally(b, 'rogue').status.hide = 3;
      const { cmd } = chooseOrder(b, ally(b, 'rogue'));
      expect(cmd.kind === 'attack' || (cmd.kind === 'skill' && cmd.skill === 'backstab'), JSON.stringify(cmd)).toBe(true);
    }
  });

  it('마력이 들지 않는 운기는 숙련될수록 체력을 덜 쓴다', () => {
    const cost = (lv: number): number => {
      const b = setup(['mage'], ['rat']);
      dummy(b);
      const u = ally(b, 'mage');
      u.mp = 0;
      u.mastery.mana = { lv, tries: -99 };
      const hp = u.hp;
      const ev = resolveRound(b, { mage: order({ kind: 'skill', skill: 'mana' }) });
      return ev.flatMap((e) => (e.t === 'damage' && e.kind === 'cost' ? [e.amount / hp] : []))[0]!;
    };
    expect(cost(1)).toBeCloseTo(0.4, 1);
    expect(cost(4)).toBeLessThan(0.3);
  });

  it('쇠약부를 건 적은 30% 더 아프게 맞는다', () => {
    const b = setup(['warrior', 'taoist'], ['rat']);
    dummy(b);
    const before = dealt(resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }), taoist: rest }), foe(b).uid)[0]!;
    resolveRound(b, { warrior: rest, taoist: order({ kind: 'skill', skill: 'curse', target: foe(b).uid }) });
    const after = dealt(resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }), taoist: rest }), foe(b).uid)[0]!;
    expect(after / before).toBeGreaterThan(1.1);
  });

  it('금강불괴를 건 턴에는 아무도 다치지 않고 다음 턴에는 풀린다', () => {
    const b = setup(['taoist', 'warrior'], ['rat', 'rat']);
    dummy(b);
    for (const f of living(b, 'enemy')) f.atk = 500;
    const ev = resolveRound(b, { taoist: order({ kind: 'skill', skill: 'vajra' }), warrior: rest });
    expect(dealt(ev, 'taoist').concat(dealt(ev, 'warrior'))).toHaveLength(0);
    expect(ev.some((e) => e.t === 'block')).toBe(true);
    expect(ally(b, 'taoist').status.vajra).toBeUndefined();
  });

  it('마비는 기를 모으는 보스를 끊는다', () => {
    const b = setup(['mage'], ['gumiho'], 12, 3, true);
    const boss = foe(b);
    Object.assign(boss, { form: 1, charging: 'foxstorm', plan: { kind: 'skill', skill: 'foxstorm' }, spd: 1 });
    const ev = resolveRound(b, { mage: order({ kind: 'skill', skill: 'shock', target: boss.uid }, 'first') });
    expect(ev.some((e) => e.t === 'mobskill' && e.skill === 'foxstorm')).toBe(false);
    expect(boss.charging).toBeNull();
  });

  it('흡기공은 약해진 적만 빨아들이고 체력을 최대치 위로 불린다', () => {
    const b = setup(['rogue'], ['rat', 'rat']);
    dummy(b, 100);
    const u = ally(b, 'rogue');
    expect(blockedBy(b, u, 'drain')).not.toBeNull();
    foe(b).hp = 30;
    expect(blockedBy(b, u, 'drain')).toBeNull();
    resolveRound(b, { rogue: order({ kind: 'skill', skill: 'drain', target: foe(b).uid }) });
    expect(foe(b).hp).toBe(0);
    expect(u.hp).toBeGreaterThan(u.maxHp);
    expect(u.hp).toBeLessThanOrEqual(u.maxHp * 2);
  });

  it('흡기공이 막힌 까닭을 구미호와 멀쩡한 적으로 나누어 알려 준다', () => {
    const boss = setup(['rogue'], ['gumiho'], 12, 3, true);
    foe(boss).hp = 10;
    expect(blockedBy(boss, ally(boss, 'rogue'), 'drain')).toMatch(/구미호/);
    const b = setup(['rogue'], ['rat']);
    expect(blockedBy(b, ally(b, 'rogue'), 'drain')).toMatch(/약해진 적/);
  });
});

describe('명령판의 예상치', () => {
  /** 예상치와 실제로 준 피해의 합을 함께 돌려준다. 숙련이 오르면 그만큼 더 세지므로 오르지 않은 시드만 쓴다 */
  function compare(cls: ClassId, cmd: (target: string) => Command, stance: StanceId = 'normal', before?: (b: Battle, u: Unit) => void): { expected: number; actual: number } {
    for (let seed = 1; seed < 60; seed++) {
      const b = setup([cls], ['rat'], 9, seed);
      dummy(b);
      const u = ally(b, cls);
      before?.(b, u);
      const o = order(cmd(foe(b).uid), stance);
      const expected = forecast(b, u, o)!;
      const ev = resolveRound(b, { [cls]: o });
      if (ev.some((e) => e.t === 'mastery')) continue;
      return { expected, actual: dealt(ev, foe(b).uid).reduce((s, x) => s + x, 0) };
    }
    throw new Error('알맞은 시드가 없습니다');
  }
  const close = (r: { expected: number; actual: number }): void => {
    expect(r.actual / r.expected).toBeGreaterThan(0.92);
    expect(r.actual / r.expected).toBeLessThan(1.08);
  };

  it('기본 공격과 피해 기술은 운(±7%) 안에서 들어맞는다', () => {
    close(compare('warrior', (target) => ({ kind: 'attack', target })));
    close(compare('warrior', (target) => ({ kind: 'attack', target }), 'assault'));
    close(compare('warrior', (target) => ({ kind: 'attack', target }), 'normal', (_, u) => (u.status.double = 3)));
    for (const [cls, skill] of [['warrior', 'taegeuk'], ['warrior', 'pierce'], ['warrior', 'last'], ['rogue', 'backstab'], ['rogue', 'dance'], ['mage', 'fire'], ['mage', 'hell']] as const) close(compare(cls, (target) => ({ kind: 'skill', skill, target })));
  });

  it('투명과 쇠약까지 셈에 넣는다', () => {
    close(compare('rogue', (target) => ({ kind: 'attack', target }), 'normal', (_, u) => (u.status.hide = 3)));
    close(compare('mage', (target) => ({ kind: 'skill', skill: 'fire', target }), 'normal', (b) => (foe(b).status.curse = 4)));
  });

  it('반격 자세에서는 되받아치는 한 번의 피해를 보여 준다', () => {
    close(compare('warrior', (target) => ({ kind: 'attack', target }), 'counter', (b, u) => {
      foe(b).atk = 10;
      u.evade = 0;
    }));
  });

  it('피해도 회복도 없는 명령에는 예상치가 없다', () => {
    const b = setup(['taoist'], ['rat']);
    const u = ally(b, 'taoist');
    for (const cmd of [{ kind: 'rest' }, { kind: 'flee' }, { kind: 'skill', skill: 'curse', target: foe(b).uid }] as Command[]) expect(forecast(b, u, order(cmd))).toBeNull();
    expect(forecast(b, u, order({ kind: 'skill', skill: 'heal', target: 'taoist' }))).toBeGreaterThan(100);
  });
});

describe('여러 바퀴', () => {
  const meet = (mob: MobId, loop: number): Battle => startBattle({ rng: makeRng(5), floor: 'foxden', heroes: [makeHero('taoist', 'taoist', 12)], mobs: [mob], bag: bag(), boss: mob === 'gumiho', loop });

  it('두 바퀴째의 가장 약한 몹도 첫 바퀴 마지막 사냥터의 몹보다 세다', () => {
    const [weak, strong] = [foe(meet('squirrel', 1)), foe(meet('fox', 0))];
    expect(weak.maxHp).toBeGreaterThan(strong.maxHp);
    expect(weak.atk).toBeGreaterThan(strong.atk);
  });

  it('구미호와 불려 온 여우도 바퀴만큼 세진다', () => {
    const b = meet('gumiho', 1);
    expect(foe(b).maxHp).toBeGreaterThan(foe(meet('gumiho', 0)).maxHp * 1.5);
    foe(b).plan = { kind: 'skill', skill: 'callfox' };
    const joined = resolveRound(b, { taoist: rest }).flatMap((e) => (e.t === 'join' && e.unit.mob === 'fox' ? [e.unit] : []))[0]!;
    const { maxHp, atk, def } = foe(meet('fox', 1));
    expect(joined).toMatchObject({ maxHp, atk, def });
  });
});

describe('성장과 진행', () => {
  it('적을 쓰러뜨린 즉시 레벨이 오르고 체력과 마력이 가득 찬다', () => {
    const b = setup(['warrior'], ['rat', 'rat'], 5);
    dummy(b, 1);
    const u = ally(b, 'warrior');
    Object.assign(u, { exp: 95, hp: 20 });
    const ev = resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }) });
    expect(ev.some((e) => e.t === 'level' && e.level === 6)).toBe(true);
    expect(u.hp).toBe(u.maxHp);
  });

  it('이미 쓰러진 적을 골랐으면 다른 적을 친다', () => {
    const b = setup(['warrior', 'rogue'], ['rat', 'rat']);
    dummy(b, 1);
    const first = foe(b).uid;
    resolveRound(b, { warrior: order({ kind: 'attack', target: first }), rogue: order({ kind: 'attack', target: first }) });
    expect(b.over).toBe('win');
  });

  it('같은 시드와 같은 명령이면 결과가 같다', () => {
    const play = (): string => {
      const b = setup(['warrior', 'taoist', 'mage', 'rogue'], ['fox', 'fox', 'firefox'], 9, 42);
      const all: BattleEvent[] = [];
      for (let i = 0; i < 40 && !b.over; i++) all.push(...resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, chooseOrder(b, u)]))));
      expect(b.over).not.toBeNull();
      return JSON.stringify(all);
    };
    expect(play()).toBe(play());
  });

  it('전투 상태는 JSON으로 저장했다가 이어서 할 수 있다', () => {
    const run = (split: boolean): string => {
      let b = setup(['warrior', 'taoist'], ['rat', 'snake'], 7, 11);
      for (let i = 0; i < 30 && !b.over; i++) {
        if (split) b = JSON.parse(JSON.stringify(b)) as Battle;
        resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, chooseOrder(b, u)])));
      }
      return JSON.stringify(b);
    };
    expect(run(true)).toBe(run(false));
  });

  it('명령이 빠진 아군이 있으면 알려 준다', () => {
    const b = setup(['warrior', 'mage'], ['rat']);
    expect(() => resolveRound(b, { warrior: rest })).toThrow(/명령이 빠졌습니다/);
  });
});
