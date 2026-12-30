import { describe, expect, it } from 'vitest';
import { FULL, aimable, beatOf, blockedBy, casts, coolOf, drawn, eyed, forecast, has, holding, living, missOf, nextLit, plainDamage, reachable, resolveRound, veiled, volley, wanted } from '../src/core/battle';
import { lose, rouse } from '../src/core/battle/damage';
import { chooseOrders } from '../src/core/ai';
import { ideasOf } from '../src/core/ai/ideas';
import { blowWorth, look } from '../src/core/ai/view';
import { openBattle } from '../src/core/run';
import { CHARMS } from '../src/data/gear';
import { ITEM_IDS } from '../src/data/items';
import type { Blaze, Duel, Moon, Robber, Shove, Song } from '../src/data/kings';
import { escortOf } from '../src/data/mobs';
import { MOB_SKILLS, SKILLS, STANCES, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import { TRAITS } from '../src/data/traits';
import type { Bag, Battle, BattleEvent, CharmId, ClassId, DenMob, KingId, Order, SkillId, StanceId, Unit } from '../src/core/types';
import { EMPTY, REST, all, blow, cast, court, damage, does, foe, foes, hardy, hero, hit, near, pit, plan, prey, quick, rule, said, stage, still, sum, tough, traitIn, turn, until } from './kit';
import { outfit, place, squad } from './play';

// 반달 고개 둘레의 사냥터에서 처음 나오는 성질과 왕과 노리개. 수치는 자료(data/traits, data/kings, data/gear)에서 읽는다

/** 가방에 든 것을 모두 센 수 */
const load = (b: Battle): number => sum(ITEM_IDS.map((id) => b.bag[id]));
/** 한 턴 동안 이 적에게 벌어진 일 */
const rows = (ev: BattleEvent[], u: Unit): number[] => all(ev, 'row').filter((e) => e.uid === u.uid).map((e) => e.row);
const fades = (ev: BattleEvent[], u: Unit): boolean => all(ev, 'leave').some((e) => e.uid === u.uid && e.fades === true);

describe('밤눈', () => {
  it('숨은 사람도 찾아내고, 호령에 이끌리지 않는다', () => {
    const b = pit(['warrior', 'rogue'], ['owl', 'flyingsq']);
    const [owl, squirrel, rogue] = [foe(b), foe(b, 1), hero(b, 'rogue')];
    rogue.status.hide = 3;
    expect([owl, squirrel].map((f) => reachable(b, f, 'any').includes(rogue))).toEqual([true, false]);
    delete rogue.status.hide;
    hero(b, 'warrior').status.taunt = 3;
    expect([owl, squirrel].map((f) => drawn(b, f)?.uid)).toEqual([undefined, 'warrior']);
  });
});

describe('활강', () => {
  it('맞을 때마다 앞줄과 뒷줄을 오가고, 얼거나 굳으면 그대로 있다', () => {
    const b = pit(['mage'], ['flyingsq', 'owl']);
    const [u, mage] = [foe(b), hero(b, 'mage')];
    const fire = (): number[] => rows(still(b, { mage: cast(mage, 'fire', u) }), u);
    expect([fire(), fire()]).toEqual([[1], [0]]);
    for (const s of ['frost', 'stun'] as const) {
      u.status[s] = 3;
      expect(fire(), s).toEqual([]);
      delete u.status[s];
    }
    expect(rows(still(b, { mage: cast(mage, 'fire', foe(b, 1)) }), foe(b, 1))).toEqual([]);
  });

  it('뒤로 옮겨 간 뒤에 온 가까운 공격은 앞에 선 적이 받는다', () => {
    const b = pit(['mage', 'warrior'], ['flyingsq', 'owl']);
    const [u, owl] = [foe(b), foe(b, 1)];
    quick(hero(b, 'mage'));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', u), warrior: hit(u) });
    expect(damage(ev, owl, 'hit')).toHaveLength(1);
    expect(damage(ev, u, 'hit')).toHaveLength(0);
  });

  it('턴 끝에 떨어진 별똥별에 맞으면 다음 턴이 되기 전에 옮겨 간다', () => {
    const b = pit(['mage'], ['flyingsq', 'owl']);
    still(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    expect([still(b), still(b)].map((ev) => rows(ev, foe(b)))).toEqual([[1], []]);
  });
});

describe('떠먹기와 떨구기', () => {
  it('국자에 맞으면 가진 마력의 정해진 몫을 떠먹힌다', () => {
    const b = pit(['mage'], ['scops']);
    const m = hero(b, 'mage');
    m.mp = m.maxMp;
    Object.assign(foe(b), { atk: 1, stance: 'normal', plan: { kind: 'skill', skill: 'ladlescoop', target: 'mage' } });
    const ev = turn(b);
    expect(all(ev, 'mp').map((e) => e.mp)).toContain(m.maxMp - Math.round(m.maxMp * MOB_SKILLS.ladlescoop.sips!));
  });

  it('새총을 쏠 때마다 솔방울을 떨구되, 정해진 수까지만이다', () => {
    const { mob, most } = MOB_SKILLS.slingshot.drops!;
    const b = pit(['warrior'], ['treesquirrel']);
    const fallen = Array.from({ length: most + 2 }, () => {
      Object.assign(foe(b), { atk: 1, stance: 'normal', plan: { kind: 'skill', skill: 'slingshot', target: 'warrior' } });
      turn(b);
      return foes(b).filter((x) => x.mob === mob).length;
    });
    expect(fallen).toEqual(Array.from({ length: most + 2 }, (_, i) => Math.min(i + 1, most)));
  });
});

describe('위장', () => {
  it('튀어나오기 전에는 따로 겨눌 수 없고, 혼자 남으면 겨눌 수 있다', () => {
    const b = pit(['warrior', 'mage'], ['wildcat', 'owl']);
    const [cat, owl, mage] = [foe(b), foe(b, 1), hero(b, 'mage')];
    expect(cat.tell).toEqual({ text: traitIn('wildcat', 'lurk').hint, tone: 'warn' });
    expect([aimable(b, mage, 'any'), aimable(b, hero(b, 'warrior'), 'near')]).toEqual([[owl], [owl]]);
    expect(reachable(b, mage, 'any')).toHaveLength(2);
    owl.hp = 0;
    expect(aimable(b, mage, 'any')).toEqual([cat]);
  });

  it('첫 차례에 튀어나오며 크게 치고, 그 뒤로는 겨눌 수 있다', () => {
    const b = pit(['warrior'], ['wildcat', 'owl']);
    const { leaps, pounce } = traitIn('wildcat', 'lurk');
    const ev = turn(b);
    expect(said(ev)).toContain(leaps);
    expect(all(ev, 'mobskill').find((e) => e.uid === foe(b).uid)?.skill).toBe(pounce);
    expect(aimable(b, hero(b, 'warrior'), 'near')).toContain(foe(b));
    expect(said(turn(b))).not.toContain(leaps);
  });

  it('모두를 때리는 기술에 맞으면 그 자리에서 들통난다', () => {
    const b = pit(['mage', 'warrior'], ['wildcat', 'owl']);
    quick(hero(b, 'mage'));
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'thunder'), warrior: hit(foe(b)) });
    expect(said(ev)).toContain(traitIn('wildcat', 'lurk').leaps);
    expect(damage(ev, foe(b), 'hit')).toHaveLength(1);
  });
});

describe('손버릇', () => {
  const den = (bag: Bag): Battle => tough(stage({ heroes: ['warrior'], mobs: ['weasel'], more: { bag } }));

  it('가방에서 하나를 훔치고, 정해진 턴 뒤에 달아난다', () => {
    const b = den({ ...EMPTY, meat: 2 });
    const u = foe(b);
    expect(plan(u)).toBe(traitIn('weasel', 'filch').snatch);
    expect(said(turn(b))).toContain('훔쳤다');
    expect(b.bag.meat).toBe(1);
    for (let i = 1; i < TRAITS.filch.turns; i++) {
      turn(b);
      expect(u.gone, `${i}턴 뒤`).toBe(false);
    }
    turn(b);
    expect([u.gone, b.bag.meat]).toEqual([true, 1]);
  });

  it('달아나기 전에 잡으면 갑절로 돌려받는다', () => {
    const b = den({ ...EMPTY, wine: 1 });
    turn(b);
    expect(b.bag.wine).toBe(0);
    foe(b).hp = 1;
    turn(b, { warrior: hit(foe(b)) });
    expect(b.bag.wine).toBe(TRAITS.filch.by);
  });

  it('가방이 비었으면 훔치지도 달아나지도 않고 덤빈다', () => {
    const b = den({ ...EMPTY });
    for (let i = 0; i < TRAITS.filch.turns + 3; i++) {
      expect(['attack', undefined]).toContain(plan(foe(b)));
      turn(b);
    }
    expect([foe(b).gone, load(b)]).toEqual([false, 0]);
  });

  it('훔친 것이 무거워, 달아날 때는 느린 사람보다도 늦게 움직인다', () => {
    const b = den({ ...EMPTY, meat: 1 });
    const u = foe(b);
    u.spd = hero(b, 'warrior').spd * 10;
    for (let i = 0; i < TRAITS.filch.turns; i++) turn(b);
    expect([plan(u), u.gone]).toEqual(['flee', false]);
    u.hp = 1;
    turn(b, { warrior: hit(u) });
    expect([u.hp, b.bag.meat]).toEqual([0, TRAITS.filch.by]);
  });
});

describe('짝', () => {
  it('짝이 곁에 있으면 덜 다치고, 짝을 잃으면 성이 나 끝까지 간다', () => {
    const b = pit(['warrior'], ['marten', 'marten', 'badger']);
    const [one, two, me] = [foe(b), foe(b, 1), hero(b, 'warrior')];
    const paired = blow(b, me, one);
    const ev: BattleEvent[] = [];
    lose(b, ev, two, two.hp);
    expect(has(one, 'rage')).toBe(true);
    expect(paired / blow(b, me, one)).toBeCloseTo(1 - TRAITS.twin.by);
    expect(has(foe(b, 2), 'rage')).toBe(false);
    for (let i = 0; i < 6; i++) still(b);
    expect(has(one, 'rage')).toBe(true);
  });
});

