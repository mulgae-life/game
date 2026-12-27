import { describe, expect, it } from 'vitest';
import { aimable, canAct, forecast, has, living, reachable } from '../src/core/battle';
import type { Battle, BattleEvent, ClassId, DenMob, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { MOBS } from '../src/data/mobs';
import { MOB_SKILLS, STANCES } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import { all, at, blow, cast, damage, does, fell, foe, foes, forms, frail, freeze, hardy, hero, hit, marks, near, PARTY, pit, plan, prey, quick, REST, said, stage, still, sum, tough, traitIn, turn, until, used, will } from './kit';

// 이무기 늪 둘레 몹의 성질

describe('빨아 모으기', () => {
  const { by } = TRAITS.siphon;
  const swamp = (): Battle => hardy(pit(['warrior', 'mage'], ['gnat', 'dragonfly']));
  /** 모기가 전사를 한 번 문다 */
  const sip = (b: Battle): BattleEvent[] => {
    freeze(b);
    Object.assign(foe(b), { atk: 1_000, spd: 1, plan: { kind: 'attack' } });
    return turn(b);
  };
  const healed = (ev: BattleEvent[], uid: string): number[] => all(ev, 'heal').filter((e) => e.uid === uid).map((e) => e.amount);
  /** 남은 잠자리를 치느라 쉬지 않는 사람들 */
  const busy = (b: Battle): Partial<Record<ClassId, Order>> => ({ warrior: hit(foe(b, 1)), mage: hit(foe(b, 1)) });

  it('문 피해의 정해진 몫을 배에 모았다가, 쓰러지면 가장 다친 사람에게 돌려준다', () => {
    const b = swamp();
    const u = foe(b);
    const [one, two] = [sip(b), sip(b)];
    expect([forms(one, u), forms(two, u)]).toEqual([[1], []]);
    hero(b, 'mage').hp = 1;
    const ev = still(b, { ...busy(b), warrior: hit(frail(u)) });
    expect(healed(ev, 'warrior')).toEqual([]);
    expect(near(healed(ev, 'mage')[0]!, sum([one, two].flatMap((x) => damage(x, hero(b, 'warrior')))) * by, 0.001)).toBe(true);
  });

  it('기술로 문 것도 모은다', () => {
    const b = swamp();
    const u = will(Object.assign(foe(b), { atk: 1_000, spd: 1 }), 'strawpoke', 'mage');
    const taken = sum(damage(turn(b), hero(b, 'mage')));
    hero(b, 'mage').hp = 1;
    expect(near(healed(still(b, { ...busy(b), warrior: hit(frail(u)) }), 'mage')[0]!, taken * by, 0.001)).toBe(true);
  });

  it('무적에 막혔으면 배가 비어 돌려줄 것이 없다', () => {
    const b = swamp();
    const u = foe(b);
    hero(b, 'warrior').status.vajra = 2;
    sip(b);
    expect(u.form).toBe(0);
    hero(b, 'mage').hp = 1;
    expect(healed(still(b, { ...busy(b), warrior: hit(frail(u)) }), 'mage')).toEqual([]);
  });

  it('독과 화상과 합격기로 쓰러뜨려도 돌려준다', () => {
    for (const way of ['poison', 'burn', 'combo'] as const) {
      const b = swamp();
      const u = foe(b);
      sip(b);
      hero(b, 'mage').hp = 1;
      frail(u);
      if (way !== 'combo') Object.assign(u, { status: { [way]: 3 }, sting: { [way]: 50 } });
      b.momentum = 100;
      const ev = still(b, way === 'combo' ? { warrior: does({ kind: 'combo', combo: 'flamesword', mate: 'mage' }) } : busy(b));
      expect([fell(ev, u), healed(ev, 'mage').length], way).toEqual([true, 1]);
    }
  });

  it('다친 사람이 없으면 되찾았다고 알리지 않는다', () => {
    const b = swamp();
    const u = foe(b);
    sip(b);
    hardy(b);
    const ev = still(b, { ...busy(b), warrior: hit(frail(u)) });
    expect([fell(ev, u), all(ev, 'heal'), said(ev).includes('되찾았다')]).toEqual([true, [], false]);
  });
});

describe('들러붙기', () => {
  const { by, most } = TRAITS.stick;
  const swarm = (heroes: ClassId[] = ['warrior', 'rogue']): Battle => {
    const b = hardy(pit(heroes, ['horsefly', 'wriggler']), 1_000_000);
    foe(b).atk = 1_000;
    return b;
  };
  /** 등에가 우리가 모두 움직인 다음에 이 사람을 문다 */
  const suck = (b: Battle, whom: ClassId, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    freeze(b);
    Object.assign(foe(b), { spd: 1, plan: { kind: 'attack', target: whom } });
    return turn(b, orders);
  };
  /** 붙지 않은 채 한 번 물 때에 견준 배율 */
  const depth = (b: Battle, ev: BattleEvent[], whom: ClassId, bare: number): number => sum(damage(ev, hero(b, whom))) / bare;

  it('이어서 물 때마다 더 아프게 물되, 끝이 있다', () => {
    const b = swarm(['warrior']);
    const bare = blow(b, foe(b), hero(b, 'warrior'), 'normal');
    for (let i = 0; i < 5; i++) expect(near(depth(b, suck(b, 'warrior'), 'warrior', bare), Math.min(most, 1 + by * i), 0.08), `${i}번째`).toBe(true);
  });

  it('들러붙은 사람을 계속 노리고, 누구인지 미리 알린다', () => {
    const b = swarm(['warrior', 'rogue']);
    const u = foe(b);
    suck(b, 'rogue');
    for (let i = 0; i < 8; i++) {
      expect([u.tell?.text, u.tell?.target]).toEqual(['들러붙었다', 'rogue']);
      expect(prey(turn(b), u)).toEqual(['rogue']);
    }
  });

  it('수비로 받거나 무적이면 떨어져 처음부터 다시 문다', () => {
    const wards: ((b: Battle) => Order)[] = [() => does({ kind: 'rest' }, 'guard'), (b) => {
      hero(b, 'warrior').status.vajra = 1;
      return REST;
    }];
    for (const ward of wards) {
      const b = swarm(['warrior']);
      const bare = blow(b, foe(b), hero(b, 'warrior'), 'normal');
      for (let i = 0; i < 3; i++) suck(b, 'warrior');
      suck(b, 'warrior', { warrior: ward(b) });
      expect(foe(b).tell?.text).not.toBe('들러붙었다');
      expect(near(depth(b, suck(b, 'warrior'), 'warrior', bare), 1, 0.08)).toBe(true);
    }
  });

  it('호령하면 그 사람에게 옮겨 붙어 처음부터 문다', () => {
    const b = swarm();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const bare = blow(b, u, w, 'normal');
    for (let i = 0; i < 3; i++) suck(b, 'rogue');
    const ev = suck(b, 'rogue', { warrior: cast(w, 'roar') });
    expect(prey(ev, u)).toEqual(['warrior']);
    expect(near(depth(b, ev, 'warrior', bare * STATUSES.taunt.takes), 1, 0.08)).toBe(true);
    delete w.status.taunt;
    expect(u.tell?.target).toBe('warrior');
    expect(near(depth(b, suck(b, 'warrior'), 'warrior', bare), 1 + by, 0.08)).toBe(true);
  });

  it('호령한 사람이 수비로 받으면, 붙어 있던 사람에게서 떨어졌다고 알린다', () => {
    const b = swarm();
    const [w, r] = [hero(b, 'warrior'), hero(b, 'rogue')];
    suck(b, 'rogue');
    const ev = suck(b, 'rogue', { warrior: cast(w, 'roar', undefined, 1, 'guard') });
    expect([said(ev).includes(`${r.name}에게서 떨어졌다`), said(ev).includes(`${w.name}에게서 떨어졌다`)]).toEqual([true, false]);
  });

  it('들러붙은 사람을 다른 적이 쓰러뜨려도 떨어져, 되살아난 사람을 처음부터 문다', () => {
    const b = swarm();
    const r = hero(b, 'rogue');
    const bare = blow(b, foe(b), r, 'normal');
    for (let i = 0; i < 3; i++) suck(b, 'rogue');
    r.hp = 1;
    freeze(b);
    foe(b, 1).plan = { kind: 'attack', target: 'rogue' };
    expect(fell(turn(b), r)).toBe(true);
    r.hp = r.maxHp;
    expect(near(depth(b, suck(b, 'rogue'), 'rogue', bare), 1, 0.08)).toBe(true);
  });

  it('들러붙은 사람이 쓰러졌으면 다른 사람에게 붙어 있다고 알리지 않는다', () => {
    const b = swarm();
    suck(b, 'rogue');
    hero(b, 'rogue').hp = 0;
    still(b);
    expect(foe(b).tell?.text).not.toBe('들러붙었다');
  });
});

describe('앞지르기', () => {
  /** 잠자리가 무는 턴. 빠르기는 앞뒤를 가르려고 직접 정한다 */
  const dash = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    freeze(b);
    Object.assign(foe(b), { spd: 100, plan: { kind: 'attack' } });
    return turn(b, orders);
  };
  const pond = (heroes: ClassId[]): Battle => hardy(pit(heroes, ['dragonfly', 'wriggler']));

  it('아직 움직이지 않은 사람만 문다', () => {
    const b = pond(['warrior', 'rogue']);
    quick(hero(b, 'warrior'));
    for (let i = 0; i < 8; i++) expect(prey(dash(b), foe(b))).toEqual(['rogue']);
    // 뒷줄까지 닿는 기술도 마찬가지다
    const c = pond(PARTY);
    for (const cls of ['warrior', 'rogue', 'mage'] as const) quick(hero(c, cls));
    for (let i = 0; i < 8; i++) {
      freeze(c);
      will(Object.assign(foe(c), { spd: 100 }), 'flagdash');
      expect(prey(turn(c), foe(c))).toEqual(['taoist']);
    }
  });

  it('모두 선공으로 먼저 움직였거나 얼어서 늦으면 허탕을 친다', () => {
    const b = pond(['warrior', 'rogue']);
    const first = does({ kind: 'rest' }, 'first');
    const [fast, cold] = [dash(b, { warrior: first, rogue: first }), (foe(b).status.frost = 2, dash(b))];
    expect([fast, cold].map((ev) => [prey(ev, foe(b)), living(b, 'ally').flatMap((u) => damage(ev, u))])).toEqual([[[], []], [[], []]]);
  });

  it('이미 움직인 사람이 호령해도 끌리지 않는다', () => {
    const b = pond(['warrior', 'rogue']);
    expect(prey(dash(b, { warrior: cast(hero(b, 'warrior'), 'roar') }), foe(b))).toEqual(['rogue']);
    // 지난 턴의 호령이 남아 있고 아직 움직이지 않았으면 끌린다
    expect(has(hero(b, 'warrior'), 'taunt')).toBe(true);
    expect(prey(dash(b), foe(b))).toEqual(['warrior']);
  });

  it('합격기로 함께 나선 사람도 이미 움직인 것이다', () => {
    const b = pond(['warrior', 'taoist']);
    b.momentum = 100;
    const ev = dash(b, { warrior: does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' }) });
    expect([all(ev, 'combo').length, prey(ev, foe(b))]).toEqual([1, []]);
  });

  it('숨은 사람이 아직 움직이지 않았으면 모두 먼저 움직였다고 알리지 않는다', () => {
    const b = pond(['warrior', 'rogue']);
    quick(hero(b, 'warrior'));
    hero(b, 'rogue').status.hide = 3;
    const ev = dash(b);
    expect([prey(ev, foe(b)), said(ev).includes('모두 먼저 움직여')]).toEqual([[], false]);
  });

  it('굳어서 움직이지 못한 사람은 문다', () => {
    const b = pond(['warrior', 'rogue']);
    for (const cls of ['warrior', 'rogue'] as const) quick(hero(b, cls));
    hero(b, 'warrior').status.stun = 1;
    expect(prey(dash(b), foe(b))).toEqual(['warrior']);
  });
});

describe('물고 늘어지기', () => {
  const { at: share, turns } = TRAITS.grip;
  const river = (heroes: ClassId[] = ['warrior', 'rogue', 'taoist'], mobs: DenMob[] = ['croc', 'piranha']): Battle => hardy(pit(heroes, mobs), 1_000_000);
  /** 이 악어가 이 사람을 문다. 우리가 모두 움직인 다음이다 */
  const chomp = (b: Battle, whom: ClassId, orders: Partial<Record<ClassId, Order>> = {}, u = foe(b)): BattleEvent[] => {
    freeze(b);
    Object.assign(u, { spd: 1, plan: { kind: 'attack', target: whom } });
    return turn(b, orders);
  };
  /** 이 명령 한 대가 최대 체력의 이만한 몫을 깎게 악어의 체력을 맞춘다 */
  const sized = (b: Battle, from: Unit, order: Order, part: number, u = foe(b)): void => {
    const hp = Math.round(forecast(b, from, order)! / part);
    Object.assign(u, { hp, maxHp: hp });
  };

  it('물린 사람은 정해진 턴 동안 문 것만 겨눌 수 있다', () => {
    const b = river();
    const [u, r] = [foe(b), hero(b, 'rogue')];
    expect(marks(chomp(b, 'rogue'), 'bitten')).toEqual(['rogue']);
    for (let i = 0; i < turns; i++) {
      expect([aimable(b, r, 'any'), aimable(b, hero(b, 'taoist'), 'any')], `${i}`).toEqual([[u], foes(b)]);
      still(b);
    }
    expect([has(r, 'bitten'), aimable(b, r, 'any')]).toEqual([false, foes(b)]);
  });

  it('기술로 물어도 물린다', () => {
    const b = river();
    freeze(b);
    will(Object.assign(foe(b), { spd: 1 }), 'chompdown', 'rogue');
    expect(marks(turn(b), 'bitten')).toEqual(['rogue']);
  });

  it('다른 적을 치려 해도 문 것을 치고, 모두를 때리는 기술은 모두에게 닿는다', () => {
    const b = river(['warrior', 'rogue']);
    const [u, fish] = [foe(b), foe(b, 1)];
    chomp(b, 'rogue');
    const ev = still(b, { rogue: cast(hero(b, 'rogue'), 'backstab', fish) });
    expect([damage(ev, u).length, damage(ev, fish)]).toEqual([1, []]);
    const c = river(['warrior', 'rogue']);
    chomp(c, 'warrior');
    const wide = still(c, { warrior: cast(hero(c, 'warrior'), 'quake') });
    expect(foes(c).map((x) => damage(wide, x).length)).toEqual([1, 1]);
  });

  it('수비로 받거나 무적이면 물리지 않는다', () => {
    const b = river(['rogue']);
    expect(marks(chomp(b, 'rogue', { rogue: does({ kind: 'rest' }, 'guard') }), 'bitten')).toEqual([]);
    hero(b, 'rogue').status.vajra = 2;
    expect(marks(chomp(b, 'rogue'), 'bitten')).toEqual([]);
  });

  it('다른 사람이 한 번에 크게 깎으면 놓고, 덜 깎거나 물린 사람이 깎으면 놓지 않는다', () => {
    for (const [who, part, frees] of [['warrior', share * 1.2, true], ['warrior', share * 0.8, false], ['rogue', share * 1.5, false]] as const) {
      const b = river();
      chomp(b, 'rogue');
      freeze(b);
      sized(b, hero(b, who), hit(foe(b)), part);
      expect(marks(still(b, { [who]: hit(foe(b)) }), 'bitten', false), `${who} ${part}`).toEqual(frees ? ['rogue'] : []);
    }
  });

  it('여러 번 때린 것은 더하지 않고 한 대씩 본다', () => {
    const b = river();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    chomp(b, 'rogue');
    freeze(b);
    const double = cast(w, 'double', u);
    sized(b, w, double, share * 1.5);
    const ev = still(b, { warrior: double });
    expect(sum(damage(ev, u))).toBeGreaterThan(u.maxHp * share);
    expect(marks(ev, 'bitten', false)).toEqual([]);
  });

  it('독이 퍼져 크게 깎인 것으로는 놓지 않는다', () => {
    const b = river();
    chomp(b, 'rogue');
    Object.assign(foe(b), { status: { poison: 3 }, sting: { poison: foe(b).maxHp * share * 2 } });
    still(b);
    expect(has(hero(b, 'rogue'), 'bitten')).toBe(true);
  });

  it('다른 악어에게 물린 사람이 크게 깎아도 놓는다', () => {
    const b = river(['warrior', 'rogue'], ['croc', 'croc']);
    const w = hero(b, 'warrior');
    chomp(b, 'rogue');
    chomp(b, 'warrior', {}, foe(b, 1));
    // 저절로 풀리는 것과 섞이지 않게 넉넉히 남긴다
    hero(b, 'rogue').status.bitten = 9;
    freeze(b);
    const quake = cast(w, 'quake', foe(b));
    sized(b, w, quake, share * 1.5);
    const ev = still(b, { warrior: quake });
    expect(damage(ev, foe(b))[0]).toBeGreaterThan(foe(b).maxHp * share);
    expect(marks(ev, 'bitten', false)).toContain('rogue');
  });

  it('합격기로 크게 깎으면 누가 앞장서든 놓는다', () => {
    for (const [lead, mate] of [['warrior', 'rogue'], ['rogue', 'warrior']] as const) {
      const b = river();
      chomp(b, 'rogue');
      freeze(b);
      b.momentum = 100;
      const cross = does({ kind: 'combo', combo: 'cross', mate, target: foe(b).uid });
      sized(b, hero(b, lead), cross, share * 1.5);
      expect(marks(still(b, { [lead]: cross }), 'bitten', false), lead).toEqual(['rogue']);
    }
  });

  it('문 것을 잡거나 정화하면 풀려난다', () => {
    const b = river();
    chomp(b, 'rogue');
    expect(marks(still(b, { warrior: hit(frail(foe(b))) }), 'bitten', false)).toEqual(['rogue']);
    const c = river();
    chomp(c, 'rogue');
    expect(marks(still(c, { taoist: cast(hero(c, 'taoist'), 'purify') }), 'bitten', false)).toEqual(['rogue']);
    expect(aimable(c, hero(c, 'rogue'), 'any')).toEqual(foes(c));
  });

  it('문 것이 독이나 화상으로 쓰러져도 풀려난다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = river();
      chomp(b, 'rogue');
      Object.assign(frail(foe(b)), { status: { [s]: 3 }, sting: { [s]: 50 } });
      expect(marks(still(b), 'bitten', false), s).toEqual(['rogue']);
      expect(aimable(b, hero(b, 'rogue'), 'any'), s).toEqual([foe(b, 1)]);
    }
  });

  it('한 악어는 한 사람만 문다', () => {
    const b = river();
    chomp(b, 'rogue');
    expect(marks(chomp(b, 'warrior'), 'bitten')).toEqual([]);
  });

  it('악어가 둘이면 저마다 저를 문 것만 겨누고, 하나를 잡으면 그것에 물린 사람만 풀려난다', () => {
    const b = river(['warrior', 'rogue', 'taoist'], ['croc', 'croc', 'piranha']);
    const [one, two] = [foe(b), foe(b, 1)];
    chomp(b, 'rogue');
    chomp(b, 'warrior', {}, two);
    expect([aimable(b, hero(b, 'rogue'), 'any'), aimable(b, hero(b, 'warrior'), 'any')]).toEqual([[one], [two]]);
    // 저절로 풀리는 것과 섞이지 않게 넉넉히 남긴다
    for (const cls of ['warrior', 'rogue'] as const) hero(b, cls).status.bitten = 9;
    expect(marks(still(b, { warrior: hit(frail(two)) }), 'bitten', false)).toEqual(['warrior']);
  });

  it('이미 물린 사람은 다른 악어가 물어도 처음 문 것에 매인다', () => {
    const b = river(['warrior', 'rogue'], ['croc', 'croc', 'piranha']);
    chomp(b, 'rogue');
    expect(marks(chomp(b, 'rogue', {}, foe(b, 1)), 'bitten')).toEqual([]);
    expect(aimable(b, hero(b, 'rogue'), 'any')).toEqual([foe(b)]);
    expect(marks(still(b, { warrior: hit(frail(foe(b))) }), 'bitten', false)).toEqual(['rogue']);
  });
});

