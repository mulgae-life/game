import { describe, expect, it } from 'vitest';
import { ATLAS, TILE } from '../src/assets';
import { SIGHT } from '../src/core/room';
import { chrome, fitBattle, fitField, pickFace } from '../src/scale';
import { layoutTitle } from '../src/ui/TitleArt';

/** 손에 쥐고 보는 화면의 짧은 쪽 폭과 화소 밀도. 기기를 하나씩 적지 않고 나올 수 있는 값을 모두 섞는다 */
const HANDS = [320, 344, 360, 375, 384, 390, 393, 402, 412, 430, 480, 600, 768, 820].flatMap((w) => [2, 2.5, 2.625, 2.75, 2.8125, 3, 3.5, 3.75, 4].map((dpr) => [w, dpr] as const));
/** 브라우저의 막대를 뺀 높이가 폭의 몇 배인지. 막대가 다 보일 때와 화면을 다 쓸 때 */
const TALL = [1.45, 1.75, 2.15];
/** 책상에 놓고 보는 화면 */
const DESKS = [[1024, 640, 1], [1280, 632, 1], [1366, 650, 1], [1440, 790, 2], [1536, 730, 1.25], [1920, 953, 1], [2560, 1300, 1], [2560, 1300, 1.5], [3440, 1313, 1], [3840, 2033, 1], [900, 1300, 1]] as const;
const SCREENS = [...HANDS.flatMap(([w, dpr]) => TALL.flatMap((t) => [[w, w * t, dpr], [w * t, w * 0.82, dpr]] as const)), ...DESKS];

const off = (x: number): number => Math.abs(x - Math.round(x));
const at = ([w, h, dpr]: readonly [number, number, number]): string => `${Math.round(w)}×${Math.round(h)}, 화소 밀도 ${dpr}`;

