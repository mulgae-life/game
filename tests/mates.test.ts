import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { ideasOf, partners } from '../src/core/ai/ideas';
import { blowWorth, incoming, look, meets } from '../src/core/ai/view';
import { FULL, ORB_FULL, aimable, bringsOf, burstOf, forecast, has, living, resolveRound, slips } from '../src/core/battle';
import { planOf } from '../src/core/party';
import { DEN_IDS, denOf } from '../src/data/dens';
import { DIFFICULTIES } from '../src/data/difficulty';
import { LINKS } from '../src/data/links';
import type { Crowd } from '../src/data/kings';
import { KING_IDS, MOBS, escortOf } from '../src/data/mobs';
import { SKILLS, STANCES, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import type { Battle, CharmId, ClassId, DenId, MobId, MobSkillId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { openBattle } from '../src/core/run';
import { all, calm, cast, chooseOrder, damage, does, foe, foes, hero, hit, stage, sum } from './kit';
import { outfit, place, squad } from './play';

// 동료의 판단. 어떤 형편에서 무엇을 골라야 하는지 하나씩 본다

const NONE = { meat: 0, wine: 0, ginseng: 0, talisman: 0, acorn: 0 };
const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);
const aims = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);

/** 적이 모아 둔 기를 터뜨리는 턴 */
function unleash(f: Unit, skill: MobSkillId, target?: string): void {
  Object.assign(f, { stance: 'normal', charging: { skill, target }, plan: { kind: 'skill', skill, target }, tell: { text: skill, tone: 'warn', target } });
}

it('도사는 마력을 태우는 필살기를 곧 다시 쓸 사람에게 마력을 나눠 준다', () => {
  /** 모두 멀쩡하고 적은 쉬는 턴에 도사가 누구에게 무엇을 하는지 */
  const picks = (slots: SkillId[], mp: number): string => {
    const b = stage({ heroes: ['taoist', 'mage'], mobs: ['dokkaebi'], boss: 'dokkaebi', level: 17, more: { bag: NONE } });
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'idle' }, tell: null, status: { curse: 5 } });
    const [t, m] = [hero(b, 'taoist'), hero(b, 'mage')];
    t.slots = ['heal', 'curse'];
    Object.assign(m, { slots, mp: Math.round(m.maxMp * mp), cooldown: { hell: 1 } });
    const o = chooseOrders(b, [t]).taoist!;
    return `${skillOf(o) ?? o.cmd.kind} ${aims(o)}`;
  };
  expect(picks(['hell'], 0.1)).toBe('heal mage');
  // 마력이 찼으면 그 턴에 때린다
  expect(picks(['hell'], 1)).not.toBe('heal mage');
});

describe('지키고 고치는 때', () => {
  /** 본모습의 구미호가 여우불을 터뜨린다. 일행의 체력은 최대치의 share만큼 남았다 */
  const storm = (share: number, seed: number): Battle => {
    const b = stage({ heroes: ['taoist', 'warrior', 'rogue'], mobs: ['gumiho'], level: 13, seed, boss: 'gumiho', ready: (h) => (h.slots = planOf(h.cls, 13, 0)), more: { bag: NONE } });
    Object.assign(foe(b), { form: 1, spent: ['beast'], hp: 9000, status: { curse: 4 } });
    unleash(foe(b), 'foxstorm');
    for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp * share);
    return b;
  };

  it('그냥 두면 쓰러질 턴에는 고치지 않고 금강불괴로 막는다', () => {
    for (const share of [0.5, 0.4, 0.25, 0.1]) {
      for (let seed = 1; seed <= 10; seed++) {
        const b = storm(share, seed);
        const o = chooseOrders(b, living(b, 'ally'), {}, living(b, 'ally')[0]!);
        expect(skillOf(o.taoist!), `체력 ${share}`).toBe('vajra');
        resolveRound(b, o);
        expect(living(b, 'ally')).toHaveLength(3);
      }
    }
  });

  it('금강불괴를 걸기로 한 턴에는 나머지가 마음 놓고 친다', () => {
    const b = storm(0.4, 1);
    const given = { taoist: cast(hero(b, 'taoist'), 'vajra') };
    const { warrior } = chooseOrders(b, [hero(b, 'warrior')], given);
    expect(warrior!.stance).not.toBe('guard');
  });

  it('멀쩡한 사람을 맞기도 전에 고치지 않는다', () => {
    let healed = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['lostwarrior', 'lostrogue'], seed, more: { bag: NONE } });
      const t = hero(b, 'taoist');
      t.slots = ['heal', 'healall'];
      const o = chooseOrders(b, living(b, 'ally'));
      const id = skillOf(o.taoist!);
      if (!id || !SKILLS[id].mend) continue;
      healed += 1;
      // 고치려면 적이 움직인 뒤라야 한다
      expect(STANCES[o.taoist!.stance].order).toBeLessThan(0);
    }
    // 맞은 뒤를 노려 고치는 판도 있어야 이 시험에 뜻이 있다
    expect(healed).toBeGreaterThan(0);
  });
});

describe('크게 맞을 턴', () => {
  const last = (mine: number, his: number, seed: number): Battle => {
    const b = stage({ heroes: ['warrior'], mobs: ['bulgasari'], boss: 'bulgasari', seed, more: { mended: true, bag: NONE } });
    Object.assign(foe(b), { hp: his, evade: 0 });
    unleash(foe(b), 'trample', 'warrior');
    foe(b).charging = null;
    hero(b, 'warrior').hp = mine;
    return b;
  };

  it('먼저 움직여 확실히 끝낼 수 있으면 수비하지 않고 친다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = last(90, 38, seed);
      resolveRound(b, chooseOrders(b, [hero(b, 'warrior')]));
      expect(b.over).toBe('win');
    }
  });

  it('끝낼 수 없으면 수비로 받는다', () => {
    const b = last(900, 50_000, 1);
    expect(chooseOrders(b, [hero(b, 'warrior')]).warrior!.stance).toBe('guard');
  });

  it('동료가 확실히 먼저 끊기로 했으면 수비로 묶이지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['onefoot'], more: { bag: NONE } });
    unleash(foe(b), 'stomp', 'warrior');
    const pose = (stance: StanceId): StanceId => chooseOrders(b, [hero(b, 'warrior')], { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, stance) }).warrior!.stance;
    // 수비 자세로 거는 마비는 적이 먼저 움직인 뒤에야 걸린다
    expect([pose('first') === 'guard', pose('guard') === 'guard']).toEqual([false, true]);
  });
});

it('여의주에 거는 마비는 빛이 다 차기 직전에만 값지게 본다. 다 찬 뒤에는 걸어도 해일이 온다', () => {
  const worth = (light: number): number => {
    const b = stage({ heroes: ['mage'], mobs: ['imugi', 'orb'], boss: 'imugi', more: { bag: NONE } });
    const [m, orb] = [hero(b, 'mage'), foe(b, 1)];
    m.slots = ['shock'];
    orb.mem.light = light;
    return ideasOf(look(b, m, {}), false).find((i) => i.cmd.kind === 'skill' && i.cmd.target === orb.uid)!.haste.reduce((n, h) => n + h.worth, 0);
  };
  expect(worth(ORB_FULL - 1)).toBeGreaterThan(worth(2));
  expect(worth(ORB_FULL)).toBe(worth(2));
});

