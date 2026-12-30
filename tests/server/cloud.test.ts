import { AsyncLocalStorage } from 'node:async_hooks';
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest';
import { Accounts, hashed } from '../../server/accounts';
import { eraOf, newEra, openDb } from '../../server/db';
import { Refused } from '../../server/refuse';
import { readPut, Saves } from '../../server/saves';
import { AccountDesk } from '../../src/app/AccountDesk';
import { hashOf, judge, type Link } from '../../src/app/meet';
import { newRun, type Run } from '../../src/core/run';
import { makeRng, next } from '../../src/core/rng';
import place from '../../src/server.json';
import { LIGHT, PASS } from './desk';

/** 계정 창은 띄우지 않고, 시험이 대신 고르고 적힌 글을 본다 */
const ui = vi.hoisted(() => ({ accountWindow: vi.fn(), sidesWindow: vi.fn(), tellWindow: vi.fn() }));
vi.mock('../../src/ui/accountWindows', () => ui);
vi.mock('../../src/ui/window', () => ({}));

/** 줄에 선 일이 모두 끝날 때까지 기다린다 */
async function flush(...devices: Device[]): Promise<void> {
  for (const d of devices) {
    for (let line; line !== d.cloud['line']; await line) line = d.cloud['line'];
  }
  for (let i = 0; i < 5; i++) await new Promise((ok) => setImmediate(ok));
}

/** 서버 하나와, 끊기거나 답이 사라지거나 늦게 닿는 길 */
class World {
  readonly db = openDb(':memory:');
  readonly accounts = new Accounts(this.db, Date.now, LIGHT);
  readonly saves = new Saves(this.db);
  /** 다음에 부르는 것을 어떻게 할지. ok 그대로, lost 닿지 않음, mute 닿았지만 답이 사라짐, late 나중에 닿음, many 너무 잦아 거절함 */
  fate: () => 'ok' | 'lost' | 'mute' | 'late' | 'many' = () => 'ok';
  last = 'ok';
  late: (() => Promise<void>)[] = [];
  puts = 0;

  private serve(name: string, body: Record<string, unknown>): unknown {
    if (name === 'join') return this.accounts.join(body.id as string, body.pass as string);
    if (name === 'login') return this.accounts.login(body.id as string, body.pass as string);
    if (name === 'logout') return this.accounts.logout(body.token as string), {};
    const me = this.accounts.who(body.token as string);
    if (name === 'leave') return this.accounts.leave(me, body.pass as string).then(() => ({}));
    if (name === 'change') return this.accounts.change(me, body.pass as string, body.next as string);
    if (name === 'saves') return { name: this.accounts.nameOf(me), ...this.saves.shelf(me, hashed(body.token as string)) };
    this.puts += 1;
    return this.saves.put(me, readPut(body), false, hashed(body.token as string));
  }
  private async reply(url: string, init?: RequestInit): Promise<Response> {
    if (url.endsWith('/health')) return Response.json({ ok: true });
    try {
      return Response.json(await this.serve(url.split('/').at(-1)!, JSON.parse(init!.body as string) as Record<string, unknown>));
    } catch (e) {
      if (e instanceof Refused) return Response.json(e.say, { status: 400 });
      throw e;
    }
  }
  readonly fetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const fate = (this.last = this.fate());
    if (fate === 'lost') throw new TypeError('끊김');
    if (fate === 'many') return Response.json({ why: 'many', after: 1 }, { status: 429 });
    if (fate === 'late') {
      this.late.push(async () => void (await this.reply(url, init)));
      throw new DOMException('늦음', 'TimeoutError');
    }
    const r = await this.reply(url, init);
    if (fate === 'mute') throw new TypeError('답이 사라짐');
    return r;
  };
}

type Kit = Pick<typeof import('../../src/app/cloud'), 'Cloud'> & { storage: typeof import('../../src/app/storage') };
/** 기기마다 따로 불러온 게임. 칸의 임자 같은 모듈의 상태가 섞이지 않는다 */
const kits: Record<string, Kit> = {};
/** 지금 어느 기기의 일인지. 기다렸다가 이어지는 일도 제 기기의 저장소를 본다 */
const where = new AsyncLocalStorage<Map<string, string>>();

/** 기기 하나. 저장소가 따로 있고 창을 다시 열 수 있다 */
class Device {
  cloud!: InstanceType<Kit['Cloud']>;
  /** 같은 shelf를 넘기면 한 기기의 다른 창이다 */
  constructor(readonly name: string, readonly shelf = new Map<string, string>()) {
    this.open();
  }
  do<T>(work: (cloud: InstanceType<Kit['Cloud']>, storage: Kit['storage']) => T): T {
    return where.run(this.shelf, () => work(this.cloud, kits[this.name]!.storage));
  }
  open(): void {
    where.run(this.shelf, () => (this.cloud = new kits[this.name]!.Cloud(`${this.name}-${Math.random()}`, 'https://server.example')));
  }
  slot(n: number): Run | null {
    return this.do((_, storage) => storage.loadRun(n));
  }
}

beforeAll(async () => {
  for (const name of ['a', 'b']) {
    vi.resetModules();
    const [{ Cloud }, storage] = await Promise.all([import('../../src/app/cloud'), import('../../src/app/storage')]);
    kits[name] = { Cloud, storage };
  }
}, 60_000);

let world: World;
beforeEach(() => {
  world = new World();
  vi.stubGlobal('fetch', world.fetch);
  const shelf = (): Map<string, string> => where.getStore()!;
  vi.stubGlobal('window', { localStorage: { getItem: (k: string) => shelf().get(k) ?? null, setItem: (k: string, v: string) => void shelf().set(k, v), removeItem: (k: string) => void shelf().delete(k) } });
  vi.spyOn(console, 'warn').mockImplementation(() => undefined);
  // 미뤄 둔 보내기가 시험이 끝난 뒤에 진짜 주소로 나가지 않게 시계를 멈춘다
  vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] });
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const step = (run: Run, mark: string): Run => ({ ...run, flags: [...run.flags, mark] });
const marks = (run: Run | null): string[] => (run?.flags ?? []).filter((f) => f.startsWith('p:'));
const yes = (): boolean => true;

/** 이 기기에서 한 걸음 더 하고 저장한다 */
function play(d: Device, slot: number, mark: string): void {
  d.do((cloud, storage) => {
    storage.saveRun(slot, step(storage.loadRun(slot) ?? newRun('mage', 7), mark));
    cloud.saved(slot);
  });
}
async function sync(d: Device): Promise<string> {
  const got = await d.do((c) => c.meet(yes));
  await flush(d);
  return got;
}
async function pair(): Promise<[Device, Device]> {
  const [a, b] = [new Device('a'), new Device('b')];
  await a.do((c) => c.join('콩이네', PASS));
  await sync(a);
  await b.do((c) => c.login('콩이네', PASS));
  await sync(b);
  return [a, b];
}

