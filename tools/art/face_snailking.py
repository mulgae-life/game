"""왕달팽이 얼굴 초상.

실행: python3 tools/art/face_snailking.py [--preview 폴더]
결과: public/assets/face_snailking.png(72x72, 두 칸), sheets/faces_cabbage.json(표정 순서)
생김새와 색은 den_cabbage.py의 king_head와 tower를 따른다. 왼쪽을 보고 빛은 왼쪽 위.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from faces_boss import BL, BR, DI, IV, LA, NI, RED, RO, ROSE, SK, ST, TE, WHITE, XX, YY, Bust, Mask, area, oval, put
from pix import INK, PAL

FLESH = [*SK, PAL["glow"][0]]
FLESH_FAR = [SK[0], SK[1], SK[2]]
TILE = NI[1:]
BEARD = [IV[1], IV[2], IV[3], WHITE]
RIGHT = XX < 71  # 오른쪽 끝 한 줄은 외곽선 자리
Pt = Sequence[float]


class Tower:
    """등에 진 삼층 누각. 기단 가운데 (x, y)를 축으로 기운다"""

    def __init__(self, b: Bust, x: float, y: float, ang: float) -> None:
        self.b, self.x, self.y = b, x, y
        self.c, self.s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        self.u = (XX - x) * self.c + (YY - y) * self.s
        self.v = -(XX - x) * self.s + (YY - y) * self.c

    def at(self, u: float, v: float) -> tuple[float, float]:
        return self.x + self.c * u - self.s * v, self.y + self.s * u + self.c * v

    def bar(self, pts: Sequence[Pt], r: Sequence[float], ramp: Sequence[str]) -> None:
        self.b.form(self.b.strand([self.at(*p) for p in pts], r), ramp, 2.4, 0.08, INK, RIGHT, soft=1)

    def wall(self, high: float, low: float, w: float, posts: Sequence[float]) -> None:
        """붉은 기둥 사이의 세살창과 난간"""
        b, u, v = self.b, self.u, self.v
        m = (np.abs(u) <= w) & (v >= high) & (v <= low) & RIGHT
        b.sep(m, INK, RIGHT)
        b.fill(m, TE[1])
        b.fill(m & (np.floor(v - low) % 4 == 0), TE[2])
        b.fill(m & (np.floor(u + 50) % 3 == 0), TE[0])
        b.fill(m & (v < high + 3), TE[0])
        for x in posts:
            p = m & (np.abs(u - x) <= 1.5)
            b.fill(grow_side(p) & m, INK)
            b.fill(p, LA[2])
            b.fill(p & (u < x - 0.5), LA[4])
            b.fill(p & (u > x + 0.6), LA[1])

    def rail(self, y: float, w: float) -> None:
        b, m = self.b, (np.abs(self.u) <= w) & RIGHT
        b.fill(m & (np.abs(self.v - y) < 1), LA[2])
        b.fill(m & (np.abs(self.v - y + 0.5) < 0.5), LA[4])

    def roof(self, eave: float, top: float, w: float, t: float) -> Mask:
        """양끝이 들린 기와지붕 한 층"""
        b, u, v = self.b, self.u, self.v
        q = np.clip((v - top) / (eave - 3 - top), 0, 1)
        half = t + (w - t) * (1 - (1 - q) ** (1 / 1.7))
        lip = eave + 1 - 3.6 * np.clip(np.abs(u) / w, 0, 1) ** 2.4
        m = (v >= top) & (np.abs(u) <= half) & (v <= lip) & RIGHT
        b.form(m, TILE, 7, -0.06, INK, soft=2)
        # 기왓골은 꼭대기에서 모여 처마로 퍼진다
        n = max(2, round(w / 3.4))
        k = (u / half * n + 0.5) % 1.0
        b.step(m & (k < 0.34), TILE, -1)
        b.step(m & (k >= 0.34) & (k < 0.67), TILE, 1)
        # 처마 끝의 막새
        rim = m & (v > lip - 1)
        b.fill(rim, ST[0])
        b.fill(rim & (k > 0.36), ST[4])
        # 추녀마루와 용마루
        for sx in (1, -1):
            side = [(sx * (t + (w - t) * s), top + (eave - 3 - top) * (1 - (1 - s) ** 1.7)) for s in (0.1, 0.45, 0.8)]
            self.bar([*side, (sx * (w + 0.4), eave - 4.4)], [1, 1, 1.1, 1.5], ST[1:4] if sx > 0 else ST[2:])
        self.bar([(-t - 1, top - 0.6), (t + 1, top - 0.6)], [1.3, 1.3], ST[1:])
        return m


    def door(self, y: float, r: float) -> None:
        """달팽이 무늬를 새긴 둥근 문"""
        b, d = self.b, np.hypot(self.u, self.v - y)
        b.sep(d <= r, INK, RIGHT)
        b.form(d <= r, LA[2:], 3, 0.1)
        b.fill(d <= r - 1.4, INK)
        pts = [self.at(math.cos(k * 0.4) * (0.5 + k * 0.23), y - math.sin(k * 0.4) * (0.5 + k * 0.23)) for k in range(20)]
        b.fill(b.strand(pts, [0.7, 0.8]), BR[2], d <= r - 1.4)
        b.fill(b.strand(pts[14:18], [0.6, 0.6]), BR[3], d <= r - 1.4)


def grow_side(m: Mask) -> Mask:
    r = m.copy()
    r[:, 1:] |= m[:, :-1]
    r[:, :-1] |= m[:, 1:]
    return r


def tower(b: Bust, broken: bool) -> None:
    t = Tower(b, 54.5, 65, 4 if broken else 0)
    base = (np.abs(t.u) <= 17) & (t.v >= -5) & (t.v < 3) & RIGHT
    b.form(base, RO[1:], 4, 0.08, INK, soft=1)
    b.fill(base & (np.floor(t.u + 50) % 7 == 0), RO[1])
    t.wall(-25, -6, 14, (-12.4, 12.4))
    t.door(-13.4, 7)
    low = t.roof(-22, -33, 16, 8)
    t.wall(-41, -34, 9.4, (-7.8, 0, 7.8))
    t.rail(-35.6, 10)
    t.roof(-40, -48, 13, 5)
    t.wall(-54, -49, 5.6, (-4.2, 4.2))
    t.roof(-52.4, -59, 9.6, 2)
    b.form(oval(*t.at(0, -61.6), 2.7, 2.5), BR, 3, 0.1, INK, soft=1)
    if broken:
        damage(b, t, low)


def chip(b: Bust, x: float, y: float, ang: float, k: float = 1) -> None:
    """떨어지는 기와 조각"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m = area(*[(x + (c * u - s * v) * k, y + (s * u + c * v) * k, 1) for u, v in ((-3, -1.6), (2, -2), (3, 1), (0, 2), (-2.4, 1.6))])
    b.form(m, NI[2:], 2, 0.2, INK, RIGHT, soft=1)


