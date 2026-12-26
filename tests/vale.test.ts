import { describe, expect, it } from 'vitest';
import { ideasOf } from '../src/core/ai/ideas';
import { look } from '../src/core/ai/view';
import { aimable, around, forecast, has, living, plainDamage, reachable, slips, volley } from '../src/core/battle';
import { MAX_FOES, summon } from '../src/core/battle/state';
import { lose } from '../src/core/battle/damage';
import { CHARMS } from '../src/data/gear';
import type { Brood, Pack, RuleDef, Shuffle, Sky, Swallow, Trio, Web } from '../src/data/kings';
import { MOBS, escortOf, planted } from '../src/data/mobs';
import { MOB_SKILLS, SKILLS } from '../src/data/skills';
import { TRAITS, type Trait } from '../src/data/traits';
import type { Battle, BattleEvent, CharmId, ClassId, DenMob, KingId, MobId, MobSkillId, StanceId, Unit } from '../src/core/types';
import { all, cast, damage, does, foe, foes, hero, hit, near, stage, still, sum, turn } from './kit';

// 여우굴 둘레의 사냥터에서 처음 나오는 성질과 왕과 노리개. 수치는 자료(data/traits, data/kings, data/gear)에서 읽는다

const traitIn = <I extends Trait['id']>(mob: DenMob, id: I): Extract<Trait, { id: I }> => {
  const { trait } = MOBS[mob];
  if (trait?.id !== id) throw new Error(`${mob}의 성질이 ${id}가 아니다`);
  return trait as Extract<Trait, { id: I }>;
};
const rule = <K extends RuleDef['kind']>(id: KingId, kind: K): Extract<RuleDef, { kind: K }> => {
  const r = MOBS[id].rule;
  if (r?.kind !== kind) throw new Error(`${id}의 규칙이 ${kind}가 아니다`);
  return r as Extract<RuleDef, { kind: K }>;
};
/** 맞아도 끄떡없고 아프게 때리지 않는 적. 타고난 성질과 움직임은 그대로다 */
function tough(b: Battle, hp = 1_000_000): Battle {
  for (const u of foes(b)) Object.assign(u, { hp, maxHp: hp, atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
  return b;
}
const pit = (heroes: ClassId[], mobs: DenMob[]): Battle => tough(stage({ heroes, mobs }));
/** 왕과 맞서는 싸움. 곁의 적은 데려온 그대로다 */
function court(king: KingId, heroes: ClassId[] = ['warrior', 'mage'], { alone = false, hp = 1_000_000 } = {}): Battle {
  const b = stage({ heroes, mobs: [king, ...(alone ? [] : escortOf(king))], boss: king });
  Object.assign(foe(b), { hp, maxHp: hp, atk: 1, def: 0, evade: 0, crit: 0 });
  for (const u of living(b, 'ally')) Object.assign(u, { crit: 0, evade: 0 });
  return b;
}
const plan = (u: Unit): string | undefined => (u.plan && 'skill' in u.plan ? u.plan.skill : u.plan?.kind);
function until(b: Battle, want: (u: Unit) => boolean, u = foe(b), most = 30): Unit {
  for (let i = 0; !want(u); i++) {
    if (i > most) throw new Error('기다리던 때가 오지 않는다');
    turn(b);
  }
  return u;
}
const blow = (b: Battle, from: Unit, to: Unit, stance?: StanceId): number => plainDamage(b, from, to, 1000, { kind: 'hit' }, stance);
/** 이 적이 때린 사람 */
const prey = (ev: BattleEvent[], u: Unit): string[] => [...new Set([...all(ev, 'melee').filter((e) => e.uid === u.uid).map((e) => e.target), ...all(ev, 'mobskill').filter((e) => e.uid === u.uid).flatMap((e) => e.targets)])];
const said = (ev: BattleEvent[]): string => all(ev, 'log').map((e) => e.text).join('\n');

describe('사냥', () => {
  it('가장 많이 다친 사람을 쫓고, 누구를 물지 미리 알리고, 약해진 사람을 더 아프게 문다', () => {
    const b = pit(['warrior', 'rogue'], ['wilddog']);
    const [dog, rogue, warrior] = [foe(b), hero(b, 'rogue'), hero(b, 'warrior')];
    const full = blow(b, dog, rogue);
    for (let i = 0; i < 6; i++) {
      rogue.hp = Math.round(rogue.maxHp * TRAITS.hunter.at) - 1;
      warrior.hp = Math.round(warrior.maxHp * 0.8);
      turn(b);
      expect([dog.tell?.target, dog.plan && 'target' in dog.plan ? dog.plan.target : null], `${i}턴`).toEqual([rogue.uid, rogue.uid]);
    }
    expect(blow(b, dog, rogue) / full).toBeCloseTo(1 + TRAITS.hunter.by);
  });

  it('호령하면 그쪽으로 끌려간다', () => {
    const b = pit(['warrior', 'rogue'], ['wilddog']);
    hero(b, 'rogue').hp = 1;
    turn(b);
    hero(b, 'warrior').spd = 999;
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'roar') });
    expect(prey(ev, foe(b))).toEqual([hero(b, 'warrior').uid]);
  });
});

describe('사냥하는 적의 기술', () => {
  it('뒷줄까지 닿는 기술이면 뒷줄의 다친 사람도 노리고, 가까이서 쓰는 기술이면 앞줄에서 찾는다', () => {
    // 매가 기술을 쓰기로 한 턴만 본다
    const aimed = (mob: DenMob, reach: 'near' | 'any'): Set<string> => {
      const got = new Set<string>();
      for (let seed = 1; seed <= 60; seed++) {
        const b = tough(stage({ heroes: ['warrior', 'mage'], mobs: [mob], seed }));
        hero(b, 'mage').hp = 50;
        turn(b);
        const { plan: p, tell } = foe(b);
        if (p?.kind !== 'skill' || MOB_SKILLS[p.skill].reach !== reach) continue;
        got.add(p.target!);
        expect(tell?.target).toBe(p.target);
      }
      return got;
    };
    expect([...aimed('hawk', 'any')]).toEqual(['mage']);
    expect([...aimed('wilddog', 'near')]).toEqual(['warrior']);
  });
});

describe('뛰어넘기', () => {
  it('앞줄이 막아서도 뒷줄을 때리고, 뒷줄이 비면 앞줄을 때린다', () => {
    const b = pit(['warrior', 'mage'], ['jumper']);
    for (let i = 0; i < 6; i++) expect(prey(turn(b), foe(b)), `${i}턴`).toEqual([hero(b, 'mage').uid]);
    hero(b, 'mage').hp = 0;
    expect(prey(turn(b), foe(b))).toEqual([hero(b, 'warrior').uid]);
  });
});

