import { describe, expect, it } from 'vitest';
import { chooseOrders, loyalty } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { look } from '../src/core/ai/view';
import { foresee } from '../src/core/ai/foresee';
import { forecast, has, living, mayNumb, plainDamage, portions, unitOf } from '../src/core/battle';
import type { Battle, ClassId, DenMob, MobId, Order, SkillId, Unit } from '../src/core/types';
import { followable, helpsOf } from '../src/data/buddies';
import { SPIRITS } from '../src/data/classes';
import { MOBS } from '../src/data/mobs';
import { MOB_SKILLS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { advice, outcome, thwarted } from '../src/ui/advice';
import { PARTY, REST, all, cast, damage, does, fell, foe, foes, frail, freeze, hardy, hero, hit, near, plan, quick, rule, stage, still, tough, turn, used } from './kit';

// 원숭이, 닭, 개, 돼지의 마당에서 규칙이 서로 부딪칠 때. 저마다의 규칙은 따로 본다

const ring = (mobs: DenMob[], heroes = PARTY, seed = 7): Battle => hardy(tough(stage({ heroes, mobs, seed })));

describe('신이 굳었을 때', () => {
  it('덮치려던 원숭이를 굳히면 다음 턴으로 미룰 뿐이다', () => {
    const d = rule('rpsmonkey', 'hands');
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['rpsmonkey'], boss: 'rpsmonkey' })));
    const u = foe(b);
    const losing = d.hands[(u.mem.hand! + 1) % d.hands.length]!.pose;
    Object.assign(u.mem, { lost: d.rounds - 1 });
    turn(b, Object.fromEntries(living(b, 'ally').map((x) => [x.uid, does({ kind: 'rest' }, losing)])));
    expect(plan(u)).toBe(d.gloat);
    quick(hero(b, 'mage'));
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([used(ev, u), plan(u)]).toEqual([[], d.gloat]);
    expect(used(turn(b), u)).toEqual([d.gloat]);
    expect(plan(u)).not.toBe(d.gloat);
  });

  it('도중에 굳은 턴은 개가 심심해하는 턴으로 세지 않는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['balldog'], boss: 'balldog' })));
    quick(hero(b, 'mage'));
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect(foe(b).mem.bored).toBe(0);
    turn(b);
    expect(foe(b).mem.bored).toBe(1);
  });
});

describe('돼지의 점괘', () => {
  const open = (seed: number): Battle => hardy(tough(stage({ heroes: PARTY, mobs: ['lotpig'], boss: 'lotpig', seed })));
  const drew = (b: Battle, s: 'blessed' | 'jinxed'): Unit => living(b, 'ally').find((x) => has(x, s))!;

  it('굳어서 받지 못한 대길은 다음 턴에 온다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const b = open(seed);
      const u = drew(b, 'jinxed');
      // 이번 턴이 끝날 때 굳어 있어야 점괘를 받지 못한다
      Object.assign(u.status, { stun: 2 });
      Object.assign(foe(b).mem, { owed: Number(foe(b).mem.bad), bad: 0 });
      turn(b);
      expect([has(u, 'blessed'), drew(b, 'blessed').uid === u.uid], `${seed}`).toEqual([false, false]);
      // 기다리는 동안에는 새 흉이 없어, 남이 쉬어도 약속이 밀려나지 않는다
      expect(living(b, 'ally').some((x) => has(x, 'jinxed')), `${seed}`).toBe(false);
      turn(b);
      expect(drew(b, 'blessed').uid, `${seed}`).toBe(u.uid);
    }
  });

  it('쉬고 나서 쓰러진 사람의 흉도 돼지가 삼킨다', () => {
    const b = open(3);
    const u = frail(quick(drew(b, 'jinxed')));
    Object.assign(foe(b), { atk: 1_000_000, plan: { kind: 'attack', target: u.uid }, stance: 'normal' });
    for (const x of living(b, 'ally')) if (x !== u) x.row = 1;
    u.row = 0;
    const ev = turn(b);
    expect([fell(ev, u), foe(b).mem.gauge]).toEqual([true, 1]);
  });
});

