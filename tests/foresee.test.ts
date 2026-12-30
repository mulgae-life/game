import { describe, expect, it } from 'vitest';
import { chooseOrders, soften } from '../src/core/ai';
import { incoming, look, sooner } from '../src/core/ai/view';
import { NAMED_MAX, ORB_FULL, forecast, has, linksOn, living, react, readyLinks, resolveRound, slips, startBattle, unitOf } from '../src/core/battle';
import { castCombo } from '../src/core/battle/combos';
import { heroAct } from '../src/core/battle/heroes';
import { flutter, regroup } from '../src/core/battle/foes';
import { dragOut, moveNo } from '../src/core/battle/state';
import { makeHero, planOf } from '../src/core/party';
import { makeRng } from '../src/core/rng';
import { BOSS_IDS, KING_IDS } from '../src/data/mobs';
import { ARTS, CLASSES, CLASS_IDS } from '../src/data/classes';
import { ITEMS, ITEM_IDS } from '../src/data/items';
import { LINKS } from '../src/data/links';
import { COMBOS, SKILLS, STANCE_IDS } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { ArtId, Battle, ClassId, ItemId, KingId, MobId, Order, SkillId, StatusId, Unit } from '../src/core/types';
import { calm, cast, does, foe, foes, hero, hit, near, rule, stage, still, sum, damage } from './kit';

// 뒷사람은 앞사람이 고른 일이 벌어진 뒤를 그려 보고 명령을 고른다. 그린 것이 실제 규칙과 어긋나면 연계와 예상치가 틀린다

const SKILL_IDS = Object.keys(SKILLS) as SkillId[];
const artsOf = (cls: ClassId): ArtId[] => CLASSES[cls].ranks.flat().map((r) => r.art);