describe('날쌤', () => {
  it('처음 오는 공격 하나만 피하고, 다음 턴까지 숨이 찬다', () => {
    const b = pit(['warrior', 'rogue'], ['roe']);
    const roe = foe(b);
    const both = (): number => damage(still(b, { warrior: hit(roe), rogue: hit(roe) }), roe).length;
    expect(slips(b, roe)).toBe(true);
    expect([both(), both(), both(), both()]).toEqual([1, 2, 1, 2]);
  });

  it('머리 위의 말로 지금 피하는지 알 수 있다', () => {
    const b = pit(['warrior'], ['roe']);
    const roe = foe(b);
    for (let i = 0; i < 12; i++) {
      if (roe.plan?.kind === 'attack') expect(roe.tell?.text).toBe(slips(b, roe) ? '몸이 가볍다' : '숨이 차다');
      turn(b, { warrior: hit(roe) });
    }
  });

  it('모두를 때리는 기술과 얼거나 굳은 몸은 피하지 못하고, 예상 피해도 그렇게 셈한다', () => {
    const b = pit(['mage'], ['roe', 'roe']);
    const [mage, roe] = [hero(b, 'mage'), foe(b)];
    const [one, wide] = [cast(mage, 'fire', roe), cast(mage, 'thunder')];
    const aimed = (): number => forecast(b, mage, one)!;
    expect(aimed()).toBe(0);
    expect(damage(still(b, { mage: wide }), roe).length).toBe(1);
    expect(slips(b, roe)).toBe(true);
    roe.status.frost = 3;
    expect([slips(b, roe), aimed() > 0]).toEqual([false, true]);
    expect(damage(still(b, { mage: one }), roe).length).toBe(1);
  });
});

describe('날쌘 적과 연계', () => {
  it('불을 피하면 독에 불이 붙지 않고, 예상 피해도 그렇게 셈한다', () => {
    const b = pit(['mage', 'rogue'], ['martin']);
    const [mage, bird] = [hero(b, 'mage'), foe(b)];
    Object.assign(bird, { status: { poison: 4 }, sting: { poison: 100 } });
    const order = cast(mage, 'fire', bird);
    expect(forecast(b, mage, order)).toBe(0);
    const ev = still(b, { mage: order });
    expect([all(ev, 'link').length, has(bird, 'poison')]).toEqual([0, true]);
    // 숨이 찬 다음에는 터진다
    const more = cast(mage, 'fire', bird);
    expect(slips(b, bird)).toBe(false);
    expect(all(still(b, { mage: more }), 'link').length).toBe(1);
  });
});

describe('가시와 옻', () => {
  it('가까이서 치면 준 피해의 몫을 되돌려 받고, 그것으로 쓰러지지는 않는다', () => {
    const b = pit(['warrior', 'mage'], ['burr']);
    const [burr, me, mage] = [foe(b), hero(b, 'warrior'), hero(b, 'mage')];
    const ev = still(b, { warrior: hit(burr), mage: cast(mage, 'fire', burr) });
    const [mine] = damage(ev, burr, 'hit');
    expect(sum(damage(ev, me))).toBe(Math.round(mine! * TRAITS.thorns.by));
    expect(damage(ev, mage)).toEqual([]);
    me.hp = 2;
    const last = still(b, { warrior: hit(burr) });
    // 실제로 깎인 만큼만 알리고, 깎이지 않으면 알리지 않는다
    expect([me.hp, sum(damage(last, me))]).toEqual([1, 1]);
    expect([damage(still(b, { warrior: hit(burr) }), me), me.hp]).toEqual([[], 1]);
  });

  it('남은 체력보다 크게 때려 쓰러뜨리면 깎은 만큼만 찔린다', () => {
    const b = pit(['warrior'], ['burr', 'goat']);
    const [burr, me] = [foe(b), hero(b, 'warrior')];
    burr.hp = 20;
    const ev = still(b, { warrior: cast(me, 'pierce', burr) });
    expect(damage(ev, burr)[0]).toBeGreaterThan(20);
    expect(sum(damage(ev, me, 'hit'))).toBe(Math.round(20 * TRAITS.thorns.by));
  });

  it('금강불괴를 두르면 찔리지 않는다', () => {
    const b = pit(['warrior'], ['burr']);
    const me = hero(b, 'warrior');
    me.status.vajra = 3;
    const ev = still(b, { warrior: hit(foe(b)) });
    expect([me.hp, damage(ev, me)]).toEqual([me.maxHp, []]);
  });

  it('가까이서 친 사람만 옻이 올라 쇠약해진다', () => {
    const b = pit(['warrior', 'mage'], ['nettle']);
    const [me, mage] = [hero(b, 'warrior'), hero(b, 'mage')];
    still(b, { warrior: hit(foe(b)), mage: cast(mage, 'fire', foe(b)) });
    expect([has(me, 'curse'), has(mage, 'curse')]).toEqual([true, false]);
    for (let i = 1; i < TRAITS.rash.turns; i++) still(b);
    expect(has(me, 'curse')).toBe(true);
    still(b);
    expect(has(me, 'curse')).toBe(false);
  });
});

describe('뚫기', () => {
  it('수비와 반격 자세로 받아도 덜 다치지 않는다', () => {
    const b = pit(['warrior'], ['nutweevil', 'burr']);
    const [weevil, burr] = foes(b) as [Unit, Unit];
    const me = hero(b, 'warrior');
    const take = (from: Unit): number[] => (['normal', 'guard', 'counter'] as const).map((s) => ((me.stance = s), blow(b, from, me, 'normal')));
    const [plain, guard, counter] = take(weevil);
    expect([guard, counter]).toEqual([plain, plain]);
    const other = take(burr);
    expect(other[1]!).toBeLessThan(other[0]!);
  });
});

