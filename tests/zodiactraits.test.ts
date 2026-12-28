import { describe, expect, it } from 'vitest';
import { aimable, BUDDY, canAct, feedable, forecast, has, lineOf, living, reachable } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, ComboId, DenMob, MobId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { BOND, followable, helpsOf, NURSE } from '../src/data/buddies';
import { ZODIAC } from '../src/data/dens/zodiac';
import { COMBO_IDS, COMBOS, MOB_SKILLS, SKILL_IDS, SKILLS, STANCES } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { readNature, thwarted } from '../src/ui/advice';
import { PARTY, REST, all, at, blow, calm, cast, damage, does, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, marks, near, pit, prey, quick, said, stage, still, sum, tough, traitIn, turn, until, used, will } from './kit';

// 연 날리는 언덕과 긴 대청마루의 몹의 성질

describe('줄 당기기', () => {
  const { by } = TRAITS.tug;
  const sky = (seed = 7, heroes: ClassId[] = PARTY): Battle => hardy(tough(stage({ heroes, mobs: ['stingkite', 'dragonlet'], seed })));
  const idle = (stance: StanceId): Order => does({ kind: 'rest' }, stance);

  it('맹공 자세인 사람마다 더 아프게 맞고, 다른 자세는 세지 않는다', () => {
    const b = sky();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const base = blow(b, w, u);
    const others = [hero(b, 'rogue'), hero(b, 'mage'), hero(b, 'taoist')];
    others.forEach((x, i) => {
      x.stance = 'assault';
      expect(blow(b, w, u) / base, `${i + 1}명`).toBeCloseTo(1 + by * (i + 1));
    });
    for (const s of ['normal', 'guard', 'first', 'counter'] as const) {
      for (const x of others) x.stance = s;
      expect(blow(b, w, u) / base, s).toBeCloseTo(1);
    }
  });

  it('치는 사람의 맹공도 한 사람으로 친다', () => {
    const b = sky();
    const [w, kite, dragon] = [hero(b, 'warrior'), foe(b), foe(b, 1)];
    Object.assign(dragon.mem, { hic: 0 });
    const lift = (u: Unit): number => blow(b, w, u, 'assault') / blow(b, w, u, 'normal');
    expect(lift(kite) / lift(dragon)).toBeCloseTo(1 + by);
  });

  /** 같은 씨앗으로 두 번 치러, 자세만 다를 때의 피해를 견준다 */
  const gain = (seed: number, go: (b: Battle, pose: StanceId) => BattleEvent[]): number => {
    const [on, off] = (['assault', 'normal'] as const).map((pose) => {
      const b = sky(seed);
      b.momentum = 100;
      return sum(damage(go(b, pose), foe(b)));
    });
    return on! / off!;
  };

  it('치지 않고 쉬는 사람의 맹공도 세고, 기본 공격과 기술과 합격기에 모두 듣는다', () => {
    const ways: [string, (b: Battle, pose: StanceId) => BattleEvent[]][] = [
      ['기본 공격', (b, pose) => still(b, { warrior: hit(foe(b)), taoist: idle(pose) })],
      ['연타', (b, pose) => still(b, { warrior: cast(hero(b, 'warrior'), 'double', foe(b)), taoist: idle(pose) })],
      ['벼락', (b, pose) => still(b, { mage: cast(hero(b, 'mage'), 'thunder'), taoist: idle(pose) })],
      ['십자베기', (b, pose) => still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }), taoist: idle(pose) })],
    ];
    for (const [name, go] of ways) for (const seed of [7, 8, 9]) expect(near(gain(seed, go), 1 + by, 0.02), `${name} ${seed}`).toBe(true);
  });

  it('별똥별은 떨어지는 턴의 자세를 센다', () => {
    const fallen = (b: Battle, orders: [Order, Order]): BattleEvent[] => {
      still(b, { mage: cast(hero(b, 'mage'), 'meteor'), taoist: orders[0] });
      return still(b, { taoist: orders[1] });
    };
    for (const seed of [7, 8, 9]) {
      expect(near(gain(seed, (b, pose) => fallen(b, [REST, idle(pose)])), 1 + by, 0.02)).toBe(true);
      expect(near(gain(seed, (b, pose) => fallen(b, [idle(pose), REST])), 1, 0.02)).toBe(true);
    }
  });

  it('별똥별이 떨어질 때 부른 사람이 맹공 자세로 서 있으면 그 사람도 센다', () => {
    const go = (b: Battle, pose: StanceId): BattleEvent[] => {
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return still(b, { mage: idle(pose) });
    };
    expect(near(gain(7, go), 1 + by, 0.02)).toBe(true);
  });

  it('되받아칠 때도 곁의 맹공을 센다', () => {
    const go = (b: Battle, pose: StanceId): BattleEvent[] => {
      freeze(b);
      foe(b).plan = { kind: 'attack', target: 'warrior' };
      return turn(b, { warrior: hit(foe(b), 'counter'), rogue: idle(pose), mage: idle(pose) });
    };
    for (const seed of [7, 8, 9]) expect(near(gain(seed, go), 1 + 2 * by, 0.02), `${seed}`).toBe(true);
  });

  it('맹공이던 사람이 먼저 쓰러지면 그 몫이 빠진다', () => {
    for (const seed of [7, 8, 9]) {
      const b = sky(seed);
      const [kite, killer, w] = [foe(b), foe(b, 1), hero(b, 'warrior')];
      freeze(b);
      const plain = blow(b, w, kite) * (w.atk / 1_000);
      quick(Object.assign(will(killer, 'foxstorm'), { atk: 500 }));
      for (const x of ['rogue', 'mage', 'taoist'] as const) frail(hero(b, x));
      const ev = turn(b, { warrior: hit(kite), rogue: idle('assault'), mage: idle('assault'), taoist: idle('assault') });
      expect(living(b, 'ally').map((x) => x.uid)).toEqual(['warrior']);
      expect(near(damage(ev, kite)[0]!, plain, 0.08), `${seed}`).toBe(true);
    }
  });

  it('겁을 먹어 자세를 잡지 못한 사람은 맹공을 골라도 세지 않는다', () => {
    const go = (b: Battle, pose: StanceId): BattleEvent[] => {
      hero(b, 'taoist').status.fear = 3;
      return still(b, { warrior: hit(foe(b)), taoist: idle(pose) });
    };
    expect(gain(7, go)).toBe(1);
  });

  it('곁의 다른 적은 맹공이 많아도 그대로다', () => {
    const b = sky();
    const [u, w] = [foe(b, 1), hero(b, 'warrior')];
    const base = blow(b, w, u);
    for (const x of ['rogue', 'mage', 'taoist'] as const) hero(b, x).stance = 'assault';
    expect(blow(b, w, u)).toBe(base);
  });
});

