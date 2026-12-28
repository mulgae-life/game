import { describe, expect, it } from 'vitest';
import { isRun, revive } from '../src/app/storage';
import { packRun, unpackRun } from '../src/app/transfer';
import { realign } from '../src/core/cave';
import { walkable } from '../src/core/field';
import { caveOf, goTown, regionOf, resettle, type Run } from '../src/core/run';
import { hallOf, tigerAt } from '../src/data/cave';
import { ARMORS, WEAPONS } from '../src/data/gear';
import { MOBS } from '../src/data/mobs';
import { copy, fight } from './play';

// 이미 공개한 판에서 저장한 캐릭터. 규칙을 고쳐도 이어서 할 수 있어야 한다
const FILES = import.meta.glob<Record<string, unknown>>('./saves/*.json', { eager: true, import: 'default' });
const SAVES = Object.entries(FILES).flatMap(([file, runs]) => Object.entries(runs).map(([name, run]) => [`${file.split('/').at(-1)} ${name}`, run] as const));
const GEAR_NAMES = [WEAPONS, ARMORS].flatMap((by) => Object.values(by).flat());

describe('공개한 판의 저장본', () => {
  it.each(SAVES)('%s: 이어서 한다', (_, saved) => {
    const run = revive(structuredClone(saved));
    if (!run) throw new Error('저장본을 읽지 못합니다');
    realign(run);
    if (run.place === 'field') {
      for (const g of [...run.field.groups]) fight(run, g);
      goTown(run);
    }
    resettle(run);
    expect(walkable(run.field, run.pos.x, run.pos.y)).toBe(true);
    expect(isRun(copy(run))).toBe(true);
  });

  it('굴의 차례가 바뀐 층은 지금의 굴로 새로 짓고, 그대로인 층은 건드리지 않는다', () => {
    const inside = SAVES.flatMap(([, saved]) => (caveOf(saved as Run) > 0 ? [revive(structuredClone(saved))!] : []));
    const moved = inside.filter((run) => {
      const [was, floor] = [structuredClone(run), caveOf(run)];
      realign(run);
      expect(caveOf(run)).toBe(floor);
      if (hallOf(floor) === 'tiger') expect(run.field.groups[0]!.mobs[0]).toBe(tigerAt(floor));
      if (regionOf(run).id !== regionOf(was).id) return true;
      expect(run).toEqual(was);
      return false;
    });
    expect(moved.length).toBeGreaterThan(0);
    expect(moved.length).toBeLessThan(inside.length);
  });

  it.each(SAVES)('%s: 장비를 지금 이름으로 부른다', async (_, saved) => {
    const run = (await unpackRun(await packRun(saved as Run)))!;
    const worn = run.party.flatMap((h) => [h.weapon, h.armor]).filter((g) => g !== null);
    for (const g of [...run.loot, ...worn]) expect(GEAR_NAMES.some((n) => g.name.endsWith(n)), g.name).toBe(true);
  });

  it.each(SAVES)('%s: 만나고 이긴 몹을 지금 이름으로 센다', (_, saved) => {
    const before = (saved as Run).tally;
    const run = revive(structuredClone(saved))!;
    const seen = Object.entries(run.tally).flatMap(([key, n]) => (/^(meet|kill|lose):/.test(key) ? [[key.split(':')[1]!, n] as const] : []));
    for (const [mob] of seen) expect(MOBS, mob).toHaveProperty(mob);
    const sum = (t: Record<string, number>): number => Object.entries(t).reduce((n, [key, v]) => n + (key.includes(':') ? v : 0), 0);
    expect(sum(run.tally)).toBe(sum(before));
  });
});
