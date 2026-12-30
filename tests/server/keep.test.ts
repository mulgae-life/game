import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { describe, expect, it } from 'vitest';
import { Accounts } from '../../server/accounts';
import { readConfig } from '../../server/config';
import { dbPath, eraOf, openDb } from '../../server/db';
import { backups, daily, KEEP_DAYS, noteGone, present, restore } from '../../server/keep';
import { Limiter } from '../../server/limit';
import { Saves } from '../../server/saves';
import { tool } from '../../server/tool';
import { LIGHT, PASS } from './desk';

const home = (): string => mkdtempSync(join(tmpdir(), 'game-server-'));
const day = (n: number): Date => new Date(Date.UTC(2027, 0, n, 12));

it('앞의 판에서 쓰던 자료를 열면 저장을 그대로 두고 새 표만 더한다', () => {
  const dir = home();
  const old = openDb(dbPath(dir));
  old.exec(`DROP TABLE lasts; PRAGMA user_version = 1; INSERT INTO accounts VALUES (1, 'm', '하나', 'x', x'00', 0); INSERT INTO saves VALUES (1, 0, 'mark-0001', 5, 'SJz1old')`);
  const era = eraOf(old);
  old.close();
  const db = openDb(dbPath(dir));
  expect([eraOf(db), new Saves(db).shelf(1).saves]).toEqual([era, [{ slot: 0, id: 'mark-0001', at: 5, text: 'SJz1old', mine: null }]]);
  db.close();
});

