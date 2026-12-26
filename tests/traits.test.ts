import { describe, expect, it } from 'vitest';
import { aimable, baneOf, backing, blowsOf, evadeOf, forecast, has, living, plainDamage, posture, quarry, reachable, resolveRound, skillTargets, stands, turnOf, unitOf, veiled, volley } from '../src/core/battle';
import { MOBS } from '../src/data/mobs';
import { DEN_MOBS } from '../src/data/dens';
import { STATUSES } from '../src/data/status';
import { MIRROR, TRAITS, type Trait } from '../src/data/traits';
import { closeBattle, newRun, openBattle } from '../src/core/run';
import type { Battle, BattleEvent, DenMob, StanceId, Unit } from '../src/core/types';
import { all, at, cast, damage, does, foe, foes, hero, hit, near, REST, stage, sum, turn, type Scene } from './kit';
import { place, squad } from './play';

// 몹의 성질은 표(data/traits)에 적힌 대로 움직인다

/** 맞아도 끄떡없고 피하지도 못하는 적. 타고난 성질과 움직임은 그대로다 */
function tough(b: Battle, hp = 1_000_000): void {
  for (const u of foes(b)) Object.assign(u, { hp, maxHp: hp, atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
}
const traitIn = <I extends Trait['id']>(mob: DenMob, id: I): Extract<Trait, { id: I }> => {
  const { trait } = MOBS[mob];
  if (trait?.id !== id) throw new Error(`${mob}의 성질이 ${id}가 아니다`);
  return trait as Extract<Trait, { id: I }>;
};
const blow = (b: Battle, from: Unit, to: Unit): number => plainDamage(b, from, to, 1000, { kind: 'hit' });
/** 한 사람이 적 하나를 기본 공격으로 때린다 */
const poke = (b: Battle, to: Unit, stance: StanceId = 'normal'): BattleEvent[] => turn(b, { warrior: hit(to, stance) });

describe('떼와 우두머리', () => {
  it('같은 것이 곁에 있을 때마다 더 아프게 때린다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['bee', 'bee', 'bee', 'wasp'] });
    const me = hero(b, 'warrior');
    const alone = stage({ heroes: ['warrior'], mobs: ['bee', 'wasp'] });
    expect(blow(b, foe(b), me) / blow(alone, foe(alone), hero(alone, 'warrior'))).toBeCloseTo(1 + 2 * TRAITS.swarm.by);
    foe(b, 1).hp = 0;
    expect(backing(b, foe(b))).toBeCloseTo(1 + TRAITS.swarm.by);
    expect(backing(b, foe(b), foe(b, 2))).toBe(1);
  });

  it('우두머리는 곁의 적만 세게 하고, 쓰러지면 그친다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['snail', 'ladybug'] });
    expect(backing(b, foe(b))).toBeCloseTo(1 + TRAITS.chief.by);
    expect(backing(b, foe(b, 1))).toBe(1);
    foe(b, 1).hp = 0;
    expect(backing(b, foe(b))).toBe(1);
  });
});

describe('대신 맞기', () => {
  it('앞을 막아선 동안에는 뒷줄을 따로 겨누지 못한다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['bumble', 'wasp'] });
    const mage = hero(b, 'mage');
    expect(aimable(b, mage, 'any').map((u) => u.mob)).toEqual(['bumble']);
    expect(skillTargets(b, mage, 'fire').map((u) => u.mob)).toEqual(['bumble']);
    // 모두를 때리는 기술은 뒷줄에도 닿는다
    expect(reachable(b, mage, 'any')).toHaveLength(2);
    foe(b).status.stun = 2;
    expect(aimable(b, mage, 'any')).toHaveLength(2);
    delete foe(b).status.stun;
    foe(b).hp = 0;
    expect(aimable(b, mage, 'any').map((u) => u.mob)).toEqual(['wasp']);
  });

  it('뒷줄을 겨눈 명령은 막아선 적에게 간다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['bumble', 'wasp'] });
    tough(b);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) });
    expect(all(ev, 'skill')[0]!.targets).toEqual([foe(b).uid]);
  });
});

