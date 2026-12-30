import { createServer, type IncomingMessage, type Server, type ServerResponse } from 'node:http';
import { isIP } from 'node:net';
import { SAVE_MAX, tidyId, type Refusal, type Why } from '../src/net';
import { hashed, type Accounts } from './accounts';
import type { Config } from './config';
import { sizeOf, type Db } from './db';
import { Limiter } from './limit';
import { Refused, refuse } from './refuse';
import { readPut, type Saves } from './saves';

const CODE: Record<Why, number> = { bad: 400, login: 401, wrong: 403, none: 404, taken: 409, stale: 409, many: 429, broken: 500, busy: 503, full: 507 };
/** 저장본 둘과 그 둘레의 글이 들어갈 만큼 */
const BODY_MAX = 2 * SAVE_MAX + 4096;
const [SECOND, MINUTE] = [1000, 60_000];
/** 한 곳에서 한꺼번에 받아 주는 수 */
const AT_ONCE = 12;
/** SQLite가 디스크에 쓸 자리가 없을 때 내는 번호 */
const DISK_FULL = 13;

type Body = Record<string, unknown>;
interface Call {
  body: Body;
  /** 부른 쪽의 주소 */
  from: string;
}

export interface Parts {
  config: Config;
  db: Db;
  accounts: Accounts;
  saves: Saves;
  log(line: string): void;
  /** 계정을 지웠다. 표를 자료 밖에도 적어 둔다 */
  gone(): void;
  /** 거절했다. 부른 말과 까닭만 넘긴다 */
  refused(what: string): void;
}

function text(body: Body, key: string): string {
  const x = body[key];
  if (typeof x !== 'string' || x.length > 200) throw refuse('bad');
  return x;
}

async function bodyOf(req: IncomingMessage): Promise<Body> {
  if (Number(req.headers['content-length'] ?? 0) > BODY_MAX) throw refuse('bad');
  const parts: Buffer[] = [];
  let size = 0;
  for await (const part of req as AsyncIterable<Buffer>) {
    size += part.length;
    if (size > BODY_MAX) throw refuse('bad');
    parts.push(part);
  }
  try {
    const x = JSON.parse(Buffer.concat(parts).toString('utf8')) as unknown;
    if (typeof x === 'object' && x !== null && !Array.isArray(x)) return x as Body;
  } catch (e) {
    if (!(e instanceof SyntaxError)) throw e;
  }
  throw refuse('bad');
}

/** 부른 쪽의 주소. 맨 뒤의 것만 바깥 통로가 적은 것이다. IPv6는 한 집이 여럿을 가지므로 앞의 56비트로 묶는다 */
export function fromOf(forwarded: string | undefined): string {
  const ip = (forwarded ?? '').split(',').at(-1)!.trim().replace(/^::ffff:(?=\d+\.)/i, '');
  if (isIP(ip) === 4) return ip;
  if (isIP(ip) === 0) return 'near';
  const [head = '', tail] = ip.toLowerCase().split('::');
  const front = head.split(':').filter(Boolean);
  const back = tail === undefined ? [] : tail.split(':').filter(Boolean);
  return [...front, ...Array<string>(tail === undefined ? 0 : Math.max(0, 8 - front.length - back.length)).fill('0'), ...back].slice(0, 4).map((x) => x.padStart(4, '0')).join(':').slice(0, -2);
}

/** 여러 집에 나눠 주는 넓은 묶음. IPv6는 48비트를 통째로 받는 사람도 있어 따로 넉넉하게 한 번 더 센다 */
const wide = (from: string): string => (from.includes(':') ? from.slice(0, -3) : from);

function spend(l: Limiter, key: string): void {
  const wait = l.wait(key);
  if (wait > 0) throw refuse('many', { after: Math.ceil(wait / SECOND) });
  l.take(key);
}