describe('돼지가 탓하지 않는 사람과 다치지 않는 사람', () => {
  const open = (): Battle => hardy(tough(stage({ heroes: PARTY, mobs: ['lotpig'], boss: 'lotpig', seed: 3 })));

  it('흉인 사람이 굳어서 쉬지 못했으면 다음 턴에 노리지 않는다', () => {
    for (const stuck of [true, false]) {
      const b = open();
      const u = living(b, 'ally').find((x) => has(x, 'jinxed'))!;
      // 이번 턴 내내 굳어 있고 턴이 끝날 때도 아직 굳어 있다
      if (stuck) u.status.stun = 2;
      turn(b, { [u.uid]: hit(foe(b)) });
      expect(foe(b).tell?.target === u.uid, `${stuck}`).toBe(!stuck);
    }
  });

  it('금강불괴인 사람은 흉을 치고도 다치지 않는다', () => {
    for (const s of ['vajra', undefined] as const) {
      const b = open();
      const u = living(b, 'ally').find((x) => has(x, 'jinxed'))!;
      if (s) u.status[s] = 3;
      freeze(b);
      const ev = turn(b, { [u.uid]: hit(foe(b)) });
      expect([damage(ev, u).length > 0, all(ev, 'block').some((e) => e.uid === u.uid)], `${s}`).toEqual([!s, Boolean(s)]);
    }
  });
});

describe('무리의 성질이 겹칠 때', () => {
  it('제기는 아무리 여럿이 이어 차도 끝까지만 더 다친다', () => {
    const { by, most } = TRAITS.juggle;
    const b = ring(['jegi']);
    const at = (n: number): number => {
      b.landed = Array.from({ length: n }, (_, i) => ({ by: `x${i}`, to: foe(b).uid, bonus: false }));
      return plainDamage(b, hero(b, 'warrior'), foe(b), 1000, { kind: 'hit' });
    };
    const alone = at(0);
    expect([1, 2, 3, 6].map((n) => Math.round((at(n) / alone) * 100))).toEqual([1, 2, 3, 6].map((n) => Math.round(Math.min(most, 1 + by * n) * 100)));
  });

  it('꽹과리의 울림은 다른 꽹과리에 가지 않는다', () => {
    const b = ring(['gongpan', 'gongpan', 'silkie']);
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([damage(ev, foe(b, 1)).length, damage(ev, foe(b, 2)).length]).toEqual([0, 1]);
  });

  it('쓰러진 점괘통은 되돌리지 못한다', () => {
    for (const falls of [true, false]) {
      const b = ring(['lotjar', 'jegi']);
      const u = hero(b, 'rogue');
      u.status.venom = 3;
      foe(b).row = 0;
      if (falls) frail(foe(b));
      const ev = still(b, { rogue: hit(foe(b)) });
      expect([fell(ev, foe(b)), has(u, 'poison')], `${falls}`).toEqual([falls, !falls]);
    }
  });

  it('이미 덤빈 누렁이는 뒤늦게 꺼낸 먹을 것을 보지 않는다', () => {
    const b = ring(['yellowdog']);
    const u = hero(b, 'taoist');
    b.bag.meat = 1;
    quick(foe(b));
    Object.assign(foe(b), { plan: { kind: 'attack', target: 'warrior' } });
    const ev = turn(b, { taoist: does({ kind: 'item', item: 'meat', target: u.uid }) });
    expect([all(ev, 'item').length, all(ev, 'form').some((e) => e.uid === foe(b).uid)]).toEqual([1, false]);
  });
});

describe('기운은 합격기에 실리지 않는다', () => {
  const both = (art: 'loyal' | 'daybreak', from: ClassId, ready: (b: Battle, u: Unit) => void): number[] =>
    [false, true].map((duo) => {
      const amount = (on: boolean): number => {
        const b = ring(['jegi']);
        const u = hero(b, from);
        if (on) u.arts.push(art);
        ready(b, u);
        return plainDamage(b, u, foe(b), 1000, { kind: 'skill', raw: true, duo });
      };
      return Math.round((amount(true) / amount(false)) * 100) / 100;
    });

  it('의리', () => {
    expect(both('loyal', 'warrior', (b) => void (b.landed = [{ by: foe(b).uid, to: 'mage', bonus: false }]))).toEqual([1 + SPIRITS.loyal.by, 1]);
  });
  it('새벽', () => {
    expect(both('daybreak', 'mage', (_b, u) => void (u.mem.dawn = u.arts.includes('daybreak') ? 1 : 0))).toEqual([1 + SPIRITS.daybreak.by, 1]);
  });
});