describe('바람막이', () => {
  const { by } = TRAITS.windguard;
  const BLOWS = SKILL_IDS.filter((id) => SKILLS[id].blow || SKILLS[id].follows);
  const HITTING = COMBO_IDS.filter((id) => COMBOS[id].blow);
  const wall = (heroes: ClassId[], mobs: DenMob[] = ['stingkite', 'shieldkite', 'reelspool'], seed = 7): Battle => {
    const b = hardy(tough(stage({ heroes, mobs, seed })));
    b.momentum = 100;
    // 마력이 가득하면 운기를 쓰지 못한다
    for (const u of living(b, 'ally')) u.mp = Math.round(u.maxMp * 0.9);
    return b;
  };
  const walls = (b: Battle): Unit[] => foes(b).filter((u) => u.mob === 'shieldkite');
  /** 자리마다 독과 화상을 뺀 피해 */
  const each = (b: Battle, ev: BattleEvent[]): number[] => foes(b).map((u) => sum([...damage(ev, u, 'hit'), ...damage(ev, u, 'skill')]));
  /** 방패연이 서 있을 때의 피해를, 굳어 있을 때에 견준 몫. 별똥별이 떨어질 때까지 두 턴을 본다 */
  const share = (heroes: ClassId[], order: (b: Battle) => Partial<Record<ClassId, Order>>, mobs?: DenMob[]): number[] => {
    const [on, off] = [false, true].map((held) => {
      const b = wall(heroes, mobs);
      if (held) for (const u of walls(b)) u.status.stun = 9;
      return each(b, [...still(b, order(b)), ...still(b)]);
    });
    return on!.map((n, i) => n / off![i]!);
  };
  const casting = (id: SkillId, seat = 0) => (b: Battle): Partial<Record<ClassId, Order>> => ({ [SKILLS[id].cls]: cast(hero(b, SKILLS[id].cls), id, foe(b, seat)) });
  const joint = (combo: ComboId) => (b: Battle): Partial<Record<ClassId, Order>> => {
    const [one, two] = COMBOS[combo].pair;
    return { [one]: does({ kind: 'combo', combo, mate: two, target: foe(b).uid }) };
  };

  it('적 모두를 겨눈 기술은 방패연까지 셋 모두에게 덜 듣는다', () => {
    const wide = BLOWS.filter((id) => SKILLS[id].target === 'foes');
    expect(wide).toEqual(expect.arrayContaining(['quake', 'thunder', 'meteor']));
    for (const id of wide) for (const n of share([SKILLS[id].cls], casting(id))) expect(near(n, by), id).toBe(true);
  });

  it('한 적만 겨눈 기술은 모두 그대로 듣는다', () => {
    const single = BLOWS.filter((id) => SKILLS[id].target === 'enemy');
    expect(single.length).toBeGreaterThan(10);
    for (const id of single) for (const seat of [0, 1]) expect(share([SKILLS[id].cls], casting(id, seat))[seat], `${id} ${seat}`).toBeCloseTo(1, 1);
  });

  it('일도양단에 함께 베이는 뒷줄도 한 적을 겨눈 기술이라 그대로 듣는다', () => {
    expect(share(['warrior'], casting('pierce'))[2]).toBeCloseTo(1, 1);
  });

  it('때리는 합격기는 모두 그대로 듣는다', () => {
    expect(HITTING.length).toBeGreaterThan(2);
    for (const id of HITTING.filter((x) => !COMBOS[x].blow!.times)) expect(share([...COMBOS[id].pair], joint(id))[0], id).toBeCloseTo(1, 1);
    // 불꽃은 아무 데나 튀므로 모두 더해 본다
    const [on, off] = [false, true].map((held) => {
      const b = wall(['rogue', 'mage']);
      if (held) foe(b, 1).status.stun = 9;
      return sum(each(b, still(b, joint('firedance')(b))));
    });
    expect(near(on! / off!, 1)).toBe(true);
  });

  it('방패연이 둘이어도 겹치지 않는다', () => {
    for (const n of share(['warrior'], casting('quake'), ['stingkite', 'shieldkite', 'shieldkite'])) expect(near(n, by, 0.02)).toBe(true);
  });

  it('둘 가운데 하나만 굳으면 다른 하나가 막는다', () => {
    const quake = (stuck: number): number => {
      const b = wall(['warrior'], ['stingkite', 'shieldkite', 'shieldkite']);
      for (const u of walls(b).slice(0, stuck)) u.status.stun = 9;
      return each(b, still(b, casting('quake')(b)))[0]!;
    };
    expect([near(quake(1) / quake(2), by, 0.02), quake(1)]).toEqual([true, quake(0)]);
  });

  it('쓰러지고 나면 그친다', () => {
    const quake = (gone: boolean): number => {
      const b = wall(['warrior'], ['stingkite', 'shieldkite']);
      if (gone) still(b, { warrior: hit(frail(foe(b, 1))) });
      else still(b, { warrior: hit(foe(b, 1)) });
      return each(b, still(b, casting('quake')(b)))[0]!;
    };
    expect(near(quake(false) / quake(true), by)).toBe(true);
  });

  it('같은 턴에 먼저 쓰러뜨리면 뒤에 치는 사람의 기술은 제대로 듣는다', () => {
    const b = wall(['warrior', 'mage'], ['stingkite', 'shieldkite']);
    const [u, m] = [foe(b), hero(b, 'mage')];
    quick(hero(b, 'warrior'));
    const c = wall(['mage'], ['stingkite']);
    const full = each(c, still(c, { mage: cast(hero(c, 'mage'), 'thunder') }))[0]!;
    const ev = still(b, { warrior: hit(frail(foe(b, 1))), mage: cast(m, 'thunder') });
    expect(near(damage(ev, u, 'skill')[0]!, full)).toBe(true);
  });

  it('기술 도중에 쓰러지면 그다음에 맞는 것부터 제대로 듣는다', () => {
    const b = wall(['warrior'], ['stingkite', 'shieldkite', 'stingkite']);
    frail(foe(b, 1));
    const [front, , behind] = each(b, still(b, casting('quake')(b)));
    expect(near(front! / behind!, by)).toBe(true);
  });

  it('별똥별은 떨어질 때 방패연이 서 있는지를 본다', () => {
    const star = (gone: boolean): number => {
      const b = wall(['mage', 'warrior'], ['stingkite', 'shieldkite']);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return damage(still(b, { warrior: hit(gone ? frail(foe(b, 1)) : foe(b, 1)) }), foe(b), 'skill')[0]!;
    };
    expect(near(star(false) / star(true), by)).toBe(true);
  });

  /** 길동무가 첫 턴 끝에 뛰어들어 준 피해 */
  const lent = (mob: MobId, held: boolean): number => {
    const b = hardy(tough(stage({ heroes: ['warrior'], mobs: ['stingkite', 'shieldkite'], more: { buddy: { mob, stage: 1 } } })));
    if (held) foe(b, 1).status.stun = 9;
    return sum(each(b, still(b)));
  };
  it('길동무가 모두를 때리는 것은 덜 듣는다', () => expect(near(lent('mayfly', false) / lent('mayfly', true), by)).toBe(true));
  it('길동무가 하나만 치는 것은 그대로 듣는다', () => expect(near(lent('rat', false) / lent('rat', true), 1)).toBe(true));

  it('예상 피해도 덜 듣는 만큼 줄고, 까닭을 알려 준다', () => {
    const b = wall(['warrior'], ['stingkite', 'shieldkite']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const { cmd } = cast(w, 'quake', u);
    if (cmd.kind !== 'skill') throw new Error('기술이 아니다');
    const on = forecast(b, w, { stance: 'normal', cmd })!;
    expect(thwarted(b, w, 'normal', cmd, u)?.why).toContain(foe(b, 1).name);
    foe(b, 1).status.stun = 2;
    expect([near(on / forecast(b, w, { stance: 'normal', cmd })!, by, 0.02), thwarted(b, w, 'normal', cmd, u)]).toEqual([true, null]);
  });
});

describe('얼레 감기', () => {
  const HAULED = '줄에 끌린다';
  const line = (mobs: DenMob[], heroes: ClassId[] = ['warrior', 'mage'], seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed, more: { loop: 1 } })));
  const pulled = (b: Battle): Unit[] => foes(b).filter((u) => u.tell?.text === HAULED);
  /** 움직인 차례 */
  const order = (ev: BattleEvent[]): string[] => all(ev, 'act').map((e) => e.uid);
  /** 이 적이 전사를 때리려 하는 채로, 자세를 정해 둔다 */
  const eager = (u: Unit, stance: StanceId = 'normal'): Unit => Object.assign(u, { spd: 1, stance, plan: { kind: 'attack', target: 'warrior' } });

  it('턴마다 저 말고 곁의 적 하나를 끌고, 머리 위에 뜬다', () => {
    const seen = new Set<string>();
    for (const seed of [7, 8, 9]) {
      const b = line(['reelspool', 'stingkite', 'shieldkite'], undefined, seed);
      for (let i = 0; i < 8; i++) {
        const list = pulled(b);
        expect(list.length).toBe(1);
        expect(list[0]!.tell!.tone).toBe('warn');
        seen.add(list[0]!.mob!);
        turn(b);
      }
    }
    expect([...seen].sort()).toEqual(['shieldkite', 'stingkite']);
  });

  it('끌린 적은 아무리 느려도 우리의 보통 자세와 선공 자세보다 먼저 움직인다', () => {
    for (const s of ['normal', 'assault', 'first'] as const) {
      const b = line(['reelspool', 'shieldkite']);
      const u = eager(foe(b, 1));
      hero(b, 'warrior').spd = 200;
      expect(order(turn(b, { warrior: hit(u, s) }))[0], s).toBe(u.uid);
    }
  });

  it('곁의 다른 적이 선공 자세여도 그보다 먼저다', () => {
    const b = line(['reelspool', 'dragonlet', 'stingkite']);
    const [to] = pulled(b);
    const other = foes(b).find((u) => u !== to && u.mob !== 'reelspool')!;
    eager(to!);
    Object.assign(eager(other, 'first'), { spd: 90 });
    expect(order(turn(b))[0]).toBe(to!.uid);
  });

  it('끌린 적이 수비 자세를 잡고 있어도 맨 앞이다', () => {
    const b = line(['reelspool', 'shieldkite']);
    const u = eager(foe(b, 1), 'guard');
    const ev = turn(b, { warrior: hit(u, 'first') });
    expect(order(ev)[0]).toBe(u.uid);
  });

  it('끌지 않은 적은 제 차례에 움직인다', () => {
    const b = line(['reelspool', 'shieldkite']);
    foe(b).status.stun = 2;
    turn(b);
    expect(pulled(b)).toEqual([]);
    const u = eager(foe(b, 1));
    const ids = order(turn(b, { warrior: hit(u) }));
    expect(ids.indexOf('warrior')).toBeLessThan(ids.indexOf(u.uid));
  });

  it('먼저 걸리는 기술, 합격기, 떡, 첫 턴의 날랜 발은 끌린 적보다 빠르다', () => {
    const ways: [string, (b: Battle) => Order][] = [
      ['호령', (b) => cast(hero(b, 'warrior'), 'roar')],
      ['합격기', (b) => does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: foe(b, 1).uid })],
      ['떡', (b) => does({ kind: 'feed', target: foe(b).uid })],
      ['날랜 발', (b) => {
        hero(b, 'warrior').arts.push('quickfoot');
        return hit(foe(b, 1));
      }],
    ];
    for (const [name, go] of ways) {
      const b = line(['reelspool', 'shieldkite']);
      Object.assign(b, { momentum: 100, feeds: true });
      const u = eager(foe(b, 1));
      hero(b, 'warrior').spd = 1;
      const ids = order(turn(b, { warrior: go(b) }));
      expect([ids[0], ids.includes(u.uid)], name).toEqual(['warrior', true]);
    }
  });

  it('얼레만 있으면 아무도 끌지 않는다', () => {
    for (const mobs of [['reelspool'], ['reelspool', 'reelspool']] as DenMob[][]) expect(pulled(line(mobs))).toEqual([]);
  });

  it('얼레가 둘이면 저마다 다른 적을 끌고, 하나뿐이면 하나만 끌린다', () => {
    for (const seed of [7, 8, 9]) {
      expect(pulled(line(['reelspool', 'reelspool', 'stingkite', 'shieldkite'], undefined, seed)).length).toBe(2);
      expect(pulled(line(['reelspool', 'reelspool', 'stingkite'], undefined, seed)).length).toBe(1);
    }
  });

  it('끌려도 한 번만 움직인다', () => {
    const b = line(['reelspool', 'shieldkite']);
    const u = eager(foe(b, 1));
    expect(order(turn(b)).filter((id) => id === u.uid)).toEqual([u.uid]);
  });

  it('굳은 적은 끌지 않는다', () => {
    const b = line(['reelspool', 'stingkite', 'shieldkite']);
    foe(b, 1).status.stun = 9;
    for (let i = 0; i < 6; i++) {
      turn(b);
      expect(pulled(b).map((u) => u.mob)).toEqual(['shieldkite']);
    }
  });

  it('얼어서 맨 나중에 움직일 적은 끌지 않는다', () => {
    const b = line(['reelspool', 'stingkite', 'shieldkite']);
    for (let i = 0; i < 6; i++) {
      foe(b, 1).status.frost = 9;
      turn(b);
      expect(pulled(b).map((u) => u.mob)).toEqual(['shieldkite']);
    }
  });

  it('끌린 적이 제 차례 전에 쓰러지면 아무 일도 하지 못한다', () => {
    const b = line(['reelspool', 'shieldkite'], ['warrior', 'rogue']);
    b.momentum = 100;
    const u = frail(eager(foe(b, 1)));
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([fell(ev, u), order(ev).includes(u.uid)]).toEqual([true, false]);
  });

  it('차례는 턴이 시작될 때 정해져, 얼레가 먼저 쓰러져도 끌린 적은 그대로 앞서 움직인다', () => {
    const b = line(['reelspool', 'shieldkite'], ['warrior', 'rogue', 'mage']);
    b.momentum = 100;
    const [reel, u] = [frail(foe(b)), eager(foe(b, 1))];
    const ev = turn(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: reel.uid }), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(fell(ev, reel)).toBe(true);
    expect(order(ev).indexOf(u.uid)).toBeLessThan(order(ev).indexOf('mage'));
  });

  it('쓰러진 다음 턴부터는 끌지 못한다', () => {
    const b = line(['reelspool', 'shieldkite'], ['mage']);
    still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(foe(b))) });
    expect([foe(b).hp, pulled(b)]).toEqual([0, []]);
  });

  it('굳으면 끌지 못한다고 알려 준다', () => {
    const b = line(['reelspool', 'shieldkite']);
    const before = readNature(b, foe(b));
    foe(b).status.stun = 2;
    expect(readNature(b, foe(b))).not.toBe(before);
  });
});

