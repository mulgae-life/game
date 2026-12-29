import type { Spot } from './Fighter';

// 싸움터에서 저마다 설 자리. 화면의 크기와 위쪽을 덮은 판만 보고 정한다. 길이는 모두 도트다

export interface Ground {
  /** 카메라 구멍을 뺀 왼쪽 끝과 오른쪽 끝 */
  left: number;
  right: number;
  /** 맨 앞사람의 발이 닿는 데까지를 화면의 높이로 친다 */
  height: number;
  /** 단추에 덮이지 않은 맨 아래. 덮은 것이 없으면 height와 같다 */
  floor?: number;
  /** 가로로 from부터 to까지를 덮은 판의 아래 끝. 없으면 0 */
  roof(from: number, to: number): number;
}

/** 한편이 서는 땅 */
export interface Yard {
  mid: number;
  /** 가운데에서 바깥으로 가는 쪽 */
  out: 1 | -1;
  /** 가운데에서 화면 끝까지 */
  reach: number;
  /** 옆으로 벌리는 배율 */
  spread: number;
  /** 맨 윗사람과 맨 아랫사람의 발이 닿는 높이 */
  top: number;
  bottom: number;
  /** 발이 내려설 수 있는 맨 아래 */
  low: number;
  /** 이 땅을 덮은 판의 아래 끝 */
  roof: number;
}

/** 가운데에서 앞줄과 뒷줄까지 */
const ROW = [34, 86] as const;
/** 폭이 이만큼이면 벌리지 않고, 넓을수록 most배까지 벌려 선다. 눕힌 화면에서 가운데로 몰리지 않게 한다 */
const WIDE = { from: 260, most: 1.9 };
/** 사람의 키와 머리 위의 틈 */
const TALL = 56;
/** 머리 위에 뜨는 세모의 높이. 두 줄 사이를 DEEP만큼 벌리고도 남으면 이만큼 더 비운다 */
const MARK = 8;
const DEEP = 60;
/** 발이 화면 아래 끝에서 떨어지는 높이. 낮은 화면에서는 SOLE까지 내려선다 */
export const FRONT = 26;
const SOLE = 12;
/** 한 줄의 윗사람은 아랫사람보다 이만큼 바깥에 선다. 위아래로 NEAR보다 가까우면 APART만큼 비켜 선다 */
const SLANT = 10;
const NEAR = 26;
const APART = 36;
/** 바깥 끝에 선 사람의 몸이 잘리지 않는 폭 */
const HALF = 25;
/** 한 줄의 맨 윗사람이 땅의 위쪽 끝에서 내려서는 정도. 땅의 깊이에 견준 값 */
const RIM = 0.12;
/** 셋이 한 줄에 서면 가운데 사람은 다른 줄 쪽으로 물러선다. 그 줄이 비었으면 머리 위의 예고가 윗사람의 체력 막대를 덮지 않을 만큼 물러선다 */
const ASIDE = { empty: 40, taken: 24 };

export function yardOf(side: 'ally' | 'enemy', { left, right, height, floor = height, roof }: Ground): Yard {
  const room = right - left;
  // 뒷줄이 화면 끝에 잘릴 만큼 좁으면 앞뒤 사이를 좁힌다
  const spread = room < 232 ? room / 232 : Math.min(WIDE.most, Math.max(1, room / WIDE.from));
  const mid = left + room / 2;
  const out = side === 'ally' ? -1 : 1;
  const [near, far] = [mid + out * SLANT, mid + out * (ROW[1] * spread + HALF)];
  const over = roof(Math.min(near, far), Math.max(near, far));
  // 윗줄의 머리가 화면 끝이나 위쪽 판에 가리지 않는 데까지 내려세운다
  const bottom = Math.min(height - SOLE, Math.max(height - FRONT, over + TALL + MARK + DEEP));
  const top = Math.min(bottom, Math.max(height - Math.min(116, height * 0.56), over + TALL, Math.min(over + TALL + MARK, bottom - DEEP)));
  return { mid, out, reach: room / 2, spread, top, bottom, low: floor - SOLE, roof: over };
}