describe('배율', () => {
  it('어느 화면에서나 도트와 글자가 기기 픽셀에 딱 맞고, 화면을 빈틈없이 채운다', () => {
    const px: Record<string, number> = { Galmuri11: 12, Galmuri14: 15, Galmuri9: 10 };
    for (const s of SCREENS) {
      const [w, h, dpr] = s;
      for (const f of [fitField(w, h, dpr), fitBattle(w, h * 0.65, dpr)]) expect(off(f.zoom * dpr), at(s)).toBeLessThan(1e-6);
      const f = fitField(w, h, dpr);
      expect(f.width * f.zoom, at(s)).toBeGreaterThanOrEqual(w - 1e-6);
      expect(f.height * f.zoom, at(s)).toBeGreaterThanOrEqual(h - 1e-6);
      const c = chrome(w, h, dpr);
      for (const dot of [c.unit, c.pic, c.grip]) expect(off(dot * dpr), at(s)).toBeLessThan(1e-6);
      for (const face of [c.body, c.small, c.large]) expect(off((face.size * dpr) / px[face.family]!), at(s)).toBeLessThan(1e-6);
    }
  });

  it('첫 화면의 제목 글씨는 도트가 뭉개지지 않고, 찌그러지지 않고, 화면 위쪽 안에 들어간다', () => {
    for (const s of SCREENS) for (const foot of [60, 100, 150]) {
      const [w, h, dpr] = s;
      const { logo } = layoutTitle(w, h, dpr, foot);
      const name = `${at(s)}, 단추 높이 ${foot}`;
      expect(off((logo.w * dpr) / ATLAS.logo[0]), name).toBeLessThan(1e-6);
      expect(logo.w / logo.h, name).toBeCloseTo(ATLAS.logo[0] / ATLAS.logo[1], 6);
      expect(logo.x, name).toBeGreaterThanOrEqual(0);
      expect(logo.x + logo.w, name).toBeLessThanOrEqual(w);
      expect(logo.y + logo.h, name).toBeLessThanOrEqual(h * 0.7);
    }
  });

  it('손에 쥔 화면에서는 읽을 만하면서 크지 않다', () => {
    for (const [w, dpr] of HANDS) {
      const c = chrome(w, w * 1.75, dpr);
      const name = at([w, w * 1.75, dpr]);
      expect(c.body.size, `본문 ${name}`).toBeGreaterThanOrEqual(13);
      expect(c.body.size, `본문 ${name}`).toBeLessThanOrEqual(16);
      expect(c.small.size, `작은 글 ${name}`).toBeGreaterThanOrEqual(11.4);
      expect(c.small.size, `작은 글 ${name}`).toBeLessThanOrEqual(13.5);
      expect(c.large.size, `큰 글 ${name}`).toBeGreaterThan(c.body.size + 3);
    }
  });

  it('스틱(도트 64개)은 어느 화소 밀도에서나 엄지로 다루기 알맞은 크기다', () => {
    for (const [w, dpr] of HANDS) {
      const size = chrome(w, w * 1.75, dpr).grip * 64;
      expect(size, at([w, w * 1.75, dpr])).toBeGreaterThanOrEqual(92);
      expect(size, at([w, w * 1.75, dpr])).toBeLessThanOrEqual(116);
    }
  });

  it('지도는 너무 좁지도 너무 자잘하지도 않게 보인다', () => {
    for (const s of SCREENS) {
      const f = fitField(...s);
      expect(f.width / TILE, `가로 칸 ${at(s)}`).toBeGreaterThanOrEqual(8);
      expect(f.height / TILE, `세로 칸 ${at(s)}`).toBeGreaterThanOrEqual(7.5);
      expect(f.width / TILE, `가로 칸 ${at(s)}`).toBeLessThanOrEqual(34);
    }
  });

  it('굴의 방은 어느 화면에서나 한눈에 들어온다', () => {
    for (const s of SCREENS) {
      const [free, room] = [fitField(...s), fitField(...s, SIGHT)];
      expect(room.width / TILE, `가로 칸 ${at(s)}`).toBeGreaterThanOrEqual(SIGHT.w);
      expect(room.height / TILE, `세로 칸 ${at(s)}`).toBeGreaterThanOrEqual(SIGHT.h);
      expect(off(room.zoom * s[2]), at(s)).toBeLessThan(1e-6);
      // 이미 다 들어오던 화면에서는 다른 지도와 크기가 같다
      const fits = free.width / TILE >= SIGHT.w && free.height / TILE >= SIGHT.h;
      expect(room.zoom, at(s)).toBe(fits ? free.zoom : Math.min(free.zoom, room.zoom));
    }
  });

  it('전투는 양편이 서는 폭이 거의 다 보인다', () => {
    for (const [w, dpr] of HANDS) for (const t of TALL) expect(fitBattle(w, w * t * 0.62, dpr).width, at([w, w * t, dpr])).toBeGreaterThanOrEqual(200);
  });

  it('첫 화면의 제목(도트 233개)이 화면 안에 들어온다', () => {
    for (const [w, dpr] of HANDS) expect(chrome(w, w * 1.75, dpr).unit * 233, at([w, w * 1.75, dpr])).toBeLessThanOrEqual(w);
  });

  it('큰 화면에서는 글자와 도트가 화면을 따라 자란다', () => {
    const near = chrome(1024, 640, 1);
    const far = chrome(3840, 2033, 1);
    expect(far.body.size / near.body.size).toBeGreaterThan(2);
    expect(far.unit / near.unit).toBeGreaterThan(3);
  });

  it('바라는 크기에 가장 가까운 글꼴을 고른다', () => {
    expect(pickFace(16, 1)).toEqual({ family: 'Galmuri14', size: 15 });
    expect(pickFace(12, 1)).toEqual({ family: 'Galmuri11', size: 12 });
  });

  it('손에 쥔 화면의 작은 글에는 받침이 뭉치는 글꼴을 쓰지 않는다', () => {
    for (const [w, dpr] of HANDS) for (const face of [chrome(w, w * 1.75, dpr).body, chrome(w, w * 1.75, dpr).small]) expect(face.family, at([w, w * 1.75, dpr])).not.toBe('Galmuri9');
  });
});
