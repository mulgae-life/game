import { describe, expect, it } from 'vitest';
import { isRun, revive } from '../src/app/storage';
import { chooseOrders, type Orders } from '../src/core/ai';
import { forecast, living } from '../src/core/battle';
import { enterCave } from '../src/core/cave';
import { carve } from '../src/core/deeds';
import { heedFlag, heededOf, heroUnit, makeHero, spiritFlag, spiritsOf } from '../src/core/party';
import { count, enter, flagged, floorOf, goTown, heed, lowerFlag, nextLoop, openBattle, raiseFlag, spiritFrom, tally, type Run } from '../src/core/run';
import { goalOf, markSeen, sceneFor, type Moment } from '../src/core/story';
import type { Battle, BattleEvent, ClassId, DenId, Elem, ItemId, KingId, MobId, Order, SkillId, SpiritId, StanceId, Unit } from '../src/core/types';
import { openYard, rivalsOf } from '../src/core/yard';
import { ARTS, CLASSES, CLASS_IDS, SPIRITS, SPIRIT_IDS } from '../src/data/classes';
import { denOf, ringDens } from '../src/data/dens';
import { FEATS } from '../src/data/feats';
import { firstFloor } from '../src/data/floors';
import { ITEMS } from '../src/data/items';
import { MOBS } from '../src/data/mobs';
import { SKILLS, STANCE_IDS } from '../src/data/skills';
import type { Step } from '../src/data/story/step';
import { EIGHT as EIGHT_SCENE, FAIR } from '../src/data/story/zodiac';
import { all, calm, cast, damage, does, foe, freeze, hardy, hero, hit, near, PARTY, REST, stage, still, turn, will } from './kit';
import { autoAll, copy, outfit, squad, win } from './play';

type Orderly = Partial<Record<ClassId, Order>>;
const MIGHTY = 10_000;
const cents = (n: number): number => Math.round(n * 100) / 100;

/** 이 깃발을 든 네 사람이 가만히 선 적과 마주 선다. 운과 끝수가 비율을 흐리지 않게 힘을 크게 잡는다 */
function face(flags: string[], mobs: MobId[], heroes: ClassId[] = PARTY): Battle {
  const b = hardy(stage({ heroes, mobs, more: { flags } }));
  calm(b);
  for (const c of heroes) Object.assign(hero(b, c), { atk: MIGHTY });
  return b;
}
/** 이 차례대로 움직이게 빠르기를 넉넉히 벌린다 */
function inOrder(...line: Unit[]): void {
  line.forEach((u, i) => (u.spd = 9_000 - i * 1_500));
}
/** 같은 씨앗으로 기운이 있을 때와 없을 때를 치러, 피해마다 몇 배인지 견준다 */
function lifts(id: SpiritId, play: (flags: string[]) => number[]): number[] {
  const [on, off] = [play([spiritFlag(id)]), play([])];
  expect(on.length, '피해의 수').toBe(off.length);
  return on.map((n, i) => cents(n / off[i]!));
}

describe('의리', () => {
  const { by } = SPIRITS.loyal;
  const UP = 1 + by;
  /** 뒷줄에 선 사람은 가까이서 치는 공격이 닿지 않아 멀리서 때리는 기술로 노린다 */
  const swing = (u: Unit, target: ClassId): void => void Object.assign(u, { atk: 10, stance: 'normal', plan: CLASSES[target].row === 0 ? { kind: 'attack', target } : { kind: 'skill', skill: 'wisp', target } });
  interface Bout {
    /** 턴을 보내기 전에 적과 사람을 손본다 */
    ready(b: Battle): void;
    orders?(b: Battle): Orderly;
    /** 피해를 잴 적. 적지 않으면 첫째다 */
    of?: number;
    check?(ev: BattleEvent[], b: Battle): void;
  }
  /** 적 둘 가운데 하나가 입은 피해가, 기운이 없을 때의 몇 배인지 */
  const lift = ({ ready, orders = (b) => ({ warrior: hit(foe(b)) }), of = 0, check }: Bout): number[] =>
    lifts('loyal', (flags) => {
      const b = face(flags, ['deer', 'deer']);
      freeze(b);
      ready(b);
      const ev = turn(b, orders(b));
      check?.(ev, b);
      return damage(ev, foe(b, of));
    });
  const struck = (cls: ClassId, yes = true) => (ev: BattleEvent[], b: Battle): void => expect(damage(ev, hero(b, cls)).length > 0, `${cls}가 맞았는지`).toBe(yes);

  it('이번 턴에 동료를 먼저 때린 적을 치면 더 아프다', () => {
    for (const mate of ['rogue', 'mage', 'taoist'] as const) {
      expect(lift({ ready: (b) => (swing(foe(b), mate), inOrder(foe(b), hero(b, 'warrior'))), check: struck(mate) }), mate).toEqual([UP]);
    }
  });

  it('전사가 적보다 먼저 치면 듣지 않는다', () => {
    expect(lift({ ready: (b) => (swing(foe(b), 'rogue'), inOrder(hero(b, 'warrior'), foe(b))), check: struck('rogue') })).toEqual([1]);
  });

  it('저만 맞았으면 듣지 않는다', () => {
    expect(lift({ ready: (b) => (swing(foe(b), 'warrior'), inOrder(foe(b), hero(b, 'warrior'))), check: struck('warrior') })).toEqual([1]);
  });

  it('다른 적이 동료를 때렸으면 가만히 있던 적에게는 듣지 않는다', () => {
    expect(lift({ ready: (b) => (swing(foe(b, 1), 'rogue'), inOrder(foe(b, 1), hero(b, 'warrior'))), check: struck('rogue') })).toEqual([1]);
  });

  it('모두를 때린 적은 전사가 함께 맞았어도 동료를 때린 적이다', () => {
    expect(lift({ ready: (b) => (will(Object.assign(foe(b), { atk: 10 }), 'howl'), inOrder(foe(b), hero(b, 'warrior'))), check: struck('taoist') })).toEqual([UP]);
  });

  it('빗나간 공격은 때린 것이 아니다', () => {
    expect(lift({ ready: (b) => (swing(foe(b), 'rogue'), (hero(b, 'rogue').evade = 1), inOrder(foe(b), hero(b, 'warrior'))), check: struck('rogue', false) })).toEqual([1]);
  });

  it('맞은 동료가 쓰러졌어도 듣는다', () => {
    const check = (ev: BattleEvent[], b: Battle): void => expect([all(ev, 'down').map((e) => e.uid), hero(b, 'rogue').hp]).toEqual([['rogue'], 0]);
    expect(lift({ ready: (b) => (swing(foe(b), 'rogue'), (hero(b, 'rogue').hp = 1), inOrder(foe(b), hero(b, 'warrior'))), check })).toEqual([UP]);
  });

  it('지난 턴에 때린 것은 치지 않는다', () => {
    const later = (hitsNow: boolean): number[] =>
      lifts('loyal', (flags) => {
        const b = face(flags, ['deer', 'deer']);
        freeze(b);
        swing(foe(b), 'rogue');
        struck('rogue')(turn(b), b);
        freeze(b);
        if (hitsNow) swing(foe(b), 'rogue');
        inOrder(foe(b), hero(b, 'warrior'));
        return damage(turn(b, { warrior: hit(foe(b)) }), foe(b));
      });
    expect([later(false), later(true)]).toEqual([[1], [UP]]);
  });

  it('모두를 치는 기술은 동료를 때린 적에게만 더 아프다', () => {
    const wide = (of: number): number[] =>
      lift({ of, ready: (b) => (swing(foe(b), 'mage'), inOrder(foe(b), foe(b, 1), hero(b, 'warrior'))), orders: (b) => ({ warrior: cast(hero(b, 'warrior'), 'quake') }) });
    expect([wide(0), wide(1)]).toEqual([[UP], [1]]);
  });

  it('이어 치기의 모든 한 대와 체력을 거는 기술에 실린다', () => {
    const ready = (b: Battle): void => (swing(foe(b), 'mage'), inOrder(foe(b), hero(b, 'warrior')));
    expect(lift({ ready, orders: (b) => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b)) }) })).toEqual([UP, UP, UP]);
    for (const id of ['taegeuk', 'pierce', 'oath', 'skysplit'] as SkillId[]) expect(lift({ ready, orders: (b) => ({ warrior: cast(hero(b, 'warrior'), id, foe(b)) }) }), id).toEqual([UP]);
  });

  it('어떤 자세로 치든 나중에 움직이기만 하면 듣는다', () => {
    for (const stance of STANCE_IDS.filter((s) => s !== 'counter')) {
      expect(lift({ ready: (b) => (swing(foe(b), 'taoist'), inOrder(foe(b), hero(b, 'warrior'))), orders: (b) => ({ warrior: hit(foe(b), stance) }) }), stance).toEqual([UP]);
    }
  });

  it('전사만 더 아프게 때린다', () => {
    expect(lift({ ready: (b) => (swing(foe(b), 'mage'), inOrder(foe(b), hero(b, 'rogue'))), orders: (b) => ({ rogue: hit(foe(b)) }), check: struck('mage') })).toEqual([1]);
  });
});

