import type { Run } from '../core/run';
import { SERVER } from '../home';
import { SAVE_MAX, SAVE_SLOTS, SENT_MAX, type Kept, type Put, type Refusal, type Shelf, type Welcome, type Why } from '../net';
import { read, write } from '../store';
import { hashOf, judge, type Link, type Sent, type Verdict } from './meet';
import { canSave, claim, clearRun, keyFor, loadRun, loadRuns, lookAt, lookingAt, markRecent, recentSlot, runText, saveRun } from './storage';
import { canZip, packNow, packText, unpackRun } from './transfer';

/** 서버에 닿지 않으면 offline, 이 기기에 쓸 자리가 없으면 room이다. 게임은 서버 없이도 이어지므로 오류로 던지지 않는다 */
export type Reply<T> = { ok: true; got: T } | { ok: false; why: Why | 'offline' | 'room'; after?: number };

interface Account {
  id: string;
  mark: string;
  /** 로그인이 풀렸으면 null이다. 칸은 그대로 보이고 저장도 된다 */
  token: string | null;
  era: string;
}

/** 서버에서 받은 칸 하나. run은 지웠거나 읽을 수 없으면 null이다 */
interface Got extends Kept {
  hash: string | null | undefined;
  run: Run | null;
}
/** 두 기기에서 따로 이어서 한 두 판과 저장한 때 */
export interface Clash {
  /** 서버의 것의 이름표와 이 기기의 것의 지문. 저장한 때(hereAt)와 함께, 고른 뒤에 보여 준 것과 같은지 본다 */
  id: string;
  hash: string;
  here: Run;
  hereAt: number;
  there: Run;
  thereAt: number;
}
interface Pulled {
  era: string;
  slots: Got[];
}
/** 첫 화면에서 맞춘 결과. changed는 칸이 바뀌었고, missed는 닿지 않았거나 고칠 수 없었다 */
export type Met = 'changed' | 'same' | 'missed';
/** 하던 칸을 다른 기기가 바꾼 모양. ahead는 저쪽만 이어서 했고, torn은 둘 다 했고, gone은 저쪽에서 지웠다 */
export type Moved = 'ahead' | 'torn' | 'gone';
const MOVED: Partial<Record<Verdict, Moved>> = { take: 'ahead', newer: 'ahead', choose: 'torn', clear: 'gone' };

const ACCOUNT_KEY = 'last-night:account';
/** 답을 기다리는 시간과, 하는 동안 보내는 간격(ms) */
const PATIENCE = 10_000;
export const PACE = 15_000;
/** 받는 사이에 칸이 바뀌면 다시 받는다. 처음 것까지 합친 횟수 */
const PULLS = 3;
const SLOTS = Array.from({ length: SAVE_SLOTS }, (_, i) => i);

const newMark = (): string => Array.from(crypto.getRandomValues(new Uint8Array(12)), (b) => b.toString(16).padStart(2, '0')).join('');
const obj = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);

const isWelcome = (x: unknown): boolean => obj(x) && [x.id, x.mark, x.token].every((s) => typeof s === 'string');
const isShelf = (x: unknown): boolean =>
  obj(x) && typeof x.era === 'string' && Array.isArray(x.saves) && x.saves.every((k) => obj(k) && SLOTS.includes(k.slot as number) && typeof k.id === 'string' && typeof k.at === 'number' && (k.text === null || typeof k.text === 'string') && (k.mine == null || typeof k.mine === 'string'));
/** 부르는 말마다 받을 답의 꼴. 적지 않은 것은 답을 읽지 않는다 */
const SHAPE: Partial<Record<string, (x: unknown) => boolean>> = { join: isWelcome, login: isWelcome, regain: isWelcome, change: isWelcome, saves: isShelf };

function readAccount(): Account | null {
  const x = read(ACCOUNT_KEY);
  if (!obj(x) || typeof x.id !== 'string' || typeof x.mark !== 'string') return null;
  return { id: x.id, mark: x.mark, token: typeof x.token === 'string' ? x.token : null, era: typeof x.era === 'string' ? x.era : '' };
}

