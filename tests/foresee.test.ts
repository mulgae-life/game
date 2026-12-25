import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { incoming, look, sooner } from '../src/core/ai/view';
import { NAMED_MAX, ORB_FULL, forecast, has, linksOn, living, resolveRound, startBattle, unitOf } from '../src/core/battle';
import { castCombo } from '../src/core/battle/combos';
import { heroAct } from '../src/core/battle/heroes';
import { makeHero, planOf } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import { BOSS_IDS } from '../src/data/mobs';
import { ARTS, CLASSES, CLASS_IDS } from '../src/data/classes';
import { LINKS } from '../src/data/links';
import { COMBOS, SKILLS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { ArtId, Battle, ClassId, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { calm, cast, does, foe, foes, hero, hit, near, stage, still, sum, damage } from './kit';

// 뒷사람은 앞사람이 고른 일이 벌어진 뒤를 그려 보고 명령을 고른다. 그린 것이 실제 규칙과 어긋나면 연계와 예상치가 틀린다

const SKILL_IDS = Object.keys(SKILLS) as SkillId[];
const artsOf = (cls: ClassId): ArtId[] => CLASSES[cls].ranks.flat().map((r) => r.art);

/** 네 사람과, 막고 있거나 기를 모으는 적 셋. 아무도 쓰러지지 않는다 */
function scene(cls: ClassId, arts: ArtId[]): Battle {
  const b = stage({ heroes: CLASS_IDS, mobs: ['lostwarrior', 'lostrogue', 'lostmage'] });
  calm(b);
  Object.assign(foe(b, 0), { stance: 'guard' });
  Object.assign(foe(b, 1), { charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
  for (const u of b.units) if (u.side === 'ally') u.status.fear = 3;
  const u = hero(b, cls);
  Object.assign(u, { arts, spd: 1000, mp: Math.round(u.maxMp * 0.9) });
  return b;
}
const marks = (b: Battle): object => Object.fromEntries(b.units.map((u) => [u.uid, { status: u.status, sting: u.sting, stance: u.side === 'enemy' ? u.stance : null, charging: u.charging !== null }]));

/** 그린 것과 치른 것. make는 두 판에서 똑같이 명령을 만든다 */
function both(cls: ClassId, arts: ArtId[], make: (b: Battle, u: Unit) => Order, act: (b: Battle, u: Unit, o: Order) => void = (b, u, o) => heroAct(b, [], u, o.cmd as never)): [object, object] {
  const [plan, real] = [scene(cls, arts), scene(cls, arts)];
  const next = CLASS_IDS.find((c) => c !== cls)!;
  const drawn = look(plan, hero(plan, next), { [cls]: make(plan, hero(plan, cls)) }).b;
  act(real, hero(real, cls), make(real, hero(real, cls)));
  return [marks(drawn), marks(real)];
}

describe('앞사람의 일을 미리 그린 것', () => {
  // 빨아들인 적은 사라지므로 아래에서 따로 본다
  it.each(SKILL_IDS.filter((id) => !SKILLS[id].feasts).map((id) => [SKILLS[id].name, id] as const))('%s 뒤에 남는 것이 실제와 같다', (_, id) => {
    const { cls, target } = SKILLS[id];
    for (const art of [null, ...artsOf(cls)]) {
      for (const at of [0, 1]) {
        const make = (b: Battle, u: Unit): Order => {
          const mate = b.units.find((x) => x.side === 'ally' && x.cls !== cls)!;
          if (target === 'fallen') mate.hp = 0;
          return cast(u, id, target === 'self' ? u : target === 'ally' || target === 'fallen' ? mate : foe(b, at), 3);
        };
        const [drawn, real] = both(cls, art ? [art] : [], make);
        expect(drawn, `${art ? ARTS[art].name : '재주 없음'}, ${at}번 적`).toEqual(real);
      }
    }
  });

  it('독을 바른 칼로 치면 독이 묻는 것까지 그린다', () => {
    for (const arts of [[], ['contagion']] as ArtId[][]) {
      for (const echo of [false, true]) {
        const ready = (u: Unit): void => void Object.assign(u.status, { venom: 3, ...(echo ? { echo: 3 } : {}) });
        for (const make of [(b: Battle, u: Unit) => (ready(u), hit(foe(b))), (b: Battle, u: Unit) => (ready(u), cast(u, 'backstab', foe(b)))]) {
          const [drawn, real] = both('rogue', arts, make);
          expect(drawn).toEqual(real);
          expect(JSON.stringify(real)).toContain('poison');
        }
      }
    }
  });

  it.each(Object.values(COMBOS).map((c) => [c.name, c] as const))('%s 뒤에 남는 것이 실제와 같다', (_, c) => {
    const [cls, mate] = c.pair;
    const act = (b: Battle, u: Unit): void => void castCombo(b, [], u, unitOf(b, mate), c.id, foe(b).uid);
    const [drawn, real] = both(cls, [], (b) => {
      b.momentum = 100;
      for (const u of b.units) delete u.status.fear;
      return does({ kind: 'combo', combo: c.id, mate, target: foe(b).uid });
    }, act);
    expect(drawn).toEqual(real);
  });

  it('터진 연계로 사라질 것과 부적으로 씻길 것은 남기지 않는다', () => {
    const marked = (s: StatusId) => (b: Battle, u: Unit): void => {
      Object.assign(foe(b).status, { [s]: 4 });
      if (s === 'poison') foe(b).sting.poison = 100;
      u.hp = u.maxHp;
    };
    for (const l of Object.values(LINKS).filter((x) => x.on === 'foe')) {
      for (const by of l.by) {
        const [drawn, real] = both(l.pair[1], [], (b, u) => {
          marked(l.mark)(b, u);
          return cast(u, by, foe(b));
        });
        expect(drawn, `${l.name}, ${SKILLS[by].name}`).toEqual(real);
      }
    }
    const [drawn, real] = both('warrior', [], (b) => {
      Object.assign(hero(b, 'mage').status, { curse: 4, burn: 3 });
      hero(b, 'mage').sting.burn = 40;
      return does({ kind: 'item', item: 'talisman', target: hero(b, 'mage').uid });
    });
    expect(drawn).toEqual(real);
  });

  it('나보다 늦게 움직이는 사람이 거는 것은 아직 없다', () => {
    const b = scene('taoist', []);
    hero(b, 'taoist').spd = 0;
    const seen = look(b, hero(b, 'warrior'), { taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) }).b;
    expect(has(unitOf(seen, foe(b).uid), 'broken')).toBe(false);
    expect(unitOf(seen, foe(b).uid).stance).toBe('guard');
  });

  it('빨아들이기로 한 적은 남지 않은 것으로 본다', () => {
    const b = scene('rogue', []);
    foe(b).hp = 1000;
    const v = look(b, hero(b, 'warrior'), { rogue: cast(hero(b, 'rogue'), 'drain', foe(b)) });
    expect(v.foes.map((f) => f.uid)).toEqual(foes(b).slice(1).map((f) => f.uid));
    expect(v.onTurn.get(foe(b).uid)).toBe(0);
  });
});

describe('고르는 동안의 싸움', () => {
  it.each(BOSS_IDS)('%s: 명령을 고르기만 해서는 아무것도 달라지지 않는다', (boss) => {
    for (const build of [0, 1, 2]) {
      const heroes = CLASS_IDS.map((c) => ({ ...makeHero(c, c === 'warrior' ? 'me' : c, 24), slots: planOf(c, 24, build) }));
      const b = startBattle({ rng: makeRng(11 + build), floor: 'void1', heroes, mobs: [boss], boss, bag: { meat: 5, wine: 5, ginseng: 3, talisman: 3, acorn: 0 }, helpers: 10 });
      for (let turn = 0; turn < 24 && !b.over; turn++) {
        const before = JSON.stringify(b);
        const team = living(b, 'ally');
        const orders = chooseOrders(b, team, {}, team[0]);
        expect(JSON.stringify(b)).toBe(before);
        resolveRound(b, orders);
      }
    }
  });

  it('정화를 고르고 다음 사람의 창을 열어도 명부의 획은 그대로다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['reaper'], boss: 'reaper' });
    for (const u of b.units) if (u.side === 'ally') u.mem.named = NAMED_MAX - 1;
    const wash = cast(hero(b, 'taoist'), 'purify', undefined, 1, 'first');
    hero(b, 'taoist').spd = 1000;
    look(b, hero(b, 'warrior'), { taoist: wash });
    chooseOrders(b, living(b, 'ally').filter((u) => u.cls !== 'taoist'), { taoist: wash });
    expect(living(b, 'ally').map((u) => u.mem.named)).toEqual(CLASS_IDS.map(() => NAMED_MAX - 1));
  });

  it('뒤를 잡힌 적은 첫 턴에 아무도 때리지 않으므로 막지 않는다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot', 'egg', 'onefoot'], seed, more: { ambush: true } });
      expect(living(b, 'ally').map((u) => incoming(look(b, u, {}), u.uid))).toEqual([0, 0, 0, 0]);
      const orders = Object.values(chooseOrders(b, living(b, 'ally')));
      for (const o of orders) {
        expect(o.stance).not.toBe('counter');
        expect(o.cmd.kind === 'skill' && SKILLS[o.cmd.skill].gives?.status).not.toBe('vajra');
      }
      const hp = living(b, 'ally').map((u) => u.hp);
      for (const u of foes(b)) Object.assign(u, { hp: 1e6, maxHp: 1e6 });
      resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, does({ kind: 'rest' })])));
      expect(living(b, 'ally').map((u) => u.hp)).toEqual(hp);
    }
  });

  it('해일이 와도 여의주를 먼저 깰 수 있으면 깬다', () => {
    for (let seed = 1; seed <= 10; seed++) {
      const b = stage({ heroes: CLASS_IDS, mobs: ['imugi', 'orb'], boss: 'imugi', seed });
      const [lord, orb] = [foe(b, 0), foe(b, 1)];
      Object.assign(orb, { hp: 100 });
      orb.mem.light = ORB_FULL;
      Object.assign(lord, { plan: { kind: 'skill', skill: 'tidal' }, tell: { text: '해일', tone: 'warn' }, stance: 'normal' });
      hero(b, 'rogue').spd = lord.spd + 30;
      // 금강불괴로는 막을 수 없는 턴이다
      hero(b, 'taoist').cooldown.vajra = 5;
      const ev = resolveRound(b, chooseOrders(b, living(b, 'ally')));
      expect(ev.some((e) => e.t === 'mobskill' && e.skill === 'tidal'), `${seed}번`).toBe(false);
    }
  });

  it('움직이는 차례는 턴이 시작될 때의 모습으로 셈한다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['lostwarrior'] });
    foe(b).spd = 200;
    hero(b, 'mage').spd = 1000;
    const v = look(b, hero(b, 'taoist'), { mage: cast(hero(b, 'mage'), 'frost', foe(b)) });
    const drawn = unitOf(v.b, foe(b).uid);
    expect(has(drawn, 'frost')).toBe(true);
    expect(sooner(v, 'normal', { kind: 'rest' }, drawn)).toBe(0);
  });

  it('전사가 눈길을 끌었으면 예고된 사람은 막지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['tusk'], boss: 'tusk' });
    const target = hero(b, 'rogue').uid;
    // 오기가 있어 기를 끊을 수 없다
    Object.assign(foe(b), { hp: 1e6, maxHp: 1e6, status: { grit: 9 }, charging: { skill: 'rush', target }, plan: { kind: 'skill', skill: 'rush', target }, tell: { text: '돌진한다', tone: 'warn', target }, stance: 'normal' });
    const roar = cast(hero(b, 'warrior'), 'roar', hero(b, 'warrior'), 1, 'guard');
    expect(chooseOrders(b, [hero(b, 'rogue')])[target]!.stance).toBe('guard');
    expect(chooseOrders(b, [hero(b, 'rogue')], { warrior: roar })[target]!.stance).not.toBe('guard');
  });

  it('이름이 불린 사람만 맞는다고 보지 않는다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['reaper'], boss: 'reaper' });
    const name = hero(b, 'mage').uid;
    Object.assign(foe(b), { plan: { kind: 'skill', skill: 'rope' }, tell: { text: '이름', tone: 'warn', target: name }, stance: 'normal' });
    const v = look(b, hero(b, 'warrior'), {});
    for (const u of living(b, 'ally')) expect(incoming(v, u.uid)).toBeGreaterThan(0);
  });

  it('기를 끊기로 한 적은 이번 턴에 때리지 않는 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { hp: 1e6, maxHp: 1e6, charging: { skill: 'stomp', target: 'warrior' }, plan: { kind: 'skill', skill: 'stomp', target: 'warrior' }, tell: { text: '내리찍기', tone: 'warn', target: 'warrior' }, stance: 'normal' });
    const v = look(b, hero(b, 'warrior'), { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, 'first') });
    expect(incoming(look(b, hero(b, 'warrior'), {}), 'warrior')).toBeGreaterThan(0);
    expect(incoming(v, 'warrior')).toBe(0);
  });

  it('나보다 늦더라도 적보다 먼저 묶는 사람이 있으면 맞지 않을 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal' });
    foe(b).spd = 5;
    hero(b, 'rogue').spd = hero(b, 'mage').spd + 50;
    const v = look(b, hero(b, 'rogue'), { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect(CLASS_IDS.map((c) => incoming(v, c))).toEqual([0, 0, 0, 0]);
  });

  it('연막을 치기로 했으면 그만큼 덜 맞을 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal', tell: null });
    const hurt = (given: Record<string, Order>): number => incoming(look(b, hero(b, 'taoist'), given), 'warrior');
    const { evade } = hero(b, 'warrior');
    expect(hurt({ rogue: cast(hero(b, 'rogue'), 'smoke') }) / hurt({})).toBeCloseTo((1 - evade - STATUSES.dodge.by) / (1 - evade), 5);
  });

  // 도깨비 대장이 예고하는 것은 고른 자세로 이기고 지는 씨름뿐이다
  it.each(BOSS_IDS.filter((x) => x !== 'dokkaebi'))('%s: 예고한 것에 맞을 피해를 실제 평균과 비슷하게 본다', (boss) => {
    const heroes = CLASS_IDS.map((c) => ({ ...makeHero(c, c === 'warrior' ? 'me' : c, 24), slots: planOf(c, 24, 0) }));
    const b = startBattle({ rng: makeRng(5), floor: 'void1', heroes, mobs: boss === 'imugi' ? [boss, 'orb'] : [boss], boss, bag: { meat: 3, wine: 2, ginseng: 1, talisman: 1, acorn: 0 }, mended: true });
    const lord = foe(b);
    Object.assign(lord, { hp: lord.maxHp * 6, maxHp: lord.maxHp * 6 });
    // 구미호는 본모습이라야 기를 모은다
    if (boss === 'gumiho') Object.assign(lord, { form: 1, spent: ['beast'] });
    let [guess, dealt] = [0, 0];
    for (let turn = 0; turn < 20 && !b.over; turn++) {
      const plan = chooseOrders(b, living(b, 'ally'));
      if (lord.tell && lord.plan?.kind === 'skill') {
        // 고르는 사람의 일은 그림에 없으므로 쉬게 한다
        const me = living(b, 'ally')[0]!;
        const given = { ...plan, [me.uid]: does({ kind: 'rest' }) };
        guess += look(b, me, given).threats.filter((t) => t.from === lord.uid).reduce((n, t) => n + t.amount, 0);
        for (let seed = 1; seed <= 60; seed++) {
          const c = { ...structuredClone(b), rng: makeRng(seed * 97) };
          const ev = resolveRound(c, given);
          const at = ev.findIndex((e) => (e.t === 'mobskill' || (e.t === 'melee' && !e.counter)) && e.uid === lord.uid);
          const next = ev.findIndex((e, i) => i > at && (e.t === 'skill' || e.t === 'combo' || e.t === 'act' || (e.t === 'melee' && e.uid !== lord.uid)));
          if (at >= 0) dealt += living(b, 'ally').reduce((n, u) => n + sum(damage(ev.slice(at, next < 0 ? undefined : next), u)), 0) / 60;
        }
      }
      resolveRound(b, plan);
    }
    expect(dealt).toBeGreaterThan(0);
    expect(near(guess, dealt, 0.2), `어림 ${Math.round(guess)}, 실제 ${Math.round(dealt)}`).toBe(true);
  });

  it('두 번 움직이는 적은 두 번 때리는 것으로 본다', () => {
    const seenBy = (twice: number): number => {
      const b = stage({ heroes: ['warrior'], mobs: ['lostwarrior'] });
      Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal', tell: { text: '', tone: 'info' } });
      foe(b).mem.twice = twice;
      return incoming(look(b, hero(b, 'warrior'), {}), 'warrior');
    };
    expect(seenBy(1)).toBeGreaterThan(seenBy(0) * 1.5);
  });
});

