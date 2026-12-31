import { describe, expect, it } from 'vitest';
import { chooseOrders, dealOf, followOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { courtWorth } from '../src/core/ai/kings';
import { look } from '../src/core/ai/view';
import { giftWorth } from '../src/core/ai/tricks';
import { deafened, forecast, has, living, speakerOf } from '../src/core/battle';
import type { Battle, ClassId, Command, DenMob, KingId, Order, StanceId, Unit } from '../src/core/types';
import { ARTS } from '../src/data/classes';
import { advice, outcome, poseRole, readNature, rolesOf } from '../src/ui/advice';
import { STANCES, STANCE_IDS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { PARTY, all, cast, court, damage, does, foe, foes, frail, hardy, hero, hit, marks, near, plan, prey, quick, rule, said, stage, still, sum, tough, turn } from './kit';

// 마지막 네 마당의 규칙이 합격기, 굳음, 먼저 쓰는 기술, 기운과 맞물리는 자리

type Orders = Partial<Record<ClassId, Order>>;
const MIGHTY = 10_000;
const meet = (king: KingId, heroes: ClassId[] = PARTY): Battle => {
  const b = hardy(court(king, heroes, { alone: true }));
  heroes.forEach((c, i) => (hero(b, c).spd = 40 - i));
  return b;
};
const yard = (mobs: DenMob[], heroes: ClassId[] = PARTY, flags: string[] = []): Battle => hardy(tough(stage({ heroes, mobs, more: { flags } })));
/** 적힌 차례대로 움직이게 빠르기를 벌려 둔다 */
const queue = (...units: Unit[]): void => units.forEach((u, i) => Object.assign(u, { spd: Math.round(4_000 / 2 ** i) }));
const rest = (s: StanceId = 'normal'): Order => does({ kind: 'rest' }, s);
const combo = (id: Extract<Command, { kind: 'combo' }>['combo'], mate: ClassId, target: string, s: StanceId = 'normal'): Order => does({ kind: 'combo', combo: id, mate, target }, s);

describe('토끼의 박자와 합격기', () => {
  const d = rule('moonhare', 'beat');
  /** 이 박자를 부른 것으로 친다. 쿵이면 참이다 */
  const score = (b: Battle, beats: boolean[]): Unit => {
    const u = foe(b);
    Object.assign(u.mem, { score: beats.reduce((n, hits, i) => n | (hits ? 1 << i : 0), 0), beats: beats.length, beatAt: b.round });
    return u;
  };
  /** 넷째 박자까지 부르고 셋째로 나선 도적이 준 피해. 앞의 두 박자를 합격기 하나가 맡는다 */
  const third = (beats: boolean[]): number => {
    const b = meet('moonhare');
    const u = score(b, beats);
    b.momentum = 100;
    return sum(damage(turn(b, { warrior: combo('bulwark', 'taoist', u.uid), rogue: hit(u), mage: rest() }), u));
  };
  it('치지 않는 합격기가 떡 둘을 맡으면, 짝이 맡은 떡의 힘이 그다음 쿵에 실린다', () => {
    const [full, bare] = [third([false, false, true, true]), third([true, true, true, true])];
    expect(near(full / bare, d.lifts, 0.12)).toBe(true);
  });
  it('치는 합격기가 떡과 쿵을 맡으면 떡은 틀린 것이라 힘이 실리지 않는다', () => {
    const b = meet('moonhare');
    const u = score(b, [false, true, true, true]);
    b.momentum = 100;
    expect(said(turn(b, { warrior: combo('flamesword', 'mage', u.uid), rogue: hit(u), taoist: rest() }))).not.toContain('다음 쿵에 힘이 실린다');
  });
});

describe('호랑이가 덮칠 사람', () => {
  /** 떡이 모자란 턴에 도사가 내다본, 호랑이가 사람마다 때릴 확률 */
  const odds = (set: (b: Battle, u: Unit) => Orders): Record<string, number> => {
    const b = meet('tolltiger');
    const u = foe(b);
    Object.assign(u.mem, { pawed: PARTY.indexOf('taoist') + 1, own: 0, calls: 1, callAt: b.round });
    u.plan = { kind: 'attack', target: 'taoist' };
    u.tell = { text: '떡 한 개!', tone: 'warn', target: 'taoist' };
    const given = set(b, u);
    const v = look(b, hero(b, 'taoist'), given as Record<string, Order>);
    return Object.fromEntries(PARTY.map((c) => [c, sum(v.threats.filter((t) => t.to === c && t.from === u.uid).map((t) => t.odds * t.lands))]));
  };
  it('굳히기로 했으면 덮치지 않는다', () => {
    const got = odds((b, u) => {
      const m = hero(b, 'mage');
      return { warrior: hit(u), rogue: hit(u), mage: cast(m, 'shock', u, 1, 'first') };
    });
    expect(sum(Object.values(got))).toBeLessThan(0.05);
  });
  it('짚인 사람이 숨었으면 나머지를 덮친다', () => {
    const got = odds((b, u) => {
      hero(b, 'taoist').status.hide = 2;
      return { warrior: hit(u), rogue: hit(u), mage: hit(u) };
    });
    expect(got.taoist).toBe(0);
    for (const c of ['warrior', 'rogue', 'mage'] as const) expect(got[c], c).toBeGreaterThan(0.2);
  });
  it('호령한 사람이 있으면 그 사람을 덮친다', () => {
    const got = odds((b, u) => {
      hero(b, 'warrior').status.taunt = 2;
      return { warrior: hit(u), rogue: hit(u), mage: hit(u) };
    });
    expect([got.taoist, got.rogue, got.mage]).toEqual([0, 0, 0]);
    expect(got.warrior).toBeGreaterThan(0.8);
  });
});

describe('소의 대답과 굳음', () => {
  const pose = (u: Unit): StanceId => STANCE_IDS[u.mem.ask!]!;
  it('들이받은 뒤에 굳으면 그 대답은 끝난 것이라, 같은 사람을 또 받지 않는다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const ask = pose(u);
    turn(b, { warrior: rest(ask) });
    // 소가 먼저 움직이고, 그 뒤에 주술사가 굳힌다
    u.spd = 9_999;
    const ev = turn(b, { warrior: rest(ask), mage: cast(hero(b, 'mage'), 'shock', u) });
    expect(prey(ev, u)).toContain('warrior');
    expect([u.mem.gauge, u.mem.heard === 1]).toEqual([1, false]);
  });
  it('들이받기 전에 굳으면 듣던 말이 다음 턴으로 넘어간다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const ask = pose(u);
    turn(b, { warrior: rest(ask) });
    u.spd = 1;
    turn(b, { warrior: rest(ask), mage: cast(hero(b, 'mage'), 'shock', u, 1, 'first') });
    expect([u.mem.gauge, u.mem.heard]).toEqual([0, 1]);
  });
  it('다른 사람이 대신 받혀도, 말을 건 사람이 그대로 서 있으면 한 마디다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const ask = pose(u);
    turn(b, { rogue: rest(ask) });
    hero(b, 'warrior').status.taunt = 3;
    const ev = turn(b, { rogue: rest(ask) });
    expect([prey(ev, u), u.mem.gauge]).toEqual([['warrior'], 1]);
  });
  it('합격기로 먼저 나선 짝의 말을 나중에 나선 사람보다 먼저 듣는다', () => {
    const b = meet('deafox');
    const u = foe(b);
    const ask = pose(u);
    b.momentum = 100;
    turn(b, { warrior: combo('bulwark', 'taoist', 'warrior'), taoist: rest(ask), rogue: rest(ask) });
    expect(u.mem.heard).toBe(PARTY.indexOf('taoist') + 1);
  });
});

