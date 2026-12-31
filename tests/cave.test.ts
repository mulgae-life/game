import { describe, expect, it } from 'vitest';
import { revive as restore } from '../src/app/storage';
import { living, resolveRound } from '../src/core/battle';
import { mobUnit, proof } from '../src/core/battle/state';
import { canFill, caveOpen, enterCave, fillCharms, gatesOf, holderOf, kingsFor, nextFloor, putOn, takeOff, wornIn } from '../src/core/cave';
import { carve } from '../src/core/deeds';
import { at, flood, type Field, type MobGroup } from '../src/core/field';
import { WALL } from '../src/core/craft';
import { gearGain, gearStep, stepOf } from '../src/core/loot';
import { rise } from '../src/core/market';
import { makeRng } from '../src/core/rng';
import { dropOf, forkRoom, leftIn, passBy, prizeOf as ahead, restRoom, roadAt, shutRoads, slides, tigerRoom, type Road } from '../src/core/room';
import {
  beaten, bundleLeft, bundlePrice, buyBundle, caveOf, closeBattle, count, enter, flagged, floorOf, goTown, landsHere, LAST_CAVE, leader, lossesTo, nextLoop, openBattle, openChest, PICK, pickLoot, placeOf, raiseFlag, regionOf, revive, stackCairn, stepRegen, strungFlag, strungOf, tiredOf, wearCharm, wearer, type Run,
} from '../src/core/run';
import { errandOf, foeAhead, goalOf, markSeen, sceneFor } from '../src/core/story';
import { rivalsOf } from '../src/core/yard';
import type { CharmId, DenId, KingId, MobId, Pt, RegionId } from '../src/core/types';
import { CAVE, PRIZES, SUITS, SWALLOWED, TIGERS, caveLevel, caveMight, charmsAt, hallOf, stretchOf, tigerAt, type PrizeId } from '../src/data/cave';
import { CLASS_IDS } from '../src/data/classes';
import { DEEP_DENS, DEN_IDS } from '../src/data/dens';
import type { FeatId } from '../src/data/feats';
import { REGIONS, REGION_IDS, dwellers, firstFloor, floorsOf, landOf } from '../src/data/floors';
import { CHARMS, charmOf, wears } from '../src/data/gear';
import { KING_IDS, MOBS, escortOf, isBoss } from '../src/data/mobs';
import { autoAll, copy, outfit, squad, win } from './play';

const CHARM_IDS = Object.keys(CHARMS) as CharmId[];

/** 결말 이튿날, 굴의 열쇠까지 얻은 일행 */
function digger(seed = 7, { level = 31, kings = KING_IDS, charms = CHARM_IDS }: { level?: number; kings?: KingId[]; charms?: CharmId[] } = {}): Run {
  const run = outfit(squad('warrior', level, seed), 6);
  run.loop = 1;
  for (const k of new Set([CAVE.key, ...kings])) run.tally[`kill:${k}`] = 1;
  run.charms = [...charms];
  return run;
}

/** 그 자리의 바로 옆까지 걸어갈 수 있는지. 무리가 선 칸은 지나지 못한다 */
function near(f: Field, to: Pt): boolean {
  const shut = { ...f, block: [...f.block] } as Field;
  for (const g of f.groups) shut.block[at(f, g.x, g.y)] = 1;
  const d = flood(shut, f.start);
  return [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([x, y]) => (d[at(f, to.x + x!, to.y + y!)] ?? -1) >= 0);
}
const onto = (f: Field, to: Pt): boolean => flood(f, f.start)[at(f, to.x, to.y)]! >= 0;
const things = (f: Field): Pt[] => [...f.chests, ...f.spots];
const mine = (f: Field, g: MobGroup): Pt | undefined => things(f).find((p) => Math.abs(p.x - g.x) <= 1);
/** 그 무리가 지키는 길의 것 */
function prizeOf(f: Field, g: MobGroup): PrizeId {
  const p = mine(f, g);
  if (!p) return 'slide';
  return 'kind' in p ? (p.kind as PrizeId) : g.boss ? 'king' : 'chest';
}
const maws = (f: Field): string[] => f.props.filter((p) => p.kind.startsWith('maw')).sort((a, b) => a.x - b.x).map((p) => p.kind);

/** 길 끝의 것을 정해 만든 갈림길 */
const forkOf = (prizes: PrizeId[], mobs: MobId[] = ['bee']): Field => forkRoom(makeRng(1), REGIONS.meadow, prizes.map((prize): Road => ({ prize, mobs: prize === 'king' ? ['bullfrog', ...escortOf('bullfrog')] : [...mobs] })));

/** 갈림길 층 여럿. 층과 씨앗을 달리해 많이 만들어 본다 */
function* forks(many = 40): Generator<Run> {
  for (let seed = 1; seed <= many; seed++) for (const floor of [1, 4, 9, 13, 26, 38, 47, 71]) yield enterCave(digger(seed), floor);
}

