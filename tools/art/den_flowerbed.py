"""곁 사냥터 "홀리는 꽃밭": 쐐기풀, 도꼬마리, 해바라기, 민들레와 파리지옥 마님, 꽃가루 노리개.

실행: python3 tools/art/den_flowerbed.py [--preview 폴더]
결과: public/assets/mobs_flowerbed.png/json(48x60, 다섯 칸씩 한 줄에 한 종. 자라는 몹은 자란 모습이 뒤에 이어진다), public/assets/boss_flytrap.png/json(두 줄)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image, ImageDraw

from boss_kit import GROUND, Big, finish, polar
from boss_kit import check as check_king
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, save, sheet

P = PAL
LEAF, HEAL, TEAL, DIRT = P["leaf"], P["heal"], P["teal"], P["dirt"]
IV, HAIR, PAPER, LACQ, BRASS = P["ivory"], P["hair"], P["paper"], P["lacquer"], P["brass"]
RED, FIRE, FOX, ROSE, STEEL = P["red"], P["fire"], P["fox"], P["rose"], P["steel"]
PURPLE, BLUE, WATER = P["purple"], P["blue"], P["water"]
GLOW = P["glow"][0]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

STEM = [LEAF[2], LEAF[3], LEAF[4]]


# ---------------------------------------------------------------- 함께 쓰는 것
class Fast(Big):
    """작은 부위는 둘레만 잘라 셈하는 붓. 큰 칸에 가는 가시를 수백 개 그려도 느려지지 않는다"""

    def _near(self, pts: Sequence[Pt], pad: float, draw: Callable[[], np.ndarray]) -> np.ndarray:
        q = np.array(pts)
        x0, y0 = (max(0, math.floor(v - pad)) for v in q.min(0))
        x1, y1 = (min(m, math.ceil(v + pad) + 1) for v, m in zip(q.max(0), (self.w, self.h)))
        out = np.zeros((self.h, self.w), bool)
        if x1 - x0 < 2 or y1 - y0 < 2:
            return out
        whole, xx, yy = self.cv.im, self.xx, self.yy
        self.win = (slice(y0, y1), slice(x0, x1))
        self.xx, self.yy = xx[self.win], yy[self.win]
        self.cv.im = whole.crop((x0, y0, x1, y1))
        out[self.win] = draw()
        whole.paste(self.cv.im, (x0, y0))
        self.cv.im, self.cv.d = whole, ImageDraw.Draw(whole)
        self.xx, self.yy = xx, yy
        return out

    def limb(self, pts, radii, ramp, sep=None, bias=0, clip=None, **kw):  # type: ignore[override]
        q = [self.at(*p) for p in spline(pts, 6)] + [self.at(*p) for p in pts]
        full = super().limb
        return self._near(q, max(radii) + 3, lambda: full(pts, radii, ramp, sep, bias, None if clip is None else clip[self.win], **kw))

    def ell(self, cx, cy, rx, ry, ramp, rot=0, sep=None, bias=0, clip=None, full=False):  # type: ignore[override]
        base = super().ell
        return self._near([self.at(cx, cy)], max(rx, ry) + 3, lambda: base(cx, cy, rx, ry, ramp, rot, sep, bias, None if clip is None else clip[self.win], full))


def dash(a: Big, pts: Sequence[tuple[float, float, float, float]], c: str = IV[3]) -> None:
    """빠르기를 보이는 짧은 줄"""
    for x0, y0, x1, y1 in pts:
        a.limb([(x0, y0), (x1, y1)], [0.6, 0.6], [c])


def root_leg(a: Big, hip: Pt, foot: Pt, c: Ramp, r: float = 1.5, step: float = 3) -> None:
    """줄기 다리와 앞을 보는 발"""
    x, y = foot
    a.limb([foot, (x - step, y + 0.2)], [r, r * 0.85], c, sep=INK, full=True)
    a.limb([hip, foot], [r * 1.1, r], c, sep=INK, full=True)


def blade(
    a: Big, mid: Sequence[Pt], w: float, ramp: Ramp, n: int = 4, saw: float = 1.6, vein: str | None = None, bias: float = 0, fat: float = 0.7
) -> np.ndarray:
    """가운데 줄기 mid를 따라 난 잎. n은 한쪽 톱니 수, saw는 톱니 깊이, fat이 작을수록 밑동이 넓다"""
    s = spline(mid, 20)
    last = len(s) - 1

    def side(sg: int) -> list[Pt]:
        out: list[Pt] = []
        for k in range(n):
            for t, d in (((k + 0.62) / n, saw), ((k + 0.72) / n, -saw * 0.3)):
                if t >= 0.97:
                    continue
                j = int(t * last)
                (x0, y0), (x1, y1) = s[max(0, j - 2)], s[min(last, j + 2)]
                ln = math.hypot(x1 - x0, y1 - y0) or 1
                ww = w * math.sin(math.pi * t**fat) + d
                out.append((s[j][0] - (y1 - y0) / ln * ww * sg, s[j][1] + (x1 - x0) / ln * ww * sg))
        return out

    pts = [tuple(s[0]), *side(1), tuple(s[-1]), *reversed(side(-1))]
    m = a.puff(a.shape(pts, False), ramp, max(2.5, w * 0.8), sep=INK, full=True, bias=bias)
    if vein:
        a.line([tuple(p) for p in s[int(last * 0.05) : int(last * 0.88) : 4]], vein, m)
    return m


# ---------------------------------------------------------------- 쐐기풀
NET = [HEAL[0], HEAL[1], HEAL[2]]
NET_DIM = [LEAF[0], HEAL[0], HEAL[1]]
NET_SKIN = [HEAL[1], HEAL[2], HEAL[3]]
THORN = [PURPLE[1], PURPLE[2], PURPLE[3]]
PRICK = {"k": INK, "w": WHITE, "m": RED[0], "t": ROSE[1], "r": ROSE[1], "g": HEAL[1]}
PRICK_FACE = [
    "kk.......kk",
    "kkkk...kkkk",
    ".gkkk.kkkg.",
    "kkkkk.kkkkk",
    "wkkww.wkkww",
    "...........",
    "...kkkkk...",
    "..k.....k..",
]
PRICK_BLINK = [
    "kk.......kk",
    "kkkk...kkkk",
    ".gkkk.kkkg.",
    "ggggg.ggggg",
    "kkkkk.kkkkk",
    "...........",
    "...kkkkk...",
    "..k.....k..",
]
PRICK_MAD = [
    "kk.......kk",
    "kkkk...kkkk",
    "wwkkk.kkkww",
    "wkkww.wkkww",
    ".kkw...kkw.",
    "...........",
    ".kkkkkkkk..",
    ".kwkwkwkk..",
    ".kkkkkkk...",
]
PRICK_SLAP = [
    "kk.......kk",
    ".kkk...kkk.",
    "wwkkk.kkkww",
    "kkwww.kkwww",
    "...........",
    ".kkkkkkk...",
    ".kwwwwwk...",
    ".kmttmk....",
    "..kkkk.....",
]
PRICK_HURT = [
    "kk.......kk",
    "..kk...kk..",
    "kk.......kk",
    "...........",
    "...kkkkk...",
    "..kmmmmmk..",
    "..kmtttmk..",
    "...kkkkk...",
]
KEEP_OFF = [
    "...rrrrr...",
    ".rr.k.k.rr.",
    ".rrkk.k.kr.",
    "r.rrk.k.k.r",
    "r..rrkkkk.r",
    "rk.krrkkk.r",
    "r.kkkrrkk.r",
    "r..kkkrrk.r",
    ".r..kkkrrr.",
    ".rr..kk.rr.",
    "...rrrrr...",
]


def signpost(a: Big, x: float, y: float, foot: Pt, rot: float = 0) -> None:
    """손대지 말라는 그림 팻말. (x, y)는 판의 가운데"""
    a.limb([foot, (x, y)], [1.3, 1.3], [DIRT[1], DIRT[2], DIRT[4]], sep=INK, full=True)
    board(a, x, y, rot)


def board(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (0, 0), (x, y))
    m = a.poly([(-7, -7), (7, -7), (7, 7), (-7, 7)], PAPER[3], sep=INK, full=True)
    a.line([(-7, 7), (7, 7), (7, -7)], DIRT[3], m)
    a.pose()
    bx, by = a.ip(x, y)
    a.cv.grid(bx - 5, by - 5, KEEP_OFF, {"r": RED[2], "k": HAIR[1]})


def crest(a: Big, x: float, y: float, tips: Sequence[tuple[float, float, float]]) -> None:
    """머리에 돋은 뾰족한 톱니 잎. (끝 x, 끝 y, 폭)"""
    for tx, ty, w in tips:
        blade(a, [(x + tx * 0.25, y), (x + tx * 0.6, y + ty * 0.55), (x + tx, y + ty)], w, NET, 3, 1.3, HEAL[0], 0.05)


def net_head(a: Big, x: float, y: float, rows: Sequence[str], tips: Sequence[tuple[float, float, float]]) -> None:
    crest(a, x, y - 3, tips)
    a.ell(x, y, 8, 7, NET_SKIN, sep=INK, full=True, bias=0.12)
    face(a, x - 1.2, y + 0.6, rows, PRICK)


def net_arm(a: Big, pts: Sequence[Pt], r: float = 1.9) -> None:
    a.limb(pts, [r, r, r * 0.9][: len(pts)], NET_SKIN, sep=INK, full=True, bias=0.05)


def nettle(f: int) -> Big:
    a = Fast(48, 48)
    up = [(-9, -7, 3), (9, -7, 3), (0.6, -10.4, 3.6)]
    if f in (0, 1):
        b = f
        blade(a, [(22, 26 + b), (33, 29 + b), (38 + b, 42)], 8, NET_DIM, 4, 2, HEAL[1])
        signpost(a, 37, 16 + b, (30, 43))
        blade(a, [(17, 26 + b), (9, 30 + b), (6 - b, 42)], 6.4, NET, 4, 2, HEAL[0])
        root_leg(a, (17, 38), (15.6, 43.2), THORN)
        root_leg(a, (23, 38), (24.6, 43.2), THORN)
        a.limb([(20, 28 + b), (20, 38)], [5, 5.4], THORN, sep=INK, full=True)
        blade(a, [(22, 25 + b), (28, 29 + b), (30, 39)], 5, NET, 3, 1.6, HEAL[0])
        net_arm(a, [(26, 30 + b), (22, 35 + b), (14, 33 + b)])
        net_arm(a, [(13.6, 30 + b), (17, 34.4 + b), (26, 32 + b)])
        net_head(a, 19, 20 + b, PRICK_BLINK if b else PRICK_FACE, up)
    elif f == 2:
        # 잎이 고슴도치처럼 곤두선다
        signpost(a, 38.6, 12, (34, 32))
        for q, w in (([(24, 30), (34, 24), (45, 22)], 5), ([(24, 32), (35, 33), (45, 35)], 5), ([(23, 34), (32, 39), (41, 42)], 4.4)):
            blade(a, q, w, NET_DIM, 4, 1.8, HEAL[1])
        for q, w in (([(16, 30), (9, 25), (2.6, 23)], 4.6), ([(16, 32), (9, 34), (2.4, 35)], 4.6)):
            blade(a, q, w, NET, 3, 1.8, HEAL[0])
        root_leg(a, (17, 38), (13.6, 43.2), THORN)
        root_leg(a, (24, 38), (27, 43.2), THORN)
        a.limb([(20.6, 30), (20.6, 38)], [5.2, 5.6], THORN, sep=INK, full=True)
        net_arm(a, [(26, 31), (23, 36.4), (15, 34.6)])
        net_arm(a, [(14, 31), (18, 36), (27, 33.6)])
        net_head(a, 20, 22, PRICK_MAD, [(-13, -8, 3), (14, -7, 3), (-6, -14, 3.2), (8, -14, 3.2), (1, -17, 3.4)])
    elif f == 3:
        # 몸을 틀어 잎으로 뺨을 올려붙인다
        blade(a, [(28, 27), (38, 29), (44, 38)], 7, NET_DIM, 4, 2, HEAL[1])
        signpost(a, 38, 13, (36, 31), 0)
        root_leg(a, (24, 37), (18, 43.2), THORN)
        root_leg(a, (30, 37), (38, 42.6), THORN, step=-2)
        a.limb([(24, 28), (27, 37)], [5, 5.4], THORN, sep=INK, full=True)
        blade(a, [(27, 26), (32, 31), (35, 40)], 5, NET, 3, 1.6, HEAL[0])
        net_arm(a, [(30, 28), (35, 29), (36.6, 26)])
        net_head(a, 24, 20, PRICK_SLAP, [(-3, -12, 3), (12, -5, 3), (6, -12, 3.6)])
        net_arm(a, [(21, 29), (16, 33), (12, 32)])
        blade(a, [(14, 32), (8, 28), (3, 16)], 6.6, NET, 4, 2, HEAL[3], 0.1)
    else:
        # 제 팻말에 제가 맞는다
        blade(a, [(26, 28), (36, 32), (42, 42)], 6, NET_DIM, 4, 2, HEAL[1])
        blade(a, [(18, 28), (9, 28), (3, 34)], 5, NET, 4, 1.8, HEAL[0])
        root_leg(a, (20, 38), (12, 42), THORN)
        root_leg(a, (26, 38), (30, 43.2), THORN)
        a.limb([(22, 29), (23, 38)], [5, 5.4], THORN, sep=INK, full=True)
        net_arm(a, [(17, 30), (11, 25), (7, 19)])
        net_arm(a, [(27, 30), (35, 27), (39, 20)])
        net_head(a, 22, 24, PRICK_HURT, [(-13, -1, 3), (13, -2, 3)])
        a.limb([(29, 14), (41, 6)], [1.3, 1.3], [DIRT[1], DIRT[2], DIRT[4]], sep=INK, full=True)
        board(a, 22, 10)
    a = finish(a, FOOT)
    if f == 3:
        dash(a, [(12, 13, 9, 10), (14, 19, 13, 14)])
    return a


# ---------------------------------------------------------------- 도꼬마리
BUR = [LEAF[2], LEAF[3], LEAF[4], LEAF[4], HEAL[3]]
BUR_FAR = [LEAF[1], LEAF[2], LEAF[3], LEAF[4]]
HOOKS: list[tuple[Pt, float, float]] = []  # 알갱이의 가운데, 가시의 각도, 반지름
CLING = {"k": INK, "w": WHITE, "b": BLUE[3], "r": ROSE[2], "m": RED[0], "t": ROSE[1], "c": BLUE[4]}
CLING_FACE = [
    "...k.....k...",
    ".kk.......kk.",
    ".www...wwww..",
    "wkkkw.wkkkkw.",
    "kwwkk.kwwkkk.",
    "kwkkk.kwkkkk.",
    "wkbkw.wkbbkw.",
    "rwww...wwwwrr",
    "....k.k......",
    "...k.k.k.....",
]
CLING_BLINK = [
    "...k.....k...",
    ".kk.......kk.",
    ".............",
    ".............",
    "k...k.k....k.",
    ".kkk...kkkk..",
    ".............",
    "r..........rr",
    "....k.k......",
    "...k.k.k.....",
]
CLING_JOY = [
    ".kk.......kk.",
    "k...........k",
    ".kkk...kkkk..",
    "kwwkk.kwwkkk.",
    "kwwkk.kwwkkk.",
    "kkkwk.kkkkwk.",
    ".kkk...kkkk..",
    "rr.kkkkkk..rr",
    "...kwwwwk....",
    "...kmttmk....",
    "....kkkk.....",
]
CLING_THROW = [
    "kk........kk.",
    "..kk....kk...",
    "kk........kk.",
    ".............",
    "rr.........rr",
    "..kkkkkkkk...",
    "..kwwwwwwk...",
    "..kmmttmmk...",
    "...kmttmk....",
    "....kkkk.....",
]
CLING_HURT = [
    "kk.......kk..",
    "..kk...kk....",
    "kk.......kk..",
    "c.........c..",
    "c..kkkkk..c..",
    "c.kmmmmmk.c..",
    "..kmtttmk....",
    "...kkkkk.....",
]


def burr(a: Big, x: float, y: float, r: float, ph: float = 0, far: bool = False, n: int = 7) -> np.ndarray:
    """알갱이 하나. 갈고리 가시는 외곽선을 두른 뒤에 돋으므로 자리만 적어 둔다"""
    c = BUR_FAR if far else BUR
    HOOKS.extend(((x, y), ph + 360 / n * i, r) for i in range(n))
    m = a.ell(x, y, r, r * 0.94, c, sep=INK, full=True, bias=0.08 if r < 8 else -0.04)
    for i in range(int(r)):
        g = ph + 137.5 * i
        px, py = polar((x, y), g, r * 0.66 * math.sqrt((i + 0.6) / r))
        a.stamp(px, py, [(0, 0)], c[0 if far else 1])
    return m


def hooks(a: Big) -> None:
    """윤곽 밖으로 난 갈고리 가시. 안쪽에 묻힌 것은 그리지 않는다"""
    open_ = ~a._alpha()

    def free(p: tuple[int, int]) -> bool:
        return 1 <= p[0] < a.w - 1 and 1 <= p[1] < FOOT and bool(open_[p[1], p[0]])

    for o, g, r in HOOKS:
        q = [a.ip(*polar(o, g, r + d)) for d in (1.4, 2.4)]
        t = a.ip(*polar(polar(o, g, r + 2.9), g + 90, 1.1))
        if free(q[1]) and free(t):
            a.cv.dots(q, HEAL[3])
            a.cv.px(*t, LEAF[4])
    HOOKS.clear()


def stuck_leaf(a: Big, x: float, y: float) -> None:
    """노란 은행잎. 둘레에 외곽선을 두르고 얹는다"""
    rows = [".YY.yy.", "YYYryyr", "YYyryyr", ".Yyryr.", "..yrr..", "...s...", "....s.."]
    dots = [(int(x) + i, int(y) + j, c) for j, row in enumerate(rows) for i, c in enumerate(row) if c != "."]
    for px, py, _ in dots:
        a.cv.dots([(px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)], INK)
    for px, py, c in dots:
        a.cv.px(px, py, {"Y": FIRE[4], "y": FIRE[3], "r": FOX[2], "s": FOX[2]}[c])


def stuck_button(a: Big, x: float, y: float) -> None:
    a.cv.grid(int(x), int(y), [".kkk.", "kBbbk", "kbkbk", "kbbdk", ".kkk."], {"k": INK, "B": BLUE[4], "b": BLUE[3], "d": BLUE[2]})


def burweed(f: int) -> Big:
    a = Fast(48, 48)
    if f in (0, 1):
        b = f
        burr(a, 33, 41.4, 3.6, 10, True)
        burr(a, 34, 30 + b, 4, 30, True)
        burr(a, 38.4, 35.6 + b, 3.6, 0, True)
        burr(a, 17.6, 41.4, 3.6, 10)
        burr(a, 27.6, 35.6 + b * 0.5, 6, 20)
        burr(a, 20.6, 35.4 + b * 0.5, 4.6, 50)
        burr(a, 33, 19.4 + b, 4.4, 15, True)
        burr(a, 26, 15.4 + b, 4, 40)
        burr(a, 23.6, 25 + b, 9.4, 12, n=11)
        face(a, 22.6, 26.6 + b, CLING_BLINK if b else CLING_FACE, CLING)
        # 두 손을 모아 꼼지락거린다
        burr(a, 12, 33 + b, 3.6, 20)
        burr(a, 9 + b, 38 + b * 0.6, 3, 60)
        burr(a, 15 - b, 38.6 + b * 0.6, 3, 0)
        stuck_leaf(a, 34, 13 + b)
        stuck_button(a, 28, 35 + b)
    elif f == 2:
        # 안아 달라고 두 팔을 활짝 벌린다
        burr(a, 33, 41.4, 3.6, 10, True)
        burr(a, 18, 41.4, 3.6, 10)
        burr(a, 36, 29, 3.8, 0, True)
        burr(a, 41, 24, 3.6, 0, True)
        burr(a, 43, 17.6, 3, 40, True)
        burr(a, 29, 34, 6, 20)
        burr(a, 21.6, 34, 5, 50)
        burr(a, 33, 13, 4.4, 15, True)
        burr(a, 26, 9, 4, 40)
        burr(a, 24, 20, 9.4, 12, n=11)
        face(a, 23, 21.6, CLING_JOY, CLING)
        burr(a, 12, 29.4, 3.8, 20)
        burr(a, 7, 24, 3.6, 60)
        burr(a, 5, 17, 3, 0)
        stuck_leaf(a, 34, 7)
        stuck_button(a, 29, 33)
    elif f == 3:
        # 한 발로 버티고 팔을 휘둘러 제 알갱이를 던진다
        burr(a, 42, 38, 3.4, 10, True)
        burr(a, 37, 34, 4, 10, True)
        burr(a, 26, 41.4, 3.6, 10)
        burr(a, 40, 24, 3.4, 0, True)
        burr(a, 43.4, 18, 3, 0, True)
        burr(a, 33, 31, 5.6, 20)
        burr(a, 27, 33.6, 5, 50)
        burr(a, 36, 11, 4.2, 15, True)
        burr(a, 29, 7.4, 3.8, 40)
        burr(a, 27, 18, 9.4, 12, n=11)
        face(a, 25, 19.6, CLING_THROW, CLING)
        burr(a, 20, 30, 3.6, 20)
        burr(a, 14.6, 27, 3.2, 60)
        stuck_leaf(a, 37, 5)
        stuck_button(a, 32, 30)
        burr(a, 5, 23, 3, 0)
        burr(a, 6, 34, 2.6, 30)
    else:
        # 알갱이가 와르르 흩어진다
        burr(a, 34, 41.4, 3.6, 10, True)
        burr(a, 13, 41.4, 3.6, 10)
        burr(a, 41.6, 41.2, 3.4, 40, True)
        burr(a, 28, 38, 5, 20)
        burr(a, 21, 38.4, 4.8, 50)
        burr(a, 24, 28, 9.4, 30, n=11)
        face(a, 23, 28.6, CLING_HURT, CLING)
        for x, y, r, g in ((9, 15, 3.4, 0), (22, 9, 4, 20), (35, 11, 3.6, 50), (42, 24, 3, 10), (5, 28, 2.8, 30)):
            burr(a, x, y, r, g)
        stuck_button(a, 30, 37)
        stuck_leaf(a, 14, 17)
    a = finish(a, FOOT)
    hooks(a)
    return a


# ---------------------------------------------------------------- 해바라기
PETAL = [FOX[2], FIRE[3], BRASS[3], FIRE[4]]
PETAL_FAR = [FOX[1], FOX[2], FIRE[3]]
DISC = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
SUN = {"k": INK, "w": WHITE, "r": FOX[2], "m": RED[0], "t": ROSE[1], "l": DIRT[4], "y": FIRE[4]}
SUN_FACE = [
    ".kk.....kkk.",
    ".www...wwww.",
    "kkwww.kkwwww",
    "kkwww.kkwwww",
    "wwwww.wwwwww",
    ".www...wwww.",
    "rr.......rrr",
    "..kkkkkk....",
    "...kttk.....",
    "....kk......",
]
SUN_BLISS = [
    ".kk.....kkk.",
    "............",
    ".kkk...kkkk.",
    "k...k.k....k",
    "............",
    "............",
    "rr........rr",
    "...k..k.....",
    "...kkkk.....",
]
SUN_GLARE = [
    "kk........kk",
    ".kkk....kkk.",
    "yykkk..kkkyy",
    "ykkyy..ykkyy",
    ".yyy....yyy.",
    "............",
    ".kkkkkkkkk..",
    ".kwwwwwwwk..",
    ".kwwwwwwwk..",
    "..kkkkkkk...",
]
SUN_BUTT = [
    "kk........kk",
    "..kk....kk..",
    "kk........kk",
    "............",
    "..kkkkkkk...",
    ".kwkwkwkwk..",
    ".kkkkkkkkk..",
    ".kwkwkwkwk..",
    "..kkkkkkk...",
]
SUN_DIZZY = [
    ".www....www.",
    "wkkkw..wkkkw",
    "wkwkw..wkwkw",
    "wkwww..wkwww",
    ".wkkw...wkkw",
    "............",
    "...kkkkk....",
    "..kmmmmmk...",
    "..kmttttk...",
    "...kkkkk....",
]


def seeds(a: Big, pts: Sequence[tuple[int, int, int]]) -> None:
    """검은 줄이 진 해바라기 씨. 셋째 값은 누운 모양"""
    art = ([".kk.", "kwhk", "khwk", ".kk."], ["..k.", ".kwk", "khhk", "kwk.", ".k.."], [".kkk.", "khwhk", ".kkk."])
    for x, y, k in pts:
        a.cv.grid(x, y, art[k], {"k": INK, "w": IV[3], "h": HAIR[2]})


def bloom(
    a: Big, x: float, y: float, r: float, ln: float, rows: Sequence[str], n: int = 11, ph: float = 0, squash: float = 1, miss: Sequence[int] = ()
) -> None:
    """꽃잎 두 겹을 두른 얼굴. r은 얼굴 반지름, ln은 꽃잎 길이, squash는 옆으로 눌린 정도"""
    for far in (True, False):
        for i in range(n):
            if i in miss:
                continue
            g = math.radians(ph + 360 / n * (i + (0.5 if far else 0)))
            c, s = math.cos(g) * squash, -math.sin(g)
            q = [(x + c * k, y + s * k) for k in (r - 1, r + ln * 0.42, r + ln)]
            a.limb(q, [1.8, 2.4, 0.5], PETAL_FAR if far else PETAL, sep=INK if far else FOX[0], full=True, bias=0.05)
    m = a.ell(x, y, r * squash, r, DISC, sep=INK, full=True, bias=0.05)
    rimmed = m & (np.hypot((a.xx - x) / (r * squash), (a.yy - y) / r) > 0.82)
    paint(a, rimmed & ((a.xx + a.yy) % 2 == 0), DIRT[0])
    face(a, x - 0.6, y + 0.4, rows, SUN)


def lantern(a: Big, x: float, y: float, rot: float = 0) -> None:
    """해처럼 붉고 둥근 초롱. (x, y)는 몸통 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, 5), (0, 9)], [0.8, 1.1], RED[1:], sep=INK, full=True)
    m = a.ell(0, 0, 5.6, 4.8, [FIRE[1], FIRE[2], FIRE[3], FIRE[4]], sep=INK, full=True, bias=0.12)
    for k in (-2.4, 2.4):
        a.line([(k, -5), (k * 1.3, 0), (k, 5)], FIRE[2], m)
    a.limb([(-2, -4.6), (2, -4.6)], [0.9, 0.9], BRASS[1:], sep=INK, full=True)
    a.limb([(-2, 4.6), (2, 4.6)], [0.9, 0.9], BRASS[1:], sep=INK, full=True)
    a.pose()


