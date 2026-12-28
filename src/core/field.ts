import { DEN_PROPS, type ShapeId } from '../data/dens';
import { FLOORS, REGIONS, type FloorDef, type PropKind } from '../data/floors';
import { chance, int, pick, shuffle, type Rng } from './rng';
import type { ClassId, Dir, MobId, Pt } from './types';

export interface Prop extends Pt {
  kind: PropKind;
}

/** 싸우지 않고 들르는 곳 */
export interface Spot extends Pt {
  kind: 'note' | 'spring' | 'cairn' | 'peddler' | 'tale';
  /** 쪽지 번호 */
  note?: string;
  /** 곁 이야기의 단계. 어디까지 했는지는 깃발이 알고, 이것은 놓인 자리일 뿐이다 */
  tale?: string;
  used: boolean;
}

export interface Chest extends Pt {
  open: boolean;
  /** 열면 속에 숨어 있던 것이 덤벼든다 */
  mimic: boolean;
}

export interface MobGroup extends Pt {
  id: number;
  mobs: MobId[];
  boss: boolean;
  dir: Dir;
  /** 쫓아오는 중인지 */
  chasing: boolean;
  /** 달아난 뒤 다시 덤비기까지 남은 걸음 */
  calm: number;
}

export interface Field {
  w: number;
  h: number;
  /** 1이면 벽 */
  wall: number[];
  /** 1이면 소품이 막고 있음 */
  block: number[];
  /** 1이면 물. block이 0이면 디딤이 놓여 건너갈 수 있다 */
  water: number[];
  start: Pt;
  exit: Pt | null;
  props: Prop[];
  chests: Chest[];
  spots: Spot[];
  groups: MobGroup[];
  mate: (Pt & { cls: ClassId }) | null;
}

export const DIRS: Record<Dir, Pt> = { up: { x: 0, y: -1 }, down: { x: 0, y: 1 }, left: { x: -1, y: 0 }, right: { x: 1, y: 0 } };
const ALL_DIRS: Dir[] = ['up', 'down', 'left', 'right'];

export const at = (f: Pick<Field, 'w'>, x: number, y: number): number => y * f.w + x;
export const inside = (f: Pick<Field, 'w' | 'h'>, x: number, y: number): boolean => x >= 0 && y >= 0 && x < f.w && y < f.h;
export const walkable = (f: Field, x: number, y: number): boolean => inside(f, x, y) && !f.wall[at(f, x, y)] && !f.block[at(f, x, y)];
export const dist = (a: Pt, b: Pt): number => Math.abs(a.x - b.x) + Math.abs(a.y - b.y);

/** 물 위에 놓인 디딤인지 */
export const isFord = (f: Field, x: number, y: number): boolean => inside(f, x, y) && f.water[at(f, x, y)] === 1 && f.block[at(f, x, y)] === 0;

/** 시작점에서 각 칸까지의 걸음 수. 갈 수 없으면 -1 */
export function flood(f: Field, from: Pt): number[] {
  const d = new Array<number>(f.w * f.h).fill(-1);
  d[at(f, from.x, from.y)] = 0;
  const q: Pt[] = [from];
  for (let i = 0; i < q.length; i++) {
    const p = q[i]!;
    for (const k of ALL_DIRS) {
      const x = p.x + DIRS[k].x;
      const y = p.y + DIRS[k].y;
      if (!walkable(f, x, y) || d[at(f, x, y)] !== -1) continue;
      d[at(f, x, y)] = d[at(f, p.x, p.y)]! + 1;
      q.push({ x, y });
    }
  }
  return d;
}