describe('청소', () => {
  const skill = 'toothscrub';

  it('곁의 적에게 걸린 나쁜 상태를 모두 닦아 내고 조금 고쳐 준다', () => {
    const b = pit(['warrior'], ['plover', 'croc']);
    const [u, croc] = [foe(b), foe(b, 1)];
    const bad: StatusId[] = ['curse', 'poison', 'burn', 'frost'];
    Object.assign(croc, { hp: croc.maxHp / 2, status: { curse: 5, poison: 5, burn: 5, frost: 5 }, sting: { poison: 1, burn: 1 } });
    still(b);
    expect([plan(u), u.tell?.tone]).toEqual([skill, 'warn']);
    const ev = turn(b);
    expect([used(ev, u), bad.filter((s) => has(croc, s))]).toEqual([[skill], []]);
    expect(near(all(ev, 'heal').find((e) => e.uid === croc.uid)!.amount, croc.maxHp * MOB_SKILLS[skill].heal!, 0.01)).toBe(true);
  });

  it('닦을 것이 없으면 그냥 때린다. 제게 걸린 것은 닦지 못한다', () => {
    const b = hardy(pit(['warrior'], ['plover', 'croc']));
    const u = foe(b);
    u.status.curse = 9;
    for (let i = 0; i < 6; i++) {
      still(b);
      expect(plan(u)).toBe('attack');
    }
  });

  it('닦으려던 참에 저절로 풀렸으면 그냥 때린다', () => {
    const b = hardy(pit(['warrior'], ['plover', 'croc']));
    const [u, croc] = [foe(b), foe(b, 1)];
    croc.status.curse = 3;
    still(b);
    expect(plan(u)).toBe(skill);
    delete croc.status.curse;
    const ev = turn(b);
    expect([used(ev, u), prey(ev, u)]).toEqual([[], ['warrior']]);
  });

  it('가장 많이 다친 것부터 닦고, 굳으면 닦지 못한다', () => {
    const b = pit(['mage'], ['plover', 'mudskipper', 'piranha']);
    const [u, mud, fish] = [foe(b), foe(b, 1), foe(b, 2)];
    fish.hp = fish.maxHp / 2;
    for (const x of [mud, fish]) x.status.curse = 5;
    still(b);
    turn(b);
    expect([has(mud, 'curse'), has(fish, 'curse')]).toEqual([true, false]);
    quick(hero(b, 'mage'));
    expect(used(turn(b, { mage: cast(hero(b, 'mage'), 'shock', u) }), u)).toEqual([]);
    expect(has(mud, 'curse')).toBe(true);
  });
});