/** 네 사람과, 막고 있거나 기를 모으는 적 셋. 적은 쓰러지지 않는다. 명령하는 사람은 때린 만큼 조금 되찾고, 나머지 셋은 저마다 다르게 다치고 지쳤다. 모두 겁을 먹었고 이름에 획이 하나 그어져 있다 */
function scene(cls: ClassId, arts: ArtId[], mobs: MobId[] = ['lostwarrior', 'lostrogue', 'lostmage']): Battle {
  const b = stage({ heroes: CLASS_IDS, mobs });
  calm(b);
  Object.assign(foe(b, 0), { stance: 'guard' });
  Object.assign(foe(b, 1), { charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
  for (const u of living(b, 'ally')) [u.status.fear, u.mem.named] = [3, 1];
  const u = hero(b, cls);
  Object.assign(u, { arts, spd: 1000, leech: 8, hp: Math.round(u.maxHp * 0.6), mp: Math.round(u.maxMp * 0.9) });
  living(b, 'ally').filter((x) => x !== u).forEach((x, i) => Object.assign(x, { hp: Math.round(x.maxHp * [0.3, 0.5, 0.7][i]!), mp: Math.round(x.maxMp * [0.5, 0.3, 0.1][i]!) }));
  return b;
}
const marks = (b: Battle): object => Object.fromEntries(b.units.map((u) => [u.uid, { status: u.status, sting: u.sting, stance: u.side === 'enemy' ? u.stance : null, charging: u.charging !== null, named: u.mem.named, shell: u.mem.shell }]));

/** 명령하기 전의 싸움과, 그린 싸움과, 치른 싸움. make는 그릴 판과 치를 판에서 똑같이 명령을 만든다 */
type Trio = [before: Battle, drawn: Battle, real: Battle];
function both(cls: ClassId, arts: ArtId[], make: (b: Battle, u: Unit) => Order, act: (b: Battle, u: Unit, o: Order) => void = (b, u, o) => heroAct(b, [], u, o.cmd as never), mobs?: MobId[]): Trio {
  const [plan, real] = [scene(cls, arts, mobs), scene(cls, arts, mobs)];
  const next = CLASS_IDS.find((c) => c !== cls)!;
  const drawn = look(plan, hero(plan, next), { [cls]: make(plan, hero(plan, cls)) }).b;
  act(real, hero(real, cls), make(real, hero(real, cls)));
  return [plan, drawn, real];
}

/** 체력이 달라진 만큼. blind는 누가 맞을지 모르는 것이라 적들의 몫을 한데 더한다 */
function shifts(before: Battle, after: Battle, blind: boolean): [string, number][] {
  const list = before.units.map((u): [string, number] => [u.name, unitOf(after, u.uid).hp - u.hp]);
  const mine = living(before, 'ally').length + before.units.filter((u) => u.side === 'ally' && u.hp <= 0).length;
  return blind ? [...list.slice(0, mine), ['적 모두', sum(list.slice(mine).map(([, n]) => n))]] : list;
}

/** 그린 것과 치른 것이 같은지. 피해는 운에 따라 7%까지 달라진다 */
function alike([before, drawn, real]: Trio, name = '', blind = false): void {
  expect(marks(drawn), name).toEqual(marks(real));
  const done = shifts(before, real, blind);
  for (const [i, [who, guess]] of shifts(before, drawn, blind).entries()) {
    const n = done[i]![1];
    expect(Math.abs(guess - n), `${name}: ${who}의 체력이 ${Math.round(guess)} 달라진다고 보았는데 ${n} 달라졌다`).toBeLessThanOrEqual(2 + 0.08 * Math.max(Math.abs(guess), Math.abs(n)));
  }
  const mana = (b: Battle): number[] => b.units.filter((u) => u.side === 'ally').map((u) => u.mp);
  expect(mana(drawn), `${name}: 마력`).toEqual(mana(real));
}

/** 그려 본 싸움과 그 안의 나 */
const lookAt = (b: Battle, u: Unit, given: Record<string, Order>): [Battle, Unit] => {
  const v = look(b, u, given);
  return [v.b, v.me];
};

describe('앞사람의 일을 미리 그린 것', () => {
  // 빨아들인 적은 사라지므로 아래에서 따로 본다
  it.each(SKILL_IDS.filter((id) => !SKILLS[id].feasts).map((id) => [SKILLS[id].name, id] as const))('%s 뒤에 남는 것이 실제와 같다', (_, id) => {
    const { cls, target } = SKILLS[id];
    for (const art of [null, ...artsOf(cls)]) {
      for (const at of [0, 1]) {
        const make = (b: Battle, u: Unit): Order => {
          const mate = b.units.find((x) => x.side === 'ally' && x.cls !== cls)!;
          if (target === 'fallen') mate.hp = 0;
          return cast(u, id, target === 'self' ? u : target === 'ally' || target === 'fallen' ? mate : foe(b, at), 3);
        };
        alike(both(cls, art ? [art] : [], make), `${art ? ARTS[art].name : '재주 없음'}, ${at}번 적`);
      }
    }
  });

  it.each(SKILL_IDS.filter((id) => !SKILLS[id].feasts && (SKILLS[id].blow || SKILLS[id].follows)).map((id) => [SKILLS[id].name, id] as const))('%s: 껍데기가 깎이고, 성을 내고, 숨은 것이 튀어나오는 것까지 그린다', (_, id) => {
    const { cls } = SKILLS[id];
    for (const shell of [1, 2, 3]) {
      for (const at of [0, 1]) {
        const trio = both(cls, [], (b, u) => {
          const [diver, wasp, lion] = foes(b) as [Unit, Unit, Unit];
          diver.mem.shell = shell;
          // 한 대만 맞아도 성을 낼 만큼 다쳐 있다
          Object.assign(wasp, { hp: wasp.maxHp / 2 + 1, row: 0 });
          Object.assign(lion, { status: { under: 2 }, plan: { kind: 'skill', skill: 'pitbite' } });
          return cast(u, id, foe(b, at), 1);
        }, undefined, ['diver', 'wasp', 'antlion']);
        alike(trio, `껍데기 ${shell}겹, ${at}번 적`);
        expect(foe(trio[1], 2).plan, '숨은 적의 다음 일').toEqual(foe(trio[2], 2).plan);
      }
    }
  });

  it('독을 바른 칼로 치면 독이 묻는 것까지 그린다', () => {
    for (const arts of [[], ['contagion']] as ArtId[][]) {
      for (const echo of [false, true]) {
        const ready = (u: Unit): void => void Object.assign(u.status, { venom: 3, ...(echo ? { echo: 3 } : {}) });
        for (const make of [(b: Battle, u: Unit) => (ready(u), hit(foe(b))), (b: Battle, u: Unit) => (ready(u), cast(u, 'backstab', foe(b)))]) {
          const trio = both('rogue', arts, make);
          alike(trio);
          expect(has(foe(trio[2]), 'poison')).toBe(true);
        }
      }
    }
  });

  it.each(Object.values(COMBOS).map((c) => [c.name, c] as const))('%s 뒤에 남는 것이 실제와 같다', (_, c) => {
    const [cls, mate] = c.pair;
    const act = (b: Battle, u: Unit): void => void castCombo(b, [], u, unitOf(b, mate), c.id, foe(b).uid);
    for (const down of [false, true]) {
      const trio = both(cls, [], (b) => {
        b.momentum = 100;
        for (const u of b.units) delete u.status.fear;
        // 짝이 아닌 사람 하나가 쓰러져 있으면 일으키는 것까지 본다
        if (down) living(b, 'ally').find((x) => x.cls !== cls && x.cls !== mate)!.hp = 0;
        return does({ kind: 'combo', combo: c.id, mate, target: foe(b).uid });
      }, act);
      alike(trio, down ? '한 사람이 쓰러져 있을 때' : '', c.blow?.times !== undefined);
    }
  });

  it.each(CLASS_IDS.map((cls) => [CLASSES[cls].name, cls] as const))('%s의 기본 공격 뒤에 남는 것이 실제와 같다', (_, cls) => {
    for (const status of [null, 'double', 'hide', 'echo', 'vamp'] as (StatusId | null)[]) {
      alike(both(cls, [], (b, u) => {
        if (status) u.status[status] = 3;
        u.hp = Math.round(u.maxHp * 0.6);
        return hit(foe(b));
      }), status ? STATUSES[status].name : '걸린 것 없음');
    }
  });

  it.each(ITEM_IDS.map((id) => [ITEMS[id].name, id] as const))('%s 뒤에 남는 것이 실제와 같다', (_, id) => {
    alike(both('warrior', [], (b) => {
      if (ITEMS[id].raise) hero(b, 'mage').hp = 0;
      return does({ kind: 'item', item: id, target: 'mage' });
    }));
  });

  it('산 채로 삼켜진 사람에게는 연계의 회복이 닿지 않는 것까지 그린다', () => {
    alike(both('rogue', [], (b, u) => {
      const prey = hero(b, 'warrior');
      Object.assign(prey, { hp: 1 });
      prey.status.gulped = 3;
      foe(b).status[LINKS.sharing.mark] = 3;
      return cast(u, 'dance', foe(b));
    }), '십시일반');
  });

  it('노리개를 달고 쉬는 사람이 모두를 고치는 것까지 그린다', () => {
    alike(both('warrior', [], (_, u) => {
      u.charm = 'honeypot';
      return does({ kind: 'rest' });
    }), '꿀단지');
  });

  it('터진 연계로 사라질 것과 부적으로 씻길 것은 남기지 않는다', () => {
    for (const l of Object.values(LINKS).filter((x) => x.on === 'foe')) {
      for (const by of l.by) {
        alike(both(l.pair[1], [], (b, u) => {
          Object.assign(foe(b).status, { [l.mark]: 4 });
          if (l.mark === 'poison') foe(b).sting.poison = 100;
          return cast(u, by, foe(b));
        }), `${l.name}, ${SKILLS[by].name}`);
      }
    }
    alike(both('warrior', [], (b) => {
      Object.assign(hero(b, 'mage').status, { curse: 4, burn: 3 });
      hero(b, 'mage').sting.burn = 40;
      return does({ kind: 'item', item: 'talisman', target: hero(b, 'mage').uid });
    }));
  });

  it('합격기에 따라나선 사람이 따로 골라 둔 일은 그리지 않는다', () => {
    const b = scene('taoist', []);
    for (const u of b.units) delete u.status.fear;
    b.momentum = 100;
    const r = hero(b, 'rogue');
    r.slots = ['dance'];
    r.mp = r.maxMp;
    const given = { warrior: does({ kind: 'combo', combo: 'bulwark', mate: 'taoist' }), taoist: cast(hero(b, 'taoist'), 'curse', foe(b)) };
    const v = look(b, r, given);
    expect([has(unitOf(v.b, foe(b).uid), 'curse'), readyLinks(v.b, v.me)]).toEqual([false, []]);
    // 짝으로 데려가지 않으면 그대로 벌어진다
    expect(readyLinks(...lookAt(b, r, { taoist: given.taoist })).map((l) => l.link.id)).toEqual(['sharing']);
    resolveRound(b, { ...given, rogue: does({ kind: 'rest' }), mage: does({ kind: 'rest' }) });
    expect(has(foe(b), 'curse')).toBe(false);
  });

  it('나보다 늦게 움직이는 사람이 거는 것은 아직 없다', () => {
    const b = scene('taoist', []);
    hero(b, 'taoist').spd = 0;
    const seen = look(b, hero(b, 'warrior'), { taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) }).b;
    expect(has(unitOf(seen, foe(b).uid), 'broken')).toBe(false);
    expect(unitOf(seen, foe(b).uid).stance).toBe('guard');
  });

  it('적을 쓰러뜨려 다시 숨은 도적과, 남은 적에게 옮은 독까지 그린다', () => {
    const left = (b: Battle): object => Object.fromEntries(b.units.filter((u) => u.hp > 0).map((u) => [u.uid, { status: u.status, sting: u.sting }]));
    for (const art of ['vanish', 'contagion'] as const) {
      for (const order of [(b: Battle, u: Unit) => cast(u, 'backstab', foe(b)), (b: Battle) => hit(foe(b))]) {
        const [, drawn, real] = both('rogue', [art], (b, u) => {
          Object.assign(foe(b), { hp: 1, status: { poison: 3 }, sting: { poison: 40 } });
          return order(b, u);
        });
        expect(left(drawn), ARTS[art].name).toEqual(left(real));
        expect(art === 'vanish' ? has(hero(real, 'rogue'), 'hide') : has(foe(real, 1), 'poison')).toBe(true);
      }
    }
    // 합격기로 쓰러뜨려도 숨는다
    const b = scene('warrior', []);
    Object.assign(b, { momentum: 100 });
    for (const u of b.units) delete u.status.fear;
    hero(b, 'rogue').arts = ['vanish'];
    foe(b).hp = 1;
    const v = look(b, hero(b, 'mage'), { warrior: does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }) });
    expect([has(hero(v.b, 'rogue'), 'hide'), has(hero(v.b, 'warrior'), 'hide')]).toEqual([true, false]);
  });

  it('한 번 버틴 적과, 가까이서 쓰러뜨려 터진 적과, 포자 주머니가 뿌린 독까지 그린다', () => {
    const spent = (b: Battle): string[][] => b.units.map((u) => u.spent);
    for (const cls of ['warrior', 'rogue', 'mage'] as const) {
      for (const mob of ['roach', 'millipede'] as const) {
        for (const charm of [null, 'sporebag'] as const) {
          for (const near of [true, false]) {
            const trio = both(cls, [], (b, u) => {
              u.charm = charm;
              Object.assign(foe(b), { hp: 3, stance: 'normal' });
              return near ? hit(foe(b)) : cast(u, cls === 'mage' ? 'fire' : cls === 'rogue' ? 'backstab' : 'quake', foe(b));
            }, undefined, [mob, 'lostwarrior', 'lostmage']);
            const name = `${cls}, ${mob}, ${charm ?? '노리개 없음'}, ${near ? '기본 공격' : '기술'}`;
            const [, drawn, real] = trio;
            alike(trio, name);
            expect(spent(drawn), name).toEqual(spent(real));
            // 버틴 적은 1이 남고, 터진 적은 가까이서 친 사람을 다치게 한다
            expect(foe(real).hp, name).toBe(mob === 'roach' ? 1 : 0);
          }
        }
      }
    }
  });

  /** 왕의 반응까지 치른다 */
  const whole = (b: Battle, u: Unit, o: Order): void => {
    u.mem.move = moveNo(o.cmd, o.stance);
    heroAct(b, [], u, o.cmd as never);
    react(b, [], u, o.cmd);
  };
  /** 왕과 맞선 자리를 꾸미고 그린 것과 치른 것을 견준다. 남아 있는지와 모습까지 본다 */
  const against = (king: KingId, mobs: MobId[], cls: ClassId, set: (b: Battle, u: Unit) => Order): Trio => {
    const trio = both(cls, [], (b, u) => {
      b.boss = king;
      return set(b, u);
    }, whole, [king, ...mobs]);
    alike(trio, `${king}, ${cls}`);
    const looks = (b: Battle): object[] => b.units.map((u) => ({ uid: u.uid, gone: u.gone, form: u.form }));
    expect(looks(trio[1]), king).toEqual(looks(trio[2]));
    return trio;
  };

  describe('여우굴 둘레의 성질과 왕', () => {
    /** 저마다의 기본 공격, 하나를 치는 기술, 모두를 치는 기술 */
    const ways: [ClassId, (u: Unit, to: Unit) => Order][] = [
      ...CLASS_IDS.map((cls): [ClassId, (u: Unit, to: Unit) => Order] => [cls, (_, to) => hit(to)]),
      ...(['skysplit', 'double', 'quake', 'backstab', 'hide', 'venom', 'fire', 'shock', 'thunder', 'ember', 'curse', 'judge'] as const).map((id): [ClassId, (u: Unit, to: Unit) => Order] => [SKILLS[id].cls, (u, to) => cast(u, id, to)]),
    ];

    it('날쌘 적이 첫 한 대를 피하고 숨이 차는 것까지 그린다', () => {
      for (const [cls, order] of ways) {
        for (const status of [null, 'echo', 'double', 'venom'] as const) {
          const trio = both(cls, [], (b, u) => {
            if (status) u.status[status] = 3;
            return order(u, foe(b));
          }, undefined, ['roe', 'lostrogue', 'lostmage']);
          const name = `${cls}, ${JSON.stringify(order(hero(trio[0], cls), foe(trio[0])).cmd)}, ${status ?? '걸린 것 없음'}`;
          alike(trio, name);
          expect(slips(trio[1], foe(trio[1])), name).toBe(slips(trio[2], foe(trio[2])));
        }
      }
    });

    it('가시에 찔리고 옻이 오르는 것까지 그린다', () => {
      for (const mob of ['burr', 'nettle'] as const) {
        for (const [cls, order] of ways) {
          for (const vajra of [false, true]) {
            const trio = both(cls, [], (b, u) => {
              if (vajra) u.status.vajra = 2;
              foe(b).stance = 'normal';
              return order(u, foe(b));
            }, undefined, [mob, 'lostrogue', 'lostmage']);
            alike(trio, `${mob}, ${cls}, ${JSON.stringify(order(hero(trio[0], cls), foe(trio[0])).cmd)}, ${vajra ? '금강불괴' : '맨몸'}`);
          }
        }
      }
    });

    it('산삼 잎을 건드리면 왕이 끌려 나오거나 옻이 오르는 것까지 그린다', () => {
      for (const cls of ['warrior', 'mage'] as const) {
        for (const real of [true, false]) {
          const [, , after] = against('oldginseng', ['sprout', 'sprout', 'sprout'], cls, (b, u) => {
            const [king, ...leaves] = foes(b) as [Unit, ...Unit[]];
            Object.assign(king, { form: 1, status: { under: 3 }, mem: { mark: king.hp } });
            for (const x of leaves) Object.assign(x, { hp: 100, maxHp: 100 });
            leaves[real ? 0 : 1]!.mem.real = 1;
            return cls === 'mage' ? cast(u, 'fire', leaves[0]!) : hit(leaves[0]!);
          });
          expect([has(foe(after), 'under'), has(hero(after, cls), 'curse')]).toEqual(real ? [false, false] : [true, true]);
        }
      }
    });

    it('실뭉치를 깨뜨리면 감긴 사람이 풀려나는 것까지 그린다', () => {
      for (const hp of [1, 1_000_000]) {
        const [, , after] = against('weaver', ['bobbin'], 'warrior', (b) => {
          hero(b, 'mage').status.wrapped = 3;
          Object.assign(foe(b, 1), { hp, charging: null });
          return hit(foe(b, 1));
        });
        expect(has(hero(after, 'mage'), 'wrapped')).toBe(hp > 1);
      }
    });

    it('형제가 뻗는 것과, 마지막 하나를 쓰러뜨리면 함께 지는 것까지 그린다', () => {
      const ready = (b: Battle): [Unit, Unit, Unit] => {
        const [king, second, third] = foes(b) as [Unit, Unit, Unit];
        Object.assign(king, { form: 1, mem: {}, stance: 'normal' });
        Object.assign(second, { hp: 30, charging: null });
        return [king, second, third];
      };
      const [, one] = against('nutbros', ['nut2', 'nut3'], 'warrior', (b) => hit(ready(b)[1]));
      expect(foes(one).map((u) => has(u, 'sprawled'))).toEqual([false, true, false]);
      const [, drawn, after] = both('warrior', [], (b) => {
        const [king, second, third] = ready(b);
        for (const x of [king, third]) Object.assign(x, { hp: 1, status: { sprawled: 2 } });
        return hit(second);
      }, whole, ['nutbros', 'nut2', 'nut3']);
      expect([drawn, after].map((b) => living(b, 'enemy').length)).toEqual([0, 0]);
    });

    it('꽃가지와 산삼 뿌리가 곁의 사람까지 낫게 하는 것을 그린다', () => {
      alike(both('taoist', [], (b, u) => ((u.charm = 'blossom'), cast(u, 'heal', hero(b, 'mage')))), '꽃가지');
      alike(both('warrior', [], (b, u) => {
        u.charm = 'oldroot';
        hero(b, 'mage').hp = 0;
        return does({ kind: 'item', item: 'ginseng', target: 'mage' });
      }), '산삼 뿌리');
    });
  });

  describe('반달 고개 둘레의 성질과 왕', () => {
    it('되풀이한 수가 읽혀 되받아 맞는 것까지 그린다', () => {
      for (const [cls, order] of [['warrior', (_: Unit, to: Unit) => hit(to)], ['mage', (u: Unit, to: Unit) => cast(u, 'fire', to)]] as const) {
        for (const again of [true, false]) {
          const [before, , after] = against('mantisking', ['lostrogue'], cls, (b, u) => {
            const o = order(u, foe(b));
            u.mem.last = again ? moveNo(o.cmd, o.stance) : 0;
            Object.assign(foe(b), { atk: 60, stance: 'normal' });
            return o;
          });
          expect(hero(after, cls).hp < hero(before, cls).hp, `${cls}, ${again}`).toBe(again);
        }
      }
    });

    it('맞은 날다람쥐가 줄을 옮기는 것까지 그린다', () => {
      const [before, drawn, real] = both('mage', [], (b, u) => cast(u, 'fire', foe(b)), (b, u, o) => {
        whole(b, u, o);
        regroup(b, []);
      }, ['flyingsq', 'lostrogue', 'lostmage']);
      const lines = (b: Battle): number[] => foes(b).map((x) => x.row);
      expect(lines(drawn)).toEqual(lines(real));
      expect(lines(real)).not.toEqual(lines(before));
    });

    it('맨 앞의 땃쥐가 물기 전에 쓰러지면 뒤의 것이 물지 못하는 것까지 그린다', () => {
      for (const early of [true, false]) {
        const b = stage({ heroes: ['mage', 'warrior'], mobs: ['shrew', 'shrew', 'shrew'] });
        const [head, ...rest] = foes(b) as [Unit, ...Unit[]];
        const m = hero(b, 'mage');
        head.hp = 1;
        for (const x of foes(b)) x.spd = 500;
        m.spd = early ? 5_000 : 1;
        const v = look(b, hero(b, 'warrior'), { mage: cast(m, 'fire', head) });
        expect(rest.map((x) => unitOf(v.b, x.uid).plan?.kind), `${early}`).toEqual(rest.map(() => (early ? 'idle' : 'attack')));
        const ev = resolveRound(b, { mage: cast(m, 'fire', head), warrior: does({ kind: 'rest' }) });
        expect(ev.filter((e) => e.t === 'trip')).toHaveLength(early ? rest.length : 0);
      }
    });
  });

  describe('달 없는 절 둘레의 성질과 왕', () => {
    /** 그린 싸움과 치른 싸움에서 왕이 적어 둔 것 */
    const notes = ([, drawn, real]: Trio, keys: string[]): number[][] => [drawn, real].map((b) => keys.map((k) => Math.round(foe(b).mem[k] ?? 0)));
    /** 운에 따라 달라지는 피해를 빼고 견준다 */
    const same = (trio: Trio, keys: string[], slack = 0): void => {
      const [guess, done] = notes(trio, keys) as [number[], number[]];
      for (const [i, k] of keys.entries()) expect(Math.abs(guess[i]! - done[i]!), `${k}: ${guess[i]}, ${done[i]}`).toBeLessThanOrEqual(slack * done[i]!);
    };

    it('매달린 적이 떨어지는 것과, 빈대 때문에 덜 낫는 것과, 액막이가 대신 받는 것까지 그린다', () => {
      const hung = both('mage', [], (b, u) => cast(u, 'fire', foe(b)), undefined, ['gecko', 'lostrogue', 'lostmage']);
      alike(hung, '도마뱀붙이');
      expect(hung.map((b) => foe(b).form)).toEqual([0, 1, 1]);
      alike(both('taoist', [], (b, u) => {
        // 빈대가 없었으면 넘칠 만큼 고친다
        Object.assign(hero(b, 'mage'), { hp: 1 }).status.mites = 3;
        return cast(u, 'heal', hero(b, 'mage'));
      }), '빈대');
      for (const [cls, id] of [['taoist', 'curse'], ['mage', 'ember'], ['rogue', 'venom']] as const) {
        const trio = both(cls, [], (b, u) => cast(u, id, foe(b, 1)), undefined, ['driedfish', 'lostrogue', 'lostmage']);
        alike(trio, SKILLS[id].name);
        expect(Object.keys(foe(trio[2]).status), SKILLS[id].name).toHaveLength(1);
      }
    });

    it('목어를 두드려 마력을 얻는 것과, 쓰러뜨린 적에게 걸 것은 액막이가 받지 않는 것까지 그린다', () => {
      for (const [cls, id] of [['mage', 'thunder'], ['warrior', 'double'], ['rogue', null]] as const) {
        alike(both(cls, [], (b, u) => (id ? cast(u, id, foe(b)) : hit(foe(b))), undefined, ['woodfish', 'lostrogue', 'woodfish']), `${cls}, ${id}`);
      }
      for (const id of ['judge', 'frost'] as const) {
        const trio = both(SKILLS[id].cls, [], (b, u) => {
          Object.assign(foe(b, 1), { hp: 3, charging: null, plan: { kind: 'idle' } });
          return cast(u, id, foe(b, 1));
        }, undefined, ['driedfish', 'lostrogue', 'lostmage']);
        alike(trio, SKILLS[id].name);
        expect([foe(trio[2], 1).hp, Object.keys(foe(trio[2]).status)], SKILLS[id].name).toEqual([0, []]);
      }
    });

    it('합격기는 모두를 때린 뒤에 남길 것을 남긴다. 먼저 쓰러진 액막이는 대신 받지 못하고, 쇠약해지기 전에 맞는다', () => {
      for (const [id, cls, mate] of [['flamesword', 'warrior', 'mage'], ['stormcall', 'mage', 'taoist']] as const) {
        for (const hp of [3, 1_000_000]) {
          const trio = both(cls, [], (b) => {
            b.momentum = 100;
            for (const f of foes(b)) Object.assign(f, { charging: null, plan: { kind: 'idle' } });
            foe(b, 1).hp = hp;
            return does({ kind: 'combo', combo: id, mate });
          }, (b, u) => void castCombo(b, [], u, hero(b, mate), id), ['lostrogue', 'driedfish', 'lostmage']);
          alike(trio, `${COMBOS[id].name}, ${hp}`);
          // 먼저 맞은 적의 것까지 액막이가 받고 나서 맞으면, 쓰러지는 액막이에게 걸리고 더 아프게 맞는다
          expect(foes(trio[2]).map((f) => f.hp > 0 && (has(f, 'burn') || has(f, 'curse'))), `${id}, ${hp}`).toEqual(hp === 3 ? [true, false, true] : [false, true, false]);
        }
      }
    });

    it('등불이 붙든 적은 제 불씨를 쓰지 않고, 스스로 지는 불나방은 등불도 붙들지 못하는 것까지 그린다', () => {
      const [, drawn, real] = both('mage', [], (b, u) => {
        foe(b).hp = 3;
        return cast(u, 'thunder', foe(b));
      }, undefined, ['charstump', 'lostrogue', 'lotuslamp']);
      expect([drawn, real].map((b) => [foe(b).hp, foe(b).spent])).toEqual([[1, []], [1, []]]);
      const moth = both('mage', [], (b, u) => cast(u, 'fire', foe(b, 1)), (b, u, o) => {
        heroAct(b, [], u, o.cmd as never);
        flutter(b, [], u);
      }, ['firemoth', 'lostrogue', 'lotuslamp']);
      alike(moth);
      expect(moth.map((b) => foe(b).hp > 0)).toEqual([true, false, false]);
    });

    it('불을 본 불나방이 몸을 던지고 지는 것까지 그린다', () => {
      for (const id of ['fire', 'frost'] as const) {
        const trio = both('mage', [], (b, u) => cast(u, id, foe(b, 1)), (b, u, o) => {
          heroAct(b, [], u, o.cmd as never);
          if (id === 'fire') flutter(b, [], u);
        }, ['firemoth', 'lostrogue', 'lostmage']);
        alike(trio, SKILLS[id].name);
        expect(living(trio[2], 'enemy')).toHaveLength(id === 'fire' ? 2 : 3);
      }
    });

    it('붉은 실을 단 사람이 얻은 것을 가장 약해진 동료도 얻는 것까지 그린다', () => {
      const trio = both('taoist', [], (b, u) => {
        hero(b, 'warrior').charm = 'redstring';
        return cast(u, 'might', hero(b, 'warrior'));
      });
      alike(trio);
      expect(living(trio[2], 'ally').filter((u) => has(u, 'might'))).toHaveLength(2);
    });

    it('맞은 것이 배에 차는 것과, 다 차서 터지는 것까지 그린다', () => {
      for (const share of [0, 1]) {
        const trio = against('beamtoad', ['lostrogue'], 'warrior', (b) => {
          Object.assign(foe(b), { mem: { gauge: 0, surge: 1, struck: foe(b).maxHp * rule('beamtoad', 'hoard').holds * share } });
          return hit(foe(b));
        });
        same(trio, ['struck'], 0.08);
        expect(has(foe(trio[2]), 'broken')).toBe(share === 1);
      }
    });

    it('묶인 둘이 함께 때려 실이 끊기는 것까지 그린다. 합격기도 함께 때린 것이다', () => {
      const bind = (b: Battle): Unit => {
        const king = foe(b);
        for (const cls of ['warrior', 'mage'] as const) Object.assign(hero(b, cls), { status: { tied: 3 }, mem: { knot: hero(b, cls).hp } });
        king.mem.knots = 1;
        return king;
      };
      for (const mate of [true, false]) {
        const [, , real] = against('silklady', ['lostrogue'], 'warrior', (b) => {
          const king = bind(b);
          if (mate) b.landed = [{ by: 'mage', to: king.uid, bonus: false }];
          return hit(king);
        });
        expect(has(foe(real), 'broken'), `${mate}`).toBe(mate);
      }
      const [, drawn, real] = both('warrior', [], (b) => {
        Object.assign(b, { boss: 'silklady', momentum: 100 });
        bind(b);
        return does({ kind: 'combo', combo: 'flamesword', mate: 'mage' });
      }, (b, u, o) => {
        castCombo(b, [], u, hero(b, 'mage'), 'flamesword');
        react(b, [], u, o.cmd);
      }, ['silklady', 'lostrogue']);
      expect([drawn, real].map((b) => has(foe(b), 'broken'))).toEqual([true, true]);
    });

    it('때린 사람에게 저주가 옮는 것과, 어느 줄이 때렸는지까지 그린다', () => {
      const curse = against('cursetiger', ['lostrogue'], 'warrior', (b) => hit(foe(b)));
      same(curse, ['gauge']);
      expect([has(hero(curse[1], 'warrior'), 'hexed'), foe(curse[2]).mem.gauge]).toEqual([true, rule('cursetiger', 'hex').layers - 1]);
      for (const friend of [0, 1]) {
        const side = against('batlord', ['lostrogue'], 'warrior', (b) => {
          Object.assign(foe(b), { form: 1 - friend, mem: { gauge: 0, favor: 0.5, friend, fore: 0, rear: 0 } });
          return hit(foe(b));
        });
        same(side, ['fore', 'rear'], 0.08);
        expect(foe(side[2]).mem.fore).toBeGreaterThan(0);
      }
    });
  });

  it('먼저 움직일 수 있는 적은 도적이 다시 숨기 전에 때린다', () => {
    const aimed = (spd: number): number => {
      const b = stage({ heroes: ['rogue', 'taoist'], mobs: ['lostwarrior', 'lostrogue'] });
      calm(b);
      Object.assign(hero(b, 'rogue'), { arts: ['vanish'], spd: 1000 });
      foe(b).hp = 1;
      Object.assign(foe(b, 1), { spd, atk: 50, plan: { kind: 'attack', target: 'rogue' }, tell: { text: '노린다', tone: 'warn', target: 'rogue' } });
      return incoming(look(b, hero(b, 'taoist'), { rogue: hit(foe(b)) }), 'rogue');
    };
    expect(aimed(1)).toBe(0);
    expect(aimed(5000)).toBeGreaterThan(0);
  });

  it('분신의 첫 칼에 묻은 독도, 둘째 칼에 쓰러진 적에게서 옮는다', () => {
    for (const order of [(b: Battle, u: Unit) => cast(u, 'backstab', foe(b)), (b: Battle) => hit(foe(b))]) {
      const [, drawn, real] = both('rogue', ['contagion'], (b, u) => {
        Object.assign(u.status, { venom: 3, echo: 3 });
        const o = order(b, u);
        foe(b).hp = Math.round(forecast(b, u, o)! * 0.8);
        return o;
      });
      expect(foe(real).hp).toBe(0);
      expect([1, 2].map((i) => foe(drawn, i).sting)).toEqual([1, 2].map((i) => foe(real, i).sting));
      expect(has(foe(real, 1), 'poison')).toBe(true);
    }
  });

  it('분신의 둘째 칼은 이미 쓰러진 적에게서 체력을 되찾지 않는다', () => {
    const [before, drawn, real] = both('rogue', [], (b, u) => {
      u.status.echo = 3;
      const o = cast(u, 'backstab', foe(b));
      foe(b).hp = Math.round(forecast(b, u, o)! * 0.4);
      return o;
    });
    const gained = (b: Battle): number => hero(b, 'rogue').hp - hero(before, 'rogue').hp;
    expect(gained(real)).toBeGreaterThan(0);
    expect(near(gained(drawn), gained(real))).toBe(true);
  });

  it('분신의 둘째 칼도 십시일반을 터뜨려 그때 가장 다친 사람을 고친다. 첫 칼에 쓰러졌으면 터지지 않는다', () => {
    const mates = CLASS_IDS.filter((c) => c !== 'rogue');
    for (const [share, healed] of [[100, ['warrior', 'taoist']], [0.4, ['taoist']]] as const) {
      const [before, drawn, real] = both('rogue', [], (b, u) => {
        u.status.echo = 3;
        foe(b).status.curse = 4;
        // 전사보다 조금 더 다쳤다. 첫 칼에 나으면 전사가 가장 다친 사람이 된다
        hero(b, 'taoist').hp = Math.round(hero(b, 'taoist').maxHp * 0.29);
        const o = cast(u, 'dance', foe(b));
        foe(b).hp = Math.round(forecast(b, u, o)! * share);
        return o;
      });
      expect(mates.filter((c) => hero(real, c).hp > hero(before, c).hp)).toEqual(healed);
      for (const c of mates) expect(near(hero(drawn, c).hp, hero(real, c).hp, 0.08), `${share}배, ${CLASSES[c].name}: ${hero(drawn, c).hp}로 보았는데 ${hero(real, c).hp}`).toBe(true);
    }
  });

  it('적이 먼저 움직일 수 있으면, 씻어 주기로 한 사람도 끌려 나온 자리에서 맞는다', () => {
    const aimed = (cls: ClassId, spd: number, order: (u: Unit) => Order): number => {
      const b = stage({ heroes: ['warrior', 'taoist', 'mage'], mobs: ['lostwarrior'] });
      calm(b);
      dragOut(b, [], hero(b, 'mage'), 3);
      Object.assign(foe(b), { spd: 500, atk: 50, plan: { kind: 'attack' } });
      hero(b, cls).spd = spd;
      return incoming(look(b, hero(b, 'mage'), { [cls]: order(hero(b, cls)) }), 'mage');
    };
    for (const [cls, order] of [
      ['taoist', (u: Unit) => cast(u, 'purify')],
      ['warrior', () => does({ kind: 'item', item: 'talisman', target: 'mage' })],
    ] as const) {
      expect(aimed(cls, 5000, order)).toBe(0);
      expect(aimed(cls, 1, order)).toBeGreaterThan(0);
    }
  });

  it('먼저 움직일 수 있는 적에는, 앞사람이 쓰러뜨리기로 한 적도 든다. 마비된 적은 들지 않는다', () => {
    /** 도적이 첫째 적을 치고 도사가 씻어 주기로 했을 때, 끌려 나온 주술사와 다시 숨을 도적이 맞을 피해 */
    const aimed = (quick: Partial<Unit>, slow: Partial<Unit>): number[] => {
      const b = stage({ heroes: CLASS_IDS, mobs: ['lostrogue', 'lostwarrior'] });
      calm(b);
      dragOut(b, [], hero(b, 'mage'), 3);
      hero(b, 'rogue').arts = ['vanish'];
      Object.assign(foe(b, 0), { spd: 5000, ...quick });
      Object.assign(foe(b, 1), { spd: 1, ...slow });
      const v = look(b, hero(b, 'warrior'), { rogue: hit(foe(b)), taoist: cast(hero(b, 'taoist'), 'purify') });
      return [incoming(v, 'mage'), incoming(v, 'rogue')];
    };
    const strikes = { atk: 50, plan: { kind: 'attack' } } as const;
    const stun = { status: { stun: 2 } };
    for (const n of aimed({ hp: 1, ...strikes }, {})) expect(n).toBeGreaterThan(0);
    expect(aimed({ hp: 1, ...stun }, strikes)).toEqual([0, 0]);
    expect(aimed(stun, strikes)[0]).toBe(0);
  });

  it('나보다 늦게 움직이는 사람에게 받을 체력과 마력은 내 차례에 아직 없다. 턴을 버틸 몸에는 넣는다', () => {
    const full = (u: Unit): number => u.hp + u.mp;
    /** 내 차례에 늘어 있는 몫과, 턴이 끝날 때까지 느는 몫 */
    const gains = (spd: number, give: (t: Unit, w: Unit) => Order): number[] => {
      const b = scene('taoist', []);
      const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
      t.spd = spd;
      const v = look(b, w, { taoist: give(t, w) });
      return [v.me, hero(v.b, 'warrior')].map((u) => full(u) - full(w));
    };
    const item = (id: ItemId) => (): Order => does({ kind: 'item', item: id, target: 'warrior' });
    for (const give of [(t: Unit, w: Unit) => cast(t, 'heal', w), item('meat'), item('wine')]) {
      const [now, end] = gains(5000, give);
      expect(now).toBeGreaterThan(0);
      expect(end).toBe(now);
      expect(gains(1, give)).toEqual([0, end]);
    }
  });

  it('늦게 씻어 줄 것은 내 차례의 나에게만 아직 없다', () => {
    const b = scene('taoist', []);
    hero(b, 'taoist').spd = 1;
    const v = look(b, hero(b, 'warrior'), { taoist: does({ kind: 'item', item: 'talisman', target: 'warrior' }) });
    expect([has(v.me, 'fear'), has(hero(v.b, 'warrior'), 'fear')]).toEqual([true, false]);
  });

  it('쓰기로 한 물건은 가방에서 뺀다. 합격기에 따라나선 사람의 것은 빼지 않는다', () => {
    const b = scene('warrior', []);
    for (const u of b.units) delete u.status.fear;
    b.momentum = 100;
    const given = { warrior: does({ kind: 'item', item: 'talisman', target: 'mage' }) };
    const left = (more: Record<string, Order> = {}): number => look(b, hero(b, 'taoist'), { ...given, ...more }).b.bag.talisman;
    expect([left(), left({ rogue: does({ kind: 'combo', combo: 'cross', mate: 'warrior', target: foe(b).uid }) }), b.bag.talisman]).toEqual([0, 1, 1]);
  });

  it('산삼을 받을 사람이 먼저 일어났으면 다른 쓰러진 사람에게 쓴다', () => {
    const b = scene('taoist', []);
    const down: ClassId[] = ['rogue', 'mage'];
    for (const c of down) hero(b, c).hp = 0;
    const given = { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'rogue')), warrior: does({ kind: 'item', item: 'ginseng', target: 'rogue' }) };
    const drawn = look(b, hero(b, 'mage'), given).b;
    still(b, given);
    for (const x of [drawn, b]) expect([...down.map((c) => hero(x, c).hp > 0), x.bag.ginseng]).toEqual([true, true, 0]);
  });

  it('앞사람들의 일은 적힌 차례가 아니라 움직이는 차례대로 그린다', () => {
    const b = scene('rogue', []);
    const [w, t, r] = [hero(b, 'warrior'), hero(b, 'taoist'), hero(b, 'rogue')];
    // 전사가 먼저 체력을 걸어 치고, 도사가 뒤에 고치고, 도적은 맨 나중이다
    Object.assign(w, { spd: 900, hp: Math.round(w.maxHp * 0.3) });
    Object.assign(t, { spd: 600, mp: t.maxMp });
    r.spd = 1;
    const [strike, mend] = [cast(w, 'taegeuk', foe(b)), cast(t, 'heal', w)];
    const [one, two] = [look(b, r, { warrior: strike, taoist: mend }), look(b, r, { taoist: mend, warrior: strike })];
    for (const key of ['turn', 'b'] as const) expect(two[key].units.map((u) => u.hp)).toEqual(one[key].units.map((u) => u.hp));
  });

  it('빨아들이기로 한 적은 남지 않은 것으로 보고, 도적은 그만큼 체력이 분다', () => {
    const b = scene('rogue', []);
    foe(b).hp = 1000;
    hero(b, 'rogue').hp = 50;
    const drain = cast(hero(b, 'rogue'), 'drain', foe(b));
    const v = look(b, hero(b, 'warrior'), { rogue: drain });
    expect(v.foes.map((f) => f.uid)).toEqual(foes(b).slice(1).map((f) => f.uid));
    expect(v.onTurn.get(foe(b).uid)).toBe(0);
    heroAct(b, [], hero(b, 'rogue'), drain.cmd as never);
    expect(hero(b, 'rogue').hp).toBeGreaterThan(50);
    expect(hero(v.b, 'rogue').hp).toBe(hero(b, 'rogue').hp);
  });

  it('한 번 버틴 적에게서는 체력을 빨아들이지 못하는 것까지 그린다', () => {
    const [, drawn, real] = both('rogue', [], (b, u) => (Object.assign(foe(b), { hp: 1000 }), Object.assign(u, { hp: 50, leech: 0 }), cast(u, 'drain', foe(b))), undefined, ['lizard', 'lostrogue', 'lostmage']);
    expect([foe(real).hp, hero(real, 'rogue').hp]).toEqual([1, 50]);
    expect([foe(drawn).hp, hero(drawn, 'rogue').hp]).toEqual([1, 50]);
  });

  it('버틴 적에게서 나눠 받을 것과, 솔방울에 휩쓸려 쓰러진 적에게서 되찾을 것을 부풀리지 않는다', () => {
    const [held, drawn, real] = both('rogue', [], (b, u) => (Object.assign(foe(b), { hp: 3 }), Object.assign(foe(b).status, { curse: 3 }), cast(u, 'dance', foe(b))), undefined, ['roach', 'lostrogue', 'lostmage']);
    const healed = (b: Battle): number => sum(living(b, 'ally').map((u) => u.hp)) - sum(living(held, 'ally').map((u) => u.hp));
    expect(foe(real).hp).toBe(1);
    expect(Math.abs(healed(drawn) - healed(real))).toBeLessThan(2);
    const combo = both('warrior', [], (b) => (Object.assign(b, { momentum: 100 }), foes(b).slice(0, 2).forEach((f) => (f.hp = 3)), does({ kind: 'combo', combo: 'flamesword', mate: 'mage', target: foe(b).uid })), (b, u) => castCombo(b, [], u, hero(b, 'mage'), 'flamesword', foe(b).uid), ['pinecone', 'pinecat', 'lostmage']);
    const [mine, theirs] = combo.slice(1).map((b) => hero(b, 'warrior').hp - hero(combo[0], 'warrior').hp) as [number, number];
    expect(theirs).toBeGreaterThan(0);
    expect(near(mine, theirs, 0.08), `${mine}로 보았는데 ${theirs}`).toBe(true);
  });
});