describe('줄줄이', () => {
  it('맨 앞의 것이 문 사람을 모두 따라 물고, 뒤로 갈수록 더 아프다', () => {
    const b = hardy(pit(['warrior', 'rogue', 'mage'], ['shrew', 'shrew', 'shrew']));
    for (let i = 0; i < 5; i++) {
      expect(foes(b).map((u) => volley(u)[0])).toEqual([1, 1 + TRAITS.train.by, 1 + 2 * TRAITS.train.by]);
      const bites = all(turn(b), 'melee').filter((e) => e.uid.startsWith('e'));
      expect(bites.map((e) => e.uid)).toEqual(foes(b).map((u) => u.uid));
      expect(new Set(bites.map((e) => e.target)).size).toBe(1);
    }
  });

  it('맨 앞의 것이 굳거나 쓰러지면 뒤의 것이 모두 걸려 넘어져 그 턴을 쉰다', () => {
    for (const fell of [false, true]) {
      const b = pit(['mage'], ['shrew', 'shrew', 'shrew']);
      const mage = quick(hero(b, 'mage'));
      const [head, ...rest] = foes(b);
      if (fell) head!.hp = 1;
      const ev = turn(b, { mage: cast(mage, fell ? 'fire' : 'shock', head) });
      expect(all(ev, 'trip').map((e) => e.uid)).toEqual(rest.map((u) => u.uid));
      expect(all(ev, 'melee')).toHaveLength(0);
      // 다음 턴에는 그다음 것이 앞장선다
      if (fell) expect(rest.map((u) => volley(u)[0])).toEqual([1, 1 + TRAITS.train.by]);
    }
  });

  it('뒤의 것이 쓰러지면 앞의 것은 그대로 문다', () => {
    const b = pit(['mage'], ['shrew', 'shrew', 'shrew']);
    foe(b, 1).hp = 1;
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'fire', foe(b, 1)) });
    expect(all(ev, 'trip')).toHaveLength(0);
    expect(all(ev, 'melee').map((e) => e.uid)).toEqual([foe(b).uid, foe(b, 2).uid]);
  });
});

describe('느긋함', () => {
  it('맞기 전에는 아무것도 하지 않고, 맞으면 성을 내고 덤빈다', () => {
    const b = pit(['warrior'], ['panda', 'badger']);
    const [u, { hint, wakes }] = [foe(b), traitIn('panda', 'lazy')];
    for (let i = 0; i < 4; i++) {
      expect([u.plan?.kind, u.tell?.text]).toEqual(['idle', hint]);
      expect(prey(turn(b), u)).toEqual([]);
    }
    const ev = turn(b, { warrior: hit(u) });
    expect(said(ev)).toContain(wakes);
    expect([has(u, 'rage'), u.plan?.kind === 'idle']).toEqual([true, false]);
    expect(prey(turn(b), u)).toEqual(['warrior']);
  });

  it('느긋한 것만 남으면 먹던 것을 두고 떠난다. 잡은 것으로 치지 않는다', () => {
    const b = pit(['warrior'], ['panda', 'badger']);
    const { item, how } = traitIn('panda', 'lazy').leaves;
    const [had, { exp, level }] = [b.bag[item], hero(b, 'warrior')];
    foe(b, 1).hp = 1;
    const ev = turn(b, { warrior: hit(foe(b, 1)) });
    expect(said(ev)).toContain(how);
    expect([b.over, b.bag[item] - had, b.slain]).toEqual(['win', 1, ['badger']]);
    // 오소리를 잡은 경험만 얻는다
    const alone = pit(['warrior'], ['badger']);
    foe(alone).hp = 1;
    turn(alone, { warrior: hit(foe(alone)) });
    expect([hero(b, 'warrior').exp - exp, hero(b, 'warrior').level - level]).toEqual([hero(alone, 'warrior').exp - exp, hero(alone, 'warrior').level - level]);
  });

  it('노리던 적이 먼저 쓰러져도 남은 매가 대신 깨우지 않는다', () => {
    const ways: ((b: Battle, last: Unit) => Partial<Record<ClassId, Order>>)[] = [
      (_, last) => ({ warrior: hit(last), rogue: hit(last) }),
      (b, last) => ({ warrior: cast(hero(b, 'warrior'), 'double', last) }),
      (b, last) => ({ warrior: hit(last), mage: cast(hero(b, 'mage'), 'fire', last) }),
    ];
    for (const [i, way] of ways.entries()) {
      const b = pit(['warrior', 'rogue', 'mage'], ['panda', 'badger']);
      foe(b, 1).hp = 1;
      const ev = turn(b, way(b, foe(b, 1)));
      expect([damage(ev, foe(b)).length, b.over], `${i + 1}번째`).toEqual([0, 'win']);
      if (i !== 1) expect(said(ev)).toContain('더 칠 적이 없다');
    }
  });

  it('합격기로 노리던 적이 먼저 쓰러져도 대신 깨우지 않고, 기세를 남긴다', () => {
    const b = pit(['warrior', 'rogue', 'mage'], ['panda', 'badger']);
    b.momentum = FULL;
    const [lazy, last] = [foe(b), foe(b, 1)];
    last.hp = 1;
    const ev = turn(b, { mage: cast(quick(hero(b, 'mage')), 'fire', last), warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: last.uid }) });
    expect([last.hp, damage(ev, lazy).length, all(ev, 'combo').length, b.over, b.momentum]).toEqual([0, 0, 0, 'win', FULL]);
  });

  it('다른 적이 먼저 쓰러진 턴에 고쳐도, 인과응보가 대신 깨우지 않는다', () => {
    const b = pit(['warrior', 'taoist'], ['panda', 'badger']);
    const [lazy, last, t] = [foe(b), foe(b, 1), hero(b, 'taoist')];
    t.arts = ['karma'];
    hero(b, 'warrior').hp = 1;
    last.hp = 1;
    const ev = turn(b, { warrior: { stance: 'first', cmd: hit(last).cmd }, taoist: cast(t, 'heal', hero(b, 'warrior')) });
    expect([all(ev, 'heal').some((e) => e.uid === 'warrior'), damage(ev, lazy).length, has(lazy, 'rage'), b.over]).toEqual([true, 0, false, 'win']);
  });

  it('깨운 것은 혼자 남아도 떠나지 않는다', () => {
    const b = pit(['warrior'], ['panda']);
    turn(b, { warrior: hit(foe(b)) });
    turn(b);
    expect([b.over, foe(b).gone]).toEqual([null, false]);
  });
});

describe('불쏘시개', () => {
  const pile = (): Battle => {
    const b = pit(['mage', 'warrior'], ['pinecone', 'pinecone', 'badger']);
    for (const u of foes(b).slice(0, 2)) Object.assign(u, { hp: 10_000, maxHp: 10_000 });
    return b;
  };

  it('불에 맞으면 터져 곁의 적을 다치게 하고, 다른 솔방울까지 이어 터진다', () => {
    const b = pile();
    const big = foe(b, 2);
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) });
    expect(all(ev, 'burst').map((e) => e.uid)).toEqual([foe(b).uid, foe(b, 1).uid]);
    expect(damage(ev, big)).toEqual([10_000 * TRAITS.tinder.by, 10_000 * TRAITS.tinder.by]);
    expect(b.slain).toEqual(['pinecone', 'pinecone']);
    expect(damage(ev, hero(b, 'warrior'))).toEqual([]);
  });

  it('불에 타다가도 터지고, 불이 아닌 것으로 쓰러뜨리면 터지지 않는다', () => {
    const b = pile();
    Object.assign(foe(b), { sting: { burn: 10 } });
    foe(b).status.burn = 2;
    expect(all(still(b), 'burst')).toHaveLength(2);
    const c = pile();
    foe(c).hp = 1;
    const ev = still(c, { warrior: hit(foe(c)) });
    expect([foe(c).hp, all(ev, 'burst').length]).toEqual([0, 0]);
  });
});

describe('쪼기', () => {
  it('때릴 때마다 금이 겹겹이 쌓이고, 겹마다 더 아프다. 정화하면 모두 메워진다', () => {
    const b = hardy(pit(['warrior', 'taoist'], ['woodpecker']));
    const [bird, me] = [foe(b), hero(b, 'warrior')];
    const { takes, stacks } = STATUSES.cracked;
    const bare = blow(b, bird, me);
    const peck = (): number => {
      Object.assign(bird, { stance: 'normal', plan: { kind: 'attack', target: 'warrior' } });
      turn(b);
      return blow(b, bird, me) / bare;
    };
    for (let i = 1; i <= stacks + 1; i++) expect(peck(), `${i}번`).toBeCloseTo(takes ** Math.min(i, stacks));
    still(b, { taoist: cast(hero(b, 'taoist'), 'purify') });
    expect([has(me, 'cracked'), blow(b, bird, me) / bare]).toEqual([false, 1]);
    // 메운 뒤에는 한 겹부터 다시 쌓인다
    expect(peck()).toBeCloseTo(takes);
  });
});

describe('시끄러움', () => {
  it('서 있는 동안 기세가 차지 않고, 굳거나 겁을 먹거나 쓰러지면 다시 찬다', () => {
    const b = pit(['warrior'], ['cicada', 'badger']);
    const din = foe(b);
    const gain = (): number => {
      b.momentum = 0;
      rouse(b, 10);
      return b.momentum;
    };
    expect(gain()).toBe(0);
    for (const s of ['stun', 'fear', 'charm'] as const) {
      din.status[s] = 2;
      expect(gain(), s).toBeGreaterThan(0);
      delete din.status[s];
    }
    din.hp = 0;
    expect(gain()).toBeGreaterThan(0);
  });
});

