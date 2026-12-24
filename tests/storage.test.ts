import { describe, expect, it } from 'vitest';
import { isRun } from '../src/app/storage';
import { CLASS_IDS } from '../src/data/classes';
import { closeBattle, enter, joinMate, newRun, nextLoop, openBattle, type Run } from '../src/core/run';
import { resolveRound } from '../src/core/battle';
import { chooseOrder } from '../src/core/ai';

const copy = (run: Run): Record<string, unknown> => JSON.parse(JSON.stringify(run)) as Record<string, unknown>;

describe('저장본 검사', () => {
  it('저장했다 읽은 판을 그대로 받아들인다', () => {
    for (const cls of CLASS_IDS) {
      const run = newRun(cls, 11);
      expect(isRun(copy(run))).toBe(true);
      joinMate(run);
      const g = run.field.groups[0]!;
      const b = openBattle(run, g, false);
      while (!b.over) resolveRound(b, Object.fromEntries(b.units.filter((u) => u.side === 'ally' && u.hp > 0).map((u) => [u.uid, chooseOrder(b, u)])));
      closeBattle(run, b, g);
      expect(isRun(copy(run))).toBe(true);
      enter(run, 2);
      expect(isRun(copy(run))).toBe(true);
      nextLoop(run);
      expect(isRun(copy(run))).toBe(true);
    }
  });

  it('모양이 다르거나 망가진 저장본은 거른다', () => {
    const broken: ((r: Record<string, unknown>) => void)[] = [
      (r) => (r.version = 99),
      (r) => (r.depth = 7),
      (r) => (r.reached = null),
      (r) => (r.party = []),
      (r) => (r.party = [{ cls: 'archer', level: 5, hp: 1, mp: 1, mastery: {} }]),
      (r) => (r.coins = 'many'),
      (r) => delete r.bag,
      (r) => delete r.loot,
      (r) => (r.loot = [{ cls: 'warrior', slot: 'weapon', price: 3 }]),
      (r) => (r.rng = {}),
      (r) => (r.pos = { x: -1, y: 3 }),
      (r) => (r.pos = { x: 999, y: 3 }),
      (r) => ((r.field as { wall: number[] }).wall = [1, 0]),
      (r) => delete (r.field as { groups?: unknown }).groups,
    ];
    for (const [i, spoil] of broken.entries()) {
      const r = copy(newRun('mage', 11));
      spoil(r);
      expect(isRun(r), `망가뜨린 방법 ${i}`).toBe(false);
    }
    for (const x of [null, 3, 'run', [], {}]) expect(isRun(x)).toBe(false);
  });
});
