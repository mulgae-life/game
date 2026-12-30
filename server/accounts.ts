import { createHash, randomBytes, randomInt, scrypt, timingSafeEqual } from 'node:crypto';
import { idProblem, passProblem, tidyId, tidySpare, type Welcome } from '../src/net';
import { within, type Db } from './db';
import { refuse } from './refuse';

/** 비밀번호를 셈하는 세기. 셈값과 함께 적어 두어, 나중에 세기를 올려도 옛것을 알아본다 */
export interface Cost {
  N: number;
  r: number;
  p: number;
}
/** 한 번에 64MB쯤 쓰고, 이 기계에서 0.4초쯤 걸린다 */
export const COST: Cost = { N: 2 ** 16, r: 8, p: 2 };
/** 한꺼번에 셈하는 수와 기다리는 줄의 길이. 여럿이 한꺼번에 로그인해도 기계가 멈추지 않게 한다 */
const [HANDS, LINE] = [2, 12];

const DAY = 24 * 3600_000;
/** 이만큼 쓰지 않으면 로그인이 풀린다. 쓰고 있어도 LAST가 지나면 다시 로그인한다 */
export const IDLE = 180 * DAY;
export const LAST = 365 * DAY;
/** 한 계정이 로그인해 둘 수 있는 기기 수. 넘으면 가장 오래 안 쓴 것부터 풀린다 */
export const DEVICES = 10;

/** 헷갈리는 글자(I, L, O, U)를 뺀 서른둘 */
const LETTERS = '0123456789ABCDEFGHJKMNPQRSTVWXYZ';
const newSpare = (): string => Array.from({ length: 4 }, () => Array.from({ length: 5 }, () => LETTERS[randomInt(LETTERS.length)]).join('')).join(' ');

/** 로그인 글과 되찾기 글은 이것만 적어 둔다. 세션을 찾는 표이기도 하다 */
export const hashed = (text: string): Buffer => createHash('sha256').update(text).digest();

let working = 0;
const line: (() => void)[] = [];
/** 자리가 나면 셈한다. 다 셈한 사람은 다음 사람에게 자리를 그대로 넘긴다 */
async function stretch(pass: string, salt: Buffer, { N, r, p }: Cost): Promise<Buffer> {
  if (working >= HANDS) {
    if (line.length >= LINE) throw refuse('busy', { after: 5 });
    await new Promise<void>((ok) => line.push(ok));
  } else working += 1;
  try {
    return await new Promise((ok, no) => scrypt(pass, salt, 32, { N, r, p, maxmem: 256 * N * r }, (e, key) => (e ? no(e) : ok(key))));
  } finally {
    const next = line.shift();
    if (next) next();
    else working -= 1;
  }
}

async function seal(pass: string, cost: Cost): Promise<string> {
  const salt = randomBytes(16);
  const key = await stretch(pass, salt, cost);
  return [cost.N, cost.r, cost.p, salt.toString('base64url'), key.toString('base64url')].join('$');
}
async function opens(pass: string, sealed: string): Promise<boolean> {
  const [N, r, p, salt, key] = sealed.split('$') as [string, string, string, string, string];
  const got = await stretch(pass, Buffer.from(salt, 'base64url'), { N: Number(N), r: Number(r), p: Number(p) });
  return timingSafeEqual(got, Buffer.from(key, 'base64url'));
}

interface Row {
  id: number;
  mark: string;
  name: string;
  pass: string;
  spare: Uint8Array;
}

export class Accounts {
  private readonly db: Db;
  private readonly now: () => number;
  private readonly cost: Cost;
  constructor(db: Db, now: () => number = Date.now, cost: Cost = COST) {
    this.db = db;
    this.now = now;
    this.cost = cost;
  }

  private find(id: string): Row | undefined {
    return this.db.prepare('SELECT id, mark, name, pass, spare FROM accounts WHERE name = ?').get(tidyId(id)) as unknown as Row | undefined;
  }

  private open(account: number): string {
    const token = randomBytes(32).toString('base64url');
    const now = this.now();
    this.db.prepare('DELETE FROM sessions WHERE seen < ? OR made < ?').run(now - IDLE, now - LAST);
    this.db.prepare('INSERT INTO sessions(mark, account, made, seen) VALUES (?, ?, ?, ?)').run(hashed(token), account, now, now);
    this.db.prepare('DELETE FROM sessions WHERE account = ? AND mark NOT IN (SELECT mark FROM sessions WHERE account = ? ORDER BY seen DESC, made DESC, mark LIMIT ?)').run(account, account, DEVICES);
    return token;
  }