describe('굴의 층', () => {
  it('열 층마다 호랑이가 있고, 그 가운데 층에서 쉰다', () => {
    const halls = Array.from({ length: 60 }, (_, i) => hallOf(i + 1));
    halls.forEach((h, i) => expect(h, `${i + 1}층`).toBe((i + 1) % 10 === 0 ? 'tiger' : (i + 1) % 10 === 5 ? 'rest' : 'roads'));
  });

  it('내려갈수록 레벨이 오르고, 공격이 체력보다 빨리 오른다', () => {
    for (let f = 2; f <= 200; f++) {
      const [up, down] = [caveMight(f - 1), caveMight(f)];
      expect(caveLevel(f)).toBeGreaterThanOrEqual(caveLevel(f - 1));
      for (const who of ['pack', 'boss'] as const) {
        expect(down[who].hp).toBeGreaterThan(up[who].hp);
        expect(down[who].atk / up[who].atk).toBeGreaterThan(down[who].hp / up[who].hp);
      }
    }
  });

  it('노리개는 묶음마다 하나씩 더 달고 다섯에서 멈춘다', () => {
    expect([1, 10, 11, 20, 21, 30, 31, 40, 41, 200].map(charmsAt)).toEqual([2, 2, 3, 3, 4, 4, 5, 5, 5, 5]);
  });

  it('층의 몹은 그 층이 빌린 사냥터에 사는 것이고, 한 번 내려가는 동안 같은 사냥터가 되풀이되지 않는다', () => {
    for (let seed = 1; seed <= 30; seed++) for (const gate of [0, 10, 20, 50]) {
      const run = digger(seed);
      const seen: string[] = [];
      for (let step = 1; step < CAVE.stretch; step++) {
        enterCave(run, gate + step);
        const home = regionOf(run).id;
        seen.push(home);
        for (const g of run.field.groups.filter((x) => !x.boss)) {
          expect(g.mobs.length).toBeLessThanOrEqual(4);
          const guests = g.mobs.filter((m) => !dwellers(home).includes(m));
          expect(guests.length, `${gate + step}층 ${g.mobs.join()}`).toBeLessThanOrEqual(1);
          if (gate + step < CAVE.mixed[0]) expect(guests).toEqual([]);
        }
      }
      expect(new Set(seen).size, seen.join()).toBe(seen.length);
    }
  });

  /** 이 묶음에서 처음 나오는, 굴에만 있는 사냥터 */
  const ownOf = (stretch: number): DenId[] => DEEP_DENS.filter((id) => stretchOf(REGIONS[id].deep!) === stretch);

  it('굴에만 있는 사냥터는 처음 나오는 묶음의 정해진 층과 그 주인의 층에만 나온다', () => {
    expect(DEEP_DENS.length).toBeGreaterThan(0);
    for (let seed = 1; seed <= 10; seed++) {
      const run = digger(seed);
      for (const id of DEEP_DENS) {
        const top = stretchOf(REGIONS[id].deep!) * CAVE.stretch;
        const at = Array.from({ length: top + CAVE.stretch }, (_, i) => i + 1).filter((floor) => hallOf(floor) !== 'rest' && regionOf(enterCave(run, floor)).id === id);
        expect(at, id).toEqual([...CAVE.haunts.map((step) => top + step), top + CAVE.stretch]);
      }
    }
  });

  it('호랑이의 사냥터는 호랑이의 층에만 나오고, 바로 위 묶음에서 지나온 곳은 다시 나오지 않는다', () => {
    for (let seed = 1; seed <= 25; seed++) {
      const run = digger(seed);
      const homes: string[][] = [];
      for (let floor = 1; floor <= 60; floor++) {
        enterCave(run, floor);
        if (hallOf(floor) !== 'rest') (homes[Math.floor((floor - 1) / CAVE.stretch)] ??= []).push(regionOf(run).id);
      }
      homes.forEach((now, i) => {
        const both = [...new Set(homes[i - 1]), ...now.filter((id) => !ownOf(i).some((x) => x === id))];
        expect(new Set(both).size, `${i + 1}번째 묶음: ${both.join()}`).toBe(both.length);
      });
      // 처음 서른 층은 바닥까지 한 번에 내려가도 되풀이되지 않는다
      const early = homes.slice(0, SWALLOWED.length).flat();
      expect(new Set(early).size).toBe(early.length);
    }
  });

  it('끼어드는 몹은 이 묶음에서 들르지 않는 사냥터에 산다', () => {
    for (let seed = 1; seed <= 25; seed++) for (const gate of [0, 10, 20, 40]) {
      const run = digger(seed);
      const homes = new Set<string>();
      const guests: MobId[] = [];
      for (let step = 1; step <= CAVE.stretch; step++) {
        const { groups } = enterCave(run, gate + step).field;
        const home = regionOf(run).id;
        if (hallOf(step) !== 'rest') homes.add(home);
        if (hallOf(step) === 'roads') guests.push(...groups.filter((g) => !g.boss).flatMap((g) => g.mobs.filter((m) => !dwellers(home).includes(m))));
      }
      expect(guests.length).toBeGreaterThan(0);
      for (const id of homes) expect(guests.filter((m) => dwellers(id as RegionId).includes(m)), `${gate}층 아래 ${id}`).toEqual([]);
    }
  });

  it('묶음마다 정해진 땅의 사냥터만 나오고, 그 아래로는 모든 땅이 나온다', () => {
    const lands = (gate: number): string[] => {
      const met = new Set<string>();
      for (let seed = 1; seed <= 25; seed++) {
        const run = digger(seed);
        for (let step = 1; step < CAVE.stretch; step++) if (hallOf(step) === 'roads') met.add(landOf(regionOf(enterCave(run, gate + step)).id));
      }
      return [...met].sort();
    };
    SWALLOWED.forEach((want, i) => expect(lands(i * CAVE.stretch), `${i + 1}번째 묶음`).toEqual([...want].sort()));
    expect(lands(SWALLOWED.length * CAVE.stretch)).toEqual([...REGION_IDS].sort());
  });

  it('좋은 것일수록 센 무리가 지키고, 왕은 세 길 어디에나 선다', () => {
    const worth = Object.keys(PRIZES) as PrizeId[];
    const met = new Set<PrizeId>();
    const thrones = new Set<number>();
    for (let seed = 1; seed <= 60; seed++) {
      const run = enterCave(digger(seed), 1 + (seed % 4));
      const { field: f } = run;
      const roads = f.groups.map((g) => ({ prize: prizeOf(f, g), boss: g.boss, rank: floorOf(run).groups.findIndex((x) => x.join() === g.mobs.join()) }));
      roads.forEach((r, i) => {
        met.add(r.prize);
        if (r.boss) thrones.add(i);
      });
      expect(roads.filter((r) => r.boss).length).toBeLessThanOrEqual(1);
      const packs = roads.filter((r) => !r.boss).sort((a, b) => worth.indexOf(a.prize) - worth.indexOf(b.prize));
      expect(packs.every((r) => r.rank >= 0)).toBe(true);
      expect(packs.map((r) => r.rank), packs.map((r) => r.prize).join()).toEqual(packs.map((r) => r.rank).sort((a, b) => a - b));
    }
    expect([...met].sort()).toEqual([...worth].sort());
    expect([...thrones].sort()).toEqual([0, 1, 2]);
  });

  it('다른 사냥터의 몹은 센 무리부터 낀다', () => {
    const worth = Object.keys(PRIZES) as PrizeId[];
    let mixed = 0;
    for (let seed = 1; seed <= 60; seed++) for (const floor of [7, 13]) {
      const run = enterCave(digger(seed), floor);
      const { field: f } = run;
      for (const g of f.groups.filter((x) => !x.boss && x.mobs.some((m) => !dwellers(regionOf(run).id).includes(m)))) {
        mixed++;
        expect(worth.indexOf(prizeOf(f, g))).toBe(Math.max(...f.groups.map((x) => worth.indexOf(prizeOf(f, x)))));
      }
    }
    expect(mixed).toBeGreaterThan(40);
  });

  it('깊어지면 다른 사냥터의 몹이 낀 무리가 늘어난다', () => {
    const mixed = (floor: number): number => {
      let n = 0;
      for (let seed = 1; seed <= 40; seed++) {
        const run = enterCave(digger(seed, { kings: [] }), floor);
        n += run.field.groups.filter((g) => g.mobs.some((m) => !dwellers(regionOf(run).id).includes(m))).length;
      }
      return n / 40;
    };
    const [few, more, most] = [mixed(7), mixed(27), mixed(47)];
    expect(few).toBeGreaterThan(0.8);
    expect(few).toBeLessThanOrEqual(1);
    expect(more).toBeGreaterThan(1.6);
    expect(most).toBeGreaterThan(2.4);
  });

  it('왕의 길은 이겨 본 왕만 지키고, 굴의 호랑이는 길에 나오지 않는다', () => {
    for (const run of forks(12)) expect(run.field.groups.filter((g) => g.mobs.some((m) => (TIGERS as MobId[]).includes(m)))).toEqual([]);
    const met = new Set<MobId>();
    const some: KingId[] = ['bullfrog', 'reishi'];
    for (let seed = 1; seed <= 60; seed++) {
      expect(enterCave(digger(seed, { kings: [] }), 3).field.groups.some((g) => g.boss)).toBe(false);
      for (const g of enterCave(digger(seed, { kings: some }), 3).field.groups.filter((x) => x.boss)) {
        met.add(g.mobs[0]!);
        expect(g.mobs).toEqual([g.mobs[0], ...escortOf(g.mobs[0] as KingId)]);
      }
    }
    expect([...met].sort()).toEqual([...some].sort());
    expect(kingsFor(digger(1, { kings: [...some, 'cursetiger'] }))).toEqual(some);
  });

  it('호랑이는 다섯이 돌아가며 나온다', () => {
    expect([10, 20, 30, 40, 50, 60, 70, 80, 90, 100].map(tigerAt)).toEqual([...TIGERS, ...TIGERS]);
    for (const floor of [10, 20, 30, 40]) {
      const run = enterCave(digger(floor), floor);
      expect(run.field.groups).toHaveLength(1);
      expect(run.field.groups[0]!.mobs[0]).toBe(tigerAt(floor));
      expect(REGIONS[regionOf(run).id].boss).toBe(tigerAt(floor));
    }
  });
});