def damage(b: Bust, t: Tower, low: Mask) -> None:
    """기와가 빠진 구멍, 번져 나간 금, 떨어지는 조각"""
    hole = area(*[(*t.at(*p), 1) for p in ((1, -29), (4, -31), (6, -29), (9, -30), (9, -26), (11, -24), (5, -23.6), (3, -26))])
    b.sep(hole, INK, low)
    b.fill(hole, DI[1], low)
    b.fill(hole & (np.floor(t.u - t.v * 0.5) % 4 == 0), DI[3], low)
    # 기와가 어두워 먹선만으로는 금이 묻힌다. 속흙을 밝게 드러낸다
    rift = [(*t.at(*p), 1) for p in ((-4, -34), (-7, -30), (-3, -28), (-8, -25), (-7, -20))]
    b.fill(b.strand(rift, [1.5, 1.6]), INK, low)
    b.line(rift, DI[4], low)
    # 떨어져 나간 가운데 지붕의 추녀
    gone = area(*[(*t.at(*p), 1) for p in ((3.6, -51), (6, -47), (5, -45), (8, -43.6), (7, -41), (9, -37), (20, -36), (20, -51))])
    b.a[gone] = 0
    chip(b, 66, 24, 35, 1.1)
    chip(b, 66, 50, 30)
    chip(b, 47, 52, -40, 0.9)


def eye(b: Bust, x: float, y: float, r: float, near: bool, wide: bool) -> None:
    """눈자루 끝의 큰 눈과 흰 눈썹"""
    m = oval(x, y, r, r * 0.97)
    b.form(m, [IV[1], IV[2], IV[3], WHITE], r, 0.26, INK)
    if wide:
        b.grid(int(x) - 5, int(y) - 2, [".KKK.", "KwwKK", "KwKKK", "KKKKK", "KKKKK", ".KKK."], {"K": INK, "w": WHITE})
    else:
        b.fill(oval(x - 3, y + 2.4, 3, 3.6), INK, m)
        cover = m & (YY < y + 0.6)
        b.fill(cover, FLESH[2])
        b.fill(cover & (np.hypot(XX - x + 1.4, YY - y + 0.6) < r - 2.6), FLESH[3] if near else FLESH[2])
        b.fill(cover & (XX > x + r * 0.55), FLESH[1])
        b.fill(m & (np.abs(YY - round(y + 0.6)) < 0.6), INK)
        b.px(WHITE, (int(x - 4), int(y + 3)), (int(x - 3), int(y + 3)), (int(x - 4), int(y + 4)))


def brow(b: Bust, pts: Sequence[Pt]) -> None:
    b.form(b.strand(pts, [1.1, 2.2, 2.4, 0.9]), BEARD, 3, 0.1, INK, soft=1)