describe('두 기기', () => {
  it('받을 때마다 다른 창이 바꿔 놓아도 끝없이 다시 묻지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    let asked = 0;
    const { fetch } = world;
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      const r = await fetch(url, init);
      if (url.endsWith('/saves') && ++asked < 50) a.do((_, s) => a.shelf.set(s.keyFor('link', 0), JSON.stringify({ ...(JSON.parse(a.shelf.get(s.keyFor('link', 0))!) as Link), id: `other-${asked}` })));
      return r;
    });
    expect(await a.do((c) => c.meet(yes))).toBe('missed');
    expect(asked).toBeLessThanOrEqual(3);
    expect(marks(a.slot(0))).toEqual(['p:0']);
  });
  it('번갈아 하면 묻지 않고 이어진다', async () => {
    const [a, b] = await pair();
    for (let i = 0; i < 6; i++) {
      const d = i % 2 ? b : a;
      await sync(d);
      play(d, 0, `p:${i}`);
      await d.do((c) => c.push(0));
      expect(d.do((c) => c.clash(0))).toBeNull();
    }
    await sync(a);
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:1', 'p:2', 'p:3', 'p:4', 'p:5']);
  });
  it('둘 다 했으면 고르게 하고, 고르지 않은 쪽도 서버의 지난 저장에 남는다', async () => {
    for (const side of ['here', 'there'] as const) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await pair();
      play(a, 0, 'p:first');
      await sync(a);
      await sync(b);
      play(a, 0, 'p:a');
      await sync(a);
      play(b, 0, 'p:b');
      expect(await sync(b)).toBe('changed');
      const clash = b.do((c) => c.clash(0))!;
      expect([marks(clash.here), marks(clash.there)]).toEqual([['p:first', 'p:b'], ['p:first', 'p:a']]);
      // 고르기 전에는 어느 쪽도 덮지 않는다
      play(b, 0, 'p:b2');
      await b.do((c) => c.push(0));
      expect(world.saves.shelf(1).saves[0]!.at).toBe(clash.thereAt);
      const past = world.saves.past(1, 0).length;
      expect((await b.do((c) => c.choose(0, side, c.clash(0)!))).ok).toBe(true);
      expect(world.saves.past(1, 0).length).toBe(past + 1);
      expect(marks(b.slot(0))).toEqual(side === 'here' ? ['p:first', 'p:b', 'p:b2'] : ['p:first', 'p:a']);
      await sync(a);
      expect(marks(a.slot(0))).toEqual(marks(b.slot(0)));
      expect([a, b].map((d) => d.do((c) => c.clash(0)))).toEqual([null, null]);
    }
  });
  it('서버에 닿지 않으면 고른 것을 바꾸지 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(a, 0, 'p:a');
    await sync(a);
    play(b, 0, 'p:b');
    await sync(b);
    world.fate = () => 'lost';
    expect(await b.do((c) => c.choose(0, 'there', c.clash(0)!))).toMatchObject({ ok: false, why: 'offline' });
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:b']);
    expect(b.do((c) => c.clash(0))).not.toBeNull();
  });
  it('지운 것은 하지 않던 기기에서도 사라지고, 더 한 기기의 것은 남는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    play(a, 1, 'p:1');
    await sync(a);
    await sync(b);
    play(b, 1, 'p:more');
    for (const slot of [0, 1]) {
      a.do((_, s) => s.clearRun(slot));
      a.do((c) => c.erased(slot));
    }
    await flush(a);
    await sync(b);
    expect([marks(b.slot(0)), marks(b.slot(1))]).toEqual([[], ['p:1', 'p:more']]);
    await sync(a);
    expect([a.slot(0), marks(a.slot(1))]).toEqual([null, ['p:1', 'p:more']]);
  });
  it('저장이 저절로 사라진 것은 지운 것으로 보지 않고 다시 받는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    a.do((_, s) => s.clearRun(0));
    await sync(a);
    expect(marks(a.slot(0))).toEqual(['p:0']);
  });
  it('읽을 수 없는 새 판의 저장은 칸을 잠그고 건드리지 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    const { packText } = await import('../../src/app/transfer');
    const now = world.saves.shelf(1).saves[0]!;
    const future = { ...a.slot(0)!, depth: 9999 };
    world.saves.put(1, { slot: 0, era: eraOf(world.db), after: [now.id], id: 'from-the-future', text: await packText(JSON.stringify(future)) });
    await sync(b);
    expect(b.do((c) => c.locked(0))).toBe(true);
    play(b, 0, 'p:late');
    await b.do((c) => c.push(0));
    await sync(b);
    expect(world.saves.shelf(1).saves[0]!.id).toBe('from-the-future');
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:late']);
  });
  it('자료를 백업에서 되돌려도 기기의 새 진행을 옛것으로 덮지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    const old = world.saves.shelf(1).saves[0]!;
    play(a, 0, 'p:1');
    await sync(a);
    world.db.prepare('UPDATE saves SET id = ?, text = ?').run(old.id, old.text);
    newEra(world.db);
    await sync(a);
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:1']);
    expect(marks(a.do((c) => c.clash(0))!.there)).toEqual(['p:0']);
  });
});

describe('끊기는 길', () => {
  it('받았다는 답이 사라져도 제 저장과 다투지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    world.fate = () => 'mute';
    await a.do((c) => c.push(0));
    play(a, 0, 'p:1');
    world.fate = () => 'ok';
    const stray = vi.fn();
    a.cloud.onStray = stray;
    await a.do((c) => c.push(0));
    expect(stray).not.toHaveBeenCalled();
    a.open();
    await sync(a);
    expect(a.do((c) => c.clash(0))).toBeNull();
    expect(a.do((c) => c.unsent)).toEqual([]);
  });
  it('보내는 사이에 더 한 것을 보냈다고 여기지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    // 부르는 순간에 한 걸음 더 한다
    world.fate = () => {
      world.fate = () => 'ok';
      play(a, 0, 'p:1');
      return 'ok';
    };
    await a.do((c) => c.push(0));
    expect(a.do((c) => c.unsent)).toEqual([0]);
  });
  it('줄이는 사이에 새것이 먼저 나가면 옛것을 그 위에 올리지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    const sending = a.do((c) => c.push(0));
    await Promise.resolve();
    play(a, 0, 'p:1');
    a.do((c) => c.part(0));
    await sending;
    await flush(a);
    const { unpackRun } = await import('../../src/app/transfer');
    expect(marks(await a.do(() => unpackRun(world.saves.shelf(1).saves[0]!.text!)))).toEqual(['p:0', 'p:1']);
  });
  it('한 시간을 끊긴 채로 해도, 이어지면 다투지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    world.fate = () => 'mute';
    await a.do((c) => c.push(0));
    world.fate = () => 'lost';
    for (let i = 1; i < 240; i++) {
      play(a, 0, `p:${i}`);
      await a.do((c) => c.push(0));
    }
    world.fate = () => 'ok';
    await a.do((c) => c.push(0));
    expect(a.do((c) => c.unsent)).toEqual([]);
  });
  it('서버에 닿지 않아도 오류를 던지지 않고 기기의 저장은 그대로다', async () => {
    const [a] = await pair();
    world.fate = () => 'lost';
    play(a, 0, 'p:0');
    a.do((c) => c.part(0));
    expect(await sync(a)).toBe('missed');
    expect(marks(a.slot(0))).toEqual(['p:0']);
    vi.stubGlobal('fetch', async () => new Response('<html>bad gateway</html>', { status: 502 }));
    expect(await a.do((c) => c.login('콩이네', PASS))).toEqual({ ok: false, why: 'offline' });
  });
  it('첫 화면이 비어 있지 않으면 받은 것을 칸에 놓지 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    expect(await b.do((c) => c.meet(() => false))).toBe('missed');
    expect(b.slot(0)).toBeNull();
  });
  it('로그인이 풀려도 칸은 그대로 보이고, 다시 로그인하면 이어서 보낸다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    world.db.exec('DELETE FROM sessions');
    play(a, 0, 'p:1');
    await a.do((c) => c.push(0));
    expect([a.do((c) => c.signed), a.do((c) => c.name)]).toEqual([false, '콩이네']);
    await a.open();
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:1']);
    await a.do((c) => c.login('콩이네', PASS));
    await sync(a);
    expect([a.do((c) => c.unsent), a.do((c) => c.clash(0))]).toEqual([[], null]);
  });
});

/** 하던 칸을 서버와 견주고, 그동안 판에 한 말을 차례대로 돌려준다 */
async function look(d: Device, ready = yes): Promise<string[]> {
  const said: string[] = [];
  expect(await d.do((c) => c.look(0, { ready: () => (said.push('ready'), ready()), halt: (how) => void said.push(how) }))).toBe(true);
  return said;
}

describe('하는 중에', () => {
  it('가려져 있던 동안 다른 기기가 앞서갔으면 받아서 잇는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(b, 0, 'p:1');
    await sync(b);
    expect(await look(a)).toEqual(['ready', 'ahead']);
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:1']);
    expect(a.do((c) => c.unsent)).toEqual([]);
  });
  it('묻는 사이에 이 기기에서 한 것은 버리지 않고 고르게 한다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(b, 0, 'p:b');
    await sync(b);
    const seen = look(a);
    play(a, 0, 'p:late');
    expect(await seen).toEqual(['ready', 'torn']);
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:late']);
    // 창이 닫혀야 적히는 것을 멈추기 직전에 적어도 마찬가지다
    await a.do((c) => c.choose(0, 'there', c.clash(0)!));
    await sync(b);
    play(b, 0, 'p:b2');
    await sync(b);
    expect(await look(a, () => (play(a, 0, 'p:shop'), true))).toEqual(['ready', 'torn']);
    expect(marks(a.slot(0))).toEqual(['p:0', 'p:b', 'p:shop']);
  });
  it('지금 멈출 수 없으면 아무것도 바꾸지 않고, 바뀐 것이 없으면 묻지도 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    expect(await look(a)).toEqual([]);
    await sync(b);
    play(b, 0, 'p:b');
    await sync(b);
    expect(await look(a, () => false)).toEqual(['ready']);
    expect(marks(a.slot(0))).toEqual(['p:0']);
  });
  it('다른 기기에서 지웠으면 지웠다고 알리고, 닿지 않았으면 모른다고 답한다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    b.do((c, s) => (s.clearRun(0), c.erased(0)));
    await flush(b);
    world.fate = () => 'lost';
    expect(await a.do((c) => c.look(0, { ready: yes, halt: () => {} }))).toBe(false);
    world.fate = () => 'ok';
    expect(await look(a)).toEqual(['ready', 'gone']);
    expect(a.slot(0)).toBeNull();
  });
  it('둘 다 했으면 고를 것이 있다고 알린다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(b, 0, 'p:b');
    await sync(b);
    play(a, 0, 'p:a');
    const stray = vi.fn();
    a.cloud.onStray = stray;
    await a.do((c) => c.push(0));
    expect(stray).toHaveBeenCalledWith(0);
    expect(await look(a)).toEqual(['ready', 'torn']);
    expect(a.do((c) => c.clash(0))).not.toBeNull();
  });
  it('자주 저장해도 정한 간격보다 자주 보내지 않는다', async () => {
    const [a] = await pair();
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'Date'] });
    world.puts = 0;
    for (let i = 0; i < 60; i++) {
      play(a, 0, `p:${i}`);
      await a.do(() => vi.advanceTimersByTimeAsync(1000));
      await flush(a);
    }
    expect(world.puts).toBeGreaterThanOrEqual(4);
    expect(world.puts).toBeLessThanOrEqual(5);
  });
});

