import { describe, expect, it } from 'vitest';
import { cleared, closeBattle, enter, joinMate, newRun, nextLoop, openBattle, openChest, takeLoot, type Run } from '../src/core/run';
import { FLOORS } from '../src/data/floors';

/** 무리 하나를 이긴 것으로 치고 전투를 닫는다 */
function win(run: Run, boss: boolean): void {
  const g = run.field.groups.find((x) => x.boss === boss)!;
  const b = openBattle(run, g, false);
  b.over = 'win';
  b.slain = [...g.mobs];
  closeBattle(run, b, g);
}

const last = FLOORS.length - 1;

describe('사냥이 끊겼다가 이어질 때', () => {
  it('구미호를 잡은 것은 다음 바퀴로 넘어갈 때까지 저장본에 남는다', () => {
    const run = enter(newRun('warrior', 3), last);
    expect(cleared(run)).toBe(false);
    win(run, false);
    expect(cleared(run)).toBe(false);
    win(run, true);
    expect(cleared(JSON.parse(JSON.stringify(run)) as Run)).toBe(true);
    nextLoop(run);
    expect(cleared(run)).toBe(false);
  });

  it('보스가 없는 사냥터는 비어 있어도 끝난 것이 아니다', () => {
    const run = newRun('mage', 3);
    run.field.groups = [];
    expect(cleared(run)).toBe(false);
  });

  it('주운 장비는 끼거나 팔 때까지 저장본에 남는다', () => {
    const run = enter(newRun('rogue', 3), last);
    joinMate(run);
    expect(run.loot).toHaveLength(0);
    openChest(run, 0);
    expect(run.loot).toHaveLength(1);
    win(run, true);
    expect(run.loot.length).toBeGreaterThanOrEqual(2);
    expect(JSON.parse(JSON.stringify(run)).loot).toEqual(run.loot);
  });

  it('주운 장비를 끼면 쓰던 것을, 끼지 않으면 주운 것을 판다', () => {
    const run = newRun('warrior', 3);
    openChest(run, 0);
    const [first] = run.loot;
    run.coins = 0;
    takeLoot(run, true);
    expect(run.coins).toBe(0);
    expect(run.party[0]![first!.slot]).toEqual(first);
    const better = { ...first!, id: 1, price: 77 };
    run.loot.push(better, { ...better, price: 5 });
    takeLoot(run, true);
    expect(run.coins).toBe(first!.price);
    expect(run.party[0]![first!.slot]).toEqual(better);
    takeLoot(run, false);
    expect(run.coins).toBe(first!.price + 5);
    expect(run.loot).toHaveLength(0);
  });
});