it('앞사람이 마력을 채워 못 나가게 된 운기는 기본 공격으로 본다. 실제와 같다', () => {
  for (const id of ['heal', 'might'] as const) for (const stance of ['normal', 'counter'] as const) {
    const make = (): { b: Battle; orders: Record<string, Order> } => {
      const b = stage({ heroes: ['taoist', 'mage', 'warrior'], mobs: ['lostwarrior'], level: 23 });
      calm(b);
      const m = hero(b, 'mage');
      m.mp = Math.round(m.maxMp * 0.8);
      return { b, orders: { taoist: { ...cast(hero(b, 'taoist'), id, m), stance: 'first' }, mage: { ...cast(m, 'mana', foe(b)), stance } } };
    };
    const [seen, real] = [make(), make()];
    const v = look(seen.b, hero(seen.b, 'warrior'), seen.orders, does({ kind: 'rest' }, 'counter'));
    resolveRound(real.b, { ...real.orders, warrior: does({ kind: 'rest' }, 'counter') });
    const [guess, truth] = [unitOf(v.b, 'mage'), unitOf(real.b, 'mage')];
    expect([guess.hp, has(guess, 'might')], `${id} ${stance}`).toEqual([guess.maxHp, id === 'might']);
    expect([truth.hp, has(truth, 'might')], `${id} ${stance}`).toEqual([truth.maxHp, id === 'might']);
    const [a, z] = [foe(v.b), foe(real.b)].map((f) => f.maxHp - f.hp) as [number, number];
    expect(Math.abs(a - z), `${id} ${stance} 예상 ${a}, 실제 ${z}`).toBeLessThanOrEqual(z * 0.2);
  }
});

