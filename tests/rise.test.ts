import { describe, expect, it } from 'vitest';
import { isRun } from '../src/app/storage';
import { chooseOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { strikers } from '../src/core/ai/kings';
import { shoveWorth } from '../src/core/ai/tricks';
import { look, output } from '../src/core/ai/view';
import { blockedBy, blowsOf, forecast, healPower, living, resolveRound, routeOf, talisman } from '../src/core/battle';
import { canRise, choresOf, rankUp, rise } from '../src/core/market';
import { derive, dressIn, dressOf, heroUnit, makeHero, outfit, risen, skillsOf, slotSkill, slotsOf, statsOf, titleIn, titleOf, wornBuild } from '../src/core/party';
import { leader, newRun, nextLoop, takeBuild, type Run } from '../src/core/run';
import { errandOf, markSeen, sceneFor } from '../src/core/story';
import type { Battle, ClassId, KingId, MobId, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { Ledger } from '../src/core/yard';
import { BUILDS, CLASSES, CLASS_IDS, RISE, SLOTS } from '../src/data/classes';
import { CHARMS, type CharmDef } from '../src/data/gear';
import { LINKS } from '../src/data/links';
import { MOBS } from '../src/data/mobs';
import { SKILLS, masteryBoost } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { Trait } from '../src/data/traits';
import { arrange } from '../src/view/battle/order';
import { all, calm, cast, court, damage, does, foe, foes, frail, freeze, hero, marks, near, quick, REST, stage, still, sum, tough, turn } from './kit';
import { copy, squad } from './play';

// 결말 뒤에 주인공만 한 번 더 하는 승급과, 그때 배우는 기술 넷

/** 결말 뒤의 일행. 앞의 두 번은 승급해 두었다 */
function after(cls: ClassId = 'warrior', level = 30): Run {
  const run = squad(cls, level);
  for (const h of run.party) while (h.rank < 2) rankUp(run, h);
  nextLoop(run);
  return run;
}
const skillOf = (cls: ClassId): SkillId => CLASSES[cls].rise.skill;
/** 운(±7%)에 반올림을 더한 폭 */
const LUCK = 0.08;

describe('한 번 더 하는 승급', () => {
  it('결말 뒤에, 앞의 두 번을 마친 주인공만 한 번 한다', () => {
    for (const cls of CLASS_IDS) {
      const before = squad(cls, 30);
      for (const h of before.party) while (h.rank < 2) rankUp(before, h);
      expect(canRise(before, leader(before)), `${cls} 결말 전`).toBe(false);
      const run = after(cls);
      expect(run.party.map((h) => canRise(run, h)), cls).toEqual([true, false, false, false]);
      expect(() => rise(run, run.party[1]!)).toThrow();
      leader(run).rank = 1;
      expect(canRise(run, leader(run))).toBe(false);
      leader(run).rank = 2;
      rise(run, leader(run));
      expect(canRise(run, leader(run))).toBe(false);
      expect(() => rise(run, leader(run))).toThrow();
    }
  });

  it('새 이름과 새 옷을 얻고, 새 기술이 다섯째 자리에 들어간다', () => {
    for (const cls of CLASS_IDS) {
      const run = after(cls);
      const h = leader(run);
      const [slots, title] = [[...h.slots], titleOf(h, run.flags)];
      expect([slotsOf(h), dressOf(h)]).toEqual([SLOTS, 2]);
      rise(run, h);
      expect([h.slots, slotsOf(h), dressOf(h)]).toEqual([[...slots, skillOf(cls)], SLOTS + RISE.slots, 3]);
      expect(titleOf(h, run.flags)).toBe(CLASSES[cls].rise.name);
      expect(titleOf(h, run.flags)).not.toBe(title);
      expect(skillsOf(h)).toContain(skillOf(cls));
      const u = heroUnit(h, run.flags);
      expect([dressIn(u), titleIn({ ...u, cls })]).toEqual([3, CLASSES[cls].rise.name]);
    }
  });

  it('체력과 마력과 공격이 늘고, 늘어난 만큼 지금 체력도 찬다. 싸우다 레벨이 올라도 그대로다', () => {
    for (const cls of CLASS_IDS) {
      const run = after(cls);
      const h = leader(run);
      const was = statsOf(h);
      h.hp = was.maxHp - 50;
      rise(run, h);
      const now = statsOf(h);
      for (const key of ['maxHp', 'maxMp', 'atk'] as const) expect(near(now[key], was[key] * (1 + RISE.by), 0.02), `${cls} ${key}`).toBe(true);
      expect([now.def, now.spd, now.crit]).toEqual([was.def, was.spd, was.crit]);
      expect(h.hp).toBe(now.maxHp - 50);
      expect(derive(h, h.level + 1).maxHp).toBeGreaterThan(now.maxHp);
    }
    const b = stage({ heroes: ['mage'], mobs: ['bat'], ready: (h) => Object.assign(h, { exp: 99.9, mastery: { dragoneye: { lv: 1, tries: 0 } } }) });
    calm(b, 1);
    const u = hero(b, 'mage');
    const { level } = u;
    while (living(b, 'enemy').length > 0 && b.round < 5) still(b, { mage: does({ kind: 'attack', target: foe(b).uid }) });
    expect(u.level).toBeGreaterThan(level);
    const g = b.growth[u.uid]!;
    expect(u.maxHp).toBe(derive(g, u.level).maxHp);
    expect(u.maxHp).toBeGreaterThan(derive({ ...g, mastery: {} }, u.level).maxHp);
  });

  it('도사는 고치는 힘도 는다', () => {
    const h = makeHero('taoist', 'me', 30);
    const u = heroUnit(h);
    const before = healPower(u, 'heal');
    u.mastery.favor = { lv: 1, tries: 0 };
    expect(healPower(u, 'heal')).toBeCloseTo(before * (1 + RISE.by));
  });

  it('승급하기 전에는 배우지도 끼우지도 못하고, 레벨이 올라도 저절로 배우지 않는다', () => {
    for (const cls of CLASS_IDS) {
      const h = makeHero(cls, 'me', 60);
      expect([risen(h), skillsOf(h).includes(skillOf(cls))]).toEqual([false, false]);
      expect(() => slotSkill(h, 0, skillOf(cls))).toThrow();
      expect(() => slotSkill(h, SLOTS, h.slots[0]!)).toThrow();
      const b = stage({ heroes: [cls], mobs: ['bat'] });
      const u = hero(b, cls);
      u.slots.push(skillOf(cls));
      expect(blockedBy(b, u, skillOf(cls))).toBe('아직 배우지 않았다');
    }
  });

  it('새 기술을 배우는 레벨보다 낮아도, 승급하며 배운 것은 쓸 수 있다', () => {
    const run = after('warrior', 21);
    rise(run, leader(run));
    const b = stage({ heroes: ['warrior'], mobs: ['lostwarrior'], level: 21, ready: (h) => Object.assign(h, { mastery: { rout: { lv: 1, tries: 0 } }, slots: ['rout'] }) });
    expect(skillsOf(leader(run))).toContain('rout');
    expect(blockedBy(b, hero(b, 'warrior'), 'rout')).toBeNull();
  });

  it('권하는 짜임으로 바꿔도 다섯째 자리에는 새 기술이 남고, 다른 기술과 바꿔 끼울 수 있다', () => {
    for (const cls of CLASS_IDS) {
      const run = after(cls);
      const h = leader(run);
      rise(run, h);
      BUILDS[cls].forEach((_, i) => {
        takeBuild(run, h, i);
        expect(h.slots).toEqual(outfit(h, i));
        expect([h.slots.length, h.slots.at(-1), new Set(h.slots).size]).toEqual([SLOTS + 1, skillOf(cls), SLOTS + 1]);
      });
      const other = CLASSES[cls].skills.find((id) => !h.slots.includes(id))!;
      expect(wornBuild(h)).toBe(BUILDS[cls].length - 1);
      slotSkill(h, SLOTS, other);
      expect([h.slots.at(-1), wornBuild(h)]).toEqual([other, -1]);
      slotSkill(h, 0, skillOf(cls));
      expect(h.slots[0]).toBe(skillOf(cls));
    }
  });

  it('승급할 수 있으면 할 일로 짚고, 하고 나면 짚지 않는다', () => {
    const run = after('rogue');
    /** 마을에서 차례로 듣는 소식 가운데 승급의 소식이 있는지 */
    const news = (): boolean => {
      const later = copy(run);
      for (let scene = sceneFor(later, { at: 'town' }); scene; scene = sceneFor(later, { at: 'town' })) {
        if (scene.id === 'rise') return true;
        markSeen(later, scene);
      }
      return false;
    };
    expect([choresOf(run).includes('rank'), errandOf(run)?.at, news()]).toEqual([true, 'school', true]);
    rise(run, leader(run));
    expect([choresOf(run).includes('rank'), errandOf(run)?.at === 'school', news()]).toEqual([false, false, false]);
  });

  it('저장본에 그대로 남고, 승급하지 않은 사람의 다섯째 기술은 받지 않는다', () => {
    const run = after('taoist');
    const odd = copy(run);
    odd.party[0]!.slots.push(CLASSES.taoist.skills.find((id) => !odd.party[0]!.slots.includes(id))!);
    expect(isRun(odd)).toBe(false);
    const fake = copy(run);
    fake.party[0]!.slots[0] = 'favor';
    expect(isRun(fake)).toBe(false);
    expect(isRun(copy(run))).toBe(true);
    rise(run, leader(run));
    const saved = copy(run);
    expect(isRun(saved)).toBe(true);
    expect([risen(saved.party[0]!), saved.party[0]!.slots]).toEqual([true, leader(run).slots]);
    expect(leader(newRun('taoist', 3)).rank).toBe(0);
  });
});

/** 가만히 서 있는 적 앞의 한 사람 */
const alone = (cls: ClassId, mobs: MobId[], hp?: number): ReturnType<typeof stage> => {
  const b = stage({ heroes: [cls], mobs });
  calm(b, hp);
  return b;
};
/** 이 성질을 타고난 몹 가운데 하나 */
const mobWith = (id: Trait['id']): MobId => (Object.keys(MOBS) as MobId[]).find((k) => MOBS[k].trait?.id === id)!;
const hitsOn = (ev: ReturnType<typeof still>, u: Unit): number => damage(ev, u, 'skill').length;

describe('파죽지세', () => {
  it('쓰러뜨리는 동안 약한 적부터 이어 베고, 쓰러지지 않는 적에서 멈춘다. 값은 한 번만 치른다', () => {
    const b = alone('warrior', ['lostwarrior', 'lostwarrior', 'lostwarrior', 'lostwarrior']);
    const [a, c, d, e] = foes(b) as [Unit, Unit, Unit, Unit];
    for (const x of foes(b)) x.row = 0;
    Object.assign(a, { hp: 1 });
    Object.assign(d, { hp: 1 });
    c.hp = c.maxHp * 0.5;
    const u = hero(b, 'warrior');
    const { hp } = u;
    const o = cast(u, 'rout', a);
    expect(routeOf(b, u, 'rout', a.uid, 'normal').map((x) => x.to.uid)).toEqual([a.uid, d.uid, c.uid]);
    const ev = still(b, { warrior: o });
    expect(all(ev, 'skill').map((x) => [x.targets, x.echo === true])).toEqual([[[a.uid], false], [[d.uid], true], [[c.uid], true]]);
    expect([a.hp, d.hp, hitsOn(ev, c), hitsOn(ev, e)]).toEqual([0, 0, 1, 0]);
    expect(damage(ev, u, 'cost')).toHaveLength(1);
    expect(near(damage(ev, u, 'cost')[0]!, hp * SKILLS.rout.hpCost!, 0.02)).toBe(true);
    expect(all(ev, 'mp').filter((x) => x.uid === u.uid && x.gain === 0)).toHaveLength(1);
  });

  it('첫 적이 버티면 그만두고, 뒷줄은 앞줄이 비어야 이어 벤다', () => {
    const b = alone('warrior', ['lostwarrior', 'lostwarrior']);
    const [a, back] = foes(b) as [Unit, Unit];
    Object.assign(a, { row: 0 });
    Object.assign(back, { row: 1, hp: 1 });
    expect(hitsOn(still(b, { warrior: cast(hero(b, 'warrior'), 'rout', a) }), back)).toBe(0);
    frail(a);
    hero(b, 'warrior').cooldown = {};
    still(b, { warrior: cast(hero(b, 'warrior'), 'rout', a) });
    expect([a.hp, back.hp]).toEqual([0, 0]);
  });

  it('켜진 등을 베고 저리면 이어 베기도 분신도 그친다', () => {
    for (const [echo, hp] of [[0, 1], [3, 1], [3, 100_000]] as const) {
      const b = alone('warrior', [mobWith('battery'), 'lostwarrior', 'lostwarrior'], hp);
      const [lamp, ...rest] = foes(b) as [Unit, ...Unit[]];
      for (const f of foes(b)) f.row = 0;
      lamp.form = 1;
      const u = hero(b, 'warrior');
      if (echo) Object.assign(u.status, { echo });
      const o = cast(u, 'rout', lamp);
      const guess = routeOf(b, u, 'rout', lamp.uid, 'normal').map((x) => x.to.uid);
      const ev = still(b, { warrior: o });
      expect([all(ev, 'skill').map((x) => x.targets[0]), guess]).toEqual([[lamp.uid], [lamp.uid]]);
      expect(rest.every((f) => f.hp > 0)).toBe(true);
    }
  });

  it('강신을 받으면 거는 체력이 줄어든다', () => {
    const b = alone('warrior', ['lostwarrior']);
    const u = hero(b, 'warrior');
    const { hp } = u;
    u.status.might = 3;
    const ev = still(b, { warrior: cast(u, 'rout', foe(b)) });
    expect(near(damage(ev, u, 'cost')[0]!, hp * SKILLS.rout.hpCost! * LINKS.spirited.thrift!, 0.02)).toBe(true);
  });

  it('느긋하게 쉬는 적은 고르지 않았으면 깨우지 않는다', () => {
    const b = alone('warrior', ['lostwarrior', 'panda']);
    for (const f of foes(b)) f.row = 0;
    frail(foe(b));
    const ev = still(b, { warrior: cast(hero(b, 'warrior'), 'rout', foe(b)) });
    expect(all(ev, 'skill')).toHaveLength(1);
    expect(damage(ev, foe(b, 1))).toEqual([]);
  });
});

describe('신출귀몰', () => {
  const order = (n: number, from: number): string[] => {
    const b = alone('rogue', Array.from({ length: n }, () => 'lostwarrior' as MobId));
    const ev = still(b, { rogue: cast(hero(b, 'rogue'), 'phantom', foe(b, from)) });
    return all(ev, 'skill').map((x) => x.targets[0]!);
  };
  it('고른 적부터 차례로 옮겨 다니며 네 번 벤다', () => {
    expect(order(1, 0)).toEqual(['e1', 'e1', 'e1', 'e1']);
    expect(order(2, 1)).toEqual(['e2', 'e1', 'e2', 'e1']);
    expect(order(3, 1)).toEqual(['e2', 'e3', 'e1', 'e2']);
    expect(order(5, 0)).toEqual(['e1', 'e2', 'e3', 'e4']);
  });

  it('먼저 쓰러진 적의 몫은 남은 적에게 간다', () => {
    const b = alone('rogue', ['lostwarrior', 'lostwarrior']);
    frail(foe(b, 0));
    const ev = still(b, { rogue: cast(hero(b, 'rogue'), 'phantom', foe(b, 0)) });
    expect([foe(b, 0).hp, hitsOn(ev, foe(b, 1))]).toEqual([0, 3]);
    // 가운데 적이 쓰러져도 처음으로 돌아가지 않고, 아직 맞지 않은 적을 먼저 벤다
    const c = alone('rogue', ['lostwarrior', 'lostwarrior', 'lostwarrior']);
    const list = foes(c).map((f) => f.uid);
    frail(foe(c, 1));
    expect(all(still(c, { rogue: cast(hero(c, 'rogue'), 'phantom', foe(c)) }), 'skill').map((x) => x.targets[0])).toEqual([...list, list[0]]);
  });

  it('첫 대를 피하거나 한 번 버티는 적이 섞여도 실제와 같게 내다본다', () => {
    const met = (mobs: MobId[], ready: (b: ReturnType<typeof stage>) => void): void => {
      const b = alone('rogue', mobs, 100_000);
      ready(b);
      const u = hero(b, 'rogue');
      const o = cast(u, 'phantom', foe(b));
      const guess = routeOf(b, u, 'phantom', foe(b).uid, 'normal');
      const ev = still(b, { rogue: o });
      expect(all(ev, 'skill').map((x) => x.targets[0]), mobs.join()).toEqual(guess.map((x) => x.to.uid));
      for (const f of foes(b)) {
        const [want, got] = [sum(guess.filter((x) => x.to.uid === f.uid).map((x) => x.n)), sum(damage(ev, f, 'skill'))];
        if (f.maxHp > 10) expect(Math.abs(got - want), `${mobs.join()} ${f.uid} ${want} ${got}`).toBeLessThanOrEqual(want * LUCK + 2);
      }
    };
    met([mobWith('shell'), mobWith('lookout')], (b) => { foe(b).mem.shell = 1; });
    met([mobWith('nimble'), 'lostwarrior'], () => {});
    met([mobWith('sturdy'), 'lostwarrior'], (b) => { for (const f of foes(b)) Object.assign(f, { hp: 10, maxHp: 10 }); });
  });

  it('넘쳐서 도로 차거나, 뻗거나, 줄지어 넘어지는 적이 섞여도 실제와 같은 길을 내다본다', () => {
    /** 한 대를 1로 친 체력으로 세우고, 내다본 차례와 실제로 친 차례를 견준다 */
    const path = (cls: ClassId, mobs: MobId[], hp: number[], full = hp): { seen: string[]; real: string[]; left: boolean[]; guess: boolean[] } => {
      const b = alone(cls, mobs, 100_000);
      for (const f of foes(b)) f.row = 0;
      const [u, id] = [hero(b, cls), skillOf(cls)];
      const o = cast(u, id, foe(b));
      const one = blowsOf(b, u, { kind: 'skill', skill: id, target: foe(b).uid }, 'normal')[0]!;
      foes(b).forEach((f, i) => Object.assign(f, { hp: Math.round(one * hp[i]!), maxHp: Math.round(one * full[i]!) }));
      const route = routeOf(b, u, id, foe(b).uid, 'normal');
      const list = foes(b);
      const ev = still(b, { [cls]: o });
      return { seen: route.map((x) => x.to.uid), real: all(ev, 'skill').map((x) => x.targets[0]!), guess: route.map((x) => x.n > 0), left: list.map((f) => f.hp > 0) };
    };
    // 두 번째 한 대에 넘쳐서 가득 차고, 남은 두 대로는 쓰러지지 않는다
    const swollen = path('rogue', [mobWith('overflow')], [1.2], [3]);
    expect([swollen.guess, swollen.left]).toEqual([[true, false, true, true], [true]]);
    // 매달린 것은 첫 대에 떨어져 뒤의 세 대를 더 아프게 맞는다
    const b = alone('rogue', [mobWith('cling')], 100_000);
    const o = cast(hero(b, 'rogue'), 'phantom', foe(b));
    const guess = routeOf(b, hero(b, 'rogue'), 'phantom', foe(b).uid, 'normal').map((x) => x.n);
    const real = damage(still(b, { rogue: o }), foe(b), 'skill');
    expect([real.length, guess[1]! > guess[0]!]).toEqual([4, true]);
    expect(real.every((n, i) => near(n, guess[i]!, LUCK))).toBe(true);
    // 뻗은 형제는 다시 치지 않는다
    const kin = path('rogue', [mobWith('kin'), mobWith('kin')], [0.6, 6]);
    expect(kin.seen).toEqual(['e1', 'e2', 'e2', 'e2']);
    expect(kin.real).toEqual(kin.seen);
    // 첫째에게서 넘어간 힘에 둘째까지 쓰러진다
    const line = path('warrior', Array.from({ length: 3 }, () => mobWith('domino')), [0.4, 1.4, 1.4]);
    expect([line.seen, line.left]).toEqual([['e1', 'e2', 'e3'], [false, false, true]]);
    expect(line.real).toEqual(line.seen);
    // 한 번에 둘이 넘어지고 셋째까지 다쳐, 다음 한 대에 셋째가 쓰러지고 넷째를 벤다
    const long = path('warrior', Array.from({ length: 4 }, () => mobWith('domino')), [0.2, 0.3, 1.2, 9]);
    expect([long.seen, long.left]).toEqual([['e1', 'e3', 'e4'], [false, false, false, true]]);
    expect(long.real).toEqual(long.seen);
  });

  it('옮겨 가며 맞는 적도 이 사람이 때리는 것으로 본다', () => {
    const b = alone('rogue', ['lostwarrior', 'lostwarrior']);
    const u = hero(b, 'rogue');
    const o = cast(u, 'phantom', foe(b));
    expect(foes(b).map((f) => strikers(b, f, { [u.uid]: o }).length)).toEqual([1, 1]);
    // 쓰러뜨려야 옮겨 가는 기술은 쓰러뜨리지 못하면 하나만 때린다
    const c = alone('warrior', ['lostwarrior', 'lostwarrior'], 100_000);
    const w = hero(c, 'warrior');
    const cut = cast(w, 'rout', foe(c));
    expect(foes(c).map((f) => strikers(c, f, { [w.uid]: cut }).length)).toEqual([1, 0]);
    // 둘이 맹공으로 쳐야 엎어지는 적이면, 옮겨 와서 치는 사람까지 센다
    const shove = (o: (d: Battle) => Order): number => {
      const d = stage({ heroes: ['warrior', 'rogue'], mobs: ['lostwarrior', mobWith('tipover')] });
      for (const f of foes(d)) Object.assign(f, { row: 0, hp: 100_000, maxHp: 100_000 });
      quick(hero(d, 'warrior'));
      const v = look(d, hero(d, 'warrior'), { rogue: o(d) });
      return shoveWorth(v, ideasOf(v, false).find(({ cmd }) => cmd.kind === 'attack' && cmd.target === foe(d, 1).uid)!, 'assault');
    };
    expect(shove((d) => cast(hero(d, 'rogue'), 'phantom', foe(d), 1, 'assault'))).toBeGreaterThan(0);
    expect(shove((d) => does({ kind: 'attack', target: foe(d).uid }, 'assault'))).toBe(0);
  });

  it('여럿에게 나눠 쳐도 한 턴에 주는 피해를 적게 보지 않는다', () => {
    const rate = (n: number, last?: Trait['id']): number => {
      const b = alone('rogue', Array.from({ length: n }, (_, i) => (last && i === n - 1 ? mobWith(last) : 'lostwarrior')), 100_000);
      cast(hero(b, 'rogue'), 'phantom', foe(b));
      hero(b, 'rogue').slots = ['phantom'];
      return output(b, hero(b, 'rogue'));
    };
    expect(near(rate(4), rate(1), 0.05)).toBe(true);
    // 곁의 적이 첫 대를 피하는 것은 그 턴의 일일 뿐이다
    expect(near(rate(2, 'nimble'), rate(2), 0.05)).toBe(true);
  });

  it('날쌘 적이 첫 대를 피해도 남은 세 번을 보고 고른다', () => {
    const b = alone('rogue', [mobWith('nimble')], 5000);
    const u = hero(b, 'rogue');
    cast(u, 'phantom', foe(b));
    u.slots = ['phantom'];
    expect(chooseOrders(b, [u])[u.uid]!.cmd).toMatchObject({ kind: 'skill', skill: 'phantom' });
  });

  it('숨은 채로 치고 나서도 숨어 있다. 분신은 네 번을 한 번 더 따라 한다', () => {
    const b = alone('rogue', ['lostwarrior']);
    const u = hero(b, 'rogue');
    Object.assign(u.status, { hide: 3, echo: 3 });
    const o = cast(u, 'phantom', foe(b));
    const guess = forecast(b, u, o)!;
    const ev = still(b, { rogue: o });
    expect(u.status.hide).toBeGreaterThan(0);
    const got = damage(ev, foe(b), 'skill');
    expect(got).toHaveLength(8);
    expect(near(sum(got), guess, LUCK), `예상 ${guess}, 실제 ${sum(got)}`).toBe(true);
    expect(near(sum(got.slice(4)), sum(got.slice(0, 4)) * STATUSES.echo.by, 0.16)).toBe(true);
  });

  it('여럿을 칠 때의 길을 실제와 같게 내다본다', () => {
    for (const n of [2, 3, 4]) {
      for (const weak of [0, 1]) {
        const b = alone('rogue', Array.from({ length: n }, () => 'lostwarrior' as MobId));
        frail(foe(b, weak));
        const u = hero(b, 'rogue');
        const route = routeOf(b, u, 'phantom', foe(b).uid, 'normal').map((x) => x.to.uid);
        const ev = still(b, { rogue: cast(u, 'phantom', foe(b)) });
        expect(all(ev, 'skill').map((x) => x.targets[0])).toEqual(route);
      }
    }
  });
});

describe('화룡점정', () => {
  it('걸린 것마다 더 아프고, 맞은 적에게서 그것들이 사라진다', () => {
    const { of, by } = SKILLS.dragoneye.bursts!;
    const once = (marks: StatusId[]): { n: number; guess: number; left: StatusId[] } => {
      const b = alone('mage', ['lostwarrior']);
      const f = foe(b);
      for (const s of marks) f.status[s] = 4;
      const o = { ...cast(hero(b, 'mage'), 'dragoneye'), stance: 'normal' as const };
      const guess = forecast(b, hero(b, 'mage'), { ...o, cmd: { kind: 'skill', skill: 'dragoneye', target: f.uid } })!;
      const ev = still(b, { mage: o });
      return { n: sum(damage(ev, f, 'skill')), guess, left: of.filter((s) => f.status[s] !== undefined) };
    };
    const bare = once([]).n;
    for (const marks of [['burn'], ['frost', 'poison'], ['burn', 'frost', 'poison']] as StatusId[][]) {
      const { n, guess, left } = once(marks);
      expect(near(n, bare * (1 + by * marks.length)), marks.join()).toBe(true);
      expect(near(n, guess, LUCK)).toBe(true);
      expect(left).toEqual([]);
    }
    // 쇠약은 맞을 때까지 걸려 있어 그 몫까지 더해진다
    expect(near(once(['curse']).n, bare * (1 + by) * STATUSES.curse.takes)).toBe(true);
  });

  it('분신은 걸린 것이 사라진 뒤의 적을 친다', () => {
    const b = alone('mage', ['lostwarrior'], 100_000);
    const [u, f] = [hero(b, 'mage'), foe(b)];
    u.status.echo = 3;
    f.status.curse = 4;
    const o = cast(u, 'dragoneye');
    const guess = blowsOf(b, u, { kind: 'skill', skill: 'dragoneye', target: f.uid }, 'normal');
    const got = damage(still(b, { mage: o }), f, 'skill');
    expect(got).toHaveLength(2);
    got.forEach((n, i) => expect(near(n, guess[i]!, LUCK), `${i} ${n} ${guess[i]}`).toBe(true));
  });

  it('중독된 적이 쓰러지며 옮긴 독은 터뜨리지 않아, 적이 선 차례와 상관없이 같다', () => {
    const rest = (at: number): number => {
      const b = stage({ heroes: ['mage', 'rogue'], mobs: ['lostwarrior', 'lostwarrior', 'lostwarrior'] });
      calm(b, 100_000);
      hero(b, 'rogue').arts = ['contagion'];
      const sick = foe(b, at);
      Object.assign(sick, { hp: 1, status: { poison: 3 }, sting: { poison: 10 } });
      const others = foes(b).filter((f) => f !== sick);
      const ev = still(b, { mage: cast(hero(b, 'mage'), 'dragoneye') });
      expect([sick.hp, others.map((f) => f.status.poison !== undefined)]).toEqual([0, [true, true]]);
      return sum(others.flatMap((f) => damage(ev, f, 'skill')));
    };
    expect(near(rest(0), rest(2), LUCK)).toBe(true);
  });

  it('적마다 저에게 걸린 것만 센다', () => {
    const b = alone('mage', ['lostwarrior', 'lostwarrior']);
    foe(b, 1).status.frost = 4;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'dragoneye') });
    expect(sum(damage(ev, foe(b, 1), 'skill'))).toBeGreaterThan(sum(damage(ev, foe(b, 0), 'skill')) * 1.3);
  });
});