/** 저장을 계정에 보관하는 서버와 이야기한다. 기기의 저장이 언제나 먼저이고, 서버에는 뒤따라 보낸다 */
export class Cloud {
  /** 이 창이 보는 계정. 기기에 적힌 것이 기준이고, 다른 창이 바꾸면 follow로 따라간다 */
  private account: Account | null = null;
  /** 보내고 받는 일은 하나씩 한다 */
  private line: Promise<unknown> = Promise.resolve();
  private timer: ReturnType<typeof setTimeout> | null = null;
  /** 다음에 보낼 수 있는 때 */
  private next = 0;
  /** 지난번에 닿지 않았다. 다시 보내기 전에 살아 있는지부터 본다 */
  down = false;
  private readonly clashes = new Map<number, Got>();
  /** 지난번에 맞추며 빈 칸으로 비켜난 캐릭터. 있던 칸과 옮긴 칸 */
  readonly shifts = new Map<number, number>();
  /** 보낸 것을 서버가 받지 않았을 때 알린다. 다른 기기가 먼저 저장했다 */
  onStray: (slot: number) => void = () => {};

  /** 줄인 글을 풀 수 있는지. 못 풀면 다른 기기의 저장을 받을 수 없다 */
  private readonly zips = canZip();

  constructor(private readonly tab: string, private readonly url: string = SERVER) {
    this.follow();
  }

  /** 기기에 적힌 계정을 따라간다. 판을 하는 중에는 칸의 임자가 바뀌므로 부르지 않는다. 로그인이 달라졌으면 true */
  follow(): boolean {
    const [was, now] = [this.account, readAccount()];
    this.account = now;
    lookAt(now?.mark ?? null);
    if (was?.mark !== now?.mark) this.clashes.clear();
    return was?.mark !== now?.mark || was?.token !== now?.token;
  }
  /** 판을 하는 중에 다른 창에서 같은 계정으로 다시 로그인했으면 그 로그인을 쓴다. 칸의 임자는 바뀌지 않는다 */
  renew(): void {
    const kept = readAccount();
    if (kept !== null && kept.mark === this.account?.mark) this.account = kept;
  }
  /** 이 창이 보는 칸의 임자가 기기에 적힌 것과 같은지. 다른 창에서 로그인하거나 나갔으면 다르다 */
  get settled(): boolean {
    return (readAccount()?.mark ?? null) === (this.account?.mark ?? null);
  }
  /** 묻는 사이에 이 창이나 다른 창에서 계정이 바뀌지 않았는지 */
  private still(mark: string | undefined): boolean {
    return mark !== undefined && this.account?.mark === mark && readAccount()?.mark === mark;
  }

  /** 계정을 쓸 수 있는 화면인지. 저장이 막힌 창과 줄인 글을 풀지 못하는 옛 브라우저에서는 쓰지 않는다 */
  get on(): boolean {
    return this.url !== '' && this.zips && canSave();
  }
  get name(): string | null {
    return this.account?.id ?? null;
  }
  get signed(): boolean {
    return this.on && this.account?.token != null;
  }
  /** 계정에 아직 보내지 못한 칸 */
  get unsent(): number[] {
    return this.account ? SLOTS.filter((s) => this.dirty(s)) : [];
  }

  // ───────── 말하기 ─────────