describe('흉내', () => {
  it('지난 턴에 맞은 가장 센 한 방의 몫을 얹어 때리고, 정해진 배율을 넘지 않는다', () => {
    const b = pit(['warrior'], ['jay']);
    const jay = foe(b);
    jay.atk = 100;
    jay.mem.heard = 150;
    turn(b);
    // 이번 턴을 시작하며 지난 턴에 들은 것을 옮겨 적는다
    expect(jay.mem.mimic).toBe(150);
    expect(jay.tell?.text).toBe('흉내를 낸다');
    expect(volley(jay)).toEqual([1 + (150 * TRAITS.parrot.by) / 100]);
    jay.mem.mimic = 1_000_000;
    expect(volley(jay)).toEqual([TRAITS.parrot.most]);
    // 맞지 않은 턴의 다음에는 흉내 내지 않는다
    turn(b);
    expect(volley(jay)).toEqual([1]);
  });

  it('굳거나 홀려 한 턴을 쉬면 그 전에 맞은 것은 잊는다', () => {
    for (const s of ['stun', 'charm'] as const) {
      const b = pit(['warrior'], ['jay']);
      const jay = foe(b);
      jay.mem.heard = 150;
      jay.status[s] = 2;
      turn(b);
      expect(has(jay, s), s).toBe(true);
      turn(b);
      expect([has(jay, s), jay.mem.mimic ?? 0], s).toEqual([false, 0]);
    }
  });
});

describe('자람', () => {
  const { steps } = traitIn('sunflower', 'grow');

  it('턴마다 자라 더 아프게 때리고, 다 자라면 멎는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['sunflower'] });
    const u = foe(b);
    hero(b, 'warrior').maxHp = hero(b, 'warrior').hp = 1_000_000;
    let want = u.atk;
    for (let i = 1; i <= steps + 2; i++) {
      const ev = turn(b);
      if (i <= steps) want = Math.round(want * (1 + TRAITS.grow.by));
      expect([u.form, u.atk, all(ev, 'form').length], `${i}턴`).toEqual([Math.min(i, steps), want, i <= steps ? 1 : 0]);
    }
  });

  it('얼거나 굳으면 그 턴에는 자라지 않는다', () => {
    for (const s of ['frost', 'stun'] as const) {
      const b = pit(['warrior'], ['sunflower']);
      foe(b).status[s] = 3;
      turn(b);
      expect(foe(b).form, s).toBe(0);
    }
  });
});

describe('달아남', () => {
  it('적힌 턴이 지나면 달아나고, 남은 턴을 미리 알린다', () => {
    const { turns } = traitIn('rootling', 'runner');
    const b = pit(['warrior'], ['rootling', 'bellflower']);
    const u = foe(b);
    for (let left = turns; left > 0; left--) {
      if (u.plan?.kind === 'attack') expect(u.tell?.text).toBe(`${left}턴 뒤 달아난다`);
      turn(b);
      expect(u.gone, `${left}턴 전`).toBe(false);
    }
    expect([u.plan?.kind, u.tell?.tone]).toEqual(['flee', 'warn']);
    const ev = turn(b);
    // 쓰러뜨린 것이 아니라 옅어지며 지지도 않는다
    expect([u.gone, all(ev, 'leave').find((e) => e.uid === u.uid)?.fades, b.slain]).toEqual([true, undefined, []]);
  });
});

describe('꽃봉오리', () => {
  /** 사슴이 꽃봉오리를 떨군 다음 */
  const garden = (heroes: ClassId[] = ['warrior', 'mage']): [Battle, Unit, Record<string, Unit>] => {
    const b = court('flowerstag', heroes, { alone: true });
    const r: Brood = rule('flowerstag', 'brood');
    const stag = until(b, (u) => plan(u) === r.call);
    expect(all(turn(b), 'join').map((e) => e.unit.mob)).toEqual(r.young);
    return [b, stag, Object.fromEntries(living(b, 'enemy').flatMap((u) => (u === stag ? [] : [[u.mob!, u]])))];
  };
  const grown = (id: DenMob): string => traitIn(id, 'bloom').skill;

  it('저마다 다른 일을 하고 진다. 쓰러뜨린 것으로 치지 않는다', () => {
    const [b, stag, bud] = garden();
    stag.hp = Math.round(stag.maxHp / 2);
    stag.plan = { kind: 'idle' };
    const seen: Record<string, BattleEvent[]> = {};
    for (let i = 0; i < 4 && living(b, 'enemy').length > 1; i++) {
      const ev = turn(b);
      for (const [id, u] of Object.entries(bud)) if (all(ev, 'mobskill').some((e) => e.uid === u.uid && e.skill === grown(id as DenMob))) seen[id] = ev;
    }
    expect(Object.keys(seen).sort()).toEqual(['goldbud', 'redbud', 'whitebud']);
    const hits = (id: DenMob): string[] => all(seen[id]!, 'mobskill').find((e) => e.uid === bud[id]!.uid)!.targets;
    expect(hits('redbud')).toContain(stag.uid);
    expect(hits('whitebud')).toContain(stag.uid);
    expect(all(seen.whitebud!, 'heal').some((e) => e.uid === stag.uid)).toBe(true);
    expect(hits('goldbud').sort()).toEqual(living(b, 'ally').map((u) => u.uid).sort());
    for (const [id, u] of Object.entries(bud)) expect([u.gone, u.hp > 0, all(seen[id]!, 'leave').find((e) => e.uid === u.uid)?.fades], id).toEqual([true, true, true]);
    expect(b.slain).toEqual([]);
  });

  it('피기 전에 꺾으면 아무 일도 없고, 얼면 녹을 때까지 피지 않는다', () => {
    const [b, stag, bud] = garden(['warrior', 'rogue', 'mage']);
    stag.plan = { kind: 'idle' };
    Object.assign(bud.redbud!, { hp: 1, evade: 0 });
    bud.goldbud!.status.frost = 4;
    const ev = [...turn(b, { warrior: hit(bud.redbud!) }), ...turn(b)];
    const used = all(ev, 'mobskill').map((e) => e.skill);
    expect(used).toContain(grown('whitebud'));
    expect(used).not.toContain(grown('redbud'));
    expect(used).not.toContain(grown('goldbud'));
    expect([bud.goldbud!.gone, bud.goldbud!.tell?.text]).toEqual([false, '얼어서 피지 못한다']);
    delete bud.goldbud!.status.frost;
    const later = [...turn(b), ...turn(b)];
    expect(all(later, 'mobskill').map((e) => e.skill)).toContain(grown('goldbud'));
  });

  it('피려던 턴에 얼면 그 턴에는 피지 않고, 녹은 뒤에 핀다', () => {
    const [b, stag, bud] = garden(['mage', 'warrior']);
    const gold = bud.goldbud!;
    for (const x of [bud.redbud!, bud.whitebud!]) x.gone = true;
    until(b, () => plan(gold) === grown('goldbud'), stag, 4);
    Object.assign(hero(b, 'mage'), { spd: 999 });
    Object.assign(gold, { hp: 1_000_000, maxHp: 1_000_000 });
    const chilled = turn(b, { mage: cast(hero(b, 'mage'), 'frost', gold) });
    expect([has(gold, 'frost'), gold.gone, all(chilled, 'mobskill').some((e) => e.uid === gold.uid)]).toEqual([true, false, false]);
    delete gold.status.frost;
    const later = [...turn(b), ...turn(b)];
    expect([gold.gone, all(later, 'mobskill').some((e) => e.skill === grown('goldbud'))]).toEqual([true, true]);
  });

  it('사슴은 봉오리를 떨구면 뿔이 비고, 다시 떨구기 바로 전에 꽃을 피운다. 다 떨구면 그친다', () => {
    const r: Brood = rule('flowerstag', 'brood');
    const b = court('flowerstag', ['warrior'], { alone: true });
    const stag = foe(b);
    const forms: number[] = [];
    for (let i = 1; i <= r.every * (r.calls + 1); i++) {
      forms.push(stag.form);
      turn(b);
      for (const x of living(b, 'enemy')) if (x !== stag) x.gone = true;
    }
    // 턴을 고를 때 본 뿔. 떨구는 턴과 그 바로 전 턴에만 꽃이 있다
    const want = Array.from({ length: forms.length }, (_, i) => {
      const [turnNo, cycle] = [(i + 1) % r.every, Math.ceil((i + 1) / r.every)];
      if (cycle > r.calls) return 1;
      return cycle === 1 || turnNo === 0 || turnNo === r.every - 1 ? 0 : 1;
    });
    expect(forms).toEqual(want);
  });
});