describe('굴의 방', () => {
  it('길마다 무리가 막고 있어, 이기기 전에는 길 끝의 것에도 문에도 닿지 못한다', () => {
    for (const { field: f } of forks()) {
      expect(f.groups).toHaveLength(3);
      expect(new Set(f.groups.map((g) => g.id)).size).toBe(3);
      expect(f.exit).toBeNull();
      expect(maws(f)).toHaveLength(3);
      expect(f.chests.filter((c) => c.mimic || c.open)).toEqual([]);
      for (const p of things(f)) expect(near(f, p)).toBe(false);
      // 무리에게는 어느 길이든 바로 걸어간다
      for (const g of f.groups) expect(near(f, g)).toBe(true);
    }
  });

  it('들어선 자리에서 곧장 걸어도 무리와 부딪히지 않는다', () => {
    for (const { field: f } of forks()) for (const g of f.groups) {
      expect(g.x).not.toBe(f.start.x);
      expect(g.y).not.toBe(f.start.y);
    }
  });

  it('길 앞에서 알려 주는 것이 그 길 끝에 놓인 것이다', () => {
    const all = Object.keys(PRIZES) as PrizeId[];
    for (const a of all) for (const b of all) for (const c of all) {
      if (new Set([a, b, c]).size < 3) continue;
      const f = forkOf([a, b, c]);
      expect(f.groups.map((g) => ahead(f, g))).toEqual([a, b, c]);
    }
  });

  it('길 끝의 것은 저마다 문 옆에, 양쪽 길에서는 방의 가운데 쪽에 놓인다', () => {
    const f = forkOf(['cairn', 'chest', 'spring']);
    const at = f.groups.map((g) => mine(f, g)!.x - g.x);
    expect(at.map(Math.abs)).toEqual([1, 1, 1]);
    expect([at[0], at[2]]).toEqual([1, -1]);
  });

  it('길 끝의 것은 다른 길에 선 왕의 몸에 가리지 않는다', () => {
    for (const roads of [['king', 'cairn', 'chest'], ['cairn', 'king', 'chest'], ['cairn', 'chest', 'king']] as PrizeId[][]) {
      const f = forkOf(roads);
      const king = f.groups.find((g) => g.boss)!;
      for (const g of f.groups.filter((x) => x !== king)) expect(Math.abs(mine(f, g)!.x - king.x), roads.join()).toBeGreaterThan(3);
    }
  });

  it('길과 길 사이의 벽을 눌러도 가까운 길을 고른 것으로 알고, 길목의 앞은 그냥 걷는다', () => {
    const f = forkOf(['chest', 'cairn', 'spring']);
    const [left, , right] = f.groups;
    for (let y = 0; y <= left!.y; y++) for (let x = 0; x < f.w; x++) {
      const road = roadAt(f, { x, y })!;
      expect(Math.abs(road.x - x), `${x},${y}`).toBe(Math.min(...f.groups.map((g) => Math.abs(g.x - x))));
    }
    expect([roadAt(f, { x: 0, y: 0 }), roadAt(f, { x: f.w - 1, y: 3 })]).toEqual([left, right]);
    for (let x = 0; x < f.w; x++) expect(roadAt(f, { x, y: left!.y + 1 })).toBeUndefined();
    // 호랑이의 방은 넓게 트여 있어 옆을 지나 걸을 수 있다
    const lair = tigerRoom(makeRng(3), REGIONS.meadow, ['flametiger']);
    expect([roadAt(lair, { x: 6, y: 2 }), roadAt(lair, { x: 3, y: 3 })]).toEqual([lair.groups[0], undefined]);
  });

  it('돌탑을 지나가겠다고 하면 할 일이 문으로 이끌고, 그 말은 저장되지 않는다', () => {
    const run = enterCave(digger(), 2);
    run.field = forkOf(['cairn', 'chest', 'spring']);
    win(run, run.field.groups[0]!);
    expect(goalOf(run)).toBe('길 끝의 것을 챙긴다');
    const before = JSON.stringify(run);
    passBy(run.field.spots.find((s) => s.kind === 'cairn')!);
    expect([leftIn(run.field), goalOf(run), JSON.stringify(run) === before]).toEqual([null, '문으로 내려간다', true]);
    expect(goalOf(copy(run))).toBe('길 끝의 것을 챙긴다');
  });

  it('동아줄은 언제나 잡을 수 있다', () => {
    const rooms = [...[...forks(6)].map((r) => r.field), restRoom(), tigerRoom(makeRng(3), REGIONS.meadow, ['flametiger'])];
    for (const f of rooms) {
      const rope = f.props.find((p) => p.kind === 'rope0')!;
      expect(near(f, rope)).toBe(true);
    }
  });

  it('한 자리에 둘이 놓이지 않는다', () => {
    for (const { field: f } of forks()) {
      const all = [...f.groups, ...things(f), ...f.props.filter((p) => !p.kind.startsWith('maw')), f.start].map((p) => `${p.x},${p.y}`);
      expect(new Set(all).size, all.join(' ')).toBe(all.length);
    }
  });

  it('한 무리를 이기면 그 길만 열리고, 그 끝의 것만 챙길 수 있다', () => {
    for (const run of forks(12)) for (let i = 0; i < 3; i++) {
      const f = structuredClone(run.field);
      const won = f.groups[i]!;
      const prize = mine(f, won);
      f.groups = f.groups.filter((g) => g !== won);
      shutRoads(f, won);
      expect(f.groups).toEqual([]);
      expect(f.exit).toEqual({ x: won.x, y: f.exit!.y });
      expect(onto(f, f.exit!)).toBe(true);
      for (const p of things(f)) expect(near(f, p), `${p.x} 길, 이긴 길 ${won.x}`).toBe(p === prize);
      // 장수에게서 사지 않은 것은 남은 것으로 치지 않는다
      expect(leftIn(f)).toBe(prize && !('kind' in prize && prize.kind === 'peddler') ? prize : null);
      // 나머지 문은 입을 다문다
      expect(maws(f).filter((m) => m === 'maw2')).toHaveLength(2);
      expect(f.props.filter((p) => p.kind === 'rubble0')).toHaveLength(2);
      if (!prize) continue;
      Object.assign(prize, 'open' in prize ? { open: true } : { used: true });
      expect(leftIn(f)).toBeNull();
    }
  });

  it('미끄럼틀은 그 길을 이겨야 타고, 호랑이를 지나치지 못한다', () => {
    const roads = (['cairn', 'slide', 'chest'] as PrizeId[]).map((prize) => ({ prize, mobs: ['bee'] as MobId[] }));
    const make = (): Field => forkRoom(makeRng(1), REGIONS.meadow, roads);
    const after = (i: number): Field => {
      const f = make();
      const won = f.groups[i]!;
      f.groups = f.groups.filter((g) => g !== won);
      shutRoads(f, won);
      return f;
    };
    expect(maws(make())).toEqual(['maw0', 'maw1', 'maw0']);
    expect([0, 1, 2].map((i) => slides(after(i)))).toEqual([false, true, false]);
    expect([0, 1, 2].map((i) => dropOf(after(i)))).toEqual([1, CAVE.slide, 1]);
    const run = enterCave(digger(), 3);
    run.field = after(1);
    const from = (floor: number): number => {
      run.tally.cave = floor;
      return nextFloor(run);
    };
    expect([1, 3, 6, 7, 8, 9, 16, 28].map(from)).toEqual([4, 6, 9, 10, 10, 10, 19, 30]);
  });

  it('호랑이 바로 위층에는 미끄럼틀이 없다', () => {
    let slid = 0;
    for (let seed = 1; seed <= 80; seed++) {
      expect(maws(enterCave(digger(seed), 9).field)).not.toContain('maw1');
      if (maws(enterCave(digger(seed), 8).field).includes('maw1')) slid++;
    }
    expect(slid).toBeGreaterThan(5);
  });

  it('쉬는 층은 싸우지 않고 지나가고, 서낭당과 돌탑과 장수에게 닿는다', () => {
    const run = digger();
    run.prayed = true;
    enterCave(run, 5);
    expect(run.prayed).toBe(false);
    const f = run.field;
    expect(f.groups).toEqual([]);
    expect(onto(f, f.exit!)).toBe(true);
    expect(f.spots.map((s) => s.kind).sort()).toEqual(['cairn', 'peddler']);
    for (const p of [...f.spots, f.props.find((x) => x.kind === 'shrine0')!]) expect(near(f, p)).toBe(true);
    expect(nextFloor(run)).toBe(6);
  });

  it('호랑이의 방은 이겨야 문이 열린다', () => {
    const run = enterCave(digger(), 10);
    expect(run.field.exit).toBeNull();
    expect(maws(run.field)).toEqual(['maw2']);
    win(run, run.field.groups[0]!);
    expect(maws(run.field)).toEqual(['maw0']);
    expect(onto(run.field, run.field.exit!)).toBe(true);
    expect(nextFloor(run)).toBe(11);
  });
});