describe('손버릇 흉내', () => {
  const { by } = SPIRITS.mimicry;
  const UP = 1 + by;
  const bane = (mob: MobId, e: Elem): number => MOBS[mob].bane?.[0]?.[e] ?? 1;
  interface Bout {
    mob?: MobId;
    /** 이 차례로 움직인다. 적지 않은 사람은 도적보다 늦다 */
    line: ClassId[];
    orders(b: Battle): Orderly;
    ready?(b: Battle): void;
    check?(ev: BattleEvent[], b: Battle): void;
  }
  const lift = ({ mob = 'deer', line, orders, ready, check }: Bout): number[] =>
    lifts('mimicry', (flags) => {
      const b = face(flags, [mob]);
      freeze(b);
      inOrder(...line.map((c) => hero(b, c)), ...PARTY.filter((c) => !line.includes(c)).map((c) => hero(b, c)));
      ready?.(b);
      const ev = turn(b, orders(b));
      check?.(ev, b);
      // 도적의 칼에 다친 것만 본다
      const from = ev.findIndex((e) => (e.t === 'melee' || e.t === 'skill') && e.uid === 'rogue');
      expect(from, '도적이 나섰는지').toBeGreaterThanOrEqual(0);
      const rest = ev.slice(from + 1);
      const next = rest.findIndex((e) => e.t === 'act');
      return damage(next < 0 ? rest : rest.slice(0, next), foe(b), undefined).slice(0, 2);
    });
  const spell = (b: Battle, id: SkillId, who: ClassId = 'mage'): Order => cast(hero(b, who), id, foe(b));
  const slash = (b: Battle): Order => hit(foe(b));

  it('동료의 기술에 깃든 속성을 띠고 더 아프다. 잘 듣는 적과 덜 듣는 적이 갈린다', () => {
    const list: [MobId, SkillId, Elem][] = [['deer', 'fire', 'fire'], ['fireant', 'fire', 'fire'], ['fireant', 'frost', 'ice'], ['dhole', 'frost', 'ice'], ['frog', 'thunder', 'bolt'], ['deer', 'frost', 'ice'], ['frog', 'hell', 'fire']];
    for (const [mob, id, e] of list) {
      expect(SKILLS[id].blow!.elem).toBe(e);
      expect(lift({ mob, line: ['mage', 'rogue'], orders: (b) => ({ mage: spell(b, id), rogue: slash(b) }) }), `${mob}에게 ${id}`).toEqual([cents(UP * bane(mob, e))]);
    }
  });

  it('도사의 천벌도 흉내 낸다', () => {
    expect(lift({ mob: 'frog', line: ['taoist', 'rogue'], orders: (b) => ({ taoist: spell(b, 'judge', 'taoist'), rogue: slash(b) }) })).toEqual([cents(UP * bane('frog', 'bolt'))]);
  });

  it('속성이 없는 기술과 기본 공격, 고치는 기술 뒤에는 둘 다 없다', () => {
    const befores: [string, ClassId, (b: Battle) => Order][] = [
      ['운기', 'mage', (b) => spell(b, 'mana')],
      ['마비', 'mage', (b) => spell(b, 'shock')],
      ['주술사의 기본 공격', 'mage', slash],
      ['땅울림', 'warrior', (b) => spell(b, 'quake', 'warrior')],
      ['쇠약부', 'taoist', (b) => spell(b, 'curse', 'taoist')],
      ['축원', 'taoist', (b) => cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue'))],
      ['떡', 'taoist', () => does({ kind: 'item', item: 'meat', target: 'taoist' })],
    ];
    for (const [name, who, order] of befores) expect(lift({ line: [who, 'rogue'], orders: (b) => ({ [who]: order(b), rogue: slash(b) }) }), name).toEqual([1]);
  });

  it('사이에 속성 없는 일이 끼어도 마지막으로 쓴 속성을 본다', () => {
    const fire = (b: Battle): Order => spell(b, 'fire');
    const burnt = [cents(UP * bane('deer', 'fire'))];
    expect(lift({ line: ['mage', 'warrior', 'rogue'], orders: (b) => ({ mage: fire(b), warrior: slash(b), rogue: slash(b) }) })).toEqual(burnt);
    expect(lift({ line: ['mage', 'taoist', 'rogue'], orders: (b) => ({ mage: fire(b), taoist: cast(hero(b, 'taoist'), 'heal', hero(b, 'rogue')), rogue: slash(b) }) })).toEqual(burnt);
    expect(lift({ line: ['warrior', 'mage', 'rogue'], orders: (b) => ({ mage: fire(b), warrior: slash(b), rogue: slash(b) }) })).toEqual(burnt);
    expect(lift({ mob: 'frog', line: ['taoist', 'mage', 'rogue'], orders: (b) => ({ taoist: spell(b, 'judge', 'taoist'), mage: fire(b), rogue: slash(b) }) })).toEqual([cents(UP * bane('frog', 'fire'))]);
  });

  it('도적이 먼저 나서면 뒤의 기술은 아직 흉내 내지 못하고, 다음 턴부터 흉내 낸다', () => {
    expect(lift({ line: ['rogue', 'mage'], orders: (b) => ({ mage: spell(b, 'fire'), rogue: slash(b) }) })).toEqual([1]);
    const second = lifts('mimicry', (flags) => {
      const b = face(flags, ['deer'], ['rogue', 'mage']);
      inOrder(hero(b, 'rogue'), hero(b, 'mage'));
      still(b, { mage: spell(b, 'fire') });
      freeze(b);
      return damage(turn(b, { rogue: slash(b) }), foe(b), 'hit');
    });
    expect(second).toEqual([cents(UP * bane('deer', 'fire'))]);
  });

  it('사이에 적이 움직여도 동료의 기술을 흉내 낸다', () => {
    const got = lift({
      line: ['mage', 'rogue'], orders: (b) => ({ mage: spell(b, 'fire'), rogue: slash(b) }),
      ready: (b) => (Object.assign(foe(b), { plan: { kind: 'attack', target: 'warrior' } }), inOrder(hero(b, 'mage'), foe(b), hero(b, 'rogue'), hero(b, 'warrior'), hero(b, 'taoist'))),
      check: (ev) => expect(ev.flatMap((e) => ((e.t === 'skill' || e.t === 'melee') ? [e.uid] : [])).slice(0, 3)).toEqual(['mage', 'e1', 'rogue']),
    });
    expect(got).toEqual([cents(UP * bane('deer', 'fire'))]);
  });

  it('굳어서 나서지 못한 동료의 기술은 흉내 내지 않는다', () => {
    const stun = (cls: ClassId) => (b: Battle): void => void (hero(b, cls).status.stun = 1);
    expect(lift({ line: ['mage', 'rogue'], ready: stun('mage'), orders: (b) => ({ mage: spell(b, 'fire'), rogue: slash(b) }) })).toEqual([1]);
    expect(lift({ line: ['mage', 'warrior', 'rogue'], ready: stun('warrior'), orders: (b) => ({ mage: spell(b, 'fire'), warrior: slash(b), rogue: slash(b) }) })).toEqual([cents(UP * bane('deer', 'fire'))]);
  });

  it('기술이 막혀 기본 공격으로 바뀌었으면 속성이 없다', () => {
    const jam = { '기다림': (b: Battle) => void (hero(b, 'mage').cooldown.frost = 3), '모자란 마력': (b: Battle) => void (hero(b, 'mage').mp = 0) };
    for (const [name, ready] of Object.entries(jam)) expect(lift({ line: ['mage', 'rogue'], ready, orders: (b) => ({ mage: spell(b, 'frost'), rogue: slash(b) }) }), name).toEqual([1]);
  });

  it('기술에는 실리지 않는다', () => {
    for (const id of ['backstab', 'vital', 'dance'] as SkillId[]) expect(lift({ line: ['mage', 'rogue'], orders: (b) => ({ mage: spell(b, 'fire'), rogue: spell(b, id, 'rogue') }) }), id).toEqual([1]);
  });

  it('분신이 따라 하는 기본 공격도 똑같이 오른다', () => {
    const want = cents(UP * bane('deer', 'fire'));
    expect(lift({ line: ['mage', 'rogue'], ready: (b) => void (hero(b, 'rogue').status.echo = 3), orders: (b) => ({ mage: spell(b, 'fire'), rogue: slash(b) }) })).toEqual([want, want]);
  });

  it('도적만 흉내 낸다', () => {
    const got = lifts('mimicry', (flags) => {
      const b = face(flags, ['deer']);
      freeze(b);
      inOrder(hero(b, 'mage'), hero(b, 'warrior'));
      return damage(turn(b, { mage: spell(b, 'fire'), warrior: slash(b) }), foe(b), 'hit');
    });
    expect(got).toEqual([1]);
  });
});

describe('새벽', () => {
  const { by, turns } = SPIRITS.daybreak;
  const UP = 1 + by;
  const SPAN = turns * 3;
  type Cast = (b: Battle, m: Unit) => Orderly;
  interface Shot {
    ratio: number[];
    /** 기운이 있을 때와 없을 때, 턴이 끝난 뒤의 마력과 체력 */
    mp: [number, number];
    hp: [number, number];
    on: BattleEvent[];
  }
  /** 쉬기만 하다가 이 턴에 나선다. 첫 턴이 1이다 */
  const shoot = (at: number, act: Cast, ready: (m: Unit, b: Battle) => void = () => undefined, more: string[] = []): Shot => {
    const [x, y] = [[spiritFlag('daybreak')], []].map((flags) => {
      const b = face([...more, ...flags], ['frog']);
      for (let i = 1; i < at; i++) still(b);
      freeze(b);
      const m = hero(b, 'mage');
      Object.assign(m, { maxMp: 2_000, mp: 1_000, cooldown: {} });
      ready(m, b);
      const ev = still(b, act(b, m));
      return { ev, hits: damage(ev, foe(b), 'skill'), mp: m.mp, hp: m.hp };
    });
    expect(x!.hits.length).toBe(y!.hits.length);
    return { ratio: x!.hits.map((n, i) => cents(n / y!.hits[i]!)), mp: [x!.mp, y!.mp], hp: [x!.hp, y!.hp], on: x!.ev };
  };
  const fire: Cast = (b, m) => ({ mage: cast(m, 'fire', foe(b)) });
  const use = (id: SkillId): Cast => (b, m) => ({ mage: cast(m, id, foe(b)) });
  const ROUNDS = Array.from({ length: SPAN }, (_, i) => i + 1);
  const dawns = ROUNDS.filter((n) => shoot(n, fire).ratio[0] !== 1);
  const [DAWN, DUSK] = [dawns[0]!, dawns[0]! + 1];

  it('네 턴에 한 번씩 꼬박꼬박 온다', () => {
    expect(dawns).toHaveLength(SPAN / turns);
    expect(dawns.slice(1).map((n, i) => n - dawns[i]!)).toEqual(dawns.slice(1).map(() => turns));
  });

  it('그 턴의 기술만 더 아프고 마력이 들지 않는다', () => {
    for (const n of ROUNDS) {
      const { ratio, mp } = shoot(n, fire);
      expect(ratio, `${n}턴`).toEqual([dawns.includes(n) ? UP : 1]);
      expect(mp[0] > mp[1], `${n}턴의 마력`).toBe(dawns.includes(n));
    }
  });

  it('값이 정해진 기술은 무엇이든 공짜다', () => {
    for (const id of ['fire', 'frost', 'thunder', 'ember', 'shock'] as SkillId[]) {
      const [free, paid] = [shoot(DAWN, use(id)).mp, shoot(DUSK, use(id)).mp];
      expect(free[0] - free[1], id).toBeGreaterThanOrEqual(SKILLS[id].mp);
      expect(paid[0], id).toBe(paid[1]);
    }
  });

  it('마력이 하나도 없어도 쓴다. 다른 턴에는 쓰지 못한다', () => {
    const dry = (m: Unit): void => void (m.mp = 0);
    const spells = (n: number): number => {
      const b = face([spiritFlag('daybreak')], ['frog']);
      for (let i = 1; i < n; i++) still(b);
      dry(hero(b, 'mage'));
      return all(still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) }), 'skill').length;
    };
    expect([spells(DAWN), spells(DUSK)]).toEqual([1, 0]);
  });

  it('마력을 모두 태우는 기술은 그대로 태우고 더 아프다', () => {
    const { ratio, mp } = shoot(DAWN, use('hell'));
    expect(ratio).toEqual([UP]);
    expect(mp[0]).toBe(mp[1]);
    expect(mp[0]).toBeLessThan(500);
  });

  it('체력을 태우는 기술은 체력을 그대로 낸다', () => {
    const { ratio, hp } = shoot(DAWN, use('mana'));
    expect(ratio).toEqual([UP]);
    expect(hp[0]).toBe(hp[1]);
    expect(hp[0]).toBeLessThan(shoot(DAWN, () => ({})).hp[0]);
  });

  it('마력 대신 체력을 내는 재주가 있어도 체력을 내지 않는다', () => {
    const { hp } = shoot(DAWN, use('fire'), (m) => ((m.mp = 0), m.arts.push('bloodink')));
    expect(hp[0]).toBeGreaterThan(hp[1]);
    expect(hp[0]).toBe(shoot(DAWN, () => ({}), (m) => (m.mp = 0)).hp[0]);
  });

  it('기본 공격과 다른 사람의 기술은 그대로다', () => {
    const b = [[spiritFlag('daybreak')], []].map((flags) => {
      const x = face(flags, ['frog']);
      for (let i = 1; i < DAWN; i++) still(x);
      Object.assign(hero(x, 'taoist'), { mp: 500, maxMp: 1_000 });
      const ev = still(x, { mage: hit(foe(x)), taoist: cast(hero(x, 'taoist'), 'judge', foe(x)) });
      return [damage(ev, foe(x)), hero(x, 'taoist').mp];
    });
    expect(b[0]).toEqual(b[1]);
  });

  it('별똥별은 부른 턴이 새벽이면 더 아프고, 떨어지는 턴이 새벽인 것은 상관없다', () => {
    const star = (n: number): number[] =>
      lifts('daybreak', (flags) => {
        const b = face(flags, ['frog']);
        for (let i = 1; i < n; i++) still(b);
        Object.assign(hero(b, 'mage'), { maxMp: 2_000, mp: 1_000 });
        still(b, { mage: cast(hero(b, 'mage'), 'meteor', foe(b)) });
        return damage(still(b), foe(b), 'skill');
      });
    expect([star(DAWN), star(DAWN + turns - 1), star(DUSK)]).toEqual([[UP], [1], [1]]);
  });

  it('새벽을 굳은 채 흘려보내면 미뤄지지 않는다', () => {
    const later = (n: number): number[] =>
      lifts('daybreak', (flags) => {
        const b = face(flags, ['frog']);
        for (let i = 1; i < n; i++) {
          if (i === DAWN) hero(b, 'mage').status.stun = 1;
          still(b);
        }
        Object.assign(hero(b, 'mage'), { mp: 100, status: {} });
        return damage(still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) }), foe(b), 'skill');
      });
    expect([later(DUSK), later(DAWN + turns)]).toEqual([[1], [UP]]);
  });

  it('새벽에도 기다림은 그대로 남는다', () => {
    const b = face([spiritFlag('daybreak')], ['frog']);
    for (let i = 1; i < DAWN; i++) still(b);
    still(b, { mage: cast(hero(b, 'mage'), 'frost', foe(b)) });
    expect(hero(b, 'mage').cooldown.frost ?? 0).toBeGreaterThan(0);
  });

  it('예상 피해도 새벽에만 오르고 실제와 맞는다', () => {
    for (const n of [DAWN - 1, DAWN, DUSK]) {
      const [x, y] = [[spiritFlag('daybreak')], []].map((flags) => {
        const b = face(flags, ['frog']);
        for (let i = 1; i < n; i++) still(b);
        freeze(b);
        const order = cast(hero(b, 'mage'), 'fire', foe(b));
        return { want: forecast(b, hero(b, 'mage'), order)!, got: damage(still(b, { mage: order }), foe(b), 'skill')[0]! };
      });
      expect(cents(x!.want / y!.want), `${n}턴`).toBe(n === DAWN ? UP : 1);
      expect(near(x!.got, x!.want, 0.08), `${n}턴: 예상 ${x!.want}, 실제 ${x!.got}`).toBe(true);
    }
  });
});