it('뒷줄을 겨눈 운기가 못 나가면 앞줄에 하나뿐인 적을 치는 것으로 본다', () => {
  const b = stage({ heroes: ['taoist', 'mage', 'warrior'], mobs: ['lostwarrior', 'lostmage'], level: 23 });
  calm(b);
  const m = hero(b, 'mage');
  m.mp = Math.round(m.maxMp * 0.8);
  const [front, back] = [foe(b, 0), foe(b, 1)];
  expect([front.row, back.row]).toEqual([0, 1]);
  const orders = { taoist: { ...cast(hero(b, 'taoist'), 'heal', m), stance: 'first' as const }, mage: cast(m, 'mana', back) };
  const lost = (x: Battle): boolean[] => foes(x).map((f) => f.hp < f.maxHp);
  expect(lost(look(b, hero(b, 'warrior'), orders).b)).toEqual([true, false]);
  resolveRound(b, { ...orders, warrior: does({ kind: 'rest' }) });
  expect(lost(b)).toEqual([true, false]);
});

it('이번 턴에 쓴 기술은 쉬는 것으로 본다', () => {
  const b = stage({ heroes: ['mage', 'taoist'], mobs: ['lostwarrior'], level: 23 });
  calm(b);
  const v = look(b, hero(b, 'taoist'), { mage: { ...cast(hero(b, 'mage'), 'hell', foe(b)), stance: 'first' } });
  resolveRound(b, { mage: { ...cast(hero(b, 'mage'), 'hell', foe(b)), stance: 'first' }, taoist: does({ kind: 'rest' }) });
  // 실제의 싸움은 턴이 끝나며 한 턴이 줄었다
  expect(unitOf(v.b, 'mage').cooldown.hell).toBe(hero(b, 'mage').cooldown.hell! + 1);
});

