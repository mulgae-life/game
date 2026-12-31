import { describe, expect, it } from 'vitest';
import { blockedBy, forecast, has, living, mpCost, mpSpend, turnOf } from '../src/core/battle';
import { rollGear } from '../src/core/loot';
import { makeRng } from '../src/core/rng';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { FORGE_MAX } from '../src/data/gear';
import { SKILLS, STANCE_IDS, givenTurns, type Blow, type SkillDef } from '../src/data/skills';
import { STATUSES } from '../src/data/status';
import type { Battle, BattleEvent, ClassId, Hero, MobSkillId, SkillId, StanceId, StatusId, Unit } from '../src/core/types';
import { all, at, calm, cast, damage, does, foe, foes, hero, hit, near, stage, still, sum, turn } from './kit';

const FRONT = 'lostwarrior';
const BACK = 'lostmage';

/** 가만히 있는 적 앞에 선 일행 */
function yard(heroes: ClassId[], mobs: (typeof FRONT | typeof BACK)[] = [FRONT], seed = 7): Battle {
  const b = stage({ heroes, mobs, seed });
  calm(b);
  return b;
}

/** 자료에 적힌 배율로 셈한 힘. 규칙의 셈과 따로 적어 서로를 확인한다 */
const worth = (u: Unit, w: Blow): number => (w.atk ?? 0) * u.atk + (w.spell ?? 0) * (u.atk + u.maxMp * 0.15) + (w.hp ?? 0) * u.hp + (w.mp ?? 0) * u.mp + (w.maxHp ?? 0) * u.maxHp;

/** 적 하나가 이 기술을 쓰게 한다 */
function threaten(u: Unit, skill: MobSkillId, target?: string): void {
  u.plan = { kind: 'skill', skill, target };
}

describe('새 기술을 배우는 때', () => {
  it('직업마다 12·15·19·23레벨에 하나씩 배운다', () => {
    for (const c of CLASS_IDS) expect(CLASSES[c].skills.map((id) => SKILLS[id].learn).slice(4), c).toEqual([12, 15, 19, 23]);
  });
});

describe('드는 마력', () => {
  it('명령 칸에 적는 만큼 실제로 든다. 비율로 태우는 기술은 남은 마력에 따라 달라진다', () => {
    for (const s of Object.values(SKILLS).filter((x) => x.mp > 0)) {
      for (const share of [1, 0.5]) {
        const b = yard([s.cls, s.cls === 'warrior' ? 'mage' : 'warrior']);
        const [u, mate] = living(b, 'ally') as [Unit, Unit];
        u.mp = Math.round(u.maxMp * share);
        if (s.target === 'fallen') mate.hp = 0;
        if (s.prey) foe(b).hp = Math.floor(foe(b).maxHp * s.prey);
        const to = s.target === 'enemy' ? foe(b) : s.target === 'fallen' || s.target === 'ally' ? mate : undefined;
        const order = cast(u, s.id, to);
        const [before, want] = [u.mp, mpSpend(u, s.id)];
        const paid = all(still(b, { [s.cls]: order }), 'mp').find((e) => e.uid === u.uid)!;
        expect(before - paid.mp, `${s.name} ${before}`).toBe(want);
      }
    }
  });

  it('비율로 태우는 기술도 마력이 모자라면 있어야 하는 만큼을 적는다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    u.mp = mpCost(u, 'hell') - 1;
    expect(mpSpend(u, 'hell')).toBe(mpCost(u, 'hell'));
    u.mp = mpCost(u, 'hell');
    expect(mpSpend(u, 'hell')).toBe(u.mp);
  });
});

describe('전사', () => {
  it('호령은 느린 전사도 먼저 외쳐, 뒷줄을 노리던 적까지 끌어온다', () => {
    const b = yard(['warrior', 'mage'], [FRONT, BACK]);
    const u = hero(b, 'warrior');
    u.spd = 1;
    for (const f of foes(b)) threaten(f, 'lostfire', 'mage');
    const ev = turn(b, { warrior: cast(u, 'roar') });
    expect(all(ev, 'mobskill').map((e) => e.targets)).toEqual([['warrior'], ['warrior']]);
  });

  it('호령하는 동안 덜 다친다', () => {
    const taken = (loud: boolean): number => {
      const b = yard(['warrior']);
      const u = hero(b, 'warrior');
      foe(b).atk = 300;
      threaten(foe(b), 'lostfire');
      return damage(turn(b, loud ? { warrior: cast(u, 'roar') } : {}), u)[0]!;
    };
    expect(near(taken(true) / taken(false), STATUSES.taunt.takes)).toBe(true);
  });

  it('땅울림은 뒷줄까지 모두 때린다', () => {
    const b = yard(['warrior'], [FRONT, FRONT, BACK]);
    const u = hero(b, 'warrior');
    const ev = turn(b, { warrior: cast(u, 'quake') });
    for (const f of foes(b)) expect(near(damage(ev, f)[0]!, worth(u, SKILLS.quake.blow!))).toBe(true);
  });

  it('피의맹세는 체력을 내고 베며, 준 피해의 일부를 되찾는다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    const full = u.hp;
    const first = turn(b, { warrior: cast(u, 'oath', foe(b)) });
    expect(damage(first, u, 'cost')[0]! / full).toBeCloseTo(SKILLS.oath.hpCost!, 2);
    expect(near(damage(first, foe(b))[0]!, full * SKILLS.oath.blow!.hp!)).toBe(true);
    u.hp = 100;
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(all(ev, 'heal')[0]!.amount).toBe(Math.round(damage(ev, foe(b))[0]! * STATUSES.vamp.by));
  });

  it('하늘베기는 체력을 깎지 않는다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    const ev = turn(b, { warrior: cast(u, 'skysplit', foe(b)) });
    expect(damage(ev, u, 'cost')).toEqual([]);
    expect(near(damage(ev, foe(b))[0]!, worth(u, SKILLS.skysplit.blow!))).toBe(true);
  });
});