describe('천우신조', () => {
  /** 적이 전사를 때리는 싸움. 부적은 도사가 붙인다 */
  function blessed(mobs: MobId[] = ['lostwarrior'], stance: 'normal' | 'guard' = 'normal', lv = 1) {
    const b = stage({ heroes: ['warrior', 'taoist'], mobs });
    tough(b);
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 90_000, maxHp: 90_000 });
    const attack = (): void => {
      for (const f of living(b, 'enemy')) Object.assign(f, { atk: 60, stance: 'normal', plan: { kind: 'attack', target: 'warrior' }, tell: null });
    };
    attack();
    return { b, attack, open: turn(b, { taoist: cast(hero(b, 'taoist'), 'favor', undefined, lv, stance) }) };
  }

  it('세 턴 동안, 맞을 때마다 때린 적에게 벼락이 한 번씩 떨어진다', () => {
    const { b, attack, open } = blessed();
    const count = [all(open, 'smite').length];
    for (let i = 0; i < 3; i++) {
      attack();
      count.push(all(turn(b), 'smite').length);
    }
    expect(count).toEqual([1, 1, 1, 0]);
    expect(damage(open, foe(b))).toHaveLength(1);
    expect(all(open, 'smite')[0]).toEqual({ t: 'smite', uid: foe(b).uid, by: 'taoist' });
  });

  it('도사가 어떤 자세를 잡고 있든 벼락의 힘은 같고, 때린 적마다 저마다 맞는다', () => {
    const [plain, guard] = [blessed(), blessed(['lostwarrior'], 'guard')].map(({ b, open }) => sum(damage(open, foe(b))));
    expect(near(plain!, guard!)).toBe(true);
    const { b, open } = blessed(['lostwarrior', 'lostwarrior']);
    expect(foes(b).map((f) => damage(open, f).length)).toEqual([1, 1]);
    // 손에 익을수록 세다
    const deft = blessed(['lostwarrior'], 'normal', 5);
    expect(near(sum(damage(deft.open, foe(deft.b))), plain! * masteryBoost(5) / masteryBoost(1))).toBe(true);
  });

  it('번개를 삼키는 적에게는 떨어지지 않는다', () => {
    const { b, open } = blessed([mobWith('battery')]);
    expect([damage(open, hero(b, 'warrior')).length, all(open, 'smite').length]).toEqual([1, 0]);
  });

  it('독과 불에 다칠 때나, 막아서 다치지 않으면 떨어지지 않는다', () => {
    const { b } = blessed();
    freeze(b);
    hero(b, 'warrior').status.poison = 3;
    hero(b, 'warrior').sting.poison = 20;
    expect(all(turn(b), 'smite')).toHaveLength(0);
    const c = blessed();
    c.attack();
    hero(c.b, 'warrior').status.vajra = 3;
    expect(all(turn(c.b), 'smite')).toHaveLength(0);
    // 체력 1로 버텨 더 깎일 것이 없을 때도 그렇다
    const d = blessed();
    d.attack();
    Object.assign(hero(d.b, 'warrior'), { arts: ['unyield'], hp: 1 });
    const ev = turn(d.b);
    expect([all(ev, 'block').length, all(ev, 'smite').length, hero(d.b, 'warrior').hp]).toEqual([1, 0, 1]);
  });

  /** 한 명은 끄떡없고 나머지는 한 대에 쓰러질 일행을, 한꺼번에 덮치는 적 앞에 세운다 */
  const swept = (mob: MobId, hp: number): ReturnType<typeof stage> => {
    const b = stage({ heroes: [...CLASS_IDS], mobs: [mob] });
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 10, maxHp: 10, evade: 0 });
    Object.assign(hero(b, 'warrior'), { hp: 50_000, maxHp: 50_000 });
    Object.assign(foe(b), { hp, maxHp: hp, atk: 500, def: 0, evade: 0, stance: 'normal', plan: { kind: 'skill', skill: 'foxstorm' }, tell: null });
    return b;
  };

  it('덮치던 적이 벼락에 쓰러지면 남은 사람은 맞지 않는다', () => {
    const b = swept('gumiho', 10);
    turn(b, { taoist: cast(hero(b, 'taoist'), 'favor') });
    expect([foe(b).hp, b.over]).toEqual([0, 'win']);
    expect(living(b, 'ally')).toHaveLength(4);
  });

  it('왕이 턴 끝에 때리다가 쓰러져도 거기서 그친다', () => {
    const b = court('moonhare', [...CLASS_IDS], { alone: true, hp: 5 });
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 50_000, maxHp: 50_000 });
    // 모두 쿵이어야 하는데 모두 쉬어서 네 사람이 함께 박자를 놓친다
    Object.assign(foe(b), { atk: 50, plan: { kind: 'idle' } });
    Object.assign(foe(b).mem, { score: 0b1111, beats: 4, beatAt: b.round });
    const ev = turn(b, { taoist: cast(hero(b, 'taoist'), 'favor') });
    expect([foe(b).hp, b.over, all(ev, 'smite').length]).toEqual([0, 'win', 1]);
    expect(CLASS_IDS.filter((c) => damage(ev, hero(b, c)).length > 0)).toHaveLength(1);
  });

  it('왕이 턴 끝에 벼락에 쓰러지면, 남은 적이 있어도 턴 끝의 나머지 일은 벌어지지 않는다', () => {
    const b = stage({ heroes: [...CLASS_IDS], mobs: ['moonhare', 'lostwarrior'], boss: 'moonhare' });
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 50_000, maxHp: 50_000, crit: 0, evade: 0 });
    for (const f of foes(b)) Object.assign(f, { atk: 50, evade: 0, plan: { kind: 'idle' } });
    foe(b).hp = 5;
    Object.assign(foe(b).mem, { score: 0b1111, beats: 4, beatAt: b.round });
    const t = hero(b, 'taoist');
    const o = cast(t, 'favor');
    t.mp = SKILLS.favor.mp;
    turn(b, { taoist: o });
    expect([foe(b).hp, b.over, foes(b).some((f) => f.hp > 0)]).toEqual([0, 'win', true]);
    expect(hero(b, 'warrior').status.favor).toBe(SKILLS.favor.gives!.turns + 1);
  });

  it('벼락으로 쓰러뜨려도 도사의 노리개가 남은 적에게 듣는다', () => {
    const { b, attack } = blessed(['lostwarrior', 'lostwarrior', 'lostwarrior']);
    hero(b, 'taoist').charm = (Object.values(CHARMS) as CharmDef[]).find((c) => c.scares)!.id;
    attack();
    const [first, ...rest] = foes(b);
    first!.hp = 1;
    for (const f of rest) f.plan = { kind: 'idle' };
    const ev = turn(b);
    expect([first!.hp, marks(ev, 'fear')]).toEqual([0, rest.map((f) => f.uid)]);
    // 한 번 듣고 나면 다음 턴에 또 듣지 않는다
    expect(marks(turn(b), 'fear')).toEqual([]);
  });

  it('벼락 없이 쓰러졌다가 그 턴에 일어난 사람의 노리개는 듣지 않는다', () => {
    const { b, attack } = blessed(['lostwarrior', 'lostwarrior', 'lostwarrior']);
    const t = hero(b, 'taoist');
    t.charm = (Object.values(CHARMS) as CharmDef[]).find((c) => c.scares)!.id;
    attack();
    t.mem.felled = b.round + 1;
    expect(marks(turn(b), 'fear')).toEqual([]);
  });

  it('맞고 쓰러진 사람의 부적에서도 벼락이 떨어진다', () => {
    const { b, attack } = blessed();
    attack();
    hero(b, 'warrior').hp = 1;
    foe(b).atk = 5000;
    const ev = turn(b);
    expect([hero(b, 'warrior').hp, all(ev, 'smite').length]).toEqual([0, 1]);
  });

  it('부적을 붙이고 쓰러진 도사의 노리개는 듣지 않는다', () => {
    const { b, attack } = blessed();
    const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
    Object.assign(t, { charm: 'bowbell', hp: 0, status: {} });
    w.hp = w.maxHp * 0.5;
    attack();
    const ev = turn(b);
    expect(all(ev, 'smite')).toHaveLength(1);
    expect(all(ev, 'heal').filter((e) => e.by === t.uid)).toEqual([]);
  });

  it('끈이 풀린 동안에는 쓰러진 도사의 노리개가 벼락을 키우지 않는다', () => {
    const bolt = (loose: boolean): number => {
      const { b, attack } = blessed(['lostwarrior', loose ? mobWith('unstring') : 'lostwarrior']);
      Object.assign(hero(b, 'taoist'), { charm: 'foxbead', power: CHARMS.foxbead.drives * 100, hp: 0, status: {} });
      attack();
      foe(b, 1).plan = { kind: 'idle' };
      return sum(damage(turn(b), foe(b)));
    };
    expect(near(bolt(false), bolt(true) * (1 + CHARMS.foxbead.drives))).toBe(true);
  });

  it('끈이 풀린 동안에도 살아 있는 도사는 벼락으로 준 피해에서 체력을 되찾는다', () => {
    const { b, attack } = blessed(['lostwarrior', mobWith('unstring')]);
    const t = hero(b, 'taoist');
    expect([t.status.unstrung, hero(b, 'warrior').status.unstrung]).toEqual([Infinity, Infinity]);
    t.status.vamp = 5;
    t.hp = 10;
    attack();
    foe(b, 1).plan = { kind: 'idle' };
    const back = all(turn(b), 'heal').filter((e) => e.uid === t.uid);
    expect(back).toHaveLength(1);
    expect(t.hp).toBe(10 + back[0]!.amount);
  });

  it('한꺼번에 덮친 적의 벼락은 모두 맞은 뒤에 보여 준다', () => {
    const b = swept('gumiho', 100_000);
    for (const u of living(b, 'ally')) Object.assign(u, { hp: 50_000, maxHp: 50_000 });
    const list = arrange(turn(b, { taoist: cast(hero(b, 'taoist'), 'favor') }));
    const seen = list.slice(list.findIndex((e) => e.t === 'mobskill')).flatMap((e) => (e.t === 'smite' ? ['벼락'] : e.t === 'damage' ? [e.uid === foe(b).uid ? '적' : '우리'] : []));
    expect(seen.slice(0, 12)).toEqual(['우리', '우리', '우리', '우리', ...Array.from({ length: 4 }, () => ['벼락', '적']).flat()]);
  });

  it('부적이 넉넉히 남았으면 또 붙이지 않는다', () => {
    const b = stage({ heroes: [...CLASS_IDS], mobs: ['lostwarrior', 'lostwarrior', 'lostwarrior'] });
    const t = hero(b, 'taoist');
    cast(t, 'favor');
    t.slots = ['favor'];
    const picks = (): boolean => { const { cmd } = chooseOrders(b, [t])[t.uid]!; return cmd.kind === 'skill' && cmd.skill === 'favor'; };
    expect(picks()).toBe(true);
    for (const u of living(b, 'ally')) u.status.favor = 3;
    expect(picks()).toBe(false);
  });

  it('연습장에서 벼락의 피해는 도사의 몫이다', () => {
    const { b, attack } = blessed();
    attack();
    const book = new Ledger(b);
    const ev = turn(b);
    book.read(ev);
    const { people } = book.drill;
    expect(people.taoist!.dealt).toBe(sum(damage(ev, foe(b))));
    expect(people.warrior!.taken).toBeGreaterThan(0);
  });

  it('벼락에 이어 노리개로 되돌려 준 피해는 맞은 사람의 몫이다', () => {
    const { b, attack } = blessed();
    hero(b, 'warrior').charm = 'tusk';
    attack();
    const book = new Ledger(b);
    const ev = turn(b, { warrior: { stance: 'guard', cmd: { kind: 'rest' } } });
    book.read(ev);
    const { people } = book.drill;
    expect([people.taoist!.dealt, people.warrior!.dealt]).toEqual([sum(damage(ev, foe(b), 'skill')), sum(damage(ev, foe(b), 'hit'))]);
    expect(people.warrior!.dealt).toBeGreaterThan(0);
  });
});