describe('졸음', () => {
  /** 전사가 졸린 채로 한 턴을 보낸다 */
  const nod = (orders: (b: Battle) => Partial<Record<ClassId, Order>>): { b: Battle; w: Unit; ev: BattleEvent[] } => {
    const b = hardy(pit(['warrior', 'taoist'], ['hippo', 'piranha']));
    const w = hero(b, 'warrior');
    w.status.drowsy = 1;
    b.momentum = 100;
    return { b, w, ev: still(b, orders(b)) };
  };

  it('쉬거나 수비 자세를 잡으면 턴 끝에 잠들어 다음 턴에만 움직이지 못한다', () => {
    for (const orders of [() => ({}), (b: Battle) => ({ warrior: hit(foe(b), 'guard') })]) {
      const { b, w } = nod(orders);
      const u = foe(b);
      expect([canAct(w), has(w, 'drowsy')]).toEqual([false, false]);
      expect(damage(still(b, { warrior: hit(u) }), u)).toEqual([]);
      expect(damage(still(b, { warrior: hit(u) }), u).length).toBe(1);
    }
  });

  it('다른 일을 하면 깬다', () => {
    const wakes: [string, (b: Battle) => Partial<Record<ClassId, Order>>][] = [
      ['기본 공격', (b) => ({ warrior: hit(foe(b)) })], ['반격 자세', (b) => ({ warrior: hit(foe(b), 'counter') })], ['호령', (b) => ({ warrior: cast(hero(b, 'warrior'), 'roar') })],
      ['물건', () => ({ warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) })],
      ['합격기', () => ({ warrior: does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' }) })], ['함께 나선 합격기', () => ({ taoist: does({ kind: 'combo', combo: 'bulwark', mate: 'warrior' }) })],
    ];
    for (const [name, orders] of wakes) {
      const { w } = nod(orders);
      expect([canAct(w), has(w, 'drowsy')], name).toEqual([true, false]);
    }
  });

  it('잠들어 거르는 턴과 굳어서 거르는 턴을 다르게 적는다', () => {
    const b = hardy(pit(['warrior', 'rogue'], ['hippo']));
    const [w, r] = [hero(b, 'warrior'), hero(b, 'rogue')];
    w.status.drowsy = 1;
    r.status.stun = 2;
    const asleep = `${w.name}, 깊이 잠들어 움직이지 못한다`;
    const frozen = (name: string): string => `${name}, 몸이 굳어 움직이지 못한다`;
    const first = said(still(b));
    expect([first.includes(asleep), first.includes(frozen(r.name))]).toEqual([false, true]);
    expect(said(still(b))).toContain(asleep);
    // 나중에 다시 굳은 것은 잠든 것이 아니다
    w.status.stun = 1;
    expect(said(still(b))).toContain(frozen(w.name));
  });

  it('잠들기 전에 정화하면 잠들지 않는다', () => {
    const { w, ev } = nod((b) => ({ taoist: cast(hero(b, 'taoist'), 'purify') }));
    expect([marks(ev, 'drowsy', false), canAct(w)]).toEqual([['warrior'], true]);
  });

  it('무적인 턴에는 쉬어도 잠들지 않고 깬다', () => {
    const { w, ev } = nod((b) => ({ taoist: cast(hero(b, 'taoist'), 'vajra') }));
    expect([marks(ev, 'vajra').includes(w.uid), canAct(w), has(w, 'drowsy'), said(ev).includes('잠들었다')]).toEqual([true, true, false, false]);
  });

  it('마비를 버텨 내 잠들지 않았으면 잠들었다고 알리지 않는다', () => {
    const b = hardy(pit(['warrior'], ['hippo', 'piranha']));
    const w = hero(b, 'warrior');
    Object.assign(w.status, { drowsy: 1, steady: 3 });
    const ev = still(b);
    expect([canAct(w), said(ev).includes('잠들었다')]).toEqual([true, false]);
  });

  it('우리가 움직인 뒤에 한 하품은 다음 턴까지 간다', () => {
    const b = hardy(pit(PARTY, ['hippo', 'piranha']));
    freeze(b);
    will(Object.assign(foe(b), { spd: 1 }), 'bigyawn');
    const sleepy = marks(turn(b), 'drowsy');
    expect(sleepy.length).toBeGreaterThan(1);
    expect(living(b, 'ally').every(canAct)).toBe(true);
    const [awake, ...rest] = sleepy;
    still(b, { [awake as ClassId]: hit(foe(b)) });
    expect(living(b, 'ally').filter((x) => !canAct(x)).map((x) => x.uid)).toEqual(rest);
  });

  it('하품은 한 턴 기를 모아야 하고, 무적이면 졸리지 않는다', () => {
    const { skill } = MOBS.hippo.windup!;
    const b = hardy(pit(['warrior', 'mage'], ['hippo', 'piranha']));
    const u = until(b, (x) => x.plan?.kind === 'charge');
    turn(b);
    expect([plan(u), u.tell?.tone]).toEqual([skill, 'warn']);
    for (const x of living(b, 'ally')) x.status.vajra = 2;
    const ev = turn(b);
    expect([used(ev, u), marks(ev, 'drowsy')]).toEqual([[skill], []]);
  });
});

describe('물고기 떼', () => {
  const { by, wanes } = TRAITS.shoal;
  /** 무엇으로 때려도 한 번에 쓰러뜨릴 만큼 센 사람들 앞의 이빨송사리 */
  const school = (heroes: ClassId[] = ['warrior']): { b: Battle; u: Unit; cap: number } => {
    const b = hardy(pit(heroes, ['piranha', 'croc']));
    const u = Object.assign(foe(b), { hp: 10_000, maxHp: 10_000 });
    for (const x of living(b, 'ally')) x.atk = 100_000;
    return { b, u, cap: u.maxHp * by };
  };

  /** 한 대가 막히는 끝을 넘지 않으면서, 운만큼만 모자라는지 */
  const capped = (n: number, cap: number): boolean => n <= cap && near(n, cap, 0.08);

  it('하나만 겨눈 공격은 한 대에 정해진 몫까지만 깎인다', () => {
    const ways: [string, (b: Battle, u: Unit) => Order][] = [
      ['기본 공격', (_, u) => hit(u)], ['하늘베기', (b, u) => cast(hero(b, 'warrior'), 'skysplit', u)],
      ['십자베기', (_, u) => does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid })],
    ];
    for (const [name, order] of ways) {
      const { b, u, cap } = school(['warrior', 'rogue']);
      b.momentum = 100;
      expect(damage(still(b, { warrior: order(b, u) }), u).map((n) => capped(n, cap)), name).toEqual([true]);
      // 치명타도 넘지 못한다
      hero(b, 'warrior').crit = 100;
      expect(damage(still(b, { warrior: hit(u) }), u), name).toEqual([cap]);
    }
  });

  it('여러 번 치면 한 대마다 그만큼 깎이고, 예상 피해도 그만큼만 나온다', () => {
    const { b, u, cap } = school();
    const double = cast(hero(b, 'warrior'), 'double', u);
    expect([forecast(b, hero(b, 'warrior'), hit(u)), forecast(b, hero(b, 'warrior'), double)]).toEqual([cap, cap * 3]);
    expect(damage(still(b, { warrior: double }), u).map((n) => capped(n, cap))).toEqual([true, true, true]);
  });

  it('모두를 때리는 기술과 별똥별에는 한꺼번에 흩어진다', () => {
    const { b, u } = school();
    expect(fell(still(b, { warrior: cast(hero(b, 'warrior'), 'quake', u) }), u)).toBe(true);
    const star = school(['mage']);
    still(star.b, { mage: cast(hero(star.b, 'mage'), 'meteor') });
    expect(fell(still(star.b), star.u)).toBe(true);
  });

  it('독과 화상은 막지 못한다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const { b, u, cap } = school();
      Object.assign(u, { status: { [s]: 3 }, sting: { [s]: cap * 3 } });
      expect(sum(damage(still(b), u, s)), s).toBeGreaterThan(cap * 2);
    }
  });

  it('줄어든 만큼 덜 아프게 물고, 나아도 다시 불어나지 않는다', () => {
    const { b, u } = school();
    const w = hero(b, 'warrior');
    const bites = (): number => blow(b, u, w, 'normal');
    const first = bites();
    const seen = Array.from({ length: 1 / by - 1 }, () => {
      still(b, { warrior: hit(u) });
      expect(bites() / first).toBeCloseTo(1 - wanes * u.form);
      return u.form;
    });
    expect([[...seen].sort(), seen.at(-1)]).toEqual([seen, 2]);
    u.hp = u.maxHp;
    still(b, { warrior: hit(u) });
    expect(u.form).toBe(2);
  });
});