describe('같은 턴에 잇는 연계', () => {
  it.each(Object.values(LINKS).map((l) => [l.name, l] as const))('%s: 앞사람의 명령만 보고도 터질 것을 안다', (_, l) => {
    const make = (): { b: Battle; given: Record<string, Order>; next: Order; to: Unit } => {
      const b = stage({ heroes: [...l.pair], mobs: ['lostwarrior'] });
      calm(b);
      const [a, c] = [hero(b, l.pair[0]), hero(b, l.pair[1])];
      Object.assign(a, { spd: c.spd + 100 });
      const [from, by] = [l.from[0]!, l.by[0]!];
      const { target } = SKILLS[from];
      return { b, given: { [a.uid]: cast(a, from, target === 'self' ? a : target === 'ally' ? c : foe(b)) }, next: cast(c, by, foe(b)), to: foe(b) };
    };
    const { b, given, next, to } = make();
    const v = look(b, hero(b, l.pair[1]), given);
    const by = l.by[0]!;
    expect(linksOn(v.b, v.me, by, unitOf(v.b, to.uid)).map((x) => x.id)).toContain(l.id);
    const guess = forecast(v.b, v.me, next)!;
    const ev = still(b, { ...given, [l.pair[1]]: next });
    expect(ev.filter((e) => e.t === 'link').map((e) => e.link)).toContain(l.id);
    // 터진 독까지 더한 피해가 예상과 맞아야 한다
    const mine = ev.slice(ev.findIndex((e) => e.t === 'skill' && e.uid === l.pair[1]));
    const done = mine.findIndex((e) => e.t === 'act' && e.uid !== l.pair[1]);
    const dealt = sum(damage(done < 0 ? mine : mine.slice(0, done), to).slice(0, l.burst ? 2 : 1));
    expect(near(dealt, guess, 0.09), `예상 ${guess}, 실제 ${dealt}`).toBe(true);
  });
});