describe('성남', () => {
  it('절반 아래로 다치면 끝까지 세게 때린다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['wasp'] });
    tough(b, 1000);
    const u = foe(b);
    const flat = (): number => blow(b, { ...u, stance: 'normal' }, { ...hero(b, 'warrior'), stance: 'normal' });
    const calmly = flat();
    Object.assign(u, { hp: Math.round(u.maxHp * TRAITS.enrage.at) + 1 });
    const ev = poke(b, u);
    expect(all(ev, 'status').some((e) => e.uid === u.uid && e.status === 'rage' && e.on)).toBe(true);
    u.hp = 1000;
    for (let i = 0; i < 12; i++) turn(b);
    expect(has(u, 'rage')).toBe(true);
    expect(flat() / calmly).toBeCloseTo(TRAITS.enrage.by);
  });

  it('독이나 화상에 다쳐도 성을 낸다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['wasp'] });
    tough(b, 1000);
    Object.assign(foe(b), { hp: 520, status: { poison: 2 }, sting: { poison: 60 } });
    turn(b);
    expect(has(foe(b), 'rage')).toBe(true);
  });
});

describe('깨어남', () => {
  const { into, turns } = traitIn('tadpole', 'hatch');

  it('적힌 턴이 지나면 다친 만큼 다친 채로 다른 것이 된다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['tadpole', 'tadpole'] });
    const u = foe(b);
    const uid = u.uid;
    u.hp = Math.round(u.maxHp / 2);
    for (let left = turns; left > 0; left--) {
      expect(u.mob).toBe('tadpole');
      expect(u.tell?.text).toBe(left > 1 ? `${left}턴 뒤 깨어난다` : '곧 깨어난다');
      expect(u.stance).toBe('normal');
      const ev = turn(b);
      expect(all(ev, 'become')).toHaveLength(left === 1 ? 2 : 0);
    }
    expect(u).toMatchObject({ uid, mob: into, name: MOBS[into].name, atk: expect.any(Number) as number });
    expect(u.hp / u.maxHp).toBeCloseTo(0.5, 1);
    expect(foe(b, 1).hp).toBe(foe(b, 1).maxHp);
  });

  it('굳거나 얼어 있는 턴은 세지 않는다', () => {
    for (const s of ['stun', 'frost'] as const) {
      const b = stage({ heroes: ['warrior'], mobs: ['tadpole'] });
      foe(b).status[s] = 2;
      turn(b);
      expect(foe(b).mem.hatch, s).toBe(turns);
      turn(b);
      turn(b);
      expect(foe(b).mem.hatch, s).toBeLessThan(turns);
    }
  });

  it('알은 스스로 움직이지 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['antegg'] });
    expect(foe(b).plan).toEqual({ kind: 'idle' });
    expect(foe(b).tell?.text).toContain('깨어난다');
  });
});

describe('거꾸로', () => {
  it('반대로 내걸고, 예상 피해는 속지 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['treefrog'] });
    const u = foe(b);
    for (const s of Object.keys(MIRROR) as StanceId[]) {
      u.stance = s;
      expect(posture(u)).toBe(MIRROR[s]);
      expect(MIRROR[MIRROR[s]]).toBe(s);
    }
    const guess = (stance: StanceId): number => forecast(b, hero(b, 'warrior'), ((u.stance = stance), hit(u)))!;
    expect(guess('guard')).toBeLessThan(guess('normal'));
  });
});