describe('펄 튀기기', () => {
  /** 이 명령대로 짱뚱어를 때린 턴 */
  const muddy = (orders: (b: Battle) => Partial<Record<ClassId, Order>>): { b: Battle; ev: BattleEvent[] } => {
    const b = hardy(pit(PARTY, ['mudskipper', 'croc']));
    return { b, ev: still(b, orders(b)) };
  };
  /** 네 사람이 모두 이 적을 칠 때 나서는 차례 */
  const order = (b: Battle, u: Unit): string[] => all(still(b, Object.fromEntries(PARTY.map((c) => [c, hit(u)]))), 'melee').map((e) => e.uid);

  it('가까이서 때린 사람은 다음 턴에만 맨 나중에 움직인다', () => {
    const { b, ev } = muddy((x) => ({ warrior: hit(foe(x)) }));
    expect(marks(ev, 'frost')).toEqual(['warrior']);
    hero(b, 'warrior').spd = 200;
    const [next, after] = [order(b, foe(b, 1)), order(b, foe(b, 1))];
    expect([next.at(-1), after[0]]).toEqual(['warrior', 'warrior']);
  });

  it('턴마다 때리면 턴마다 뒤집어쓴다', () => {
    const { b } = muddy((x) => ({ warrior: hit(foe(x)) }));
    for (let i = 0; i < 4; i++) {
      expect(has(hero(b, 'warrior'), 'frost'), `${i}`).toBe(true);
      still(b, { warrior: hit(foe(b)) });
    }
  });

  it('가까이서 치는 기술과 되받아치기에도 튀고, 무적이면 튀지 않는다', () => {
    expect(marks(muddy((x) => ({ warrior: cast(hero(x, 'warrior'), 'skysplit', foe(x)) })).ev, 'frost')).toEqual(['warrior']);
    const b = hardy(pit(['warrior'], ['mudskipper']));
    Object.assign(foe(b), { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
    const back = turn(b, { warrior: hit(foe(b), 'counter') });
    expect([all(back, 'melee').some((e) => e.counter), marks(back, 'frost')]).toEqual([true, ['warrior']]);
    const safe = muddy((x) => ({ warrior: hit(foe(x)), taoist: cast(hero(x, 'taoist'), 'vajra') }));
    expect([damage(safe.ev, foe(safe.b)).length, marks(safe.ev, 'frost')]).toEqual([1, []]);
  });

  it('멀리서 치는 기술과 모두를 때리는 기술에는 튀지 않는다', () => {
    for (const [cls, id] of [['mage', 'fire'], ['mage', 'thunder'], ['taoist', 'judge'], ['warrior', 'quake']] as const) {
      const { b, ev } = muddy((x) => ({ [cls]: cast(hero(x, cls), id, foe(x)) }));
      expect([damage(ev, foe(b)).length, marks(ev, 'frost')], id).toEqual([1, []]);
    }
  });
});

describe('여러 다리', () => {
  const { by, hits } = TRAITS.arms;
  const tide = (heroes: ClassId[] = ['warrior', 'mage']): Battle => {
    const b = hardy(pit(heroes, ['octolet', 'croc']));
    foe(b).atk = 1_000;
    return b;
  };
  /** 우리가 모두 움직인 다음에 낙지가 전사를 때린 피해들 */
  const flail = (b: Battle, orders: Partial<Record<ClassId, Order>> = {}): number[] => {
    freeze(b);
    Object.assign(foe(b), { spd: 1, plan: { kind: 'attack' } });
    return damage(turn(b, orders), hero(b, 'warrior'), 'hit');
  };

  it('다리 수만큼 정해진 힘으로 이어 때린다', () => {
    const b = tide();
    const whole = blow(b, foe(b), hero(b, 'warrior'), 'normal');
    const blows = flail(b);
    expect(blows).toHaveLength(hits);
    for (const n of blows) expect(near(n / whole, by, 0.08)).toBe(true);
  });

  it('맞을 때마다 하나씩 떨어지되 하나는 남고, 턴 끝마다 하나씩 돋는다', () => {
    const b = tide();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    expect([flail(b, { warrior: hit(u) }).length, u.form, u.tell?.text]).toEqual([hits - 1, 0, `다리가 ${hits}개다`]);
    expect([flail(b, { warrior: cast(w, 'double', u) }).length, u.form]).toEqual([1, hits - 2]);
    expect([flail(b).length, flail(b).length, u.form]).toEqual([hits - 1, hits, 0]);
  });

  it('모두를 때리는 기술과 합격기에도 떨어지고, 독과 화상에는 떨어지지 않는다', () => {
    const b = tide();
    expect(flail(b, { mage: cast(hero(b, 'mage'), 'thunder') })).toHaveLength(hits - 1);
    const c = tide();
    c.momentum = 100;
    expect(flail(c, { mage: does({ kind: 'combo', combo: 'flamesword', mate: 'warrior' }) })).toHaveLength(hits - 1);
    const d = tide();
    Object.assign(foe(d), { status: { poison: 4, burn: 4 }, sting: { poison: 5, burn: 5 } });
    expect(forms(still(d), foe(d))).toEqual([]);
  });
});

describe('집 바꾸기', () => {
  const { hits, how } = traitIn('hermit', 'rehome');
  const { turns } = TRAITS.rehome;
  const beach = (): Battle => hardy(pit(['warrior'], ['hermit', 'croc']));

  it('집이 남은 동안에는 조금만 다치고, 다 깨지면 맨몸이 되어 그 턴 동안 무너진다', () => {
    const b = beach();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const cuts = (): number => blow(b, w, Object.assign(u, { stance: 'normal' }));
    const covered = cuts();
    const rounds = Array.from({ length: hits }, () => still(b, { warrior: hit(u) }));
    expect(rounds.map((ev) => [all(ev, 'shell').map((e) => e.left), forms(ev, u), marks(ev, 'broken').length])).toEqual(Array.from({ length: hits }, (_, i) => [[hits - 1 - i], i === hits - 1 ? [1] : [], i === hits - 1 ? 1 : 0]));
    expect([covered / cuts(), has(u, 'broken')]).toEqual([expect.closeTo(TRAITS.shell.by), false]);
  });

  it('맨몸이 되고 정해진 턴이 지나면 새 집을 쓰고, 그것도 다시 벗길 수 있다', () => {
    const b = beach();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    for (let round = 0; round < 2; round++) {
      w.cooldown = {};
      w.mp = w.maxMp;
      const bared = still(b, { warrior: cast(w, 'double', u) });
      expect([all(bared, 'shell').map((e) => e.left), u.form]).toEqual([Array.from({ length: hits }, (_, i) => hits - 1 - i), 1]);
      delete w.status.double;
      const seen = Array.from({ length: turns }, () => {
        const ev = still(b);
        return [forms(ev, u), all(ev, 'shell').map((e) => e.left), said(ev).includes(how)];
      });
      expect(seen).toEqual([...Array.from({ length: turns - 1 }, () => [[], [], false]), [[0], [hits], true]]);
    }
  });

  it('집이 깨지는 참에 이어 때릴 때의 예상 피해도 실제와 같다', () => {
    const b = beach();
    const [u, w] = [foe(b), hero(b, 'warrior')];
    freeze(b);
    u.mem.shell = 1;
    const double = cast(w, 'double', u);
    const told = forecast(b, w, double)!;
    expect(near(sum(damage(still(b, { warrior: double }), u)), told, 0.08)).toBe(true);
  });

  it('독과 화상은 집을 지나쳐 그대로 듣고, 집을 깎지 않는다', () => {
    for (const s of ['poison', 'burn'] as const) {
      const b = beach();
      const u = foe(b);
      Object.assign(u, { status: { [s]: 3 }, sting: { [s]: 5_000 } });
      const ev = still(b);
      expect([damage(ev, u, s), all(ev, 'shell'), u.form], s).toEqual([[5_000], [], 0]);
    }
  });
});

describe('잘라 가기', () => {
  const { skill } = traitIn('fiddler', 'snip');
  /** 주술사에게 좋은 상태가 둘 걸린 것을 보고 농게가 벼른다 */
  const eyed = (heroes: ClassId[] = ['warrior', 'mage']): { b: Battle; u: Unit; m: Unit } => {
    const b = hardy(pit(heroes, ['fiddler']));
    const m = hero(b, 'mage');
    Object.assign(m.status, { might: 9, vamp: 9 });
    still(b);
    return { b, u: foe(b), m };
  };
  const left = (m: Unit): number => (['might', 'vamp'] as const).filter((s) => has(m, s)).length;

  it('좋은 상태가 걸린 사람을 노려 한 턴에 하나씩 잘라 낸다', () => {
    const { b, u, m } = eyed(['warrior', 'rogue', 'mage']);
    expect([plan(u), u.tell?.tone, u.tell?.target]).toEqual([skill, 'warn', 'mage']);
    const ev = turn(b);
    expect([used(ev, u), prey(ev, u), left(m)]).toEqual([[skill], ['mage'], 1]);
    turn(b);
    expect([left(m), plan(u)]).toEqual([0, 'attack']);
  });

  it('좋은 상태가 없거나, 나쁜 것만 걸렸거나, 숨어서 닿지 않으면 그냥 때린다', () => {
    for (const s of [null, 'curse', 'hide'] as const) {
      const b = hardy(pit(['warrior', 'rogue'], ['fiddler']));
      if (s) hero(b, 'rogue').status[s] = 9;
      still(b);
      expect(plan(foe(b)), String(s)).toBe('attack');
      const ev = turn(b);
      expect([used(ev, foe(b)), all(ev, 'melee').length], String(s)).toEqual([[], 1]);
    }
  });

  it('먼저 굳히면 잘라 내지 못한다', () => {
    const { b, u, m } = eyed();
    quick(m);
    expect([used(turn(b, { mage: cast(m, 'shock', u) }), u), left(m)]).toEqual([[], 2]);
  });

  it('피하거나 무적이면 잘리지 않는다', () => {
    const dodged = eyed();
    dodged.m.evade = 1;
    expect([used(turn(dodged.b), dodged.u), left(dodged.m)]).toEqual([[skill], 2]);
    const safe = eyed();
    safe.m.status.vajra = 2;
    expect([used(turn(safe.b), safe.u), left(safe.m)]).toEqual([[skill], 2]);
  });

  it('호령하면 그쪽으로 끌려가 다른 사람의 것은 남는다', () => {
    const { b, u, m } = eyed();
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'roar') });
    expect([prey(ev, u), left(m)]).toEqual([['warrior'], 2]);
  });
});