describe('고르는 창', () => {
  /** 두 기기가 엇갈려 b가 골라야 하는 때 */
  async function torn(): Promise<[Device, Device]> {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(a, 0, 'p:a');
    await sync(a);
    play(b, 0, 'p:b');
    await sync(b);
    return [a, b];
  }
  it('답을 기다리는 사이에 다른 창이 더 한 것은 지우지 않고 다시 고르게 한다', async () => {
    const [, b] = await torn();
    const choosing = b.do((c) => c.choose(0, 'there', c.clash(0)!));
    const { fetch } = world;
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      const r = await fetch(url, init);
      if (url.endsWith('/put')) play(b, 0, 'p:late');
      return r;
    });
    expect(await choosing).toMatchObject({ ok: false, why: 'stale' });
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:b', 'p:late']);
    vi.stubGlobal('fetch', fetch);
    await sync(b);
    const again = b.do((c) => c.clash(0))!;
    expect([marks(again.here), marks(again.there)]).toEqual([['p:0', 'p:b', 'p:late'], ['p:0', 'p:a']]);
  });
  it('이 기기의 것을 고른 답을 기다리는 사이에 다른 창에서 지웠으면, 지운 것이 되살아나지 않는다', async () => {
    const [a, b] = await torn();
    const tab = new Device('b', b.shelf);
    const { fetch } = world;
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      const r = await fetch(url, init);
      if (!url.endsWith('/put')) return r;
      world.fate = () => 'lost';
      vi.stubGlobal('fetch', fetch);
      tab.do((c, s) => (s.clearRun(0), c.erased(0)));
      await flush(tab);
      return r;
    });
    expect((await b.do((c) => c.choose(0, 'here', c.clash(0)!))).ok).toBe(true);
    await flush(b);
    expect([b.slot(0), b.do((c) => c.unsent)]).toEqual([null, [0]]);
    world.fate = () => 'ok';
    await sync(b);
    await sync(a);
    expect([a.slot(0), b.slot(0)]).toEqual([null, null]);
  });
  it('이 기기의 것을 고른 답이 사라져도 고른 것을 기억해, 다시 묻거나 둘로 늘리지 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:a');
    await sync(a);
    const { fetch } = world;
    let release!: () => void;
    const held = new Promise<void>((ok) => (release = ok));
    let first = true;
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      const r = await fetch(url, init);
      if (url.endsWith('/put') && first) {
        first = false;
        await held;
      }
      return r;
    });
    // 먼저 보낸 것은 거절되었는데 그 답이 아직 오지 않았다
    play(b, 0, 'p:b');
    b.do((c) => c.part(0));
    await sync(b);
    const clash = b.do((c) => c.clash(0))!;
    world.fate = () => 'mute';
    expect(await b.do((c) => c.choose(0, 'here', clash))).toMatchObject({ ok: false, why: 'offline' });
    release();
    for (let i = 0; i < 20; i++) await flush(b);
    world.fate = () => 'ok';
    play(b, 0, 'p:more');
    await sync(b);
    expect(b.do((c) => c.clash(0))).toBeNull();
    await sync(a);
    for (const d of [a, b]) expect([0, 1, 2].map((n) => marks(d.slot(n)))).toEqual([['p:b', 'p:more'], [], []]);
  });
  it('고른 답을 기다리는 사이에 지우고 같은 것을 다시 가져왔으면, 새로 가져온 것이 사라지지 않는다', async () => {
    for (const side of ['here', 'there'] as const) {
      for (const heard of ['ok', 'mute'] as const) {
        world = new World();
        vi.stubGlobal('fetch', world.fetch);
        const [a, b] = await torn();
        const kept = b.slot(0)!;
        const tab = new Device('b', b.shelf);
        const { fetch } = world;
        vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
          const r = await fetch(url, init);
          if (!url.endsWith('/put')) return r;
          vi.stubGlobal('fetch', fetch);
          await sync(tab);
          world.fate = () => heard;
          tab.do((c, s) => (s.clearRun(0), c.erased(0)));
          await flush(tab);
          world.fate = () => 'lost';
          vi.setSystemTime(Date.now() + 1000);
          tab.do((c) => (c.place(0, kept), c.saved(0)));
          return r;
        });
        await b.do((c) => c.choose(0, side, c.clash(0)!));
        await flush(b, tab);
        world.fate = () => 'ok';
        for (const d of [b, a, b, a]) await sync(d);
        const all = [a, b].map((d) => [0, 1, 2].flatMap((n) => marks(d.slot(n))));
        expect([side, heard, all[0]!.includes('p:b'), all[1]!.includes('p:b')]).toEqual([side, heard, true, true]);
      }
    }
  });
  it('고른 것을 적어 둘 자리가 없으면 보내지 않고, 자리가 나면 다시 고를 수 있다', async () => {
    const [, b] = await torn();
    const set = b.shelf.set.bind(b.shelf);
    b.shelf.set = (k, v) => {
      if (k.includes(':link:')) throw new DOMException('가득 참', 'QuotaExceededError');
      return set(k, v);
    };
    world.puts = 0;
    expect(await b.do((c) => c.choose(0, 'here', c.clash(0)!))).toMatchObject({ ok: false, why: 'room' });
    expect(world.puts).toBe(0);
    b.shelf.set = set;
    expect((await b.do((c) => c.choose(0, 'here', c.clash(0)!))).ok).toBe(true);
    expect([marks(b.slot(0)), b.do((c) => c.unsent)]).toEqual([['p:0', 'p:b'], []]);
  });
  it('계정의 것을 고른 답이 사라지면, 이 기기의 것으로 덮지 않고 다시 고르게 한다', async () => {
    const [, b] = await torn();
    world.fate = () => 'mute';
    expect(await b.do((c) => c.choose(0, 'there', c.clash(0)!))).toMatchObject({ ok: false, why: 'offline' });
    world.fate = () => 'ok';
    await sync(b);
    const again = b.do((c) => c.clash(0))!;
    expect([marks(again.here), marks(again.there)]).toEqual([['p:0', 'p:b'], ['p:0', 'p:a']]);
  });
  it('보여 준 뒤에 이 기기의 것이 바뀌었으면 그것으로 고르지 않는다', async () => {
    const [, b] = await torn();
    const shown = b.do((c) => c.clash(0))!;
    play(b, 0, 'p:more');
    for (const side of ['here', 'there'] as const) expect(await b.do((c) => c.choose(0, side, shown))).toMatchObject({ ok: false, why: 'stale' });
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:b', 'p:more']);
  });
  it('이 기기에 쓸 자리가 없으면 받았다고 하지 않고, 자리가 나면 다시 고를 수 있다', async () => {
    const [, b] = await torn();
    const set = b.shelf.set.bind(b.shelf);
    b.shelf.set = (k, v) => {
      if (k.includes(':slot:')) throw new DOMException('가득 참', 'QuotaExceededError');
      return set(k, v);
    };
    expect(await b.do((c) => c.choose(0, 'there', c.clash(0)!))).toMatchObject({ ok: false, why: 'room' });
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:b']);
    b.shelf.set = set;
    expect((await b.do((c) => c.choose(0, 'there', c.clash(0)!))).ok).toBe(true);
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:a']);
    expect(b.do((c) => c.unsent)).toEqual([]);
  });
});

describe('한 기기의 창 둘', () => {
  async function windows(): Promise<[Device, Device]> {
    const a = new Device('a');
    await a.do((c) => c.join('콩이네', PASS));
    await sync(a);
    play(a, 0, 'p:0');
    await sync(a);
    return [a, new Device('b', a.shelf)];
  }
  const slots = (d: Device): string[] => [...d.shelf.keys()].filter((k) => k.includes('slot'));

  it('다른 창에서 로그아웃한 뒤에 온 답으로 캐릭터를 되살리지 않는다', async () => {
    const [a, other] = await windows();
    const meeting = a.do((c) => c.meet(yes));
    other.do((c) => c.logout());
    expect(await meeting).toBe('missed');
    await flush(a, other);
    expect(slots(a)).toEqual([]);
    expect(a.do((c) => [c.follow(), c.name, c.follow()])).toEqual([true, null, false]);
    play(a, 0, 'p:guest');
    expect(slots(a)).toEqual(['last-night:slot:0']);
  });
  it('옛 로그인이 거절되어도 다른 창에서 새로 한 로그인을 지우지 않고 그것을 쓴다', async () => {
    const [a, other] = await windows();
    expect((await a.do((c) => c.change(PASS, 'new-Plum_77'))).ok).toBe(true);
    play(other, 0, 'p:other');
    await other.do((c) => c.push(0));
    expect([other.do((c) => c.signed), other.do((c) => c.unsent)]).toEqual([true, []]);
    await a.open();
    expect(a.do((c) => c.signed)).toBe(true);
  });
});