describe('껍데기', () => {
  const { hits } = traitIn('diver', 'shell');

  it('남아 있는 동안 조금만 다치고, 다 깨지면 그 턴 동안 무너진다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['diver'] });
    tough(b);
    const u = foe(b);
    expect(u.mem.shell).toBe(hits);
    u.stance = 'normal';
    const guess = forecast(b, hero(b, 'warrior'), hit(u))!;
    for (let left = hits - 1; left >= 0; left--) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
      const ev = poke(b, u);
      expect(near(sum(damage(ev, u)), guess, 0.2)).toBe(true);
      expect(all(ev, 'shell').map((e) => e.left)).toEqual([left]);
      expect(all(ev, 'damage').find((e) => e.uid === u.uid)!.edge).toBe('shell');
      expect(all(ev, 'status').some((e) => e.uid === u.uid && e.status === 'broken' && e.on)).toBe(left === 0);
    }
    expect(has(u, 'broken')).toBe(false);
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
    expect(sum(damage(poke(b, u), u)) / guess).toBeGreaterThan(0.8 / TRAITS.shell.by);
  });

  it('독과 화상은 껍데기를 지나고, 껍데기를 깎지도 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['diver'] });
    tough(b);
    Object.assign(foe(b), { status: { poison: 2 }, sting: { poison: 500 } });
    expect(sum(damage(turn(b), foe(b), 'poison'))).toBe(500);
    expect(foe(b).mem.shell).toBe(hits);
  });

  it('여러 번 치는 공격은 한 대씩 깎는 것으로 셈한다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['diver'] });
    tough(b);
    const [me, u] = [hero(b, 'rogue'), foe(b)];
    Object.assign(u, { stance: 'normal', mem: { shell: 1 } });
    me.status.double = 3;
    const blows = blowsOf(b, me, { kind: 'attack', target: u.uid }, 'normal');
    expect(blows).toHaveLength(STATUSES.double.hits);
    // 첫 대가 껍데기를 깨면 둘째 대는 무너진 몸에 들어간다
    expect(blows[1]! / blows[0]!).toBeGreaterThan(1 / TRAITS.shell.by);
    u.plan = { kind: 'idle' };
    const real = damage(turn(b, { rogue: hit(u) }), u);
    real.forEach((n, i) => expect(near(n, blows[i]!, 0.08), `${i + 1}번째 대`).toBe(true));
  });
});

describe('숨기', () => {
  const { strike } = traitIn('antlion', 'burrow');

  it('때리고, 숨고, 솟구치기를 되풀이한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['antlion'] });
    tough(b);
    const u = foe(b);
    const seen: string[] = [];
    for (let i = 0; i < 9; i++) {
      seen.push(u.plan?.kind === 'skill' ? u.plan.skill : 'plain');
      const hidden = has(u, 'under');
      expect(reachable(b, hero(b, 'warrior'), 'any')).toHaveLength(hidden ? 0 : 1);
      if (hidden) expect(u.tell).toMatchObject({ tone: 'warn', target: 'warrior' });
      turn(b);
    }
    const cycle = ['plain', 'burrow', strike];
    const from = cycle.indexOf(seen[0]!);
    expect(seen).toEqual(Array.from({ length: 9 }, (_, i) => cycle[(from + i) % 3]));
  });

  it('숨은 것은 땅울림에 놀라 튀어나오고, 다치고, 그 턴을 쉰다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['antlion'] });
    tough(b);
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    while (!has(u, 'under')) turn(b);
    me.spd = 999;
    expect(skillTargets(b, me, 'quake')).toEqual([u]);
    const ev = turn(b, { warrior: cast(me, 'quake') });
    expect(damage(ev, u, 'skill')).toHaveLength(1);
    expect(all(ev, 'mobskill')).toEqual([]);
    expect(has(u, 'under')).toBe(false);
  });
});

describe('아묾', () => {
  it('턴이 끝날 때마다 아물고, 불에 데거나 타는 동안에는 멎는다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['leech'] });
    tough(b, 100_000);
    const [me, u] = [hero(b, 'mage'), foe(b)];
    const healed = (ev: BattleEvent[]): number[] => all(ev, 'heal').filter((e) => e.uid === u.uid && !e.from).map((e) => e.amount);
    const idle = (ev: () => BattleEvent[]): BattleEvent[] => ((u.hp = 50_000), (u.plan = { kind: 'idle' }), ev());
    expect(healed(idle(() => turn(b)))).toEqual([100_000 * TRAITS.regen.by]);
    expect(healed(idle(() => turn(b, { mage: cast(me, 'fire', u) })))).toEqual([]);
    delete u.status.burn;
    delete u.sting.burn;
    expect(healed(idle(() => turn(b)))).toHaveLength(1);
    Object.assign(u, { status: { burn: 2 }, sting: { burn: 10 } });
    expect(healed(idle(() => turn(b)))).toEqual([]);
  });
});

describe('미끈거림', () => {
  it('기본 공격은 자주 미끄러지고 기술은 언제나 맞는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['mudfish'] });
    expect(evadeOf(foe(b))).toBe(TRAITS.slippery.by);
    foe(b).status.frost = 2;
    expect(evadeOf(foe(b))).toBe(0);
    delete foe(b).status.frost;
    Object.assign(foe(b), { hp: 1e7, maxHp: 1e7 });
    for (let i = 0; i < 20; i++) {
      const me = hero(b, 'warrior');
      Object.assign(me, { mp: me.maxMp, hp: me.maxHp, cooldown: {} });
      const ev = turn(b, { warrior: cast(me, 'taegeuk', foe(b)) });
      if (all(ev, 'skill').length > 0) expect(damage(ev, foe(b), 'skill')).toHaveLength(1);
    }
  });
});

