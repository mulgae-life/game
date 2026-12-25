import { describe, expect, it } from 'vitest';
import { ORB_FULL } from '../src/core/battle';
import { advice, shatter, urge } from '../src/ui/advice';
import type { Battle, Unit } from '../src/core/types';
import { cast, does, foe, foes, hero, stage, turn } from './kit';

describe('명령판의 귀띔', () => {
  /** 주술사의 이름을 부른 저승사자 앞 */
  const named = (): Battle => {
    const b = stage({ heroes: ['warrior', 'mage'], mobs: ['reaper'], boss: 'reaper' });
    hero(b, 'warrior').mem.called = 0;
    hero(b, 'mage').mem.called = b.round;
    return b;
  };

  it('기세가 가득하면 이름이 불린 동료와 합격기를 쓰지 말라고 한다', () => {
    const b = named();
    const u = hero(b, 'warrior');
    b.momentum = 40;
    expect(advice(b, u, false)).toMatch(/이름이 불렸다.*나는 쳐도 된다/);
    b.momentum = 100;
    expect(advice(b, u, false)).toMatch(/이름이 불렸다.*합격기만 쓰지 않으면/);
  });

  it('이름이 불린 사람이 반격 자세로 쉬면 대답한 것이 되지 않는다', () => {
    const b = named();
    expect(advice(b, hero(b, 'mage'), false)).toContain('쉬거나 반격 자세로');
    turn(b, { mage: does({ kind: 'rest' }, 'counter') });
    expect(hero(b, 'mage').mem.named ?? 0).toBe(0);
  });

  const lit = (light: number): { b: Battle; u: Unit; orb: Unit } => {
    const b = stage({ heroes: ['mage', 'warrior'], mobs: ['imugi', 'orb'], boss: 'imugi' });
    const orb = foes(b).find((f) => f.mob === 'orb')!;
    orb.mem.light = light;
    const u = hero(b, 'mage');
    cast(u, 'shock');
    return { b, u, orb };
  };

  it('여의주의 빛이 거의 찼으면 단추와 글이 모두 여의주에 거는 마비를 권한다', () => {
    const { b, u, orb } = lit(ORB_FULL - 1);
    expect(shatter(b, u)).toEqual({ orb, skill: 'shock' });
    expect(urge(b, u)).toBe('shock');
    expect(advice(b, u, false)).toContain('여의주에 마비를 걸면');
  });

  it('여의주가 마비를 버티는 중이면 깨는 기술을 권한다', () => {
    const { b, u, orb } = lit(ORB_FULL - 1);
    orb.status.steady = 3;
    expect(shatter(b, u)!.skill).not.toBe('shock');
  });

  it('몸을 달구는 불가살이가 마비를 버티는 중이면 다음 턴까지 아끼게 한다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['bulgasari'], boss: 'bulgasari' });
    const [u, lord] = [hero(b, 'mage'), foe(b)];
    cast(u, 'shock');
    Object.assign(lord, { form: 1, plan: { kind: 'charge', skill: 'inferno' } });
    expect(advice(b, u, false)).toContain('움직이기 전에 마비를 걸면');
    lord.status.steady = 2;
    expect(advice(b, u, false)).toContain('아껴 두었다가 다음 턴에');
  });
});
