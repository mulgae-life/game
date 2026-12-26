import { describe, expect, it } from 'vitest';
import { fitBattle } from '../src/scale';
import type { Spot } from '../src/view/battle/Fighter';
import { beside, stand, throne, yardOf, type Ground } from '../src/view/battle/stand';

// 싸움터의 크기(px). 세워 든 휴대폰, 눕힌 휴대폰, 나눠 쓰는 창, 태블릿, 책상 위의 화면까지 모두 섞는다
const WIDTHS = [280, 320, 360, 390, 412, 480, 568, 640, 740, 844, 932, 1024, 1280, 1920, 2560];
const HEIGHTS = [100, 130, 170, 210, 260, 330, 420, 560, 800, 1200];
const DENSITIES = [1, 1.25, 2, 2.625, 2.8125, 3, 3.5, 4];
/** 이런 모양의 싸움터만 있다. 눕힌 휴대폰은 납작하고, 접는 휴대폰의 겉 화면은 길쭉하고, 좁은 창에서는 명령판을 줄여 170px은 남긴다 */
const real = (w: number, h: number): boolean => w / h < 6 && h / w < 1.9 && (w >= 540 || h >= 170) && (w >= 320 || h >= 330);
/** 위쪽 판이 덮는 높이(px). 주인의 체력과 단추가 한 줄이거나 두 줄이다. 두 줄로 쌓이는 것은 세워 든 화면뿐이다 */
const ROOFS = [0, 28, 47, 86];
const TALLEST = Math.max(...ROOFS);
/** 사람의 키(도트) */
const TALL = 52;

const FIELDS = WIDTHS.flatMap((w) => HEIGHTS.filter((h) => real(w, h)).flatMap((h) => DENSITIES.flatMap((dpr) => ROOFS.filter((r) => r < TALLEST || (w < 540 && h > 200)).map((roof) => ({ w, h, dpr, roof })))));