describe('큰손', () => {
  const { by } = SPIRITS.bighand;
  const HP = 100_000;
  const MP = 10_000;
  /** 모두 다치고 지친 채로 이 사람이 물건을 꺼낸다. 사람마다 물건으로 찬 체력과 마력, 남은 수를 돌려준다 */
  const share = (item: ItemId, { who = 'taoist', to = 'warrior', flags = [spiritFlag('bighand')], fell = [] }: { who?: ClassId; to?: ClassId; flags?: string[]; fell?: ClassId[] } = {}) => {
    const play = (use: boolean): Battle => {
      const b = face(flags, ['deer']);
      for (const c of PARTY) Object.assign(hero(b, c), fell.includes(c) ? { hp: 0, maxHp: HP, maxMp: MP, mp: 0 } : { hp: 100, maxHp: HP, mp: 100, maxMp: MP, status: { poison: 0 } });
      for (const c of PARTY) hero(b, c).status = {};
      b.bag[item] = 2;
      const ev = still(b, use ? { [who]: does({ kind: 'item', item, target: to }) } : {});
      if (use) expect(all(ev, 'item'), item).toHaveLength(1);
      return b;
    };
    // 쉬면 마력이 차므로, 물건을 꺼내지 않은 턴과 견준다
    const [b, base] = [play(true), play(false)];
    const gain = (key: 'hp' | 'mp') => Object.fromEntries(PARTY.map((c) => [c, hero(b, c)[key] - hero(base, c)[key]])) as Record<ClassId, number>;
    return { hp: gain('hp'), mp: gain('mp'), left: b.bag[item] };
  };
  const each = (n: (c: ClassId) => number) => Object.fromEntries(PARTY.map((c) => [c, n(c)]));

  it('떡 하나가 모두에게 돌아가고 한 사람 몫은 줄어든다', () => {
    const full = HP * ITEMS.meat.hp!;
    const { hp, left } = share('meat');
    expect([hp, left]).toEqual([each(() => Math.round(full * by)), 1]);
  });

  it('식혜 하나도 모두에게 돌아간다', () => {
    const full = MP * ITEMS.wine.mp!;
    const { mp, left } = share('wine');
    // 물건을 꺼낸 사람은 쉬지 않아 쉴 때 차는 마력이 없다
    for (const c of ['warrior', 'rogue', 'mage'] as const) expect(mp[c], c).toBe(full * by);
    expect(mp.taoist).toBeGreaterThan(0);
    expect(left).toBe(1);
  });

  it('누구에게 건네든 몫은 같다', () => {
    const got = PARTY.map((to) => share('meat', { to }).hp);
    expect(got.every((x) => JSON.stringify(x) === JSON.stringify(got[0]))).toBe(true);
  });

  it('기운이 없는 도사와 다른 사람이 꺼낸 떡은 한 사람이 온전히 먹는다', () => {
    const full = HP * ITEMS.meat.hp!;
    const one = each((c) => (c === 'warrior' ? full : 0));
    expect(share('meat', { flags: [] }).hp).toEqual(one);
    for (const who of ['warrior', 'rogue', 'mage'] as const) expect(share('meat', { who }).hp, who).toEqual(one);
  });

  it('산삼과 부적은 그대로 한 사람에게 쓴다', () => {
    const cured = share('talisman').hp;
    expect(cured).toEqual(each((c) => (c === 'warrior' ? HP * ITEMS.talisman.hp! : 0)));
    const raised = share('ginseng', { to: 'rogue', fell: ['rogue', 'mage'] }).hp;
    expect(raised).toEqual(each((c) => (c === 'rogue' ? HP * ITEMS.ginseng.raise! : 0)));
  });

  it('쓰러진 사람은 떡으로 일어나지 않고 서 있는 사람만 나눠 먹는다', () => {
    const { hp } = share('meat', { to: 'taoist', fell: ['warrior', 'mage'] });
    expect(hp).toEqual(each((c) => (c === 'rogue' || c === 'taoist' ? Math.round(HP * ITEMS.meat.hp! * by) : 0)));
  });

  it('혼자 서 있으면 온전히 듣는다', () => {
    const { hp, left } = share('meat', { to: 'taoist', fell: ['warrior', 'rogue', 'mage'] });
    expect([hp.taoist, left]).toEqual([HP * ITEMS.meat.hp!, 1]);
  });

  it('고친 사건이 사람마다 하나씩 나오고 실제 체력과 맞는다', () => {
    const b = face([spiritFlag('bighand')], ['deer']);
    for (const c of PARTY) hero(b, c).hp = 100;
    b.bag.meat = 1;
    const ev = still(b, { taoist: does({ kind: 'item', item: 'meat', target: 'rogue' }) });
    const heals = all(ev, 'heal');
    expect(heals.map((e) => e.uid).sort()).toEqual([...PARTY].sort());
    for (const e of heals) expect([e.hp, e.amount], e.uid).toEqual([hero(b, e.uid as ClassId).hp, e.hp - 100]);
  });

  describe('누가 가방을 여는지', () => {
    /** 고칠 기술이 없고 모두 크게 다친 싸움에서 물건을 꺼내는 사람들 */
    const openers = (flags: string[], make: (b: Battle) => Orders): string[] => {
      const b = stage({ heroes: PARTY, mobs: ['deer', 'deer'], more: { flags, bag: { meat: 5, wine: 0, ginseng: 0, talisman: 0, acorn: 0 } } });
      for (const u of living(b, 'ally')) Object.assign(u, { hp: Math.round(u.maxHp * 0.2), mp: 0, slots: [u.slots[0]!] });
      return Object.entries(make(b)).flatMap(([uid, o]) => (o.cmd.kind === 'item' ? [uid] : []));
    };

    it('자동 전투에서 큰손이 듣지 않으면 맨 앞사람이 연다', () => {
      expect(openers([], autoAll)).toEqual(['warrior']);
      expect(openers(['fleece', 'bighand'].map((id) => spiritFlag(id as SpiritId)), autoAll)).toEqual(['warrior']);
    });

    it('자동 전투에서 큰손이 듣는 도사가 있으면 그 도사가 연다', () => {
      expect(openers([spiritFlag('bighand')], autoAll)).toEqual(['taoist']);
      expect(openers(['fleece', 'bighand'].map((id) => spiritFlag(id as SpiritId)).concat(heedFlag('bighand')), autoAll)).toEqual(['taoist']);
    });

    it('직접 고르는 싸움에서는 동료가 가방을 열지 않는다', () => {
      const mine = (b: Battle): Orders => chooseOrders(b, living(b, 'ally').slice(1), { warrior: REST });
      expect(openers([spiritFlag('bighand')], mine)).toEqual([]);
    });
  });
});

