import { describe, expect, it } from 'vitest';
import { forecast, has, living } from '../src/core/battle';
import { artsOf, heroUnit, makeHero } from '../src/core/party';
import { ARTS, CLASS_IDS, CLASSES } from '../src/data/classes';
import { COMBOS, comboOf, STANCES, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { Battle, BattleEvent, CharmId, ClassId, ComboId, MobId, Order, Rank, Unit } from '../src/core/types';
import { REST, all, at, calm, cast, damage, does, foe, foes, hero, hit, near, stage, still, sum, turn } from './kit';

const FRONT = 'lostwarrior';
const BACK = 'lostmage';
const guard = does({ kind: 'rest' }, 'guard');

/** 가만히 있는 적 앞에 선 일행 */
function yard(heroes: ClassId[], mobs: MobId[] = [FRONT], o: { seed?: number; charm?: CharmId; rank?: Rank } = {}): Battle {
  const b = stage({
    heroes, mobs, seed: o.seed,
    ready: (h) => {
      // 노리개는 맨 앞사람만 단다
      if (h.cls === heroes[0]) h.charm = o.charm ?? null;
      h.rank = o.rank ?? 0;
    },
  });
  calm(b);
  return b;
}
/** 적이 이 사람을 이만큼의 힘으로 때리게 한다 */
function strikeWith(b: Battle, atk: number, target: ClassId): void {
  Object.assign(foe(b), { atk, plan: { kind: 'skill', skill: 'lostfire', target }, stance: 'normal' });
}

describe('합격기', () => {
  /** 두 사람이 기세를 모두 써서 함께 친다 */
  function join(b: Battle, id: ComboId, by: 0 | 1 = 0, target?: Unit): BattleEvent[] {
    const [u, mate] = [COMBOS[id].pair[by]!, COMBOS[id].pair[1 - by]!];
    b.momentum = 100;
    return turn(b, { [u]: does({ kind: 'combo', combo: id, mate, target: target?.uid }) });
  }
  /** 두 사람의 힘을 더해 자료의 배율을 곱한다. 술사는 마력을 함께 본다 */
  const force = (b: Battle, id: ComboId): number => sum(COMBOS[id].pair.map((c) => hero(b, c)).map((u) => u.atk + (u.row === 1 ? u.maxMp * 0.15 : 0))) * COMBOS[id].blow!.rate;

  it('네 직업의 여섯 짝마다 하나씩 있다', () => {
    const pairs = CLASS_IDS.flatMap((a, i) => CLASS_IDS.slice(i + 1).map((c) => comboOf(a, c).id));
    expect(new Set(pairs)).toEqual(new Set(Object.keys(COMBOS)));
  });

  it('십자베기는 수비와 방어도를 무시한다', () => {
    const b = yard(['warrior', 'rogue']);
    Object.assign(foe(b), { stance: 'guard', def: 5000 });
    expect(near(damage(join(b, 'cross', 0, foe(b)), foe(b))[0]!, force(b, 'cross'))).toBe(true);
  });

  it('명령판의 예상치가 자세까지 셈한 실제 피해와 맞는다', () => {
    for (const id of ['cross', 'flamesword', 'firedance', 'stormcall'] as const) {
      for (const stance of ['normal', 'assault', 'guard'] as const) {
        const b = yard([...COMBOS[id].pair]);
        const u = hero(b, COMBOS[id].pair[0]);
        const o = does({ kind: 'combo', combo: id, mate: COMBOS[id].pair[1], target: foe(b).uid }, stance);
        const guess = forecast(b, u, o)!;
        b.momentum = 100;
        expect(near(sum(damage(turn(b, { [u.uid]: o }), foe(b), 'skill')), guess)).toBe(true);
      }
    }
    const b = yard(['warrior', 'taoist']);
    expect(forecast(b, hero(b, 'warrior'), does({ kind: 'combo', combo: 'bulwark', mate: 'taoist', target: 'warrior' }))).toBeNull();
  });

  it('적이 여럿이면 예상치는 겨눈 적 하나에게 들어가는 몫이다', () => {
    for (const id of ['flamesword', 'firedance', 'stormcall'] as const) {
      const hits: number[] = [];
      let guess = 0;
      for (let seed = 1; seed <= 60; seed++) {
        const b = yard([...COMBOS[id].pair], [FRONT, FRONT, BACK], { seed });
        const o = does({ kind: 'combo', combo: id, mate: COMBOS[id].pair[1], target: foe(b).uid });
        guess = forecast(b, hero(b, COMBOS[id].pair[0]), o)!;
        b.momentum = 100;
        hits.push(sum(damage(turn(b, { [COMBOS[id].pair[0]]: o }), foe(b), 'skill')));
      }
      expect(near(sum(hits) / hits.length, guess), id).toBe(true);
    }
  });

  it('불칼은 뒷줄까지 휩쓸고 화상을 남긴다', () => {
    const b = yard(['warrior', 'mage'], [FRONT, BACK]);
    const ev = join(b, 'flamesword');
    for (const f of foes(b)) {
      expect(near(damage(ev, f, 'skill')[0]!, force(b, 'flamesword') * 1.5)).toBe(true);
      expect(has(f, 'burn')).toBe(true);
    }
  });

  it('적 모두를 치는 합격기는 적이 하나뿐이면 두 배로 몰린다', () => {
    const b = yard(['warrior', 'mage']);
    expect(near(damage(join(b, 'flamesword'), foe(b), 'skill')[0]!, force(b, 'flamesword') * 2)).toBe(true);
  });

  it('철옹성은 모두를 채우고 적힌 턴 동안 덜 다치게 한다', () => {
    const b = yard(['warrior', 'taoist', 'mage']);
    for (const u of living(b, 'ally')) u.hp = 10;
    join(b, 'bulwark');
    const m = hero(b, 'mage');
    expect(m.hp).toBe(10 + Math.round(m.maxHp * COMBOS.bulwark.heals!));
    const { turns } = COMBOS.bulwark.gives!;
    const taken = Array.from({ length: turns + 1 }, () => {
      m.hp = m.maxHp;
      strikeWith(b, 100, 'mage');
      return damage(turn(b), m)[0]!;
    });
    const bare = taken.pop()!;
    for (const t of taken) expect(near(t / bare, STATUSES.ward.takes)).toBe(true);
  });

  it('불꽃놀이는 여덟 번 터지고, 쓰러진 적에게는 터지지 않는다', () => {
    const b = yard(['rogue', 'mage'], [FRONT, FRONT, BACK]);
    foe(b).hp = 1;
    const ev = join(b, 'firedance');
    expect(all(ev, 'damage').filter((e) => e.kind === 'skill')).toHaveLength(8);
    expect(damage(ev, foe(b)).length).toBeLessThanOrEqual(1);
  });

  it('명줄잇기는 쓰러진 사람을 일으킨 다음 씻고 채운다', () => {
    const b = yard(['rogue', 'taoist', 'warrior', 'mage']);
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    w.hp = 0;
    m.status.fear = 3;
    m.mem.named = 2;
    const ev = join(b, 'lifeline');
    expect(at(ev, { t: 'revive', uid: 'warrior' })).toBeLessThan(at(ev, { t: 'heal', uid: 'warrior' }));
    expect(w.hp).toBeGreaterThan(w.maxHp * 0.7);
    expect([has(m, 'fear'), m.mem.named]).toEqual([false, 1]);
  });

  it('천둥기도는 모두를 쇠약하게 하고 모으던 기운을 흩는다', () => {
    const b = yard(['mage', 'taoist'], [FRONT, 'onefoot']);
    foe(b, 1).charging = { skill: 'stomp' };
    const ev = join(b, 'stormcall');
    expect(foes(b).map((f) => has(f, 'curse'))).toEqual([true, true]);
    expect(all(ev, 'interrupt').map((e) => e.uid)).toEqual([foe(b, 1).uid]);
  });

  it.each(Object.keys(COMBOS) as ComboId[])('%s는 짝 가운데 누가 불러도 힘이 같다', (id) => {
    const score = (by: 0 | 1): number => {
      const b = yard(COMBOS[id].pair);
      for (const u of living(b, 'ally')) u.hp = 10;
      const ev = join(b, id, by, foe(b));
      return sum(damage(ev, foe(b))) + sum(all(ev, 'heal').map((e) => e.amount));
    };
    expect(near(score(0), score(1), 0.12)).toBe(true);
  });

  it('두 사람의 차례와 기세를 모두 쓴다', () => {
    const b = yard(['warrior', 'rogue']);
    b.momentum = 100;
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), rogue: hit(foe(b)) });
    expect(all(ev, 'act').map((e) => e.uid)).toEqual(['warrior']);
    expect(all(ev, 'momentum')[0]).toEqual({ t: 'momentum', value: 0 });
    expect(b.momentum).toBeLessThan(10);
  });

  it('기세가 모자라면 혼자 치고 짝은 제 할 일을 한다', () => {
    const b = yard(['warrior', 'rogue']);
    b.momentum = 99;
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), rogue: hit(foe(b)) });
    expect(all(ev, 'combo')).toEqual([]);
    expect(all(ev, 'melee').map((e) => e.uid).sort()).toEqual(['rogue', 'warrior']);
  });

  it('서로를 짝으로 골라도 한 번은 나간다', () => {
    const b = yard(['warrior', 'rogue']);
    b.momentum = 100;
    const ev = turn(b, {
      warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }),
      rogue: does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: foe(b).uid }),
    });
    expect(all(ev, 'combo')).toHaveLength(1);
  });

  it('둘이 따로 합격기를 고르면 먼저 선 사람 것만 나가고 나머지는 제 손으로 친다', () => {
    const b = yard(['warrior', 'rogue', 'mage', 'taoist']);
    b.momentum = 100;
    const ev = turn(b, {
      warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }),
      mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }),
    });
    expect(all(ev, 'combo').map((e) => e.combo)).toEqual(['cross']);
    expect(all(ev, 'melee').map((e) => e.uid)).toContain('mage');
  });

  it('어느 자세로 골라도 선공하는 적보다 먼저 나간다', () => {
    for (const stance of STANCE_IDS) {
      for (let seed = 1; seed <= 30; seed++) {
        const b = yard(['warrior', 'rogue'], ['lostrogue', 'lostrogue'], { seed });
        hero(b, 'warrior').hp = 1;
        for (const f of foes(b)) Object.assign(f, { atk: 300, stance: 'first', plan: { kind: 'attack' } });
        b.momentum = 100;
        const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }, stance) });
        expect(all(ev, 'combo'), stance).toHaveLength(1);
      }
    }
  });

  it('칠 상대가 없어 합격기를 거두면 짝은 제 할 일을 한다', () => {
    const b = yard(['warrior', 'rogue']);
    foe(b).status.under = 2;
    b.momentum = 100;
    Object.assign(hero(b, 'rogue'), { mp: 0 });
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) });
    expect(all(ev, 'act').map((e) => e.uid)).toEqual(['warrior', 'rogue']);
  });

  it('칠 상대가 모두 물속에 있으면 기세를 버리지 않는다', () => {
    const b = yard(['warrior', 'rogue']);
    foe(b).status.under = 2;
    join(b, 'cross', 0, foe(b));
    expect(b.momentum).toBe(100);
  });
});