def sun_leaf(a: Big, mid: Sequence[Pt], w: float, far: bool = False) -> None:
    blade(a, mid, w, [LEAF[1], LEAF[2], LEAF[3]] if far else [LEAF[2], LEAF[3], LEAF[4]], 3, 0.6, LEAF[1] if far else LEAF[2], 0.08, 0.6)


def stalk(a: Big, pts: Sequence[Pt], bead: Pt | None = None) -> None:
    a.limb(pts, [2.6, 2.7, 3][: len(pts)], STEM, sep=INK, full=True)


# 해바라기가 자라는 단계와, 한 단계마다 커지는 키. 칸은 다 자란 키에 맞춘다
STEPS, GROW = 3, 4
TALL = 48 + STEPS * GROW


def sunflower(f: int, step: int = 0) -> Big:
    """발은 그대로 두고 허리부터 위로 늘어난다. 자랄 때마다 줄기에 잎이 하나씩 는다"""
    a = Fast(48, TALL)
    rod = [DIRT[1], DIRT[2], DIRT[4]]

    def up(y: float) -> float:
        return y + TALL - 48 - step * GROW * min(1, max(0, (39 - y) / 9))

    def on(*pts: Pt) -> list[Pt]:
        return [(x, up(y)) for x, y in pts]

    def shoots(x: float) -> None:
        """늘어난 줄기에 난 새 잎. 양옆으로 번갈아 난다"""
        for k in range(step):
            y, sg = TALL - 12 - k * GROW, 1 if k % 2 else -1
            sun_leaf(a, [(x, y), (x + sg * 5, y - 3), (x + sg * 10, y - 1.6)], 2.3)

    if f in (0, 1):
        b = f
        # 등에 진 낚싯대 끝에 초롱을 매달고 그걸 해로 안다
        a.limb(on((39, 39), (24, 19), (8, 3)), [1.2, 1.1, 0.9], rod, sep=INK, full=True)
        root_leg(a, *on((26, 38), (23, 43.2)), STEM, 1.6)
        root_leg(a, *on((29, 38), (32, 43.2)), STEM, 1.6)
        sun_leaf(a, on((29, 35), (36, 32 + b), (43, 36 + b)), 3.6, True)
        stalk(a, on((28, 24), (29, 31), (27.6, 39)))
        shoots(28)
        bloom(a, 26, up(16.4) + b, 7.4, 5.2, SUN_BLISS if b else SUN_FACE, 11, 8 + b * 4)
        # 두 잎을 맞대어 빈다
        base = TALL - 48 + b
        sun_leaf(a, [(10.6, 40 + base), (7, 34.6 + base), (11, 27 + base)], 2.5, True)
        a.limb([(28, 34.6 + base), (22, 38.6 + base), (14, 39 + base)], [1.3, 1.3, 1.3], STEM, sep=INK, full=True)
        sun_leaf(a, [(13, 40 + base), (16.6, 34.6 + base), (12.4, 27 + base)], 2.5)
        a.limb([(8, up(3.6)), (7, up(7) + b)], [0.5, 0.5], [INK])
        lantern(a, 7, up(12) + b)
    elif f == 2:
        # 고개를 젖혀 빛을 모으자 얼굴이 부푼다
        a.limb(on((40, 40), (24, 19), (8, 5)), [1.2, 1.1, 0.9], rod, sep=INK, full=True)
        root_leg(a, *on((24, 38), (19, 43.2)), STEM, 1.6)
        root_leg(a, *on((28, 38), (33, 43.2)), STEM, 1.6)
        sun_leaf(a, on((28, 37), (36, 37), (45, 31)), 3.6, True)
        stalk(a, on((30, 28), (30, 34), (26, 39)))
        shoots(28)
        bloom(a, 27, up(18.4), 10, 6.4, SUN_GLARE, 12, 4)
        sun_leaf(a, on((25, 37), (15, 39), (5, 32)), 3.8)
        lantern(a, 7, up(14))
    elif f == 3:
        a.limb(on((37, 32), (44, 22), (42, 8), (34, 4)), [1.1, 1.1, 1, 0.8], rod, sep=INK, full=True)
        root_leg(a, *on((34, 37), (29, 43.2)), STEM, 1.6)
        root_leg(a, *on((38, 37), (43, 42.6)), STEM, 1.6, -2)
        sun_leaf(a, on((36, 33), (41, 27), (45, 20)), 3.6, True)
        stalk(a, on((24, 27), (31, 28), (36.4, 38)))
        shoots(35)
        sun_leaf(a, on((34, 32), (40, 35), (45, 34)), 3.6)
        # 머리는 커진 키만큼 내리꽂히므로 조금만 올라간다
        bloom(a, 17, up(24) + step * GROW * 0.6, 9, 6, SUN_BUTT, 11, 12, 0.94)
        lantern(a, 34, up(10), -20)
    else:
        a.limb(on((33, 38), (41, 28), (45, 16)), [1.1, 1.1, 0.9], rod, sep=INK, full=True)
        root_leg(a, *on((26, 38), (20, 42.4)), STEM, 1.6)
        root_leg(a, *on((29, 38), (34, 43.2)), STEM, 1.6)
        sun_leaf(a, on((29, 34), (37, 33), (43, 40)), 3.8, True)
        stalk(a, on((24, 27), (30, 31), (27.4, 39)))
        shoots(28)
        bloom(a, 23, up(22), 8, 5.6, SUN_DIZZY, 11, 20, miss=(2, 3, 7, 8))
        sun_leaf(a, on((26, 35), (18, 40), (9, 38)), 3.6)
        lantern(a, 39, up(8), 30)
    a = finish(a, FOOT + TALL - 48)
    top = TALL - 48 - step * GROW
    if f == 2:
        dash(a, [(x, y + top, u, v + top) for x, y, u, v in ((13, 4, 10.6, 2), (15, 2, 14, 1), (41, 6, 43.4, 4), (43, 11, 46, 10))], FIRE[4])
    if f == 3:
        low = TALL - 48
        seeds(a, [(1, 38 + low, 0), (8, 41 + low, 2), (15, 39 + low, 1), (1, 8 + top, 1), (8, 4 + top, 0)])
    if f == 4:
        for x, y, q in ((4, 10, 0), (12, 4, 1), (3, 28, 1)):
            a.cv.grid(x, y + top, ([".kkk", "kyfk", "kfk.", ".k.."], ["kkk.", "kyfk", ".kfk", "..k."])[q], {"k": INK, "y": FIRE[4], "f": FIRE[3]})
    return a


