import { describe, expect, it } from 'vitest';
import { ORB_FULL, living, reachable, readyLinks } from '../src/core/battle';
import { advice, breaks, chain, dueFoe, hindsight, readStance, shatter, urge } from '../src/ui/advice';
import { LINKS } from '../src/data/links';
import type { Battle, SkillId, Unit } from '../src/core/types';
import { SKILLS } from '../src/data/skills';
import { calm, cast, does, foe, foes, hero, stage, turn } from './kit';

describe('주인에게 졌을 때 짚어 주는 것', () => {
  it('끼운 기술의 이름만 말한다', () => {
    for (const slots of [['taegeuk', 'double'], ['backstab', 'hide'], ['fire', 'shock'], ['heal', 'curse'], ['curse', 'judge'], []] as SkillId[][]) {
      for (const charged of [true, false]) {
        const said = Object.values(SKILLS).filter((s) => hindsight(slots, charged).includes(s.name));
        expect(said.every((s) => slots.includes(s.id)), `${slots.join()} ${said.map((s) => s.name).join()}`).toBe(true);
      }
    }
  });

  it('적이 기를 모은 적이 있고 끊을 기술이 있을 때만 끊으라고 한다', () => {
    expect(hindsight(['fire', 'shock'], true)).toContain(SKILLS.shock.name);
    expect(hindsight(['fire', 'shock'], false)).not.toContain('끊는다');
    expect(hindsight(['fire'], true)).not.toContain('끊는다');
    expect(hindsight(['quake'], true)).toContain(SKILLS.quake.name);
  });

  it('무엇을 끼웠든 할 말이 있다', () => {
    expect(hindsight([], false)).toContain('수비');
    expect(hindsight(['heal', 'curse'], false)).toContain(SKILLS.heal.name);
  });
});