describe('하루살이', () => {
  it('정해진 턴이 되면 모두에게 가진 것을 터뜨리고 진다. 얻을 것이 없다', () => {
    const { skill, turns } = traitIn('mayfly', 'mayfly');
    const b = pit(['warrior', 'mage'], ['mayfly']);
    const [u, { exp }] = [foe(b), hero(b, 'warrior')];
    for (let i = 1; i < turns; i++) {
      expect(plan(u), `${i}턴`).not.toBe(skill);
      turn(b);
    }
    expect(plan(u)).toBe(skill);
    const ev = turn(b);
    expect(prey(ev, u)).toEqual(['warrior', 'mage']);
    expect([fades(ev, u), b.over, b.slain, b.coins, hero(b, 'warrior').exp - exp]).toEqual([true, 'win', [], 0, 0]);
  });
});

describe('합창', () => {
  const band = (mobs: DenMob[]): Battle => {
    const b = pit(['warrior'], mobs);
    for (const u of foes(b)) u.hp = u.maxHp / 2;
    return b;
  };
  const healed = (b: Battle): number[] => foes(b).map((u) => sum(all(still(structuredClone(b)), 'heal').filter((e) => e.uid === u.uid).map((e) => e.amount)) / u.maxHp);

  it('우는 벌레가 둘 이상이면 턴이 끝날 때마다 적이 모두 낫는다', () => {
    expect(healed(band(['katydid', 'cicada', 'mayfly']))).toEqual([TRAITS.choir.by, TRAITS.choir.by, TRAITS.choir.by]);
    expect(healed(band(['katydid', 'mayfly']))).toEqual([0, 0]);
    // 이끄는 여치가 없으면 매미끼리는 노래하지 않는다
    expect(healed(band(['cicada', 'cicada']))).toEqual([0, 0]);
  });

  it('하나를 굳히거나 겁을 주면 그친다', () => {
    for (const s of ['stun', 'fear'] as const) {
      const b = band(['katydid', 'katydid']);
      foe(b).status[s] = 4;
      expect(healed(b), s).toEqual([0, 0]);
    }
  });
});

describe('불가죽', () => {
  it('가까이서 때리면 불이 옮고, 멀리서 치면 옮지 않는다', () => {
    const b = hardy(pit(['warrior', 'mage'], ['firelizard']));
    const [w, m] = [hero(b, 'warrior'), hero(b, 'mage')];
    still(b, { warrior: hit(foe(b)), mage: cast(m, 'frost', foe(b)) });
    expect([has(w, 'burn'), has(m, 'burn')]).toEqual([true, false]);
    // 옮은 화상은 정해진 턴 동안 아프다
    const ticks = [];
    for (let i = 0; i < 5; i++) ticks.push(damage(still(b), w, 'burn').length);
    expect(sum(ticks) + 1).toBe(TRAITS.ignite.turns + 1);
  });
});

describe('불씨', () => {
  const stump = (heroes: ClassId[] = ['warrior', 'mage']): [Battle, Unit] => {
    const b = pit(heroes, ['charstump', 'badger']);
    const u = foe(b);
    u.hp = 1;
    return [b, u];
  };

  it('쓰러져도 불씨로 남았다가 턴이 끝날 때 되살아나고, 두 번째에는 그대로 진다', () => {
    const [b, u] = stump();
    const ev = still(b, { warrior: hit(u) });
    expect(all(ev, 'form').filter((e) => e.uid === u.uid).map((e) => e.form)).toEqual([1, 0]);
    expect([u.hp, b.slain]).toEqual([Math.round(u.maxHp * TRAITS.rise.by), []]);
    u.hp = 1;
    still(b, { warrior: hit(u) });
    expect([u.hp, b.slain]).toEqual([0, ['charstump']]);
  });

  it('불씨로 남은 턴에 한 번 더 치면 꺼지고, 그 턴에 덤비지도 못한다', () => {
    const [b, u] = stump();
    quick(hero(b, 'warrior'));
    const ev = turn(b, { warrior: hit(u), mage: cast(hero(b, 'mage'), 'fire', u) });
    expect([u.hp, b.slain, prey(ev, u)]).toEqual([0, ['charstump'], []]);
    const [c, x] = stump();
    quick(hero(c, 'warrior'));
    expect(prey(turn(c, { warrior: hit(x) }), x)).toEqual([]);
    expect(x.hp).toBeGreaterThan(1);
  });

  it('얼음으로 쓰러뜨리거나 얼어 있으면 불씨가 남지 않는다', () => {
    const [b, u] = stump();
    still(b, { mage: cast(hero(b, 'mage'), 'frost', u) });
    expect(u.hp).toBe(0);
    const [c, x] = stump();
    x.status.frost = 3;
    still(c, { warrior: hit(x) });
    expect(x.hp).toBe(0);
  });
});

describe('재', () => {
  it('눈에 재가 들어가면 기본 공격이 자주 빗나가고, 기술은 그대로 맞는다', () => {
    const b = pit(['warrior', 'mage'], ['ashcrane']);
    const [w, m, u] = [hero(b, 'warrior'), hero(b, 'mage'), foe(b)];
    expect(missOf(w, u)).toBe(0);
    for (const x of [w, m]) x.status.sooty = 999;
    expect(missOf(w, u)).toBeCloseTo(STATUSES.sooty.by);
    let landed = 0;
    for (let i = 0; i < 200; i++) landed += damage(still(b, { warrior: hit(u) }), u, 'hit').length;
    expect(near(1 - landed / 200, STATUSES.sooty.by, 0.25)).toBe(true);
    for (let i = 0; i < 30; i++) expect(damage(still(b, { mage: cast(m, 'fire', u) }), u, 'skill')).toHaveLength(1);
  });
});

describe('달빛을 따라가는 왕', () => {
  const r: Moon = rule('eagleowl', 'moon');
  const lit = (b: Battle): Unit | undefined => living(b, 'ally').find((x) => has(x, 'moonlit'));

  it('한 사람씩 차례로 비추고, 정해진 턴마다 구름이 낀다', () => {
    const b = court('eagleowl', ['warrior', 'mage', 'rogue']);
    const order = ['warrior', 'mage', 'rogue'];
    let nth = 0;
    for (let i = 1; i <= r.every * 3; i++) {
      const cloudy = i % r.every === 0;
      expect(lit(b)?.uid, `${i}턴`).toBe(cloudy ? undefined : order[nth % order.length]);
      expect(foe(b).form).toBe(cloudy ? 1 : 0);
      if (!cloudy) nth += 1;
      turn(b);
    }
  });

  it('쓰러진 사람은 건너뛴다', () => {
    const b = court('eagleowl', ['warrior', 'mage', 'rogue']);
    hero(b, 'mage').hp = 0;
    expect(nextLit(b, foe(b))?.uid).toBe('rogue');
    turn(b);
    expect(lit(b)?.uid).toBe('rogue');
  });

  it('비친 사람은 또렷이 보고 치고, 나머지는 흐릿하게 친다. 구름이 끼면 모두 그대로다', () => {
    const b = court('eagleowl', ['warrior', 'rogue']);
    const [w, k, u] = [hero(b, 'warrior'), hero(b, 'rogue'), foe(b)];
    const plain = (x: Unit): number => plainDamage(b, x, { ...u, mem: {} }, 1000, { kind: 'hit' });
    expect([blow(b, w, u) / plain(w), blow(b, k, u) / plain(k)]).toEqual([r.bright, r.dim]);
    until(b, (x) => x.form === 1);
    expect([blow(b, w, u) / plain(w), blow(b, k, u) / plain(k)]).toEqual([1, 1]);
  });

  it('합격기는 둘 가운데 하나만 비쳐도 또렷이 들어간다', () => {
    const b = court('eagleowl', ['warrior', 'mage', 'rogue']);
    const [w, k] = [hero(b, 'warrior'), hero(b, 'rogue')];
    b.momentum = FULL;
    const force = (who: Unit, mate: Unit): number => forecast(b, who, does({ kind: 'combo', combo: 'cross', mate: mate.uid, target: foe(b).uid }))!;
    expect(lit(b)).toBe(w);
    const [led, lent] = [force(w, k), force(k, w)];
    turn(b);
    expect(lit(b)).toBe(hero(b, 'mage'));
    expect(led / force(w, k)).toBeCloseTo(r.bright / r.dim, 1);
    expect(lent / force(k, w)).toBeCloseTo(r.bright / r.dim, 1);
  });

  it('비친 사람을 노린다. 뒷줄에 있어도 숨어 있어도 닿고, 호령하면 끌려간다', () => {
    const b = hardy(court('eagleowl', ['warrior', 'rogue', 'mage']));
    for (let i = 0; i < r.every * 4; i++) {
      const to = lit(b);
      hero(b, 'rogue').status.hide = 5;
      if (to) expect(foe(b).tell?.target).toBe(to.uid);
      const ev = turn(b);
      if (to) expect(prey(ev, foe(b)), `${i + 1}턴`).toEqual([to.uid]);
    }
    until(b, () => lit(b)?.uid === 'mage');
    expect(prey(turn(b, { warrior: cast(quick(hero(b, 'warrior')), 'roar') }), foe(b))).toEqual(['warrior']);
  });
});