// ───────── 듣는 기운 고르기 ─────────

/** 직업마다 먼저 받는 기운과 나중에 받는 기운 */
const PAIRS = CLASS_IDS.map((cls) => {
  const [old, young] = SPIRIT_IDS.filter((id) => SPIRITS[id].cls === cls);
  return [cls, old!, young!] as const;
});
const COURTS = ringDens('zodiac');
const godOf = (id: DenId): KingId => denOf(id).king;
const lordHere = (run: Run) => run.field.groups.find((g) => g.boss)!;
const beat = (run: Run, id: DenId): void => win(enter(run, firstFloor(id)), lordHere(run));

/** 이야기를 마친 네 사람이 이 수만큼 신을 이긴 판 */
function stamped(gods: number, cls: ClassId = 'warrior'): Run {
  const run = squad(cls, 40);
  run.loop = 1;
  goTown(run);
  beat(run, 'testroom');
  COURTS.slice(0, gods).forEach((id) => beat(run, id));
  return goTown(run);
}
const spiritsIn = (b: Battle): Partial<Record<ClassId, string[]>> => Object.fromEntries(b.units.flatMap((u) => (u.cls ? [[u.cls, u.arts.filter((a) => a in SPIRITS)]] : [])));

describe('한 사람에게 듣는 기운 하나', () => {
  const own = (...ids: SpiritId[]): string[] => ids.map(spiritFlag);

  it('직업마다 앞의 네 신에게서 하나, 뒤의 네 신에게서 하나를 받는다', () => {
    const [first, second] = [COURTS.slice(0, 4), COURTS.slice(4, 8)].map((ids) => ids.map((id) => spiritFrom(godOf(id))!));
    for (const [cls, old, young] of PAIRS) {
      expect(first, cls).toContain(old);
      expect(second, cls).toContain(young);
    }
    expect([first!.length, second!.length, SPIRIT_IDS.length]).toEqual([4, 4, 12]);
  });

  it('고르지 않았으면 먼저 받은 것이 듣는다', () => {
    for (const [cls, old, young] of PAIRS) {
      expect(heededOf(cls, []), cls).toBeUndefined();
      expect(heededOf(cls, own(old)), cls).toBe(old);
      expect(heededOf(cls, own(young)), cls).toBe(young);
      expect(heededOf(cls, own(old, young)), cls).toBe(old);
    }
  });

  it('고른 것이 듣고, 갖지 않은 것을 고른 깃발은 없는 것으로 친다', () => {
    for (const [cls, old, young] of PAIRS) {
      expect(heededOf(cls, [...own(old, young), heedFlag(young)]), cls).toBe(young);
      expect(heededOf(cls, [...own(old, young), heedFlag(old)]), cls).toBe(old);
      expect(heededOf(cls, [...own(old), heedFlag(young)]), cls).toBe(old);
      expect(heededOf(cls, [heedFlag(young)]), cls).toBeUndefined();
      const other = PAIRS.find(([c]) => c !== cls)![2];
      expect(heededOf(cls, [...own(old, young, other), heedFlag(other)]), cls).toBe(old);
    }
  });

  it('싸움에 나서는 몸에는 하나만 밴다', () => {
    for (const [cls, old, young] of PAIRS) for (const pick of [undefined, old, young]) {
      const flags = [...own(old, young), ...(pick ? [heedFlag(pick)] : [])];
      expect(heroUnit(makeHero(cls, cls, 40), flags).arts.filter((a) => a in ARTS && a in SPIRITS), `${cls} ${pick}`).toEqual([pick ?? old]);
    }
  });

  it('바꿔 고를 때마다 그 직업의 것만 바뀌고 고른 깃발은 직업마다 하나뿐이다', () => {
    const run = stamped(8);
    const now = (): (SpiritId | undefined)[] => PAIRS.map(([cls]) => heededOf(cls, run.flags));
    const want = PAIRS.map(([, old]) => old as SpiritId);
    expect(now()).toEqual(want);
    for (const step of [2, 1, 2] as const) PAIRS.forEach((pair, i) => {
      heed(run, pair[step]);
      want[i] = pair[step];
      expect(now(), pair[step]).toEqual(want);
      expect(run.flags.filter((f) => pair.slice(1).some((id) => f === heedFlag(id as SpiritId)))).toEqual([heedFlag(pair[step])]);
      expect(spiritsOf(pair[0], run.flags)).toEqual([pair[1], pair[2]]);
    });
  });

  it('둘째 기운을 받아도 고르기 전에는 앞의 것이 그대로 듣는다', () => {
    const run = stamped(4);
    for (const id of COURTS.slice(4, 8)) {
      beat(run, id);
      const got = spiritFrom(godOf(id))!;
      const [cls, old] = PAIRS.find(([, , young]) => young === got)!;
      expect([flagged(run, `owe:${got}`), heededOf(cls, run.flags)], id).toEqual([true, old]);
      expect(spiritsIn(openBattle(enter(run, 0), run.field.groups[0]!, false))[cls]).toEqual([old]);
    }
  });

  it('고른 것은 다음 바퀴와 굴, 연습장, 저장본에서도 그대로 듣는다', () => {
    const run = outfit(stamped(8), 6);
    for (const [, , young] of PAIRS) heed(run, young);
    const want = Object.fromEntries(PAIRS.map(([cls, , young]) => [cls, [young]]));
    expect(spiritsIn(openYard(run, rivalsOf(run).find((r) => r.id === 'lotpig')!, 5))).toEqual(want);
    nextLoop(run);
    expect(spiritsIn(openBattle(enter(run, 0), run.field.groups[0]!, false))).toEqual(want);
    const again = revive(copy(run))!;
    enterCave(again, 2);
    expect(spiritsIn(openBattle(again, again.field.groups[0]!, false))).toEqual(want);
  });

  it('고르지 않은 쪽의 힘은 실제로 듣지 않는다', () => {
    const both = own('gallop', 'loyal');
    /** 지난 턴에 맹공으로 치고, 이번 턴에는 동료를 때린 적을 선공으로 친다 */
    const blow = (flags: string[], bully: boolean, stance: StanceId): number => {
      const b = face(flags, ['deer', 'deer']);
      still(b, { warrior: hit(foe(b), 'assault') });
      freeze(b);
      if (bully) Object.assign(foe(b), { atk: 10, plan: { kind: 'attack', target: 'rogue' } });
      inOrder(foe(b), hero(b, 'warrior'));
      foe(b).spd = 99_000;
      return damage(turn(b, { warrior: hit(foe(b), stance) }), foe(b))[0]!;
    };
    const rates = (flags: string[]): number[] => ([[false, 'first'], [true, 'normal'], [true, 'first']] as const).map(([bully, stance]) => cents(blow(flags, bully, stance) / blow([], bully, stance)));
    const [g, l] = [1 + SPIRITS.gallop.by, 1 + SPIRITS.loyal.by];
    expect(rates(both)).toEqual([g, 1, g]);
    expect(rates([...both, heedFlag('loyal')])).toEqual([1, l, l]);
    expect(rates([...both, heedFlag('gallop')])).toEqual([g, 1, g]);
  });

  it('앞의 기운을 고르면 큰손과 새벽도 멈춘다', () => {
    const eaten = (flags: string[]): number => {
      const b = face(flags, ['deer']);
      for (const c of PARTY) hero(b, c).hp = 100;
      still(b, { taoist: does({ kind: 'item', item: 'meat', target: 'warrior' }) });
      return PARTY.filter((c) => hero(b, c).hp > 100).length;
    };
    expect([eaten(own('fleece', 'bighand')), eaten([...own('fleece', 'bighand'), heedFlag('bighand')])]).toEqual([1, PARTY.length]);
    /** 마력 없이 쓴 화염부의 수 */
    const free = (flags: string[]): number => {
      const b = face(flags, ['deer']);
      let n = 0;
      for (let i = 0; i < SPIRITS.daybreak.turns; i++) {
        hero(b, 'mage').mp = 0;
        n += all(still(b, { mage: cast(hero(b, 'mage'), 'fire', foe(b)) }), 'skill').length;
      }
      return n;
    };
    expect([free(own('gustcall', 'daybreak')), free([...own('gustcall', 'daybreak'), heedFlag('daybreak')])]).toEqual([0, 1]);
  });
});

