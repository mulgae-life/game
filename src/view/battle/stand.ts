import type { Spot } from './Fighter';

// 싸움터에서 저마다 설 자리. 화면의 크기와 위쪽을 덮은 판만 보고 정한다. 길이는 모두 도트다

export interface Ground {
  /** 카메라 구멍을 뺀 왼쪽 끝과 오른쪽 끝 */
  left: number;
  right: number;
  /** 맨 앞사람의 발이 닿는 데까지를 화면의 높이로 친다 */
  height: number;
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
  /** 앞줄과 뒷줄 사이를 벌리는 배율 */
  spread: number;
  /** 맨 윗사람과 맨 아랫사람의 발이 닿는 높이 */
  top: number;
  bottom: number;
  /** 이 땅을 덮은 판의 아래 끝 */
  roof: number;
}

/** 가운데에서 앞줄과 뒷줄까지 */
const ROW = [34, 86] as const;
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

export function yardOf(side: 'ally' | 'enemy', { left, right, height, roof }: Ground): Yard {
  const room = right - left;
  // 뒷줄이 화면 끝에 잘릴 만큼 좁으면 앞뒤 사이를 좁힌다
  const spread = room < 232 ? room / 232 : Math.min(1.25, Math.max(1, room / 260));
  const mid = left + room / 2;
  const out = side === 'ally' ? -1 : 1;
  const [near, far] = [mid + out * SLANT, mid + out * (ROW[1] * spread + HALF)];
  const over = roof(Math.min(near, far), Math.max(near, far));
  // 윗줄의 머리가 화면 끝이나 위쪽 판에 가리지 않는 데까지 내려세운다
  const bottom = Math.min(height - SOLE, Math.max(height - FRONT, over + TALL + MARK + DEEP));
  const top = Math.min(bottom, Math.max(height - Math.min(116, height * 0.56), over + TALL, Math.min(over + TALL + MARK, bottom - DEEP)));
  return { mid, out, reach: room / 2, spread, top, bottom, roof: over };
}

/** 앞줄과 뒷줄에 lanes만큼 설 때, row줄 lane째 사람의 자리 */
export function stand(y: Yard, row: 0 | 1, lane: number, lanes: readonly [number, number]): Spot {
  const deep = y.bottom - y.top;
  const tall = deep * (1 - RIM);
  /** 한 줄에 n명이 설 때 이웃과 옆으로 떨어지는 거리 */
  const slant = (n: number): number => SLANT / Math.max(1, n - 1);
  const step = (n: number): number => (n > 1 && tall / (n - 1) < NEAR ? APART : slant(n));
  const extra = lanes.map((n) => (step(n) - slant(n)) * Math.max(0, n - 1)) as [number, number];
  // 화면이 좁으면 벌리는 폭을 줄인다. 뒷줄이 비었으면 그 자리까지 쓴다
  const last = ROW[lanes[1] > 0 ? 1 : 0] * y.spread;
  const fit = Math.min(1, Math.max(0, y.reach - last - HALF) / Math.max(1, extra[0] + extra[1]));
  const n = lanes[row];
  const t = n === 1 ? (row === 0 ? 0.62 : 0.3) : RIM + (lane / (n - 1)) * (1 - RIM);
  const centre = ROW[row] * y.spread + (row === 0 ? extra[0] / 2 : extra[0] + extra[1] / 2) * fit;
  const lean = n === 1 ? 0 : (0.5 - lane / (n - 1)) * (SLANT + extra[row] * fit);
  const room = lanes[row === 0 ? 1 : 0] === 0 ? ASIDE.empty : ASIDE.taken;
  const aside = n > 2 && extra[row] === 0 && lane % 2 === 1 ? (row === 0 ? room : -room) : 0;
  // 뒷줄은 조금 위에 선다. 땅의 위쪽 끝을 넘지 않아야 머리가 가리지 않는다
  const back = row === 1 ? Math.min(10, deep * RIM) : 0;
  return { x: Math.round(y.mid + y.out * (centre + lean + aside)), y: Math.round(y.top + deep * t - back) };
}