describe('싸움터에 서는 자리', () => {
  it('넷이 두 줄로 서면 어느 화면에서나 서로 가리지 않고 화면 안에 든다', () => {
    expect(FIELDS.length).toBeGreaterThan(500);
    for (const { w, h, dpr, roof } of FIELDS) {
      const f = fitBattle(w, h, dpr);
      const ground: Ground = { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom };
      for (const side of ['ally', 'enemy'] as const) {
        const y = yardOf(side, ground);
        const at = ([0, 1] as const).flatMap((row) => [0, 1].map((lane) => stand(y, row, lane, [2, 2])));
        const name = `${side} ${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}`;
        for (const [i, a] of at.entries()) {
          expect(a.x, name).toBeGreaterThanOrEqual(12);
          expect(a.x, name).toBeLessThanOrEqual(f.width - 12);
          expect(a.y, name).toBeLessThanOrEqual(f.height - 12);
          for (const b of at.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y), name).toBeGreaterThanOrEqual(24);
        }
      }
    }
  });

  it('머리가 화면 끝이나 위쪽 판에 가리지 않게 내려선다', () => {
    for (const { w, h, dpr, roof } of FIELDS) {
      const f = fitBattle(w, h, dpr);
      const over = roof / f.zoom;
      // 판 아래에 한 사람의 키만큼도 남지 않는 화면에서는 어쩔 수 없다
      if (f.height - over < TALL + 14) continue;
      const y = yardOf('ally', { left: 0, right: f.width, height: f.height, roof: () => over });
      for (const row of [0, 1] as const) for (const lane of [0, 1]) expect(stand(y, row, lane, [2, 2]).y - TALL, `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}, ${row}줄 ${lane}째`).toBeGreaterThanOrEqual(over);
    }
  });

  it('셋이 한 줄에 서도 예고 글이 윗사람의 체력 막대를 덮지 않는다', () => {
    /** 두 글자 예고의 절반과 체력 막대의 절반(도트). 예고는 작은 몹의 발에서 이만큼 위에 뜬다 */
    const [HALVES, TAG] = [18 + 14, 45];
    for (const { w, h, dpr, roof } of FIELDS.filter((x) => x.roof < TALLEST)) {
      const f = fitBattle(w, h, dpr);
      const y = yardOf('enemy', { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom });
      const [a, b, c] = [0, 1, 2].map((lane) => stand(y, 0, lane, [3, 0])) as [Spot, Spot, Spot];
      for (const [up, low] of [[a, b], [b, c]] as const) expect(Math.abs(up.x - low.x) >= HALVES || low.y - up.y > TAG || up.y === low.y, `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}: ${JSON.stringify([a, b, c])}`).toBe(true);
    }
  });

  it('뒷줄에서 끌려 나와 앞줄이 셋이 되어도 남은 뒷줄과 겹치지 않는다', () => {
    for (const { w, h, dpr, roof } of FIELDS) {
      const f = fitBattle(w, h, dpr);
      const y = yardOf('ally', { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom });
      for (const lone of [0, 1]) {
        // 뒷줄에는 0번이나 1번 하나만 남는다. 서 있던 자리를 지키므로 줄의 수는 그대로일 수 있다
        const lanes = [3, lone + 1] as const;
        const back = stand(y, 1, lone, lanes);
        for (const lane of [0, 1, 2]) {
          const a = stand(y, 0, lane, lanes);
          expect(Math.hypot(a.x - back.x, a.y - back.y), `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}: 앞줄 ${lane}째와 뒷줄 ${lone}째`).toBeGreaterThanOrEqual(22);
        }
      }
    }
  });

  it('셋이 한 줄에 서도 겹치지 않는다', () => {
    // 주인과 싸울 때는 셋이 나란히 서지 않으므로 판이 한 줄이다
    for (const { w, h, dpr, roof } of FIELDS.filter((x) => x.roof < TALLEST)) {
      const f = fitBattle(w, h, dpr);
      const y = yardOf('enemy', { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom });
      const at = [0, 1, 2].map((lane) => stand(y, 0, lane, [3, 0]));
      for (const [i, a] of at.entries()) for (const b of at.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y), `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}`).toBeGreaterThanOrEqual(22);
    }
  });

  it('주인의 졸개는 넷까지 늘어도 서로 겹치지 않고 화면 안에 선다', () => {
    // 몸집이 다른 주인 셋. 가운데에서 왼쪽 끝과 오른쪽 끝까지(도트)
    for (const wide of [[30, 34], [56, 56], [64, 80]] as const) {
      for (const { w, h, dpr, roof } of FIELDS) {
        const f = fitBattle(w, h, dpr);
        const y = yardOf('enemy', { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom });
        // 땅의 깊이가 사람 키의 절반보다 얕으면 앞뒤로 비킬 자리가 없다
        const least = y.bottom - y.top < TALL / 2 ? 12 : 16;
        const lord = { x: Math.min(y.mid + 58 * y.spread, f.width - wide[1] + 8), wide };
        // 앞줄의 첫 자리는 주인이 선다
        const at = [...[1, 2, 3].map((lane) => beside(y, f.width, lord, 0, lane)), ...[0, 1, 2].map((lane) => beside(y, f.width, lord, 1, lane))];
        const name = `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}: ${JSON.stringify(at)}`;
        for (const [i, a] of at.entries()) {
          expect(a.x, name).toBeGreaterThanOrEqual(12);
          expect(a.x, name).toBeLessThanOrEqual(f.width - 12);
          expect(a.y, name).toBeLessThanOrEqual(f.height - 12);
          for (const b of at.slice(i + 1)) expect(Math.hypot(a.x - b.x, a.y - b.y), name).toBeGreaterThanOrEqual(least);
        }
      }
    }
  });

  it('주인의 앞에 넷이 둘러서도 서로의 몸이나 주인의 얼굴을 덮지 않는다', () => {
    /** 곁에 서는 몹의 몸과 주인의 얼굴(도트) */
    const [PUP, FACE] = [{ w: 36, h: 40 }, { w: 48, h: 46 }];
    const shared = (a: Spot, b: Spot, w: number, h: number): number => Math.max(0, w - Math.abs(a.x - b.x)) * Math.max(0, h - Math.abs(a.y - b.y));
    for (const { w, h, dpr, roof } of FIELDS) {
      const f = fitBattle(w, h, dpr);
      const ground: Ground = { left: 0, right: f.width, height: f.height, roof: () => roof / f.zoom };
      const y = yardOf('enemy', ground);
      const body = { wide: [56, 56], tall: 108, rooted: false } as const;
      // 온몸이 다 보이지 않을 만큼 낮은 화면에서는 비킬 자리가 없다
      if (f.height - y.roof < body.tall + 40) continue;
      const lord = throne(y, ground, body);
      const at = [1, 2, 3, 4].map((lane) => beside(y, f.width, { x: lord.x, wide: body.wide }, 0, lane));
      const name = `${w}×${h}, 화소 밀도 ${dpr}, 판 ${roof}: ${JSON.stringify([lord, ...at])}`;
      const face = { x: lord.x, y: lord.y - body.tall + FACE.h };
      for (const [i, a] of at.entries()) {
        expect(Math.abs(a.x - face.x) >= (PUP.w + FACE.w) / 2 || a.y - PUP.h >= face.y || a.y <= face.y - FACE.h, name).toBe(true);
        for (const b of at.slice(i + 1)) expect(shared(a, b, PUP.w, PUP.h) / (PUP.w * PUP.h), name).toBeLessThan(0.2);
      }
    }
  });
});
