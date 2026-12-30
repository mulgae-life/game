import { describe, expect, it } from 'vitest';
import { hashed } from '../../server/accounts';
import { eraOf, newEra, openDb } from '../../server/db';
import { readPut, Saves } from '../../server/saves';
import type { Put } from '../../src/net';

const [MINUTE, HOUR, DAY] = [60_000, 3600_000, 24 * 3600_000];

function desk() {
  const clock = { now: 1_800_000_000_000 };
  const db = openDb(':memory:');
  for (const n of [1, 2]) db.prepare('INSERT INTO accounts VALUES (?, ?, ?, ?, ?, 0)').run(n, `m${n}`, `이${n}`, 'x', new Uint8Array(32));
  const saves = new Saves(db, () => clock.now);
  let n = 0;
  const put = (o: Partial<Put> & { after: string[] }, account = 1) => saves.put(account, { slot: 0, era: eraOf(db), id: `mark-${String(++n).padStart(4, '0')}`, text: `SJz1${n}`, ...o });
  const at = (slot = 0, account = 1) => saves.shelf(account).saves.find((s) => s.slot === slot);
  return { clock, db, saves, put, at };
}

describe('저장을 받는 규칙', () => {
  it('처음 쓰는 칸은 빈 글 다음, 그 뒤로는 서버에 있는 것 다음이라야 받는다', () => {
    const { put, at } = desk();
    const a = put({ after: [''] });
    expect(() => put({ after: [''] })).toThrow('stale');
    expect(() => put({ after: ['mark-none'] })).toThrow('stale');
    const b = put({ after: [a.id] });
    expect(at()?.id).toBe(b.id);
  });
  it('답을 받지 못해 다시 보낸 것은 그대로 받은 것으로 답한다', () => {
    const { put, at, saves } = desk();
    const a = put({ after: [''], id: 'same-mark' });
    expect(put({ after: [''], id: 'same-mark' })).toEqual(a);
    expect(at()?.id).toBe('same-mark');
    expect(saves.past(1, 0)).toHaveLength(0);
  });
  it('답을 잃은 앞의 저장 다음에 보낸 것도 받고, 늦게 닿은 앞의 것은 거절한다', () => {
    const { put, at } = desk();
    const a = put({ after: [''] });
    // b는 답을 잃었다. 기기는 a와 b를 모두 아는 채로 c를 보낸다
    const b = put({ after: [a.id] });
    const c = put({ after: [a.id, b.id] });
    expect(() => put({ after: [a.id], id: 'late-mark' })).toThrow('stale');
    expect(at()?.id).toBe(c.id);
  });
  it('지운 자리에는 지운 표 다음에 새로 쓴다', () => {
    const { put, at } = desk();
    const a = put({ after: [''] });
    const gone = put({ after: [a.id], text: null });
    expect(at()).toMatchObject({ id: gone.id, text: null });
    expect(() => put({ after: [''] })).toThrow('stale');
    expect(() => put({ after: [gone.id] })).not.toThrow();
  });
  it('계정과 칸은 서로 섞이지 않는다', () => {
    const { put, at } = desk();
    put({ after: [''], text: 'SJz1mine' });
    put({ after: [''], text: 'SJz1other' }, 2);
    put({ after: [''], slot: 2, text: 'SJz1third' });
    expect([at(0)?.text, at(0, 2)?.text, at(2)?.text, at(2, 2)]).toEqual(['SJz1mine', 'SJz1other', 'SJz1third', undefined]);
  });
  it('기기마다 마지막으로 보내 서버가 받은 것을 알려 주고, 다른 기기의 것과 섞지 않는다', () => {
    const { db, saves } = desk();
    const [phone, pc] = ['phone', 'pc'].map(hashed) as [Buffer, Buffer];
    for (const s of [phone, pc]) db.prepare('INSERT INTO sessions(mark, account, made, seen) VALUES (?, 1, 0, 0)').run(s);
    const put = (by: Uint8Array | null, after: string, id: string, text: string | null = 'SJz1x') => saves.put(1, { slot: 0, era: eraOf(db), after: [after], id, text }, false, by);
    const mine = (by?: Uint8Array): unknown => saves.shelf(1, by).saves[0]!.mine;
    put(pc, '', 'pc-first');
    put(pc, 'pc-first', 'pc-second');
    put(phone, 'pc-second', 'phone-one');
    // 받지 않은 것은 적지 않는다
    expect(() => put(pc, 'pc-second', 'pc-third')).toThrow('stale');
    put(phone, 'phone-one', 'phone-two', null);
    expect([mine(pc), mine(phone), mine()]).toEqual(['pc-second', 'phone-two', null]);
    db.prepare('DELETE FROM sessions WHERE mark = ?').run(pc);
    expect(mine(pc)).toBeNull();
  });
  it('자료의 이름표가 바뀌면 옛 이름표로 보낸 것을 받지 않는다', () => {
    const { db, put } = desk();
    const [a, era] = [put({ after: [''] }), eraOf(db)];
    newEra(db);
    expect(() => put({ after: [a.id], era })).toThrow('stale');
    expect(() => put({ after: [a.id] })).not.toThrow();
  });
});