def crown(b: Bust, x: float, y: float, ang: float) -> None:
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def at(u: float, v: float) -> tuple[float, float]:
        return x + c * u - s * v, y + s * u + c * v

    for u, h in ((-5, 7), (5, 7), (0, 10)):
        b.form(area((*at(u - 2.4, 0), 1), (*at(u * 1.2, -h), 1), (*at(u + 2.4, 0), 1)), BR[1:], 2, 0.1, INK, soft=1)
        px, py = at(u * 1.25, -h)
        x0, y0 = round(px), round(py)
        bead = (np.abs(XX - x0 + 0.5) < 1) & (np.abs(YY - y0 + 0.5) < 1)
        b.sep(bead, INK)
        b.fill(bead, RED[2])
        b.px(RED[3], (x0 - 1, y0 - 1))
    b.form(b.strand([at(-7, 0), at(0, 1.2), at(7, 0)], [2.2, 2.4, 2.2]), BR, 3, 0.12, INK, soft=1)
    px, py = at(0, 1)
    b.px(RED[2], *[(round(px) + i, round(py) + j) for i in (-1, 0) for j in (-1, 0)])
    b.px(RED[3], (round(px) - 1, round(py) - 1))


def king(mood: str) -> Bust:
    b = Bust()
    crack = mood == "crack"
    tower(b, crack)
    # 누각을 진 등과 목
    b.form(area((18, 74, 1), (24, 58), (34, 54), (42, 62), (54, 65), (69, 66), (70, 74, 1)), FLESH[:4], 9, 0.06, INK, RIGHT)
    for p in ([(38, 60), (36, 66), (36, 74)], [(44, 65), (42, 70), (42, 74)]):
        b.line(p, SK[1], b.on)
    # 눈자루
    ey = (11, 14.4), (32, 13.4)
    b.form(b.strand([(17, 38), (14, 28), (11.4, 18)], [4, 3.2, 3]), FLESH_FAR, 4, 0, INK)
    b.form(b.strand([(32, 38), (32.6, 28), (32, 18)], [4.4, 3.4, 3.2]), FLESH[:4], 4, 0.04, INK)
    # 얼굴
    m = area((24, 30), (34, 32), (40.4, 39), (40, 49), (32, 56), (20, 56), (10, 52), (6.4, 45), (9, 36), (16, 31))
    b.form(m, FLESH, 13, 0.06, INK)
    crown(b, 23, 31, 14 if crack else 0)
    # 수염
    b.fill(area((9, 51, 1), (39, 51, 1), (36, 62), (22, 70), (11, 62)), IV[1])
    for x, y, dx, h, w in ((36, 52, 4, 14, 3.6), (10, 52, -3.4, 12, 3.4), (31, 53, 4, 19, 4), (14, 53, -2.6, 16.6, 4), (26, 54, 2.4, 23, 4), (19.6, 54, -1, 20, 4.4)):
        s = b.strand([(x, y), (x + dx, y + h * 0.5), (x + dx * 0.3, y + h)], [w, w * 0.9, 0.4])
        b.form(s, BEARD, w * 1.3, 0.1, IV[0] if h < 18 else IV[1], soft=1)
    # 입
    if crack:
        g = area((16, 53, 1), (22, 51.6), (29, 53, 1), (28, 58), (22, 59.6), (17, 58))
        b.sep(g, INK)
        b.fill(g, RED[0])
        b.form(oval(22.6, 59, 4, 2.4), ROSE[1:], 3, 0.1, clip=g)
    else:
        b.fill(area((15, 50, 1), (30, 50, 1), (27, 55), (22, 57), (17, 55)), SK[2])
        b.line([(17, 53), (22, 55), (28, 53)], INK)
    # 콧수염. 느긋할 때는 끝이 말려 오르고 놀라면 처진다
    tips = ([(24, 47), (31, 49), (37, 52), (41, 58)], [(20, 47), (13, 49), (7, 52), (4, 58)]) if crack else ([(24, 47), (31, 50.6), (38, 49), (42, 43)], [(20, 47), (13, 50.4), (7, 48), (3.6, 42)])
    for p in tips:
        b.form(b.strand(p, [2.4, 3.6, 2.6, 0.7]), BEARD, 4, 0.08, INK, soft=1)
    b.px(SK[0], (18, 43), (19, 43), (24, 43), (25, 43))
    r = 8.4 if crack else 7.8
    eye(b, *ey[0], r, False, crack)
    eye(b, *ey[1], r + 0.4, True, crack)
    if crack:
        brow(b, [(4, 8), (8, 4.6), (13, 3), (18, 3.4)])
        brow(b, [(25, 2.6), (30, 2.6), (36, 4.4), (40, 8)])
        b.grid(34, 29, ["...K...", "..KsK..", "..KsK..", ".KwssK.", "KwwsstK", "KwssstK", "KsssttK", ".KtttK.", "..KKK.."], {"K": INK, "s": BL[4], "w": WHITE, "t": BL[3]})
    else:
        brow(b, [(4, 8.6), (8, 5.6), (13, 5), (18, 7)])
        brow(b, [(25, 6.6), (30, 4.4), (35, 4.6), (40, 8)])
    return b


if __name__ == "__main__":
    put("snailking", [(m, lambda m=m: king(m)) for m in ("normal", "crack")], book="faces_cabbage")