describe('도둑', () => {
  const robbed = (): [Battle, Unit] => {
    const b = stage({ heroes: ['warrior'], mobs: ['magpie'] });
    tough(b);
    hero(b, 'warrior').spd = 1;
    for (let i = 0; i < 6 && !foe(b).mem.loot; i++) turn(b);
    return [b, foe(b)];
  };

  it('훔친 만큼 전리품에서 빠지고, 다음 턴에 맨 나중에 달아난다', () => {
    const [b, u] = robbed();
    expect(u.mem.loot).toBeGreaterThan(0);
    expect(b.coins).toBe(-u.mem.loot!);
    expect(u.plan).toEqual({ kind: 'flee' });
    expect(turnOf(b, u, u.stance)).toBeLessThan(turnOf(b, hero(b, 'warrior'), 'guard'));
    const ev = turn(b, { warrior: hit(u) });
    expect(at(ev, { t: 'leave', uid: u.uid })).toBeGreaterThan(at(ev, { t: 'melee', uid: 'warrior' }));
    expect(b.coins).toBe(-u.mem.loot!);
  });

  it('달아나기 전에 잡으면 배로 돌려받는다', () => {
    const [b, u] = robbed();
    const { loot } = u.mem;
    u.hp = 1;
    const [low, high] = MOBS.magpie.coins;
    turn(b, { warrior: hit(u) });
    expect(b.coins).toBeGreaterThanOrEqual(loot! * (TRAITS.thief.by - 1) + low);
    expect(b.coins).toBeLessThanOrEqual(loot! * (TRAITS.thief.by - 1) + high);
  });

  it('때리다 되돌려 받은 피해로 먼저 쓰러지면 훔치지 못한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['magpie'], ready: (h) => (h.charm = 'tusk') });
    tough(b);
    const u = foe(b);
    Object.assign(u, { hp: 1, atk: 1000, plan: { kind: 'skill', skill: 'snatch', target: 'warrior' }, stance: 'normal' });
    turn(b, { warrior: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect([u.hp, u.mem.loot]).toEqual([0, undefined]);
    expect(b.coins).toBeGreaterThan(0);
  });

  it('가진 돈보다 많이 빼앗기지 않고, 모은 돈의 기록도 줄지 않는다', () => {
    for (const over of ['win', 'flee', 'lose'] as const) {
      const run = newRun('warrior', 3);
      run.coins = 10;
      const g = place(run, ['magpie']);
      const b = openBattle(run, g, false);
      Object.assign(b, { over, coins: -25 });
      closeBattle(run, b, g);
      expect(run.coins, over).toBe(0);
      expect(run.tally.coins ?? 0, over).toBe(0);
    }
  });
});

describe('갈라짐', () => {
  const fell = (cls: 'warrior' | 'mage', act: (b: Battle, u: Unit) => BattleEvent[]): [Battle, BattleEvent[]] => {
    const b = stage({ heroes: [cls], mobs: ['worm'] });
    Object.assign(foe(b), { evade: 0, plan: { kind: 'idle' }, stance: 'normal' });
    return [b, act(b, foe(b))];
  };

  it('쓰러지면 반쪽 둘이 되고, 반쪽은 다시 갈라지지 않으며 얻을 것이 없다', () => {
    const [b, ev] = fell('warrior', (x, u) => ((u.hp = 1), turn(x, { warrior: hit(u) })));
    const whole = foe(b);
    const halves = foes(b).filter((u) => u.mem.half);
    expect(b.over).toBeNull();
    expect(all(ev, 'join')).toHaveLength(2);
    expect(halves.map((u) => u.maxHp)).toEqual([0, 0].map(() => Math.round(whole.maxHp * TRAITS.split.by)));
    expect(new Set(halves.map((u) => u.lane)).size).toBe(2);
    const { coins } = b;
    expect(all(ev, 'exp')).toHaveLength(1);
    for (const u of halves) Object.assign(u, { hp: 1, evade: 0 });
    let more: BattleEvent[] = [];
    for (let i = 0; i < 20 && !b.over; i++) more = [...more, ...turn(b, { warrior: hit(living(b, 'enemy')[0]!) })];
    expect(b.over).toBe('win');
    expect(all(more, 'join')).toEqual([]);
    expect(all(more, 'exp')).toEqual([]);
    expect(b.coins).toBe(coins);
    expect([b.slain, b.downs]).toEqual([['worm'], 3]);
  });

  it('불로 쓰러뜨리면 갈라지지 않는다', () => {
    const [b] = fell('mage', (x, u) => ((u.hp = 1), turn(x, { mage: cast(hero(x, 'mage'), 'fire', u) })));
    expect(b.over).toBe('win');
    const [c] = fell('warrior', (x, u) => (Object.assign(u, { hp: 5, status: { burn: 2 }, sting: { burn: 50 } }), turn(x)));
    expect(c.over).toBe('win');
  });

  it('뒷줄까지 가르는 기술이 갈라져 나온 반쪽까지 베지는 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm', 'butterfly'] });
    const [worm, back] = foes(b) as [Unit, Unit];
    Object.assign(worm, { hp: 1, row: 1 });
    turn(b, { warrior: cast(hero(b, 'warrior'), 'pierce', worm) });
    const halves = foes(b).filter((u) => u.mem.half);
    expect(halves.map((u) => [u.row, u.hp === u.maxHp])).toEqual([[1, true], [1, true]]);
    expect(back.hp).toBeLessThan(back.maxHp);
  });

  it('독에 쓰러지면 갈라진다', () => {
    const [b] = fell('warrior', (x, u) => (Object.assign(u, { hp: 5, status: { poison: 2 }, sting: { poison: 50 } }), turn(x)));
    expect(living(b, 'enemy')).toHaveLength(2);
  });
});