it('고치는 기술이 있는 일행의 동료는 복조리부터 잡는다', () => {
  const aims = (slots: SkillId[]): number => {
    let n = 0;
    for (const mate of ['jegi', 'silkie', 'gongpan', 'mockape'] as DenMob[]) for (let seed = 1; seed <= 4; seed++) {
      const b = stage({ heroes: PARTY, mobs: ['ricesieve', mate], seed });
      // 둘 다 한 번에 쓰러진다. 누구를 먼저 없앨지만 남는다
      for (const f of foes(b)) Object.assign(frail(f), { atk: foe(b).atk, plan: { kind: 'attack' }, stance: 'normal', row: 0 });
      hero(b, 'taoist').slots = slots;
      hero(b, 'warrior').slots = ['double'];
      const rest = { taoist: REST, rogue: REST, mage: REST };
      const { cmd } = chooseOrders(b, [hero(b, 'warrior')], rest).warrior!;
      if ('target' in cmd && cmd.target === foe(b).uid) n++;
    }
    return n;
  };
  const [with_, without] = [aims(['heal', 'healall']), aims(['vajra', 'curse'])];
  expect([with_, with_ > without], `${with_}, ${without}`).toEqual([16, true]);
});

it('앞줄이 비었으면 앞으로 엎어지는 닭에 남은 사람이 모두 깔린다', () => {
  const d = rule('dawncock', 'tilt');
  const b = hardy(tough(stage({ heroes: ['mage', 'taoist'], mobs: ['dawncock'], boss: 'dawncock' })));
  Object.assign(foe(b).mem, { gauge: d.edge + d.hops - 1 });
  Object.assign(foe(b), { plan: { kind: 'idle' } });
  const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b), 1, 'assault') });
  expect(all(ev, 'mobskill').filter((e) => e.skill === d.crush).map((e) => [...e.targets].sort())).toEqual([['mage', 'taoist']]);
  expect(['mage', 'taoist'].every((c) => damage(ev, hero(b, c as ClassId)).length === 1)).toBe(true);
});

describe('바람개비 닭', () => {
  const { by } = TRAITS.vane;

  it('합격기는 누가 고르든, 어느 줄을 보든 등 뒤를 친다', () => {
    for (const side of [0, 1]) {
      const b = ring(['vanecock']);
      foe(b).mem.side = side;
      const rate = (from: Unit): number => plainDamage(b, from, foe(b), 1000, { kind: 'skill', raw: true, duo: true }) / plainDamage(b, from, { ...foe(b), mob: 'anemone', mem: {} }, 1000, { kind: 'skill', raw: true, duo: true });
      for (const c of ['warrior', 'mage'] as ClassId[]) expect(near(rate(hero(b, c)), by, 0.01), `${side}, ${c}`).toBe(true);
    }
  });

  it('다음 턴 끝에 떨어질 별은 그때 보는 줄로 예상한다', () => {
    for (const seed of [1, 2, 3, 4, 5, 6]) {
      const b = ring(['vanecock'], undefined, seed);
      const u = hero(b, 'mage');
      const order = cast(u, 'meteor', foe(b));
      const guess = forecast(b, u, order)!;
      turn(b, { mage: order });
      expect(near(damage(turn(b), foe(b))[0]!, guess, 0.1), `${seed}`).toBe(true);
    }
  });

  it('예고 없이 맞닥뜨린 턴에도 그림이 보는 쪽과 같다', () => {
    const seen = new Set<number>();
    for (let seed = 1; seed < 20; seed++) {
      const b = stage({ heroes: PARTY, mobs: ['vanecock', 'vanecock'], seed });
      for (const u of b.units.filter((x) => x.mob)) {
        expect(u.form, `${seed}`).toBe(u.mem.side);
        seen.add(u.form);
      }
    }
    expect(seen.size).toBe(2);
  });
});

describe('싸움닭', () => {
  it('저를 때린 사람이 숨으면 그 사람을 쫓는다고 알리지 않는다', () => {
    const b = ring(['gamecock'], ['warrior', 'rogue']);
    turn(b, { rogue: cast(hero(b, 'rogue'), 'hide', foe(b)) });
    expect([has(hero(b, 'rogue'), 'hide'), foe(b).tell?.target]).toEqual([true, undefined]);
  });

  it('이미 움직였을 싸움닭은 나중에 맞아도 이번 턴의 표적을 바꾸지 않는 것으로 내다본다', () => {
    for (const [spd, prey] of [[9_999, 'rogue'], [1, 'warrior']] as const) {
      const b = ring(['gamecock'], ['warrior', 'rogue', 'mage']);
      turn(b, { rogue: hit(foe(b)) });
      Object.assign(foe(b), { spd, plan: { kind: 'attack', target: 'rogue' } });
      hero(b, 'mage').spd = 1;
      expect(look(b, hero(b, 'mage'), { warrior: hit(foe(b)) }, does({ kind: 'rest' }, 'counter')).threats.map((t) => t.to), `${spd}`).toEqual([prey]);
    }
  });
});