describe('쥐와 앞뒤', () => {
  const d = rule('dashrat', 'race');
  it('한 바퀴 도는 턴은 앞의 걸음과 상관없이 내달리고, 그다음에는 숨을 고른다', () => {
    const b = meet('dashrat');
    const u = foe(b);
    Object.assign(u.mem, { gauge: d.far - 1, sprint: 1, strides: 2 });
    turn(b, Object.fromEntries(PARTY.map((c) => [c, rest('guard')])));
    expect([plan(u), u.mem.sprint]).toEqual([d.laps, 1]);
    turn(b, Object.fromEntries(PARTY.map((c) => [c, rest('guard')])));
    expect(u.mem.sprint).toBe(0);
  });
  it('혼자 남으면 뒤로 빠지는 턴에는 벌어지지 않아, 번갈아 달리면 따라잡는다', () => {
    const b = meet('dashrat', ['warrior']);
    const u = foe(b);
    const seen: number[] = [];
    for (let i = 0; i < d.starts * 2 && !u.mem.down; i++) {
      const pass = hero(b, 'warrior').mem.fore !== 1;
      turn(b, { warrior: rest(pass ? (u.mem.sprint ? 'first' : 'normal') : u.mem.sprint ? 'normal' : 'guard') });
      seen.push(u.mem.gauge!);
    }
    expect([seen, u.mem.down! > 0]).toEqual([[2, 2, 1, 1, 0], true]);
  });
  it('혼자서 뒤에만 있으면 벌어진다', () => {
    const b = meet('dashrat', ['warrior']);
    turn(b, { warrior: rest('guard') });
    expect(foe(b).mem.gauge).toBe(d.starts + 1);
  });
});

describe('썩은 줄을 한 번에 끊을 때', () => {
  const rot = (b: Battle): [Unit, Unit] => {
    const [x, rope] = [foes(b).find((u) => u.mob === 'ricelog')!, foes(b).find((u) => u.mob === 'skyrope')!];
    for (let i = 0; i < 4 && (rope.form !== 1 || !x.mem.hung); i++) still(b);
    return [x, rope];
  };
  it('줄이 그 한 번에 쓰러져도 매달린 것이 떨어져 다치고 무너진다', () => {
    const b = yard(['ricelog', 'skyrope'], ['mage']);
    const [x, rope] = rot(b);
    frail(rope);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', rope) });
    expect([rope.hp, sum(damage(ev, x))]).toEqual([0, Math.round(x.maxHp * TRAITS.hoist.by)]);
    expect(marks(ev, 'broken')).toContain(x.uid);
  });
  it('튼튼한 줄이 쓰러지면 다치지 않고 내려온다', () => {
    const b = yard(['ricelog', 'skyrope'], ['mage']);
    const [x, rope] = rot(b);
    still(b);
    expect([rope.form, x.mem.hung !== undefined]).toEqual([0, true]);
    frail(rope);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', rope) });
    expect([rope.hp, sum(damage(ev, x)), x.mem.hung]).toEqual([0, 0, undefined]);
  });
});