// ───────── 마을 장면과 업적 ─────────

/** 마을에서 이어서 나오는 장면을 모두 본다 */
function hear(run: Run): string[] {
  const seen: string[] = [];
  for (let s = sceneFor(run, { at: 'town' }); s; s = sceneFor(run, { at: 'town' })) {
    seen.push(s.id);
    markSeen(run, s);
  }
  return seen;
}

describe('원숭이부터 돼지까지의 마을 장면', () => {
  const EIGHT = COURTS.slice(4, 8);

  it('앞의 네 신을 이미 이기고 그 장면까지 본 저장본도 다음 문이 열린 것을 한 번 안다', () => {
    const run = stamped(4);
    for (const id of ['day2', 'update', 'cave', 'zodiac', 'zodiac-four']) raiseFlag(run, `scene:${id}`);
    const old = revive(copy(run))!;
    expect([hear(old), hear(goTown(old))]).toEqual([['zodiac-fair'], []]);
  });

  it('돼지를 이기기 전에는 여덟째 장면이 없고, 이기면 한 번 나온다', () => {
    const run = stamped(4);
    hear(run);
    for (const id of EIGHT.slice(0, 3)) {
      beat(run, id);
      expect(hear(goTown(run)), id).toEqual([]);
    }
    beat(run, EIGHT[3]!);
    // 돼지를 이기면 이어서 쥐의 마당이 열린 것도 안다
    expect(hear(goTown(run))).toEqual(['zodiac-eight', 'zodiac-lane']);
    nextLoop(run);
    beat(run, EIGHT[3]!);
    expect(hear(goTown(run))).toEqual([]);
  });

  it('이미 원숭이를 이겼으면 문이 열렸다는 장면은 지나친다', () => {
    const run = stamped(5);
    expect(hear(run)).not.toContain('zodiac-fair');
    const done = stamped(8);
    expect(hear(done).slice(-3)).toEqual(['zodiac-four', 'zodiac-eight', 'zodiac-lane']);
  });

  it('쥐를 이미 이겼으면 줄달음 길을 알리지 않는다', () => {
    const run = stamped(8);
    tally(run, 'kill:dashrat');
    expect(hear(run)).not.toContain('zodiac-lane');
  });

  it('첫 바퀴에는 기록이 있어도 나오지 않는다', () => {
    const run = squad('warrior', 40);
    for (const id of COURTS) tally(run, `kill:${godOf(id)}`);
    raiseFlag(run, 'scene:zodiac-four');
    goTown(run);
    expect(hear(run).filter((id) => id.startsWith('zodiac'))).toEqual([]);
  });

  /** 고른 뒤에 이어지는 줄까지 모두 편다 */
  const flat = (steps: Step[]): Step[] => steps.flatMap((s) => [s, ...(s.t === 'ask' ? s.options.flatMap((o) => flat(o.then ?? [])) : [])]);
  /** 이 바퀴의 마을과 뒤의 네 마당에서 나오는 장면들 */
  const scenes = (run: Run): { id: string; steps: Step[] }[] => {
    const out: { id: string; steps: Step[] }[] = [];
    const see = (m: Moment): void => {
      const s = sceneFor(run, m);
      if (s) out.push({ id: s.id, steps: flat(s.steps) });
    };
    for (const id of ['day2', 'update', 'cave', 'zodiac', 'zodiac-four']) raiseFlag(run, `scene:${id}`);
    see({ at: 'town' });
    for (const id of EIGHT) {
      enter(run, firstFloor(id));
      see({ at: 'floor' });
      see({ at: 'before', boss: godOf(id) });
      see({ at: 'after', boss: godOf(id) });
      beat(run, id);
    }
    raiseFlag(run, 'scene:zodiac-fair');
    goTown(run);
    see({ at: 'town' });
    return out;
  };
  const IDS = ['zodiac-fair', ...EIGHT.flatMap((id) => [`floor-${floorOf(enter(squad('warrior', 40), firstFloor(id))).id}`, `before-${godOf(id)}`, `after-${godOf(id)}`]), 'zodiac-eight'];

  it('누가 주인공이고 몇이 함께든 곁에 없는 사람은 말하지 않는다', () => {
    for (const cls of CLASS_IDS) for (const n of [1, 2, 3, 4]) {
      const run = stamped(4, cls);
      run.party = run.party.slice(0, n);
      const here = run.party.slice(1).map((h) => h.cls as string);
      const seen = scenes(run);
      expect(seen.map((s) => s.id), `${cls} ${n}`).toEqual(IDS);
      for (const { id, steps } of seen) for (const s of steps) {
        if (s.t !== 'say' && s.t !== 'emote') continue;
        if ((CLASS_IDS as string[]).includes(s.who)) expect(here, `${cls} ${n} ${id}`).toContain(s.who);
      }
    }
  });

  it('넷이 함께면 주인공이 누구든 줄이 빠지지 않고, 바꿀 자리가 남지 않는다', () => {
    const raw = (id: string): Step[] => {
      if (id === 'zodiac-fair') return FAIR;
      if (id === 'zodiac-eight') return EIGHT_SCENE;
      const den = EIGHT.map(denOf).find((d) => id === `before-${d.king}` || id === `after-${d.king}`);
      return den ? (id.startsWith('before') ? den.lord.before : den.lord.after) : (denOf(EIGHT.find((e) => IDS.indexOf(id) === 1 + EIGHT.indexOf(e) * 3)!).enter ?? []);
    };
    for (const cls of CLASS_IDS) for (const { id, steps } of scenes(stamped(4, cls))) {
      expect(steps.length, `${cls} ${id}`).toBeGreaterThan(0);
      expect(JSON.stringify(steps), `${cls} ${id}`).not.toMatch(/[{][가-힣]+[}]|undefined/);
      // 여럿 가운데 하나가 말하는 자리마다 말하는 이가 있어야 한다
      const either = raw(id).filter((s) => s.t === 'either');
      const lines = either.map((s) => (s.t === 'either' ? s.lines.map((l) => l.text) : []));
      for (const list of lines) expect(steps.some((s) => s.t === 'say' && list.includes(s.text)), `${cls} ${id}: ${list[0]}`).toBe(true);
    }
  });

  it('여덟째 장면의 고양이 발도장은 도적이 주인공이면 제 입으로, 아니면 도적이 말한다', () => {
    for (const cls of CLASS_IDS) {
      const { steps } = scenes(stamped(4, cls)).at(-1)!;
      const asks = steps.filter((s) => s.t === 'ask').length;
      const said = steps.filter((s) => s.t === 'say' && s.who === 'rogue').length;
      expect([asks, said], cls).toEqual(cls === 'rogue' ? [1, 0] : [0, 1]);
    }
  });
});

