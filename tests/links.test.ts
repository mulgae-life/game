import { describe, expect, it } from 'vitest';
import { forecast, has, readyLinks } from '../src/core/battle';
import { linksOf, wayFlag } from '../src/core/party';
import { CLASS_IDS } from '../src/data/classes';
import { LINKS, type LinkDef } from '../src/data/links';
import { SKILLS } from '../src/data/skills';
import { statusOf } from '../src/data/status';
import type { Battle, BattleEvent, MobId, Order, SkillId, Unit } from '../src/core/types';
import { REST, all, calm, cast, damage, does, foe, foes, freeze, hero, near, stage, still, sum } from './kit';

const FRONT = 'lostwarrior';
const BACK = 'lostmage';
const EACH = Object.values(LINKS);

/** 그 연계의 두 사람과 가만히 있는 적 */
function duo(l: LinkDef, mobs: MobId[] = [FRONT], seed = 7): Battle {
  const b = stage({ heroes: [...l.pair], mobs, seed });
  calm(b);
  return b;
}
const orderOf = (b: Battle, u: Unit, mate: Unit, id: SkillId): Order => {
  const { target } = SKILLS[id];
  return cast(u, id, target === 'self' ? u : target === 'ally' ? mate : foe(b));
};
/** 거는 사람이 먼저 한 턴을 쓴다 */
function lay(b: Battle, l: LinkDef, id = l.from[0]!): void {
  still(b, { [l.pair[0]]: orderOf(b, hero(b, l.pair[0]), hero(b, l.pair[1]), id) });
  freeze(b);
}
/** 걸지 않고 한 턴을 보낸다 */
function skip(b: Battle): void {
  still(b);
  freeze(b);
}
/** 다른 사람이 이어서 친다 */
const spring = (b: Battle, l: LinkDef, id = l.by[0]!): BattleEvent[] => still(b, { [l.pair[1]]: orderOf(b, hero(b, l.pair[1]), hero(b, l.pair[0]), id) });
const fired = (ev: BattleEvent[]): string[] => all(ev, 'link').map((e) => e.link);