/** 눌러서 이동할 때의 길. 못 가는 칸을 누르면 가장 가까운 갈 수 있는 칸까지 간다 */
export function pathTo(f: Field, from: Pt, to: Pt): Dir[] {
  const back = flood(f, from);
  let goal: Pt | null = null;
  if (inside(f, to.x, to.y) && back[at(f, to.x, to.y)]! >= 0) goal = to;
  else {
    let best = Infinity;
    for (let y = Math.max(0, to.y - 3); y <= Math.min(f.h - 1, to.y + 3); y++) {
      for (let x = Math.max(0, to.x - 3); x <= Math.min(f.w - 1, to.x + 3); x++) {
        const steps = back[at(f, x, y)]!;
        if (steps < 0) continue;
        const score = dist({ x, y }, to) * 100 + steps;
        if (score < best) {
          best = score;
          goal = { x, y };
        }
      }
    }
  }
  if (!goal) return [];
  const path: Dir[] = [];
  let cur = goal;
  while (cur.x !== from.x || cur.y !== from.y) {
    const n = back[at(f, cur.x, cur.y)]!;
    const step = ALL_DIRS.find((k) => {
      const x = cur.x - DIRS[k].x;
      const y = cur.y - DIRS[k].y;
      return inside(f, x, y) && back[at(f, x, y)] === n - 1;
    });
    if (!step) return [];
    path.unshift(step);
    cur = { x: cur.x - DIRS[step].x, y: cur.y - DIRS[step].y };
  }
  return path;
}

/** 길을 다 걸었을 때 서는 칸 */
export const endOf = (from: Pt, path: Dir[]): Pt => path.reduce((p, k) => ({ x: p.x + DIRS[k].x, y: p.y + DIRS[k].y }), from);

/** 몹에게 부딪히지 않고 돌아가는 길. 돌아갈 데가 없으면 가장 가까운 길이다 */
export function detour(f: Field, from: Pt, to: Pt): Dir[] {
  const straight = pathTo(f, from, to);
  const block = [...f.block];
  for (const g of f.groups) block[at(f, g.x, g.y)] = 1;
  const around = pathTo({ ...f, block }, from, to);
  return dist(endOf(from, around), to) <= dist(endOf(from, straight), to) ? around : straight;
}

/** 무리를 쫓아가는 길. 고르지 않은 주인에게 부딪히거나 문을 밟고 나가지 않게 비켜 간다. 비켜 갈 데가 없으면 갈 수 있는 데까지만 간다 */
export function pursue(f: Field, from: Pt, prey: MobGroup): Dir[] {
  const block = [...f.block];
  const avoid = [...f.groups.filter((g) => g.boss), ...(f.exit ? [f.exit] : [])].filter((p) => p.x !== prey.x || p.y !== prey.y);
  for (const p of avoid) block[at(f, p.x, p.y)] = 1;
  return pathTo({ ...f, block }, from, prey);
}

// ───────── 지도 만들기 ─────────

export function blank(w: number, h: number, wall: number): Field {
  return { w, h, wall: new Array<number>(w * h).fill(wall), block: new Array<number>(w * h).fill(0), water: new Array<number>(w * h).fill(0), start: { x: 0, y: 0 }, exit: null, props: [], chests: [], spots: [], groups: [], mate: null };
}

export function put(f: Field, kind: PropKind, x: number, y: number, solid = true): void {
  f.props.push({ kind, x, y });
  if (solid) f.block[at(f, x, y)] = 1;
}

/** 길목이 막혔는지 확인하면서 소품을 놓는다 */
function scatter(r: Rng, f: Field, kinds: PropKind[], count: number, keep: Pt[]): void {
  let left = count;
  for (let tries = 0; tries < count * 12 && left > 0; tries++) {
    const x = int(r, 1, f.w - 2);
    const y = int(r, 2, f.h - 2);
    if (!walkable(f, x, y) || keep.some((k) => dist(k, { x, y }) < 3)) continue;
    // 상하좌우가 모두 트인 곳에만 놓으면 통로를 막지 않는다
    if (!ALL_DIRS.every((k) => walkable(f, x + DIRS[k].x, y + DIRS[k].y))) continue;
    if (!walkable(f, x - 1, y - 1) || !walkable(f, x + 1, y - 1) || !walkable(f, x - 1, y + 1) || !walkable(f, x + 1, y + 1)) continue;
    put(f, pick(r, kinds), x, y);
    left--;
  }
}

/** 둘레만 벽인 땅 */
function framed(d: FloorDef): Field {
  const f = blank(d.w, d.h, 0);
  for (let y = 0; y < d.h; y++) {
    for (let x = 0; x < d.w; x++) {
      const edge = Math.min(x, d.w - 1 - x, y, d.h - 1 - y);
      if (edge === 0 || (edge === 1 && y <= 1)) f.wall[at(f, x, y)] = 1;
    }
  }
  return f;
}