/** 부르는 말마다 하는 일 */
function calls({ config, db, accounts, saves, gone }: Parts): Record<string, (c: Call) => unknown> {
  const quota = {
    join: new Limiter({ max: 8, refill: 20 * MINUTE }),
    joinWide: new Limiter({ max: 24, refill: 10 * MINUTE }),
    joinAll: new Limiter({ max: 100, refill: 15 * MINUTE }),
    /** 비밀번호를 셈하는 일. 셈이 무거워 맞았는지와 상관없이 센다 */
    prove: new Limiter({ max: 20, refill: 20 * SECOND }),
    proveWide: new Limiter({ max: 60, refill: 5 * SECOND }),
    /** 틀린 횟수. 한 곳에서 한 아이디를, 여러 곳에서 한 아이디를 */
    missHere: new Limiter({ max: 8, refill: MINUTE }),
    missAll: new Limiter({ max: 100, refill: 20 * SECOND }),
    put: new Limiter({ max: 40, refill: 3 * SECOND }),
  };
  const prove = (from: string): void => {
    spend(quota.prove, from);
    spend(quota.proveWide, wide(from));
  };
  /**
   * 한꺼번에 여럿을 보내도 한도를 넘지 못하게 먼저 세고, 틀린 것이 아니면 돌려준다.
   * whose는 아이디나 계정 번호다. 남이 아이디로 틀려 놓은 것이 들어와 있는 주인을 막지 않게 따로 센다.
   */
  const guess = async <T>(c: Call, whose: `id ${string}` | `me ${number}`, work: () => Promise<T>): Promise<T> => {
    prove(c.from);
    const here = `${c.from} ${whose}`;
    spend(quota.missHere, here);
    spend(quota.missAll, whose);
    let missed = false;
    try {
      return await work();
    } catch (e) {
      missed = e instanceof Refused && e.say.why === 'wrong';
      throw e;
    } finally {
      if (!missed) {
        quota.missHere.give(here);
        quota.missAll.give(whose);
      }
    }
  };
  /** 세션의 계정 번호 */
  const mine = ({ body }: Call): number => {
    const token = text(body, 'token');
    const me = accounts.who(token);
    accounts.touch(token);
    return me;
  };
  return {
    join: async (c) => {
      const [id, pass] = [text(c.body, 'id'), text(c.body, 'pass')];
      if (sizeOf(db) > config.room) throw refuse('full');
      spend(quota.join, c.from);
      spend(quota.joinWide, wide(c.from));
      spend(quota.joinAll, 'all');
      try {
        return await accounts.join(id, pass);
      } catch (e) {
        // 만들지 못한 것까지 세면 틀린 요청 몇 번으로 모두의 가입을 막을 수 있다
        quota.joinAll.give('all');
        throw e;
      }
    },
    login: (c) => {
      const [id, pass] = [tidyId(text(c.body, 'id')), text(c.body, 'pass')];
      return guess(c, `id ${id}`, () => accounts.login(id, pass));
    },
    // 되찾기 글은 찍어서 맞힐 수 없다. 남이 로그인을 막아 두었어도 들어오게 아이디의 한도에는 넣지 않는다
    regain: (c) => {
      const [id, spare, pass] = [text(c.body, 'id'), text(c.body, 'spare'), text(c.body, 'pass')];
      prove(c.from);
      return accounts.regain(id, spare, pass);
    },
    change: (c) => {
      const [me, pass, next] = [mine(c), text(c.body, 'pass'), text(c.body, 'next')];
      return guess(c, `me ${me}`, () => accounts.change(me, pass, next));
    },
    logout: ({ body }) => {
      accounts.logout(text(body, 'token'));
      return {};
    },
    leave: async (c) => {
      const [me, pass] = [mine(c), text(c.body, 'pass')];
      await guess(c, `me ${me}`, () => accounts.leave(me, pass));
      gone();
      return {};
    },
    saves: (c) => {
      const me = mine(c);
      return { name: accounts.nameOf(me), ...saves.shelf(me, hashed(text(c.body, 'token'))) };
    },
    put: (c) => {
      const me = mine(c);
      spend(quota.put, String(me));
      const [put, size] = [readPut(c.body), sizeOf(db)];
      // 한도의 두 배를 넘으면 고르지 않은 것까지 남기는 저장은 받지 않는다. 보통 저장과 지우기는 받는다
      if (put.aside !== undefined && size > 2 * config.room) throw refuse('full');
      return saves.put(me, put, size > config.room, hashed(text(c.body, 'token')));
    },
  };
}

