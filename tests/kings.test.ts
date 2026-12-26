import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { look } from '../src/core/ai/view';
import { aimable, baneOf, encore, forecast, has, living, plainDamage, reachable, resolveRound, rinses, skillTargets, topples, veiled } from '../src/core/battle';
import { MAX_FOES, summon } from '../src/core/battle/state';
import { CHARMS } from '../src/data/gear';
import type { Brood, Crowd, Dark, Molt, Plates, Regrow, RuleDef, Segments, Sky, Suitors, Swallow } from '../src/data/kings';
import { KING_IDS, MOBS, escortOf } from '../src/data/mobs';
import { MOB_SKILLS, SKILLS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import type { Battle, BattleEvent, ClassId, KingId, Unit } from '../src/core/types';
import { all, cast, damage, foe, foes, hero, hit, near, stage, sum, turn } from './kit';

// 곁 사냥터의 왕은 자료(data/kings)에 적힌 수치대로 움직인다

const rule = <K extends RuleDef['kind']>(id: KingId, kind: K): Extract<RuleDef, { kind: K }> => {
  const r = MOBS[id].rule;
  if (r?.kind !== kind) throw new Error(`${id}의 규칙이 ${kind}가 아니다`);
  return r as Extract<RuleDef, { kind: K }>;
};
/** 왕과 맞서는 싸움. 왕은 맞아도 끄떡없고 아프게 때리지 않는다 */
function court(king: KingId, heroes: ClassId[] = ['warrior', 'mage'], { alone = false, hp = 1_000_000 } = {}): Battle {
  const b = stage({ heroes, mobs: [king, ...(alone ? [] : escortOf(king))], boss: king });
  Object.assign(foe(b), { hp, maxHp: hp, atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
  return b;
}
const plan = (u: Unit): string | undefined => (u.plan && 'skill' in u.plan ? u.plan.skill : u.plan?.kind);
/** 왕이 그 일을 하려고 할 때까지 턴을 보낸다 */
function until(b: Battle, want: (u: Unit) => boolean, most = 30): Unit {
  const u = foe(b);
  for (let i = 0; !want(u); i++) {
    if (i > most) throw new Error('기다리던 때가 오지 않는다');
    turn(b);
  }
  return u;
}

describe('새끼를 부르는 왕', () => {
  it.each(['beequeen', 'antqueen'] as const)('%s는 정해진 턴마다 부르고, 부르기 전에 알리고, 정해진 수만큼만 부른다', (id) => {
    const r: Brood = rule(id, 'brood');
    const b = court(id, ['warrior'], { alone: true });
    const u = foe(b);
    for (let i = 1; i <= r.every * (r.calls + 2); i++) {
      const calls = i % r.every === 0 && i <= r.every * r.calls;
      expect(plan(u) === r.call, `${i}턴`).toBe(calls);
      if (calls) expect(u.tell?.text).toBe(r.hint);
      const ev = turn(b);
      expect(all(ev, 'join').map((e) => e.unit.mob), `${i}턴`).toEqual(calls ? r.young : []);
      // 다음 부름을 보려고 자리를 비운다
      if (calls) for (const x of foes(b).slice(1)) x.gone = true;
    }
  });

  it('불려 온 것을 잡아도 얻는 것이 없다', () => {
    const b = court('beequeen', ['warrior'], { alone: true });
    until(b, (u) => plan(u) === 'callbee');
    turn(b);
    const young = living(b, 'enemy').find((u) => u.mob === 'bee')!;
    Object.assign(young, { hp: 1, evade: 0 });
    const { coins } = b;
    const ev = turn(b, { warrior: hit(young) });
    expect(young.hp).toBe(0);
    expect([b.coins, all(ev, 'exp').length, b.slain]).toEqual([coins, 0, []]);
  });

  it('새끼가 서 있는 동안 덜 다친다', () => {
    const b = court('beequeen');
    const blow = (): number => plainDamage(b, hero(b, 'warrior'), { ...foe(b), stance: 'normal' }, 1000, { kind: 'hit' });
    const covered = blow();
    for (const x of foes(b).slice(1)) x.hp = 0;
    expect(covered / blow()).toBeCloseTo(1 - MOBS.beequeen.cover!);
  });

  it('부르고 깨어나고 갈라져도 저마다 다른 자리에 선다', () => {
    for (const [mobs, boss] of [[['antqueen', ...escortOf('antqueen')], 'antqueen'], [['beequeen', ...escortOf('beequeen')], 'beequeen'], [['worm', 'worm', 'beetle'], undefined]] as const) for (let seed = 1; seed <= 12; seed++) {
      const b = stage({ heroes: ['warrior', 'rogue'], mobs: [...mobs], boss, seed, level: 9 });
      for (let i = 0; i < 25 && !b.over; i++) {
        resolveRound(b, chooseOrders(b, living(b, 'ally')));
        const at = living(b, 'enemy').map((u) => `${u.row}줄 ${u.lane}째`);
        expect(new Set(at).size, `${mobs.join(', ')}, 씨앗 ${seed}, ${b.round}턴: ${at.join(', ')}`).toBe(at.length);
      }
    }
  });

  it('부하가 많이 서 있으면 부르지 않는다', () => {
    const { most } = rule('beequeen', 'brood');
    const b = stage({ heroes: ['warrior'], mobs: ['beequeen', ...new Array<'bee'>(most + 1).fill('bee')], boss: 'beequeen' });
    expect(most + 1 + 1).toBeLessThanOrEqual(MAX_FOES);
    for (let i = 0; i < 6; i++) {
      expect(plan(foe(b))).not.toBe('callbee');
      for (const u of living(b, 'ally')) u.hp = u.maxHp;
      turn(b);
    }
  });
});

describe('삼키는 왕', () => {
  const r: Swallow = rule('bullfrog', 'swallow');
  /** 삼키려는 턴까지 보낸다 */
  const poised = (heroes?: ClassId[]): [Battle, Unit, Unit] => {
    const b = court('bullfrog', heroes);
    const u = until(b, (x) => plan(x) === r.gulp && x.plan?.kind === 'skill');
    return [b, u, living(b, 'ally').find((x) => x.uid === u.tell!.target)!];
  };
  const swallowed = (heroes?: ClassId[]): [Battle, Unit, Unit] => {
    const [b, u, prey] = poised(heroes);
    turn(b);
    return [b, u, prey];
  };

  it('한 턴 볼을 부풀리고 다음 턴에 노린 사람을 삼킨다', () => {
    const [b, u, prey] = poised();
    expect(u.tell).toMatchObject({ tone: 'warn', target: prey.uid });
    turn(b);
    expect(has(prey, 'gulped')).toBe(true);
    expect(u.form).toBe(1);
    // 배 속에 있는 사람에게는 아무도 닿지 않는다
    expect(reachable(b, u, 'any')).not.toContain(prey);
    const other = living(b, 'ally').find((x) => x !== prey)!;
    expect(skillTargets(stage({ heroes: ['taoist'], mobs: ['frog'] }), hero(stage({ heroes: ['taoist'], mobs: ['frog'] }), 'taoist'), 'healall')).toHaveLength(1);
    expect(other.hp).toBeGreaterThan(0);
  });

  it('수비로 버티면 삼키지 못하고 왕이 무너진다', () => {
    const [b, u, prey] = poised();
    const ev = turn(b, { [prey.cls!]: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect(all(ev, 'mobskill').find((e) => e.skill === r.gulp)!.note).toBe('held');
    expect(has(prey, 'gulped')).toBe(false);
    expect([u.form, has(u, 'broken')]).toEqual([0, true]);
  });

  it('동료들은 볼에 모은 기를 끊고, 끊을 수 없으면 노려진 사람이 수비로 버틴다', () => {
    for (const grit of [0, 9]) {
      const [b, u, prey] = poised(['warrior', 'mage', 'taoist']);
      u.status.grit = grit;
      const orders = chooseOrders(b, living(b, 'ally'));
      if (grit) expect(orders[prey.uid]!.stance).toBe('guard');
      resolveRound(b, orders);
      expect(has(prey, 'gulped')).toBe(false);
    }
  });

  it('수비로 받다가 쓰러진 사람에게 버텼다고 하지 않고, 되돌려 받아 쓰러진 왕은 비틀거리지 않는다', () => {
    const [b, u, prey] = poised();
    prey.hp = 1;
    const ev = turn(b, { [prey.cls!]: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect([prey.hp, all(ev, 'mobskill').find((e) => e.skill === r.gulp)!.note]).toEqual([0, undefined]);
    expect(all(ev, 'log').map((e) => e.text).join()).toMatch(/쓰러지면서도.*턱이 빠져/);
    expect(has(u, 'broken')).toBe(true);
    const [c, lord, held] = poised();
    Object.assign(held, { charm: 'tusk', hp: 99_999, maxHp: 99_999 });
    Object.assign(lord, { hp: 1, atk: 1000 });
    const end = turn(c, { [held.cls!]: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect(c.over).toBe('win');
    expect(all(end, 'status').filter((e) => e.uid === lord.uid && e.on)).toEqual([]);
  });

  it('배를 세게 맞으면 뱉고 비틀거린다', () => {
    const [b, u, prey] = swallowed();
    const other = living(b, 'ally').find((x) => x !== prey)!;
    u.mem.belly = u.hp + u.maxHp * r.spill;
    const ev = turn(b, { [other.cls!]: hit(u) });
    expect(has(prey, 'gulped')).toBe(false);
    expect(u.form).toBe(0);
    expect(all(ev, 'status').some((e) => e.uid === u.uid && e.status === 'broken' && e.on)).toBe(true);
  });

  it('삼켜진 사람은 턴마다 발버둥 치고 소화되지만 그것으로 쓰러지지는 않는다', () => {
    const [b, u, prey] = swallowed();
    prey.hp = 3;
    const ev = turn(b);
    expect(damage(ev, u, 'hit')).toHaveLength(1);
    expect(prey.hp).toBe(1);
  });

  it('뱉게 하지 못해도 정해진 턴이 지나면 나온다', () => {
    const [b, u, prey] = swallowed();
    let turns = 0;
    while (has(prey, 'gulped')) {
      expect(++turns).toBeLessThanOrEqual(r.turns);
      u.mem.belly = u.hp;
      turn(b);
    }
    expect([turns, u.form, has(u, 'broken')]).toEqual([r.turns, 0, false]);
  });

  it('밖에 선 사람이 모두 쓰러지면 뱉고, 혼자 남은 사람은 삼키지 않는다', () => {
    const [b, u, prey] = swallowed();
    const other = living(b, 'ally').find((x) => x !== prey)!;
    Object.assign(other, { hp: 1 });
    Object.assign(u, { atk: 1e6, plan: { kind: 'attack' }, stance: 'normal' });
    turn(b);
    expect(other.hp).toBe(0);
    expect(has(prey, 'gulped')).toBe(false);
    Object.assign(u, { atk: 1 });
    for (let i = 0; i < 12; i++) {
      expect(plan(u)).not.toBe(r.gulp);
      turn(b);
    }
  });

  it('왕이 쓰러지면 배 속에서 나온다', () => {
    for (const kill of [(b: Battle, u: Unit) => ((u.hp = 1), turn(b, { [living(b, 'ally').find((x) => !has(x, 'gulped'))!.cls!]: hit(u) })), (b: Battle, u: Unit) => (Object.assign(u, { hp: 5, status: { poison: 2 }, sting: { poison: 50 } }), living(b, 'ally').forEach((x) => (x.atk = 0)), turn(b))]) {
      const [b, u, prey] = swallowed();
      const ev = kill(b, u);
      expect(b.over).toBe('win');
      expect(has(prey, 'gulped')).toBe(false);
      // 쓰러진 왕이 다시 일어선 모습으로 바뀌지 않는다
      expect(ev.slice(ev.findIndex((e) => e.t === 'down' && e.uid === u.uid)).filter((e) => e.t === 'form')).toEqual([]);
    }
  });
});

describe('껍데기를 두른 왕', () => {
  const r: Plates = rule('snailking', 'plates');

  it('다 깨지면 맨몸이 되고, 정해진 턴 뒤에 더 얇게 다시 두른다', () => {
    const b = court('snailking', ['warrior']);
    const u = foe(b);
    for (const [i, hits] of [...r.hits, r.hits[r.hits.length - 1]!].entries()) {
      expect([u.form, u.mem.shell], `${i}번째`).toEqual([0, hits]);
      const ev: BattleEvent[] = [];
      while (u.form === 0) ev.push(...turn(b, { warrior: hit(u) }));
      expect(all(ev, 'shell')).toHaveLength(hits);
      let bare = 0;
      const said: string[] = [];
      while (u.form === 1) {
        bare += 1;
        expect(plan(u) === r.rebuild).toBe(bare === r.bare);
        if (bare === r.bare) expect(u.tell?.text).toBe(r.hint);
        said.push(...all(turn(b), 'log').map((e) => e.text));
      }
      expect(bare).toBe(r.bare);
      expect(said.some((x) => x.includes('다시 생겼다'))).toBe(true);
      expect(said.some((x) => x.includes('전보다 얇다')), `${i}번째`).toBe(u.mem.shell! < hits);
    }
  });

  it('맨몸일 때는 제대로 다친다', () => {
    const b = court('snailking', ['warrior']);
    const u = foe(b);
    const blow = (): number => plainDamage(b, hero(b, 'warrior'), { ...u, stance: 'normal', status: {} }, 1000, { kind: 'hit' });
    const armored = blow();
    while (u.form === 0) turn(b, { warrior: hit(u) });
    expect(armored / blow()).toBeCloseTo(TRAITS.shell.by);
  });
});

describe('날아오르는 왕', () => {
  const r: Sky = rule('stork', 'sky');
  const up = (heroes?: ClassId[]): [Battle, Unit] => {
    const b = court('stork', heroes);
    return [b, until(b, (u) => has(u, 'aloft'))];
  };

  it('날개를 편 다음 턴에 떠 있다가 노린 사람에게 내리꽂는다', () => {
    const b = court('stork');
    const u = until(b, (x) => plan(x) === r.soar);
    expect(u.tell?.text).toBe(r.hint);
    turn(b);
    expect(has(u, 'aloft')).toBe(true);
    expect(reachable(b, hero(b, 'warrior'), 'near')).toEqual([]);
    expect(aimable(b, hero(b, 'mage'), 'any')).toEqual([u]);
    // 땅을 흔들어도 닿지 않는다
    expect(skillTargets(b, hero(b, 'warrior'), 'quake')).toEqual([]);
    expect(plan(u)).toBe(r.plunge);
    const { target } = u.tell!;
    const ev = turn(b);
    expect(all(ev, 'mobskill').find((e) => e.skill === r.plunge)!.targets).toEqual([target]);
    expect(has(u, 'aloft')).toBe(false);
  });

  it('떠 있을 때 세게 맞으면 떨어져 무너진다', () => {
    const [b, u] = up();
    hero(b, 'mage').spd = 999;
    u.mem.height = u.hp + u.maxHp * r.crash;
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
    expect(all(ev, 'mobskill')).toEqual([]);
    expect([has(u, 'aloft'), has(u, 'broken')]).toEqual([false, true]);
  });

  it('기를 끊기면 떨어진다', () => {
    const [b, u] = up();
    hero(b, 'mage').spd = 999;
    turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) });
    expect([has(u, 'aloft'), u.charging, has(u, 'broken')]).toEqual([false, null, true]);
  });

  it('수비로 받다가 쓰러져도 부리는 박힌다', () => {
    const [b, u] = up();
    const prey = living(b, 'ally').find((x) => x.uid === u.tell!.target)!;
    prey.hp = 1;
    const ev = turn(b, { [prey.cls!]: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect([prey.hp, all(ev, 'mobskill').find((e) => e.skill === r.plunge)!.note, has(u, 'broken')]).toEqual([0, undefined, true]);
    expect(all(ev, 'log').map((e) => e.text).join()).toContain('쓰러지면서도 받아 냈다');
  });

  it('수비로 받으면 부리가 박힌다', () => {
    const [b, u] = up();
    const prey = living(b, 'ally').find((x) => x.uid === u.tell!.target)!;
    const ev = turn(b, { [prey.cls!]: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect(all(ev, 'mobskill').find((e) => e.skill === r.plunge)!.note).toBe('stuck');
    expect(has(u, 'broken')).toBe(true);
  });
});

describe('둔갑하는 왕', () => {
  const r: Suitors = rule('moleking', 'suitors');

  it('정해진 차례로 모습이 바뀌고, 다 돌면 제 모습으로 비틀거린다', () => {
    const b = court('moleking', ['warrior'], { hp: 1e9 });
    const u = foe(b);
    const forms: number[] = [];
    const cycle = 1 + r.guises.length * r.turns;
    for (let i = 0; i < cycle * 2; i++) {
      forms.push(u.form);
      const g = r.guises[u.form - 1];
      if (g) {
        // 기술을 쓰는 턴에는 되받아치지 않는다
        expect(u.stance === g.stance || (g.stance === 'counter' && u.plan?.kind === 'skill'), g.name).toBe(true);
        expect(u.tell?.text).toBe(`${g.name} 모습`);
        expect(u.evade).toBe(g.evade ?? MOBS.moleking.evade ?? 0.03);
      }
      if (i > 0 && u.form === 0) expect([has(u, 'broken'), u.plan?.kind]).toEqual([true, 'idle']);
      turn(b);
    }
    const want = [0, ...r.guises.flatMap((_, i) => new Array<number>(r.turns).fill(i + 1))];
    expect(forms).toEqual([...want, ...want]);
  });

  it('모습마다 잘 듣는 것이 다르다', () => {
    const b = court('moleking', ['mage']);
    const u = foe(b);
    const banes = [0, 1, 2, 3, 4].map((form) => (['fire', 'ice', 'bolt'] as const).map((e) => baneOf({ ...u, form }, e)).join());
    expect(new Set(banes).size).toBe(5);
    for (let form = 1; form <= r.guises.length; form++) expect(Math.max(...Object.values(MOBS.moleking.bane![form]!)) !== 1).toBe(true);
  });

  it('돌부처는 껍데기를 두른다', () => {
    const b = court('moleking', ['warrior'], { hp: 1e9 });
    const at = r.guises.findIndex((g) => g.shell);
    const u = until(b, (x) => x.form === at + 1);
    expect(u.mem.shell).toBe(r.guises[at]!.shell);
    until(b, (x) => x.form === 0);
    expect(u.mem.shell).toBe(0);
  });
});

/** 왕을 한 대 때려 이만큼 깎는다. 그 턴에 왕은 하려던 일을 한다 */
const dent = (b: Battle, by: ClassId, amount: number): BattleEvent[] => {
  const u = foe(b);
  // 규칙은 맞은 몫의 기록을 보므로 그만큼 미리 적어 둔다
  u.mem.struck = amount;
  hero(b, by).spd = 999;
  return turn(b, { [by]: hit(u) });
};

describe('허물을 벗는 왕', () => {
  const r: Molt = rule('housesnake', 'molt');
  const shedding = (heroes: ClassId[] = ['warrior', 'mage']): [Battle, Unit] => {
    const b = court('housesnake', heroes);
    return [b, until(b, (x) => plan(x) === r.shed)];
  };

  it('정해진 턴마다 알리고 벗는다. 걸린 것이 씻기고, 앞에 허물이 서고, 속살이 여리다', () => {
    const [b, u] = shedding();
    expect([b.round, u.tell?.text, rinses(u)]).toEqual([r.every, r.hint, true]);
    Object.assign(u, { status: { poison: 5, curse: 5 }, sting: { poison: 1 } });
    const ev = turn(b);
    expect([has(u, 'poison'), has(u, 'curse'), has(u, 'broken'), u.form]).toEqual([false, false, true, 1]);
    const husk = living(b, 'enemy').find((x) => x.mob === r.husk)!;
    expect(all(ev, 'join').map((e) => e.unit.mob)).toEqual([r.husk]);
    expect(aimable(b, hero(b, 'warrior'), 'near')).toEqual([husk]);
    let soft = 0;
    while (u.form === 1) {
      soft += 1;
      expect(has(u, 'broken')).toBe(true);
      turn(b);
    }
    expect([soft, has(u, 'broken')]).toEqual([r.tender, false]);
  });

  it('허물이 서 있으면 또 벗지 않는다', () => {
    const [b, u] = shedding(['warrior']);
    turn(b);
    const husk = living(b, 'enemy').find((x) => x.mob === r.husk)!;
    Object.assign(husk, { hp: 1e6, maxHp: 1e6, atk: 0 });
    for (let i = 0; i < r.every * 2; i++) {
      expect(plan(u)).not.toBe(r.shed);
      turn(b);
    }
    husk.hp = 0;
    until(b, (x) => plan(x) === r.shed);
  });

  it('씻어 내려는 턴에는 동료가 독과 저주를 걸지 않는다', () => {
    for (const cls of ['mage', 'rogue'] as const) {
      const [b, u] = shedding(['warrior', cls, 'taoist']);
      const spent = Object.values(chooseOrders(b, living(b, 'ally'))).flatMap((o) => (o.cmd.kind === 'skill' ? [o.cmd.skill] : []));
      expect(spent, `${cls}: ${u.tell?.text}`).not.toContain('curse');
      expect(spent).not.toContain('needle');
    }
  });
});

describe('마디로 때리는 왕', () => {
  const r: Segments = rule('centking', 'segments');
  /** 기본 공격을 하려는 왕 */
  const poised = (form: number): [Battle, Unit] => {
    const b = court('centking', ['warrior'], { hp: 1e9 });
    Object.assign(foe(b), { form, stance: 'normal', plan: { kind: 'attack' }, tell: null });
    Object.assign(hero(b, 'warrior'), { hp: 1e6, maxHp: 1e6 });
    return [b, foe(b)];
  };

  it('마디가 남은 만큼 이어 때리고, 다칠 때마다 마디가 떨어져 비틀거린다', () => {
    for (const [form, more] of r.more.entries()) {
      const [b, u] = poised(form);
      u.hp = u.maxHp * (r.at[form] ?? 0) + 5e6;
      expect(encore(u)).toEqual(more);
      expect(damage(turn(b), hero(b, 'warrior'))).toHaveLength(1 + more.length);
    }
    const [b, u] = poised(0);
    for (const [i, share] of r.at.entries()) {
      u.hp = Math.floor(u.maxHp * share);
      hero(b, 'warrior').spd = 999;
      const ev = turn(b, { warrior: hit(u) });
      expect([u.form, has(u, 'broken')]).toEqual([i + 1, true]);
      expect(all(ev, 'form').map((e) => e.form)).toEqual([i + 1]);
    }
    expect(has(u, 'rage')).toBe(true);
    turn(b);
    turn(b);
    expect([has(u, 'broken'), has(u, 'rage')]).toEqual([false, true]);
  });

  it('예고에 때릴 횟수를 적고, 느려지면 한 번만 때린다', () => {
    const b = court('centking', ['warrior', 'mage']);
    const u = until(b, (x) => x.plan?.kind === 'attack' && x.stance !== 'counter');
    expect(u.tell?.text).toBe(`${r.more[0]!.length + 1}번 때린다`);
    u.status.frost = 3;
    expect(encore(u)).toEqual([]);
    delete u.status.frost;
    u.plan = { kind: 'skill', skill: 'stampede' };
    expect(encore(u)).toEqual([]);
  });

  it('반격 자세로 받으면 때릴 때마다 되받아 맞는다', () => {
    const [b, u] = poised(0);
    expect(damage(turn(b, { warrior: hit(u, 'counter') }), u)).toHaveLength(1 + r.more[0]!.length);
  });
});

describe('다시 돋게 하는 왕', () => {
  const r: Regrow = rule('reishi', 'regrow');
  const mushrooms = (b: Battle): Unit[] => living(b, 'enemy').filter((x) => x !== foe(b));

  it('쓰러진 버섯을 정해진 턴에 약한 몸으로 되살리고, 정해진 수만큼만 심는다', () => {
    const b = court('reishi', ['warrior']);
    const u = foe(b);
    const full = new Map(mushrooms(b).map((x) => [x.mob, x.maxHp]));
    for (let calls = 1; calls <= r.calls; calls++) {
      for (const x of mushrooms(b)) x.hp = 0;
      until(b, (x) => plan(x) === r.sow);
      expect(u.tell?.text).toBe(r.hint);
      const ev = turn(b);
      const back = all(ev, 'join').map((e) => e.unit);
      expect(back.map((x) => x.mob).sort()).toEqual([...r.escort!].sort());
      for (const x of back) expect(near(x.maxHp, full.get(x.mob)! * r.frail, 0.01)).toBe(true);
      expect(all(ev, 'log').some((e) => e.text.includes(r.spent))).toBe(calls === r.calls);
    }
    for (const x of mushrooms(b)) x.hp = 0;
    for (let i = 0; i < r.every * 2; i++) {
      expect(plan(u)).not.toBe(r.sow);
      turn(b);
    }
  });

  it('불에 타서 쓰러진 것은 돋지 않고, 갈라진 반쪽은 따로 세지 않는다', () => {
    const b = court('reishi', ['mage']);
    const [ball] = mushrooms(b);
    Object.assign(ball!, { hp: 1, evade: 0 });
    turn(b, { mage: cast(hero(b, 'mage'), 'fire', ball) });
    expect(ball!.hp).toBe(0);
    const mold = mushrooms(b).find((x) => x.mob === 'mold')!;
    // 불이 아닌 것으로 쓰러져 둘로 갈라지고, 반쪽도 모두 쓰러진다
    Object.assign(mold, { hp: 5, status: { poison: 2 }, sting: { poison: 50 } });
    turn(b);
    expect(mushrooms(b)).toHaveLength(2);
    for (const x of mushrooms(b)) x.hp = 0;
    until(b, (x) => plan(x) === r.sow);
    expect(all(turn(b), 'join').map((e) => e.unit.mob)).toEqual(['mold']);
  });

  it('자리가 차 있으면 심지 않고, 빈자리만큼만 돋게 한다. 돋지 못한 것은 다음에 돋는다', () => {
    const b = court('reishi', ['warrior']);
    for (const x of mushrooms(b)) x.hp = 0;
    turn(b);
    summon(b, [], Array.from({ length: MAX_FOES }, () => 'hericium' as const));
    for (const x of mushrooms(b)) x.atk = 0;
    expect(living(b, 'enemy')).toHaveLength(MAX_FOES);
    for (let i = 0; i < r.every * 2; i++) {
      expect(plan(foe(b))).not.toBe(r.sow);
      turn(b);
    }
    const back = [1, 2].flatMap(() => {
      mushrooms(b).find((x) => x.mob === 'hericium')!.gone = true;
      until(b, (x) => plan(x) === r.sow);
      const out = all(turn(b), 'join').map((e) => e.unit.mob);
      expect(out).toHaveLength(1);
      return out;
    });
    expect(back.sort()).toEqual([...r.escort!].sort());
  });

  it('심으려는 사이에 자리가 차면 그냥 때리고, 심은 것으로 치지 않는다', () => {
    const b = court('reishi', ['warrior']);
    for (const x of mushrooms(b)) x.hp = 0;
    const u = until(b, (x) => plan(x) === r.sow);
    summon(b, [], Array.from({ length: MAX_FOES }, () => 'hericium' as const));
    const ev = turn(b);
    expect([all(ev, 'join').length, all(ev, 'mobskill').some((e) => e.skill === r.sow), u.mem.called ?? 0]).toEqual([0, false, 0]);
    expect(all(ev, 'melee').some((e) => e.uid === u.uid)).toBe(true);
  });

  it('곁에 선 것만큼 턴마다 아물고, 불에 데면 멎는다', () => {
    const b = court('reishi', ['mage']);
    const u = foe(b);
    const { feeds } = MOBS.reishi;
    const healed = (act: () => BattleEvent[]): number => ((u.hp = u.maxHp / 2), Object.assign(u, { plan: { kind: 'idle' }, status: {}, sting: {} }), sum(all(act(), 'heal').filter((e) => e.uid === u.uid).map((e) => e.amount)));
    for (const x of mushrooms(b)) Object.assign(x, { hp: 1e6, maxHp: 1e6, atk: 0 });
    expect(healed(() => turn(b))).toBe(u.maxHp * feeds! * r.escort!.length);
    expect(healed(() => turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) }))).toBe(0);
    mushrooms(b)[0]!.gone = true;
    expect(healed(() => turn(b))).toBe(u.maxHp * feeds!);
    for (const x of mushrooms(b)) x.gone = true;
    expect(healed(() => turn(b))).toBe(0);
  });
});

describe('어둡게 덮는 왕', () => {
  const r: Dark = rule('wellfrog', 'dark');
  const covered = (heroes: ClassId[] = ['mage']): [Battle, Unit] => {
    const b = court('wellfrog', heroes);
    return [b, until(b, (x) => x.form === 1)];
  };

  it('덮은 동안 하려는 일이 보이지 않고, 정해진 턴 뒤에 저절로 밝아진다', () => {
    const b = court('wellfrog', ['warrior']);
    const u = until(b, (x) => plan(x) === r.lid);
    expect([veiled(u), u.tell?.text]).toEqual([false, r.hint]);
    turn(b);
    let dim = 0;
    while (u.form === 1) {
      dim += 1;
      expect(veiled(u)).toBe(true);
      // 보이지 않는 적의 자세는 아무도 모르는 것으로 친다
      expect(look(b, hero(b, 'warrior'), {}).threats.every((t) => t.near)).toBe(true);
      turn(b);
    }
    expect([dim, veiled(u), has(u, 'broken')]).toEqual([r.turns, false, false]);
  });

  it('어두울 때 불에 맞으면 밝아져, 하려던 일을 잊고 비틀거린다', () => {
    const [b, u] = covered();
    const mage = hero(b, 'mage');
    mage.spd = 999;
    expect([topples(u, 1, true), topples(u, 1e9, false)]).toEqual([true, false]);
    const ev = turn(b, { mage: cast(mage, 'fire', u) });
    expect([all(ev, 'mobskill'), damage(ev, mage), u.form, has(u, 'broken')]).toEqual([[], [], 0, true]);
    // 덮기 전에 맞은 불은 세지 않는다
    const c = court('wellfrog', ['mage']);
    const w = until(c, (x) => plan(x) === r.lid);
    hero(c, 'mage').spd = 999;
    turn(c, { mage: cast(hero(c, 'mage'), 'fire', w) });
    expect(w.form).toBe(1);
  });

  it('별똥별은 떨어질 때까지 어두울 왕만 비틀거리게 한다', () => {
    const called = (left: number): boolean[] => {
      const [b, u] = covered();
      while (u.mem.left! > left) turn(b);
      const told = topples(u, 1, true, 1);
      turn(b, { mage: cast(hero(b, 'mage'), 'meteor') });
      turn(b);
      return [told, has(u, 'broken')];
    };
    expect([called(1), called(0)]).toEqual([[true, true], [false, false]]);
  });

  it('동료는 어두워지면 불부터 쓴다', () => {
    const [b, u] = covered(['warrior', 'mage', 'taoist']);
    const mage = hero(b, 'mage');
    mage.slots = ['fire', 'shock', 'frost', 'needle'].filter((id): id is typeof mage.slots[number] => id in SKILLS) as typeof mage.slots;
    Object.assign(mage, { cooldown: {}, mp: mage.maxMp });
    const { cmd } = chooseOrders(b, living(b, 'ally'))[mage.uid]!;
    expect(cmd).toMatchObject({ kind: 'skill', skill: 'fire', target: u.uid });
  });
});

describe('새끼가 튀어나오는 왕', () => {
  const r: Crowd = rule('roachking', 'crowd');

  it('맞을 때마다 하나씩 튀어나오고, 정해진 수가 넘으면 그친다', () => {
    const b = court('roachking', ['warrior']);
    const u = foe(b);
    let out = 0;
    for (let i = 0; i < r.pups + 3; i++) {
      Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
      const ev = turn(b, { warrior: hit(u) });
      expect(all(ev, 'join').map((e) => e.unit.mob), `${i + 1}번째`).toEqual(i < r.pups ? [r.pup] : []);
      out += all(ev, 'join').length;
      for (const x of foes(b).slice(1)) x.gone = true;
    }
    expect(out).toBe(r.pups);
    // 맞지 않으면 나오지 않는다
    expect(all(turn(court('roachking', ['warrior'])), 'join')).toEqual([]);
  });

  it('한 번에 크게 맞으면 뒤집혀 하려던 일을 잊고, 뒤집힌 동안에는 새끼도 나오지 않는다', () => {
    const b = court('roachking', ['warrior']);
    const u = foe(b);
    const flip = u.maxHp * r.flip;
    expect([topples(u, flip, false), topples(u, flip - 1, true)]).toEqual([true, false]);
    const ev = dent(b, 'warrior', flip);
    expect([all(ev, 'join'), has(u, 'broken')]).toEqual([[], true]);
    expect(all(ev, 'melee').every((e) => e.uid === 'warrior')).toBe(true);
    expect(topples(u, flip, false)).toBe(false);
    expect(all(turn(b, { warrior: hit(u) }), 'join')).toEqual([]);
    expect(has(u, 'broken')).toBe(false);
  });

  it('되받아 맞거나 별똥별에 맞은 것도 맞은 것이다', () => {
    const b = court('roachking', ['warrior']);
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    expect(all(ev, 'melee').map((e) => e.counter ?? false)).toEqual([false, true]);
    expect(all(ev, 'join').map((e) => e.unit.mob)).toEqual([r.pup]);

    const c = court('roachking', ['mage']);
    Object.assign(foe(c), { stance: 'normal', plan: { kind: 'idle' } });
    expect(all(turn(c, { mage: cast(hero(c, 'mage'), 'meteor') }), 'join')).toEqual([]);
    Object.assign(foe(c), { stance: 'normal', plan: { kind: 'idle' } });
    expect(all(turn(c), 'join').map((e) => e.unit.mob)).toEqual([r.pup]);
  });

  it('독과 화상에는 튀어나오지 않는다', () => {
    const b = court('roachking', ['warrior']);
    Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: 500 } });
    const ev = turn(b);
    expect([damage(ev, foe(b), 'poison').length, all(ev, 'join')]).toEqual([1, []]);
  });
});

it.each([['bullfrog', 'gulp'], ['stork', 'plunge']] as const)('%s의 큰 기술에 맞을 피해를 동료가 실제와 비슷하게 본다', (king, skill) => {
  const b = court(king);
  const u = until(b, (x) => plan(x) === skill && x.plan?.kind === 'skill');
  u.atk = 60;
  const prey = living(b, 'ally').find((x) => x.uid === u.tell!.target)!;
  const [threat] = look(b, living(b, 'ally').find((x) => x !== prey)!, {}).threats.filter((x) => x.from === u.uid);
  expect(threat).toMatchObject({ to: prey.uid, wide: false });
  expect(near(damage(turn(b), prey, 'skill')[0]!, threat!.blow, 0.12)).toBe(true);
});

describe('왕이 주는 노리개', () => {
  it('꿀단지: 쉬면 모두가 체력을 되찾는다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['worm'], ready: (h) => void (h.charm = h.cls === 'warrior' ? 'honeypot' : null) });
    Object.assign(foe(b), { atk: 0 });
    for (const u of living(b, 'ally')) u.hp = 10;
    const ev = turn(b, { mage: hit(foe(b)) });
    for (const u of living(b, 'ally')) expect(sum(all(ev, 'heal').filter((e) => e.uid === u.uid).map((e) => e.amount)), u.name).toBe(Math.round(u.maxHp * 0.08));
  });

  it('울음주머니: 싸움이 시작될 때 적 모두가 겁을 먹고 한 턴 뒤에 풀린다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm', 'beetle'], ready: (h) => void (h.charm = 'croaksac') });
    expect(foes(b).every((u) => has(u, 'fear'))).toBe(true);
    turn(b);
    expect(foes(b).some((u) => has(u, 'fear'))).toBe(false);
  });

  it('더듬이: 이번 턴에 다른 사람이 먼저 친 적을 더 아프게 때린다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['worm'], ready: (h) => void (h.charm = h.cls === 'rogue' ? 'feeler' : null) });
    const [w, r, u] = [hero(b, 'warrior'), hero(b, 'rogue'), foe(b)];
    Object.assign(u, { hp: 1e6, maxHp: 1e6, evade: 0, stance: 'normal', plan: { kind: 'idle' }, atk: 0 });
    Object.assign(r, { crit: 0, spd: 1 });
    Object.assign(w, { crit: 0, spd: 999 });
    const plain = forecast(b, r, hit(u))!;
    const ev = turn(b, { warrior: hit(u), rogue: hit(u) });
    expect(near(damage(ev, u)[1]!, plain * 1.2, 0.08)).toBe(true);
    // 턴이 바뀌면 다시 센다
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
    expect(near(damage(turn(b, { rogue: hit(u) }), u)[0]!, plain, 0.08)).toBe(true);
  });

  it('달팽이집: 수비로 턴을 넘기면 다음 한 대를 막는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm'], ready: (h) => void (h.charm = 'snailhouse') });
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    Object.assign(u, { hp: 1e6, maxHp: 1e6, crit: 0, plan: { kind: 'idle' }, stance: 'normal' });
    Object.assign(me, { evade: 0 });
    expect(me.mem.shell).toBeUndefined();
    turn(b, { warrior: { stance: 'guard', cmd: { kind: 'rest' } } });
    expect(me.mem.shell).toBe(1);
    const open = plainDamage(b, u, { ...me, stance: 'normal', mem: {} }, u.atk, { kind: 'hit' });
    Object.assign(u, { plan: { kind: 'attack' }, stance: 'normal' });
    const ev = turn(b);
    expect(near(damage(ev, me)[0]!, open * TRAITS.shell.by, 0.2)).toBe(true);
    expect(me.mem.shell).toBe(0);
    // 막아 냈다고 무너지지는 않는다
    expect(has(me, 'broken')).toBe(false);
  });

  it('황새 다리 나막신: 선공 자세로 치면 더 아프다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['worm'], ready: (h) => void (h.charm = h.cls === 'warrior' ? 'storkclog' : null) });
    const rate = (cls: ClassId): number => forecast(b, hero(b, cls), hit(foe(b), 'first'))! / forecast(b, hero(b, cls), hit(foe(b)))!;
    expect(rate('warrior') / rate('rogue')).toBeCloseTo(1.25, 1);
  });

  it('업구렁이 허물: 처음 걸리는 나쁜 것을 한 번 벗어 버린다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['worm'], ready: (h) => void (h.charm = h.cls === 'warrior' ? 'moltskin' : null) });
    const u = foe(b);
    Object.assign(u, { hp: 1e6, maxHp: 1e6, atk: 1 });
    const poisoned = (): boolean => {
      Object.assign(u, { stance: 'normal', plan: { kind: 'skill', skill: 'sporefan' }, tell: null });
      for (const x of living(b, 'ally')) Object.assign(x, { hp: x.maxHp, evade: 0, status: {}, sting: {} });
      turn(b);
      return has(hero(b, 'warrior'), 'poison');
    };
    let first = 0;
    while (!hero(b, 'warrior').spent.includes('molt')) {
      expect(poisoned()).toBe(false);
      expect(++first).toBeLessThan(30);
    }
    let again = 0;
    while (!poisoned()) expect(++again).toBeLessThan(30);
  });

  it('짚신 마흔 켤레: 기본 공격이 적힌 만큼 한 번 더 나간다', () => {
    const swung = (charm: boolean): number => {
      const b = stage({ heroes: ['warrior'], mobs: ['worm'], ready: (h) => void (h.charm = charm ? 'strawshoes' : null) });
      const u = foe(b);
      let n = 0;
      for (let i = 0; i < 400; i++) {
        Object.assign(u, { hp: 1e9, maxHp: 1e9, atk: 0, evade: 0, stance: 'normal', plan: { kind: 'idle' } });
        n += damage(turn(b, { warrior: hit(u) }), u).length;
      }
      return n / 400;
    };
    expect(swung(false)).toBe(1);
    expect(near(swung(true) - 1, CHARMS.strawshoes.extra!, 0.25)).toBe(true);
  });

  it('포자 주머니: 적을 쓰러뜨리면 남은 적이 모두 중독된다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm', 'beetle', 'beetle'], ready: (h) => void (h.charm = 'sporebag') });
    for (const u of foes(b)) Object.assign(u, { hp: 1e6, maxHp: 1e6, atk: 0, evade: 0, stance: 'normal', plan: { kind: 'idle' } });
    turn(b, { warrior: hit(foe(b, 1)) });
    expect(foes(b).some((u) => has(u, 'poison'))).toBe(false);
    Object.assign(foe(b, 1), { hp: 1, stance: 'normal' });
    turn(b, { warrior: hit(foe(b, 1)) });
    expect(foes(b).map((u) => has(u, 'poison'))).toEqual([true, false, true]);
  });

  it('포자 주머니: 별똥별로 쓰러뜨려도 듣고, 설명에 적힌 턴만큼 다친다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['worm', 'beetle'], ready: (h) => void (h.charm = 'sporebag') });
    for (const u of foes(b)) Object.assign(u, { hp: 1e6, maxHp: 1e6, atk: 0, evade: 0 });
    turn(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    foe(b, 1).hp = 1;
    const ticks = Array.from({ length: 6 }, () => damage(turn(b), foe(b), 'poison').length);
    expect(foe(b, 1).hp).toBe(0);
    expect(sum(ticks)).toBe(Number(/(\d+)턴/.exec(CHARMS.sporebag.desc)![1]));
  });

  it('두레박: 수비로 턴을 넘기면 마력이 더 돌아온다', () => {
    const gained = (stance: 'guard' | 'normal', charm: boolean): number => {
      const b = stage({ heroes: ['mage'], mobs: ['worm'], ready: (h) => void (h.charm = charm ? 'wellpail' : null) });
      const me = hero(b, 'mage');
      me.mp = 0;
      foe(b).atk = 0;
      turn(b, { mage: { stance, cmd: { kind: 'rest' } } });
      return me.mp / me.maxMp;
    };
    expect(gained('guard', true) - gained('guard', false)).toBeCloseTo(CHARMS.wellpail.draws!, 1);
    expect(gained('normal', true)).toBe(gained('normal', false));
  });

  it('바퀴 더듬이: 맞을 때마다 더 아프게 때리고, 정해진 만큼만 쌓인다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['worm'], ready: (h) => void (h.charm = 'roachhorn') });
    const [me, u] = [hero(b, 'warrior'), foe(b)];
    const { by, most } = CHARMS.roachhorn.grudge!;
    const blow = (): number => plainDamage(b, me, { ...u, stance: 'normal' }, 1000, { kind: 'hit' }, 'normal');
    const first = blow();
    for (let i = 1; i <= most + 2; i++) {
      Object.assign(me, { hp: me.maxHp, evade: 0 });
      Object.assign(u, { hp: 1e6, maxHp: 1e6, atk: 1, stance: 'normal', plan: { kind: 'attack' } });
      turn(b);
      expect(blow() / first).toBeCloseTo(1 + by * Math.min(i, most));
    }
  });

  it('돌부처 조각: 합격기에 짝으로 나선 턴은 쉰 것이 아니다', () => {
    const taken = (charm: boolean): number => {
      const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['worm'], ready: (h) => void (h.charm = charm && h.cls === 'rogue' ? 'stonebuddha' : null) });
      const [me, u] = [hero(b, 'rogue'), foe(b)];
      Object.assign(u, { hp: 1e6, maxHp: 1e6, crit: 0, plan: { kind: 'attack' }, stance: 'normal' });
      Object.assign(me, { evade: 0 });
      me.status.taunt = 9;
      b.momentum = 100;
      return sum(damage(turn(b, { warrior: { stance: 'normal', cmd: { kind: 'combo', combo: 'cross', mate: me.uid, target: u.uid } } }), me));
    };
    expect(taken(false)).toBeGreaterThan(0);
    expect(near(taken(true) / taken(false), 1, 0.15)).toBe(true);
  });

  it('돌부처 조각: 홀려서 동료를 치는 턴도 쉰 것이 아니다', () => {
    const taken = (charm: boolean, dazed: boolean): number => {
      const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['worm'], ready: (h) => void (h.charm = charm && h.cls === 'warrior' ? 'stonebuddha' : null) });
      const [me, u] = [hero(b, 'warrior'), foe(b)];
      Object.assign(u, { hp: 1e6, maxHp: 1e6, crit: 0, plan: { kind: 'attack' }, stance: 'normal' });
      Object.assign(me, { evade: 0, spd: 0 });
      me.status.taunt = 9;
      if (dazed) me.status.charm = 3;
      return sum(damage(turn(b), me));
    };
    expect(near(taken(true, true) / taken(false, true), 1, 0.15)).toBe(true);
    expect(near(taken(true, false) / taken(false, false), 0.5, 0.15)).toBe(true);
  });

  it('돌부처 조각: 쉬거나 물건을 쓰는 턴에만 덜 다친다', () => {
    const taken = (cmd: 'rest' | 'item' | 'attack', charm: boolean): number => {
      const b = stage({ heroes: ['warrior'], mobs: ['worm'], ready: (h) => void (h.charm = charm ? 'stonebuddha' : null) });
      const [me, u] = [hero(b, 'warrior'), foe(b)];
      Object.assign(u, { hp: 1e6, maxHp: 1e6, crit: 0, plan: { kind: 'attack' }, stance: 'normal' });
      Object.assign(me, { evade: 0, spd: 999 });
      const ev = turn(b, { warrior: cmd === 'attack' ? hit(u) : { stance: 'normal', cmd: cmd === 'rest' ? { kind: 'rest' } : { kind: 'item', item: 'meat', target: me.uid } } });
      return sum(damage(ev, me));
    };
    for (const cmd of ['rest', 'item', 'attack'] as const) expect(near(taken(cmd, true) / taken(cmd, false), cmd === 'attack' ? 1 : 0.5, 0.15), cmd).toBe(true);
  });
});

it('왕마다 자료가 갖추어져 있다', () => {
  for (const id of KING_IDS) {
    const { rule: r, exp, row } = MOBS[id];
    expect(r, id).toBeDefined();
    expect([exp > 0, row], id).toEqual([true, 0]);
    // 여느 턴에 쓰는 기술의 확률을 모두 더해도 1을 넘지 않는다
    for (const moves of [r!.moves, ...(r!.kind === 'plates' ? [r!.naked] : [])]) expect(sum(Object.values(moves)), id).toBeLessThan(1);
    for (const skill of Object.keys(r!.moves)) expect(MOB_SKILLS[skill as keyof typeof MOB_SKILLS], skill).toBeDefined();
  }
});