it('앞사람이 고른 일로 복주머니가 터질 것까지 가방에 든 것으로 내다보지 않는다', () => {
  const b = ring(['luckybag', 'jegi'], ['warrior', 'rogue']);
  Object.assign(frail(foe(b)), { form: 1 });
  const { b: soon } = foresee(b, hero(b, 'rogue'), { warrior: hit(foe(b)) }, REST);
  expect([unitOf(soon, foe(b).uid).hp, soon.bag.meat - b.bag.meat]).toEqual([0, 0]);
  const had = b.bag.meat;
  turn(b, { warrior: hit(foe(b)) });
  expect(b.bag.meat).toBe(had + 1);
});

describe('명령판의 글', () => {
  const why = (order: Order, from: ClassId, to: Unit, b: Battle): string => (order.cmd.kind === 'attack' || order.cmd.kind === 'skill' || order.cmd.kind === 'combo' ? (thwarted(b, hero(b, from), order.stance, order.cmd, to)?.why ?? '') : '');

  it('점괘통에게 거는 것은 칼에 바른 독과 합격기의 것까지 되돌아온다고 알리고, 실제로 그렇다', () => {
    const b = ring(['lotjar']);
    foe(b).row = 0;
    const r = hero(b, 'rogue');
    expect(why(hit(foe(b)), 'rogue', foe(b), b)).toBe('');
    expect(why(cast(r, 'venom', foe(b)), 'rogue', foe(b), b)).toContain('중독');
    turn(b, { rogue: cast(r, 'venom', foe(b)) });
    expect([has(r, 'poison'), has(r, 'venom')]).toEqual([true, true]);
    foe(b).row = 0;
    expect(why(hit(foe(b)), 'rogue', foe(b), b)).toContain('중독');
    expect(why(hit(foe(b), 'counter'), 'rogue', foe(b), b)).toBe('');
    expect(why(does({ kind: 'combo', combo: 'stormcall', mate: 'taoist', target: foe(b).uid }), 'mage', foe(b), b)).toContain('쇠약');
  });

  it('뱀의 기운을 받은 도적에게는 점괘통을 다른 사람에게 맡기라고 알리고, 돌아올 독은 예상 피해에 넣지 않는다', () => {
    const b = ring(['lotjar']);
    foe(b).row = 0;
    const r = hero(b, 'rogue');
    const orders = [hit(foe(b)), cast(r, 'vital', foe(b))];
    const bare = orders.map((o) => forecast(b, r, o));
    r.arts.push('snakebite');
    expect(orders.map((o) => forecast(b, r, o))).toEqual(bare);
    for (const o of orders) {
      expect(why(o, 'rogue', foe(b), b)).toContain('다른 사람이 친다');
      const twin = structuredClone(b);
      turn(twin, { rogue: o });
      expect([has(hero(twin, 'rogue'), 'poison'), has(foe(twin), 'poison')]).toEqual([true, false]);
    }
    expect(why(hit(foe(b), 'counter'), 'rogue', foe(b), b)).toBe('');
  });

  it('개가 마지막 공을 물 때는 다음 턴의 첫 공격을 말하지 않는다', () => {
    const d = rule('balldog', 'fetch');
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['balldog'], boss: 'balldog' })));
    foe(b).mem.gauge = d.tires - 1;
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'fire', foe(b)) });
    expect([damage(ev, foe(b)), foe(b).mem.back === b.round, has(foe(b), 'broken')]).toEqual([[], false, true]);
  });

  it('흉인 사람에게 쉬지 않으면 노려진다고 알리고, 쉬지 않은 사람에게는 까닭을 바로 적는다', () => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['lotpig'], boss: 'lotpig' })));
    const u = living(b, 'ally').find((x) => has(x, 'jinxed'))!;
    expect(advice(b, u, false)).toContain('쉬지 않으면');
    b.bag.meat = 1;
    turn(b, { [u.uid]: does({ kind: 'item', item: 'meat', target: u.uid }) });
    if (!has(u, 'blessed')) expect(advice(b, u, false)).toContain('쉬지 않아');
    expect(foe(b).tell?.target).toBe(u.uid);
  });
});