describe('거슬러 오르기', () => {
  const { by, turns } = TRAITS.upstream;
  /** 이만큼의 턴 동안 건드리지 않는다 */
  const rise = (b: Battle, n: number): number[] => Array.from({ length: n }, () => (still(b), foe(b).form));

  it('맞지 않은 턴이 이어지면 붉게 물들어 더 아프게 때린다', () => {
    const b = pit(['warrior'], ['salmon']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const first = blow(b, u, w, 'normal');
    expect(rise(b, turns)).toEqual([...Array.from({ length: turns - 1 }, () => 0), 1]);
    expect(blow(b, u, w, 'normal') / first).toBeCloseTo(1 + by);
    expect(rise(b, 2)).toEqual([1, 1]);
  });

  it('붉게 물든 뒤에 맞으면 도로 내려와 세기가 돌아온다', () => {
    const b = pit(['warrior'], ['salmon']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const first = blow(b, u, w, 'normal');
    rise(b, turns);
    expect(forms(still(b, { warrior: hit(u) }), u)).toEqual([0]);
    expect(blow(b, u, w, 'normal') / first).toBeCloseTo(1);
  });

  it('맞으면 바닥까지 내려와 처음부터 다시 오른다', () => {
    const b = pit(['warrior'], ['salmon']);
    rise(b, turns);
    still(b, { warrior: hit(foe(b)) });
    expect(rise(b, turns)).toEqual([...new Array<number>(turns - 1).fill(0), 1]);
  });

  it('턴마다 한 대씩 때리면 물들지 않고, 빗나간 것은 때린 것이 아니다', () => {
    const b = pit(['warrior'], ['salmon']);
    for (let i = 0; i < turns * 2; i++) still(b, { warrior: hit(foe(b)) });
    expect(foe(b).form).toBe(0);
    foe(b).evade = 1;
    for (let i = 0; i < turns; i++) still(b, { warrior: hit(foe(b)) });
    expect(foe(b).form).toBe(1);
  });

  it('턴이 끝날 때 떨어진 별에 맞아도 내려온다', () => {
    const b = pit(['mage'], ['salmon']);
    rise(b, turns - 1);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(foe(b).form).toBe(1);
    still(b);
    expect(foe(b).form).toBe(0);
  });
});

describe('앙갚음', () => {
  const pond = (heroes: ClassId[], mobs: DenMob[] = ['snakehead', 'salmon']): Battle => hardy(pit(heroes, mobs));
  /** 이 적이 달려들어 문 횟수 */
  const bites = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target);

  it('곁의 적을 때린 사람을 곧바로 정해진 힘으로 되문다', () => {
    const b = pond(['warrior', 'mage']);
    const [u, w] = [Object.assign(foe(b), { atk: 1000 }), hero(b, 'warrior')];
    const whole = blow(b, u, w, 'normal');
    const ev = still(b, { warrior: hit(foe(b, 1)) });
    expect(bites(ev, u)).toEqual(['warrior']);
    expect(near(damage(ev, w)[0]! / whole, TRAITS.avenge.by, 0.08)).toBe(true);
  });

  it('턴마다 맨 먼저 때린 사람 하나만 물고, 다음 턴에는 다시 문다', () => {
    const b = pond(['warrior', 'rogue']);
    quick(hero(b, 'rogue'));
    const both = { warrior: hit(foe(b, 1)), rogue: hit(foe(b, 1)) };
    expect([bites(still(b, both), foe(b)), bites(still(b, both), foe(b))]).toEqual([['rogue'], ['rogue']]);
  });

  it('저를 때린 사람은 물지 않는다. 가물치가 둘이면 맞지 않은 쪽이 문다', () => {
    const b = pond(['warrior'], ['snakehead', 'snakehead']);
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([bites(ev, foe(b)), bites(ev, foe(b, 1))]).toEqual([[], ['warrior']]);
  });

  it('저까지 함께 맞는 기술에도 되문다', () => {
    const b = pond(['mage']);
    expect(bites(still(b, { mage: cast(hero(b, 'mage'), 'thunder') }), foe(b))).toEqual(['mage']);
  });

  it('합격기에는 두 사람 가운데 하나만 한 번 문다', () => {
    const b = pond(['warrior', 'rogue']);
    b.momentum = 100;
    const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b, 1).uid }) });
    expect([all(ev, 'combo').length, bites(ev, foe(b)).length]).toEqual([1, 1]);
  });

  it('곁의 적을 쓰러뜨린 사람도 문다', () => {
    const b = pond(['warrior']);
    const ev = still(b, { warrior: hit(frail(foe(b, 1))) });
    expect([fell(ev, foe(b, 1)), bites(ev, foe(b))]).toEqual([true, ['warrior']]);
  });

  it('때리지 않고 걸기만 한 것과 빗나간 것에는 물지 않는다', () => {
    const b = pond(['mage']);
    expect(bites(still(b, { mage: cast(hero(b, 'mage'), 'shock', foe(b, 1)) }), foe(b))).toEqual([]);
    foe(b, 1).status = {};
    foe(b, 1).evade = 1;
    expect(bites(still(b, { mage: hit(foe(b, 1)) }), foe(b))).toEqual([]);
  });

  it('굳거나 홀렸으면 되물지 못한다', () => {
    for (const s of ['stun', 'charm'] as const) {
      const b = pond(['warrior']);
      foe(b).status[s] = 2;
      expect(bites(still(b, { warrior: hit(foe(b, 1)) }), foe(b)), s).not.toContain('warrior');
    }
  });

  it('되받아친 것과 고치면서 덤으로 들어간 피해에는 되물지 않는다', () => {
    const b = pond(['warrior']);
    freeze(b);
    foe(b, 1).plan = { kind: 'attack' };
    const back = turn(b, { warrior: hit(foe(b, 1), 'counter') });
    expect([damage(back, foe(b, 1)).length, bites(back, foe(b))]).toEqual([1, []]);
    const c = pond(['taoist', 'warrior'], ['salmon', 'snakehead']);
    const [t, w] = [hero(c, 'taoist'), hero(c, 'warrior')];
    t.arts = ['karma'];
    w.hp = 1_000;
    foe(c).hp = 5_000;
    const ev = still(c, { taoist: cast(t, 'heal', w) });
    expect([damage(ev, foe(c)).length, bites(ev, foe(c, 1))]).toEqual([1, []]);
  });

  it('먼저 되받아친 적을 제 차례에 또 때려도 되문다', () => {
    const b = pond(['mage']);
    freeze(b);
    foe(b, 1).plan = { kind: 'attack' };
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b, 1), 1, 'counter') });
    expect(damage(ev, foe(b, 1)).length).toBe(2);
    expect(bites(ev, foe(b))).toEqual(['mage']);
  });
});

