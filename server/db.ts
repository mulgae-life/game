import { randomBytes } from 'node:crypto';
import { join } from 'node:path';
import { DatabaseSync } from 'node:sqlite';

export type Db = DatabaseSync;

/** 표를 만들고 고쳐 온 차례. 이미 돌고 있는 자료가 있으므로 뒤에만 붙인다 */
const STEPS = [
  `CREATE TABLE about (era TEXT NOT NULL) STRICT;
   CREATE TABLE accounts (
     id INTEGER PRIMARY KEY,
     mark TEXT NOT NULL UNIQUE,
     name TEXT NOT NULL UNIQUE,
     pass TEXT NOT NULL,
     spare BLOB NOT NULL,
     made INTEGER NOT NULL
   ) STRICT;
   CREATE TABLE sessions (
     mark BLOB PRIMARY KEY,
     account INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
     made INTEGER NOT NULL,
     seen INTEGER NOT NULL
   ) STRICT, WITHOUT ROWID;
   CREATE INDEX sessions_account ON sessions(account);
   CREATE TABLE saves (
     account INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
     slot INTEGER NOT NULL,
     id TEXT NOT NULL,
     at INTEGER NOT NULL,
     text TEXT,
     PRIMARY KEY (account, slot)
   ) STRICT, WITHOUT ROWID;
   CREATE TABLE past (
     n INTEGER PRIMARY KEY,
     account INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
     slot INTEGER NOT NULL,
     at INTEGER NOT NULL,
     torn INTEGER NOT NULL,
     text TEXT NOT NULL
   ) STRICT;
   CREATE INDEX past_slot ON past(account, slot);
   CREATE TABLE gone (mark TEXT PRIMARY KEY) STRICT, WITHOUT ROWID;`,
  // 기기마다 칸에 마지막으로 보내 서버가 받은 저장. 로그인이 풀리면 함께 지워진다
  `CREATE TABLE lasts (
     session BLOB NOT NULL REFERENCES sessions(mark) ON DELETE CASCADE,
     slot INTEGER NOT NULL,
     id TEXT NOT NULL,
     PRIMARY KEY (session, slot)
   ) STRICT, WITHOUT ROWID;`,
];

/** 자료가 이 서버보다 새 판이다. 다시 켜도 나아지지 않는다 */
export class TooNew extends Error {}

/** 자료 파일을 연다. path가 ':memory:'이면 시험에 쓰는 빈 자료다 */
export function openDb(path: string): Db {
  const db = new DatabaseSync(path);
  // 전기가 나가도 받았다고 답한 저장은 남아 있게 한다
  db.exec('PRAGMA journal_mode = WAL; PRAGMA synchronous = FULL; PRAGMA foreign_keys = ON; PRAGMA secure_delete = ON; PRAGMA busy_timeout = 3000');
  const at = db.prepare('PRAGMA user_version').get()!.user_version as number;
  if (at > STEPS.length) throw new TooNew(`자료가 이 서버보다 새 판입니다: ${at} > ${STEPS.length}`);
  for (let i = at; i < STEPS.length; i++) within(db, () => db.exec(`${STEPS[i]!}; PRAGMA user_version = ${i + 1}`));
  if (!db.prepare('SELECT era FROM about').get()) newEra(db);
  return db;
}

/** 자료의 이름표를 새로 짓는다. 백업에서 되돌린 뒤에도 부른다 */
export function newEra(db: Db): void {
  db.prepare('INSERT OR REPLACE INTO about(rowid, era) VALUES (1, ?)').run(randomBytes(9).toString('base64url'));
}
export const eraOf = (db: Db): string => (db.prepare('SELECT era FROM about').get() as { era: string }).era;

export const dbPath = (home: string): string => join(home, 'game.db');

/** 모두 되거나 하나도 되지 않게 묶는다 */
export function within<T>(db: Db, work: () => T): T {
  db.exec('BEGIN IMMEDIATE');
  try {
    const got = work();
    db.exec('COMMIT');
    return got;
  } catch (e) {
    if (db.isTransaction) db.exec('ROLLBACK');
    throw e;
  }
}

/** 자료가 차지하는 크기(바이트). 지워서 빈 자리는 뺀다 */
export function sizeOf(db: Db): number {
  const one = (what: string): number => Object.values(db.prepare(`PRAGMA ${what}`).get()!)[0] as number;
  return (one('page_count') - one('freelist_count')) * one('page_size');
}
