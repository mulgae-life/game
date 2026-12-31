import { describe, expect, it } from 'vitest';
import { isRun } from '../src/app/storage';
import { summon } from '../src/core/battle';
import { gearStep } from '../src/core/loot';
import { CHARM_OF, charmFrom, cleared, closeBattle, count, enter, flagged, floorOf, goTown, knownRegions, lordsDown, madeRegions, met, newRun, nextLoop, openBattle, openChest, openDens, openRegions, placeOf, regionOf, spiritFrom, type Run } from '../src/core/run';
import { dayOf, goalOf, markSeen, sceneFor, songOf } from '../src/core/story';
import { CLASS_IDS, CLASSES } from '../src/data/classes';
import { DEN_IDS, DEN_MOBS, denOf } from '../src/data/dens';
import { ALL_FLOORS, FLOORS, REGIONS, REGION_IDS, densIn, firstFloor } from '../src/data/floors';
import { CHARMS } from '../src/data/gear';
import { TALE_CHARM_IDS } from '../src/data/tales';
import { BOSS_IDS, KING_IDS, LOOP_LEVELS, MOBS, keeperOf, retinue } from '../src/data/mobs';
import type { DenId } from '../src/core/types';
import { clearFloor, copy, outfit, squad, win } from './play';

// 곁 사냥터는 딸린 큰 사냥터의 주인을 이기면 열린다. 이야기는 곁 사냥터와 상관없이 흐른다

const lord = (run: Run) => run.field.groups.find((g) => g.boss)!;
/** 첫 주인을 이긴 두 사람 일행 */
function past(seed = 3): Run {
  const run = squad('warrior', 8, seed);
  run.party.length = 2;
  enter(run, 1);
  win(run, lord(run));
  return goTown(run);
}

describe('열리는 때', () => {
  it('이야기에서는 딸린 땅의 주인을 이기면 열리고, 다음 바퀴부터는 생겨 있는 곳이 모두 열려 있다', () => {
    const run = newRun('mage', 3);
    expect(openDens(run)).toEqual([]);
    const after = past();
    expect(openDens(after)).toEqual(densIn('meadow'));
    expect(knownRegions(after)).toEqual([...openRegions(after), ...densIn('meadow')]);
    // 아직 생기지 않은 곳은 있는 줄도 모른다
    expect(madeRegions(after)).toEqual([...REGION_IDS, ...DEN_IDS.filter((id) => !denOf(id).since)]);
    nextLoop(after);
    expect(openDens(after)).toEqual(DEN_IDS.filter((id) => !denOf(id).after));
    // 앞의 왕을 이겨야 열리는 곳은 아직 모른다
    expect(knownRegions(after)).toEqual([...REGION_IDS, ...DEN_IDS.filter((id) => !denOf(id).after)]);
    expect(madeRegions(after)).toEqual(knownRegions(after));
  });

  it('곁 사냥터를 돌아도 이야기의 길은 그대로다', () => {
    const run = past();
    const before = [run.reached, lordsDown(run), openRegions(run), dayOf(run)];
    for (const id of densIn('meadow')) {
      enter(run, firstFloor(id));
      expect([floorOf(run).region, placeOf(run), run.field.mate, songOf(run)]).toEqual([id, REGIONS[id].name, null, 'meadow']);
      win(run, lord(run));
      goTown(run);
    }
    expect([run.reached, lordsDown(run), openRegions(run), dayOf(run)]).toEqual(before);
    expect(cleared(run)).toBe(false);
    expect(run.beaten).toEqual(['tusk', ...densIn('meadow').map((id) => REGIONS[id].boss)]);
  });

  it('이긴 왕은 이번 바퀴에 다시 나오지 않는다', () => {
    const run = past();
    const depth = firstFloor('beehill');
    win(enter(run, depth), lord(run));
    expect(goalOf(run)).toBe('서낭당에서 마을로 돌아간다');
    expect(enter(run, depth).field.groups.some((g) => g.boss)).toBe(false);
    nextLoop(run);
    expect(lord(enter(run, depth)).mobs[0]).toBe('beequeen');
  });
});