describe('한 박자 먼저와 되받아치기', () => {
  /** 도사가 쉰 뒤에 전사가 되받아친 피해와, 그다음 주술사가 친 피해 */
  const blows = (flags: string[]): [number, number] => {
    const b = yard(['calf'], ['warrior', 'mage', 'taoist'], flags);
    const u = foe(b);
    for (const c of ['warrior', 'mage', 'taoist'] as const) hero(b, c).atk = MIGHTY;
    queue(hero(b, 'taoist'), hero(b, 'warrior'), u, hero(b, 'mage'));
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    const ev = turn(b, { taoist: rest('normal'), warrior: hit(u, 'counter'), mage: hit(u) });
    const back = all(ev, 'melee').findIndex((e) => e.counter);
    const list = damage(ev, u);
    expect([back >= 0, list.length]).toEqual([true, 2]);
    return [list[0]!, list[1]!];
  };
  it('되받아친 것에는 실리지 않고, 바로 다음에 나서서 친 사람에게만 실린다', () => {
    const [bare, lit] = [blows([]), blows(['spirit:offbeat', 'heed:offbeat'])];
    expect(near(lit[0] / bare[0], 1, 0.08)).toBe(true);
    expect(near(lit[1] / bare[1], 1 + ARTS.offbeat.by, 0.08)).toBe(true);
  });
});

describe('모두를 때리는 기술과 호랑나비', () => {
  for (const mobs of [['ricelog', 'swallowtail'], ['swallowtail', 'ricelog']] as DenMob[][]) {
    it(`${mobs[0]}이 앞에 서도 나비는 다치지 않고, 혼자 남으면 돌아온다`, () => {
      const b = yard(mobs, ['mage']);
      const [log, fly] = [foes(b).find((u) => u.mob === 'ricelog')!, foes(b).find((u) => u.mob === 'swallowtail')!];
      frail(log);
      const order = cast(hero(b, 'mage'), 'thunder', undefined, 1, 'first');
      const want = forecast(b, hero(b, 'mage'), { ...order, cmd: { ...order.cmd, target: fly.uid } as Command });
      const ev = still(b, { mage: order });
      expect([log.hp, sum(damage(ev, fly)), want ?? 0]).toEqual([0, 0, 0]);
      expect(fly.status.under ?? 0).toBe(0);
    });
  }
});

describe('소쿠리와 기술을 돌려주는 노리개', () => {
  it('노리개가 돌려준 기술은 소쿠리에서도 풀려, 새로 쓴 것의 기다림이 다시 준다', () => {
    const b = yard(['wicker', 'calf'], ['mage']);
    const m = hero(b, 'mage');
    m.charm = 'patchnote';
    m.slots = ['frost'];
    still(b, { mage: cast(m, 'frost', foe(b)) });
    for (let i = 0; i < 8 && Object.keys(m.cooldown).length > 0; i++) still(b);
    expect(m.cooldown.frost).toBeUndefined();
    still(b, { mage: cast(m, 'frost', foe(b, 1)) });
    const left = m.cooldown.frost!;
    still(b);
    expect([left > 1, m.cooldown.frost ?? 0]).toEqual([true, left - 1]);
  });
});

describe('워낭이 깨우는 졸음', () => {
  it('울리면 그 턴에 졸던 사람이 잠들지 않는다', () => {
    const b = yard(['calf', 'cowbell', 'primer'], ['mage', 'taoist']);
    const bell = foe(b, 1);
    turn(b);
    expect(hero(b, 'taoist').status.drowsy).toBeGreaterThan(0);
    // 천자문이 다시 졸리게 해도, 이번 턴에는 잠들지 않는다
    turn(b, { mage: cast(hero(b, 'mage'), 'fire', bell, 1, 'first'), taoist: rest() });
    expect([hero(b, 'taoist').status.stun ?? 0, (hero(b, 'taoist').status.drowsy ?? 0) > 0]).toEqual([0, true]);
  });
  it('몰려올 적이 없어도 졸음은 달아난다', () => {
    const b = yard(['cowbell'], ['mage', 'taoist']);
    hero(b, 'taoist').status.drowsy = 2;
    turn(b, { mage: hit(foe(b), 'first'), taoist: rest() });
    expect([hero(b, 'taoist').status.drowsy ?? 0, hero(b, 'taoist').status.stun ?? 0]).toEqual([0, 0]);
  });
});

describe('되새김으로 깨진 토기', () => {
  it('직접 때려 깨뜨린 것이 아니라 아무도 조각을 줍지 않는다', () => {
    const b = yard(['claypot', 'crescent'], ['mage'], ['spirit:cudchew', 'heed:cudchew']);
    const [pot, m] = [foe(b), hero(b, 'mage')];
    still(b, { mage: cast(m, 'fire', pot) });
    frail(pot);
    still(b, { mage: rest() });
    expect([pot.hp, m.status.stun ?? 0]).toEqual([0, 0]);
    expect(TRAITS.shards.desc).toContain('직접 때려');
  });
});

