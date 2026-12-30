import { describe, expect, it } from 'vitest';
import { chooseOrders } from '../src/core/ai';
import { comboIdeas, ideasOf } from '../src/core/ai/ideas';
import { courtWorth, strikers } from '../src/core/ai/kings';
import { blowWorth, look } from '../src/core/ai/view';
import { assails, blockedBy, bluffing, blowsOf, callersOf, cloakOf, forecast, has, living, reachable, resolveRound, seated, skillTargets, unitOf } from '../src/core/battle';
import { rollGear } from '../src/core/loot';
import { equip, statsOf } from '../src/core/party';
import { openBattle } from '../src/core/run';
import type { Battle, BattleEvent, ClassId, Command, DenMob, KingId, MobId, Order, SkillId, Unit } from '../src/core/types';
import { DENS } from '../src/data/dens';
import { SKILLS, STANCE_IDS } from '../src/data/skills';
import { TRAITS } from '../src/data/traits';
import { all, cast, does, EMPTY, fell, foe, foes, hero, hit, marks, PARTY, quick, REST, rule, stage, sum, used, will } from './kit';
import { autoAll, noviceAll, outfit, place, squad } from './play';

// 호랑이굴 깊은 층에서 동료가 고르는 일

const DEEP = ['foldroom', 'tigeryard'] as const;
const FRESH = DEEP.flatMap((id) => Object.keys(DENS[id].mobs) as DenMob[]);