describe('동료의 판단', () => {
  it('새 기술을 끼우고도 끝까지 싸우고, 쓸 만한 때에 새 기술을 쓴다', () => {
    const used = new Set<SkillId>();
    for (const cls of CLASS_IDS) {
      for (let seed = 1; seed <= 6; seed++) {
        const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: ['lostwarrior', 'lostwarrior', 'lostwarrior'], seed, level: 30, ready: (h) => {
          if (h.cls !== cls) return;
          h.mastery[skillOf(cls)] = { lv: 1, tries: 0 };
          h.slots.push(skillOf(cls));
        } });
        for (const f of foes(b)) Object.assign(f, { maxHp: f.maxHp * 4, hp: f.hp * 4 });
        for (let i = 0; i < 40 && !b.over; i++) {
          const orders = chooseOrders(b, living(b, 'ally'));
          for (const o of Object.values(orders)) if (o.cmd.kind === 'skill' && o.cmd.skill === skillOf(cls)) used.add(o.cmd.skill);
          for (const u of living(b, 'ally')) orders[u.uid] ??= REST;
          resolveRound(b, orders);
        }
        expect(b.over, `${cls} ${seed}`).not.toBeNull();
      }
    }
    expect([...used].sort()).toEqual(CLASS_IDS.map(skillOf).sort());
  });

  it('동료가 그려 본 앞일에도 부적이 붙고, 터뜨린 것이 사라진다', () => {
    const b = stage({ heroes: [...CLASS_IDS], mobs: ['lostwarrior', 'lostwarrior'] });
    calm(b, 100_000);
    const [t, m] = [quick(hero(b, 'taoist')), quick(hero(b, 'mage'))];
    for (const f of foes(b)) Object.assign(f, { status: { burn: 3, frost: 3 }, sting: { burn: 10 } });
    const drawn = look(b, hero(b, 'warrior'), { taoist: cast(t, 'favor'), mage: cast(m, 'dragoneye') }).b;
    for (const u of living(drawn, 'ally')) expect(u.mem).toMatchObject(talisman(b, t, 'favor'));
    for (const f of living(drawn, 'enemy')) expect([f.status.burn, f.status.frost]).toEqual([undefined, undefined]);
  });

  it('옮겨 다니다 공 무는 개에게 간 한 대는 개가 받아 무는 것까지 그려 본다', () => {
    const dog = (Object.keys(MOBS) as MobId[]).find((k) => MOBS[k].rule?.kind === 'fetch') as KingId;
    const b = stage({ heroes: ['rogue', 'warrior'], mobs: [dog, 'lostwarrior'], boss: dog });
    calm(b, 100_000);
    const u = quick(hero(b, 'rogue'));
    const o = cast(u, 'phantom', foe(b, 1));
    const drawn = foe(look(b, hero(b, 'warrior'), { rogue: o }).b);
    const { round } = b;
    still(b, { rogue: o });
    expect([drawn.mem.ball, foe(b).mem.ball]).toEqual([round, round]);
    expect(drawn.hp).toBe(foe(b).hp);
  });

  it('걸린 것이 오래 남았을수록 터뜨리기를 아까워한다', () => {
    const gain = (turns: number): number => {
      const b = alone('mage', ['lostwarrior'], 100_000);
      cast(hero(b, 'mage'), 'dragoneye');
      Object.assign(foe(b), { status: { poison: turns }, sting: { poison: 200 } });
      return ideasOf(look(b, hero(b, 'mage'), {}), false).find(({ cmd }) => cmd.kind === 'skill' && cmd.skill === 'dragoneye')!.gain;
    };
    expect(gain(4)).toBeLessThan(gain(1));
  });

  it('줄지은 적을 이어 벨 때 다음 것에게 넘어가는 힘까지 센다', () => {
    const b = alone('warrior', Array.from({ length: 3 }, () => mobWith('domino')), 100_000);
    const u = hero(b, 'warrior');
    cast(u, 'rout', foe(b));
    const one = blowsOf(b, u, { kind: 'skill', skill: 'rout', target: foe(b).uid }, 'normal')[0]!;
    foes(b).forEach((f, i) => Object.assign(f, { row: 0, hp: Math.round(one * [0.4, 1.4, 1.4][i]!) }));
    const { hits } = ideasOf(look(b, u, {}), false).find(({ cmd }) => cmd.kind === 'skill' && cmd.skill === 'rout' && cmd.target === foe(b).uid)!;
    expect(hits).toHaveLength(3);
    const sent = foes(b).map((f) => sum(hits.filter((h) => h.to.uid === f.uid).map((h) => h.n)) / one);
    // 첫째에게서 0.6이, 둘째에게서 다시 0.2가 넘어간다
    [1, 1.6, 1.2].forEach((want, i) => expect(near(sent[i]!, want, LUCK), `${i} ${sent[i]}`).toBe(true));
  });

  it('예상 피해는 고른 적에게 들어갈 몫만 센다', () => {
    const b = alone('rogue', ['lostwarrior', 'lostwarrior', 'lostwarrior']);
    const u = quick(hero(b, 'rogue'));
    cast(u, 'phantom', foe(b));
    const blows = (i: number): number => blowsOf(b, u, { kind: 'skill', skill: 'phantom', target: foe(b, i).uid }, 'normal').length;
    expect([blows(0), blows(1)]).toEqual([2, 2]);
  });
});