describe('서로 다른 캐릭터가 한 칸에 있으면', () => {
  it('한 번도 보낸 적이 없는 쪽을 빈 칸으로 옮겨 둘 다 남긴다', async () => {
    const [a, b] = await pair();
    // 닿지 않는 동안 두 기기가 저마다 첫 칸에 새로 만들었다
    play(a, 0, 'p:a');
    play(b, 0, 'p:b');
    b.do((_, s) => s.markRecent(0));
    await sync(a);
    expect(await sync(b)).toBe('changed');
    expect([0, 1, 2].map((n) => marks(b.slot(n)))).toEqual([['p:a'], ['p:b'], []]);
    expect(b.do((c, s) => [c.clash(0), s.slotToResume(s.loadRuns())])).toEqual([null, 1]);
    await sync(a);
    expect([0, 1, 2].map((n) => marks(a.slot(n)))).toEqual([['p:a'], ['p:b'], []]);
  });
  it('끊긴 채 보내 보기만 한 것도 서로 다른 캐릭터면 둘 다 남긴다', async () => {
    const [a, b] = await pair();
    const make = (d: Device, name: string, mark: string): void => {
      d.do((cloud, storage) => {
        storage.saveRun(0, step(newRun('mage', 7, name), mark));
        cloud.saved(0);
      });
    };
    world.fate = () => 'lost';
    make(a, '콩이', 'p:a');
    make(b, '팥이', 'p:b');
    await a.do((c) => c.push(0));
    await b.do((c) => c.push(0));
    world.fate = () => 'ok';
    await sync(a);
    await sync(b);
    await sync(a);
    for (const d of [a, b]) expect([0, 1, 2].map((n) => marks(d.slot(n)))).toEqual([['p:a'], ['p:b'], []]);
  });
  it('답만 잃은 첫 저장을 다른 기기가 이어 갔으면, 같은 캐릭터라 고르게 한다', async () => {
    const [a, b] = await pair();
    world.fate = () => 'mute';
    play(a, 0, 'p:a');
    await a.do((c) => c.push(0));
    world.fate = () => 'ok';
    await sync(b);
    play(b, 0, 'p:b');
    await sync(b);
    play(a, 0, 'p:more');
    await sync(a);
    expect(a.do((c) => c.clash(0))).not.toBeNull();
    expect([0, 1, 2].map((n) => marks(a.slot(n)))).toEqual([['p:a', 'p:more'], [], []]);
  });
  it('답을 잃은 저장을 다시 보냈다가 거절되어도, 앞의 것이 닿았을 수 있음을 잊지 않는다', async () => {
    for (const why of ['many', 'stale', 'login'] as const) {
      const [a, b] = await pair();
      world.fate = () => 'mute';
      play(a, 0, 'p:a');
      await a.do((c) => c.push(0));
      world.fate = () => 'ok';
      if (why === 'stale') {
        await sync(b);
        play(b, 0, 'p:b');
        await sync(b);
      } else if (why === 'login') await b.do((c) => c.change(PASS, PASS));
      else world.fate = () => 'many';
      a.do((c) => c.part(0));
      await flush(a);
      for (let i = 0; i < 50; i++) await new Promise((ok) => setImmediate(ok));
      world.fate = () => 'ok';
      if (why === 'login') await a.do((c) => c.login('콩이네', PASS));
      if (why !== 'stale') play(a, 0, 'p:more');
      await sync(a);
      const kept = [0, 1, 2].map((n) => marks(a.slot(n)));
      expect([why, a.do((c) => c.clash(0)), kept]).toEqual([why, null, [why === 'stale' ? ['p:a', 'p:b'] : ['p:a', 'p:more'], [], []]]);
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
    }
  });
  it('옮길 빈 칸이 없으면 고르게 한다', async () => {
    const [a, b] = await pair();
    for (const n of [0, 1, 2]) play(a, n, `p:a${n}`);
    play(b, 0, 'p:b');
    await sync(a);
    await sync(b);
    expect(b.do((c) => c.clash(0))).not.toBeNull();
    expect(marks(b.slot(0))).toEqual(['p:b']);
  });
});

describe('계정 창의 차례', () => {
  type Send = (side: 'here' | 'there') => Promise<string | null>;
  const named = (d: Device, slot: number, name: string): void => d.do((c) => (c.place(slot, newRun('mage', 7, name)), c.saved(slot)));
  const names = (d: Device): (string | undefined)[] => [0, 1, 2].map((n) => d.slot(n)?.party[0]!.name);
  const desk = (d: Device): AccountDesk => new AccountDesk(d.cloud, { redraw: () => d.do((c) => c.meet(yes)), wait: () => undefined });
  /** b의 세 칸이 찬 계정. a는 아직 로그인하지 않았다 */
  async function full(): Promise<[Device, Device]> {
    const [a, b] = [new Device('a'), new Device('b')];
    await b.do((c) => c.join('콩이네', PASS));
    await sync(b);
    for (const [slot, name] of ['나무', '다람', '라온'].entries()) {
      named(b, slot, name);
      await b.do((c) => c.push(slot));
    }
    return [a, b];
  }
  beforeEach(() => Object.values(ui).forEach((f) => f.mockReset()));

  it('고르는 사이에 이 기기의 것이 빈 칸으로 비켜나면, 고른 쪽이 있는 칸을 잇는다', async () => {
    for (const side of ['here', 'there'] as const) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await full();
      await a.do((c) => c.login('콩이네', PASS));
      named(a, 0, '가람');
      await sync(a);
      b.do((c, s) => (s.clearRun(1), c.erased(1)));
      await flush(b);
      ui.sidesWindow.mockImplementation(async (_: unknown, __: boolean, send: Send) => {
        play(b, 0, 'p:more');
        await b.do((c) => c.push(0));
        return (await a.do(() => send(side))) === null;
      });
      const slot = await a.do(() => desk(a).settle(0));
      expect([side, names(a)[slot!]]).toEqual([side, side === 'here' ? '가람' : '나무']);
    }
  });
  it('고르는 사이에 바뀌었으면 까닭을 알리고 다시 고르게 하고, 새로 받지 못하면 되풀이하지 않는다', async () => {
    for (const reach of [true, false]) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await pair();
      play(a, 0, 'p:0');
      await sync(a);
      await sync(b);
      play(a, 0, 'p:a');
      await sync(a);
      play(b, 0, 'p:b');
      await sync(b);
      const opened: boolean[] = [];
      ui.sidesWindow.mockImplementation(async (_: unknown, again: boolean, send: Send) => {
        opened.push(again);
        if (opened.length === 1) {
          play(a, 0, 'p:more');
          await a.do((c) => c.push(0));
        }
        const no = await b.do(() => send('here'));
        if (!reach) world.fate = () => 'lost';
        return no === null;
      });
      const slot = await b.do(() => desk(b).settle(0));
      expect([reach, slot, opened, ui.tellWindow.mock.calls.length]).toEqual(reach ? [true, 0, [false, true], 0] : [false, null, [false], 1]);
      expect(marks(b.slot(0))).toEqual(['p:0', 'p:b']);
    }
  });
  it('계정의 것을 고르는 사이에 다른 기기가 지웠으면, 고르지 않은 이 기기의 것을 말없이 열지 않는다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(a, 0, 'p:a');
    await sync(a);
    play(b, 0, 'p:b');
    await sync(b);
    ui.sidesWindow.mockImplementation(async (_: unknown, __: boolean, send: Send) => {
      a.do((c, s) => (s.clearRun(0), c.erased(0)));
      await flush(a);
      return (await b.do(() => send('there'))) === null;
    });
    expect(await b.do(() => desk(b).settle(0))).toBeNull();
    expect(ui.tellWindow.mock.lastCall![1]).toContain('사라졌다');
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:b']);
  });
  it('어느 칸이 비었는지 모르면, 로그인하지 않고 하던 캐릭터를 옮기지 않는다', async () => {
    const [a] = await full();
    a.do((_, s) => s.saveRun(0, newRun('mage', 7, '가람')));
    await a.do((c) => c.login('콩이네', PASS));
    ui.accountWindow.mockResolvedValue('move');
    world.fate = () => 'lost';
    await a.do(() => desk(a).open());
    expect(ui.tellWindow.mock.lastCall![1]).toContain('확인하지 못해');
    expect(a.do((c) => c.guests().length)).toBe(1);
    world.fate = () => 'ok';
    await a.do(() => desk(a).open());
    expect(ui.tellWindow.mock.lastCall![1]).toContain('계정에 빈 자리가 모자라 가람은');
    expect([a.do((c) => c.guests().length), names(a)]).toEqual([1, ['나무', '다람', '라온']]);
  });
  it('기기에 적을 자리가 없어 옮기지 못한 것을 계정의 자리 탓으로 알리지 않는다', async () => {
    const a = new Device('a');
    a.do((_, s) => s.saveRun(0, newRun('mage', 7, '가람')));
    await a.do((c) => c.join('콩이네', PASS));
    await sync(a);
    const set = a.shelf.set.bind(a.shelf);
    a.shelf.set = (k, v) => {
      if (k.includes(':slot:')) throw new DOMException('가득 참', 'QuotaExceededError');
      return set(k, v);
    };
    ui.accountWindow.mockResolvedValue('move');
    await a.do(() => desk(a).open());
    expect(ui.tellWindow.mock.lastCall![1]).toContain('이 브라우저에 저장할 자리가 없어 가람은');
  });
});

