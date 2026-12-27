import { describe, expect, it } from 'vitest';
import { ALL_FLOORS, FLOORS, REGIONS, type FloorDef } from '../src/data/floors';
import { at, covered, detour, DIRS, dist, endOf, flood, isFord, makeField, pathTo, pursue, stepMobs, walkable, type Field } from '../src/core/field';
import { makeRng } from '../src/core/rng';
import type { FloorId, Pt } from '../src/core/types';

const SEEDS = 200;
const make = (d: FloorDef, seed: number): Field => makeField(makeRng(seed), d, { mate: 'mage', boss: d.last ? [REGIONS[d.region].boss] : [], note: 'm1' });

interface Sample {
  seed: number;
  f: Field;
  reach: number[];
}
const samples = new Map<FloorId, Sample[]>();

/** 층마다 지도 200개를 한 번만 만들어 돌려 본다 */
function each(d: FloorDef, look: (f: Field, steps: (p: Pt) => number, seed: number) => void): void {
  if (!samples.has(d.id)) {
    samples.set(d.id, Array.from({ length: SEEDS }, (_, i) => {
      const f = make(d, i + 1);
      return { seed: i + 1, f, reach: flood(f, f.start) };
    }));
  }
  for (const { seed, f, reach } of samples.get(d.id)!) look(f, (p) => reach[at(f, p.x, p.y)] ?? -1, seed);
}

describe('지도', () => {
  describe.each(ALL_FLOORS)('$id', (d) => {
    it('시작점에서 출구나 주인에게 갈 수 있다', () => {
      each(d, (f, steps, seed) => {
        const goal = f.exit ?? f.groups.find((g) => g.boss)!;
        expect(steps(goal), `시드 ${seed}`).toBeGreaterThan(0);
      });
    });

    it('마지막 층에는 주인만, 다른 층에는 출구만 있다', () => {
      each(d, (f, _, seed) => {
        expect([f.exit === null, f.groups.some((g) => g.boss)], `시드 ${seed}`).toEqual([d.last, d.last]);
      });
    });

    it('떠도는 몹에게 모두 갈 수 있고 수가 모자라지 않는다', () => {
      each(d, (f, steps, seed) => {
        const mobs = f.groups.filter((g) => !g.boss);
        for (const g of mobs) expect(steps(g), `시드 ${seed} 몹 ${g.id}`).toBeGreaterThan(0);
        expect(mobs.length, `시드 ${seed} 몹 수`).toBeGreaterThanOrEqual(d.count - 2);
      });
    });

    it('상자, 쪽지, 샘, 돌탑, 장수 곁에 설 수 있다', () => {
      each(d, (f, steps, seed) => {
        for (const p of [...f.chests, ...f.spots]) {
          const beside = Object.values(DIRS).some((k) => steps({ x: p.x + k.x, y: p.y + k.y }) >= 0);
          expect(beside, `시드 ${seed} ${'kind' in p ? p.kind : '상자'}`).toBe(true);
        }
      });
    });

    it('놓기로 한 상자와 쪽지는 빠지지 않는다', () => {
      each(d, (f, _, seed) => {
        expect(f.chests, `시드 ${seed} 상자`).toHaveLength(d.chests);
        expect(f.spots.filter((s) => s.kind === 'note'), `시드 ${seed} 쪽지`).toHaveLength(1);
      });
    });

    it('상자와 쪽지는 큰 소품에 가리지 않는 자리에 놓인다', () => {
      each(d, (f, _, seed) => {
        expect([...f.chests, ...f.spots.filter((s) => s.kind === 'note')].filter((p) => covered(f, p)), `시드 ${seed}`).toEqual([]);
      });
    });

    it('동료는 시작점 가까이, 큰 소품에 가리지 않는 자리에 선다', () => {
      each(d, (f, steps, seed) => {
        expect(f.mate, `시드 ${seed} 동료`).not.toBeNull();
        expect(steps(f.mate!), `시드 ${seed}`).toBeGreaterThanOrEqual(3);
        expect(steps(f.mate!), `시드 ${seed}`).toBeLessThanOrEqual(7);
        expect(covered(f, f.mate!), `시드 ${seed} 가려짐`).toBe(false);
      });
    });

    it('한 칸에 둘이 놓이지 않는다', () => {
      each(d, (f, _, seed) => {
        const all = [f.start, f.exit, f.mate, ...f.groups, ...f.chests, ...f.spots].flatMap((p) => (p ? [at(f, p.x, p.y)] : []));
        expect(new Set(all).size, `시드 ${seed}`).toBe(all.length);
      });
    });
  });

  it('한 층에 똑같은 무리가 셋 넘게 나오지 않는다', () => {
    for (const d of ALL_FLOORS.filter((x) => x.region !== 'meadow')) {
      each(d, (f, _, seed) => {
        const kinds = f.groups.filter((g) => !g.boss).map((g) => g.mobs.join());
        for (const k of kinds) expect(kinds.filter((x) => x === k).length, `${d.id} 시드 ${seed} ${k}`).toBeLessThanOrEqual(3);
      });
    }
  });

  it('첫 사냥터에는 장수가 없고 다음부터는 나온다', () => {
    const sells = new Set<FloorId>();
    for (const d of ALL_FLOORS) each(d, (f) => void (f.spots.some((s) => s.kind === 'peddler') && sells.add(d.id)));
    expect(ALL_FLOORS.map((d) => d.id).filter((id) => !sells.has(id))).toEqual(['meadow1', 'meadow2']);
  });
});