describe('딸꾹질', () => {
  const { by, turns } = TRAITS.hiccup;
  const TICKLE = '목이 간질간질하다';
  const den = (seed = 7, mobs: DenMob[] = ['dragonlet'], heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(tough(stage({ heroes, mobs, seed })));
  const hiccuping = (b: Battle, u = foe(b)): boolean => u.form === 1;

  it('정한 턴마다 한 번씩, 아무것도 하지 않는다', () => {
    for (const seed of [7, 8, 9, 10]) {
      const b = den(seed);
      const u = foe(b);
      const seen: boolean[] = [];
      for (let i = 0; i < turns * 4; i++) {
        seen.push(hiccuping(b));
        const acts = all(turn(b), 'act').some((e) => e.uid === u.uid);
        expect(acts, `${seed} ${i}`).toBe(!seen[i]);
      }
      const first = seen.indexOf(true);
      expect(first).toBeLessThan(turns);
      expect(seen.map((_, i) => i >= first && (i - first) % turns === 0), `${seed}`).toEqual(seen);
    }
  });

  it('한 턴 앞에 목이 간질간질하다고 알리고, 다른 턴에는 알리지 않는다', () => {
    for (const mobs of [['dragonlet'], ['reelspool', 'stingkite', 'dragonlet']] as DenMob[][]) for (const seed of [7, 8, 9, 10]) {
      const b = den(seed, mobs);
      const u = foe(b, mobs.length - 1);
      for (let i = 0; i < turns * 3; i++) {
        const told = u.tell?.text === TICKLE;
        turn(b);
        expect(hiccuping(b, u), `${mobs.length} ${seed} ${i}`).toBe(told);
      }
    }
  });

  it('딸꾹질하는 턴에는 예고에도 뜬다', () => {
    const b = den();
    const u = until(b, (x) => x.form === 1);
    expect([u.tell?.text, u.stance, u.plan?.kind]).toEqual(['딸꾹질을 한다', 'normal', 'idle']);
  });

  it('딸꾹질하는 턴에만 더 다친다', () => {
    const rate = (pick: (u: Unit) => boolean): number => {
      const b = den();
      const u = until(b, pick);
      return blow(b, hero(b, 'warrior'), Object.assign(u, { stance: 'normal' }));
    };
    const [now, before] = [rate((u) => u.form === 1), rate((u) => u.form === 0)];
    expect(now / before).toBeCloseTo(by);
  });

  it('기본 공격, 기술, 합격기, 떨어지는 별이 모두 더 듣는다', () => {
    const ways: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['기본 공격', (_, u) => ({ warrior: hit(u) })],
      ['화염부', (b, u) => ({ mage: cast(hero(b, 'mage'), 'fire', u) })],
      ['땅울림', (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake') })],
      ['불칼', () => ({ warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) })],
    ];
    const taken = (go: (typeof ways)[number][1], form: number): number => {
      const b = den();
      const u = until(b, (x) => x.form === form);
      b.momentum = 100;
      const ev = still(b, go(b, u));
      return sum([...damage(ev, u, 'hit'), ...damage(ev, u, 'skill')]);
    };
    for (const [name, go] of ways) expect(near(taken(go, 1) / taken(go, 0), by), name).toBe(true);
    // 간질간질한 턴에 부르면 딸꾹질하는 턴 끝에 떨어진다
    const star = (when: (u: Unit) => boolean): number => {
      const b = den();
      const u = until(b, when);
      still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      return sum(damage(still(b), u, 'skill'));
    };
    expect(near(star((u) => u.tell?.text === TICKLE) / star((u) => u.form === 1), by)).toBe(true);
  });

  it('여럿이면 저마다 제 턴에 한다', () => {
    const seen = new Set<string>();
    for (const seed of [7, 8, 9, 10, 11, 12]) {
      const b = den(seed, ['dragonlet', 'dragonlet']);
      const list: string[] = [];
      for (let i = 0; i < turns; i++) {
        list.push(foes(b).map((u) => Number(hiccuping(b, u))).join(''));
        turn(b);
      }
      for (const i of [0, 1]) expect(list.filter((x) => x[i] === '1').length, `${seed}`).toBe(1);
      for (const x of list) seen.add(x);
    }
    expect([...seen].sort()).toEqual(['00', '01', '10', '11']);
  });

  it('간질간질한 턴에 마비시키면, 딸꾹질은 풀린 다음 턴에 한다', () => {
    const b = den();
    const u = until(b, (x) => x.tell?.text === TICKLE);
    still(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([u.status.stun !== undefined, u.form]).toEqual([true, 0]);
    turn(b);
    expect([u.status.stun, u.form]).toEqual([undefined, 1]);
  });

  it('예상 피해도 딸꾹질하는 턴에 커지고, 지금 몰아치라고 알려 준다', () => {
    const b = den();
    const u = until(b, (x) => x.form === 1);
    const w = hero(b, 'warrior');
    const now = forecast(b, w, hit(u))!;
    expect(readNature(b, u)).toContain('몰아친다');
    turn(b);
    u.stance = 'normal';
    expect(near(now / forecast(b, w, hit(u))!, by, 0.02)).toBe(true);
  });
});

describe('딴청', () => {
  const porch = (seed = 7, heroes: ClassId[] = PARTY): Battle => hardy(tough(stage({ heroes, mobs: ['slysnake'], seed })));
  /** 서 있는 사람들 가운데 이 사람의 다음 자리. 마지막이면 첫 자리다 */
  const nextTo = (line: readonly string[], uid: string): string => line[(line.indexOf(uid) + 1) % line.length]!;
  /** 물려고 드는 턴 */
  const biting = (b: Battle): Unit => until(b, (u) => u.stance !== 'counter' && u.tell?.target !== undefined);

  it('머리 위에 뜬 사람이 아니라 그다음 자리의 사람을 문다', () => {
    const [eyes, ways] = [new Set<string>(), new Set<string>()];
    for (const seed of [7, 8, 9, 10]) {
      const b = porch(seed);
      for (let i = 0; i < 12; i++) {
        const u = biting(b);
        const seen = u.tell!.target!;
        eyes.add(seen);
        const ev = turn(b);
        ways.add(used(ev, u)[0] ?? 'melee');
        expect(prey(ev, u), `${seed} ${i} ${seen}`).toEqual([nextTo(PARTY, seen)]);
      }
    }
    // 마지막 자리와 뒷줄까지, 기본 공격과 기술을 모두 거쳤다
    expect([[...eyes].sort(), [...ways].sort()]).toEqual([[...PARTY].sort(), ['melee', 'slybite']]);
  });

  it('숨은 사람과 쓰러진 사람의 자리는 건너뛴다', () => {
    const ways: [string, (u: Unit) => void][] = [['숨음', (u) => void (u.status.hide = 99)], ['쓰러짐', (u) => void (u.hp = 0)]];
    for (const [name, off] of ways) for (const gone of ['rogue', 'taoist'] as const) {
      const b = porch();
      off(hero(b, gone));
      const line = PARTY.filter((x) => x !== gone);
      // 자리가 바뀐 채로 새 턴을 연다
      turn(b);
      const u = biting(b);
      for (let i = 0; i < 10; i++) {
        biting(b);
        const seen = u.tell!.target!;
        expect(line, name).toContain(seen);
        expect(prey(turn(b), u), `${name} ${gone}`).toEqual([nextTo(line, seen)]);
      }
    }
  });

  it('한 사람만 서 있으면 그 사람을 보고 그 사람을 문다', () => {
    const b = porch(7, ['mage']);
    const u = biting(b);
    expect([u.tell!.target, prey(turn(b), u)]).toEqual(['mage', ['mage']]);
  });

  it('호령에 걸리면 딴청을 피우지 못하고 호령한 사람을 문다', () => {
    for (const seed of [7, 8, 9, 10]) {
      const b = porch(seed);
      const u = biting(b);
      expect(prey(turn(b, { warrior: cast(hero(b, 'warrior'), 'roar') }), u), `${seed}`).toEqual(['warrior']);
    }
  });

  it('턴이 열릴 때 이미 호령에 걸려 있으면 물 사람을 그대로 본다', () => {
    const b = porch();
    hero(b, 'mage').status.taunt = 99;
    turn(b);
    const u = biting(b);
    expect([u.tell!.target, prey(turn(b), u)]).toEqual(['mage', ['mage']]);
  });

  it('무적인 사람도 건너뛰지 않고 물어, 막힌다', () => {
    const b = porch();
    const u = biting(b);
    const to = nextTo(PARTY, u.tell!.target!);
    const ev = turn(b, { taoist: cast(hero(b, 'taoist'), 'vajra') });
    expect([prey(ev, u), all(ev, 'block').map((e) => e.uid)]).toEqual([[to], [to]]);
  });

  it('숨어 있던 사람이 그새 사이에 나타나도, 뒷줄의 물려던 사람을 그대로 문다', () => {
    const ways = new Set<string>();
    for (const seed of [7, 8, 9, 10, 11, 12, 13, 14]) {
      const b = porch(seed);
      const rogue = quick(hero(b, 'rogue'));
      rogue.status.hide = 99;
      // 숨은 채로 새 턴을 연다
      turn(b);
      const u = until(b, (x) => x.stance !== 'counter' && x.tell?.target === 'warrior', undefined, 60);
      const ev = turn(b, { rogue: cast(rogue, 'backstab', u) });
      ways.add(used(ev, u)[0] ?? 'melee');
      expect([has(rogue, 'hide'), prey(ev, u)], `${seed}`).toEqual([false, ['mage']]);
    }
    expect(ways.has('melee')).toBe(true);
  });

  it('물 사람이 그새 숨으면, 본 사람의 다음에 서 있는 사람을 문다', () => {
    for (const seed of [7, 8, 9, 10, 11, 12]) {
      const b = porch(seed);
      const u = until(b, (x) => x.stance !== 'counter' && x.tell?.target === 'warrior', undefined, 60);
      // 도적이 먼저 숨는다
      const ev = turn(b, { rogue: cast(hero(b, 'rogue'), 'hide', u) });
      expect(prey(ev, u), `${seed}`).toEqual(['mage']);
    }
  });

  it('반격을 기다려 물지 않는 턴에는 누구를 본다고 알리지 않는다', () => {
    const b = porch();
    const u = until(b, (x) => x.stance === 'counter', undefined, 60);
    const told = u.tell?.target;
    expect([prey(turn(b), u), told]).toEqual([[], undefined]);
  });

  it('둘이 있으면 저마다 제가 본 사람의 다음을 문다', () => {
    const b = hardy(pit(PARTY, ['slysnake', 'slysnake']));
    for (let i = 0; i < 12; i++) {
      const told = foes(b).map((u) => (u.stance === 'counter' ? null : u.tell!.target!));
      const ev = turn(b);
      foes(b).forEach((u, k) => expect(prey(ev, u), `${i}`).toEqual(told[k] === null ? [] : [nextTo(PARTY, told[k]!)]));
    }
  });
});

describe('긴 몸', () => {
  const { by } = TRAITS.long;
  const lane = (heroes: ClassId[], mobs: DenMob[] = ['silkpython'], more = {}): Battle => {
    const b = hardy(tough(stage({ heroes, mobs, more })));
    b.momentum = 100;
    for (const u of living(b, 'ally')) u.mp = Math.round(u.maxMp * 0.9);
    return b;
  };
  /** 비단뱀이 입은 피해를, 같은 수를 맞은 능구렁이에 견준 몫 */
  const share = (heroes: ClassId[], go: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>): number => {
    const [long, plain] = (['silkpython', 'slysnake'] as const).map((mob) => {
      const b = lane(heroes, [mob]);
      const u = foe(b);
      const ev = [...still(b, go(b, u)), ...still(b)];
      return sum([...damage(ev, u, 'hit'), ...damage(ev, u, 'skill')]);
    });
    return long! / plain!;
  };
  /** 서릿발은 두 뱀에게 듣는 몫이 다르다 */
  const BLOWS = SKILL_IDS.filter((id) => (SKILLS[id].blow || SKILLS[id].follows) && SKILLS[id].blow?.elem !== 'ice');

  it('혼자 남아 있어도, 적 모두를 겨눈 기술에만 더 다친다', () => {
    for (const id of BLOWS) {
      const { cls, target } = SKILLS[id];
      const n = share([cls], (b, u) => ({ [cls]: cast(hero(b, cls), id, u) }));
      expect(near(n, target === 'foes' ? by : 1), `${id} ${n}`).toBe(true);
    }
  });

  it('합격기에는 여느 때처럼 다친다', () => {
    for (const id of COMBO_IDS.filter((x) => COMBOS[x].blow)) {
      const [one, two] = COMBOS[id].pair;
      const n = share([one, two], (_, u) => ({ [one]: does({ kind: 'combo', combo: id, mate: two, target: u.uid }) }));
      expect(near(n, 1), `${id} ${n}`).toBe(true);
    }
  });

  it('곁의 적은 더 다치지 않는다', () => {
    const b = lane(['warrior'], ['silkpython', 'slysnake']);
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'quake') });
    expect(near(damage(ev, foe(b))[0]! / damage(ev, foe(b, 1))[0]!, by)).toBe(true);
  });

  it('방패연이 막아서면 두 몫을 함께 곱한다', () => {
    const n = (mobs: DenMob[]): number => {
      const b = lane(['warrior'], mobs);
      return damage(still(b, { warrior: cast(hero(b, 'warrior'), 'quake') }), foe(b))[0]!;
    };
    expect(near(n(['silkpython', 'shieldkite']) / n(['slysnake', 'stingkite']), by * TRAITS.windguard.by)).toBe(true);
  });

  it('길동무가 하나만 치는 것에는 더 다치지 않고, 모두를 때리는 것에는 더 다친다', () => {
    const lent = (mob: DenMob, mate: MobId): number => {
      const b = lane(['warrior'], [mob], { buddy: { mob: mate, stage: 1 } });
      return sum(damage(still(b), foe(b)));
    };
    expect(near(lent('silkpython', 'mayfly') / lent('slysnake', 'mayfly'), by)).toBe(true);
    expect(near(lent('silkpython', 'rat') / lent('slysnake', 'rat'), 1)).toBe(true);
  });

  it('예상 피해도 그만큼 커진다', () => {
    const guess = (mob: DenMob, id: SkillId): number => {
      const b = lane(['mage'], [mob]);
      freeze(b);
      return forecast(b, hero(b, 'mage'), cast(hero(b, 'mage'), id, foe(b)))!;
    };
    for (const id of ['thunder', 'meteor'] as const) expect(near(guess('silkpython', id) / guess('slysnake', id), by, 0.02), id).toBe(true);
    expect(near(guess('silkpython', 'fire') / guess('slysnake', 'fire'), 1, 0.02)).toBe(true);
  });
});

