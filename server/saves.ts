import { SAVE_MAX, SAVE_SLOTS, SAVE_TEXT, SENT_MAX, type Kept, type Put, type Shelf } from '../src/net';
import { eraOf, within, type Db } from './db';
import { refuse } from './refuse';

const [MINUTE, HOUR, DAY] = [60_000, 3600_000, 24 * 3600_000];
/** 덮어쓴 저장을 솎는 간격. 얼마나 지난 것까지는 얼마에 하나씩 남긴다. 그보다 오래된 것은 지운다 */
const THIN: readonly { until: number; gap: number }[] = [
  { until: HOUR, gap: 15 * MINUTE },
  { until: DAY, gap: 4 * HOUR },
  { until: 14 * DAY, gap: DAY },
];
/** 두 저장 가운데 고르지 않은 것은 솎지 않고 이만큼, 많아야 TORN_MAX벌 둔다 */
const TORN = 30 * DAY;
const TORN_MAX = 20;
/** 한 칸에서 솎고 남기는 지난 저장의 크기를 모두 합친 끝(글자). 넘으면 오래된 것부터 지운다 */
const BULK = 400_000;

const isMark = (x: unknown): x is string => typeof x === 'string' && /^[\w-]{8,40}$/.test(x);
const isText = (x: unknown): x is string => typeof x === 'string' && x.length <= SAVE_MAX && SAVE_TEXT.test(x);

/** 덮어쓰거나 고르지 않아 물러난 저장 */
export interface Past {
  n: number;
  /** 물러난 때(ms). 오래 두었다가 덮어쓴 것도 그때부터 센다 */
  at: number;
  text: string;
}

/** 바깥에서 온 것이 칸에 적을 꼴인지 */
export function readPut(x: Record<string, unknown>): Put {
  const { slot, era, after, id, text, aside } = x;
  if (!isSlot(slot) || typeof era !== 'string' || era.length > 40 || !isMark(id)) throw refuse('bad');
  if (!Array.isArray(after) || after.length > SENT_MAX + 1 || !after.every((a) => a === '' || isMark(a))) throw refuse('bad');
  if (text !== null && !isText(text)) throw refuse('bad');
  if (aside !== undefined && !isText(aside)) throw refuse('bad');
  return { slot, era, after: after as string[], id, text, ...(aside === undefined ? {} : { aside }) };
}
export const isSlot = (x: unknown): x is number => typeof x === 'number' && Number.isInteger(x) && x >= 0 && x < SAVE_SLOTS;

export class Saves {
  private readonly db: Db;
  private readonly now: () => number;
  constructor(db: Db, now: () => number = Date.now) {
    this.db = db;
    this.now = now;
  }

  /** by는 묻는 기기의 세션이다 */
  shelf(account: number, by: Uint8Array | null = null): Omit<Shelf, 'name'> {
    return { era: eraOf(this.db), saves: this.db.prepare('SELECT s.slot, s.id, s.at, s.text, l.id AS mine FROM saves s LEFT JOIN lasts l ON l.session = ? AND l.slot = s.slot WHERE s.account = ? ORDER BY s.slot').all(by, account) as unknown as Kept[] };
  }

  /** 서버에 있는 것이 보낸 쪽이 아는 저장일 때만 받는다. 지울 때는 text가 null이다. tight면 자리가 모자라 덮어쓴 것을 남기지 않는다. by는 보낸 기기의 세션이다 */
  put(account: number, { slot, era, after, id, text, aside }: Put, tight = false, by: Uint8Array | null = null): Pick<Kept, 'id' | 'at'> {
    return within(this.db, () => {
      const old = this.db.prepare('SELECT slot, id, at, text FROM saves WHERE account = ? AND slot = ?').get(account, slot) as unknown as Kept | undefined;
      // 답을 받지 못해 다시 보낸 것이다
      if (old?.id === id) return { id, at: old.at };
      if (era !== eraOf(this.db) || !after.includes(old?.id ?? '')) throw refuse('stale');
      const at = this.now();
      // 고른 것이 서버에 있던 것이면 물러나는 것은 기기의 것뿐이다
      if (old?.text && old.text !== text && (!tight || old.text === aside)) this.retire(account, slot, at, old.text, old.text === aside);
      if (aside !== undefined && aside !== old?.text) this.retire(account, slot, at, aside, true);
      this.thin(account, slot);
      this.db.prepare('INSERT INTO saves(account, slot, id, at, text) VALUES (?, ?, ?, ?, ?) ON CONFLICT(account, slot) DO UPDATE SET id = excluded.id, at = excluded.at, text = excluded.text').run(account, slot, id, at, text);
      if (by) this.db.prepare('INSERT INTO lasts(session, slot, id) VALUES (?, ?, ?) ON CONFLICT(session, slot) DO UPDATE SET id = excluded.id').run(by, slot, id);
      return { id, at };
    });
  }

  private retire(account: number, slot: number, at: number, text: string, torn: boolean): void {
    this.db.prepare('INSERT INTO past(account, slot, at, torn, text) VALUES (?, ?, ?, ?, ?)').run(account, slot, at, Number(torn), text);
  }

  private thin(account: number, slot: number): void {
    const now = this.now();
    const all = this.db.prepare('SELECT n, at, torn, length(text) AS size FROM past WHERE account = ? AND slot = ? ORDER BY n').all(account, slot) as { n: number; at: number; torn: number; size: number }[];
    const cut = this.db.prepare('DELETE FROM past WHERE n = ?');
    const torn = all.filter((x) => x.torn && now - x.at < TORN).slice(-TORN_MAX);
    // 시간을 정해진 자리에서 나누고 자리마다 맨 앞의 것을 남긴다. 바로 앞의 것과 견주면 자주 저장할 때 하나도 남지 않는다
    const seen = new Set<string>();
    const thinned = all.filter((x) => !x.torn).filter((x, i, plain) => {
      const gap = THIN.find((t) => now - x.at < t.until)?.gap;
      if (gap === undefined) return i === plain.length - 1;
      const seat = `${gap} ${Math.floor(x.at / gap)}`;
      const first = !seen.has(seat);
      seen.add(seat);
      return first || i === plain.length - 1;
    });
    let size = 0;
    const left = new Set([...torn, ...thinned.reverse().filter((x) => (size += x.size) <= BULK)].map((x) => x.n));
    for (const x of all) if (!left.has(x.n)) cut.run(x.n);
  }

  past(account: number, slot: number): Past[] {
    return this.db.prepare('SELECT n, at, text FROM past WHERE account = ? AND slot = ? ORDER BY n DESC').all(account, slot) as unknown as Past[];
  }
}
