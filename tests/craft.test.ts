import { describe, expect, it } from 'vitest';
import { isRun, revive as reopen } from '../src/app/storage';
import { living, reachable, resolveRound, summon } from '../src/core/battle';
import { caveOpen, enterCave } from '../src/core/cave';
import { WALL, closetOf, costOf, craft, craftedOf, growable, hunting, keptText, madeOf, matsOf, oddIn, pin, pinned, ready, spareOf, stockFloor } from '../src/core/craft';
import { accept, fulfilled } from '../src/core/deeds';
import { josa } from '../src/core/korean';
import { crafted, gearGain, gearStep, heirloom, isHeirloom, priceOf, rollGear } from '../src/core/loot';
import { heroUnit, makeHero, statsOf } from '../src/core/party';
import { chance, int, makeRng, pick, type Rng } from '../src/core/rng';
import { PICK, closeBattle, enter, floorOf, goTown, leader, nextLoop, openBattle, pickLoot, raiseFlag, regionOf, takeLoot, wearGear, wearer, type Run, type Spoils } from '../src/core/run';
import { errandOf, gathering, goalOf, homeward, matsHere, prizeFoe } from '../src/core/story';
import type { Battle, ClassId, DenId, Gear, HabitId, MobId, SlotId, Unit } from '../src/core/types';
import { openYard, rivalsOf } from '../src/core/yard';
import { CAVE } from '../src/data/cave';
import { CLASSES, CLASS_IDS } from '../src/data/classes';
import { CRAFT_TIER, GRADES, HABITS, HABIT_IDS, ODD, craftName, craftNo, habitIn, habitText, knownNo, matName, strengthOf, type Grade } from '../src/data/craft';
import { ALL_FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { MOBS } from '../src/data/mobs';
import { questOf } from '../src/data/quests';
import { FORGE_MAX, GEAR_STATS, STAT } from '../src/data/gear';
import { HEIRLOOMS } from '../src/data/tales/goods';
import { changeText, wallFirst } from '../src/ui/wallWindow';
import { does } from './kit';
import { copy, outfit, place, squad, win } from './play';
import saves25 from './saves/2026-12-25.json';
import saves27 from './saves/2026-12-27.json';
import saves28 from './saves/2026-12-28.json';

// 결말 뒤에 재료를 모아 장비를 만드는 일 가운데 싸움 밖의 규칙

const SLOT_IDS: SlotId[] = ['weapon', 'armor'];
const LEVEL = 30;
const DEPTH = (den: DenId): number => ALL_FLOORS.findIndex((f) => f.region === den);
const DENS = [...new Set(HABIT_IDS.map((id) => HABITS[id].den))];
const seeds = (n: number): number[] => Array.from({ length: n }, (_, i) => i + 1);

/** 새해 며칠째인 판. 네 사람이 다 있고 대장간 벽도 보았다 */
function late(cls: ClassId = 'warrior', loop = 1, seed = 7): Run {
  const run = outfit(squad(cls, LEVEL, seed), 3);
  run.loop = loop;
  raiseFlag(run, WALL);
  return run;
}
const setMats = (run: Run, id: HabitId, n: number): void => void (run.tally[`mat:${HABITS[id].mob}`] = n);
/** 재료를 드는 만큼 쥐여 주고 만들거나 키운다 */
function forgeOne(run: Run, id: HabitId): Gear {
  setMats(run, id, costOf(run, id));
  return craft(run, id);
}
/** 재료와 장비에 얽힌 셈과 깃발 */
const traces = (run: Run): string[] => [...Object.keys(run.tally).filter((k) => /^(mat:|made:|odd$|pin$)/.test(k)), ...run.flags.filter((f) => keptText(f) !== null || f === WALL)];
const keptIn = (run: Run): Gear[] => run.flags.flatMap((f) => keptText(f) ?? []).map((t) => JSON.parse(t) as Gear);

// ───────── 재료 ─────────

/** 맞으면 쓰러지고 아프게 때리지 않는 적으로 바꾼다. 타고난 성질은 그대로다 */
const soften = (b: Battle): void => {
  for (const u of living(b, 'enemy')) Object.assign(u, { hp: 1, atk: 0, def: 0, evade: 0 });
};
/** 앞장선 사람만 기본 공격으로 때려 끝까지 싸운다. 불을 쓰지 않으므로 지렁이는 갈라진다 */
function slay(b: Battle): void {
  for (let i = 0; !b.over; i++) {
    if (i > 80) throw new Error('싸움이 끝나지 않는다');
    soften(b);
    const [me, ...rest] = living(b, 'ally');
    const [foe] = reachable(b, me!, 'near');
    resolveRound(b, Object.fromEntries([[me!.uid, does(foe ? { kind: 'attack', target: foe.uid } : { kind: 'rest' })], ...rest.map((u) => [u.uid, does({ kind: 'rest' })])]));
  }
}
interface Hunt {
  run: Run;
  got: Spoils | null;
  b: Battle;
}
/** 이 무리와 정말로 싸워 이긴다. odd는 몇째가 귀한 흰 것인지, first는 싸우기 전에 할 일이다 */
function hunt(run: Run, mobs: MobId[], odd = -1, first?: (b: Battle) => void): Hunt {
  if (run.place !== 'field') enter(run, DEPTH('beehill'));
  const g = place(run, mobs);
  if (odd >= 0) run.tally.odd = g.id * 10 + odd;
  else delete run.tally.odd;
  const b = openBattle(run, g, false);
  first?.(b);
  slay(b);
  expect(b.over).toBe('win');
  return { run, got: closeBattle(run, b, g), b };
}
const foesIn = (b: Battle, mob: MobId): Unit[] => living(b, 'enemy').filter((u) => u.mob === mob);
const allRest = (b: Battle) => Object.fromEntries(living(b, 'ally').map((u) => [u.uid, does({ kind: 'rest' })]));
/** 이 적이 꽁무니를 뺀다 */
function scare(b: Battle, u: Unit): void {
  Object.assign(u, { plan: { kind: 'flee' }, stance: 'normal' });
  resolveRound(b, allRest(b));
  expect(u.gone).toBe(true);
}
/** 이 적이 떡을 받아먹고 따라나설 때까지 건넨다 */
function befriend(b: Battle, u: Unit): void {
  for (let i = 0; !u.gone; i++) {
    if (i > 60) throw new Error('따라나서지 않는다');
    soften(b);
    u.maxHp = 1000;
    b.bag.meat = 9;
    const [me] = living(b, 'ally');
    resolveRound(b, { ...allRest(b), [me!.uid]: does({ kind: 'feed', target: u.uid }) });
  }
  expect(b.tamed).toContain(u.mob);
}

describe('재료', () => {
  it.each(HABIT_IDS)('%s: 이긴 한 마리마다 하나를 주고, 챙긴 것을 그대로 알린다', (id) => {
    const { mob } = HABITS[id];
    const one = hunt(late(), [mob]);
    expect(matsOf(one.run, id)).toBe(1);
    expect(one.got!.mats).toEqual([{ id, n: 1 }]);
    const two = hunt(one.run, [mob, mob]);
    expect(matsOf(two.run, id)).toBe(3);
    expect(two.got!.mats).toEqual([{ id, n: 2 }]);
    for (const other of HABIT_IDS) if (other !== id) expect(matsOf(two.run, other), other).toBe(0);
  });

  it('재료를 주지 않는 몹만 이기면 아무것도 적지 않는다', () => {
    const { run, got } = hunt(late(), ['bee', 'sparrow']);
    expect(got!.mats).toBeUndefined();
    expect(traces(run)).toEqual([WALL]);
  });

  it.each(HABIT_IDS)('%s: 처음 만드는 데 드는 수까지만 쌓이고, 넘친 것은 챙겼다고 하지 않는다', (id) => {
    const run = late();
    const { mob, cost: [need] } = HABITS[id];
    setMats(run, id, need - 1);
    expect(hunt(run, [mob, mob, mob], 0).got!.mats).toEqual([{ id, n: 1 }]);
    expect(matsOf(run, id)).toBe(need);
    expect(hunt(run, [mob]).got!.mats).toBeUndefined();
    expect(matsOf(run, id)).toBe(need);
  });

  it.each(HABIT_IDS)('%s: 키우는 동안에도 지금 드는 수까지만 쌓인다', (id) => {
    const run = late();
    forgeOne(run, id);
    for (let i = 0; i < HABITS[id].cost[0]; i++) win(run, place(run, [HABITS[id].mob, HABITS[id].mob]));
    expect(matsOf(run, id)).toBe(costOf(run, id));
  });

  it.each(HABIT_IDS)('%s: 적어 둔 것이 없으면 그동안 잡은 수로 채우되 드는 수의 절반까지다', (id) => {
    const { mob, cost: [need] } = HABITS[id];
    const half = need / 2;
    for (const [killed, want] of [[0, 0], [1, 1], [half - 1, half - 1], [half, half], [half + 1, half], [900, half]] as const) {
      const run = late();
      run.tally[`kill:${mob}`] = killed;
      expect(matsOf(run, id), `${killed}마리`).toBe(want);
      win(run, place(run, [mob]));
      expect(matsOf(run, id), `${killed}마리 뒤에 하나 더`).toBe(want + 1);
    }
  });

  it('다 써서 0이 된 것은 잡은 수로 다시 채우지 않는다', () => {
    const run = late();
    run.tally['kill:wasp'] = 900;
    forgeOne(run, 'sting');
    expect(matsOf(run, 'sting')).toBe(0);
  });

  it('불려 나온 것은 주지 않는다', () => {
    const { run, b } = hunt(late(), ['wasp'], -1, (x) => summon(x, [], ['wasp', 'wasp'], true));
    expect(b.units.filter((u) => u.mob === 'wasp' && u.hp <= 0)).toHaveLength(3);
    expect(matsOf(run, 'sting')).toBe(1);
  });

  it('갈라진 지렁이의 반쪽은 주지 않는다', () => {
    const { run, b } = hunt(late(), ['worm']);
    expect(b.units.filter((u) => u.mem.half)).toHaveLength(2);
    expect(matsOf(run, 'halve')).toBe(1);
  });

  it.each(HABIT_IDS)('%s: 달아난 것은 주지 않는다. 잡기 전에 달아나는 몹만 하나를 떨어뜨린다', (id) => {
    const { mob, sheds } = HABITS[id];
    const { run } = hunt(late(), [mob, 'sparrow'], -1, (b) => scare(b, foesIn(b, mob)[0]!));
    expect(matsOf(run, id)).toBe(sheds ? 1 : 0);
  });

  it('떡을 받아먹고 따라나선 것도 이긴 것과 같아 하나를 준다', () => {
    const run = late();
    raiseFlag(run, 'scene:buddy');
    hunt(run, ['wasp', 'bee'], -1, (b) => befriend(b, foesIn(b, 'wasp')[0]!));
    expect(run.tally['buddy:wasp']).toBeGreaterThan(0);
    expect(matsOf(run, 'sting')).toBe(1);
  });

  it('도망치거나 지면 그동안 쓰러뜨린 것도 주지 않는다', () => {
    for (const over of ['flee', 'lose'] as const) {
      const run = enter(late(), DEPTH('beehill'));
      const g = place(run, ['wasp', 'wasp']);
      const b = openBattle(run, g, false);
      b.slain = ['wasp'];
      b.over = over;
      expect(closeBattle(run, b, g)).toBeNull();
      expect(matsOf(run, 'sting'), over).toBe(0);
    }
  });

  it('결말 전에는 주지도, 만들지도, 옛 판에 무엇을 적지도 않는다', () => {
    for (const id of HABIT_IDS) {
      const run = outfit(squad('rogue', LEVEL), 3);
      enter(run, DEPTH(HABITS[id].den));
      expect(hunt(run, [HABITS[id].mob, HABITS[id].mob]).got!.mats).toBeUndefined();
      run.tally[`kill:${HABITS[id].mob}`] = 99;
      expect(traces(run)).toEqual([]);
      setMats(run, id, 99);
      expect(ready(run, id)).toBe(false);
      expect(() => craft(run, id)).toThrow();
    }
  });

  it('연습장에서는 판이 그대로다', () => {
    const run = goTown(late());
    run.tally['kill:beequeen'] = 1;
    const before = copy(run);
    const b = openYard(run, rivalsOf(run).find((r) => r.boss === 'beequeen')!, 3);
    summon(b, [], ['wasp']);
    // 왕을 이기면 싸움이 끝나므로 말벌부터 맞게 앞에 홀로 세운다
    for (const u of living(b, 'enemy')) u.row = u.mob === 'wasp' ? 0 : 1;
    slay(b);
    expect(b.slain).toContain('wasp');
    expect(copy(run)).toEqual(before);
  });

  it('호랑이굴에 섞여 나온 것도 이기면 밖에서처럼 하나를 준다', () => {
    // 설계는 굴을 따로 빼지 않는다
    const run = enterCave(late(), 1);
    expect(hunt(run, ['wasp', 'bee']).got!.mats).toEqual([{ id: 'sting', n: 1 }]);
    expect(matsHere(run)).toEqual([]);
  });
});

describe('까치의 무기', () => {
  const armed = (grade: Grade): Run => {
    const run = late('warrior');
    for (let i = 0; i < grade; i++) forgeOne(run, 'steal');
    wearGear(run, leader(run), craftedOf(run, 'steal')!);
    return run;
  };

  it.each(GRADES)('세기 %i: 이 무기로 쓰러뜨린 몹은 글에 적힌 만큼 더 준다', (grade) => {
    const { run } = hunt(armed(grade), ['wasp']);
    expect(matsOf(run, 'sting')).toBe(1 + strengthOf('steal', grade));
  });

  it('여럿을 쓰러뜨리면 마리마다 더 준다', () => {
    expect(matsOf(hunt(armed(1), ['wasp', 'wasp']).run, 'sting')).toBe(4);
  });

  it('불려 나온 것과 갈라진 반쪽에서는 더 나오지 않는다', () => {
    expect(matsOf(hunt(armed(2), ['wasp'], -1, (b) => summon(b, [], ['wasp', 'wasp'], true)).run, 'sting')).toBe(3);
    expect(matsOf(hunt(armed(2), ['worm']).run, 'halve')).toBe(3);
  });

  it('더 나와도 드는 수를 넘지 않는다', () => {
    const run = armed(3);
    setMats(run, 'sting', HABITS.sting.cost[0] - 2);
    expect(hunt(run, ['wasp', 'wasp']).got!.mats).toEqual([{ id: 'sting', n: 2 }]);
  });

  it('벗으면 더 나오지 않는다', () => {
    const run = armed(3);
    wearGear(run, leader(run), spareOf(run, leader(run), 'weapon')!);
    expect(matsOf(hunt(run, ['wasp']).run, 'sting')).toBe(1);
  });
});

describe('귀한 흰 몹', () => {
  it.each(HABIT_IDS)('%s: 이기면 재료를 더 준다', (id) => {
    const { mob } = HABITS[id];
    const { run, b } = hunt(late(), [mob, mob], 1);
    expect(b.units.filter((u) => u.mem.odd).map((u) => u.name)).toEqual([`흰 ${MOBS[mob].name}`]);
    expect(matsOf(run, id)).toBe(2 + ODD.more);
  });

  it('흰 것이 달아나면 더 주지 않는다. 까치는 달아나면서도 깃 하나를 떨어뜨린다', () => {
    const { run } = hunt(late(), ['magpie', 'sparrow'], 0, (b) => scare(b, foesIn(b, 'magpie')[0]!));
    expect(matsOf(run, 'steal')).toBe(1);
  });

  it('흰 것이 달아나면 곁의 같은 몹을 이겨도 저마다 하나만 준다', () => {
    const { run } = hunt(late(), ['magpie', 'magpie'], 0, (b) => scare(b, b.units.find((u) => u.mem.odd)!));
    expect(run.tally['kill:magpie']).toBe(1);
    expect(matsOf(run, 'steal')).toBe(2);
  });

  it('재료를 주는 몹이 사는 층에만, 왕의 무리가 아닌 곳에 가끔 하나 선다', () => {
    const run = late();
    for (const den of DENS) {
      const mobs = HABIT_IDS.filter((id) => HABITS[id].den === den).map((id) => HABITS[id].mob);
      let [seen, could] = [0, 0];
      for (let i = 0; i < 120; i++) {
        enter(run, DEPTH(den));
        const { groups } = run.field;
        if (groups.some((g) => !g.boss && g.mobs.some((m) => mobs.includes(m)))) could++;
        const odd = groups.filter((g) => oddIn(run, g) >= 0);
        if (run.tally.odd === undefined) expect(odd).toEqual([]);
        else {
          seen++;
          expect(odd).toHaveLength(1);
          expect(odd[0]!.boss).toBe(false);
          expect(mobs).toContain(odd[0]!.mobs[oddIn(run, odd[0]!)]);
        }
      }
      // 120번에서 세 표준편차보다 넓게 잡는다
      expect(seen / could, den).toBeGreaterThan(ODD.chance - 0.15);
      expect(seen / could, den).toBeLessThan(ODD.chance + 0.15);
    }
    for (const f of ['meadow1', 'frogpond1']) {
      run.tally.odd = 10;
      enter(run, ALL_FLOORS.findIndex((x) => x.id === f));
      expect(run.tally.odd, f).toBeUndefined();
    }
  });

  it('밖에서 만난 흰 몹의 자리가 호랑이굴의 무리에 옮겨 붙지 않는다', () => {
    const wrong: string[] = [];
    for (const seed of seeds(40)) {
      const run = late('warrior', 1, seed);
      while (run.tally.odd === undefined) enter(run, DEPTH('ricefield'));
      goTown(run);
      for (let floor = 1; floor < CAVE.rest; floor++) for (const g of enterCave(run, floor).field.groups) {
        const mob = g.mobs[oddIn(run, g)];
        if (mob) wrong.push(`씨앗 ${seed} ${floor}층 ${mob}`);
      }
    }
    expect(wrong).toEqual([]);
  });
});

// ───────── 만들기와 키우기 ─────────

const HABIT_BY_CLASS = CLASS_IDS.flatMap((cls) => HABIT_IDS.map((id) => ({ cls, id })));

describe('만들기와 키우기', () => {
  it.each(HABIT_BY_CLASS)('$cls $id: 드는 만큼 내고 만들어, 하루에 셋째 세기까지 키우고, 날이 바뀌면 오늘 것으로 다시 키운다', ({ cls, id }) => {
    const run = late(cls);
    const { cost: [need, ...rest], renew, slot } = HABITS[id];
    expect([madeOf(run, id), craftedOf(run, id), costOf(run, id)]).toEqual([null, null, need]);

    setMats(run, id, need);
    const g = craft(run, id);
    expect(g).toMatchObject({ cls, slot, name: craftName(id, cls), id: craftNo(id, 1) });
    expect([matsOf(run, id), costOf(run, id)]).toEqual([0, rest[0]]);
    for (const grade of [2, 3] as const) {
      setMats(run, id, rest[grade - 2]!);
      expect(habitIn(craft(run, id))).toEqual({ id, grade });
      expect(matsOf(run, id)).toBe(0);
    }
    setMats(run, id, need);
    expect([growable(run, id), ready(run, id)]).toEqual([false, false]);
    expect(() => craft(run, id)).toThrow();
    expect(matsOf(run, id)).toBe(need);

    run.loop = 4;
    expect(craftedOf(run, id)).toEqual(crafted(id, cls, 1, 3));
    expect([growable(run, id), costOf(run, id)]).toEqual([true, renew]);
    expect(craft(run, id)).toEqual(crafted(id, cls, 4, 3));
    expect([madeOf(run, id), matsOf(run, id), growable(run, id)]).toEqual([{ day: 4, grade: 3 }, need - renew, false]);
    expect(isRun(copy(run))).toBe(true);
  });

  it('다 키우지 못한 채 날이 바뀌면 한 번에 숫자와 세기가 함께 오른다', () => {
    const run = late('mage');
    forgeOne(run, 'mend');
    run.loop = 3;
    forgeOne(run, 'mend');
    expect(madeOf(run, 'mend')).toEqual({ day: 3, grade: 2 });
  });

  it('만들거나 키우면 그것의 찜만 풀린다', () => {
    const run = late();
    pin(run, 'mend');
    forgeOne(run, 'sting');
    expect(pinned(run)).toBe('mend');
    for (let i = 0; i < 2; i++) {
      pin(run, 'mend');
      forgeOne(run, 'mend');
      expect(pinned(run)).toBeNull();
    }
  });

  it('어제의 것을 오늘 것으로 맞추는 데는 한 단계 키우는 것의 절반도 들지 않는다', () => {
    for (const id of HABIT_IDS) for (const step of HABITS[id].cost) expect(HABITS[id].renew * 2, id).toBeLessThan(step);
  });

  it('새날이 되면 입고 있는 어제의 것이 찜되고, 하나를 맞추면 다음 것이 찜된다', () => {
    const run = late();
    const me = leader(run);
    const wear = (id: HabitId): void => wearGear(run, me, craftedOf(run, id)!);
    for (const id of ['sting', 'mend', 'husk'] as const) for (let i = 0; i < 3; i++) forgeOne(run, id);
    nextLoop(run);
    // 입지 않은 것은 찜하지 않는다
    expect(pinned(run)).toBeNull();
    wear('sting');
    wear('mend');
    nextLoop(run);
    expect(pinned(run)).toBe('sting');
    expect(isRun(copy(run))).toBe(true);
    forgeOne(run, 'sting');
    expect(pinned(run)).toBe('mend');
    // 벽에만 걸린 것이 남아도 더 찜하지 않는다
    forgeOne(run, 'mend');
    expect(pinned(run)).toBeNull();
  });

  it('새날에도 따로 찜해 둔 것은 그대로고, 오늘 만들거나 키운 뒤에는 찜이 풀리기만 한다', () => {
    const run = late();
    for (let i = 0; i < 3; i++) forgeOne(run, 'sting');
    wearGear(run, leader(run), craftedOf(run, 'sting')!);
    pin(run, 'slick');
    nextLoop(run);
    expect(pinned(run)).toBe('slick');
    forgeOne(run, 'slick');
    expect(pinned(run)).toBeNull();
    pin(run, 'slick');
    forgeOne(run, 'slick');
    expect(pinned(run)).toBeNull();
    // 찜하지 않고 맞춘 것도 다른 것을 찜하지 않는다
    wearGear(run, leader(run), craftedOf(run, 'slick')!);
    nextLoop(run);
    pin(run, null);
    forgeOne(run, 'sting');
    expect(pinned(run)).toBeNull();
  });

  it.each(HABIT_IDS)('%s: 재료가 하나라도 모자라면 만들지도 키우지도 못하고 판이 그대로다', (id) => {
    const run = late();
    for (const done of [false, true]) {
      if (done) forgeOne(run, id);
      setMats(run, id, costOf(run, id) - 1);
      const before = copy(run);
      expect(ready(run, id)).toBe(false);
      expect(() => craft(run, id)).toThrow();
      expect(copy(run)).toEqual(before);
    }
  });

  it('입고 있던 것을 키우면 그대로 갈아입혀지고, 입지 않은 것을 키우면 입은 것은 그대로다', () => {
    for (const cls of CLASS_IDS) {
      const run = late(cls);
      const me = leader(run);
      const [old, money] = [me.weapon!, run.coins];
      forgeOne(run, 'sting');
      expect(me.weapon).toEqual(old);
      wearGear(run, me, craftedOf(run, 'sting')!);
      run.loop = 3;
      forgeOne(run, 'sting');
      expect(me.weapon).toEqual(crafted('sting', cls, 3, 2));
      forgeOne(run, 'halve');
      expect(me.weapon).toEqual(crafted('sting', cls, 3, 2));
      expect([me.hp <= statsOf(me).maxHp, me.mp <= statsOf(me).maxMp]).toEqual([true, true]);
      expect(run.coins).toBe(money);
      expect(keptIn(run)).toEqual([old]);
    }
  });

  it('만든 것의 숫자는 그날 가운데 사냥터에서 나오는 신령한 것의 폭 안에 든다', () => {
    const tiers = REGION_IDS.map((id) => REGIONS[id].tier).sort((a, b) => a - b);
    expect(CRAFT_TIER).toBe(tiers[(tiers.length - 1) / 2]);
    for (const cls of CLASS_IDS) for (const loop of [1, 2, 5]) {
      const r = makeRng(loop * 31);
      const rolled = Array.from({ length: 500 }, () => rollGear(r, { tier: CRAFT_TIER, loop, classes: [cls], from: 'tiger' }));
      for (const id of HABIT_IDS) {
        const { slot } = HABITS[id];
        const same = rolled.filter((g) => g.slot === slot);
        const bare = { ...makeHero(cls, 'me', LEVEL), [slot]: null };
        const worth = same.map((g) => gearGain(bare, g)).sort((a, b) => a - b);
        const g = crafted(id, cls, loop, 1);
        const where = `${cls} ${id} ${loop}`;
        expect(g.rarity, where).toBe(3);
        expect(g.price, where).toBe(priceOf(gearStep(CRAFT_TIER, loop), 3));
        expect(gearGain(bare, g), where).toBeGreaterThan(worth[0]!);
        expect(gearGain(bare, g), where).toBeLessThan(worth.at(-1)!);
        for (const key of ['atk', 'def', 'hp', 'mp', 'crit', 'leech', 'power'] as const) expect(g[key], `${where} ${key}`).toBeLessThanOrEqual(Math.max(...same.map((x) => x[key])));
        expect(gearGain({ ...bare, [slot]: crafted(id, cls, loop, 1) }, crafted(id, cls, loop + 1, 1)), where).toBeGreaterThan(0);
        // 세기는 버릇만 바꾸고 숫자는 그대로다
        for (const grade of GRADES) expect({ ...crafted(id, cls, loop, grade), id: 0 }, where).toEqual({ ...g, id: 0 });
      }
    }
  });
});

// ───────── 입고 벗기 ─────────

type Kind = 'plain' | 'only' | 'made';
const kindOf = (g: Gear): Kind => (habitIn(g) ? 'made' : isHeirloom(g) ? 'only' : 'plain');
const KINDS: Kind[] = ['plain', 'only', 'made'];
const ROLL = (r: Rng, run: Run, cls: ClassId[] = CLASS_IDS): Gear => rollGear(r, { tier: int(r, 0, 6), loop: run.loop, classes: cls, from: pick(r, ['pack', 'boss', 'tiger'] as const) });
/** 만든 것을 뺀 장비가 있는 자리 모두 */
const goods = (run: Run): Gear[] => [...run.loot, ...run.party.flatMap((h) => SLOT_IDS.flatMap((s) => h[s] ?? [])), ...keptIn(run)].filter((g) => !habitIn(g));

/** 언제나 참이어야 하는 것 가운데 어긋난 것 */
function broken(run: Run): string[] {
  const out: string[] = [];
  const ids = goods(run).map((g) => g.id);
  if (new Set(ids).size !== ids.length) out.push('같은 장비가 둘이다');
  if ([...keptIn(run), ...run.loot].some(habitIn)) out.push('만든 것이 벽이 아닌 곳에 있다');
  for (const [i, h] of run.party.entries()) for (const slot of SLOT_IDS) {
    const g = h[slot];
    const where = `${h.cls} ${slot}`;
    if (!g) out.push(`${where}: 맨몸이 되었다`);
    const habit = habitIn(g);
    if (habit && (i > 0 || JSON.stringify(g) !== JSON.stringify(craftedOf(run, habit.id)))) out.push(`${where}: 입은 것이 만들어 둔 것과 다르다`);
    const kept = keptIn(run).filter((x) => x.cls === h.cls && x.slot === slot);
    if (kept.filter((x) => kindOf(x) === 'plain').length > 1) out.push(`${where}: 보통 것을 두 벌 넣어 두었다`);
    const want = [...kept.map((x) => x.id), ...(i > 0 ? [] : HABIT_IDS.filter((id) => HABITS[id].slot === slot && id !== habit?.id && madeOf(run, id)).map((id) => craftNo(id, madeOf(run, id)!.grade)))];
    if (closetOf(run, h, slot).map((x) => x.id).sort().join() !== want.sort().join()) out.push(`${where}: 갈아입을 것이 맞지 않는다`);
    const s = statsOf(h);
    if (h.hp < 1 || h.hp > s.maxHp || h.mp < 0 || h.mp > s.maxMp) out.push(`${where}: 체력이나 마력이 끝을 넘었다`);
  }
  return out;
}

/** 아무렇게나 누른다. 누를 때마다 사라진 장비의 값과 늘어난 돈을 견주고, 갈아입은 차례를 모은다 */
function mash(cls: ClassId, seed: number, times: number, met: Set<string>): string[] {
  const r = makeRng(seed);
  // 같은 씨앗이면 주운 장비의 번호가 처음 입은 것과 겹친다
  let run = late(cls, 1, seed + 50_000);
  const gifts = Object.values(HEIRLOOMS);
  const out: string[] = [];
  for (let i = 0; i < times && out.length < 5; i++) {
    const before = goods(run);
    const money = run.coins;
    const worn = SLOT_IDS.map((s) => leader(run)[s]!);
    /** 돈을 받지 않고 사라져도 되는 것과, 팔아도 되는 하나뿐인 것 */
    let dropped: number[] = [];
    let sold: Gear | null = null;
    let added: Gear[] = [];
    let did = '';
    const act = int(r, 0, 9);
    if (act <= 2 && run.loot.length > 0) {
      const use = pick(r, [true, false, 'keep'] as const);
      did = `주운 것 ${use}`;
      if (use === false) sold = run.loot[0]!;
      takeLoot(run, use);
    } else if (act <= 5) {
      const h = chance(r, 0.6) ? leader(run) : pick(r, run.party);
      const list = closetOf(run, h, pick(r, SLOT_IDS));
      if (list.length === 0) continue;
      did = '갈아입기';
      wearGear(run, h, pick(r, list));
    } else if (act === 6) {
      const id = pick(r, HABIT_IDS);
      if (!growable(run, id)) run.loop += 1;
      did = `만들기 ${id}`;
      forgeOne(run, id);
    } else if (act === 7) {
      did = '호랑이의 보물';
      const three = Array.from({ length: CAVE.picks }, () => ROLL(r, run));
      const mine = int(r, 0, CAVE.picks - 1);
      added = three;
      dropped = three.filter((_, n) => n !== mine).map((g) => g.id);
      run.loot.push(...three);
      raiseFlag(run, PICK);
      pickLoot(run, mine);
    } else if (act === 8 && gifts.length > 0 && chance(r, 0.3)) {
      did = '하나뿐인 것을 받기';
      added = [heirloom(gifts.splice(int(r, 0, gifts.length - 1), 1)[0]!, LEVEL)];
      run.loot.push(...added);
    } else if (chance(r, 0.15)) {
      did = '저장했다 열기';
      const back = reopen(copy(run));
      if (!back) return [...out, `${i}번째: 저장본을 열지 못한다`];
      expect(back).toEqual(run);
      run = back;
    } else {
      did = '줍기';
      added = [ROLL(r, run, chance(r, 0.5) ? [cls] : CLASS_IDS)];
      run.loot.push(...added);
    }
    const now = new Set(goods(run).map((g) => g.id));
    const gone = [...before, ...added].filter((g) => !now.has(g.id));
    const lost = gone.filter((g) => !dropped.includes(g.id));
    const fee = lost.reduce((n, g) => n + g.price, 0);
    if (run.coins - money !== fee) out.push(`${i}번째 ${did}: 돈이 ${run.coins - money} 늘고 ${fee}어치가 사라졌다`);
    for (const g of lost) if (isHeirloom(g) && g.id !== sold?.id) out.push(`${i}번째 ${did}: ${josa(g.name, '이', '가')} 팔렸다`);
    if (now.size !== before.length + added.length - gone.length) out.push(`${i}번째 ${did}: 장비가 늘었다`);
    out.push(...broken(run).map((x) => `${i}번째 ${did}: ${x}`));
    SLOT_IDS.forEach((s, n) => {
      const g = leader(run)[s]!;
      if (g.id !== worn[n]!.id) met.add(`${kindOf(worn[n]!)}>${kindOf(g)}`);
    });
  }
  return out;
}

describe('입고 벗기', () => {
  it.each(CLASS_IDS)('%s: 어떤 차례로 눌러도 장비가 사라지거나 둘로 늘거나 돈이 불어나지 않는다', (cls) => {
    const met = new Set<string>();
    for (const seed of seeds(5)) expect(mash(cls, seed * 101, 1200, met), `씨앗 ${seed}`).toEqual([]);
    // 한 자리에 하나뿐인 것이 둘 있는 직업은 지팡이가 둘인 mage뿐이다
    const all = KINDS.flatMap((a) => KINDS.map((b) => `${a}>${b}`)).filter((x) => x !== 'only>only' || cls === 'mage');
    expect([...met].sort()).toEqual(all.sort());
  });

  it('만든 것과 하나뿐인 것은 갈아입어도 팔리지 않고, 만든 것에 자리를 내준 보통 것은 넣어 둔다', () => {
    const run = late('rogue');
    const me = leader(run);
    const [plain, only] = [me.weapon!, heirloom(HEIRLOOMS.ringknife, LEVEL)];
    run.coins = 0;
    forgeOne(run, 'sting');
    forgeOne(run, 'steal');
    wearGear(run, me, craftedOf(run, 'sting')!);
    expect(keptIn(run)).toEqual([plain]);
    run.loot.push(only);
    takeLoot(run, true);
    wearGear(run, me, craftedOf(run, 'steal')!);
    expect(keptIn(run)).toEqual([plain, only]);
    wearGear(run, me, only);
    wearGear(run, me, plain);
    expect(me.weapon).toEqual(plain);
    expect(keptIn(run)).toEqual([only]);
    expect(run.coins).toBe(0);
  });

  it('자리마다 보통 것은 한 벌만 넣어 두고, 먼저 넣어 둔 것을 제값에 판다', () => {
    const run = late('mage');
    const me = leader(run);
    const [first, second] = [me.weapon!, ROLL(makeRng(4), run, ['mage'])];
    second.slot = 'weapon';
    forgeOne(run, 'sting');
    wearGear(run, me, craftedOf(run, 'sting')!);
    run.coins = 0;
    run.loot.push(second);
    takeLoot(run, 'keep');
    expect(keptIn(run)).toEqual([second]);
    expect(run.coins).toBe(first.price);
    expect(me.weapon).toEqual(craftedOf(run, 'sting'));
  });

  it('동료는 만든 것을 입지 못하고, 넣어 둔 제 것만 꺼낸다', () => {
    const run = late('warrior');
    for (const id of HABIT_IDS) forgeOne(run, id);
    const only = heirloom(HEIRLOOMS.sillcoat, LEVEL);
    const mate = wearer(run, only);
    const old = mate.armor!;
    run.loot.push(only);
    takeLoot(run, true);
    expect(mate.armor).toEqual(only);
    for (const h of run.party.slice(1)) for (const slot of SLOT_IDS) expect(closetOf(run, h, slot), `${h.cls} ${slot}`).toEqual(h === mate && slot === 'armor' ? [old] : []);
    expect(closetOf(run, leader(run), 'armor').map((g) => habitIn(g)?.id)).toEqual(['slick', 'mend', 'husk']);
  });

  // 창이 뜬 지 얼마 안 되어 누르면 입기만 하고 창이 닫히지 않아, 같은 단추를 또 누르게 된다
  it.each([['보통', 'plain'], ['하나뿐인', 'only']] as const)('꺼내 입은 %s 것을 거듭 눌러도 팔리거나 둘로 늘지 않는다', (_, kind) => {
    const run = late('rogue');
    const me = leader(run);
    if (kind === 'only') {
      run.loot.push(heirloom(HEIRLOOMS.ringknife, LEVEL));
      takeLoot(run, 'keep');
    }
    forgeOne(run, 'sting');
    wearGear(run, me, craftedOf(run, 'sting')!);
    run.coins = 0;
    const g = closetOf(run, me, 'weapon').find((x) => kindOf(x) === kind)!;
    for (let i = 0; i < 3; i++) wearGear(run, me, g);
    expect(run.coins).toBe(0);
    expect(broken(run)).toEqual([]);
  });
});

// ───────── 찜 ─────────

const holds = (run: Run, mob: MobId): boolean => run.field.groups.some((g) => !g.boss && g.mobs.includes(mob));

describe('찜', () => {
  it.each(HABIT_IDS)('%s: 찜하면 그 몹이 든 무리가 꼭 서고, 풀면 자료의 무리대로 선다', (id) => {
    const { den, mob } = HABITS[id];
    const floor = ALL_FLOORS[DEPTH(den)]!;
    const known = floor.groups.map((g) => g.join());
    let missing = 0;
    for (const seed of seeds(60)) {
      const run = late('taoist', 1, seed);
      if (!holds(enter(run, DEPTH(den)), mob)) missing++;
      pin(run, id);
      expect(pinned(run)).toBe(id);
      for (let again = 0; again < 2; again++) {
        enter(run, DEPTH(den));
        expect(holds(run, mob), `씨앗 ${seed}`).toBe(true);
        const wild = run.field.groups.filter((g) => !g.boss);
        expect(wild).toHaveLength(floor.count);
        for (const g of wild) expect(known).toContain(g.mobs.join());
        expect(run.field.groups.filter((g) => g.boss)).toHaveLength(1);
      }
      pin(run, null);
      expect(pinned(run)).toBeNull();
      expect('pin' in run.tally).toBe(false);
      if (!holds(enter(run, DEPTH(den)), mob)) missing++;
    }
    // 층에 서지 못하고 남는 무리가 그 몹이 든 무리보다 많아야 없는 날이 생긴다
    const rare = known.filter((g) => g.split(',').includes(mob)).length <= known.length - floor.count;
    expect(missing > 0).toBe(rare);
  });

  it('찜한 무리로 바꾸어도 자료의 무리는 바뀌지 않는다', () => {
    const was = structuredClone(ALL_FLOORS[DEPTH('ricefield')]!.groups);
    const run = late();
    pin(run, 'steal');
    for (let i = 0; i < 40; i++) for (const g of enter(run, DEPTH('ricefield')).field.groups) g.mobs.push('bee');
    expect(ALL_FLOORS[DEPTH('ricefield')]!.groups).toEqual(was);
  });

  it('결말 전에는 찜한 것이 있어도 무리와 난수를 건드리지 않는다', () => {
    for (const seed of seeds(20)) {
      const run = enter(squad('mage', LEVEL, seed), DEPTH('ricefield'));
      pin(run, 'steal');
      const before = copy(run);
      stockFloor(run, run.rng, 'ricefield', run.field.groups, floorOf(run).groups);
      expect(copy(run)).toEqual(before);
    }
  });
});

describe('할 일', () => {
  /** 앞선 일을 모두 마친 마을. 새해의 승급도 했다 */
  const settledIn = (cls: ClassId): Run => {
    const run = goTown(late(cls));
    leader(run).mastery[CLASSES[cls].rise.skill] = { lv: 1, tries: 0 };
    return run;
  };

  it('답장, 부탁, 승급, 벽, 만들기, 사냥, 그다음 일의 차례로 이끈다', () => {
    const run = settledIn('mage');
    run.flags = run.flags.filter((f) => f !== WALL);
    run.notes = ['m1'];
    accept(run, 'bat');
    run.tally[questOf('bat').need.key] = questOf('bat').need.n;
    expect(fulfilled(run, 'bat')).toBe(true);
    run.party[1]!.rank = 1;
    pin(run, 'sting');
    setMats(run, 'sting', HABITS.sting.cost[0]);
    run.tally[`kill:${CAVE.key}`] = 1;
    expect(caveOpen(run)).toBe(true);
    const next = (at: string, text: string): void => expect(errandOf(run)).toEqual({ at, text });

    next('willow', '버드나무에 답장을 매단다');
    run.replied = ['m1'];
    next('board', '게시판에서 부탁을 마무리한다');
    run.quests.bat = { done: true };
    next('school', '서당에서 승급한다');
    run.party[1]!.rank = 2;
    next('smithy', '대장간 벽에 새로 걸린 그림을 본다');
    raiseFlag(run, WALL);
    next('smithy', '대장간에서 말벌 지팡이를 만든다');
    craft(run, 'sting');
    // 만들면 찜이 풀려 하던 일로 돌아가고, 다시 찜하면 이어서 모은다
    next('gate', `성문을 나가 ${CAVE.name}을 찾아간다`);
    pin(run, 'sting');
    next('gate', '성문을 나가 벌집 언덕으로 간다');
    setMats(run, 'sting', HABITS.sting.cost[1]);
    next('smithy', '대장간에서 말벌 지팡이를 키운다');
    craft(run, 'sting');
    forgeOne(run, 'sting');
    pin(run, 'sting');
    // 다 키운 것을 찜해 두어도 다음 일로 넘어간다
    expect([pinned(run), hunting(run)]).toEqual(['sting', null]);
    next('gate', `성문을 나가 ${CAVE.name}을 찾아간다`);
    run.loop += 1;
    expect(errandOf(run)?.text).toBe('성문을 나가 벌집 언덕으로 간다');
  });

  it('결말 전에는 대장간 벽도 찜도 할 일에 오르지 않는다', () => {
    const run = goTown(outfit(squad('mage', LEVEL), 3));
    pin(run, 'sting');
    setMats(run, 'sting', 99);
    expect(errandOf(run)?.at).toBe('gate');
    expect(errandOf(run)?.text).not.toContain('벌집');
    enter(run, DEPTH('beehill'));
    expect([gathering(run), prizeFoe(run), matsHere(run)]).toEqual([null, null, []]);
  });

  it('찜하지 않았으면 재료가 차도 할 일에 오르지 않는다', () => {
    const run = settledIn('rogue');
    for (const id of HABIT_IDS) setMats(run, id, HABITS[id].cost[0]);
    expect(errandOf(run)?.at).not.toBe('smithy');
  });

  it.each(HABIT_IDS)('%s: 사냥터에서는 모은 수를 적고, 그 몹이 없으면 한 바퀴 더 돌라고 하고, 다 모으면 마을로 이끈다', (id) => {
    const { den, mob, cost: [need] } = HABITS[id];
    const run = late('warrior', 1, 5);
    pin(run, id);
    setMats(run, id, 3);
    enter(run, DEPTH(den));
    expect(goalOf(run)).toBe(`${matName(id)}${final(matName(id)) ? '을' : '를'} 모은다 3/${need}`);
    expect(prizeFoe(run)!.mobs).toContain(mob);

    // 방금 달아난 무리는 뒤로 미룬다
    run.field.groups.filter((g) => !g.boss && !g.mobs.includes(mob)).slice(0, 1).forEach((g) => (g.mobs = [mob]));
    const first = prizeFoe(run)!;
    first.calm = 16;
    if (run.field.groups.filter((g) => !g.boss && g.mobs.includes(mob)).length > 1) expect(prizeFoe(run)).not.toBe(first);
    first.calm = 0;

    const { groups } = run.field;
    run.field.groups = groups.filter((g) => g.boss || !g.mobs.includes(mob));
    expect(prizeFoe(run)).toBeNull();
    expect(goalOf(run)).toBe('한 바퀴 더 돈다');
    run.field.groups = groups;
    setMats(run, id, need);
    expect([gathering(run), prizeFoe(run)]).toEqual([null, null]);
    expect([goalOf(run), homeward(run)]).toEqual(['서낭당에서 마을로 돌아간다', true]);
    pin(run, null);
    expect(goalOf(run)).toContain(MOBS[regionOf(run).boss].name);
  });

  it('다른 사냥터와 호랑이굴에서는 찜한 재료를 모으라고 하지 않는다', () => {
    const run = late();
    pin(run, 'sting');
    enter(run, DEPTH('ricefield'));
    expect([gathering(run), prizeFoe(run)]).toEqual([null, null]);
    expect(goalOf(run)).not.toContain('침');
    enterCave(run, 1);
    run.depth = DEPTH('beehill');
    expect([gathering(run), prizeFoe(run), matsHere(run)]).toEqual([null, null, []]);
  });
});

// ───────── 대장간의 벽 ─────────

describe('대장간의 벽', () => {
  /** 이 일을 하고 나면 실제로 달라지는 능력을 화면의 글로 적은 것 */
  const moved = (run: Run, act: (r: Run) => void): string => {
    const [a, after] = [statsOf(leader(run)), copy(run)];
    act(after);
    const b = statsOf(leader(after));
    const diff = { ...b, hp: b.maxHp - a.maxHp, mp: b.maxMp - a.maxMp, atk: b.atk - a.atk, def: b.def - a.def, crit: b.crit - a.crit, leech: b.leech - a.leech, power: b.power - a.power };
    return GEAR_STATS.filter((k) => diff[k] !== 0).map((k) => `${STAT[k].label}\u00a0${diff[k] > 0 ? '+' : ''}${diff[k]}${STAT[k].unit}`).join(', ');
  };
  const put = (run: Run, id: HabitId): void => wearGear(run, leader(run), craftedOf(run, id)!);

  it.each(HABIT_BY_CLASS)('$cls $id: 적힌 차이가 벼린 힘까지 셈한 실제 차이와 같다', ({ cls, id }) => {
    const run = late(cls);
    leader(run).forge = { weapon: 5, armor: 4 };
    const when = HABITS[id].slot === 'weapon' ? '들면' : '입으면';
    expect(changeText(run, id)).toBe(`만들어 ${when} ${moved(run, (r) => (forgeOne(r, id), put(r, id)))}`);

    forgeOne(run, id);
    expect(changeText(run, id)).toBe(`${when} ${moved(run, (r) => put(r, id))}`);
    setMats(run, id, costOf(run, id));
    run.loop = 2;
    expect(changeText(run, id)).toBe(`키워 ${when} ${moved(run, (r) => (forgeOne(r, id), put(r, id)))}`);

    put(run, id);
    expect(changeText(run, id)).toBe(`키우면 ${moved(run, (r) => void forgeOne(r, id))}`);
  });

  it('입고 있는데 숫자가 달라질 것이 없으면 적지 않고, 줄어드는 능력은 적는다', () => {
    const run = late('rogue');
    forgeOne(run, 'sting');
    put(run, 'sting');
    expect(changeText(run, 'sting')).toBeNull();
    for (let i = 0; i < 2; i++) forgeOne(run, 'sting');
    expect([growable(run, 'sting'), changeText(run, 'sting')]).toEqual([false, null]);
    leader(run).weapon!.hp = 9999;
    expect(changeText(run, 'halve')).toContain('체력\u00a0-');
  });

  it('할 일이 있을 때만 벽부터 펴고, 벼리러 왔거나 벼릴 것만 남았으면 벼리기부터 편다', () => {
    const run = late();
    expect([wallFirst(run), wallFirst(run, 'forge')]).toEqual([true, false]);
    // 찜한 것의 재료를 모으는 동안
    pin(run, 'sting');
    expect(wallFirst(run)).toBe(false);
    setMats(run, 'sting', costOf(run, 'sting'));
    expect([wallFirst(run), wallFirst(run, 'forge')]).toEqual([true, false]);
    setMats(run, 'sting', 0);
    setMats(run, 'mend', costOf(run, 'mend'));
    expect(wallFirst(run)).toBe(true);
    // 벽의 것을 모두 키운 날
    for (const id of HABIT_IDS) for (let i = 0; i < 3; i++) forgeOne(run, id);
    for (const id of [null, 'sting'] as const) {
      pin(run, id);
      expect(wallFirst(run)).toBe(false);
    }
    for (const h of run.party) h.forge = { weapon: FORGE_MAX, armor: FORGE_MAX };
    expect(wallFirst(run)).toBe(true);
    raiseFlag(run, 'forge:armor');
    expect(wallFirst(run)).toBe(false);
  });

  it('벽을 처음 볼 때는 언제나 벽이고, 결말 전에는 벽이 없다', () => {
    const run = late();
    run.flags = run.flags.filter((f) => f !== WALL);
    pin(run, 'sting');
    expect([wallFirst(run), wallFirst(run, 'forge')]).toEqual([true, true]);
    run.loop = 0;
    expect(wallFirst(run)).toBe(false);
  });
});

// ───────── 저장 ─────────

/** 만든 것을 입고, 보통 것과 하나뿐인 것을 넣어 둔 판 */
function stocked(cls: ClassId): Run {
  const run = late(cls, 2);
  for (const id of HABIT_IDS) for (let i = 0; i <= HABITS[id].no % 3; i++) forgeOne(run, id);
  wearGear(run, leader(run), craftedOf(run, 'halve')!);
  wearGear(run, leader(run), craftedOf(run, 'husk')!);
  for (const d of Object.values(HEIRLOOMS)) {
    run.loot.push(heirloom(d, LEVEL));
    takeLoot(run, 'keep');
  }
  pin(run, 'mend');
  setMats(run, 'mend', 2);
  while (run.tally.odd === undefined) enter(run, DEPTH('ricefield'));
  return run;
}

type Loose = Record<string, any>;
const KEEP = (g: unknown) => (r: Loose): void => void r.flags.push(`kept:${typeof g === 'string' ? g : JSON.stringify(g)}`);
const SAMPLE = crafted('sting', 'warrior', 1, 1);
const BROKEN: Record<string, (r: Loose) => void> = {
  '없는 버릇의 번호를 입음': (r) => (r.party[0].weapon.id = -1071),
  '버릇이 없는 번호를 입음': (r) => (r.party[0].weapon.id = -1001),
  '세기가 0인 것을 입음': (r) => (r.party[0].weapon.id = -1010),
  '세기가 넷인 것을 입음': (r) => (r.party[0].weapon.id = -1014),
  '정수가 아닌 번호를 입음': (r) => (r.party[0].weapon.id = -1011.5),
  '없는 번호의 전리품': (r) => r.loot.push({ ...SAMPLE, id: -1099 }),
  '없는 번호를 넣어 둠': KEEP({ ...SAMPLE, id: -1099 }),
  '빈 글을 넣어 둠': KEEP(''),
  '잘린 글을 넣어 둠': KEEP(JSON.stringify(SAMPLE).slice(0, -5)),
  '장비가 아닌 것을 넣어 둠': KEEP(null),
  '장비 여럿을 한 글에 넣어 둠': KEEP([SAMPLE]),
  '모르는 직업의 것을 넣어 둠': KEEP({ ...SAMPLE, id: 5, cls: 'archer' }),
  '모르는 자리의 것을 넣어 둠': KEEP({ ...SAMPLE, id: 5, slot: 'hat' }),
  '값이 없는 것을 넣어 둠': KEEP({ ...SAMPLE, id: 5, price: null }),
  '만든 것을 넣어 둠': KEEP(crafted('sting', 'warrior', 1, 1)),
  '빈칸을 끼운 글을 넣어 둠': (r) => r.flags.push(`kept: ${JSON.stringify({ ...SAMPLE, id: 5 })}`),
  '없는 등급의 것을 넣어 둠': KEEP({ ...SAMPLE, id: 5, rarity: 9 }),
  '능력치가 글자인 것을 넣어 둠': KEEP({ ...SAMPLE, id: 5, hp: '9' }),
  '무기의 버릇이 깃든 옷을 입음': (r) => (r.party[0].armor = { ...crafted('sting', 'warrior', 1, 1), slot: 'armor' }),
  '아직 오지 않은 날에 만듦': (r) => (r.tally['made:sting'] = 991),
  '재료가 0보다 적음': (r) => (r.tally['mat:wasp'] = -5),
  '재료가 정수가 아님': (r) => (r.tally['mat:wasp'] = 1.5),
  '세기 0으로 만듦': (r) => (r.tally['made:sting'] = 10),
  '세기 넷으로 만듦': (r) => (r.tally['made:sting'] = 14),
  '결말 전 날에 만듦': (r) => (r.tally['made:sting'] = 3),
  '정수가 아닌 세기로 만듦': (r) => (r.tally['made:sting'] = 12.5),
  '음수로 만듦': (r) => (r.tally['made:sting'] = -9),
  '글자로 만듦': (r) => (r.tally['made:sting'] = '11'),
};

describe('저장', () => {
  it.each(CLASS_IDS)('%s: 만든 것과 넣어 둔 것이 있는 판을 그대로 받아, 글로 오간 뒤에도 같다', (cls) => {
    const run = stocked(cls);
    expect(keptIn(run).length).toBeGreaterThan(8);
    const back = reopen(JSON.parse(JSON.stringify(run)))!;
    expect(back).toEqual(run);
    for (const id of HABIT_IDS) expect([matsOf(back, id), craftedOf(back, id)]).toEqual([matsOf(run, id), craftedOf(run, id)]);
    for (const [i, h] of run.party.entries()) for (const slot of SLOT_IDS) expect(closetOf(back, back.party[i]!, slot)).toEqual(closetOf(run, h, slot));
    expect(pinned(back)).toBe('mend');
    expect(back.field.groups.map((g) => oddIn(back, g))).toEqual(run.field.groups.map((g) => oddIn(run, g)));
    // 이어서 해도 똑같이 흘러간다
    for (const r of [run, back]) {
      wearGear(r, leader(r), closetOf(r, leader(r), 'armor').at(-1)!);
      win(r, r.field.groups.find((g) => !g.boss)!);
      enter(r, DEPTH('molehill'));
    }
    expect(back).toEqual(run);
  });

  it.each(Object.keys(BROKEN))('%s: 거른다', (name) => {
    const r = copy(late()) as Loose;
    expect(isRun(r)).toBe(true);
    BROKEN[name]!(r);
    expect(isRun(r)).toBe(false);
  });

  it('있는 번호만 안다', () => {
    const real = HABIT_IDS.flatMap((id) => GRADES.map((grade) => craftNo(id, grade)));
    expect(new Set(real).size).toBe(HABIT_IDS.length * GRADES.length);
    for (let no = -1200; no < -1000; no++) {
      expect(knownNo(no), String(no)).toBe(real.includes(no));
      if (real.includes(no)) expect(craftNo(...(Object.values(habitIn({ id: no })!) as [HabitId, Grade]))).toBe(no);
    }
    for (const { no } of Object.values(HEIRLOOMS)) expect([knownNo(no), habitIn({ id: no }), isHeirloom({ id: no })]).toEqual([true, null, true]);
  });

  const OLD = Object.entries({ ...saves25, ...saves27, ...saves28 } as unknown as Record<string, Run>);
  it.each(OLD)('옛 저장본 %s: 여는 것만으로는 아무것도 새로 생기지 않는다', (_, saved) => {
    const run = reopen(structuredClone(saved))!;
    expect(run).not.toBeNull();
    expect(traces(run)).toEqual([]);
    expect(Object.keys(run.tally)).toHaveLength(Object.keys(saved.tally).length);
    expect(run.flags).toEqual(saved.flags);
    for (const h of run.party) expect(heroUnit(h, run.flags).habits).toBeUndefined();
  });

  it.each(OLD.filter(([, r]) => r.loop === 0))('결말 전의 옛 저장본 %s: 사냥터를 돌고 싸워도 재료와 장비가 생기지 않는다', (_, saved) => {
    const run = reopen(structuredClone(saved))!;
    for (const id of HABIT_IDS) {
      enter(run, DEPTH(HABITS[id].den));
      win(run, place(run, [HABITS[id].mob, HABITS[id].mob]));
    }
    goTown(run);
    expect(errandOf(run)?.at).not.toBe('smithy');
    expect(traces(run)).toEqual([]);
    expect(isRun(copy(run))).toBe(true);
  });
});

// ───────── 설명 글 ─────────

/** 한글로 끝나는 말의 받침. 없으면 0이다 */
const final = (word: string): number => (word.charCodeAt(word.length - 1) - 0xac00) % 28;

describe('설명 글', () => {
  it.each(HABIT_IDS.flatMap((id) => GRADES.map((grade) => ({ id, grade }))))('$id 세기 $grade: 글에 적힌 숫자가 싸움에서 듣는 숫자와 같다', ({ id, grade }) => {
    const run = late('rogue');
    for (let i = 0; i < grade; i++) forgeOne(run, id);
    wearGear(run, leader(run), craftedOf(run, id)!);
    const rule = heroUnit(leader(run), run.flags).habits![id]!;
    const text = habitText(id, grade);
    const said = [...text.matchAll(/(\d+(?:\.\d+)?)(%?)/g)].map(([, n, share]) => (share ? Number(n) / 100 : Number(n)));
    expect(said, text).toHaveLength(1);
    expect(said[0], text).toBeCloseTo(rule, 6);
    expect(text).not.toMatch(/[{}]|undefined|NaN/);
  });

  it('세기가 오를수록 이롭다', () => {
    for (const id of HABIT_IDS) {
      const by = GRADES.map((g) => strengthOf(id, g));
      // 껍데기는 몇 턴마다 돋는지라 작을수록 이롭다
      expect(by, id).toEqual([...new Set(by)].sort((a, b) => (id === 'husk' ? b - a : a - b)));
    }
  });

  it.each(HABIT_BY_CLASS)('$cls $id: 이름 뒤의 조사가 맞는다', ({ cls, id }) => {
    const run = goTown(late(cls));
    leader(run).mastery[CLASSES[cls].rise.skill] = { lv: 1, tries: 0 };
    const name = craftName(id, cls);
    expect(name.startsWith(`${MOBS[HABITS[id].mob].name} `)).toBe(true);
    pin(run, id);
    setMats(run, id, HABITS[id].cost[0]);
    expect(errandOf(run)!.text).toBe(`대장간에서 ${name}${final(name) ? '을' : '를'} 만든다`);
    craft(run, id);
    pin(run, id);
    const den = REGIONS[HABITS[id].den].name;
    expect(errandOf(run)!.text).toBe(`성문을 나가 ${den}${final(den) === 0 || final(den) === 8 ? '로' : '으로'} 간다`);
  });

  it('직업마다 여섯 이름이 모두 다르다', () => {
    for (const cls of CLASS_IDS) expect(new Set(HABIT_IDS.map((id) => craftName(id, cls))).size).toBe(HABIT_IDS.length);
  });
});
