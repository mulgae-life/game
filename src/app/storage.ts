import { keptText, madeOf, matKey } from '../core/craft';
import { risen, slotsOf } from '../core/party';
import { ALONG, SAVE_VERSION, type Run } from '../core/run';
import type { Gear, Hero, MobId } from '../core/types';
import { BESTIARY_IDS } from '../data/bestiary';
import { FIRST, followable } from '../data/buddies';
import { CLASS_IDS, CLASSES } from '../data/classes';
import { GRADES, HABITS, HABIT_IDS, habitIn, knownNo } from '../data/craft';
import { DIFFICULTY_IDS } from '../data/difficulty';
import { ALL_FLOORS, FLOORS } from '../data/floors';
import { CHARMS, GEAR_STATS, RARITY } from '../data/gear';
import { ITEM_IDS } from '../data/items';
import { BOSS_IDS, KING_IDS, MOBS } from '../data/mobs';
import { SKILLS } from '../data/skills';
import { NOTES } from '../data/story/notes';
import { SAVE_SLOTS } from '../net';
import { read, readText, write } from '../store';

/** 보고 있는 칸의 임자. 계정마다 칸을 따로 두어 다른 계정이나 로그인하지 않고 하던 것과 섞이지 않게 한다 */
let whose = '';
export const lookAt = (mark: string | null): void => void (whose = mark === null ? '' : `${mark}:`);
// 같은 주소에 다른 페이지도 함께 올라가므로 이름을 겹치지 않게 짓는다
export const keyFor = (kind: string, slot?: number): string => `last-night:${whose}${kind}${slot === undefined ? '' : `:${slot}`}`;
/** 임자를 잠깐 바꿔 보고 되돌린다 */
export function lookingAt<T>(mark: string | null, work: () => T): T {
  const was = whose;
  lookAt(mark);
  try {
    return work();
  } finally {
    whose = was;
  }
}

const num = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x);
const obj = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null && !Array.isArray(x);
const spot = (p: unknown, f: { w: number; h: number }): boolean => obj(p) && num(p.x) && num(p.y) && p.x >= 0 && p.y >= 0 && p.x < f.w && p.y < f.h;
const texts = (x: unknown): x is string[] => Array.isArray(x) && x.every((v) => typeof v === 'string');
const within = (x: unknown, list: readonly string[]): boolean => typeof x === 'string' && list.includes(x);
const allNums = (x: unknown): boolean => obj(x) && Object.values(x).every(num);
const KNOWN_NOTES = NOTES.map((n) => n.id);
function gear(x: unknown): boolean {
  if (!obj(x) || !num(x.id) || !knownNo(x.id) || !num(x.price) || !num(x.atk) || !within(x.cls, CLASS_IDS) || !within(x.slot, ['weapon', 'armor']) || typeof x.name !== 'string') return false;
  const made = habitIn({ id: x.id });
  return !made || HABITS[made.id].slot === x.slot;
}
/** 넣어 둔 장비를 적은 글. 만든 것은 넣어 두지 않고, 글이 조금이라도 다르면 꺼낼 때 지워지지 않아 둘로 는다 */
function keptGear(text: string): boolean {
  try {
    const g = JSON.parse(text) as Gear;
    return gear(g) && !habitIn(g) && RARITY[g.rarity] !== undefined && GEAR_STATS.every((k) => num(g[k])) && JSON.stringify(g) === text;
  } catch (e) {
    if (e instanceof SyntaxError) return false;
    throw e;
  }
}
/** 만든 장비마다 지나온 날과 세기가 있고, 가진 재료를 셀 수 있는지 */
const crafts = (tally: Record<string, number>, loop: number): boolean =>
  HABIT_IDS.every((id) => {
    const [made, mats] = [madeOf({ tally }, id), tally[matKey(id)] ?? 0];
    return (!made || (Number.isInteger(made.day) && made.day > 0 && made.day <= loop && GRADES.includes(made.grade))) && Number.isInteger(mats) && mats >= 0;
  });

function hero(h: unknown): boolean {
  if (!obj(h) || !within(h.cls, CLASS_IDS) || typeof h.uid !== 'string' || typeof h.name !== 'string') return false;
  if (!num(h.level) || !num(h.exp) || !num(h.hp) || !num(h.mp) || !obj(h.mastery) || !allNums(h.forge) || ![0, 1, 2].includes(h.rank as number)) return false;
  if (!texts(h.slots) || h.slots.length < 1 || h.slots.length > slotsOf(h as unknown as Hero) || !h.slots.every((s) => SKILLS[s as keyof typeof SKILLS]?.cls === h.cls)) return false;
  if (h.slots.includes(CLASSES[(h as unknown as Hero).cls].rise.skill) && !risen(h as unknown as Hero)) return false;
  if (h.charm !== null && !within(h.charm, Object.keys(CHARMS))) return false;
  return [h.weapon, h.armor].every((g) => g === null || (gear(g) && (g as { cls: unknown }).cls === h.cls));
}