describe('익어 가기', () => {
  const { by, turns } = TRAITS.mellow;
  const patch = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['snakeberry', 'dicesnake'], seed = 7, more = {}): Battle => {
    const b = tough(stage({ heroes, mobs, seed, more }));
    for (const u of living(b, 'ally')) Object.assign(u, { maxHp: 1_000, hp: 500 });
    return b;
  };
  const ripe = (u: Unit): boolean => u.form === 1;
  /** 뱀딸기에게서 얻은 체력 */
  const shared = (ev: BattleEvent[], u: Unit): [string, number][] => all(ev, 'heal').filter((e) => e.from === u.uid).map((e) => [e.uid, e.amount]);
  const GAIN = Math.round(1_000 * by);

  it('정한 턴이 끝나면 익고, 남은 턴이 예고에 뜬다', () => {
    for (const seed of [7, 8, 9]) {
      const b = patch(undefined, undefined, seed);
      const u = foe(b);
      for (let left = turns; left > 0; left--) {
        expect([ripe(u), u.tell?.text]).toEqual([false, `${left}턴 뒤 익는다`]);
        expect(forms(still(b), u)).toEqual(left === 1 ? [1] : []);
      }
      expect([ripe(u), u.tell?.text]).toEqual([true, '다 익었다']);
      still(b);
      expect(ripe(u)).toBe(true);
    }
  });

  it('익은 것을 쓰러뜨리면 우리 모두가 체력을 되찾고, 쓰러진 사람은 되찾지 못한다', () => {
    const b = patch();
    const u = until(b, ripe);
    for (const x of living(b, 'ally')) x.hp = 500;
    hero(b, 'rogue').hp = 0;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(u)) });
    expect([fell(ev, u), shared(ev, u)]).toEqual([true, [['warrior', GAIN], ['mage', GAIN], ['taoist', GAIN]]]);
  });

  it('덜 익은 것을 쓰러뜨리면 얻는 것도 잃는 것도 없다', () => {
    const b = patch();
    const u = foe(b);
    freeze(b);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(u)) });
    expect([fell(ev, u), all(ev, 'heal'), PARTY.map((x) => hero(b, x).hp)]).toEqual([true, [], [500, 500, 500, 500]]);
  });

  it('무엇으로 쓰러뜨려도 되찾는다', () => {
    const ways: [string, (b: Battle, u: Unit) => BattleEvent[]][] = [
      ['독', (b, u) => (Object.assign(u, { status: { poison: 3 }, sting: { poison: 9 } }), still(b))],
      ['화상', (b, u) => (Object.assign(u, { status: { burn: 3 }, sting: { burn: 9 } }), still(b))],
      ['합격기', (b, u) => still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) })],
      ['흡기공', (b, u) => still(b, { rogue: cast(hero(b, 'rogue'), 'drain', u) })],
      ['별똥별', (b, u) => {
        u.hp = u.maxHp;
        still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
        frail(u);
        return still(b);
      }],
    ];
    for (const [name, go] of ways) {
      const b = patch();
      const u = until(b, ripe);
      b.momentum = 100;
      for (const x of living(b, 'ally')) x.hp = 500;
      const ev = go(b, frail(u));
      // 흡기공을 쓴 도적은 빨아들인 몫을 따로 더 얻는다
      expect([fell(ev, u), new Set(shared(ev, u).map(([uid]) => uid)).size], name).toEqual([true, 4]);
    }
  });

  it('익기로 한 턴의 끝에 독으로 쓰러지면 아직 덜 익은 것이다', () => {
    const b = patch();
    const u = until(b, (x) => x.tell?.text === '1턴 뒤 익는다');
    Object.assign(frail(u), { status: { poison: 3 }, sting: { poison: 9 } });
    const ev = still(b);
    expect([fell(ev, u), forms(ev, u), shared(ev, u)]).toEqual([true, [], []]);
  });

  it('둘을 한 번에 쓰러뜨리면 두 번 되찾고, 최대 체력을 넘지 않는다', () => {
    const b = patch(['warrior', 'mage'], ['snakeberry', 'snakeberry', 'dicesnake']);
    until(b, ripe);
    const [w, m] = [Object.assign(hero(b, 'warrior'), { hp: 500 }), Object.assign(hero(b, 'mage'), { hp: 1_000 - GAIN - 1 })];
    const pair = foes(b).slice(0, 2).map(frail);
    still(b, { warrior: cast(w, 'quake') });
    expect([pair.map((u) => u.hp), w.hp, m.hp]).toEqual([[0, 0], 500 + 2 * GAIN, 1_000]);
  });

  it('회복을 줄이는 상태가 걸린 사람은 덜 되찾는다', () => {
    const b = patch();
    const u = until(b, ripe);
    for (const x of living(b, 'ally')) x.hp = 500;
    hero(b, 'warrior').status.mites = 9;
    const got = new Map(shared(still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(u)) }), u));
    expect([got.get('rogue'), got.get('warrior')! < GAIN]).toEqual([GAIN, true]);
  });

  it('마지막 적이어도 되찾고 이긴다', () => {
    const b = patch(['mage', 'taoist'], ['snakeberry']);
    const u = until(b, ripe);
    for (const x of living(b, 'ally')) x.hp = 500;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', frail(u)) });
    expect([b.over, shared(ev, u).length, at(ev, { t: 'heal' }) < at(ev, { t: 'over' })]).toEqual(['win', 2, true]);
  });

  it('떡을 받아먹고 떠나는 것은 쓰러뜨린 것이 아니다', () => {
    for (let seed = 1; ; seed++) {
      if (seed > 60) throw new Error('따라나서지 않는다');
      const b = patch(['warrior', 'mage'], ['snakeberry', 'dicesnake'], seed, { feeds: true });
      const u = frail(until(b, ripe));
      for (const x of living(b, 'ally')) x.hp = 500;
      const ev = still(b, { warrior: does({ kind: 'feed', target: u.uid }) });
      if (!all(ev, 'feed')[0]!.joins) continue;
      expect([u.gone, shared(ev, u)]).toEqual([true, []]);
      break;
    }
  });

  it('여럿이면 저마다 익고, 익었는지를 알려 준다', () => {
    const b = patch(undefined, ['snakeberry', 'snakeberry']);
    const [one, two] = [foe(b), foe(b, 1)];
    const raw = readNature(b, one);
    until(b, ripe);
    expect([ripe(one), ripe(two)]).toEqual([true, true]);
    expect([raw?.includes('다 익었다'), readNature(b, one)?.includes('다 익었다')]).toEqual([false, true]);
  });
});

describe('주사위', () => {
  const { by, most } = TRAITS.dice;
  const EYES = [1, 2, 3, 4, 5, 6];
  const table = (seed = 7, mobs: DenMob[] = ['dicesnake'], heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(tough(stage({ heroes, mobs, seed })));
  /** 이 눈이 나온 턴 */
  const rolled = (b: Battle, eye: number, u = foe(b)): Unit => until(b, (x) => x.mem.eye === eye && x.mem.eyeAt === b.round, u, 90);

  it('눈의 수에 비례해 세게 치고, 하나가 나오면 아무것도 하지 못한다', () => {
    for (const eye of EYES) {
      const b = table();
      const [u, w] = [rolled(b, eye), hero(b, 'warrior')];
      Object.assign(u, { atk: 500, plan: u.plan?.kind === 'attack' ? { kind: 'attack', target: 'warrior' } : u.plan });
      const base = blow(b, u, w) * 0.5;
      const ev = turn(b, { warrior: does({ kind: 'rest' }) });
      const [n] = damage(ev, w);
      if (eye === 1) expect([n, all(ev, 'act').some((e) => e.uid === u.uid)]).toEqual([undefined, false]);
      else expect(near(n!, base * by * eye, 0.08), `${eye}`).toBe(true);
    }
  });

  it('눈은 명령을 고르기 전에 머리 위에 뜨고, 큰 눈은 조심하라고 알린다', () => {
    for (const eye of EYES) {
      const b = table();
      const u = rolled(b, eye);
      expect([u.tell !== null, u.tell!.text.includes(eye === 1 ? '하나' : String(eye)), u.tell!.tone], `${eye}`).toEqual([true, true, eye >= 5 ? 'warn' : 'info']);
    }
  });

  it('하나가 나온 턴에만 더 다치고, 예상 피해도 그렇다', () => {
    const taken = (eye: number): [number, number] => {
      const b = table();
      const [u, w] = [rolled(b, eye), hero(b, 'warrior')];
      return [blow(b, w, u), forecast(b, w, hit(u))!];
    };
    const [one, base] = [taken(1), taken(2)];
    for (const eye of EYES.slice(1)) expect(taken(eye), `${eye}`).toEqual(base);
    expect([one[0] / base[0], near(one[1] / base[1], most, 0.02)]).toEqual([expect.closeTo(most), true]);
  });

  it('하나가 나온 턴에는 실제로 때려도 더 들어간다', () => {
    for (const seed of [7, 8, 9]) {
      const b = table(seed);
      const [u, w] = [rolled(b, 1), hero(b, 'warrior')];
      const n = damage(turn(b, { warrior: hit(u) }), u)[0]!;
      const plain = (blow(b, w, Object.assign(u, { mem: { ...u.mem, eyeAt: 0 } }), 'normal') * w.atk) / 1_000;
      expect(near(n, plain * most, 0.08), `${seed}`).toBe(true);
    }
  });

  it('여섯 눈이 고르게 나온다', () => {
    const count = new Map<number, number>();
    const rolls = 6 * 200;
    for (const seed of [7, 8, 9]) {
      const b = table(seed, ['dicesnake', 'dicesnake', 'dicesnake', 'dicesnake'], ['warrior']);
      for (let i = 0; i < rolls / 12; i++) {
        for (const u of foes(b)) count.set(u.mem.eye!, (count.get(u.mem.eye!) ?? 0) + 1);
        turn(b);
      }
    }
    expect([...count.keys()].sort()).toEqual(EYES);
    for (const eye of EYES) expect(near(count.get(eye)!, rolls / 6, 0.25), `${eye}`).toBe(true);
  });

  it('여럿이면 눈이 저마다 다르다', () => {
    const b = table(7, ['dicesnake', 'dicesnake']);
    let differ = 0;
    for (let i = 0; i < 12; i++) {
      if (foe(b).mem.eye !== foe(b, 1).mem.eye) differ += 1;
      turn(b);
    }
    expect(differ).toBeGreaterThan(5);
  });

  it('하나가 나온 다음 턴에 굳어 있으면 더 다치지 않는다', () => {
    const b = table();
    const [u, w] = [rolled(b, 1), hero(b, 'warrior')];
    const slip = blow(b, w, u);
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([u.status.stun !== undefined, blow(b, w, u) / slip]).toEqual([true, expect.closeTo(1 / most)]);
    expect(all(turn(b), 'act').some((e) => e.uid === u.uid)).toBe(false);
  });

  it('눈이 나온 뒤에 굳히면 그 턴에는 치지 못한다', () => {
    const b = table(7, ['dicesnake'], ['mage']);
    const u = rolled(b, 6);
    quick(hero(b, 'mage'));
    expect(prey(turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) }), u)).toEqual([]);
  });

  it('이번 눈을 알려 준다', () => {
    const b = table();
    const u = rolled(b, 6);
    expect(readNature(b, u)).toContain('6');
    expect(readNature(b, rolled(b, 1))).toContain('몰아친다');
  });
});

// 윷판 벌판과 털실 뒷마당에 사는 몹의 성질

describe('뒷발질', () => {
  const { by } = TRAITS.kickback;
  /** 우리보다 먼저 움직이는 조랑말들. 제 차례에는 가만히 있으므로, 덤비면 찬 것이다 */
  const early = (heroes: ClassId[] = ['warrior', 'rogue', 'mage', 'taoist'], mobs: DenMob[] = ['pony', 'pony']): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const u of foes(b)) Object.assign(u, { spd: 5_000, atk: 1_000 });
    return b;
  };
  const kicks = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target);

  it('먼저 움직인 뒤에 가까이서 맞으면 때린 사람을 정한 힘으로 한 번 찬다', () => {
    const b = early();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const ev = still(b, { warrior: hit(u) });
    expect([kicks(ev, u), kicks(ev, foe(b, 1))]).toEqual([['warrior'], []]);
    expect(at(ev, { t: 'damage', uid: u.uid })).toBeLessThan(at(ev, { t: 'melee', uid: u.uid }));
    expect(near(damage(ev, w)[0]!, blow(b, u, w) * by, 0.08)).toBe(true);
  });

  it('조랑말보다 먼저 치면 차이지 않는다', () => {
    const b = early();
    const u = Object.assign(foe(b), { spd: 1 });
    quick(hero(b, 'warrior'));
    for (let i = 0; i < 2; i++) expect(kicks(still(b, { warrior: hit(u) }), u)).toEqual([]);
  });

  it('멀리서 치거나 모두를 때리는 기술에는 차지 않고, 가까운 기술에는 찬다', () => {
    const kicked = (cls: ClassId, skill: SkillId): boolean => {
      const b = early();
      const u = foe(b);
      const ev = still(b, { [cls]: cast(hero(b, cls), skill, u) });
      expect(damage(ev, u).length, skill).toBeGreaterThan(0);
      return kicks(ev, u).length > 0;
    };
    for (const [cls, skill] of [['mage', 'fire'], ['mage', 'thunder'], ['rogue', 'backstab'], ['warrior', 'quake']] as const) expect(kicked(cls, skill), skill).toBe(false);
    for (const [cls, skill] of [['rogue', 'dance'], ['warrior', 'taegeuk'], ['warrior', 'skysplit']] as const) expect(kicked(cls, skill), skill).toBe(true);
  });

  it('한 명령으로 여러 번 때려도 한 번만 찬다', () => {
    const b = early();
    const u = foe(b);
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'double', u) });
    expect([damage(ev, u).length > 1, kicks(ev, u)]).toEqual([true, ['warrior']]);
  });

  it('두 사람이 저마다 치면 저마다 차인다', () => {
    const b = early();
    const u = foe(b);
    expect(kicks(still(b, { warrior: hit(u), rogue: hit(u) }), u).sort()).toEqual(['rogue', 'warrior']);
  });

  it('합격기에는 차지 않는다', () => {
    const b = early();
    const u = foe(b);
    // 조랑말이 먼저 움직인 뒤에 터지게 한다
    u.spd = 50_000;
    b.momentum = 100;
    const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) });
    expect([at(ev, { t: 'combo' }) >= 0, damage(ev, u).length, kicks(ev, u)]).toEqual([true, 1, []]);
  });

  it('그 한 번에 쓰러졌거나 빗나갔으면 차지 않는다', () => {
    const [slain, missed] = [early(), early()];
    expect(kicks(still(slain, { warrior: hit(frail(foe(slain))) }), foe(slain))).toEqual([]);
    Object.assign(foe(missed), { evade: 1 });
    expect(kicks(still(missed, { warrior: hit(foe(missed)) }), foe(missed))).toEqual([]);
  });

  it('굳은 채로는 차지 못한다. 움직인 뒤에 굳어도 같다', () => {
    const [stiff, after] = [early(), early()];
    foe(stiff).status.stun = 2;
    expect(kicks(still(stiff, { warrior: hit(foe(stiff)) }), foe(stiff))).toEqual([]);
    hero(after, 'mage').spd = 2_000;
    const ev = still(after, { mage: cast(hero(after, 'mage'), 'shock', foe(after)), warrior: hit(foe(after)) });
    expect(marks(ev, 'stun')).toEqual([foe(after).uid]);
    expect(kicks(ev, foe(after))).toEqual([]);
  });

  it('덤비다가 되받아 맞은 것으로는 차지 않는다', () => {
    const b = early(['warrior', 'mage']);
    const u = foe(b);
    freeze(b);
    u.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect(all(ev, 'melee').map((e) => [e.uid, e.counter === true])).toEqual([[u.uid, false], ['warrior', true]]);
  });

  it('무적인 사람을 차면 막힌다', () => {
    const b = early(['warrior', 'mage']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    w.status.vajra = 1;
    const ev = still(b, { warrior: hit(u) });
    expect([kicks(ev, u), damage(ev, w), all(ev, 'block').map((e) => e.uid)]).toEqual([['warrior'], [], ['warrior']]);
  });

  it('차이고 되받아친 사람이 있어도, 치지 않은 다른 사람을 차지 않는다', () => {
    const b = early(['warrior', 'mage']);
    const u = foe(b);
    Object.assign(hero(b, 'warrior'), { spd: 1_000 });
    Object.assign(hero(b, 'mage'), { spd: 1 });
    // 반격 자세로 가까운 기술을 쓰면, 걷어차인 자리에서 되받아친다
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'taegeuk', u, 1, 'counter'), mage: does({ kind: 'rest' }, 'counter') });
    expect(all(ev, 'melee').some((e) => e.uid === 'warrior' && e.counter)).toBe(true);
    expect(kicks(ev, u)).toEqual(['warrior']);
  });
});