describe('지난 저장', () => {
  it('두 저장 가운데 고르면 고르지 않은 쪽도 남는다', () => {
    const { put, saves } = desk();
    // 서버의 것을 고르면 기기의 것이, 기기의 것을 고르면 서버의 것이 물러난다
    const a = put({ after: [''], text: 'SJz1server' });
    const b = put({ after: [a.id], text: 'SJz1server', aside: 'SJz1here' });
    expect(saves.past(1, 0).map((x) => x.text)).toEqual(['SJz1here']);
    put({ after: [b.id], text: 'SJz1mine', aside: 'SJz1server' });
    expect(saves.past(1, 0).map((x) => x.text)).toEqual(['SJz1server', 'SJz1here']);
  });
  it('자주 저장해도 한 시간, 하루, 두 주에 걸쳐 띄엄띄엄 남고 끝없이 늘지 않는다', () => {
    const { clock, put, saves } = desk();
    let last = put({ after: [''] }).id;
    const start = clock.now;
    // 스무 날 동안 날마다 두 시간씩, 1분에 한 번 저장한다
    for (let day = 0; day < 20; day++) {
      clock.now = start + day * DAY;
      for (let i = 0; i < 120; i++) {
        clock.now += MINUTE;
        last = put({ after: [last] }).id;
      }
    }
    const ages = saves.past(1, 0).map((x) => clock.now - x.at);
    expect(ages[0]).toBeLessThanOrEqual(MINUTE);
    expect(ages.filter((a) => a < HOUR).length).toBeGreaterThanOrEqual(3);
    expect(ages.filter((a) => a >= DAY).length).toBeGreaterThanOrEqual(10);
    expect(ages.length).toBeLessThan(30);
    expect(Math.max(...ages)).toBeLessThan(15 * DAY);
  });
  it('고르지 않은 것은 솎이지 않고 서른 날 남는다', () => {
    const { clock, put, saves } = desk();
    let last = put({ after: [''] }).id;
    last = put({ after: [last], aside: 'SJz1dropped' }).id;
    for (let i = 0; i < 29; i++) {
      clock.now += DAY;
      last = put({ after: [last] }).id;
    }
    expect(saves.past(1, 0).some((x) => x.text === 'SJz1dropped')).toBe(true);
    clock.now += 2 * DAY;
    put({ after: [last] });
    expect(saves.past(1, 0).some((x) => x.text === 'SJz1dropped')).toBe(false);
  });
  it('아주 큰 저장을 거듭 보내도 한 칸이 차지하는 크기에 끝이 있다', () => {
    const { clock, put, saves } = desk();
    let last = put({ after: [''] }).id;
    for (let i = 0; i < 60; i++) {
      clock.now += 20 * MINUTE;
      last = put({ after: [last], text: `SJp1${'a'.repeat(59_000)}`, aside: `SJp1${'b'.repeat(59_000)}` }).id;
    }
    // 솎는 것 40만 자와, 고르지 않은 것 스무 벌
    expect(saves.past(1, 0).reduce((n, x) => n + x.text.length, 0)).toBeLessThan(400_000 + 20 * 60_000);
    expect(saves.past(1, 0).filter((x) => x.text.startsWith('SJp1b'))).toHaveLength(20);
  });
  it('오래 두었던 저장도 물러난 때부터 센다', () => {
    const { clock, put, saves } = desk();
    const old = put({ after: [''], text: 'SJz1server' }).id;
    clock.now += 31 * DAY;
    // 기기의 것을 골라 서른 날 넘게 두었던 서버의 것이 물러난다
    let last = put({ after: [old], text: 'SJz1here', aside: 'SJz1server' }).id;
    expect(saves.past(1, 0).map((x) => x.text)).toEqual(['SJz1server']);
    for (let i = 0; i < 28; i++) {
      clock.now += DAY;
      last = put({ after: [last], text: `SJz1more${i}` }).id;
    }
    expect(saves.past(1, 0).some((x) => x.text === 'SJz1server')).toBe(true);
  });
  it('오래 쉬었다가 이어서 해도 쉬기 앞의 저장이 바로 사라지지 않는다', () => {
    const { clock, put, saves } = desk();
    let last = put({ after: [''], text: 'SJz1before' }).id;
    clock.now += 60 * DAY;
    for (let i = 0; i < 30; i++) {
      clock.now += MINUTE;
      last = put({ after: [last], text: `SJz1after${i}` }).id;
    }
    expect(saves.past(1, 0).some((x) => x.text === 'SJz1before')).toBe(true);
  });
});

it('자리가 모자라면 저장은 받되 덮어쓴 것은 남기지 않는다. 고르지 않은 것은 남긴다', () => {
  const { db, saves } = desk();
  const era = eraOf(db);
  const put = (id: string, after: string, text: string, aside?: string) => saves.put(1, { slot: 0, era, after: [after], id, text, ...(aside === undefined ? {} : { aside }) }, true);
  put('mark-0001', '', 'SJz1one');
  put('mark-0002', 'mark-0001', 'SJz1two');
  expect(saves.past(1, 0)).toEqual([]);
  put('mark-0003', 'mark-0002', 'SJz1here', 'SJz1two');
  expect(saves.past(1, 0).map((x) => x.text)).toEqual(['SJz1two']);
  expect(saves.shelf(1).saves[0]?.text).toBe('SJz1here');
});

it('꼴이 틀린 저장은 적기 전에 거절한다', () => {
  const ok = { slot: 0, era: 'e', after: [''], id: 'mark-0001', text: 'SJz1abc' };
  expect(readPut(ok)).toEqual(ok);
  expect(readPut({ ...ok, text: null, extra: 1 })).toEqual({ ...ok, text: null });
  const bad: Record<string, unknown>[] = [{ slot: 3 }, { slot: -1 }, { slot: 0.5 }, { slot: '0' }, { era: 1 }, { after: 'x' }, { after: [1] }, { after: Array(42).fill('') }, { id: 'a b' }, { id: '' }, { text: undefined }, { text: 'hello' }, { text: 'SJz1<b>' }, { text: `SJz1${'a'.repeat(60_000)}` }, { aside: null }, { aside: 'x' }];
  for (const b of bad) expect(() => readPut({ ...ok, ...b }), JSON.stringify(b).slice(0, 60)).toThrow('bad');
});