describe('도적', () => {
  it('독칼을 바르면 기본 공격과 월영보, 매복의 칼에만 독이 묻는다', () => {
    const poisoned = (skill: SkillId | null): boolean => {
      const b = yard(['rogue']);
      const u = hero(b, 'rogue');
      turn(b, { rogue: cast(u, 'venom', foe(b)) });
      expect(has(foe(b), 'poison')).toBe(true);
      foe(b).status = {};
      turn(b, { rogue: skill ? cast(u, skill, foe(b)) : hit(foe(b)) });
      return has(foe(b), 'poison');
    };
    expect([null, 'backstab', 'hide', 'dance', 'vital'].map((s) => poisoned(s as SkillId | null))).toEqual([true, true, true, false, false]);
  });

  it('연막은 먼저 터지고, 모두가 더 피한다', () => {
    let missed = 0;
    for (let seed = 1; seed <= 120; seed++) {
      const b = yard(['rogue', 'warrior'], [FRONT], seed);
      const u = hero(b, 'rogue');
      u.spd = 1;
      threaten(foe(b), 'howl');
      missed += all(turn(b, { rogue: cast(u, 'smoke') }), 'miss').length;
    }
    // 저마다 조금씩 피하던 몫이 더해진다
    expect(missed / 240).toBeGreaterThan(STATUSES.dodge.by - 0.08);
    expect(missed / 240).toBeLessThan(STATUSES.dodge.by + 0.15);
  });

  it('급소베기는 뒷줄까지 닿아 반드시 치명타가 된다', () => {
    const b = yard(['rogue'], [FRONT, BACK]);
    const u = hero(b, 'rogue');
    const back = foe(b, 1);
    const ev = turn(b, { rogue: cast(u, 'vital', back) });
    expect(all(ev, 'damage').find((e) => e.uid === back.uid)).toMatchObject({ crit: true });
    expect(near(damage(ev, back)[0]!, worth(u, SKILLS.vital.blow!) * 1.5)).toBe(true);
  });

  it('급소베기는 기를 모으던 적을 끊는다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['onefoot'] });
    calm(b);
    Object.assign(foe(b), { spd: 1, charging: { skill: 'stomp', target: 'rogue' }, plan: { kind: 'skill', skill: 'stomp', target: 'rogue' } });
    const ev = turn(b, { rogue: cast(hero(b, 'rogue'), 'vital', foe(b)) });
    expect(all(ev, 'interrupt').map((e) => e.uid)).toEqual([foe(b).uid]);
    expect(all(ev, 'mobskill')).toEqual([]);
  });

  it('분신은 기본 공격을 한 번 더 한다', () => {
    const b = yard(['rogue']);
    const u = hero(b, 'rogue');
    turn(b, { rogue: cast(u, 'shadow') });
    const [first, second, ...rest] = damage(still(b, { rogue: hit(foe(b)) }), foe(b));
    expect(near(second! / first!, STATUSES.echo.by)).toBe(true);
    expect(rest).toEqual([]);
  });

  it('분신은 기술도 한 번 더 쓰지만 값은 한 번만 치른다', () => {
    const b = yard(['rogue']);
    const u = hero(b, 'rogue');
    turn(b, { rogue: cast(u, 'shadow') });
    const ev = still(b, { rogue: cast(u, 'dance', foe(b)) });
    const [first, second] = damage(ev, foe(b));
    expect(near(second! / first!, STATUSES.echo.by)).toBe(true);
    expect(all(ev, 'skill').map((e) => e.echo ?? false)).toEqual([false, true]);
    expect(damage(ev, u, 'cost')).toHaveLength(1);
  });
});