describe('한 기기의 창 둘', () => {
  it('옮길지 묻는 사이에 다른 창이 나갔으면, 하던 캐릭터를 나간 계정으로 옮기지 않는다', async () => {
    for (const how of ['logout', 'leave'] as const) {
      const a = new Device('a');
      play(a, 0, 'p:guest');
      await a.do((c) => c.join('콩이네', PASS));
      await sync(a);
      const other = new Device('a', a.shelf);
      await other.do((c) => (how === 'leave' ? c.leave(PASS) : Promise.resolve(c.logout())));
      expect(a.do((c) => c.adopt())).toBeNull();
      a.do((c) => c.follow());
      expect(marks(a.slot(0))).toEqual(['p:guest']);
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
    }
  });
  it('하는 중에 풀린 로그인은, 다른 창에서 같은 계정으로 다시 하면 이어 쓴다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:1');
    await a.do((c) => c.push(0));
    await b.do((c) => c.change(PASS, PASS));
    play(a, 0, 'p:2');
    await a.do((c) => c.push(0));
    expect(a.do((c) => c.signed)).toBe(false);
    const other = new Device('a', a.shelf);
    await other.do((c) => c.login('콩이네', PASS));
    a.do((c) => c.renew());
    play(a, 0, 'p:3');
    await a.do((c) => c.push(0));
    expect([a.do((c) => c.signed), a.do((c) => c.unsent)]).toEqual([true, []]);
    // 다른 계정으로 바뀐 것은 하는 중에 따라가지 않는다
    await other.do((c) => c.logout());
    await other.do((c) => c.join('팥이네', PASS));
    a.do((c) => c.renew());
    expect(a.do((c) => c.name)).toBe('콩이네');
  });
});

describe('창을 닫으며 보내 답을 듣지 못한 저장', () => {
  /** 두 기기가 같은 데까지 한 뒤, a가 더 하고 창을 닫았다. 저장은 닿았지만 답을 들을 화면이 없다 */
  async function closed(): Promise<[Device, Device]> {
    const [a, b] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    await sync(b);
    play(a, 0, 'p:1');
    world.fate = () => 'mute';
    a.do((c) => c.part(0));
    await flush(a);
    world.fate = () => 'ok';
    a.open();
    await sync(b);
    expect(marks(b.slot(0))).toEqual(['p:0', 'p:1']);
    return [a, b];
  }
  it('그 뒤로 다른 기기에서만 했으면, 돌아왔을 때 묻지 않고 이어 받는다', async () => {
    const [a, b] = await closed();
    for (const mark of ['p:2', 'p:3', 'p:4']) {
      play(b, 0, mark);
      await sync(b);
    }
    expect(await sync(a)).toBe('changed');
    expect([a.do((c) => c.clash(0)), marks(a.slot(0))]).toEqual([null, ['p:0', 'p:1', 'p:2', 'p:3', 'p:4']]);
  });
  it('다른 기기에서 지웠으면 되살리지 않는다', async () => {
    const [a, b] = await closed();
    b.do((c, s) => (s.clearRun(0), c.erased(0)));
    await sync(b);
    for (const d of [a, b]) await sync(d);
    expect([a.slot(0), b.slot(0)]).toEqual([null, null]);
  });
  it('돌아와서 끊긴 채 더 했으면 고르게 한다', async () => {
    const [a, b] = await closed();
    play(b, 0, 'p:b');
    await sync(b);
    play(a, 0, 'p:a');
    await sync(a);
    const clash = a.do((c) => c.clash(0))!;
    expect([marks(clash.here), marks(clash.there)]).toEqual([['p:0', 'p:1', 'p:a'], ['p:0', 'p:1', 'p:b']]);
  });
  it('끊긴 채 화면을 수없이 가려도 닿은 저장을 잊지 않아, 저와 다투거나 지운 것이 되살아나지 않는다', async () => {
    for (const erase of [false, true]) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a] = await closed();
      world.fate = () => 'lost';
      for (let i = 0; i < 50; i++) {
        play(a, 0, `p:more${i}`);
        a.do((c) => c.part(0));
        await flush(a);
      }
      if (erase) a.do((c, s) => (s.clearRun(0), c.erased(0)));
      // 살아 있는지는 답하는데 보낸 것은 또 닿지 않는다
      a.cloud.down = false;
      await a.do((c) => c.push(0));
      await flush(a);
      world.fate = () => 'ok';
      await sync(a);
      expect([erase, a.do((c) => c.clash(0)), a.do((c) => c.unsent), marks(a.slot(0)).length]).toEqual([erase, null, [], erase ? 0 : 52]);
    }
  });
});

describe('지운 자리에 다시 놓은 캐릭터', () => {
  it('지운 뒤에 늦게 닿은 저장이 지운 것을 되살리지 않는다', async () => {
    const [a, b] = await pair();
    world.fate = () => 'late';
    play(b, 0, 'p:old');
    await b.do((c) => c.push(0));
    world.fate = () => 'lost';
    b.do((c, s) => (s.clearRun(0), c.erased(0)));
    await flush(b);
    world.fate = () => 'ok';
    await sync(b);
    for (const go of world.late.splice(0)) await go();
    for (const d of [a, b, a]) await sync(d);
    expect([a.slot(0), b.slot(0), b.do((c) => c.unsent)]).toEqual([null, null, []]);
  });
  /** 두 기기가 slot에 같은 캐릭터를 두고 있다가 a에서 지웠다. b는 그것을 모른 채 끊겨서 저도 지웠다. 옮기기 글은 남겨 두었다 */
  async function dropped(slot: number): Promise<[Device, Device, Run]> {
    const [a, b] = await pair();
    play(a, slot, 'p:old');
    await sync(a);
    await sync(b);
    const kept = b.slot(slot)!;
    const drop = (d: Device): void => d.do((c, s) => (s.clearRun(slot), c.erased(slot)));
    drop(a);
    await sync(a);
    world.fate = () => 'lost';
    drop(b);
    await flush(b);
    return [a, b, kept];
  }
  const three = (d: Device): string[][] => [0, 1, 2].map((n) => marks(d.slot(n)));

  it('비켜난 자리에 옛 삭제 기록이 있어도 사라지지 않는다', async () => {
    const [a, b, kept] = await dropped(1);
    play(a, 0, 'p:new');
    world.fate = () => 'ok';
    await sync(a);
    b.do((c) => (c.place(0, kept), c.saved(0)));
    await sync(b);
    await sync(a);
    for (const d of [a, b]) expect(three(d)).toEqual([['p:new'], ['p:old'], []]);
    expect(b.do((c) => c.unsent)).toEqual([]);
  });
  it('지웠던 것을 옮기기 글로 다시 가져오면, 다른 기기에서 지운 것과 섞여 사라지지 않는다', async () => {
    const [a, b, kept] = await dropped(0);
    b.do((c) => (c.place(0, kept), c.saved(0)));
    expect(b.do((c) => c.unsent)).toEqual([0]);
    world.fate = () => 'ok';
    await sync(b);
    await sync(a);
    for (const d of [a, b]) expect(three(d)).toEqual([['p:old'], [], []]);
  });
  it('로그인하지 않고 하던 것을 그 자리로 옮겨도 사라지지 않는다', async () => {
    const [a, b, kept] = await dropped(0);
    b.shelf.set('last-night:slot:0', JSON.stringify(kept));
    expect(b.do((c) => c.adopt())).toBe(1);
    await flush(b);
    world.fate = () => 'ok';
    await sync(b);
    await sync(a);
    for (const d of [a, b]) expect(three(d)).toEqual([['p:old'], [], []]);
  });
  it('새로 놓기 전에 보낸 것의 답이 늦게 와도, 새로 놓은 것을 이미 보낸 것으로 여기지 않는다', async () => {
    for (const again of [false, true]) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await pair();
      const { fetch } = world;
      let release!: () => void;
      const held = new Promise<void>((ok) => (release = ok));
      let first = true;
      vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
        const r = await fetch(url, init);
        if (url.endsWith('/put') && first) {
          first = false;
          await held;
        }
        return r;
      });
      play(b, 0, 'p:old');
      b.do((c) => c.part(0));
      const kept = b.slot(0)!;
      const drop = (d: Device): void => d.do((c, s) => (s.clearRun(0), c.erased(0)));
      await sync(a);
      drop(a);
      await sync(a);
      world.fate = () => 'lost';
      drop(b);
      await flush(b);
      b.do((c) => (c.place(0, kept), c.saved(0)));
      if (again) b.do((c) => c.part(0));
      release();
      for (let i = 0; i < 20; i++) await flush(b);
      expect(b.do((c) => c.unsent)).toEqual([0]);
      world.fate = () => 'ok';
      await sync(b);
      await sync(a);
      for (const d of [a, b]) expect(three(d)).toEqual([['p:old'], [], []]);
    }
  });
  it('서버에 묻는 사이에 다른 창에서 지우고 다시 가져와도, 답을 못 들은 삭제를 잊지 않는다', async () => {
    const [a, b] = await pair();
    // 서버는 받았지만 이 기기는 답을 듣지 못했다
    world.fate = () => 'mute';
    play(b, 0, 'p:old');
    await b.do((c) => c.push(0));
    world.fate = () => 'ok';
    await sync(a);
    const kept = b.slot(0)!;
    const tab = new Device('b', b.shelf);
    const { fetch } = world;
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      const r = await fetch(url, init);
      if (!url.endsWith('/saves')) return r;
      // 받은 것은 이미 옛것이다
      vi.stubGlobal('fetch', fetch);
      world.fate = () => 'mute';
      tab.do((c, s) => (s.clearRun(0), c.erased(0)));
      await flush(tab);
      world.fate = () => 'ok';
      tab.do((c) => (c.place(0, kept), c.saved(0)));
      return r;
    });
    await sync(b);
    for (const d of [b, a, b]) await sync(d);
    for (const d of [a, b]) expect(three(d)).toEqual([['p:old'], [], []]);
  });
  it('다른 기기에서 지운 것이 아직 닿지 않았는데 같은 글을 다시 놓아도, 늦게 닿은 삭제에 사라지지 않는다', async () => {
    // 한쪽에서 옮기기 글을 뜨고 지웠는데, 끊겨 있어 서버에는 아직 그대로다
    for (const known of [false, true]) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await pair();
      // known면 다시 놓는 기기가 그 저장을 보냈던 기기다
      world.fate = () => (known ? 'mute' : 'ok');
      play(known ? b : a, 0, 'p:old');
      await (known ? b : a).do((c) => c.push(0));
      world.fate = () => 'ok';
      if (known) await sync(a);
      const kept = a.slot(0)!;
      const drop = (d: Device): void => d.do((c, s) => (s.clearRun(0), c.erased(0)));
      world.fate = () => 'lost';
      drop(a);
      await flush(a);
      if (known) drop(b);
      await flush(b);
      b.do((c) => (c.place(0, kept), c.saved(0)));
      world.fate = () => 'ok';
      for (const d of [b, a, b]) await sync(d);
      expect([known, ...[a, b].map(three)]).toEqual([known, [['p:old'], [], []], [['p:old'], [], []]]);
    }
  });
  it('두 기기에 같은 글을 놓고 한쪽의 보내기가 거절되어도, 둘로 늘리거나 하지 않은 쪽에 묻지 않는다', async () => {
    for (const fate of ['many', 'lost'] as const) {
      world = new World();
      vi.stubGlobal('fetch', world.fetch);
      const [a, b] = await pair();
      const run = step(newRun('mage', 7), 'p:x');
      for (const d of [a, b]) d.do((c) => (c.place(0, run), c.saved(0)));
      await sync(a);
      let asked = 0;
      world.fate = () => (asked++ === 0 ? 'ok' : fate);
      await sync(b);
      world.fate = () => 'ok';
      play(a, 0, 'p:more');
      for (const d of [a, b, a]) await sync(d);
      expect([fate, ...[a, b].map(three), b.do((c) => c.clash(0))]).toEqual([fate, [['p:x', 'p:more'], [], []], [['p:x', 'p:more'], [], []], null]);
    }
  });
  it('여기서 더 한 것을 다른 기기가 지우고 새로 만들었으면, 보내기가 거절되어도 둘 다 남긴다', async () => {
    const [a, b] = await pair();
    play(a, 0, 'p:x');
    await sync(a);
    await sync(b);
    play(a, 0, 'p:more');
    b.do((c, s) => (s.clearRun(0), c.erased(0)));
    await flush(b);
    let asked = 0;
    world.fate = () => (asked++ === 0 ? 'ok' : 'many');
    await sync(a);
    world.fate = () => 'ok';
    b.do((c) => (c.place(0, step(newRun('rogue', 9, '팥이'), 'p:y')), c.saved(0)));
    for (const d of [b, a, b]) await sync(d);
    for (const d of [a, b]) expect(three(d)).toEqual([['p:y'], ['p:x', 'p:more'], []]);
  });
  it('답을 듣지 못한 삭제가 늦게 닿는 중이면, 다시 놓은 것을 다 보냈다고 여기지 않는다', async () => {
    const [a] = await pair();
    world.fate = () => 'mute';
    play(a, 0, 'p:old');
    await a.do((c) => c.push(0));
    const kept = a.slot(0)!;
    world.fate = () => 'late';
    a.cloud.down = false;
    a.do((c, s) => (s.clearRun(0), c.erased(0)));
    await flush(a);
    a.do((c) => (c.place(0, kept), c.saved(0)));
    world.fate = () => 'ok';
    await sync(a);
    for (const go of world.late.splice(0)) await go();
    a.do((c) => c.logout());
    await flush(a);
    await a.do((c) => c.login('콩이네', PASS));
    await sync(a);
    expect(three(a)).toEqual([['p:old'], [], []]);
  });
  it('적어 둘 자리가 없으면 놓지 않고 원래 자리에 그대로 둔다', async () => {
    const [a, b, kept] = await dropped(1);
    play(a, 0, 'p:new');
    world.fate = () => 'ok';
    await sync(a);
    b.do((c) => (c.place(0, kept), c.saved(0)));
    const set = b.shelf.set.bind(b.shelf);
    b.shelf.set = (k, v) => {
      if (k.includes(':link:1')) throw new DOMException('가득 참', 'QuotaExceededError');
      return set(k, v);
    };
    await sync(b);
    expect(three(b)).toEqual([['p:old'], [], []]);
    b.shelf.set = set;
    await sync(b);
    expect(three(b)).toEqual([['p:new'], ['p:old'], []]);
  });
});