describe('굴의 싸움', () => {
  const strongest = (run: Run): MobGroup => run.field.groups.find((g) => !g.boss)!;

  it('적은 살던 곳이 아니라 층이 정한 레벨로 서고, 깊을수록 세다', () => {
    const at = (floor: number, mobs: MobId[]): { level: number; hp: number; atk: number }[] => {
      const run = enterCave(digger(), floor);
      return living(openBattle(run, { ...strongest(run), mobs, boss: isBoss(mobs[0]!) }, false), 'enemy').map(({ level, maxHp, atk }) => ({ level, hp: maxHp, atk }));
    };
    for (const floor of [1, 7, 23, 48]) for (const u of at(floor, ['squirrel', 'fox', 'xtusk'])) expect(u.level).toBe(caveLevel(floor));
    for (const mob of ['bee', 'bullfrog'] as const) {
      const [a, b] = [at(1, [mob])[0]!, at(41, [mob])[0]!];
      expect(b.hp).toBeGreaterThan(a.hp * 1.5);
      expect(b.atk / a.atk).toBeGreaterThan(b.hp / a.hp);
    }
  });

  it('굴에서는 무리가 바깥보다 아프고, 왕은 바깥보다 무르다', () => {
    const run = enterCave(digger(), 1);
    const foe = (mob: MobId, deep: boolean): { maxHp: number; atk: number } => {
      const b = openBattle(run, { ...strongest(run), mobs: [mob], boss: isBoss(mob) }, false);
      if (!deep) b.deep = { level: caveLevel(1), might: { pack: { hp: 1, atk: 1 }, boss: { hp: 1, atk: 1 } } };
      return mobUnit(b, mob, 0, 0);
    };
    expect(foe('bee', true).atk).toBeGreaterThan(foe('bee', false).atk);
    expect(foe('bullfrog', true).maxHp).toBeLessThan(foe('bullfrog', false).maxHp);
  });

  it('바퀴를 더 돌아도 굴의 적은 그대로다', () => {
    for (const floor of [12, 10]) {
      const run = enterCave(digger(), floor);
      const foes = (): number[] => living(openBattle(copy(run), run.field.groups[0]!, false), 'enemy').flatMap((u) => [u.level, u.maxHp, u.atk, u.def, u.spd]);
      const was = foes();
      for (const loop of [0, 4]) {
        run.loop = loop;
        expect(foes(), `${floor}층, ${loop}바퀴`).toEqual(was);
      }
    }
  });

  const hpOf = (run: Run, g: MobGroup): number => living(openBattle(copy(run), g, false), 'enemy')[0]!.maxHp;
  const lose = (run: Run, g: MobGroup): void => {
    const b = openBattle(run, g, false);
    b.over = 'lose';
    closeBattle(run, b, g);
  };

  it('밖에서 진 왕이 굴에서 지쳐 있지 않고, 굴에서 진 것으로 밖의 왕이 지치지도 않는다', () => {
    const run = enterCave(digger(), 10);
    const g = run.field.groups[0]!;
    const fresh = hpOf(run, g);
    run.tally['lose:flametiger'] = 3;
    expect(hpOf(run, g)).toBe(fresh);
    lose(run, g);
    expect(run.tally['lose:flametiger']).toBe(3);
  });

  it('굴의 호랑이는 거듭 지면 지치고, 이기면 다음 호랑이는 멀쩡하다. 매운맛에서는 지치지 않는다', () => {
    const run = enterCave(digger(), 10);
    const g = run.field.groups[0]!;
    const fresh = hpOf(run, g);
    lose(run, g);
    expect(lossesTo(run, 'flametiger')).toBe(1);
    const once = hpOf(run, g);
    expect(once).toBeLessThan(fresh);
    lose(run, g);
    expect(hpOf(run, g)).toBeLessThan(once);
    // 굴 밖에 나왔다가 다시 와도 이어진다
    revive(run);
    enterCave(run, 10);
    expect(hpOf(run, run.field.groups[0]!)).toBeLessThan(once);
    const spicy = copy(run);
    spicy.difficulty = 'normal';
    const calm = hpOf(spicy, g);
    spicy.difficulty = 'spicy';
    expect(hpOf(spicy, g)).toBeGreaterThan(calm * 1.2);
    win(run, run.field.groups[0]!);
    enterCave(run, 20);
    expect(tiredOf(run, 'cursetiger')).toBe(0);
  });

  it('이미 이긴 호랑이와 다시 붙은 일은 아직 못 이긴 호랑이의 지친 정도를 바꾸지 않는다', () => {
    const run = enterCave(digger(), 10);
    win(run, run.field.groups[0]!);
    enterCave(run, 20);
    for (let i = 0; i < 3; i++) lose(run, run.field.groups[0]!);
    const worn = tiredOf(run, 'cursetiger');
    expect(worn).toBeGreaterThan(0);
    enterCave(run, 10);
    expect(tiredOf(run, 'flametiger')).toBe(0);
    lose(run, run.field.groups[0]!);
    expect(tiredOf(run, 'flametiger')).toBe(0);
    win(run, run.field.groups[0]!);
    enterCave(run, 20);
    expect(tiredOf(run, 'cursetiger')).toBe(worn);
  });

  it('길을 막은 왕에게 져도 호랑이는 지치지 않는다', () => {
    const run = enterCave(digger(), 3);
    const g: MobGroup = { ...run.field.groups[0]!, mobs: ['bullfrog'], boss: true };
    const fresh = hpOf(run, g);
    lose(run, g);
    expect(hpOf(run, g)).toBe(fresh);
    enterCave(run, 10);
    expect(tiredOf(run, 'flametiger')).toBe(0);
  });

  it('돈은 층의 레벨을 따른다', () => {
    const coins = (floor: number): number => {
      let sum = 0;
      for (let seed = 1; seed <= 12; seed++) {
        const run = enterCave(digger(seed, { level: 90 }), floor);
        const b = openBattle(run, { ...strongest(run), mobs: ['fox', 'fox'] }, false);
        while (!b.over && b.round < 60) resolveRound(b, autoAll(b));
        expect(b.over).toBe('win');
        sum += b.coins;
      }
      return sum;
    };
    const ratio = coins(26) / coins(1);
    expect(ratio).toBeGreaterThan((caveLevel(26) / caveLevel(1)) * 0.8);
    expect(ratio).toBeLessThan((caveLevel(26) / caveLevel(1)) * 1.25);
  });

  it('상자의 돈도 층의 레벨을 따른다', () => {
    const coins = (floor: number): number => Array.from({ length: 200 }, (_, i) => {
      const run = enterCave(digger(i + 1), floor);
      run.field = forkOf(['chest', 'cairn', 'spring']);
      return openChest(run, 0)!.coins;
    }).reduce((a, b) => a + b);
    // 층마다 빌린 사냥터의 급이 달라도 레벨만 본다
    const rate = (floor: number): number => 1 + (caveLevel(floor) - REGIONS.meadow.advise) / 3;
    for (const [deep, shallow] of [[41, 1], [21, 11]] as const) expect(Math.abs(coins(deep) / coins(shallow) / (rate(deep) / rate(shallow)) - 1), `${deep}층과 ${shallow}층`).toBeLessThan(0.1);
  });

  it('길을 막은 왕은 장비를 하나 주고, 그 길의 상자에 하나가 더 들어 있다', () => {
    const run = enterCave(digger(), 3);
    run.field = forkOf(['cairn', 'king', 'spring']);
    win(run, run.field.groups[1]!);
    expect(run.loot).toHaveLength(1);
    openChest(run, 0);
    expect(run.loot).toHaveLength(2);
    expect(run.loot.every((g) => g.rarity >= 2)).toBe(true);
  });

  it('굴의 상자에는 귀한 것부터 들어 있고, 호랑이의 보물은 모두 신령하다', () => {
    const found = (make: (run: Run) => void): number[] => {
      const met = new Set<number>();
      for (let seed = 1; seed <= 40; seed++) {
        const run = digger(seed);
        make(run);
        for (const g of run.loot) met.add(g.rarity);
      }
      return [...met].sort();
    };
    const open = (run: Run): void => {
      run.field = forkOf(['chest', 'cairn', 'spring']);
      openChest(run, 0);
    };
    expect(found((run) => open(enterCave(run, 3)))).toEqual([2, 3]);
    expect(found((run) => win(enterCave(run, 10), run.field.groups[0]!))).toEqual([3]);
    // 밖의 상자는 전과 같다
    expect(found((run) => open(enter(run, firstFloor('beehill'))))).toContain(0);
  });

  it('방을 그리는 데 드는 사냥터에는 끼어든 몹과 왕이 사는 곳도 든다', () => {
    for (const run of forks(10)) {
      const lands = landsHere(run);
      expect(lands).toContain(regionOf(run).id);
      for (const m of run.field.groups.flatMap((g) => g.mobs)) {
        const homes = DEN_IDS.filter((id) => dwellers(id).includes(m));
        expect(homes.length === 0 || homes.some((id) => lands.includes(id)), m).toBe(true);
      }
    }
  });

  it('왕을 이겨도 밖의 왕을 잡은 것이 되거나 노리개를 또 얻지 않는다', () => {
    const run = enterCave(digger(3, { charms: [] }), 10);
    win(run, run.field.groups[0]!);
    expect(run.charms).toEqual([]);
    expect(run.beaten).toEqual([]);
    expect(beaten(run, 'burntpass')).toBe(false);
  });

  it('밖에서 못 이긴 호랑이를 굴에서 이겨도 둘레를 다 돈 것이 되거나 연습장에 나오지 않는다', () => {
    const run = enterCave(digger(3, { kings: KING_IDS.filter((id) => id !== 'flametiger') }), 10);
    const rivals = (): string[] => rivalsOf(run).map((r) => r.id);
    carve(run);
    win(run, run.field.groups[0]!);
    expect(count(run, 'kill:flametiger')).toBe(0);
    expect(rivals()).not.toContain('flametiger');
    expect(carve(run)).toEqual(['cave10']);
    // 무리의 몹은 밖에서 잡은 것처럼 센다
    enterCave(run, 2);
    const g = run.field.groups.find((x) => !x.boss)!;
    const was = count(run, `kill:${g.mobs[0]!}`);
    win(run, g);
    expect(count(run, `kill:${g.mobs[0]!}`)).toBeGreaterThan(was);
  });

  it('장비는 그 층의 레벨에 맞는 것이 나온다', () => {
    for (const floor of [1, 14, 33, 58]) {
      const run = enterCave(digger(floor), floor);
      run.field.chests = [{ x: 1, y: 2, open: false, mimic: false }];
      openChest(run, 0);
      expect(run.loot).toHaveLength(1);
      expect(stepOf(run.loot[0]!), `${floor}층`).toBe(Math.round(stepOf(run.loot[0]!)));
      expect(Math.abs(stepOf(run.loot[0]!) - (caveLevel(floor) - REGIONS.meadow.advise) / 3)).toBeLessThan(0.6);
    }
  });
});