describe('표적을 짚는 왕', () => {
  const r: Pack = rule('oneeye', 'pack');

  it('정해진 턴마다 한 사람을 가리키고, 그 턴에는 모두가 그 사람에게 달려든다', () => {
    const b = court('oneeye', ['warrior', 'rogue', 'mage']);
    for (const u of living(b, 'enemy')) Object.assign(u, { atk: 1, hp: 1_000_000, maxHp: 1_000_000 });
    for (let i = 1; i <= r.every * 3; i++) {
      const marked = living(b, 'ally').filter((u) => has(u, 'marked'));
      expect(marked.length, `${i}턴`).toBe(i % r.every === 0 ? 1 : 0);
      const pack = living(b, 'enemy').filter((u) => u.stance !== 'counter');
      const ev = turn(b);
      if (marked.length === 0) continue;
      expect(foe(b).uid).not.toBe(marked[0]!.uid);
      for (const u of pack) expect(prey(ev, u), `${i}턴 ${u.name}`).toEqual([marked[0]!.uid]);
      expect(has(marked[0]!, 'marked')).toBe(false);
    }
  });

  it('호령하면 표적보다 먼저 끌린다', () => {
    const b = court('oneeye', ['warrior', 'rogue', 'mage']);
    until(b, () => living(b, 'ally').some((u) => has(u, 'marked')));
    for (const u of living(b, 'ally')) delete u.status.marked;
    hero(b, 'mage').status.marked = 1;
    hero(b, 'warrior').spd = 999;
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'roar') });
    for (const u of living(b, 'enemy')) for (const uid of prey(ev, u)) expect(uid).toBe(hero(b, 'warrior').uid);
  });

  it('곁의 늑대를 잃을 때마다 사나워지고, 혼자 남으면 가리키지 않는다', () => {
    const b = court('oneeye');
    const [wolf, ...pups] = living(b, 'enemy');
    const me = hero(b, 'warrior');
    const calm = blow(b, wolf!, me, 'normal');
    const { mourns } = MOBS.oneeye;
    for (const [i, x] of pups.entries()) {
      Object.assign(x, { hp: 1, evade: 0, def: 0 });
      const ev = still(b, { warrior: hit(x) });
      expect(blow(b, wolf!, me, 'normal') / calm, `${i + 1}마리`).toBeCloseTo(1 + mourns! * (i + 1));
      expect(said(ev)).toContain(r.grieves);
      expect(all(ev, 'form').length, '이를 가는 모습은 처음 한 번만 바뀐다').toBe(i === 0 ? 1 : 0);
    }
    for (let i = 0; i < r.every * 2; i++) {
      expect(living(b, 'ally').some((u) => has(u, 'marked'))).toBe(false);
      turn(b);
    }
  });
});

describe('실로 감는 왕', () => {
  const r: Web = rule('weaver', 'web');
  /** 실을 뽑은 다음 턴. 감기려는 사람을 돌려준다 */
  const spun = (heroes: ClassId[] = ['warrior', 'mage', 'taoist']): [Battle, Unit, Unit] => {
    const b = court('weaver', heroes, { alone: true });
    const u = until(b, (x) => x.charging !== null);
    return [b, u, living(b, 'ally').find((x) => x.uid === u.tell!.target)!];
  };
  /** 한 사람이 감긴 다음 */
  const bound = (heroes?: ClassId[]): [Battle, Unit, Unit, Unit] => {
    const [b, u, who] = spun(heroes);
    turn(b);
    return [b, u, who, living(b, 'enemy').find((x) => x.mob === r.cocoon)!];
  };

  it('실을 뽑은 다음 턴에 한 사람을 감는다. 감긴 사람은 움직이지도 맞지도 않는다', () => {
    const [b, , who, knot] = bound();
    expect([has(who, 'wrapped'), knot.hp > 0, around(b, 'ally').includes(who)]).toEqual([true, true, false]);
    expect(reachable(b, foe(b), 'any')).not.toContain(who);
    const { hp } = who;
    const ev = turn(b, { [who.cls!]: hit(foe(b)) });
    expect(all(ev, 'melee').some((e) => e.uid === who.uid)).toBe(false);
    expect(hp - who.hp).toBe(Math.round(who.maxHp * r.squeeze));
  });

  it('수비로 버티면 실이 끊어진다', () => {
    const [b, , who] = spun();
    const ev = turn(b, { [who.cls!]: does({ kind: 'rest' }, 'guard') });
    expect([has(who, 'wrapped'), all(ev, 'join').length, all(ev, 'mobskill').find((e) => e.skill === r.bind)?.note]).toEqual([false, 0, 'held']);
  });

  it('실뭉치를 깨뜨리면 풀려나고, 쓰러뜨려도 얻는 것이 없다', () => {
    const [b, , who, knot] = bound();
    const mate = living(b, 'ally').find((x) => x !== who && x.cls !== 'taoist')!;
    Object.assign(knot, { hp: 1, evade: 0 });
    const { coins } = b;
    turn(b, { [mate.cls!]: mate.cls === 'mage' ? cast(mate, 'fire', knot) : hit(knot) });
    expect([has(who, 'wrapped'), knot.hp, b.coins, b.slain]).toEqual([false, 0, coins, []]);
  });

  it('깨뜨리지 못해도 정해진 턴이 지나면 나오고, 빈 실뭉치는 옅어지며 진다', () => {
    const [b, , who, knot] = bound();
    let n = 1;
    let ev: BattleEvent[] = [];
    for (; has(who, 'wrapped') && n < 9; n++) ev = turn(b);
    expect(n).toBe(r.turns + 1);
    expect([knot.gone, all(ev, 'leave').find((e) => e.uid === knot.uid)?.fades]).toEqual([true, true]);
  });

  it('밖에 선 사람이 모두 쓰러지거나 왕이 쓰러지면 풀려난다', () => {
    const [b, , who] = bound();
    for (const x of living(b, 'ally')) if (x !== who) x.hp = 0;
    turn(b);
    expect([has(who, 'wrapped'), b.over]).toEqual([false, null]);
    const [c, king, held] = bound();
    const mate = living(c, 'ally').find((x) => x !== held && x.cls !== 'taoist')!;
    Object.assign(king, { hp: 1, stance: 'normal', plan: { kind: 'idle' } });
    turn(c, { [mate.cls!]: mate.cls === 'mage' ? cast(mate, 'fire', king) : hit(king) });
    expect([has(held, 'wrapped'), c.over]).toEqual([false, 'win']);
  });

  it('혼자 남은 사람은 감지 않고, 자리가 차 있으면 때리기만 한다', () => {
    const b = court('weaver', ['warrior'], { alone: true });
    for (let i = 0; i < r.every * 3; i++) {
      expect(foe(b).charging).toBeNull();
      turn(b);
    }
    const [c, , who] = spun();
    summon(c, [], Array.from({ length: MAX_FOES }, () => 'spiderling' as const));
    for (const x of living(c, 'enemy').slice(1)) Object.assign(x, { atk: 1, plan: { kind: 'idle' } });
    expect(living(c, 'enemy').length).toBe(MAX_FOES);
    const ev = turn(c);
    expect([has(who, 'wrapped'), said(ev).includes('감았다')]).toEqual([false, false]);
  });
});