describe('터짐', () => {
  /** 곧 쓰러질 노래기 하나를 앞에 두고 한 턴을 보낸다 */
  const last = (heroes: Scene['heroes'], act: (b: Battle, u: Unit) => Parameters<typeof turn>[1]): [Battle, BattleEvent[]] => {
    const b = stage({ heroes, mobs: ['millipede', 'centling'] });
    tough(b);
    for (const u of foes(b)) Object.assign(u, { plan: { kind: 'idle' }, stance: 'normal' });
    foe(b).hp = 1;
    return [b, turn(b, act(b, foe(b)))];
  };
  const cost = (u: Unit): number => Math.round(u.maxHp * TRAITS.burst.by);

  it('가까이서 쓰러뜨린 사람만 다치고, 그것으로 쓰러지지는 않는다', () => {
    const [b, ev] = last(['warrior', 'mage'], (_, u) => ({ warrior: hit(u) }));
    const [me, mage] = [hero(b, 'warrior'), hero(b, 'mage')];
    expect([sum(damage(ev, me)), damage(ev, mage)]).toEqual([cost(me), []]);
    // 터지는 모습은 쓰러진 다음에 보인다
    expect(at(ev, { t: 'burst', uid: foe(b).uid })).toBeGreaterThan(at(ev, { t: 'down', uid: foe(b).uid }));
    const [c, more] = last(['warrior', 'mage'], (x, u) => ((hero(x, 'warrior').hp = 2), { warrior: hit(u) }));
    expect([all(more, 'burst').length, hero(c, 'warrior').hp]).toEqual([1, 1]);
  });

  it('멀리서 쓰러뜨리면 터지지 않고, 가까이 가서 쓰는 기술은 터진다', () => {
    const [b, ev] = last(['mage'], (x, u) => ({ mage: cast(hero(x, 'mage'), 'fire', u) }));
    expect([foe(b).hp, all(ev, 'burst')]).toEqual([0, []]);
    const [c, more] = last(['warrior'], (x, u) => ({ warrior: cast(hero(x, 'warrior'), 'skysplit', u) }));
    expect([foe(c).hp, all(more, 'burst').length]).toEqual([0, 1]);
  });

  it('금강불괴를 두른 사람은 다치지 않고, 독에 쓰러지면 아무도 다치지 않는다', () => {
    const [b, ev] = last(['warrior'], (x, u) => ((hero(x, 'warrior').status.vajra = 3), { warrior: hit(u) }));
    expect([all(ev, 'burst').length, damage(ev, hero(b, 'warrior'))]).toEqual([1, []]);
    const [c, more] = last(['warrior'], (_, u) => (Object.assign(u, { hp: 5, status: { poison: 2 }, sting: { poison: 50 } }), {}));
    expect([foe(c).hp, all(more, 'burst'), damage(more, hero(c, 'warrior'))]).toEqual([0, [], []]);
  });

  it('반격으로 쓰러뜨려도 터진다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['millipede', 'centling'] });
    tough(b);
    Object.assign(foe(b), { hp: 1, stance: 'normal', plan: { kind: 'attack' } });
    Object.assign(foe(b, 1), { stance: 'normal', plan: { kind: 'idle' } });
    const ev = turn(b, { warrior: hit(foe(b, 1), 'counter') });
    expect([foe(b).hp, all(ev, 'burst').length]).toEqual([0, 1]);
  });
});