describe('주술사', () => {
  it('벼락은 뒷줄까지 모두 때린다', () => {
    const b = yard(['mage'], [FRONT, BACK, BACK]);
    const ev = turn(b, { mage: cast(hero(b, 'mage'), 'thunder') });
    expect(foes(b).map((f) => damage(ev, f).length)).toEqual([1, 1, 1]);
  });

  it('서릿발을 맞으면 맨 나중에 움직인다', () => {
    const b = yard(['mage', 'warrior'], [FRONT, FRONT]);
    const [cold, other] = [foe(b, 0), foe(b, 1)];
    turn(b, { mage: cast(hero(b, 'mage'), 'frost', cold) });
    cold.spd = 900;
    for (const f of [cold, other]) Object.assign(f, { plan: { kind: 'attack' }, stance: 'first' });
    const order = all(turn(b), 'act').map((e) => e.uid);
    expect(order.at(-1)).toBe(cold.uid);
  });

  it('서릿발을 맞으면 피하지 못한다', () => {
    const b = yard(['warrior']);
    Object.assign(foe(b), { evade: 1 });
    foe(b).status.frost = 2;
    expect(damage(turn(b, { warrior: hit(foe(b)) }), foe(b))).toHaveLength(1);
  });

  it('잔불은 맞은 턴부터 적힌 턴만큼 탄다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    const { turns, blow } = SKILLS.ember.sting!;
    const tick = Math.round(worth(u, blow));
    const burnt = [turn(b, { mage: cast(u, 'ember', foe(b)) }), ...Array.from({ length: turns + 1 }, () => turn(b))].map((ev) => damage(ev, foe(b), 'burn'));
    expect(burnt).toEqual([...Array.from({ length: turns + 1 }, () => [tick]), []]);
  });

  it('별똥별은 다음 턴이 끝날 때 모두에게 떨어진다', () => {
    const b = yard(['mage'], [FRONT, BACK]);
    const u = hero(b, 'mage');
    expect(damage(turn(b, { mage: cast(u, 'meteor') }), foe(b))).toEqual([]);
    const ev = still(b);
    for (const f of foes(b)) expect(near(damage(ev, f)[0]!, worth(u, SKILLS.meteor.blow!))).toBe(true);
  });

  it('별똥별의 예상치는 서로의 지금 자세와 상관없다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    const guess = (['normal', 'assault', 'guard'] as const).map((s) => forecast(b, u, cast(u, 'meteor', foe(b), 1, s)));
    foe(b).stance = 'guard';
    guess.push(forecast(b, u, cast(u, 'meteor', foe(b))));
    foe(b).stance = 'normal';
    expect(new Set(guess).size).toBe(1);
    turn(b, { mage: cast(u, 'meteor', undefined, 1, 'guard') });
    expect(near(damage(still(b), foe(b))[0]!, guess[0]!)).toBe(true);
  });

  it('불씨를 얻은 주술사의 별똥별은 화상을 남긴다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    u.arts = ['ember'];
    turn(b, { mage: cast(u, 'meteor') });
    expect(has(foe(b), 'burn')).toBe(false);
    still(b);
    expect(has(foe(b), 'burn')).toBe(true);
  });

  it('흡혈을 걸어 두면 별똥별로 준 피해에서도 체력을 되찾는다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    turn(b, { mage: cast(u, 'meteor') });
    Object.assign(u, { hp: 10, status: { vamp: 5 } });
    const back = all(still(b), 'heal').filter((e) => e.uid === u.uid);
    expect(back).toHaveLength(1);
    expect(u.hp).toBe(10 + back[0]!.amount);
  });

  it('별똥별은 부른 사람이 쓰러져도 떨어진다', () => {
    const b = yard(['mage', 'warrior']);
    turn(b, { mage: cast(hero(b, 'mage'), 'meteor') });
    hero(b, 'mage').hp = 1;
    Object.assign(foe(b), { atk: 9999, spd: 900 });
    threaten(foe(b), 'lostfire', 'mage');
    const ev = turn(b);
    expect(at(ev, { t: 'down', uid: 'mage' })).toBeGreaterThan(-1);
    expect(damage(ev, foe(b))).toHaveLength(1);
  });
});