  private async call<T>(name: string, body: object, keepalive = false): Promise<Reply<T>> {
    try {
      const r = await fetch(`${this.url}/v1/${name}`, { method: 'POST', body: JSON.stringify(body), keepalive, credentials: 'omit', signal: AbortSignal.timeout(PATIENCE) });
      const x = (await r.json()) as unknown;
      this.down = false;
      if (r.ok && (SHAPE[name] ?? obj)(x)) return { ok: true, got: x as T };
      if (!r.ok && obj(x) && typeof x.why === 'string') return { ok: false, ...(x as unknown as Refusal) };
    } catch (e) {
      // 끊긴 것은 TypeError, 오래 걸린 것은 DOMException, 사이의 길이 대신 답한 것은 SyntaxError다
      if (!(e instanceof TypeError || e instanceof DOMException || e instanceof SyntaxError)) throw e;
    }
    // 답의 꼴이 다른 것도 우리 서버에 닿은 것이 아니다
    this.down = true;
    return { ok: false, why: 'offline' };
  }
  /** 로그인한 채로 부른다. 로그인이 풀렸으면 적어 둔다 */
  private async ask<T>(name: string, body: object, keepalive = false): Promise<Reply<T>> {
    const { account } = this;
    if (!account?.token) return { ok: false, why: 'login' };
    const r = await this.call<T>(name, { ...body, token: account.token }, keepalive);
    if (r.ok || r.why !== 'login' || this.account?.mark !== account.mark) return r;
    const kept = readAccount();
    // 그사이에 새로 로그인했다. 옛것이 거절된 것으로 새 로그인을 지우지 않고 한 번 더 부른다
    if (kept?.mark === account.mark && kept.token && kept.token !== account.token) {
      this.account = kept;
      return this.ask(name, body, keepalive);
    }
    this.note({ token: null });
    return r;
  }
  private async alive(): Promise<boolean> {
    try {
      this.down = !(await fetch(`${this.url}/v1/health`, { signal: AbortSignal.timeout(PATIENCE / 2) })).ok;
    } catch (e) {
      if (!(e instanceof TypeError || e instanceof DOMException)) throw e;
    }
    return !this.down;
  }
  private queue<T>(work: () => Promise<T>): Promise<T> {
    const turn = this.line.then(work);
    this.line = turn.catch(() => undefined);
    return turn;
  }

  // ───────── 계정 ─────────

  private note(change: Partial<Account>): void {
    if (!this.account) return;
    const kept = readAccount();
    // 다른 창이 다른 계정으로 바꿨으면 그쪽 것을 덮지 않는다
    const mine = kept?.mark === this.account.mark;
    this.account = { ...(mine ? kept : this.account), ...change };
    if (mine) write(ACCOUNT_KEY, this.account);
  }
  private async enter(asked: Promise<Reply<Welcome>>): Promise<Reply<Welcome>> {
    const r = await asked;
    if (!r.ok) return r;
    const { id, mark, token } = r.got;
    this.account = { id, mark, token, era: this.account?.mark === mark ? this.account.era : '' };
    write(ACCOUNT_KEY, this.account);
    this.clashes.clear();
    lookAt(mark);
    return r;
  }
  join = (id: string, pass: string): Promise<Reply<Welcome>> => this.enter(this.call('join', { id, pass }));
  login = (id: string, pass: string): Promise<Reply<Welcome>> => this.enter(this.call('login', { id, pass }));
  regain = (id: string, spare: string, pass: string): Promise<Reply<Welcome>> => this.enter(this.call('regain', { id, spare, pass }));
  change = (pass: string, next: string): Promise<Reply<Welcome>> => this.enter(this.ask('change', { pass, next }));

  /** 이 기기에서 계정의 것을 치우고 로그인하지 않은 때로 돌아간다. 계정에 있는 것은 그대로다 */
  logout(): void {
    // 닿지 않아도 이 기기에서는 나간다. 창을 바로 닫아도 가게 한다
    void this.ask('logout', {}, true);
    this.forget();
  }
  async leave(pass: string): Promise<Reply<unknown>> {
    const r = await this.ask('leave', { pass });
    if (r.ok) this.forget();
    return r;
  }
  private forget(): void {
    for (const slot of SLOTS) {
      // 다른 창에서 이 계정으로 하고 있으면 물러나게 한다
      claim(slot, this.tab);
      clearRun(slot);
      write(keyFor('old', slot), null);
      write(keyFor('link', slot), null);
    }
    write(keyFor('recent'), null);
    if (readAccount()?.mark === this.account?.mark) write(ACCOUNT_KEY, null);
    this.account = null;
    this.clashes.clear();
    lookAt(null);
  }

  // ───────── 칸 ─────────