describe('읽지 못해 치워 둔 칸', () => {
  it('서버에 있는 것을 알면 맞추기 전까지 빈 칸으로 내주지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:a');
    await a.do((c) => c.push(0));
    // 이 화면보다 새 판에서 한 저장
    a.do((_, s) => a.shelf.set(s.keyFor('slot', 0), JSON.stringify({ ...a.slot(0)!, depth: 9999 })));
    await a.do((c) => c.push(0));
    world.fate = () => 'lost';
    a.open();
    expect(a.slot(0)).toBeNull();
    expect(a.do((c) => [c.locked(0), c.free])).toEqual([true, 1]);
    world.fate = () => 'ok';
    expect(await sync(a)).toBe('changed');
    // 잠긴 채 그대로면 바뀐 것이 아니다
    expect(await sync(a)).toBe('same');
    expect(a.do((c) => [c.locked(0), c.free])).toEqual([true, 1]);
    await a.do((c) => c.logout());
    expect([...a.shelf.keys()].filter((k) => k.includes(':old:'))).toEqual([]);
  });
  it('이용자가 지운 칸은 바로 새로 쓴다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:a');
    await a.do((c) => c.push(0));
    world.fate = () => 'lost';
    a.do((c, s) => (s.clearRun(0), c.erased(0)));
    expect(a.do((c) => c.free)).toBe(0);
  });
});

it('서버가 다른 꼴로 답하면 닿지 않은 것으로 보고, 나으면 이어진다', async () => {
  const [a] = await pair();
  play(a, 0, 'p:a');
  vi.stubGlobal('fetch', async () => Response.json({}));
  expect(await a.do((c) => c.meet(yes))).toBe('missed');
  for (const odd of [null, [], { era: 'x' }, { era: 'x', saves: [{}] }]) {
    vi.stubGlobal('fetch', async () => Response.json(odd));
    expect(await a.do((c) => c.meet(yes)), JSON.stringify(odd)).toBe('missed');
    expect((await a.do((c) => c.login('콩이네', PASS))).ok, JSON.stringify(odd)).toBe(false);
  }
  vi.stubGlobal('fetch', world.fetch);
  await sync(a);
  expect([a.do((c) => c.signed), a.do((c) => c.unsent)]).toEqual([true, []]);
});

describe('계정과 손님', () => {
  it('로그인하지 않고 하던 캐릭터는 물은 뒤에만 옮기고, 로그아웃하면 계정의 것을 치운다', async () => {
    const a = new Device('a');
    await a.open();
    play(a, 0, 'p:guest');
    play(a, 2, 'p:other');
    await a.do((c) => c.join('콩이네', PASS));
    await sync(a);
    expect([a.slot(0), a.slot(2)]).toEqual([null, null]);
    expect(a.do((c) => c.guests())).toHaveLength(2);
    expect(a.do((c) => c.adopt())).toBe(2);
    await flush(a);
    expect([marks(a.slot(0)), marks(a.slot(1))]).toEqual([['p:guest'], ['p:other']]);
    expect(world.saves.shelf(1).saves.filter((s) => s.text)).toHaveLength(2);
    await a.do((c) => c.logout());
    expect([0, 1, 2].map((n) => a.slot(n))).toEqual([null, null, null]);
    expect([...a.shelf.keys()].filter((k) => k.includes('slot') || k.includes('link') || k.includes('account'))).toEqual([]);
    await a.do((c) => c.login('콩이네', PASS));
    await sync(a);
    expect(marks(a.slot(0))).toEqual(['p:guest']);
  });
  it('빈 칸이 모자라면 들어가는 만큼만 옮기고 나머지는 그대로 둔다', async () => {
    const [a, b] = await pair();
    for (const n of [0, 1]) play(a, n, `p:${n}`);
    await sync(a);
    await b.do((c) => c.logout());
    for (const n of [0, 1]) play(b, n, `p:guest${n}`);
    await b.do((c) => c.login('콩이네', PASS));
    await sync(b);
    expect(b.do((c) => c.adopt())).toBe(1);
    expect(b.do((c) => c.guests()).map(marks)).toEqual([['p:guest1']]);
    expect(b.do((c) => c.adopt())).toBe(0);
  });
  it('다른 계정으로 바꿔도 앞 계정의 것이 섞이지 않는다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:mine');
    world.fate = () => 'lost';
    await a.do((c) => c.push(0));
    world.fate = () => 'ok';
    await world.accounts.join('두리네', PASS);
    await a.do((c) => c.login('두리네', PASS));
    await sync(a);
    expect(a.slot(0)).toBeNull();
    expect(world.saves.shelf(2).saves).toEqual([]);
    await a.do((c) => c.login('콩이네', PASS));
    await sync(a);
    expect(world.saves.shelf(1).saves).toHaveLength(1);
  });
  it('다른 창에서 로그아웃하면 하던 창은 물러난다', async () => {
    const [a] = await pair();
    const { mark } = world.db.prepare('SELECT mark FROM accounts').get() as { mark: string };
    play(a, 0, 'p:0');
    a.do((_, s) => s.claim(0, 'first'));
    await a.open();
    await a.do((c) => c.logout());
    a.do((_, s) => (s.lookAt(mark), expect(s.taken(0, 'first')).toBe(true)));
  });
  it('계정을 지우면 이 기기의 것도 치운다. 비밀번호가 다르면 그대로다', async () => {
    const [a] = await pair();
    play(a, 0, 'p:0');
    await sync(a);
    expect(await a.do((c) => c.leave('plum-tree_8'))).toMatchObject({ ok: false, why: 'wrong' });
    expect(marks(a.slot(0))).toEqual(['p:0']);
    expect((await a.do((c) => c.leave(PASS))).ok).toBe(true);
    expect([a.slot(0), a.do((c) => c.name)]).toEqual([null, null]);
  });
});