/** 물을 채우거나(wet) 다시 뭍으로 만든다. 벽은 그대로 둔다 */
function drown(f: Field, x0: number, y0: number, w: number, h: number, wet = 1): void {
  for (let y = y0; y < y0 + h; y++) {
    for (let x = x0; x < x0 + w; x++) {
      if (!inside(f, x, y) || f.wall[at(f, x, y)]) continue;
      f.water[at(f, x, y)] = wet;
      f.block[at(f, x, y)] = wet;
    }
  }
}

interface Room { x: number; y: number; w: number; h: number }
const mid = (o: Room): Pt => ({ x: Math.floor(o.x + o.w / 2), y: Math.floor(o.y + o.h / 2) });

/** 서로 떨어진 네모를 위에서부터 차례대로 늘어놓는다. gap은 사이에 띄우는 칸 */
function roomsIn(r: Rng, d: FloorDef, wide: [number, number], tall: [number, number], gap: Pt): Room[] {
  const rooms: Room[] = [];
  for (let tries = 0; tries < 160 && rooms.length < 8; tries++) {
    const w = int(r, ...wide);
    const h = int(r, ...tall);
    const x = int(r, 1, d.w - w - 2);
    const y = int(r, 3, d.h - h - 2);
    if (rooms.some((o) => x < o.x + o.w + gap.x && o.x < x + w + gap.x && y < o.y + o.h + gap.y && o.y < y + h + gap.y)) continue;
    rooms.push({ x, y, w, h });
  }
  return rooms.sort((a, b) => a.y + a.x * 0.4 - (b.y + b.x * 0.4));
}

/** 벽을 파낸다. 가장자리와, 앞면이 들어갈 위쪽 두 줄은 남긴다 */
function dig(f: Field, x0: number, y0: number, w: number, h: number): void {
  for (let y = y0; y < y0 + h; y++) for (let x = x0; x < x0 + w; x++) if (x > 0 && y > 2 && x < f.w - 1 && y < f.h - 1) f.wall[at(f, x, y)] = 0;
}

/** 위아래로 얇은 벽은 앞면을 그릴 수 없으므로 파낸다 */
function thin(f: Field): void {
  for (let pass = 0; pass < 2; pass++) {
    for (let y = 3; y < f.h - 2; y++) {
      for (let x = 1; x < f.w - 1; x++) {
        if (f.wall[at(f, x, y)] && !f.wall[at(f, x, y - 1)] && (!f.wall[at(f, x, y + 1)] || !f.wall[at(f, x, y + 2)])) {
          f.wall[at(f, x, y)] = 0;
          if (!f.wall[at(f, x, y + 2)]) f.wall[at(f, x, y + 1)] = 0;
        }
      }
    }
  }
}

/** 방을 차례대로 잇고, 넷 이상이면 한 바퀴 돌 수 있게 하나를 더 잇는다 */
function chain(rooms: Room[], link: (a: Pt, b: Pt) => void): void {
  for (let i = 1; i < rooms.length; i++) link(mid(rooms[i - 1]!), mid(rooms[i]!));
  if (rooms.length > 3) link(mid(rooms[0]!), mid(rooms[rooms.length - 2]!));
}

function openField(r: Rng, d: FloorDef): Field {
  const f = framed(d);
  // 위쪽과 옆에 절벽을 들쭉날쭉하게 내민다
  for (let i = 0; i < 7; i++) {
    const w = int(r, 2, 5);
    const h = int(r, 1, 3);
    const side = int(r, 0, 2);
    const x0 = side === 0 ? int(r, 1, d.w - w - 1) : side === 1 ? 1 : d.w - 1 - w;
    const y0 = side === 0 ? 2 : int(r, 5, d.h - 8);
    for (let y = y0; y < y0 + h + 1; y++) for (let x = x0; x < x0 + w; x++) if (inside(f, x, y)) f.wall[at(f, x, y)] = 1;
  }
  return f;
}