  private link(slot: number): Link {
    const x = read(keyFor('link', slot));
    const l: Link = { era: this.account?.era ?? '', id: '', hash: null, fresh: false, sent: [], gone: false, torn: false, newer: false, at: 0 };
    return obj(x) && typeof x.id === 'string' && Array.isArray(x.sent) ? { ...l, ...(x as Partial<Link>) } : l;
  }
  private setLink(slot: number, change: Partial<Link>): boolean {
    return write(keyFor('link', slot), { ...this.link(slot), ...change });
  }
  /** 서버의 것과 같아졌다 */
  private agree(slot: number, era: string, id: string, hash: string | null, sent: Sent[] = []): boolean {
    return this.setLink(slot, { era, id, hash, fresh: false, sent, gone: false, torn: false, newer: false });
  }
  private here(slot: number): string | null {
    const text = runText(slot);
    return text === null ? null : hashOf(text);
  }
  private dirty(slot: number): boolean {
    const [here, link] = [this.here(slot), this.link(slot)];
    return here === null ? link.gone : link.fresh || here !== link.hash;
  }
  /** 서버에 캐릭터가 있지만 이 화면에서는 열 수 없는 칸. 새 판에서 한 저장이거나, 읽지 못해 치워 두고 아직 다시 받지 못했다 */
  locked(slot: number): boolean {
    if (!this.account) return false;
    const { newer, hash, gone } = this.link(slot);
    return newer || (hash !== null && !gone && runText(slot) === null);
  }
  /** 하나를 골라야 하는 칸이면 이 기기와 서버의 것 */
  clash(slot: number): Clash | null {
    const got = this.clashes.get(slot);
    const here = got?.run ? loadRun(slot) : null;
    return here ? { id: got!.id, hash: this.here(slot)!, here, hereAt: this.link(slot).at, there: got!.run!, thereAt: got!.at } : null;
  }

  /** 고를 때 보여 준 이 기기의 것이 칸에 그대로 있는지 */
  holds(slot: number, hash: string): boolean {
    return this.here(slot) === hash;
  }

  // ───────── 보내기 ─────────

  /** 보낼 것이 있으면 편지를 쓰고, 답을 못 들어도 알아보게 적어 둔다 */
  private letter(slot: number, hash: string | null, text: string | null): Put | null {
    const { era, id: last, sent, torn, newer } = this.link(slot);
    if (torn || newer || !era || (text !== null && text.length > SAVE_MAX)) return null;
    // 새로 놓은 것은 글이 같아도 옛 이름표로 보내지 않는다
    const again = sent.at(-1)?.old ? undefined : sent.at(-1);
    const id = again?.hash === hash ? again.id : newMark();
    const others = sent.filter((s) => s.id !== id);
    if (!this.setLink(slot, { sent: [...others, { id, hash, ...(id === again?.id ? { again: true } : {}) }].slice(-SENT_MAX) })) return null;
    return { slot, era, after: [last, ...others.map((s) => s.id)].slice(-SENT_MAX - 1), id, text };
  }
  private heard(slot: number, { id }: Pick<Put, 'id'>, hash: string | null, r: Reply<unknown>): void {
    const link = this.link(slot);
    const i = link.sent.findIndex((s) => s.id === id);
    if (r.ok) {
      // 뒤에 보낸 것의 답을 먼저 들었으면 이미 지나간 것이다
      if (i >= 0) this.setLink(slot, { id, sent: link.sent.slice(i + 1), ...(link.sent[i]!.old ? { hash: null } : { hash, fresh: false, ...(hash === null ? { gone: false } : {}) }) });
      return;
    }
    if (r.after) this.next = Date.now() + r.after * 1000;
    // 받지 않았다고 답한 것만 지운다. 답을 듣지 못한 것은 닿았을 수도 있다
    if (r.why !== 'offline' && r.why !== 'broken') this.setLink(slot, { sent: link.sent.filter((s) => s.id !== id || s.again) });
    if (r.why === 'stale') this.onStray(slot);
  }
  private async send(slot: number): Promise<void> {
    const mark = this.account?.mark;
    if (!this.signed || !this.dirty(slot) || (this.down && !(await this.alive()))) return;
    if (this.link(slot).sent.length >= SENT_MAX && !(await this.trim(slot))) return;
    const text = runText(slot);
    const packed = text === null ? null : await packText(text);
    if (!this.still(mark)) return;
    // 줄이는 사이에 더 했거나, 화면이 가려지며 새것이 먼저 나갔다. 옛것을 그 위에 올리지 않는다
    if (runText(slot) !== text) return this.send(slot);
    if (!this.dirty(slot)) return;
    const hash = text === null ? null : hashOf(text);
    const put = this.letter(slot, hash, packed);
    if (!put) return;
    this.next = Date.now() + PACE;
    const r = await this.ask('put', put);
    if (this.still(mark)) this.heard(slot, put, hash, r);
  }
  /** 답을 듣지 못한 것이 가득 찼다. 더 보내면 서버에 닿은 것의 이름표가 밀려나므로 어디까지 닿았는지부터 본다 */
  private async trim(slot: number): Promise<boolean> {
    const got = await this.pull();
    const { era, sent } = this.link(slot);
    const last = got?.era === era ? sent.find((s) => s.id === got.slots[slot]!.id) : undefined;
    if (last) this.heard(slot, last, last.hash, { ok: true, got: null });
    return got !== null;
  }
  /** 이 칸을 지금 보낸다 */
  push = (slot: number): Promise<void> => this.queue(() => this.send(slot));

