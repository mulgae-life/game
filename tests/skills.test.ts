import { describe, expect, it } from 'vitest';
import { blockedBy, forecast, has, living } from '../src/core/battle';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { SKILLS } from '../src/data/skills';
import type { Battle, BattleEvent, ClassId, MobSkillId, SkillId, StatusId, Unit } from '../src/core/types';
import { all, at, calm, cast, damage, does, foe, foes, hero, hit, near, stage, still, sum, turn } from './kit';

const FRONT = 'lostwarrior';
const BACK = 'lostmage';

/** 가만히 있는 적 앞에 선 일행 */
function yard(heroes: ClassId[], mobs: (typeof FRONT | typeof BACK)[] = [FRONT], seed = 7): Battle {
  const b = stage({ heroes, mobs, seed });
  calm(b);
  return b;
}

/** 적 하나가 이 기술을 쓰게 한다 */
function threaten(u: Unit, skill: MobSkillId, target?: string): void {
  u.plan = { kind: 'skill', skill, target };
}

describe('새 기술을 배우는 때', () => {
  it('직업마다 12·15·19·23레벨에 하나씩 배운다', () => {
    for (const c of CLASS_IDS) expect(CLASSES[c].skills.map((id) => SKILLS[id].learn).slice(4), c).toEqual([12, 15, 19, 23]);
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

  it('호령하는 동안 35% 덜 다친다', () => {
    const taken = (loud: boolean): number => {
      const b = yard(['warrior']);
      const u = hero(b, 'warrior');
      foe(b).atk = 300;
      threaten(foe(b), 'lostfire');
      return damage(turn(b, loud ? { warrior: cast(u, 'roar') } : {}), u)[0]!;
    };
    expect(near(taken(true) / taken(false), 0.65)).toBe(true);
  });

  it('땅울림은 뒷줄까지 모두 때린다', () => {
    const b = yard(['warrior'], [FRONT, FRONT, BACK]);
    const u = hero(b, 'warrior');
    const ev = turn(b, { warrior: cast(u, 'quake') });
    for (const f of foes(b)) expect(near(damage(ev, f)[0]!, u.atk * 1.9)).toBe(true);
  });

  it('피의맹세는 체력 20%를 내고, 준 피해의 35%를 되찾는다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    const full = u.hp;
    const cost = damage(turn(b, { warrior: cast(u, 'oath') }), u, 'cost')[0]!;
    expect(cost / full).toBeCloseTo(0.2, 2);
    u.hp = 100;
    const ev = turn(b, { warrior: hit(foe(b)) });
    expect(all(ev, 'heal')[0]!.amount).toBe(Math.round(damage(ev, foe(b))[0]! * 0.35));
  });

  it('하늘베기는 체력을 깎지 않는다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    const ev = turn(b, { warrior: cast(u, 'skysplit', foe(b)) });
    expect(damage(ev, u, 'cost')).toEqual([]);
    expect(near(damage(ev, foe(b))[0]!, u.maxHp * 0.7 + u.atk * 2.5)).toBe(true);
  });
});