describe('기를 모은 적이 다른 적과 함께 있을 때', () => {
  /** 외다리도깨비 둘이 도깨비불과 섰다. gritty면 앞의 도깨비는 한 번 끊겨 이를 악물었다 */
  const scene = (gritty: boolean): { b: Battle; u: Unit; full: Unit[]; wisp: Unit } => {
    const b = stage({ heroes: ['mage'], mobs: ['onefoot', 'onefoot', 'dokbul'] });
    calm(b);
    const [one, two, wisp] = [foe(b, 0), foe(b, 1), foe(b, 2)];
    for (const f of [one, two]) Object.assign(f, { charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
    Object.assign(one, { name: '앞 도깨비' });
    Object.assign(two, { name: '뒤 도깨비' });
    if (gritty) one.status.grit = 9;
    wisp.hp = 1;
    const u = hero(b, 'mage');
    u.slots = ['shock'];
    return { b, u, full: [one, two], wisp };
  };

  it('끊는 기술은 끊을 수 있는 적을 먼저 겨눈다', () => {
    for (const gritty of [false, true]) {
      const { b, u, full } = scene(gritty);
      expect(dueFoe(b, u, 'shock', readyLinks(b, u), reachable(b, u, 'any'))?.name).toBe(full[gritty ? 1 : 0]!.name);
      expect(dueFoe(b, u, 'fire', readyLinks(b, u), reachable(b, u, 'any'))).toBeUndefined();
      expect(advice(b, u, false)).toContain(`${full[gritty ? 1 : 0]!.name}가 기를 모았다`);
    }
  });

  it('설명은 겨눈 적에게 일어날 일을 말한다', () => {
    const { b, full: [one, two], wisp } = scene(true);
    expect(breaks(b, one)).toContain('끊기지 않는다');
    expect(breaks(b, two)).toMatch(/지금 쓰면 뒤 도깨비.* 끊는다/);
    expect(breaks(b, wisp)).toMatch(/뒤 도깨비.* 겨눠야/);
    expect(breaks(b)).toMatch(/지금 쓰면 뒤 도깨비.* 끊는다/);
    two!.charging = null;
    expect(breaks(b, wisp)).toBeNull();
  });
});

describe('연계가 걸려 있을 때', () => {
  const [ICE, ZEAL] = [LINKS.shatter, LINKS.spirited];
  const both = ICE.by.find((id) => ZEAL.by.includes(id))!;
  /** 강신을 받은 전사 앞에 적 둘. frozen이면 뒤에 선 적만 얼어 있다 */
  const scene = (frozen: boolean): { b: Battle; w: Unit; due: Unit | undefined } => {
    const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: ['fox', 'rat'] });
    calm(b);
    const w = hero(b, 'warrior');
    w.slots = [both];
    w.status[ZEAL.mark] = 3;
    if (frozen) foe(b, 1).status[ICE.mark] = 3;
    return { b, w, due: dueFoe(b, w, both, readyLinks(b, w), reachable(b, w, SKILLS[both].reach)) };
  };

  it('표시가 붙은 적을 먼저 겨누고, 사람에게 걸린 연계뿐이면 치던 적을 바꾸지 않는다', () => {
    const { b, due } = scene(true);
    expect(due?.uid).toBe(foe(b, 1).uid);
    expect(scene(false).due).toBeUndefined();
  });

  it('적에게 붙은 표시부터 알린다', () => {
    const say = ({ b, w }: ReturnType<typeof scene>): string => chain(b, w)!;
    expect(say(scene(true))).toContain(ICE.name);
    expect(say(scene(false))).toContain(ZEAL.name);
  });
});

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

  describe('다음 턴에 큰 것이 올 때', () => {
    /** 땅을 긁는 외엄니 앞의 주술사 */
    const pawing = (): { b: Battle; u: Unit; lord: Unit } => {
      const b = stage({ heroes: ['mage'], mobs: ['tusk'], boss: 'tusk' });
      const [u, lord] = [hero(b, 'mage'), foe(b)];
      cast(u, 'shock');
      lord.plan = { kind: 'charge', skill: 'rush', target: u.uid };
      return { b, u, lord };
    };

    it('끊는 기술이 있으면 아껴 두라고 한다', () => {
      const { b, u } = pawing();
      expect(advice(b, u, false)).toContain('마비를 아껴 두었다가');
    });

    it('오기를 부리는 적에게는 끊지 말고 받으라고 한다', () => {
      const { b, u, lord } = pawing();
      lord.status.grit = 9;
      expect(advice(b, u, false)).not.toContain('아껴');
      expect(advice(b, u, false)).toContain('끊기지 않는다');
      Object.assign(lord, { mob: 'bulgasari', form: 1, plan: { kind: 'charge', skill: 'inferno' } });
      lord.status.steady = 3;
      expect(advice(b, u, false)).not.toContain('아껴');
      expect(advice(b, u, false)).toContain('끊기지 않는다');
    });

    it('다음 턴에도 쉬고 있을 기술을 아끼라고 하지 않는다', () => {
      const { b, u } = pawing();
      u.cooldown.shock = 2;
      expect(advice(b, u, false)).not.toContain('아껴');
      // 이번 턴이 끝나면 풀린다
      u.cooldown.shock = 1;
      expect(advice(b, u, false)).toContain('마비를 아껴 두었다가');
    });
  });

  describe('적의 자세를 읽어 줄 때', () => {
    it('끼운 기술 가운데 되받아 맞는 것만 짚는다', () => {
      const b = stage({ heroes: ['warrior', 'mage'], mobs: ['turtle', 'turtle'] });
      foe(b).stance = 'counter';
      const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
      w.slots = ['taegeuk', 'double', 'pierce', 'last'];
      expect(readStance(b, w, foe(b))).toContain(`${SKILLS.double.name} 말고 다른 기술로`);
      w.slots = ['taegeuk', 'pierce', 'last'];
      expect(readStance(b, w, foe(b))).toMatch(/되받아친다\. 기술로 친다$/);
      expect(readStance(b, m, foe(b))).toMatch(/되받아친다\. 기술로 친다$/);
    });

    it('때리는 기술이 없으면 기술로 치라거나 아껴 두라고 하지 않는다', () => {
      const b = stage({ heroes: ['taoist'], mobs: ['turtle'], level: 5 });
      const u = hero(b, 'taoist');
      expect(u.slots.some((id) => SKILLS[id].blow)).toBe(false);
      foe(b).stance = 'counter';
      expect(readStance(b, u, foe(b))).toMatch(/되받아친다\. 이번 턴은 치지 않고 넘긴다$/);
      foe(b).stance = 'guard';
      expect(readStance(b, u, foe(b))).toMatch(/반만 들어간다$/);
    });

    it('적이 하나뿐이면 다른 적을 치라고 하지 않는다', () => {
      const b = stage({ heroes: ['warrior'], mobs: ['crab', 'crab'] });
      const u = hero(b, 'warrior');
      foe(b).stance = 'guard';
      expect(readStance(b, u, foe(b))).toContain('다른 적부터');
      foe(b, 1).hp = 0;
      expect(living(b, 'enemy').length).toBe(1);
      expect(readStance(b, u, foe(b))).not.toContain('다른 적');
    });
  });
});