  /**
   * 빈 칸에 캐릭터를 새로 놓는다. 이 칸에 있던 옛것의 지문을 지우고 보낸 것에도 표시해, 글이 같아도 옛것의 답이나 삭제가 새로 놓은 것에 미치지 않게 한다.
   * 적지 못했으면 놓지 않는다.
   */
  place(slot: number, run: Run, at = Date.now()): boolean {
    if (!saveRun(slot, run)) return false;
    const sent = this.link(slot).sent.map((s) => ({ ...s, old: true }));
    if (!this.account || this.setLink(slot, { at, hash: null, fresh: true, sent, gone: false, torn: false })) return true;
    clearRun(slot);
    return false;
  }
  /** 방금 이 칸을 기기에 저장했다. 너무 자주 보내지 않게 모아서 보낸다 */
  saved(slot: number): void {
    if (!this.account) return;
    this.setLink(slot, { at: Date.now(), gone: false });
    if (!this.signed || this.timer !== null) return;
    this.timer = setTimeout(() => {
      this.timer = null;
      void this.push(slot);
    }, Math.max(0, this.next - Date.now()));
  }
  /** 이용자가 이 칸을 지웠다 */
  erased(slot: number): void {
    if (!this.account) return;
    this.clashes.delete(slot);
    this.setLink(slot, { at: Date.now(), gone: true, torn: false });
    void this.push(slot);
  }
  /** 화면이 가려진다. 닫힐 수도 있으니 차례와 답을 기다리지 않고 보낸다 */
  part(slot: number): void {
    const mark = this.account?.mark;
    if (!this.signed || !this.dirty(slot)) return;
    // 가득 찼으면 어디까지 닿았는지 볼 새가 없으므로 다음에 보낸다
    if (this.link(slot).sent.length >= SENT_MAX) return;
    const text = runText(slot);
    const hash = text === null ? null : hashOf(text);
    const put = this.letter(slot, hash, text === null ? null : packNow(text));
    if (put) void this.ask('put', put, true).then((r) => this.still(mark) && this.heard(slot, put, hash, r));
  }

  // ───────── 맞추기 ─────────