describe('글자 반쪽 업적', () => {
  const GODS = COURTS.slice(4, 8).map(godOf);

  it('뒤의 네 신을 모두 이겨야 새겨지고 하나라도 빠지면 아니다', () => {
    for (const missing of GODS) {
      const run = squad('warrior', 40);
      for (const id of GODS) if (id !== missing) tally(run, `kill:${id}`);
      expect(carve(run), missing).not.toContain('stamps8');
      tally(run, `kill:${missing}`);
      expect(carve(run), missing).toContain('stamps8');
      expect(carve(run), missing).toEqual([]);
    }
  });

  it('앞의 네 신을 이긴 것과는 따로 센다', () => {
    const run = stamped(4);
    const first = carve(run);
    expect([first.includes('stamps4'), first.includes('stamps8')]).toEqual([true, false]);
    for (const id of COURTS.slice(4, 8)) beat(run, id);
    const next = carve(run);
    expect([next.includes('stamps4'), next.includes('stamps8')]).toEqual([false, true]);
  });

  it('새기기 전에는 이름을 흘리지 않고, 설명에 적은 신이 자료의 신과 맞는다', () => {
    const feat = FEATS.find((f) => f.id === 'stamps8')!;
    expect(feat.secret).toBe(true);
    const kinds = GODS.map((id) => MOBS[id].name.split(' ').at(-1)!);
    for (const kind of kinds) expect(feat.desc).toContain(kind);
  });
});