describe('호랑이를 이긴 뒤', () => {
  const past = (floor = 10): Run => {
    const run = enterCave(digger(floor), floor);
    win(run, run.field.groups[0]!);
    return run;
  };

  it('산삼 하나와 장비 셋을 보여 주고, 하나만 갖게 한다', () => {
    const before = enterCave(digger(10), 10).bag.ginseng;
    const run = past();
    expect(run.bag.ginseng).toBeGreaterThan(before);
    expect(flagged(run, PICK)).toBe(true);
    expect(run.loot).toHaveLength(CAVE.picks);
    expect(run.loot.every((g) => g.rarity >= 2)).toBe(true);
    const want = run.loot[1]!;
    // 지금 것이 훨씬 좋으면 갈아입지 않고 정리할 것으로 남는다
    for (const h of run.party) for (const slot of ['weapon', 'armor'] as const) Object.assign(h[slot]!, { atk: 9999, hp: 9999, def: 999, mp: 9999 });
    // 앞서 정리하지 못한 것은 고르는 셋에 들지 않고 그대로 남는다
    const old = { ...want, name: '앞서 얻은 것' };
    run.loot.unshift(old);
    expect(pickLoot(run, 1)).toBeNull();
    expect(run.loot).toEqual([want, old]);
    expect(flagged(run, PICK)).toBe(false);
  });

  it('고른 것이 나으면 바로 갈아입고 쓰던 것은 판다', () => {
    const run = past();
    for (const h of run.party) for (const slot of ['weapon', 'armor'] as const) Object.assign(h[slot]!, { atk: 0, hp: 0, def: 0, mp: 0, crit: 0, power: 0, leech: 0 });
    const want = run.loot[2]!;
    const h = run.party.find((x) => x.cls === want.cls)!;
    const old = h[want.slot]!;
    const had = run.coins;
    expect(pickLoot(run, 2)).toEqual(want);
    expect(h[want.slot]).toEqual(want);
    expect(run.coins).toBe(had + old.price);
    expect(run.loot).toEqual([]);
  });

  it('다음에는 그 아래층에서 시작한다. 얕은 층의 호랑이를 다시 이겨도 되돌아가지 않는다', () => {
    const run = past(20);
    expect(gatesOf(run)).toEqual([1, 11, 21]);
    enterCave(run, 10);
    win(run, run.field.groups[0]!);
    expect(gatesOf(run)).toEqual([1, 11, 21]);
  });

  it('비석의 기록은 그 층의 호랑이를 이겨야 새겨진다', () => {
    const run = digger();
    const fresh = (): FeatId[] => carve(run).filter((id) => id === 'cave10' || id === 'cave30');
    for (const [floor, want] of [[10, ['cave10']], [20, []], [30, ['cave30']]] as [number, FeatId[]][]) {
      enterCave(run, floor);
      expect(fresh()).toEqual([]);
      win(run, run.field.groups[0]!);
      expect(fresh(), `${floor}층`).toEqual(want);
    }
  });

  it('쉬는 층에 닿으면 거기서도 다시 시작한다. 그 묶음을 지나면 아래층이 대신한다', () => {
    const run = digger();
    expect(gatesOf(run)).toEqual([1]);
    enterCave(run, 4);
    win(run, run.field.groups.find((g) => !g.boss)!);
    expect(gatesOf(run)).toEqual([1]);
    expect(flagged(run, PICK)).toBe(false);
    enterCave(run, 5);
    expect(gatesOf(run)).toEqual([1, 5]);
    enterCave(run, 9);
    expect(gatesOf(run)).toEqual([1, 5]);
    enterCave(run, 2);
    expect(count(run, 'cave:best')).toBe(9);
    expect(gatesOf(run)).toEqual([1, 5]);
    enterCave(run, 10);
    win(run, run.field.groups[0]!);
    expect(gatesOf(run)).toEqual([1, 11]);
    enterCave(run, 16);
    expect(gatesOf(run)).toEqual([1, 11, 15]);
  });
});

