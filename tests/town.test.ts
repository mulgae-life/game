import { describe, expect, it } from 'vitest';
import { ATLAS, TILE } from '../src/assets';
import { at, DIRS, flood, walkable, type Field } from '../src/core/field';
import { enter, folkOf, goTown, newRun, nextLoop, pickNote, replyNote, resettle, type Run } from '../src/core/run';
import { NOBODY, placeAt, townField, townFolk, type Crowd, type Folk } from '../src/core/town';
import type { Pt } from '../src/core/types';
import { FLOORS, REGIONS, REGION_IDS } from '../src/data/floors';
import { BOSS_IDS, MOBS } from '../src/data/mobs';
import { GM_NOTE, NOTES } from '../src/data/story/notes';
import { BENCH, CLERK, NPCS, PLACES, TOWN_START, TOWN_STALLS } from '../src/data/town';
import { squad, win } from './play';

/** 이야기에서 주인을 이기는 차례 */
const LORD_ROAD = REGION_IDS.map((r) => REGIONS[r].boss);
const LORDS: Crowd['lords'] = BOSS_IDS.map((id) => ({ id, name: MOBS[id].name }));
const PALS: Crowd['buddies'] = (['squirrel', 'fox', 'grub', 'weasel', 'magpie', 'rat'] as const).map((id) => ({ id, name: MOBS[id].name }));
const crowd = (users: number, clerk: boolean, lords: boolean): Crowd => ({
  clerk,
  users: NOTES.slice(0, users).map((n) => ({ id: n.id, name: n.who })),
  lords: lords ? LORDS : [],
  // 길동무도 결말 뒤에만 나온다
  buddies: lords ? PALS : [],
});

/** 실제로 나올 수 있는 모임. 하늘문이 열린 날에만 서기가 없고, 주인들은 결말 뒤에만 온다 */
const CROWDS = Array.from({ length: NOTES.length + 1 }, (_, n) => [
  { label: `${n}명`, c: crowd(n, false, false) }, { label: `${n}명과 서기`, c: crowd(n, true, false) }, { label: `${n}명과 주인들`, c: crowd(n, true, true) },
]).flat();

const beside = (reach: number[], f: Field, p: Pt): boolean => Object.values(DIRS).some((k) => (reach[at(f, p.x + k.x, p.y + k.y)] ?? -1) >= 0);

function each(look: (f: Field, folk: Folk[], reach: number[], label: string) => void): void {
  for (const { label, c } of CROWDS) {
    const f = townField(c);
    look(f, townFolk(c), flood(f, f.start), label);
  }
}

describe('버들골의 길', () => {
  it('누가 와 있어도 모든 장소 앞에 설 수 있다', () => {
    each((f, _, reach, label) => {
      for (const p of PLACES) expect(reach[at(f, p.stand.x, p.stand.y)], `${label} ${p.name}`).toBeGreaterThanOrEqual(0);
    });
  });

  it('누가 와 있어도 모든 사람 곁에 갈 수 있다', () => {
    each((f, folk, reach, label) => {
      for (const p of folk) expect(beside(reach, f, p), `${label} ${p.name}`).toBe(true);
    });
  });

  it('들어서는 자리에서 위로만 걸으면 아무 데도 부딪히지 않고 성문지기 앞에 선다', () => {
    each((f, _, __, label) => {
      for (let y = TOWN_START.y; y > NPCS.guard.y; y--) expect(walkable(f, TOWN_START.x, y), `${label} ${y}`).toBe(true);
    });
    expect(TOWN_START.x).toBe(NPCS.guard.x);
  });

  it('사람끼리 겹치지 않고 들어서는 자리도 비어 있다', () => {
    each((f, folk, _, label) => {
      const spots = [...folk, TOWN_START].map((p) => at(f, p.x, p.y));
      expect(new Set(spots).size, label).toBe(spots.length);
    });
  });

  it('사람이 건물, 노점, 못, 담 위에 서지 않는다', () => {
    each((_, folk, __, label) => {
      const users = folk.filter((p) => p.kind === 'user').length;
      // 같은 수의 노점만 세우고 사람은 마을 밖으로 치운 지도
      const bare = townField(NOBODY);
      const taken = new Set(bare.block.flatMap((b, i) => (b || bare.wall[i] ? [i] : [])));
      for (const n of Object.values(NPCS)) taken.delete(at(bare, n.x, n.y));
      for (const s of TOWN_STALLS.filter((x) => x.need <= users)) {
        const [x0, y0, w, h] = s.solid!;
        for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) taken.add(at(bare, x, y));
      }
      // 이무기는 못에 몸을 담그고 있다
      for (const p of folk.filter((x) => x.id !== 'imugi')) expect(taken.has(at(bare, p.x, p.y)), `${label} ${p.name}`).toBe(false);
    });
  });

  it('사람이 나무나 집에 가려 이름만 남지 않는다', () => {
    /** 서 있는 사람의 크기와, 소품 그림에서 끝의 빈 곳을 뺀 몫 */
    const [wide, tall, solid] = [18, 40, 0.9];
    const across = (a: number, b: number, c: number, d: number): number => Math.max(0, Math.min(b, d) - Math.max(a, c));
    const f = townField(crowd(NOTES.length, false, false));
    for (const p of [...BENCH, ...Object.values(NPCS)]) {
      const [x, foot] = [(p.x + 0.5) * TILE, (p.y + 1) * TILE];
      for (const o of f.props.filter((q) => q.y > p.y)) {
        const pic = ATLAS.props[o.kind] ?? ATLAS.props[`${o.kind}0`]!;
        const [mid, base, half] = [(o.x + 0.5) * TILE, (o.y + 1) * TILE, (pic.w * solid) / 2];
        const hidden = across(x - wide / 2, x + wide / 2, mid - half, mid + half) * across(foot - tall, foot, base - pic.h, base);
        expect(hidden / (wide * tall), `(${p.x}, ${p.y})의 사람이 ${o.kind}에 가린다`).toBeLessThan(0.5);
      }
    }
  });

  it('마을 밖으로 걸어 나갈 수 없다', () => {
    const f = townField();
    const reach = flood(f, f.start);
    const edge = reach.flatMap((n, i) => (n >= 0 && (i % f.w === 0 || i % f.w === f.w - 1 || i < f.w * 5 || i >= f.w * (f.h - 1)) ? [i] : []));
    expect(edge).toEqual([]);
  });

  it('엔피시를 누르면 그 사람이 지키는 곳으로 친다', () => {
    for (const n of Object.values(NPCS)) expect(placeAt(n)?.id, n.name).toBe(n.place);
  });
});