# ---------------------------------------------------------------- 민들레
PUFF = [STEEL[2], STEEL[3], STEEL[4], WHITE]
ROBE = [TEAL[0], TEAL[1], TEAL[2], TEAL[3]]
ROBE_FAR = [WATER[0], TEAL[0], TEAL[1]]
DAN_SKIN = [LEAF[3], LEAF[4], HEAL[3]]
DANDY = {"k": INK, "w": WHITE, "g": BRASS[2], "y": BRASS[3], "r": ROSE[2], "R": RED[3], "m": RED[0], "t": ROSE[1], "b": BLUE[4], "l": LEAF[3]}
DANDY_FACE = [
    ".......kk..",
    ".kk..ggg...",
    "....gwwwg..",
    "kkk.gkkwg..",
    ".kw.gkkwg..",
    ".....ggg...",
    "k..kk.kk..k",
    ".kkk...kkk.",
]
DANDY_BLINK = [
    ".......kk..",
    ".kk..ggg...",
    "....glllg..",
    "....glllg..",
    "kkk.gkkkg..",
    ".....ggg...",
    "k..kk.kk..k",
    ".kkk...kkk.",
]
DANDY_HOLD = [
    ".kk..gggg.",
    "k...gwwwwg",
    "kk..gwkkwg",
    "..k.gwkkwg",
    "kk...gggg.",
    "RRR....RRR",
    "RRRkkkkRRR",
    ".RR.kk.RR.",
]
DANDY_ACHOO = [
    "kk....kk..",
    "..kkkk....",
    "kk....kk..",
    ".kkkkkk...",
    "kmmmmmmk..",
    "kmmmmmmkg.",
    "kmttttmk.g",
    ".ktttk..g.",
    "..kkk.....",
]
DANDY_CRY = [
    "..k....k...",
    "kk......kk.",
    ".www..www..",
    ".wkk..wkk..",
    ".bwb..bwb..",
    ".b.kkkk.b..",
    ".bkmmmmkb..",
    "...kkkk....",
]


