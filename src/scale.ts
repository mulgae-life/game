import { TILE } from './assets';

/** 도트가 뭉개지지 않게 모든 배율을 기기 픽셀의 정수배로 맞춘다 */

export interface Fit {
  /** 도트 단위 크기 */
  width: number;
  height: number;
  /** 도트 하나의 CSS 크기 */
  zoom: number;
}

/** 지도 창의 배율. 휴대폰은 가로 약 10칸, 넓은 화면은 wide칸 안팎이 보인다 */
export function fit(w: number, h: number, dpr: number, wide = 15): Fit {
  const across = w >= 600 ? wide : 9.75;
  const k = Math.max(1, Math.round(Math.min((w * dpr) / (across * TILE), (h * dpr) / (7.5 * TILE))));
  return { width: Math.ceil((w * dpr) / k), height: Math.ceil((h * dpr) / k), zoom: k / dpr };
}

export interface Face {
  family: string;
  size: number;
}

/** 글꼴마다 도트 그대로 보이는 기준 크기 */
const FACES = [{ family: 'Galmuri11', px: 12 }, { family: 'Galmuri14', px: 15 }, { family: 'Galmuri9', px: 10 }];

/** 바라는 크기에 가장 가까우면서 또렷한 글꼴과 크기의 짝 */
export function pickFace(want: number, dpr: number): Face {
  let best = { family: '', size: 0, gap: Infinity };
  for (const f of FACES) {
    const n = Math.max(1, Math.round((want * dpr) / f.px));
    const size = (f.px * n) / dpr;
    const gap = Math.abs(size - want);
    if (gap < best.gap - 0.01) best = { family: f.family, size, gap };
  }
  return { family: best.family, size: best.size };
}

export interface Chrome {
  /** 창틀과 아이콘의 도트 하나 크기 */
  unit: number;
  body: Face;
  small: Face;
  large: Face;
}

/** 가로 화면에서 명령판의 폭은 도트 256개와 여백 40px이다. 화면에서 이만큼보다 넓지 않게 한다 */
const BOARD = { dots: 256, edge: 40, most: 0.36 };

/** 창틀과 글자의 크기. PC처럼 멀리서 보는 큰 화면에서는 화면을 따라 키우고, 아주 좁은 휴대폰에서는 창틀을 줄인다 */
export function chrome(w: number, h: number, dpr: number): Chrome {
  const room = Math.floor(((w * BOARD.most - BOARD.edge) / BOARD.dots) * dpr) / dpr;
  const step = w >= 1200 && h >= 600 ? Math.min(4, Math.max(1, room)) : 0;
  const unit = Math.max(1, Math.round((step || (w < 350 ? 1.2 : 1.4)) * dpr)) / dpr;
  const [body, small, large] = [Math.max(16, 11 * step), Math.max(13, 9.5 * step), Math.max(28, 18 * step)];
  return { unit, body: pickFace(body, dpr), small: pickFace(small, dpr), large: pickFace(large, dpr) };
}