describe('저장한 마을을 다시 펼 때', () => {
  it('지금 배치를 쓰고, 선 자리는 그대로 둔다', () => {
    const run = goTown(squad('mage', 9));
    run.pos = { ...PLACES.find((p) => p.id === 'inn')!.stand };
    const spot = { ...run.pos };
    run.field.props.length = 3;
    resettle(run);
    expect(run.pos).toEqual(spot);
    expect(run.field).toEqual(goTown(squad('mage', 9)).field);
  });

  it('선 자리가 막혔으면 들머리로 옮긴다', () => {
    const run = goTown(squad('mage', 9));
    run.pos = { x: NPCS.jumo.x, y: NPCS.jumo.y };
    resettle(run);
    expect(run.pos).toEqual(TOWN_START);
  });
});

describe('마을에 있는 사람', () => {
  const kinds = (run: Run, kind: Folk['kind']): string[] => folkOf(run).filter((p) => p.kind === kind).map((p) => p.name);

  it('처음에는 엔피시와 하늘문 서기뿐이다', () => {
    expect(new Set(folkOf(newRun('mage', 1)).map((p) => p.kind))).toEqual(new Set(['npc', 'clerk']));
  });

  it('서기는 하늘문이 열린 날에만 일터로 가고, 서생원은 그 앞날부터 와 있다', () => {
    const run = newRun('mage', 1);
    const seen = LORD_ROAD.map((id) => {
      run.beaten.push(id);
      return [kinds(run, 'clerk').length, kinds(run, 'lord').length];
    });
    expect(seen).toEqual([[1, 0], [1, 0], [1, 0], [1, 0], [1, 1], [0, 1], [1, BOSS_IDS.length - 1]]);
    nextLoop(run);
    expect([kinds(run, 'clerk').length, kinds(run, 'lord').length]).toEqual([1, BOSS_IDS.length]);
  });

  it('서기가 쓴 쪽지에 답장해도 서기가 둘이 되지 않는다', () => {
    const run = newRun('mage', 1);
    run.replied.push(GM_NOTE);
    expect(folkOf(run).filter((p) => p.name === CLERK)).toHaveLength(1);
    nextLoop(run);
    expect(folkOf(run).filter((p) => p.name === CLERK)).toHaveLength(1);
  });

  it('답장한 사람만 돌아온다', () => {
    const run = enter(newRun('mage', 1), 0);
    const id = pickNote(run, run.field.spots.findIndex((s) => s.kind === 'note'))!;
    expect(kinds(run, 'user')).toEqual([]);
    replyNote(run, id);
    expect(kinds(run, 'user')).toEqual([NOTES.find((n) => n.id === id)!.who]);
  });

  it('스물한 명이 모두 자리를 얻는다', () => {
    expect(townFolk(crowd(NOTES.length, true, true)).filter((p) => p.kind === 'user')).toHaveLength(21);
  });

  it('돌아온 사람이 6, 12, 18명이 될 때마다 노점이 하나씩 선다', () => {
    const stalls = (n: number): number => townField(crowd(n, true, false)).props.filter((p) => p.kind.startsWith('stall')).length;
    expect([0, 5, 6, 11, 12, 17, 18, 21].map(stalls)).toEqual([0, 0, 1, 1, 2, 2, 3, 3]);
  });

  it('결말 뒤에는 주인들이 놀러 오고 다음 바퀴에도 남는다', () => {
    const run = enter(squad('mage', 25), FLOORS.length - 1);
    expect(kinds(run, 'lord')).toEqual([]);
    win(run, run.field.groups.find((g) => g.boss)!);
    // 결말의 밤에는 콩이가 주인공 곁에 붙어 있다
    expect(kinds(goTown(run), 'lord')).toEqual(BOSS_IDS.filter((id) => id !== 'bulgasari').map((id) => MOBS[id].name));
    nextLoop(run);
    expect(kinds(run, 'lord')).toHaveLength(BOSS_IDS.length);
  });

  it('용이라고 불러 주었으면 이무기 대신 용이 온다', () => {
    const run = squad('mage', 25);
    run.flags.push('dragon');
    nextLoop(run);
    expect(kinds(run, 'lord')).toContain('용');
    expect(kinds(run, 'lord')).not.toContain('이무기');
  });
});