describe('깊은 층에서 동료의 판단', () => {
  const LEVEL = 44;
  const SEEDS = [1, 2, 3, 4];
  const WAIT = (b: Battle): Order => hit(foe(b), 'counter');
  const aimOf = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);
  const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);
  const cowers = (o: Order): boolean => o.stance === 'guard' || o.cmd.kind === 'rest';
  const choose = (b: Battle, given: Record<string, Order> = {}): Record<string, Order> => ({ ...given, ...chooseOrders(b, living(b, 'ally').filter((u) => !given[u.uid]), given) });
  /** 이번 턴에 때릴 뜻이 없는 무리와 맞선다. 물건은 없다 */
  const meek = (heroes: ClassId[], mobs: DenMob[], hp = 20_000, seed = 1): Battle => {
    const b = stage({ heroes, mobs, level: LEVEL, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { hp, maxHp: hp, atk: 200, stance: 'normal', plan: { kind: 'idle' }, tell: null, evade: 0 });
    for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
    return b;
  };
  /** 굴을 내려온 만큼 갖춘 네 사람이 그 층의 적과 맞선다 */
  const party = (mobs: MobId[], floor: number, seed: number): Battle => {
    const run = outfit(squad('warrior', LEVEL, seed), 6);
    for (const h of run.party) {
      h.forge = { weapon: 7, armor: 7 };
      for (const slot of ['weapon', 'armor'] as const) {
        for (let g = null; g?.slot !== slot; ) {
          g = rollGear(run.rng, { tier: 6, loop: 1, classes: [h.cls], from: 'boss' });
          if (g.slot === slot) equip(h, g);
        }
      }
      const s = statsOf(h);
      Object.assign(h, { hp: s.maxHp, mp: s.maxMp });
    }
    run.loop = 1;
    run.tally.cave = floor;
    return openBattle(run, place(run, mobs), false);
  };
  /** 다음 턴도 멀쩡한 몸으로 맞는다 */
  const rested = (b: Battle): Battle => {
    for (const u of b.units) if (u.side === 'ally') Object.assign(u, { hp: u.maxHp, mp: u.maxMp, cooldown: {} });
    return b;
  };
  const without = (b: Battle, ...ids: SkillId[]): Battle => {
    for (const u of living(b, 'ally')) u.slots = u.slots.filter((id) => !ids.includes(id));
    return b;
  };
  const of = (b: Battle, cls: ClassId): Unit => living(b, 'ally').find((u) => u.cls === cls)!;
  /** 이 적을 이만큼 때리는 값 */
  const worth = (b: Battle, by: ClassId, to: Unit, amount: number): number => {
    const v = look(b, hero(b, by), {});
    return blowWorth(v, v.foes.find((f) => f.uid === to.uid)!, amount);
  };
  /** 이 기술을 이 적에게 쓰는 값 가운데 때리는 것 말고의 몫 */
  const gain = (b: Battle, by: ClassId, skill: SkillId, to: Unit): number =>
    ideasOf(look(b, hero(b, by), {}), false).find((i) => i.cmd.kind === 'skill' && i.cmd.skill === skill && (i.cmd.target ?? to.uid) === to.uid)!.gain;
  const aims = (u: Unit, to: Unit) => [{ kind: 'attack', target: to.uid } as const, ...u.slots.map((skill) => ({ kind: 'skill', skill, target: to.uid }) as const)];

  // ───────── 접어 둔 방 ─────────

  it('종이학이 소원을 빌기 직전이면 여러 번 치는 기술을 아낀다', () => {
    const { hits } = TRAITS.wish;
    for (const seed of SEEDS) {
      const picks = [0, hits - 2].map((folds) => {
        const b = meek(['warrior'], ['foldcrane', 'gulgak'], 20_000, seed);
        for (const f of foes(b)) f.hp = 8_000;
        foe(b).mem.folds = folds;
        hero(b, 'warrior').slots = ['double'];
        return skillOf(choose(b).warrior!);
      });
      expect(picks, `씨앗 ${seed}`).toEqual(['double', null]);
    }
  });

  it('굳은 종이학 앞에서는 여러 번 치는 기술을 아끼지 않는다', () => {
    const cost = (stunned: boolean): number => {
      const b = meek(['warrior'], ['foldcrane', 'gulgak']);
      for (const f of foes(b)) f.hp = 8_000;
      foe(b).mem.folds = TRAITS.wish.hits - 1;
      if (stunned) foe(b).status.stun = 2;
      return gain(b, 'warrior', 'double', foe(b, 1));
    };
    expect(cost(false)).toBeLessThan(cost(true));
  });

  it('소원으로 되찾을 것이 많을수록, 다 접게 하는 한 대를 더 꺼린다', () => {
    const cost = (hp: number): number => {
      const b = meek(['mage'], ['foldcrane', 'gulgak']);
      hero(b, 'mage').slots = ['fire'];
      foe(b).mem.folds = TRAITS.wish.hits - 1;
      foe(b, 1).hp = hp;
      return gain(b, 'mage', 'fire', foe(b, 1));
    };
    expect(cost(6_000)).toBeLessThan(cost(18_000));
  });

  it('딱지를 뒤집을 수 있으면 뒤집는 한 방을 고른다', () => {
    for (const cls of PARTY) for (const seed of SEEDS) {
      const b = meek([cls], ['ddakji'], 20_000, seed);
      const [u, f] = [hero(b, cls), foe(b)];
      u.slots = { warrior: ['double', 'skysplit'], rogue: ['backstab', 'vital'], mage: ['fire', 'frost'], taoist: ['heal', 'judge'] }[cls] as SkillId[];
      // 가장 센 한 방을 맹공으로 쳐야만, 운이 나빠도 뒤집힌다
      const most = Math.max(...aims(u, f).flatMap((cmd) => blowsOf(b, u, cmd, 'assault')));
      f.hp = f.maxHp = Math.floor((most * 0.92) / TRAITS.flip.at);
      expect(fell(resolveRound(b, choose(b)), f), `${cls}, 씨앗 ${seed}`).toBe(true);
    }
  });

  it('종이개구리는 가까이서 건드리지 않고 멀리서 친다', () => {
    for (const seed of SEEDS) {
      const b = meek(['rogue', 'mage'], ['foldfrog'], 20_000, seed);
      const [r, m] = [hero(b, 'rogue'), hero(b, 'mage')];
      foe(b).atk = Math.round(m.maxHp * 0.8);
      r.slots = ['hide', 'backstab'];
      expect(skillOf(chooseOrders(b, [r]).rogue!), `씨앗 ${seed}`).toBe('backstab');
      // 튀지 않는 것이면 더 센 매복으로 친다
      const c = meek(['rogue', 'mage'], ['gulgak'], 20_000, seed);
      hero(c, 'rogue').slots = ['hide', 'backstab'];
      expect(skillOf(chooseOrders(c, [hero(c, 'rogue')]).rogue!), `씨앗 ${seed}`).toBe('hide');
    }
  });

  it('튕겨 오른 것에 뒷사람이 쓰러질 판이면 성한 사람이 덮쳐질 때보다 더 꺼린다', () => {
    const near = (share: number): number => {
      const b = meek(['warrior', 'mage'], ['foldfrog']);
      const m = hero(b, 'mage');
      foe(b).atk = Math.round(m.maxHp * 0.5);
      m.hp = Math.round(m.maxHp * share);
      return ideasOf(look(b, hero(b, 'warrior'), {}), false).find((i) => i.cmd.kind === 'attack')!.gain;
    };
    expect(near(0.25)).toBeLessThan(near(1));
  });

  it('네 사람이 함께 고를 때, 종이개구리를 눌러 다친 뒷사람을 쓰러뜨리지 않는다', () => {
    for (const seed of SEEDS) {
      const b = meek([...PARTY], ['foldfrog'], 9_000, seed);
      const m = hero(b, 'mage');
      foe(b).atk = Math.round(m.maxHp * 0.6);
      m.hp = Math.round(m.maxHp * 0.3);
      expect(fell(resolveRound(b, choose(b)), m), `씨앗 ${seed}`).toBe(false);
    }
  });

  it('뒷줄이 약할수록 종이개구리를 가까이서 건드리기를 꺼리고, 한 번에 쓰러뜨릴 수 있으면 꺼리지 않는다', () => {
    const near = (share: number, hp = 20_000): number => {
      const b = meek(['warrior', 'mage'], ['foldfrog']);
      Object.assign(foe(b), { hp, atk: 400 });
      const m = hero(b, 'mage');
      m.hp = Math.round(m.maxHp * share);
      return ideasOf(look(b, hero(b, 'warrior'), {}), false).find((i) => i.cmd.kind === 'attack')!.gain;
    };
    expect(near(0.4)).toBeLessThan(near(1));
    expect(near(1)).toBeLessThan(near(1, 1));
    expect(near(0.4, 1)).toBeCloseTo(near(1, 1));
  });

  it('한 번에 쓰러뜨릴 수 있는 종이개구리는 가까이서라도 친다', () => {
    for (const seed of SEEDS) {
      const b = meek(['warrior', 'mage'], ['foldfrog'], 20_000, seed);
      Object.assign(foe(b), { hp: 30, atk: 400 });
      hero(b, 'mage').hp = 100;
      hero(b, 'warrior').slots = [];
      expect(aimOf(chooseOrders(b, [hero(b, 'warrior')]).warrior!), `씨앗 ${seed}`).toBe('e1');
    }
  });

  it('독과 마비와 화상과 쇠약을 실 전화기에게 건다', () => {
    const cases: [ClassId, SkillId, DenMob][] = [['mage', 'shock', 'gulgak'], ['mage', 'ember', 'iol'], ['taoist', 'curse', 'gulgak']];
    for (const [cls, skill, other] of cases) for (const seed of SEEDS) {
      // 나란히 선 적은 더 세거나 같다. 실이 없으면 고를 까닭이 없다
      const b = meek([cls], [other, 'cupphone', other], 20_000, seed);
      for (const f of foes(b)) Object.assign(f, { plan: { kind: 'attack' }, atk: f.mob === 'cupphone' ? 180 : 200 });
      hero(b, cls).slots = [skill];
      const o = choose(b)[cls]!;
      expect([skillOf(o), aimOf(o)], `${skill}, 씨앗 ${seed}`).toEqual([skill, 'e2']);
    }
  });

  it('칼에 바른 독도 실 전화기에게 묻히는 것을 더 친다', () => {
    const value = (mate: DenMob, rowed: boolean): number => {
      const b = meek(['rogue'], [mate, 'gulgak', 'gulgak']);
      hero(b, 'rogue').slots = ['venom'];
      if (rowed) foe(b).row = 0;
      return gain(b, 'rogue', 'venom', foe(b));
    };
    expect(value('cupphone', true)).toBeGreaterThan(value('iol', true));
  });

  // ───────── 산군의 뜰 ─────────

  it('허기와 풀린 끈을 부르는 적을 같은 다른 적보다 먼저 잡는다', () => {
    for (const mob of ['gulgak', 'iol'] as DenMob[]) for (const seed of SEEDS) {
      // 둘 다 이 한 번에 쓰러진다
      const b = meek(['warrior', 'mage', 'taoist'], ['cupphone', mob], 30, seed);
      for (const f of foes(b)) Object.assign(f, { def: 0, plan: { kind: 'attack' } });
      for (const u of living(b, 'ally')) u.hp = Math.round(u.maxHp * 0.6);
      hero(b, 'mage').slots = ['fire'];
      expect(aimOf(chooseOrders(b, [hero(b, 'mage')]).mage!), `${mob}, 씨앗 ${seed}`).toBe('e2');
    }
  });

  it('굴각이 둘이면 하나를 치워도 허기가 걷히지 않으므로 그만큼 덜 친다', () => {
    const value = (mobs: DenMob[]): number => {
      const b = meek(['warrior', 'taoist'], mobs, 300);
      hero(b, 'warrior').hp = 200;
      return worth(b, 'taoist', foe(b), 1_000) - worth(b, 'taoist', foe(b, 1), 1_000);
    };
    expect(value(['gulgak', 'cupphone'])).toBeGreaterThan(0);
    expect(value(['gulgak', 'gulgak'])).toBeCloseTo(0);
  });

  it('이올도 혼자일 때 치우는 것을 둘일 때보다 더 친다', () => {
    const value = (mate: DenMob): number => {
      const b = meek(['warrior', 'taoist'], ['iol', mate], 300);
      return worth(b, 'taoist', foe(b), 1_000);
    };
    expect(value('cupphone')).toBeGreaterThan(value('iol'));
  });

  it('이름이 불린 동료는 나서서 치지 않고, 부르지 않은 턴에는 친다', () => {
    for (const cls of PARTY) for (const seed of SEEDS) {
      const answers = (named: boolean): boolean => {
        const b = meek([cls, cls === 'warrior' ? 'rogue' : 'warrior'], ['gulgak', 'yukhon'], 20_000, seed);
        hero(b, cls).slots = [];
        foe(b, 1).mem.victim = named ? b.units.findIndex((u) => u.uid === cls) + 1 : 0;
        expect(callersOf(b, hero(b, cls)).length, cls).toBe(Number(named));
        const { stance, cmd } = chooseOrders(b, [hero(b, cls)])[cls]!;
        return assails(cmd) && !(cmd.kind === 'attack' && stance === 'counter');
      };
      expect([answers(true), answers(false)], `${cls}, 씨앗 ${seed}`).toEqual([false, true]);
    }
  });

  it('부른 것을 이 한 번에 쓰러뜨릴 수 있으면 나선다', () => {
    for (const seed of SEEDS) {
      const b = meek(['mage', 'warrior'], ['gulgak', 'yukhon'], 20_000, seed);
      const y = foe(b, 1);
      y.hp = 30;
      y.mem.victim = 1;
      hero(b, 'mage').slots = ['fire'];
      const o = chooseOrders(b, [hero(b, 'mage')]).mage!;
      expect(aimOf(o), `씨앗 ${seed}`).toBe(y.uid);
      const ev = resolveRound(b, { mage: o, warrior: WAIT(b) });
      expect(marks(ev, 'charm')).toEqual([]);
    }
  });

  it('부른 것을 쓰러뜨리지 못할 한 대는 꺼리고, 쓰러뜨릴 한 대는 부르지 않았을 때와 똑같이 친다', () => {
    const value = (hp: number, victim: number): number => {
      const b = meek(['mage', 'warrior'], ['gulgak', 'yukhon']);
      const y = foe(b, 1);
      y.hp = hp;
      y.mem.victim = victim;
      hero(b, 'mage').slots = ['fire'];
      return gain(b, 'mage', 'fire', y);
    };
    expect(value(20_000, 1)).toBeLessThan(value(20_000, 0));
    expect(value(30, 1)).toBeCloseTo(value(30, 0));
  });

  it('이름이 불린 사람을 합격기에 데려가는 것을 낮게 친다', () => {
    const value = (victim: number): number => {
      const b = meek(['warrior', 'rogue', 'mage'], ['gulgak', 'yukhon']);
      b.momentum = 100;
      foe(b, 1).mem.victim = victim;
      return comboIdeas(look(b, hero(b, 'warrior'), {}), hero(b, 'rogue'))[0]!.gain;
    };
    // 자리는 1부터 센다. 셋째 사람은 함께 나서지 않는다
    for (const seat of [1, 2]) expect(value(seat), `${seat}번째`).toBeLessThan(value(0));
    expect(value(3)).toBeCloseTo(value(0));
  });

  it('곶감은 쓰러뜨릴 때에만 때린 값을 친다', () => {
    const value = (mob: DenMob, amount: number): number => {
      const b = meek(['mage'], [mob, 'cupphone'], 1_000);
      return worth(b, 'mage', foe(b), amount);
    };
    expect([value('gotgam', 500), value('yukhon', 500) > 0]).toEqual([0, true]);
    expect(value('gotgam', 2_000)).toBeGreaterThan(0);
  });

  it('곶감은 곁의 적이 남아 있는 동안 치지 않는다', () => {
    for (const cls of PARTY) for (const seed of SEEDS) {
      const b = meek([cls], ['gotgam', 'cupphone'], 30, seed);
      for (const f of foes(b)) Object.assign(f, { row: 0, def: 0 });
      hero(b, cls).slots = [];
      expect(aimOf(choose(b)[cls]!), `${cls}, 씨앗 ${seed}`).toBe('e2');
    }
  });

  it('네 사람이 이어 싸우면 곶감이 맨 나중까지 남는다', () => {
    for (const seed of SEEDS) {
      const b = party(['cupphone', 'gotgam'], 41, seed);
      const [other, last] = foes(b) as [Unit, Unit];
      Object.assign(last, { hp: other.maxHp, maxHp: other.maxHp });
      for (let i = 0; i < 8 && other.hp > 0 && !b.over; i++) {
        resolveRound(b, choose(b));
        rested(b);
      }
      expect([other.hp <= 0, last.hp > 0 || last.gone], `씨앗 ${seed}`).toEqual([true, true]);
    }
  });

  // ───────── 종이 호랑이 ─────────

  /** 그냥 맞으면 약한 사람이 쓰러지고 막으면 버틸 만한 공격력 */
  const MIGHT = 1_800;
  /** 네 사람이 종이 호랑이와 이어 싸우며 턴마다 고른 것을 본다. 왕은 쓰러지지 않는다 */
  const bouts = (turns: number, each: (b: Battle, orders: Record<string, Order>) => void, bare: SkillId[] = []): void => {
    for (const seed of SEEDS) {
      const b = without(party(['papertiger'], 40, seed), ...bare);
      for (let i = 0; i < turns; i++) {
        Object.assign(foe(b), { hp: foe(b).maxHp, atk: MIGHT });
        const orders = choose(rested(b));
        each(b, orders);
        resolveRound(b, orders);
        for (const u of b.units) if (u.side === 'ally') u.status = {};
      }
    }
  };

  it('무서운 척하는 턴에는 아무도 수비하거나 쉬지 않는다', () => {
    let shams = 0;
    bouts(6, (b, orders) => {
      if (!bluffing(b, foe(b))) return;
      shams += 1;
      expect(Object.values(orders).filter(cowers), `${b.round}턴`).toEqual([]);
    });
    expect(shams).toBeGreaterThan(4);
  });

  it('다친 채로도 무서운 척에는 겁내지 않는다', () => {
    for (const seed of SEEDS) {
      const b = party(['papertiger'], 40, seed);
      for (let i = 0; i < 9 && !bluffing(b, foe(b)); i++) {
        foe(b).atk = 1;
        resolveRound(rested(b), Object.fromEntries(living(b, 'ally').map((u) => [u.uid, WAIT(b)])));
      }
      expect(bluffing(b, foe(b))).toBe(true);
      for (const u of living(rested(b), 'ally')) Object.assign(u, { hp: Math.round(u.maxHp * 0.4), status: {} });
      expect(Object.values(choose(b)).filter((o) => cowers(o) && !(o.cmd.kind === 'skill' && SKILLS[o.cmd.skill].mend)), `씨앗 ${seed}`).toEqual([]);
    }
  });

  it('정말 덮치는 턴에는 노려지는 사람이 막아 낸다', () => {
    let paws = 0;
    bouts(8, (b, orders) => {
      const { plan } = foe(b);
      if (plan?.kind !== 'skill' || plan.skill !== 'paperpaw') return;
      paws += 1;
      expect(orders[plan.target!]!.stance, `${b.round}턴 ${plan.target}`).toBe('guard');
    }, ['vajra', 'shock', 'roar', 'smoke']);
    expect(paws).toBeGreaterThan(1);
  });

  it('모두를 덮치는 포효가 버거우면 저마다 막아 낸다', () => {
    let roars = 0;
    for (const seed of SEEDS) {
      const b = without(party(['papertiger'], 40, seed), 'vajra', 'shock', 'smoke');
      const { pounce } = rule('papertiger', 'boast');
      Object.assign(foe(b), { atk: MIGHT }).mem.bluff = 0;
      will(foe(b), pounce).tell = { text: '', tone: 'warn' };
      const orders = choose(b);
      expect(Object.values(orders).filter((o) => o.stance !== 'guard'), `씨앗 ${seed}`).toEqual([]);
      roars += used(resolveRound(b, orders), foe(b)).length;
    }
    expect(roars).toBe(SEEDS.length);
  });

  it('겁먹어 자세를 잡지 못하는 동료가 쉬기로 했어도 겁낸 것으로 센다', () => {
    const make = (feared: boolean): Battle => {
      const b = stage({ heroes: PARTY, mobs: ['papertiger'], boss: 'papertiger', level: LEVEL });
      Object.assign(foe(b).mem, { bluff: b.round, gauge: 3 });
      Object.assign(foe(b), { plan: { kind: 'idle' }, atk: 1 });
      if (feared) hero(b, 'rogue').status.fear = 2;
      return b;
    };
    for (const feared of [false, true]) {
      const b = make(feared);
      resolveRound(b, { warrior: WAIT(b), rogue: REST, mage: WAIT(b), taoist: WAIT(b) });
      expect(foe(b).mem.gauge, '규칙은 쉰 사람을 겁낸 것으로 센다').toBe(4);
    }
    // 이미 한 사람이 겁내면 풀이 죽을 것은 없으므로, 나까지 겁내는 값은 한 칸뿐이다
    const value = (feared: boolean): number => {
      const b = make(feared);
      return courtWorth(look(b, hero(b, 'mage'), { rogue: REST }), does({ kind: 'rest' }), 0);
    };
    expect(value(true)).toBeCloseTo(value(false));
  });

  it('앞사람의 불에 구겨질 종이 호랑이 앞에서는 막지 않고 몰아친다', () => {
    for (const seed of SEEDS) {
      const b = without(party(['papertiger'], 40, seed), 'vajra', 'shock');
      const [u, m] = [foe(b), quick(of(b, 'mage'))];
      Object.assign(u.mem, { gauge: 1, bluff: 0 });
      Object.assign(will(u, 'paperroar'), { atk: MIGHT, tell: { text: '', tone: 'warn' } });
      const orders = choose(b, { [m.uid]: cast(m, 'fire', u, 1, 'first') });
      // 고치는 사람은 때리지 않으므로 어느 자세여도 된다
      expect(Object.values(orders).filter((o) => o.cmd.kind === 'rest' || (assails(o.cmd) && cowers(o))), `씨앗 ${seed}`).toEqual([]);
      resolveRound(b, orders);
      expect(has(u, 'broken')).toBe(true);
    }
  });

  // ───────── 산군 ─────────

  const GUISES = rule('sangun', 'guises');
  const NO = { fire: 0, hex: 1, clock: 2, paper: 3 } as const;
  /** 정식 길로 네 번 둔갑시키고 제 모습으로 돌려놓은 뒤, 이 그림자를 두를 때까지 기다린다 */
  const cloaked = (seed: number, no: number, ...bare: SkillId[]): Battle => {
    const b = without(party(['sangun'], 50, seed), ...bare);
    const hush = (): void => {
      for (const u of b.units) if (u.side === 'ally') Object.assign(u, { hp: u.maxHp, mp: u.maxMp, cooldown: {}, status: has(u, 'hexed') ? { hexed: Infinity } : {} });
    };
    const wait = (first?: Order): void => {
      // 그림자를 벗기지 않고 기다리는 동안 쓰러지지 않게 한다
      for (const u of living(b, 'ally')) u.hp = 9_000_000;
      resolveRound(b, Object.fromEntries(living(b, 'ally').map((u, i) => [u.uid, (i === 0 && first) || WAIT(b)])));
      hush();
    };
    for (let i = 0; i <= GUISES.masks.length; i++) {
      const u = foe(b);
      Object.assign(u, { evade: 0, hp: u.mem.stage ? u.mem.brink! + 1 : u.hp });
      wait(hit(u));
    }
    for (let i = 0; i < 4 && cloakOf(foe(b)) !== no; i++) wait();
    expect([foe(b).mob, cloakOf(foe(b))]).toEqual(['sangun', no]);
    b.momentum = 0;
    return b;
  };
  /** 이번 턴에 그림자를 하나 벗겼는지 */
  const sheds = (ev: BattleEvent[]): boolean => all(ev, 'gauge').some((e) => !e.up);
  const rests = (orders: Record<string, Order>): number => Object.values(orders).filter((o) => o.cmd.kind === 'rest').length;

  it('불 그림자 앞에서는 끌 만큼만 함께 쉰다', () => {
    const need = GUISES.douse / rule('flametiger', 'blaze').dirt;
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.fire, 'frost', 'vajra');
      const orders = choose(b);
      expect(rests(orders), `씨앗 ${seed}`).toBe(need);
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  it('먼저 정한 사람이 때리기로 했어도 남은 사람끼리 불 그림자를 끈다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.fire, 'frost', 'vajra');
      const orders = choose(b, { me: hit(foe(b), 'assault') });
      expect(sheds(resolveRound(b, orders)), `씨앗 ${seed}`).toBe(true);
    }
  });

  it('혼자서 끄지 못하는 불 그림자 앞에서 헛되이 쉬지 않는다', () => {
    const b = cloaked(1, NO.fire, 'frost', 'vajra');
    const m = of(b, 'mage');
    const given = Object.fromEntries(living(b, 'ally').filter((u) => u !== m).map((u) => [u.uid, hit(foe(b))]));
    const value = (list: Record<string, Order>): number => courtWorth(look(b, m, list), REST, 0);
    expect(value(given)).toBe(0);
    expect(value({ ...given, me: REST })).toBeGreaterThan(0);
  });

  it('얼음이 있으면 쉬지 않고 얼음으로 불 그림자를 끈다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.fire, 'vajra');
      of(b, 'mage').slots = ['frost', 'hell'];
      const orders = choose(b);
      expect([skillOf(orders[of(b, 'mage').uid]!), rests(orders)], `씨앗 ${seed}`).toEqual(['frost', 0]);
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  it('저주 그림자는 걸린 사람이 쉬어서 벗긴다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.hex, 'vajra', 'shock');
      of(b, 'taoist').slots = ['heal', 'curse'];
      const who = seated(b, foe(b).mem.victim)!;
      const orders = choose(b);
      expect(orders[who.uid]!.cmd.kind, `씨앗 ${seed}`).toBe('rest');
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  it('저주에 걸린 사람이 때리기로 했으면 도사가 정화해 저주 그림자를 벗긴다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.hex, 'vajra', 'shock');
      const [who, t] = [seated(b, foe(b).mem.victim)!, of(b, 'taoist')];
      if (who === t) continue;
      t.slots = ['heal', 'purify'];
      const orders = choose(b, { [who.uid]: hit(foe(b)) });
      expect(skillOf(orders[t.uid]!), `씨앗 ${seed}`).toBe('purify');
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  it('저주에 걸리지 않은 사람은 저주 그림자 때문에 쉬지 않는다', () => {
    const b = cloaked(1, NO.hex);
    const who = seated(b, foe(b).mem.victim)!;
    for (const u of living(b, 'ally')) expect(courtWorth(look(b, u, {}), REST, 0) > 0, u.uid).toBe(u === who);
  });

  it('번개가 있으면 태엽 그림자를 번개로 벗긴다', () => {
    for (const [cls, skill] of [['mage', 'thunder'], ['taoist', 'judge']] as [ClassId, SkillId][]) for (const seed of SEEDS) {
      const b = cloaked(seed, NO.clock, 'vajra', 'shock');
      // 힘으로는 닿지 않는다
      foe(b).hp = foe(b).maxHp = 9_000_000;
      of(b, cls).slots = ['fire', 'heal', skill].filter((id): id is SkillId => id === skill || SKILLS[id as SkillId].cls === cls);
      const orders = choose(b);
      expect(skillOf(orders[of(b, cls).uid]!), `${skill}, 씨앗 ${seed}`).toBe(skill);
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  /** 이 사람이 이번 턴에 왕에게 넣을 수 있는 가장 큰 피해 */
  const top = (b: Battle, u: Unit): number => {
    const to = foe(b);
    const cmds: Command[] = u.slots.filter((id) => (SKILLS[id].blow || SKILLS[id].follows) && !SKILLS[id].later && blockedBy(b, u, id) === null && skillTargets(b, u, id).includes(to)).map((skill) => ({ kind: 'skill', skill, target: to.uid }));
    if (reachable(b, u, 'near').includes(to)) cmds.push({ kind: 'attack', target: to.uid });
    return Math.max(0, ...cmds.map((cmd) => forecast(b, u, { stance: 'assault', cmd }) ?? 0));
  };
  /** 넷이 가장 세게 친 것의 이만한 몫이면 멎는 태엽 그림자를 벗기는 판의 수 */
  const jammed = (share: number): number =>
    SEEDS.filter((seed) => {
      const b = cloaked(seed, NO.clock, 'vajra', 'shock', 'thunder', 'judge');
      const u = foe(b);
      u.hp = u.maxHp = Math.round((sum(living(b, 'ally').map((x) => top(b, x))) * share) / GUISES.jams);
      return sheds(resolveRound(b, choose(b)));
    }).length;

  it('번개가 없으면 몰아쳐서 태엽 그림자를 벗긴다', () => {
    expect(jammed(0.3)).toBe(SEEDS.length);
  });

  it('넷의 힘을 6할만 모아도 멎는 태엽 그림자는 함께 쳐서 벗긴다', () => {
    expect(jammed(0.6)).toBe(SEEDS.length);
  });

  it('종이 그림자 앞에서는 아무도 수비하거나 쉬지 않는다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.paper, 'shock');
      const orders = choose(b);
      expect(Object.values(orders).filter(cowers), `씨앗 ${seed}`).toEqual([]);
      expect(sheds(resolveRound(b, orders))).toBe(true);
    }
  });

  it('가만두면 벗겨질 종이 그림자 앞에서 산군을 마비시켜 벗길 기회를 버리지 않는다', () => {
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.paper);
      expect(of(b, 'mage').slots).toContain('shock');
      expect(sheds(resolveRound(b, choose(b))), `씨앗 ${seed}`).toBe(true);
    }
  });

  it('누가 이미 겁내기로 했으면 종이 그림자가 벗겨질 것으로 치지 않는다', () => {
    const b = cloaked(1, NO.paper);
    const value = (given: Record<string, Order>): number => courtWorth(look(b, of(b, 'mage'), given), hit(foe(b)), 100);
    expect(value({ me: hit(foe(b)) })).toBeGreaterThan(0);
    for (const o of [REST, hit(foe(b), 'guard')]) expect(value({ me: o })).toBe(0);
  });

  it('네 사람이 이어 싸우는 동안 혼자만 쉬어 불 그림자를 놓치는 일이 없다', () => {
    let fires = 0;
    for (const seed of SEEDS) {
      const b = cloaked(seed, NO.fire, 'frost', 'vajra');
      for (let i = 0; i < 8; i++) {
        const u = foe(b);
        Object.assign(u, { hp: u.maxHp, atk: MIGHT });
        const orders = choose(rested(b));
        const lit = cloakOf(u) === NO.fire;
        const ev = resolveRound(b, orders);
        if (!lit) continue;
        fires += 1;
        expect(sheds(ev) || rests(orders) === 0, `씨앗 ${seed}, ${b.round}턴`).toBe(true);
      }
    }
    expect(fires).toBeGreaterThanOrEqual(SEEDS.length);
  });

  it('주저앉은 산군은 막거나 쉬지 않고 몰아친다', () => {
    const b = cloaked(1, NO.fire);
    const u = foe(b);
    Object.assign(u, { form: 1, plan: { kind: 'idle' }, tell: { text: GUISES.down, tone: 'info' } });
    Object.assign(u.mem, { down: 2, cloaks: 0, gauge: 0 });
    u.status.broken = 2;
    const orders = choose(b);
    expect(strikers(b, u, orders).length).toBeGreaterThanOrEqual(2);
    // 고치는 사람은 때리지 않으므로 어느 자세여도 된다
    expect(Object.values(orders).filter((o) => o.cmd.kind === 'rest' || (assails(o.cmd) && cowers(o)))).toEqual([]);
  });

  // ───────── 멈추지 않는지 ─────────

  it('새 사냥터의 어느 무리 앞에서도 판단이 멈추지 않고, 고르는 동안 싸움을 바꾸지 않는다', () => {
    const groups = DEEP.flatMap((id): (readonly MobId[])[] => [...DENS[id].floor.groups]);
    for (const [i, mobs] of groups.entries()) {
      const b = party([...mobs], 45, i + 1);
      const was = structuredClone(b);
      const orders = i % 2 === 0 ? autoAll(b) : noviceAll(b);
      expect(b, mobs.join()).toEqual(was);
      expect(Object.keys(orders).sort()).toEqual(living(b, 'ally').map((u) => u.uid).sort());
      resolveRound(b, orders);
    }
  });

  it('혼자 남아도 두 호랑이의 모든 모습 앞에서 명령을 고른다', () => {
    for (const king of ['papertiger', 'sangun'] as KingId[]) for (const cls of PARTY) {
      const b = stage({ heroes: [cls], mobs: [king], boss: king, level: LEVEL, seed: 3 });
      const seen = new Set<string>();
      for (let i = 0; i < 16 && !b.over; i++) {
        const [u, f] = [hero(b, cls), foe(b)];
        Object.assign(u, { hp: 90_000, maxHp: 90_000 });
        Object.assign(f, { evade: 0, hp: f.mem.stage ? Math.min(f.hp, f.mem.brink! + 1) : f.hp });
        seen.add(f.mob!);
        const order = choose(b)[cls]!;
        expect(order, `${king} ${cls}`).toBeDefined();
        // 고른 것과 때리는 것을 번갈아 해 모습을 모두 거친다
        resolveRound(b, { [cls]: i % 2 === 0 ? order : hit(f) });
      }
      expect(seen.size, `${king} ${cls}`).toBe(king === 'sangun' ? GUISES.masks.length + 1 : 1);
    }
  });

  it('굳거나 홀린 동료가 섞여도 산군 앞에서 명령을 고른다', () => {
    for (const no of Object.values(NO)) {
      const b = cloaked(1, no);
      const [a, c, d] = living(b, 'ally') as [Unit, Unit, Unit];
      a.status.stun = 2;
      c.status.charm = 2;
      d.status.fear = 2;
      const orders = choose(b);
      expect(Object.keys(orders)).toHaveLength(living(b, 'ally').length);
      resolveRound(b, orders);
    }
  });
});

