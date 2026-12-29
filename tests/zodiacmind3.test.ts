import { describe, expect, it } from 'vitest';
import { ideasOf, type Idea } from '../src/core/ai/ideas';
import type { Orders } from '../src/core/ai/foresee';
import { giftWorth, poseWorth, shoveWorth } from '../src/core/ai/tricks';
import { look, type View } from '../src/core/ai/view';
import type { Battle, ClassId, Command, DenMob, Unit } from '../src/core/types';
import { TRAITS } from '../src/data/traits';
import { REST, cast, does, foe, foes, frail, hardy, hero, hit, quick, stage, still, tough, turn } from './kit';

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
