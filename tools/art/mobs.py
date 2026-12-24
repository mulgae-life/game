"""몹 일곱 종과 보스 구미호.

실행: python3 tools/art/mobs.py
결과: public/assets/mobs.png(48x48, 5x7칸), public/assets/gumiho.png(96x96, 5x2칸)
열: 대기1, 대기2, 이동, 공격, 피격. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw

from pix import INK, PAL, Cv, off_palette, rgba, save, sheet

P = PAL
WHITE = "#ffffff"
Pt = tuple[float, float]
Ramp = Sequence[str]

# 왼쪽 위 앞에서 오는 빛
_L = np.array([-0.52, -0.70, 0.49])
_L = _L / np.linalg.norm(_L)

FOX = P["fox"]
FIRE = P["fire"]
FF = P["foxfire"]
IV = P["ivory"]
ROCK = P["rock"]
HAIR = P["hair"]
SKIN = P["skin"]


def spline(pts: Sequence[Sequence[float]], n: int = 40) -> np.ndarray:
    """캣멀롬 곡선. 좌표와 반지름을 함께 보간한다"""
    a = np.array(pts, float)
    if len(a) == 2:
        t = np.linspace(0, 1, n * 2)[:, None]
        return a[0] * (1 - t) + a[1] * t
    q = np.vstack([2 * a[0] - a[1], a, 2 * a[-1] - a[-2]])
    out = []
    for i in range(1, len(q) - 2):
        p0, p1, p2, p3 = q[i - 1 : i + 3]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(
                0.5
                * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t**2 + (3 * p1 - p0 - 3 * p2 + p3) * t**3)
            )
    out.append(a[-1])
    return np.array(out)


class Art:
    """덩어리 단위로 그리는 캔버스. 부위마다 빛 방향에 맞춘 단계 명암을 넣는다"""

    def __init__(self, w: int, h: int):
        self.cv = Cv(w, h)
        self.w, self.h = w, h
        self.yy, self.xx = np.mgrid[0:h, 0:w].astype(float)
        self.ang, self.piv, self.off = 0.0, (0.0, 0.0), (0.0, 0.0)

    # ---- 자세 변환
    def pose(self, ang: float = 0, piv: Pt = (24, 40), off: Pt = (0, 0)) -> "Art":
        self.ang, self.piv, self.off = math.radians(ang), piv, off
        return self

    def at(self, x: float, y: float) -> Pt:
        c, s = math.cos(self.ang), math.sin(self.ang)
        dx, dy = x - self.piv[0], y - self.piv[1]
        return (self.piv[0] + c * dx - s * dy + self.off[0], self.piv[1] + s * dx + c * dy + self.off[1])

    def ip(self, x: float, y: float) -> tuple[int, int]:
        a, b = self.at(x, y)
        return (math.floor(a + 0.5), math.floor(b + 0.5))

    # ---- 내부
    def _alpha(self) -> np.ndarray:
        return np.array(self.cv.im)[:, :, 3] > 0

    def _put(self, mask: np.ndarray, idx: np.ndarray, ramp: Ramp) -> None:
        a = np.array(self.cv.im)
        for i, c in enumerate(ramp):
            a[mask & (idx == i)] = rgba(c)
        self.cv.im = Image.fromarray(a, "RGBA")
        self.cv.d = ImageDraw.Draw(self.cv.im)

    @staticmethod
    def _tidy(mask: np.ndarray, idx: np.ndarray) -> np.ndarray:
        """홀로 떨어진 명암 픽셀을 이웃 색으로 맞춘다"""
        h, w = mask.shape
        out = idx.copy()
        for y, x in zip(*np.nonzero(mask)):
            nb = [
                idx[y + j, x + i]
                for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1))
                if 0 <= x + i < w and 0 <= y + j < h and mask[y + j, x + i]
            ]
            if nb and idx[y, x] not in nb:
                out[y, x] = max(set(nb), key=nb.count)
        return out

    def _sep(self, mask: np.ndarray, color: str | None, full: bool = False) -> None:
        """먼저 그린 부위와 만나는 오른쪽·아래 경계에 그늘선을 넣는다"""
        if color is None:
            return
        a = self._alpha() & ~mask
        m = np.zeros_like(mask)
        m[1:, :] |= mask[:-1, :]
        m[:, 1:] |= mask[:, :-1]
        if full:
            m[:-1, :] |= mask[1:, :]
            m[:, :-1] |= mask[:, 1:]
        m &= a
        # 이어지지 않는 한 점짜리 선은 얼룩으로 보이므로 뺀다
        pad = np.pad(m, 1).astype(int)
        near = sum(np.roll(pad, (j, i), (0, 1)) for j in (-1, 0, 1) for i in (-1, 0, 1) if i or j)[1:-1, 1:-1]
        self._put(m & (near > 0), np.zeros(mask.shape, int), [color])

    @staticmethod
    def _tone(lum: np.ndarray, n: int, bias: float) -> np.ndarray:
        cuts = {1: [], 2: [0.25], 3: [0.05, 0.62], 4: [-0.12, 0.38, 0.84], 5: [-0.3, 0.12, 0.52, 0.88]}[n]
        return sum(((lum + bias > c).astype(int) for c in cuts), np.zeros(lum.shape, int))

    # ---- 부위
    def limb(
        self,
        pts: Sequence[Pt],
        radii: Sequence[float],
        ramp: Ramp,
        sep: str | None = None,
        bias: float = 0,
        clip: np.ndarray | None = None,
        tip: tuple[Ramp, float] | None = None,
        full: bool = False,
        bands: tuple[Ramp, float, float] | None = None,
        fur: tuple[float, float] | None = None,
    ) -> np.ndarray:
        """굵기가 변하는 곡선 덩어리. tip=(색, 시작비율)이면 끝부분 색이 바뀐다.
        fur=(깊이, 개수)면 가장자리가 털처럼 들쭉날쭉해진다"""
        q = [(*self.at(*p), r) for p, r in zip(pts, radii, strict=True)]
        s = spline(q)
        r = np.maximum(s[:, 2], 0.55)
        dx = self.xx[..., None] - s[:, 0]
        dy = self.yy[..., None] - s[:, 1]
        k = np.hypot(dx, dy) / r
        j = k.argmin(-1)
        kk = np.take_along_axis(k, j[..., None], -1)[..., 0]
        nx = np.take_along_axis(dx, j[..., None], -1)[..., 0] / r[j]
        ny = np.take_along_axis(dy, j[..., None], -1)[..., 0] / r[j]
        mask = kk <= (1.0 if fur is None else 1.0 + fur[0] * (1 - 2 * ((j / (len(s) - 1) * fur[1]) % 1.0)))
        if clip is not None:
            mask &= clip
        lum = nx * _L[0] + ny * _L[1] + np.sqrt(np.clip(1 - kk**2, 0, 1)) * _L[2]
        self._sep(mask, sep, full)
        idx = self._tidy(mask, self._tone(lum, len(ramp), bias))
        self._put(mask, idx, ramp)
        t = j / (len(s) - 1)
        if tip:
            zig = 0.05 * ((np.floor((nx * 0.9 + ny * 0.6 + 2) * 2.2) % 2) * 2 - 1)
            self._put(mask & (t > tip[1] + zig), np.minimum(idx, len(tip[0]) - 1), tip[0])
        if bands:
            # 등 쪽에만 도는 무늬
            on = ((t * bands[1]) % 1.0 < bands[2]) & (ny * 1.0 + nx * 0.2 < 0.35)
            self._put(mask & on, idx, bands[0])
        return mask

    def ell(
        self,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        ramp: Ramp,
        rot: float = 0,
        sep: str | None = None,
        bias: float = 0,
        clip: np.ndarray | None = None,
        full: bool = False,
    ) -> np.ndarray:
        x0, y0 = self.at(cx, cy)
        a = math.radians(rot) + self.ang
        dx, dy = self.xx - x0, self.yy - y0
        u = (dx * math.cos(a) + dy * math.sin(a)) / rx
        v = (-dx * math.sin(a) + dy * math.cos(a)) / ry
        k = np.hypot(u, v)
        mask = k <= 1.0
        if clip is not None:
            mask &= clip
        nx = u * math.cos(a) - v * math.sin(a)
        ny = u * math.sin(a) + v * math.cos(a)
        lum = nx * _L[0] + ny * _L[1] + np.sqrt(np.clip(1 - k**2, 0, 1)) * _L[2]
        self._sep(mask, sep, full)
        self._put(mask, self._tidy(mask, self._tone(lum, len(ramp), bias)), ramp)
        return mask

    def poly_mask(self, pts: Sequence[Pt]) -> np.ndarray:
        im = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(im).polygon([self.ip(*p) for p in pts], fill=1)
        return np.array(im)

    def poly(self, pts: Sequence[Pt], c: str, sep: str | None = None, full: bool = False) -> np.ndarray:
        m = self.poly_mask(pts)
        self._sep(m, sep, full)
        self._put(m, np.zeros(m.shape, int), [c])
        return m

    def line(self, pts: Sequence[Pt], c: str, clip: np.ndarray | None = None) -> None:
        im = Image.new("1", (self.w, self.h), 0)
        ImageDraw.Draw(im).line([self.ip(*p) for p in pts], fill=1)
        m = np.array(im)
        if clip is not None:
            m &= clip
        self._put(m, np.zeros(m.shape, int), [c])

    def px(self, pts: Sequence[Pt], c: str) -> None:
        for p in pts:
            self.cv.px(*self.ip(*p), c)

    def stamp(self, x: float, y: float, pts: Sequence[tuple[int, int]], c: str) -> None:
        """자세가 기울어도 눈과 이빨 모양은 흐트러지지 않게 기준점만 옮겨 찍는다"""
        bx, by = self.ip(x, y)
        self.cv.dots([(bx + i, by + j) for i, j in pts], c)

    def grid(self, x: float, y: float, rows: Sequence[str], legend: dict[str, str]) -> None:
        self.cv.grid(*self.ip(x, y), rows, legend)

    def outline(self) -> "Art":
        self.cv.outline(INK)
        return self

    def under(self, other: "Art") -> None:
        """other를 뒤에 깐다"""
        base = other.cv.copy()
        base.paste(self.cv, 0, 0)
        self.cv = base


def _flat(a: Art, x: float, y: float, h: float, w: float, lean: float, c: str) -> None:
    pts = [(*a.at(x, y), w), (*a.at(x + lean * 0.15, y - h * 0.4), w * 0.75), (*a.at(x + lean, y - h), 0.3)]
    s = spline(pts)
    d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]) / np.maximum(s[:, 2], 0.5)
    m = d.min(-1) <= 1
    a._put(m, np.zeros(m.shape, int), [c])


ACORN = ["..k..", ".ccc.", "ccccc", "lnnnd", "lnnnd", ".nnd.", "..d.."]
ACORN_C = {
    "k": P["dirt"][0],
    "c": P["dirt"][1],
    "l": P["dirt"][5],
    "n": P["dirt"][3],
    "d": P["dirt"][2],
}


# ---------------------------------------------------------------- 다람쥐
def squirrel(f: int) -> Art:
    a = Art(48, 48)
    B = FOX
    T = [P["dirt"][0], P["dirt"][1], P["dirt"][2], P["dirt"][3]]
    L = [P["dirt"][4], P["paper"][3]]
    dk = P["dirt"][0]

    def head(x: float, y: float, eye: str = "o") -> None:
        a.limb([(x + 4, y - 3), (x + 5, y - 6.2)], [1.6, 0.9], B[:2])
        a.ell(x, y, 5.6, 4.7, B, sep=dk)
        a.ell(x - 4, y + 1.6, 2.4, 2, L)
        a.ell(x - 0.5, y + 2.6, 2.6, 1.6, L)
        a.limb([(x + 1.6, y - 3), (x + 2.6, y - 6.6)], [1.8, 0.9], [B[1], B[2]], sep=dk)
        a.px([(x + 2, y - 4)], B[0])
        if eye == "o":
            a.line([(x - 3, y - 2), (x + 3, y - 2)], L[0])
            a.line([(x, y), (x + 4, y)], dk)
            a.line([(x, y + 1), (x + 3, y + 1)], L[0])
        if eye == "o":
            a.px([(x - 2, y - 1), (x - 1, y - 1), (x - 2, y), (x - 1, y)], INK)
            a.px([(x - 2, y - 1)], WHITE)
        else:
            a.px([(x - 3, y - 1), (x - 2, y), (x - 1, y), (x, y - 1)], INK)
        a.px([(x - 6, y + 1)], INK)

    def tail(pts: Sequence[Pt], rr: Sequence[float]) -> None:
        m = a.limb(pts, rr, T, fur=(0.12, 9))
        a.limb([(p[0] + 0.4, p[1] + 0.6) for p in pts], [r * 0.42 for r in rr], [P["dirt"][0], P["dirt"][1]], clip=m)

    if f in (0, 1):
        b = f
        s = f * 1.2
        tail([(26, 40), (33, 39.6), (37, 34), (34.5 + s * 0.3, 28), (33 + s, 22 + b), (38 + s, 19.5 + b)], [2, 3.6, 5, 4.6, 4.4, 2.6])
        body = a.limb([(18.5, 30 + b), (20.5, 35), (22, 38.5)], [4.4, 5.8, 5.4], B, sep=dk)
        a.ell(15.5, 36, 2.8, 5, L, clip=body)
        for d, c in ((0, dk), (-1, L[1]), (-2, L[0]), (-3, dk)):
            a.line([(22.4 + d, 28 + b), (25.6 + d, 32), (26.6 + d, 37)], c, body)
        a.ell(23, 39.4, 4.4, 3.9, B, sep=FOX[0], full=True)
        a.limb([(24, 42.6), (16.5, 42.6)], [1.1, 1.1], [FOX[0], FOX[1]])
        head(16, 25 + b)
        a.grid(8, 30 + b, ACORN, ACORN_C)
        a.limb([(18.5, 32 + b), (15.5, 35 + b), (12.8, 34 + b)], [1.7, 1.4, 1.2], [FOX[1], FOX[2]], sep=FOX[0], full=True)
    elif f == 2:
        tail([(33, 36), (38, 33), (38, 26), (34, 21), (38, 17)], [2.4, 4, 4.6, 4, 2.2])
        a.limb([(19, 37), (14, 42)], [1.6, 1.2], B[:2])
        a.limb([(31, 37), (37, 42)], [2, 1.2], B[:2])
        body = a.limb([(18, 34), (25, 33), (31, 35)], [4.2, 5, 5], B, sep=dk)
        a.line([(18, 30), (25, 29), (33, 32)], dk, body)
        a.line([(18, 31), (25, 30), (34, 33)], L[1], body)
        a.line([(18, 32), (25, 31), (34, 34)], dk, body)
        a.limb([(20, 38), (28, 38)], [1.4, 1.2], L, clip=body)
        a.limb([(31, 38), (28, 41), (24, 42.4)], [3.2, 1.8, 1.1], B[:3], sep=FOX[0], full=True)
        a.limb([(18, 37), (17, 40), (20, 42.4)], [1.8, 1.3, 1.1], B[:3])
        head(13.5, 29)
    elif f == 3:
        tail([(32, 30), (37, 30), (40.5, 25), (40, 18), (43, 14)], [2.2, 3.6, 4.2, 3.4, 1.8])
        a.limb([(29, 32), (36, 37), (41, 40)], [3, 1.8, 1.1], B[:2])
        body = a.limb([(17, 27), (24, 28), (30, 31)], [4, 5, 4.8], B, sep=dk)
        a.line([(18, 23), (25, 24), (33, 28)], dk, body)
        a.line([(18, 24), (25, 25), (33, 29)], L[1], body)
        a.line([(18, 25), (25, 26), (33, 30)], dk, body)
        a.limb([(18, 31), (27, 33)], [1.5, 1.4], L, clip=body)
        a.limb([(30, 33), (33, 38), (38, 42)], [3.2, 1.9, 1.1], B[:3], sep=FOX[0], full=True)
        a.limb([(17, 30), (11, 34), (6, 34)], [1.8, 1.4, 1.2], B[:2])
        head(13, 23)
        a.px([(8, 27), (9, 27)], INK)
        a.px([(8, 28)], WHITE)
        a.limb([(18, 30), (13, 32), (8, 30.5)], [2, 1.6, 1.3], [FOX[1], FOX[2]], sep=FOX[0], full=True)
        a.grid(2, 27, ACORN, ACORN_C)
    else:
        tail([(28, 40), (34, 39), (40, 36), (40.5, 29), (36, 25)], [2, 3.2, 4.2, 4, 2.2])
        a.pose(18, (22, 42), (2, 0))
        body = a.limb([(18.5, 31), (20.5, 35), (22, 38.5)], [4.4, 5.6, 5.2], B, sep=dk)
        a.ell(15.5, 36, 2.8, 5, L, clip=body)
        for d, c in ((0, dk), (-1, L[1]), (-2, L[0]), (-3, dk)):
            a.line([(22.4 + d, 28), (25.6 + d, 32), (26.6 + d, 37)], c, body)
        a.limb([(17, 33), (12, 31)], [1.6, 1.2], [FOX[1], FOX[2]], sep=FOX[0], full=True)
        head(16, 26, "x")
        a.pose()
        a.ell(25, 39.6, 4.4, 3.7, B, sep=FOX[0], full=True)
        a.limb([(25, 42.6), (18, 42)], [1.1, 1.1], [FOX[0], FOX[1]])
        a.grid(5, 37, ACORN, ACORN_C)
    return a.outline()


# ---------------------------------------------------------------- 토끼
def rabbit(f: int) -> Art:
    a = Art(48, 48)
    B = [IV[1], IV[2], P["paper"][3], IV[3]]
    D = [IV[0], IV[1], IV[2]]
    sp = IV[0]

    def ear(p: Sequence[Pt], far: bool = False) -> None:
        a.limb(p, [1.7, 2.3, 0.9], D[1:] if far else B[1:], sep=None if far else sp, full=True)
        if not far:
            a.line([p[0], p[1]], SKIN[2])

    def head(x: float, y: float, eye: str = "o") -> None:
        a.ell(x, y, 5.6, 4.9, B, sep=sp)
        a.ell(x - 3.6, y + 1.4, 3, 2.7, B[1:])
        a.px([(x - 6, y + 0.6), (x - 6, y + 1.6)], SKIN[1])
        a.px([(x - 5, y + 3), (x - 4, y + 3)], sp)
        if eye == "o":
            a.px([(x - 2, y - 1), (x - 1, y - 1), (x - 2, y), (x - 1, y)], INK)
            a.px([(x - 2, y - 1)], WHITE)
        else:
            a.px([(x - 3, y - 1), (x - 2, y), (x - 1, y), (x, y - 1)], INK)

    if f in (0, 1):
        b = f
        a.ell(37.5, 37, 3, 2.8, B, sep=sp)
        a.limb([(19, 36), (18, 42.5)], [2, 1.3], D)
        a.limb([(20, 36 + b * 0.5), (26, 35 + b * 0.5), (30, 36)], [5.6, 7.4, 7.4], B, sep=sp)
        a.ell(30, 38, 5.8, 5, B, sep=IV[1])
        a.limb([(33, 42.4), (24.5, 42.4)], [1.4, 1.4], B[:3], sep=sp)
        a.limb([(20, 38), (18, 42), (16, 42.6)], [2.3, 1.5, 1.2], B[:3], sep=sp)
        ear([(19, 26 + b), (24 + b, 21 + b), (28 + b * 2, 18 + b * 3)], True)
        head(16, 30 + b)
        ear([(17, 25.5 + b), (18.5, 20 + b), (20, 16 + b)])
    elif f == 2:
        a.ell(38, 27, 2.8, 2.6, B)
        a.limb([(33, 32), (39, 36), (43, 40)], [3, 2, 1.4], D)
        a.limb([(18, 33), (12, 37), (9, 41)], [2, 1.5, 1.2], D)
        a.limb([(19, 29), (26, 28), (32, 30)], [5, 6.4, 6.4], B, sep=sp)
        a.ell(33, 31.5, 5, 4.6, B, sep=IV[1])
        a.limb([(34, 34), (37, 38), (42, 42)], [2.6, 1.8, 1.4], B[:3], sep=sp)
        a.limb([(19, 33), (15, 38), (13, 42)], [2.2, 1.6, 1.3], B[:3], sep=sp)
        ear([(18, 21), (24, 18), (29, 17)], True)
        head(14, 25)
        ear([(16, 20.5), (21, 16.5), (26, 13)])
    elif f == 3:
        a.pose(0, (24, 40), (0, 0))
        a.ell(37, 34, 2.8, 2.6, B)
        a.limb([(33, 36), (40, 40), (44, 42)], [3, 2, 1.3], D)
        a.limb([(30, 33), (24, 29), (18, 25)], [6.8, 6.2, 5], B, sep=sp)
        a.ell(31, 36, 5.4, 4.8, B, sep=IV[1])
        a.limb([(32, 39), (36, 42), (41, 42.4)], [2.8, 1.6, 1.3], B[:3], sep=sp)
        a.limb([(20, 27), (13, 31), (6, 31)], [2.2, 1.7, 1.5], D)
        ear([(18, 17), (25, 17), (31, 19)], True)
        head(13, 20)
        ear([(16, 15.5), (22, 13), (28, 12)])
        a.poly([(8, 23), (13, 23), (10, 26)], P["red"][0])
        a.px([(8, 23), (8, 24)], WHITE)
        a.px([(12, 17), (11, 17), (10, 18)], INK)
        a.limb([(19, 29), (12, 27.5), (5, 25)], [2.4, 1.8, 1.7], B[:3], sep=sp)
    else:
        a.ell(39, 38, 3, 2.8, B, sep=sp)
        a.limb([(24, 34), (29, 36), (32, 37)], [5.4, 6.8, 6.4], B, sep=sp)
        a.ell(33, 38.4, 5.4, 4.6, B, sep=IV[1])
        a.limb([(33, 42.4), (26, 41.4)], [1.4, 1.5], B[:3], sep=sp)
        a.limb([(22, 34), (16, 35), (12, 33)], [2.1, 1.6, 1.3], B[:3], sep=sp)
        a.limb([(23, 37), (18, 40), (14, 40)], [2.1, 1.6, 1.3], B[:3], sep=sp)
        ear([(24, 23), (30, 23), (35, 27)], True)
        head(20, 27, "x")
        ear([(22, 22), (27, 18), (33, 19)])
    return a.outline()


# ---------------------------------------------------------------- 시궁쥐
def rat(f: int) -> Art:
    a = Art(48, 48)
    B = ROCK[1:5]
    D = ROCK[0:3]
    PK = [SKIN[0], SKIN[1], SKIN[2]]
    sp = ROCK[0]

    def head(x: float, y: float, up: float = 0, mouth: bool = False, eye: str = "r") -> None:
        """x, y는 머리통 중심. up은 주둥이 각도"""
        a.ell(x + 4, y - 4.6, 2.4, 2.6, [SKIN[0], SKIN[1]])
        if mouth:
            a.limb([(x - 1, y + 3), (x - 6, y + 6 + up)], [2, 1], [ROCK[1], ROCK[3]])
            a.poly([(x - 1, y + 1), (x - 8, y + 2 + up), (x - 5, y + 5 + up)], P["red"][0])
        a.limb([(x + 1, y), (x - 4, y + 1 + up * 0.4), (x - 9, y + 2 + up)], [4.6, 3.3, 1.2], B, sep=sp)
        a.ell(x + 1.6, y - 4, 2.7, 3, [SKIN[0], SKIN[1], SKIN[2]], sep=sp, full=True)
        a.px([(x - 10, y + 1.6 + up)], SKIN[2])
        a.px([(x - 10, y + 2.6 + up), (x - 9.6, y + 0.6 + up)], SKIN[1])
        ty = y + 4 + up
        a.px([(x - 8, ty), (x - 7, ty), (x - 8, ty + 1), (x - 7, ty + 1)], IV[3])
        a.px([(x - 7, ty + 1)], P["brass"][3])
        if eye == "r":
            a.px([(x - 3, y - 1), (x - 2, y - 1), (x - 3, y), (x - 2, y)], P["red"][2])
            a.px([(x - 3, y - 1)], P["fire"][4])
            a.px([(x - 4, y - 2), (x - 3, y - 2), (x - 2, y - 2), (x - 1, y - 1)], INK)
        else:
            a.px([(x - 4, y - 1), (x - 3, y), (x - 2, y), (x - 1, y - 1)], INK)

    def tail(p: Sequence[Pt]) -> None:
        n = len(p)
        a.limb(p, [1.7 - 1.0 * i / (n - 1) for i in range(n)], [SKIN[0], SKIN[1]])

    def foot(x: float, y: float) -> None:
        a.limb([(x, y), (x - 3.4, y)], [1.1, 0.9], [SKIN[1], SKIN[2]])

    if f in (0, 1, 2):
        b = 1 if f == 1 else 0
        run = f == 2
        if run:
            tail([(35, 34), (39, 30), (43, 30), (44, 25)])
            a.limb([(19, 36), (25, 42)], [2, 1.1], D)
            a.limb([(31, 38), (26, 42)], [2.4, 1.1], D)
            foot(25, 42.6)
        else:
            tail([(33, 40), (39, 42), (44, 39), (41 + b, 34), (44, 29 + b)])
            a.limb([(20, 38), (19, 42)], [2, 1.1], D)
            foot(20, 42.6)
        if run:
            a.limb([(16, 34), (23, 32), (30, 32), (34, 34)], [4.4, 6, 6.6, 4.8], B, sep=sp)
        else:
            a.limb([(17, 36 + b), (22, 32 + b), (28, 32 + b), (32, 37)], [4.6, 6.8, 8, 6.4], B, sep=sp)
        # 등 위 거친 털
        for x, y in ((19, 26), (24, 24), (29, 24), (34, 27)) if run else ((20, 25), (24, 23), (29, 23), (33, 27)):
            a.poly([(x - 1, y + 3 + b), (x + 2, y + b), (x + 2, y + 4 + b)], ROCK[2])
        if run:
            a.limb([(32, 34.5), (36, 38), (40, 42)], [4.6, 2.4, 1.1], B, sep=sp)
            foot(42, 42.6)
            a.limb([(18, 37), (12, 40), (9, 42)], [2.4, 1.6, 1.1], B[:3], sep=sp)
            foot(9, 42.6)
        else:
            a.ell(31, 37.6, 5, 4.8, B, sep=sp, full=True)
            a.limb([(32, 41), (31, 42)], [2, 1.2], B[:3])
            foot(31, 42.6)
            a.limb([(18, 39 + b * 0.5), (16, 42)], [2, 1.1], B[:3], sep=sp)
            foot(15.6, 42.6)
        head(14.5, 32 if run else 34 + b)
    elif f == 3:
        tail([(33, 39), (39, 42), (43.5, 38), (42.5, 31), (45, 27)])
        a.limb([(20, 27), (12, 31)], [2, 1.2], D)
        foot(11.6, 31)
        a.limb([(18, 24), (23, 26), (29, 31), (31, 37)], [4.8, 6.4, 7.2, 6], B, sep=sp)
        for x, y in ((23, 17), (28, 19), (33, 23), (36, 28)):
            a.poly([(x - 2, y + 2), (x + 2, y), (x + 1, y + 5)], ROCK[2])
        a.ell(30, 37.6, 5, 4.8, B, sep=sp, full=True)
        a.limb([(31, 41), (30, 42)], [2, 1.2], B[:3])
        foot(30, 42.6)
        head(15, 20, 1, True)
        a.limb([(20, 29), (14, 27), (9, 30)], [2.2, 1.7, 1.2], B[:3], sep=sp, full=True)
        a.px([(6, 30), (7, 32), (9, 32)], IV[3])
        a.limb([(9, 30), (7.6, 31)], [1.1, 1], [SKIN[1], SKIN[2]])
    else:
        tail([(35, 40), (41, 41), (44, 36), (41.5, 31)])
        a.limb([(21, 34), (26, 32), (31, 34), (34, 38)], [4.8, 6.4, 7, 5.4], B, sep=sp)
        for x, y in ((24, 25), (29, 25), (34, 27)):
            a.poly([(x - 1, y + 3), (x + 2, y - 1), (x + 2, y + 4)], ROCK[2])
        a.ell(33, 38, 4.8, 4.4, B, sep=sp, full=True)
        foot(32, 42.6)
        a.limb([(21, 38), (15, 38)], [1.9, 1.1], B[:3], sep=sp, full=True)
        foot(14.6, 37.6)
        head(20, 30, -4, True, "x")
    return a.outline()


# ---------------------------------------------------------------- 박쥐
def bat(f: int) -> Art:
    a = Art(48, 48)
    B = [HAIR[1], HAIR[2], HAIR[3], ROCK[4]]
    M = P["purple"][1:]

    def wing(root: Pt, wrist: Pt, tips: Sequence[Pt], end: Pt, near: bool) -> None:
        """손목에서 갈라지는 손가락뼈와 그 사이 막"""
        cx = (root[0] + wrist[0]) / 2
        cy = (root[1] + wrist[1]) / 2 + 3
        edge: list[Pt] = [root, wrist]
        seq = [*tips, end]
        for i, t in enumerate(seq):
            edge.append(t)
            if i < len(seq) - 1:
                n = seq[i + 1]
                mx, my = (t[0] + n[0]) / 2, (t[1] + n[1]) / 2
                edge.append((mx + (cx - mx) * 0.32, my + (cy - my) * 0.32))
        m = a.poly(edge, M[1] if near else M[0])
        # 막이 뼈 사이로 꺼지면서 생기는 면
        for i in range(len(seq) - 1):
            t, n = seq[i], seq[i + 1]
            mid = ((t[0] + n[0]) / 2, (t[1] + n[1]) / 2)
            face = a.poly_mask([wrist, t, mid]) & m
            a._put(face, np.zeros(face.shape, int), [M[2] if near else M[1]])
        for t in tips:
            a.line([wrist, t], HAIR[2] if near else HAIR[1])
        a.limb([root, wrist], [1.2, 0.8], [HAIR[2], HAIR[3]])
        if near:
            # 어두운 굴 바닥에서 날개 윤곽이 먼저 보이게 한다
            a.line([wrist, tips[0]], M[3])
        a.px([(wrist[0], wrist[1] - 1)], IV[2])

    def body(x: float, y: float, mouth: bool = False, eye: str = "o") -> None:
        a.limb([(x + 1.5, y + 3), (x + 4, y + 9)], [4.4, 2.4], B, sep=HAIR[0], bias=0.12)
        a.px([(x + 4, y + 12), (x + 6, y + 12)], HAIR[3])
        a.poly([(x + 1, y - 3), (x + 4, y - 9), (x + 5, y - 1)], HAIR[2])
        a.ell(x, y, 4.8, 4.4, B, sep=INK, bias=0.12, full=True)
        a.poly([(x - 3, y - 2), (x - 3, y - 9), (x + 1, y - 4)], HAIR[3])
        a.line([(x - 2, y - 3), (x - 2, y - 6)], SKIN[2])
        a.ell(x - 2.6, y + 1.6, 2.8, 2, [HAIR[3], ROCK[4], ROCK[5]])
        a.stamp(x, y, [(-5, 0), (-4, 0)], INK)
        if eye == "o":
            a.stamp(x, y, [(-4, -3), (-3, -2), (0, -2), (1, -3)], INK)
            a.stamp(x, y, [(-4, -2), (-3, -1), (0, -1), (1, -2)], P["brass"][3])
            a.stamp(x, y, [(-4, -1), (1, -1)], P["red"][2])
        else:
            a.stamp(x, y, [(-4, -2), (-3, -1), (0, -1), (1, -2)], INK)
        if mouth:
            a.ell(x - 2.4, y + 4, 2.8, 2.2, [P["red"][0]])
            a.stamp(x - 2.4, y + 4, [(-2, -1), (-2, 0), (1, -1), (1, 0)], WHITE)
        else:
            a.stamp(x, y, [(-4, 3), (-4, 4), (-1, 3), (-1, 4)], WHITE)

    if f == 0:
        wing((26, 21), (33, 8), [(45, 10), (45, 20), (39, 27)], (27, 27), False)
        wing((18, 22), (13, 7), [(2, 11), (3, 21), (9, 27)], (20, 28), True)
        body(21, 21)
    elif f == 1:
        wing((26, 20), (35, 15), [(45, 24), (42, 32), (36, 34)], (27, 27), False)
        wing((18, 21), (11, 15), [(2, 25), (6, 33), (12, 34)], (20, 27), True)
        body(21, 19)
    elif f == 2:
        wing((27, 20), (32, 6), [(41, 4), (45, 14), (41, 23)], (29, 26), False)
        wing((20, 22), (24, 6), [(28, 2), (36, 9), (35, 20)], (26, 28), True)
        body(17, 21)
    elif f == 3:
        wing((25, 21), (30, 6), [(38, 2), (45, 8), (43, 17)], (31, 25), False)
        wing((19, 25), (31, 14), [(43, 14), (45, 25), (39, 32)], (28, 31), True)
        a.pose(-28, (14, 27))
        body(13, 26, True)
        a.pose()
    else:
        wing((29, 23), (36, 17), [(43, 25), (41, 34), (36, 36)], (30, 30), False)
        wing((20, 24), (15, 17), [(9, 27), (13, 36), (19, 37)], (24, 31), True)
        a.pose(24, (25, 24))
        body(24, 22, True, "x")
        a.pose()
    return a.outline()


# ---------------------------------------------------------------- 뱀
def snake(f: int) -> Art:
    a = Art(48, 48)
    LF = P["leaf"]
    B = [LF[1], LF[2], LF[3], LF[4]]
    PT = [LF[0], LF[0], LF[1], LF[2]]
    BL = [P["dirt"][2], P["dirt"][4], P["paper"][3]]
    sp = LF[0]

    def loop(cx: float, cy: float, rx: float, ry: float, r: float, n: float, front: bool) -> None:
        rng = np.linspace(0, math.pi, 7) if front else np.linspace(math.pi, 2 * math.pi, 7)
        pts = [(cx + rx * math.cos(t), cy + ry * math.sin(t)) for t in rng]
        a.limb(pts, [r] * 7, B if front else [LF[0], LF[1], LF[2]], sep=INK if front else None, full=front, bands=(PT, n, 0.42))

    def coil(dx: float = 0, b: float = 0) -> None:
        a.limb([(36 + dx, 40), (41, 42), (45, 40)], [2.2, 1.6, 0.6], B)
        loop(26 + dx, 37.5, 11, 2.4, 3.6, 5, False)
        loop(26 + dx, 37.5, 11, 2.4, 3.6, 6, True)
        loop(26.5 + dx, 32.5 + b, 7.5, 2, 3.2, 4, False)
        loop(26.5 + dx, 32.5 + b, 7.5, 2, 3.2, 5, True)

    def neck(p: Sequence[Pt], r: Sequence[float], n: float) -> None:
        a.limb(p, r, B, sep=INK, full=True, bands=(PT, n, 0.45))

    def head(x: float, y: float, mouth: float = 0, eye: str = "o", tongue: int = 0) -> None:
        if mouth:
            a.limb([(x + 1, y + 2), (x - 6, y + 2 + mouth)], [2.2, 1.2], BL)
            a.poly([(x + 1, y + 1), (x - 8, y), (x - 6, y + 1 + mouth)], P["red"][1])
        a.limb([(x + 3, y), (x - 1, y - 0.6), (x - 6.5, y + 0.8 - mouth * 0.25)], [2.8, 3.9, 1.8], B, sep=INK)
        if not mouth:
            a.line([(x - 7, y + 2), (x - 1, y + 2.6), (x + 2, y + 1)], LF[0])
            a.line([(x - 5, y + 3), (x, y + 3)], BL[1])
        a.line([(x, y - 4), (x + 4, y - 2)], LF[0])
        if eye == "o":
            a.px([(x - 3, y - 1), (x - 2, y - 1), (x - 3, y - 2)], P["brass"][3])
            a.px([(x - 2, y - 1)], INK)
            a.px([(x - 4, y - 2), (x - 3, y - 3), (x - 2, y - 2)], LF[0])
        else:
            a.px([(x - 4, y - 2), (x - 3, y - 1), (x - 2, y - 1), (x - 1, y - 2)], INK)
        if mouth:
            a.px([(x - 6, y + 2 - mouth * 0.2), (x - 6, y + 3 - mouth * 0.2), (x - 3, y + 2), (x - 3, y + 3)], WHITE)

    tongue_px: list[Pt] = []
    if f in (0, 1, 2):
        b = 1 if f == 1 else 0
        dx = 0
        coil(0, b * 0.5)
        if f == 2:
            neck([(29, 31), (30, 25), (23, 21), (16, 22)], [3.4, 3.2, 3, 2.6], 7)
            hx, hy = 13, 21
        else:
            neck([(29, 31), (31, 25 + b), (26, 20 + b), (20, 17 + b)], [3.4, 3.2, 3, 2.6], 7)
            hx, hy = 17, 17 + b
        head(hx + dx, hy)
        if f != 1:
            tongue_px = [(hx - 9, hy + 2), (hx - 10, hy + 2), (hx - 11, hy + 1), (hx - 11, hy + 3)]
    elif f == 3:
        coil(4)
        neck([(33, 31), (30, 24), (22, 24), (14, 27)], [3.4, 3.2, 3, 2.8], 8)
        head(11, 27, 6)
    else:
        coil(3)
        neck([(32, 31), (35, 26), (36, 20), (31, 17)], [3.4, 3.2, 3, 2.6], 7)
        head(28, 18, 4, "x")
    a.outline()
    a.px(tongue_px, P["red"][2])
    return a


# ---------------------------------------------------------------- 여우와 불여우
def fox_body(a: Art, f: int, B: Ramp, D: Ramp, W: Ramp, sock: Ramp, sp: str, glow: bool) -> dict[str, list[Pt]]:
    """여우 골격. 발목과 꼬리 자리를 돌려줘 불꽃을 붙인다"""

    def leg(p: Sequence[Pt], r: Sequence[float], far: bool) -> None:
        a.limb(p, r, D if far else B, sep=None if far else sp, tip=(sock, 0.62))

    def head(x: float, y: float, mouth: float = 0, eye: str = "o") -> None:
        a.poly([(x + 1, y - 2), (x + 5, y - 9), (x + 6, y - 1)], D[1])
        a.ell(x + 1, y, 5.4, 4.6, B, sep=sp)
        if mouth:
            a.limb([(x - 1, y + 3), (x - 6, y + 4 + mouth)], [1.8, 1], W)
            a.poly([(x, y + 1), (x - 8, y + 2), (x - 6, y + 3 + mouth)], P["red"][0])
        a.limb([(x - 1, y + 0.6), (x - 8, y + 2 - mouth * 0.2)], [3, 1.2], B)
        a.limb([(x + 2, y + 3), (x - 6, y + 3 - mouth * 0.2)], [1.6, 0.9], W)
        a.poly([(x - 3, y - 3), (x - 1, y - 10), (x + 3, y - 3)], B[1])
        a.line([(x - 3, y - 4), (x - 1, y - 9)], B[2])
        a.line([(x, y - 4), (x, y - 6)], sock[0] if glow else FOX[0])
        a.px([(x - 1, y - 10), (x + 5, y - 9)], sock[0])
        a.px([(x - 9, y + 1 - mouth * 0.2), (x - 9, y + 2 - mouth * 0.2)], INK)
        if eye == "x":
            a.px([(x - 4, y - 1), (x - 3, y), (x - 2, y), (x - 1, y - 1)], INK)
        elif glow:
            a.px([(x - 5, y - 1), (x - 4, y - 2), (x - 3, y - 2), (x - 2, y - 3), (x - 1, y - 3), (x - 3, y + 1), (x - 2, y + 1), (x - 1, y), (x, y)], INK)
            a.px([(x - 4, y - 1), (x - 3, y - 1), (x - 2, y - 1), (x - 2, y - 2), (x - 1, y - 2)], FIRE[4])
            a.px([(x - 4, y), (x - 3, y), (x - 2, y), (x - 1, y - 1), (x, y - 2), (x, y - 1)], FIRE[3])
        else:
            a.px([(x - 3, y - 1), (x - 2, y - 1), (x - 3, y), (x - 1, y - 2)], INK)
            a.px([(x - 2, y)], P["brass"][3])
        if mouth:
            a.px([(x - 7, y + 3), (x - 7, y + 4), (x - 4, y + 3), (x - 5, y + 2 + mouth)], WHITE)

    T: dict[str, list[Pt]] = {}
    if f in (0, 1):
        b = f
        T["tail"] = [(33, 31), (37, 33), (40, 29), (39.5 + b, 22), (41 + b, 16 + b)]
        T["ank"] = [(17, 42), (21, 42), (31, 42), (36, 42)]
        if not glow:
            a.limb(T["tail"], [1.8, 3.6, 4.6, 4.2, 1], B, tip=(W, 0.66), fur=(0.1, 8))
        leg([(21, 34), (22, 39), (21, 42.6)], [2.2, 1.4, 1.2], True)
        leg([(32, 34), (36, 38), (35, 42.6)], [2.8, 1.5, 1.2], True)
        a.limb([(18, 30 + b), (25, 29.5 + b), (32, 31)], [5.6, 4.2, 5], B, sep=sp)
        a.limb([(14.5, 28 + b), (15.5, 33 + b), (17, 35 + b)], [2.6, 3, 1.4], W)
        leg([(32, 33), (33, 38), (30.5, 42.6)], [4, 1.7, 1.2], False)
        leg([(18, 34), (17.5, 39), (16.5, 42.6)], [2.4, 1.5, 1.2], False)
        a.limb([(17, 42.7), (15, 42.7)], [1, 1], sock[:2])
        a.limb([(31, 42.7), (29, 42.7)], [1, 1], sock[:2])
        head(14, 24 + b)
    elif f == 2:
        T["tail"] = [(33, 28), (37, 28), (41, 27), (42, 22), (44, 18)]
        T["ank"] = [(9, 41), (25, 41), (28, 41), (41, 41)]
        if not glow:
            a.limb(T["tail"], [1.8, 3.4, 4.2, 3, 1], B, tip=(W, 0.62), fur=(0.1, 8))
        leg([(20, 32), (24, 37), (25, 42)], [2.2, 1.4, 1.2], True)
        leg([(32, 32), (28, 38), (28, 42)], [2.8, 1.5, 1.2], True)
        a.limb([(18, 28), (25, 29), (32, 29)], [5.2, 4.4, 4.8], B, sep=sp)
        a.limb([(14, 27), (15.5, 31), (18, 32)], [2.4, 2.6, 1.4], W)
        leg([(33, 31), (38, 36), (41, 42)], [3.8, 1.7, 1.2], False)
        leg([(17, 32), (13, 37), (9, 42)], [2.4, 1.5, 1.2], False)
        head(13, 23)
    elif f == 3:
        T["tail"] = [(34, 30), (38, 28), (41, 23), (40, 16), (43, 11)]
        T["ank"] = [(7, 35), (10, 40), (38, 40), (41, 41)]
        if not glow:
            a.limb(T["tail"], [1.8, 3.4, 4.2, 3.6, 1], B, tip=(W, 0.62), fur=(0.1, 8))
        leg([(20, 32), (13, 35), (7, 34.6)], [2.4, 1.6, 1.3], True)
        leg([(33, 32), (38, 36), (43, 42)], [2.8, 1.6, 1.2], True)
        a.limb([(18, 27), (25, 29), (33, 31)], [5.6, 4.6, 5], B, sep=sp)
        a.limb([(15, 28), (18, 32), (22, 33)], [2.4, 2.6, 1.2], W)
        leg([(33, 33), (36, 38), (40, 42.4)], [4, 1.8, 1.2], False)
        leg([(19, 32), (14, 37), (8, 40)], [2.7, 1.7, 1.4], False)
        a.px([(5, 40), (6, 42), (4, 35)], IV[3])
        head(13, 21, 4)
    else:
        T["tail"] = [(34, 33), (38, 37), (41.5, 35), (43, 29)]
        T["ank"] = [(14, 37), (22, 42), (32, 42), (38, 42)]
        if not glow:
            a.limb(T["tail"], [1.8, 3.4, 3.4, 1], B, tip=(W, 0.62), fur=(0.1, 6))
        leg([(25, 34), (20, 37), (15, 36)], [2.2, 1.5, 1.2], True)
        leg([(34, 34), (38, 38), (37, 42.6)], [2.8, 1.5, 1.2], True)
        a.limb([(23, 28), (28, 31), (33, 33)], [5.4, 4.8, 5], B, sep=sp)
        a.limb([(19, 28), (21, 33), (24, 35)], [2.4, 2.8, 1.3], W)
        leg([(33, 35), (34, 39), (32, 42.6)], [4, 1.7, 1.2], False)
        leg([(24, 33), (23, 38), (21, 42.6)], [2.4, 1.5, 1.2], False)
        head(20, 22, 3, "x")
    return T


def fox(f: int) -> Art:
    a = Art(48, 48)
    fox_body(a, f, FOX, FOX[:3], [IV[1], IV[2], IV[3]], [HAIR[0], HAIR[1], HAIR[2]], FOX[0], False)
    return a.outline()


def flames(a: Art, tongues: Sequence[tuple[float, float, float, float, float]], tail: Sequence[Pt] = ()) -> None:
    """불꽃 여러 갈래를 같은 색끼리 먼저 합쳐 한 덩어리 불로 만든다"""
    for c, sh, sw in ((FIRE[0], 1.12, 1.25), (FIRE[1], 1.0, 1.0), (FIRE[2], 0.72, 0.66), (FIRE[3], 0.44, 0.36)):
        if tail:
            rr = [1.6, 3.6, 4.2, 3.6, 0.8] if len(tail) == 5 else [1.6, 3.6, 3.4, 0.8]
            keep = len(tail) if sw > 0.9 else len(tail) - 1
            a.limb(tail[:keep], [r * sw for r in rr[:keep]], [c])
        for x, y, h, w, lean in tongues:
            if w * sw >= 0.5:
                _flat(a, x, y, h * sh, w * sw, lean * sh, c)


def firefox(f: int) -> Art:
    R = P["red"]
    B = [HAIR[0], R[0], R[1], R[2]]
    a = Art(48, 48)
    T = fox_body(a, f, B, [HAIR[0], HAIR[0], R[0]], [FIRE[1], FIRE[2], FIRE[3]], [HAIR[0], HAIR[0], HAIR[1]], HAIR[0], True)
    a.outline()
    ph = (f * 2) % 3
    t = T["tail"]
    back = Art(48, 48)
    up = [(x + d, y + 1, 8 + (i * 2 + ph) % 3 * 2.0, 2.0, lean) for i, (x, y) in enumerate(t[1:-1]) for d, lean in ((-2.6, -1.8), (1.2, 1.4))]
    flames(back, up, t)
    a.under(back)
    ridge = {
        0: [(20, 26), (25, 27), (30, 27)],
        1: [(20, 27), (25, 28), (30, 27)],
        2: [(20, 24), (25, 25), (30, 25)],
        3: [(20, 23), (25, 25), (30, 27)],
        4: [(26, 24), (30, 27), (34, 29)],
    }[f]
    flames(a, [(x, y + 1, 6 + (i + ph) % 3 * 1.6, 1.8, 3) for i, (x, y) in enumerate(ridge)])
    flames(a, [(x + 1.2, y + 0.4, 5.5 + (i + ph) % 3, 1.6, 2) for i, (x, y) in enumerate(T["ank"])])
    return a


# ---------------------------------------------------------------- 구미호: 사람 모습
FACE = [
    "....HHHHHH....",
    "..HHhhhhHHHH..",
    ".HhhkkkhhHHHH.",
    ".HhkkhhhhHHHHH",
    "HhhhHHhhhhHHHH",
    "HhHWWWHHhhHHHH",
    "HHWWWWWWHhHHHH",
    ".HWWWWWWsHHHHH",
    ".eeWWeeeeHHHHH",
    ".yeWWyeyshHHHH",
    ".WWWWWWrsHHHHH",
    ".WWWrWWstHHHHH",
    ".WrrWWsstHHHHH",
    "..WWWsst.HHHH.",
    "...WWst..HHHH.",
]
FACE_HURT = FACE[:8] + [".eWWWeWWsHHHHH", ".WeWWWeeshHHHH", ".WWWWWrWsHHHHH", ".WWWWWWstHHHHH", ".WrrWWsstHHHHH", "..rrWsst.HHHH.", FACE[14]]
FACE_GRIN = FACE[:11] + [".WWWWWWstHHHHH", ".rwwwrsstHHHHH", "..rrrsst.HHHH.", FACE[14]]
FACE_C = {
    "H": HAIR[0], "h": HAIR[1], "k": HAIR[2], "W": IV[3], "s": SKIN[3], "t": SKIN[2],
    "e": INK, "y": P["brass"][3], "r": P["red"][1], "w": WHITE,
}


def skirt(a: Art, top: tuple[float, float, float], bot: tuple[float, float, float], bulge: float, folds: float, ph: float) -> np.ndarray:
    """주름치마. (왼쪽 x, 오른쪽 x, y)로 허리와 밑단을 준다"""
    R = P["red"]
    m = np.zeros((a.h, a.w), bool)
    idx = np.zeros((a.h, a.w), int)
    y0, y1 = int(top[2]), int(bot[2])
    for y in range(y0, y1 + 1):
        t = (y - y0) / (y1 - y0)
        e = t**0.75
        xl = top[0] + (bot[0] - top[0]) * e - bulge * math.sin(math.pi * t)
        xr = top[1] + (bot[1] - top[1]) * e + bulge * math.sin(math.pi * t)
        for x in range(math.ceil(xl), math.floor(xr) + 1):
            u = (x - xl) / max(1, xr - xl)
            w = (u * folds + ph + 0.10 * math.sin(t * 3)) % 1.0
            v = 2 if w < 0.5 else 1
            if w > 0.8:
                v = 0
            if u > 0.72:
                v = max(0, v - 1)
            if u < 0.42 and w < 0.2 and t > 0.12:
                v = 3
            m[y, x] = True
            idx[y, x] = v
    a._put(m, a._tidy(m, idx), [R[0], R[1], R[2], R[3]])
    # 밑단 선(襈): 고구려 옷의 검은 테
    hem = m & ~np.roll(m, -3, axis=0)
    a._put(hem, (idx > 1).astype(int), [HAIR[0], HAIR[1]])
    return m


def lady(f: int) -> Art:
    a = Art(96, 96)
    W = IV
    HR = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
    b = 1 if f == 1 else 0
    lean = {0: 0, 1: 0, 2: 0, 3: -8, 4: 6}[f]
    hx, hy = 44 + lean, 31 + b + (3 if f == 3 else 0) + (1 if f == 4 else 0)

    def tail(p: Sequence[Pt], r: Sequence[float]) -> None:
        a.limb(p, r, W, sep=INK, full=True, tip=(FF[1:4], 0.72))

    # 치맛자락 뒤로 드러난 꼬리 끝
    s = {0: 0, 1: 1, 2: 3, 3: 2, 4: -1}[f]
    tail([(60, 78), (72, 76), (78, 68 - s), (77, 60 - s)], [3, 4.4, 4.2, 0.8])
    tail([(60, 82), (74, 83), (83, 77 - s), (85, 69 - s)], [3, 4.4, 4.2, 0.8])
    tail([(60, 85), (74, 86), (83, 85), (90, 80 - s)], [2, 2.8, 2.8, 0.8])

    # 뒷머리
    if f == 3:
        a.limb([(hx + 9, hy + 5), (57, 40), (68, 40), (77, 33)], [4.4, 3.6, 2.2, 0.7], HR)
        a.limb([(hx + 9, hy + 11), (56, 52), (66, 56), (76, 53)], [5, 4.6, 2.6, 0.7], HR)
        a.limb([(hx + 9, hy + 8), (57, 46), (70, 48), (82, 43)], [5, 4.4, 2.8, 0.7], HR, sep=HAIR[0])
    elif f == 2:
        a.limb([(hx + 9, hy + 8), (58, 50), (64, 60), (73, 62)], [5, 5.4, 4, 0.8], HR)
        a.limb([(hx + 8, hy + 10), (56, 54), (60, 68), (67, 73)], [5, 5, 4, 0.8], HR)
    elif f == 4:
        a.limb([(hx + 8, hy + 8), (65, 50), (69, 60), (77, 65)], [5, 5, 3.6, 0.7], HR)
        a.limb([(hx + 7, hy + 9), (61, 54), (64, 66), (70, 73)], [5, 5, 3.6, 0.7], HR)
    else:
        a.limb([(hx + 8, hy + 8), (57 + lean * 0.6, 50), (59 + lean * 0.4, 62), (61 + b + lean * 0.3, 74)], [5, 5.6, 5, 1], HR)

    # 치마
    if f == 3:
        skirt(a, (44, 57, 61), (32, 74, 89), 1.5, 5, 0.1)
    elif f == 4:
        skirt(a, (47, 60, 61), (39, 72, 89), 1.5, 5, 0.3)
    else:
        skirt(a, (45, 58, 61), (36, 69 + b, 89), 2, 5, 0.1)

    # 먼 쪽 소매
    sx = hx + 6
    if f == 2:
        a.limb([(sx - 3, 51), (38, 50), (31, 42)], [3.2, 3.4, 4], W[:3])
    elif f == 3:
        a.limb([(sx - 3, 54), (32, 58), (26, 63)], [3, 3.6, 4], W[:3])
    # 저고리
    if f == 3:
        torso = a.poly([(hx + 1, 50), (hx + 10, 49), (55, 55), (58, 63), (44, 64), (40, 57)], IV[2])
    elif f == 4:
        torso = a.poly([(hx + 1, 48), (hx + 9, 47), (62, 53), (61, 63), (47, 64), (48, 55)], IV[2])
    else:
        torso = a.poly([(45, 47 + b), (54, 47 + b), (58, 52 + b), (58, 64), (45, 64), (44, 53 + b)], IV[2])
    cxs = hx + 5
    lit = torso & (a.xx < cxs + 3 - (a.yy - 50) * 0.1)
    a._put(lit, np.zeros(lit.shape, int), [IV[3]])
    dark = torso & (a.xx > cxs + 8)
    a._put(dark, np.zeros(dark.shape, int), [IV[1]])
    # 목과 깃
    a.poly([(hx + 4, hy + 13), (hx + 8, hy + 13), (hx + 8, hy + 17), (hx + 4, hy + 17)], SKIN[2])
    a.poly([(hx + 3, hy + 15), (hx + 5, hy + 15), (hx + 5, hy + 18)], IV[3])
    wx = {3: 48, 4: 52}.get(f, 50)
    for d, c in ((0, P["lacquer"][1]), (1, P["red"][1])):
        a.line([(hx + 9 - d, hy + 14), (hx + 4 - d, hy + 20), (wx - 4 - d, 61)], c, torso)
    a.line([(hx + 2, hy + 16), (hx + 4, hy + 20)], P["lacquer"][1], torso)
    # 허리띠
    a.poly([(wx - 6, 61), (wx + 8, 61), (wx + 8, 63), (wx - 6, 63)], HAIR[1])
    a.line([(wx - 6, 61), (wx + 4, 61)], P["brass"][1])
    a.limb([(wx - 3, 63), (wx - 4, 69), (wx - 3 + b, 75)], [1.2, 1, 1], [P["brass"][0], P["brass"][1]], sep=P["red"][0])

    # 머리
    ex, ey = hx, hy
    a.poly([(ex + 9, ey + 3), (ex + 13, ey - 6), (ex + 14, ey + 4)], IV[2])
    a.poly([(ex + 10, ey + 2), (ex + 12, ey - 3), (ex + 13, ey + 3)], P["red"][0])
    a.poly([(ex + 1, ey + 3), (ex + 2, ey - 7), (ex + 7, ey + 1)], IV[3])
    a.poly([(ex + 3, ey + 2), (ex + 3, ey - 3), (ex + 5, ey + 1)], P["red"][1])
    a.grid(hx, hy, {3: FACE_GRIN, 4: FACE_HURT}.get(f, FACE), FACE_C)
    # 비녀
    a.line([(hx + 10, hy + 5), (hx + 14, hy + 3)], P["brass"][2])
    a.px([(hx + 14, hy + 3)], P["red"][2])
    # 귀 앞으로 흘러내린 옆머리
    a.limb([(hx + 9, hy + 10), (hx + 10, hy + 18), (hx + 9, hy + 27)], [1.6, 1.4, 0.6], [HAIR[0], HAIR[1]])

    def cuff(x0: float, y0: float, x1: float, y1: float) -> None:
        a.line([(x0, y0), (x1, y1)], P["red"][1])

    SK = [SKIN[2], SKIN[3], IV[3]]
    if f in (0, 1, 4):
        # 두 손을 소매 속에 모은다
        ox = {4: 3}.get(f, 0)
        oy = b
        a.limb([(54 + ox, 51 + oy), (54 + ox, 57 + oy), (47 + ox, 59 + oy)], [3.4, 4, 3.8], W, sep=IV[0], full=True, bias=0.3)
        a.poly([(41 + ox, 57 + oy), (47 + ox, 56 + oy), (47 + ox, 67 + oy), (43 + ox, 66 + oy)], IV[2], sep=IV[0], full=True)
        a.line([(42 + ox, 57 + oy), (43 + ox, 65 + oy)], IV[3])
        cuff(41 + ox, 57 + oy, 42 + ox, 66 + oy)
        a.limb([(40 + ox, 59 + oy), (38.6 + ox, 60 + oy)], [1.3, 1], SK)
    elif f == 2:
        # 손을 들어 여우불을 부른다
        a.limb([(29, 40), (27, 36)], [1.5, 1.2], SK)
        a.px([(25, 34), (27, 33), (29, 34), (25, 35), (27, 34), (29, 35)], IV[3])
        a.limb([(54, 51), (47, 55), (38, 52)], [3.4, 4, 4.2], W, sep=IV[0], full=True, bias=0.3)
        a.poly([(35, 49), (41, 51), (42, 64), (36, 60)], IV[2], sep=IV[0], full=True)
        a.line([(37, 51), (38, 60)], IV[3])
        cuff(35, 49, 36, 60)
        a.limb([(34, 51), (31, 49)], [1.6, 1.2], SK)
        a.px([(29, 47), (28, 49), (30, 48), (29, 50), (30, 51)], IV[3])
    else:
        a.limb([(24, 64), (20, 67)], [1.5, 1.1], SK)
        a.px([(18, 68), (17, 69), (19, 70), (21, 70)], IV[3])
        a.limb([(50, 56), (40, 56), (30, 52)], [3.4, 4, 4.2], W, sep=IV[0], full=True, bias=0.3)
        a.poly([(28, 49), (34, 50), (38, 64), (31, 60)], IV[2], sep=IV[0], full=True)
        cuff(28, 49, 31, 60)
        a.limb([(27, 51), (22, 49)], [1.8, 1.4], SK)
        for p in ([(21, 48), (17, 45)], [(20, 49), (15, 48)], [(20, 50), (16, 51)]):
            a.line(p, SK[1])
            a.px([p[1]], P["red"][2])
    a.outline()
    if f == 2:
        for x, y, h in ((26, 29, 15), (15, 46, 9)):
            fire_ball(a, x, y, h)
    return a


def fire_ball(a: Art, x: float, y: float, h: float) -> None:
    """푸른 여우불"""
    for c, k in ((FF[0], 1.0), (FF[1], 0.82), (FF[2], 0.58), (FF[3], 0.34)):
        _flat(a, x, y - (1 - k) * 0.5, h * k, h * 0.33 * k, 2 * k, c)


# ---------------------------------------------------------------- 구미호: 본모습
def beast(f: int) -> Art:
    a = Art(96, 96)
    W = IV
    D = [ROCK[2], IV[0], IV[1]]
    R = P["red"]
    SOCK = [FOX[0], FOX[1], FOX[2], FOX[3]]
    sp = IV[1]
    b = 1 if f == 1 else 0
    lit = 0.24

    root = {0: (66, 60), 1: (66, 61), 2: (68, 58), 3: (66, 56), 4: (71, 61)}[f]
    tips = {
        0: [(35, 20), (43, 11), (54, 7), (65, 7), (76, 11), (85, 19), (91, 30), (92, 43), (91, 56)],
        1: [(34, 23), (42, 13), (52, 8), (63, 6), (74, 9), (84, 16), (91, 27), (92, 40), (92, 53)],
        2: [(41, 14), (47, 6), (56, 3), (66, 3), (76, 6), (85, 13), (91, 23), (93, 35), (93, 47)],
        3: [(41, 15), (51, 9), (62, 7), (73, 8), (83, 13), (91, 21), (93, 33), (93, 45), (92, 57)],
        4: [(44, 21), (52, 13), (62, 10), (73, 11), (83, 16), (90, 25), (93, 37), (93, 49), (92, 61)],
    }[f]

    def tail(i: int) -> None:
        tx, ty = tips[i]
        # 뿌리를 엉덩이 선을 따라 벌려 한 점에 뭉치지 않게 한다
        rx, ry = root[0] - 4 + i * 1.1, root[1] - 3 + i * 0.8
        dx, dy = tx - rx, ty - ry
        k = (i - 4) * 0.05
        nx, ny = -dy, dx
        p = [
            (rx, ry),
            (rx + dx * 0.42 - nx * (k - 0.05), ry + dy * 0.42 - ny * (k - 0.05)),
            (rx + dx * 0.8 - nx * (k + 0.05), ry + dy * 0.8 - ny * (k + 0.05)),
            (tx, ty),
        ]
        a.limb(p, [2, 3.8, 5, 0.8], W, sep=INK, full=True, tip=(FF[1:4], 0.78), bias=0.3)

    for i in (0, 8, 1, 7, 2, 6, 3, 5, 4):
        tail(i)

    def leg(p: Sequence[Pt], r: Sequence[float], far: bool = False, sep: str | None = INK) -> None:
        a.limb(p, r, D if far else W, sep=sep, full=far, tip=(SOCK[:3] if far else SOCK, 0.7), bias=0 if far else lit)

    def paw(x: float, y: float, far: bool = False) -> None:
        a.limb([(x + 1, y), (x - 4, y + 0.4)], [2.4, 2.0], SOCK[:3] if far else SOCK, sep=INK if far else None)
        a.px([(x - 5, y + 1), (x - 5, y + 2), (x - 2, y + 1), (x - 2, y + 2)], FOX[0])
        a.px([(x - 6, y + 2), (x - 3, y + 2)], IV[3])

    def mane(pts: Sequence[tuple[float, float, float, float]], c: str, shade: str) -> None:
        """(뿌리 x, y, 끝 방향 dx, dy) 털 뭉치. 오른쪽 면은 한 단계 어둡다"""
        for x, y, dx, dy in pts:
            a.poly([(x - 3, y - 2), (x + 3, y - 2), (x + dx, y + dy)], shade)
            a.poly([(x - 3, y - 2), (x + 1, y - 2), (x + dx, y + dy)], c)

    def head(x: float, y: float, mouth: float, eye: str = "o") -> None:
        # 먼 귀
        a.poly([(x + 5, y - 4), (x + 10, y - 19), (x + 13, y - 1)], IV[1], sep=INK, full=True)
        a.poly([(x + 7, y - 5), (x + 10, y - 15), (x + 11, y - 3)], R[0])
        # 뒤로 뻗친 볼 털
        a.poly([(x + 2, y - 5), (x + 16, y + 3), (x + 9, y + 3), (x + 14, y + 9), (x + 6, y + 7), (x + 8, y + 14), (x, y + 8)], IV[2], sep=IV[1], full=True)
        a.poly([(x + 1, y - 3), (x + 9, y + 1), (x + 5, y + 2), (x + 8, y + 7), (x + 2, y + 5), (x + 3, y + 11), (x - 3, y + 6)], IV[3])
        # 아래턱
        a.limb([(x + 1, y + 5), (x - 7, y + 5 + mouth * 0.7), (x - 12, y + 5 + mouth)], [2.6, 1.7, 1.0], W[:3], sep=INK)
        if mouth:
            a.poly([(x + 1, y + 3), (x - 14, y + 3), (x - 11, y + 4 + mouth), (x - 5, y + 3 + mouth * 0.7)], R[0])
            a.limb([(x - 2, y + 4 + mouth * 0.35), (x - 9, y + 3 + mouth * 0.7)], [1.0, 0.8], [R[1], R[2]])
        # 머리통에서 좁은 주둥이까지 한 덩어리
        a.limb([(x + 2, y - 0.5), (x - 4, y - 0.4), (x - 10, y + 1.4), (x - 16, y + 2)], [7.4, 5.2, 2.7, 1.5], W, bias=lit)
        a.limb([(x - 18, y + 1), (x - 17, y + 1.2)], [1.2, 1.1], [INK])
        a.line([(x - 16, y + 4), (x - 9, y + 4), (x - 1, y + 5)], INK)
        for tx, n in ((x - 14, 3), (x - 10, 2), (x - 6, 2)) if mouth else ((x - 15, 2),):
            a.poly([(tx, y + 4), (tx + 1, y + 4), (tx, y + 4 + n)], WHITE)
        if mouth:
            a.px([(x - 12, y + 3 + mouth), (x - 12, y + 2 + mouth), (x - 8, y + 2.4 + mouth * 0.8)], WHITE)
        # 가까운 귀
        a.poly([(x - 4, y - 5), (x + 1, y - 22), (x + 8, y - 5)], IV[3], sep=INK, full=True)
        a.poly([(x + 4, y - 13), (x + 1, y - 22), (x + 8, y - 5), (x + 5, y - 5)], IV[1])
        a.poly([(x - 1, y - 6), (x + 1, y - 15), (x + 4, y - 6)], R[1])
        a.poly([(x, y - 18), (x + 1, y - 22), (x + 3, y - 17)], FOX[1])
        # 이마 불꽃 무늬와 볼 무늬
        a.poly([(x - 5, y - 5), (x - 3, y - 6), (x - 7, y - 1)], R[2])
        a.line([(x + 4, y), (x + 9, y - 1)], R[2])
        a.line([(x + 3, y + 2), (x + 8, y + 3)], R[2])
        if eye == "o":
            a.line([(x - 8, y), (x - 3, y - 3), (x + 2, y - 4)], INK)
            a.poly([(x - 5, y - 1), (x - 2, y - 2), (x + 1, y - 3), (x - 1, y - 1)], P["brass"][3])
            a.line([(x - 2, y - 2), (x - 2, y - 1)], INK)
            a.line([(x - 6, y), (x - 1, y), (x + 2, y - 2)], R[1])
        else:
            a.line([(x - 6, y - 3), (x - 2, y - 1), (x + 2, y - 3)], INK)
            a.line([(x - 5, y), (x + 1, y)], R[1])

    if f in (0, 1, 2):
        up = -4 if f == 2 else b
        leg([(61, 66), (69, 76), (63, 87)], [6, 3, 2.2], True)
        paw(61, 87, True)
        leg([(44, 68), (47, 78), (45, 87)], [5, 3, 2.2], True)
        paw(44, 87, True)
        a.limb([(33, 54 + up), (42, 59 + up * 0.6), (54, 61 + b), (66, 64)], [8.4, 11.4, 8.4, 9.4], W, sep=INK, full=True, bias=lit)
        leg([(66, 67), (73, 77), (69, 87)], [8.6, 3.6, 2.4], sep=sp)
        paw(68, 87)
        leg([(38, 65 + up * 0.5), (35, 77), (34, 87)], [7, 3.6, 2.4], sep=sp)
        paw(33, 87)
        mane([(46, 62 + up, 3, 10), (41, 66 + up, 1, 10)], IV[2], IV[1])
        mane([(26, 58 + up, -2, 10), (31, 63 + up, -2, 11), (36, 65 + up, -1, 11)], IV[3], IV[2])
        mane([(41, 57 + up, 2, 9), (30, 56 + up, -1, 9), (35, 58 + up, 0, 10)], IV[3], IV[2])
        head(28, 44 if f == 2 else 47 + b, {0: 3, 1: 3, 2: 8}[f])
    elif f == 3:
        leg([(65, 62), (76, 74), (85, 86)], [6, 3.2, 2.2], True)
        paw(86, 87, True)
        leg([(42, 60), (30, 68), (17, 71)], [5, 3.4, 2.4], True)
        paw(16, 71, True)
        a.limb([(31, 53), (41, 57), (53, 59), (65, 61)], [8.4, 11.4, 8.4, 9.4], W, sep=INK, full=True, bias=lit)
        leg([(66, 64), (71, 77), (77, 87)], [8.6, 3.8, 2.4], sep=sp)
        paw(78, 87)
        mane([(46, 62, 5, 9), (41, 65, 3, 10)], IV[2], IV[1])
        mane([(27, 58, 1, 9), (33, 62, 1, 10)], IV[3], IV[2])
        leg([(40, 63), (32, 76), (19, 85)], [6.4, 4, 2.6], sep=INK)
        paw(18, 86)
        mane([(41, 55, 4, 9), (35, 57, 2, 9)], IV[3], IV[2])
        head(25, 45, 10)
    else:
        leg([(66, 66), (75, 76), (70, 87)], [6, 3, 2.2], True)
        paw(69, 87, True)
        leg([(48, 62), (38, 69), (30, 66)], [5, 3, 2.2], True)
        a.limb([(43, 52), (49, 58), (59, 62), (69, 66)], [8.4, 11.4, 8.4, 9.2], W, sep=INK, full=True, bias=lit)
        leg([(70, 69), (77, 78), (74, 87)], [8.6, 3.6, 2.4], sep=sp)
        paw(73, 87)
        leg([(47, 65), (44, 77), (42, 87)], [7, 3.6, 2.4], sep=sp)
        paw(41, 87)
        mane([(54, 62, 3, 9), (49, 66, 1, 9)], IV[2], IV[1])
        mane([(37, 58, -3, 9), (41, 63, -2, 10), (45, 65, -1, 10)], IV[3], IV[2])
        mane([(49, 57, 2, 9), (42, 57, 0, 10)], IV[3], IV[2])
        head(38, 43, 7, "x")
    a.outline()
    if f == 2:
        fire_ball(a, 8, 37, 16)
        fire_ball(a, 24, 14, 10)
    return a


MOBS = [squirrel, rabbit, rat, bat, snake, fox, firefox]


def build() -> tuple[Image.Image, Image.Image]:
    mobs = sheet([[fn(f).cv for f in range(5)] for fn in MOBS], 48, 48)
    boss = sheet([[fn(f).cv for f in range(5)] for fn in (lady, beast)], 96, 96)
    return mobs, boss


def main() -> None:
    mobs, boss = build()
    for im, name, size in ((mobs, "mobs.png", (240, 336)), (boss, "gumiho.png", (480, 192))):
        assert im.size == size, f"{name} 크기 {im.size}"
        assert not off_palette(im), f"{name} 팔레트 밖 색 {off_palette(im)}"
        save(im, name)


if __name__ == "__main__":
    main()