describe('깊은 층의 앞일을 그린 것', () => {
  type Make = (b: Battle) => Partial<Record<ClassId, Order>>;
  /** 전사, 도적, 주술사가 차례로 움직이고 도사가 그 뒤를 그려 본다. 적은 맨 나중에 움직인다 */
  const ready = (b: Battle, hp?: number): Battle => {
    for (const f of foes(b)) Object.assign(f, { ...(hp ? { hp, maxHp: hp } : {}), atk: 60, def: 0, evade: 0, crit: 0, spd: 1, stance: 'normal' });
    PARTY.forEach((cls, i) => Object.assign(hero(b, cls), { spd: 90_000 / 5 ** i, crit: 0, evade: 0, leech: 0, hp: hero(b, cls).maxHp, mp: Math.round(hero(b, cls).maxMp * 0.7), cooldown: {} }));
    return b;
  };
  const scene = (mobs: MobId[], king?: KingId, seed = 3): Battle => {
    const b = ready(stage({ heroes: PARTY, mobs, boss: king, level: 44, seed, more: { bag: EMPTY } }), 9_000);
    for (const f of foes(b)) Object.assign(f, { plan: { kind: 'idle' }, tell: null });
    return b;
  };
  /** 산군을 정식 길로 이만큼 둔갑시킨다 */
  const guise = (times: number, seed = 3): Battle => {
    const b = stage({ heroes: PARTY, mobs: ['sangun'], boss: 'sangun', level: 44, seed, more: { bag: EMPTY } });
    for (let i = 0; i < times; i++) {
      const u = foe(b);
      Object.assign(u, { evade: 0, atk: 1, hp: u.mem.stage ? u.mem.brink! + 1 : u.hp });
      for (const x of living(b, 'ally')) x.status = {};
      resolveRound(b, { ...Object.fromEntries(PARTY.map((c) => [c, hit(u, 'counter')])), warrior: hit(u) });
    }
    expect(foe(b).mem.stage ?? 0).toBe(times);
    return ready(b);
  };
  interface Trace {
    name: string;
    maxHp: number;
    hp: number;
    mp: number;
    folds: number;
    form: number;
    status: string[];
  }
  const traced = (u: Unit): Trace => ({ name: u.name, maxHp: u.maxHp, hp: u.hp, mp: Math.round(u.mp), folds: u.mem.folds ?? 0, form: u.form, status: Object.keys(u.status).sort() });
  /** 도사의 차례가 오기 직전까지 벌어진 일을 되짚은 모습. 접은 학의 수는 사건에 없어 견주지 않는다 */
  const played = (was: Battle, ev: BattleEvent[]): Record<string, Trace> => {
    const out: Record<string, Trace> = Object.fromEntries(was.units.map((u) => [u.uid, traced(u)]));
    for (const e of ev) {
      if (e.t === 'act' && e.uid === 'taoist') break;
      if (e.t === 'become') out[e.uid] = traced(e.unit);
      if (e.t === 'damage' || e.t === 'heal') out[e.uid]!.hp = e.hp;
      if (e.t === 'down') Object.assign(out[e.uid]!, { hp: 0, status: [] });
      if (e.t === 'mp') out[e.uid]!.mp = Math.round(e.mp);
      if (e.t === 'form') out[e.uid]!.form = e.form;
      if (e.t === 'status') out[e.uid]!.status = [...out[e.uid]!.status.filter((s) => s !== e.status), ...(e.on ? [e.status] : [])].sort();
    }
    return out;
  };
  /** 도사의 차례가 오기 직전의 막대 */
  const gauged = (was: Battle, ev: BattleEvent[]): number | undefined => {
    const end = ev.findIndex((e) => e.t === 'act' && e.uid === 'taoist');
    return all(ev.slice(0, end), 'gauge').at(-1)?.now ?? foe(was).mem.gauge;
  };
  /** 그린 것과 치른 것을 견준다. 피해는 운에 따라 7%까지 달라진다 */
  const alike = (b: Battle, make: Make, slack = 0.08): { ev: BattleEvent[]; drawn: Battle; gauge: number | undefined } => {
    const given: Record<string, Order> = { warrior: hit(foe(b), 'counter'), rogue: hit(foe(b), 'counter'), mage: hit(foe(b), 'counter'), ...make(b) };
    const was = structuredClone(b);
    const drawn = look(b, hero(b, 'taoist'), given, REST).b;
    const ev = resolveRound(b, { ...given, taoist: REST });
    const real = played(was, ev);
    for (const u of was.units) {
      const [guess, done] = [traced(unitOf(drawn, u.uid)), real[u.uid]!];
      const most = Math.max(Math.abs(guess.hp - u.hp), Math.abs(done.hp - u.hp));
      expect(Math.abs(guess.hp - done.hp), `${u.name}의 체력이 ${Math.round(guess.hp - u.hp)} 달라진다고 보았는데 ${done.hp - u.hp} 달라졌다`).toBeLessThanOrEqual(3 + slack * most);
      if (done.hp > 0) expect({ ...guess, hp: 0, folds: 0, status: guess.status.filter((s) => s !== 'steady') }, u.name).toEqual({ ...done, hp: 0, folds: 0 });
    }
    return { ev, drawn, gauge: gauged(was, ev) };
  };
  const SCENES: [string, Make][] = [
    ['가까이서 셋이 침', (b) => ({ warrior: hit(foe(b)), rogue: hit(foe(b)), mage: hit(foe(b)) })],
    ['멀리서 침', (b) => ({ rogue: cast(hero(b, 'rogue'), 'backstab', foe(b)), mage: cast(hero(b, 'mage'), 'fire', foe(b)) })],
    ['모두를 때림', (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake'), mage: cast(hero(b, 'mage'), 'thunder') })],
    ['여러 번 치고 독을 묻힘', (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)), rogue: cast(hero(b, 'rogue'), 'venom', foe(b)) })],
    ['얼리고 굳힘', (b) => ({ rogue: hit(foe(b)), mage: cast(hero(b, 'mage'), 'frost', foe(b)) })],
  ];

  it.each(FRESH)('%s: 셋이 무엇을 하든 그린 것이 실제와 같다', (mob) => {
    for (const seed of [3, 11]) for (const [name, make] of SCENES) {
      const b = scene([mob, 'cupphone', mob], undefined, seed);
      for (const f of foes(b)) f.row = 0;
      const { ev } = alike(b, make);
      expect(all(ev, 'damage').length, name).toBeGreaterThan(0);
    }
  });

  it('종이학이 다 접어 소원을 비는 것과, 그 학이 먼저 쓰러져 빌지 못하는 것까지 그린다', () => {
    const lost = (hp: number): number => {
      const b = scene(['foldcrane', 'gulgak']);
      Object.assign(foe(b), { hp, mem: { ...foe(b).mem, folds: TRAITS.wish.hits - 1 } });
      foe(b, 1).hp = 3_000;
      const { drawn } = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
      return foe(drawn, 1).hp;
    };
    expect(lost(5_000)).toBe(3_000 + 9_000 * TRAITS.wish.by);
    expect(lost(10)).toBe(3_000);
  });

  it('접은 학의 수가 실제와 같다', () => {
    const b = scene(['foldcrane', 'gulgak', 'gulgak']);
    const make: Make = (x) => ({ warrior: cast(hero(x, 'warrior'), 'double', foe(x, 1)), rogue: hit(foe(x, 1)), mage: cast(hero(x, 'mage'), 'thunder') });
    foe(b).mem.folds = -100;
    const { drawn } = alike(b, make);
    expect(foe(drawn).mem.folds).toBeGreaterThan(-96);
    expect(foe(drawn).mem.folds).toBe(foe(b).mem.folds);
  });

  it('딱지가 뒤집혀 쓰러지는 것과, 약하게 쳐서 버티는 것까지 그린다', () => {
    const left = (share: number): number => {
      const b = scene(['ddakji', 'gulgak']);
      const f = foe(b);
      f.hp = f.maxHp = Math.round((forecast(b, hero(b, 'warrior'), hit(f))! * share) / TRAITS.flip.at);
      return foe(alike(b, (x) => ({ warrior: hit(foe(x)) })).drawn).hp;
    };
    expect(left(0.8)).toBe(0);
    expect(left(1.2)).toBeGreaterThan(0);
  });

  it('운이 나쁘면 뒤집히지 않을 딱지를 확실히 쓰러진 것으로 치지 않는다', () => {
    const rest = (share: number): number => {
      const b = scene(['ddakji', 'gulgak']);
      const f = foe(b);
      f.hp = f.maxHp = Math.round((forecast(b, hero(b, 'warrior'), hit(f))! * share) / TRAITS.flip.at);
      return look(b, hero(b, 'taoist'), { warrior: hit(f) }).onTurn.get(f.uid)!;
    };
    expect(rest(0.9)).toBe(0);
    expect(rest(0.98)).toBeGreaterThan(0);
  });

  it('튕겨 오른 종이개구리가 뒷줄에서 가장 약해진 사람을 한 번만 덮치는 것까지 그린다', () => {
    const b = scene(['foldfrog']);
    hero(b, 'taoist').hp -= 50;
    const { ev, drawn } = alike(b, (x) => ({ warrior: hit(foe(x)), rogue: hit(foe(x)) }));
    expect(used(ev, foe(b))).toHaveLength(1);
    expect(hero(drawn, 'taoist').hp).toBeLessThan(hero(drawn, 'taoist').maxHp - 50);
  });

  it('실을 타고 상태가 옮는 것과, 허기와 끈이 걷히는 것까지 그린다', () => {
    const { drawn } = alike(scene(['cupphone', 'gulgak', 'iol']), (x) => ({ mage: cast(hero(x, 'mage'), 'shock', foe(x)) }));
    expect(foes(drawn).map((f) => has(f, 'stun'))).toEqual([true, true, true]);
    expect(PARTY.some((c) => has(hero(drawn, c), 'starved') || has(hero(drawn, c), 'unstrung'))).toBe(false);
  });

  it('이름이 불린 앞사람이 나서서 홀리는 것까지 그린다', () => {
    const b = scene(['yukhon', 'gulgak']);
    foe(b).mem.victim = 1;
    const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x, 1)) }));
    expect(has(hero(drawn, 'warrior'), 'charm')).toBe(true);
  });

  it('곶감이 쓰러지면 곁의 적이 다시 세지는 것까지 그린다', () => {
    const threat = (hp: number): number => {
      const b = scene(['gotgam', 'gulgak']);
      foe(b).hp = hp;
      Object.assign(foe(b, 1), { plan: { kind: 'attack', target: 'taoist' }, tell: { text: '', tone: 'info' } });
      return look(b, hero(b, 'taoist'), { mage: cast(hero(b, 'mage'), 'fire', foe(b)) }).threats.filter((t) => t.from === 'e2').reduce((n, t) => n + t.amount, 0);
    };
    expect(threat(9_000) / threat(1)).toBeCloseTo(1 - TRAITS.dread.by, 1);
  });

  // ───────── 두 호랑이 ─────────

  it('종이 호랑이가 불에 데어 한 칸 주는 것까지 그린다', () => {
    const { drawn, gauge } = alike(scene(['papertiger'], 'papertiger'), (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
    expect(gauge).toBe(rule('papertiger', 'boast').rests - rule('papertiger', 'boast').chars);
    expect(foe(drawn).mem.gauge).toBe(gauge);
  });

  it('마지막 한 칸이 타서 종이 호랑이가 구겨지는 것까지 그린다', () => {
    const b = scene(['papertiger'], 'papertiger');
    foe(b).mem.gauge = 1;
    const { drawn } = alike(b, (x) => ({ mage: cast(hero(x, 'mage'), 'fire', foe(x)) }));
    expect(has(foe(drawn), 'broken')).toBe(true);
  });

  it('불이 아니면 종이 호랑이 앞의 일이 실제와 같다', () => {
    for (const sham of [false, true]) for (const [name, make] of SCENES.filter(([n]) => n !== '멀리서 침')) {
      const b = scene(['papertiger'], 'papertiger');
      if (sham) Object.assign(foe(b).mem, { bluff: b.round, soft: rule('papertiger', 'boast').open });
      const { drawn, gauge } = alike(b, make);
      expect(foe(drawn).mem.gauge, name).toBe(gauge);
    }
  });

  it('처음 맞은 산군이 둔갑하는 것과, 모습마다 문턱에서 다음 모습이 되는 것까지 그린다', () => {
    const { masks } = rule('sangun', 'guises');
    for (let no = 0; no <= masks.length; no++) {
      const b = guise(no);
      const u = foe(b);
      if (no > 0) u.hp = u.mem.brink! + 5;
      const { drawn } = alike(b, (x) => ({ warrior: hit(foe(x)) }));
      expect([foe(drawn).mob, foe(drawn).mem.stage], `${no}번째`).toEqual([masks[no]?.id ?? 'sangun', no + 1].map((x, i) => (no === masks.length + 1 && i === 1 ? no : x)));
    }
  });

  it('산군이 빌린 모습마다 그 호랑이의 막대가 실제와 같다', () => {
    const { masks } = rule('sangun', 'guises');
    // 종이 호랑이의 불은 따로 본다
    for (let no = 1; no < masks.length; no++) for (const [name, make] of [...SCENES, ['쉼', () => ({ warrior: REST, rogue: REST })] as [string, Make]]) {
      const b = guise(no);
      const { drawn, gauge } = alike(b, make);
      expect(foe(drawn).mem.gauge, `${masks[no - 1]!.id} ${name}`).toBe(gauge);
    }
  });

  /** 도사가 맨 먼저 고른다. 나머지 셋은 도사보다 늦고 산군보다 먼저 움직인다 */
  const ahead = (no: number, make: Make, hp?: number): { drawn: number; real: number } => {
    const b = guise(5);
    for (let i = 0; i < 5 && cloakOf(foe(b)) !== no; i++) {
      resolveRound(b, Object.fromEntries(PARTY.map((c) => [c, hit(foe(b), 'counter')])));
      for (const u of living(b, 'ally')) Object.assign(u, { hp: u.maxHp, status: has(u, 'hexed') ? { hexed: Infinity } : {} });
    }
    const u = foe(ready(b));
    expect(cloakOf(u)).toBe(no);
    if (hp) u.hp = u.maxHp = hp;
    quick(hero(b, 'taoist')).spd = 9_999_999;
    const given: Record<string, Order> = { warrior: hit(u, 'counter'), rogue: hit(u, 'counter'), mage: hit(u, 'counter'), ...make(b) };
    const drawn = foe(look(b, hero(b, 'taoist'), given).b).mem.gauge!;
    const ev = resolveRound(b, { ...given, taoist: hit(u, 'counter') });
    const boss = ev.findIndex((e) => (e.t === 'act' || e.t === 'mobskill') && e.uid === u.uid);
    return { drawn, real: all(boss < 0 ? ev : ev.slice(0, boss), 'gauge').at(-1)?.now ?? rule('sangun', 'guises').masks.length };
  };
  const FULL = rule('sangun', 'guises').masks.length;

  it('나보다 늦게 쉬거나 얼릴 사람들이 불 그림자를 끄는 것까지 그린다', () => {
    expect(ahead(0, () => ({ warrior: REST, rogue: REST }))).toEqual({ drawn: FULL - 1, real: FULL - 1 });
    expect(ahead(0, (b) => ({ mage: cast(hero(b, 'mage'), 'frost', foe(b)) }))).toEqual({ drawn: FULL - 1, real: FULL - 1 });
    expect(ahead(0, () => ({ warrior: REST }))).toEqual({ drawn: FULL, real: FULL });
  });

  it('나보다 늦게 쉬는 사람의 저주가 걷히는 것까지 그린다', () => {
    const { drawn, real } = ahead(1, () => ({ warrior: REST, rogue: REST, mage: REST }));
    expect(drawn).toBe(real);
  });

  it('나보다 늦게 크게 칠 사람이 태엽 그림자를 벗기는 것까지 그린다', () => {
    expect(ahead(2, (b) => ({ warrior: hit(foe(b)) }), 500)).toEqual({ drawn: FULL - 1, real: FULL - 1 });
  });

  it('나보다 늦게 떨어질 번개가 태엽 그림자를 벗기는 것까지 그린다', () => {
    expect(ahead(2, (b) => ({ mage: cast(hero(b, 'mage'), 'thunder') }), 9_000_000)).toEqual({ drawn: FULL - 1, real: FULL - 1 });
  });

  it('맨 나중에 움직이지 않는 왕 앞에서는 나보다 늦은 사람의 일이 아직 막대에 없다', () => {
    for (const king of ['cursetiger', 'stargazer', 'mammoth'] as KingId[]) {
      const b = scene([king], king);
      quick(hero(b, 'taoist')).spd = 9_999_999;
      const was = foe(b).mem.gauge;
      expect(foe(look(b, hero(b, 'taoist'), { warrior: hit(foe(b)) }).b).mem.gauge, king).toBe(was);
      // 먼저 움직이면 바뀐다
      quick(hero(b, 'warrior')).spd = 99_999_999;
      expect(foe(look(b, hero(b, 'taoist'), { warrior: hit(foe(b)) }).b).mem.gauge, king).not.toBe(was);
    }
  });

  it('그려 보는 동안 진짜 싸움과 난수는 그대로다', () => {
    for (const no of [0, 2, 4, 5]) {
      const b = guise(no);
      const mage = cast(hero(b, 'mage'), 'fire', foe(b));
      const was = structuredClone(b);
      for (const stance of STANCE_IDS) look(b, hero(b, 'taoist'), { warrior: hit(foe(b), stance), mage });
      expect(b).toEqual(was);
    }
  });
});