describe('전기', () => {
  const { by } = TRAITS.battery;
  const lit = (heroes: ClassId[], mobs: DenMob[] = ['eel']): Battle => {
    const b = hardy(pit(heroes, mobs));
    foe(b).form = 1;
    return b;
  };

  it('번개를 맞으면 다치지 않고 불이 켜져 더 아프게 때린다', () => {
    for (const [cls, skill] of [['mage', 'thunder'], ['taoist', 'judge']] as const) {
      const b = hardy(pit([cls], ['eel']));
      const [u, me] = [foe(b), hero(b, cls)];
      const first = blow(b, u, me, 'normal');
      const order = cast(me, skill, u);
      expect(forecast(b, me, does({ kind: 'skill', skill, target: u.uid })), skill).toBe(0);
      const ev = still(b, { [cls]: order });
      expect([damage(ev, u), forms(ev, u)], skill).toEqual([[], [1]]);
      expect(blow(b, u, me, 'normal') / first, skill).toBeCloseTo(1 + by);
    }
  });

  it('번개를 먹었으면 치명타로도 무너지지 않는다', () => {
    const broken = (mob: DenMob): string[] => {
      const b = hardy(pit(['taoist'], [mob]));
      const me = Object.assign(hero(b, 'taoist'), { crit: 100 });
      return marks(still(b, { taoist: cast(me, 'judge', foe(b)) }), 'broken');
    };
    expect([broken('salmon'), broken('eel')]).toEqual([['e1'], []]);
  });

  it('번개가 섞인 합격기에도 저만 다치지 않고 불이 켜진다', () => {
    const b = hardy(pit(['mage', 'taoist'], ['eel', 'salmon']));
    b.momentum = 100;
    const ev = still(b, { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }) });
    expect([damage(ev, foe(b)), foe(b).form, damage(ev, foe(b, 1)).length]).toEqual([[], 1, 1]);
  });

  it('번개가 아닌 것에는 다치고 불이 켜지지 않는다', () => {
    for (const skill of ['fire', 'frost'] as const) {
      const b = hardy(pit(['mage'], ['eel']));
      const ev = still(b, { mage: cast(hero(b, 'mage'), skill, foe(b)) });
      expect([damage(ev, foe(b)).length, foe(b).form], skill).toEqual([1, 0]);
    }
  });

  it('켜진 뒤에 가까이서 때린 사람은 저려서 다음 턴에 움직이지 못한다', () => {
    const b = lit(['warrior', 'mage']);
    const ev = still(b, { warrior: hit(foe(b)) });
    expect(marks(ev, 'stun')).toEqual(['warrior']);
    expect(damage(still(b, { warrior: hit(foe(b)) }), foe(b))).toEqual([]);
    expect(damage(still(b, { warrior: hit(foe(b)) }), foe(b)).length).toBe(1);
  });

  it('멀리서 치거나, 불이 꺼져 있거나, 무적이면 저리지 않는다', () => {
    const far = lit(['mage']);
    expect(marks(still(far, { mage: cast(hero(far, 'mage'), 'fire', foe(far)) }), 'stun')).toEqual([]);
    const dark = hardy(pit(['warrior'], ['eel']));
    expect(marks(still(dark, { warrior: hit(foe(dark)) }), 'stun')).toEqual([]);
    const safe = lit(['warrior']);
    hero(safe, 'warrior').status.vajra = 2;
    expect(marks(still(safe, { warrior: hit(foe(safe)) }), 'stun')).toEqual([]);
  });
});

describe('미끄러지기', () => {
  it('맹공으로 치면 빗나가고, 다른 자세로 치면 맞는다', () => {
    for (const stance of ['normal', 'first', 'guard', 'assault'] as const) {
      const b = pit(['warrior'], ['strider']);
      const [u, w] = [foe(b), hero(b, 'warrior')];
      const told = forecast(b, w, hit(u, stance))!;
      const ev = still(b, { warrior: hit(u, stance) });
      expect([damage(ev, u).length, told > 0], stance).toEqual(stance === 'assault' ? [0, false] : [1, true]);
      expect(all(ev, 'miss').length, stance).toBe(stance === 'assault' ? 1 : 0);
    }
  });

  it('맹공이면 기술도 빗나가고, 거는 것도 걸리지 않는다', () => {
    const b = pit(['mage', 'rogue'], ['strider', 'fishspider']);
    const [u, m] = [foe(b), hero(b, 'mage')];
    const ev = still(b, { mage: cast(m, 'frost', u, 1, 'assault'), rogue: cast(hero(b, 'rogue'), 'backstab', u, 1, 'assault') });
    expect([damage(ev, u), marks(ev, 'frost')]).toEqual([[], []]);
    // 모두를 때리는 기술은 곁의 적만 맞는다
    const wide = still(b, { mage: cast(m, 'thunder', undefined, 1, 'assault') });
    expect([damage(wide, u).length, damage(wide, foe(b, 1)).length]).toEqual([0, 1]);
  });

  it('얼거나 굳으면 맹공도 피하지 못한다', () => {
    for (const s of ['frost', 'stun'] as const) {
      const b = pit(['warrior'], ['strider']);
      foe(b).status[s] = 2;
      expect(damage(still(b, { warrior: hit(foe(b), 'assault') }), foe(b)).length, s).toBe(1);
    }
  });
});

describe('끌어내기', () => {
  const turns = MOB_SKILLS.hookpull.pulls!;

  it('뒷줄 사람을 앞줄로 끌어내고, 정해진 턴이 지나면 돌아간다', () => {
    const b = hardy(pit(['warrior', 'mage'], ['fishspider']));
    const [u, m] = [foe(b), hero(b, 'mage')];
    expect(reachable(b, u, 'near')).not.toContain(m);
    will(u, 'hookpull', 'mage');
    expect([marks(turn(b), 'dragged'), m.row, reachable(b, u, 'near').includes(m)]).toEqual([['mage'], 0, true]);
    const rows = Array.from({ length: turns }, () => (still(b), m.row));
    expect(rows).toEqual([...Array.from({ length: turns - 1 }, () => 0), 1]);
  });

  it('앞줄 사람과 무적인 사람은 끌려 나오지 않는다', () => {
    const b = hardy(pit(['warrior', 'mage'], ['fishspider']));
    will(foe(b), 'hookpull', 'warrior');
    expect(marks(turn(b), 'dragged')).toEqual([]);
    hero(b, 'mage').status.vajra = 2;
    will(foe(b), 'hookpull', 'mage');
    expect([marks(turn(b), 'dragged'), hero(b, 'mage').row]).toEqual([[], 1]);
  });
});

describe('맡긴 알', () => {
  const { skill, egg, turns } = traitIn('cuckoo', 'cuckoo');
  const born = (ev: BattleEvent[]): (string | undefined)[] => all(ev, 'join').map((e) => e.unit.mob);

  it('정해진 턴에 알을 두고 떠나고, 혼자였어도 알이 남아 싸움이 이어진다', () => {
    const b = hardy(pit(['warrior'], ['cuckoo']));
    const u = foe(b);
    for (let i = 1; i < turns; i++) expect([born(turn(b)), u.gone]).toEqual([[], false]);
    expect([plan(u), u.tell?.tone]).toEqual([skill, 'warn']);
    const ev = turn(b);
    expect([born(ev), all(ev, 'leave').map((e) => e.uid), living(b, 'enemy').map((x) => x.mob)]).toEqual([[egg], [u.uid], [egg]]);
    expect([b.over, b.slain]).toEqual([null, []]);
  });

  it('떠나는 턴이라도 먼저 잡으면 알이 없다', () => {
    const b = hardy(pit(['rogue'], ['cuckoo', 'strider']));
    for (let i = 1; i < turns; i++) turn(b);
    expect(plan(foe(b))).toBe(skill);
    const ev = turn(b, { rogue: cast(quick(hero(b, 'rogue')), 'backstab', frail(foe(b))) });
    expect([born(ev), b.slain]).toEqual([[], ['cuckoo']]);
  });

  it('자리가 꽉 찼어도 제가 비운 자리에 알을 둔다', () => {
    const b = hardy(pit(['warrior'], ['cuckoo', 'strider', 'strider', 'strider', 'strider']));
    const before = living(b, 'enemy').length;
    for (let i = 0; i < turns; i++) turn(b);
    expect([living(b, 'enemy').length, living(b, 'enemy').at(-1)!.mob]).toEqual([before, egg]);
  });

  it('떠나려는 턴에 굳으면 떠나지 못하고, 풀리면 떠난다', () => {
    const b = hardy(pit(['mage'], ['cuckoo', 'strider']));
    for (let i = 1; i < turns; i++) turn(b);
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', foe(b)) });
    expect([born(ev), foe(b).gone]).toEqual([[], false]);
    until(b, (u) => u.gone, foe(b), 4);
    expect(living(b, 'enemy').filter((x) => x.mob === egg).length).toBe(1);
  });
});

