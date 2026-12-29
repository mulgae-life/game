import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { ideasOf, type Idea } from '../src/core/ai/ideas';
import { courtWorth } from '../src/core/ai/kings';
import type { Orders } from '../src/core/ai/foresee';
import { giftWorth, poseWorth, shoveWorth } from '../src/core/ai/tricks';
import { look, type View } from '../src/core/ai/view';
import { deafened, forecast } from '../src/core/battle';
import type { Battle, ClassId, Command, DenMob, KingId, Order, StanceId, Unit } from '../src/core/types';
import { STANCE_IDS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { PARTY, REST, cast, court, damage, does, foe, foes, frail, hardy, hero, hit, near, plan, quick, rule, said, stage, still, sum, tough, turn } from './kit';

// 줄달음 길, 워낭 언덕, 떡고개 마루, 달 방앗간의 몹과 기운을 동료가 알고 고르는지

const yard = (mobs: DenMob[], heroes: ClassId[], flags: string[] = []): Battle => {
  const b = hardy(tough(stage({ heroes, mobs, more: { flags } })));
  if (heroes.includes('mage')) hero(b, 'mage').slots = ['frost', 'fire'];
  return b;
};
const spirit = (id: string): string[] => [`spirit:${id}`, `heed:${id}`];
const strikes = (to: Unit) => (c: Command): boolean => c.kind === 'attack' && c.target === to.uid;
const casts = (skill: string, to?: Unit) => (c: Command): boolean => c.kind === 'skill' && c.skill === skill && (!to || c.target === to.uid);
/** 이 사람이 떠올린 일 가운데 하나와, 그때 본 싸움 */
const think = (b: Battle, cls: ClassId, want: (c: Command) => boolean, given: Orders = {}): { i: Idea; v: View } => {
  const v = look(b, hero(b, cls), given);
  return { i: ideasOf(v, false).find((x) => want(x.cmd))!, v };
};

describe('버릇을 아는 동료', () => {
  it('기술이 담긴 소쿠리를 쓰러뜨리는 것을 더 높이 친다', () => {
    const gain = (skill: 'frost' | 'fire'): number => {
      const b = yard(['wicker'], ['mage', 'warrior']);
      still(b, { mage: cast(hero(b, 'mage'), skill, foe(b)) });
      return think(b, 'warrior', strikes(frail(foe(b)))).i.gain;
    };
    expect(gain('frost')).toBeGreaterThan(gain('fire'));
  });
  it('쌀가마에 이미 난 구멍을 세어, 마지막 하나를 내면 쓰러질 것을 안다', () => {
    const b = yard(['ricesack', 'embercan'], ['warrior', 'rogue']);
    const u = foe(b);
    const spent = (): boolean => think(b, 'warrior', strikes(u)).i.hits.some((h) => h.burst === Infinity);
    expect(spent()).toBe(false);
    still(b, { warrior: hit(u), rogue: hit(u) });
    expect([u.mem.holes, spent()]).toEqual([TRAITS.leaky.hits - 1, true]);
  });
  it('썩은 줄을 치면 매달린 것이 다칠 것을 안다', () => {
    const b = yard(['skyrope', 'ricelog'], ['mage']);
    const [u, x] = foes(b) as [Unit, Unit];
    const falls = (): number => think(b, 'mage', casts('fire', u)).i.hits.filter((h) => h.to.uid === x.uid).reduce((n, h) => n + (h.burst ?? 0), 0);
    const until = (form: number): void => {
      while (u.form !== form) turn(b);
    };
    until(1);
    expect(falls()).toBe(x.maxHp * TRAITS.hoist.by);
    until(0);
    expect(falls()).toBe(0);
  });
  it('가까이서 당긴 가래떡은 멀리서 마저 당기려 한다', () => {
    const burst = (given: (b: Battle) => Orders): number => {
      const b = yard(['ricelog'], ['warrior', 'mage']);
      quick(hero(b, 'warrior'));
      return think(b, 'mage', casts('fire', foe(b)), given(b)).i.hits[0]!.burst ?? 0;
    };
    expect(burst((b) => ({ warrior: hit(foe(b)) }))).toBeGreaterThan(0);
    expect(burst(() => ({ warrior: REST }))).toBe(0);
  });
  it('물어 줄 적이 없으면 맨 먼저 가까이서 덤비는 것이 다치는 일임을 안다', () => {
    const b = yard(['mousetrap'], ['warrior', 'mage']);
    expect(think(b, 'warrior', strikes(foe(b))).i.draws).toBeGreaterThan(think(b, 'mage', casts('fire', foe(b))).i.draws);
  });
  it('앞사람이 모두를 때리면 날려 갈 호랑나비는 노리지 않는다', () => {
    const targets = (skill: 'thunder' | 'fire'): boolean => {
      const b = yard(['swallowtail', 'ricelog'], ['mage', 'taoist']);
      const [u] = foes(b) as [Unit];
      quick(hero(b, 'mage'));
      // 나비는 뒷줄에 있어 멀리서 쳐야 닿는다
      hero(b, 'taoist').slots = ['curse'];
      const v = look(b, hero(b, 'taoist'), { mage: cast(hero(b, 'mage'), skill, u) });
      return ideasOf(v, false).some((i) => casts('curse', u)(i.cmd));
    };
    expect([targets('thunder'), targets('fire')]).toEqual([false, true]);
  });
  it('앞사람이 토기를 깨뜨리면 조각을 줍느라 굳을 것을 안다', () => {
    const stuck = (mob: DenMob): boolean => {
      const b = yard([mob, 'ricesack'], ['warrior', 'taoist']);
      quick(hero(b, 'warrior'));
      const v = look(b, hero(b, 'taoist'), { warrior: hit(frail(foe(b))) });
      return v.mates.find((m) => m.uid === 'warrior')!.status.stun !== undefined;
    };
    expect([stuck('claypot'), stuck('calf')]).toEqual([true, false]);
  });
  it('한 사람이 돌절구를 맹공으로 밀면 함께 민다', () => {
    const worth = (given: (b: Battle) => Orders, stance: 'assault' | 'normal'): number => {
      const b = yard(['stonemortar'], ['warrior', 'rogue']);
      quick(hero(b, 'warrior'));
      const { i, v } = think(b, 'rogue', strikes(foe(b)), given(b));
      return shoveWorth(v, i, stance);
    };
    expect(worth((b) => ({ warrior: hit(foe(b), 'assault') }), 'assault')).toBeGreaterThan(0);
    expect(worth((b) => ({ warrior: hit(foe(b), 'assault') }), 'normal')).toBe(0);
    expect(worth((b) => ({ warrior: hit(foe(b)) }), 'assault')).toBe(0);
  });
  it('나를 받으려는 송아지에게는 맹공으로, 나를 내리찍는 떡메에는 수비로 맞선다', () => {
    for (const [mob, pose] of [['calf', 'assault'], ['mallet', 'guard']] as const) {
      const b = yard([mob, 'ricesack'], ['warrior']);
      while (foe(b).plan?.kind !== 'skill') turn(b);
      const v = look(b, hero(b, 'warrior'), {});
      expect([poseWorth(v, pose) > 0, poseWorth(v, 'normal')], mob).toEqual([true, 0]);
    }
  });
});

describe('버릇에 매긴 값이 고르는 일까지 이어지는지', () => {
  const pick = (b: Battle, cls: ClassId, given: Orders = {}): Order => chooseOrders(b, [hero(b, cls)], given)[cls]!;
  it('받히는 사람은 맹공을, 떡메가 겨눈 사람은 수비를 고른다', () => {
    for (const [mob, pose] of [['calf', 'assault'], ['mallet', 'guard']] as const) {
      const b = yard([mob, 'ricesack'], ['warrior']);
      while (foe(b).plan?.kind !== 'skill') turn(b);
      expect(pick(b, 'warrior').stance, mob).toBe(pose);
    }
  });
  it('한 사람이 돌절구를 맹공으로 밀면 맹공을 고른다', () => {
    const b = yard(['stonemortar'], ['warrior', 'rogue']);
    quick(hero(b, 'warrior'));
    expect(pick(b, 'rogue', { warrior: hit(foe(b), 'assault') }).stance).toBe('assault');
  });
  it('불에 맞은 쥐포는 아직 움직이지 않은 적을 묶고, 흉내 낸 불도 마찬가지다', () => {
    const lure = (arts: string[]): number => {
      const b = yard(['fishjerky', 'calf'], ['mage', 'rogue']);
      const r = hero(b, 'rogue');
      Object.assign(r, { arts });
      quick(hero(b, 'mage'));
      return think(b, 'rogue', strikes(foe(b)), { mage: cast(hero(b, 'mage'), 'fire', foe(b, 1)) }).i.haste.length;
    };
    expect([lure(['mimicry']), lure([])]).toEqual([1, 0]);
    const b = yard(['fishjerky', 'calf'], ['mage']);
    expect(think(b, 'mage', casts('fire', foe(b))).i.haste.some((h) => h.than.mob === 'calf' && h.worth > 0)).toBe(true);
  });
  it('워낭을 이번에 쓰러뜨리면 울리지 않을 것을 안다', () => {
    const drawn = (dying: boolean): boolean => {
      const b = yard(['cowbell', 'calf'], ['mage', 'warrior']);
      if (dying) frail(foe(b));
      return think(b, 'mage', casts('fire', foe(b))).i.haste.some((h) => h.than.mob === 'calf');
    };
    expect([drawn(false), drawn(true)]).toEqual([true, false]);
  });
  it('쥐불통이 다음에 겨눌 사람까지 헤아린다', () => {
    const b = yard(['embercan'], ['warrior', 'mage']);
    const w = hero(b, 'warrior');
    Object.assign(foe(b), { atk: 2_000 });
    Object.assign(w, { hp: 1_000 });
    /** 이 사람 앞에 멈춘 불통을 친 값 */
    const turned = (target: ClassId): number => {
      Object.assign(foe(b).plan!, { target });
      foe(b).tell = { text: '', tone: 'warn', target };
      return think(b, 'warrior', strikes(foe(b))).i.haste.find((h) => h.than.mob === 'embercan')!.worth;
    };
    expect(turned('warrior')).toBeGreaterThan(0);
    expect(turned('mage')).toBeLessThan(0);
  });
  it('토기를 깨뜨리면 다음 턴을 잃을 것을 안다', () => {
    const gain = (dying: boolean): number => {
      const b = yard(['claypot', 'ricesack'], ['warrior']);
      if (dying) frail(foe(b));
      return think(b, 'warrior', strikes(foe(b))).i.gain;
    };
    expect(gain(true)).toBeLessThan(gain(false));
  });
  it('앞사람이 때려 둔 것이 뒷사람의 줄 끊기로 쓰러져도, 그 전에 움직일 것은 막는다', () => {
    const b = yard(['ricelog', 'skyrope'], ['mage', 'rogue', 'taoist']);
    const [x, rope] = foes(b) as [Unit, Unit];
    while (rope.form !== 1) turn(b);
    Object.assign(hero(b, 'mage'), { spd: 1_000 });
    Object.assign(x, { spd: 300, hp: x.maxHp * TRAITS.hoist.by * 0.75, atk: 100, stance: 'normal', plan: { kind: 'attack', target: 'rogue' }, tell: { text: '', tone: 'warn', target: 'rogue' } });
    Object.assign(hero(b, 'rogue'), { spd: 100 });
    const given = { mage: cast(hero(b, 'mage'), 'fire', x), rogue: cast(hero(b, 'rogue'), 'vital', rope) };
    expect(look(b, hero(b, 'taoist'), given).threats.some((t) => t.from === x.uid)).toBe(true);
    const ev = turn(b, given);
    expect([damage(ev, hero(b, 'rogue')).length > 0, x.hp]).toEqual([true, 0]);
  });
});

describe('네 신을 아는 동료', () => {
  const meet = (king: KingId, heroes: ClassId[] = PARTY): Battle => {
    const b = hardy(court(king, heroes, { alone: true }));
    heroes.forEach((c, i) => (hero(b, c).spd = 40 - i));
    return b;
  };
  const rest = (s: StanceId = 'normal'): Order => does({ kind: 'rest' }, s);
  const worth = (b: Battle, cls: ClassId, given: Orders, mine: Order): number => courtWorth(look(b, hero(b, cls), given, mine), mine, 0);
  /** 쥐가 한 바퀴 도는 턴까지 벌려 둔다 */
  const lapping = (): Battle => {
    const b = meet('dashrat');
    Object.assign(foe(b).mem, { gauge: rule('dashrat', 'race').far - 1 });
    turn(b, Object.fromEntries(PARTY.map((c) => [c, rest('guard')])));
    expect(plan(foe(b))).toBe('laprush');
    return b;
  };

  it('쥐 앞에서 절반을 채울 사람은 제치는 자세를 더 높이 친다', () => {
    const b = meet('dashrat');
    const given = { warrior: rest('first'), rogue: rest('guard'), mage: rest('guard') };
    expect(worth(b, 'taoist', given, rest('first'))).toBeGreaterThan(worth(b, 'taoist', given, rest('guard')));
  });
  it('쥐를 앞사람이 얼리기로 해도 예상 피해의 앞뒤는 턴이 시작될 때 그대로다', () => {
    for (const pose of ['normal', 'first'] as const) {
      const b = meet('dashrat', ['mage', 'warrior']);
      const [u, w, m] = [foe(b), hero(b, 'warrior'), quick(hero(b, 'mage'))];
      Object.assign(u, { crit: 0, evade: 0 });
      Object.assign(w, { crit: 0 });
      const given = { mage: cast(m, 'frost', u) };
      const guess = forecast(look(b, w, given, hit(u, pose)).turn, w, hit(u, pose))!;
      const real = sum(damage(turn(b, { ...given, warrior: hit(u, pose) }), u, 'hit'));
      expect(near(guess / real, 1, 0.15), pose).toBe(true);
    }
  });
  it('앞사람이 제치기로 했으면 한 바퀴 도는 쥐가 헛돌 것을 안다', () => {
    const b = lapping();
    const dreads = (given: Orders): boolean => look(b, hero(b, 'taoist'), given).threats.some((t) => t.from === foe(b).uid);
    expect([dreads({ warrior: hit(foe(b), 'guard') }), dreads({ warrior: hit(foe(b), 'first') })]).toEqual([true, false]);
    expect(said(turn(b, { warrior: hit(foe(b), 'first') }))).toContain('헛돌았다');
  });
  it('소가 마지막 한 마디를 알아들을 턴에는 새로 말을 걸 값을 치지 않는다', () => {
    const d = rule('deafox', 'deaf');
    const gain = (gauge: number): number => {
      const b = meet('deafox');
      const guard = STANCE_IDS.indexOf('guard');
      Object.assign(foe(b).mem, { gauge, heard: 1, heardPose: guard, ask: STANCE_IDS.indexOf('assault'), askAt: b.round });
      hero(b, 'warrior').mem.pose = guard;
      const given = { warrior: rest('guard'), rogue: rest(), mage: rest() };
      return worth(b, 'taoist', given, rest('assault')) - worth(b, 'taoist', given, rest());
    };
    expect(gain(d.words - 1)).toBe(0);
    expect(gain(0)).toBeGreaterThan(0);
  });
  it('소가 귀를 세운 사람은 그 자세로 서 있는 것을 더 높이 친다', () => {
    const b = meet('deafox');
    const guard = STANCE_IDS.indexOf('guard');
    Object.assign(foe(b).mem, { heard: 1, heardPose: guard, askAt: 0 });
    hero(b, 'warrior').mem.pose = guard;
    expect(worth(b, 'warrior', {}, rest('guard'))).toBeGreaterThan(worth(b, 'warrior', {}, rest('normal')));
    expect(worth(b, 'rogue', {}, rest('guard'))).toBe(worth(b, 'rogue', {}, rest('normal')));
  });
  it('빠르기가 같으면 우리가 먼저라, 소를 제때 굳힐 것을 안다', () => {
    const b = meet('deafox', ['mage', 'taoist']);
    const [u, m] = [foe(b), hero(b, 'mage')];
    u.stance = 'normal';
    m.spd = u.spd;
    const given = { mage: cast(m, 'shock', u), taoist: rest() };
    expect(deafened(b, u, given)).toBe(true);
    const { round } = b;
    turn(b, given);
    expect(u.mem.acted).not.toBe(round);
  });
  it('호랑이 앞에 혼자면, 덮쳐서 쓰러질 턴에는 떡을 준다', () => {
    const b = meet('tolltiger', ['warrior']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    Object.assign(u, { atk: 1_500 });
    Object.assign(u.mem, { gauge: 3 });
    Object.assign(w, { maxHp: 10_000, hp: 1_500 });
    turn(b, { warrior: chooseOrders(b, [w]).warrior! });
    expect(w.hp).toBeGreaterThan(0);
  });
  it('토끼 앞에서는 제 박자에 맞는 일을 더 높이 친다', () => {
    const b = meet('moonhare');
    const u = foe(b);
    const given = { warrior: hit(u), rogue: hit(u), mage: hit(u) };
    const gap = (score: number): number => {
      Object.assign(u.mem, { score, beats: PARTY.length, beatAt: b.round });
      return worth(b, 'taoist', given, rest()) - worth(b, 'taoist', given, hit(u));
    };
    expect(gap(0b0111)).toBeGreaterThan(0);
    expect(gap(0b1111)).toBeLessThan(0);
  });
});

describe('기운을 아는 동료', () => {
  it('되새길 것이 있으면 쉬는 것을 높이 친다', () => {
    const b = yard(['ricesack'], ['mage', 'warrior'], spirit('cudchew'));
    const m = hero(b, 'mage');
    const worth = (): number => ((v) => giftWorth(v, { cmd: REST.cmd, hits: [] } as unknown as Idea, REST))(look(b, m, {}));
    expect(worth()).toBe(0);
    still(b, { mage: cast(m, 'fire', foe(b)) });
    expect(worth()).toBeGreaterThan(0);
  });
  it('바로 뒤에 칠 사람이 있으면 치지 않고 엇박자를 넣는 것을 높이 친다', () => {
    const b = yard(['ricesack'], ['taoist', 'warrior'], spirit('offbeat'));
    quick(hero(b, 'taoist'));
    const worth = (given: Orders): number => ((v) => giftWorth(v, { cmd: REST.cmd, hits: [] } as unknown as Idea, REST))(look(b, hero(b, 'taoist'), given));
    expect(worth({ warrior: hit(foe(b)) })).toBeGreaterThan(0);
    expect(worth({ warrior: does({ kind: 'rest' }) })).toBe(0);
  });
});