describe('차례를 보고 고른다', () => {
  const pair = (heroes: ClassId[]): Battle => {
    const b = stage({ heroes, mobs: ['lostwarrior'], more: { bag: { ...NONE, meat: 3 } } });
    calm(b, 10_000);
    return b;
  };
  const drains = (b: Battle, given: Record<string, Order>): boolean => ideasOf(look(b, hero(b, 'rogue'), given), false).some((i) => i.cmd.kind === 'skill' && i.cmd.skill === 'drain');

  it('흡기공은 내 차례가 왔을 때 이미 약해져 있을 적에게만 쓴다', () => {
    const b = pair(['rogue', 'mage']);
    const [u, m] = [hero(b, 'rogue'), hero(b, 'mage')];
    u.slots = ['drain'];
    foe(b).hp = Math.round(foe(b).maxHp * SKILLS.drain.prey!) + 10;
    expect(drains(b, {})).toBe(false);
    expect(drains(b, { mage: cast(m, 'fire', foe(b), 1, 'first') })).toBe(true);
    // 나보다 늦게 치는 사람의 몫은 아직 들어가지 않았다
    expect(drains(b, { mage: cast(m, 'fire', foe(b), 1, 'guard') })).toBe(false);
  });

  it('쓰러져 있는 사람은 합격기의 짝으로 삼지 않고, 먼저 일어날 때만 떡을 준다', () => {
    const b = pair(['warrior', 'rogue', 'taoist']);
    const [w, r, t] = [hero(b, 'warrior'), hero(b, 'rogue'), hero(b, 'taoist')];
    b.momentum = 100;
    r.hp = 0;
    const items = (stance: StanceId): string[] => ideasOf(look(b, w, { taoist: cast(t, 'revive', r, 1, stance) }), true).flatMap((i) => (i.cmd.kind === 'item' ? [`${i.cmd.item} ${i.cmd.target}`] : []));
    expect(items('first')).toContain('meat rogue');
    expect(items('guard')).not.toContain('meat rogue');
    expect(partners(b, w).map((x) => x.uid)).toEqual(['taoist']);
  });

  it('일으키기로 한 사람을 두 번 일으키지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue', 'taoist'], mobs: ['lostwarrior'], more: { bag: { ...NONE, ginseng: 2 } } });
    hero(b, 'rogue').hp = 0;
    const given = { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'rogue'), 1, 'guard') };
    const items = ideasOf(look(b, hero(b, 'warrior'), given), true).filter((i) => i.cmd.kind === 'item');
    expect(items).toEqual([]);
  });
});

describe('산삼을 아낀다', () => {
  const roots = (ready: boolean, down: ClassId[], held?: (b: Battle, t: Unit) => void): number => {
    const b = stage({ heroes: ['warrior', 'rogue', 'mage', 'taoist'], mobs: ['lostwarrior'], more: { bag: { ...NONE, ginseng: 3 } } });
    calm(b, 10_000);
    const t = hero(b, 'taoist');
    t.slots = ['revive', 'heal', 'curse', 'judge'];
    if (!ready) t.cooldown.revive = 3;
    for (const c of down) hero(b, c).hp = 0;
    held?.(b, t);
    return ideasOf(look(b, hero(b, 'warrior'), {}), true).filter((i) => i.cmd.kind === 'item' && i.cmd.item === 'ginseng').length;
  };

  it('소생을 쓸 수 있는 도사가 있으면 꺼내지 않는다', () => {
    expect(roots(true, ['rogue'])).toBe(0);
  });

  it('소생을 기다려야 하거나 여럿이 쓰러졌으면 꺼낸다', () => {
    expect(roots(false, ['rogue'])).toBe(1);
    expect(roots(true, ['rogue', 'mage'])).toBe(2);
  });

  it('도사가 홀렸거나 이름이 불려 나서지 못하는 턴에도 꺼낸다', () => {
    expect(roots(true, ['rogue'], (_, t) => void (t.status.charm = 2))).toBe(1);
    expect(roots(true, ['rogue'], (b, t) => void (t.mem.called = b.round))).toBe(1);
  });
});

describe('합격기를 쓸 때', () => {
  it('큰 한 방을 끊기로 한 사람을 데려가 놓고 맨몸으로 맞지 않는다', () => {
    let calls = 0;
    for (let seed = 1; seed <= 30; seed++) {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['gumiho'], level: 13, seed, boss: 'gumiho', more: { bag: NONE } });
      Object.assign(foe(b), { form: 1, spent: ['beast'], hp: 9000 });
      unleash(foe(b), 'foxstorm');
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      m.slots = ['shock', 'fire'];
      b.momentum = 100;
      // 맞으면 쓰러지고, 끊으면 멀쩡하다
      for (const u of [w, m]) u.hp = Math.round(u.maxHp * 0.3);
      const o = chooseOrders(b, [w, m], {}, w);
      calls += Number(o.warrior!.cmd.kind === 'combo');
      resolveRound(b, o);
      expect(living(b, 'ally'), `${seed}`).toHaveLength(2);
    }
    expect(calls).toBeLessThan(30);
  });

  it('앞사람이 걸 강신보다 먼저 나가므로, 그 몫까지 넣어 끝낼 수 있다고 믿지 않는다', () => {
    /** 남은 체력이 십자베기 피해의 share배인 적이 큰 한 방을 준비했다 */
    const pick = (share: number): Order => {
      const b = stage({ heroes: ['warrior', 'rogue', 'taoist'], mobs: ['onefoot'], more: { bag: NONE } });
      calm(b);
      const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
      Object.assign(b, { round: 3, momentum: 100 });
      w.slots = ['pierce'];
      t.spd = 200;
      const hp = Math.round(forecast(b, w, does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }))! * share);
      Object.assign(foe(b), { hp, atk: 60 });
      unleash(foe(b), 'stomp', 'warrior');
      return chooseOrders(b, [w], { taoist: cast(t, 'might', w) }, w).warrior!;
    };
    expect(pick(0.9)).toMatchObject({ stance: 'normal', cmd: { kind: 'combo' } });
    expect(pick(1.25).stance).toBe('guard');
  });

  it('기를 끊는 합격기는 먼저 나가므로 수비 자세로 약하게 쓰지 않는다', () => {
    const b = stage({ heroes: ['mage', 'taoist'], mobs: ['gumiho'], level: 13, boss: 'gumiho', more: { bag: NONE } });
    Object.assign(foe(b), { form: 1, spent: ['beast'], hp: 9000 });
    unleash(foe(b), 'foxstorm');
    const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
    m.slots = ['fire'];
    t.slots = ['heal'];
    b.momentum = 100;
    const { stance, cmd } = chooseOrders(b, [m, t], {}, m).mage!;
    expect(cmd).toMatchObject({ kind: 'combo', combo: 'stormcall' });
    expect(STANCES[stance].deal).toBeGreaterThanOrEqual(1);
  });
});