describe('질김', () => {
  const { how } = traitIn('lizard', 'sturdy');

  it('쓰러질 공격을 전투마다 한 번 버틴다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['lizard', 'viper'] });
    tough(b);
    const u = foe(b);
    u.hp = 5;
    const strike = (): BattleEvent[] => (Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } }), poke(b, u));
    expect(stands(u)).toBe(true);
    const ev = strike();
    expect([u.hp, stands(u)]).toEqual([1, false]);
    expect(all(ev, 'log').some((e) => e.text.includes(how))).toBe(true);
    // 얻을 것은 정말 쓰러졌을 때 얻는다
    expect(b.slain).toEqual([]);
    strike();
    expect([u.hp, b.slain]).toEqual([0, ['lizard']]);
  });

  it('여러 번 치면 버틴 뒤에 이어서 쓰러진다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['roach', 'viper'] });
    tough(b);
    Object.assign(foe(b), { hp: 5, stance: 'normal', plan: { kind: 'idle' } });
    hero(b, 'rogue').status.double = 3;
    turn(b, { rogue: hit(foe(b)) });
    expect(foe(b).hp).toBe(0);
  });

  it('독과 화상은 견디지 못한다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['lizard'] });
    Object.assign(foe(b), { hp: 5, status: { poison: 2 }, sting: { poison: 50 } });
    turn(b);
    expect(b.over).toBe('win');
  });
});

describe('눈멂', () => {
  it('숨은 사람도 제 편도 가리지 않고 물고, 홀로 남으면 사람만 문다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['cavefish', 'newt'] });
    tough(b);
    const [u, mate, me] = [foe(b), foe(b, 1), hero(b, 'warrior')];
    me.status.hide = 99;
    expect(new Set(quarry(b, u, 'near').map((x) => x.uid))).toEqual(new Set([me.uid, mate.uid]));
    // 눈이 보이는 적은 숨은 사람을 지나 뒷줄로 간다
    expect(quarry(b, mate, 'near').map((x) => x.uid)).toEqual(['mage']);
    const bitten = new Set<string>();
    for (let i = 0; i < 30; i++) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      Object.assign(mate, { stance: 'normal', plan: { kind: 'idle' } });
      for (const e of all(turn(b), 'melee')) if (e.uid === u.uid) bitten.add(e.target);
      me.status.hide = 99;
    }
    expect(bitten).toEqual(new Set([me.uid, mate.uid]));
    mate.hp = 0;
    expect(quarry(b, u, 'near').map((x) => x.uid)).toEqual([me.uid]);
  });

  it('제 편을 물어도 기세가 차지 않는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['cavefish', 'newt'] });
    tough(b);
    const u = foe(b);
    hero(b, 'warrior').status.hide = 99;
    for (let i = 0; i < 20; i++) {
      const { momentum } = b;
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      Object.assign(foe(b, 1), { stance: 'normal', plan: { kind: 'idle' } });
      const ev = turn(b);
      if (all(ev, 'melee').some((e) => e.target === foe(b, 1).uid)) expect(b.momentum).toBe(momentum);
    }
  });
});