/** 두 기기가 아무 때나 하고, 끊기고, 늦게 닿고, 창을 닫았다 열고, 지우고, 자료를 되돌리는 것을 섞는다 */
async function storm(seed: number, devices: number, wild: boolean): Promise<{ asked: number }> {
  const dice = makeRng(seed);
  const rng = (): number => next(dice);
  world = new World();
  vi.stubGlobal('fetch', world.fetch);
  const all = [new Device('a'), new Device('b')].slice(0, devices);
  for (const [i, d] of all.entries()) {
    d.open();
    await (i ? d.do((c) => c.login('콩이네', PASS)) : d.do((c) => c.join('콩이네', PASS)));
    await sync(d);
  }
  const pick = <T>(list: readonly T[]): T => list[Math.floor(rng() * list.length)]!;
  /** 남아 있어야 하는 걸음. 이용자가 고르지 않거나 지운 것은 뺀다 */
  const owed = new Set<string>();
  const drop = (run: Run | null, keep: Run | null): void => marks(run).forEach((m) => !marks(keep).includes(m) && owed.delete(m));
  let [n, asked] = [0, 0];
  // 비켜난 캐릭터가 간 칸에서도 엇갈릴 수 있다
  const solve = async (d: Device): Promise<void> => {
    for (const slot of [0, 1, 2]) {
      const clash = d.do((c) => c.clash(slot));
      if (!clash) continue;
      const side = pick(['here', 'there'] as const);
      const { ok } = await d.do((c) => c.choose(slot, side, clash));
      // 답을 못 들었어도 서버는 고른 대로 바꾸었거나 나중에 바꿀 수 있다
      if (!ok && (side === 'there' || world.last === 'lost')) continue;
      asked += 1;
      if (side === 'here') drop(clash.there, clash.here);
      else drop(clash.here, clash.there);
    }
  };
  for (let i = 0; i < 40; i++) {
    const d = pick(all);
    world.fate = () => (rng() < 0.55 ? 'ok' : pick(['lost', 'mute', 'late', 'many'] as const));
    const what = rng();
    if (what < 0.4) {
      if (!d.do((c) => c.locked(0))) {
        play(d, 0, `p:${++n}`);
        owed.add(`p:${n}`);
      }
    } else if (what < 0.55) {
      const sending = d.do((c) => c.push(0));
      await Promise.race([sending, flush()]);
    } else if (what < 0.65) d.do((c) => c.part(0));
    else if (what < 0.8) {
      const meeting = d.do((c) => c.meet(yes));
      await Promise.race([meeting, flush()]);
      await solve(d);
    } else if (what < 0.88) {
      for (const go of world.late.splice(0)) await go();
    } else if (what < 0.92) d.open();
    else if (what < 0.94) {
      // 하는 중에 살피다가 멈추면 다시 연다. 묻는 사이에 더 하기도 한다
      const looking = d.do((c) => c.look(0, { ready: () => rng() < 0.7, halt: () => {} }));
      if (d.slot(0) && !d.do((c) => c.locked(0))) {
        play(d, 0, `p:${++n}`);
        owed.add(`p:${n}`);
      }
      await Promise.race([looking, flush()]);
    }
    else if (wild && what < 0.97) {
      const run = d.slot(0);
      if (run) {
        drop(run, null);
        d.do((_, s) => s.clearRun(0));
        d.do((c) => c.erased(0));
      }
    }
    await flush();
    // 미뤄 둔 보내기는 두고 때만 흘려보낸다
    vi.setSystemTime(Date.now() + rng() * 20_000);
  }
  world.fate = () => 'ok';
  await flush(...all);
  for (const go of world.late.splice(0)) await go();
  for (let round = 0; round < 3; round++) {
    for (const d of all) {
      d.open();
      await sync(d);
      await solve(d);
      await sync(d);
    }
  }
  // 저마다 새로 만든 캐릭터는 옆 칸으로 비켜나기도 한다
  const last = all.map((d) => [0, 1, 2].map((slot) => marks(d.slot(slot))));
  expect(last.every((m) => JSON.stringify(m) === JSON.stringify(last[0])), JSON.stringify(last)).toBe(true);
  const flat = last[0]!.flat();
  expect(flat.length, `둘로 늘었다 ${JSON.stringify(last[0])}`).toBe(new Set(flat).size);
  const lost = [...owed].filter((m) => !flat.includes(m));
  // 지운 뒤에 다른 기기에서 되살아난 것까지 셈하지는 않는다
  if (!wild) expect(lost, `남은 것 ${flat.join(' ')}`).toEqual([]);
  return { asked };
}

/** 두 기기의 세 창에서 만들고, 옮기기 글로 떠 두었다가, 지우고, 다시 가져오는 것을 답이 늦는 길로 섞는다. 캐릭터마다 이름표를 달아 묻지 않고 사라진 것을 찾는다 */
async function shuffle(seed: number): Promise<{ back: number }> {
  const dice = makeRng(seed);
  const rng = (): number => next(dice);
  const pick = <T>(list: readonly T[]): T => list[Math.floor(rng() * list.length)]!;
  world = new World();
  const { fetch } = world;
  const road = makeRng(seed * 31);
  let slow = 0;
  const lag = async (): Promise<void> => {
    for (let k = Math.floor(next(road) * slow); k > 0; k--) await new Promise((ok) => setImmediate(ok));
  };
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    await lag();
    try {
      return await fetch(url, init);
    } finally {
      await lag();
    }
  });
  const all = [new Device('a'), new Device('b')];
  await all[0]!.do((c) => c.join('콩이네', PASS));
  await all[1]!.do((c) => c.login('콩이네', PASS));
  for (const d of all) await sync(d);
  // b에는 창이 하나 더 있다
  const tabs = [...all, new Device('b', all[1]!.shelf)];
  slow = pick([1, 8, 30]);
  const who = (run: Run | null): string | undefined => marks(run).find((m) => m.startsWith('p:c'));
  /** 남아 있어야 하는 캐릭터. 어느 기기에서든 지웠거나 고르지 않은 것은 뺀다 */
  const alive = new Set<string>();
  const copies: Run[] = [];
  let [n, back] = [0, 0];
  const seat = (d: Device, run: Run): void => {
    const slot = d.do((c) => c.free);
    if (slot < 0) return;
    // 사람이 하는 일 사이에는 때가 흐른다
    vi.setSystemTime(Date.now() + 1);
    expect(d.do((c) => c.place(slot, run))).toBe(true);
    d.do((c) => c.saved(slot));
    alive.add(who(run)!);
  };
  const solve = async (d: Device, calm: boolean): Promise<void> => {
    for (const slot of [0, 1, 2]) {
      const clash = d.do((c) => c.clash(slot));
      if (!clash) continue;
      const side = pick(['here', 'there'] as const);
      const [won, left] = side === 'here' ? [clash.here, clash.there] : [clash.there, clash.here];
      if (who(won) !== who(left)) alive.delete(who(left)!);
      const choosing = d.do((c) => c.choose(slot, side, clash));
      // 답을 기다리는 사이에 다른 창에서 같은 칸을 건드리거나 다른 일을 하기도 한다
      const what = rng();
      if (calm || what < 0.4) await choosing;
      else {
        await Promise.race([choosing, flush()]);
        if (what < 0.8) await redo(pick(tabs.filter((t) => t.shelf === d.shelf)), slot, rng() < 0.7);
      }
    }
  };
  /** 지운다. again이면 곧바로 다시 가져온다 */
  const redo = async (d: Device, slot: number, again: boolean): Promise<void> => {
    const run = d.slot(slot);
    if (!run) return;
    alive.delete(who(run)!);
    d.do((c, s) => (s.clearRun(slot), c.erased(slot)));
    await flush();
    if (!again) return;
    seat(d, run);
    back += 1;
  };
  for (let i = 0; i < 50; i++) {
    const [d, slot, what] = [pick(tabs), Math.floor(rng() * 3), rng()];
    world.fate = () => (rng() < 0.6 ? 'ok' : pick(['lost', 'mute', 'late', 'many'] as const));
    const run = d.slot(slot);
    if (what < 0.12) seat(d, step(newRun('mage', 7, pick(['콩이', '팥이'])), `p:c${++n}`));
    else if (what < 0.24 && copies.length > 0) {
      seat(d, pick(copies));
      back += 1;
    } else if (what < 0.4 && run) play(d, slot, `p:${++n}`);
    else if (what < 0.5 && run) copies.push(run);
    else if (what < 0.64) await redo(d, slot, rng() < 0.3);
    else if (what < 0.72) d.do((c) => c.part(slot));
    else if (what < 0.76) d.open();
    else if (what < 0.82) for (const go of world.late.splice(0)) await go();
    else {
      const meeting = d.do((c) => c.meet(yes));
      await Promise.race([meeting, flush()]);
      await solve(d, false);
    }
    await flush();
    vi.setSystemTime(Date.now() + rng() * 20_000);
  }
  world.fate = () => 'ok';
  slow = 0;
  await flush(...tabs);
  for (let i = 0; i < 80; i++) await new Promise((ok) => setImmediate(ok));
  await flush(...tabs);
  for (const go of world.late.splice(0)) await go();
  for (let round = 0; round < 3; round++) {
    for (const d of all) {
      d.open();
      await sync(d);
      await solve(d, true);
      await sync(d);
    }
  }
  const last = all.map((d) => [0, 1, 2].map((slot) => marks(d.slot(slot))));
  expect(last[1], `씨앗 ${seed}`).toEqual(last[0]);
  expect(all.map((d) => d.do((c) => c.unsent)), `씨앗 ${seed}`).toEqual([[], []]);
  expect([...alive].filter((id) => !last[0]!.flat().includes(id)), `씨앗 ${seed}에서 사라진 것. 남은 것 ${JSON.stringify(last[0])}`).toEqual([]);
  return { back };
}

