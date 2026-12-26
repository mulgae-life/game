import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { look } from '../src/core/ai/view';
import { aimable, baneOf, forecast, has, living, plainDamage, reachable, resolveRound, skillTargets } from '../src/core/battle';
import { MAX_FOES } from '../src/core/battle/state';
import type { Brood, Plates, RuleDef, Sky, Suitors, Swallow } from '../src/data/kings';
import { KING_IDS, MOBS, escortOf } from '../src/data/mobs';
import { MOB_SKILLS } from '../src/data/skills';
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
      kill(b, u);
      expect(b.over).toBe('win');
      expect(has(prey, 'gulped')).toBe(false);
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