def tuft(a: Big, x: float, y: float, g: float) -> None:
    """바람을 타는 홀씨 하나. g는 씨가 달린 쪽. 외곽선을 두르면 화살촉처럼 보여 다 그린 뒤에 얹는다"""
    s = polar((x, y), g, 4)
    a.line([(x, y), s], IV[2])
    a.line([s, polar((x, y), g, 6)], INK)
    for d in (-80, -40, 0, 40, 80):
        a.line([(x, y), polar((x, y), g + 180 + d, 3.6)], STEEL[3] if d in (-40, 40) else WHITE)
        a.stamp(*polar((x, y), g + 180 + d, 3.6), [(0, 0)], WHITE)


def fluff(a: Big, x: float, y: float, r: float, ph: float = 0, keep: Callable[[float], bool] = lambda g: True) -> None:
    """홀씨 솜털 머리. keep은 각도마다 홀씨가 남았는지"""
    n = 15
    for i in range(n):
        g = ph + 360 / n * i
        if keep(g % 360):
            a.ell(*polar((x, y), g, r - 2), 3, 3, PUFF[1:], sep=INK, full=True, bias=0.1)
    gg = np.degrees(np.arctan2(-(a.yy - y), a.xx - x)) % 360
    on = np.vectorize(keep)(gg)
    m = a.ell(x, y, r - 1.6, r - 1.6, PUFF, clip=on, bias=0.16)
    # 가운데서 뻗는 대와 끝에 달린 별 모양 솜털
    for i in range(n):
        g = ph + 360 / n * i
        if not keep(g % 360):
            continue
        a.line([polar((x, y), g, r * 0.35), polar((x, y), g, r * 0.72)], STEEL[3], m)
        a.stamp(*polar((x, y), g, r - 2), [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)], WHITE)
        a.stamp(*polar((x, y), g + 12, r * 0.62), [(0, 0)], STEEL[2])


def coat(a: Big, pts: Sequence[Pt], folds: Sequence[Sequence[Pt]]) -> None:
    """두루마기 자락"""
    m = a.puff(a.shape(pts, n=8), ROBE, 6, sep=INK, full=True, bias=-0.02)
    for q in folds:
        a.line(q, ROBE[0], m)