describe('도사', () => {
  it('정화는 모두의 나쁜 상태를 씻고 명부의 획도 하나 지운다', () => {
    const b = yard(['taoist', 'warrior']);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    Object.assign(t, { status: { poison: 3 }, sting: { poison: 9 } });
    Object.assign(w, { hp: 100, status: { burn: 3, poison: 3, frost: 3, fear: 3, eaten: 3, curse: 3, double: 3 }, sting: { burn: 9, poison: 9 } });
    w.mem.named = 2;
    const ev = turn(b, { taoist: cast(t, 'purify') });
    expect([Object.keys(w.status), Object.keys(t.status)]).toEqual([['double'], []]);
    expect(all(ev, 'named')).toEqual([{ t: 'named', uid: 'warrior', count: 1 }]);
    expect(w.hp).toBeGreaterThan(200);
  });

  it('소생은 쓰러진 동료를 일으키고, 쓰러진 사람이 없으면 쓰지 못한다', () => {
    const b = yard(['taoist', 'warrior']);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    const order = cast(t, 'revive', w);
    expect(blockedBy(b, t, 'revive')).toMatch(/쓰러진 동료가 없다/);
    w.hp = 0;
    expect(all(turn(b, { taoist: order }), 'revive')).toEqual([{ t: 'revive', uid: 'warrior', hp: Math.round(w.maxHp * SKILLS.revive.raise!) }]);
  });

  it('소생은 숙련마다 설명에 적힌 만큼의 체력으로 일으킨다', () => {
    const shares = [1, 2, 3, 4].map((lv) => {
      const b = yard(['taoist', 'warrior']);
      const w = hero(b, 'warrior');
      w.hp = 0;
      const { hp } = all(turn(b, { taoist: cast(hero(b, 'taoist'), 'revive', w, lv) }), 'revive')[0]!;
      const share = Math.round((hp / w.maxHp) * 100);
      expect(SKILLS.revive.tell(lv), `숙련 ${lv}`).toContain(`${share}%`);
      return share;
    });
    expect(shares[3]).toBeGreaterThan(shares[0]!);
  });

  it('일어난 사람은 쓰러지기 전에 잡았던 자세로 맞지 않는다', () => {
    const b = yard(['taoist', 'warrior']);
    const w = hero(b, 'warrior');
    Object.assign(w, { hp: 0, stance: 'counter', counters: 1 });
    turn(b, { taoist: cast(hero(b, 'taoist'), 'revive', w) });
    expect(w.hp).toBeGreaterThan(0);
    expect(w).toMatchObject({ stance: 'normal', counters: 0 });
  });

  it('강신을 받으면 더 세게 때린다', () => {
    const b = yard(['taoist', 'warrior']);
    const w = hero(b, 'warrior');
    turn(b, { taoist: cast(hero(b, 'taoist'), 'might', w) });
    expect(near(damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]! / w.atk, STATUSES.might.deals)).toBe(true);
  });

  it('천벌은 적의 자세를 무너뜨려 다음 턴까지 1.5배로 맞게 한다', () => {
    const b = yard(['taoist', 'warrior']);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    foe(b).stance = 'guard';
    turn(b, { taoist: cast(t, 'judge', foe(b), 1, 'first'), warrior: hit(foe(b)) });
    expect(near(damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]! / w.atk, 1.5)).toBe(true);
    expect(near(damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]! / w.atk, 1)).toBe(true);
  });

  it('천벌은 주인도 다음 턴까지 무너뜨린다', () => {
    const b = stage({ heroes: ['taoist', 'warrior'], mobs: ['tusk'] });
    calm(b);
    turn(b, { taoist: cast(hero(b, 'taoist'), 'judge', foe(b)) });
    expect(near(damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]! / hero(b, 'warrior').atk, 1.5)).toBe(true);
  });

  it('천벌을 맞은 턴에는 수비하던 적도 막지 못한다', () => {
    const b = yard(['taoist', 'warrior']);
    foe(b).stance = 'guard';
    const ev = turn(b, { taoist: cast(hero(b, 'taoist'), 'judge', foe(b), 1, 'first'), warrior: hit(foe(b)) });
    expect(near(damage(ev, foe(b), 'hit')[0]! / hero(b, 'warrior').atk, 1.5)).toBe(true);
  });
});

describe('모으던 기를 끊는 것', () => {
  /** 기를 모은 적. 터뜨릴 때까지 그대로 둔다 */
  function load(b: Battle): Unit {
    const f = foe(b);
    Object.assign(f, { stance: 'normal', charging: { skill: 'stomp' }, plan: { kind: 'skill', skill: 'stomp' } });
    return f;
  }

  it.each((['shock', 'vital', 'judge', 'quake'] as const).map((id) => [SKILLS[id].name, id] as const))('%s: 모으던 기를 끊는다', (_, id) => {
    const { cls } = SKILLS[id];
    const b = yard([cls]);
    const u = hero(b, cls);
    u.spd = 9999;
    const f = load(b);
    const ev = turn(b, { [cls]: cast(u, id, f) });
    expect(all(ev, 'interrupt').map((e) => e.uid)).toEqual([f.uid]);
    expect(all(ev, 'mobskill')).toEqual([]);
  });

  it('한 번 끊긴 적은 다음 한 번을 버텨 터뜨리고, 터뜨린 뒤에는 다시 끊긴다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    u.spd = 9999;
    const f = foe(b);
    const zap = (): BattleEvent[] => {
      // 앞서 묶인 것이 풀리기를 기다린다
      for (let i = 0; i < 2; i++) still(b);
      load(b);
      u.cooldown = {};
      return turn(b, { mage: cast(u, 'shock', f) });
    };
    const [first, second, third] = [zap(), zap(), zap()].map((ev) => [all(ev, 'interrupt').length, all(ev, 'status').some((e) => e.status === 'stun' && e.on), all(ev, 'mobskill').length]);
    expect(first).toEqual([1, true, 0]);
    // 버티는 동안에는 마비에도 묶이지 않는다
    expect(second).toEqual([0, false, 1]);
    expect(third).toEqual([1, true, 0]);
  });
});