describe('기술을 훔치는 왕', () => {
  const r: Robber = rule('weaselking', 'robber');
  /** 전사를 엿보고 있는 왕 */
  const eyeing = (heroes: ClassId[] = ['warrior', 'taoist'], hp?: number): [Battle, Unit, Unit] => {
    const b = hardy(court('weaselking', heroes, { alone: true, ...(hp ? { hp } : {}) }));
    const [u, w] = [foe(b), hero(b, 'warrior')];
    for (const x of living(b, 'ally')) delete x.mem.eyed;
    w.mem.eyed = 1;
    Object.assign(u.mem, { watch: 1 });
    u.tell = { text: r.says.watch, tone: 'warn', target: w.uid };
    return [b, u, w];
  };
  /** 전사의 하늘베기를 훔친 왕 */
  const robbing = (heroes?: ClassId[], hp?: number): [Battle, Unit, Unit] => {
    const [b, u, w] = eyeing(heroes, hp);
    turn(b, { warrior: cast(w, 'skysplit', u) });
    turn(b);
    expect(holding(u)).toBe('skysplit');
    return [b, u, w];
  };

  it('기술을 쓸 때까지 한 사람에게서 눈을 떼지 않고, 쓰면 다음 턴에 훔치러 온다', () => {
    for (const cls of ['warrior', 'taoist'] as const) {
      const [b, u] = eyeing();
      const [x, y] = [hero(b, cls), hero(b, cls === 'warrior' ? 'taoist' : 'warrior')];
      delete y.mem.eyed;
      x.mem.eyed = 1;
      u.tell!.target = x.uid;
      for (let i = 0; i < 8; i++) {
        expect([eyed(b, u)?.uid, u.tell?.target, casts(u, r.grab), y.mem.eyed]).toEqual([x.uid, x.uid, false, undefined]);
        // 기본 공격이나 다른 사람의 기술은 훔칠 것이 아니다
        turn(b, { [cls]: hit(u), [y.cls!]: cast(y, y.cls === 'warrior' ? 'roar' : 'curse', u) });
      }
      turn(b, { [cls]: cast(x, cls === 'warrior' ? 'skysplit' : 'curse', u) });
      expect([casts(u, r.grab), wanted(u), u.tell?.text, u.tell?.target]).toEqual([true, cls === 'warrior' ? 'skysplit' : 'curse', r.says.grab, x.uid]);
    }
  });

  it('훔친 기술은 임자가 쓰지 못한다. 왕은 한 번 쓰고 다시 엿본다', () => {
    const [b, u, w] = robbing();
    w.cooldown = {};
    expect([blockedBy(b, w, 'skysplit') !== null, u.form]).toEqual([true, 1]);
    expect([plan(u), u.tell?.text]).toEqual([r.copies.blow, `훔친 ${SKILLS.skysplit.name}`]);
    turn(b);
    expect([casts(u, r.copies.blow), eyed(b, u) !== undefined, holding(u)]).toEqual([false, true, 'skysplit']);
  });

  it('고치는 기술을 훔치면 저를 고치고, 때리지도 고치지도 않는 것이면 힘을 얻는다', () => {
    for (const [cls, id, copy] of [['taoist', 'heal', r.copies.mend], ['warrior', 'roar', r.copies.other]] as const) {
      const [b, u, w] = eyeing();
      const x = hero(b, cls);
      delete w.mem.eyed;
      x.mem.eyed = 1;
      u.hp = u.maxHp / 2;
      turn(b, { [cls]: cast(x, id, id === 'heal' ? x : undefined) });
      turn(b);
      expect([holding(u), plan(u)], id).toEqual([id, copy]);
      const ev = turn(b);
      if (id === 'heal') expect(all(ev, 'heal').some((e) => e.uid === u.uid)).toBe(true);
      else expect(has(u, 'might')).toBe(true);
    }
  });

  it('무적으로 막아 내거나 다른 사람이 호령하면 헛손질을 한다', () => {
    for (const how of ['vajra', 'roar'] as const) {
      const [b, u, w] = eyeing(['warrior', 'taoist']);
      const x = hero(b, how === 'roar' ? 'taoist' : 'warrior');
      delete w.mem.eyed;
      x.mem.eyed = 1;
      turn(b, how === 'roar' ? { taoist: cast(x, 'curse', u) } : { warrior: cast(w, 'skysplit', u) });
      const guard = how === 'roar' ? { warrior: cast(quick(w), 'roar') } : { taoist: cast(quick(hero(b, 'taoist')), 'vajra') };
      const ev = turn(b, guard);
      expect(said(ev), how).toContain('헛손질');
      expect([holding(u), x.mem.robbed]).toEqual([undefined, undefined]);
    }
  });

  it('한 턴에 크게 맞으면 떨어뜨리고 비틀거리며, 임자는 기술을 되찾는다', () => {
    const [b, u, w] = robbing(['warrior', 'taoist'], 1_000_000);
    const need = u.maxHp * r.drop;
    // 모자라면 떨어뜨리지 않는다
    u.mem.struck = 0;
    lose(b, [], u, need * 0.9);
    const c = structuredClone(b);
    const ev = turn(c, { warrior: does({ kind: 'item', item: 'meat', target: 'warrior' }) });
    expect([said(ev).includes('떨어뜨렸다'), holding(foe(c))]).toEqual([false, 'skysplit']);
    lose(b, [], u, need * 0.2);
    quick(w);
    const done = turn(b, { warrior: hit(u) });
    expect(said(done)).toContain('떨어뜨렸다');
    // 하려던 일을 잊고, 무너진 채로 다음 턴까지 간다
    expect([holding(u), has(u, 'broken'), u.form, prey(done, u)]).toEqual([undefined, true, 0, []]);
    w.cooldown = {};
    expect(blockedBy(b, w, 'skysplit')).toBeNull();
  });

  it('엿보이던 사람이 쓰러졌다 되살아나도, 새로 엿본 사람에게서만 훔친다', () => {
    const [b, u, w] = eyeing(['warrior', 'mage', 'taoist']);
    w.hp = 0;
    turn(b);
    const x = eyed(b, u)!;
    const [y] = living(b, 'ally').filter((m) => m !== x);
    turn(b, { [x.cls!]: cast(x, x.cls === 'mage' ? 'fire' : 'curse', u), [y!.cls!]: does({ kind: 'item', item: 'ginseng', target: 'warrior' }) });
    expect([w.hp > 0, casts(u, r.grab), u.tell?.target]).toEqual([true, true, x.uid]);
    turn(b);
    expect([w.mem.robbed, x.mem.robbed]).toEqual([undefined, u.mem.hold]);
  });

  it('기술을 보여 준 사람이 그 턴에 쓰러지면 훔치려던 것을 잊고, 다른 사람을 새로 엿본다', () => {
    const [b, u, w] = eyeing();
    Object.assign(u, { atk: 1_000_000, stance: 'normal', plan: { kind: 'attack', target: w.uid } });
    const ev = turn(b, { warrior: cast(quick(w), 'skysplit', u) });
    expect([all(ev, 'skill').length, w.hp, casts(u, r.grab), eyed(b, u)?.uid]).toEqual([1, 0, false, 'taoist']);
    // 새로 엿보는 사람이 아무것도 쓰지 않았으면 훔치러 오지 않는다
    u.atk = 1;
    turn(b);
    expect([casts(u, r.grab), eyed(b, u)?.uid]).toEqual([false, 'taoist']);
  });

  it('막혀서 기본 공격으로 바뀐 기술은 보인 것으로 치지 않는다', () => {
    const [b, u, w] = eyeing(['warrior', 'taoist', 'mage']);
    const [x, m] = [hero(b, 'taoist'), hero(b, 'mage')];
    delete w.mem.eyed;
    x.mem.eyed = 1;
    m.hp = 0;
    quick(w);
    const ev = turn(b, { warrior: does({ kind: 'item', item: 'ginseng', target: 'mage' }), taoist: cast(x, 'revive', m) });
    expect([all(ev, 'skill').length, damage(ev, u, 'hit').length, casts(u, r.grab), eyed(b, u)?.uid]).toEqual([0, 1, false, 'taoist']);
  });

  it('새것을 훔치면 먼저 훔친 것은 돌려준다', () => {
    const [b, u, w] = robbing();
    until(b, () => eyed(b, u) !== undefined);
    const x = hero(b, 'taoist');
    delete w.mem.eyed;
    x.mem.eyed = 1;
    turn(b, { taoist: cast(x, 'curse', u) });
    turn(b);
    w.cooldown = {};
    expect([holding(u), w.mem.robbed, blockedBy(b, w, 'skysplit')]).toEqual(['curse', undefined, null]);
  });
});