  /** 비밀번호가 맞는 계정. 셈하는 동안 비밀번호가 바뀌거나 계정이 지워질 수 있으므로, 하려는 일은 then에서 다시 확인한 뒤에 한다 */
  private async proved<T>(id: string, pass: string, then: (row: Row) => T): Promise<T> {
    const row = this.find(id);
    if (!row || !(await opens(pass, row.pass))) throw refuse('wrong');
    return within(this.db, () => {
      const now = this.find(id);
      if (now?.id !== row.id || now.pass !== row.pass) throw refuse('wrong');
      return then(row);
    });
  }

  /** 비밀번호와 되찾기 글을 새로 정하고, 다른 기기의 로그인을 모두 푼다 */
  private renew(row: Row, sealed: string): Welcome {
    const spare = newSpare();
    this.db.prepare('UPDATE accounts SET pass = ?, spare = ? WHERE id = ?').run(sealed, hashed(tidySpare(spare)), row.id);
    this.db.prepare('DELETE FROM sessions WHERE account = ?').run(row.id);
    return { id: row.name, mark: row.mark, token: this.open(row.id), spare };
  }

  async join(id: string, pass: string): Promise<Welcome> {
    if (idProblem(id) || passProblem(id, pass)) throw refuse('bad');
    if (this.find(id)) throw refuse('taken');
    const [sealed, spare, mark] = [await seal(pass, this.cost), newSpare(), randomBytes(9).toString('base64url')];
    return within(this.db, () => {
      // 셈하는 동안 같은 아이디를 다른 사람이 가져갔을 수 있다
      if (this.find(id)) throw refuse('taken');
      const { lastInsertRowid } = this.db.prepare('INSERT INTO accounts(mark, name, pass, spare, made) VALUES (?, ?, ?, ?, ?)').run(mark, tidyId(id), sealed, hashed(tidySpare(spare)), this.now());
      return { id: tidyId(id), mark, token: this.open(Number(lastInsertRowid)), spare };
    });
  }

  login(id: string, pass: string): Promise<Welcome> {
    return this.proved(id, pass, (row) => ({ id: row.name, mark: row.mark, token: this.open(row.id) }));
  }

  /** 되찾기 글로 비밀번호를 새로 정한다. 글은 한 번만 쓴다 */
  async regain(id: string, spare: string, pass: string): Promise<Welcome> {
    if (passProblem(id, pass)) throw refuse('bad');
    const fits = (row: Row | undefined): row is Row => row !== undefined && timingSafeEqual(hashed(tidySpare(spare)), row.spare);
    if (!fits(this.find(id))) throw refuse('wrong');
    const sealed = await seal(pass, this.cost);
    return within(this.db, () => {
      const row = this.find(id);
      if (!fits(row)) throw refuse('wrong');
      return this.renew(row, sealed);
    });
  }

  /** 지금 비밀번호를 다시 받아 바꾼다. 같은 비밀번호로 바꾸면 되찾기 글만 새로 받는다 */
  async change(account: number, pass: string, next: string): Promise<Welcome> {
    const id = this.nameOf(account);
    if (passProblem(id, next)) throw refuse('bad');
    const was = await this.proved(id, pass, (row) => row.pass);
    const sealed = await seal(next, this.cost);
    return within(this.db, () => {
      const row = this.find(id);
      // 새것을 셈하는 동안 되찾기나 다른 기기가 먼저 바꿨으면 그것을 덮지 않는다
      if (row?.id !== account || row.pass !== was) throw refuse('wrong');
      return this.renew(row, sealed);
    });
  }

  /** 이 세션의 계정 번호. 끝난 세션이면 거절한다 */
  who(token: string): number {
    const now = this.now();
    const s = this.db.prepare('SELECT account FROM sessions WHERE mark = ? AND seen >= ? AND made >= ?').get(hashed(token), now - IDLE, now - LAST) as { account: number } | undefined;
    if (!s) throw refuse('login');
    return s.account;
  }
  /** 쓴 때를 하루에 한 번만 고쳐 적는다 */
  touch(token: string): void {
    this.db.prepare('UPDATE sessions SET seen = ? WHERE mark = ? AND seen < ?').run(this.now(), hashed(token), this.now() - DAY);
  }
  logout(token: string): void {
    this.db.prepare('DELETE FROM sessions WHERE mark = ?').run(hashed(token));
  }
  nameOf(account: number): string {
    return (this.db.prepare('SELECT name FROM accounts WHERE id = ?').get(account) as { name: string }).name;
  }

  /** 계정과 저장을 모두 지운다. 비밀번호를 다시 받는다. 백업에서 되돌릴 때 다시 지우도록 표를 남긴다 */
  leave(account: number, pass: string): Promise<void> {
    return this.proved(this.nameOf(account), pass, (row) => {
      this.db.prepare('DELETE FROM accounts WHERE id = ?').run(row.id);
      this.db.prepare('INSERT INTO gone(mark) VALUES (?)').run(row.mark);
    });
  }
}