describe('얻는 것', () => {
  it('왕마다 서로 다른 노리개를 하나씩 준다. 띠의 신은 노리개 대신 기운을 준다', () => {
    const gods = DEN_IDS.filter((id) => denOf(id).ring).map((id) => denOf(id).king);
    expect(gods.map(charmFrom)).toEqual(gods.map(() => null));
    expect(gods.every((id) => spiritFrom(id) !== null)).toBe(true);
    const all = [...BOSS_IDS.map((id) => CHARM_OF[id]), ...KING_IDS.filter((id) => !gods.includes(id)).map((id) => charmFrom(id)!)];
    expect(new Set(all).size).toBe(all.length);
    // 곁 이야기에서 얻는 것만 임자가 따로 없다
    expect(new Set([...all, ...TALE_CHARM_IDS])).toEqual(new Set(Object.keys(CHARMS)));
    expect(all.filter((id) => (TALE_CHARM_IDS as string[]).includes(id))).toEqual([]);
    const run = past();
    for (const id of densIn('meadow')) {
      win(enter(run, firstFloor(id)), lord(run));
      const charm = denOf(id).charm;
      expect([run.charms.at(-1), flagged(run, `owe:${charm}`)]).toEqual([charm, true]);
    }
    // 다음 바퀴에 또 이겨도 두 개가 되지 않는다
    nextLoop(run);
    win(enter(run, firstFloor('beehill')), lord(run));
    expect(run.charms.filter((c) => c === 'honeypot')).toHaveLength(1);
  });

  it('장비는 큰 사냥터와 그다음 사이의 힘을 갖는다', () => {
    for (const id of DEN_IDS.filter((x) => !denOf(x).since)) {
      const { land } = denOf(id);
      const next = REGION_IDS[REGION_IDS.indexOf(land) + 1];
      expect(gearStep(REGIONS[id].tier, 0)).toBeGreaterThan(gearStep(REGIONS[land].tier, 0));
      if (next) expect(gearStep(REGIONS[id].tier, 0)).toBeLessThan(gearStep(REGIONS[next].tier, 0));
    }
  });

  it('나중 바퀴에 생기는 곳의 장비는 그 바퀴에서 권장 레벨이 비슷한 땅들 사이의 힘을 갖는다', () => {
    for (const id of DEN_IDS.filter((x) => denOf(x).since)) {
      const { since, advise } = denOf(id);
      const step = gearStep(REGIONS[id].tier, since!);
      for (const r of REGION_IDS) expect(Math.sign(gearStep(REGIONS[r].tier, since!) - step), `${id} ${r}`).toBe(Math.sign(REGIONS[r].advise + since! * LOOP_LEVELS - advise));
    }
  });

  it('상자의 돈은 언제나 한 전 단위다', () => {
    const run = past();
    for (const loop of [0, 1]) for (const id of DEN_IDS) for (let i = 0; i < 5; i++) {
      run.loop = loop;
      enter(run, firstFloor(id));
      run.field.chests.forEach((_, n) => expect(openChest(run, n)!.coins % 1, REGIONS[id].name).toBe(0));
    }
    expect(run.coins % 1).toBe(0);
  });

  it('왕은 산삼과 쪽지를 주지 않는다', () => {
    const run = past();
    const { ginseng } = run.bag;
    const { length } = run.notes;
    win(enter(run, firstFloor('frogpond')), lord(run));
    expect([run.bag.ginseng, run.notes.length]).toEqual([ginseng, length]);
  });
});

describe('장면', () => {
  it('들어설 때, 왕을 만날 때, 이겼을 때 한 번씩 나온다', () => {
    for (const hero of CLASS_IDS) {
      const run = past();
      const { party } = squad(hero, 8);
      for (const id of DEN_IDS) {
        const { king, land } = denOf(id);
        // 땅을 하나 지날 때마다 직업마다 정해진 차례로 한 사람씩 는다
        run.party = [hero, ...CLASSES[hero].mates].slice(0, REGIONS[land].tier + 2).map((cls) => party.find((h) => h.cls === cls)!);
        enter(run, firstFloor(id));
        for (const m of [{ at: 'floor' }, { at: 'before', boss: king }, { at: 'after', boss: king }] as const) {
          const scene = sceneFor(run, m)!;
          expect(scene.steps.length, `${id} ${m.at}`).toBeGreaterThan(1);
          // 주인공은 말하지 않는다. 그 자리에 없는 사람도 말하지 않는다
          for (const s of scene.steps) if (s.t === 'say' && (CLASS_IDS as string[]).includes(s.who)) expect(run.party.slice(1).map((h) => h.cls), `${id} ${m.at}`).toContain(s.who);
          markSeen(run, scene);
          expect(sceneFor(run, m), `${id} ${m.at}`).toBeNull();
        }
      }
      nextLoop(run);
      for (const id of DEN_IDS) expect([sceneFor(enter(run, firstFloor(id)), { at: 'floor' }), sceneFor(run, { at: 'before', boss: denOf(id).king })]).toEqual([null, null]);
    }
  });
});