describe('물과 넓은 자리', () => {
  it('디딤은 물길을 잇고, 그 위에는 아무것도 놓이지 않는다', () => {
    const fords = new Map<FloorId, number>();
    for (const d of ALL_FLOORS) {
      each(d, (f, _, seed) => {
        for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) if (isFord(f, x, y)) fords.set(d.id, (fords.get(d.id) ?? 0) + 1);
        for (const p of [f.start, f.mate, ...f.chests, ...f.spots, ...f.groups]) if (p) expect(isFord(f, p.x, p.y), `${d.id} 시드 ${seed}`).toBe(false);
      });
    }
    expect([...fords.keys()].sort()).toEqual(ALL_FLOORS.filter((d) => ['isle', 'paddy'].includes(REGIONS[d.region].shape)).map((d) => d.id).sort());
  });

  it('왕의 자리는 다른 것과 겹치지 않고, 왕의 앞은 트여 있다', () => {
    for (const d of ALL_FLOORS) {
      const { seat, altar } = REGIONS[d.region];
      if (!seat) continue;
      each(d, (f, _, seed) => {
        const lord = f.groups.find((g) => g.boss)!;
        const place = f.props.find((p) => p.kind === altar)!;
        expect(place, `${d.id} 시드 ${seed}`).toMatchObject({ x: lord.x, y: lord.y - seat.back });
        for (let x = lord.x - seat.side; x <= lord.x + seat.side; x++) {
          for (let y = place.y; y < lord.y; y++) expect(f.props.some((p) => p !== place && p.x === x && p.y === y), `${d.id} 시드 ${seed}`).toBe(false);
          expect(walkable(f, x, place.y), `${d.id} 시드 ${seed}`).toBe(false);
        }
        expect(walkable(f, lord.x, lord.y + 1), `${d.id} 시드 ${seed}`).toBe(true);
      });
    }
  });
});

describe('걷기', () => {
  it('누른 곳까지 가는 길은 벽을 지나지 않는다', () => {
    const f = make(FLOORS[2]!, 5);
    let p = { ...f.start };
    const path = pathTo(f, p, f.exit!);
    expect(path.length).toBeGreaterThan(5);
    for (const k of path) {
      p = { x: p.x + DIRS[k].x, y: p.y + DIRS[k].y };
      expect(walkable(f, p.x, p.y)).toBe(true);
    }
    expect(p).toEqual(f.exit);
  });

  it('막힌 상자를 누르면 바로 곁까지 간다', () => {
    const f = make(FLOORS[2]!, 5);
    const [c] = f.chests;
    const end = pathTo(f, f.start, c!).reduce((p, k) => ({ x: p.x + DIRS[k].x, y: p.y + DIRS[k].y }), f.start);
    expect(Math.abs(end.x - c!.x) + Math.abs(end.y - c!.y)).toBe(1);
  });
});