describe('자세에 따라 달라지는 것', () => {
  it('별똥별은 어느 자세로 불러도 똑같이 떨어지므로, 멀리서 때리는 적 앞에서는 막으며 부른다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['lostmage'], more: { bag: NONE } });
    Object.assign(foe(b), { hp: 1e5, maxHp: 1e5, atk: 80, stance: 'normal', plan: { kind: 'skill', skill: 'lostfire', target: 'mage' }, tell: { text: '노린다', tone: 'warn', target: 'mage' } });
    const m = hero(b, 'mage');
    m.slots = ['meteor'];
    expect(chooseOrders(b, [m]).mage).toEqual({ stance: 'guard', cmd: { kind: 'skill', skill: 'meteor' } });
  });

  it('흡기공은 막는 자세로도 남은 체력을 모두 빼앗으므로, 큰 한 방 앞에서도 숨지 않고 빨아들인다', () => {
    const b = stage({ heroes: ['rogue', 'warrior'], mobs: ['onefoot', 'lostrogue'], more: { bag: NONE } });
    unleash(foe(b), 'stomp', 'rogue');
    const [u, prey] = [hero(b, 'rogue'), foe(b, 1)];
    prey.hp = Math.round(prey.maxHp * SKILLS.drain.prey! * 0.9);
    u.slots = ['drain', 'hide'];
    expect(chooseOrders(b, [u]).rogue).toEqual({ stance: 'guard', cmd: { kind: 'skill', skill: 'drain', target: prey.uid } });
  });

  it('나보다 늦게 치는 사람의 몫까지 셈해 먼저 쓰러뜨릴 수 있다고 믿지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['onefoot'], more: { bag: NONE } });
    unleash(foe(b), 'stomp', 'warrior');
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    Object.assign(w, { slots: [], spd: 1000, hp: w.maxHp });
    const fire = (stance: StanceId): Order => cast(m, 'fire', foe(b), 1, stance);
    const [mine, hers] = [forecast(b, w, hit(foe(b)))!, forecast(b, m, fire('normal'))!];
    // 둘이 함께 쳐야 쓰러진다
    foe(b).hp = Math.round(mine * 0.5 + hers);
    const pose = (stance: StanceId, spd: number): StanceId => {
      m.spd = spd;
      return chooseOrders(b, [w], { mage: fire(stance) }).warrior!.stance;
    };
    // 주술사가 전사보다 먼저 치면 전사가 마저 쓰러뜨리고, 나중에 치면 그 전에 맞는다
    expect(pose('normal', 3000) === 'guard').toBe(false);
    expect(pose('normal', 1)).toBe('guard');
  });

  it('반격 자세로 기다리는 턴에는 칼에 바른 독이 묻을 것으로 치지 않는다', () => {
    const wait = (coated: boolean): number => {
      let n = 0;
      for (let seed = 1; seed <= 20; seed++) {
        const b = stage({ heroes: ['rogue'], mobs: ['lostwarrior'], seed, more: { bag: NONE } });
        Object.assign(foe(b), { hp: 1e4, maxHp: 1e4, atk: 60, def: 0, stance: 'normal', plan: { kind: 'attack', target: 'rogue' }, tell: { text: '노린다', tone: 'warn', target: 'rogue' } });
        const u = hero(b, 'rogue');
        Object.assign(u, { slots: [], status: coated ? { venom: 3 } : {} });
        n += Number(chooseOrders(b, [u]).rogue!.stance === 'counter');
      }
      return n;
    };
    expect(wait(true)).toBeLessThanOrEqual(wait(false));
    expect(wait(true)).toBe(0);
  });
});