describe('엎어지고 젖혀지기', () => {
  const { by } = TRAITS.toss;
  const sticks = (n: number, seed = 7, heroes: ClassId[] = ['warrior', 'mage']): Battle => hardy(tough(stage({ heroes, mobs: Array<MobId>(n).fill('yutstick'), seed })));
  const blows = (ev: BattleEvent[], u: Unit): number => all(ev, 'melee').filter((e) => e.uid === u.uid).length;
  const same = (list: Unit[]): boolean => list.every((u) => u.form === list[0]!.form);
  /** 이런 쪽이 나올 때까지 턴을 보낸다 */
  const roll = (b: Battle, want: (list: Unit[]) => boolean): Unit[] => {
    for (let i = 0; !want(foes(b)); i++) {
      if (i > 60) throw new Error('바라던 쪽이 나오지 않는다');
      turn(b);
    }
    return foes(b);
  };

  it('모두 같은 쪽인 턴에는 저마다 한 번씩 더 때리고, 갈린 턴에는 한 번만 때린다', () => {
    for (const n of [2, 3, 4]) {
      const b = sticks(n);
      const seen = new Set<boolean>();
      for (let i = 0; i < 30; i++) {
        const alike = same(foes(b));
        seen.add(alike);
        const ev = turn(b);
        expect(foes(b).map((u) => blows(ev, u)), `${n}개 ${i}`).toEqual(Array(n).fill(alike ? 2 : 1));
      }
      expect(seen.size, `${n}개`).toBe(2);
    }
  });

  it('더 때리는 것도 같은 힘이다', () => {
    const b = sticks(2, 7, ['warrior']);
    const [u] = roll(b, same);
    u!.atk = 1_000;
    foe(b, 1).status.stun = 1;
    const w = hero(b, 'warrior');
    const dealt = damage(turn(b), w);
    expect(dealt.length).toBe(2);
    for (const n of dealt) expect(near(n, blow(b, u!, w), 0.08)).toBe(true);
  });

  it('턴마다 저마다 다시 굴려, 첫 턴부터 두 쪽이 다 나온다', () => {
    const first = new Set([1, 2, 3, 4, 5, 6, 7, 8].flatMap((seed) => foes(sticks(2, seed)).map((u) => u.form)));
    expect([...first].sort()).toEqual([0, 1]);
    const b = sticks(1);
    expect(new Set(Array.from({ length: 20 }, () => (turn(b), foe(b).form))).size).toBe(2);
  });

  it('하나만 남으면 더 때리지 않는다', () => {
    const b = sticks(2);
    still(b, { warrior: hit(frail(foe(b))) });
    const u = foe(b, 1);
    for (let i = 0; i < 6; i++) expect(blows(turn(b), u)).toBe(1);
  });

  it('턴 도중에 하나가 쓰러져도 그 턴에 때리는 수는 굴릴 때 정한 대로다', () => {
    const cut = (want: (list: Unit[]) => boolean): number[] => {
      const b = sticks(3);
      const [u, ...rest] = roll(b, want);
      quick(hero(b, 'warrior'));
      const ev = turn(b, { warrior: hit(frail(u!)) });
      expect(fell(ev, u!)).toBe(true);
      return rest.map((x) => blows(ev, x));
    };
    expect(cut(same)).toEqual([2, 2]);
    // 남은 둘은 같은 쪽이지만, 굴릴 때는 셋이 갈려 있었다
    expect(cut(([a, ...rest]) => same(rest) && rest[0]!.form !== a!.form)).toEqual([1, 1]);
  });

  it('굳은 것도 함께 구르지만 때리지는 못한다', () => {
    const b = sticks(2);
    const [u, x] = foes(b);
    u!.status.stun = 99;
    const faces = new Set<number>();
    for (let i = 0; i < 20; i++) {
      faces.add(u!.form);
      const alike = same(foes(b));
      const ev = turn(b);
      expect([blows(ev, u!), blows(ev, x!)]).toEqual([0, alike ? 2 : 1]);
    }
    expect(faces.size).toBe(2);
  });

  it('엎어진 것은 정한 몫만 다치고, 명령판의 예상도 같다', () => {
    const ways: [string, (b: Battle, u: Unit) => [Unit, Order]][] = [
      ['기본 공격', (b, u) => [hero(b, 'warrior'), hit(u)]],
      ['화염부', (b, u) => [hero(b, 'mage'), cast(hero(b, 'mage'), 'fire', u)]],
      ['벼락', (b, u) => [hero(b, 'mage'), cast(hero(b, 'mage'), 'thunder', u)]],
    ];
    for (const [name, way] of ways) {
      const [up, down] = [0, 1].map((form) => {
        const b = sticks(2);
        const [u] = roll(b, ([x]) => x!.form === form);
        const [from, order] = way(b, u!);
        const guess = forecast(b, from, order)!;
        const [n] = damage(still(b, { [from.uid]: order }), u!);
        expect(near(n!, guess, 0.08), `${name} ${form}`).toBe(true);
        return guess;
      });
      expect(near(down!, up! * by, 0.01), name).toBe(true);
    }
  });

  it('독은 엎어져 있어도 그대로 듣는다', () => {
    const [up, down] = [0, 1].map((form) => {
      const b = sticks(2);
      const [u] = roll(b, ([x]) => x!.form === form);
      Object.assign(u!, { status: { poison: 3 }, sting: { poison: 500 } });
      return damage(still(b), u!, 'poison');
    });
    expect([up, down]).toEqual([[500], [500]]);
  });

  it('뒤집히면 모습이 바뀌었다고 알리고, 모두 같은 쪽이면 머리 위의 말이 다르다', () => {
    const b = sticks(2);
    const said = new Map<boolean, Set<string>>([[true, new Set()], [false, new Set()]]);
    for (let i = 0; i < 20; i++) {
      const was = foe(b).form;
      const ev = turn(b);
      expect(forms(ev, foe(b))).toEqual(foe(b).form === was ? [] : [foe(b).form]);
      for (const u of foes(b)) said.get(same(foes(b)))!.add(u.tell!.text);
    }
    const [alike, split] = [said.get(true)!, said.get(false)!];
    expect([alike.size, split.size]).toEqual([1, 2]);
    expect([...alike].some((x) => split.has(x))).toBe(false);
  });

  it('홀린 것의 머리 위에는 넋이 나갔다는 말이 그대로 남는다', () => {
    const told = (mob: DenMob): string => {
      const b = pit(['warrior'], [mob, mob]);
      foe(b).status.charm = 5;
      still(b);
      return foe(b).tell!.text;
    };
    expect(told('yutstick')).toBe(told('pony'));
  });
});

describe('고삐 쥐기', () => {
  /** 빠르기는 조랑말이 앞서고, 선공 자세의 폭은 그보다 크다 */
  const reined = (mob: DenMob = 'stakemask'): Battle => {
    const b = hardy(pit(['warrior', 'rogue', 'mage'], [mob, 'pony']));
    for (const u of living(b, 'ally')) u.spd = 10;
    foe(b, 1).spd = 500;
    return b;
  };
  /** 이 사람이 조랑말보다 먼저 움직였는지. 조랑말은 맞지 않게 앞의 것을 친다 */
  const ahead = (b: Battle, stance: StanceId): boolean => {
    freeze(b);
    foe(b, 1).plan = { kind: 'attack' };
    const ev = turn(b, { warrior: hit(foe(b), stance) });
    return at(ev, { t: 'act', uid: 'warrior' }) < at(ev, { t: 'act', uid: foe(b, 1).uid });
  };

  it('서 있는 동안 선공 자세로도 먼저 움직이지 못한다', () => {
    expect([ahead(reined('sock'), 'first'), ahead(reined(), 'first')]).toEqual([true, false]);
  });

  it('굳거나 쓰러져 있으면 다시 먼저 움직인다', () => {
    const [stiff, gone] = [reined(), reined()];
    foe(stiff).status.stun = 3;
    expect(ahead(stiff, 'first')).toBe(true);
    still(gone, { rogue: hit(frail(foe(gone))) });
    freeze(gone);
    foe(gone, 1).plan = { kind: 'attack' };
    const ev = turn(gone, { warrior: hit(foe(gone, 1), 'first') });
    expect(at(ev, { t: 'act', uid: 'warrior' })).toBeLessThan(at(ev, { t: 'act', uid: foe(gone, 1).uid }));
  });

  it('명령판의 차례 표시도 선공을 당겨 적지 않는다', () => {
    const line = (mob: DenMob): string[] => {
      const b = reined(mob);
      hero(b, 'mage').spd = 60;
      return lineOf(b, { warrior: hit(foe(b), 'first'), rogue: hit(foe(b), 'guard'), mage: hit(foe(b)) });
    };
    expect(line('sock')).toEqual(['warrior', 'mage', 'rogue']);
    expect(line('stakemask')).toEqual(['mage', 'warrior', 'rogue']);
  });

  it('적의 선공은 그대로 앞선다', () => {
    const b = reined();
    const u = Object.assign(foe(b, 1), { spd: 1 });
    hero(b, 'warrior').spd = 500;
    freeze(b);
    Object.assign(u, { stance: 'first', plan: { kind: 'attack' } });
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(at(ev, { t: 'act', uid: u.uid })).toBeLessThan(at(ev, { t: 'act', uid: 'warrior' }));
  });

  it('먼저 걸리는 기술과 합격기는 그대로 앞서고, 수비와 반격은 그대로 늦다', () => {
    const first = (order: (b: Battle) => Partial<Record<ClassId, Order>>, uid: string): boolean => {
      const b = reined();
      b.momentum = 100;
      freeze(b);
      foe(b, 1).plan = { kind: 'attack' };
      const ev = turn(b, order(b));
      return at(ev, { t: 'act', uid }) < at(ev, { t: 'act', uid: foe(b, 1).uid });
    };
    expect(first((b) => ({ rogue: cast(hero(b, 'rogue'), 'hide', foe(b)) }), 'rogue')).toBe(true);
    expect(first((b) => ({ warrior: cast(hero(b, 'warrior'), 'roar') }), 'warrior')).toBe(true);
    expect(first((b) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) }), 'warrior')).toBe(true);
    const b = reined();
    const speeds = { warrior: hit(foe(b), 'guard'), rogue: does({ kind: 'rest' }, 'counter'), mage: hit(foe(b), 'first') };
    expect(lineOf(b, speeds)).toEqual(['mage', 'warrior', 'rogue']);
  });

  it('선공의 빈틈과 약한 힘은 남는다', () => {
    const b = reined();
    const [u, w] = [foe(b, 1), hero(b, 'warrior')];
    const taken = (stance: StanceId): number => blow(b, u, Object.assign(w, { stance }));
    expect(near(taken('first'), taken('normal') * STANCES.first.take, 0.001)).toBe(true);
    expect(near(blow(b, w, u, 'first'), blow(b, w, u, 'normal') * STANCES.first.deal, 0.001)).toBe(true);
  });

  it('턴 도중에 쓰러져도 그 턴의 차례는 바뀌지 않고, 다음 턴부터 앞선다', () => {
    const b = reined();
    quick(hero(b, 'rogue'));
    const [u, x] = foes(b);
    const go = (orders: Partial<Record<ClassId, Order>>): boolean => {
      freeze(b);
      x!.plan = { kind: 'attack' };
      const ev = turn(b, orders);
      return at(ev, { t: 'act', uid: 'warrior' }) < at(ev, { t: 'act', uid: x!.uid });
    };
    expect(go({ rogue: hit(frail(u!)), warrior: hit(x!, 'first') })).toBe(false);
    expect(u!.hp).toBe(0);
    expect(go({ warrior: hit(x!, 'first') })).toBe(true);
  });
});