describe('아무렇게나 섞기', () => {
  it('지웠던 것을 다시 가져와도, 묻지 않고 사라지는 캐릭터가 없다', { timeout: 120_000 }, async () => {
    let back = 0;
    for (let seed = 1; seed <= 60; seed++) back += (await shuffle(seed)).back;
    expect(back).toBeGreaterThan(60);
  });
  it('한 기기에서만 하면 한 번도 고르게 하지 않고, 잃는 것이 없다', { timeout: 120_000 }, async () => {
    for (let seed = 1; seed <= 40; seed++) expect((await storm(seed, 1, false)).asked, `씨앗 ${seed}`).toBe(0);
  });
  it('두 기기가 엇갈려도 묻지 않고 사라지는 진행이 없고, 끝에는 같아진다', { timeout: 120_000 }, async () => {
    let asked = 0;
    for (let seed = 1; seed <= 60; seed++) asked += (await storm(seed, 2, false)).asked;
    expect(asked).toBeGreaterThan(0);
  });
  it('지우기를 섞어도 끝에는 같아진다', { timeout: 120_000 }, async () => {
    for (let seed = 1; seed <= 40; seed++) await storm(seed, 2, true);
  });
});

it('이 꼴로 줄이는 법을 모르는 브라우저에서는 계정을 내지 않는다', async () => {
  vi.resetModules();
  vi.stubGlobal('CompressionStream', class {
    constructor(format: string) {
      throw new TypeError(format);
    }
  });
  const { canZip, packText } = await import('../../src/app/transfer');
  expect(canZip()).toBe(false);
  expect(await packText('가')).toMatch(/^SJp1/);
});

describe('서버의 주소', () => {
  it('비어 있으면 계정을 쓰지 않는 것과 같다', () => {
    const d = new Device('a');
    d.do((_, s) => s.saveRun(0, newRun('mage', 7)));
    const quiet = where.run(d.shelf, () => {
      const c = new kits.a!.Cloud('tab', '');
      c.saved(0);
      c.part(0);
      return [c.on, c.signed, c.name, c.unsent, c.locked(0), c.guests()];
    });
    expect(quiet).toEqual([false, false, null, [], false, []]);
    expect([...d.shelf.keys()].some((k) => k.includes('link'))).toBe(false);
  });
  it('적어 두었으면 https 주소이고 길이 붙지 않는다', () => {
    expect(place.url === '' || (place.url.startsWith('https://') && new URL(place.url).origin === place.url)).toBe(true);
  });
});

describe('견주는 규칙', () => {
  const link = (o: Partial<Link> = {}): Link => ({ era: 'e', id: 'A', hash: 'a', fresh: false, sent: [], gone: false, torn: false, newer: false, at: 0, ...o });
  const table: [string, string | null, Link, { id: string; hash: string | null | undefined; mine?: string }, string][] = [
    ['그대로', 'a', link(), { id: 'A', hash: 'a' }, 'same'],
    ['여기서 더 함', 'b', link(), { id: 'A', hash: 'a' }, 'send'],
    ['다른 기기가 더 함', 'a', link(), { id: 'B', hash: 'b' }, 'take'],
    ['둘 다 함', 'c', link(), { id: 'B', hash: 'b' }, 'choose'],
    ['둘 다 했는데 내용이 같음', 'b', link(), { id: 'B', hash: 'b' }, 'same'],
    ['보낸 것이 답 없이 닿음', 'b', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'B', hash: 'b' }, 'same'],
    ['답 없이 닿은 뒤 더 함', 'c', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'B', hash: 'b' }, 'send'],
    ['답 없이 닿은 뒤 다른 기기만 더 함', 'b', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'C', hash: 'c', mine: 'B' }, 'take'],
    ['답 없이 닿은 뒤 다른 기기가 지움', 'b', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'C', hash: null, mine: 'B' }, 'clear'],
    ['답 없이 닿은 뒤 둘 다 함', 'd', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'C', hash: 'c', mine: 'B' }, 'choose'],
    ['보냈지만 닿지 않았고 다른 기기가 더 함', 'b', link({ sent: [{ id: 'B', hash: 'b' }] }), { id: 'C', hash: 'c', mine: 'A' }, 'choose'],
    ['새로 놓은 것이 앞서 보낸 것과 같음', 'b', link({ hash: null, fresh: true, sent: [{ id: 'B', hash: 'b', old: true }] }), { id: 'B', hash: 'b', mine: 'B' }, 'send'],
    ['새로 놓은 것이 서버의 것과 같음', 'b', link({ id: '', hash: null, fresh: true }), { id: 'B', hash: 'b' }, 'send'],
    ['그것을 아직 보내지 못함', 'b', link({ id: 'B', hash: 'b', fresh: true }), { id: 'B', hash: 'b' }, 'send'],
    ['그사이 다른 기기가 더 함', 'b', link({ id: 'B', hash: 'b', fresh: true }), { id: 'C', hash: 'c' }, 'take'],
    ['그사이 앞서 지운 것이 닿음', 'b', link({ id: 'B', hash: 'b', fresh: true }), { id: 'C', hash: null }, 'send'],
    ['새로 놓은 것이 답 없이 닿은 뒤 다른 기기가 지움', 'b', link({ hash: null, fresh: true, sent: [{ id: 'B', hash: 'b' }] }), { id: 'C', hash: null, mine: 'B' }, 'clear'],
    ['새로 놓은 것이 앞서 보낸 것과 같은데 다른 기기가 지움', 'b', link({ hash: null, fresh: true, sent: [{ id: 'B', hash: 'b', old: true }] }), { id: 'C', hash: null, mine: 'B' }, 'send'],
    ['다른 기기에서 지움', 'a', link(), { id: 'B', hash: null }, 'clear'],
    ['지웠는데 여기서 더 함', 'b', link(), { id: 'B', hash: null }, 'send'],
    ['여기서 지움', null, link({ gone: true }), { id: 'A', hash: 'a' }, 'send'],
    ['지웠는데 다른 기기가 더 함', null, link({ gone: true }), { id: 'B', hash: 'b' }, 'take'],
    ['지우지 않았는데 없어짐', null, link(), { id: 'A', hash: 'a' }, 'take'],
    ['새 기기', null, link({ id: '', hash: null }), { id: 'B', hash: 'b' }, 'take'],
    ['처음 보냄', 'a', link({ id: '', hash: null }), { id: '', hash: null }, 'send'],
    ['둘 다 비었음', null, link(), { id: 'B', hash: null }, 'same'],
    ['새 판의 저장', 'a', link(), { id: 'B', hash: undefined }, 'newer'],
    ['빈 칸에 새 판의 저장', null, link(), { id: 'B', hash: undefined }, 'newer'],
    ['되돌린 자료에 옛것', 'a', link({ era: 'old' }), { id: 'B', hash: 'b' }, 'choose'],
    ['되돌린 자료에 아직 없음', 'a', link({ era: 'old' }), { id: '', hash: null }, 'send'],
  ];
  it.each(table)('%s', (_, here, l, there, want) => expect(judge(here, l, there, 'e')).toBe(want));
  it('글이 다르면 지문도 다르다', () => {
    const seen = new Set(Array.from({ length: 20_000 }, (_, i) => hashOf(`{"coins":${i}}`)));
    expect(seen.size).toBe(20_000);
  });
});