describe('셋이 한 껍데기에 든 왕', () => {
  const r: Trio = rule('nutbros', 'trio');
  /** 껍데기를 깨뜨려 삼 형제가 나온 다음 */
  const open = (heroes: ClassId[] = ['warrior', 'rogue', 'mage']): [Battle, Unit, Unit, Unit] => {
    const b = court('nutbros', heroes, { alone: true });
    foe(b).mem.shell = 1;
    foe(b).hp = foe(b).maxHp;
    still(b, { warrior: hit(foe(b)) });
    const all3 = living(b, 'enemy') as [Unit, Unit, Unit];
    for (const u of all3) Object.assign(u, { hp: 10_000, maxHp: 10_000, atk: 1, def: 0, evade: 0, crit: 0 });
    return [b, ...all3];
  };

  it('껍데기를 다 깨거나, 껍데기째 많이 다치면 형제들이 나온다', () => {
    const [b, king, ...rest] = open();
    expect([king.form, king.mem.shell, rest.map((u) => u.mob)]).toEqual([1, 0, r.brothers]);
    // 셋을 함께 부르던 이름으로 한 사람을 부르지 않는다
    expect(king.name).toBe(r.first);
    expect(b.over).toBeNull();
    const c = court('nutbros', ['warrior'], { alone: true });
    const u = foe(c);
    expect(u.mem.shell).toBe(r.hits);
    u.hp = Math.floor(u.maxHp * r.at) - 1;
    const ev = turn(c);
    expect([u.form, u.mem.shell, all(ev, 'join').length]).toEqual([1, 0, r.brothers.length]);
  });

  it('밤송이일 때만 가까이서 치면 찔린다', () => {
    const b = court('nutbros', ['warrior'], { alone: true });
    const me = hero(b, 'warrior');
    const ev = still(b, { warrior: hit(foe(b)) });
    expect(sum(damage(ev, me))).toBe(Math.round(sum(damage(ev, foe(b))) * MOBS.nutbros.pricks![0]!));
    const [c, king] = open();
    const after = still(c, { warrior: hit(king) });
    expect(damage(after, hero(c, 'warrior'))).toEqual([]);
  });

  it('형제가 서 있으면 쓰러져도 뻗기만 하고, 정해진 턴 뒤에 다시 일어난다', () => {
    const [b, king, second] = open();
    second.hp = 1;
    const ev = still(b, { warrior: hit(second) });
    expect([second.hp, has(second, 'sprawled'), all(ev, 'down').length, b.slain]).toEqual([1, true, 0, []]);
    // 뻗은 동안에는 닿지 않고, 왕을 겨눌 수는 있다
    expect(aimable(b, hero(b, 'mage'), 'any')).not.toContain(second);
    expect(aimable(b, hero(b, 'mage'), 'any')).toContain(king);
    let n = 0;
    while (has(second, 'sprawled') && n < 9) {
      still(b);
      n++;
    }
    expect(n).toBe(TRAITS.kin.turns);
    expect(second.hp).toBe(Math.round(second.maxHp * TRAITS.kin.by));
  });

  it('왕도 뻗었다 일어나고, 셋이 함께 뻗으면 그대로 이긴다', () => {
    const [b, king, second, third] = open();
    king.hp = 1;
    still(b, { warrior: hit(king) });
    expect([has(king, 'sprawled'), b.over]).toEqual([true, null]);
    second.hp = 1;
    still(b, { warrior: hit(second) });
    expect([has(second, 'sprawled'), b.over]).toEqual([true, null]);
    third.hp = 1;
    const ev = still(b, { mage: cast(hero(b, 'mage'), 'fire', third) });
    expect(b.over).toBe('win');
    expect(all(ev, 'over').length).toBe(1);
    // 뻗어 있던 형제도 함께 쓰러진다
    expect(foes(b).every((u) => u.hp === 0 || u.gone)).toBe(true);
  });

  it('독에 쓰러질 때도 뻗기만 한다', () => {
    const [b, , second] = open();
    Object.assign(second, { hp: 5, status: { poison: 3 }, sting: { poison: 500 } });
    still(b);
    expect([has(second, 'sprawled'), second.hp, b.over]).toEqual([true, 1, null]);
  });

  it('반올림해서 꼭 쓰러질 만큼 닳아도 뻗기만 한다', () => {
    const [b, , second] = open();
    second.hp = 5;
    const ev: BattleEvent[] = [];
    lose(b, ev, second, 4.6, 'poison');
    expect([has(second, 'sprawled'), second.hp, all(ev, 'down').length, b.over]).toEqual([true, 1, 0, null]);
  });

  it('뻗은 형제에게는 나쁜 것이 더 닿지 않고, 뻗었다는 말도 한 번만 한다', () => {
    const [b, , second] = open(['mage', 'rogue', 'warrior']);
    const mage = hero(b, 'mage');
    Object.assign(second, { hp: 30, status: { poison: 4 }, sting: { poison: 200 } });
    const ev = still(b, { mage: cast(mage, 'fire', second) });
    expect(all(ev, 'link').length).toBe(1);
    expect(all(ev, 'log').filter((e) => e.text.includes(second.name) && e.text.includes('뻗')).length).toBe(1);
    expect(all(ev, 'status').filter((e) => e.uid === second.uid && e.status !== 'sprawled' && e.on)).toEqual([]);
    expect(Object.keys(second.status)).toEqual(['sprawled']);
  });
});

