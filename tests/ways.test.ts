import { describe, expect, it } from 'vitest';
import { blockedBy, has, inkCost, mpCost, poisonTick } from '../src/core/battle';
import { countered } from '../src/core/battle/heroes';
import { artsOf, titleOf, wayFlag } from '../src/core/party';
import { ARTS, CLASS_IDS, CLASSES, SPIRITS } from '../src/data/classes';
import { SKILLS } from '../src/data/skills';
import type { ArtId, Battle, BattleEvent, ClassId, MobId } from '../src/core/types';
import { all, calm, cast, damage, foe, foes, hero, hit, near, stage, still, turn } from './kit';

const FRONT = 'lostwarrior';
const BACK = 'lostmage';

/** 맨 앞사람이 이 재주를 익힌 일행과 가만히 있는 적 */
function versed(art: ArtId, heroes: ClassId[], mobs: MobId[] = [FRONT]): Battle {
  const b = stage({ heroes, mobs });
  calm(b);
  hero(b, heroes[0]!).arts = [art];
  return b;
}

describe('승급의 갈래', () => {
  it('승급마다 두 갈래가 있고, 재주는 겹치지 않는다', () => {
    const arts = CLASS_IDS.flatMap((c) => CLASSES[c].ranks.flat().map((w) => w.art));
    expect(new Set(arts).size).toBe(arts.length);
    // 띠의 신에게서 받는 기운은 승급으로 얻지 않는다
    expect(new Set(arts)).toEqual(new Set(Object.keys(ARTS).filter((id) => !(id in SPIRITS))));
    const names = CLASS_IDS.flatMap((c) => [CLASSES[c].name, ...CLASSES[c].ranks.flat().map((w) => w.name)]);
    expect(new Set(names).size).toBe(names.length);
  });

  it('깃발이 없으면 첫째 갈래, 있으면 둘째 갈래의 이름과 재주를 지닌다', () => {
    for (const cls of CLASS_IDS) {
      const { ranks } = CLASSES[cls];
      const h = { cls, rank: 2, mastery: {} } as const;
      expect(artsOf(h, [])).toEqual(ranks.map((pair) => pair[0].art));
      expect(artsOf(h, [wayFlag(cls, 0)])).toEqual([ranks[0][1].art, ranks[1][0].art]);
      expect(artsOf(h, [wayFlag(cls, 0), wayFlag(cls, 1)])).toEqual(ranks.map((pair) => pair[1].art));
      expect(titleOf(h, [wayFlag(cls, 1)])).toBe(ranks[1][1].name);
      // 아직 오르지 않은 승급의 깃발은 보지 않는다
      expect(artsOf({ cls, rank: 1 }, [wayFlag(cls, 1)])).toEqual([ranks[0][0].art]);
    }
  });

  it('되갚기는 앞줄 모두를 되받아치고, 한 턴에 적힌 만큼 이어진다', () => {
    const b = versed('riposte', ['warrior'], [FRONT, FRONT, BACK]);
    const u = hero(b, 'warrior');
    Object.assign(u, { hp: 1_000_000, maxHp: 1_000_000 });
    for (const f of foes(b)) Object.assign(f, { stance: 'normal', atk: 10, plan: f.row === 0 ? { kind: 'attack', target: u.uid } : { kind: 'idle' } });
    const ev = turn(b, { warrior: hit(foe(b), 'counter') });
    const [a, c, back] = foes(b).map((f) => damage(ev, f, 'hit').length);
    // 둘이 한 번씩 때렸으므로 앞줄은 두 번씩 맞고, 뒷줄은 맞지 않는다
    expect([a, c, back]).toEqual([2, 2, 0]);
    // 적힌 수보다 많이 맞아도 거기까지만 되받아친다
    Object.assign(u, { stance: 'counter', counters: 0 });
    const more: BattleEvent[] = [];
    for (let i = 0; i < ARTS.riposte.by + 2; i++) countered(b, more, foe(b), u);
    expect(damage(more, foe(b), 'hit')).toHaveLength(ARTS.riposte.by);
  });

  it('배수진은 다칠수록 체력을 거는 기술을 세게 한다', () => {
    const power = (arts: ArtId[], share: number): number => {
      const b = stage({ heroes: ['warrior'], mobs: [FRONT] });
      calm(b);
      const u = hero(b, 'warrior');
      Object.assign(u, { arts, hp: Math.round(u.maxHp * share) });
      return damage(still(b, { warrior: cast(u, 'taegeuk', foe(b)) }), foe(b), 'skill')[0]! / u.maxHp;
    };
    for (const share of [0.1, 0.5]) expect(near(power(['laststand'], share), 1 + ARTS.laststand.by * (1 - share), 0.08), `${share}`).toBe(true);
    expect(near(power([], 0.1), 0.1, 0.1)).toBe(true);
    // 멀쩡할 때는 다르지 않다
    expect(near(power(['laststand'], 1), power([], 1), 0.01)).toBe(true);
  });

  it('번지는 독은 겹겹이 쌓이고, 중독된 적이 쓰러지면 옮는다', () => {
    const b = versed('contagion', ['rogue'], [FRONT, FRONT, BACK]);
    const u = hero(b, 'rogue');
    const tick = Math.round(poisonTick(u));
    still(b, { rogue: cast(u, 'venom', foe(b)) });
    expect(near(foe(b).sting.poison!, tick, 0.02)).toBe(true);
    still(b, { rogue: hit(foe(b)) });
    still(b, { rogue: hit(foe(b)) });
    expect(near(foe(b).sting.poison!, tick * ARTS.contagion.by, 0.02)).toBe(true);
    foe(b).hp = 1;
    const rest = foe(b).sting.poison!;
    still(b, { rogue: hit(foe(b)) });
    for (const f of foes(b).slice(1)) expect(f.sting.poison, f.name).toBe(rest);
  });

  it('감쪽같이는 적을 쓰러뜨리면 다시 숨는다', () => {
    const b = versed('vanish', ['rogue'], [FRONT, FRONT]);
    const u = hero(b, 'rogue');
    still(b, { rogue: hit(foe(b)) });
    expect(has(u, 'hide')).toBe(false);
    foe(b).hp = 1;
    still(b, { rogue: hit(foe(b)) });
    expect(has(u, 'hide')).toBe(true);
  });

  it('감쪽같이는 되받아치거나 합격기로 쓰러뜨려도 듣는다', () => {
    const back = versed('vanish', ['rogue'], [FRONT, FRONT]);
    Object.assign(hero(back, 'rogue'), { hp: 1_000_000, maxHp: 1_000_000 });
    Object.assign(foe(back), { hp: 1, atk: 10, stance: 'normal', plan: { kind: 'attack' } });
    turn(back, { rogue: hit(foe(back), 'counter') });
    expect([foe(back).hp, has(hero(back, 'rogue'), 'hide')]).toEqual([0, true]);

    // 누가 먼저 나섰든 함께 쓰러뜨린 것이다
    for (const [by, mate] of [['rogue', 'warrior'], ['warrior', 'rogue']] as const) {
      const b = versed('vanish', ['rogue', 'warrior'], [FRONT, FRONT]);
      foe(b).hp = 1;
      b.momentum = 100;
      still(b, { [by]: { stance: 'normal', cmd: { kind: 'combo', combo: 'cross', mate, target: foe(b).uid } } });
      expect([foe(b).hp, has(hero(b, 'rogue'), 'hide')], by).toEqual([0, true]);
    }
  });

  it('혈서는 모자란 마력만큼 체력을 낸다. 마력을 태우는 기술에는 듣지 않는다', () => {
    const b = versed('bloodink', ['mage']);
    const u = hero(b, 'mage');
    u.slots = ['thunder', 'hell'];
    u.mp = 5;
    const lack = mpCost(u, 'thunder') - u.mp;
    expect(inkCost(u, 'thunder')).toBe(lack * ARTS.bloodink.by);
    expect(blockedBy(b, u, 'thunder')).toBeNull();
    expect(blockedBy(b, u, 'hell')).toBe('마력 부족');
    const before = u.hp;
    const ev = still(b, { mage: cast(u, 'thunder', foe(b)) });
    expect(all(ev, 'damage').find((e) => e.kind === 'cost')).toMatchObject({ uid: 'mage', amount: lack * ARTS.bloodink.by, hp: before - lack * ARTS.bloodink.by });
    // 낼 체력이 없으면 쓰지 못한다
    Object.assign(u, { hp: 10, mp: 0, cooldown: {} });
    expect(blockedBy(b, u, 'thunder')).toBe('체력 부족');
    // 재주가 없으면 마력이 모자라다
    Object.assign(u, { arts: [], hp: u.maxHp });
    expect(blockedBy(b, u, 'thunder')).toBe('마력 부족');
  });

  it('우박은 벼락에 맞은 적을 모두 얼리고, 주눅은 쇠약부에 맞은 적을 겁준다', () => {
    for (const [cls, art, skill] of [['mage', 'hail', 'thunder'], ['taoist', 'cower', 'curse']] as const) {
      const { status } = ARTS[art].adds!.gives;
      const b = versed(art, [cls], [FRONT, BACK]);
      still(b, { [cls]: cast(hero(b, cls), skill, foe(b)) });
      const struck = foes(b).filter((f) => SKILLS[skill].target === 'foes' || f === foe(b));
      expect(foes(b).filter((f) => has(f, status)), art).toEqual(struck);
      const plain = stage({ heroes: [cls], mobs: [FRONT] });
      calm(plain);
      still(plain, { [cls]: cast(hero(plain, cls), skill, foe(plain)) });
      expect(has(foe(plain), status), art).toBe(false);
    }
  });

  it('주눅은 쇠약부에 새로 걸린 적만 겁준다. 걸려 있는 적에게 거듭 걸어 내내 묶어 두지 못한다', () => {
    const b = versed('cower', ['taoist'], [FRONT]);
    const [u, f] = [hero(b, 'taoist'), foe(b)];
    const curse = (): boolean => {
      u.cooldown = {};
      still(b, { taoist: cast(u, 'curse', f) });
      return has(f, 'fear');
    };
    expect(curse()).toBe(true);
    while (has(f, 'fear')) still(b);
    expect(has(f, 'curse')).toBe(true);
    expect(curse()).toBe(false);
    while (has(f, 'curse')) still(b);
    expect(curse()).toBe(true);
  });

  it('인과응보는 고쳐 준 만큼의 일부를 가장 다친 적에게 돌린다', () => {
    const b = versed('karma', ['taoist', 'warrior'], [FRONT, FRONT]);
    foe(b, 1).hp = 500_000;
    const w = hero(b, 'warrior');
    w.hp = 1;
    const ev = still(b, { taoist: cast(hero(b, 'taoist'), 'heal', w) });
    const healed = all(ev, 'heal').find((e) => e.uid === 'warrior')!.amount;
    expect(damage(ev, foe(b))).toEqual([]);
    expect(near(damage(ev, foe(b, 1), 'skill')[0]!, healed * ARTS.karma.by, 0.09)).toBe(true);
    // 고친 것이 없으면 돌려줄 것도 없다
    w.hp = w.maxHp;
    expect(all(still(b, { taoist: cast(hero(b, 'taoist'), 'heal', w) }), 'damage')).toEqual([]);
  });
});