it('큰손인 도사가 꺼낸 떡은 저마다 받을 몫이 규칙과 같다', () => {
  const b = ring(['jegi']);
  const u = hero(b, 'taoist');
  u.arts.push('bighand');
  for (const x of living(b, 'ally')) x.hp = Math.round(x.maxHp * 0.1);
  b.bag.meat = 1;
  freeze(b);
  const want = portions(b, u, 'meat', hero(b, 'warrior'));
  const ev = turn(b, { taoist: does({ kind: 'item', item: 'meat', target: 'warrior' }) });
  expect(all(ev, 'heal').map((e) => e.uid).sort()).toEqual(want.map(({ to }) => to.uid).sort());
  expect(want).toHaveLength(4);
});

it('쓰러진 사람을 일으킨 체력도 복조리가 걸러 간다', () => {
  const b = ring(['ricesieve', 'jegi']);
  const [w, m] = [hero(b, 'taoist'), hero(b, 'mage')];
  Object.assign(m, { hp: 0, status: {} });
  foe(b, 1).hp = Math.round(foe(b, 1).maxHp / 2);
  freeze(b);
  for (const f of b.units.filter((x) => x.mob)) delete f.status.stun;
  const ev = turn(b, { taoist: cast(w, 'revive', m) });
  const raised = all(ev, 'revive')[0]!.hp;
  expect(near(all(ev, 'heal').filter((e) => e.uid === foe(b, 1).uid)[0]!.amount, raised * TRAITS.sieve.by, 0.05)).toBe(true);
});

describe('자세를 고를 때의 안내', () => {
  const cock = (gauge: number, seed = 7): Battle => {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['dawncock'], boss: 'dawncock', seed })));
    foe(b).mem.gauge = gauge;
    freeze(b);
    return b;
  };

  it('닭이 어디에 설지는 이번 턴에 굳히는 것까지 셈하고, 실제와 같다', () => {
    const d = rule('dawncock', 'tilt');
    const seen = new Set<string>();
    for (const [gauge, way] of [[2, 'fire'], [3, 'frost'], [-2, 'hit'], [-3, 'hit'], [0, 'fire']] as const) for (const shock of [true, false]) for (const bare of [true, false]) {
      const b = cock(gauge);
      if (bare) for (const x of living(b, 'ally')) x.row = 1;
      const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
      const given = { warrior: way === 'hit' ? hit(foe(b), 'assault') : REST, rogue: way === 'hit' ? hit(foe(b), 'assault') : REST, mage: shock ? cast(m, 'shock', foe(b)) : way === 'hit' ? REST : cast(m, way, foe(b), 1, 'assault') };
      const last = way === 'hit' ? REST : cast(t, 'judge', foe(b), 1, 'assault');
      const said = outcome(b, t, given, last)!;
      const ev = turn(b, { ...given, taoist: last });
      const at = foe(b).mem.gauge!;
      const under = all(ev, 'mobskill').find((e) => e.skill === d.crush)?.targets.length;
      const real = under !== undefined ? `엎어져 ${bare ? '모두가' : '앞줄이'} 깔린다` : foe(b).mem.down ? '뒤로 넘어진다' : at === 0 ? '한가운데 선다' : `${at > 0 ? '앞으로' : '뒤로'} ${Math.abs(at)}칸이다`;
      seen.add(real);
      expect(said, `${gauge} ${way} ${shock} ${bare}`).toBe(`이대로 턴이 끝나면 ${real}`);
    }
    expect(seen.size).toBeGreaterThan(5);
  });

  it('길동무가 굳혀야만 깔리는 자리면 그것도 알리고, 두 갈래가 모두 실제와 같다', () => {
    const d = rule('dawncock', 'tilt');
    const mob = (Object.keys(MOBS) as MobId[]).find((x) => followable(x) && helpsOf(x).some((k) => MOB_SKILLS[k].gives?.status === 'stun'))!;
    const seen = new Set<boolean>();
    for (let seed = 1; seed <= 48; seed += 1) {
      const b = hardy(tough(stage({ heroes: PARTY, mobs: ['dawncock'], boss: 'dawncock', seed, more: { buddy: { mob, stage: 1 } } })));
      while (!mayNumb(b, foe(b)) && b.round < 12) turn(b);
      Object.assign(foe(b).mem, { gauge: 4 });
      delete foe(b).mem.brace;
      freeze(b);
      if (!mayNumb(b, foe(b))) continue;
      const m = hero(b, 'mage');
      const order = cast(m, 'fire', foe(b), 1, 'assault');
      const said = outcome(b, m, {}, order)!;
      expect(said).toBe('앞으로 4칸이다. 길동무가 굳히면 앞줄이 깔린다');
      const ev = turn(b, { mage: order });
      const under = all(ev, 'mobskill').some((e) => e.skill === d.crush);
      seen.add(under);
      if (!under) expect(foe(b).mem.gauge, `${seed}`).toBe(4);
    }
    expect([...seen].sort()).toEqual([false, true]);
  });

  it('별똥별을 부르는 자세에는 손의 승패만 알리고 배율은 말하지 않는다', () => {
    const d = rule('rpsmonkey', 'hands');
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['rpsmonkey'], boss: 'rpsmonkey' })));
    const u = hero(b, 'mage');
    for (const pose of d.hands.map((h) => h.pose)) {
      expect(outcome(b, u, {}, cast(u, 'meteor', foe(b), 1, pose)), pose).not.toMatch(/들어간다/);
      if (d.hands[foe(b).mem.hand!]!.pose !== pose) expect(outcome(b, u, {}, cast(u, 'fire', foe(b), 1, pose)), pose).toMatch(/들어간다/);
    }
  });
});