describe('수를 읽는 왕', () => {
  const r: Duel = rule('mantisking', 'duel');
  const face = (heroes: ClassId[] = ['warrior']): [Battle, Unit] => {
    const b = hardy(court('mantisking', heroes, { alone: true }));
    return [b, foe(b)];
  };
  const parried = (ev: BattleEvent[], u: Unit): boolean => all(ev, 'block').some((e) => e.uid === u.uid && e.read === true);

  it('지난 턴과 같은 수는 읽어 흘려 내고 되받아친다', () => {
    const [b, u] = face();
    const w = hero(b, 'warrior');
    const first = still(b, { warrior: hit(u) });
    expect([parried(first, u), damage(first, u).length]).toEqual([false, 1]);
    const again = still(b, { warrior: hit(u) });
    expect([parried(again, u), damage(again, u).length, damage(again, w).length]).toEqual([true, 0, 1]);
    // 다른 수를 한 번 섞으면 다시 듣는다
    expect(parried(still(b, { warrior: cast(w, 'skysplit', u) }), u)).toBe(false);
    expect(parried(still(b, { warrior: hit(u) }), u)).toBe(false);
  });

  it('되받아치는 힘은 자료에 적힌 만큼이고, 굳어 있으면 읽지 못한다', () => {
    const [b, u] = face();
    const w = hero(b, 'warrior');
    u.atk = 1000;
    still(b, { warrior: hit(u) });
    const back = sum(damage(still(b, { warrior: hit(u) }), w));
    expect(near(back, plainDamage(b, { ...u, stance: 'normal' }, w, u.atk * r.riposte, { kind: 'hit' }))).toBe(true);
    u.status.stun = 3;
    expect(parried(still(b, { warrior: hit(u) }), u)).toBe(false);
  });

  it('되풀이하는 반격도 읽는다', () => {
    const [b, u] = face();
    const strike = (): BattleEvent[] => {
      Object.assign(u, { stance: 'normal', plan: { kind: 'attack' } });
      return turn(b, { warrior: does({ kind: 'attack', target: u.uid }, 'counter') });
    };
    expect(parried(strike(), u)).toBe(false);
    expect(parried(strike(), u)).toBe(true);
  });

  it('고치면서 덤으로 들어가는 피해는 수로 치지 않는다', () => {
    const [b, u] = face(['taoist', 'warrior']);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    t.arts = ['karma'];
    for (let i = 1; i <= 3; i++) {
      w.hp = 1000;
      const ev = still(b, { taoist: cast(t, 'heal', w) });
      expect([parried(ev, u), damage(ev, u).length], `${i}번째`).toEqual([false, 1]);
    }
  });

  it('기술이 막혀 그냥 치면 반격 자세여도 기본 공격의 수라, 지난 턴에 쳤으면 읽힌다', () => {
    const [b, u] = face(['mage']);
    const m = hero(b, 'mage');
    still(b, { mage: hit(u) });
    m.mp = 0;
    expect(parried(still(b, { mage: cast(m, 'fire', u, 1, 'counter') }), u)).toBe(true);
  });

  it('쓰러졌다 되살아난 사람은 쓰지 못한 수를 읽히지 않는다', () => {
    // 쓰기 전에 쓰러졌든 쓰고 나서 쓰러졌든, 일어난 턴에는 아무 수도 쓰지 않았다
    for (const early of [true, false]) {
      const [b, u] = face(['mage', 'taoist']);
      const m = hero(b, 'mage');
      quick(early ? u : m);
      Object.assign(u, { atk: 1_000_000, stance: 'normal', plan: { kind: 'skill', skill: 'drawcut', target: 'mage' } });
      const ev = turn(b, { mage: cast(m, 'fire', u) });
      expect([m.hp, all(ev, 'skill').length]).toEqual([0, early ? 0 : 1]);
      u.atk = 1;
      still(b, { taoist: does({ kind: 'item', item: 'ginseng', target: 'mage' }) });
      const next = still(b, { mage: cast(m, 'fire', u) });
      expect([parried(next, u), damage(next, u).length], `${early}`).toEqual([false, 1]);
    }
  });

  it('같은 턴에 쓰러졌다가 제 차례 전에 일어나 되풀이한 수는 읽힌다', () => {
    const [b, u] = face(['mage', 'warrior']);
    const [m, w] = [hero(b, 'mage'), hero(b, 'warrior')];
    still(b, { mage: cast(m, 'fire', u) });
    Object.assign(quick(u), { atk: 1_000_000, stance: 'normal', plan: { kind: 'skill', skill: 'drawcut', target: 'mage' } });
    w.spd = 5_000;
    const ev = turn(b, { mage: cast(m, 'fire', u), warrior: does({ kind: 'item', item: 'ginseng', target: 'mage' }) });
    expect([all(ev, 'revive').length, parried(ev, u)]).toEqual([1, true]);
  });

  it('굳어 있던 턴과 합격기에 따라나선 턴은 수를 쓴 것이 아니다', () => {
    const [b, u] = face(['warrior', 'rogue']);
    const w = hero(b, 'warrior');
    still(b, { warrior: hit(u) });
    w.status.stun = 1;
    still(b, { warrior: hit(u) });
    expect(parried(still(b, { warrior: hit(u) }), u)).toBe(false);
    // 무릎을 꿇으면 무엇이든 읽지 못한다
    Object.assign(b, { momentum: FULL });
    u.mem.gauge = 0;
    const both = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: u.uid }), rogue: hit(u) });
    expect([all(both, 'combo').length, u.form]).toEqual([1, 0]);
    expect(parried(still(b, { rogue: hit(u) }), u)).toBe(false);
  });

  it('새 수로만 맞은 턴마다 칼끝이 흔들리고, 하나라도 읽히면 사라진다. 맞지 않은 턴은 그대로다', () => {
    const [b, u] = face(['warrior', 'rogue']);
    const [w, k] = [hero(b, 'warrior'), hero(b, 'rogue')];
    still(b, { warrior: hit(u), rogue: hit(u) });
    expect(u.mem.gauge).toBe(1);
    still(b);
    expect(u.mem.gauge).toBe(1);
    still(b, { warrior: cast(w, 'skysplit', u), rogue: hit(u) });
    expect(u.mem.gauge).toBe(2);
    still(b, { warrior: hit(u), rogue: hit(u) });
    expect(u.mem.gauge).toBe(0);
    expect(k.hp).toBeLessThan(k.maxHp);
  });

  it('다 흔들리면 무릎을 꿇어 같은 수도 읽지 못하고, 일어나면 처음부터다', () => {
    const [b, u] = face();
    const w = hero(b, 'warrior');
    for (let i = 0; i < r.sways; i++) still(b, { warrior: i % 2 === 0 ? hit(u) : cast(w, 'skysplit', u) });
    expect([u.form, has(u, 'broken'), u.mem.gauge]).toEqual([1, true, r.sways]);
    for (let i = 0; i < r.kneels; i++) {
      expect(u.tell?.text).toBe(r.down);
      expect(parried(turn(b, { warrior: hit(u) }), u), `${i + 1}턴`).toBe(false);
    }
    expect([u.form, u.mem.gauge]).toEqual([0, 0]);
    expect(parried(still(b, { warrior: hit(u) }), u)).toBe(true);
  });
});

describe('모래판에서 밀고 밀리는 왕', () => {
  const r: Shove = rule('hornking', 'shove');
  /** 버티는 힘에 견주어 이만큼 민 턴 */
  const push = (b: Battle, share: number, orders: Partial<Record<ClassId, Order>> = {}): BattleEvent[] => {
    const u = foe(b);
    Object.assign(u, { stance: 'normal', plan: { kind: 'idle' } });
    u.mem.struck = Math.round(share * u.maxHp * r.hold);
    return turn(b, orders);
  };

  it('버티는 힘만큼 밀면 물러나고, 모자라면 다가온다', () => {
    const b = court('hornking', ['warrior', 'mage'], { alone: true });
    push(b, 1);
    expect(foe(b).mem.gauge).toBe(-1);
    push(b, 0.9);
    expect(foe(b).mem.gauge).toBe(0);
  });

  it('수비하는 사람마다 힘을 보탠다', () => {
    const b = court('hornking', ['warrior', 'mage'], { alone: true });
    const brace = does({ kind: 'rest' }, 'guard');
    push(b, 1 - 2 * r.brace, { warrior: brace, mage: brace });
    expect(foe(b).mem.gauge).toBe(-1);
    push(b, 1 - 2 * r.brace, { warrior: brace });
    expect(foe(b).mem.gauge).toBe(0);
  });

  it('끝까지 밀리면 뒤집혀 정해진 턴 동안 버둥거린다', () => {
    const b = court('hornking', ['warrior', 'mage'], { alone: true });
    const u = foe(b);
    for (let i = 0; i < r.steps; i++) push(b, 2);
    expect([u.form, has(u, 'broken')]).toEqual([1, true]);
    for (let i = 0; i < r.flat; i++) {
      expect([u.tell?.text, u.plan?.kind], `${i + 1}턴`).toEqual([r.down, 'idle']);
      turn(b);
    }
    expect([u.form, u.mem.gauge]).toEqual([0, 0]);
  });

  it('끝까지 다가오면 모두를 던지고 가운데로 돌아간다. 던지기 전에 굳히면 던지지 못하고 물러난다', () => {
    const b = hardy(court('hornking', ['warrior', 'mage'], { alone: true }));
    const u = foe(b);
    for (let i = 0; i < r.steps; i++) push(b, 0);
    expect([plan(u), u.tell?.text]).toEqual([r.toss, r.hint]);
    const c = structuredClone(b);
    const x = foe(c);
    const held = turn(c, { mage: cast(quick(hero(c, 'mage')), 'shock', x) });
    expect([all(held, 'mobskill').length, x.mem.gauge, said(held).includes('던지지 못하고')]).toEqual([0, 0, true]);
    const thrown = turn(b);
    expect([prey(thrown, u), u.mem.gauge, said(thrown).includes('던지지 못하고')]).toEqual([['warrior', 'mage'], 0, false]);
  });

  it('굳어 있는 턴에는 다가오지 못하고, 밀면 물러난다', () => {
    for (const [share, step] of [[0, 0], [1, -1]] as const) {
      const b = court('hornking', ['warrior', 'mage'], { alone: true });
      const ev = push(b, share, { mage: cast(quick(hero(b, 'mage')), 'shock', foe(b)) });
      expect([foe(b).mem.gauge, said(ev).includes('다가왔다')]).toEqual([step, false]);
    }
  });

  it('끝까지 와서 굳어 있으면 그 자리에서 기다렸다가 던진다', () => {
    const b = hardy(court('hornking', ['warrior', 'mage'], { alone: true }));
    const u = foe(b);
    u.mem.gauge = r.steps;
    u.status.stun = 2;
    push(b, 0);
    expect([u.mem.gauge, u.plan?.kind]).toEqual([r.steps, 'idle']);
    turn(b);
    expect([u.mem.gauge, plan(u)]).toEqual([r.steps, r.toss]);
  });
});