it('매복은 느린 도적이 써도 빠른 적보다 먼저 숨는다', () => {
  const b = yard(['rogue', 'warrior']);
  const [r, f] = [hero(b, 'rogue'), foe(b)];
  r.spd = 1;
  Object.assign(f, { spd: 900, plan: { kind: 'attack', target: r.uid } });
  const ev = turn(b, { rogue: cast(r, 'hide', f) });
  expect(at(ev, { t: 'skill', uid: r.uid })).toBeLessThan(at(ev, { t: 'melee', uid: f.uid }));
  expect(all(ev, 'melee').find((e) => e.uid === f.uid)!.target).toBe('warrior');
});

describe('필살기', () => {
  const FINISHERS = Object.values(SKILLS).filter((s) => s.finisher);

  it.each(FINISHERS.map((s) => [s.name, s] as const))('%s: 갖춘 것이 없을 때, 가득 차서 쓰면 같은 직업의 어느 한 방보다 세다. 숨어서 치는 것까지 견준다', (_, s) => {
    for (const level of [9, 16, 19, 23, 30]) {
      const b = stage({ heroes: [s.cls], mobs: [FRONT], level });
      calm(b);
      const u = hero(b, s.cls);
      const power = (id: SkillId): number => forecast(b, u, cast(u, id, foe(b))) ?? 0;
      const full = power(s.id);
      u.status.hide = 2;
      for (const id of CLASSES[s.cls].skills.filter((x) => x !== s.id && SKILLS[x].blow && SKILLS[x].learn <= level)) {
        expect(full, `${level}레벨 ${SKILLS[id].name}`).toBeGreaterThan(power(id) * 1.2);
      }
    }
  });

  it('회심검무는 급소를 노리는 도적이 장비를 갖추고 끝까지 벼려도 가장 세다. 숨어서 치는 것은 숨는 턴까지 합쳐서 견준다', () => {
    for (const seed of [1, 2, 3, 4]) {
      const r = makeRng(seed);
      const ready = (h: Hero): void => {
        for (const slot of ['weapon', 'armor'] as const) h[slot] = rollGear(r, { tier: 4, loop: 0, classes: ['rogue'], from: 'boss', need: (_, s) => Number(s === slot) });
        h.forge = { weapon: FORGE_MAX, armor: 0 };
      };
      const b = stage({ heroes: ['rogue'], mobs: [FRONT], level: 23, ready });
      const u = hero(b, 'rogue');
      const { crit } = u;
      calm(b);
      Object.assign(u, { arts: ['keeneye'], charm: 'eaglefeather', crit });
      const power = (id: SkillId): number => forecast(b, u, cast(u, id, foe(b))) ?? 0;
      const [full, hide] = [power('dance'), power('hide')];
      u.status.hide = 2;
      for (const id of ['backstab', 'vital'] as const) {
        expect(full, `씨앗 ${seed}, 공격 ${u.atk}, ${SKILLS[id].name}`).toBeGreaterThan(((hide + power(id)) / 2) * 1.2);
      }
      expect(full, `씨앗 ${seed}, 공격 ${u.atk}`).toBeGreaterThan(power('backstab'));
    }
  });

  it.each(FINISHERS.map((s) => [s.name, s] as const))('%s: 준 피해에서 체력을 되찾지 못한다', (_, s) => {
    const b = yard([s.cls, 'taoist']);
    const u = hero(b, s.cls);
    u.leech = 20;
    u.status.vamp = 3;
    const ev = turn(b, { [s.cls]: cast(u, s.id, foe(b)) });
    expect(damage(ev, foe(b))[0]).toBeGreaterThan(0);
    expect(all(ev, 'heal').filter((e) => e.uid === u.uid)).toEqual([]);
  });

  it('회심검무는 마력이 절반은 있어야 나간다', () => {
    const b = yard(['rogue']);
    const u = hero(b, 'rogue');
    u.slots = ['dance'];
    const least = Math.ceil(u.maxMp * SKILLS.dance.least!);
    u.mp = least - 1;
    expect(blockedBy(b, u, 'dance')).toBe('마력 부족');
    expect(mpSpend(u, 'dance')).toBe(least);
    u.mp = least;
    expect(blockedBy(b, u, 'dance')).toBeNull();
    expect(mpSpend(u, 'dance')).toBe(least);
  });

  it('십시일반은 회심검무를 쓴 도적 말고 곁에서 가장 다친 사람을 고친다', () => {
    const b = yard(['rogue', 'taoist', 'warrior']);
    const [u, w] = [hero(b, 'rogue'), hero(b, 'warrior')];
    w.hp = Math.round(w.maxHp * 0.8);
    u.hp = Math.round(u.maxHp * 0.5);
    foe(b).status.curse = 3;
    const healed = all(turn(b, { rogue: cast(u, 'dance', foe(b)) }), 'heal').map((e) => e.uid);
    expect(healed).toEqual([w.uid]);
  });
});

