import { appendFileSync, existsSync, renameSync, statSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { Accounts } from './accounts';
import { readConfig, type Config } from './config';
import { dbPath, openDb, sizeOf, TooNew } from './db';
import { serve } from './http';
import { daily, noteGone, present } from './keep';
import { Saves } from './saves';
import { tool } from './tool';

const HOUR = 3600_000;
/** 기록이 이만큼(바이트) 쌓이면 앞의 것을 버리고 새로 적는다 */
const LOG_MAX = 1024 ** 2;
/** 다시 켜도 나아지지 않는 잘못. run.sh가 이 값을 보면 되살리지 않는다 */
const HOPELESS = 78;
/** 끄라는 말을 듣고 하던 답을 마칠 때까지 기다리는 시간(ms) */
const LAST_WORDS = 10_000;

const wordsOf = (e: unknown): string => (e instanceof Error ? e.message : String(e));

function logger(home: string): (line: string) => void {
  const path = join(home, 'log.txt');
  return (line) => {
    const full = `${new Date().toISOString()} ${line}`;
    console.log(full);
    try {
      if (existsSync(path) && statSync(path).size > LOG_MAX) renameSync(path, join(home, 'log.old.txt'));
      appendFileSync(path, `${full}\n`);
    } catch (e) {
      // 디스크가 꽉 차 적지 못해도 저장을 읽어 주는 일은 이어 간다
      console.error(`기록하지 못했다. ${wordsOf(e)}`);
    }
  };
}

function run(config: Config): void {
  const { home, port, origins } = config;
  const log = logger(home);
  const db = openDb(dbPath(home));
  /** 못 하면 적어 두고 다음에 다시 한다 */
  const attempt = (what: string, work: () => void): void => {
    try {
      work();
    } catch (e) {
      log(`${what} 못했다. ${wordsOf(e)}`);
    }
  };
  const gone = (): void => attempt('지운 계정을 적어 두지', () => noteGone(db, home));
  /** 거절한 까닭마다의 수. 비밀번호를 찍어 보거나 가입을 막는 일이 있었는지 나중에 안다 */
  const refused = new Map<string, number>();
  const server = serve({ config, db, accounts: new Accounts(db), saves: new Saves(db), log, gone, refused: (what) => void refused.set(what, (refused.get(what) ?? 0) + 1) });

  const tick = (): void => {
    gone();
    if (refused.size > 0) log(`거절 ${[...refused].map(([what, n]) => `${what} ${n}`).join(', ')}`);
    refused.clear();
    const size = sizeOf(db);
    if (size > config.room) log(`자료가 한도를 넘었다. ${Math.round(size / 1024 ** 2)}MB`);
    void daily(db, home).then((done) => done && log('백업을 떴다'), (e: unknown) => log(`백업을 뜨지 못했다. ${wordsOf(e)}`));
  };
  const timer = setInterval(tick, HOUR);
  server.listen(port, '127.0.0.1', () => {
    attempt('번호를 적지', () => writeFileSync(join(home, 'pid'), String(process.pid)));
    log(`127.0.0.1:${port}에서 받는다. 출처 ${origins.join(', ')}`);
    tick();
  });

  let stopping = false;
  const stop = (): void => {
    if (stopping) return;
    stopping = true;
    clearInterval(timer);
    // 받던 것은 마치고 닫는다
    server.close(() => {
      db.close();
      log('껐다');
      process.exit(0);
    });
    server.closeIdleConnections();
    setTimeout(() => server.closeAllConnections(), LAST_WORDS).unref();
  };
  process.on('SIGTERM', stop);
  process.on('SIGINT', stop);
}

// 저장본과 비밀번호의 셈값을 이 기계의 다른 사용자가 읽지 못하게 한다
process.umask(0o077);
let running = false;
try {
  const config = readConfig(process.env);
  const args = process.argv.slice(2);
  if (args.length > 0) console.log(await tool(config, args));
  else {
    present(config.home);
    running = true;
    run(config);
  }
} catch (e) {
  console.error(wordsOf(e));
  // 켜다가 난 잘못은 디스크가 잠깐 꽉 찬 것일 수 있어 되살리게 둔다
  process.exit(running && !(e instanceof TooNew) ? 1 : HOPELESS);
}