describe('밀어내기', () => {
  const { into, turns } = traitIn('cuckooegg', 'hatch');
  const wait = (b: Battle, n = turns): BattleEvent[] => Array.from({ length: n }, () => still(b)).flat();

  it('깨어나며 지금 체력이 가장 많은 적을 밀어낸다. 잡은 것으로 치지 않는다', () => {
    const b = pit(['warrior'], ['cuckooegg', 'donkey', 'strider']);
    const [u, big, full] = [foe(b), foe(b, 1), foe(b, 2)];
    // 타고난 체력은 나귀가 많지만 지금은 소금쟁이가 더 많이 남았다
    Object.assign(big, { hp: 400_000, maxHp: 2_000_000 });
    expect(all(wait(b, turns - 1), 'leave')).toEqual([]);
    const ev = still(b);
    expect([u.mob, u.hp > 0, all(ev, 'leave').map((e) => e.uid)]).toEqual([into, true, [full.uid]]);
    expect([full.gone, big.gone, b.slain]).toEqual([true, false, []]);
  });

  it('곁에 아무도 없으면 그냥 깨어난다', () => {
    const b = pit(['warrior'], ['cuckooegg']);
    const ev = wait(b);
    expect([foe(b).mob, all(ev, 'leave'), b.over]).toEqual([into, [], null]);
  });

  it('왕은 밀어내지 않는다. 왕보다 약한 것이 곁에 있으면 그것을 밀어낸다', () => {
    const alone = tough(stage({ heroes: ['warrior'], mobs: ['cranescholar', 'cuckooegg'], boss: 'cranescholar' }));
    expect([all(wait(alone), 'leave'), foe(alone, 1).mob, foe(alone).gone]).toEqual([[], into, false]);
    const b = tough(stage({ heroes: ['warrior'], mobs: ['cranescholar', 'cuckooegg', 'strider'], boss: 'cranescholar' }));
    foe(b, 2).hp = 10;
    wait(b);
    expect([foe(b).gone, foe(b, 2).gone]).toEqual([false, true]);
  });

  it('뻐꾸기가 두고 간 알은 두고 간 턴을 빼고 센다', () => {
    const b = hardy(pit(['warrior'], ['cuckoo', 'strider']));
    until(b, (u) => u.gone);
    const u = living(b, 'enemy').find((x) => x.mob === 'cuckooegg')!;
    wait(b, turns - 1);
    expect(u.mob).toBe('cuckooegg');
    still(b);
    expect([u.mob, foe(b, 1).gone]).toEqual([into, true]);
  });

  it('얼거나 굳은 턴에는 깨어나지 않는다', () => {
    for (const s of ['frost', 'stun'] as const) {
      const b = pit(['warrior'], ['cuckooegg', 'strider']);
      wait(b, turns - 1);
      foe(b).status[s] = 1;
      still(b);
      expect([foe(b).mob, foe(b, 1).gone], s).toEqual(['cuckooegg', false]);
      still(b);
      expect([foe(b).mob, foe(b, 1).gone], s).toEqual([into, true]);
    }
  });
});

describe('우렁각시', () => {
  const trait = traitIn('pondsnail', 'cook');
  /** 전사는 조금, 주술사는 많이 다쳤다 */
  const kitchen = (mobs: DenMob[] = ['pondsnail', 'strider'], heroes: ClassId[] = ['warrior', 'mage']): Battle => {
    const b = hardy(pit(heroes, mobs));
    for (const u of living(b, 'ally')) u.hp = u.maxHp * (u.cls === 'mage' ? 0.2 : 0.6);
    return b;
  };
  const meals = (ev: BattleEvent[], u: Unit): string[] => all(ev, 'heal').filter((e) => e.by === u.uid).map((e) => e.uid);

  it('맞지 않은 턴 끝에 가장 다친 사람을 정해진 몫만큼 고쳐 준다', () => {
    const b = kitchen();
    const [u, m] = [foe(b), hero(b, 'mage')];
    const ev = still(b);
    expect(meals(ev, u)).toEqual(['mage']);
    expect(all(ev, 'heal').find((e) => e.by === u.uid)!.amount).toBe(Math.round(m.maxHp * TRAITS.cook.by));
  });

  it('맞은 턴은 거르고 다음 턴에는 다시 차린다. 모두를 때리는 기술에 맞아도 그렇다', () => {
    for (const skill of ['fire', 'thunder'] as const) {
      const b = kitchen();
      const u = foe(b);
      const ev = still(b, { mage: cast(hero(b, 'mage'), skill, u) });
      expect([damage(ev, u).length, meals(ev, u)], skill).toEqual([1, []]);
      expect(meals(still(b), u), skill).toEqual(['mage']);
    }
  });

  it('굳어 있거나 다친 사람이 없으면 차리지 않는다', () => {
    const numb = kitchen();
    foe(numb).status.stun = 2;
    expect(meals(still(numb), foe(numb))).toEqual([]);
    const b = hardy(pit(['warrior'], ['pondsnail', 'strider']));
    expect(meals(still(b), foe(b))).toEqual([]);
  });

  it('독과 화상에 깎인 것은 들킨 것이 아니라 그대로 차린다', () => {
    const b = kitchen();
    const u = Object.assign(foe(b), { status: { poison: 3, burn: 3 }, sting: { poison: 10, burn: 10 } });
    const ev = still(b);
    expect([damage(ev, u).length, meals(ev, u)]).toEqual([2, ['mage']]);
  });

  it('맞아도 덤비지 않는다', () => {
    const b = kitchen();
    const u = foe(b);
    for (let i = 0; i < 6; i++) {
      const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', u) });
      expect(all(ev, 'melee').filter((e) => e.uid === u.uid)).toEqual([]);
    }
  });

  it('겨눈 적이 먼저 쓰러져도 대신 우렁이를 때리지 않는다', () => {
    const b = kitchen(['pondsnail', 'strider'], ['warrior', 'rogue']);
    const [u, prey1] = [foe(b), frail(foe(b, 1))];
    const ev = still(b, { warrior: hit(prey1), rogue: hit(prey1) });
    expect([fell(ev, prey1), damage(ev, u)]).toEqual([true, []]);
  });

  it('저희만 남으면 고기를 하나씩 두고 떠난다. 그 턴에 맞았어도 그렇다', () => {
    const b = kitchen(['pondsnail', 'pondsnail', 'strider']);
    const { item } = trait.leaves;
    const before = b.bag[item];
    still(b);
    expect([b.over, b.bag[item]]).toEqual([null, before]);
    const ev = still(b, { warrior: hit(frail(foe(b, 2))), mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect([b.over, b.bag[item], b.slain]).toEqual(['win', before + 2, ['strider']]);
    expect(all(ev, 'leave').map((e) => e.uid)).toEqual([foe(b).uid, foe(b, 1).uid]);
  });
});

describe('어지럼', () => {
  /** 어지러운 사람이 첫째 적을 겨누기를 되풀이한다. 맞은 적들을 돌려준다 */
  const swings = (cls: ClassId, act: (b: Battle, u: Unit) => ReturnType<typeof hit>, mobs: DenMob[] = ['strider', 'strider', 'strider']): Set<string> => {
    const b = hardy(pit([cls], mobs));
    const u = hero(b, cls);
    const met = new Set<string>();
    for (let i = 0; i < 24; i++) {
      Object.assign(u, { mp: u.maxMp, cooldown: {} });
      u.status.dizzy = 2;
      const ev = still(b, { [cls]: act(b, u) });
      for (const x of foes(b)) if (damage(ev, x).length > 0) met.add(x.uid);
    }
    return met;
  };

  it('적 하나를 겨눈 기본 공격과 기술이 아무 적에게나 간다', () => {
    const everyone = new Set(['e1', 'e2', 'e3']);
    expect(swings('warrior', (b) => hit(foe(b)))).toEqual(everyone);
    expect(swings('mage', (b, u) => cast(u, 'fire', foe(b)))).toEqual(everyone);
  });

  it('적이 하나뿐이면 그것을 친다', () => {
    expect(swings('mage', (b, u) => cast(u, 'fire', foe(b)), ['strider']).size).toBe(1);
  });

  it('합격기로 하나를 겨눠도 아무 적에게나 간다', () => {
    const met = new Set<string>();
    for (let seed = 0; seed < 16; seed++) {
      const b = tough(stage({ heroes: ['warrior', 'rogue'], mobs: ['strider', 'strider', 'strider'], seed }));
      hero(b, 'warrior').status.dizzy = 2;
      b.momentum = 100;
      for (const e of all(still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) }), 'combo')) e.targets.forEach((x) => met.add(x));
    }
    expect(met.size).toBe(3);
  });

  it('모두를 때리는 기술과, 고치고 북돋는 일은 그대로다', () => {
    const b = hardy(pit(['mage', 'taoist', 'warrior', 'rogue'], ['strider', 'strider']));
    const [m, t, w] = [hero(b, 'mage'), hero(b, 'taoist'), hero(b, 'warrior')];
    const ev = still(b, { mage: cast(Object.assign(m, { status: { dizzy: 2 } }), 'thunder') });
    expect(foes(b).map((u) => damage(ev, u).length)).toEqual([1, 1]);
    for (const skill of ['heal', 'might'] as const) {
      for (let i = 0; i < 6; i++) {
        t.status.dizzy = 2;
        Object.assign(t, { mp: t.maxMp, cooldown: {} });
        w.hp = 1;
        const [e] = all(still(b, { taoist: cast(t, skill, w) }), 'skill');
        expect(e!.targets, skill).toEqual(['warrior']);
      }
    }
  });

  it('팽이치기에 맞으면 걸려 다음 턴까지 가고, 정화하면 가신다', () => {
    const spun = (heroes: ClassId[]): Battle => {
      const b = hardy(pit(heroes, ['whirligig']));
      until(b, () => {
        will(foe(b), 'spinbump', heroes[0]);
        return has(hero(b, heroes[0]!), 'dizzy');
      });
      return b;
    };
    const b = spun(['warrior']);
    still(b);
    expect(has(hero(b, 'warrior'), 'dizzy')).toBe(false);
    const c = spun(['taoist']);
    expect(marks(still(c, { taoist: cast(hero(c, 'taoist'), 'purify') }), 'dizzy', false)).toEqual(['taoist']);
  });
});