describe('백업', () => {
  it('하루에 하나씩 뜨고 정한 날수만 둔다', async () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    expect(await daily(db, dir, day(1))).toBe(true);
    expect(await daily(db, dir, day(1))).toBe(false);
    for (let n = 2; n <= KEEP_DAYS + 3; n++) await daily(db, dir, day(n));
    expect(backups(dir)).toHaveLength(KEEP_DAYS);
    expect(backups(dir)[0]).toBe('2027-01-04');
    expect(readdirSync(join(dir, 'backup')).every((f) => f.endsWith('.db'))).toBe(true);
    db.close();
  });
  it('오래 꺼 두었다가 켜도 날수를 넘긴 것은 지운다. 새것을 뜨지 못하면 마지막 하나는 둔다', async () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    await daily(db, dir, day(1));
    await daily(db, dir, day(2));
    db.close();
    restore(dir, '2027-01-02', day(3));
    writeFileSync(join(dir, 'backup', '2027-02-09.db.part'), 'x'.repeat(5000));
    const shut = openDb(dbPath(dir));
    shut.close();
    await expect(daily(shut, dir, new Date('2027-02-10T12:00:00Z'))).rejects.toThrow();
    expect(readdirSync(join(dir, 'backup'))).toEqual(['2027-01-02.db']);
    const again = openDb(dbPath(dir));
    expect(readdirSync(dir).some((f) => f.startsWith('before-'))).toBe(false);
    await daily(again, dir, new Date('2027-02-11T12:00:00Z'));
    expect(backups(dir)).toEqual(['2027-02-11']);
    again.close();
  });
  it('지운 계정의 표는 자료 밖에도 남고, 적지 못했던 것은 다음에 적는다', async () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    const accounts = new Accounts(db, Date.now, LIGHT);
    const marks: string[] = [];
    for (const id of ['하나', '두리', '세찌']) {
      const w = await accounts.join(id, PASS);
      marks.push(w.mark);
      await accounts.leave(accounts.who(w.token), PASS);
      if (id !== '하나') noteGone(db, dir);
    }
    const lines = readFileSync(join(dir, 'gone.txt'), 'utf8').trim().split('\n');
    expect(lines.sort()).toEqual([...marks].sort());
    db.close();
  });
  it('되돌려도 뒤에 바꾼 비밀번호와 되찾기 글을 따른다. 지금 자료가 상했으면 그날의 것으로 돌아갔다고 알린다', async () => {
    for (const broken of [false, true]) {
      const dir = home();
      const db = openDb(dbPath(dir));
      const accounts = new Accounts(db, Date.now, LIGHT);
      const w = await accounts.join('하나', PASS);
      await daily(db, dir, day(1));
      const now = await accounts.change(accounts.who(w.token), PASS, 'new-Plum_77');
      db.close();
      if (broken) writeFileSync(dbPath(dir), 'x'.repeat(5000));
      expect(restore(dir, '2027-01-01', day(2)).old).toBe(broken ? 1 : 0);
      const again = openDb(dbPath(dir));
      const then = new Accounts(again, Date.now, LIGHT);
      const [good, bad] = broken ? [PASS, 'new-Plum_77'] : ['new-Plum_77', PASS];
      await expect(then.login('하나', good)).resolves.toBeTruthy();
      await expect(then.login('하나', bad)).rejects.toThrow('wrong');
      await expect(then.regain('하나', (broken ? w : now).spare!, 'new-Plum_99')).resolves.toBeTruthy();
      again.close();
    }
  });
  /** 백업을 뜬 뒤에 비밀번호를 바꾸고 새로 가입한 자료 */
  const lived = async (dir: string) => {
    const db = openDb(dbPath(dir));
    const [accounts, saves] = [new Accounts(db, Date.now, LIGHT), new Saves(db)];
    const w = await accounts.join('하나', PASS);
    const me = accounts.who(w.token);
    let last = '';
    for (let i = 0; i < 12; i++) {
      saves.put(me, { slot: 0, era: eraOf(db), after: [last], id: `mark-${1000 + i}`, text: `SJz1${String(i).repeat(9000)}`, aside: `SJz1${'x'.repeat(9000)}${i}` });
      last = `mark-${1000 + i}`;
    }
    await daily(db, dir, day(1));
    await accounts.change(me, PASS, 'new-Plum_77');
    const late = await accounts.join('두리', PASS);
    db.close();
    return { late };
  };
  const enter = async (dir: string, id: string, pass: string): Promise<boolean> => {
    const db = openDb(dbPath(dir));
    try {
      return await new Accounts(db, Date.now, LIGHT).login(id, pass).then(() => true, () => false);
    } finally {
      db.close();
    }
  };
  it('저장 쪽만 상했으면 비밀번호는 지금 것을 넘겨받는다', async () => {
    const dir = home();
    await lived(dir);
    const db = openDb(dbPath(dir));
    const { rootpage } = db.prepare("SELECT rootpage FROM sqlite_schema WHERE name = 'past'").get() as { rootpage: number };
    const { page_size: size } = db.prepare('PRAGMA page_size').get() as { page_size: number };
    db.close();
    const bytes = readFileSync(dbPath(dir));
    bytes.fill(0xff, (rootpage - 1) * size, rootpage * size);
    writeFileSync(dbPath(dir), bytes);
    expect(restore(dir, '2027-01-01', day(2)).old).toBe(0);
    expect([await enter(dir, '하나', 'new-Plum_77'), await enter(dir, '하나', PASS)]).toEqual([true, false]);
  });
  it('백업 뒤에 가입한 계정도 남아 아이디를 남이 가져가지 못한다', async () => {
    const dir = home();
    const { late } = await lived(dir);
    expect(restore(dir, '2027-01-01', day(2)).old).toBe(0);
    const db = openDb(dbPath(dir));
    const accounts = new Accounts(db, Date.now, LIGHT);
    await expect(accounts.join('두리', PASS)).rejects.toThrow('taken');
    expect((await accounts.login('두리', PASS)).mark).toBe(late.mark);
    db.close();
  });
  it('되돌리다가 실패하면 지금 자료가 그대로이고, 다시 되돌려도 비밀번호가 옛것이 되지 않는다', async () => {
    const dir = home();
    await lived(dir);
    // 옮겨 둘 폴더를 만들지 못하게 해 마지막 단계에서 넘어뜨린다
    const aside = join(dir, `before-${day(2).toISOString().replace(/[:.]/g, '-')}`);
    mkdirSync(aside);
    expect(() => restore(dir, '2027-01-01', day(2))).toThrow();
    expect(readdirSync(dir).filter((f) => f.includes('.part'))).toEqual([]);
    expect(await enter(dir, '하나', 'new-Plum_77')).toBe(true);
    expect(restore(dir, '2027-01-01', day(3)).old).toBe(0);
    expect([await enter(dir, '하나', 'new-Plum_77'), await enter(dir, '하나', PASS)]).toEqual([true, false]);
  });
  it('쓰던 자료가 사라졌거나 비었으면 빈 자료로 켜지 않는다', async () => {
    const dir = home();
    expect(() => present(dir)).not.toThrow();
    await lived(dir);
    expect(() => present(dir)).not.toThrow();
    writeFileSync(dbPath(dir), '');
    expect(() => present(dir)).toThrow('2027-01-01');
    await expect(tool({ ...readConfig({ GAME_HOME: dir }), port: 1 }, ['stat'])).rejects.toThrow('2027-01-01');
    // 비밀번호를 넘겨받을 곳이 없으면 몇이 옛것으로 돌아갔는지 알린다
    expect(await tool({ ...readConfig({ GAME_HOME: dir }), port: 1 }, ['restore', '2027-01-01'])).toContain('계정 1개');
  });
  it('지운 계정이 많이 쌓여도 적어 두는 일이 서버를 멈추지 않는다', () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    db.exec("WITH RECURSIVE n(i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n WHERE i < 30000) INSERT INTO gone(mark) SELECT printf('mark-%06d', i) FROM n");
    noteGone(db, dir);
    const start = performance.now();
    noteGone(db, dir);
    expect(performance.now() - start).toBeLessThan(500);
    db.close();
  });
  it('되돌리면 그날의 저장이 돌아오고, 로그인이 풀리고, 뒤에 지운 계정은 돌아오지 않는다', async () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    const [accounts, saves] = [new Accounts(db, Date.now, LIGHT), new Saves(db)];
    const [a, b] = [await accounts.join('하나', PASS), await accounts.join('두리', PASS)];
    const era = eraOf(db);
    saves.put(accounts.who(a.token), { slot: 0, era, after: [''], id: 'mark-old1', text: 'SJz1old' });
    await daily(db, dir, day(1));
    saves.put(accounts.who(a.token), { slot: 0, era, after: ['mark-old1'], id: 'mark-new1', text: 'SJz1new' });
    await accounts.leave(accounts.who(b.token), PASS);
    db.close();
    expect(() => restore(dir, '2027-01-02')).toThrow('2027-01-01');
    const { aside } = restore(dir, '2027-01-01', day(2));
    const again = openDb(dbPath(dir));
    const then = new Accounts(again, Date.now, LIGHT);
    expect(() => then.who(a.token)).toThrow('login');
    await expect(then.login('두리', PASS)).rejects.toThrow('wrong');
    const me = then.who((await then.login('하나', PASS)).token);
    expect(new Saves(again).shelf(me).saves[0]?.text).toBe('SJz1old');
    expect(eraOf(again)).not.toBe(era);
    // 되돌리기 앞의 자료도 옆에 남는다
    const before = openDb(join(aside, 'game.db'));
    expect(before.prepare("SELECT id FROM saves WHERE text = 'SJz1new'").get()).toBeTruthy();
    before.close();
    again.close();
  });
  it('성하지 않은 백업으로는 되돌리지 않고 지금 자료를 그대로 둔다', async () => {
    const dir = home();
    const db = openDb(dbPath(dir));
    await daily(db, dir, day(1));
    db.close();
    writeFileSync(join(dir, 'backup', '2027-01-01.db'), 'x'.repeat(5000));
    expect(() => restore(dir, '2027-01-01')).toThrow();
    expect(existsSync(dbPath(dir))).toBe(true);
    expect(readdirSync(dir).some((f) => f.startsWith('before-'))).toBe(false);
  });
  it('지난 저장 하나를 손으로 되살린다', async () => {
    const dir = home();
    const config = { ...readConfig({ GAME_HOME: dir }), port: 1 };
    const db = openDb(dbPath(dir));
    const [accounts, saves] = [new Accounts(db, Date.now, LIGHT), new Saves(db)];
    const me = accounts.who((await accounts.join('하나', PASS)).token);
    saves.put(me, { slot: 1, era: eraOf(db), after: [''], id: 'mark-0001', text: 'SJz1old' });
    saves.put(me, { slot: 1, era: eraOf(db), after: ['mark-0001'], id: 'mark-0002', text: null });
    const n = /^\d+/.exec(await tool(config, ['past', '하나', '2']))![0];
    await tool(config, ['back', '하나', '2', n]);
    expect(saves.shelf(me).saves[0]?.text).toBe('SJz1old');
    expect(await tool(config, ['stat'])).toContain('계정 1, 로그인 1, 저장 1');
    await expect(tool(config, ['past', '두리', '1'])).rejects.toThrow('아이디');
    await expect(tool(config, ['past', '하나', '4'])).rejects.toThrow('칸');
    expect(await tool(config, ['what'])).toContain('쓰는 법');
    db.close();
  });
});