def dan_head(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    a.ell(x, y, 7.2, 6.8, DAN_SKIN, sep=INK, full=True, bias=0.16)
    face(a, x - 0.8, y + 0.4, rows, DANDY)


def dan_arm(a: Big, pts: Sequence[Pt], far: bool = False) -> None:
    x, y = pts[-1]
    a.ell(x, y, 1.9, 1.9, DAN_SKIN, sep=INK, full=True, bias=0.1)
    q = [*pts[:-1], (pts[-2][0] * 0.25 + x * 0.75, pts[-2][1] * 0.25 + y * 0.75)]
    a.limb(q, [2, 2.4, 2.4][: len(q)], ROBE_FAR if far else ROBE, sep=INK, full=True, bias=0.05)


def cane(a: Big, top: Pt, foot: Pt) -> None:
    a.limb([top, foot], [1, 0.9], [LACQ[1], LACQ[3]], sep=INK, full=True)
    a.ell(*top, 2, 2, BRASS[1:], sep=INK, full=True, bias=0.1)


def dandelion(f: int) -> Big:
    a = Fast(48, 48)
    shoe = [HAIR[1], HAIR[2], HAIR[3]]
    if f in (0, 1):
        b = f
        root_leg(a, (22, 38), (19, 43.2), shoe, 1.5)
        root_leg(a, (28, 38), (31, 42.4), shoe, 1.5)
        dan_arm(a, [(28, 28 + b), (33, 32 + b), (36, 27 + b)], True)
        coat(a, [(20, 27 + b), (27, 27 + b), (29, 32 + b), (33, 40), (27, 41.4), (23, 40.4), (18, 41.4), (17, 39), (19, 33 + b)],
             [[(25, 34 + b), (26, 41)], [(28, 33 + b), (31, 40)]])
        a.limb([(19, 34 + b), (24, 35 + b), (30, 33.6 + b)], [1.1] * 3, [BRASS[1], BRASS[2], BRASS[3]], sep=INK, full=True)
        fluff(a, 26, 18 + b, 11.8, b * 5)
        dan_head(a, 22.4, 21.4 + b, DANDY_BLINK if b else DANDY_FACE)
        cane(a, (9, 28 + b), (9, 43))
        dan_arm(a, [(21, 29 + b), (15, 32 + b), (10, 30 + b)])
    elif f == 2:
        # 코를 틀어쥐고 재채기를 참는다
        root_leg(a, (23, 39), (18, 43.2), shoe, 1.5)
        root_leg(a, (29, 39), (33, 43.2), shoe, 1.5)
        coat(a, [(23, 30), (31, 30), (34, 35), (37, 41), (29, 42), (25, 41), (18, 42), (17, 40), (20, 34)],
             [[(26, 32), (24, 41)], [(31, 34), (34, 41)]])
        fluff(a, 30, 16, 14, 6)
        dan_head(a, 25, 21, DANDY_HOLD)
        cane(a, (39, 29), (43, 42))
        dan_arm(a, [(31, 32), (37, 34), (39, 31)], True)
        dan_arm(a, [(22, 33), (15, 32), (21.6, 25.6)])
    elif f == 3:
        # 재채기가 터져 홀씨가 앞으로 쏟아진다
        root_leg(a, (31, 37), (26, 43.2), shoe, 1.5)
        root_leg(a, (36, 37), (43, 42), shoe, 1.5, -2)
        dan_arm(a, [(34, 28), (40, 26), (43, 21)], True)
        coat(a, [(27, 27), (34, 26), (39, 31), (43, 36), (38, 40), (33, 39.6), (27, 41), (26, 38), (28, 32)],
             [[(32, 29), (32, 39)], [(35, 30), (40, 37)]])
        fluff(a, 29, 17, 12.6, 4, lambda g: g < 130 or g > 262)
        dan_head(a, 23, 22, DANDY_ACHOO)
        dan_arm(a, [(28, 30), (24, 35), (18, 35)])
        cane(a, (17, 34), (6, 42))
    else:
        # 머리가 반이나 날아갔다
        root_leg(a, (22, 39), (17, 43.2), shoe, 1.5, 2)
        root_leg(a, (28, 39), (31, 43.2), shoe, 1.5, 2)
        coat(a, [(20, 30), (28, 30), (32, 35), (35, 41), (28, 42), (24, 41), (17, 42), (15.6, 40), (18, 34)],
             [[(24, 32), (22, 41)], [(28, 34), (31, 41)]])
        fluff(a, 28, 18, 12.6, 2, lambda g: g < 86 or g > 262)
        a.ell(23, 17, 6.6, 6, [LEAF[2], LEAF[3], LEAF[4]], sep=INK, full=True)
        dan_head(a, 23, 22, DANDY_CRY)
        dan_arm(a, [(19, 32), (11, 31), (13.6, 21)])
        dan_arm(a, [(29, 33), (36, 35), (39, 29)])
        cane(a, (43, 34), (39, 43))
    a = finish(a, FOOT)
    flown = {3: ((11, 15, 20), (5, 6, 30), (5, 22, 0), (9, 31, -20), (17, 7, 50)), 4: ((13, 11, 250), (20, 5, 280), (4, 18, 230), (6, 6, 240))}
    for x, y, g in flown.get(f, ()):
        tuft(a, x, y, g)
    return a


# ---------------------------------------------------------------- 파리지옥 마님
FW, FH, OX = 144, 112, 84
SHELL = [LEAF[0], HEAL[0], HEAL[1], HEAL[2], HEAL[3]]
FLUSH = [ROSE[0], ROSE[0], ROSE[1], ROSE[2], GLOW]  # 입술 가까이에서 달아오른 빛깔
LIP = [RED[1], RED[2], RED[3]]
LASH = [HEAL[1], HEAL[2], HEAL[3]]
VINE = [HEAL[0], HEAL[1], HEAL[2]]
VINE_FAR = [LEAF[0], HEAL[0], HEAL[1]]
TOP = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]  # 노랑 저고리
TOP_FAR = [BRASS[0], BRASS[1], BRASS[2]]
SKIRT = [RED[0], ROSE[0], ROSE[1], ROSE[2]]
QUILT = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
SCENT = [ROSE[1], ROSE[2], PURPLE[4], WHITE]
SCENT_FAR = [PURPLE[2], PURPLE[3], PURPLE[4]]
SAP = [HEAL[1], HEAL[2], HEAL[3], WHITE]
EYE_C = {"k": INK, "w": WHITE, "P": PURPLE[3], "p": PURPLE[2], "y": FIRE[3], "o": FOX[1], "h": WHITE}
# 왼쪽이 먼 눈. 눈꺼풀이 무겁고 눈꼬리에 긴 속눈썹이 났다
LADY_EYES = {
    "lazy": (
        ["....PPPPPPp....", "..PPPPPPPPPPp..", ".PPPPPPPPPPPPp.", ".PPPPPPPPPPppp.", "kkkkkkkkkkkkkk.", ".kkkkkkkkkkkkkk", "k.kkyykwwwwwk..", ".k.kyykkwwwwk..", "k..kkkkkwwwk...", "....kwkkwwk....", ".....kkkkk....."],
        ["......pPPPPPp.....", "....PPPPPPPPPPP...", "...PPPPPPPPPPPPPp.", "..PPPPPPPPPPPPppp.", ".kkkkkkkkkkkkkkppk", "kkkkkkkkkkkkkkkkk.", "k.wwkkyykwwwwwkk.k", "..wwkyykkwwwwwk.k.", "...wkkkkkwwwwk...k", "....kwkkwwwkk.....", ".....kkkkkk......."],
    ),
    "shut": (
        ["....PPPPPPp....", "..PPPPPPPPPPp..", ".PPPPPPPPPPPPp.", ".PPPPPPPPPPPpp.", ".PPPPPPPPPPppp.", "kkpPPPPPPPpppk.", ".kkkpppppppkkk.", "k..kkkkkkkkk...", ".k..k..k..k....", "...k..k...k...."],
        ["......pPPPPPp.....", "....PPPPPPPPPPP...", "...PPPPPPPPPPPPPp.", "..PPPPPPPPPPPPPppp", "..PPPPPPPPPPPPpppp", ".kpPPPPPPPPPPpppkk", ".kkkppppppppppkkk.", "...kkkkpppkkkkk..k", "....kkkkkkkkk.kk..", ".....k..k..k..k...", "....k...k...k....."],
    ),
    "keen": (
        ["kkk............", ".kkkkkk........", "...PPkkkkkk....", ".pPPPPPPkkkkkk.", ".pPPPPPPPPPkkk.", "kpPPPkkkkkkkkkk", ".kkkkkkkkkkkkk.", "k.kkyykwwwwwk..", ".k.kyykkwwwk...", "k...kkkkkkk...."],
        ["..............kkk.", "..........kkkkkk..", "......kkkkkkPPP...", "..kkkkkkPPPPPPPpp.", ".kkkkPPPPPPPPPppp.", "kkkkkkkkkkkPPPpppk", ".kkkkkkkkkkkkkkkk.", "..wwkkyykwwwwwkk.k", "...wkyykkwwwwk.k..", "....kkkkkkkkk...k."],
    ),
    "wide": (
        ["....kkkkk.....", "k.kkwwwwwkk...", ".kwwwwwwwwwk..", "kkwwkkkkwwwk..", ".kwkkkkkkwwwk.", "kkwkwwkkkwwwk.", ".kwkwkkkkwwwk.", "k.kwkkkkwwwk..", ".kkwwwwwwwwk..", "k..kkwwwwkk...", ".....kkkk....."],
        [".....kkkkkk......", "...kkwwwwwwkk..k.", "..kwwwwwwwwwwkk..", "..kwwkkkkwwwwk.k.", ".kwwkkkkkkwwwwk..", ".kwwkwwkkkwwwwkkk", ".kwwkwkkkkwwwwk..", "..kwwkkkkwwwwk.k.", "..kwwwwwwwwwwkk..", "...kkwwwwwwkk..k.", ".....kkkkkk......"],
    ),
    "ouch": (
        ["kkkk........", ".kkkkkk.....", "....kkkkkk..", "........kkkk", "....kkkkkk..", ".kkkkkk.....", "kkkk........"],
        [".............", ".........kkkk", ".....kkkkkkk.", "..kkkkkk.....", "kkkk.........", "..kkkkkk.....", ".....kkkkkkk.", ".........kkkk"],
    ),
}
HEART = {"k": INK, "P": GLOW, "p": ROSE[2], "r": ROSE[1]}


def mix(p: Pt, q: Pt, t: float) -> Pt:
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def scent(a: Big, items: Sequence[tuple[float, float, float]], far: bool = False) -> None:
    """뭉게뭉게 피는 향기. (x, y, 반지름)"""
    for x, y, r in items:
        a.ell(x, y, r, r * 0.92, SCENT_FAR if far else SCENT, sep=PURPLE[2] if far else ROSE[1], full=True, bias=0.06)


def hearts(a: Big, pts: Sequence[tuple[int, int, bool]]) -> None:
    """향기에 섞인 하트. 셋째 값이 참이면 크다"""
    for x, y, big in pts:
        a.cv.grid(x, y, [".kk.kk.", "kPpkppk", "kpppprk", "kppprrk", ".kprrk.", "..krk..", "...k..."] if big else [".k.k.", "kPkpk", "kpprk", ".krk.", "..k.."], HEART)


def blossom(a: Big, x: float, y: float, r: float, ph: float = 90) -> None:
    """파리지옥의 흰 꽃"""
    for i in range(5):
        a.ell(*polar((x, y), ph + 72 * i, r), r * 0.72, r * 0.66, [STEEL[3], STEEL[4], WHITE], sep=INK, full=True, bias=0.16)
    a.ell(x, y, r * 0.5, r * 0.5, [BRASS[2], BRASS[3]], bias=0.2)


def pup(a: Big, x: float, y: float, rot: float, k: float = 1, gape: float = 24) -> None:
    """덩굴 끝에 달린 새끼 입. rot은 입이 향하는 각도"""
    keep = a.ang, a.piv, a.off
    x, y = a.at(x, y)
    for s_ in (1, -1):
        a.pose(-rot, (0, 0), (x, y))
        g = s_ * gape
        tips = [polar((0, 0), g + s_ * d, 11 * k) for d in (4, 14, 26)]
        for t in tips:
            u = polar(t, g * 0.4 - s_ * 10, 4.4 * k)
            a.limb([mix((0, 0), t, 0.8), u], [1, 0.5], LASH, sep=INK, full=True)
        m = a.shape([(-1.4 * k, 0), polar((0, 0), g, 6 * k), polar((0, 0), g, 11 * k), polar((0, 0), g + s_ * 22, 11.4 * k), polar((0, 0), g + s_ * 48, 9 * k), polar((0, 0), g + s_ * 90, 5 * k)])
        a.puff(m, SHELL[1:], 5 * k, sep=INK, full=True)
        a.limb([(0, 0), polar((0, 0), g, 11 * k)], [1.1, 1.3], LIP, sep=None)
    a.ang, a.piv, a.off = keep


def quilt(a: Big, cx: float) -> None:
    """비단 보료와 장침"""
    m = a.shape([(cx + 22, 74), (cx + 46, 72), (cx + 53, 78), (cx + 54, 92), (cx + 48, 99), (cx + 22, 99)])
    a.puff(m, QUILT, 9, sep=INK, full=True)
    e = a.ell(cx + 47, 85.6, 7.6, 12, [RED[0], RED[1], RED[2]], sep=INK, full=True, bias=0.1)
    d = np.hypot((a.xx - cx - 47) / 7.6, (a.yy - 85.6) / 12)
    paint(a, e & (np.abs(d - 0.72) < 0.1), BRASS[2])
    for g in range(0, 360, 90):
        a.ell(cx + 47 + math.cos(math.radians(g)) * 2, 85.6 + math.sin(math.radians(g)) * 3, 1.5, 1.8, [BRASS[2], BRASS[3]])
    m = a.shape([(cx - 54, 96), (cx - 48, 93), (cx + 46, 93), (cx + 52, 96), (cx + 53, 103), (cx + 48, 109), (cx - 50, 109), (cx - 55, 103)], False)
    m &= a.yy < GROUND
    a.puff(m, QUILT, 7, sep=INK, full=True, bias=0.04)
    paint(a, m & (np.floor(a.yy) == 97), BRASS[2])
    paint(a, m & (np.floor(a.yy) == 98), BRASS[0])
    # 마름모 금박
    for i, x in enumerate(range(int(cx) - 46, int(cx) + 50, 11)):
        a.stamp(x, 103, [(0, -2), (-1, -1), (1, -1), (-2, 0), (2, 0), (-1, 1), (1, 1), (0, 2)], BRASS[2])
        a.stamp(x, 103, [(0, 0)], BRASS[3])