it('나보다 먼저 동료를 때릴 적에게만 의리가 들을 것으로 본다', () => {
  const b = ring(['silkie'], ['warrior', 'rogue']);
  const w = hero(b, 'warrior');
  w.arts.push('loyal');
  Object.assign(quick(foe(b)), { plan: { kind: 'attack', target: 'rogue' }, stance: 'normal' });
  const worth = (prey: string): number => {
    foe(b).plan = { kind: 'attack', target: prey };
    const order = hit(foe(b));
    return loyalty(look(b, w, {}, order), 'normal', order.cmd, foe(b));
  };
  expect(worth('rogue')).toBeGreaterThan(1 + SPIRITS.loyal.by / 2);
  expect(worth('warrior')).toBe(1);
});

it('동료는 소생의 값에서 복조리가 걸러 갈 몫을 뺀다', () => {
  const gain = (numb: boolean): number => {
    const b = ring(['ricesieve', 'jegi']);
    const t = hero(b, 'taoist');
    Object.assign(hero(b, 'mage'), { hp: 0, status: {} });
    foe(b, 1).hp = Math.round(foe(b, 1).maxHp / 2);
    if (numb) foe(b).status.stun = 2;
    t.slots = ['revive'];
    return ideasOf(look(b, t, {}, REST), false).find((i) => i.cmd.kind === 'skill' && i.cmd.skill === 'revive')!.gain;
  };
  expect(gain(false)).toBeLessThan(gain(true));
});

it('새벽의 기록은 모두 태우는 기술을 끼웠을 때만 그 기술을 뺀다', () => {
  for (const burns of [true, false]) {
    const b = ring(['jegi']);
    const u = hero(b, 'mage');
    u.arts.push('daybreak');
    u.slots = burns ? ['fire', 'hell'] : ['fire', 'frost'];
    const said = Array.from({ length: SPIRITS.daybreak.turns }, () => turn(b)).flatMap((ev) => all(ev, 'log')).map((e) => e.text).find((s) => s.startsWith('새벽이다'))!;
    expect(said.includes('모두 태우는'), said).toBe(burns);
  }
});

it('개가 덤비기 전에 공을 물면 덤비려던 것을 잊었다고 적고, 덤빈 뒤면 적지 않는다', () => {
  for (const early of [true, false]) {
    const b = hardy(tough(stage({ heroes: PARTY, mobs: ['balldog'], boss: 'balldog' })));
    const m = hero(b, 'mage');
    if (early) quick(m);
    else quick(foe(b));
    const ev = turn(b, { mage: cast(m, 'fire', foe(b)) });
    const said = all(ev, 'log').find((e) => e.text.includes('받아 물었다'))!.text;
    expect(said.includes('잊었다'), said).toBe(early);
  }
});