describe('내가 하려는 일에 따라 달라지는 차례', () => {
  /** 도사의 강신이 전사에게 닿은 뒤에 이 명령이 나가는지와, 그 명령의 예상 피해가 실제와 같은지 */
  const strike = (gap: number, order: (b: Battle) => Order): [lifted: boolean, right: boolean] => {
    const b = stage({ heroes: ['taoist', 'warrior', 'rogue'], mobs: ['lostwarrior'] });
    calm(b);
    // 첫 턴에 먼저 움직이는 재주와 섞이지 않게 한다
    Object.assign(b, { round: 3, momentum: 100 });
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    [t.spd, w.spd] = [200, 200 - gap];
    const given = { taoist: cast(t, 'might', w) };
    const o = order(b);
    const v = look(b, w, given, o);
    return [has(v.me, 'might'), near(forecast(v.turn, v.me, o)!, sum(damage(still(b, { ...given, warrior: o }), foe(b))), 0.08)];
  };

  it.each(STANCE_IDS)('%s 자세로 나설 때 앞사람의 강신이 닿아 있는지가 실제와 같다', (stance) => {
    const pierce = (b: Battle): Order => cast(hero(b, 'warrior'), 'pierce', foe(b), 1, stance);
    const [ahead, behind] = [stance !== 'first', stance === 'guard' || stance === 'counter'];
    expect([strike(100, pierce), strike(-100, pierce)]).toEqual([[ahead, true], [behind, true]]);
  });

  it('합격기는 앞사람의 강신보다 먼저 나간다', () => {
    expect(strike(100, (b) => does({ kind: 'combo', combo: 'cross', mate: 'rogue', target: foe(b).uid }))).toEqual([false, true]);
  });

  it('먼저 거는 기술은 앞사람의 쇠약부보다 먼저 나간다', () => {
    const b = stage({ heroes: ['taoist', 'rogue'], mobs: ['lostwarrior'] });
    calm(b);
    const [t, r] = [hero(b, 'taoist'), hero(b, 'rogue')];
    t.spd = 1000;
    const cursed = (o: Order): boolean => has(foe(look(b, r, { taoist: cast(t, 'curse', foe(b)) }, o).turn), 'curse');
    expect([cursed(hit(foe(b))), cursed(cast(r, 'hide', foe(b)))]).toEqual([true, false]);
  });
});