def skirt(a: Big, cx: float, wy: float, sway: float = 0) -> None:
    """앉아서 넓게 퍼진 다홍치마"""
    m = a.shape([(cx - 9, wy), (cx + 10, wy), (cx + 22, wy + 9), (cx + 36 + sway, 90), (cx + 39 + sway, 99), (cx + 26, 101), (cx + 12, 99.4), (cx - 2, 102),
                 (cx - 16, 100), (cx - 30, 102), (cx - 43 + sway, 100), (cx - 40 + sway, 90), (cx - 22, wy + 8)])
    a.puff(m, SKIRT, 13, sep=INK, full=True, bias=0.04)
    for u, v in ((-30, 1.3), (-18, 1.4), (-5, 1.3), (9, 1.4), (22, 1.2), (31, 1)):
        a.fold([(cx + u * 0.2, wy + 4), (cx + u * 0.72, (wy + 100) / 2 - 2), (cx + u + sway * 0.6, 99)], m, SKIRT, v)
    edge = m & ~np.roll(m, -3, 0)
    paint(a, edge, BRASS[2])
    paint(a, m & ~np.roll(m, -1, 0), BRASS[0])


def torso(a: Big, cx: float, y: float, wy: float) -> None:
    m = a.shape([(cx - 9, y), (cx + 10, y), (cx + 16, y + 6), (cx + 13, wy + 2), (cx, wy + 4), (cx - 12, wy + 2), (cx - 15, y + 6)])
    a.puff(m, TOP, 7, sep=INK, full=True)
    a.limb([(cx + 8, y - 1), (cx, y + 6), (cx - 5, wy)], [1.8, 1.8, 1.6], IV[1:], sep=INK, full=True, clip=m)
    a.limb([(cx - 12, wy + 2), (cx, wy + 4), (cx + 13, wy + 2)], [1.2] * 3, PURPLE[1:4], sep=INK, full=True)


def ribbon(a: Big, cx: float, y: float, sway: float = 0) -> None:
    """자주 고름"""
    for dx, ln in ((4, 25), (-3, 21)):
        a.limb([(cx - 1, y), (cx + dx + sway * 0.4, y + ln * 0.5), (cx + dx + sway, y + ln)], [1.3, 2.1, 2.3], PURPLE[1:4], sep=INK, full=True)
    a.ell(cx - 2, y, 3.4, 2.4, PURPLE[1:4], sep=INK, full=True)


def leaf_hand(a: Big, p: Pt, deg: float, far: bool = False, spread: float = 32, ln: float = 9) -> None:
    c = VINE_FAR if far else VINE
    for d in (spread, -spread, 0):
        q = polar(p, deg + d, ln if d == 0 else ln * 0.86)
        a.limb([p, mix(p, q, 0.55), q], [1.6, 2.4, 0.6], c, sep=INK, full=True, bias=0.05)


def arm(a: Big, sh: Pt, el: Pt, wr: Pt, deg: float, far: bool = False, spread: float = 32) -> None:
    """넓은 소매 끝에서 잎 손이 나온다"""
    n = math.hypot(wr[0] - el[0], wr[1] - el[1]) or 1
    ux, uy = (wr[0] - el[0]) / n, (wr[1] - el[1]) / n
    leaf_hand(a, (wr[0] + ux * 1.6, wr[1] + uy * 1.6), deg, far, spread)
    a.limb([sh, el, wr], [5, 6, 6.4], TOP_FAR if far else TOP, sep=INK, full=True, clip=((a.xx - wr[0]) * ux + (a.yy - wr[1]) * uy < 0.6) | (np.hypot(a.xx - wr[0], a.yy - wr[1]) > 9))
    a.limb([(wr[0] - uy * 5.6, wr[1] + ux * 5.6), (wr[0] + uy * 5.6, wr[1] - ux * 5.6)], [1.7, 1.7], IV[1:], sep=INK, full=True)


