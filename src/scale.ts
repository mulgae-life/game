import { TILE } from './assets';

/** 도트가 뭉개지지 않게 모든 배율을 기기 픽셀의 정수배로 맞춘다. 크기를 바꾸려면 아래 표만 고친다 */

/** 걷는 지도. 한 칸은 적어도 손가락 끝만 하다(px). 가로세로로 보이는 칸 수는 least와 most 사이에 둔다 */
const FIELD = { tile: 33, least: [9, 9.5], most: [28, 26] } as const;
/** 전투에서 보여야 하는 폭과 높이(도트). 양편이 두 줄씩 서고 머리 위에 글자가 뜬다. 낮은 화면에서도 도트 하나는 least(px)보다 작게 그리지 않는다 */
const ARENA = { width: 236, height: 180, least: 1 };
/** 이보다 큰 화면(px)은 멀리서 본다. 넘는 만큼 도트와 글자를 키운다 */
const NEAR = { width: 1000, height: 560, most: 4 };
/** 도트 하나의 바라는 크기(px). 창틀, 아이콘과 얼굴, 떠 있는 스틱 */
const DOT = { unit: 1.05, pic: 1.35, grip: 1.62 };
/** 화면이 이만큼 많은 도트를 가로로 담아야 한다. 아주 좁은 화면에서는 아이콘과 얼굴, 스틱을 줄인다 */
const ROOM = { pic: 300, grip: 200 };
/** 작아서 알아보지 못하는 것보다는 조금 큰 편이 낫다. 지도와 아이콘과 얼굴은 소수가 이만큼만 되어도 올린다 */
const UP = 0.3;
/** 글자의 바라는 크기(px). 앞은 가장 작을 때, 뒤는 멀리서 볼 때 한 배에 해당하는 크기 */
const TEXT = { body: [14.5, 11], small: [12, 8.5], large: [21, 15] } as const;
/** 글자 크게를 켰을 때 */
const BIG = 1.25;

/** 캔버스 위에 얹힌 판. 캔버스의 왼쪽 위에서 잰 CSS 픽셀 */
export interface Plate {
  left: number;
  right: number;
  bottom: number;
}

export interface Fit {
  /** 도트 단위 크기 */
  width: number;
  height: number;
  /** 도트 하나의 CSS 크기 */
  zoom: number;
}

/** 바라는 크기에 가까운 도트. 기기 픽셀 몇 개인지로 돌려준다. 소수가 up 이상이면 올린다 */
const whole = (px: number, dpr: number, up = 0.5): number => Math.max(1, Math.floor(px * dpr + 1 - up));

export interface Room {
  w: number;
  h: number;
}

/** 도트 크기가 w×h인 그림이 자리(px)에 들어가는 가장 큰 도트(px). 기기 픽셀 하나보다 작게 줄이지는 않는다 */
export const dotFor = (w: number, h: number, room: Room, dpr: number): number => Math.max(1, Math.floor(Math.min(room.w / w, room.h / h) * dpr + 0.01)) / dpr;

/** 기기 픽셀에 맞춰 줄인 그림이 자리를 이만큼은 채워야 한다 */
const FILL = 0.8;
/** 자리(px)보다 큰 그림을 줄여 그릴 도트(px). 기기 픽셀의 정수배로 줄이되, 그러느라 너무 작아지면 자리에 꼭 맞춘다 */
export function dotUnder(w: number, h: number, room: Room, dpr: number): number {
  const most = Math.min(room.w / w, room.h / h);
  const sharp = Math.floor(most * dpr + 0.01) / dpr;
  return sharp >= most * FILL ? sharp : most;
}

/** k는 도트 하나가 차지하는 기기 픽셀 */
function fitAt(w: number, h: number, dpr: number, k: number): Fit {
  return { width: Math.ceil((w * dpr) / k), height: Math.ceil((h * dpr) / k), zoom: k / dpr };
}

/** sight는 한눈에 다 보여야 하는 칸 수다. 좁은 화면에서는 그만큼 멀리서 본다 */
export function fitField(w: number, h: number, dpr: number, sight?: Room): Fit {
  const { tile, least, most } = FIELD;
  const want = whole(Math.max(tile, w / most[0], h / most[1]) / TILE, dpr, UP);
  const k = Math.min(want, whole(Math.min(w / least[0], h / least[1]) / TILE, dpr));
  return fitAt(w, h, dpr, sight ? Math.min(k, dotFor(sight.w * TILE, sight.h * TILE, { w, h }, dpr) * dpr) : k);
}

/** foot는 아래쪽에서 단추가 덮는 높이(px). 사람은 그 위에 선다 */
export function fitBattle(w: number, h: number, dpr: number, foot = 0): Fit {
  return fitAt(w, h, dpr, whole(Math.max(ARENA.least, Math.min(w / ARENA.width, (h - foot) / ARENA.height)), dpr));
}

export interface Face {
  family: string;
  size: number;
}

/** 글꼴마다 도트 그대로 보이는 기준 크기. 받침이 겹친 글자가 뭉치는 글꼴은 smudge(px)만큼 덜 맞는 것으로 친다 */
const FACES = [{ family: 'Galmuri11', px: 12, smudge: 0 }, { family: 'Galmuri14', px: 15, smudge: 0 }, { family: 'Galmuri9', px: 10, smudge: 1.5 }];
/** 창틀과 도트 크기가 한 단계 다를 때마다 이만큼(px) 덜 맞는 것으로 친다 */
const ODD_DOT = 0.6;
/** 이보다 작은 글자(px)는 쓰지 않는다 */
const LEAST_TEXT = 11;

/** 바라는 크기에 가까우면서 또렷한 글꼴과 크기의 짝. dot(기기 픽셀)을 주면 도트 크기가 그것과 같은 쪽을 고른다 */
export function pickFace(want: number, dpr: number, dot = 0): Face {
  let best = { family: '', size: 0, cost: Infinity };
  for (const f of FACES) {
    const near = Math.floor((want / f.px) * dpr);
    for (const n of [near, near + 1]) {
      const size = (f.px * n) / dpr;
      if (size < LEAST_TEXT) continue;
      const cost = Math.abs(size - want) + f.smudge + (dot > 0 ? ODD_DOT * Math.abs(n - dot) : 0);
      if (cost < best.cost - 0.01) best = { family: f.family, size, cost };
    }
  }
  return { family: best.family, size: best.size };
}

export interface Chrome {
  /** 도트 하나의 크기(px) */
  unit: number;
  pic: number;
  grip: number;
  body: Face;
  small: Face;
  large: Face;
}

/** 창틀과 글자의 크기. 가까이서 보는 화면에서는 폭이 달라도 같고, 큰 화면에서는 화면을 따라 자란다. big은 글자만 키운다 */
export function chrome(w: number, h: number, dpr: number, big = false): Chrome {
  const far = Math.min(NEAR.most, Math.max(1, Math.min(w / NEAR.width, h / NEAR.height)));
  const dot = (px: number): number => whole(px * far, dpr);
  const face = ([least, step]: readonly [number, number]): Face => pickFace(Math.max(least, step * far) * (big ? BIG : 1), dpr, dot(DOT.unit));
  const pic = whole(Math.min(DOT.pic * far, w / ROOM.pic), dpr, UP) / dpr;
  const grip = whole(Math.min(DOT.grip * far, w / ROOM.grip), dpr) / dpr;
  return { unit: dot(DOT.unit) / dpr, pic, grip, body: face(TEXT.body), small: face(TEXT.small), large: face(TEXT.large) };
}