/** 앞줄과 뒷줄에 lanes만큼 설 때, row줄 lane째 사람의 자리 */
export function stand(y: Yard, row: 0 | 1, lane: number, lanes: readonly [number, number]): Spot {
  const deep = y.bottom - y.top;
  const tall = deep * (1 - RIM);
  const lean = SLANT * Math.max(1, y.spread);
  /** 한 줄에 n명이 설 때 이웃과 옆으로 떨어지는 거리 */
  const slant = (n: number): number => lean / Math.max(1, n - 1);
  const step = (n: number): number => (n > 1 && tall / (n - 1) < NEAR ? APART : slant(n));
  const extra = lanes.map((n) => (step(n) - slant(n)) * Math.max(0, n - 1)) as [number, number];
  // 화면이 좁으면 벌리는 폭을 줄인다. 뒷줄이 비었으면 그 자리까지 쓴다
  const last = ROW[lanes[1] > 0 ? 1 : 0] * y.spread;
  const fit = Math.min(1, Math.max(0, y.reach - last - HALF) / Math.max(1, extra[0] + extra[1]));
  const n = lanes[row];
  const t = n === 1 ? (row === 0 ? 0.62 : 0.3) : RIM + (lane / (n - 1)) * (1 - RIM);
  const centre = ROW[row] * y.spread + (row === 0 ? extra[0] / 2 : extra[0] + extra[1] / 2) * fit;
  const off = n === 1 ? 0 : (0.5 - lane / (n - 1)) * (lean + extra[row] * fit);
  const room = (lanes[row === 0 ? 1 : 0] === 0 ? ASIDE.empty : ASIDE.taken) * Math.max(1, y.spread);
  const aside = n > 2 && extra[row] === 0 && lane % 2 === 1 ? (row === 0 ? room : -room) : 0;
  // 뒷줄은 조금 위에 선다. 땅의 위쪽 끝을 넘지 않아야 머리가 가리지 않는다
  const back = row === 1 ? Math.min(10, deep * RIM) : 0;
  return { x: Math.round(y.mid + y.out * (centre + off + aside)), y: Math.round(y.top + deep * t - back) };
}

/** 길동무가 뛰어들어 잠깐 서는 자리. 앞줄보다 앞, 맨 아래다 */
export const lead = (y: Yard): Spot => ({ x: Math.round(y.mid + y.out * SLANT), y: y.bottom });

/** 주인의 발이 화면 아래 끝에서 떨어지는 높이. 아랫몸이 물에 잠긴 주인은 더 내려선다 */
const LORDS = { feet: 32, rooted: 24 };
/** 주인은 머리 위의 세모(CROWN)를 빼고도 위가 남으면 이만큼까지 물러선다. 발치에 곁의 적이 설 자리를 낸다 */
const RETREAT = 18;
const CROWN = 16;
/** 잠긴 주인이 화면 밖으로 나가는 폭이 이보다 적으면 온몸이 보이게 당긴다. 이보다 많으면 적어도 TUCK만큼 내보내, 꼬리 끝만 잘린 것처럼 보이지 않게 한다 */
const GRAZE = 14;
const TUCK = 26;
/** 좁은 화면에서 큰 주인의 머리가 앞줄 윗사람을 덮으면, 등 쪽을 몸 폭의 이만큼까지 화면 밖으로 내보낸다. FACE는 앞사람의 가운데에서 얼굴 끝까지 */
const SPILL = 0.24;
const FACE = 14;

