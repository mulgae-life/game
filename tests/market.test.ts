import { describe, expect, it } from 'vitest';
import { ACORN_PRICE, adviseOf, buy, canRank, choresOf, forge, forgeLimit, forgePrice, rankUp, restAtInn, rise, roomPrice, sellAcorns, takeWay } from '../src/core/market';
import { accept, finish } from '../src/core/deeds';
import { artsOf, equip, statsOf, titleOf } from '../src/core/party';
import { enter, leader, newRun, nextLoop, takeBuild, type Run } from '../src/core/run';
import type { Gear } from '../src/core/types';
import { BUILDS, CLASSES, CLASS_IDS, RANK_LEVELS, SLOTS } from '../src/data/classes';
import { FLOORS, REGIONS } from '../src/data/floors';
import { FORGE_MAX } from '../src/data/gear';
import { ITEMS, ITEM_IDS } from '../src/data/items';
import { BOSS_IDS } from '../src/data/mobs';
import { questOf } from '../src/data/quests';
import { squad } from './play';

const rich = (coins = 100_000): Run => Object.assign(newRun('warrior', 3), { coins });
const sword = (atk: number): Gear => ({ id: atk, slot: 'weapon', cls: 'warrior', rarity: 0, name: '목검', atk, def: 0, hp: 0, mp: 0, leech: 0, power: 0, crit: 0, price: 10 });

describe('사고팔기', () => {
  it('값을 치르고 물건을 하나 받는다', () => {
    for (const id of ITEM_IDS) {
      const run = rich(ITEMS[id].price);
      const had = run.bag[id];
      expect(buy(run, id)).toBe(true);
      expect([run.coins, run.bag[id]]).toEqual([0, had + 1]);
    }
  });

  it('돈이 모자라면 사지 못하고 아무것도 바뀌지 않는다', () => {
    const run = rich(ITEMS.ginseng.price - 1);
    expect(buy(run, 'ginseng')).toBe(false);
    expect([run.coins, run.bag.ginseng]).toEqual([ITEMS.ginseng.price - 1, 0]);
  });

  it('떠돌이 장수는 웃돈을 받는다', () => {
    const run = rich(1000);
    buy(run, 'meat', 1.5);
    expect(run.coins).toBe(1000 - 27);
  });

  it('도토리는 한꺼번에 판다', () => {
    const run = rich(0);
    run.bag.acorn = 7;
    expect(sellAcorns(run)).toBe(7 * ACORN_PRICE);
    expect([run.coins, run.bag.acorn]).toEqual([28, 0]);
  });

  it('도토리를 찾는 부탁을 맡고 있으면 건넬 만큼은 남긴다', () => {
    const run = rich(0);
    const { n } = questOf('acorn').need;
    accept(run, 'acorn');
    run.bag.acorn = n + 2;
    expect(sellAcorns(run)).toBe(2 * ACORN_PRICE);
    expect(sellAcorns(run)).toBe(0);
    expect(run.bag.acorn).toBe(n);
    finish(run, 'acorn');
    run.bag.acorn = 3;
    expect(sellAcorns(run)).toBe(3 * ACORN_PRICE);
  });
});

describe('주막', () => {
  it('방값을 내고 모두 기운을 되찾는다', () => {
    const run = rich(100);
    Object.assign(leader(run), { hp: 1, mp: 0 });
    expect(restAtInn(run)).toBe(roomPrice(run));
    expect(run.coins).toBe(100 - roomPrice(run));
    expect([leader(run).hp, leader(run).mp]).toEqual([statsOf(leader(run)).maxHp, statsOf(leader(run)).maxMp]);
  });

  it('돈이 없어도 재워 준다', () => {
    const run = rich(2);
    leader(run).hp = 1;
    expect(restAtInn(run)).toBe(2);
    expect(run.coins).toBe(0);
    expect(leader(run).hp).toBe(statsOf(leader(run)).maxHp);
  });

  it('하늘문이 열린 마지막 밤에는 방값을 받지 않는다', () => {
    const run = enter(rich(100), FLOORS.length - 1);
    run.beaten = BOSS_IDS.filter((id) => id !== 'bulgasari');
    expect(roomPrice(run)).toBe(0);
    nextLoop(run);
    expect(roomPrice(run)).toBeGreaterThan(0);
  });

  it('사냥터가 열릴수록, 바퀴가 돌수록 방값이 오른다', () => {
    const run = rich();
    const first = roomPrice(run);
    const deep = roomPrice(enter(run, FLOORS.length - 1));
    nextLoop(run);
    expect(deep).toBeGreaterThan(first);
    expect(roomPrice(run)).toBeGreaterThan(deep);
  });
});