function caveField(r: Rng, d: FloorDef): Field {
  const f = blank(d.w, d.h, 1);
  // 벽 앞면이 두 칸 높이라 위아래 방 사이를 넉넉히 띄운다
  const rooms = roomsIn(r, d, [5, 8], [4, 6], { x: 2, y: 4 });
  for (const o of rooms) dig(f, o.x, o.y, o.w, o.h);
  chain(rooms, (a, b) => {
    dig(f, Math.min(a.x, b.x), a.y, Math.abs(a.x - b.x) + 2, 2);
    dig(f, b.x, Math.min(a.y, b.y), 2, Math.abs(a.y - b.y) + 2);
  });
  thin(f);
  return f;
}

/** 나무가 빽빽한 사이로 둥근 빈터가 있고, 굽은 오솔길이 빈터를 잇는다 */
function woodField(r: Rng, d: FloorDef): Field {
  const f = blank(d.w, d.h, 1);
  const rooms = roomsIn(r, d, [7, 10], [6, 8], { x: 1, y: 3 });
  for (const o of rooms) {
    const [cx, cy] = [o.x + (o.w - 1) / 2, o.y + (o.h - 1) / 2];
    for (let y = o.y; y < o.y + o.h; y++) for (let x = o.x; x < o.x + o.w; x++) if (((x - cx) / (o.w / 2)) ** 2 + ((y - cy) / (o.h / 2)) ** 2 <= 1.05) dig(f, x, y, 1, 1);
  }
  // 남은 거리에 견주어 가로와 세로를 섞어 걸으면 길이 비스듬히 굽는다
  chain(rooms, (a, b) => {
    const p = { ...a };
    while (dist(p, b) > 0) {
      const [dx, dy] = [b.x - p.x, b.y - p.y];
      const across = chance(r, Math.abs(dx) / dist(p, b));
      const stride = Math.min(int(r, 1, 3), Math.abs(across ? dx : dy));
      for (let i = 0; i < stride; i++) {
        if (across) p.x += Math.sign(dx);
        else p.y += Math.sign(dy);
        dig(f, p.x, p.y, 2, 2);
      }
    }
  });
  thin(f);
  return f;
}

/** 물 위에 섬이 떠 있고 디딤이 섬을 잇는다 */
function isleField(r: Rng, d: FloorDef): Field {
  const f = framed(d);
  drown(f, 0, 0, d.w, d.h);
  const rooms = roomsIn(r, d, [7, 10], [6, 8], { x: 2, y: 2 });
  for (const o of rooms) {
    drown(f, o.x, o.y, o.w, o.h, 0);
    // 모서리를 깎아 둥글게 만든다
    for (const [x, y, dx, dy] of [[o.x, o.y, 1, 1], [o.x + o.w - 1, o.y, -1, 1], [o.x, o.y + o.h - 1, 1, -1], [o.x + o.w - 1, o.y + o.h - 1, -1, -1]] as const) {
      drown(f, x, y, 1, 1);
      if (chance(r, 0.6)) drown(f, x + dx, y, 1, 1);
      if (chance(r, 0.6)) drown(f, x, y + dy, 1, 1);
    }
  }
  const step = (x: number, y: number): void => {
    if (inside(f, x, y) && f.water[at(f, x, y)]) f.block[at(f, x, y)] = 0;
  };
  const link = (a: Pt, b: Pt): void => {
    for (let x = Math.min(a.x, b.x); x <= Math.max(a.x, b.x); x++) step(x, a.y);
    for (let y = Math.min(a.y, b.y); y <= Math.max(a.y, b.y); y++) step(b.x, y);
  };
  // 저마다 앞서 놓인 섬 가운데 가까운 것과 잇는다. 마지막 섬에는 길이 둘이다
  rooms.forEach((o, i) => {
    const near = rooms.slice(0, i).sort((a, b) => dist(mid(a), mid(o)) - dist(mid(b), mid(o)));
    for (const to of near.slice(0, i === rooms.length - 1 ? 2 : 1)) link(mid(to), mid(o));
  });
  return f;
}