  private async pull(left = PULLS): Promise<Pulled | null> {
    if (left === 0) return null;
    const mark = this.account?.mark;
    const links = (): string => JSON.stringify(SLOTS.map((s) => this.link(s).id));
    const before = links();
    const r = await this.ask<Shelf>('saves', {});
    if (!r.ok || !this.still(mark)) return null;
    const slots = await Promise.all(SLOTS.map(async (slot): Promise<Got> => {
      const kept = r.got.saves.find((s) => s.slot === slot) ?? { slot, id: '', at: 0, text: null };
      const run = kept.text === null ? null : await unpackRun(kept.text);
      return { ...kept, run, hash: kept.text === null ? null : run ? hashOf(JSON.stringify(run)) : undefined };
    }));
    if (!this.still(mark)) return null;
    // 받는 사이에 다른 창이나 닫히던 화면이 보낸 것이 닿았으면 받은 것이 옛것일 수 있다
    return links() === before ? { era: r.got.era, slots } : this.pull(left - 1);
  }
  /** 서버의 것을 이 칸에 놓는다 */
  private put(got: Got, era: string): boolean {
    const { slot, run, id } = got;
    // 다른 창에서 이 칸을 하고 있으면 물러나게 한다
    claim(slot, this.tab);
    if (!(run ? saveRun(slot, run) : clearRun(slot))) return false;
    this.setLink(slot, { at: got.at });
    return this.agree(slot, era, id, this.here(slot));
  }
  private settle(got: Got, era: string): Verdict {
    const { slot, id, hash } = got;
    const [here, link] = [this.here(slot), this.link(slot)];
    const v = judge(here, link, got, era);
    this.clashes.delete(slot);
    // 받는 사이에 보낸 것은 아직 닿는 중일 수 있다. 서버에 있는 것보다 뒤에 보낸 것은 잊지 않는다
    const known = link.era === era && link.id === id;
    const heard = link.era === era ? link.sent.findIndex((s) => s.id === id) : -1;
    const sent = known ? link.sent : heard < 0 ? [] : link.sent.slice(heard + 1);
    if (v === 'same') this.agree(slot, era, id, here, sent);
    // 기기에 쓰지 못했으면 옛것이 그대로 있다. 맞췄다고 적지 않아 다음에 다시 받는다
    if ((v === 'take' || v === 'clear') && !this.put(got, era)) return 'same';
    if (v === 'send') this.setLink(slot, { torn: false, newer: false, ...(known ? {} : { era, id, hash: hash ?? null, sent }) });
    if (v === 'choose') this.clashes.set(slot, got);
    if (v === 'choose' || v === 'newer') this.setLink(slot, { torn: v === 'choose', newer: v === 'newer' });
    return v;
  }
  /**
   * 이 칸의 캐릭터를 서버가 받은 적이 없는데 서버에도 차 있으면 서로 다른 캐릭터다.
   * 보냈지만 답을 듣지 못했으면 받은 것을 다른 기기가 이어서 했을 수도 있어 이름으로 가린다.
   * 하나를 버리지 않게 이 기기의 것을 두 쪽 모두 빈 칸으로 옮긴다.
   */
  private sidestep(slots: readonly Got[], era: string): void {
    for (const got of slots) {
      const { slot } = got;
      const link = this.link(slot);
      const run = link.hash === null ? loadRun(slot) : null;
      if (!run || judge(this.here(slot), link, got, era) !== 'choose') continue;
      if (link.sent.some((s) => s.hash !== null && !s.old) && got.run?.party[0]!.name === run.party[0]!.name) continue;
      const to = slots.find((s) => s.hash === null && this.here(s.slot) === null)?.slot;
      if (to === undefined || !this.place(to, run, link.at)) continue;
      this.shifts.set(slot, to);
      claim(slot, this.tab);
      clearRun(slot);
      if (recentSlot() === slot) markRecent(to);
    }
  }

  /**
   * 첫 화면에서 세 칸을 서버와 맞춘다. free는 지금 칸을 고쳐도 되는지 답한다.
   */
  meet(free: () => boolean): Promise<Met> {
    if (this.timer !== null) clearTimeout(this.timer);
    this.timer = null;
    return this.queue(async () => {
      const got = await this.pull();
      if (!got || !free()) return 'missed';
      this.note({ era: got.era });
      this.shifts.clear();
      this.sidestep(got.slots, got.era);
      const was = SLOTS.map((slot) => this.link(slot));
      const all = got.slots.map((s) => this.settle(s, got.era));
      for (const [slot, v] of all.entries()) if (v === 'send') void this.push(slot);
      // 잠기거나 엇갈린 채 그대로인 칸은 바뀐 것이 아니다
      return all.some((v, slot) => v === 'take' || v === 'clear' || (v === 'newer' && !was[slot]!.newer) || (v === 'choose' && !was[slot]!.torn)) ? 'changed' : 'same';
    });
  }

  /**
   * 하던 칸을 다른 기기가 바꿨는지 본다. 닿지 않았으면 false다. 바꿨으면 판을 멈춘 바로 다음에 칸을 맞춘다.
   * ready는 하던 것을 칸에 적고 지금 멈춰도 되는지 답한다. 답이 늦는 사이에 한 것도 견주도록 멈추기 직전에 다시 정한다.
   */
  look(slot: number, game: { ready: () => boolean; halt: (how: Moved) => void }): Promise<boolean> {
    return this.queue(async () => {
      const got = await this.pull();
      if (!got) return false;
      const mine = got.slots[slot]!;
      const verdict = (): Verdict => judge(this.here(slot), this.link(slot), mine, got.era);
      if (MOVED[verdict()] && !game.ready()) return true;
      const v = verdict();
      const how = MOVED[v];
      if (how) game.halt(how);
      this.settle(mine, got.era);
      if (v === 'send') void this.push(slot);
      return true;
    });
  }

