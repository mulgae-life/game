import { describe, expect, it } from 'vitest';
import { COUNTERS, blockedBy, counterPower, forecast, living, plainDamage, resolveRound, startBattle, unitOf } from '../src/core/battle';
import { autoOrders, chooseOrders } from '../src/core/ai';
import { knownSkills, makeHero, suggest, wayFlag } from '../src/core/party';
import { chance, int, makeRng, pick, shuffle, type Rng } from '../src/core/rng';
import { CLASS_IDS, SLOTS } from '../src/data/classes';
import { DIFFICULTY_IDS } from '../src/data/difficulty';
import { FLOORS, REGIONS } from '../src/data/floors';
import { CHARMS, type CharmDef } from '../src/data/gear';
import { BOSS_IDS, LOOP_LEVELS, MOBS } from '../src/data/mobs';
import { comboOf, SKILLS, STANCE_IDS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { Battle, BattleEvent, BossId, CharmId, ClassId, Command, FloorId, MobId, Order, Rank, StanceId, Unit } from '../src/core/types';
import { chooseOrder, near } from './kit';

const bag = () => ({ meat: 2, wine: 2, ginseng: 1, talisman: 1, acorn: 0 });

function setup(classes: ClassId[], mobs: MobId[], level = 9, seed = 7, boss: BossId | null = null): Battle {
  return startBattle({ rng: makeRng(seed), floor: 'meadow1', heroes: classes.map((c) => makeHero(c, c, level)), mobs, bag: bag(), boss });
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
/** 막아도 뚫는 몹 */
const PIERCER = (Object.keys(MOBS) as MobId[]).find((id) => MOBS[id].trait?.id === 'pierce')!;
const dealt = (ev: BattleEvent[], uid: string): number[] => ev.flatMap((e) => (e.t === 'damage' && e.uid === uid ? [e.amount] : []));

describe('체력을 깎아 치는 기술', () => {
  it('건곤일척은 현재 체력만큼 때리고 체력을 쓴다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b);
    const u = ally(b, 'warrior');
    const hp = u.hp;
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'taegeuk', target: foe(b).uid }) });
    const [hit] = dealt(ev, foe(b).uid);
    expect(hit! / hp).toBeGreaterThan(0.92);
    expect(hit! / hp).toBeLessThan(1.08 * 1.18);
    const cost = ev.find((e) => e.t === 'damage' && e.kind === 'cost');
    expect(cost).toMatchObject({ uid: 'warrior', hp: Math.round(hp * (1 - SKILLS.taegeuk.hpCost!)) });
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

  it('사생결단은 체력 10을 남기고 두 배로 때린다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b);
    const u = ally(b, 'warrior');
    const hp = u.hp;
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'last', target: foe(b).uid }) });
    expect(ev.find((e) => e.t === 'damage' && e.kind === 'cost')).toMatchObject({ hp: 10 });
    expect(dealt(ev, foe(b).uid)[0]! / hp).toBeGreaterThan(1.85);
  });

  it('회심검무는 체력과 마력을 함께 쓰고 둘을 합친 만큼 벤다', () => {
    const b = setup(['rogue'], ['rat']);
    dummy(b);
    const u = ally(b, 'rogue');
    const { hpCost, mpShare, blow } = SKILLS.dance;
    const [hp, mp] = [u.hp, u.mp];
    const ev = resolveRound(b, { rogue: order({ kind: 'skill', skill: 'dance', target: foe(b).uid }) });
    expect(dealt(ev, foe(b).uid)[0]! / (hp * blow!.hp! + mp * blow!.mp!)).toBeGreaterThan(0.92);
    expect(ev.find((e) => e.t === 'mp')).toMatchObject({ mp: Math.round(mp * (1 - mpShare!)) });
    expect(ev.find((e) => e.t === 'damage' && e.kind === 'cost')).toMatchObject({ hp: Math.round(hp * (1 - hpCost!)) });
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

  it('일도양단은 뒷줄까지 가른다', () => {
    const b = setup(['warrior'], ['rat', 'bat']);
    dummy(b);
    const ev = resolveRound(b, { warrior: order({ kind: 'skill', skill: 'pierce', target: foe(b).uid }) });
    const [front, back] = [dealt(ev, foe(b, 0).uid)[0]!, dealt(ev, foe(b, 1).uid)[0]!];
    expect(back).toBeGreaterThan(0);
    expect(front).toBeGreaterThan(back);
  });

  it('경고를 띄운 적의 기술을 수비로 받으면 한 대가 최대 체력의 정해진 몫을 넘지 못한다. 다른 자세, 경고가 없는 적, 뚫는 적에게는 듣지 않는다', () => {
    const struck = (stance: StanceId, share: number, tone: 'warn' | 'info' = 'warn', mob: MobId = 'rat', charm: CharmId | null = null): { max: number; took: number; down: boolean } => {
      const b = setup(['mage'], [mob]);
      const u = ally(b, 'mage');
      Object.assign(u, { hp: Math.round(u.maxHp * share), evade: 0, charm });
      Object.assign(foe(b), { atk: u.maxHp * 50, stance: 'normal', plan: { kind: 'skill', skill: 'needles' }, tell: { text: '바늘', tone } });
      const ev = resolveRound(b, { mage: order({ kind: 'rest' }, stance) });
      return { max: u.maxHp, took: dealt(ev, 'mage')[0]!, down: ev.some((e) => e.t === 'down' && e.uid === 'mage') };
    };
    const held = struck('guard', 1);
    expect(held.down).toBe(false);
    expect(held.took).toBeLessThanOrEqual(held.max * STANCES.guard.holds!);
    expect(struck('normal', 1).down).toBe(true);
    expect(struck('guard', 1, 'info').down).toBe(true);
    expect(struck('guard', 1, 'warn', PIERCER).down).toBe(true);
    // 피해를 미루는 노리개를 달면 미룬 몫까지 더해서 그 한계다
    const late = (Object.keys(CHARMS) as CharmId[]).find((id) => (CHARMS[id] as CharmDef).defers)!;
    const put = struck('guard', 1, 'warn', 'rat', late);
    expect(put.took).toBeLessThanOrEqual(put.max * STANCES.guard.holds! * (1 - (CHARMS[late] as CharmDef).defers!));
    // 이미 다친 사람까지 살려 주지는 않는다
    expect(struck('guard', STANCES.guard.holds! - 0.1).down).toBe(true);
  });

  it('막아야만 사는 주황 예고 앞에서는 동료가 수비를 잡는다', () => {
    const b = setup(['mage'], ['rat']);
    const u = ally(b, 'mage');
    Object.assign(foe(b), { hp: 1_000_000, maxHp: 1_000_000, atk: u.maxHp * 50, stance: 'normal', plan: { kind: 'skill', skill: 'needles' }, tell: { text: '바늘', tone: 'warn' } });
    const o = chooseOrders(b, [u]);
    expect(o.mage!.stance).toBe('guard');
    expect(resolveRound(b, o).some((e) => e.t === 'down' && e.uid === 'mage')).toBe(false);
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

  it('반격 자세는 가까이서 때린 적을 정해진 수만큼 되받아친다', () => {
    const b = setup(['warrior'], ['rat', 'rat', 'rat', 'rat']);
    dummy(b);
    const w = ally(b, 'warrior');
    Object.assign(w, { evade: 0, hp: 1e6, maxHp: 1e6 });
    for (const f of living(b, 'enemy')) Object.assign(f, { atk: 10, row: 0 });
    const blow = plainDamage(b, { ...w, stance: 'counter' }, foe(b), counterPower(w), { kind: 'hit' });
    const ev = resolveRound(b, { warrior: order({ kind: 'attack', target: foe(b).uid }, 'counter') });
    expect(ev.filter((e) => e.t === 'melee' && e.uid !== 'warrior')).toHaveLength(4);
    expect(ev.filter((e) => e.t === 'melee' && e.uid === 'warrior').every((e) => e.t === 'melee' && e.counter)).toBe(true);
    const back = living(b, 'enemy').flatMap((f) => dealt(ev, f.uid));
    expect(back).toHaveLength(COUNTERS);
    // 되받아치는 힘은 맞은 피해가 아니라 제 공격에서 나온다
    for (const n of back) expect(near(n, blow, 0.08)).toBe(true);
    expect(counterPower(w)).toBeGreaterThan(w.atk);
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
      for (let seed = 1; seed <= 60; seed++) seen.add(foe(startBattle({ rng: makeRng(seed), floor: 'ratden1', heroes: [makeHero('warrior', 'warrior', 9)], mobs: ['snake'], bag: bag(), ambush })).stance);
      return seen;
    };
    expect(stances(false)).toContain('counter');
    expect(stances(true)).not.toContain('counter');
  });
});

describe('상태와 보조', () => {
  it('매복한 뒤의 첫 공격은 적힌 배율로 들어가고 바로 드러난다', () => {
    const b = setup(['rogue'], ['rat']);
    dummy(b);
    const plain = dealt(resolveRound(b, { rogue: order({ kind: 'attack', target: foe(b).uid }) }), foe(b).uid)[0]!;
    resolveRound(b, { rogue: order({ kind: 'skill', skill: 'hide' }) });
    // 적은 턴마다 자세를 새로 잡는다
    dummy(b);
    const ev = resolveRound(b, { rogue: order({ kind: 'attack', target: foe(b).uid }) });
    expect(near(dealt(ev, foe(b).uid)[0]! / plain, STATUSES.hide.by)).toBe(true);
    expect(ally(b, 'rogue').status.hide).toBeUndefined();
  });

  it('매복한 사람은 한 명을 노리는 공격은 피하지만 여럿을 때리는 기술에는 맞는다', () => {
    const targets = (skill: 'liver' | 'sweep'): string[] => {
      const b = setup(['rogue', 'warrior'], ['gumiho'], 12, 3, 'gumiho');
      Object.assign(foe(b), { form: 0, plan: { kind: 'skill', skill }, stance: 'normal' });
      ally(b, 'rogue').status.hide = 3;
      return resolveRound(b, { rogue: rest, warrior: rest }).flatMap((e) => (e.t === 'mobskill' ? e.targets : []));
    };
    expect(targets('liver')).toEqual(['warrior']);
    expect(targets('sweep').sort()).toEqual(['rogue', 'warrior']);
  });

  it('도적은 매복을 살리지 못하는 기술로 매복을 날리지 않는다', () => {
    for (let seed = 1; seed <= 40; seed++) {
      const b = setup(['rogue'], ['fox', 'firefox'], 12, seed);
      dummy(b);
      ally(b, 'rogue').status.hide = 3;
      const { cmd } = chooseOrder(b, ally(b, 'rogue'));
      // 곧바로 기본 공격으로 치는 기술도 숨어 있던 덕을 본다
      const uses = cmd.kind === 'attack' || (cmd.kind === 'skill' && (SKILLS[cmd.skill].blow?.hidden !== undefined || SKILLS[cmd.skill].follows === true));
      expect(uses, JSON.stringify(cmd)).toBe(true);
    }
  });

  it('동료 도적은 마력이 차 있으면 회심검무를 쏟고, 모자라면 매복부터 한다', () => {
    const b = setup(['rogue', 'taoist'], ['tusk'], 7, 3, 'tusk');
    dummy(b);
    const [u, t] = [ally(b, 'rogue'), foe(b)];
    const picked = (): string => ((o) => (o.cmd.kind === 'skill' ? o.cmd.skill : o.cmd.kind))(chooseOrder(b, u));
    expect(u.slots).toContain('dance');
    expect(picked()).toBe('dance');
    t.hp = 260;
    expect(picked()).toBe('dance');
    t.hp = t.maxHp;
    u.mp = Math.ceil(u.maxMp * SKILLS.dance.least!) - 1;
    expect(picked()).toBe('hide');
  });

  it('동료 전사는 주인을 끝낼 수 있을 때만 사생결단을 쓴다', () => {
    const picked = (mobs: MobId[], hp: number, boss: BossId | null = null): string => {
      const b = setup(['warrior', 'taoist'], mobs, 9, 7, boss);
      const u = ally(b, 'warrior');
      expect(u.slots).toContain('last');
      foe(b).hp = hp;
      return ((o) => (o.cmd.kind === 'skill' ? o.cmd.skill : o.cmd.kind))(chooseOrder(b, u));
    };
    expect(picked(['ratlord'], 500, 'ratlord')).toBe('last');
    // 주인이 쓰러지면 졸개도 흩어진다
    expect(picked(['ratlord', 'rat'], 500, 'ratlord')).toBe('last');
    // 한 방에 끝나지 않으면 그 뒤에 바로 쓰러진다
    expect(picked(['ratlord'], 5000, 'ratlord')).not.toBe('last');
    // 무리를 잡고 나면 다친 채 다음 싸움을 한다
    expect(picked(['rat'], 460)).not.toBe('last');
    expect(picked(['rat', 'bat'], 460)).not.toBe('last');
  });

  it('많이 다친 동료 전사는 덜 다치는 자세를 잡고, 체력을 거는 기술을 쓰지 않는다', () => {
    const b = setup(['warrior', 'taoist'], ['rat', 'bat'], 9);
    const u = ally(b, 'warrior');
    u.hp = Math.round(u.maxHp * 0.3);
    const { stance, cmd } = chooseOrder(b, u);
    expect(STANCES[stance].take).toBeLessThan(1);
    expect(cmd.kind === 'skill' && SKILLS[cmd.skill].hpCost).toBeFalsy();
  });

  it('새 기술은 늦어도 세 번째 쓸 때 첫 경지에 오르고, 그 뒤로는 정해진 때가 없다', () => {
    const uses = (lv: number): number[] => Array.from({ length: 60 }, (_, seed) => {
      const b = setup(['mage'], ['rat'], 9, seed + 1);
      dummy(b);
      const u = ally(b, 'mage');
      u.mastery.fire = { lv, tries: 0 };
      for (let n = 1; ; n++) {
        Object.assign(u, { mp: u.maxMp, cooldown: {} });
        resolveRound(b, { mage: order({ kind: 'skill', skill: 'fire', target: foe(b).uid }) });
        if (u.mastery.fire!.lv > lv) return n;
      }
    });
    expect(Math.max(...uses(1))).toBe(3);
    expect(Math.max(...uses(2))).toBeGreaterThan(3);
  });

  it('마력이 들지 않는 운기는 숙련될수록 체력을 덜 쓴다', () => {
    const cost = (lv: number): number => {
      const b = setup(['mage'], ['rat']);
      dummy(b);
      const u = ally(b, 'mage');
      u.mp = 0;
      u.mastery.mana = { lv, tries: -99 };
      const hp = u.hp;
      const ev = resolveRound(b, { mage: order({ kind: 'skill', skill: 'mana', target: foe(b).uid }) });
      return ev.flatMap((e) => (e.t === 'damage' && e.kind === 'cost' ? [e.amount / hp] : []))[0]!;
    };
    expect(cost(1)).toBeCloseTo(SKILLS.mana.hpCost!, 2);
    expect(cost(4)).toBeLessThan(SKILLS.mana.hpCost! * 0.8);
  });

  it('쇠약부를 건 적은 더 아프게 맞는다', () => {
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
    const b = setup(['mage'], ['gumiho'], 12, 3, 'gumiho');
    const boss = foe(b);
    Object.assign(boss, { form: 1, charging: { skill: 'foxstorm' }, plan: { kind: 'skill', skill: 'foxstorm' }, spd: 1 });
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

  it('흡기공이 막힌 까닭을 주인과 멀쩡한 적으로 나누어 알려 준다', () => {
    const boss = setup(['rogue'], ['gumiho'], 12, 3, 'gumiho');
    foe(boss).hp = 10;
    ally(boss, 'rogue').slots = ['drain'];
    expect(blockedBy(boss, ally(boss, 'rogue'), 'drain')).toMatch(/주인/);
    const b = setup(['rogue'], ['rat']);
    ally(b, 'rogue').slots = ['drain'];
    expect(blockedBy(b, ally(b, 'rogue'), 'drain')).toMatch(/약해진 적/);
    // 약해진 적이 있어도 다른 적이 앞을 막아서면 닿지 않는다
    const walled = setup(['rogue'], ['bumble', 'wasp']);
    ally(walled, 'rogue').slots = ['drain'];
    foe(walled, 1).hp = 1;
    expect(blockedBy(walled, ally(walled, 'rogue'), 'drain')).toMatch(/닿는 적/);
    foe(walled).hp = 0;
    expect(blockedBy(walled, ally(walled, 'rogue'), 'drain')).toBeNull();
  });
});

describe('자동 전투가 남겨 두는 것', () => {
  it('주인과 왕 앞에서만 합격기와 가방을 쓰지 않고, 보통과 수비 자세만 잡는다', () => {
    const seen = { story: new Set<string>(), pack: new Set<string>(), lord: new Set<string>() };
    for (const kind of ['story', 'pack', 'lord'] as const) for (let seed = 1; seed <= 12; seed++) {
      const b = setup(['warrior', 'rogue', 'mage', 'taoist'], ['tusk'], 9, seed, kind === 'pack' ? null : 'tusk');
      Object.assign(b, { difficulty: kind === 'story' ? 'story' : 'normal' });
      Object.assign(foe(b), { hp: 60000, maxHp: 60000 });
      while (!b.over && b.round < 14) {
        const team = living(b, 'ally');
        const orders = autoOrders(b, team);
        for (const o of Object.values(orders)) seen[kind].add(o.stance).add(o.cmd.kind);
        resolveRound(b, orders);
      }
    }
    expect([...seen.lord].filter((x) => ['combo', 'item', 'assault', 'first', 'counter'].includes(x))).toEqual([]);
    expect([...seen.lord]).toEqual(expect.arrayContaining(['normal', 'guard', 'skill']));
    for (const free of [seen.story, seen.pack]) expect([...free]).toEqual(expect.arrayContaining(['combo', 'item', 'assault']));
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

  it('매복과 쇠약까지 셈에 넣는다', () => {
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
  const meet = (mob: MobId, loop: number): Battle => startBattle({ rng: makeRng(5), floor: 'foxden1', heroes: [makeHero('taoist', 'taoist', 12)], mobs: [mob], bag: bag(), boss: mob === 'gumiho' ? mob : null, loop });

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

describe('화면에 재생되는 사건', () => {
  /** 사건만 보고 따라 그린 한 사람의 모습 */
  interface Shown {
    hp: number;
    maxHp: number;
    mp: number;
    maxMp: number;
    level: number;
    exp: number;
    row: number;
    lane: number;
    form: number;
    look: ClassId | null;
    named: number;
    status: string;
    charging: string | null;
    gone: boolean;
  }
  /** 버티는 중인지는 화면에 보이지 않는다 */
  const statusOf = (u: Unit): string[] => Object.keys(u.status).filter((s) => s !== 'steady');
  const shown = (u: Unit): Shown => ({
    hp: u.hp, maxHp: u.maxHp, mp: u.mp, maxMp: u.maxMp, level: u.level, exp: u.exp, row: u.row, lane: u.lane, form: u.form, look: u.look,
    named: u.hp > 0 ? (u.mem.named ?? 0) : 0, status: u.gone ? '' : statusOf(u).sort().join(),
    // 쓰러진 적은 이미 화면에 없으므로 떠났는지 따지지 않는다
    charging: u.gone ? null : (u.charging?.skill ?? null), gone: u.gone && u.hp > 0,
  });

  /** 사건을 차례로 따라가며 말이 되는지 본다. 어긋난 것을 글로 돌려준다 */
  function replay(before: Unit[], ev: BattleEvent[]): { view: Map<string, Shown>; wrong: string[] } {
    const view = new Map(before.map((u) => [u.uid, shown(u)]));
    const wrong: string[] = [];
    ev.forEach((e, i) => {
      const say = (why: string): void => void wrong.push(`${i}번째 ${JSON.stringify(e)}: ${why}`);
      if (e.t === 'join') {
        if (view.has(e.unit.uid)) say('이미 있는 적');
        view.set(e.unit.uid, shown(e.unit));
        return;
      }
      if (!('uid' in e)) return;
      const v = view.get(e.uid);
      if (!v) return say('없는 사람');
      const up = v.hp > 0 && !v.gone;
      const lit = new Set(v.status.split(',').filter(Boolean));
      switch (e.t) {
        case 'damage': {
          if (!up) say('쓰러진 사람이 다친다');
          // 넘치는 피해는 숫자만 크게 보인다. 아군은 독과 화상으로 1 아래로 내려가지 않는다
          const floor = e.kind === 'poison' || e.kind === 'burn' ? 1 : 0;
          if (e.hp !== v.hp - e.amount && !(e.hp <= floor && e.amount >= v.hp - e.hp)) say(`체력 ${v.hp}에서 ${e.amount}만큼 다쳤는데 ${e.hp}`);
          v.hp = e.hp;
          return;
        }
        case 'heal':
          if (!up) say('쓰러진 사람을 고친다');
          if (e.hp !== v.hp + e.amount) say(`체력 ${v.hp}에서 ${e.amount}만큼 나았는데 ${e.hp}`);
          v.hp = e.hp;
          return;
        case 'mp':
          if (e.gain > 0 && e.mp !== v.mp + e.gain) say(`마력 ${v.mp}에서 ${e.gain}만큼 찼는데 ${e.mp}`);
          v.mp = e.mp;
          return;
        case 'down':
          if (v.gone) say('떠난 사람이 쓰러진다');
          Object.assign(v, { hp: 0, status: '', named: 0, charging: null });
          return;
        case 'revive':
          if (v.hp > 0) say('서 있는 사람을 일으킨다');
          v.hp = e.hp;
          return;
        case 'leave':
          Object.assign(v, { gone: true, status: '', charging: null });
          return;
        case 'status':
          // 끌려 나왔던 사람은 쓰러지는 길에 제자리로 돌아간다
          if (e.on && !up) say('쓰러진 사람에게 상태를 건다');
          if (e.on) lit.add(e.status);
          else if (!lit.delete(e.status)) say('걸리지 않은 상태가 풀린다');
          v.status = [...lit].sort().join();
          return;
        case 'level':
          Object.assign(v, { level: e.level, hp: e.hp, maxHp: e.maxHp, mp: e.mp, maxMp: e.maxMp });
          return;
        case 'exp':
          v.exp = e.exp;
          return;
        case 'maxhp':
          Object.assign(v, { hp: e.hp, maxHp: e.maxHp });
          return;
        case 'row':
          Object.assign(v, { row: e.row, lane: e.lane });
          return;
        case 'form':
          v.form = e.form;
          return;
        case 'look':
          v.look = e.look;
          return;
        case 'named':
          v.named = e.count;
          return;
        case 'charge':
          v.charging = e.skill;
          return;
        case 'interrupt':
          v.charging = null;
          return;
        case 'mobskill':
          if (!up) say('쓰러진 적이 기술을 쓴다');
          v.charging = null;
          return;
        case 'skill':
          // 별똥별은 부른 사람이 쓰러져도 떨어진다
          if (!up && !e.echo) say('쓰러진 사람이 기술을 쓴다');
          return;
        case 'act':
        case 'melee':
        case 'say':
          if (!up) say('쓰러진 사람이 움직인다');
      }
    });
    return { view, wrong };
  }

  it('떨어진 별로 되찾은 체력은 부른 사람에게 그대로 남는다', () => {
    const b = setup(['mage'], ['rat']);
    dummy(b, 100_000);
    const u = b.units[0]!;
    Object.assign(u, { hp: 10, leech: 10 });
    b.pending.push({ from: 'mage', skill: 'meteor', round: 1, base: 1000 });
    const [heal] = resolveRound(b, { mage: rest }).filter((e) => e.t === 'heal' && e.uid === 'mage');
    expect(heal).toMatchObject({ hp: u.hp });
    expect(u.hp).toBeGreaterThan(10);
  });

  it('싸움이 끝났다는 사건 뒤에는 아무 사건도 없다', () => {
    const b = setup(['warrior'], ['rat']);
    dummy(b, 10);
    b.pending.push({ from: 'warrior', skill: 'meteor', round: 1, base: 1000 });
    expect(resolveRound(b, { warrior: rest }).at(-1)).toEqual({ t: 'over', result: 'win' });
  });

  interface Match {
    floor: FloorId;
    mobs: MobId[];
    boss: BossId | null;
  }
  const lords: Match[] = BOSS_IDS.map((boss) => ({ floor: FLOORS.findLast((f) => REGIONS[f.region].boss === boss)!.id, mobs: boss === 'imugi' ? ['imugi', 'orb'] : [boss], boss }));
  const packs: Match[] = FLOORS.flatMap((f) => f.groups.map((mobs) => ({ floor: f.id, mobs, boss: null })));

  /** 아무 명령이나 고른다. 막힌 기술과 없는 물건도 섞는다 */
  function anything(r: Rng, b: Battle, u: Unit): Order {
    const mate = pick(r, living(b, 'ally'));
    const whom = pick(r, b.units).uid;
    const cmds: Command[] = [
      { kind: 'attack', target: whom }, { kind: 'attack', target: whom },
      { kind: 'skill', skill: pick(r, u.slots), target: whom }, { kind: 'skill', skill: pick(r, u.slots), target: whom }, { kind: 'skill', skill: pick(r, u.slots) },
      { kind: 'item', item: pick(r, ['meat', 'wine', 'ginseng', 'talisman'] as const), target: whom },
      { kind: 'rest' },
      ...(mate.cls && mate.cls !== u.cls ? [{ kind: 'combo', combo: comboOf(u.cls!, mate.cls).id, mate: mate.uid, target: whom } as const] : []),
      ...(chance(r, 0.1) ? [{ kind: 'flee' } as const] : []),
    ];
    return { stance: pick(r, STANCE_IDS), cmd: pick(r, cmds) };
  }

  /** 한 판을 끝까지 치르고 어긋난 것을 모은다 */
  function fight(m: Match, seed: number, loop: number, difficulty: (typeof DIFFICULTY_IDS)[number], wild: number): { b: Battle; wrong: string[] } {
    // 명령을 고르는 주사위는 전투의 주사위와 따로 굴린다
    const r = makeRng(seed * 7919);
    const level = Math.max(5, MOBS[m.mobs[0]!].level + int(r, -1, 2)) + loop * LOOP_LEVELS;
    const charms = shuffle(r, Object.keys(CHARMS) as CharmId[]);
    const heroes = shuffle(r, [...CLASS_IDS]).slice(0, int(r, 2, 4)).map((c, i) => {
      const h = makeHero(c, c, level);
      const rank = (level >= 20 ? 2 : level >= 12 ? 1 : 0) as Rank;
      Object.assign(h, { rank, charm: charms[i]!, forge: { weapon: loop * 7, armor: loop * 7 }, exp: int(r, 0, 99), slots: chance(r, 0.3) ? suggest(c, level) : shuffle(r, knownSkills(c, level)).slice(0, SLOTS) });
      return h;
    });
    const flags = CLASS_IDS.flatMap((c) => ([0, 1] as const).filter(() => chance(r, 0.5)).map((step) => wayFlag(c, step)));
    const b = startBattle({ rng: makeRng(seed), floor: m.floor, heroes, mobs: m.mobs, bag: bag(), boss: m.boss, loop, difficulty, flags, ambush: m.boss === null && chance(r, 0.2), momentum: int(r, 0, 100), helpers: int(r, 0, 21) });
    const wrong: string[] = [];
    while (!b.over && b.round < 200 && wrong.length === 0) {
      const { round } = b;
      const before = structuredClone(b.units);
      const lead = living(b, 'ally')[0]!;
      const orders = Object.fromEntries(living(b, 'ally').map((u) => [u.uid, chance(r, wild) ? anything(r, b, u) : chooseOrders(b, [u], {}, u === lead ? u : null)[u.uid]!]));
      const { view, wrong: odd } = replay(before, resolveRound(b, orders));
      for (const u of b.units) {
        const [want, got] = [JSON.stringify(shown(u)), JSON.stringify(view.get(u.uid))];
        if (want !== got) odd.push(`${u.name}: 사건으로는 ${got}, 실제로는 ${want}`);
      }
      wrong.push(...odd.map((x) => `${m.floor} ${m.mobs.join()} 시드 ${seed} ${round}턴: ${x}`));
    }
    if (!b.over && wrong.length === 0) wrong.push(`${m.floor} ${m.mobs.join()} 시드 ${seed}: 200턴이 지나도 끝나지 않는다`);
    return { b, wrong };
  }

  it('어떤 싸움을 아무렇게나 치러도 끝이 나고, 사건을 따라 그린 모습이 실제와 같다', () => {
    const ends = new Map<string, number>();
    const wrong: string[] = [];
    let seed = 0;
    // 주인은 난이도 셋과 두 바퀴를 모두, 무리는 돌아가며 겪는다
    const plan = [
      ...lords.flatMap((m) => DIFFICULTY_IDS.flatMap((d) => [0, 1].flatMap((loop) => [0, 0.3, 0.6].map((wild) => ({ m, d, loop, wild }))))),
      ...packs.flatMap((m, i) => [0, 1, 2].map((k) => ({ m, d: DIFFICULTY_IDS[(i + k) % 3]!, loop: (i + k) % 2, wild: [0.2, 0.6, 1][k]! }))),
    ];
    for (const { m, d, loop, wild } of plan) {
      const r = fight(m, ++seed, loop, d, wild);
      wrong.push(...r.wrong);
      const key = `${m.boss ? '주인' : '무리'} ${r.b.over}`;
      ends.set(key, (ends.get(key) ?? 0) + 1);
    }
    expect(wrong.slice(0, 10)).toEqual([]);
    // 한쪽으로만 끝나면 볼 것을 다 보지 못한다
    for (const key of ['주인 win', '주인 lose', '무리 win', '무리 lose', '무리 flee']) expect(ends.get(key) ?? 0, key).toBeGreaterThan(5);
    // 수백 판을 치르므로 바쁜 기계에서는 오래 걸린다
  }, 120_000);
});
