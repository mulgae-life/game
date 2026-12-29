import { randomBytes } from 'node:crypto';
import { connect } from 'node:net';
import { SAVE_SLOTS, tidyId } from '../src/net';
import type { Config } from './config';
import { dbPath, eraOf, openDb, type Db } from './db';
import { backups, present, restore, weigh } from './keep';
import { Saves } from './saves';

const HELP = `쓰는 법
  stat                       계정과 저장의 수, 크기, 백업
  restore <날짜>             그날의 백업으로 되돌린다. run.sh game을 먼저 끈다
  past <아이디> <칸>         그 칸의 지난 저장을 새것부터 적는다. 칸은 1부터
  back <아이디> <칸> <번호>  지난 저장 하나를 그 칸에 되살린다`;

const listening = (port: number): Promise<boolean> => new Promise((ok) => {
  const s = connect(port, '127.0.0.1');
  s.once('connect', () => (s.destroy(), ok(true)));
  s.once('error', () => ok(false));
});

function find(db: Db, id: string | undefined, slot: string | undefined): { account: number; slot: number } {
  const row = db.prepare('SELECT id FROM accounts WHERE name = ?').get(tidyId(id ?? '')) as { id: number } | undefined;
  const n = Number(slot) - 1;
  if (!row) throw new Error('그런 아이디가 없습니다');
  if (!Number.isInteger(n) || n < 0 || n >= SAVE_SLOTS) throw new Error(`칸은 1부터 ${SAVE_SLOTS}까지입니다`);
  return { account: row.id, slot: n };
}

/** 서버를 돌보는 사람이 손으로 부르는 일 */
export async function tool(config: Config, [what, ...rest]: string[]): Promise<string> {
  if (what === 'restore') {
    if (await listening(config.port)) throw new Error('서버가 켜져 있습니다. 먼저 끕니다');
    const { aside, old } = restore(config.home, rest[0] ?? '');
    return `되돌렸습니다. 그 앞의 자료는 ${aside}에 있습니다${old === 0 ? '' : `\n그 자료에서 읽지 못한 계정 ${old}개는 비밀번호와 되찾기 글도 그날의 것으로 돌아갔습니다. 그 뒤에 바꾼 사람에게 알립니다`}`;
  }
  if (!['stat', 'past', 'back'].includes(what ?? '')) return HELP;
  present(config.home);
  const db = openDb(dbPath(config.home));
  try {
    if (what === 'stat') {
      const count = (sql: string): number => Object.values(db.prepare(sql).get()!)[0] as number;
      const { bytes } = weigh(config.home);
      return [`계정 ${count('SELECT count(*) FROM accounts')}, 로그인 ${count('SELECT count(*) FROM sessions')}, 저장 ${count('SELECT count(*) FROM saves WHERE text IS NOT NULL')}, 지난 저장 ${count('SELECT count(*) FROM past')}`, `자료 ${(bytes / 1024 ** 2).toFixed(1)}MB`, `백업 ${backups(config.home).join(', ') || '없음'}`].join('\n');
    }
    const at = find(db, rest[0], rest[1]);
    const saves = new Saves(db);
    const list = saves.past(at.account, at.slot);
    if (what === 'past') return list.map((x) => `${x.n}  ${new Date(x.at).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' })}  ${x.text.length}자`).join('\n') || '지난 저장이 없습니다';
    const pick = list.find((x) => x.n === Number(rest[2]));
    if (!pick) throw new Error('그런 번호가 없습니다. past로 먼저 봅니다');
    const now = saves.shelf(at.account).saves.find((x) => x.slot === at.slot);
    saves.put(at.account, { slot: at.slot, era: eraOf(db), after: [now?.id ?? ''], id: randomBytes(9).toString('base64url'), text: pick.text });
    return '되살렸습니다. 기기에서 첫 화면을 다시 열면 받습니다';
  } finally {
    db.close();
  }
}
