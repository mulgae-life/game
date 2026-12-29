import type { AddressInfo } from 'node:net';
import { Accounts, type Cost } from '../../server/accounts';
import type { Config } from '../../server/config';
import { openDb } from '../../server/db';
import { serve } from '../../server/http';
import { Saves } from '../../server/saves';

/** 규칙만 볼 때 쓰는 가벼운 셈 */
export const LIGHT: Cost = { N: 2 ** 10, r: 8, p: 1 };
export const PASS = 'plum-tree_9';
export const ORIGIN = 'https://game.example';

/** 메모리에 띄운 서버 하나 */
export async function openDesk(more: Partial<Config> = {}) {
  const db = openDb(':memory:');
  const lines: string[] = [];
  /** 지운 계정을 자료 밖에 적으라고 부른 횟수 */
  const gone = { times: 0 };
  const refused: string[] = [];
  const config: Config = { port: 0, home: '', origins: [ORIGIN], room: 1024 ** 3, ...more };
  const accounts = new Accounts(db, Date.now, LIGHT);
  const saves = new Saves(db);
  const server = serve({ config, db, accounts, saves, log: (l) => lines.push(l), gone: () => void (gone.times += 1), refused: (what) => void refused.push(what) });
  await new Promise<void>((ok) => server.listen(0, '127.0.0.1', ok));
  const url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  const call = async (name: string, body: unknown, o: { from?: string; origin?: string; raw?: string } = {}) => {
    const r = await fetch(`${url}/v1/${name}`, { method: 'POST', body: o.raw ?? JSON.stringify(body), headers: { ...(o.origin === undefined ? { origin: ORIGIN } : o.origin ? { origin: o.origin } : {}), ...(o.from ? { 'x-forwarded-for': o.from } : {}) } });
    return { code: r.status, head: r.headers, got: (await r.json()) as Record<string, unknown> };
  };
  return { db, lines, gone, refused, url, server, call, accounts, saves, close: () => new Promise<void>((ok) => (server.close(() => ok()), server.closeAllConnections())) };
}