describe('덕을 볼 만큼만 친다', () => {
  it('이번 턴에 나서지 못하는 동료보다 앞서려고 서두르지 않는다', () => {
    const rush = (held?: (b: Battle, w: Unit) => void): number => {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 10_000);
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      t.slots = ['curse', 'might', 'judge'];
      held?.(b, w);
      return ideasOf(look(b, t, {}), false).flatMap((i) => i.haste).filter((h) => h.than.uid === w.uid).length;
    };
    expect(rush()).toBeGreaterThan(0);
    expect(rush((_, w) => void (w.status.stun = 2))).toBe(0);
    expect(rush((_, w) => void (w.status.charm = 2))).toBe(0);
    expect(rush((b, w) => void (w.mem.called = b.round))).toBe(0);
  });

  it('반격 자세인 적을 나보다 늦게 마비시킬 사람은 믿지 않는다. 먼저 치면 되받아 맞는다', () => {
    const draws = (spd: number): number => {
      const b = stage({ heroes: ['rogue', 'mage'], mobs: ['turtle'], more: { bag: NONE } });
      calm(b);
      Object.assign(foe(b), { stance: 'counter', atk: 100 });
      const [r, m] = [hero(b, 'rogue'), hero(b, 'mage')];
      r.spd = 500;
      m.spd = spd;
      return ideasOf(look(b, r, { mage: cast(m, 'shock', foe(b)) }), false).find((i) => i.cmd.kind === 'attack')!.draws;
    };
    expect(draws(1000)).toBe(0);
    expect(draws(300)).toBeGreaterThan(0);
  });

  it('연계로 터지는 독은 때린 피해와 따로 적는다. 자세를 타지 않고 체력으로 되찾지도 못한다', () => {
    const blow = (poison: number): { n: number; burst?: number } => {
      const b = stage({ heroes: ['mage'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 10_000);
      if (poison) Object.assign(foe(b), { status: { poison: 3 }, sting: { poison } });
      hero(b, 'mage').slots = ['fire'];
      return ideasOf(look(b, hero(b, 'mage'), {}), false).find((i) => i.cmd.kind === 'skill')!.hits[0]!;
    };
    expect(blow(0).burst).toBe(0);
    expect(blow(50).burst).toBe(3 * 50 * LINKS.wildfire.burst!);
    expect(blow(50).n).toBeCloseTo(blow(0).n, 0);
  });

  it('터질 독은 운을 타지 않으므로 줄여 잡지 않는다. 확실히 쓰러뜨릴 적 앞에서는 막지 않는다', () => {
    /** 남은 체력이 화염부 피해의 share배에 터질 독을 더한 만큼인 적이 큰 한 방을 준비했다 */
    const blaze = (share: number): { b: Battle; m: Unit; f: Unit } => {
      const b = stage({ heroes: ['mage', 'rogue'], mobs: ['onefoot'], more: { bag: NONE } });
      const [m, f] = [hero(b, 'mage'), foe(b)];
      Object.assign(m, { slots: ['fire'], spd: 5000 });
      Object.assign(f, { status: { poison: 3 }, sting: { poison: 200 } });
      unleash(f, 'stomp', 'mage');
      const burst = burstOf(f, LINKS.wildfire.burst!);
      f.hp = Math.round((forecast(b, m, cast(m, 'fire', f))! - burst) * share + burst);
      return { b, m, f };
    };
    const guards = (share: number): boolean => {
      const { b, m } = blaze(share);
      return chooseOrders(b, [m]).mage!.stance === 'guard';
    };
    expect([guards(1.1), guards(1.3)]).toEqual([false, true]);
    const { b, m, f } = blaze(0.9);
    hero(b, 'rogue').spd = 1;
    expect(look(b, hero(b, 'rogue'), { mage: cast(m, 'fire', f) }).onTurn.get(f.uid)).toBe(0);
  });

  it('쓰러지지 않을 적이면, 터질 독이 묻어 있어도 자세를 다르게 잡지 않는다', () => {
    const pose = (poison: number): StanceId => {
      const b = stage({ heroes: ['mage'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 10_000);
      const m = hero(b, 'mage');
      m.slots = ['fire'];
      Object.assign(foe(b), { atk: Math.round(m.maxHp * 0.1), plan: { kind: 'attack', target: 'mage' }, tell: { text: '노린다', tone: 'warn', target: 'mage' } });
      if (poison) Object.assign(foe(b), { status: { poison: 3 }, sting: { poison } });
      return chooseOrders(b, [m]).mage!.stance;
    };
    expect(pose(200)).toBe(pose(0));
  });

  it('제 몸에 거는 힘의 값어치는 회복이 먼저 오든 늦게 오든 같다', () => {
    const gain = (spd: number): number => {
      const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 20_000);
      const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
      Object.assign(w, { slots: ['double', 'last'], hp: Math.round(w.maxHp * 0.3), spd: 500 });
      t.spd = spd;
      return ideasOf(look(b, w, { taoist: cast(t, 'heal', w, 4) }), false).find((i) => i.cmd.kind === 'skill' && i.cmd.skill === 'double')!.gain;
    };
    expect(gain(1)).toBeCloseTo(gain(5000), 3);
  });
});

describe('사람이 고른 명령을 보고', () => {
  it('체력을 모두 걸기로 한 사람은 맞기 전에 지키거나 살린다', () => {
    const helped = (order: (w: Unit, f: Unit) => Order): number => {
      let n = 0;
      for (let seed = 1; seed <= 20; seed++) {
        const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['lostwarrior', 'lostrogue'], seed, more: { bag: NONE } });
        const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
        // 전사가 먼저 치고, 도사가 거들고, 그다음에 적이 전사를 때린다. 멀쩡한 전사에게는 따끔할 뿐이다
        Object.assign(w, { spd: 1000 });
        Object.assign(t, { spd: 500, slots: ['heal', 'vajra', 'curse', 'judge'] });
        for (const f of foes(b)) Object.assign(f, { hp: 1e5, maxHp: 1e5, atk: 40, stance: 'normal', plan: { kind: 'attack', target: w.uid }, tell: null });
        const id = skillOf(chooseOrders(b, [t], { warrior: order(w, foe(b)) }).taoist!);
        n += Number(id === 'heal' || id === 'vajra');
      }
      return n;
    };
    expect(helped((_, f) => hit(f))).toBe(0);
    expect(helped((w, f) => cast(w, 'last', f))).toBe(20);
  });

  it('체력을 걸기로 한 사람보다 먼저 움직이는 자세로는 고치지 않는다', () => {
    let healed = 0;
    for (let seed = 1; seed <= 40; seed++) {
      // 전사가 먼저 체력을 걸고, 적이 때리고, 도사가 마지막에 움직인다
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['piglet', 'piglet'], level: 17, seed, more: { bag: NONE } });
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, spd: 20, atk: 160, hp: 99_999, maxHp: 99_999 });
      Object.assign(w, { spd: 40, evade: 0 });
      Object.assign(t, { spd: 5, slots: ['heal'] });
      const given = { warrior: cast(w, 'taegeuk', foe(b)) };
      const o = chooseOrders(b, [t], given).taoist!;
      if (skillOf(o) !== 'heal' || aims(o) !== 'warrior') continue;
      const ev = resolveRound(b, { ...given, taoist: o });
      healed += 1;
      expect(all(ev, 'heal').some((e) => e.uid === 'warrior'), `씨앗 ${seed} ${o.stance}`).toBe(true);
    }
    expect(healed).toBeGreaterThan(0);
  });

  it('늦게 올 회복을 믿고, 남은 체력으로 치는 기술을 먼저 쓰지 않는다', () => {
    const pick = (spd: number): SkillId | null => {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 100_000);
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      Object.assign(w, { slots: ['taegeuk'], hp: Math.round(w.maxHp * 0.2), spd: 500 });
      t.spd = spd;
      return skillOf(chooseOrders(b, [w], { taoist: cast(t, 'heal', w, 4) }).warrior!);
    };
    expect([pick(1000), pick(1)]).toEqual(['taegeuk', null]);
  });

  it('곧 고쳐 줄 사람이 있으면 버틸 수 있으므로, 쉬지 않고 친다', () => {
    const kind = (healed: boolean): string => {
      const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['lostwarrior'], more: { bag: NONE } });
      calm(b, 3000);
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      Object.assign(foe(b), { atk: 160, spd: 1, plan: { kind: 'attack', target: 'warrior' }, tell: { text: '노린다', tone: 'warn', target: 'warrior' } });
      Object.assign(w, { slots: ['pierce'], hp: Math.round(w.maxHp * 0.25), spd: 900 });
      t.spd = 500;
      return chooseOrders(b, [w], healed ? { taoist: cast(t, 'heal', w, 4) } : {}).warrior!.cmd.kind;
    };
    expect([kind(true), kind(false)]).toEqual(['skill', 'rest']);
  });

  it('겁을 씻어 주기로 했어도 이번 턴에는 막지 못하므로, 큰 한 방 앞에서도 할 일을 한다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['onefoot'], more: { bag: { ...NONE, talisman: 1 } } });
    unleash(foe(b), 'stomp', 'mage');
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    w.spd = 5000;
    m.slots = ['fire'];
    const order = (): Order => chooseOrders(b, [m], { warrior: does({ kind: 'item', item: 'talisman', target: 'mage' }) }).mage!;
    expect(order().stance).toBe('guard');
    m.status.fear = 3;
    expect(order()).toMatchObject({ stance: 'normal', cmd: { kind: 'skill', skill: 'fire' } });
  });

  it('합격기의 짝은 쉬는 것이 아니므로, 쉴 때 덜 다치는 노리개를 달아도 자세가 달라지지 않는다', () => {
    const groups = DEN_IDS.flatMap((id) => denOf(id).floor.groups);
    const poses = (charm: CharmId | null): StanceId[] => groups.map((mobs, i) => {
      const b = stage({ heroes: ['warrior', 'mage'], mobs, level: 10, seed: i + 1, ready: (h) => void (h.charm = h.cls === 'mage' ? charm : null) });
      b.momentum = FULL;
      for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp * 0.35);
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      return chooseOrders(b, [m], { [w.uid]: does({ kind: 'combo', combo: 'flamesword', mate: m.uid, target: foe(b).uid }) })[m.uid]!.stance;
    });
    expect(poses('stonebuddha')).toEqual(poses(null));
  });

  it('자세에 붙은 노리개를 달면 그 자세를 더 자주 잡는다', () => {
    const fights = [1, 2, 3, 4].flatMap((seed) => DEN_IDS.flatMap((id) => denOf(id).floor.groups.map((mobs) => ({ mobs, seed }))));
    const times = (stance: StanceId, charm: CharmId | null): number => fights.filter(({ mobs, seed }, i) => {
      const b = stage({ heroes: ['mage', 'taoist'], mobs, level: 10, seed: seed + i * 4, ready: (h) => void (h.charm = h.cls === 'mage' ? charm : null) });
      return chooseOrder(b, hero(b, 'mage')).stance === stance;
    }).length;
    expect(times('first', 'storkclog')).toBeGreaterThan(times('first', null));
    expect(times('guard', 'snailhouse')).toBeGreaterThan(times('guard', null));
  });

  it('이미 끊기로 한 적을 또 끊지 않는다', () => {
    const b = stage({ heroes: ['mage', 'rogue'], mobs: ['onefoot'], more: { bag: NONE } });
    const r = hero(b, 'rogue');
    r.slots = ['vital', 'backstab'];
    unleash(foe(b), 'stomp', 'rogue');
    const alone = ideasOf(look(b, r, {}), false).some((i) => i.cut);
    const given = { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, 'first') };
    expect([alone, ideasOf(look(b, r, given), false).some((i) => i.cut)]).toEqual([true, false]);
    const ev = resolveRound(b, { ...given, ...chooseOrders(b, [r], given) });
    expect(all(ev, 'interrupt')).toHaveLength(1);
    expect(has(foes(b)[0]!, 'grit')).toBe(true);
    expect(all(ev, 'mobskill')).toEqual([]);
  });

  it('쉬라고 한 턴에도 남은 사람은 스스로 친다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['lostwarrior'], more: { bag: NONE } });
    const o = chooseOrders(b, [hero(b, 'rogue')], { warrior: does({ kind: 'rest' }) });
    expect(o.rogue!.cmd.kind).not.toBe('rest');
  });
});

