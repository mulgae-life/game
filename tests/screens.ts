import { fitBattle } from '../src/scale';
import type { Ground } from '../src/view/battle/stand';

// 싸움터의 크기(px). 세워 든 휴대폰, 눕힌 휴대폰, 나눠 쓰는 창, 태블릿, 책상 위의 화면까지 모두 섞는다
const WIDTHS = [280, 320, 360, 390, 412, 480, 568, 640, 740, 844, 932, 1024, 1280, 1920, 2560];
const HEIGHTS = [100, 130, 170, 210, 260, 330, 420, 560, 800, 1200];
const DENSITIES = [1, 1.25, 2, 2.625, 2.8125, 3, 3.5, 4];
/** 이런 모양의 싸움터만 있다. 눕힌 휴대폰은 납작하고, 접는 휴대폰의 겉 화면은 길쭉하고, 좁은 창에서는 명령판을 줄여 170px은 남긴다 */
const real = (w: number, h: number): boolean => w / h < 6 && h / w < 1.9 && (w >= 540 || h >= 170) && (w >= 320 || h >= 330);
/** 위쪽 판이 덮는 높이(px). 주인의 체력과 단추가 한 줄이거나 두 줄이다. 두 줄로 쌓이는 것은 세워 든 화면뿐이다 */
const ROOFS = [0, 28, 47, 86];
export const TALLEST = Math.max(...ROOFS);

export interface Field {
  w: number;
  h: number;
  dpr: number;
  roof: number;
}
export const FIELDS: Field[] = WIDTHS.flatMap((w) => HEIGHTS.filter((h) => real(w, h)).flatMap((h) => DENSITIES.flatMap((dpr) => ROOFS.filter((r) => r < TALLEST || (w < 540 && h > 200)).map((roof) => ({ w, h, dpr, roof })))));

export const nameOf = ({ w, h, dpr, roof }: Field): string => `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}`;
/** 그 화면에서 도트로 잰 싸움터 */
export function groundOf({ w, h, dpr, roof }: Field): Ground {
  const f = fitBattle(w, h, dpr);
  return { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom };
}