// 지도에 놓인 것들. 이름이 지금 판에 없으면 그리다가 멈춘다
const group = (g: unknown): boolean => obj(g) && typeof g.boss === 'boolean' && texts(g.mobs) && g.mobs.length > 0 && g.mobs.every((m) => within(m, Object.keys(MOBS)));
const chest = (c: unknown): boolean => obj(c) && typeof c.open === 'boolean' && typeof c.mimic === 'boolean';
const stop = (s: unknown): boolean => obj(s) && within(s.kind, ['note', 'spring', 'cairn', 'peddler', 'tale']) && (s.kind !== 'note' || within(s.note, KNOWN_NOTES)) && (s.kind !== 'tale' || typeof s.tale === 'string');
const prop = (p: unknown): boolean => obj(p) && typeof p.kind === 'string' && num(p.x) && num(p.y);

function field(f: unknown, pos: unknown): boolean {
  if (!obj(f) || !num(f.w) || !num(f.h)) return false;
  const cells = f.w * f.h;
  const size = { w: f.w, h: f.h };
  if (![f.wall, f.block, f.water].every((a) => Array.isArray(a) && a.length === cells)) return false;
  const every = (list: unknown, test: (x: unknown) => boolean): boolean => Array.isArray(list) && list.every(test);
  const placed = (x: unknown): boolean => spot(x, size);
  if (!every(f.groups, (g) => placed(g) && group(g)) || !every(f.chests, (c) => placed(c) && chest(c)) || !every(f.spots, (s) => placed(s) && stop(s)) || !every(f.props, prop)) return false;
  if (f.exit !== null && !spot(f.exit, size)) return false;
  if (f.mate !== null && !(spot(f.mate, size) && obj(f.mate) && within(f.mate.cls, CLASS_IDS))) return false;
  return spot(f.start, size) && spot(pos, size);
}

/** 길동무가 될 수 있는 몹 */
const PALS: string[] = [FIRST.mob, ...BESTIARY_IDS.filter(followable)];
/** 사귄 길동무마다 정이 있고, 데리고 다니는 것은 그 가운데 하나뿐인지. 길동무를 아는 판에는 첫 길동무가 꼭 있다 */
function pals(tally: Record<string, number>, flags: string[]): boolean {
  const mine = Object.keys(tally).filter((k) => k.startsWith(ALONG));
  const along = flags.filter((f) => f.startsWith(ALONG));
  if (flags.includes('scene:buddy') && !mine.includes(ALONG + FIRST.mob)) return false;
  return mine.every((k) => PALS.includes(k.slice(ALONG.length)) && Number.isInteger(tally[k]) && tally[k]! > 0) && along.length <= 1 && along.every((f) => mine.includes(f));
}

/** 저장본이 지금 규칙으로 이어서 할 수 있는 모양인지 */
export function isRun(x: unknown): x is Run {
  if (!obj(x) || x.version !== SAVE_VERSION) return false;
  const { party, bag, loot, rng, depth, reached } = x;
  if (!num(depth) || !ALL_FLOORS[depth] || !num(reached) || !FLOORS[reached] || !num(x.loop) || !num(x.coins) || !num(x.momentum) || !num(x.seconds)) return false;
  if (!within(x.place, ['town', 'field']) || !within(x.difficulty, DIFFICULTY_IDS)) return false;
  if (!Array.isArray(party) || party.length < 1 || party.length > CLASS_IDS.length || !party.every(hero)) return false;
  if (new Set(party.map((h: { cls: string }) => h.cls)).size !== party.length) return false;
  if (!obj(bag) || !num(bag.acorn) || !ITEM_IDS.every((id) => num(bag[id])) || !obj(rng) || !num(rng.s)) return false;
  // 쓸 사람이 없는 장비가 남아 있으면 이어할 때마다 전리품 창에서 멈춘다
  if (!Array.isArray(loot) || !loot.every((g) => gear(g) && party.some((h: { cls: string }) => h.cls === g.cls))) return false;
  if (!texts(x.beaten) || !x.beaten.every((b) => within(b, [...BOSS_IDS, ...KING_IDS])) || !texts(x.charms) || !x.charms.every((c) => within(c, Object.keys(CHARMS)))) return false;
  if (!texts(x.notes) || !texts(x.replied) || ![...x.notes, ...x.replied].every((n) => KNOWN_NOTES.includes(n))) return false;
  if (!texts(x.feats) || !texts(x.flags) || !obj(x.quests) || !allNums(x.tally)) return false;
  if (!pals(x.tally as Record<string, number>, x.flags) || !crafts(x.tally as Record<string, number>, x.loop)) return false;
  if (!x.flags.map(keptText).every((t) => t === null || keptGear(t))) return false;
  if (x.wish !== null && !(obj(x.wish) && within(x.wish.kind, ['atk', 'def', 'exp']) && num(x.wish.left))) return false;
  return field(x.field, x.pos);
}

