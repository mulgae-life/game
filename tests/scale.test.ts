import { describe, expect, it } from 'vitest';
import { chrome, fit, pickFace } from '../src/scale';

/** [이름, 화면 폭, 화면 높이, 기기 픽셀 비율] */
const DEVICES: [string, number, number, number][] = [
  ['아이폰 15', 393, 659, 3],
  ['아이폰 SE', 375, 553, 2],
  ['갤럭시 S24', 360, 640, 3],
  ['픽셀 8', 412, 732, 2.625],
  ['아이패드', 820, 1106, 2],
  ['휴대폰 가로', 844, 390, 3],
  ['노트북', 1440, 900, 1],
  ['맥북', 1440, 790, 2],
  ['윈도우 125%', 1536, 730, 1.25],
  ['QHD 모니터', 2560, 1300, 1],
  ['4K 모니터', 3840, 2000, 1],
];
const whole = (x: number): number => Math.abs(x - Math.round(x));

describe('배율', () => {
  for (const [name, w, h, dpr] of DEVICES) {
    it(`${name}: 도트와 글자가 기기 픽셀에 딱 맞는다`, () => {
      const f = fit(w, h * 0.55, dpr);
      expect(whole(f.zoom * dpr)).toBeLessThan(1e-6);
      expect(f.width * f.zoom).toBeGreaterThanOrEqual(w - 1e-6);
      expect(f.height * f.zoom).toBeGreaterThanOrEqual(h * 0.55 - 1e-6);

      const c = chrome(w, h, dpr);
      expect(whole(c.unit * dpr)).toBeLessThan(1e-6);
      const px: Record<string, number> = { Galmuri11: 12, Galmuri14: 15, Galmuri9: 10 };
      for (const face of [c.body, c.small, c.large]) expect(whole((face.size * dpr) / px[face.family]!)).toBeLessThan(1e-6);
      // 휴대폰에서 읽을 수 있는 크기인지
      expect(c.body.size).toBeGreaterThanOrEqual(14);
      expect(c.small.size).toBeGreaterThanOrEqual(11.5);
      expect(c.large.size).toBeGreaterThan(c.body.size);
    });
  }

  it('아주 좁은 휴대폰에서도 첫 화면 제목(도트 233개)이 화면 안에 들어온다', () => {
    for (const [w, dpr] of [[320, 1], [320, 2], [320, 3], [360, 2], [360, 3], [375, 2], [393, 3]] as const) expect(chrome(w, 640, dpr).unit * 233, `폭 ${w}, 비율 ${dpr}`).toBeLessThanOrEqual(w);
  });

  it('명령판의 폭이 넓은 화면에서는 화면의 36%를 넘지 않고, 아주 큰 화면에서도 5분의 1보다 넓다', () => {
    for (const [name, w, h, dpr] of DEVICES.slice(6)) {
      const share = (chrome(w, h, dpr).unit * 256 + 40) / w;
      expect(share, name).toBeLessThanOrEqual(0.36);
      expect(share, name).toBeGreaterThan(0.2);
    }
  });

  it('휴대폰에서는 가로로 아홉 칸 이상 보인다', () => {
    for (const [name, w, h, dpr] of DEVICES.slice(0, 4)) expect(fit(w, h * 0.55, dpr).width / 24, name).toBeGreaterThanOrEqual(9);
  });

  it('바라는 크기에 가장 가까운 글꼴을 고른다', () => {
    expect(pickFace(16, 1)).toEqual({ family: 'Galmuri14', size: 15 });
    expect(pickFace(12, 1)).toEqual({ family: 'Galmuri11', size: 12 });
  });
});