describe('마지막 네 신이 준 기운', () => {
  const gifted = (id: string, mobs: DenMob[], heroes: ClassId[]): Battle => yard(mobs, heroes, [`spirit:${id}`, `heed:${id}`]);
  it('잊지 않는 눈은 지난 턴에 나를 때린 적에게만 실리고, 한 턴이 지나면 잊는다', () => {
    /** 송아지가 who를 때린 뒤 late턴을 더 보내고 전사가 치는 피해 */
    const at = (id: string, who: ClassId, late: number): number => {
      const b = gifted(id, ['calf'], ['warrior', 'rogue']);
      const u = foe(b);
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack', target: who } });
      turn(b);
      for (let i = 0; i < late; i++) still(b);
      return sum(damage(still(b, { warrior: hit(u) }), u));
    };
    const gain = (who: ClassId, late: number): number => at('longeye', who, late) / at('gallop', who, late);
    expect(near(gain('warrior', 0), 1 + ARTS.longeye.by, 0.08)).toBe(true);
    expect([gain('rogue', 0), gain('warrior', 1)].every((n) => near(n, 1, 0.08))).toBe(true);
  });
  it('빼먹은 셋은 선공으로 때린 턴에만 한 턴을 더 줄인다', () => {
    const left = (order: (u: Unit) => Order): number => {
      const b = gifted('skipthree', ['calf'], ['rogue']);
      const r = hero(b, 'rogue');
      r.cooldown = { smoke: 4 };
      still(b, { rogue: order(foe(b)) });
      return r.cooldown.smoke!;
    };
    expect([left((u) => hit(u, 'first')), left((u) => hit(u)), left(() => rest('first'))]).toEqual([3 - ARTS.skipthree.by, 3, 3]);
  });
  it('빼먹은 셋은 선공으로 칠 때만 더 아프게 하고, 합격기와 다른 자세에는 실리지 않는다', () => {
    const lift = (order: (b: Battle, u: Unit) => Order): number => {
      const [mine, bare] = ['skipthree', 'mimicry'].map((id) => {
        const b = gifted(id, ['calf'], ['rogue', 'warrior']);
        b.momentum = 100;
        const o = order(b, foe(b));
        const told = forecast(b, hero(b, 'rogue'), o)!;
        const dealt = damage(still(b, { rogue: o }), foe(b))[0]!;
        expect(near(told, dealt, 0.08)).toBe(true);
        return dealt;
      });
      return mine! / bare!;
    };
    for (const s of STANCE_IDS.filter((x) => x !== 'counter')) {
      const want = s === 'first' ? 1 + ARTS.skipthree.firsts : 1;
      expect(lift((_, u) => hit(u, s)), s).toBeCloseTo(want, 2);
      expect(lift((b, u) => cast(hero(b, 'rogue'), 'vital', u, 1, s)), s).toBeCloseTo(want, 2);
    }
    expect(lift((_, u) => does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: u.uid }, 'first'))).toBeCloseTo(1, 2);
  });
  it('동료도 빼먹은 셋을 받으면 선공을 그만큼 더 세게 셈한다', () => {
    const rate = (id: string, s: StanceId, cmd?: Command): number => {
      const b = gifted(id, ['calf'], ['rogue', 'warrior']);
      return dealOf(look(b, hero(b, 'rogue'), {}), s, cmd ?? hit(foe(b)).cmd);
    };
    const both = (s: StanceId, cmd?: Command): number => rate('skipthree', s, cmd) / rate('mimicry', s, cmd);
    for (const s of STANCE_IDS) expect(both(s), s).toBeCloseTo(s === 'first' ? 1 + ARTS.skipthree.firsts : 1);
    expect(both('first', { kind: 'combo', combo: 'cross', mate: 'warrior', target: 'e1' })).toBeCloseTo(1);
  });
  it('되새김은 바로 다음 턴에 쉴 때만 듣고, 별똥별은 되새기지 않는다', () => {
    /** 때린 뒤 late턴을 딴 일로 보내고 쉴 때 더 들어가는 몫 */
    const chew = (late: number, skill: 'fire' | 'meteor' = 'fire'): number => {
      const b = gifted('cudchew', ['calf'], ['mage']);
      const [u, m] = [foe(b), hero(b, 'mage')];
      let n = sum(damage(still(b, { mage: cast(m, skill, u) }), u).slice(0, 1));
      if (skill === 'meteor') n = sum(damage(still(b, { mage: does({ kind: 'item', item: 'meat', target: 'mage' }) }), u));
      m.status = {};
      u.status = {};
      for (let i = 0; i < late; i++) still(b, { mage: does({ kind: 'item', item: 'meat', target: 'mage' }) });
      expect(n).toBeGreaterThan(0);
      return sum(damage(still(b), u)) / n;
    };
    expect(chew(0)).toBeCloseTo(ARTS.cudchew.by, 2);
    expect([chew(1), chew(0, 'meteor')]).toEqual([0, 0]);
  });
  it('한 박자 먼저는 치지 않았을 때만, 바로 다음 한 사람에게만 실린다', () => {
    const blows = (id: string, order: (u: Unit) => Order): number[] => {
      const b = gifted(id, ['calf'], ['taoist', 'warrior', 'rogue']);
      queue(hero(b, 'taoist'), hero(b, 'warrior'), hero(b, 'rogue'));
      const u = foe(b);
      return damage(still(b, { taoist: order(u), warrior: hit(u), rogue: hit(u) }), u).slice(-2);
    };
    const gains = (order: (u: Unit) => Order): number[] => ((lit, bare) => lit.map((n, i) => n / bare[i]!))(blows('offbeat', order), blows('fleece', order));
    const [[next, later], [struck]] = [gains(() => rest()), gains((u) => hit(u))];
    expect(near(next!, 1 + ARTS.offbeat.by, 0.05)).toBe(true);
    expect([later!, struck!].every((n) => near(n, 1, 0.05))).toBe(true);
  });
  it('도사가 치지 않는 합격기에 짝으로 나서도 박자를 넘긴다', () => {
    const blow = (id: string, lead: ClassId, mate: ClassId): number => {
      const b = gifted(id, ['calf'], ['warrior', 'mage', 'taoist']);
      b.momentum = 100;
      const u = foe(b);
      return sum(damage(still(b, { [lead]: combo('bulwark', mate, lead), mage: hit(u) }), u));
    };
    for (const [lead, mate] of [['taoist', 'warrior'], ['warrior', 'taoist']] as const) expect(near(blow('offbeat', lead, mate) / blow('fleece', lead, mate), 1 + ARTS.offbeat.by, 0.05), lead).toBe(true);
  });
});