/** 이미 공개한 뒤에 새로 지은 이름. 저장본에는 옛 이름이 글자로 남아 있어 읽을 때 바꾼다 */
const NEW_GEAR: Record<string, string> = { '환두대도': '고리자루칼', '참마도': '사인검', '홍옥 지팡이': '산호 지팡이', '도깨비옷': '반달옷', '청동 방울': '달무리 불진', '금강저': '보리수 불진' };
const NEW_MOBS: Record<string, MobId> = { rabbit: 'hopper' };

function renameGear(run: Run): Run {
  for (const g of [...run.loot, ...run.party.flatMap((h) => [h.weapon, h.armor])]) {
    const old = Object.keys(NEW_GEAR).find((name) => g?.name.endsWith(name));
    if (g && old) g.name = g.name.slice(0, -old.length) + NEW_GEAR[old];
  }
  return run;
}

/** 지도의 무리와, 만나고 이긴 횟수에 남은 옛 몹. 없는 몹이 든 판은 거르므로 모양을 따지기 전에 바꾼다 */
function renameMobs(x: unknown): void {
  if (!obj(x) || x.version !== SAVE_VERSION || !obj(x.field) || !obj(x.tally)) return;
  for (const g of Array.isArray(x.field.groups) ? x.field.groups : []) if (obj(g) && texts(g.mobs)) g.mobs = g.mobs.map((m) => NEW_MOBS[m] ?? m);
  for (const [old, mob] of Object.entries(NEW_MOBS)) {
    for (const what of ['meet', 'kill']) {
      const n = x.tally[`${what}:${old}`];
      if (n === undefined) continue;
      x.tally[`${what}:${mob}`] = n;
      delete x.tally[`${what}:${old}`];
    }
  }
}

/** 저장본이나 옮기기 글에서 읽은 것을 지금 판으로 되살린다. 이어서 할 수 없는 모양이면 null */
export function revive(x: unknown): Run | null {
  renameMobs(x);
  return isRun(x) ? renameGear(x) : null;
}

export const saveRun = (slot: number, run: Run): boolean => write(keyFor('slot', slot), run);
export const clearRun = (slot: number): boolean => write(keyFor('slot', slot), null);
/** 칸에 적힌 글 그대로 */
export const runText = (slot: number): string | null => readText(keyFor('slot', slot));

/** 이번에 열면서 치워 둔 저장본이 있는지 */
let shelved = false;
export const hasShelved = (): boolean => shelved;

export function loadRun(slot: number): Run | null {
  const data = read(keyFor('slot', slot));
  if (data === null) return null;
  const run = revive(data);
  if (run) return run;
  // 새 캐릭터가 이 칸을 덮어써도 잃지 않게 옮겨 둔다
  console.warn(`${slot + 1}번 칸의 저장본이 지금 판과 맞지 않아 따로 치워 둡니다`);
  if (write(keyFor('old', slot), data)) clearRun(slot);
  shelved = true;
  return null;
}

/** 이 브라우저에 저장할 수 있는지. 사생활 보호 창이나 앱 안의 창은 막아 두기도 한다 */
export const canSave = (): boolean => write('last-night:probe', 1);

/** 이 칸을 지금 이 창에서 하고 있다고 적는다. 창마다 다른 표를 쓴다 */
export const claim = (slot: number, tab: string): boolean => write(keyFor('owner', slot), tab);

/** 그 뒤에 다른 창이 이 칸을 이어서 하는지. 표를 읽을 수 없으면 아니라고 본다 */
export function taken(slot: number, tab: string): boolean {
  const owner = read(keyFor('owner', slot));
  return owner !== null && owner !== tab;
}

/** 마지막으로 하던 칸 */
export function recentSlot(): number | null {
  const n = read(keyFor('recent'));
  return num(n) && Number.isInteger(n) && n >= 0 && n < SAVE_SLOTS ? n : null;
}
export const markRecent = (slot: number): boolean => write(keyFor('recent'), slot);

export const loadRuns = (): (Run | null)[] => Array.from({ length: SAVE_SLOTS }, (_, i) => loadRun(i));

/** 이어서 할 칸. 마지막으로 하던 캐릭터를 지웠으면 남은 것 가운데 앞의 것이고, 하나도 없으면 null이다 */
export function slotToResume(saves: readonly (Run | null)[]): number | null {
  const recent = recentSlot();
  if (recent !== null && saves[recent]) return recent;
  const first = saves.findIndex((s) => s !== null);
  return first < 0 ? null : first;
}