/** 논두렁이 바둑판처럼 이어지고 그 사이마다 물을 댄 논이 있다 */
function paddyField(r: Rng, d: FloorDef): Field {
  const f = framed(d);
  for (let y = 5; y <= d.h - 7; ) {
    const h = int(r, 3, 4);
    for (let x = int(r, 2, 4); x <= d.w - 6; ) {
      const w = Math.min(int(r, 4, 7), d.w - 3 - x);
      // 물을 대지 않은 논은 마당이 되고, 넓은 논에는 가운데로 발판이 놓인다
      if (chance(r, 0.76)) {
        drown(f, x, y, w, h);
        if (w >= 5 && chance(r, 0.4)) for (let i = 0; i < h; i++) f.block[at(f, x + Math.floor(w / 2), y + i)] = 0;
      }
      x += w + int(r, 2, 3);
    }
    y += h + int(r, 2, 3);
  }
  return f;
}

/** 늪에 못을 판다. 둘레가 모두 트인 자리에만 놓아 길을 막지 않는다 */
function flooded(r: Rng, f: Field, count: number, keep: Pt[]): void {
  const dry = (x0: number, y0: number, w: number, h: number): boolean => {
    for (let y = y0 - 1; y <= y0 + h; y++) for (let x = x0 - 1; x <= x0 + w; x++) if (!walkable(f, x, y)) return false;
    return !keep.some((k) => k.x >= x0 - 2 && k.x <= x0 + w + 1 && k.y >= y0 - 2 && k.y <= y0 + h + 1);
  };
  let left = count;
  for (let tries = 0; tries < 160 && left > 0; tries++) {
    const w = int(r, 2, 4);
    const h = int(r, 2, 3);
    const x0 = int(r, 2, f.w - w - 3);
    const y0 = int(r, 4, f.h - h - 3);
    if (!dry(x0, y0, w, h)) continue;
    drown(f, x0, y0, w, h);
    left--;
  }
}

function farthest(f: Field, from: Pt, ok: (x: number, y: number) => boolean): Pt | null {
  const d = flood(f, from);
  let best: Pt | null = null;
  let far = -1;
  for (let y = 0; y < f.h; y++) {
    for (let x = 0; x < f.w; x++) {
      const n = d[at(f, x, y)]!;
      if (n > far && ok(x, y)) {
        far = n;
        best = { x, y };
      }
    }
  }
  return best;
}

export interface FieldOptions {
  /** 여기서 만날 동료 */
  mate: ClassId | null;
  /** 끝에서 기다리는 주인과 그 곁. 이미 잡았으면 빈 목록 */
  boss: MobId[];
  /** 떨어져 있는 쪽지의 번호 */
  note?: string | null;
}

/** 물 위에만 놓는 것과, 물 한 칸마다 놓일 확률 */
const WET: Partial<Record<PropKind, number>> = { lotus0: 0.16, lotus1: 0.16, bubble: 0.16, ...Object.fromEntries(Object.entries(DEN_PROPS).flatMap(([kind, d]) => (d?.wet ? [[kind, d.wet]] : []))) };

function afloat(r: Rng, f: Field, kind: PropKind, odds: number): void {
  for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) if (f.water[at(f, x, y)] && !isFord(f, x, y) && !f.props.some((p) => p.x === x && p.y === y) && chance(r, odds)) f.props.push({ kind, x, y });
}

const SHAPES: Record<ShapeId, (r: Rng, d: FloorDef) => Field> = { open: openField, cave: caveField, isle: isleField, paddy: paddyField, wood: woodField };

const SPOT_ODDS = { spring: 0.55, cairn: 0.5, peddler: 0.3 };

export function makeField(r: Rng, d: FloorDef, o: FieldOptions): Field {
  for (let attempt = 0; attempt < 40; attempt++) {
    const f = tryField(r, d, o);
    if (f) return f;
  }
  throw new Error(`지도를 만들지 못했습니다: ${d.id}`);
}