describe('홀린 사람을 삼키는 왕', () => {
  const r: Swallow = rule('flytrap', 'swallow');

  it('홀린 사람이 있으면 벼르지 않고 바로 삼킨다', () => {
    const b = court('flytrap', ['warrior', 'mage', 'taoist'], { alone: true });
    const [king, mage] = [foe(b), hero(b, 'mage')];
    turn(b);
    expect(king.charging).toBeNull();
    king.mem.clock = 0;
    mage.status[r.lures!] = 9;
    until(b, (u) => plan(u) === r.gulp, king, 3);
    expect([king.charging, king.tell?.target]).toEqual([null, mage.uid]);
    turn(b);
    expect(has(mage, 'gulped')).toBe(true);
  });

  it('삼킨 곳을 배라고 하지 않는다', () => {
    const b = court('flytrap', ['warrior', 'mage', 'taoist'], { alone: true });
    const [king, mage] = [foe(b), hero(b, 'mage')];
    king.mem.clock = 0;
    mage.status[r.lures!] = 9;
    const heard = [until(b, (u) => plan(u) === r.gulp, king, 3), turn(b), turn(b)].slice(1) as BattleEvent[][];
    expect(said(heard[0]!)).toContain(`${r.maw.at}을 세게 때려야 뱉는다`);
    expect(said(heard[1]!)).toContain(`${mage.name}, ${r.maw.inside}에서 발버둥 친다`);
    expect(heard.map(said).join()).not.toMatch(/배를|배 속/);
  });

  it('그 턴에 정신을 차리게 하면 헛물을 켠다', () => {
    const b = court('flytrap', ['warrior', 'mage', 'taoist'], { alone: true });
    const [king, mage, taoist] = [foe(b), hero(b, 'mage'), hero(b, 'taoist')];
    king.mem.clock = 0;
    mage.status[r.lures!] = 9;
    until(b, (u) => plan(u) === r.gulp, king, 3);
    taoist.spd = 999;
    const ev = turn(b, { taoist: cast(taoist, 'purify') });
    expect([has(mage, 'gulped'), has(mage, r.lures!), all(ev, 'mobskill').some((e) => e.skill === r.gulp)]).toEqual([false, false, false]);
    expect(said(ev)).toContain('정신을 차리고 물러섰다');
  });
});

describe('둥지를 지키는 왕', () => {
  const r: Sky = rule('eagle', 'sky');

  it('알이 깨지면 성을 내고, 떠 있었으면 내리꽂지 못하고 내려온다', () => {
    for (const up of [false, true]) {
      const b = court('eagle', ['warrior', 'mage']);
      const king = foe(b);
      const eggs = (): Unit[] => living(b, 'enemy').filter((x) => x.mob === r.nest);
      for (const x of eggs()) Object.assign(x, { hp: 1_000_000, maxHp: 1_000_000, atk: 1, mem: { ...x.mem, hatch: 99 } });
      if (up) until(b, (u) => has(u, 'aloft'));
      const egg = eggs()[0]!;
      Object.assign(egg, { hp: 1, evade: 0 });
      hero(b, 'mage').spd = 999;
      const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', egg) });
      expect([egg.hp, has(king, 'rage'), has(king, 'aloft'), king.charging], up ? '떠 있을 때' : '땅에서').toEqual([0, true, false, null]);
      expect(all(ev, 'mobskill').some((e) => e.skill === r.plunge)).toBe(false);
      // 성은 한 번만 낸다
      const again = eggs()[0]!;
      Object.assign(again, { hp: 1, evade: 0 });
      expect(said(turn(b, { mage: cast(hero(b, 'mage'), 'fire', again) }))).not.toContain('눈이 뒤집혔다');
    }
  });

  it('노리던 왕이 먼저 날아올라 칠 상대가 없으면 까닭을 알린다', () => {
    const b = court('eagle', ['warrior'], { alone: true });
    const king = until(b, (u) => plan(u) === r.soar);
    king.spd = 999;
    const ev = turn(b, { warrior: hit(king) });
    expect([has(king, 'aloft'), damage(ev, king)]).toEqual([true, []]);
    expect(said(ev)).toContain(`${hero(b, 'warrior').name}, 닿는 적이 없다`);
  });

  it('알이 매가 되면 성을 내지 않는다', () => {
    const b = court('eagle', ['warrior']);
    for (let i = 0; i < 4; i++) turn(b);
    expect(living(b, 'enemy').some((x) => x.mob === 'hawk')).toBe(true);
    expect(has(foe(b), 'rage')).toBe(false);
  });
});