def flacon(a: Big, x: float, y: float, rot: float = 0, puffed: bool = True) -> None:
    """향수병. 붉은 고무주머니를 누르면 향기가 뿜긴다. (x, y)는 병의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.limb([(2, -10), (7, -13), (11, -11)], [1, 1, 1], GOLD[1:], sep=INK, full=True)
    k = 1 if puffed else 0.72
    a.ell(14, -9.4, 4.4 * k, 3.8 * k, LIP, sep=INK, full=True, bias=0.1)
    m = a.puff(a.shape([(-3, -6), (3, -6), (7.6, 0), (7.4, 6), (4, 9), (-4, 9), (-7.4, 6), (-7.6, 0)]), [TEAL[1], TEAL[2], TEAL[3], WATER[4]], 6, sep=INK, full=True, bias=0.12)
    v = -(a.xx - x) * math.sin(a.ang) + (a.yy - y) * math.cos(a.ang)
    paint(a, m & (v > 1.4), ROSE[2])
    paint(a, m & (v > 5), ROSE[1])
    a.limb([(-4.4, 0), (-4.8, 4)], [0.8, 0.8], [WHITE], clip=m)
    a.limb([(-2.4, -6), (2.4, -6)], [1.2, 1.2], GOLD[1:], sep=INK, full=True)
    a.limb([(0, -7), (0, -11)], [1.8, 1.8], GOLD[1:], sep=INK, full=True)
    a.limb([(0, -11), (-5, -11.4)], [1.2, 1], GOLD[1:], sep=INK, full=True)
    a.pose()


def cap(a: Big, x: float, y: float) -> None:
    """족두리와 옥 구슬"""
    m = a.shape([(x - 9, y + 2), (x - 10, y - 5), (x - 5, y - 9), (x + 5, y - 9), (x + 10, y - 5), (x + 9, y + 2), (x, y + 4)])
    a.puff(m, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]], 5, sep=INK, full=True, bias=0.05)
    a.line([(x - 9, y + 1), (x, y + 3), (x + 9, y + 1)], BRASS[2], m)
    for dx, c in ((-6, RED), (0, TEAL), (6, RED)):
        a.ell(x + dx, y - 2.6, 1.9, 1.9, c[1:], sep=BRASS[2], full=True, bias=0.2)
    a.limb([(x, y - 9), (x, y - 11)], [1, 1], GOLD[1:], sep=INK, full=True)
    a.ell(x, y - 12, 2.4, 2.4, LIP, sep=INK, full=True, bias=0.2)


def foot_out(a: Big, hip: Pt, ankle: Pt, deg: float, far: bool = False, bare: bool = False) -> None:
    """입 밖으로 나온 다리. 무명 바지에 짚신. deg는 발끝이 향하는 각도"""
    a.limb([hip, ankle], [5.4, 4.2], IV[:3] if far else IV, sep=INK, full=True)
    e = mix(hip, ankle, 0.86)
    n = math.hypot(ankle[0] - hip[0], ankle[1] - hip[1]) or 1
    vx, vy = -(ankle[1] - hip[1]) / n * 4, (ankle[0] - hip[0]) / n * 4
    a.limb([(e[0] - vx, e[1] - vy), (e[0] + vx, e[1] + vy)], [1, 1], BLUE[1:4], sep=INK, full=True)
    heel = polar(ankle, deg + 180, 1.6)
    t = polar(ankle, deg, 8)
    a.limb([heel, t], [3.4, 2.9], [IV[1], IV[3], WHITE], sep=INK, full=True)
    if not bare:
        side = -90 if math.cos(math.radians(deg)) >= 0 else 90
        o = [polar(heel, deg + side, 2.6), polar(t, deg + side, 2.4), polar(t, deg, 2)]
        a.limb(o, [1.5, 1.5, 1.2], [DIRT[2], DIRT[4], DIRT[5]], sep=INK, full=True)
        a.line([polar(ankle, deg, 4), polar(polar(ankle, deg, 5), deg + side, 2)], RED[2])


def handprint(a: Big, m: np.ndarray, x: float, y: float) -> None:
    """안에 든 사람이 밀어낸 손자국"""
    for c, d in ((SHELL[0], 1), (SHELL[4], 0)):
        g = np.hypot((a.xx - x - d) / 3.2, (a.yy - y - d) / 2.6) <= 1
        for dx, dy in ((-6, -2.4), (-3.4, -6.4), (0.6, -7.4), (4.4, -6)):
            g |= a.wedge([(x + d, y + d), (x + dx + d, y + dy + d)], 0.9, 1.1)
        paint(a, m & g, c)


def sandal(a: Big, x: int, y: int) -> None:
    """벗겨진 짚신"""
    a.cv.grid(x, y, [".......kkkkk.", "....kkkyyyydk", "..kkyyykkkydk", ".kyyrkkkkkydk", "kyyrkkkkkyddk", "kyyyrkkyydkk.", "kdyyyyyddk...", ".kddddkkk....", "..kkkk......."], {"k": INK, "y": DIRT[5], "d": DIRT[3], "r": RED[2]})


def lady_head(
    a: Big, x: float, y: float, eyes: str, su: float, sl: float, w: float = 32, top: float = 27, bot: float = 22,
    tilt: float = 0, legs: Callable[[], None] | None = None, pin: float = 0, bulge: bool = False,
    hat: tuple[float, float, float] = (0, 0, 0),
) -> None:
    """조개 같은 입이 곧 머리다. (x, y)는 입꼬리를 잇는 선의 가운데, su와 sl은 위아래 입술 가운데가 처진 정도"""
    a.pose(tilt, (x, y + 10))
    palm = np.zeros((a.h, a.w), bool)
    lc, rc = (x - w, y), (x + w, y - 1)

    def lip(d: float) -> list[Pt]:
        return [lc, (x - w * 0.62, y + d * 0.74), (x, y + d), (x + w * 0.62, y + d * 0.74 - 0.6), rc]

    up, low = lip(su), lip(sl)
    ups, lows = [tuple(q) for q in spline(up, 16)], [tuple(q) for q in spline(low, 16)]

    def lash(line: Sequence[Pt], t: float, deg: float, ln: float) -> None:
        p = line[int(t * (len(line) - 1))]
        bend = (26 if shut else 14) * (-1 if deg > 270 or 0 <= deg < 90 else 1)
        if line is lows:
            bend = -bend
        a.limb([p, polar(p, deg, ln * 0.5), polar(polar(p, deg, ln * 0.5), deg + bend * 1.6, ln * 0.5)], [1.3, 1.1, 0.4], LASH, sep=INK, full=True, bias=0.1)

    shut = sl - su < 8
    # 아래 입
    m = a.shape([(x - w, y - 2), (x - w * 0.98, y + bot * 0.45), (x - w * 0.62, y + bot * 0.88), (x, y + bot), (x + w * 0.62, y + bot * 0.88), (x + w * 0.98, y + bot * 0.45), (x + w, y - 3), (x, y + sl - 3)])
    a.puff(m, SHELL, 11, sep=INK, full=True, bias=-0.04)
    if bulge:
        # 다람쥐처럼 불룩한 두 볼과 안에서 밀어낸 손자국
        for u, p, q in ((-0.7, 0.44, 0.56), (0.72, 0.42, 0.54)):
            m |= a.ell(x + w * u, y + bot * 0.44, w * p, bot * q, SHELL, sep=INK, full=True, bias=0.1)
        palm = a.ell(x, y + bot * 0.52, w * 0.66, bot * 0.52, SHELL, clip=m, bias=0.1)
    flush(a, m, lows, 1)
    ribs(a, m, x, y + bot + 8, [(x + w * k, y + sl * 0.6) for k in (-0.8, -0.5, -0.2, 0.14, 0.46, 0.76)])
    if bulge:
        handprint(a, palm, x + 1, y + bot * 0.76)
    # 입속
    g = a.poly_mask([*ups, *reversed(lows)])
    gap = sl - su
    if gap > 3:
        a._sep(g, INK, True)
        paint(a, g, RED[0])
        if gap > 9:
            a.ell(x - 3, y + sl + 1, w * 0.46, gap * 0.46, [RED[1], ROSE[1], ROSE[2]], clip=g, bias=0.08)
        for k in (-0.6, -0.36, 0.3, 0.52, 0.7):
            a.stamp(x + w * k, y + (su + sl) / 2 + (k * 7) % 3 - 1, [(0, 0), (1, 0), (0, 1)], RED[2] if k < 0 else RED[1])
    if legs:
        legs()
        a.pose(tilt, (x, y + 10))
    a.limb(low, [2] * 5, LIP, sep=INK, full=True)
    # 위 입
    m = a.shape([(x - w, y + 1), (x - w * 1.04, y - top * 0.34), (x - w * 0.78, y - top * 0.78), (x - w * 0.3, y - top), (x + w * 0.24, y - top), (x + w * 0.76, y - top * 0.78), (x + w * 1.04, y - top * 0.34), (x + w, y), (x + w * 0.62, y + su * 0.74), (x, y + su), (x - w * 0.62, y + su * 0.74)])
    a.puff(m, SHELL, 13, sep=INK, full=True, bias=0.13)
    flush(a, m, ups, -1)
    ribs(a, m, x, y - top - 10, [(x + w * k, y + su * 0.6) for k in (-0.94, -0.72, 0.0, 0.7, 0.92)])
    a.limb(up, [2] * 5, LIP, sep=INK, full=True)
    # 속눈썹 같은 가시. 입꼬리로 갈수록 바깥으로 눕고, 다문 입에서는 윗것만 아래로 드리운다
    n = 8 if shut else 9
    reach = 7 if shut else min(10, max(5, gap * 0.6))
    for i in range(n):
        t = i / (n - 1)
        side = abs(t - 0.5) * 2
        if i < n - 1:
            u = t + 0.5 / (n - 1)
            v = abs(u - 0.5) * 2
            if not shut:
                lash(lows, u, 158 - 136 * u, reach + (12 - reach) * v**2)
        lash(ups, t, (206 + 128 * t) % 360, reach + (13 - reach) * side**2)
    if shut:
        for t, d in ((0.02, 164), (0.98, 16)):
            lash(lows, t, d, 11)
    # 눈과 눈썹 점
    for (dx, rows) in ((-w * 0.45, LADY_EYES[eyes][0]), (w * 0.38, LADY_EYES[eyes][1])):
        bx, by = a.ip(x + dx, y + (su * 0.74 - top) / 2 - 1.8)
        a.cv.grid(bx - len(rows[0]) // 2, by - len(rows) // 2, rows, EYE_C)
    a.stamp(x + w * 0.84, y - top * 0.2, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)
    # 족두리와 꽃
    keep = a.ang, a.piv, a.off
    hx, hy = a.at(x - 2 + hat[0], y - top + 1 + hat[1])
    a.pose(tilt + hat[2], (0, 0), (hx, hy))
    cap(a, 0, 0)
    a.ang, a.piv, a.off = keep
    bx, by = x + w * 0.72, y - top * 0.86
    a.limb([(x + w * 0.5, y - top * 0.8), (bx, by - 2), (bx + 6, by - 6 + pin)], [1.2, 1.1, 1], VINE, sep=INK, full=True)
    blossom(a, bx + 8, by + 3 + pin * 0.5, 3)
    blossom(a, bx + 1, by - 2, 4, 70)
    a.pose()


def flush(a: Big, m: np.ndarray, line: Sequence[Pt], s_: int) -> None:
    """입술 가까이의 초록을 같은 밝기의 붉은빛으로 바꾼다"""
    q = np.array([a.at(*p) for p in line])
    d = np.hypot(a.xx[..., None] - q[:, 0], a.yy[..., None] - q[:, 1]).min(-1)
    near = m & (d < 6.4 + ((a.xx + a.yy) % 2 == 0) * 1.2)
    px = np.array(a.cv.im)
    src = px.copy()
    for g, c in zip(SHELL, FLUSH):
        hit = near & (src[:, :, :3] == [int(g[i : i + 2], 16) for i in (1, 3, 5)]).all(-1)
        px[hit] = [*(int(c[i : i + 2], 16) for i in (1, 3, 5)), 255]
    a.cv.im = Image.fromarray(px, "RGBA")
    a.cv.d = ImageDraw.Draw(a.cv.im)


def ribs(a: Big, m: np.ndarray, ax: float, ay: float, feet: Sequence[Pt]) -> None:
    """조개껍데기처럼 부챗살로 난 골"""
    for f in feet:
        g = a.wedge([mix(f, (ax, ay), 0.12), mix(f, (ax, ay), 0.46)], 0.8, 0.3) & m
        a.tone(g, SHELL, -1)
        a.tone(g, FLUSH[1:], -1)


def runners(a: Big, cx: float, items: Sequence[tuple[Sequence[Pt], float, float]]) -> None:
    """보료 뒤에서 뻗은 덩굴과 새끼 입"""
    for pts, rot, gape in items:
        a.limb(pts, [1.8, 1.6, 1.4, 1.3][: len(pts)], VINE_FAR, sep=INK, full=True)
        pup(a, *pts[-1], rot, 0.72, gape)


def sprouts(a: Big, cx: float, kind: int) -> None:
    """마님을 따라 하는 새끼 입 둘"""
    hi, lo = (((cx + 43, 48), 44, 24), ((cx + 46, 65), 20, 14)) if kind == 0 else (((cx + 43, 50), 36, 9), ((cx + 46, 64), 28, 28)) if kind == 1 else (((cx + 43, 49), 60, 36), ((cx + 46, 66), 34, 34))
    runners(a, cx, ([((cx + 28, 92), (cx + 40, 76), (cx + 37, 62), hi[0]), *hi[1:]], [((cx + 34, 92), (cx + 50, 80), lo[0]), *lo[1:]]))


def lady(f: str) -> Big:
    """첫 줄. 보료에 앉아 손님을 부른다"""
    a = Fast(FW, FH)
    b = 1 if f == "breathe" else 0
    cx = OX
    sprouts(a, cx, {"idle": 0, "breathe": 1}.get(f, 2))
    quilt(a, cx)
    hx, hy = cx - 8, 39 + b
    if f == "strike":
        hx, hy = cx - 4, 41
    elif f == "hurt":
        hx, hy = cx - 1, 43
    elif f == "cast":
        hx = cx - 4
    wy = 72 + b * 0.5
    a.limb([(cx, 70), (cx - 1, 60), (hx + 2, hy + 14)], [5, 4.6, 4.6], VINE, sep=INK, full=True)
    if f in ("idle", "breathe"):
        arm(a, (cx - 12, 65 + b), (cx - 24, 76 + b), (cx - 34, 73 + b), 165, True, 40)
    elif f == "ready":
        # 이리 오라고 손짓한다
        arm(a, (cx - 12, 65), (cx - 28, 76), (cx - 40, 68), 120, True, 24)
    elif f == "strike":
        arm(a, (cx - 12, 66), (cx - 20, 76), (cx - 14, 83), 250, True)
    elif f == "cast":
        arm(a, (cx - 12, 65), (cx - 26, 76), (cx - 38, 73), 170, True, 40)
    else:
        arm(a, (cx - 12, 65), (cx - 28, 66), (cx - 39, 56), 125, True, 40)
    skirt(a, cx, wy, 2 if f == "strike" else 0)
    torso(a, cx, 60 + b, wy)
    ribbon(a, cx - 4, 69 + b, {"strike": 7, "hurt": 5}.get(f, 0))
    if f == "strike":
        # 소매에서 튀어나온 덩굴손을 채찍처럼 휘두른다
        pts = [(cx + 30, 74), (cx + 18, 91), (cx - 14, 93), (cx - 42, 84), (cx - 62, 71)]
        a.limb(pts, [3.4, 3.2, 3, 2.7, 2.3], VINE, sep=INK, full=True)
        for q, d in (((cx + 4, 93), 236), ((cx - 22, 90), 112), ((cx - 40, 83), 246)):
            blade(a, [q, mix(q, polar(q, d, 11), 0.5), polar(q, d + 12, 11)], 3, VINE, 2, 0.4, HEAL[0], 0.08)
        pup(a, cx - 62, 71, 165, 1.4, 36)
        lady_head(a, hx, hy, "keen", 4, 11, top=25, tilt=5)
        arm(a, (cx + 13, 65), (cx + 28, 66), (cx + 32, 76), 270)
    elif f == "ready":
        lady_head(a, hx, hy + 2, "lazy", -2, 17, top=28, bot=25)
        arm(a, (cx + 13, 65), (cx + 28, 76), (cx + 18, 84), 185)
    elif f == "cast":
        lady_head(a, hx, hy + 2, "shut", -2, 16, top=28, bot=24, tilt=-6)
        arm(a, (cx + 13, 65), (cx + 27, 75), (cx + 24, 85), 240)
    elif f == "hurt":
        lady_head(a, hx, hy, "ouch", 2, 15, top=25, tilt=11, pin=6, hat=(-9, -1, -26))
        arm(a, (cx + 13, 65), (cx + 29, 69), (cx + 38, 77), 320, False, 40)
    else:
        lady_head(a, hx, hy, "shut" if b else "lazy", 6, 10.5, top=25)
        arm(a, (cx + 13, 65 + b), (cx + 28, 76 + b), (cx + 18, 84 + b), 185)
    if f in ("idle", "breathe"):
        flacon(a, cx - 45, 73 + b, 0, not b)
        leaf_hand(a, (cx - 34, 76 + b), 172, False, 0, 8)
        scent(a, [(cx - 56, 57, 2.6), (cx - 61, 50, 3.6)] if not b else [(cx - 55, 57, 3.4), (cx - 62, 49, 4.4)])
        hearts(a, [(cx - 59, 38, False)] if not b else [(cx - 58, 34, True)])
    elif f == "ready":
        # 입에서 새어 나온 향기가 손님을 부른다
        scent(a, [(hx - 38, hy + 14, 2.4), (hx - 45, hy + 10, 3.2), (hx - 53, hy + 3, 4.2), (hx - 55, hy - 8, 5), (hx - 48, hy - 18, 4.2), (hx - 53, hy - 28, 3)])
        scent(a, [(hx + 38, hy + 2, 2.2), (hx + 43, hy - 6, 3), (hx + 42, hy - 15, 3.6)])
        hearts(a, [(hx - 47, hy - 37, True), (hx + 41, hy - 30, True), (hx - 68, hy - 3, False)])
    elif f == "cast":
        flacon(a, cx - 49, 75, 0, False)
        leaf_hand(a, (cx - 38, 77), 172, False, 0, 8)
        scent(a, [(42, 24, 4.6), (24, 18, 5.4), (8, 30, 4.6), (7, 56, 4.4)], True)
        scent(a, [(42, 47, 3.6), (34, 40, 6), (34, 28, 5), (20, 32, 7.6), (22, 47, 7), (11, 44, 5.6), (13, 20, 4.6)])
        hearts(a, [(3, 6, True), (30, 6, True), (12, 58, False)])
    elif f == "hurt":
        flacon(a, 22, 36, -38)
        scent(a, [(10, 24, 3), (36, 18, 2.4)])
    a = finish(a, GROUND)
    if f == "strike":
        for q in ([(8, 48), (18, 44), (29, 46)], [(6, 90), (16, 97), (28, 99)]):
            a.limb(q, [0.5, 1.2, 0.5], [IV[3]])
    return a


def gulp(f: str) -> Big:
    """둘째 줄. 누군가를 입에 물었다"""
    a = Fast(FW, FH)
    b = 1 if f == "breathe" else 0
    cx = OX
    sprouts(a, cx, {"idle": 0, "breathe": 1}.get(f, 2))
    quilt(a, cx)
    hx, hy = cx - 1, 39 + b
    if f == "strike":
        hx, hy = cx, 44
    elif f == "hurt":
        hx = cx + 1
    elif f == "spit":
        hx, hy = cx - 10, 42
    wy = 73
    a.limb([(cx, 70), (cx, 60), (hx + 2, hy + 14)], [5, 4.6, 4.6], VINE, sep=INK, full=True)
    if f == "hurt":
        arm(a, (cx - 12, 67), (cx - 28, 76), (cx - 39, 70), 130, True, 40)
    elif f == "spit":
        arm(a, (cx - 12, 66), (cx - 28, 78), (cx - 38, 86), 230, True)
    else:
        arm(a, (cx - 12, 68), (cx - 27, 79), (cx - 38, 77), 160, True, 40)
    skirt(a, cx, wy)
    torso(a, cx, 62, wy)
    ribbon(a, cx - 4, 71, 4 if f == "hurt" else 0)
    legs = None
    if f in ("idle", "breathe"):
        def legs() -> None:
            if b:
                foot_out(a, (hx - 28, hy + 9), (hx - 54, hy + 17), 215, True)
                foot_out(a, (hx - 28, hy + 5), (hx - 53, hy - 7), 118)
            else:
                foot_out(a, (hx - 28, hy + 5), (hx - 50, hy - 11), 100, True)
                foot_out(a, (hx - 28, hy + 8), (hx - 55, hy + 11), 200)
        lady_head(a, hx, hy, "shut" if b else "lazy", 6, 9, 34 + b, 25, 28 + b, legs=legs, bulge=True)
    elif f == "strike":
        def legs() -> None:
            foot_out(a, (hx - 30, hy + 4), (hx - 57, hy - 7), 150, True, True)
            foot_out(a, (hx - 30, hy + 9), (hx - 58, hy + 12), 190)
        lady_head(a, hx, hy, "shut", 6, 8, 40, 23, 23, legs=legs, bulge=True)
    elif f == "hurt":
        def legs() -> None:
            foot_out(a, (hx - 26, hy + 4), (hx - 45, hy - 18), 80, True)
            foot_out(a, (hx - 26, hy + 9), (hx - 50, hy + 20), 235)
        lady_head(a, hx, hy, "ouch", 3, 11, 34, 25, 27, 8, legs, pin=5, bulge=True, hat=(-8, 0, -20))
    else:
        lady_head(a, hx, hy, "wide", -4, 26, 34, 28, 32, -9)
    if f == "strike":
        arm(a, (cx + 13, 67), (cx + 29, 77), (cx + 18, 83), 175)
    elif f == "hurt":
        arm(a, (cx + 13, 67), (cx + 29, 71), (cx + 38, 79), 320, False, 40)
    elif f == "spit":
        arm(a, (cx + 13, 67), (cx + 29, 77), (cx + 18, 86), 200)
    else:
        arm(a, (cx + 13, 67), (cx + 29, 77 + b), (cx + 18, 85 + b), 185)
    if f == "spit":
        for x, y, w, h in ((36, 52, 7, 6), (21, 42, 5.4, 5.4), (22, 64, 5.4, 4.6), (9, 54, 4, 4), (11, 32, 2.8, 3), (9, 74, 2.6, 2.6)):
            t = a.ell(x, y, w, h, SAP, sep=INK, full=True, bias=-0.04)
            a.limb([(x - w * 0.5, y - h * 0.2), (x - w * 0.1, y - h * 0.55)], [0.7, 0.7], [WHITE], clip=t)
    a = finish(a, GROUND)
    if f == "strike":
        for q in ([(32, 27), (28, 22)], [(41, 21), (39, 15)], [(128, 28), (133, 23)], [(28, 66), (23, 70)]):
            a.limb(q, [0.8, 0.8], [FIRE[4]])
    if f in ("strike", "spit"):
        sandal(a, 12, 84)
    return a


KING_COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "hurt", "spit"))
KING = (lady, gulp)


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """금빛 꽃가루가 든 작은 병. 24x24"""
    a = Fast(24, 24)
    glass = a.shape([(8, 8), (15, 8), (19, 13), (19, 18), (15, 21.4), (8, 21.4), (4, 18), (4, 13)])
    a.puff(glass, [STEEL[1], STEEL[2], STEEL[3], STEEL[4]], 5, sep=INK, full=True, bias=0.2)
    inner = glass & ~(~np.pad(glass, 1))[2:, 1:-1] & ~(~np.pad(glass, 1))[1:-1, 2:] & ~(~np.pad(glass, 1))[1:-1, :-2]
    heap = inner & (a.yy > 12.6 + np.abs(a.xx - 10.5) * 0.35)
    a.puff(heap, [BRASS[1], BRASS[2], BRASS[3], FIRE[4]], 5, bias=0.12)
    a.cv.dots([(7, 17), (13, 16), (10, 19), (15, 18)], WHITE)
    a.cv.dots([(9, 16), (12, 18), (6, 18), (15, 15)], BRASS[1])
    a.limb([(6.4, 12.4), (6.2, 15)], [0.6, 0.6], [WHITE], clip=glass)
    a.limb([(9, 7), (14, 7)], [1.5, 1.5], [STEEL[2], STEEL[3], STEEL[4]], sep=INK, full=True)
    a.poly([(9, 1), (14, 1), (14, 4), (9, 4)], DIRT[3], sep=INK, full=True)
    a.cv.rect(9, 1, 3, 4, DIRT[4])
    # 목에 맨 붉은 끈과 꽃잎 하나
    a.limb([(8, 8.6), (11.5, 9.4), (15, 8.6)], [1, 1.1, 1], RED[1:], sep=INK, full=True)
    a.limb([(16, 9.4), (19, 10), (20, 14)], [1, 1.1, 1.2], RED[1:], sep=INK, full=True)
    a.outline()
    for x, y in ((2, 5), (20, 3)):
        a.cv.dots([(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)], BRASS[3])
        a.cv.px(x, y, WHITE)
    return a.cv


# ---------------------------------------------------------------- 저장
MOBS: dict[str, Callable[[int], Big]] = {
    "nettle": nettle, "burweed": burweed, "sunflower": sunflower,
    **{f"sunflower+{k}": lambda f, k=k: sunflower(f, k) for k in range(1, STEPS + 1)},
    "dandelion": dandelion,
}


def show(out: Path, mobs: Image.Image, king: Image.Image) -> None:
    """풀밭과 굴 바탕에 4배와 1배로 모아 본다. 검은 그림자로 윤곽도 본다"""
    lady_, gulp_ = king.crop((0, 0, FW * 6, FH)), king.crop((0, FH, FW * 5, FH * 2))
    one = Image.new("RGBA", (FW * 6, mobs.height + FH * 2 + 8), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (250, 6))
    dark = Image.new("RGBA", mobs.size, INK)
    dark.putalpha(mobs.getchannel("A"))
    one.alpha_composite(dark, (290, 0))
    one.alpha_composite(lady_, (0, mobs.height + 4))
    one.alpha_composite(gulp_, (0, mobs.height + 8 + FH))
    out.mkdir(parents=True, exist_ok=True)
    for name, bg in (("grass", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"flowerbed_{name}.png", 3, bg)
        preview(one, out / f"flowerbed_{name}_1x.png", 1, bg)


def main() -> None:
    rows = []
    for name, draw in MOBS.items():
        cells = [draw(f).cv for f in range(5)]
        row = [c if c.h == TALL else Cv(48, TALL).paste(c.im, 0, TALL - 48) for c in cells]
        check(name, sheet([row], 48, TALL), TALL, air={3: (0, 3)})
        rows.append(row)
    mobs = sheet(rows, 48, TALL)
    save(mobs, "mobs_flowerbed.png", {"fw": 48, "fh": TALL, "rows": list(MOBS)})

    kings = [[fn(f) for f in row] for fn, row in zip(KING, KING_COLS)]
    for i, row in enumerate(kings):
        check_king(f"flytrap {i}", row)
    king = sheet([[a.cv for a in row] for row in kings], FW, FH)
    for im in (king, charm().im):
        assert not off_palette(im), off_palette(im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(king, "boss_flytrap.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in KING_COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, king)


if __name__ == "__main__":
    main()