describe('빼먹은 셋의 값', () => {
  const FLAGS = ['spirit:skipthree', 'heed:skipthree'];
  /** 선공으로 이 기술을 쓸 때, 기다림이 이만큼 남아 있으면 동료가 매기는 값 */
  const worth = (cooldown: Unit['cooldown'], want: 'attack' | 'backstab' = 'attack'): number => {
    const b = yard(['calf'], ['rogue', 'warrior'], FLAGS);
    const r = hero(b, 'rogue');
    r.cooldown = cooldown;
    const v = look(b, r, {});
    const idea = ideasOf(v, false).find((i) => (want === 'attack' ? i.cmd.kind === 'attack' : i.cmd.kind === 'skill' && i.cmd.skill === want))!;
    return giftWorth(v, idea, { stance: 'first', cmd: idea.cmd });
  };
  it('저절로 돌아올 기술은 세지 않고, 더 기다릴 기술만 센다', () => {
    expect(worth({ smoke: 1 })).toBe(worth({}));
    expect(worth({ smoke: 2 })).toBeGreaterThan(worth({}));
  });
  it('이번에 쓰는 기술의 기다림도 센다', () => {
    expect(worth({}, 'backstab')).toBeGreaterThan(worth({}));
  });
});

describe('명령판에 뜨는 글', () => {
  it('소쿠리에 여럿이 담기면 하나만 적고 나머지는 센다', () => {
    const b = yard(['wicker'], ['mage', 'warrior']);
    const m = hero(b, 'mage');
    m.slots = ['frost', 'thunder', 'shock'];
    still(b, { mage: cast(m, 'frost', foe(b)) });
    expect(readNature(b, foe(b))).toContain(`${m.name}의 서릿발을 담고 있다`);
    still(b, { mage: cast(m, 'thunder', foe(b)) });
    expect(readNature(b, foe(b))).toContain(`${m.name}의 서릿발 말고도 1개를 담고 있다`);
  });
  /** 이름판의 표시를 '번호+글:빛깔'로 적는다 */
  const plates = (b: Battle, by: ClassId, given: Orders, order: Order): Record<string, string> =>
    Object.fromEntries(Object.entries(rolesOf(b, hero(b, by), given as Record<string, Order>, order)).map(([uid, r]) => [uid, `${r.nth ?? ''}${r.text}:${r.tone}`]));
  it('쥐 앞에서는 앞에 있는 사람, 제칠 사람, 뒤에 남을 사람을 가른다', () => {
    const b = meet('dashrat', ['warrior', 'rogue', 'mage']);
    hero(b, 'warrior').mem.fore = 1;
    expect(plates(b, 'mage', { warrior: rest(), rogue: rest('first') }, rest('guard'))).toEqual({ warrior: '앞:plain', rogue: '제침:good', mage: '뒤:plain' });
    expect(poseRole(b, hero(b, 'mage'), {}, 'first', rest())).toBe('제침');
    expect(poseRole(b, hero(b, 'mage'), {}, 'guard', rest())).toBeNull();
  });
  it('소 앞에서는 말을 이을 사람과 새로 걸 사람을 가르고, 자세를 바꾸면 끊긴다고 알린다', () => {
    const b = meet('deafox', ['warrior', 'rogue', 'mage']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    w.mem.pose = STANCE_IDS.indexOf('guard');
    Object.assign(u.mem, { heard: PARTY.indexOf('warrior') + 1, heardPose: STANCE_IDS.indexOf('guard'), ask: STANCE_IDS.indexOf('first'), askAt: b.round });
    expect(speakerOf(b, u)?.uid).toBe('warrior');
    expect(plates(b, 'mage', { warrior: rest('guard'), rogue: rest('first') }, rest('first'))).toEqual({ warrior: '잇기:good', rogue: '걸기:good' });
    expect(plates(b, 'mage', { warrior: rest('normal') }, rest())).toEqual({ warrior: '끊김:bad' });
    expect([poseRole(b, w, {}, 'guard', rest()), poseRole(b, hero(b, 'mage'), {}, 'first', rest())]).toEqual(['잇기', '걸기']);
  });
  it('호랑이 앞에서는 떡이 되는 사람과 짚인 사람을 가른다', () => {
    const b = meet('tolltiger', ['warrior', 'rogue', 'mage']);
    Object.assign(foe(b).mem, { pawed: PARTY.indexOf('rogue') + 1, calls: 1, callAt: b.round, own: 0 });
    expect(plates(b, 'mage', { warrior: rest(), rogue: rest() }, hit(foe(b)))).toEqual({ warrior: '떡:good', rogue: '짚임:bad' });
  });
  it('토끼 앞에서는 몇째 박자인지와 맞는지를 알리고, 되받아치려고 기다리는 것은 떡에 맞는 것이다', () => {
    const b = meet('moonhare', ['warrior', 'rogue', 'mage']);
    const u = foe(b);
    quick(hero(b, 'warrior'));
    Object.assign(u.mem, { score: 0b010, beats: 3, beatAt: b.round });
    expect(plates(b, 'mage', { warrior: hit(u, 'counter'), rogue: rest() }, rest())).toEqual({ warrior: '1떡:good', rogue: '2쿵:bad', mage: '3떡:good' });
    expect(plates(b, 'warrior', {}, hit(u))).toEqual({ warrior: '1떡:plain', rogue: '2쿵:plain', mage: '3떡:plain' });
  });
  it('잠든 송아지는 이마를 찧은 것이 아니라고 알린다', () => {
    const b = yard(['calf', 'primer']);
    turn(b);
    expect([foe(b).tell?.text, readNature(b, foe(b), hero(b, 'warrior'))?.includes('이마를 싸쥐고')]).toEqual(['꾸벅꾸벅 존다', false]);
  });
  it('워낭 소리를 들은 송아지는 받지 않고 그냥 친다고 알린다', () => {
    const b = yard(['calf', 'cowbell']);
    const m = quick(hero(b, 'mage'));
    const v = look(b, hero(b, 'warrior'), { mage: cast(m, 'hell', foe(b, 1)) });
    expect(readNature(v.turn, foe(v.turn), hero(b, 'warrior'))).toContain('그냥 친다');
  });
  it('초승달이 노리던 사람이 다치면 다른 사람을 고른다고 알린다', () => {
    const b = yard(['crescent']);
    const w = quick(hero(b, 'warrior'));
    const u = foe(b);
    Object.assign(u, { plan: { kind: 'skill', skill: 'moonnip', target: 'warrior' }, tell: { text: '', tone: 'warn', target: 'warrior' } });
    const says = (given: Orders): string | null => ((v) => readNature(v.turn, foe(v.turn), hero(b, 'rogue')))(look(b, hero(b, 'rogue'), given));
    expect(says({})).toContain(`${w.name}`);
    expect(says({ warrior: cast(w, 'taegeuk', u) })).toContain('더 온전한 사람을 고른다');
  });
  it('느려진 쥐를 되받아치려고 기다릴 때는 배율을 적지 않는다', () => {
    const b = meet('dashrat');
    const u = foe(b);
    u.status.frost = 2;
    const w = hero(b, 'warrior');
    expect([outcome(b, w, {}, hit(u, 'guard')), outcome(b, w, {}, hit(u, 'counter'))]).toEqual([`쥐를 제친다. ${rule('dashrat', 'race').passes}배로 들어간다`, '쥐를 제친다']);
  });
  it('소가 쓸어 치는 턴에도 되묻는 자세를 알려, 그대로 하면 다음 턴에 그친다', () => {
    const b = meet('deafox');
    const u = foe(b);
    for (let i = 0; i < 12 && plan(u) !== 'hornsweep'; i++) turn(b);
    const pose = STANCE_IDS.find((s) => advice(b, hero(b, 'warrior'), true)?.includes(`${STANCES[s].name}으로 새로 바꿔`) || advice(b, hero(b, 'warrior'), true)?.includes(`${STANCES[s].name}로 새로 바꿔`))!;
    turn(b, { warrior: rest(pose) });
    expect([plan(u), speakerOf(b, u)?.uid]).toEqual(['answerhorn', 'warrior']);
  });
  it('소가 묻는 자세의 이름에 맞는 조사를 붙인다', () => {
    const b = meet('deafox');
    const u = foe(b);
    for (const [pose, want] of [['guard', '수비로'], ['assault', '맹공으로']] as const) {
      Object.assign(u.mem, { ask: STANCE_IDS.indexOf(pose), askAt: b.round });
      expect(advice(b, hero(b, 'warrior'), true)).toContain(`${want} 새로 바꾼`);
    }
  });
});

describe('알리는 것과 실제로 되는 것', () => {
  it('되갚는 사람이 되받아치고 제 차례에 또 쳐도 구멍은 한 턴에 하나다', () => {
    let again = 0;
    for (let seed = 1; seed <= 24; seed++) {
      const b = hardy(tough(stage({ heroes: ['warrior'], mobs: ['ricesack', 'fishjerky'], seed })));
      const [x, w] = [foe(b), hero(b, 'warrior')];
      w.arts = ['riposte'];
      for (let i = 0; i < 2; i++) {
        const had = x.mem.holes ?? 0;
        const ev = turn(b, { warrior: cast(w, 'quake', x, 1, 'counter') });
        if (damage(ev, x).length > 1) again++;
        expect((x.mem.holes ?? 0) - had).toBeLessThanOrEqual(1);
      }
    }
    expect(again).toBeGreaterThan(5);
  });
  it('쥐의 귀띔에 적힌 자세는 실제로 앞뒤가 바뀌는 자세다', () => {
    const seen = new Set<string>();
    for (const [spd, frost, fore, sprint] of [10, 90, 400].flatMap((s) => [0, 1].flatMap((f) => [0, 1].flatMap((o) => [0, 1].map((p) => [s, f, o, p] as const))))) {
      const b = meet('dashrat', ['warrior', 'mage']);
      const [u, w] = [foe(b), hero(b, 'warrior')];
      still(b);
      still(b);
      if (frost) u.status.frost = 2;
      Object.assign(u.mem, { sprint });
      u.plan = null;
      w.spd = spd;
      w.mem.fore = fore;
      const works = STANCE_IDS.filter((s) => poseRole(b, w, {}, s, rest()) !== null);
      const says = advice(b, w, false)!;
      const names = STANCE_IDS.filter((s) => says.includes(STANCES[s].name));
      const word = works.length === 0 ? '못한다' : works.length === STANCE_IDS.length ? '어느 자세로도' : '있으니';
      expect(says, `${spd} ${frost} ${fore} ${sprint}`).toContain(word);
      expect(names, says).toEqual(works.length === STANCE_IDS.length ? [] : works);
      seen.add(word);
    }
    expect(seen.size).toBe(3);
  });
  it('소에게 먼저 말을 거는 사람이 따로 있으면 그 사람을 알린다', () => {
    const b = meet('deafox', ['mage', 'taoist']);
    Object.assign(foe(b).mem, { ask: STANCE_IDS.indexOf('guard'), askAt: b.round });
    const [m, t] = [hero(b, 'mage'), hero(b, 'taoist')];
    queue(m, t);
    const given = { mage: rest('guard') } as Record<string, Order>;
    expect(poseRole(b, t, given, 'guard', rest())).toBeNull();
    expect(outcome(b, t, given, rest('guard'))).toContain(`${m.name}가 먼저 말을 건다`);
    expect([poseRole(b, t, {}, 'guard', rest()), outcome(b, t, {}, rest('guard'))]).toEqual(['걸기', '소에게 말을 건다']);
    turn(b, { mage: rest('guard'), taoist: rest('guard') });
    expect(speakerOf(b, foe(b))?.uid).toBe('mage');
  });
  it('호랑이를 굳히기로 했으면 떡도 덮침도 없다고 알린다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    Object.assign(u.mem, { pawed: PARTY.indexOf('taoist') + 1, calls: 1, callAt: b.round, own: 0 });
    const given = { mage: cast(quick(hero(b, 'mage')), 'shock', u) } as Record<string, Order>;
    expect(advice(b, hero(b, 'taoist'), true, given)).toContain('굳어서');
    expect(outcome(b, hero(b, 'taoist'), given, rest())).toContain('굳어서');
    expect(advice(b, hero(b, 'taoist'), true)).toContain('나를 덮친다');
  });
  it('명령판이 보는 싸움에서도, 앞사람이 굳힐 왕은 굳는다고 알린다', () => {
    const b = meet('tolltiger');
    const [u, t] = [foe(b), hero(b, 'taoist')];
    Object.assign(u.mem, { pawed: PARTY.indexOf('taoist') + 1, calls: 1, callAt: b.round, own: 0 });
    const given = { mage: cast(quick(hero(b, 'mage')), 'shock', u) } as Record<string, Order>;
    const soon = look(b, t, given, rest());
    expect(has(foe(soon.b), 'steady')).toBe(true);
    expect(advice(soon.b, t, true, given, soon.turn, 'normal', b)).toContain('굳어서');
    expect(rolesOf(b, t, given, rest())).toEqual({});
  });
  it('쥐를 이번 턴에 얼리기로 해도 앞뒤는 턴이 시작될 때의 빠르기로 가린다', () => {
    for (const sprint of [0, 1]) {
      const b = meet('dashrat', ['mage', 'taoist']);
      const [u, t] = [foe(b), hero(b, 'taoist')];
      still(b);
      still(b);
      Object.assign(u.mem, { sprint });
      Object.assign(t.mem, { fore: 1 });
      u.plan = null;
      const given = { mage: cast(quick(hero(b, 'mage')), 'frost', u, 1, 'first') } as Record<string, Order>;
      const soon = look(b, t, given, rest());
      expect(has(foe(soon.b), 'frost')).toBe(true);
      const works = STANCE_IDS.filter((s) => poseRole(b, t, given, s, rest()) !== null);
      const says = advice(soon.b, t, true, given, soon.turn, 'normal', b)!;
      expect(STANCE_IDS.filter((s) => says.includes(STANCES[s].name)), says).toEqual(works.length === STANCE_IDS.length ? [] : works);
    }
  });
  it('동료가 먼저 말을 걸 것이면 내 자세 단추에 걸기를 적지 않는다', () => {
    const b = meet('deafox', ['warrior', 'rogue']);
    Object.assign(foe(b).mem, { ask: STANCE_IDS.indexOf('assault'), askAt: b.round });
    const [w, r] = [hero(b, 'warrior'), hero(b, 'rogue')];
    queue(r, w);
    const crew = (): Record<string, Order> => ({ rogue: rest('assault') });
    expect(poseRole(b, w, {}, 'assault', rest(), crew)).toBeNull();
    expect(poseRole(b, w, {}, 'assault', rest())).toBe('걸기');
    expect(poseRole(b, w, {}, 'normal', rest(), () => { throw new Error('묻지 않은 자세까지 셈하지 않는다'); })).toBeNull();
  });
  it('제 차례 전에 굳는 소는 듣지 못하고, 듣던 말은 다음 턴에 마저 듣는다', () => {
    for (const early of [true, false]) {
      const b = meet('deafox', ['mage', 'taoist']);
      const [u, m, t] = [foe(b), hero(b, 'mage'), hero(b, 'taoist')];
      Object.assign(u.mem, { ask: STANCE_IDS.indexOf('guard'), askAt: b.round });
      m.spd = early ? 4_000 : 1;
      u.spd = 400;
      const given = { mage: cast(m, 'shock', u) } as Record<string, Order>;
      expect(deafened(b, u, given)).toBe(early);
      expect(poseRole(b, t, given, 'guard', rest())).toBe(early ? null : '걸기');
      expect(rolesOf(b, t, given, rest('guard'))).toEqual(early ? {} : { taoist: { text: '걸기', tone: 'good' } });
      // 동료도 굳을 소에게 말을 거는 값을 치지 않는다
      expect(((v) => courtWorth(v, rest('guard'), 0))(look(b, t, given, rest('guard'))) === 0).toBe(early);
      expect(outcome(b, t, given, rest('guard'))).toBe(early ? '굳어서 말을 듣지 못한다' : '소에게 말을 건다');
      expect(advice(b, t, true, given)!.includes('굳어서')).toBe(early);
      turn(b, { ...given, taoist: rest('guard') });
      expect(speakerOf(b, u)?.uid).toBe(early ? undefined : 'taoist');
    }
  });
  it('듣던 말이 있을 때 굳히면 그 말이 다음 턴까지 남는다', () => {
    const b = meet('deafox', ['mage', 'taoist']);
    const [u, m, t] = [foe(b), quick(hero(b, 'mage')), hero(b, 'taoist')];
    Object.assign(u.mem, { heard: 2, heardPose: STANCE_IDS.indexOf('guard') });
    const given = { mage: cast(m, 'shock', u) } as Record<string, Order>;
    expect(speakerOf(b, u)?.uid).toBe('taoist');
    expect([poseRole(b, t, {}, 'guard', rest()), poseRole(b, t, given, 'guard', rest())]).toEqual(['잇기', null]);
    expect(outcome(b, t, given, rest())).toContain('다음 턴에 마저 듣는다');
    turn(b, { ...given, taoist: rest() });
    expect(speakerOf(b, u)?.uid).toBe('taoist');
  });
  it('앞사람이 굳히기로 한 왕에게는 동료가 떡을 줄 값을 치지 않는다', () => {
    const b = meet('tolltiger');
    const [u, t] = [foe(b), hero(b, 'taoist')];
    Object.assign(u.mem, { pawed: PARTY.indexOf('warrior') + 1, calls: 1, callAt: b.round, own: 0 });
    const given = { mage: cast(quick(hero(b, 'mage')), 'shock', u) } as Record<string, Order>;
    const worth = (g: Record<string, Order>): number => ((v) => courtWorth(v, rest(), 0))(look(b, t, g, rest()));
    expect(worth(given)).toBe(0);
    expect(worth({})).not.toBe(0);
  });
  it('누가 호령했으면 짚인 사람이 아니라 호령한 사람을 덮친다고 알린다', () => {
    const b = meet('tolltiger');
    const u = foe(b);
    Object.assign(u.mem, { pawed: PARTY.indexOf('taoist') + 1, calls: 1, callAt: b.round, own: 0 });
    const w = quick(hero(b, 'warrior'));
    const given = { warrior: cast(w, 'roar', u) } as Record<string, Order>;
    const soon = look(b, hero(b, 'taoist'), given, rest());
    const says = advice(soon.b, hero(b, 'taoist'), true, given, soon.turn)!;
    expect(says).toContain(`${w.name}을 덮친다`);
    expect(says).not.toContain('나를 덮친다');
  });
  it('차례가 아직 바뀔 수 있으면 박자를 못 박지 않고, 합격기는 두 박자를 함께 알린다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    const [w, r, m, t] = PARTY.map((c) => hero(b, c)) as [Unit, Unit, Unit, Unit];
    queue(w, r, m, t);
    b.momentum = 100;
    Object.assign(u.mem, { score: 0b1101, beats: 4, beatAt: b.round });
    expect(outcome(b, w, {}, hit(u))).toBe('지금 차례라면 1번째 쿵이라 박자가 맞는다');
    expect(outcome(b, w, { rogue: rest(), mage: hit(u), taoist: rest() } as Record<string, Order>, hit(u))).toBe('1번째 쿵이라 박자가 맞는다');
    const duo = combo('cross', 'rogue', u.uid);
    expect(outcome(b, w, { mage: hit(u), taoist: rest() } as Record<string, Order>, duo)).toBe('1번째 쿵은 맞고 2번째 떡은 어긋난다');
    Object.assign(u.mem, { score: 0b1111 });
    expect(outcome(b, w, {}, duo)).toBe('지금 차례라면 1번째 쿵과 2번째 쿵이 모두 맞는다');
  });
  it('지휘하지 않을 때는 동료가 스스로 할 일까지 정해 보아, 알린 박자와 표시가 그대로 맞는다', () => {
    let [told, flips] = [0, 0];
    for (let seed = 1; seed <= 6; seed++) {
      const b = meet('moonhare');
      b.rng.s = seed * 7919;
      const u = foe(b);
      const w = hero(b, 'warrior');
      for (let i = 0; i < 5 && !b.over; i++) {
        const mine = hit(u, STANCE_IDS[(seed + i) % 4]);
        const crew = followOrders(b, { warrior: mine });
        expect(crew).toEqual(chooseOrders(b, living(b, 'ally').filter((x) => x !== w), { warrior: mine }));
        const says = outcome(b, w, crew, mine);
        if (says && says !== outcome(b, w, {}, mine)?.replace('지금 차례라면 ', '')) flips++;
        turn(b, { ...crew, warrior: mine } as Orders);
        if (!says || !w.mem.beat) continue;
        told++;
        expect(says).toMatch(new RegExp(`^${w.mem.beat}번째`));
      }
    }
    expect(told).toBeGreaterThan(12);
    expect(flips).toBeGreaterThan(0);
  });
});