describe('저장본', () => {
  it('새 깃발이 든 판을 받아들이고 고른 것이 이어진다', () => {
    const run = stamped(8);
    for (const [, , young] of PAIRS) heed(run, young);
    hear(run);
    carve(run);
    const again = revive(copy(run))!;
    expect(isRun(copy(run))).toBe(true);
    expect(again).toEqual(run);
    expect(PAIRS.map(([cls]) => heededOf(cls, again.flags))).toEqual(PAIRS.map(([, , young]) => young));
  });

  it('모르는 깃발이 섞여 있어도 듣는 기운과 장면, 싸움이 그대로다', () => {
    const run = stamped(4);
    const odd = copy(run);
    odd.flags.push('heed:', 'heed:rabbitfoot', 'spirit:rabbitfoot', 'owe:rabbitfoot', 'scene:zodiac-twelve', '');
    const read = revive(copy(odd))!;
    expect(read.flags).toEqual(odd.flags);
    expect([hear(read), goalOf(read)]).toEqual([hear(run), goalOf(run)]);
    expect(spiritsIn(openBattle(enter(read, 0), read.field.groups[0]!, false))).toEqual(Object.fromEntries(PAIRS.map(([cls, old]) => [cls, [old]])));
    heed(read, 'gallop');
    expect(read.flags).toContain('heed:rabbitfoot');
  });

  it('갖지 않은 기운을 고른 깃발은 나중에 그 기운을 잃거나 얻어도 저장본을 깨뜨리지 않는다', () => {
    const run = stamped(5);
    heed(run, 'mimicry');
    lowerFlag(run, spiritFlag('mimicry'));
    const read = revive(copy(run))!;
    expect(heededOf('rogue', read.flags)).toBe('snakebite');
    expect(count(read, 'kill:rpsmonkey')).toBe(1);
  });
});