describe('고르는 동안의 싸움', () => {
  it.each([...BOSS_IDS, ...KING_IDS])('%s: 명령을 고르기만 해서는 아무것도 달라지지 않는다', (boss) => {
    for (const build of [0, 1, 2]) {
      const heroes = CLASS_IDS.map((c) => ({ ...makeHero(c, c === 'warrior' ? 'me' : c, 24), slots: planOf(c, 24, build) }));
      const b = startBattle({ rng: makeRng(11 + build), floor: 'void1', heroes, mobs: [boss], boss, bag: { meat: 5, wine: 5, ginseng: 3, talisman: 3, acorn: 0 }, helpers: 10 });
      for (let turn = 0; turn < 24 && !b.over; turn++) {
        const before = JSON.stringify(b);
        const team = living(b, 'ally');
        const orders = chooseOrders(b, team, {}, team[0]);
        expect(JSON.stringify(b)).toBe(before);
        resolveRound(b, orders);
      }
    }
  });

  it('정화를 고르고 다음 사람의 창을 열어도 명부의 획은 그대로다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['reaper'], boss: 'reaper' });
    for (const u of b.units) if (u.side === 'ally') u.mem.named = NAMED_MAX - 1;
    const wash = cast(hero(b, 'taoist'), 'purify', undefined, 1, 'first');
    hero(b, 'taoist').spd = 1000;
    look(b, hero(b, 'warrior'), { taoist: wash });
    chooseOrders(b, living(b, 'ally').filter((u) => u.cls !== 'taoist'), { taoist: wash });
    expect(living(b, 'ally').map((u) => u.mem.named)).toEqual(CLASS_IDS.map(() => NAMED_MAX - 1));
  });

  it('뒤를 잡힌 적은 첫 턴에 아무도 때리지 않으므로 막지 않는다', () => {
    for (let seed = 1; seed <= 20; seed++) {
      const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot', 'egg', 'onefoot'], seed, more: { ambush: true } });
      expect(living(b, 'ally').map((u) => incoming(look(b, u, {}), u.uid))).toEqual([0, 0, 0, 0]);
      const orders = Object.values(chooseOrders(b, living(b, 'ally')));
      for (const o of orders) {
        expect(o.stance).not.toBe('counter');
        expect(o.cmd.kind === 'skill' && SKILLS[o.cmd.skill].gives?.status).not.toBe('vajra');
      }
      const hp = living(b, 'ally').map((u) => u.hp);
      for (const u of foes(b)) Object.assign(u, { hp: 1e6, maxHp: 1e6 });
      resolveRound(b, Object.fromEntries(living(b, 'ally').map((u) => [u.uid, does({ kind: 'rest' })])));
      expect(living(b, 'ally').map((u) => u.hp)).toEqual(hp);
    }
  });

  it('해일이 와도 여의주를 먼저 깰 수 있으면 깬다', () => {
    for (let seed = 1; seed <= 10; seed++) {
      const b = stage({ heroes: CLASS_IDS, mobs: ['imugi', 'orb'], boss: 'imugi', seed });
      const [lord, orb] = [foe(b, 0), foe(b, 1)];
      Object.assign(orb, { hp: 100 });
      orb.mem.light = ORB_FULL;
      Object.assign(lord, { plan: { kind: 'skill', skill: 'tidal' }, tell: { text: '해일', tone: 'warn' }, stance: 'normal' });
      hero(b, 'rogue').spd = lord.spd + 30;
      // 금강불괴로는 막을 수 없는 턴이다
      hero(b, 'taoist').cooldown.vajra = 5;
      const ev = resolveRound(b, chooseOrders(b, living(b, 'ally')));
      expect(ev.some((e) => e.t === 'mobskill' && e.skill === 'tidal'), `${seed}번`).toBe(false);
    }
  });

  it('움직이는 차례는 턴이 시작될 때의 모습으로 셈한다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['lostwarrior'] });
    foe(b).spd = 200;
    hero(b, 'mage').spd = 1000;
    const v = look(b, hero(b, 'taoist'), { mage: cast(hero(b, 'mage'), 'frost', foe(b)) });
    const drawn = unitOf(v.b, foe(b).uid);
    expect(has(drawn, 'frost')).toBe(true);
    expect(sooner(v, 'normal', { kind: 'rest' }, drawn)).toBe(0);
  });

  it('전사가 눈길을 끌었으면 예고된 사람은 막지 않는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['tusk'], boss: 'tusk' });
    const target = hero(b, 'rogue').uid;
    // 오기가 있어 기를 끊을 수 없다
    Object.assign(foe(b), { hp: 1e6, maxHp: 1e6, status: { grit: 9 }, charging: { skill: 'rush', target }, plan: { kind: 'skill', skill: 'rush', target }, tell: { text: '돌진한다', tone: 'warn', target }, stance: 'normal' });
    const roar = cast(hero(b, 'warrior'), 'roar', hero(b, 'warrior'), 1, 'guard');
    expect(chooseOrders(b, [hero(b, 'rogue')])[target]!.stance).toBe('guard');
    expect(chooseOrders(b, [hero(b, 'rogue')], { warrior: roar })[target]!.stance).not.toBe('guard');
  });

  it('이름이 불린 사람만 맞는다고 보지 않는다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['reaper'], boss: 'reaper' });
    const name = hero(b, 'mage').uid;
    Object.assign(foe(b), { plan: { kind: 'skill', skill: 'rope' }, tell: { text: '이름', tone: 'warn', target: name }, stance: 'normal' });
    const v = look(b, hero(b, 'warrior'), {});
    for (const u of living(b, 'ally')) expect(incoming(v, u.uid)).toBeGreaterThan(0);
  });

  it('기를 끊기로 한 적은 이번 턴에 때리지 않는 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { hp: 1e6, maxHp: 1e6, charging: { skill: 'stomp', target: 'warrior' }, plan: { kind: 'skill', skill: 'stomp', target: 'warrior' }, tell: { text: '내리찍기', tone: 'warn', target: 'warrior' }, stance: 'normal' });
    const v = look(b, hero(b, 'warrior'), { mage: cast(hero(b, 'mage'), 'shock', foe(b), 1, 'first') });
    expect(incoming(look(b, hero(b, 'warrior'), {}), 'warrior')).toBeGreaterThan(0);
    expect(incoming(v, 'warrior')).toBe(0);
  });

  it('나보다 늦더라도 적보다 먼저 묶는 사람이 있으면 맞지 않을 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal' });
    foe(b).spd = 5;
    hero(b, 'rogue').spd = hero(b, 'mage').spd + 50;
    const v = look(b, hero(b, 'rogue'), { mage: cast(hero(b, 'mage'), 'shock', foe(b)) });
    expect(CLASS_IDS.map((c) => incoming(v, c))).toEqual([0, 0, 0, 0]);
  });

  it('나보다 늦더라도 적보다 먼저 겁을 줄 사람이 있으면 덜 아프게 맞을 것으로 본다. 쇠약과 느려짐은 내 차례에 아직 없다', () => {
    const seenBy = (spd: number): [hurt: number, marks: string[]] => {
      const b = stage({ heroes: ['warrior', 'taoist', 'mage'], mobs: ['lostwarrior'] });
      calm(b);
      Object.assign(foe(b), { spd, atk: 100, plan: { kind: 'attack' } });
      const [w, t, m] = [hero(b, 'warrior'), hero(b, 'taoist'), hero(b, 'mage')];
      w.spd = 1000;
      Object.assign(t, { arts: ['cower'], spd: 500 });
      Object.assign(m, { arts: ['hail'], spd: 500 });
      const v = look(b, w, { taoist: cast(t, 'curse', foe(b)), mage: cast(m, 'thunder', foe(b)) });
      return [incoming(v, 'warrior') / incoming(look(b, w, {}), 'warrior'), Object.keys(foe(v.b).status)];
    };
    expect(seenBy(1)).toEqual([expect.closeTo(STATUSES.fear.deals, 5), ['fear']]);
    expect(seenBy(5000)).toEqual([1, []]);
  });

  it('연막을 치기로 했으면 그만큼 덜 맞을 것으로 본다', () => {
    const b = stage({ heroes: CLASS_IDS, mobs: ['onefoot'] });
    Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal', tell: null });
    const hurt = (given: Record<string, Order>): number => incoming(look(b, hero(b, 'taoist'), given), 'warrior');
    const { evade } = hero(b, 'warrior');
    expect(hurt({ rogue: cast(hero(b, 'rogue'), 'smoke') }) / hurt({})).toBeCloseTo((1 - evade - STATUSES.dodge.by) / (1 - evade), 5);
  });

  // 반달 장사가 예고하는 것은 고른 자세로 이기고 지는 씨름뿐이다
  it.each(BOSS_IDS.filter((x) => x !== 'dokkaebi'))('%s: 예고한 것에 맞을 피해를 실제 평균과 비슷하게 본다', (boss) => {
    const heroes = CLASS_IDS.map((c) => ({ ...makeHero(c, c === 'warrior' ? 'me' : c, 24), slots: planOf(c, 24, 0) }));
    const b = startBattle({ rng: makeRng(5), floor: 'void1', heroes, mobs: boss === 'imugi' ? [boss, 'orb'] : [boss], boss, bag: { meat: 3, wine: 2, ginseng: 1, talisman: 1, acorn: 0 }, mended: true });
    const lord = foe(b);
    Object.assign(lord, { hp: lord.maxHp * 6, maxHp: lord.maxHp * 6 });
    // 구미호는 본모습이라야 기를 모은다
    if (boss === 'gumiho') Object.assign(lord, { form: 1, spent: ['beast'] });
    let [guess, dealt] = [0, 0];
    for (let turn = 0; turn < 20 && !b.over; turn++) {
      const plan = chooseOrders(b, living(b, 'ally'));
      if (lord.tell && lord.plan?.kind === 'skill') {
        // 고르는 사람의 일은 그림에 없으므로 쉬게 한다
        const me = living(b, 'ally')[0]!;
        const given = { ...plan, [me.uid]: does({ kind: 'rest' }) };
        guess += look(b, me, given).threats.filter((t) => t.from === lord.uid).reduce((n, t) => n + t.amount, 0);
        for (let seed = 1; seed <= 60; seed++) {
          const c = { ...structuredClone(b), rng: makeRng(seed * 97) };
          const ev = resolveRound(c, given);
          const at = ev.findIndex((e) => (e.t === 'mobskill' || (e.t === 'melee' && !e.counter)) && e.uid === lord.uid);
          const next = ev.findIndex((e, i) => i > at && (e.t === 'skill' || e.t === 'combo' || e.t === 'act' || (e.t === 'melee' && e.uid !== lord.uid)));
          if (at >= 0) dealt += living(b, 'ally').reduce((n, u) => n + sum(damage(ev.slice(at, next < 0 ? undefined : next), u)), 0) / 60;
        }
      }
      resolveRound(b, plan);
    }
    expect(dealt).toBeGreaterThan(0);
    expect(near(guess, dealt, 0.2), `어림 ${Math.round(guess)}, 실제 ${Math.round(dealt)}`).toBe(true);
  });

  it('달팽이집의 껍데기는 한 대만 막는 것으로 본다', () => {
    const make = (seed: number): Battle => {
      const b = stage({ heroes: ['warrior'], mobs: ['ant', 'ant', 'ant', 'ant'], level: 12, seed });
      for (const f of foes(b)) Object.assign(f, { crit: 0, stance: 'normal', plan: { kind: 'attack' }, tell: null });
      Object.assign(hero(b, 'warrior'), { evade: 0, hp: 1e6, maxHp: 1e6 });
      hero(b, 'warrior').mem.shell = 1;
      return b;
    };
    const real = sum(Array.from({ length: 40 }, (_, i) => {
      const b = make(i + 1);
      return sum(damage(resolveRound(b, { warrior: does({ kind: 'rest' }) }), hero(b, 'warrior')));
    })) / 40;
    const b = make(1);
    // 예고하지 않은 적은 기술을 쓸 수도 있어 조금 세게 본다
    expect(near(incoming(look(b, hero(b, 'warrior'), {}), 'warrior') / real, 1.05, 0.15)).toBe(true);
  });

  it('두 번 움직이는 적은 두 번 때리는 것으로 본다', () => {
    const seenBy = (twice: number): number => {
      const b = stage({ heroes: ['warrior'], mobs: ['lostwarrior'] });
      Object.assign(foe(b), { plan: { kind: 'attack' }, stance: 'normal', tell: { text: '', tone: 'info' } });
      foe(b).mem.twice = twice;
      return incoming(look(b, hero(b, 'warrior'), {}), 'warrior');
    };
    expect(seenBy(1)).toBeGreaterThan(seenBy(0) * 1.5);
  });
});