/** 주인이 설 자리 */
export function throne(y: Yard, { right, height }: Ground, body: { wide: readonly [number, number]; tall: number; rooted: boolean }): Spot {
  const { wide, tall, rooted } = body;
  const low = height - (rooted ? LORDS.rooted : LORDS.feet);
  const spare = rooted ? 0 : Math.min(RETREAT, Math.max(0, low - tall - CROWN - y.roof));
  // 화면이 낮아 온몸이 다 보이지 않으면 발보다 머리가 보이게 내려세운다
  const foot = Math.max(low - spare, Math.min(y.roof + tall, height + tall * 0.4));
  const want = y.mid + 58 * y.spread;
  /** 온몸이 보이는 맨 오른쪽 */
  const whole = right - wide[1];
  /** 앞줄 윗사람의 얼굴이 드러나는 맨 왼쪽 */
  const clear = y.mid - ROW[0] * y.spread + FACE + wide[0];
  // 몸이 큰 주인은 화면 오른쪽 끝에 조금 걸치게 세운다
  const x = !rooted ? Math.min(want, Math.max(whole + 8, Math.min(clear, whole + (wide[0] + wide[1]) * SPILL))) : want - whole < GRAZE ? Math.min(want, whole) : Math.max(want, whole + TUCK);
  // 발이 곁의 적보다 낮게 내려서도 그 뒤에 그린다
  return { x: Math.round(x), y: Math.round(foot), z: Math.round(Math.min(foot, y.low - 1, y.bottom - 1)) };
}

/** 곁의 적이 견줄 주인의 자리와 몸 */
export interface Lordly {
  x: number;
  /** 가운데에서 왼쪽 끝과 오른쪽 끝까지 */
  wide: readonly [number, number];
}

/**
 * 주인의 곁에서 저마다 설 자리. [가운데에서 바깥으로 간 거리, 땅의 깊이에 견준 높이].
 * 넷이 서도 주인의 얼굴과 앞사람을 가리지 않고 서로의 체력 막대를 덮지 않는 자리다. 앞줄의 0번은 주인의 것이라 1번부터 센다
 */
const BEFORE = [[8, 1.16], [-3, 0], [48, 1.22], [112, 1.18]] as const;
/**
 * BEFORE의 자리를 채우는 차례. 뒷줄이 비었으면 주인의 몸 앞(2번)을 나중에 쓰고,
 * 뿔이나 주둥이가 뒤쪽 자리(1번)를 가리면(shut) 그 자리를 맨 나중에 쓴다. 땅이 얕아 0번과 1번이 겹치면(flat) 둘째는 주인의 뒤(3번)로 간다.
 * 뒷줄이 있으면 3번이 그 자리와 겹쳐 적힌 차례를 따른다
 */
const FILL = { shared: [0, 1, 2, 3], open: [0, 1, 3, 2], shut: [0, 2, 3, 1], flat: [0, 3, 1, 2] } as const;
/** 뒷줄은 셋째 수가 주인의 등에서 떨어지는 거리다. 화면이 넓으면 그만큼 주인의 뒤로 나와 선다. 0이면 주인의 발치에 머문다 */
const BEHIND = [[90, 1.02, 10], [77, 0, 66], [70, 1.2, 0], [-12, 0.5, 0]] as const;
/** 화면 끝에 선 졸개의 몸이 잘리지 않는 폭 */
const EDGE = 18;

/** 주인의 졸개가 설 자리. right는 화면의 오른쪽 끝, half는 졸개의 가운데에서 오른쪽 끝까지, alone은 뒷줄이 비었는지 */
export function beside(y: Yard, right: number, lord: Lordly, row: 0 | 1, lane: number, { half = 0, alone = false }: { half?: number; alone?: boolean } = {}): Spot {
  const nth = (lane + BEFORE.length - 1) % BEFORE.length;
  const foot = (t: number): number => Math.min(y.low, y.top + (y.bottom - y.top) * t);
  const shut = lord.x - lord.wide[0] < y.mid + BEFORE[1][0] * y.spread + EDGE / 2;
  const flat = foot(BEFORE[0][1]) - foot(BEFORE[1][1]) < NEAR;
  const fill = FILL[!alone ? 'shared' : shut ? 'shut' : flat ? 'flat' : 'open'];
  const [dx, t, gap] = row === 0 ? [...BEFORE[fill[nth]!]!, 0] : BEHIND[lane % BEHIND.length]!;
  const back = gap > 0 ? lord.x + lord.wide[1] + gap : 0;
  return { x: Math.round(Math.min(right - Math.max(EDGE, half), Math.max(y.mid + dx * y.spread, back))), y: Math.round(foot(t)) };
}