describe('똑같은 잎 사이에 숨는 왕', () => {
  const r: Shuffle = rule('oldginseng', 'shuffle');
  const leaves = (b: Battle): Unit[] => living(b, 'enemy').filter((x) => x.mob === r.leaf);
  /** 크게 다쳐 땅속에 숨은 다음 */
  const hidden = (heroes: ClassId[] = ['warrior', 'mage']): [Battle, Unit, Unit, Unit[]] => {
    const b = court('oldginseng', heroes, { alone: true });
    const king = foe(b);
    // 체력을 바꿔 두었으니 어디서부터 다쳤는지도 다시 적는다
    king.mem.mark = king.hp;
    turn(b);
    king.hp -= Math.ceil(king.maxHp * r.each);
    turn(b);
    expect(plan(king)).toBe(r.dig);
    turn(b);
    const real = leaves(b).find((x) => x.mem.real)!;
    return [b, king, real, leaves(b).filter((x) => x !== real)];
  };

  it('크게 다치면 알리고 숨는다. 잎은 정해진 수만큼 돋고, 진짜 하나만 떨고 있다', () => {
    const [b, king, real, fakes] = hidden();
    expect([king.form, has(king, 'under'), fakes.length]).toEqual([1, true, r.leaves - 1]);
    expect(aimable(b, hero(b, 'mage'), 'any').map((u) => u.uid).sort()).toEqual([real, ...fakes].map((u) => u.uid).sort());
    expect([real.tell?.text, ...new Set(fakes.map((x) => x.tell?.text))]).toEqual(['떨고 있다', '살랑거린다']);
  });

  it('진짜를 건드리면 끌려 나와 다치고 무너진다. 가짜는 모두 진다', () => {
    const [b, king, real, fakes] = hidden();
    Object.assign(king, { plan: { kind: 'idle' } });
    hero(b, 'mage').spd = 999;
    const { hp } = king;
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'fire', real) });
    expect([king.form, has(king, 'under'), has(king, 'broken'), leaves(b).length]).toEqual([0, false, true, 0]);
    expect(sum(damage(ev, king))).toBe(Math.round(king.maxHp * r.pull));
    expect(hp - king.hp).toBe(Math.round(king.maxHp * r.pull));
    expect(fakes.every((x) => x.gone)).toBe(true);
    // 제대로 짚은 사람에게는 옻이 오르지 않는다
    expect(has(hero(b, 'mage'), 'curse')).toBe(false);
  });

  it('가짜를 건드리면 그 사람에게 옻이 오르고 그 잎만 진다', () => {
    const [b, king, real, fakes] = hidden();
    Object.assign(king, { plan: { kind: 'idle' } });
    const me = hero(b, 'warrior');
    const ev = turn(b, { warrior: hit(fakes[0]!) });
    expect([has(me, 'curse'), fakes[0]!.gone, real.gone, has(king, 'under')]).toEqual([true, true, false, true]);
    expect(all(ev, 'mobskill').find((e) => e.uid === fakes[0]!.uid)).toMatchObject({ skill: r.puff, targets: [me.uid] });
  });

  it('찾지 못하면 숨은 턴마다 아물고, 정해진 턴 뒤에 저절로 나온다', () => {
    const [b, king] = hidden();
    king.hp = Math.round(king.maxHp / 2);
    let n = 0;
    while (king.form === 1 && n < 9) {
      const { hp } = king;
      turn(b);
      n++;
      if (king.form === 1) expect(king.hp - hp).toBeGreaterThanOrEqual(Math.round(king.maxHp * r.heals) - 2);
    }
    // 숨은 턴에 이미 하나가 지났다
    expect([n, leaves(b).length, has(king, 'broken')]).toEqual([r.turns, 0, false]);
  });

  it('땅울림은 잎을 가리지 않고 왕을 끌어낸다', () => {
    const [b, king] = hidden();
    hero(b, 'warrior').spd = 999;
    const ev = turn(b, { warrior: cast(hero(b, 'warrior'), 'quake') });
    expect([king.form, has(king, 'under'), leaves(b).length]).toEqual([0, false, 0]);
    // 잎을 뽑은 것이 아니라 왕이 땅울림에 맞아 튀어나온 것이다
    expect(damage(ev, king, 'skill').length).toBe(1);
    expect(said(ev)).not.toContain('머리채를 잡혀');
  });
});