describe('몹을 돌아가는 길', () => {
  /** 몹이 선 칸을 모두 막아도 그만큼 가까이 갈 수 있는지 */
  const open = (f: Field, to: Pt): boolean => {
    const block = [...f.block];
    for (const g of f.groups) block[at(f, g.x, g.y)] = 1;
    return dist(endOf(f.start, pathTo({ ...f, block }, f.start, to)), to) <= dist(endOf(f.start, pathTo(f, f.start, to)), to);
  };
  const steps = (from: Pt, path: ReturnType<typeof pathTo>): Pt[] => path.map((_, i) => endOf(from, path.slice(0, i + 1)));

  it('돌아갈 데가 있으면 몹이 선 칸을 지나지 않는다', () => {
    let around = 0;
    for (const d of ALL_FLOORS) {
      each(d, (f, _, seed) => {
        if (seed > 40) return;
        for (const p of [...f.chests, ...f.spots]) {
          const path = detour(f, f.start, p);
          const met = steps(f.start, path).some((q) => f.groups.some((g) => g.x === q.x && g.y === q.y));
          expect(met, `${d.id} 시드 ${seed}`).toBe(!open(f, p));
          if (path.length > pathTo(f, f.start, p).length) around += 1;
        }
      });
    }
    expect(around).toBeGreaterThan(0);
  });

  it('돌아갈 데가 없으면 곧장 간다', () => {
    const f = make(FLOORS[0]!, 1);
    f.wall.fill(1);
    for (let x = 2; x <= 8; x++) f.wall[at(f, x, 5)] = 0;
    f.block.fill(0);
    f.groups = [{ id: 1, x: 5, y: 5, mobs: ['hopper'], boss: false, dir: 'down', chasing: false, calm: 0 }];
    expect(detour(f, { x: 2, y: 5 }, { x: 8, y: 5 })).toEqual(Array.from({ length: 6 }, () => 'right'));
  });

  it('무리를 쫓을 때 고르지 않은 주인에게 부딪히거나 문을 밟지 않는다', () => {
    let near = 0;
    for (const d of ALL_FLOORS) {
      each(d, (f, _, seed) => {
        if (seed > 40) return;
        const lord = f.groups.find((g) => g.boss);
        for (const g of f.groups) {
          const met = steps(f.start, pursue(f, f.start, g));
          for (const p of [lord, f.exit]) if (p && (p.x !== g.x || p.y !== g.y)) expect(met.some((q) => q.x === p.x && q.y === p.y), `${d.id} 시드 ${seed}`).toBe(false);
          if (endOf(f.start, pursue(f, f.start, g)).x === g.x && endOf(f.start, pursue(f, f.start, g)).y === g.y) near += 1;
        }
        // 주인을 고르면 주인에게 간다
        if (lord) expect(endOf(f.start, pursue(f, f.start, lord))).toEqual({ x: lord.x, y: lord.y });
      });
    }
    expect(near).toBeGreaterThan(1000);
  });
});

describe('몹의 움직임', () => {
  /** 무리 하나를 두 걸음 앞에 두고 예순 번 움직여 본다 */
  function touch(d: FloorDef, calm = 0, ticks = 60): boolean {
    const r = makeRng(9);
    const f = makeField(r, d, { mate: null, boss: [] });
    const g = f.groups[0]!;
    f.groups = [g];
    g.calm = calm;
    const reach = flood(f, g);
    const hero = Object.values(DIRS).map((k) => ({ x: g.x + k.x * 2, y: g.y + k.y * 2 })).find((p) => reach[at(f, p.x, p.y)] === 2)!;
    for (let i = 0; i < ticks; i++) if (stepMobs(r, f, hero, REGIONS[d.region].hostile)) return true;
    return false;
  }

  it('풀밭의 몹은 먼저 덤비지 않고 다른 사냥터의 몹은 쫓아온다', () => {
    for (const d of ALL_FLOORS) expect(touch(d), d.id).toBe(d.region !== 'meadow');
  });

  it('풀밭의 몹은 사람과 몸이 겹치는 옆 칸까지는 오지 않는다', () => {
    const f = makeField(makeRng(9), FLOORS[0]!, { mate: null, boss: [] });
    f.wall.fill(0);
    f.block.fill(0);
    const [g] = (f.groups = [{ id: 1, x: 10, y: 10, mobs: ['squirrel'], boss: false, dir: 'right', chasing: false, calm: 0 }]);
    const hero = { x: 12, y: 10 };
    const r = makeRng(3);
    const apart: number[] = [];
    for (let i = 0; i < 400; i++) {
      stepMobs(r, f, hero, false);
      apart.push(Math.max(Math.abs(g!.x - hero.x), Math.abs(g!.y - hero.y)));
      // 멀리 가 버리면 다시 가까이 데려온다
      if (apart.at(-1)! > 3) Object.assign(g!, { x: 10, y: 10 });
    }
    expect(Math.min(...apart)).toBe(2);
  });

  it('등 뒤에서는 바로 곁에 올 때까지 알아채지 못한다', () => {
    /** 오른쪽을 보는 무리가 이만큼 떨어진 사람을 알아채는지 */
    const sees = (dx: number): boolean => {
      const f = makeField(makeRng(9), FLOORS[2]!, { mate: null, boss: [] });
      f.wall.fill(0);
      f.block.fill(0);
      f.groups = [{ id: 1, x: 12, y: 12, mobs: ['rat'], boss: false, dir: 'right', chasing: false, calm: 0 }];
      stepMobs(makeRng(1), f, { x: 12 + dx, y: 12 }, true);
      return f.groups[0]!.chasing;
    };
    expect([5, 3, 2].map(sees)).toEqual([true, true, true]);
    expect([-5, -3, -2].map(sees)).toEqual([false, false, false]);
    expect(sees(-1)).toBe(true);
  });

  it('달아난 뒤 얼마 동안은 쫓아오지 않는다', () => {
    expect(touch(FLOORS[2]!, 8, 8)).toBe(false);
    expect(touch(FLOORS[2]!, 8, 20)).toBe(true);
  });
});