function tryField(r: Rng, d: FloorDef, o: FieldOptions): Field | null {
  const region = REGIONS[d.region];
  const { shape } = region;
  const f = SHAPES[shape](r, d);
  const open: Pt[] = [];
  for (let y = 0; y < f.h; y++) for (let x = 0; x < f.w; x++) if (walkable(f, x, y)) open.push({ x, y });
  if (open.length < 120) return null;

  // 소품이 위 칸에 걸쳐 그려지므로 둘레가 트인 뭍에서 시작한다
  const roomy = (p: Pt, side = 1, back = 1): boolean => {
    for (let y = p.y - back; y <= p.y + 1; y++) for (let x = p.x - side; x <= p.x + side; x++) if (!walkable(f, x, y) || isFord(f, x, y)) return false;
    return true;
  };
  const starts = open.filter((p) => roomy(p) && (shape === 'open' ? p.y > f.h - 6 : true));
  if (starts.length === 0) return null;
  f.start = pick(r, starts);
  // 가장 먼 두 점을 잡으면 지도를 고루 지나게 된다
  if (shape !== 'open') f.start = farthest(f, f.start, (x, y) => roomy({ x, y })) ?? f.start;

  const reach = flood(f, f.start);
  const connected = open.filter((p) => reach[at(f, p.x, p.y)]! >= 0);
  if (connected.length < open.length * 0.9) return null;

  const { side, back } = region.seat ?? { side: 0, back: 1 };
  const goal = farthest(f, f.start, (x, y) => roomy({ x, y }, Math.max(1, side), back) && (shape === 'open' ? y < 9 : true));
  if (!goal || reach[at(f, goal.x, goal.y)]! < 14) return null;

  put(f, 'shrine0', f.start.x, f.start.y - 1);
  const keep = [f.start, goal];
  if (d.last) {
    // 주인은 제단 앞에서 기다린다. 넓은 자리는 양옆과, 주인과의 사이도 막는다
    put(f, region.altar ?? 'altar0', goal.x, goal.y - back);
    for (let x = goal.x - side; x <= goal.x + side; x++) f.block[at(f, x, goal.y - back)] = 1;
    for (let y = goal.y - back + 1; y < goal.y; y++) f.block[at(f, goal.x, y)] = 1;
    if (side > 0) keep.push({ x: goal.x - side, y: goal.y - back }, { x: goal.x + side, y: goal.y - back });
    if (o.boss.length > 0) f.groups.push({ id: 0, x: goal.x, y: goal.y, mobs: [...o.boss], boss: true, dir: 'down', chasing: false, calm: 0 });
  } else {
    f.exit = goal;
    put(f, 'gate0', goal.x, goal.y - 1);
    const sign = [{ x: goal.x + 2, y: goal.y }, { x: goal.x - 2, y: goal.y }].find((p) => walkable(f, p.x, p.y));
    if (sign) put(f, 'sign0', sign.x, sign.y);
  }

  if (region.pools) flooded(r, f, region.pools, keep);
  scatter(r, f, region.props.filter((k) => !WET[k]), region.scatter, keep);
  for (const kind of region.props) if (WET[kind]) afloat(r, f, kind, WET[kind]);

  const steps = flood(f, f.start);
  if (steps[at(f, goal.x, goal.y)]! < 0) return null;
  const spots = shuffle(r, connected.filter((p) => walkable(f, p.x, p.y) && !isFord(f, p.x, p.y) && steps[at(f, p.x, p.y)]! >= 6 && dist(p, goal) >= 4));
  const taken: Pt[] = [];
  /** plain이면 큰 소품에 가리지 않는 자리를 먼저 찾는다. 간격을 좁혀서라도 가려진 곳은 피한다 */
  const claim = (gap: number, plain = false, want: (s: Pt) => boolean = () => true): Pt | null => {
    const apart = (n: number): Pt[] => spots.filter((s) => taken.every((t) => dist(t, s) >= n));
    const free = apart(gap);
    const seen = (s: Pt): boolean => !covered(f, s) && want(s);
    const p = (plain ? (free.find(seen) ?? apart(2).find(seen)) : undefined) ?? free.find(want) ?? free[0];
    if (p) taken.push(p);
    return p ?? null;
  };
  // 맨 처음 들어서는 층에서는 무엇을 줍기 전에 한 번 싸워 보게 한다
  const debut = d.id === FLOORS[0]!.id;
  const walk = (s: Pt): number => steps[at(f, s.x, s.y)]!;
  const later = (s: Pt): boolean => !debut || walk(s) >= 12;
  for (let i = 0; i < d.count; i++) {
    const p = claim(5, false, (s) => !debut || (i === 0 ? walk(s) <= 8 : walk(s) > 10));
    if (!p) break;
    // 입구 가까이에는 약한 무리를 둔다
    const near = steps[at(f, p.x, p.y)]! < 14;
    const pool = near ? d.groups.slice(0, Math.ceil(d.groups.length / 2)) : d.groups;
    // 이미 나온 무리는 나중에 고른다. 한 층에서 같은 싸움이 되풀이되지 않게 한다
    const times = (mobs: MobId[]): number => f.groups.filter((g) => g.mobs.join() === mobs.join()).length;
    const least = Math.min(...pool.map(times));
    // 첫 싸움은 두 마리다. 한 턴 만에 끝나면 합격기를 써 볼 틈이 없다
    const mobs = debut && i === 0 ? d.groups.find((g) => g.length === 2)! : pick(r, pool.filter((x) => times(x) === least));
    f.groups.push({ id: i + 1, x: p.x, y: p.y, mobs: [...mobs], boss: false, dir: pick(r, ALL_DIRS), chasing: false, calm: 0 });
  }
  for (let i = 0; i < d.chests; i++) {
    const p = claim(4, true, later);
    if (p) f.chests.push({ ...p, open: false, mimic: region.mimic !== undefined && chance(r, region.mimic.odds) });
  }
  const spot = (kind: Spot['kind'], odds: number, note?: string): void => {
    if (!chance(r, odds)) return;
    const p = claim(3, true, later);
    if (p) f.spots.push({ ...p, kind, used: false, ...(note ? { note } : {}) });
  };
  if (o.note) spot('note', 1, o.note);
  spot('spring', SPOT_ODDS.spring);
  if (!debut) spot('cairn', SPOT_ODDS.cairn);
  // 첫 사냥터에는 살 것도 돈도 없다
  if (region.tier > 0) spot('peddler', SPOT_ODDS.peddler);
  for (const c of [...f.chests, ...f.spots]) f.block[at(f, c.x, c.y)] = 1;
  if (o.mate) {
    // 가까우면서 나무나 서낭당에 가리지 않는 자리에 세운다
    const cost = (q: Pt): number => steps[at(f, q.x, q.y)]! + (covered(f, q) ? 50 : 0);
    const p = connected.filter((q) => walkable(f, q.x, q.y) && !isFord(f, q.x, q.y) && steps[at(f, q.x, q.y)]! >= 3 && steps[at(f, q.x, q.y)]! <= 7 && taken.every((t) => dist(t, q) > 1)).sort((a, b) => cost(a) - cost(b))[0];
    if (p) f.mate = { ...p, cls: o.mate };
  }
  return sound(f) ? f : null;
}