describe('드나들기', () => {
  it('결말 뒤에 기계 호랑이를 이겨야 열리고, 바퀴가 돌아도 닫히지 않는다', () => {
    const run = digger();
    expect(caveOpen(run)).toBe(true);
    nextLoop(run);
    expect(caveOpen(run)).toBe(true);
    const early = digger();
    early.loop = 0;
    expect(caveOpen(early)).toBe(false);
    const late = digger();
    delete late.tally[`kill:${CAVE.key}`];
    expect(caveOpen(late)).toBe(false);
  });

  it('쓰러지면 굴 밖에서 깨고, 이야기 난이도에서는 그 층에서 다시 한다', () => {
    for (const difficulty of ['normal', 'spicy', 'story'] as const) {
      const run = digger();
      run.difficulty = difficulty;
      run.coins = 1000;
      enterCave(run, 7);
      const groups = run.field.groups.length;
      for (const h of run.party) h.hp = 0;
      run.pos = { x: run.field.groups[2]!.x, y: run.field.groups[2]!.y + 1 };
      revive(run);
      expect(run.place).toBe(difficulty === 'story' ? 'field' : 'town');
      expect(caveOf(run)).toBe(difficulty === 'story' ? 7 : 0);
      expect(run.coins).toBeLessThan(1000);
      expect(run.party.every((h) => h.hp > 0)).toBe(true);
      expect(count(run, 'cave:best')).toBe(7);
      if (difficulty !== 'story') continue;
      expect(run.field.groups).toHaveLength(groups);
      expect(run.pos).toEqual(run.field.start);
    }
  });

  it('어디에 있는지는 빌린 사냥터가 아니라 굴의 층으로 적는다', () => {
    const run = enterCave(digger(), 7);
    expect(placeOf(run)).toBe('호랑이굴 7층');
    expect(placeOf(goTown(run))).toBe('버들골');
    expect(placeOf(enter(run, firstFloor('beehill')))).toBe(REGIONS.beehill.name);
  });

  it('쉬는 층에서 빈 소원은 그 묶음의 호랑이까지 간다', () => {
    const run = enterCave(digger(), CAVE.rest);
    const vow = (): number => {
      expect(stackCairn(run, run.field.spots.findIndex((s) => s.kind === 'cairn'), 'atk')).toBe(true);
      return run.wish!.left;
    };
    vow();
    for (let floor = CAVE.rest + 1; floor <= CAVE.stretch; floor++) {
      const g = enterCave(run, floor).field.groups[0]!;
      expect(openBattle(run, g, false).wish, `${floor}층`).toBe('atk');
      win(run, g);
    }
    expect(run.wish).toBeNull();
    // 갈림길의 돌탑은 밖의 돌탑과 같다
    enterCave(run, 12).field = forkOf(['cairn', 'chest', 'spring']);
    const fork = vow();
    enter(run, firstFloor('beehill')).field = forkOf(['cairn', 'chest', 'spring']);
    expect(vow()).toBe(fork);
    expect(fork).toBeLessThan(CAVE.stretch - CAVE.rest);
  });

  it('마을이나 다른 사냥터로 가면 굴에 있는 것이 아니다', () => {
    const run = enterCave(digger(), 3);
    goTown(run);
    expect(caveOf(run)).toBe(0);
    enterCave(run, 3);
    expect(flagged(run, LAST_CAVE)).toBe(true);
    goTown(run);
    expect(flagged(run, LAST_CAVE)).toBe(true);
    enter(run, firstFloor('beehill'));
    expect(flagged(run, LAST_CAVE)).toBe(false);
    enterCave(run, 3);
    enter(run, firstFloor('beehill'));
    expect(caveOf(run)).toBe(0);
    expect(openBattle(run, run.field.groups.find((g) => !g.boss)!, false).deep).toBeNull();
  });

  it('굴에서는 걸어도 체력과 마력이 차지 않는다', () => {
    const run = enterCave(digger(), 3);
    const spent = (): number[] => run.party.flatMap((h) => [h.hp, h.mp]);
    for (const h of run.party) Object.assign(h, { hp: 1, mp: 0 });
    const was = spent();
    for (let i = 0; i < 20; i++) stepRegen(run);
    expect(spent()).toEqual(was);
    enter(run, firstFloor('beehill'));
    for (let i = 0; i < 20; i++) stepRegen(run);
    expect(spent().every((x, i) => x > was[i]!)).toBe(true);
  });

  it('다시 들어서면 만나는 사냥터의 차례가 달라진다. 내려가는 동안에는 그대로다', () => {
    const walk = (run: Run): string => [1, 2, 3, 4, 6].map((f) => regionOf(enterCave(run, f)).id).join();
    const run = digger();
    const first = walk(run);
    goTown(run);
    const others = Array.from({ length: 5 }, () => {
      const s = walk(run);
      goTown(run);
      return s;
    });
    expect(others.some((s) => s !== first)).toBe(true);
    enterCave(run, 1);
    expect(walk(run)).toBe(walk(run));
  });

  it('굴 안에서 저장한 판을 이어서 할 수 있다', () => {
    for (const floor of [1, 5, 10, 26]) {
      const run = enterCave(digger(floor), floor);
      if (floor === 10) win(run, run.field.groups[0]!);
      const back = restore(JSON.parse(JSON.stringify(run)));
      expect(back, `${floor}층`).not.toBeNull();
      expect(back).toEqual(run);
      expect(caveOf(back!)).toBe(floor);
    }
  });
});

describe('떠돌이 장수의 보따리', () => {
  const shop = (run: Run): number => run.field.spots.findIndex((s) => s.kind === 'peddler');

  it('장수마다 하나씩 있고, 돈이 모자라면 사지 못한다', () => {
    const run = enterCave(digger(), CAVE.rest);
    const price = bundlePrice(run);
    run.coins = price - 1;
    expect(buyBundle(run, shop(run))).toBe(false);
    expect([run.coins, run.loot.length]).toEqual([price - 1, 0]);
    run.coins = 2 * price;
    expect(bundleLeft(run, shop(run))).toBe(true);
    expect(buyBundle(run, shop(run))).toBe(true);
    expect([run.coins, run.loot.length]).toEqual([price, 1]);
    expect(bundleLeft(run, shop(run))).toBe(false);
    expect(buyBundle(run, shop(run))).toBe(false);
    expect([run.coins, run.loot.length]).toEqual([price, 1]);
    enterCave(run, CAVE.rest);
    expect(bundleLeft(run, shop(run))).toBe(true);
  });

  it('결말 뒤에는 밖의 장수도 하나씩 팔고, 이야기에서는 팔지 않는다', () => {
    const outside = (loop: number, land: RegionId = 'lake'): Run => {
      const run = Object.assign(digger(), { loop, coins: 99_999 });
      enter(run, firstFloor(land)).field = forkOf(['peddler', 'chest', 'spring']);
      return run;
    };
    const run = outside(1);
    const price = bundlePrice(run);
    expect(bundleLeft(run, shop(run))).toBe(true);
    // 옹달샘은 장수가 아니다
    expect(bundleLeft(run, run.field.spots.findIndex((s) => s.kind === 'spring'))).toBe(false);
    expect(buyBundle(run, shop(run))).toBe(true);
    expect([run.coins, run.loot.length, bundleLeft(run, shop(run)), buyBundle(run, shop(run))]).toEqual([99_999 - price, 1, false, false]);
    // 그날 그 땅에서 나오는 귀한 것이고, 되팔아 남기지는 못한다
    expect([stepOf(run.loot[0]!), run.loot[0]!.rarity >= 2]).toEqual([gearStep(REGIONS.lake.tier, 1), true]);
    expect(run.loot[0]!.price).toBeLessThan(price);
    expect([bundlePrice(outside(1, 'meadow')) < price, bundlePrice(outside(2)) > price]).toEqual([true, true]);
    const story = outside(0);
    expect([bundleLeft(story, shop(story)), buyBundle(story, shop(story))]).toEqual([false, false]);
  });

  it('상자보다 쓸모 있는 것이 들어 있고, 되팔아 남기지는 못한다. 깊을수록 비싸다', () => {
    const gain = (run: Run): number => gearGain(wearer(run, run.loot[0]!), run.loot[0]!);
    let more = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const run = enterCave(digger(seed), CAVE.rest);
      run.coins = bundlePrice(run);
      buyBundle(run, shop(run));
      expect(run.loot[0]!.rarity).toBeGreaterThanOrEqual(2);
      expect(run.loot[0]!.price).toBeLessThan(bundlePrice(run));
      const other = enterCave(digger(seed), CAVE.rest);
      other.field = forkOf(['chest', 'cairn', 'spring']);
      openChest(other, 0);
      more += gain(run) - gain(other);
    }
    expect(more / 40).toBeGreaterThan(20);
    expect(bundlePrice(enterCave(digger(), 35))).toBeGreaterThan(bundlePrice(enterCave(digger(), 5)));
  });
});

