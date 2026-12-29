import { describe, expect, it } from 'vitest';
import { bodySheet } from '../src/assets';
import { restAtInn } from '../src/core/market';
import { count, folkOf, goTown, honorOf, landsHere, newRun, raiseFlag, sittersHere, tally, type Run } from '../src/core/run';
import { markSeen, sceneFor, thirteenth, todayOf } from '../src/core/story';
import { ringDens, denOf } from '../src/data/dens';
import { HONORS } from '../src/data/honors';
import { MOBS } from '../src/data/mobs';
import { THIRTEEN, thirteenFlag, type Thirteen } from '../src/data/story/zodiac';
import { TOWN_CUSHION } from '../src/data/town';

// 열두 신을 다 이긴 뒤, 띠 없는 이웃이 날마다 하나씩 마을의 방석에 앉는다

const after = (seen = true): Run => {
  const run = newRun('warrior', 7);
  run.loop = 1;
  tally(run, 'kill:finalking');
  for (const id of ringDens('zodiac')) tally(run, `kill:${denOf(id).king}`);
  for (const f of ['scene:prologue', 'scene:day2', 'scene:update', 'scene:zodiac', 'scene:zodiac-four', 'scene:zodiac-fair', 'scene:zodiac-eight', 'scene:zodiac-lane']) raiseFlag(run, f);
  if (seen) raiseFlag(run, 'scene:zodiac-twelve');
  goTown(run);
  return run;
};
const SHEETS = Object.keys(import.meta.glob('../public/assets/*.png')).map((p) => p.split('/').at(-1)!);
const sat = (run: Run): string[] => folkOf(run).filter((f) => f.kind === 'honor').map((f) => f.id);

describe('방석에 앉는 이웃', () => {
  it('끝 장면을 보기 전에는 아무도 앉지 않고, 자고 나도 날을 세지 않는다', () => {
    const run = after(false);
    restAtInn(run);
    expect([honorOf(run), sat(run), count(run, 'honor'), sittersHere(run)]).toEqual([null, [], 0, []]);
    expect(sceneFor(run, { at: 'town' })?.id).toBe('zodiac-twelve');
  });
  it('장면을 보면 첫 이웃이 앉고, 주막에서 잘 때마다 다음 이웃으로 바뀌어 한 바퀴를 돈다', () => {
    const run = after(false);
    markSeen(run, sceneFor(run, { at: 'town' })!);
    for (const h of [...HONORS, HONORS[0]!]) {
      expect(sat(run)).toEqual([h.id]);
      expect(todayOf(run)).toBe(`${MOBS[h.id].name}의 날`);
      restAtInn(run);
    }
  });
  it('방석에 앉은 이웃은 마을의 다른 자리에 또 서 있지 않다', () => {
    const run = after();
    for (const h of HONORS) {
      const folk = folkOf(run);
      expect(folk.filter((f) => f.id === h.id || (h.id === 'mini' && f.id === 'bulgasari')).map((f) => f.kind), h.id).toEqual(['honor']);
      expect(folk.filter((f) => f.x === TOWN_CUSHION.x && f.y === TOWN_CUSHION.y)).toHaveLength(1);
      restAtInn(run);
    }
  });
  it('서로 다른 이웃이고, 말은 저마다 다르며 한 줄에 담긴다', () => {
    expect(new Set(HONORS.map((h) => h.id)).size).toBe(HONORS.length);
    const lines = HONORS.flatMap((h) => h.lines);
    expect(new Set(lines).size).toBe(lines.length);
    expect(lines.filter((l) => l.length > 45)).toEqual([]);
  });
  it('마을에서는 앉은 이웃의 몸 그림 한 장만 더 받는다', () => {
    const run = after();
    const plain = landsHere(after(false));
    for (const h of HONORS) {
      expect(landsHere(run), h.id).toEqual(plain);
      expect(sittersHere(run)).toEqual([h.id]);
      expect(SHEETS, h.id).toContain(`${bodySheet(h.id)}.png`);
      restAtInn(run);
    }
    expect(bodySheet('sangun')).toBe('boss_sangun');
  });
  it('열셋째 칸에 고른 이름이 남는다', () => {
    for (const id of Object.keys(THIRTEEN) as Thirteen[]) {
      const run = after();
      raiseFlag(run, thirteenFlag(id));
      expect(thirteenth(run)).toBe(THIRTEEN[id]);
    }
  });
});
