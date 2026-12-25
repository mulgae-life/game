import { describe, expect, it, vi } from 'vitest';
import { packRun, unpackRun } from '../src/app/transfer';
import { enter, goTown, newRun, type Run } from '../src/core/run';
import { FLOORS } from '../src/data/floors';
import { squad } from './play';

const MOMENTS: Record<string, () => Run> = {
  '막 시작한 마을': () => newRun('mage', 11),
  '한창인 사냥터': () => enter(squad('warrior', 20), FLOORS.length - 2),
  '넷이 모인 마을': () => goTown(squad('taoist', 24)),
};

describe('판을 글로 옮기기', () => {
  it.each(Object.keys(MOMENTS))('%s: 글로 바꿨다가 그대로 되돌린다', async (name) => {
    const run = MOMENTS[name]!();
    const code = await packRun(run);
    // 메신저 한 통에 들어가는 길이
    expect(code.length).toBeLessThan(8000);
    expect(code).toMatch(/^[\w-]+$/);
    expect(await unpackRun(code)).toEqual(run);
  });

  it('메신저가 줄을 나누거나 앞뒤에 빈칸을 붙여도 읽는다', async () => {
    const run = newRun('rogue', 3);
    const code = await packRun(run);
    expect(await unpackRun(`  ${code.replace(/(.{60})/g, '$1\n')}\n`)).toEqual(run);
  });

  it('메신저가 보낸 사람이나 따옴표, 보이지 않는 글자를 붙여도 읽는다', async () => {
    const run = newRun('rogue', 3);
    const code = await packRun(run);
    for (const [head, tail] of [['[나] [오후 9:12] ', ''], ['“', '”'], ['옮기기 글: ', '.'], ['\u200b', '\ufeff']]) expect(await unpackRun(`${head}${code}${tail}`), head).toEqual(run);
  });

  it('글자가 빠지거나 바뀌거나 옮기기 글이 아니면 받지 않는다', async () => {
    const code = await packRun(newRun('rogue', 3));
    for (const bad of ['', '안녕하세요', code.slice(0, -40), code.slice(3), `${code.slice(0, 200)}${code.slice(260)}`, `SJz1${'!'.repeat(80)}`, 'SJp1e30', 'A'.repeat(70_000)]) expect(await unpackRun(bad), bad.slice(0, 20)).toBeNull();
  });

  it('손본 판은 받지 않는다', async () => {
    const run = newRun('rogue', 3);
    run.party[0]!.name = '아주아주아주아주긴별명';
    expect(await unpackRun(await packRun(run))).toBeNull();
    expect(await unpackRun(await packRun({ ...newRun('rogue', 3), depth: 99 }))).toBeNull();
  });

  it('글을 줄이지 못하는 옛 브라우저에서도 옮긴다', async () => {
    const run = newRun('taoist', 5);
    vi.stubGlobal('CompressionStream', undefined);
    const code = await packRun(run);
    vi.unstubAllGlobals();
    expect(code.startsWith('SJp1')).toBe(true);
    expect(await unpackRun(code)).toEqual(run);
  });
});
