import { SAVE_VERSION, type Run } from '../core/run';
import { CLASS_IDS } from '../data/classes';
import { FLOORS } from '../data/floors';

// 같은 주소에 다른 페이지도 함께 올라가므로 이름을 겹치지 않게 짓는다
const RUN_KEY = 'hunting-demo:run';
const SWITCH_KEY = 'hunting-demo:switches';

const num = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x);
const obj = (x: unknown): x is Record<string, unknown> => typeof x === 'object' && x !== null;

/** 저장본이 지금 규칙으로 이어서 할 수 있는 모양인지 */
export function isRun(x: unknown): x is Run {
  if (!obj(x) || x.version !== SAVE_VERSION) return false;
  const { party, field, pos, bag, loot, rng, depth, reached, loop, coins } = x;
  if (!num(depth) || !FLOORS[depth] || !num(reached) || !FLOORS[reached] || !num(loop) || !num(coins)) return false;
  if (!Array.isArray(party) || party.length < 1 || party.length > CLASS_IDS.length) return false;
  if (!party.every((h) => obj(h) && CLASS_IDS.some((c) => c === h.cls) && num(h.level) && num(h.hp) && num(h.mp) && obj(h.mastery))) return false;
  if (!obj(bag) || !num(bag.meat) || !num(bag.wine) || !num(bag.acorn) || !obj(rng) || !num(rng.s)) return false;
  // 쓸 사람이 없는 장비가 남아 있으면 이어할 때마다 전리품 창에서 멈춘다
  if (!Array.isArray(loot) || !loot.every((g) => obj(g) && num(g.price) && party.some((h) => h.cls === g.cls))) return false;
  if (!obj(field) || !num(field.w) || !num(field.h) || !obj(pos) || !num(pos.x) || !num(pos.y)) return false;
  const cells = field.w * field.h;
  if (!Array.isArray(field.wall) || field.wall.length !== cells || !Array.isArray(field.block) || field.block.length !== cells) return false;
  return Array.isArray(field.groups) && Array.isArray(field.chests) && Array.isArray(field.props) && pos.x >= 0 && pos.y >= 0 && pos.x < field.w && pos.y < field.h;
}

function parse(text: string): unknown {
  try {
    return JSON.parse(text) as unknown;
  } catch (e) {
    if (e instanceof SyntaxError) return null;
    throw e;
  }
}

/** 앱 안 브라우저 가운데는 저장소를 꺼 두어 null인 것도 있다 */
function store(): Storage {
  const s = window.localStorage as Storage | null;
  if (!s) throw new DOMException('저장소가 꺼져 있습니다', 'NotSupportedError');
  return s;
}

/** 브라우저가 저장소를 막아 두면 접근만으로도 예외가 난다. 그때는 저장 없이 계속하도록 false를 돌려준다 */
function write(key: string, value: unknown): boolean {
  try {
    store().setItem(key, JSON.stringify(value));
    return true;
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
    console.warn('저장하지 못했습니다', e.name);
    return false;
  }
}

function read(key: string): unknown {
  try {
    const text = store().getItem(key);
    return text === null ? null : parse(text);
  } catch (e) {
    if (!(e instanceof DOMException)) throw e;
    console.warn('저장된 것을 읽지 못했습니다', e.name);
    return null;
  }
}

export const saveRun = (run: Run): boolean => write(RUN_KEY, run);

export function loadRun(): Run | null {
  const data = read(RUN_KEY);
  if (data === null) return null;
  if (isRun(data)) return data;
  console.warn('저장본의 모양이 지금 판과 맞지 않아 쓰지 않습니다');
  return null;
}

export interface SavedSwitches {
  command: boolean;
  fast: boolean;
}

export const saveSwitches = (s: SavedSwitches): boolean => write(SWITCH_KEY, { command: s.command, fast: s.fast });

export function loadSwitches(): SavedSwitches {
  const data = read(SWITCH_KEY);
  return { command: obj(data) && data.command === true, fast: obj(data) && data.fast === true };
}