describe('타고난 성질을 알고 친다', () => {
  /** 그 적을 이 명령으로 칠 때의 셈 */
  const ideaFor = (b: Battle, cls: ClassId, want: (o: Order['cmd']) => boolean) => ideasOf(look(b, hero(b, cls), {}), false).find((i) => want(i.cmd))!;

  it('터지는 적은 가까이서 쓰러뜨리는 것을 멀리서 쓰러뜨리는 것보다 낮게 친다', () => {
    /** 다가가서 칠 때와 멀리서 칠 때의 차이 */
    const gap = (mob: MobId, share: number, vajra = false): number => {
      const b = stage({ heroes: ['warrior'], mobs: [mob], level: 13 });
      const u = hero(b, 'warrior');
      if (vajra) u.status.vajra = 2;
      const [v, f] = [look(b, u, {}), foe(b)];
      return blowWorth(v, f, f.hp * share) - blowWorth(v, f, f.hp * share, { near: true });
    };
    expect(gap('millipede', 2)).toBeGreaterThan(0);
    // 쓰러지지 않을 만큼만 치거나, 금강불괴를 둘렀거나, 터지지 않는 적이면 거리를 가리지 않는다
    expect([gap('millipede', 0.5), gap('millipede', 2, true), gap('centling', 2)]).toEqual([0, 0, 0]);
  });

  it('한 번 버티는 적은 앞의 칼로 쓰러질 만큼 맞아야 쓰러진다고 본다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['roach'], level: 13 });
    calm(b);
    const [me, u] = [hero(b, 'rogue'), foe(b)];
    u.hp = 5;
    const one = ideaFor(b, 'rogue', (c) => c.kind === 'attack').hits[0]!;
    expect(one.last).toBe(one.n);
    me.status.double = 3;
    const two = ideaFor(b, 'rogue', (c) => c.kind === 'attack').hits[0]!;
    expect(two.last! / two.n).toBeCloseTo(1 / STATUSES.double.hits);
    // 앞사람이 이미 버티게 했으면 내 칼에 쓰러진다
    hero(b, 'warrior').spd = 1000;
    const after = look(b, me, { warrior: hit(u) });
    expect(ideasOf(after, false).find((i) => i.cmd.kind === 'attack')!.hits[0]!.last).toBe(0);
  });

  it('바퀴 대왕을 뒤집을 만큼 세게 때리는 것을 값지게 본다', () => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['roachking'], boss: 'roachking', level: 13 });
    const [v, u] = [look(b, hero(b, 'warrior'), {}), foe(b)];
    const flip = u.maxHp * (MOBS.roachking.rule as Crowd).flip;
    const [short, just, more] = [flip - 1, flip, flip + 1].map((n) => blowWorth(v, u, n));
    expect(just! - short!).toBeGreaterThan(20 * (more! - just!));
    // 이미 뒤집혀 있으면 덤이 없다
    u.status.broken = 2;
    const after = look(b, hero(b, 'warrior'), {});
    expect(blowWorth(after, u, flip) - blowWorth(after, u, flip - 1)).toBeCloseTo(more! - just!);
  });

  it('곁의 버섯이 왕을 아물게 하면 버섯부터 줄인다', () => {
    const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: ['reishi', 'puffball', 'mold'], boss: 'reishi', level: 13 });
    const v = look(b, hero(b, 'mage'), {});
    const [king, ball] = [foe(b), foe(b, 1)];
    const alone = { ...v, b: { ...v.b, boss: 'housesnake' as const } };
    expect(blowWorth(v, ball, ball.hp * 2)).toBeGreaterThan(blowWorth(alone, ball, ball.hp * 2));
    expect(blowWorth(v, king, king.hp * 2)).toBeGreaterThan(0);
  });

  it('제 편을 물 수도 있는 눈먼 적에게서는 그만큼 덜 맞는다고 본다', () => {
    const hurts = (mobs: MobId[]): number => {
      const b = stage({ heroes: ['warrior'], mobs, level: 13 });
      calm(b);
      Object.assign(foe(b), { atk: 100, plan: { kind: 'attack' }, stance: 'normal' });
      return incoming(look(b, hero(b, 'warrior'), {}), 'warrior');
    };
    expect(hurts(['cavefish', 'newt']) / hurts(['cavefish'])).toBeCloseTo(0.5);
  });

  it('여러 발로 차는 적은 발마다 되받아친다', () => {
    const count = (mob: MobId): number => {
      const b = stage({ heroes: ['warrior'], mobs: [mob], level: 13 });
      calm(b);
      Object.assign(foe(b), { atk: 100, plan: { kind: 'attack' }, stance: 'normal' });
      return look(b, hero(b, 'warrior'), {}).threats.length;
    };
    expect([count('centling'), count('newt')]).toEqual([TRAITS.flurry.hits, 1]);
  });

  it('허물을 치우기로 한 사람보다 먼저 움직이면 왕을 겨누지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'taoist'], mobs: ['housesnake', 'slough'], boss: 'housesnake', level: 14 });
    calm(b);
    const [king, husk, w, t] = [foe(b), foe(b, 1), hero(b, 'warrior'), hero(b, 'taoist')];
    Object.assign(husk, { hp: 1, maxHp: 1 });
    Object.assign(t, { slots: ['curse'], spd: 1 });
    w.spd = 900;
    const given = { warrior: hit(husk) };
    const onKing = (stance: StanceId): boolean => meets(look(b, t, given), stance, { kind: 'skill', skill: 'curse', target: king.uid });
    expect(aimable(b, t, 'any')).toEqual([husk]);
    expect(STANCE_IDS.filter(onKing)).toEqual(['normal', 'assault', 'guard', 'counter']);
    w.spd = 1;
    t.spd = 900;
    expect(STANCE_IDS.filter(onKing)).toEqual(['guard', 'counter']);
    // 치우기로 한 사람이 없으면 어느 자세로도 닿지 않는다
    expect(STANCE_IDS.filter((stance) => meets(look(b, t, {}), stance, { kind: 'skill', skill: 'curse', target: king.uid }))).toEqual([]);
    for (let seed = 1; seed <= 20; seed++) {
      const c = structuredClone(b);
      const { taoist } = chooseOrders(c, [hero(c, 'taoist')], given);
      expect('target' in taoist!.cmd && taoist!.cmd.target === king.uid && !['guard', 'counter'].includes(taoist!.stance)).toBe(false);
    }
  });

  it('터뜨려서 잃을 체력까지 넣어, 남은 적에게 맞아 쓰러질 턴에는 가까이서 끝내지 않는다', () => {
    /** 다 죽어 가는 적과 멀쩡한 살모사가 똑같이 아프게 때리려 한다. 전사가 먼저 끝낼 수 있다 */
    const scene = (mob: MobId): Battle => {
      const b = stage({ heroes: ['warrior'], mobs: [mob, 'viper'], level: 14, more: { bag: NONE } });
      for (const u of foes(b)) Object.assign(u, { atk: foe(b, 1).atk, evade: 0, spd: 1, stance: 'normal', plan: { kind: 'attack' }, tell: null });
      foe(b).hp = 20;
      hero(b, 'warrior').slots = [];
      return b;
    };
    /** 살모사의 한 대는 버티지만, 터지고 나서 맞으면 버티지 못할 만큼만 남은 전사가 막지 않고 끝내려 하는지 */
    const finishes = (mob: MobId): boolean => {
      const b = scene(mob);
      const w = hero(b, 'warrior');
      const blow = look(b, w, {}).threats.find((t) => t.from === foe(b, 1).uid)!.amount;
      w.hp = Math.round(blow * 1.15);
      expect(w.hp - w.maxHp * TRAITS.burst.by).toBeLessThan(blow);
      const { stance, cmd } = chooseOrder(b, w);
      return cmd.kind === 'attack' && cmd.target === foe(b).uid && stance !== 'guard';
    };
    expect([finishes('millipede'), finishes('newt')]).toEqual([false, true]);
  });

  it('질긴 적에게서는 어느 자세로 빼앗아도 1이 남으므로, 맹공을 잡지 않는다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['roach'], level: 14 });
    const [u, r] = [foe(b), hero(b, 'rogue')];
    Object.assign(r, { slots: ['drain'], hp: Math.round(r.maxHp * 0.6) });
    u.hp = Math.round(u.maxHp * 0.3);
    const blow = ideaFor(b, 'rogue', (c) => c.kind === 'skill' && c.skill === 'drain').hits[0]!;
    expect([blow.n, blow.last]).toEqual([u.hp - 1, u.hp - 1]);
    expect(chooseOrder(b, r).stance).not.toBe('assault');
  });

  it('캄캄한 왕을 불로 비틀거리게 하는 몫은 불이 닿을 때도 어두워야 친다', () => {
    const dazes = (left: number, later: boolean): boolean => {
      const b = stage({ heroes: ['mage'], mobs: ['wellfrog'], boss: 'wellfrog', level: 23 });
      const u = foe(b);
      Object.assign(u, { form: 1, mem: { ...u.mem, gloom: 1, left } });
      const v = look(b, hero(b, 'mage'), {});
      return blowWorth(v, u, 100, { burns: true, later }) > blowWorth(v, u, 100, { later });
    };
    expect([dazes(1, false), dazes(0, false), dazes(1, true), dazes(0, true)]).toEqual([true, true, true, false]);
  });

  it('눈먼 적을 호령하면 제 편을 물려던 몫까지 나에게 온다고 본다', () => {
    const draws = (mobs: MobId[]): number => {
      const b = stage({ heroes: ['warrior'], mobs, level: 14 });
      calm(b);
      Object.assign(foe(b), { atk: 100, plan: { kind: 'attack' }, stance: 'normal' });
      hero(b, 'warrior').slots = ['roar'];
      return ideaFor(b, 'warrior', (c) => c.kind === 'skill' && c.skill === 'roar').draws;
    };
    // 나만 노리던 적이면 호령이 막아 주는 만큼 덜 맞는다. 반은 제 편을 물 적이면 그 반이 새로 온다
    const { takes } = STATUSES.taunt;
    const blow = -draws(['newt', 'newt']) / (1 - takes);
    expect(blow).toBeGreaterThan(0);
    expect(draws(['cavefish', 'newt'])).toBeCloseTo(blow * (takes - 0.5));
  });

  it('적이 움직이기 전에 숨을 턴에는 되받아칠 것을 바라지 않는다', () => {
    const stances = (mobs: MobId[]): Set<StanceId> => new Set(Array.from({ length: 12 }, (_, seed) => {
      const b = stage({ heroes: ['rogue'], mobs, level: 14, seed: seed + 1, more: { bag: NONE } });
      hero(b, 'rogue').slots = ['hide'];
      for (const u of foes(b)) Object.assign(u, { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      const o = chooseOrder(b, hero(b, 'rogue'));
      return skillOf(o) === 'hide' ? o.stance : 'normal';
    }));
    expect(stances(['newt', 'crayfish'])).not.toContain('counter');
  });
});