  /** 두 저장 가운데 하나를 골랐다. 고르지 않은 것도 서버의 지난 저장에 남긴 뒤에 바꾼다. shown은 고를 때 보여 준 것 */
  choose(slot: number, side: 'here' | 'there', shown: Pick<Clash, 'id' | 'hash' | 'hereAt'>): Promise<Reply<unknown>> {
    return this.queue(async () => {
      const [got, text, mark] = [this.clashes.get(slot), runText(slot), this.account?.mark];
      const stale = { ok: false, why: 'stale' } as const;
      // 지우고 같은 것을 다시 가져왔으면 글은 같아도 저장한 때가 다르다
      const kept = (): boolean => runText(slot) === text && this.link(slot).at === shown.hereAt;
      // 고르는 사이에 어느 쪽이든 또 바뀌었으면 다시 보여 주고 고르게 한다
      if (got?.id !== shown.id || got.text === null || text === null || hashOf(text) !== shown.hash || !kept()) return stale;
      const [mine, next] = [await packText(text), newMark()];
      if (!this.still(mark) || !kept()) return stale;
      const { era } = this.account!;
      const put: Put = { slot, era, after: [got.id], id: next, ...(side === 'here' ? { text: mine, aside: got.text } : { text: got.text, aside: mine }) };
      // 답을 듣지 못해도 서버에 이 기기의 것이 있음을 알아보게 적어 둔다. 계정의 것을 골랐으면 이 기기의 것으로 덮지 않게 적지 않는다
      if (side === 'here' && !this.setLink(slot, { sent: [...this.link(slot).sent, { id: next, hash: hashOf(text) }].slice(-SENT_MAX) })) return { ok: false, why: 'room' };
      const r = await this.ask('put', put);
      if (!this.still(mark)) return r.ok ? stale : r;
      if (side === 'here') {
        // 답을 기다리는 사이에 다른 창에서 더 하거나 지우거나 새로 놓았으면 그것은 그대로 두고 이어서 보낸다
        const waiting = this.link(slot).sent.some((s) => s.id === next);
        this.heard(slot, put, hashOf(text), r);
        if (!r.ok) return r;
        if (waiting) this.setLink(slot, { era, torn: false, newer: false });
        void this.push(slot);
      } else {
        if (!r.ok) return r;
        // 답을 기다리는 사이에 다른 창이 이 칸에 더 했거나 새로 놓았다. 그것은 어디에도 없으므로 지우지 않는다
        if (!kept()) return stale;
        const theirs = { ...got, id: next };
        if (!this.put(theirs, era)) {
          this.clashes.set(slot, theirs);
          return { ok: false, why: 'room' };
        }
      }
      this.clashes.delete(slot);
      return r;
    });
  }

  // ───────── 로그인하지 않고 하던 캐릭터 ─────────

  /** 로그인하지 않고 이 기기에서 하던 캐릭터 */
  guests = (): Run[] => (this.account ? lookingAt(null, loadRuns).filter((r) => r !== null) : []);
  /** 비어 있어 새로 쓸 수 있는 칸. 없으면 -1 */
  get free(): number {
    return loadRuns().findIndex((r, i) => r === null && !this.locked(i));
  }
  get room(): boolean {
    return this.free >= 0;
  }
  /** 계정의 빈 칸으로 옮긴다. 들어가는 만큼만 옮기고 옮긴 수를 돌려준다. 묻는 사이에 다른 창에서 나갔으면 옮기지 않고 null이다 */
  adopt(): number | null {
    if (!this.still(this.account?.mark)) return null;
    let n = 0;
    for (const from of SLOTS) {
      const to = this.free;
      if (to < 0) break;
      const run = lookingAt(null, () => (claim(from, this.tab), loadRun(from)));
      if (!run || !this.place(to, run)) continue;
      lookingAt(null, () => clearRun(from));
      if (n === 0) markRecent(to);
      n += 1;
      void this.push(to);
    }
    return n;
  }
}