describe('벼리기', () => {
  it('값을 치르고 한 단계 오르며 능력치가 는다', () => {
    const run = rich();
    const h = leader(run);
    const before = statsOf(h);
    const price = forgePrice(h, 'weapon')!;
    expect(forge(run, h, 'weapon')).toBe(true);
    expect(run.coins).toBe(100_000 - price);
    expect(h.forge).toEqual({ weapon: 1, armor: 0 });
    expect(statsOf(h).atk).toBeGreaterThan(before.atk);
  });

  it('돈이 모자라면 벼리지 못한다', () => {
    const run = rich(forgePrice(leader(rich()), 'weapon')! - 1);
    expect(forge(run, leader(run), 'weapon')).toBe(false);
    expect(leader(run).forge.weapon).toBe(0);
  });

  it('열린 사냥터 수만큼만 벼릴 수 있고 마지막 사냥터에서 끝까지 풀린다', () => {
    const run = rich();
    const h = leader(run);
    while (forge(run, h, 'armor'));
    expect([h.forge.armor, forgeLimit(run)]).toEqual([1, 1]);
    enter(run, FLOORS.length - 1);
    while (forge(run, h, 'armor'));
    expect(h.forge.armor).toBe(FORGE_MAX);
    expect(forgePrice(h, 'armor')).toBeNull();
  });

  it('다음 바퀴에 사냥터가 닫혀도 벼릴 수 있다', () => {
    const run = rich();
    nextLoop(run);
    expect(forgeLimit(run)).toBe(FORGE_MAX);
  });

  it('장비를 바꿔도 벼린 단계가 남는다', () => {
    const run = rich();
    const h = leader(run);
    equip(h, sword(10));
    forge(run, h, 'weapon');
    equip(h, sword(20));
    expect(h.forge.weapon).toBe(1);
  });

  it('옷을 벼리면 늘어난 만큼 체력도 찬다', () => {
    const run = rich();
    const h = leader(run);
    forge(run, h, 'armor');
    expect(h.hp).toBe(statsOf(h).maxHp);
  });
});

describe('승급', () => {
  it('12레벨과 20레벨에 한 번씩, 모두 두 번 승급한다', () => {
    const run = rich();
    const h = leader(run);
    const ranks = Array.from({ length: 25 }, (_, i) => {
      h.level = i + 1;
      if (!canRank(h)) return null;
      rankUp(run, h);
      return [h.level, titleOf(h, run.flags)];
    }).filter(Boolean);
    expect(ranks).toEqual([[12, '선봉장'], [20, '대장군']]);
    expect(artsOf(h, run.flags)).toEqual(['callus', 'unyield']);
  });

  it('둘째 갈래로도 승급하고, 이미 한 승급의 갈래만 다시 고른다', () => {
    const run = rich();
    const h = leader(run);
    h.level = RANK_LEVELS[1];
    const [first, second] = CLASSES[h.cls].ranks;
    rankUp(run, h, 1);
    expect(titleOf(h, run.flags)).toBe(first[1].name);
    expect(() => takeWay(run, h, 1, 1)).toThrow();
    takeWay(run, h, 0, 0);
    expect(titleOf(h, run.flags)).toBe(first[0].name);
    rankUp(run, h, 1);
    expect(titleOf(h, run.flags)).toBe(second[1].name);
    expect(artsOf(h, run.flags)).toEqual([first[0].art, second[1].art]);
  });

  it('레벨이 모자라면 승급하지 못한다', () => {
    const run = rich();
    const h = leader(run);
    expect(() => rankUp(run, h)).toThrow();
    expect(h.rank).toBe(0);
  });
});

it('권장 레벨은 바퀴가 돌면 함께 오른다', () => {
  const run = rich();
  expect(adviseOf(run, 'ratden')).toBe(REGIONS.ratden.advise);
  nextLoop(run);
  expect(adviseOf(run, 'meadow')).toBeGreaterThan(REGIONS.void.advise);
});

describe('아직 하지 않은 준비', () => {
  it('처음에는 짚어 줄 것이 없다', () => {
    expect(choresOf(newRun('mage', 3))).toEqual([]);
  });

  it('더 세지는 승급, 벼리기, 노리개의 차례로 짚고, 하고 나면 사라진다', () => {
    const run = rich(forgePrice(leader(rich()), 'weapon')!);
    run.charms = ['tusk'];
    const h = leader(run);
    h.level = 12;
    expect(choresOf(run)).toEqual(['rank', 'forge', 'charm']);
    h.charm = 'tusk';
    rankUp(run, h);
    forge(run, h, 'weapon');
    expect(choresOf(run)).toEqual([]);
  });

  it('처음 배운 기술 넷을 그대로 쓰면 짚고, 권하는 짜임이나 손수 고른 것이면 짚지 않는다', () => {
    for (const cls of CLASS_IDS) {
      const run = newRun(cls, 3);
      const h = leader(run);
      h.level = 24;
      h.rank = 2;
      h.slots = CLASSES[cls].skills.slice(0, SLOTS);
      expect(choresOf(run), cls).toEqual(['skill']);
      // 새해에 승급하며 새 기술이 끼워져도 나머지 넷은 그대로다
      const risen = { ...run, loop: 1, party: [structuredClone(h)] };
      rise(risen, leader(risen));
      expect(choresOf(risen), `${cls} 승급`).toEqual(['skill']);
      h.slots = [...CLASSES[cls].skills.slice(1, SLOTS), CLASSES[cls].skills.at(-1)!];
      expect(choresOf(run), cls).toEqual([]);
      BUILDS[cls].forEach((_, i) => {
        takeBuild(run, h, i);
        expect(choresOf(run), `${cls} ${i}`).toEqual([]);
      });
    }
  });

  it('노리개가 사람보다 적으면 모두 달고 난 뒤에는 짚지 않는다', () => {
    const run = Object.assign(squad('warrior', 9), { charms: ['tusk'], coins: 0 });
    run.party[2]!.charm = 'tusk';
    expect(choresOf(run)).toEqual([]);
  });
});