describe('장단을 되풀이하는 왕', () => {
  const r: Song = rule('cicadaking', 'song');
  const pose = (b: Battle, ...list: StanceId[]): Record<string, Order> => Object.fromEntries(living(b, 'ally').map((u, i) => [u.cls!, does({ kind: 'rest' }, list[i % list.length]!)]));
  const start = (): [Battle, Unit] => {
    const b = hardy(court('cicadaking', ['warrior', 'mage', 'rogue'], { alone: true }));
    return [b, foe(b)];
  };

  it('박자를 차례로 되풀이하고, 저마다 맞는 자세를 알린다', () => {
    const [b, u] = start();
    for (let i = 0; i < r.beats.length * 2; i++) {
      const beat = r.beats[i % r.beats.length]!;
      expect([beatOf(u, r), u.tell?.text]).toEqual([beat, `${beat.word}! ${STANCES[beat.stance].name}`]);
      const ev = turn(b, pose(b, beat.stance, 'normal'));
      const next = r.beats[(i + 1) % r.beats.length]!;
      expect(all(ev, 'beat').map((e) => r.beats[e.nth])).toEqual([next]);
    }
    // 한 사람이라도 맞추지 않으면 흥이 오르지 않고, 하나라도 맞추면 목청도 그대로다
    expect([u.mem.gauge, u.mem.louder]).toEqual([0, 1]);
  });

  it('모두가 맞추면 흥이 오르고, 다 차면 넋을 놓고 춤춘다', () => {
    const [b, u] = start();
    for (let i = 1; i <= r.joy; i++) {
      turn(b, pose(b, beatOf(u, r)!.stance));
      expect(u.mem.gauge).toBe(i);
    }
    expect([u.form, has(u, 'broken'), beatOf(u, r)]).toEqual([1, true, null]);
    for (let i = 0; i < r.trance; i++) {
      expect(u.tell?.text, `${i + 1}턴`).toBe(r.down);
      turn(b);
    }
    expect([u.form, u.mem.gauge]).toEqual([0, 0]);
  });

  it('그 턴에 일어난 사람은 자세를 고르지 못했으므로 빼고 센다', () => {
    const [b, u] = start();
    const { stance } = beatOf(u, r)!;
    hero(b, 'mage').hp = 0;
    turn(b, { warrior: does({ kind: 'item', item: 'ginseng', target: 'mage' }, stance), rogue: does({ kind: 'rest' }, stance) });
    expect([hero(b, 'mage').hp > 0, u.mem.gauge]).toEqual([true, 1]);
  });

  it('아무도 맞추지 않으면 목청이 커져 더 아프고, 끝이 있다. 춤추고 나면 처음으로 돌아간다', () => {
    const [b, u] = start();
    const w = hero(b, 'warrior');
    const soft = plainDamage(b, u, w, 1000, { kind: 'hit' }, 'normal');
    for (let i = 1; i <= r.most + 2; i++) {
      const off = STANCE_IDS.find((s) => r.beats.every((x) => x.stance !== s))!;
      turn(b, pose(b, off));
      w.status = {};
      expect(plainDamage(b, u, { ...w, stance: 'normal' }, 1000, { kind: 'hit' }, 'normal') / soft, `${i}턴`).toBeCloseTo(1 + r.louder * Math.min(i, r.most));
    }
    for (let i = 0; i < r.joy; i++) turn(b, pose(b, beatOf(u, r)!.stance));
    expect([u.form, u.mem.louder]).toEqual([1, 1]);
  });
});

describe('불길이 커지는 왕', () => {
  const r: Blaze = rule('flametiger', 'blaze');
  const start = (heroes: ClassId[] = ['warrior', 'mage', 'rogue']): [Battle, Unit] => {
    const b = hardy(court('flametiger', heroes, { alone: true }));
    return [b, foe(b)];
  };
  /** 불길을 건드리지 않고 보내는 턴 */
  const wait = (b: Battle): BattleEvent[] => turn(b, Object.fromEntries(living(b, 'ally').map((u) => [u.cls!, does({ kind: 'item', item: 'meat', target: u.uid })])));
  const burning = (heroes?: ClassId[]): [Battle, Unit] => {
    const [b, u] = start(heroes);
    b.bag.meat = 99;
    while (!casts(u, r.inferno)) wait(b);
    return [b, u];
  };

  it('턴마다 한 칸씩 커지고, 다 커지면 모두를 덮친 뒤 정해진 칸으로 줄어든다', () => {
    const [b, u] = start();
    b.bag.meat = 99;
    const seen: number[] = [];
    while (!casts(u, r.inferno)) {
      seen.push(u.mem.gauge!);
      wait(b);
    }
    expect(seen).toEqual(Array.from({ length: r.bursts - r.rests }, (_, i) => r.rests + i));
    expect([u.mem.gauge, u.tell?.text]).toEqual([r.bursts, r.hint]);
    const ev = wait(b);
    expect(prey(ev, u)).toEqual(['warrior', 'mage', 'rogue']);
    // 쓰고 나서 남은 칸에, 다음 턴의 한 칸이 더해진다
    expect(all(ev, 'gauge').map((e) => e.now)).toEqual([r.rests, r.rests + 1]);
  });

  it('얼음과 흙이 끄는 칸이 다르고, 한 턴에 꺼지는 칸에는 끝이 있다', () => {
    const cool = (orders: (b: Battle) => Partial<Record<ClassId, Order>>): number => {
      const [b, u] = start(['warrior', 'mage', 'rogue']);
      b.bag.meat = 99;
      Object.assign(u.mem, { gauge: r.bursts - 1 });
      const eat = Object.fromEntries(living(b, 'ally').map((x) => [x.cls!, does({ kind: 'item', item: 'meat', target: x.uid })]));
      const ev = still(b, { ...eat, ...orders(b) });
      return sum(all(ev, 'gauge').filter((e) => !e.up).map((_, i, list) => (i === 0 ? r.bursts - 1 - list[list.length - 1]!.now : 0)));
    };
    expect(cool(() => ({}))).toBe(0);
    expect(cool(() => ({ warrior: REST }))).toBe(r.dirt);
    expect(cool((b) => ({ mage: cast(hero(b, 'mage'), 'frost', foe(b)) }))).toBe(r.ice);
    expect(cool((b) => ({ mage: cast(hero(b, 'mage'), 'fire', foe(b)) }))).toBe(0);
    expect(cool((b) => ({ warrior: REST, rogue: REST, mage: cast(hero(b, 'mage'), 'frost', foe(b)) }))).toBe(r.most);
  });

  it('큰 불을 내려는 턴에 먼저 끌 수 있는 만큼 끄면 막히고, 모자라거나 늦으면 막지 못한다', () => {
    const calls = (u: Unit, ev: BattleEvent[]): boolean => all(ev, 'mobskill').some((e) => e.uid === u.uid && e.skill === r.inferno);
    const swift = does({ kind: 'rest' }, 'first');
    const eat = (u: Unit): Order => does({ kind: 'item', item: 'meat', target: u.uid });
    const [b, u] = burning();
    const one = structuredClone(b);
    expect(calls(u, turn(one, { warrior: swift, rogue: eat(hero(one, 'rogue')), mage: eat(hero(one, 'mage')) }))).toBe(true);
    const late = structuredClone(b);
    foe(late).spd = 9_999;
    expect(calls(u, turn(late, {}))).toBe(true);
    const two = turn(b, { warrior: swift, rogue: swift, mage: eat(hero(b, 'mage')) });
    expect([calls(u, two), said(two).includes('캑캑거린다')]).toEqual([false, true]);
  });

  it('큰 불을 내고 난 뒤에 끄는 것은 막은 것이 아니다', () => {
    const [b, u] = burning();
    u.spd = 9_999;
    const ev = turn(b);
    expect(all(ev, 'mobskill').some((e) => e.skill === r.inferno)).toBe(true);
    expect(said(ev)).not.toContain('캑캑거린다');
  });

  it('다 끄면 정해진 턴 동안 늘어졌다가, 큰 불로 다시 일어난다', () => {
    const [b, u] = start();
    b.bag.meat = 99;
    u.mem.gauge = r.dirt;
    quick(hero(b, 'warrior'));
    const eat = (x: Unit): Order => does({ kind: 'item', item: 'meat', target: x.uid });
    turn(b, { warrior: REST, mage: eat(hero(b, 'mage')), rogue: eat(hero(b, 'rogue')) });
    expect([u.form, has(u, 'broken')]).toEqual([2, true]);
    for (let i = 0; i < r.ash; i++) {
      expect([u.tell?.text, u.plan?.kind], `${i + 1}턴`).toEqual([r.down, 'idle']);
      turn(b);
    }
    expect([u.form, u.mem.gauge, casts(u, r.inferno)]).toEqual([1, r.bursts, true]);
  });

  it('불길이 커진 동안에만 가까이서 친 사람에게 불이 옮는다', () => {
    for (const hot of [false, true]) {
      const [b, u] = start(['warrior']);
      b.bag.meat = 99;
      while (hot && u.mem.ablaze !== 1) wait(b);
      expect(u.form).toBe(hot ? 1 : 0);
      still(b, { warrior: hit(u) });
      expect(has(hero(b, 'warrior'), 'burn')).toBe(hot);
    }
  });

  it('쉬었다는 말과 흙을 끼얹었다는 말이 한 줄이다', () => {
    const [b] = start(['warrior']);
    const ev = still(b);
    expect(all(ev, 'log').filter((e) => e.text.includes(hero(b, 'warrior').name)).map((e) => e.text)).toEqual([`${hero(b, 'warrior').name}, 숨을 고르며 흙을 끼얹었다`]);
  });
});