describe('촉수 이불', () => {
  /** 적힌 적을 다치게 해 두고 새 턴을 연다. 숨길 것은 턴이 시작될 때 정한다 */
  const tucked = (mobs: DenMob[], hurt: Record<number, number> = {}, heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const [i, share] of Object.entries(hurt)) foe(b, Number(i)).hp = foe(b, Number(i)).maxHp * share;
    still(b);
    return b;
  };
  const open = (b: Battle): string[] => aimable(b, hero(b, 'warrior'), 'any').map((u) => u.uid);
  const hidden = (b: Battle): string[] => living(b, 'enemy').map((u) => u.uid).filter((uid) => !open(b).includes(uid));

  it('가장 다친 곁의 적 하나만 숨긴다. 저는 더 다쳤어도 숨지 않는다', () => {
    const b = tucked(['anemone', 'pony', 'pony', 'pony'], { 0: 0.1, 1: 0.8, 2: 0.4, 3: 0.6 });
    expect(hidden(b)).toEqual(['e3']);
    expect(reachable(b, hero(b, 'warrior'), 'near').map((u) => u.uid)).toEqual(['e2', 'e4']);
  });

  it('다친 것이 없어도 하나를 숨긴다', () => {
    expect(hidden(tucked(['anemone', 'pony', 'pony'])).length).toBe(1);
  });

  it('턴마다 가장 다친 것으로 바꾸고, 턴 도중에는 바꾸지 않는다', () => {
    const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 }, ['warrior', 'rogue']);
    expect(hidden(b)).toEqual(['e2']);
    quick(hero(b, 'warrior'));
    const other = foe(b, 2);
    other.hp = other.maxHp * 0.1;
    // 앞사람이 치는 사이에 형편이 뒤집혔어도, 숨은 것을 겨눈 공격은 드러난 것에게 간다
    const ev = still(b, { warrior: hit(other), rogue: hit(foe(b, 1)) });
    expect([damage(ev, foe(b, 1)), damage(ev, other).length > 0]).toEqual([[], true]);
    expect(hidden(b)).toEqual(['e3']);
  });

  it('숨은 것을 따로 겨눈 공격과 기술과 합격기는 다른 적에게 간다', () => {
    const ways: [string, (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>][] = [
      ['기본 공격', (_, u) => ({ warrior: hit(u) })],
      ['연타', (b, u) => ({ warrior: cast(hero(b, 'warrior'), 'double', u) })],
      ['화염부', (b, u) => ({ mage: cast(hero(b, 'mage'), 'fire', u) })],
      ['월영보', (b, u) => ({ rogue: cast(hero(b, 'rogue'), 'backstab', u) })],
      ['십자베기', (_, u) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) })],
    ];
    for (const [name, orders] of ways) {
      const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 });
      b.momentum = 100;
      const u = foe(b, 1);
      const ev = still(b, orders(b, u));
      expect(damage(ev, u), name).toEqual([]);
      expect(all(ev, 'damage').some((e) => foes(b).some((x) => x.uid === e.uid)), name).toBe(true);
    }
  });

  it('모두를 때리는 기술과 합격기는 숨은 것에도 닿는다', () => {
    const ways: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['벼락', (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') })],
      ['땅울림', (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake') })],
      ['불칼', () => ({ warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) })],
    ];
    for (const [name, orders] of ways) {
      const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 });
      b.momentum = 100;
      const ev = still(b, orders(b));
      for (const u of foes(b)) expect(damage(ev, u, 'skill').length, name).toBe(1);
    }
  });

  it('적들 사이로 흩어지는 합격기는 숨은 것에도 튄다', () => {
    const struck = [0, 1, 2, 3].map(() => {
      const b = tucked(['anemone', 'pony']);
      b.momentum = 100;
      return damage(still(b, { rogue: does({ kind: 'combo', combo: 'firedance', mate: 'mage' }) }), foe(b, 1), 'skill').length;
    });
    expect(sum(struck)).toBeGreaterThan(0);
  });

  it('말미잘이 굳거나 쓰러지면 그 자리에서 드러난다', () => {
    const ways: [string, (b: Battle) => Order][] = [
      ['굳음', (b) => cast(hero(b, 'mage'), 'shock', foe(b))],
      ['쓰러짐', (b) => cast(hero(b, 'mage'), 'fire', frail(foe(b)))],
    ];
    for (const [name, order] of ways) {
      const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 });
      quick(hero(b, 'mage'));
      const u = foe(b, 1);
      expect(hidden(b), name).toEqual([u.uid]);
      const ev = still(b, { mage: order(b), warrior: hit(u) });
      expect(canAct(foe(b)), name).toBe(false);
      expect(damage(ev, u).length, name).toBe(1);
    }
  });

  it('굳은 채 턴을 맞은 말미잘은 아무것도 숨기지 못한다', () => {
    const b = pit(['warrior', 'mage'], ['anemone', 'pony', 'pony']);
    foe(b).status.stun = 3;
    still(b);
    expect([canAct(foe(b)), hidden(b)]).toEqual([false, []]);
  });

  it('말미잘끼리는 숨기지 않는다. 둘이면 다른 적을 하나씩 숨긴다', () => {
    expect(hidden(tucked(['anemone', 'anemone'], { 0: 0.2 }))).toEqual([]);
    expect(hidden(tucked(['anemone', 'anemone', 'pony'], { 0: 0.2 }))).toEqual(['e3']);
    expect(hidden(tucked(['anemone', 'anemone', 'pony', 'pony', 'pony'], { 3: 0.5, 4: 0.3 }))).toEqual(['e4', 'e5']);
  });

  it('숨은 것과 말미잘만 남으면 앞줄의 사람도 말미잘을 칠 수 있다', () => {
    const b = tucked(['anemone', 'pony']);
    expect(foe(b).row).toBe(1);
    expect(open(b)).toEqual(['e1']);
    expect(damage(still(b, { warrior: hit(foe(b)) }), foe(b)).length).toBe(1);
  });

  it('숨은 것도 덤비고, 덤비면 되받아 맞는다', () => {
    const b = tucked(['anemone', 'pony'], {}, ['warrior']);
    const u = foe(b, 1);
    expect(hidden(b)).toEqual([u.uid]);
    freeze(b);
    u.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect(damage(ev, u).length).toBe(1);
  });

  it('어지러워 아무나 치는 사람도 숨은 것은 치지 못한다', () => {
    const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 });
    const u = foe(b, 1);
    for (let i = 0; i < 12; i++) {
      Object.assign(hero(b, 'mage').status, { dizzy: 9 });
      expect(hidden(b)).toEqual([u.uid]);
      expect(damage(still(b, { mage: cast(hero(b, 'mage'), 'fire', u) }), u)).toEqual([]);
      hero(b, 'mage').mp = hero(b, 'mage').maxMp;
    }
  });

  it('촉수 속에 숨은 것에게는 떡을 건네지 못한다', () => {
    const b = tucked(['anemone', 'pony', 'pony'], { 1: 0.5 });
    b.feeds = true;
    expect(feedable(b).map((u) => u.uid)).toEqual(['e1', 'e3']);
  });
});

describe('짝 찾기', () => {
  const pair = (mobs: DenMob[] = ['sock', 'sock']): Battle => hardy(pit(['warrior', 'rogue'], mobs));
  const left = (ev: BattleEvent[]): string[] => all(ev, 'leave').map((e) => e.uid);

  it('한 짝이 쓰러진 턴이 끝나면 남은 짝이 떠나고, 떠난 것에게서는 얻을 것이 없다', () => {
    const b = pair();
    const ev = still(b, { warrior: hit(frail(foe(b))) });
    expect([left(ev), b.over, b.slain]).toEqual([['e2'], 'win', ['sock']]);
    // 얻은 경험은 쓰러뜨린 하나의 몫뿐이다
    expect(all(ev, 'exp').map((e) => e.uid)).toEqual(['warrior', 'rogue']);
  });

  it('떠나기 전까지는 그 턴에도 덤빈다', () => {
    const b = pair();
    quick(hero(b, 'warrior'));
    freeze(b);
    foe(b, 1).plan = { kind: 'attack' };
    const ev = turn(b, { warrior: hit(frail(foe(b))) });
    expect(prey(ev, foe(b, 1)).length).toBe(1);
    expect(at(ev, { t: 'leave', uid: 'e2' })).toBeGreaterThan(at(ev, { t: 'melee', uid: 'e2' }));
  });

  it('한 턴에 둘 다 쓰러뜨리면 둘 다 얻는다', () => {
    const b = pair();
    const ev = still(b, { warrior: hit(frail(foe(b))), rogue: hit(frail(foe(b, 1))) });
    expect([left(ev), b.over, b.slain]).toEqual([[], 'win', ['sock', 'sock']]);
  });

  it('턴이 끝날 때 독으로 쓰러져도 남은 짝은 그 턴에 떠난다', () => {
    const b = pair(['sock', 'sock', 'onion']);
    Object.assign(foe(b), { hp: 1, status: { poison: 3 }, sting: { poison: 500 } });
    expect(left(still(b))).toEqual(['e2']);
    expect([b.over, living(b, 'enemy').map((u) => u.uid)]).toEqual([null, ['e3']]);
  });

  it('둘 이상 남아 있으면 떠나지 않는다', () => {
    const b = pair(['sock', 'sock', 'sock', 'sock']);
    expect(left(still(b))).toEqual([]);
    expect(left(still(b, { warrior: hit(frail(foe(b))), rogue: hit(frail(foe(b, 1))) }))).toEqual([]);
    expect(left(still(b, { warrior: hit(frail(foe(b, 2))) }))).toEqual(['e4']);
  });

  it('처음부터 하나뿐이면 떠나지 않는다', () => {
    const b = pair(['sock', 'skein']);
    for (let i = 0; i < 4; i++) expect(left(still(b))).toEqual([]);
  });

  it('굳은 채로는 떠나지 못하고, 풀리는 턴에 떠난다', () => {
    const b = pair(['sock', 'sock', 'onion']);
    foe(b, 1).status.stun = 3;
    expect(left(still(b, { warrior: hit(frail(foe(b))) }))).toEqual([]);
    expect(left(still(b))).toEqual([]);
    // 이 턴이 끝날 때 몸이 풀린다
    expect(left(still(b))).toEqual(['e2']);
  });

  it('한 짝이 떡을 받아먹고 따라가도 남은 짝은 떠난다', () => {
    const joined = [1, 2, 3, 4, 5, 6, 7, 8].flatMap((seed) => {
      const b = hardy(tough(stage({ heroes: ['warrior'], mobs: ['sock', 'sock'], seed, more: { feeds: true } })));
      frail(foe(b));
      const ev = still(b, { warrior: does({ kind: 'feed', target: 'e1' }) });
      return all(ev, 'feed')[0]!.joins ? [[left(ev), b.over, b.slain, b.tamed]] : [];
    });
    expect(joined.length).toBeGreaterThan(0);
    for (const x of joined) expect(x).toEqual([['e1', 'e2'], 'win', ['sock'], ['sock']]);
  });
});