describe('저장본', () => {
  it('곁 사냥터에 있던 판과 왕을 이긴 판을 이어 한다', () => {
    const run = past();
    for (const id of DEN_IDS) {
      win(enter(run, firstFloor(id)), lord(run));
      expect(isRun(copy(run)), id).toBe(true);
    }
    expect(isRun({ ...copy(run), depth: ALL_FLOORS.length })).toBe(false);
    expect(isRun({ ...copy(run), reached: FLOORS.length })).toBe(false);
    expect(isRun({ ...copy(run), beaten: ['bee'] })).toBe(false);
  });

  // 저장본의 depth는 이 배열의 번호다. 차례가 바뀌면 이미 공개한 판이 엉뚱한 곳에서 열린다.
  // 모든 층과 견주므로, 새 사냥터를 더하면 이 목록의 끝에도 적어야 통과한다
  it('공개한 층의 번호가 바뀌지 않는다', () => {
    expect(ALL_FLOORS.map((f) => f.id)).toEqual([
      'meadow1', 'meadow2', 'ratden1', 'ratden2', 'foxden1', 'foxden2', 'goblin1', 'goblin2', 'haunt1', 'haunt2', 'lake1', 'lake2', 'void1',
      'beehill1', 'frogpond1', 'anthill1', 'cabbage1', 'ricefield1', 'molehill1',
      'snakepit1', 'centden1', 'mushroom1', 'oldwell1', 'granary1',
      'wolfden1', 'deerwood1', 'spiderwood1', 'chestnut1', 'flowerbed1', 'cliffnest1', 'ginsengvale1',
      'owlwood1', 'badgerden1', 'bamboo1', 'pinepass1', 'cicadavale1', 'burntpass1',
      'graveyard1', 'oldhouse1', 'silkhouse1', 'belltower1', 'lanternyard1', 'shrine1',
      'mosquito1', 'crocriver1', 'mudflat1', 'carpfalls1', 'reedbed1', 'watermill1',
      'blankfield1', 'scrapyard1', 'dinovale1', 'snowfield1', 'dunes1', 'cloudsea1', 'testroom1',
      'foldroom1', 'tigeryard1',
      'kitehill1', 'longporch1', 'yutfield1', 'yarnyard1', 'trickfair1', 'roostyard1', 'ballalley1', 'fortuneyard1',
      'dashlane1', 'bellhill1', 'ricepass1', 'moonmill1',
    ]);
  });
});

describe('곁 사냥터의 자료', () => {
  it.each(DEN_IDS)('%s: 몹이 모두 나오고, 무리는 약한 것부터 적혀 있다', (id: DenId) => {
    const { mobs, king, lord: l, floor, skills } = denOf(id);
    // 왕과 싸울 때만 나오는 것은 무리에 없다
    expect(new Set([...floor.groups.flat(), ...retinue(king)])).toEqual(new Set(Object.keys(mobs)));
    expect(floor.groups.every((g) => g.length <= 4)).toBe(true);
    const power = (g: string[]): number => g.reduce((n, m) => n + MOBS[m as keyof typeof DEN_MOBS].exp, 0);
    const half = Math.ceil(floor.groups.length / 2);
    const mean = (list: string[][]): number => list.reduce((n, g) => n + power(g), 0) / list.length;
    expect(mean(floor.groups.slice(0, half))).toBeLessThan(mean(floor.groups.slice(half)));
    // 적어 둔 기술은 누군가 쓴다
    const words = JSON.stringify([mobs, l]);
    expect(Object.keys(skills).filter((s) => !words.includes(`"${s}"`))).toEqual([]);
    expect(MOBS[king].level).toBeGreaterThanOrEqual(Math.max(...Object.values(mobs).map((m) => m.level)));
  });
});

it('왕과 싸울 때만 나오는 것은 왕과 함께 알고, 사냥터의 다른 몹은 저마다 만나야 안다', () => {
  expect(KING_IDS.flatMap(retinue)).toEqual(['slough', 'roachling', 'redbud', 'whitebud', 'goldbud', 'bobbin', 'nut2', 'nut3', 'sprout']);
  expect([keeperOf('slough'), keeperOf('roachling'), keeperOf('orb'), keeperOf('viper')]).toEqual(['housesnake', 'roachking', 'imugi', undefined]);
  const run = past();
  expect(met(run, 'slough')).toBe(false);
  win(enter(run, firstFloor('snakepit')), lord(run));
  expect([met(run, 'housesnake'), met(run, 'slough'), met(run, 'roachling')]).toEqual([true, true, false]);
});

it('왕에게 불려 나올 때만 볼 수 있는 것은 쓰러뜨린 만큼 도감에 세고, 얻을 것은 주지 않는다', () => {
  const run = past();
  enter(run, firstFloor('snakepit'));
  const g = lord(run);
  const b = openBattle(run, g, false);
  summon(b, [], ['slough', 'slough', 'viper'], true);
  // 허물 하나와 살모사가 쓰러지고, 남은 허물은 흩어진다
  for (const mob of ['slough', 'viper']) b.units.find((u) => u.mob === mob)!.hp = 0;
  b.over = 'win';
  b.slain = [...g.mobs];
  const before = count(run, 'kill');
  closeBattle(run, b, g);
  expect((['housesnake', 'slough', 'viper'] as const).map((id) => count(run, `kill:${id}`))).toEqual([1, 1, 0]);
  expect(count(run, 'kill') - before).toBe(g.mobs.length);
});

it('두 사람이 첫 주인을 이긴 뒤 여섯 곳을 모두 돈다', () => {
  const run = outfit(past(5), 0);
  let falls = 0;
  for (const id of densIn('meadow')) {
    enter(run, firstFloor(id));
    falls += clearFloor(run);
    expect(met(run, denOf(id).king), id).toBe(true);
    outfit(goTown(run), 0);
  }
  expect(falls).toBeLessThan(6);
  expect(regionOf(enter(run, 2)).id).toBe('ratden');
});