describe('굴에서 다는 노리개', () => {
  /** 규칙이 이름으로 찾는 노리개. 나머지는 효과의 칸으로 듣는다 */
  const NAMED: CharmId[] = ['tusk', 'gat', 'foxbead', 'gamtu', 'deathcoin', 'pearl', 'ironscale'];

  it.each(NAMED)('%s: 더 단 것도 밖에서 다는 것과 똑같이 듣는다', (id) => {
    const tale = (base: Run, dress: (run: Run) => void): string => {
      const run = copy(base);
      dress(run);
      const b = openBattle(run, run.field.groups.find((g) => !g.boss)!, false);
      const out: unknown[] = [];
      while (!b.over && b.round < 12) {
        resolveRound(b, autoAll(b));
        out.push(b.momentum, b.units.map((u) => [u.uid, u.hp, u.mp, u.status]));
      }
      return JSON.stringify(out);
    };
    let felt = 0;
    // 한 번도 듣지 않고 끝나는 판도 있어, 들을 때까지 판을 바꿔 본다
    for (let seed = 1; felt === 0 && seed <= 8; seed++) {
      const base = enterCave(digger(seed), 38);
      // 쓰러질 만큼 맞아야 듣는 것도 있어 다친 채로 시작한다
      for (const h of base.party) Object.assign(h, { charm: null, hp: Math.round(h.hp * 0.3) });
      const bare = tale(base, () => undefined);
      base.party.forEach((h, i) => {
        const own = tale(base, (run) => void (run.party[i]!.charm = id));
        expect(tale(base, (run) => raiseFlag(run, strungFlag(h.uid, id))), h.name).toBe(own);
        if (own !== bare) felt++;
      });
    }
    expect(felt).toBeGreaterThan(0);
  });

  it('밖에서 다는 것과 더 단 것의 효과가 함께 듣는다', () => {
    const run = enterCave(digger(3), 38);
    for (const id of ['feeler', 'foxbead', 'owleye'] as CharmId[]) putOn(run, 'me', id, 38);
    const u = living(openBattle(run, run.field.groups.find((g) => !g.boss)!, false), 'ally').find((x) => x.uid === 'me')!;
    expect(proof(u, 'charm')).toBe(true);
    const all = charmOf(u)!;
    expect(all.joins).toBe(CHARMS.feeler.joins);
    expect(all.trues).toBe(CHARMS.owleye.trues);
  });

  it('층마다 정해진 수까지 달고, 싸움에서 모두 힘을 낸다. 굴 밖에서는 처음 것만 듣는다', () => {
    const run = digger();
    const four: CharmId[] = ['ironscale', 'feeler', 'owleye', 'pearl'];
    for (const id of four) putOn(run, 'me', id, 21);
    expect(wornIn(run, 'me', 21)).toEqual(four);
    expect(wornIn(run, 'me', 11)).toEqual(four.slice(0, 3));
    expect(wornIn(run, 'me', 1)).toEqual(four.slice(0, 2));
    enterCave(run, 21);
    const deep = living(openBattle(run, run.field.groups.find((g) => !g.boss)!, false), 'ally').find((u) => u.uid === 'me')!;
    expect(CHARM_IDS.filter((id) => wears(deep, id)).sort()).toEqual([...four].sort());
    const all = charmOf(deep)!;
    // 능력치를 올리는 노리개도 더 단 것까지 듣는다
    const mage = run.party.find((h) => h.cls === 'mage')!.uid;
    const powerOf = (): number => living(openBattle(copy(run), run.field.groups.find((g) => !g.boss)!, false), 'ally').find((u) => u.uid === mage)!.power;
    for (const id of ['toadbelly', 'beads'] as const) putOn(run, mage, id, 21);
    const plain = powerOf();
    putOn(run, mage, 'foxbead', 21);
    expect(powerOf()).toBeCloseTo(plain + CHARMS.foxbead.drives * 100);
    expect(all.joins).toBe(CHARMS.feeler.joins);
    expect(all.trues).toBe(true);
    enter(run, firstFloor('beehill'));
    const out = living(openBattle(run, run.field.groups.find((g) => !g.boss)!, false), 'ally').find((u) => u.uid === 'me')!;
    expect(CHARM_IDS.filter((id) => wears(out, id))).toEqual([four[0]]);
  });

  it('자리가 없으면 맨 뒤의 것과 바꾸고, 남이 단 것은 가져온다', () => {
    const run = digger();
    const mate = run.party[1]!.uid;
    for (const id of ['tusk', 'pearl', 'gat'] as const) putOn(run, 'me', id, 1);
    expect(wornIn(run, 'me', 1)).toEqual(['tusk', 'gat']);
    expect(wornIn(run, 'me', 31)).toEqual(['tusk', 'gat']);
    putOn(run, mate, 'gat', 1);
    expect(wornIn(run, 'me', 1)).toEqual(['tusk']);
    expect(wornIn(run, mate, 1)).toEqual(['gat']);
    expect(holderOf(run, 'gat', 1)).toBe(mate);
    expect(holderOf(run, 'pearl', 1)).toBeNull();
  });

  it('얕은 층에서 바꿔 달아도 깊은 층에서 달 것이 그대로 남는다', () => {
    const run = digger();
    const mate = run.party[1]!.uid;
    for (const id of ['tusk', 'gat', 'pearl', 'owleye', 'feeler'] as const) putOn(run, 'me', id, 31);
    // 깊은 층에서 들을 제 것을 고르면 자리만 바뀐다
    putOn(run, 'me', 'owleye', 1);
    expect(wornIn(run, 'me', 1)).toEqual(['tusk', 'owleye']);
    expect(wornIn(run, 'me', 31)).toEqual(['tusk', 'owleye', 'pearl', 'gat', 'feeler']);
    // 남의 것을 고르면 맨 뒤의 것만 빠진다
    putOn(run, mate, 'inkstone', 1);
    putOn(run, 'me', 'inkstone', 1);
    expect(wornIn(run, 'me', 31)).toEqual(['tusk', 'inkstone', 'pearl', 'gat', 'feeler']);
    expect(wornIn(run, mate, 31)).toEqual([]);
    expect(holderOf(run, 'owleye', 31)).toBeNull();
  });

  it('밖에서 다는 것이 없어도 그 층의 수만큼 듣는다', () => {
    const run = digger();
    for (const id of ['tusk', 'gat', 'pearl', 'owleye'] as const) putOn(run, 'me', id, 31);
    wearCharm(run, 'me', null);
    expect(wornIn(run, 'me', 1)).toEqual(['gat', 'pearl']);
    expect(wornIn(run, 'me', 11)).toEqual(['gat', 'pearl', 'owleye']);
    enterCave(run, 1);
    const u = living(openBattle(run, run.field.groups.find((g) => !g.boss)!, false), 'ally').find((x) => x.uid === 'me')!;
    expect(CHARM_IDS.filter((id) => wears(u, id)).sort()).toEqual(['gat', 'pearl']);
  });

  it('둘 다 더 단 것이어도 한 노리개를 두 사람이 달지 않는다', () => {
    const run = digger();
    const mate = run.party[1]!.uid;
    for (const id of ['tusk', 'gat'] as const) putOn(run, 'me', id, 11);
    for (const id of ['pearl', 'gat'] as const) putOn(run, mate, id, 11);
    expect(wornIn(run, 'me', 11)).toEqual(['tusk']);
    expect(wornIn(run, mate, 11)).toEqual(['pearl', 'gat']);
  });

  it('밖에서도 다는 것을 떼면 다음 것이 그 자리로 온다', () => {
    const run = digger();
    for (const id of ['tusk', 'gat', 'pearl'] as const) putOn(run, 'me', id, 11);
    takeOff(run, 'tusk', 11);
    expect(run.party[0]!.charm).toBe('gat');
    expect(wornIn(run, 'me', 11)).toEqual(['gat', 'pearl']);
    // 그 자리로 온 것을 밖에서 바꾸면 도로 붙지 않는다
    wearCharm(run, 'me', 'foxbead');
    expect(wornIn(run, 'me', 11)).toEqual(['foxbead', 'pearl']);
    wearCharm(run, 'me', 'gat');
    takeOff(run, 'gat', 11);
    takeOff(run, 'pearl', 11);
    expect(run.party[0]!.charm).toBeNull();
    expect(strungOf(run, 'me', 11)).toEqual([]);
  });

  it('밖에서 바꿔 달아도 한 노리개를 두 사람이 달지 않는다', () => {
    const run = digger();
    const mate = run.party[1]!.uid;
    putOn(run, 'me', 'tusk', 11);
    putOn(run, 'me', 'gat', 11);
    wearCharm(run, mate, 'gat');
    expect(wornIn(run, 'me', 11)).toEqual(['tusk']);
    expect(wornIn(run, mate, 11)).toEqual(['gat']);
  });

  it('알아서 달면 이미 단 것은 두고 빈자리를 고르게 채운다', () => {
    for (const floor of [1, 11, 21, 31]) {
      const run = digger();
      putOn(run, 'me', 'honeypot', floor);
      expect(canFill(run, floor)).toBe(true);
      fillCharms(run, floor);
      expect(canFill(run, floor)).toBe(false);
      const all = run.party.flatMap((h) => wornIn(run, h.uid, floor));
      expect(wornIn(run, 'me', floor)[0]).toBe('honeypot');
      expect(run.party.every((h) => wornIn(run, h.uid, floor).length === charmsAt(floor))).toBe(true);
      expect(new Set(all).size).toBe(all.length);
    }
    const few = digger(7, { charms: ['pearl', 'gat', 'foxbead', 'ironscale', 'owleye'] });
    fillCharms(few, 1);
    expect(few.party.map((h) => wornIn(few, h.uid, 1).length).sort()).toEqual([1, 1, 1, 2]);
    // 자리가 남아도 달 것이 없으면 더 채우지 못한다
    expect(canFill(few, 1)).toBe(false);
    // 이미 여럿 단 사람은 기다리고, 덜 단 사람부터 채운다
    const some = digger(7, { charms: ['pearl', 'gat', 'foxbead', 'ironscale', 'owleye', 'tusk'] });
    for (const id of ['pearl', 'gat'] as const) putOn(some, 'me', id, 11);
    fillCharms(some, 11);
    expect(some.party.map((h) => wornIn(some, h.uid, 11).length).sort()).toEqual([1, 1, 2, 2]);
    expect(wornIn(some, 'me', 11)).toEqual(['pearl', 'gat']);
  });

  it('알아서 달면 직업에 어울리는 것부터 고른다', () => {
    const run = digger();
    fillCharms(run, 31);
    for (const h of run.party) {
      const worn = wornIn(run, h.uid, 31);
      expect(worn[0]).toBe(SUITS[h.cls][0]);
      expect(worn.every((id) => SUITS[h.cls].includes(id)), `${h.cls}: ${worn.join()}`).toBe(true);
    }
    // 어울리는 것이 없으면 가진 것을 얻은 차례로 단다
    const odd = digger(7, { charms: CHARM_IDS.filter((id) => !CLASS_IDS.some((c) => SUITS[c].includes(id))) });
    fillCharms(odd, 1);
    expect(odd.party.flatMap((h) => wornIn(odd, h.uid, 1)).sort()).toEqual(odd.charms.slice(0, 8).sort());
  });
});