describe('도적', () => {
  it('독칼은 기본 공격과 월영보에만 독을 묻힌다', () => {
    const poisoned = (skill: SkillId | null): boolean => {
      const b = yard(['rogue']);
      const u = hero(b, 'rogue');
      turn(b, { rogue: cast(u, 'venom') });
      turn(b, { rogue: skill ? cast(u, skill, foe(b)) : hit(foe(b)) });
      return has(foe(b), 'poison');
    };
    expect([null, 'backstab', 'dance', 'vital'].map((s) => poisoned(s as SkillId | null))).toEqual([true, true, false, false]);
  });

  it('연막은 먼저 터지고, 모두가 절반쯤 피한다', () => {
    let missed = 0;
    for (let seed = 1; seed <= 120; seed++) {
      const b = yard(['rogue', 'warrior'], [FRONT], seed);
      const u = hero(b, 'rogue');
      u.spd = 1;
      threaten(foe(b), 'howl');
      missed += all(turn(b, { rogue: cast(u, 'smoke') }), 'miss').length;
    }
    expect(missed / 240).toBeGreaterThan(0.35);
    expect(missed / 240).toBeLessThan(0.55);
  });

  it('급소베기는 뒷줄까지 닿아 반드시 치명타가 된다', () => {
    const b = yard(['rogue'], [FRONT, BACK]);
    const u = hero(b, 'rogue');
    const back = foe(b, 1);
    const ev = turn(b, { rogue: cast(u, 'vital', back) });
    expect(all(ev, 'damage').find((e) => e.uid === back.uid)).toMatchObject({ crit: true });
    expect(near(damage(ev, back)[0]!, u.atk * 2.4 * 1.5)).toBe(true);
  });

  it('급소베기는 기를 모으던 적을 끊는다', () => {
    const b = stage({ heroes: ['rogue'], mobs: ['onefoot'] });
    calm(b);
    Object.assign(foe(b), { spd: 1, charging: { skill: 'stomp', target: 'rogue' }, plan: { kind: 'skill', skill: 'stomp', target: 'rogue' } });
    const ev = turn(b, { rogue: cast(hero(b, 'rogue'), 'vital', foe(b)) });
    expect(all(ev, 'interrupt').map((e) => e.uid)).toEqual([foe(b).uid]);
    expect(all(ev, 'mobskill')).toEqual([]);
  });

  it('분신은 기본 공격을 절반 힘으로 한 번 더 한다', () => {
    const b = yard(['rogue']);
    const u = hero(b, 'rogue');
    turn(b, { rogue: cast(u, 'shadow') });
    const [first, second, ...rest] = damage(still(b, { rogue: hit(foe(b)) }), foe(b));
    expect(near(second! / first!, 0.5)).toBe(true);
    expect(rest).toEqual([]);
  });

  it('분신은 기술도 한 번 더 쓰지만 값은 한 번만 치른다', () => {
    const b = yard(['rogue']);
    const u = hero(b, 'rogue');
    turn(b, { rogue: cast(u, 'shadow') });
    const ev = still(b, { rogue: cast(u, 'dance', foe(b)) });
    const [first, second] = damage(ev, foe(b));
    expect(near(second! / first!, 0.5)).toBe(true);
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

  it('잔불은 4턴 동안 탄다', () => {
    const b = yard(['mage']);
    const u = hero(b, 'mage');
    const burnt = [turn(b, { mage: cast(u, 'ember', foe(b)) }), turn(b), turn(b), turn(b), turn(b)].map((ev) => damage(ev, foe(b), 'burn'));
    const tick = Math.round((u.atk + u.maxMp * 0.15) * 0.9);
    expect(burnt).toEqual([[tick], [tick], [tick], [tick], []]);
  });

  it('별똥별은 다음 턴이 끝날 때 모두에게 떨어진다', () => {
    const b = yard(['mage'], [FRONT, BACK]);
    const u = hero(b, 'mage');
    expect(damage(turn(b, { mage: cast(u, 'meteor') }), foe(b))).toEqual([]);
    const ev = still(b);
    for (const f of foes(b)) expect(near(damage(ev, f)[0]!, (u.atk + u.maxMp * 0.15) * 4)).toBe(true);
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
  it('정화는 나쁜 상태를 모두 씻고 명부의 획도 하나 지운다', () => {
    const b = yard(['taoist', 'warrior']);
    const w = hero(b, 'warrior');
    Object.assign(w, { hp: 100, status: { burn: 3, poison: 3, frost: 3, fear: 3, eaten: 3, curse: 3, double: 3 }, sting: { burn: 9, poison: 9 } });
    w.mem.named = 2;
    const ev = turn(b, { taoist: cast(hero(b, 'taoist'), 'purify', w) });
    expect(Object.keys(w.status)).toEqual(['double']);
    expect(all(ev, 'named')).toEqual([{ t: 'named', uid: 'warrior', count: 1 }]);
    expect(w.hp).toBeGreaterThan(200);
  });

  it('소생은 쓰러진 동료를 체력 40%로 일으키고, 쓰러진 사람이 없으면 쓰지 못한다', () => {
    const b = yard(['taoist', 'warrior']);
    const [t, w] = [hero(b, 'taoist'), hero(b, 'warrior')];
    const order = cast(t, 'revive', w);
    expect(blockedBy(b, t, 'revive')).toMatch(/쓰러진 동료가 없다/);
    w.hp = 0;
    expect(all(turn(b, { taoist: order }), 'revive')).toEqual([{ t: 'revive', uid: 'warrior', hp: Math.round(w.maxHp * 0.4) }]);
  });

  it('강신을 받으면 40% 더 세게 때린다', () => {
    const b = yard(['taoist', 'warrior']);
    const w = hero(b, 'warrior');
    turn(b, { taoist: cast(hero(b, 'taoist'), 'might', w) });
    expect(near(damage(still(b, { warrior: hit(foe(b)) }), foe(b))[0]! / w.atk, 1.4)).toBe(true);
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

describe('상태가 이어지는 턴', () => {
  /** 건 턴 뒤로 몇 턴이나 더 남아 있는지 */
  function lasts(cls: ClassId, skill: SkillId, s: StatusId, on: 'self' | 'foe', lv = 1): number {
    const b = yard([cls]);
    const u = hero(b, cls);
    turn(b, { [cls]: cast(u, skill, on === 'self' ? u : foe(b), lv) });
    let left = 0;
    for (; has(on === 'self' ? u : foe(b), s); left++) turn(b);
    return left;
  }

  // 설명에 적힌 턴 수. 먼저 걸리는 기술은 건 턴도 친다
  it.each([
    ['warrior', 'roar', 'taunt', 'self', 2 - 1],
    ['warrior', 'oath', 'vamp', 'self', 4],
    ['rogue', 'venom', 'venom', 'self', 4],
    ['rogue', 'smoke', 'dodge', 'self', 2 - 1],
    ['rogue', 'shadow', 'echo', 'self', 3],
    ['mage', 'frost', 'frost', 'foe', 2],
    ['taoist', 'might', 'might', 'self', 3],
    ['taoist', 'curse', 'curse', 'foe', 5],
  ] as const)('%s의 %s', (cls, skill, s, on, want) => {
    expect(lasts(cls, skill, s, on)).toBe(want);
  });

  it('통달하면 한 턴 더 간다', () => {
    expect(lasts('warrior', 'oath', 'vamp', 'self', 3)).toBe(5);
    expect(lasts('mage', 'frost', 'frost', 'foe', 3)).toBe(3);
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
    const b = stage({ heroes: ['warrior', 'rogue'], mobs: ['rabbit'], level: 5 });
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

  it('무기를 삼켜지면 힘이 절반이 된다', () => {
    const b = yard(['warrior']);
    const u = hero(b, 'warrior');
    u.status.eaten = 2;
    expect(near(damage(turn(b, { warrior: hit(foe(b)) }), foe(b))[0]! / u.atk, 0.5)).toBe(true);
  });

  it('물귀신이 끌어내면 앞줄로 나왔다가 제자리로 돌아간다', () => {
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