describe('고집', () => {
  const { by } = TRAITS.stubborn;
  /** 한 번도 맞지 않은 나귀에 견주어, 이 사람이 때리면 듣는 몫 */
  const heed = (b: Battle, cls: ClassId): number => {
    const force = (x: Battle): number => {
      freeze(x);
      return blow(x, hero(x, cls), foe(x), 'normal');
    };
    return force(b) / force(pit([cls], ['donkey']));
  };

  it('이어서 때리면 정해진 몫만 듣고, 예상 피해도 그만큼 준다', () => {
    const b = pit(['warrior'], ['donkey']);
    const [u, w] = [foe(b), hero(b, 'warrior')];
    const told = (): number => (freeze(b), forecast(b, w, hit(u))!);
    const first = told();
    const one = damage(still(b, { warrior: hit(u) }), u)[0]!;
    expect(told() / first).toBeCloseTo(by, 2);
    const two = damage(still(b, { warrior: hit(u) }), u)[0]!;
    expect(near(two / one, by)).toBe(true);
    // 쉬었다가 때려도 지난번에 때린 사람이다
    still(b);
    expect(heed(b, 'warrior')).toBeCloseTo(by);
  });

  it('셋이 번갈아 때리면 모두 제대로 듣는다', () => {
    const b = pit(['warrior', 'rogue', 'mage'], ['donkey']);
    const u = foe(b);
    const trio = ['warrior', 'rogue', 'mage'] as const;
    trio.forEach((cls, i) => Object.assign(hero(b, cls), { spd: 9_000 - i * 3_000 }));
    freeze(b);
    const whole = trio.map((cls) => (blow(b, hero(b, cls), u, 'normal') * hero(b, cls).atk) / 1000);
    for (let i = 1; i <= 3; i++) {
      const dealt = damage(still(b, { warrior: hit(u), rogue: hit(u), mage: hit(u) }), u);
      expect(dealt.map((n, k) => near(n, whole[k]!)), `${i}턴`).toEqual([true, true, true]);
    }
    expect(trio.map((cls) => heed(b, cls))).toEqual([1, 1, by].map((n) => expect.closeTo(n)));
  });

  it('한 번에 이어 치는 것은 하나로 친다', () => {
    const b = pit(['warrior'], ['donkey']);
    const dealt = damage(still(b, { warrior: cast(hero(b, 'warrior'), 'double', foe(b)) }), foe(b));
    expect(dealt.length).toBe(3);
    for (const n of dealt) expect(near(n / dealt[0]!, 1)).toBe(true);
    expect(heed(b, 'warrior')).toBeCloseTo(by);
  });

  it('되받아친 것도 때린 것으로 친다', () => {
    const b = hardy(pit(['warrior', 'mage'], ['donkey']));
    freeze(b);
    foe(b).plan = { kind: 'attack', target: 'warrior' };
    turn(b, { warrior: hit(foe(b), 'counter') });
    expect([heed(b, 'warrior'), heed(b, 'mage')]).toEqual([by, 1].map((n) => expect.closeTo(n)));
  });

  it('별똥별을 떨어뜨린 사람도 방금 때린 사람이다', () => {
    const b = pit(['mage', 'warrior'], ['donkey']);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect(damage(still(b), foe(b)).length).toBe(1);
    expect(heed(b, 'mage')).toBeCloseTo(by);
  });

  it('별이 떨어진 다음 턴의 예상 피해가 움직이는 차례와 상관없이 실제와 같다', () => {
    for (const spd of [9_999, 1]) {
      const b = pit(['mage', 'warrior'], ['donkey']);
      const [m, u] = [Object.assign(hero(b, 'mage'), { spd }), foe(b)];
      still(b, { mage: cast(m, 'meteor') });
      still(b);
      freeze(b);
      const order = cast(m, 'fire', u);
      const told = forecast(b, m, order)!;
      expect(near(damage(still(b, { mage: order }), u)[0]! / told, 1), `빠르기 ${spd}`).toBe(true);
    }
  });
});

describe('장대높이뛰기', () => {
  const { skill } = MOBS.longhopper.windup!;
  /** 방아깨비가 뛰어오른 참이다 */
  const flown = (heroes: ClassId[], mobs: DenMob[] = ['longhopper']): Battle => {
    const b = hardy(pit(heroes, mobs));
    until(b, (u) => has(u, 'aloft'));
    return b;
  };

  it('뛰어오르면 가까운 공격은 닿지 않고 멀리서 치는 것은 닿는다', () => {
    const b = flown(['warrior', 'mage'], ['longhopper', 'strider']);
    const [u, w, m] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    expect([u.form, plan(u), u.tell?.tone]).toEqual([1, skill, 'warn']);
    expect([aimable(b, w, 'near'), aimable(b, m, 'any').includes(u)]).toEqual([[foe(b, 1)], true]);
    // 땅울림도 떠 있는 것에는 닿지 않는다
    const ev = still(b, { warrior: cast(w, 'quake'), mage: cast(m, 'fire', u) });
    expect(all(ev, 'damage').filter((e) => e.uid === u.uid && e.kind === 'skill').length).toBe(1);
    expect(has(u, 'aloft')).toBe(true);
  });

  it('다음 턴에 내려찍고 바닥에 내려선다. 수비로 받으면 덜 다친다', () => {
    const slams = (stance: 'normal' | 'guard'): number => {
      const b = flown(['warrior']);
      const [u, w] = [Object.assign(foe(b), { atk: 1000 }), hero(b, 'warrior')];
      const ev = turn(b, { warrior: does({ kind: 'rest' }, stance) });
      expect([used(ev, u), forms(ev, u), has(u, 'aloft'), aimable(b, w, 'near')]).toEqual([[skill], [0], false, [u]]);
      // 제 발로 내려선 것이라 무너지지 않는다
      expect(marks(ev, 'broken')).toEqual([]);
      return sum(damage(ev, w));
    };
    expect(near(slams('guard') / slams('normal'), STANCES.guard.take / STANCES.normal.take)).toBe(true);
  });

  it('장대 위에서 덮치고, 때린 뒤에 내려선다', () => {
    const b = flown(['warrior', 'mage']);
    const u = foe(b);
    const ev = turn(b);
    const [to] = all(ev, 'mobskill').find((e) => e.uid === u.uid)!.targets;
    const [skilled, struck, landed] = [at(ev, { t: 'mobskill', uid: u.uid }), at(ev, { t: 'damage', uid: to }), at(ev, { t: 'form', uid: u.uid })];
    expect([skilled >= 0, skilled < struck, struck < landed]).toEqual([true, true, true]);
    // 때린 것과 한 몸짓으로 보여 준다
    expect(all(ev, 'form').map((e) => e.hit)).toEqual([true]);
  });

  it('멀리서 기를 끊으면 떨어져 무너지고 내려찍지 못한다', () => {
    const cuts: [ClassId, SkillId][] = [['rogue', 'vital'], ['mage', 'shock'], ['taoist', 'judge']];
    for (const [cls, id] of cuts) {
      const b = flown([cls]);
      const u = foe(b);
      const ev = turn(b, { [cls]: cast(quick(hero(b, cls)), id, u) });
      expect([all(ev, 'interrupt').map((e) => e.uid), used(ev, u), forms(ev, u), has(u, 'aloft')], id).toEqual([[u.uid], [], [0], false]);
      expect(marks(ev, 'broken'), id).toContain(u.uid);
    }
  });

  it('기를 끊는 합격기에도 떨어진다', () => {
    const b = flown(['mage', 'taoist']);
    b.momentum = 100;
    const ev = turn(b, { mage: does({ kind: 'combo', combo: 'stormcall', mate: 'taoist' }) });
    expect([all(ev, 'combo').length, used(ev, foe(b)), forms(ev, foe(b))]).toEqual([1, [], [0]]);
  });

  it('기를 끊지 않는 기술로는 떨어뜨리지 못한다', () => {
    const b = flown(['mage']);
    const u = foe(b);
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'fire', u) });
    expect([at(ev, { t: 'interrupt' }), used(ev, u)]).toEqual([-1, [skill]]);
  });

  it('떨어진 뒤에 온 가까운 공격은 그 턴에 닿는다', () => {
    const b = flown(['warrior', 'mage']);
    const [u, w] = [foe(b), Object.assign(hero(b, 'warrior'), { spd: 5_000 })];
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u), warrior: hit(u) });
    expect([damage(ev, u, 'hit').length, damage(ev, w)]).toEqual([1, []]);
  });

  it('뛰기 전에 굳으면 뛰지 못한다', () => {
    const b = hardy(pit(['mage'], ['longhopper']));
    const u = Object.assign(foe(b), { stance: 'normal', plan: { kind: 'charge', skill } });
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'shock', u) });
    expect([all(ev, 'charge'), has(u, 'aloft'), u.form]).toEqual([[], false, 0]);
  });

  it('한 번 끊긴 뒤 다시 뛰면 다음 한 번은 끊기지 않고 떠 있다가 내려찍는다', () => {
    const b = flown(['mage']);
    const [u, m] = [foe(b), quick(hero(b, 'mage'))];
    turn(b, { mage: cast(m, 'shock', u) });
    u.status = { grit: 5 };
    Object.assign(u, { stance: 'normal', plan: { kind: 'charge', skill, target: 'mage' } });
    turn(b);
    m.cooldown = {};
    m.mp = m.maxMp;
    const ev = turn(b, { mage: cast(m, 'shock', u) });
    expect([at(ev, { t: 'interrupt' }), used(ev, u)]).toEqual([-1, [skill]]);
  });
});