/** 모든 것에 걸어갈 수 있는지. 상자나 돌탑이 좁은 길목을 막으면 지도를 다시 만든다 */
function sound(f: Field, from: Pt = f.start): boolean {
  const steps = flood(f, from);
  const beside = (p: Pt): boolean => steps[at(f, p.x, p.y)]! >= 0 || ALL_DIRS.some((k) => inside(f, p.x + DIRS[k].x, p.y + DIRS[k].y) && steps[at(f, p.x + DIRS[k].x, p.y + DIRS[k].y)]! >= 0);
  return [...f.groups, ...f.chests, ...f.spots, ...(f.exit ? [f.exit] : []), ...(f.mate ? [f.mate] : [])].every(beside);
}

/** 지도를 만든 뒤에 표시 하나를 더 세울 칸. 지금 서 있는 곳에서 이만큼 걸으면 나오는 곳부터 찾는다. 길을 막지 않는 칸이 없으면 null */
const STROLL = 8;
export function roomFor(f: Field, pos: Pt): Pt | null {
  const steps = flood(f, pos);
  // 마을로 돌아가는 서낭당도 막지 않는다
  const shrines = f.props.filter((p) => p.kind === 'shrine0');
  const taken = [...f.groups, ...f.chests, ...f.spots, ...shrines, ...(f.exit ? [f.exit] : []), ...(f.mate ? [f.mate] : []), f.start, pos];
  const far = (p: Pt): number => Math.abs(steps[at(f, p.x, p.y)]! - STROLL);
  const cells = Array.from({ length: f.w * f.h }, (_, i) => ({ x: i % f.w, y: Math.floor(i / f.w) }))
    .filter((p) => steps[at(f, p.x, p.y)]! >= 3 && !isFord(f, p.x, p.y) && !covered(f, p) && taken.every((t) => dist(t, p) >= 2))
    .sort((a, b) => far(a) - far(b));
  const free = (p: Pt): boolean => {
    const block = [...f.block];
    block[at(f, p.x, p.y)] = 1;
    const shut = { ...f, block, spots: [...f.spots, ...[p, ...shrines].map(({ x, y }) => ({ x, y, kind: 'tale' as const, used: false }))] };
    return sound(shut) && sound(shut, pos);
  };
  return cells.find(free) ?? null;
}