describe('기세', () => {
  it('때리고 맞을 때마다 차고, 수비로 받으면 더 찬다', () => {
    const gained = (order: Order, atk: number): number => {
      const b = yard(['warrior']);
      if (atk > 0) strikeWith(b, atk, 'warrior');
      turn(b, { warrior: order });
      return b.momentum;
    };
    expect(gained(hit(foe(yard(['warrior']))), 0)).toBeGreaterThan(0);
    expect(gained(REST, 50)).toBeGreaterThan(0);
    expect(gained(guard, 50)).toBeGreaterThan(gained(REST, 50));
  });

  it('100을 넘지 않는다', () => {
    const b = yard(['warrior']);
    b.momentum = 99.5;
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(b.momentum).toBe(100);
    expect(all(ev, 'momentum').map((e) => e.value)).toEqual([100]);
  });
});

describe('노리개', () => {
  it('부러진 엄니는 수비나 반격으로 받은 피해의 80%를 되돌려 준다', () => {
    const returned = (order: Order): number[] => {
      const b = yard(['warrior'], [FRONT], { charm: 'tusk' });
      strikeWith(b, 200, 'warrior');
      const ev = turn(b, { warrior: order });
      const taken = damage(ev, hero(b, 'warrior'))[0]!;
      return damage(ev, foe(b)).map((x) => Math.round((x / taken) * 10) / 10);
    };
    expect(returned(guard)).toEqual([0.8]);
    expect(returned(does({ kind: 'rest' }, 'counter'))[0]).toBe(0.8);
    expect(returned(REST)).toEqual([]);
  });

  it('서생원의 갓은 쓰러질 공격을 한 번만 피하게 한다', () => {
    const b = yard(['warrior', 'taoist'], [FRONT], { charm: 'gat' });
    const u = hero(b, 'warrior');
    const { hp } = u;
    strikeWith(b, 99999, 'warrior');
    turn(b);
    expect(u.hp).toBe(hp);
    strikeWith(b, 99999, 'warrior');
    turn(b);
    expect(u.hp).toBe(0);
  });

  it('여우구슬을 달면 홀리지 않고 기술이 25% 세진다', () => {
    const h = makeHero('mage', 'mage', 20);
    const plain = heroUnit(h).power;
    expect(heroUnit({ ...h, charm: 'foxbead' }).power).toBe(plain + 25);
    let charmed = 0;
    for (let seed = 1; seed <= 30; seed++) {
      const b = yard(['mage'], [FRONT], { seed, charm: 'foxbead' });
      foe(b).plan = { kind: 'skill', skill: 'charm' };
      charmed += all(turn(b), 'status').filter((e) => e.status === 'charm').length;
    }
    expect(charmed).toBe(0);
  });

  it('겨울잠 이불을 쓰면 숨은 채 시작해 첫 공격이 숨은 만큼 세다', () => {
    const b = yard(['warrior'], [FRONT], { charm: 'gamtu' });
    const u = hero(b, 'warrior');
    expect(has(u, 'hide')).toBe(true);
    expect(near(damage(turn(b, { warrior: hit(foe(b)) }), foe(b))[0]! / u.atk, STATUSES.hide.by)).toBe(true);
  });

  it('저승 노잣돈을 쥐면 턴이 끝날 때 한 번 되돌아온다', () => {
    const b = yard(['warrior', 'taoist'], [FRONT], { charm: 'deathcoin' });
    const u = hero(b, 'warrior');
    strikeWith(b, 99999, 'warrior');
    expect(all(turn(b), 'revive')).toEqual([{ t: 'revive', uid: 'warrior', hp: Math.round(u.maxHp * 0.3) }]);
    strikeWith(b, 99999, 'warrior');
    expect(all(turn(b), 'revive')).toEqual([]);
  });

  it('혼자여도 노잣돈이 있으면 싸움이 끝나지 않는다', () => {
    const b = yard(['warrior'], [FRONT], { charm: 'deathcoin' });
    strikeWith(b, 99999, 'warrior');
    turn(b);
    expect(b.over).toBeNull();
  });

  it('여의주 조각은 기세를 1.4배 빨리 채운다', () => {
    const gained = (charm?: CharmId): number => {
      const b = yard(['warrior', 'mage'], [FRONT], { charm });
      turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
      return b.momentum;
    };
    expect(gained('pearl') / gained()).toBeCloseTo(1.4);
  });

  it('불가살이 비늘은 받는 피해를 15% 줄인다', () => {
    const taken = (charm?: CharmId): number => {
      const b = yard(['warrior'], [FRONT], { charm });
      strikeWith(b, 300, 'warrior');
      return damage(turn(b), hero(b, 'warrior'))[0]!;
    };
    expect(taken('ironscale') / taken()).toBeCloseTo(0.85, 1);
  });
});