/** 오류의 이름과 자리만 적는다. 오류의 글에는 받은 것의 조각이 섞이기도 한다 */
function trace(e: unknown): string {
  if (!(e instanceof Error)) return typeof e;
  const where = (e.stack ?? '').split('\n').filter((l) => /^\s+at /.test(l)).slice(0, 6).map((l) => l.trim());
  return [e.name, 'code' in e ? String(e.code) : '', 'errcode' in e ? String(e.errcode) : '', ...where].filter(Boolean).join(' | ');
}

/**
 * 부르는 말은 모두 POST이고 세션도 몸통에 담는다.
 * 머리말을 따로 쓰지 않으면 브라우저가 먼저 물어보는 왕복이 없어, 창을 닫는 순간에도 보낼 수 있다.
 */
export function serve(parts: Parts): Server {
  const table = calls(parts);
  const any = new Limiter({ max: 120, refill: SECOND / 2 });
  const now = new Map<string, number>();
  /** 부른 말. 없는 말이면 undefined */
  const named = (req: IncomingMessage): string | undefined => {
    const name = /^\/v1\/([a-z]+)$/.exec((req.url ?? '').split('?')[0]!)?.[1];
    return req.method === 'POST' && name && Object.hasOwn(table, name) ? name : undefined;
  };

  const answer = (res: ServerResponse, code: number, what: unknown): void => {
    // 답을 기다리지 않고 가 버린 쪽에는 적지 않는다. 끄는 중이면 이어 둔 연결로 더 받지 않게 답하고 끊는다
    if (res.writableEnded || res.destroyed) return;
    res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', vary: 'origin', ...(server.listening ? {} : { connection: 'close' }) });
    res.end(JSON.stringify(what));
  };

  const handle = async (req: IncomingMessage): Promise<unknown> => {
    if (req.method === 'GET' && req.url?.split('?')[0] === '/v1/health') return { ok: true };
    const name = named(req);
    if (!name) throw refuse('none');
    const from = fromOf(req.headers['x-forwarded-for'] as string | undefined);
    const n = now.get(from) ?? 0;
    if (n >= AT_ONCE) throw refuse('many', { after: 1 });
    // 몸통을 읽는 것도 일이므로 읽기 전에 센다
    spend(any, from);
    now.set(from, n + 1);
    try {
      return await table[name]!({ body: await bodyOf(req), from });
    } finally {
      const left = now.get(from)! - 1;
      if (left > 0) now.set(from, left);
      else now.delete(from);
    }
  };

  const server = createServer({ headersTimeout: 10_000, requestTimeout: 10_000, connectionsCheckingInterval: SECOND, keepAliveTimeout: 20_000, maxHeaderSize: 8192 }, (req, res) => {
    const { origin } = req.headers;
    if (origin && !parts.config.origins.includes(origin)) return answer(res, 403, { why: 'none' } satisfies Refusal);
    if (origin) res.setHeader('access-control-allow-origin', origin);
    handle(req).then(
      (what) => answer(res, 200, what),
      (e: unknown) => {
        if (e instanceof Refused) {
          parts.refused(`${named(req) ?? '?'} ${e.say.why}`);
          return answer(res, CODE[e.say.why], e.say);
        }
        // 받는 도중에 끊긴 것은 서버의 잘못이 아니다
        if (req.destroyed && !req.complete) return;
        parts.log(`${req.url?.split('?')[0]} ${trace(e)}`);
        if (e instanceof Error && 'errcode' in e && e.errcode === DISK_FULL) return answer(res, CODE.full, { why: 'full' } satisfies Refusal);
        answer(res, CODE.broken, { why: 'broken' } satisfies Refusal);
      },
    );
  });
  server.maxConnections = 1000;
  return server;
}