describe('연계', () => {
  it('직업 짝마다 하나씩 있고, 거는 기술과 터뜨리는 기술은 그 두 사람의 것이다', () => {
    const pairs = CLASS_IDS.flatMap((a, i) => CLASS_IDS.slice(i + 1).map((c) => [a, c].sort().join()));
    expect(EACH.map((l) => [...l.pair].sort().join()).sort()).toEqual(pairs.sort());
    for (const l of EACH) {
      for (const id of l.from) expect(SKILLS[id].cls, id).toBe(l.pair[0]);
      for (const id of l.by) expect(SKILLS[id].cls, id).toBe(l.pair[1]);
    }
  });

  it('걸어 두고 치면 터지고, 걸지 않고 치면 터지지 않는다', () => {
    for (const l of EACH) {
      for (const from of l.from) {
        for (const by of l.by) {
          const [laid, bare] = [duo(l), duo(l)];
          lay(laid, l, from);
          skip(bare);
          expect(fired(spring(laid, l, by)), `${l.name} ${by}`).toEqual([l.id]);
          expect(fired(spring(bare, l, by)), `${l.name} ${by}`).toEqual([]);
        }
      }
    }
  });

  it('이어지지 않는 기술로 치면 터지지 않는다', () => {
    for (const l of EACH) {
      const others = Object.values(SKILLS).filter((s) => s.cls === l.pair[1] && s.blow && !l.by.includes(s.id));
      for (const s of others) {
        const b = duo(l);
        lay(b, l);
        expect(fired(spring(b, l, s.id)), `${l.name} ${s.id}`).toEqual([]);
      }
    }
  });

  it('명령판이 알리는 연계가 실제로 터지는 것과 같다', () => {
    for (const l of EACH) {
      const b = duo(l);
      lay(b, l);
      const u = hero(b, l.pair[1]);
      u.slots = [...l.by];
      // 새해의 승급에서 배우는 기술도 배운 것으로 둔다
      for (const id of l.by) u.mastery[id] ??= { lv: 1, tries: 0 };
      const seen = readyLinks(b, u);
      expect([...new Set(seen.map((x) => x.skill))].sort(), l.name).toEqual([...l.by].sort());
      expect(new Set(seen.map((x) => x.link.id)), l.name).toEqual(new Set([l.id]));
    }
  });

  it('같은 턴에도 먼저 움직인 사람이 건 것을 이어받는다', () => {
    for (const l of EACH) {
      const b = duo(l);
      const [giver, taker] = [hero(b, l.pair[0]), hero(b, l.pair[1])];
      [giver.spd, taker.spd] = [100, 1];
      const ev = still(b, { [l.pair[0]]: orderOf(b, giver, taker, l.from[0]!), [l.pair[1]]: orderOf(b, taker, giver, l.by[0]!) });
      expect(fired(ev), l.name).toEqual([l.id]);
    }
  });

  it('배율이 적힌 연계는 그만큼 더 들어가고, 예상치도 함께 오른다', () => {
    for (const l of EACH.filter((x) => x.rate)) {
      for (const by of l.by) {
        const [laid, bare] = [duo(l), duo(l)];
        lay(laid, l);
        skip(bare);
        const guess = (b: Battle): number => forecast(b, hero(b, l.pair[1]), orderOf(b, hero(b, l.pair[1]), hero(b, l.pair[0]), by))!;
        const [high, low] = [guess(laid), guess(bare)];
        expect(near(high / low, l.rate!, 0.01), `${l.name} ${by}`).toBe(true);
        expect(near(sum(damage(spring(laid, l, by), foe(laid), 'skill')), high, 0.08), `${l.name} ${by}`).toBe(true);
      }
    }
  });

  it('한 번 쓰고 마는 연계는 걸어 둔 것이 사라지고, 나머지는 남는다', () => {
    for (const l of EACH.filter((x) => x.on === 'foe')) {
      const b = duo(l);
      lay(b, l);
      expect(has(foe(b), l.mark), l.name).toBe(true);
      spring(b, l);
      expect(has(foe(b), l.mark), l.name).toBe(!l.spent);
    }
  });

  it('독불장군은 남은 독을 한꺼번에 터뜨린다', () => {
    const l = LINKS.wildfire;
    const b = duo(l);
    lay(b, l);
    const f = foe(b);
    const rest = f.sting.poison! * f.status.poison!;
    const u = hero(b, 'mage');
    const guess = forecast(b, u, orderOf(b, u, u, 'fire'))!;
    const ev = spring(b, l, 'fire');
    const [burst] = damage(ev, f, 'hit');
    expect(near(burst!, rest * l.burst!, 0.01)).toBe(true);
    expect(near(sum(damage(ev, f)), guess, 0.08)).toBe(true);
  });

  it('신바람이 나면 체력을 적힌 만큼만 건다', () => {
    const l = LINKS.spirited;
    for (const by of l.by) {
      const paid = (laid: boolean): number => {
        const b = duo(l);
        if (laid) lay(b, l);
        else skip(b);
        const u = hero(b, 'warrior');
        const before = u.hp;
        return all(spring(b, l, by), 'damage').find((e) => e.kind === 'cost')!.amount / before;
      };
      const { hpCost } = SKILLS[by];
      expect(near(paid(true), hpCost! * l.thrift!, 0.01), by).toBe(true);
      // 모두 거는 기술은 조금 남긴다
      expect(near(paid(false), hpCost!, 0.03), by).toBe(true);
    }
  });

  it('십시일반은 준 피해의 일부로 가장 다친 사람을 고친다', () => {
    const l = LINKS.sharing;
    const b = stage({ heroes: ['taoist', 'rogue', 'mage'], mobs: [FRONT] });
    calm(b);
    for (const u of b.units) if (u.side === 'ally') Object.assign(u, { maxHp: 100_000, hp: 90_000 });
    hero(b, 'mage').hp = 10_000;
    lay(b, l);
    const ev = spring(b, l);
    const [healed] = all(ev, 'heal');
    expect(healed!.uid).toBe('mage');
    expect(near(healed!.amount, damage(ev, foe(b), 'skill')[0]! * l.share!, 0.01)).toBe(true);
  });

  it('엎친 데 덮치면 무너진 자세가 더 간다', () => {
    const l = LINKS.piling;
    const turns = (laid: boolean): number => {
      const b = duo(l);
      if (laid) lay(b, l);
      else skip(b);
      spring(b, l);
      let n = 0;
      for (; has(foe(b), 'broken'); n++) still(b);
      return n;
    };
    expect(turns(true) - turns(false)).toBe(l.longer);
  });

  it('여럿을 치는 기술은 걸린 적에게만 터진다', () => {
    const l = LINKS.shatter;
    const b = duo(l, [FRONT, FRONT, BACK]);
    lay(b, l);
    const ev = spring(b, l, 'quake');
    expect(all(ev, 'link').map((e) => e.uid)).toEqual([foe(b).uid]);
    const [cracked, plain] = foes(b).map((f) => damage(ev, f, 'skill')[0]!);
    expect(cracked! / plain!).toBeGreaterThan(l.rate! * 0.85);
  });

  it('분신이 따라 한 몫까지 두 번 알리지 않는다', () => {
    const l = LINKS.shadowed;
    const b = duo(l);
    hero(b, 'rogue').status.echo = 3;
    lay(b, l);
    expect(fired(spring(b, l))).toEqual([l.id]);
  });

  it('거는 사람이 쓰러지면 등잔 밑은 터지지 않는다', () => {
    const l = LINKS.shadowed;
    const b = duo(l);
    lay(b, l);
    hero(b, 'warrior').hp = 0;
    expect(readyLinks(b, hero(b, 'rogue'))).toEqual([]);
  });

  it('앞사람의 일까지 그려 볼 때는, 지금 겨눌 수 있고 그때까지 서 있을 적의 표시만 센다', () => {
    const { sharing, spirited } = LINKS;
    const ready = (l: LinkDef, change: (soon: Battle) => void): number => {
      const b = duo(l, [FRONT, BACK]);
      const u = hero(b, l.pair[1]);
      u.slots = [l.by[0]!];
      const soon = structuredClone(b);
      change(soon);
      return readyLinks(b, u, soon).length;
    };
    const mark = (i: number, down: boolean) => (soon: Battle): void => {
      foe(soon, i).status[sharing.mark] = 3;
      if (down) foe(soon).hp = 0;
    };
    expect([ready(sharing, mark(0, false)), ready(sharing, mark(0, true)), ready(sharing, mark(1, true))]).toEqual([1, 0, 0]);
    // 사람에게 걸린 것은 누구를 쳐도 터진다
    const zeal = (soon: Battle): void => {
      hero(soon, 'warrior').status[spirited.mark] = 3;
      foe(soon).hp = 0;
    };
    expect(ready(spirited, zeal)).toBe(1);
  });

  it('두 사람이 저마다 걸어 두었으면 한 번에 함께 터진다', () => {
    const [ice, zeal] = [LINKS.shatter, LINKS.spirited];
    const by = ice.by.find((id) => zeal.by.includes(id))!;
    const both = (on: boolean): { ev: BattleEvent[]; guess: number; hp: number; b: Battle } => {
      const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: [FRONT] });
      calm(b);
      const w = hero(b, 'warrior');
      if (on) {
        foe(b).status[ice.mark] = 3;
        w.status[zeal.mark] = 3;
      }
      const o = cast(w, by, foe(b));
      return { guess: forecast(b, w, o)!, hp: w.hp, ev: still(b, { warrior: o }), b };
    };
    const [laid, bare] = [both(true), both(false)];
    expect(fired(laid.ev).sort()).toEqual([ice.id, zeal.id].sort());
    const paid = ({ ev, hp }: typeof laid): number => all(ev, 'damage').find((e) => e.kind === 'cost')!.amount / hp;
    expect(near(paid(laid) / paid(bare), zeal.thrift!, 0.01)).toBe(true);
    // 강신이 보태는 힘까지 곱한다
    expect(near(laid.guess / bare.guess, ice.rate! * statusOf(zeal.mark).deals!, 0.01)).toBe(true);
    expect(near(sum(damage(laid.ev, foe(laid.b), 'skill')), laid.guess, 0.08)).toBe(true);
  });

  it('짝이 모두 있어야 이 일행의 연계로 친다', () => {
    for (const l of EACH) {
      const [giver, taker] = l.pair.map((cls, i) => ({ cls, rank: 0 as const, slots: [(i === 0 ? l.from : l.by)[0]!] }));
      expect(linksOf([giver!, taker!], []).map((x) => x.id)).toEqual([l.id]);
      expect(linksOf([giver!], [])).toEqual([]);
      expect(linksOf([taker!], [])).toEqual([]);
    }
  });

  it('승급의 재주로 거는 것도 이 일행의 연계로 친다', () => {
    // 불씨는 불을 쓰는 기술마다 화상을 남기고, 우박은 벼락에 맞은 적을 얼린다
    const mage = (skill: SkillId) => ({ cls: 'mage' as const, rank: 2 as const, slots: [skill] });
    const [judge, quake] = [{ cls: 'taoist' as const, rank: 0 as const, slots: ['judge' as const] }, { cls: 'warrior' as const, rank: 0 as const, slots: ['quake' as const] }];
    const [ember, hail] = [[], [wayFlag('mage', 1)]];
    const ids = (party: Parameters<typeof linksOf>[0], flags: string[]): string[] => linksOf(party, flags).map((l) => l.id);
    expect(ids([mage('fire'), judge], ember)).toEqual(['piling']);
    expect(ids([mage('fire'), judge], hail)).toEqual([]);
    expect(ids([mage('thunder'), judge], ember)).toEqual([]);
    expect(ids([mage('thunder'), quake], hail)).toEqual(['shatter']);
    expect(ids([mage('thunder'), quake], ember)).toEqual([]);
  });

  it('쉬거나 기본 공격을 하면 걸어 둔 것이 그대로 남는다', () => {
    const l = LINKS.shatter;
    const b = duo(l);
    lay(b, l);
    const ev = still(b, { mage: REST, warrior: does({ kind: 'attack', target: foe(b).uid }) });
    expect(fired(ev)).toEqual([]);
    expect(has(foe(b), l.mark)).toBe(true);
  });
});