describe('마력을 나누는 기술', () => {
  const POURING = Object.values(SKILLS).filter((s) => s.pours);

  it.each(POURING.map((s) => [s.name, s] as const))('%s: 다른 사람의 마력을 적힌 만큼 채운다. 넘치지는 않는다', (_, s) => {
    for (const empty of [1, 0.1]) {
      const b = yard([s.cls, 'rogue']);
      const [u, mate] = [hero(b, s.cls), hero(b, 'rogue')];
      mate.mp = Math.round(mate.maxMp * (1 - empty));
      const ev = turn(b, { [s.cls]: { ...cast(u, s.id, mate), stance: 'first' } });
      const got = all(ev.slice(at(ev, { t: 'skill', uid: u.uid })), 'mp').find((e) => e.uid === mate.uid)!;
      expect(got.gain, `빈 몫 ${empty}`).toBe(Math.min(Math.round(mate.maxMp * s.pours!), Math.round(mate.maxMp * empty)));
    }
  });

  it.each(POURING.map((s) => [s.name, s] as const))('%s: 저에게 쓰면 마력은 차지 않는다', (_, s) => {
    const b = yard([s.cls, 'rogue']);
    const u = hero(b, s.cls);
    u.mp = Math.round(u.maxMp * 0.5);
    const ev = turn(b, { [s.cls]: cast(u, s.id, u) });
    // 턴이 끝날 때 저절로 도는 마력만 들어온다
    expect(sum(all(ev, 'mp').filter((e) => e.uid === u.uid).map((e) => Math.max(0, e.gain)))).toBeLessThan(u.maxMp * 0.05);
  });
});

describe('상태가 이어지는 턴', () => {
  const GIVING = Object.values(SKILLS).filter((s) => s.gives && s.gives.turns > 0);
  const onSelf = (s: SkillDef): boolean => s.own !== undefined || s.target === 'self' || s.target === 'ally' || s.target === 'allies';

  /** 건 턴 뒤로 몇 턴이나 더 남아 있는지 */
  function lasts(s: SkillDef, lv: number): number {
    const b = yard([s.cls]);
    const u = hero(b, s.cls);
    // 마력이 가득하면 운기를 쓰지 못한다
    u.mp = Math.round(u.maxMp * 0.9);
    const bearer = onSelf(s) ? u : foe(b);
    turn(b, { [s.cls]: cast(u, s.id, bearer === u && !s.own ? u : foe(b), lv) });
    let left = 0;
    for (; has(bearer, s.gives!.status); left++) turn(b);
    return left;
  }

  it.each(GIVING.map((s) => [s.name, s] as const))('%s: 숙련마다 자료에 적힌 만큼 가고, 설명에 적힌 턴과 같다', (_, s) => {
    for (const lv of [1, 2, 3, 4]) {
      expect(lasts(s, lv), `숙련 ${lv}`).toBe(givenTurns(s.gives!, lv));
      // 먼저 걸리거나 제 몸에 거는 기술은 건 턴도 친다
      const written = /(\d+)턴 동안/.exec(s.tell(lv));
      if (written) expect(Number(written[1]), `숙련 ${lv}`).toBe(lasts(s, lv) + (s.swift || s.own ? 1 : 0));
    }
  });

  it('오래가는 기술은 숙련될수록 더 간다', () => {
    for (const s of GIVING.filter((x) => x.gives!.each || x.gives!.ripe)) expect(givenTurns(s.gives!, 4), s.name).toBeGreaterThan(givenTurns(s.gives!, 1));
  });
});