describe('승급의 재주', () => {
  it('승급한 만큼 차례대로 몸에 밴다', () => {
    for (const cls of CLASS_IDS) for (const rank of [0, 1, 2] as const) expect(artsOf({ cls, rank }, [])).toEqual(CLASSES[cls].ranks.slice(0, rank).map(([first]) => first.art));
  });

  it('굳은살은 수비로 받는 피해만 더 줄인다', () => {
    const taken = (rank: Rank, order: Order): number => {
      const b = yard(['warrior'], [FRONT], { rank });
      strikeWith(b, 300, 'warrior');
      return damage(turn(b, { warrior: order }), hero(b, 'warrior'))[0]!;
    };
    expect(near(taken(1, guard) / taken(0, guard), 1 - ARTS.callus.eases.by / STANCES.guard.take, 0.02)).toBe(true);
    expect(taken(1, REST)).toBe(taken(0, REST));
  });

  it('불굴은 쓰러질 피해를 한 번만 체력 1로 버틴다', () => {
    const b = yard(['warrior', 'taoist'], [FRONT], { rank: 2 });
    const u = hero(b, 'warrior');
    const seen = [0, 1].map(() => {
      strikeWith(b, 99999, 'warrior');
      return all(turn(b), 'damage').find((e) => e.uid === 'warrior')!.hp;
    });
    expect(seen).toEqual([1, 0]);
    expect(u.hp).toBe(0);
  });

  it('체력이 1만 남은 채 버티면 깎인 것이 없으므로, 0을 띄우지 않고 막은 것으로 알린다', () => {
    const b = yard(['warrior', 'taoist'], [FRONT], { rank: 2 });
    const u = hero(b, 'warrior');
    u.hp = 1;
    strikeWith(b, 99999, 'warrior');
    const ev = turn(b);
    expect([damage(ev, u), all(ev, 'block').map((e) => e.uid)]).toEqual([[], ['warrior']]);
    expect(u.hp).toBeGreaterThan(0);
  });

  it('날랜 발은 첫 턴에 선공하는 적보다도 먼저 움직인다', () => {
    const first = (rank: Rank): string => {
      const b = yard(['rogue'], [FRONT], { rank });
      hero(b, 'rogue').spd = 1;
      Object.assign(foe(b), { spd: 50, stance: 'first', plan: { kind: 'attack' } });
      return all(turn(b, { rogue: hit(foe(b)) }), 'act')[0]!.uid;
    };
    expect(first(1)).toBe('rogue');
    expect(first(0)).not.toBe('rogue');
  });

  it('급소 눈썰미는 치명타를 더 세게 만든다', () => {
    const crit = (rank: Rank): number => {
      const b = yard(['rogue'], [FRONT], { rank });
      const u = hero(b, 'rogue');
      return damage(turn(b, { rogue: cast(u, 'vital', foe(b)) }), foe(b))[0]! / u.atk;
    };
    expect(near(crit(2) / crit(1), ARTS.keeneye.by / 1.5)).toBe(true);
  });

  it('마력 순환은 턴마다 마력을 더 돌려준다', () => {
    const back = (rank: Rank): number => {
      const b = yard(['mage'], [FRONT], { rank });
      const u = hero(b, 'mage');
      u.mp = 0;
      strikeWith(b, 1, 'mage');
      turn(b, { mage: hit(foe(b)) });
      return u.mp / u.maxMp;
    };
    expect(back(1) - back(0)).toBeCloseTo(ARTS.manaflow.by, 2);
  });

  it('불씨는 불 기술에만 화상을 남긴다', () => {
    const burnt = (skill: 'fire' | 'thunder', rank: Rank): boolean => {
      const b = yard(['mage'], [FRONT], { rank });
      return damage(turn(b, { mage: cast(hero(b, 'mage'), skill, foe(b)) }), foe(b), 'burn').length > 0;
    };
    expect([burnt('fire', 2), burnt('thunder', 2), burnt('fire', 1)]).toEqual([true, false, false]);
  });

  it('온정은 회복을 늘린다', () => {
    const healed = (rank: Rank): number => {
      const b = yard(['taoist', 'warrior'], [FRONT], { rank });
      hero(b, 'warrior').hp = 1;
      return all(turn(b, { taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'warrior')) }), 'heal')[0]!.amount;
    };
    expect(healed(1) / healed(0)).toBeCloseTo(1 + ARTS.warmth.by, 2);
  });

  it('보살핌은 턴이 끝날 때 가장 다친 한 사람을 고친다', () => {
    const b = yard(['taoist', 'warrior', 'mage'], [FRONT], { rank: 2 });
    Object.assign(hero(b, 'mage'), { hp: 50 });
    Object.assign(hero(b, 'warrior'), { hp: hero(b, 'warrior').maxHp - 5 });
    expect(all(still(b), 'heal')).toMatchObject([{ uid: 'mage', amount: Math.round(hero(b, 'mage').maxHp * ARTS.care.by) }]);
  });
});