describe('여우굴 둘레의 적을 알고 친다', () => {
  const SEEDS = Array.from({ length: 20 }, (_, i) => i + 1);
  const ideaFor = (b: Battle, cls: ClassId, want: (o: Order['cmd']) => boolean) => ideasOf(look(b, hero(b, cls), {}), false).find((i) => want(i.cmd))!;
  /** 모두 보통 자세로 때리려는 적 */
  const plain = (b: Battle): Unit[] => foes(b).map((u) => Object.assign(u, { stance: 'normal' as const, plan: { kind: 'attack' as const }, tell: null, evade: 0 }));

  it('표적이 된 사람에게 모두가 달려든다고 본다', () => {
    const b = stage({ heroes: ['warrior', 'rogue', 'taoist'], mobs: ['oneeye', 'wolf', 'wolf'], boss: 'oneeye', level: 15 });
    plain(b);
    hero(b, 'taoist').status.marked = 1;
    expect(new Set(look(b, hero(b, 'warrior'), {}).threats.map((t) => t.to))).toEqual(new Set(['taoist']));
    // 호령한 사람이 있으면 그쪽이 먼저다
    hero(b, 'warrior').status.taunt = 1;
    expect(new Set(look(b, hero(b, 'taoist'), {}).threats.map((t) => t.to))).toEqual(new Set(['warrior']));
  });

  it('뚫는 적 앞에서는 막아도 소용없으므로 수비하지 않는다', () => {
    const guards = (mob: MobId): number => SEEDS.filter((seed) => {
      const b = stage({ heroes: ['warrior'], mobs: [mob], level: 16, seed, more: { bag: NONE } });
      const [w, [f]] = [hero(b, 'warrior'), plain(b) as [Unit]];
      Object.assign(f, { atk: 300, spd: 999, hp: 99_999, maxHp: 99_999 });
      w.slots = [];
      w.hp = Math.round(look(b, w, {}).threats[0]!.blow * 1.1);
      return chooseOrder(b, w).stance === 'guard';
    }).length;
    expect(guards('piglet')).toBe(SEEDS.length);
    expect(guards('nutweevil')).toBe(0);
  });

  it('가시가 돋은 적과 옻나무를 가까이서 치는 것을 낮게 친다', () => {
    const w = (mob: MobId, set: (u: Unit) => void = () => {}): { near: number; far: number; gain: number } => {
      const b = stage({ heroes: ['warrior'], mobs: [mob], level: 17 });
      const u = hero(b, 'warrior');
      set(u);
      const [v, f] = [look(b, u, {}), foe(b)];
      return { near: blowWorth(v, f, f.hp / 2, { near: true }), far: blowWorth(v, f, f.hp / 2), gain: ideaFor(b, 'warrior', (c) => c.kind === 'attack').gain };
    };
    const [burr, clad] = [w('burr'), w('burr', (u) => (u.status.vajra = 2))];
    expect(burr.near).toBeLessThan(burr.far);
    expect(clad.near).toBe(clad.far);
    // 이미 쇠약하면 옻이 더 오르지 않는다
    expect(w('nettle').gain).toBeLessThan(w('nettle', (u) => (u.status.curse = 4)).gain);
  });

  it('산삼 잎은 진짜만 건드린다', () => {
    for (const seed of SEEDS) {
      const b = stage({ heroes: ['warrior', 'rogue', 'mage'], mobs: ['oldginseng', 'sprout', 'sprout', 'sprout'], boss: 'oldginseng', level: 18, seed, more: { bag: NONE } });
      const [king, ...leaves] = foes(b) as [Unit, ...Unit[]];
      Object.assign(king, { form: 1, status: { under: 3 }, plan: { kind: 'idle' } });
      const real = leaves[seed % 3]!;
      real.mem.real = 1;
      const orders = chooseOrders(b, living(b, 'ally'));
      const touched = Object.values(orders).map(aims).filter((uid) => leaves.some((x) => x.uid === uid));
      expect(touched, `씨앗 ${seed}`).toContain(real.uid);
      // 앞사람이 뽑은 뒤에는 잎이 남아 있지 않으므로 다른 잎을 겨누는 사람이 없다
      expect(new Set(touched)).toEqual(new Set([real.uid]));
    }
  });

  it('삼 형제는 고르게 깎고, 나머지가 멀쩡하면 하나만 끝내는 것을 값지게 보지 않는다', () => {
    const brothers = (...left: number[]): Battle => {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['nutbros', 'nut2', 'nut3'], boss: 'nutbros', level: 17, more: { bag: NONE } });
      plain(b).forEach((u, i) => Object.assign(u, { form: i === 0 ? 1 : 0, hp: Math.round(u.maxHp * left[i]!), mem: {}, row: 0 }));
      return b;
    };
    const worth = (b: Battle, i: number): number => blowWorth(look(b, hero(b, 'warrior'), {}), foe(b, i), 1000);
    const uneven = brothers(0.9, 0.3, 0.9);
    expect(worth(uneven, 2)).toBeGreaterThan(worth(uneven, 1));
    const kill = (b: Battle): number => blowWorth(look(b, hero(b, 'warrior'), {}), foe(b, 1), foe(b, 1).hp * 2);
    const fresh = brothers(1, 0.2, 1);
    const last = brothers(1, 0.2, 1);
    for (const i of [0, 2]) Object.assign(foe(last, i), { hp: 1, status: { sprawled: 2 } });
    expect(kill(last)).toBeGreaterThan(kill(fresh) + 1);
  });

  it('감긴 사람이 있으면 실뭉치부터 깨뜨린다', () => {
    // 실뭉치가 얼마나 빨리 깨지는지에 따라 달라지므로, 그곳까지 온 일행답게 장비를 갖추고 잰다
    const goes = (cls: ClassId | null): number => SEEDS.filter((seed) => {
      const run = outfit(squad('warrior', 16, seed), 2);
      const b = openBattle(run, place(run, ['weaver', 'bobbin']), false);
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack' }, tell: null });
      const who = living(b, 'ally').find((u) => u.cls === cls);
      if (who) who.status.wrapped = 3;
      const orders = chooseOrders(b, living(b, 'ally').filter((u) => u !== who));
      // 둘이 달려들거나, 한 사람이 거의 다 깨뜨린다
      const blows = living(b, 'ally').filter((u) => orders[u.uid] && aims(orders[u.uid]!) === foe(b, 1).uid).map((u) => forecast(b, u, orders[u.uid]!) ?? 0);
      return blows.length >= 2 || sum(blows) >= foe(b, 1).hp * 0.8;
    }).length;
    for (const cls of ['rogue', 'mage', 'taoist'] as const) expect(goes(cls), cls).toBeGreaterThanOrEqual(SEEDS.length * 0.7);
  });

  it('꽃봉오리는 피어서 벌일 일만큼 꺾는 것을 더 친다', () => {
    const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: ['flowerstag', 'goldbud', 'redbud', 'whitebud'], boss: 'flowerstag', level: 15 });
    const [king, ...buds] = foes(b) as [Unit, ...Unit[]];
    // 흰 꽃이 고칠 것이 있다
    king.hp = Math.round(king.maxHp / 2);
    const v = look(b, hero(b, 'mage'), {});
    for (const u of buds) {
      const idle: Unit = { ...u, mob: 'spiderling', atk: 0 };
      expect(blowWorth(v, u, u.hp * 2), u.name).toBeGreaterThan(blowWorth(v, idle, u.hp * 2));
    }
  });

  it('얼리면 피지 못하는 것을 알고, 꽃봉오리를 얼리는 것을 더 친다', () => {
    const hurry = (mob: MobId): number => {
      const b = stage({ heroes: ['mage'], mobs: ['flowerstag', mob], boss: 'flowerstag', level: 16 });
      hero(b, 'mage').slots = ['frost'];
      const f = foe(b, 1);
      Object.assign(f, { atk: 100, stance: 'normal', plan: { kind: 'idle' }, tell: null });
      return ideaFor(b, 'mage', (c) => c.kind === 'skill' && c.target === f.uid).haste.filter((h) => h.than.uid === f.uid).reduce((n, h) => n + h.worth, 0);
    };
    expect(hurry('goldbud')).toBeGreaterThan(hurry('sprout'));
  });

  it('산삼을 들고 달아날 동자삼을, 다른 것이 같은 적보다 먼저 잡는다', () => {
    /** 똑같은 둘 가운데 뒤에 적힌 것을 겨눈 수. 값어치가 같으면 앞에 적힌 것을 겨눈다 */
    const second = (mobs: MobId[]): number => SEEDS.filter((seed) => {
      const b = stage({ heroes: ['warrior'], mobs, level: 18, seed, more: { bag: NONE } });
      for (const u of plain(b)) Object.assign(u, { hp: 40, maxHp: 4000, atk: 100, def: 0, row: 0, spd: 1, plan: { kind: 'idle' } });
      // 잘 듣는 성질이 달라 갈리지 않게 칼로만 친다
      hero(b, 'warrior').slots = [];
      return aims(chooseOrder(b, hero(b, 'warrior'))) === foe(b, 1).uid;
    }).length;
    expect([second(['goat', 'goat']), second(['goat', 'rootling'])]).toEqual([0, SEEDS.length]);
  });

  it('홀린 사람을 삼키려고 기다리는 왕보다 먼저 정신을 차리게 한다', () => {
    let woke = 0;
    for (const seed of SEEDS) {
      const b = stage({ heroes: ['taoist', 'warrior', 'mage'], mobs: ['flytrap'], boss: 'flytrap', level: 17, seed, more: { bag: NONE } });
      const mage = hero(b, 'mage');
      mage.status.charm = 3;
      Object.assign(foe(b), { stance: 'normal', plan: { kind: 'skill', skill: 'gobble', target: mage.uid }, tell: { text: '제 발로 들어온다', tone: 'warn', target: mage.uid } });
      hero(b, 'taoist').slots = ['purify', 'heal', 'curse'];
      const orders = chooseOrders(b, living(b, 'ally').filter((u) => !has(u, 'charm')));
      if (skillOf(orders.taoist!) !== 'purify') continue;
      const ev = resolveRound(b, { ...orders, mage: does({ kind: 'rest' }) });
      if (!has(mage, 'gulped') && all(ev, 'log').some((e) => e.text.includes('정신을 차리고'))) woke += 1;
    }
    expect(woke).toBeGreaterThanOrEqual(SEEDS.length * 0.8);
  });

  it('날쌘 적이 피할 한 대에 큰 기술을 쓰지 않는다', () => {
    const big = (tired: boolean): number => SEEDS.filter((seed) => {
      const b = stage({ heroes: ['mage'], mobs: ['roe'], level: 16, seed, more: { bag: NONE } });
      const [f] = plain(b) as [Unit];
      if (tired) f.mem.slipped = b.round;
      expect(slips(b, f)).toBe(!tired);
      Object.assign(f, { hp: 99_999, maxHp: 99_999, atk: 1 });
      hero(b, 'mage').slots = ['frost', 'fire'];
      return skillOf(chooseOrder(b, hero(b, 'mage'))) === 'frost';
    }).length;
    expect(big(false)).toBe(0);
    expect(big(true)).toBeGreaterThan(SEEDS.length / 2);
    /** 잔불로 이 적을 칠 때 피해 말고 얻는 것 */
    const burns = (tired: boolean): number => {
      const b = stage({ heroes: ['mage'], mobs: ['roe'], level: 20 });
      hero(b, 'mage').slots = ['ember'];
      if (tired) foe(b).mem.slipped = b.round;
      return ideaFor(b, 'mage', (c) => c.kind === 'skill').gain;
    };
    // 피한 적에게는 불도 붙지 않는다
    expect(burns(false)).toBeLessThan(burns(true));
  });

  it('몸을 숨기려는 적은 그보다 먼저 움직일 수 있을 때만 노린다', () => {
    /** 이번 턴에 숨을 적을 겨눈 씨앗의 수. early면 적이 누구보다 먼저 움직인다 */
    const aimed = (cls: ClassId, slots: SkillId[], mob: MobId, skill: MobSkillId, early: boolean): number => SEEDS.filter((seed) => {
      const b = stage({ heroes: [cls], mobs: [mob], boss: mob === 'eagle' ? mob : undefined, level: 20, seed, more: { bag: NONE } });
      const u = hero(b, cls);
      Object.assign(foe(b), { evade: 0, stance: early ? 'first' : 'normal', spd: early ? 999 : 1, plan: { kind: 'skill', skill }, tell: { text: '숨으려 한다', tone: 'info' } });
      u.slots = slots;
      return aims(chooseOrder(b, u)) === foe(b).uid;
    }).length;
    const [NEVER, ALWAYS] = [0, SEEDS.length];
    // 날아오른 적에게는 칼이 닿지 않고, 멀리서 치는 것은 닿는다
    expect([true, false].map((early) => aimed('rogue', [], 'eagle', 'takeoff', early))).toEqual([NEVER, ALWAYS]);
    expect([true, false].map((early) => aimed('mage', ['fire'], 'eagle', 'takeoff', early))).toEqual([ALWAYS, ALWAYS]);
    // 땅속으로 들어가면 멀리서 치는 것도, 피해 없이 묶기만 하는 것도 닿지 않는다
    expect([true, false].map((early) => aimed('mage', ['fire'], 'trapdoor', 'burrow', early))).toEqual([NEVER, ALWAYS]);
    expect([true, false].map((early) => aimed('mage', ['shock'], 'trapdoor', 'burrow', early))).toEqual([NEVER, ALWAYS]);
  });

  it('남이 명령을 고친 뒤에도 저마다 겨눈 적에게 닿는다', () => {
    const wasted: string[] = [];
    for (const [den, cls, seed] of [['cliffnest', 'warrior', 1], ['cliffnest', 'rogue', 7], ['cliffnest', 'mage', 7], ['cliffnest', 'taoist', 7], ['ginsengvale', 'warrior', 1], ['ginsengvale', 'mage', 1]] as [DenId, ClassId, number][]) {
      const { king, advise } = denOf(den);
      const run = outfit(squad(cls, advise + 1, seed), 2);
      const b = openBattle(run, place(run, [king, ...escortOf(king)]), false);
      while (!b.over && b.round < 40) {
        const team = living(b, 'ally');
        const orders = chooseOrders(b, team, {}, team[0]!);
        for (const u of team) {
          const { [u.uid]: mine, ...rest } = orders;
          if (!meets(look(b, u, rest), mine!.stance, mine!.cmd)) wasted.push(`${den} ${cls} ${b.round}턴 ${u.name}: 차례가 어긋남`);
        }
        const ev = resolveRound(b, orders);
        for (const e of all(ev, 'log')) if (e.text.endsWith('닿는 적이 없다')) wasted.push(`${den} ${cls} ${b.round}턴 ${e.text}`);
      }
    }
    expect(wasted).toEqual([]);
  });

  it('왕이 지키는 알은 깨뜨리면 왕이 성을 내므로 낮게 친다', () => {
    const kill = (angry: boolean): number => {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['eagle', 'nestegg', 'nestegg'], boss: 'eagle', level: 17 });
      if (angry) foe(b).status.rage = Infinity;
      const v = look(b, hero(b, 'mage'), {});
      return blowWorth(v, foe(b, 1), foe(b, 1).hp * 2);
    };
    expect(kill(false)).toBeLessThan(kill(true));
  });

  it('노리개로 곁의 사람까지 고칠 몫을 친다', () => {
    const gain = (charm: CharmId | null, hurt: boolean): number => {
      const b = stage({ heroes: ['taoist', 'warrior', 'rogue'], mobs: ['goat'], level: 17 });
      const t = hero(b, 'taoist');
      Object.assign(t, { charm, slots: ['heal'] });
      hero(b, 'warrior').hp = 100;
      if (hurt) hero(b, 'rogue').hp = 100;
      return ideaFor(b, 'taoist', (c) => c.kind === 'skill' && c.target === 'warrior').gain;
    };
    expect(gain('blossom', true)).toBeGreaterThan(gain(null, true));
    expect(gain('blossom', false)).toBeCloseTo(gain(null, false));
  });
});