describe('설정', () => {
  it('적지 않으면 기본값, 잘못 적으면 멈춘다', () => {
    const dir = join(home(), 'new');
    expect(readConfig({ GAME_HOME: dir })).toMatchObject({ port: 5400, origins: ['https://mulgae-life.github.io'] });
    expect(statSync(dir).mode & 0o077).toBe(0);
    for (const bad of [{ GAME_PORT: 'x' }, { GAME_PORT: '0' }, { GAME_PORT: '' }, { GAME_ORIGINS: '*' }, { GAME_ORIGINS: 'https://a.example/path' }, { GAME_ORIGINS: '' }, { GAME_ROOM: '-1' }]) expect(() => readConfig({ GAME_HOME: dir, ...bad }), JSON.stringify(bad)).toThrow();
  });
});

describe('횟수를 세는 자', () => {
  it('다 쓰면 기다리게 하고, 시간이 지나면 하나씩 다시 찬다', () => {
    let now = 0;
    const l = new Limiter({ max: 2, refill: 1000 }, () => now);
    expect([l.take('a'), l.take('a'), l.take('a'), l.take('b')]).toEqual([true, true, false, true]);
    expect(l.wait('a')).toBe(1000);
    now = 1000;
    expect([l.take('a'), l.take('a')]).toEqual([true, false]);
    l.give('a');
    expect(l.take('a')).toBe(true);
    now = 100_000;
    expect([l.take('a'), l.take('a'), l.take('a')]).toEqual([true, true, false]);
  });
  it('이름을 바꿔 가며 불러도 표가 끝없이 커지지 않는다', () => {
    const l = new Limiter({ max: 2, refill: 1e9 }, () => 0);
    for (let i = 0; i < 25_000; i++) l.take(`k${i}`);
    expect((l as unknown as { left: Map<string, unknown> }).left.size).toBeLessThanOrEqual(10_000);
  });
});
