import { copyFileSync, existsSync, linkSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statfsSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { backup, DatabaseSync } from 'node:sqlite';
import { dbPath, newEra, openDb, sizeOf, within, type Db } from './db';

/** 날마다 하나씩 뜨는 백업과, 되돌릴 때 옮겨 둔 자료를 두는 날수 */
export const KEEP_DAYS = 14;
/** 백업을 뜨고도 디스크에 이만큼(바이트)은 남아 있어야 한다 */
const SPARE_ROOM = 1024 ** 3;

const dirOf = (home: string): string => join(home, 'backup');
const goneOf = (home: string): string => join(home, 'gone.txt');
export const backups = (home: string): string[] => (existsSync(dirOf(home)) ? readdirSync(dirOf(home)).filter((f) => /^\d{4}-\d\d-\d\d\.db$/.test(f)).map((f) => f.slice(0, 10)).sort() : []);

/** 성한지 살핀다. 곁에 딸린 파일 없이 하나로 온전하게 맞춰 둔다 */
function sound(path: string): boolean {
  const db = new DatabaseSync(path);
  try {
    db.exec('PRAGMA journal_mode = DELETE');
    return Object.values(db.prepare('PRAGMA quick_check').get()!)[0] === 'ok';
  } finally {
    db.close();
  }
}

const ASIDE = 'before-';
/** 날수를 넘긴 백업과 옮겨 둔 자료를 지운다. 백업은 하나도 남지 않게 되는 때에만 가장 새것을 둔다 */
function sweep(home: string, now: Date): void {
  const old = (day: string): boolean => Date.parse(day) < now.getTime() - KEEP_DAYS * 24 * 3600_000;
  for (const day of backups(home).slice(0, -1)) if (old(day)) unlinkSync(join(dirOf(home), `${day}.db`));
  // 뜨다가 죽으면 남는 것
  if (existsSync(dirOf(home))) for (const f of readdirSync(dirOf(home))) if (f.endsWith('.part')) unlinkSync(join(dirOf(home), f));
  for (const name of readdirSync(home)) if (name.startsWith('game.db.part')) unlinkSync(join(home, name));
  for (const name of readdirSync(home)) if (name.startsWith(ASIDE) && old(name.slice(ASIDE.length, ASIDE.length + 10))) rmSync(join(home, name), { recursive: true });
}

/** 쓰던 자료가 사라졌거나 비었으면 멈춘다. 빈 자료로 켜면 모두의 계정이 없어진 채로 돌고, 그 위에 새 계정이 쌓인다 */
export function present(home: string): void {
  const path = dbPath(home);
  if (existsSync(path) && statSync(path).size > 0) return;
  if (backups(home).length > 0 || readdirSync(home).some((name) => name.startsWith(ASIDE))) throw new Error(`쓰던 자료가 없습니다: ${path}\nrun.sh tool restore <날짜>로 되돌립니다. 있는 백업: ${backups(home).join(', ') || '없음'}`);
}

/** 오래된 것을 지우고, 오늘 것이 없으면 하나 뜬다. 성한 것을 확인한 뒤에 이름을 붙인다. 떴으면 true */
export async function daily(db: Db, home: string, now = new Date()): Promise<boolean> {
  sweep(home, now);
  const dir = dirOf(home);
  mkdirSync(dir, { recursive: true, mode: 0o700 });
  const to = join(dir, `${now.toISOString().slice(0, 10)}.db`);
  if (existsSync(to)) return false;
  const disk = statfsSync(home);
  if (disk.bavail * disk.bsize < sizeOf(db) + SPARE_ROOM) throw new Error('디스크에 남은 자리가 모자랍니다');
  await backup(db, `${to}.part`);
  if (!sound(`${to}.part`)) throw new Error('뜬 백업이 성하지 않습니다');
  renameSync(`${to}.part`, to);
  sweep(home, now);
  return true;
}

const marksOf = (db: Db): string[] => (db.prepare('SELECT mark FROM gone').all() as { mark: string }[]).map((x) => x.mark);
const readGone = (home: string): string[] => (existsSync(goneOf(home)) ? readFileSync(goneOf(home), 'utf8').split('\n').filter(Boolean) : []);
/** 지운 계정의 표를 자료 밖에도 적어 둔다. 자료가 상해 백업에서 되돌릴 때는 이것밖에 볼 것이 없다 */
export function noteGone(db: Db, home: string): void {
  const [marks, noted] = [marksOf(db), new Set(readGone(home))];
  if (marks.every((m) => noted.has(m))) return;
  writeFileSync(`${goneOf(home)}.part`, [...new Set([...noted, ...marks])].map((m) => `${m}\n`).join(''));
  renameSync(`${goneOf(home)}.part`, goneOf(home));
}

/** 되돌리기 앞의 자료에서 넘겨받을 것 */
interface Late {
  /** 계정마다 지금 쓰는 비밀번호와 되찾기 글의 셈값 */
  keys: { mark: string; name: string; pass: string; spare: Uint8Array; made: number }[];
  gone: string[];
}
/** 저장 쪽이 상했어도 계정은 읽힐 때가 많으므로 표마다 따로 읽어 본다. 읽지 못한 표는 빈 것으로 본다 */
function lateOf(path: string): Late {
  if (!existsSync(path)) return { keys: [], gone: [] };
  const db = new DatabaseSync(path);
  const read = (sql: string): unknown[] => {
    try {
      return db.prepare(sql).all();
    } catch (e) {
      if (!(e instanceof Error && 'code' in e && e.code === 'ERR_SQLITE_ERROR')) throw e;
      return [];
    }
  };
  try {
    return { keys: read('SELECT mark, name, pass, spare, made FROM accounts') as Late['keys'], gone: (read('SELECT mark FROM gone') as { mark: string }[]).map((x) => x.mark) };
  } finally {
    db.close();
  }
}

/** 백업에서 꺼낸 자료에 지금의 계정을 옮겨 적는다. 비밀번호를 넘겨받지 못한 계정의 수를 돌려준다 */
function carry(path: string, { keys, gone }: Late): number {
  const db = openDb(path);
  try {
    return within(db, () => {
      const [cut, note] = [db.prepare('DELETE FROM accounts WHERE mark = ?'), db.prepare('INSERT OR IGNORE INTO gone(mark) VALUES (?)')];
      for (const mark of gone) {
        cut.run(mark);
        note.run(mark);
      }
      const [seal, add] = [db.prepare('UPDATE accounts SET pass = ?, spare = ? WHERE mark = ?'), db.prepare('INSERT OR IGNORE INTO accounts(mark, name, pass, spare, made) VALUES (?, ?, ?, ?, ?)')];
      const [left, known] = [new Set(gone), new Set(keys.map((k) => k.mark))];
      // 백업을 뜬 뒤에 가입한 계정은 저장 없이 계정만 남긴다. 저장은 기기가 다시 보낸다
      for (const k of keys) if (!left.has(k.mark) && seal.run(k.pass, k.spare, k.mark).changes === 0) add.run(k.mark, k.name, k.pass, k.spare, k.made);
      db.exec('DELETE FROM sessions');
      newEra(db);
      return (db.prepare('SELECT mark FROM accounts').all() as { mark: string }[]).filter((x) => !known.has(x.mark)).length;
    });
  } finally {
    db.close();
  }
}

const TAILS = ['', '-wal', '-shm'];
/**
 * 백업에서 되돌린다. 서버를 끈 뒤에 부른다. 지금 자료는 지우지 않고 옆에 옮겨 둔다.
 * 되돌리는 것은 저장뿐이다. 뒤에 바꾼 비밀번호와 가입하고 지운 계정은 지금 것을 따르고, 로그인을 모두 풀고, 자료의 이름표를 바꾼다.
 * 옆에서 다 만든 뒤에 바꿔 넣는다. 어디서 끊겨도 지금 자료나 다 만든 자료 가운데 하나가 제자리에 있다.
 * old는 지금 자료에서 읽지 못해 비밀번호가 그날의 것으로 돌아간 계정의 수.
 */
export function restore(home: string, day: string, now = new Date()): { aside: string; old: number } {
  const from = join(dirOf(home), `${day}.db`);
  if (!existsSync(from)) throw new Error(`${day}의 백업이 없습니다. 있는 것: ${backups(home).join(', ')}`);
  if (!sound(from)) throw new Error(`${day}의 백업이 성하지 않습니다`);
  const path = dbPath(home);
  const part = `${path}.part`;
  const clear = (): void => TAILS.forEach((tail) => rmSync(part + tail, { force: true }));
  clear();
  try {
    copyFileSync(from, part);
    const late = lateOf(path);
    const old = carry(part, { ...late, gone: [...new Set([...late.gone, ...readGone(home)])] });
    const aside = join(home, `${ASIDE}${now.toISOString().replace(/[:.]/g, '-')}`);
    mkdirSync(aside, { mode: 0o700 });
    // 딸린 파일이 남아 있으면 새 자료에 섞이므로 먼저 치운다
    for (const tail of TAILS.slice(1)) if (existsSync(path + tail)) renameSync(path + tail, join(aside, `game.db${tail}`));
    if (existsSync(path)) linkSync(path, join(aside, 'game.db'));
    renameSync(part, path);
    return { aside, old };
  } finally {
    clear();
  }
}

/** 자료의 크기와 마지막 백업 */
export const weigh = (home: string): { bytes: number; last: string | undefined } => ({ bytes: existsSync(dbPath(home)) ? statSync(dbPath(home)).size : 0, last: backups(home).at(-1) });