describe('노리개', () => {
  /** 노리개를 단 첫 사람과, 가만히 선 적 */
  const wear = (charm: CharmId, heroes: ClassId[], mobs: DenMob[] = ['goat']): [Battle, Unit] => {
    const b = pit(heroes, mobs);
    const u = hero(b, heroes[0]!);
    u.charm = charm;
    return [b, u];
  };

  it('늑대 목걸이: 모두가 같은 자세를 잡은 턴에만 더 아프게 때린다', () => {
    const [b, u] = wear('wolfcollar', ['warrior', 'rogue', 'mage']);
    const pose = (...s: StanceId[]): void => living(b, 'ally').forEach((x, i) => (x.stance = s[i]!));
    pose('normal', 'guard', 'normal');
    const plain = blow(b, u, foe(b));
    pose('normal', 'normal', 'normal');
    expect(blow(b, u, foe(b)) / plain).toBeCloseTo(1 + CHARMS.wolfcollar.packs!);
    // 혼자서는 무리가 아니다
    const [c, lone] = wear('wolfcollar', ['warrior']);
    expect(blow(c, lone, foe(c)) / plain).toBeCloseTo(1);
  });

  it('꽃가지: 한 사람을 고치면 곁의 사람도 그 몫만큼 낫고, 모두를 고칠 때는 더 얹지 않는다', () => {
    const [b, u] = wear('blossom', ['taoist', 'warrior', 'rogue']);
    for (const x of living(b, 'ally')) x.hp = 1;
    const ev = still(b, { taoist: cast(u, 'heal', hero(b, 'warrior')) });
    const got = (x: Unit, list = ev): number => sum(all(list, 'heal').filter((e) => e.uid === x.uid).map((e) => e.amount));
    const [full, side] = [got(hero(b, 'warrior')), got(hero(b, 'rogue'))];
    expect(near(side, full * CHARMS.blossom.spills!, 0.02)).toBe(true);
    expect(got(u)).toBe(side);
    for (const x of living(b, 'ally')) x.hp = 1;
    const wide = still(b, { taoist: cast(u, 'healall') });
    const bare = pit(['taoist', 'warrior', 'rogue'], ['goat']);
    for (const x of living(bare, 'ally')) x.hp = 1;
    const plain = still(bare, { taoist: cast(hero(bare, 'taoist'), 'healall') });
    expect(got(hero(b, 'warrior'), wide)).toBe(got(hero(bare, 'warrior'), plain));
  });

  it('실타래: 느려진 적만 더 아프게 때린다', () => {
    const [b, u] = wear('spool', ['warrior']);
    const plain = blow(b, u, foe(b));
    foe(b).status.frost = 3;
    expect(blow(b, u, foe(b)) / plain).toBeCloseTo(1 + CHARMS.spool.snares!);
  });

  it('밤 가시: 가까이서 때린 적에게 받은 피해의 몫을 되돌려 준다', () => {
    const [b, u] = wear('burrthorn', ['warrior']);
    const goat = foe(b);
    Object.assign(goat, { atk: 100, stance: 'normal', plan: { kind: 'attack' } });
    const ev = turn(b);
    expect(sum(damage(ev, goat))).toBe(Math.round(sum(damage(ev, u)) * CHARMS.burrthorn.pricks!));
  });

  it('밤 가시: 다가와서 쓰는 기술에도 듣고, 멀리서 쓰는 기술에는 듣지 않는다', () => {
    const [b, u] = wear('burrthorn', ['warrior']);
    const goat = foe(b);
    const back = (skill: MobSkillId): [number, number] => {
      Object.assign(goat, { atk: 100, stance: 'normal', plan: { kind: 'skill', skill, target: u.uid } });
      const ev = turn(b);
      return [sum(damage(ev, goat)), sum(damage(ev, u))];
    };
    const [near1, took] = back('hindkick');
    expect(near1).toBe(Math.round(took * CHARMS.burrthorn.pricks!));
    const [far, felt] = back('swallowcut');
    expect([far, felt > 0]).toEqual([0, true]);
  });

  it('밤 가시: 외엄니의 돌진에도 듣는다', () => {
    const b = stage({ heroes: ['warrior'], mobs: ['tusk'], boss: 'tusk' });
    const [king, u] = [foe(b), hero(b, 'warrior')];
    Object.assign(u, { charm: 'burrthorn', maxHp: 1_000_000, hp: 1_000_000, evade: 0 });
    Object.assign(king, { stance: 'normal', plan: { kind: 'skill', skill: 'rush', target: u.uid }, charging: 'rush' });
    const ev = turn(b);
    expect(all(ev, 'mobskill').map((e) => e.skill)).toContain('rush');
    expect(sum(damage(ev, king))).toBe(Math.round(sum(damage(ev, u)) * CHARMS.burrthorn.pricks!));
  });

  it('꽃가루: 치명타를 맞은 적이 홀리고, 왕은 홀리지 않는다', () => {
    const [b, u] = wear('pollen', ['warrior']);
    still(b, { warrior: hit(foe(b)) });
    expect(has(foe(b), 'charm')).toBe(false);
    u.crit = 100;
    still(b, { warrior: hit(foe(b)) });
    expect(has(foe(b), 'charm')).toBe(true);
    const c = court('eagle', ['warrior'], { alone: true });
    Object.assign(hero(c, 'warrior'), { charm: 'pollen', crit: 100 });
    still(c, { warrior: hit(foe(c)) });
    expect(has(foe(c), 'charm')).toBe(false);
    // 제자리에 붙박인 것도 홀리지 않는다
    const [d, w] = wear('pollen', ['warrior'], ['snakeegg']);
    w.crit = 100;
    still(d, { warrior: hit(foe(d)) });
    expect([planted('snakeegg'), has(foe(d), 'charm')]).toEqual([true, false]);
  });

  it('꽃가루: 동료는 반드시 치명타인 기술로 사나운 적을 먼저 홀리고, 앞사람이 홀린 적의 일은 걱정하지 않는다', () => {
    const b = stage({ heroes: ['rogue', 'taoist'], mobs: ['goat', 'goat'], level: 20 });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', plan: { kind: 'attack' }, tell: null, evade: 0, spd: 1 });
    const u = hero(b, 'rogue');
    u.slots = ['vital'];
    const worth = (): number => ideasOf(look(b, u, {}), false).find((i) => i.cmd.kind === 'skill')!.gain;
    const plain = worth();
    u.charm = 'pollen';
    expect(worth()).toBeGreaterThan(plain);
    const eyes = (charm: CharmId | null): string[] => {
      u.charm = charm;
      return [...new Set(look(b, hero(b, 'taoist'), { rogue: cast(u, 'vital', foe(b)) }).threats.map((t) => t.from))];
    };
    expect([eyes(null), eyes('pollen')]).toEqual([['e1', 'e2'], ['e2']]);
  });

  it('수리 깃: 멀리서 치는 기술만 세지고, 예상 피해도 함께 오른다', () => {
    for (const [cls, id, more] of [['mage', 'fire', true], ['warrior', 'skysplit', false]] as const) {
      const b = pit([cls], ['goat']);
      const u = hero(b, cls);
      const order = cast(u, id, foe(b));
      const plain = forecast(b, u, order)!;
      u.charm = 'eaglefeather';
      expect(forecast(b, u, order)! / plain, SKILLS[id].name).toBeCloseTo(more ? 1 + CHARMS.eaglefeather.afar! : 1, 2);
    }
  });

  it('산삼 뿌리: 산삼을 쓰면 곁의 사람도 모두 낫는다', () => {
    const [b] = wear('oldroot', ['taoist', 'warrior', 'rogue']);
    const [w, k] = [hero(b, 'warrior'), hero(b, 'rogue')];
    w.hp = 0;
    k.hp = 1;
    still(b, { taoist: does({ kind: 'item', item: 'ginseng', target: w.uid }) });
    expect(w.hp).toBeGreaterThan(0);
    expect(k.hp - 1).toBe(Math.round(k.maxHp * CHARMS.oldroot.broth!));
  });
});

describe('제자리를 떠나지 못하는 것', () => {
  it('허수아비, 여의주, 알, 꽃봉오리, 실뭉치, 산삼 잎이다', () => {
    const ids = Object.keys(MOBS) as MobId[];
    expect(ids.filter(planted).sort()).toEqual(['straw', 'orb', 'antegg', 'snakeegg', 'redbud', 'whitebud', 'goldbud', 'bobbin', 'sprout'].sort());
  });

  it('왕을 이기면 제 발로 달아나지 않고 옅어지며 진다', () => {
    const b = court('flowerstag', ['warrior'], { alone: true });
    summon(b, [], ['redbud', 'roe']);
    Object.assign(foe(b), { hp: 1, stance: 'normal' });
    const ev = still(b, { warrior: hit(foe(b)) });
    expect(b.over).toBe('win');
    const gone = Object.fromEntries(all(ev, 'leave').map((e) => [foes(b).find((u) => u.uid === e.uid)!.mob, e.fades]));
    expect(gone).toEqual({ redbud: true, roe: undefined });
  });
});

describe('피해를 알리는 수', () => {
  it('1을 남길 때는 실제로 깎인 만큼만 적는다', () => {
    const b = pit(['warrior'], ['goat']);
    const me = hero(b, 'warrior');
    me.hp = 30;
    const ev: BattleEvent[] = [];
    lose(b, ev, me, 500, 'hit', false);
    expect([me.hp, damage(ev, me)]).toEqual([1, [29]]);
  });
});

describe('붙드는 왕', () => {
  it('살아 있는 사람이 모두 갇히는 때가 없다', () => {
    for (const king of ['weaver', 'flytrap'] as const) {
      const b = court(king, ['warrior', 'mage']);
      for (let i = 0; i < 40 && !b.over; i++) {
        for (const u of living(b, 'ally')) u.hp = u.maxHp;
        turn(b);
        expect(around(b, 'ally').length, `${king} ${i}턴`).toBeGreaterThan(0);
      }
    }
  });
});