describe('여러 발', () => {
  it('적힌 수만큼 나눠 차고, 반격 자세로 받으면 찰 때마다 되받아 맞는다', () => {
    const { by, hits } = TRAITS.flurry;
    const b = stage({ heroes: ['warrior'], mobs: ['centling'] });
    tough(b);
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    expect(volley(u)).toEqual(Array.from({ length: hits }, () => by));
    Object.assign(u, { atk: 1000, stance: 'normal', plan: { kind: 'attack' } });
    Object.assign(me, { hp: 1e6, maxHp: 1e6, evade: 0 });
    const one = plainDamage(b, u, { ...me, stance: 'normal' }, 1000 * by, { kind: 'hit' });
    const got = damage(turn(b), me);
    expect(got).toHaveLength(hits);
    for (const n of got) expect(near(n, one, 0.08)).toBe(true);
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
    expect(damage(turn(b, { warrior: hit(u, 'counter') }), u)).toHaveLength(hits);
  });

  it('때릴 사람이 없으면 한 번만 두리번거리고 그친다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['centling'] });
    tough(b);
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { rogue: cast(hero(b, 'rogue'), 'hide', foe(b)) });
    expect(all(ev, 'log').filter((e) => e.text.includes('두리번'))).toHaveLength(1);
    expect(all(ev, 'melee').filter((e) => e.uid === foe(b).uid)).toEqual([]);
  });
});

describe('대신 맞는 허물', () => {
  it('하나만 겨누는 공격은 허물에게 가고, 모두를 때리는 기술은 왕에게도 닿는다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['housesnake', 'slough'], boss: 'housesnake' });
    tough(b);
    const [king, husk] = foes(b) as [Unit, Unit];
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    expect(aimable(b, w, 'near')).toEqual([husk]);
    expect(skillTargets(b, m, 'fire')).toEqual([husk]);
    expect(reachable(b, w, 'near')).toEqual([king, husk]);
    // 굳어 있어도 대신 맞는다
    husk.status.stun = 3;
    expect(aimable(b, w, 'near')).toEqual([husk]);
    expect(damage(turn(b, { warrior: hit(king) }), king)).toEqual([]);
    husk.hp = 0;
    expect(aimable(b, w, 'near')).toEqual([king]);
  });
});

describe('가린 얼굴', () => {
  it('탈을 쓴 적의 자세와 하려는 일은 보이지 않고, 굳으면 드러난다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['toadstool'] });
    const u = foe(b);
    u.stance = 'counter';
    expect([veiled(u), posture(u)]).toEqual([true, 'normal']);
    u.status.stun = 2;
    expect([veiled(u), posture(u)]).toEqual([false, 'counter']);
  });
});

describe('약점', () => {
  it('잘 듣는 성질은 더 아프고 안 듣는 성질은 덜 아프다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['fireant'] });
    const [me, u] = [hero(b, 'mage'), foe(b)];
    u.stance = 'normal';
    const hitBy = (elem?: 'fire' | 'ice' | 'bolt'): number => plainDamage(b, me, u, 1000, { kind: 'skill', elem });
    expect(hitBy('fire') / hitBy()).toBeCloseTo(baneOf(u, 'fire'));
    expect(baneOf(u, 'fire')).toBeLessThan(1);
    expect(hitBy('ice') / hitBy()).toBeCloseTo(baneOf(u, 'ice'));
    expect(baneOf(u, 'ice')).toBeGreaterThan(1);
    expect(hitBy('bolt')).toBe(hitBy());
  });
});

it('새 몹은 누구와 섞여도 싸움이 끝까지 이어진다', () => {
  const ids = Object.keys(DEN_MOBS).filter((id) => !MOBS[id as DenMob].rule) as DenMob[];
  const run = squad('warrior', 11);
  for (const [i, id] of ids.entries()) {
    const b = openBattle(run, place(run, [id, ids[(i + 7) % ids.length]!, id]), false);
    for (let r = 0; r < 60 && !b.over; r++) resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, living(b, 'enemy')[0] ? hit(living(b, 'enemy')[0]!) : REST])));
    expect(b.over, id).not.toBeNull();
    for (const u of b.units) expect([u.hp, u.maxHp, u.lane, u.mp].every(Number.isFinite), `${id}: ${u.name}`).toBe(true);
    expect(unitOf(b, 'me').hp).toBeGreaterThanOrEqual(0);
  }
  expect(does({ kind: 'rest' })).toEqual(REST);
});