describe('처음 하는 사람과 함께 싸우는 동료', () => {
  const party = (): Battle => stage({ heroes: ['taoist', 'warrior'], mobs: ['rat', 'rat'] });

  it('기술과 자세를 거두고 앞의 적을 때리기만 한다', () => {
    const b = party();
    const [u, to] = [hero(b, 'warrior'), foe(b)];
    for (const o of [cast(u, 'double', to), cast(u, 'quake'), hit(to, 'counter'), hit(to, 'assault')]) expect(soften(b, { warrior: o })).toEqual({ warrior: hit(to) });
  });

  it('고치는 일과 물건 쓰는 일은 그대로 한다', () => {
    const b = party();
    const [u, me] = [hero(b, 'taoist'), hero(b, 'warrior')];
    for (const o of [cast(u, 'heal', me, 1, 'guard'), does({ kind: 'item', item: 'meat', target: me.uid })]) expect(soften(b, { taoist: o })).toEqual({ taoist: o });
  });

  it('누가 크게 다쳤거나 쓰러졌거나 주인 앞이면 힘을 아끼지 않는다', () => {
    const big = (b: Battle): Record<string, Order> => ({ warrior: cast(hero(b, 'warrior'), 'double', foe(b), 1, 'assault') });
    const spares = (more: (b: Battle) => void): boolean => {
      const b = party();
      more(b);
      return soften(b, big(b)).warrior!.cmd.kind === 'attack';
    };
    expect(spares(() => {})).toBe(true);
    expect(spares((b) => void (hero(b, 'taoist').hp = Math.floor(hero(b, 'taoist').maxHp * 0.4)))).toBe(false);
    expect(spares((b) => void (hero(b, 'taoist').hp = 0))).toBe(false);
    expect(spares((b) => void (b.boss = 'tusk'))).toBe(false);
  });

  it('닿는 적이 없으면 쉰다', () => {
    const b = party();
    for (const f of foes(b)) f.status.aloft = 3;
    expect(soften(b, { warrior: hit(foe(b)) }).warrior!.cmd.kind).toBe('rest');
  });
});

