import { describe, expect, it } from 'vitest';
import { FLOORS } from '../src/data/floors';
import { CLASS_IDS } from '../src/data/classes';
import { at, covered, DIRS, flood, makeField, pathTo, stepMobs, walkable } from '../src/core/field';
import { rollGear } from '../src/core/loot';
import { makeRng } from '../src/core/rng';
import { joinMate, newRun, revive } from '../src/core/run';

describe('지도', () => {
  for (const [i, d] of FLOORS.entries()) {
    it(`${d.name}: 200개를 만들어도 입구, 몹, 보따리, 동료에게 모두 갈 수 있다`, () => {
      for (let seed = 1; seed <= 200; seed++) {
        const f = makeField(makeRng(seed), d, { mate: 'mage', last: i === FLOORS.length - 1 });
        const steps = flood(f, f.start);
        const near = (x: number, y: number): boolean => steps[at(f, x, y)]! >= 0 || Object.values(DIRS).some((k) => (steps[at(f, x + k.x, y + k.y)] ?? -1) >= 0);
        expect(walkable(f, f.start.x, f.start.y), `시드 ${seed} 시작점`).toBe(true);
        if (f.exit) expect(steps[at(f, f.exit.x, f.exit.y)], `시드 ${seed} 출구`).toBeGreaterThan(0);
        for (const g of f.groups) expect(steps[at(f, g.x, g.y)], `시드 ${seed} 몹 ${g.id}`).toBeGreaterThanOrEqual(0);
        for (const c of f.chests) expect(near(c.x, c.y), `시드 ${seed} 보따리`).toBe(true);
        expect(f.mate, `시드 ${seed} 동료`).not.toBeNull();
        expect(f.groups.filter((g) => !g.boss).length, `시드 ${seed} 몹 수`).toBeGreaterThanOrEqual(d.count - 2);
        expect(f.groups.some((g) => g.boss)).toBe(i === FLOORS.length - 1);
      }
    });
  }

  it('동료는 시작점 가까이, 큰 소품에 가리지 않는 자리에 선다', () => {
    for (const [i, d] of FLOORS.entries()) {
      let hidden = 0;
      for (let seed = 1; seed <= 200; seed++) {
        const f = makeField(makeRng(seed), d, { mate: 'mage', last: i === FLOORS.length - 1 });
        const steps = flood(f, f.start)[at(f, f.mate!.x, f.mate!.y)]!;
        expect(steps, `${d.name} 시드 ${seed}`).toBeGreaterThanOrEqual(3);
        expect(steps, `${d.name} 시드 ${seed}`).toBeLessThanOrEqual(7);
        if (covered(f, f.mate!)) hidden++;
      }
      expect(hidden, `${d.name}에서 가려진 판`).toBe(0);
    }
  });

  it('누른 곳까지 가는 길은 벽을 지나지 않는다', () => {
    const f = makeField(makeRng(5), FLOORS[1]!, { mate: null, last: false });
    let p = { ...f.start };
    const path = pathTo(f, p, f.exit!);
    expect(path.length).toBeGreaterThan(5);
    for (const k of path) {
      p = { x: p.x + DIRS[k].x, y: p.y + DIRS[k].y };
      expect(walkable(f, p.x, p.y)).toBe(true);
    }
    expect(p).toEqual(f.exit);
  });

  it('풀밭의 몹은 먼저 덤비지 않고 굴의 몹은 쫓아온다', () => {
    const touch = (floor: number): boolean => {
      const r = makeRng(9);
      const f = makeField(r, FLOORS[floor]!, { mate: null, last: false });
      const g = f.groups[0]!;
      f.groups = [g];
      const hero = Object.values(DIRS).map((k) => ({ x: g.x + k.x * 2, y: g.y + k.y * 2 })).find((p) => flood(f, g)[at(f, p.x, p.y)]! === 2) ?? { x: g.x + 1, y: g.y };
      for (let i = 0; i < 60; i++) if (stepMobs(r, f, hero, FLOORS[floor]!.hostile)) return true;
      return false;
    };
    expect(touch(0)).toBe(false);
    expect(touch(1)).toBe(true);
  });
});

describe('한 판', () => {
  it('어느 직업으로 시작해도 나머지 세 직업이 차례로 합류한다', () => {
    for (const cls of CLASS_IDS) {
      const run = newRun(cls, 3);
      expect(run.party).toHaveLength(1);
      expect(joinMate(run)).not.toBeNull();
      expect(new Set(run.party.map((h) => h.cls)).size).toBe(2);
      expect(joinMate(run)).toBeNull();
    }
  });

  it('쓰러지면 성황당에서 되살아나고 돈을 조금 잃는다', () => {
    const run = newRun('mage', 3);
    run.coins = 100;
    run.party[0]!.hp = 0;
    expect(revive(run)).toBe(20);
    expect(run.coins).toBe(80);
    expect(run.party[0]!.hp).toBeGreaterThan(0);
    expect(run.pos).toEqual(run.field.start);
  });

  it('장비는 등급이 높을수록 붙는 능력이 많다', () => {
    const r = makeRng(1);
    const count = (g: ReturnType<typeof rollGear>): number => [g.leech, g.power, g.crit].filter((v) => v > 0).length;
    const list = Array.from({ length: 600 }, () => rollGear(r, { depth: 1, loop: 0, classes: ['warrior'] }));
    const avg = (rarity: number): number => {
      const pool = list.filter((g) => g.rarity === rarity);
      return pool.reduce((s, g) => s + count(g), 0) / pool.length;
    };
    expect(avg(0)).toBe(0);
    expect(avg(2)).toBeGreaterThan(avg(1));
  });
});