it('어느 왕 앞에서도 손을 놓지 않는다', () => {
  // 왕의 규칙이 때리는 것에 벌을 주어도, 때리지 않으면 이기지 못한다
  const slack = KING_IDS.map((king) => {
    const run = outfit(squad('warrior', MOBS[king].level, 1), 2);
    const b = openBattle(run, place(run, [king, ...escortOf(king)]), false);
    let dealt = 0;
    for (let i = 0; i < 8 && !b.over; i++) {
      const [list, whole] = [living(b, 'enemy'), foe(b).maxHp];
      const ev = resolveRound(b, chooseOrders(b, living(b, 'ally')));
      dealt += sum(list.flatMap((u) => damage(ev, u))) / whole / 8;
      for (const x of b.units) if (x.hp > 0) Object.assign(x, { hp: x.maxHp, mp: x.maxMp });
    }
    return [king, dealt] as const;
  }).filter(([, dealt]) => dealt * DIFFICULTIES.normal.hp < 0.02);
  expect(slack).toEqual([]);
});

describe('체력을 걸 때는 다음 턴까지 본다', () => {
  /** 여왕벌이 새끼를 부르는 턴. 지금은 아무도 맞지 않지만 다음 턴에는 셋이 한꺼번에 덤빈다. left는 여왕벌의 남은 체력이다 */
  const calling = (left: number, seed: number): Battle => {
    const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['beequeen'], level: 9, seed, boss: 'beequeen', more: { bag: NONE } });
    const q = foe(b);
    Object.assign(q, { hp: Math.round(q.maxHp * left), stance: 'normal', plan: { kind: 'skill', skill: 'callbee' }, tell: { text: '새끼를 부르려 한다', tone: 'info' } });
    hero(b, 'warrior').slots = ['last'];
    return b;
  };
  /** 전사가 무엇을 하는지. free면 도사가 아직 고르지 않았고, 아니면 이미 쉬기로 했다 */
  const picksOf = (left: number, free: boolean): (SkillId | null)[] => {
    const picks = Array.from({ length: 20 }, (_, seed) => {
      const b = calling(left, seed + 1);
      const w = hero(b, 'warrior');
      return skillOf((free ? chooseOrders(b, [w, hero(b, 'taoist')]) : chooseOrders(b, [w], { taoist: does({ kind: 'rest' }) })).warrior!);
    });
    return [...new Set(picks)];
  };

  it('부르려는 새끼가 다음 턴에 때릴 것까지 넣어, 고쳐 줄 사람이 없으면 모두 걸지 않는다', () => {
    expect(picksOf(0.6, false)).toEqual([null]);
  });

  it('나 다음에 고쳐 줄 사람이 남아 있으면 건다', () => {
    expect(picksOf(0.6, true)).toEqual(['last']);
  });

  it('그 자리에서 끝낼 수 있으면 다음 턴은 오지 않는다', () => {
    expect(picksOf(0.12, false)).toEqual(['last']);
  });

  it('새끼를 부르는 주인과 왕은 이번 턴에 부를 것을 알려 준다', () => {
    const b = calling(1, 1);
    expect(bringsOf(foe(b))).toEqual(['bee', 'grub']);
    foe(b).plan = { kind: 'attack' };
    expect(bringsOf(foe(b))).toEqual([]);
    for (const [boss, skill, young] of [['gumiho', 'callfox', ['fox', 'firefox']], ['dokkaebi', 'calldokbul', ['dokbul', 'dokbul']]] as const) {
      const b = stage({ heroes: ['warrior'], mobs: [boss], boss });
      foe(b).plan = { kind: 'skill', skill };
      expect(bringsOf(foe(b))).toEqual(young);
    }
  });
});