describe('노리개', () => {
  /** 노리개를 단 첫 사람과, 가만히 선 적 */
  const wear = (charm: CharmId, heroes: ClassId[], mobs: DenMob[] = ['badger']): [Battle, Unit] => {
    const b = pit(heroes, mobs);
    const u = hero(b, heroes[0]!);
    u.charm = charm;
    return [b, u];
  };

  it('부엉이 눈: 피하는 적도 놓치지 않고, 가려진 예고까지 보인다', () => {
    const [b, u] = wear('owleye', ['warrior', 'rogue']);
    foe(b).evade = 0.9;
    u.status.sooty = 3;
    expect([missOf(u, foe(b)), missOf(hero(b, 'rogue'), foe(b))]).toEqual([0, 0.9]);
    const [bare, seen] = [undefined, 'owleye' as const].map((charm) => stage({ heroes: ['warrior'], mobs: ['toadstool'], ready: (h) => void (h.charm = charm ?? null) }));
    expect([veiled(foe(bare!)), veiled(foe(seen!))]).toEqual([true, false]);
  });

  it('부엉이 눈: 날쌘 적의 첫 회피도 뚫고, 예상치에도 그렇게 나온다', () => {
    const [b, u] = wear('owleye', ['warrior', 'mage'], ['clickbeetle']);
    const [m, f] = [hero(b, 'mage'), foe(b)];
    expect([forecast(b, u, hit(f)), forecast(b, m, cast(m, 'fire', f))].map((n) => n! > 0)).toEqual([true, false]);
    const ev = still(b, { warrior: hit(f) });
    expect([damage(ev, f, 'hit').length, all(ev, 'miss').length]).toEqual([1, 0]);
    // 놓치지 않은 적은 숨이 차지 않아, 다음 사람의 첫 공격은 피한다
    expect(all(still(b, { mage: cast(m, 'fire', f) }), 'miss')).toHaveLength(1);
  });

  it('빚 문서: 쓰러질 공격을 돈으로 막고, 돈이나 남은 수가 없으면 막지 못한다', () => {
    const { fee, times } = CHARMS.debtpaper.owes!;
    /** 쓰러질 공격을 받을 때마다 치른 돈. 쓰러지면 그친다 */
    const bills = (purse: number, yard = false): number[] => {
      const b = tough(stage({ heroes: ['warrior', 'mage'], mobs: ['badger'], more: { purse, ...(yard ? { yard: { level: 18, tough: 1, lordly: false } } : {}) } }));
      const w = hero(b, 'warrior');
      Object.assign(w, { charm: 'debtpaper', hp: 1 });
      const paid: number[] = [];
      while (w.hp > 0) {
        const was = b.coins;
        Object.assign(foe(b), { atk: 9_999, stance: 'normal', plan: { kind: 'attack', target: w.uid } });
        turn(b, { mage: does({ kind: 'rest' }) });
        paid.push(was - b.coins);
      }
      return paid;
    };
    const cost = fee * hero(stage({ heroes: ['warrior'], mobs: ['badger'] }), 'warrior').level;
    expect(bills(cost * 9)).toEqual([...Array.from({ length: times }, () => cost), 0]);
    expect(bills(cost - 1)).toEqual([0]);
    expect(bills(cost)).toEqual([cost, 0]);
    // 연습에서는 돈을 치르지 않는다
    expect(bills(0, true)).toEqual(Array.from({ length: times + 1 }, () => 0));
  });

  it('빚 문서: 사냥터의 싸움에서는 가진 돈으로 막는다', () => {
    const run = outfit(squad('warrior', 20), 3);
    run.coins = 99_999;
    run.party[0]!.charm = 'debtpaper';
    const b = openBattle(run, place(run, ['badger']), false);
    const me = b.units.find((u) => u.uid === 'me')!;
    me.hp = 1;
    Object.assign(foe(b), { atk: 1_000_000, crit: 0, spd: 1, stance: 'normal', plan: { kind: 'attack', target: 'me' } });
    turn(b);
    expect([me.hp > 0, b.coins]).toEqual([true, -CHARMS.debtpaper.owes!.fee * me.level]);
  });

  it('빚 문서: 연습에서는 돈을 치렀다고 적지 않는다', () => {
    for (const yard of [null, { level: 18, tough: 1, lordly: false }]) {
      const b = tough(stage({ heroes: ['warrior'], mobs: ['badger'], more: { purse: 99_999, yard } }));
      const w = hero(b, 'warrior');
      Object.assign(w, { charm: 'debtpaper', hp: 1 });
      Object.assign(foe(b), { atk: 9_999, stance: 'normal', plan: { kind: 'attack', target: w.uid } });
      const text = said(turn(b));
      expect([w.hp, text.includes('빚 문서'), text.includes('치르고')]).toEqual([1, true, yard === null]);
    }
  });

  it('사마귀 낫: 지난 턴과 다른 자세를 잡으면 더 아프게 때린다', () => {
    const [b, u] = wear('mantisscythe', ['warrior']);
    const rate = (pose: StanceId): number => blow(b, u, foe(b), pose) / blow(b, { ...u, charm: null }, foe(b), pose);
    // 첫 턴에는 견줄 자세가 없다
    expect(STANCE_IDS.map(rate)).toEqual(STANCE_IDS.map(() => 1));
    still(b, { warrior: does({ kind: 'rest' }, 'assault') });
    for (const pose of STANCE_IDS) expect(rate(pose), pose).toBeCloseTo(pose === 'assault' ? 1 : 1 + CHARMS.mantisscythe.shifts!);
  });

  it('사마귀 낫: 별똥별은 부른 턴의 자세와 견준다. 예상치도 같다', () => {
    for (const pose of ['normal', 'assault'] as const) {
      const [b, u] = wear('mantisscythe', ['mage']);
      still(b);
      const order = cast(u, 'meteor', foe(b), 1, pose);
      const guess = forecast(b, u, order)!;
      expect(guess / forecast(b, { ...u, charm: null }, order)!, pose).toBeCloseTo(pose === 'normal' ? 1 : 1 + CHARMS.mantisscythe.shifts!, 2);
      still(b, { mage: order });
      expect(near(sum(damage(still(b), foe(b), 'skill')), guess, 0.08), pose).toBe(true);
    }
  });

  it('투구뿔: 수비 자세와 껍데기가 막는 몫을 뚫는다', () => {
    const [b, u] = wear('beetlehorn', ['warrior'], ['snail']);
    const by = CHARMS.beetlehorn.bores!;
    const bored = (take: number): number => take + (1 - take) * by;
    const x = foe(b);
    x.stance = 'normal';
    x.mem.shell = 0;
    const plain = blow(b, u, x);
    x.stance = 'guard';
    expect(blow(b, u, x) / plain).toBeCloseTo(bored(STANCES.guard.take));
    Object.assign(x, { stance: 'normal' });
    x.mem.shell = 1;
    expect(blow(b, u, x) / plain).toBeCloseTo(bored(TRAITS.shell.by));
    // 막지 않는 적에게는 그대로다
    expect(blow(b, { ...u, charm: null }, { ...x, mem: {} })).toBe(plain);
  });

  it('북채: 합격기를 쓰고도 기세가 남는다. 함께 나선 사람이 달아도 같다', () => {
    for (const who of [null, 'warrior', 'rogue'] as const) {
      const b = pit(['warrior', 'rogue'], ['badger']);
      if (who) hero(b, who).charm = 'drumstick';
      b.momentum = FULL;
      const ev = still(b, { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) });
      expect(all(ev, 'momentum')[0]!.value, String(who)).toBe(who ? CHARMS.drumstick.keeps : 0);
    }
  });

  it('호랑이 불씨: 불이 더 아프고, 화상이 더 오래 간다', () => {
    const { by, turns } = CHARMS.tigerember.fires!;
    const ticks = (charm: CharmId | null): number => {
      const b = pit(['mage'], ['badger']);
      hero(b, 'mage').charm = charm;
      let n = damage(still(b, { mage: cast(hero(b, 'mage'), 'ember', foe(b)) }), foe(b), 'burn').length;
      for (let i = 0; i < 9; i++) n += damage(still(b), foe(b), 'burn').length;
      return n;
    };
    expect(ticks('tigerember') - ticks(null)).toBe(turns);
    const [b, u] = wear('tigerember', ['mage']);
    const rate = (id: 'fire' | 'frost'): number => forecast(b, u, cast(u, id, foe(b)))! / forecast(b, { ...u, charm: null }, cast(u, id, foe(b)))!;
    expect(rate('fire')).toBeCloseTo(1 + by, 2);
    expect(rate('frost')).toBeCloseTo(1, 2);
  });
});