describe('같은 턴에 잇는 연계', () => {
  it.each(Object.values(LINKS).map((l) => [l.name, l] as const))('%s: 앞사람의 명령만 보고도 터질 것을 안다', (_, l) => {
    const make = (): { b: Battle; given: Record<string, Order>; next: Order; to: Unit } => {
      const b = stage({ heroes: [...l.pair], mobs: ['lostwarrior'] });
      calm(b);
      const [a, c] = [hero(b, l.pair[0]), hero(b, l.pair[1])];
      Object.assign(a, { spd: c.spd + 100 });
      const [from, by] = [l.from[0]!, l.by[0]!];
      const { target } = SKILLS[from];
      return { b, given: { [a.uid]: cast(a, from, target === 'self' ? a : target === 'ally' ? c : foe(b)) }, next: cast(c, by, foe(b)), to: foe(b) };
    };
    const { b, given, next, to } = make();
    const v = look(b, hero(b, l.pair[1]), given);
    const by = l.by[0]!;
    expect(linksOn(v.b, v.me, by, unitOf(v.b, to.uid)).map((x) => x.id)).toContain(l.id);
    const guess = forecast(v.b, v.me, next)!;
    const ev = still(b, { ...given, [l.pair[1]]: next });
    expect(ev.filter((e) => e.t === 'link').map((e) => e.link)).toContain(l.id);
    // 터진 독까지 더한 피해가 예상과 맞아야 한다
    const mine = ev.slice(ev.findIndex((e) => e.t === 'skill' && e.uid === l.pair[1]));
    const done = mine.findIndex((e) => e.t === 'act' && e.uid !== l.pair[1]);
    const dealt = sum(damage(done < 0 ? mine : mine.slice(0, done), to).slice(0, l.burst ? 2 : 1));
    expect(near(dealt, guess, 0.09), `예상 ${guess}, 실제 ${dealt}`).toBe(true);
  });
});