/** 키 큰 소품의 그림이 위쪽 칸을 얼마나 덮는지. [좌우, 위] */
const SHADE: Partial<Record<PropKind, [number, number]>> = {
  shrine0: [2, 4], gate0: [1, 3], altar0: [1, 2], gatepiece0: [1, 2], tree0: [1, 3], tree1: [1, 3], rock1: [1, 1],
  pinenight0: [1, 3], jangseung0: [0, 2], jangseung1: [0, 2], reed0: [0, 1], reed1: [0, 1], mooncart0: [1, 1],
  statue0: [1, 1], bell0: [1, 1], talisman0: [0, 2], lantern: [0, 1], drum0: [1, 1], web1: [1, 1],
  pillar0: [0, 2], coral0: [0, 1], wreck0: [1, 1], lostsign0: [0, 1], savestone0: [1, 2], floating0: [1, 1], floating1: [1, 1],
  ...Object.fromEntries(Object.entries(DEN_PROPS).flatMap(([kind, d]) => (d?.shade ? [[kind, d.shade]] : []))),
};

/** 앞에 선 소품에 가려지는 칸인지 */
export function covered(f: Field, q: Pt): boolean {
  return f.props.some((p) => {
    const s = SHADE[p.kind];
    return s !== undefined && Math.abs(p.x - q.x) <= s[0] && p.y > q.y && p.y - q.y <= s[1];
  });
}

// ───────── 몹의 움직임 ─────────

/** 알아채는 걸음 수. 등 뒤로 다가가면 바로 곁에 올 때까지 모른다 */
const SIGHT = { chasing: 9, front: 5, back: 1 };

function sightOf(g: MobGroup, hero: Pt): number {
  if (g.chasing) return SIGHT.chasing;
  const ahead = (hero.x - g.x) * DIRS[g.dir].x + (hero.y - g.y) * DIRS[g.dir].y;
  return ahead < 0 ? SIGHT.back : SIGHT.front;
}

/** 무리들을 한 걸음 움직인다. 주인공에게 닿은 무리가 있으면 돌려준다 */
export function stepMobs(r: Rng, f: Field, hero: Pt, hostile: boolean): MobGroup | null {
  let touched: MobGroup | null = null;
  const toHero = hostile ? flood(f, hero) : null;
  for (const g of f.groups) {
    if (g.boss) continue;
    if (g.calm > 0) {
      g.calm--;
      continue;
    }
    const steps = toHero ? toHero[at(f, g.x, g.y)]! : -1;
    g.chasing = hostile && steps >= 0 && steps <= sightOf(g, hero);
    let moves: Dir[] = [];
    if (g.chasing && toHero) moves = ALL_DIRS.filter((k) => inside(f, g.x + DIRS[k].x, g.y + DIRS[k].y) && toHero[at(f, g.x + DIRS[k].x, g.y + DIRS[k].y)] === steps - 1);
    else if (chance(r, 0.55)) moves = [pick(r, ALL_DIRS)];
    for (const k of moves) {
      const x = g.x + DIRS[k].x;
      const y = g.y + DIRS[k].y;
      if (!walkable(f, x, y) || f.groups.some((o) => o !== g && o.x === x && o.y === y) || (f.mate && f.mate.x === x && f.mate.y === y)) continue;
      // 얌전한 몹은 스스로 부딪히지 않는다. 그림이 칸보다 커서 바로 옆에 서면 몸이 겹친다
      if (!hostile && Math.max(Math.abs(x - hero.x), Math.abs(y - hero.y)) <= 1) continue;
      g.x = x;
      g.y = y;
      g.dir = k;
      break;
    }
    if (g.x === hero.x && g.y === hero.y) touched ??= g;
  }
  return touched;
}