describe('동료의 판단', () => {
  const LEVEL = 21;
  const skillOf = (o: Order): SkillId | null => (o.cmd.kind === 'skill' ? o.cmd.skill : null);
  const aimOf = (o: Order): string | undefined => ('target' in o.cmd ? o.cmd.target : undefined);
  /** 적의 예고와 자세를 지우고 세워 둔 싸움. 물건은 없다 */
  const scene = (heroes: ClassId[], mobs: DenMob[], seed = 1): Battle => {
    const b = stage({ heroes, mobs, level: LEVEL, seed, more: { bag: EMPTY } });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, evade: 0 });
    return b;
  };
  const choose = (b: Battle): Record<string, Order> => chooseOrders(b, living(b, 'ally'));
  /** 네 사람이 장비를 갖추고 왕과 싸운다. 턴마다 each가 고른 것과 벌어진 일을 본다. 모두 턴마다 기운을 되찾는다 */
  const duel = (king: KingId, seed: number, turns: number, each: (b: Battle, orders: Record<string, Order>, ev: BattleEvent[]) => void): void => {
    const run = outfit(squad('warrior', LEVEL, seed), 3);
    const b = openBattle(run, place(run, [king, ...escortOf(king)]), false);
    for (let i = 0; i < turns && !b.over; i++) {
      const orders = chooseOrders(b, living(b, 'ally'));
      const was = structuredClone(b);
      each(was, orders, resolveRound(b, orders));
      for (const u of [foe(b), ...living(b, 'ally')]) Object.assign(u, { hp: u.maxHp, mp: u.maxMp });
    }
  };

  it('느긋한 것은 건드리지 않고 나머지부터 친다', () => {
    for (const cls of ['warrior', 'rogue', 'mage', 'taoist'] as const) {
      // 느긋한 것이 더 다쳐 있고, 나머지는 막고 서 있다
      const b = scene([cls], ['panda', 'badger']);
      Object.assign(foe(b), { plan: { kind: 'idle' }, hp: Math.round(foe(b).maxHp * 0.45) });
      Object.assign(foe(b, 1), { stance: 'guard' });
      const o = choose(b)[cls]!;
      expect(aimOf(o), cls).not.toBe(foe(b).uid);
    }
    // 모두를 때리는 기술로 깨우지도 않는다
    const c = scene(['mage'], ['panda', 'flyingsq', 'flyingsq']);
    Object.assign(foe(c), { plan: { kind: 'idle' } });
    hero(c, 'mage').slots = ['thunder', 'fire'];
    expect(skillOf(choose(c).mage!)).toBe('fire');
    foe(c).mem.stirred = 1;
    expect(skillOf(choose(c).mage!)).toBe('thunder');
  });

  it('짝은 고르게 깎는다', () => {
    for (const cls of ['warrior', 'rogue'] as const) {
      const b = scene([cls], ['marten', 'marten']);
      for (const full of [0, 1]) {
        foes(b).forEach((f, i) => (f.hp = Math.round(f.maxHp * (i === full ? 1 : 0.55))));
        expect(aimOf(choose(b)[cls]!), cls).toBe(foe(b, full).uid);
      }
    }
  });

  it('짝 하나를 먼저 쓰러뜨리면 남은 짝이 성을 내는 만큼 낮게 친다', () => {
    /** 다 죽어 가는 하나를 쓰러뜨리는 값. 다른 하나는 체력이 이만큼 남았다 */
    const worth = (mob: DenMob, share: number): number => {
      const b = scene(['warrior'], [mob, mob]);
      foe(b).hp = 1;
      foe(b, 1).hp = Math.round(foe(b, 1).maxHp * share);
      const v = look(b, hero(b, 'warrior'), {});
      return blowWorth(v, v.foes[0]!, 50);
    };
    const loss = (mob: DenMob): number => worth(mob, 0.1) - worth(mob, 1);
    expect(loss('marten')).toBeGreaterThan(loss('treesquirrel') + 0.01);
  });

  it('노래하는 것과 시끄러운 것은 입을 다물게 하는 값까지 친다', () => {
    const worth = (mobs: DenMob[], hurt: number): number => {
      const b = scene(['warrior'], mobs);
      for (const f of foes(b)) Object.assign(f, { hp: 4_000, maxHp: 4_000, atk: 100 });
      foe(b).hp = 1;
      for (const f of foes(b).slice(1)) f.hp = Math.round(f.maxHp * (1 - hurt));
      const v = look(b, hero(b, 'warrior'), {});
      return blowWorth(v, v.foes[0]!, 50);
    };
    // 둘이 우는 동안에는 다친 적이 턴마다 낫는다. 하나만 울면 낫지 않는다
    const heals = (mobs: DenMob[]): number => worth(mobs, 0.5) - worth(mobs, 0);
    expect(heals(['katydid', 'katydid', 'owl'])).toBeGreaterThan(heals(['katydid', 'owl', 'owl']) + 0.005);
    expect(worth(['cicada', 'owl'], 0)).toBeGreaterThan(worth(['owl', 'owl'], 0) + 0.01);
  });

  it('가까이서 치면 불이 옮거나 옻이 오르는 만큼 낮게 친다', () => {
    const gain = (mob: DenMob, status: Partial<Unit['status']> = {}): number => {
      const b = scene(['warrior'], [mob]);
      const u = hero(b, 'warrior');
      Object.assign(u.status, status);
      u.slots = ['double'];
      return ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === 'attack')!.gain;
    };
    // 이미 걸려 있으면 더 잃을 것이 없다
    expect(gain('firelizard', { burn: 5 })).toBeGreaterThan(gain('firelizard'));
    expect(gain('pinecat', { curse: 5 })).toBeGreaterThan(gain('pinecat'));
    expect(gain('owl', { burn: 5 })).toBeCloseTo(gain('owl'));
  });

  it('줄지어 다니는 것은 맨 앞을 멈춰 세운다', () => {
    const b = stage({ heroes: ['mage', 'warrior'], mobs: ['shrew', 'shrew', 'shrew', 'shrew'], level: LEVEL, more: { bag: EMPTY } });
    hero(b, 'mage').slots = ['shock'];
    const o = choose(b).mage!;
    expect([skillOf(o), aimOf(o)]).toEqual(['shock', foe(b).uid]);
  });

  it('솔방울에 불을 붙여 곁의 적까지 다치게 한다', () => {
    const b = scene(['mage'], ['badger', 'pinecone', 'pinecone']);
    hero(b, 'mage').slots = ['fire'];
    expect(foes(b).slice(1).map((f) => f.uid)).toContain(aimOf(choose(b).mage!));
    // 앞사람이 불을 붙이기로 했으면, 곁의 적까지 다친 것으로 보고 고른다
    const c = scene(['mage', 'rogue'], ['pinecone', 'badger']);
    const left = (order: Order): number => look(c, hero(c, 'rogue'), { mage: order }).foes.find((f) => f.mob === 'badger')!.hp;
    const [m, cone] = [hero(c, 'mage'), foe(c)];
    expect(left(REST) - left(cast(m, 'fire', cone))).toBeCloseTo(cone.maxHp * TRAITS.tinder.by);
    m.slots = ['fire'];
    const { hits } = ideasOf(look(c, m, {}), false).find((i) => i.cmd.kind === 'skill' && i.cmd.target === cone.uid)!;
    expect(hits.map((h) => [h.to.mob, h.burst])).toEqual([['pinecone', Infinity], ['badger', cone.maxHp * TRAITS.tinder.by]]);
  });

  it('불씨만 남은 것부터 끄고, 물건을 훔친 것을 놓치지 않는다', () => {
    for (const at of [0, 1]) {
      // 둘 다 한 대면 쓰러지는데, 하나는 이번 턴에 끄지 않으면 되살아난다
      const b = scene(['warrior'], ['charstump', 'charstump']);
      hero(b, 'warrior').slots = [];
      for (const f of foes(b)) Object.assign(f, { hp: 1, spent: ['rise'], plan: { kind: 'idle' } });
      foe(b, at).form = 1;
      foe(b, at).mem.embers = 1;
      expect(aimOf(choose(b).warrior!)).toBe(foe(b, at).uid);
    }
    const c = scene(['mage'], ['marten', 'weasel']);
    hero(c, 'mage').slots = ['fire'];
    Object.assign(foe(c, 1).mem, { took: 1, left: 0 });
    expect(aimOf(choose(c).mage!)).toBe(foe(c, 1).uid);
  });

  it('찾아내는 적 앞에서는 숨는 것을 덜 친다', () => {
    const worth = (mob: DenMob): number => {
      const b = scene(['rogue', 'warrior'], [mob, mob]);
      for (const f of foes(b)) Object.assign(f, { hp: 5_000, maxHp: 5_000, atk: 400, def: 0, spd: 1 });
      const u = hero(b, 'rogue');
      u.slots = ['hide'];
      const { gain, haste } = ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === 'skill')!;
      return gain + sum(haste.map((h) => h.worth));
    };
    expect(worth('owl')).toBeLessThan(worth('flyingsq'));
  });

  it('손놀림을 엿보이는 동안에는 아까운 기술을 보여 주지 않는다', () => {
    const b = court('weaselking', ['warrior', 'mage'], { alone: true, hp: 40_000 });
    const [u, w] = [foe(b), hero(b, 'warrior')];
    for (const x of living(b, 'ally')) delete x.mem.eyed;
    Object.assign(u, { stance: 'normal', plan: { kind: 'attack' }, tell: null, atk: 700 });
    u.mem.watch = 0;
    w.slots = ['skysplit', 'roar'];
    expect(skillOf(choose(b).warrior!)).toBe('skysplit');
    u.mem.watch = 1;
    w.mem.eyed = 1;
    // 무엇이든 보일 때까지 눈을 떼지 않으므로, 빼앗겨도 덜 아쉬운 호령은 보여 주어도 된다
    expect([null, 'roar']).toContain(skillOf(choose(b).warrior!));
  });

  it('수를 읽는 왕 앞에서는 지난 턴과 다른 수로 치고, 무릎도 꿇린다', () => {
    let [read, kneels] = [0, 0];
    for (let seed = 1; seed <= 4; seed++) {
      duel('mantisking', seed, 12, (_b, _o, ev) => {
        read += all(ev, 'block').filter((e) => e.read).length;
        kneels += all(ev, 'form').filter((e) => e.form === 1).length;
      });
    }
    expect([read, kneels >= 4]).toEqual([0, true]);
  });

  it('장단을 되풀이하는 왕에게는 모두 박자에 맞추어 춤추게 한다', () => {
    let dances = 0;
    for (let seed = 1; seed <= 4; seed++) duel('cicadaking', seed, 16, (_b, _o, ev) => void (dances += all(ev, 'form').filter((e) => e.form === 1).length));
    expect(dances).toBeGreaterThanOrEqual(4);
  });

  it('모래판의 왕은 힘을 모아 밀어낸다', () => {
    let [back, near] = [0, 0];
    for (let seed = 1; seed <= 6; seed++) {
      duel('hornking', seed, 16, (_b, _o, ev) => {
        back += said(ev).includes('밀려났다') ? 1 : 0;
        near += said(ev).includes('다가왔다') ? 1 : 0;
      });
    }
    // 저마다 제 할 일만 하면 네 번에 한 번도 밀지 못한다
    expect(back / near, `${back}/${near}`).toBeGreaterThan(0.6);
  });

  it('큰 불은 혼자서만 끄러 나서지 않는다', () => {
    const r = rule('flametiger', 'blaze');
    let [alone, stopped] = [0, 0];
    for (let seed = 1; seed <= 6; seed++) {
      duel('flametiger', seed, 16, (b, orders, ev) => {
        if (!casts(foe(b), r.inferno)) return;
        const cool = sum(Object.values(orders).map((o) => (o.stance !== 'first' && !SKILLS[skillOf(o) ?? 'fire'].swift ? 0 : coolOf(b, o.cmd))));
        if (cool > 0 && cool < r.most) alone += 1;
        if (!all(ev, 'mobskill').some((e) => e.skill === r.inferno)) stopped += 1;
      });
    }
    expect([alone, stopped > 0]).toEqual([0, true]);
    // 끌 사람이 저 하나뿐이면 막는다
    const b = court('flametiger', ['warrior'], { alone: true, hp: 40_000 });
    Object.assign(foe(b), { atk: 700, stance: 'normal', plan: { kind: 'skill', skill: r.inferno }, tell: { text: r.hint, tone: 'warn' } });
    foe(b).mem.gauge = r.bursts;
    hero(b, 'warrior').slots = [];
    expect(choose(b).warrior!.stance).toBe('guard');
  });

  it('불타는 왕은 불을 다 꺼서 늘어뜨린다', () => {
    let ashes = 0;
    for (let seed = 1; seed <= 6; seed++) duel('flametiger', seed, 16, (_b, _o, ev) => void (ashes += all(ev, 'form').filter((e) => e.form === 2).length));
    expect(ashes).toBeGreaterThan(9);
  });
});