describe('실 엮기', () => {
  const { by } = TRAITS.snarl;
  const woven = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['skein', 'onion']): Battle => hardy(pit(heroes, mobs));
  const tied = (b: Battle): string[] => living(b, 'ally').filter((u) => has(u, 'snagged')).map((u) => u.uid);
  /** 이번 턴에 엮인 두 사람을 정한다 */
  const knit = (b: Battle, ...two: ClassId[]): Battle => {
    for (const u of living(b, 'ally')) {
      delete u.status.snagged;
      if (two.includes(u.cls!)) u.status.snagged = 1;
    }
    return b;
  };
  /** 양파 하나가 이 사람을 치는 턴 */
  const struck = (b: Battle, to: ClassId, orders: Partial<Record<ClassId, Order>> = {}, atk = 1_000): BattleEvent[] => {
    freeze(b);
    Object.assign(foe(b, 1), { atk, plan: { kind: 'attack', target: to } });
    return turn(b, orders);
  };

  it('턴마다 우리 두 사람을 새로 엮는다', () => {
    const b = woven();
    const pairs = new Set<string>();
    for (let i = 0; i < 25; i++) {
      expect(tied(b).length).toBe(2);
      pairs.add(tied(b).join());
      still(b);
    }
    expect(pairs.size).toBeGreaterThan(3);
  });

  it('한 사람이 맞으면 다른 사람도 정한 몫만큼 다치고, 다시 나뉘지 않는다', () => {
    const b = knit(woven(), 'warrior', 'mage');
    const ev = struck(b, 'warrior');
    const [n, ...more] = damage(ev, hero(b, 'warrior'));
    expect([n! > 100, more, damage(ev, hero(b, 'mage'))]).toEqual([true, [], [Math.round(n! * by)]]);
    expect([damage(ev, hero(b, 'rogue')), damage(ev, hero(b, 'taoist'))]).toEqual([[], []]);
  });

  it('엮이지 않은 사람이 맞으면 아무도 나누지 않는다', () => {
    const b = knit(woven(), 'rogue', 'mage');
    const ev = struck(b, 'warrior');
    expect(all(ev, 'damage').map((e) => e.uid)).toEqual(['warrior']);
  });

  it('둘이 함께 맞으면 저마다 맞은 만큼을 한 번씩 나눈다', () => {
    const b = knit(woven(['warrior', 'rogue'], ['skein', 'stakemask']), 'warrior', 'rogue');
    freeze(b);
    Object.assign(foe(b, 1), { atk: 1_000, plan: { kind: 'skill', skill: 'whipcrack' } });
    const ev = turn(b);
    const [w, r] = [damage(ev, hero(b, 'warrior')), damage(ev, hero(b, 'rogue'))];
    const [one, two] = [damage(ev, hero(b, 'warrior'), 'skill')[0]!, damage(ev, hero(b, 'rogue'), 'skill')[0]!];
    expect(w).toEqual([one, Math.round(two * by)]);
    expect(r).toEqual([Math.round(one * by), two]);
  });

  it('막아서 덜 다치면 나누는 것도 준다', () => {
    const shares = (['normal', 'guard'] as const).map((stance) => {
      const b = knit(woven(), 'warrior', 'mage');
      const ev = struck(b, 'warrior', { warrior: does({ kind: 'rest' }, stance) });
      const [n, share] = [damage(ev, hero(b, 'warrior'))[0]!, damage(ev, hero(b, 'mage'))[0]!];
      expect(share, stance).toBe(Math.round(n * by));
      return share;
    });
    expect(near(shares[1]!, shares[0]! * STANCES.guard.take)).toBe(true);
  });

  it('무적인 사람이 맞으면 나눌 것이 없고, 무적인 짝은 나눠 받지 않는다', () => {
    const one = knit(woven(), 'warrior', 'mage');
    hero(one, 'warrior').status.vajra = 1;
    expect(all(struck(one, 'warrior'), 'damage')).toEqual([]);
    const two = knit(woven(), 'warrior', 'mage');
    hero(two, 'mage').status.vajra = 1;
    const ev = struck(two, 'warrior');
    expect([damage(ev, hero(two, 'warrior')).length, damage(ev, hero(two, 'mage'))]).toEqual([1, []]);
  });

  it('나눠 받은 피해만으로는 쓰러지지 않는다', () => {
    const b = knit(woven(), 'warrior', 'mage');
    hero(b, 'mage').hp = 5;
    const ev = struck(b, 'warrior');
    expect([fell(ev, hero(b, 'mage')), hero(b, 'mage').hp]).toEqual([false, 1]);
  });

  it('맞고 쓰러진 사람의 짝은 실제로 깎인 체력에서 나눈다', () => {
    const b = knit(woven(), 'warrior', 'mage');
    hero(b, 'warrior').hp = 200;
    const ev = struck(b, 'warrior', {}, 50_000);
    expect([fell(ev, hero(b, 'warrior')), damage(ev, hero(b, 'mage'))]).toEqual([true, [200 * by]]);
  });

  it('뜨개실이 굳거나 쓰러지면 그 자리에서 풀려, 뒤에 맞은 것은 나뉘지 않는다', () => {
    const ways: [string, (b: Battle) => Order][] = [
      ['굳음', (b) => cast(hero(b, 'mage'), 'shock', foe(b))],
      ['쓰러짐', (b) => cast(hero(b, 'mage'), 'fire', frail(foe(b)))],
    ];
    for (const [name, order] of ways) {
      const b = knit(woven(), 'warrior', 'rogue');
      quick(hero(b, 'mage'));
      const ev = struck(b, 'warrior', { mage: order(b) });
      expect(marks(ev, 'snagged', false).sort(), name).toEqual(['rogue', 'warrior']);
      expect([damage(ev, hero(b, 'warrior')).length, damage(ev, hero(b, 'rogue'))], name).toEqual([1, []]);
    }
  });

  it('굳은 채 턴을 맞은 뜨개실은 엮지 못한다', () => {
    const b = woven();
    foe(b).status.stun = 3;
    still(b);
    expect([canAct(foe(b)), tied(b)]).toEqual([false, []]);
  });

  it('뜨개실이 둘이어도 한 쌍만 엮는다. 하나를 잡아도 남은 것이 쥐고 있다', () => {
    const b = woven(PARTY, ['skein', 'skein']);
    for (let i = 0; i < 6; i++) {
      expect(tied(b).length).toBe(2);
      still(b);
    }
    const ev = still(b, { mage: cast(quick(hero(b, 'mage')), 'fire', frail(foe(b))) });
    expect(at(ev, { t: 'status', status: 'snagged', on: false })).toBeGreaterThan(at(ev, { t: 'act', uid: 'taoist' }));
    expect(tied(b).length).toBe(2);
  });

  it('둘만 있으면 그 둘을 엮고, 혼자면 엮지 못한다', () => {
    expect(tied(woven(['warrior', 'mage']))).toEqual(['warrior', 'mage']);
    expect(tied(woven(['warrior']))).toEqual([]);
    const b = woven(['warrior', 'mage']);
    hero(b, 'mage').hp = 0;
    still(b);
    expect(tied(b)).toEqual([]);
  });

  it('독과 화상은 나누지 않는다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = knit(woven(), 'warrior', 'mage');
      Object.assign(hero(b, 'warrior'), { status: { snagged: 1, [s]: 3 }, sting: { [s]: 500 } });
      const ev = still(b);
      expect([damage(ev, hero(b, 'warrior')).length, damage(ev, hero(b, 'mage'))], s).toEqual([1, []]);
    }
  });

  it('정화로는 풀리지 않는다', () => {
    const b = knit(woven(), 'warrior', 'mage');
    quick(hero(b, 'taoist'));
    const ev = struck(b, 'warrior', { taoist: cast(hero(b, 'taoist'), 'purify') });
    expect(damage(ev, hero(b, 'mage')).length).toBe(1);
  });
});

describe('겹겹 껍질', () => {
  const { hits, turns } = TRAITS.peel;
  const wrapped = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['onion', 'onion']): Battle => hardy(pit(heroes, mobs));
  /** 이 적에게 남은 껍질. 벗겨질 때마다 알린 것이다 */
  const left = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'shell').filter((e) => e.uid === u.uid).map((e) => e.left);

  it('껍질이 남은 동안 한 대에 한 겹만 벗겨진다', () => {
    const b = wrapped();
    const [m, u] = [hero(b, 'mage'), foe(b)];
    for (let n = hits - 1; n >= 0; n--) expect(left(still(b, { mage: cast(m, 'fire', u) }), u)).toEqual([n]);
    expect(left(still(b, { mage: cast(m, 'fire', u) }), u)).toEqual([]);
  });

  it('껍질이 남은 동안에는 맞아도 여느 껍데기처럼 거의 다치지 않는다', () => {
    const b = wrapped();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const bare = pit(['warrior'], ['skein']);
    const full = (blow(bare, hero(bare, 'warrior'), foe(bare)) * w.atk) / 1_000;
    for (let i = 0; i < hits; i++) {
      expect(near(damage(still(b, { warrior: hit(u) }), u)[0]!, full * TRAITS.shell.by, 0.08), `${i + 1}번째`).toBe(true);
      delete w.status.sooty;
    }
  });

  it('모두 벗겨진 뒤에는 제대로 다친다', () => {
    const b = wrapped();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    for (let i = 0; i < hits; i++) still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    const [n] = damage(still(b, { warrior: hit(u) }), u);
    // 같은 방어도의 벌거벗은 적에게 치는 만큼이다
    const bare = pit(['warrior'], ['skein']);
    expect(near(n!, (blow(bare, hero(bare, 'warrior'), foe(bare)) * w.atk) / 1_000, 0.08)).toBe(true);
  });

  it('여러 번 치는 기술은 맞힌 수만큼, 모두를 때리는 기술은 저마다 한 겹씩 벗긴다', () => {
    const b = wrapped();
    // 첫 대에 눈이 흐려지므로 빗나가지 않는 노리개를 단다
    hero(b, 'warrior').charm = 'owleye';
    const thrice = still(b, { warrior: cast(hero(b, 'warrior'), 'double', foe(b)) });
    expect(left(thrice, foe(b))).toEqual([2, 1, 0]);
    const wide = wrapped();
    const ev = still(wide, { mage: cast(hero(wide, 'mage'), 'thunder') });
    expect(foes(wide).map((u) => left(ev, u))).toEqual([[hits - 1], [hits - 1]]);
  });

  it('마지막 겹까지 벗겨지면 그 턴 동안 무너진다', () => {
    const b = wrapped();
    const u = foe(b);
    const m = quick(hero(b, 'mage'));
    const falls = Array.from({ length: hits }, () => marks(still(b, { mage: cast(m, 'fire', u) }), 'broken'));
    expect(falls).toEqual([[], [], [u.uid]]);
    expect(has(u, 'broken')).toBe(false);
  });

  it('마지막 겹이 벗겨졌을 때의 기록도 껍질이라고 적는다', () => {
    const b = hardy(stage({ heroes: ['warrior'], mobs: ['onion'], more: { loop: 1 } }));
    foe(b).mem.shell = 1;
    expect(said(turn(b, { warrior: hit(foe(b)) }))).toContain('껍질이 다 벗겨졌다');
  });

  it('빗나가면 벗겨지지 않는다', () => {
    const b = wrapped();
    const u = Object.assign(foe(b), { evade: 1 });
    expect(left(still(b, { warrior: hit(u) }), u)).toEqual([]);
  });

  it('가까이서 벗긴 사람은 앞이 흐려지고, 멀리서 벗기면 흐려지지 않는다', () => {
    const fogged = (order: (b: Battle, u: Unit) => Partial<Record<ClassId, Order>>): string[] => {
      const b = wrapped();
      b.momentum = 100;
      const ev = still(b, order(b, foe(b)));
      expect(left(ev, foe(b)).length).toBeGreaterThan(0);
      return [...new Set(marks(ev, 'sooty'))];
    };
    expect(fogged((_, u) => ({ warrior: hit(u) }))).toEqual(['warrior']);
    expect(fogged((_, u) => ({ mage: hit(u) }))).toEqual(['mage']);
    expect(fogged((b, u) => ({ rogue: cast(hero(b, 'rogue'), 'dance', u) }))).toEqual(['rogue']);
    expect(fogged((b, u) => ({ mage: cast(hero(b, 'mage'), 'fire', u) }))).toEqual([]);
    expect(fogged((b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }))).toEqual([]);
    expect(fogged((b, u) => ({ rogue: cast(hero(b, 'rogue'), 'backstab', u) }))).toEqual([]);
    expect(fogged((_, u) => ({ warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }) }))).toEqual([]);
  });

  it('흐려진 눈은 다음 턴까지 가고 맑아진다', () => {
    const b = wrapped();
    const w = hero(b, 'warrior');
    still(b, { warrior: hit(foe(b)) });
    for (let i = 0; i < turns; i++) {
      expect(has(w, 'sooty')).toBe(true);
      still(b);
    }
    expect(has(w, 'sooty')).toBe(false);
  });

  it('속이 드러난 것은 가까이서 쳐도 눈이 맵지 않다', () => {
    const b = wrapped();
    const u = foe(b);
    for (let i = 0; i < hits; i++) still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(u.mem.shell).toBe(0);
    expect(marks(still(b, { warrior: hit(u) }), 'sooty')).toEqual([]);
  });

  it('되받아쳐서 벗겨도 눈이 흐려지고, 무적인 사람은 흐려지지 않는다', () => {
    const b = wrapped(['warrior', 'mage']);
    const u = foe(b);
    freeze(b);
    u.plan = { kind: 'attack', target: 'warrior' };
    const ev = turn(b, { warrior: hit(u, 'counter') });
    expect([left(ev, u), marks(ev, 'sooty')]).toEqual([[hits - 1], ['warrior']]);
    const safe = wrapped();
    hero(safe, 'warrior').status.vajra = 1;
    expect(marks(still(safe, { warrior: hit(foe(safe)) }), 'sooty')).toEqual([]);
  });

  it('독과 화상은 껍질을 벗기지 않고 그대로 듣는다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = wrapped();
      const u = Object.assign(foe(b), { status: { [s]: 3 }, sting: { [s]: 500 } });
      const ev = still(b);
      expect([left(ev, u), damage(ev, u, s)], s).toEqual([[], [500]]);
    }
  });

  it('벗겨질수록 모습이 바뀌고, 머리 위에 남은 겹을 알린다', () => {
    const b = wrapped();
    const u = foe(b);
    const seen = [u.form];
    const said = [u.tell!.text];
    for (let i = 0; i < hits; i++) {
      still(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
      seen.push(u.form);
      said.push(u.tell!.text);
    }
    expect(seen).toEqual([0, 1, 2, 2]);
    expect(new Set(said).size).toBe(hits + 1);
  });
});