describe('상태마다 하는 일', () => {
  const log = (ev: BattleEvent[], s: StatusId): boolean[] => all(ev, 'status').flatMap((e) => (e.status === s ? [e.on] : []));

  it('아군은 화상과 독만으로 쓰러지지 않는다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    Object.assign(u, { hp: 5, status: { burn: 3, poison: 3 }, sting: { burn: 50, poison: 50 } });
    expect(all(turn(b), 'down')).toEqual([]);
    expect(u.hp).toBe(1);
  });

  it('쓰러져 있던 사람도 주인을 이긴 경험은 얻는다. 일어나지는 않는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['tusk'], boss: 'tusk', level: 5 });
    const down = hero(b, 'warrior');
    down.hp = 0;
    Object.assign(foe(b), { hp: 1, evade: 0 });
    const ev = turn(b, { rogue: hit(foe(b)) });
    expect(b.over).toBe('win');
    expect(all(ev, 'exp').map((e) => e.uid).sort()).toEqual(['rogue', 'warrior']);
    expect(down.hp).toBe(0);
    // 레벨이 올라도 누워 있는 사람에게 체력이 찼다고 하지 않는다
    const grown = all(ev, 'log').map((e) => e.text).filter((t) => t.includes('레벨이 되었다'));
    expect(grown.map((t) => t.includes('가득 찼다'))).toEqual(grown.map((t) => !t.startsWith(down.name)));
    expect(grown.some((t) => t.startsWith(down.name))).toBe(true);
  });

  it('보통 싸움에서는 서 있는 사람만 경험을 얻는다', () => {
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['hopper'], level: 5 });
    hero(b, 'warrior').hp = 0;
    Object.assign(foe(b), { hp: 1, evade: 0 });
    expect(all(turn(b, { rogue: hit(foe(b)) }), 'exp').map((e) => e.uid)).toEqual(['rogue']);
  });

  it('적은 독으로 쓰러지고 경험치도 준다', () => {
    const b = yard(['warrior'], [FRONT, FRONT]);
    Object.assign(foe(b), { hp: 5, status: { poison: 3 }, sting: { poison: 50 } });
    const ev = turn(b);
    expect(at(ev, { t: 'down', uid: foe(b).uid })).toBeGreaterThan(-1);
    expect(all(ev, 'exp')).toHaveLength(1);
  });

  it('화상은 더 센 쪽이 남는다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    Object.assign(foe(b), { status: { burn: 2 }, sting: { burn: 5000 } });
    expect(damage(turn(b, { mage: cast(u, 'ember', foe(b)) }), foe(b), 'burn')).toEqual([5000]);
  });

  it('겁먹으면 자세를 바꾸지 못하고 30% 약해진다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    u.status.fear = 2;
    const ev = turn(b, { warrior: hit(foe(b), 'assault') });
    expect(u.stance).toBe('normal');
    expect(near(damage(ev, foe(b))[0]! / u.atk, 0.7)).toBe(true);
  });

  it('겁먹은 사람의 예상 피해는 고른 자세와 상관없이 같다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    u.status.fear = 2;
    const guess = (['normal', 'assault', 'guard'] as const).map((s) => forecast(b, u, hit(foe(b), s)));
    expect(new Set(guess).size).toBe(1);
  });

  it('겁먹거나 무너진 적은 다음 턴에도 자세를 잡지 못한다', () => {
    for (const s of ['fear', 'broken'] as const) {
      const seen = new Set<StanceId>();
      for (let seed = 1; seed <= 40; seed++) {
        // 자라는 거의 언제나 반격이나 수비 자세를 잡는다
        const b = stage({ heroes: ['taoist'], mobs: ['turtle'], seed });
        foe(b).status[s] = 3;
        turn(b);
        expect(has(foe(b), s)).toBe(true);
        seen.add(foe(b).stance);
      }
      expect([...seen], s).toEqual(['normal']);
    }
  });

  it('느려진 사람은 누가 무슨 자세를 잡든 맨 나중이고, 먼저 걸리는 기술은 언제나 맨 먼저다', () => {
    const b = yard(['warrior', 'taoist']);
    const [w, t] = [hero(b, 'warrior'), hero(b, 'taoist')];
    const swift = cast(t, 'vajra').cmd;
    for (const mine of STANCE_IDS) {
      for (const other of STANCE_IDS) {
        expect(turnOf(b, t, mine, swift), `${mine} ${other}`).toBeGreaterThan(turnOf(b, w, other));
        const cold = { ...w, status: { frost: 2 } };
        expect(turnOf(b, cold, mine), `${mine} ${other}`).toBeLessThan(turnOf(b, t, other));
      }
    }
  });

  it('무기를 삼켜지면 힘이 절반이 된다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    u.status.eaten = 2;
    expect(near(damage(turn(b, { warrior: hit(foe(b)) }), foe(b))[0]! / u.atk, 0.5)).toBe(true);
  });

  it('늪메기가 끌어내면 앞줄로 나왔다가 제자리로 돌아간다', () => {
    const b = stage({ heroes: ['warrior', 'mage', 'taoist'], mobs: ['drowned'] });
    calm(b);
    const t = hero(b, 'taoist');
    const home = t.lane;
    threaten(foe(b), 'drag', 'taoist');
    expect(all(turn(b), 'row')).toEqual([{ t: 'row', uid: 'taoist', row: 0, lane: 1 }]);
    const later = [turn(b), turn(b)].map((ev) => all(ev, 'row'));
    expect(later).toEqual([[], [{ t: 'row', uid: 'taoist', row: 1, lane: home }]]);
  });

  /** 도사를 앞줄로 끌어낸 뒤 선 사람들의 자리. 겹치면 화면에서 두 사람이 포개진다 */
  const spots = (b: Battle): string[] => living(b, 'ally').map((u) => `${u.row}/${u.lane}`);

  it('쓰러졌던 사람이 일어나도 끌려 나온 사람과 포개지지 않는다', () => {
    const b = yard(['warrior', 'taoist', 'mage']);
    hero(b, 'warrior').hp = 0;
    threaten(foe(b), 'drag', 'mage');
    turn(b, { taoist: cast(hero(b, 'taoist'), 'revive', hero(b, 'warrior'), 1, 'guard') });
    expect(new Set(spots(b)).size).toBe(3);
  });

  it('네 사람 가운데 둘이 끌려 나와도 포개지지 않는다', () => {
    const b = yard(CLASS_IDS, [FRONT, FRONT]);
    threaten(foe(b, 0), 'drag', 'mage');
    threaten(foe(b, 1), 'drag', 'taoist');
    turn(b);
    expect(new Set(spots(b)).size).toBe(4);
  });

  it('묶였던 사람을 곧바로 또 묶지는 못한다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    let held = 0;
    for (let i = 0; i < 4; i++) {
      foe(b).spd = 900;
      threaten(foe(b), 'coil', 'warrior');
      held += log(turn(b), 'stun').filter(Boolean).length;
    }
    expect(u.hp).toBeGreaterThan(0);
    expect(held).toBe(1);
  });

  it('금강불괴 중에는 이미 묻은 독과 화상도 아프지 않다', () => {
    const b = yard(['taoist']);
    const u = hero(b, 'taoist');
    Object.assign(u, { status: { burn: 3, poison: 3 }, sting: { burn: 50, poison: 50 } });
    const burnt = (ev: BattleEvent[]): number[] => [...damage(ev, u, 'burn'), ...damage(ev, u, 'poison')];
    expect(burnt(still(b, { taoist: cast(u, 'vajra') }))).toEqual([]);
    expect(burnt(still(b))).toEqual([50, 50]);
  });

  it('불에 약한 불가살이는 화상에도 1.5배로 아프다', () => {
    const b = stage({ heroes: ['mage'], mobs: ['bulgasari'] });
    calm(b);
    foe(b).form = 1;
    Object.assign(foe(b), { status: { burn: 2 }, sting: { burn: 1000 } });
    expect(damage(turn(b), foe(b), 'burn')).toEqual([1500]);
    const u = hero(b, 'mage');
    const order = cast(u, 'ember', foe(b));
    const hot = forecast(b, u, order)!;
    foe(b).mob = 'rat';
    expect(near(hot / forecast(b, u, order)!, 1.5, 0.01)).toBe(true);
  });

  it('금강불괴 중에는 화상과 겁도 묻지 않는다', () => {
    const b = yard(['taoist'], [FRONT, FRONT]);
    threaten(foe(b, 0), 'catchfire');
    threaten(foe(b, 1), 'facesteal');
    const u = hero(b, 'taoist');
    turn(b, { taoist: cast(u, 'vajra') });
    expect(Object.keys(u.status)).toEqual([]);
  });

  it('홀리면 고른 명령 대신 넋을 놓거나 동료를 친다', () => {
    let struck = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const b = yard(['warrior', 'rogue'], [FRONT], seed);
      hero(b, 'warrior').status.charm = 2;
      const ev = turn(b, { warrior: hit(foe(b)) });
      expect(damage(ev, foe(b))).toEqual([]);
      struck += sum(damage(ev, hero(b, 'rogue'))) > 0 ? 1 : 0;
    }
    expect(struck).toBeGreaterThan(10);
    expect(struck).toBeLessThan(38);
  });

  it('쓰러지면 걸려 있던 상태가 모두 사라진다', () => {
    const b = yard(['warrior', 'taoist']);
    const w = hero(b, 'warrior');
    Object.assign(w, { hp: 1, status: { vamp: 4, burn: 3 }, sting: { burn: 9 } });
    Object.assign(foe(b), { atk: 9999, plan: { kind: 'attack' } });
    turn(b);
    expect(w).toMatchObject({ hp: 0, status: {}, sting: {} });
  });

  it('숨은 전사는 호령했어도 적을 끌어오지 못한다', () => {
    const b = yard(['warrior', 'mage']);
    Object.assign(hero(b, 'warrior').status, { taunt: 2, hide: 2 });
    threaten(foe(b), 'lostfire');
    expect(all(turn(b), 'mobskill')[0]!.targets).toEqual(['mage']);
  });

  it('기를 모으지 않던 적은 급소베기를 맞아도 하던 일을 한다', () => {
    const b = yard(['rogue']);
    threaten(foe(b), 'lostfire');
    foe(b).spd = 1;
    const ev = turn(b, { rogue: does(cast(hero(b, 'rogue'), 'vital', foe(b)).cmd) });
    expect(all(ev, 'interrupt')).toEqual([]);
    expect(all(ev, 'mobskill')).toHaveLength(1);
  });
});