describe('굴의 이야기', () => {
  it('마을에서 업데이트 장면을 본 뒤에, 굴이 열려 있으면 한 번 나온다', () => {
    // 그림방의 왕을 이기면 이어지는 띠의 이야기는 여기서 보지 않는다
    const undated = (): Run => {
      const run = digger();
      delete run.tally[`kill:${REGIONS.kitehill.after!}`];
      return run;
    };
    const run = undated();
    for (const id of ['day2', 'update', 'rise']) {
      const s = sceneFor(run, { at: 'town' })!;
      expect(s.id).toBe(id);
      markSeen(run, s);
    }
    const s = sceneFor(run, { at: 'town' })!;
    expect(s.id).toBe('cave');
    markSeen(run, s);
    expect(sceneFor(run, { at: 'town' })).toBeNull();
    const shut = undated();
    delete shut.tally[`kill:${CAVE.key}`];
    for (const id of ['day2', 'update', 'rise']) raiseFlag(shut, `scene:${id}`);
    expect(sceneFor(shut, { at: 'town' })).toBeNull();
  });

  it('층의 장면은 그 층에 처음 들어섰을 때와 호랑이를 처음 이겼을 때 나온다', () => {
    const run = digger();
    for (const floor of [1, 5, 10, 20, 30]) {
      const s = sceneFor(enterCave(run, floor), { at: 'floor' })!;
      expect(s.steps.length).toBeGreaterThan(0);
      markSeen(run, s);
      expect(sceneFor(run, { at: 'floor' })).toBeNull();
    }
    for (const floor of [2, 7, 33]) expect(sceneFor(enterCave(run, floor), { at: 'floor' })).toBeNull();
    for (const floor of [10, 20, 30]) expect(sceneFor(enterCave(run, floor), { at: 'passed' })).not.toBeNull();
    expect(sceneFor(enterCave(run, 9), { at: 'passed' })).toBeNull();
  });

  it('불타는 호랑이를 밖에서 만나 본 적이 있는지에 따라 굴에서 만나는 말이 다르다', () => {
    const run = enterCave(digger(), 10);
    const words = (): string => JSON.stringify(sceneFor(run, { at: 'floor' })!.steps);
    const strange = words();
    expect(strange).not.toContain('밖에서');
    raiseFlag(run, 'scene:before-flametiger');
    expect(words()).toContain('밖에서');
    expect(sceneFor(run, { at: 'floor' })!.steps).toHaveLength(2);
  });

  it('굴이 생기면 들어가 볼 때까지 마을의 할 일이 굴을 가리킨다', () => {
    // 승급할 사람이 있으면 서당이, 벽을 아직 보지 않았으면 대장간이 먼저다
    const run = goTown(digger());
    expect(errandOf(run)?.at).toBe('school');
    rise(run, leader(run));
    expect(errandOf(run)?.at).toBe('smithy');
    raiseFlag(run, WALL);
    expect(errandOf(run)).toEqual({ at: 'gate', text: '성문을 나가 호랑이굴을 찾아간다' });
    const shut = copy(run);
    delete shut.tally[`kill:${CAVE.key}`];
    enterCave(run, 1);
    for (const x of [goTown(run), shut]) expect(errandOf(x)?.text ?? '').not.toContain(CAVE.name);
  });

  it('앞에 선 무리를 할 일에 적는다', () => {
    const run = enterCave(digger(), 2);
    run.field = forkOf(['king', 'chest', 'cairn'], ['bee', 'bee', 'bee']);
    run.field.groups[2]!.mobs = ['bee', 'fox'];
    run.pos = { ...run.field.start };
    expect(foeAhead(run)).toBeNull();
    const names = [MOBS.bullfrog.name, `${MOBS.bee.name} 3마리`, `${MOBS.bee.name} 외 1마리`];
    run.field.groups.forEach((g, i) => {
      run.pos = { x: g.x, y: g.y + 1 };
      expect(foeAhead(run)).toBe(g);
      expect(goalOf(run)).toBe(`${names[i]}에게 덤빈다`);
    });
  });

  it('할 일은 방의 모습을 따른다', () => {
    const run = enterCave(digger(), 2);
    expect(goalOf(run)).toBe('길을 하나 고른다');
    const g = run.field.groups.find((x) => mine(run.field, x) && !x.boss)!;
    const prize = mine(run.field, g)!;
    win(run, g);
    expect(goalOf(run)).toBe('kind' in prize && prize.kind === 'peddler' ? '문으로 내려간다' : '길 끝의 것을 챙긴다');
    Object.assign(prize, 'open' in prize ? { open: true } : { used: true });
    expect(goalOf(run)).toBe('문으로 내려간다');
    run.field.props.find((p) => p.kind === 'maw0')!.kind = 'maw1';
    expect(goalOf(run)).toBe('혀를 타고 내려간다');
    enterCave(run, 5);
    expect(goalOf(run)).toBe('서낭당에서 쉰다');
    run.prayed = true;
    expect(goalOf(run)).toBe('문으로 내려간다');
    enterCave(run, 10);
    expect(goalOf(run)).toBe(`${MOBS.flametiger.name}에게 덤빈다`);
  });

  it('굴은 사냥터의 마지막 층을 빌린다', () => {
    for (let floor = 1; floor <= 60; floor++) {
      const run = enterCave(digger(floor), floor);
      expect(floorOf(run)).toBe(floorsOf(regionOf(run).id).at(-1));
    }
  });
});