describe('제멋대로', () => {
  const { by, hits, turns } = TRAITS.aloof;
  const { leaves } = traitIn('alleycat', 'aloof');
  const cat = (heroes: ClassId[] = PARTY, mobs: DenMob[] = ['alleycat', 'onion']): Battle => hardy(pit(heroes, mobs));
  const left = (ev: BattleEvent[]): string[] => all(ev, 'leave').map((e) => e.uid);

  it('건드리지 않으면 덤비지 않다가, 정한 턴이 지나면 가방에 선물을 두고 떠난다', () => {
    const b = cat();
    const had = b.bag[leaves.item];
    for (let i = 1; i <= turns; i++) {
      expect([foe(b).gone, b.bag[leaves.item]], `${i}턴`).toEqual([false, had]);
      const ev = turn(b, { warrior: hit(foe(b, 1)) });
      expect([prey(ev, foe(b)), left(ev)], `${i}턴`).toEqual([[], i === turns ? ['e1'] : []]);
    }
    expect([b.bag[leaves.item], b.slain, b.over]).toEqual([had + 1, [], null]);
  });

  it('건드리면 다음 턴부터 정한 힘으로 여러 번씩 할퀴고 떠나지 않는다', () => {
    const b = cat(['warrior']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    still(b, { warrior: hit(u) });
    u.atk = 1_000;
    foe(b, 1).status.stun = 99;
    for (let i = 0; i < turns + 2; i++) {
      const dealt = damage(turn(b), w);
      expect(dealt.length).toBe(hits);
      for (const n of dealt) expect(near(n, blow(b, u, w) * by, 0.08)).toBe(true);
    }
    expect([u.gone, b.bag[leaves.item]]).toEqual([false, 2]);
  });

  it('모두를 때리는 기술이나 독으로 다쳐도 건드린 것이다', () => {
    const stirred = (go: (b: Battle, u: Unit) => void): boolean => {
      const b = cat();
      go(b, foe(b));
      return prey(turn(b), foe(b)).length > 0;
    };
    expect(stirred((b) => void still(b))).toBe(false);
    expect(stirred((b) => void still(b, { mage: cast(hero(b, 'mage'), 'thunder') }))).toBe(true);
    expect(stirred((b, u) => {
      Object.assign(u, { status: { poison: 2 }, sting: { poison: 50 } });
      still(b);
    })).toBe(true);
  });

  it('빗나가거나 다치지 않는 기술만 걸면 건드린 것이 아니다', () => {
    const [missed, cursed] = [cat(), cat()];
    foe(missed).evade = 1;
    still(missed, { warrior: hit(foe(missed)) });
    still(cursed, { taoist: cast(hero(cursed, 'taoist'), 'curse', foe(cursed)) });
    for (const b of [missed, cursed]) expect(prey(turn(b), foe(b))).toEqual([]);
  });

  it('고른 적이 먼저 쓰러져도 대신 건드리지 않는다', () => {
    const b = cat(PARTY, ['alleycat', 'pony', 'pony']);
    quick(hero(b, 'warrior'));
    frail(foe(b, 1));
    const ev = still(b, { warrior: hit(foe(b, 1)), rogue: hit(foe(b, 1)), mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    expect([damage(ev, foe(b)), damage(ev, foe(b, 2)).length]).toEqual([[], 2]);
  });

  it('저만 남으면 기다리지 않고 그 턴에 선물을 두고 떠나 이긴다', () => {
    const b = cat(['warrior'], ['alleycat', 'pony']);
    const had = b.bag[leaves.item];
    const ev = still(b, { warrior: hit(frail(foe(b, 1))) });
    expect([left(ev), b.bag[leaves.item], b.over, b.slain]).toEqual([['e1'], had + 1, 'win', ['pony']]);
  });

  it('건드린 것은 저만 남아도 떠나지 않아 잡아야 이긴다', () => {
    const b = cat(['warrior'], ['alleycat', 'pony']);
    still(b, { warrior: hit(foe(b)) });
    still(b, { warrior: hit(frail(foe(b, 1))) });
    for (let i = 0; i < turns; i++) still(b);
    expect([foe(b).gone, b.over]).toEqual([false, null]);
    still(b, { warrior: hit(frail(foe(b))) });
    expect([b.over, b.slain]).toEqual(['win', ['pony', 'alleycat']]);
  });

  it('굳어 있는 턴은 떠날 날에 세지 않고, 굳히기만 해서는 성내지 않는다', () => {
    const b = cat();
    quick(hero(b, 'mage'));
    const gone: string[][] = [];
    // 다음 턴까지 묶으므로 두 턴이 늦어진다
    for (let i = 0; i < turns + 2; i++) gone.push(left(still(b, i === 0 ? { mage: cast(hero(b, 'mage'), 'shock', foe(b)) } : {})));
    expect(gone.findIndex((x) => x.length > 0)).toBe(turns);
  });

  it('떡을 건네면 길들고, 받아먹기만 해도 성내지 않는다', () => {
    const seen = new Set<boolean>();
    for (let seed = 1; seed <= 30; seed++) {
      const b = hardy(tough(stage({ heroes: ['warrior'], mobs: ['alleycat', 'pony'], seed, more: { feeds: true } })));
      // 다쳐 있을수록 잘 따라온다. 두 쪽이 다 나올 만큼만 다치게 해 둔다
      foe(b).hp = foe(b).maxHp / 2;
      const had = b.bag[leaves.item];
      const { joins } = all(still(b, { warrior: does({ kind: 'feed', target: 'e1' }) }), 'feed')[0]!;
      seen.add(joins);
      // 건넨 떡만 줄어든다
      expect([b.tamed, foe(b).gone, b.bag.meat]).toEqual([joins ? ['alleycat'] : [], joins, had - 1]);
      if (!joins) expect(prey(turn(b), foe(b))).toEqual([]);
    }
    expect(seen.size).toBe(2);
  });
});

describe('열두 띠의 길동무', () => {
  const NEW = Object.values(ZODIAC).flatMap((d) => Object.keys(d.mobs) as DenMob[]);
  /** 길동무를 데리고 가만히 선 적과 마주한다 */
  const beside = (mob: DenMob, mobs: MobId[] = ['fox', 'fox', 'firefox'], seed = 7): Battle => {
    const b = stage({ heroes: PARTY, mobs, seed, more: { buddy: { mob, stage: 1 } } });
    calm(b);
    return b;
  };
  const helped = (ev: BattleEvent[]): BattleEvent[] => {
    const from = at(ev, { t: 'buddy' });
    return from < 0 ? [] : ev.slice(from, at(ev, { t: 'leave', uid: BUDDY }) + 1);
  };
  /** 사람들이 다치고 마력이 빈 채로 거든 일 */
  const lent = (mob: DenMob, seed = 7): { b: Battle; ev: BattleEvent[] } => {
    const b = beside(mob, undefined, seed);
    for (const u of living(b, 'ally')) Object.assign(u, { hp: Math.round(u.maxHp * 0.6), mp: 0 });
    return { b, ev: helped(still(b)) };
  };

  it('열여섯 모두 따라올 수 있고, 거들 때 제 기술을 쓴다', () => {
    expect(NEW.length).toBe(16);
    for (const mob of NEW) {
      expect(followable(mob), mob).toBe(true);
      const used = all(lent(mob).ev, 'mobskill');
      expect(used.map((e) => e.uid), mob).toEqual([BUDDY]);
      expect(helpsOf(mob), mob).toContain(used[0]!.skill);
    }
  });

  it('치는 것은 닿는 만큼의 적을 친다', () => {
    for (const mob of NEW) {
      const [id] = helpsOf(mob);
      const { power, reach } = MOB_SKILLS[id!];
      if (power === 0) continue;
      const { b, ev } = lent(mob);
      const struck = foes(b).filter((u) => damage(ev, u).length > 0);
      const line = foes(b).filter((u) => u.row === 0).length;
      expect(struck.length, mob).toBe(reach === 'all' ? 3 : reach === 'front' ? line : 1);
    }
  });

  it('뱀딸기는 모두를 고치고, 방패연은 막아 주고, 뱀주사위는 기세를 올리고, 길고양이는 물건을 두고 간다', () => {
    const berry = lent('snakeberry');
    const { heal } = MOB_SKILLS[helpsOf('snakeberry')[0]!];
    const w = hero(berry.b, 'warrior');
    expect(all(berry.ev, 'heal').map((e) => e.uid)).toEqual(PARTY);
    expect(near(all(berry.ev, 'heal')[0]!.amount, w.maxHp * heal! * NURSE * BOND[0].force, 0.02)).toBe(true);
    const kite = lent('shieldkite');
    const { gives } = MOB_SKILLS[helpsOf('shieldkite')[0]!];
    expect(marks(kite.ev, gives!.status)).toEqual(PARTY);
    expect(all(lent('dicesnake').ev, 'momentum')[0]!.value).toBeGreaterThan(0);
    const { b } = lent('alleycat');
    const { brings, uses } = MOB_SKILLS[helpsOf('alleycat')[0]!];
    expect(b.bag[brings!]).toBe(3);
    for (let i = 0; i < 12; i++) still(b);
    expect(b.bag[brings!]).toBe(2 + uses!);
  });

  it('양파는 가까이서 친 사람이 아니라 앞줄의 적의 눈을 맵게 한다', () => {
    const fogged = [1, 2, 3, 4, 5, 6].flatMap((seed) => marks(lent('onion', seed).ev, 'sooty'));
    expect(fogged.length).toBeGreaterThan(0);
    for (const uid of fogged) expect(uid[0]).toBe('e');
  });

  it('쉬는 길고양이는 깨우지 않고, 하나만 치는 것은 촉수 속에 숨은 것을 겨누지 않는다', () => {
    for (const mob of ['stingkite', 'yutstick', 'pony'] as const) {
      const b = beside(mob, ['alleycat', 'pony']);
      expect(damage(helped(still(b)), foe(b)), mob).toEqual([]);
    }
    const b = beside('pony', ['anemone', 'pony']);
    // 길동무는 가장 다친 적을 고른다. 숨은 것이 그보다 더 다쳤어도 고르지 않는다
    foe(b, 1).hp = foe(b, 1).maxHp / 2;
    const ev = helped(still(b));
    expect([damage(ev, foe(b)).length, damage(ev, foe(b, 1))]).toEqual([1, []]);
  });

  it('조랑말은 길동무를 차지 않고, 다음 턴에 엉뚱한 사람도 차지 않는다', () => {
    const b = beside('sock', ['pony']);
    const ev = [...still(b), ...still(b)];
    expect(damage(helped(ev), foe(b)).length).toBe(1);
    expect(prey(ev, foe(b))).toEqual([]);
  });
});
