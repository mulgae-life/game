import { describe, expect, it } from 'vitest';
import { isRun } from '../src/app/storage';
import { walkable } from '../src/core/field';
import { goTown, resettle } from '../src/core/run';
import { copy, fight } from './play';

// 이미 공개한 판에서 저장한 캐릭터. 규칙을 고쳐도 이어서 할 수 있어야 한다
const FILES = import.meta.glob<Record<string, unknown>>('./saves/*.json', { eager: true, import: 'default' });
const SAVES = Object.entries(FILES).flatMap(([file, runs]) => Object.entries(runs).map(([name, run]) => [`${file.split('/').at(-1)} ${name}`, run] as const));

describe('공개한 판의 저장본', () => {
  it.each(SAVES)('%s: 이어서 한다', (_, saved) => {
    const run = structuredClone(saved);
    if (!isRun(run)) throw new Error('저장본을 읽지 못합니다');
    if (run.place === 'field') {
      for (const g of [...run.field.groups]) fight(run, g);
      goTown(run);
    }
    resettle(run);
    expect(walkable(run.field, run.pos.x, run.pos.y)).toBe(true);
    expect(isRun(copy(run))).toBe(true);
  });
});
