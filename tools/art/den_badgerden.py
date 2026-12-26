"""곁 사냥터 "오소리 굴": 오소리, 족제비, 담비, 땃쥐와 왕 족제비 대감, 빚 문서 노리개.

실행: python3 tools/art/den_badgerden.py [--preview 폴더]
결과: public/assets/mobs_badgerden.png/json(48x48, 다섯 칸씩 네 줄)
      public/assets/boss_weaselking.png/json(128x112. 첫 줄 여섯 칸은 빈손, 둘째 줄 다섯 칸은 두루마리를 안은 모습)
몹의 칸은 서기, 숨쉬기, 이동·준비, 공격, 맞음. 모두 왼쪽을 본다.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import GROUND, Big, finish, polar
from boss_kit import check as check_king
from den_chestnut import local
from den_wolfden import dash, fluff, stick, tail
from mob_kit import WHITE, Pt, Ramp, check, face, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, ROCK = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["rock"]
RED, FIRE, FOX, ROSE, BRASS = P["red"], P["fire"], P["fox"], P["rose"], P["brass"]
STEEL, BLUE, TEAL, LEAF, PURPLE = P["steel"], P["blue"], P["teal"], P["leaf"], P["purple"]
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

FUR = [IV[1], IV[2], IV[3], WHITE]
DARK = [HAIR[0], HAIR[1], HAIR[2]]
WOOD = [LACQ[0], DIRT[1], DIRT[2], DIRT[4]]
IRON = [STEEL[0], STEEL[1], STEEL[2], STEEL[3]]
GOLD = [BRASS[0], BRASS[1], BRASS[2], BRASS[3]]
LG = {
    "k": INK, "w": WHITE, "i": IV[2], "y": BRASS[3], "g": BRASS[2], "G": BRASS[1], "r": RED[2], "R": RED[1], "m": RED[0],
    "p": ROSE[2], "t": ROSE[1], "b": BLUE[4], "B": BLUE[3], "s": STEEL[3], "S": STEEL[2], "j": TEAL[2], "J": TEAL[3], "h": HAIR[1],
}


# ---------------------------------------------------------------- 함께 쓰는 것
def over(a: Big, draw: Callable[[Big], None]) -> None:
    """외곽선을 두른 그림 위에 따로 외곽선을 두른 것을 얹는다"""
    b = Big(a.w, a.h)
    draw(b)
    a.cv.paste(b.outline().cv, 0, 0)


def star(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["..k..", ".kyk.", "kywyk", ".kyk.", "..k.."], LG)


def puff(a: Big, items: Sequence[tuple[float, float, float]], ground: int = FOOT) -> None:
    """발밑의 흙먼지"""
    b = Big(a.w, a.h)
    for x, y, r in items:
        b.ell(x, y, r, r * 0.84, [DIRT[3], DIRT[4], DIRT[5]], sep=INK, full=True, bias=0.1)
    b.cv.im.paste((0, 0, 0, 0), (0, ground, a.w, a.h))
    a.cv.paste(b.outline().cv, 0, 0)


def fist(a: Big, x: float, y: float, r: float, ramp: Ramp, claws: Sequence[Pt] = ()) -> None:
    for dx, dy in claws:
        a.limb([(x + dx * 0.5, y + dy * 0.5), (x + dx, y + dy)], [1, 0.5], [IV[2], WHITE], sep=INK, full=True)
    a.ell(x, y, r, r * 0.94, ramp, sep=INK, full=True, bias=0.14)


# ---------------------------------------------------------------- 오소리
COAT = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
COAT_FAR = [BLUE[0], BLUE[1], BLUE[1]]
STRIPE = [INK, HAIR[0], HAIR[1]]
PANTS = [DIRT[0], DIRT[1], DIRT[2]]

BAD_EYE = [
    "kkkk..kkkkkk",
    "kkkk..kkkkkk",
    "kkwk..kwkkwk",
    "kwwk..kwwwwk",
    "kkkk..kkkkkk",
]
BAD_BLINK = [
    "kkkk..kkkkkk",
    "kkkk..kkkkkk",
    "kwwk..kwwwwk",
    "kkkk..kkkkkk",
]
BAD_MAD = [
    "kk........kk",
    "kkkk..kkkkkk",
    "kwkkkkkkkwwk",
    "kkwk..kwkkwk",
    "kwwk..kwwwwk",
    "kkkk..kkkkkk",
]
BAD_HURT = [
    "kkkkk.kkkkkk",
    "kwwkk.kkkwwk",
    "kkwwk.kwwkkk",
    "kwwkk.kkkwwk",
    "kkkkk.kkkkkk",
]


def quilt(a: Big, m: np.ndarray, x: float, y: float, ramp: Ramp, gap: float = 6) -> None:
    """마름모로 누빈 솜옷. 솔기는 꺼지고 그 아래 솜이 빛을 받는다"""
    u, v = local(a, x, y)
    p, q = np.floor(u + v + 0.5) % gap, np.floor(u - v + 0.5) % gap
    seam = m & ((p < 1) | (q < 1))
    a.tone(seam, ramp, -1)
    a.tone(m & (p >= 2) & (p < 3) & (q >= 3) & (q < 4), ramp, 1)


def bar(a: Big, p: Pt, q: Pt, r: float = 2.5) -> None:
    """대문을 거는 굵은 빗장. 양 끝에 쇠를 씌웠다"""
    m = a.limb([p, q], [r, r], WOOD, sep=INK, full=True, bias=0.05)
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    a.line([(p[0] + ux * 7 - uy * 0.4, p[1] + uy * 7 + ux * 0.4), (q[0] - ux * 7 - uy * 0.4, q[1] - uy * 7 + ux * 0.4)], DIRT[1], m)
    for (x, y), s in ((p, 1), (q, -1)):
        a.limb([(x, y), (x + ux * 2 * s, y + uy * 2 * s)], [r + 0.4, r + 0.4], IRON, sep=INK, full=True, bias=0.1)


def keys(a: Big, x: float, y: float, sway: float = 0) -> None:
    """허리에 찬 열쇠 꾸러미. (x, y)는 고리"""
    for dx, ln, c in ((3.4, 6, IRON), (-2.6, 6, GOLD), (0.4, 8, GOLD)):
        tx, ty = x + dx + sway, y + ln
        a.limb([(x, y), (tx, ty)], [0.8, 0.8], c[2:], sep=INK, full=True)
        a.px([(tx + 1, ty), (tx + 1, ty - 2)], c[2])
    a.ell(x, y, 2.3, 2.3, GOLD[1:], sep=INK, full=True)
    a.px([(x, y)], INK)


def badger_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0) -> None:
    """흰 얼굴에 코에서 귀까지 검은 줄 둘"""
    a.pose(rot, (x, y))
    for ex, ey, r in ((x - 7, y - 7.4, 2.6), (x + 8.6, y - 7, 3.2)):
        a.ell(ex, ey, r, r, [IV[1], IV[3]], sep=INK, full=True)
        a.ell(ex + 0.4, ey + 0.9, r - 1.2, r - 1.2, [HAIR[0], HAIR[1]])
    # 볼털
    fluff(a, [((x + 5, y + 2), (x + 13, y + 4.4), 3.4), ((x + 3, y + 5), (x + 10, y + 9), 3)], FUR[:3])
    skull = a.ell(x, y, 10.8, 8.8, FUR, sep=INK, full=True, bias=0.05)
    if gape:
        g = a.ell(x - 7, y + 7.6, 4.4, gape, [RED[0]], sep=INK, full=True)
        a.ell(x - 7, y + 7.6 + gape * 0.6, 2.6, gape * 0.4, [ROSE[1]], clip=g)
    muz = a.limb([(x - 3, y + 2.6), (x - 8, y + 3.6), (x - 11.4, y + 4)], [5.2, 4.4, 3.4], FUR, sep=IV[0], full=True, bias=0.12)
    m = skull | muz
    a.limb([(x - 12, y + 1), (x - 9.4, y - 2), (x - 7.4, y - 9)], [0.9, 2, 1.8], STRIPE, clip=m, bias=-0.1)
    a.limb([(x - 6.6, y + 3), (x, y - 1.6), (x + 8.8, y - 7.4)], [1, 2.8, 2.4], STRIPE, clip=m, bias=-0.1)
    a.ell(x - 13.4, y + 2.4, 2.4, 2, [INK, HAIR[0], HAIR[1]], sep=INK, full=True)
    a.stamp(x - 14, y + 1.4, [(0, 0)], IV[1])
    if not gape:
        a.line([(x - 13, y + 6), (x - 8, y + 6.4), (x - 4, y + 5.4), (x - 3, y + 6.6)], INK)
        # 아래에서 솟은 두 송곳니
        for i in (-9.6, -5.6):
            a.stamp(x + i, y + 5.4, [(0, 0), (0, -1)], WHITE)
    face(a, x - 4, y - 1.4, eyes, LG)
    a.pose()


def stump(a: Big, hip: Pt, foot: Pt, far: bool = False, up: float = 0) -> None:
    """솜바지를 입은 짧은 다리와 검은 발"""
    c = [HAIR[0], HAIR[1]] if far else DARK
    x, y = foot
    a.limb([(x + 1, y), (x - 3.4, y + 0.4 - up)], [2.3, 2], c, sep=INK, full=True, bias=0.1)
    a.limb([hip, (x + 1, y - 3)], [4.4, 3.4], PANTS[:2] if far else PANTS, sep=INK, full=True)


def padded(a: Big, pts: Sequence[Pt], x: float, y: float) -> np.ndarray:
    m = a.puff(a.shape(pts, n=8), COAT, 8, sep=INK, full=True, bias=0.02)
    quilt(a, m, x, y, COAT)
    return m


def cuffed(a: Big, pts: Sequence[Pt], far: bool = False, claws: Sequence[Pt] = ()) -> None:
    """누빈 소매와 검은 앞발"""
    c = COAT_FAR if far else COAT
    fist(a, *pts[-1], 3.1, DARK, claws)
    m = a.limb(pts[:-1], [4.6, 4.2, 3.8][: len(pts) - 1], c, sep=INK, full=True)
    if not far:
        quilt(a, m, *pts[0], c)
    # 솜이 비어져 나온 끝동
    (x0, y0), (x1, y1) = pts[-2], pts[-1]
    k = 1.6 / (math.hypot(x1 - x0, y1 - y0) or 1)
    a.ell(x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, 3.5, 3.5, [IV[1], IV[2], IV[3]], sep=INK, full=True)
    fist(a, *pts[-1], 2.9, DARK)


def badger(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.limb([(36, 37), (42, 39 + b)], [2.4, 1.4], [IV[0], IV[1], IV[2]], sep=INK, full=True)
        stump(a, (17, 37), (15, 42.4), True)
        stump(a, (33, 37), (34, 42.4))
        # 빗장의 두 끝이 몸 밖으로 나와야 윤곽에서 읽힌다
        m = padded(a, [(13, 23 + b), (23, 17 + b), (34, 21 + b), (38.6, 29), (38, 39), (31, 41), (22, 41.6), (13, 40), (9.6, 32)], 24, 24 + b)
        a.line([(12, 38.4), (22, 40), (38, 37.4)], IV[2], m)
        cuffed(a, [(13, 26 + b), (11, 28 + b), (13, 32 + b)], True)
        # 턱이 먼 쪽 소매에 가리지 않게 머리를 나중에 그린다
        badger_head(a, 20, 16 + b, BAD_BLINK if b else BAD_EYE)
        keys(a, 33.6, 34 + b * 0.5, b * 0.6)
        cuffed(a, [(35, 25 + b), (35, 28 + b), (30, 32 + b)])
        bar(a, (4, 32 + b), (43, 32 + b))
        fist(a, 13, 32 + b, 3, DARK)
        fist(a, 30, 32 + b, 3, DARK)
    elif f == 2:
        # 몸을 틀어 빗장을 뒤로 세워 당긴다
        stump(a, (15, 38), (12, 42.4), True)
        stump(a, (30, 38), (31, 42.4))
        cuffed(a, [(20, 28), (28, 25), (37, 22)], True)
        m = padded(a, [(9, 28), (18, 22), (30, 22), (38, 29), (39, 38), (31, 41.6), (20, 42), (10, 40), (6, 34)], 22, 28)
        a.line([(10, 39), (20, 40.4), (37, 38.4)], IV[2], m)
        keys(a, 25, 35)
        badger_head(a, 18, 23, BAD_MAD, 4)
        bar(a, (40.6, 4.4), (38, 42))
        cuffed(a, [(32, 28), (34, 34), (39.4, 31)])
        fist(a, 40, 19, 3, DARK)
    elif f == 3:
        # 온몸의 무게를 실어 빗장으로 밀친다
        stump(a, (32, 34), (40, 42), True, -1)
        stump(a, (28, 36), (28, 42.4))
        cuffed(a, [(20, 26), (14, 26), (8.6, 25)], True)
        m = padded(a, [(16, 21), (25, 15), (36, 20), (42, 29), (41, 37), (33, 40), (23, 39), (16, 33)], 28, 24)
        a.line([(20, 36.6), (30, 38.4), (40, 35.4)], IV[2], m)
        keys(a, 36, 32, 3)
        badger_head(a, 26, 15.4, BAD_MAD, -8, 3)
        bar(a, (5, 5), (5, 41))
        cuffed(a, [(29, 28), (20, 33.6), (7, 34)])
        fist(a, 6.4, 25, 3, DARK)
    else:
        # 엉덩방아를 찧고 제 빗장에 머리를 맞는다
        stump(a, (20, 39), (9, 40), True, 3)
        m = padded(a, [(16, 26), (26, 21), (37, 25), (43, 34), (42, 42), (32, 44), (21, 43.6), (15, 37)], 28, 28)
        a.line([(17, 41), (28, 42.4), (41, 41)], IV[2], m)
        stump(a, (30, 40), (22, 42), False, 2)
        cuffed(a, [(18, 29), (11, 28), (6, 24)], True, [(-2.6, -2.6), (-3.6, 0), (0.4, -3.8)])
        badger_head(a, 23, 22, BAD_HURT, 10, 3)
        cuffed(a, [(38, 28), (43, 25), (42.4, 18)], False, [(-2, -3.4), (0.6, -4), (2.6, -2.6)])
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(45, 10, 46, 16), (44, 20, 45, 24)])
    elif f == 3:
        dash(a, [(1, 9, 1, 13), (1, 20, 1, 27), (1, 34, 1, 37)], BRASS[3])
        dash(a, [(41, 12, 46, 12), (44, 17, 46, 17)])
    elif f == 4:
        over(a, lambda b: bar(b, (8, 10), (41, 6)))
        star(a, (14, 0), (0, 12))
        over(a, lambda b: keys(b, 5, 32, -1))
    return a


# ---------------------------------------------------------------- 족제비
# 여우의 주황과 갈리도록 누런 털로 칠한다
WEA = [DIRT[1], BRASS[1], BRASS[2], FOX[3]]
WEA_FAR = [DIRT[1], DIRT[2], BRASS[1]]
GRN = [LEAF[0], LEAF[1], LEAF[2], LEAF[3]]
GRN_FAR = [LEAF[0], LEAF[1], LEAF[1]]

WEA_EYE = [
    "kkk.kkkkk",
    "wkw.wkkww",
    "ww...wwww",
]
WEA_BLINK = [
    ".w....ww.",
    "w.w..w..w",
]
WEA_SLY = [
    "kkk.kkkkk",
    "kkw.kkkww",
    "wkw.wkkww",
    ".w...www.",
]
WEA_DIZZY = [
    ".kkkk..kkkk.",
    "kwwwwkkwwwwk",
    "kwkkwkkwkkwk",
    "kwkwwkkwkwwk",
    "kwwwwkkwwwwk",
    ".kkkk..kkkk.",
]


def weasel_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0, grin: bool = True) -> None:
    """납작하고 긴 머리. 귀는 작고 둥글며 눈가가 어둡고 입가가 희다"""
    a.pose(rot, (x, y))
    a.ell(x - 2, y - 5.6, 2.3, 2, WEA_FAR, sep=INK, full=True)
    skull = a.ell(x, y, 8.6, 5.4, WEA, sep=INK, full=True, bias=0.1)
    a.ell(x + 5.8, y - 3.2, 2.4, 2.2, WEA, sep=INK, full=True)
    a.px([(x + 6, y - 3), (x + 7, y - 3), (x + 6, y - 2)], ROSE[0])
    if gape:
        a.ell(x - 6, y + 4.6, 3.6, gape, [RED[0]], sep=INK, full=True)
        a.ell(x - 6, y + 4.6 + gape * 0.5, 2, gape * 0.4, [ROSE[1]])
    muz = a.limb([(x - 2, y + 1.6), (x - 6, y + 2), (x - 8.6, y + 2)], [3.8, 3.4, 2.7], WEA, sep=DIRT[1], full=True, bias=0.1)
    m = skull | muz
    a.limb([(x + 2, y + 5.4), (x - 5, y + 4.4), (x - 11, y + 4)], [2.6, 1.9, 1.6], [IV[2], IV[3], WHITE], clip=m, bias=0.3)
    # 눈가의 어두운 탈
    a.limb([(x - 9, y + 0.4), (x - 4, y - 1.2), (x + 2.6, y - 1)], [0.9, 2, 1.9], [HAIR[0], HAIR[1], HAIR[1]], clip=m)
    a.ell(x - 11, y + 1, 1.7, 1.5, [INK, HAIR[1]], sep=INK, full=True)
    if not gape and grin:
        a.line([(x - 9, y + 3.6), (x - 4, y + 4), (x, y + 2.6)], INK)
        a.stamp(x - 5.6, y + 4.6, [(0, 0)], WHITE)
    face(a, x - 3, y - 0.8, eyes, LG)
    a.pose()


def spoon(a: Big, x: float, y: float, deg: float, ln: float = 6) -> None:
    """놋숟가락. (x, y)는 자루 끝, deg 쪽이 술총"""
    t = polar((x, y), deg, ln)
    a.limb([(x, y), t], [0.7, 0.7], GOLD[2:], sep=INK, full=True)
    a.ell(*polar(t, deg, 1.4), 2.5, 1.8, GOLD[1:], rot=-deg, sep=INK, full=True, bias=0.1)


def shoe(a: Big, x: float, y: float, s: int = 1, rot: float = 0) -> None:
    """코가 들린 꽃신 한 짝. s=1이면 코가 오른쪽"""
    a.pose(rot, (0, 0), (x, y))
    a.poly([(-3 * s, -2), (0, -1), (3 * s, -2.4), (4.4 * s, -3.4), (4 * s, 0), (2 * s, 1.6), (-3 * s, 1.6)], RED[2], sep=INK, full=True)
    a.line([(-3 * s, 1.4), (2.4 * s, 1.4)], WHITE)
    a.line([(-2 * s, -1), (0, 0)], RED[0])
    a.px([(3 * s, -1)], BRASS[3])
    a.pose()


def tunic(a: Big, pts: Sequence[Pt], rr: Sequence[float]) -> np.ndarray:
    return a.limb(pts, rr, GRN, sep=INK, full=True)


def trail(a: Big, pts: Sequence[Pt], far: bool = False, r: Sequence[float] = (2.8, 3, 3.6, 4.2)) -> None:
    """땅에 끌리는 긴 소매. 끝에 흰 끝동이 달리고 속이 비었다"""
    c = GRN_FAR if far else GRN
    q = spline([(*p, w) for p, w in zip(pts, r)], 12)
    m = a.limb(pts, r, c, sep=INK, full=True)
    (x0, y0, _), (x1, y1, w) = q[-6], q[-1]
    n = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    d = (a.xx - x1) * ux + (a.yy - y1) * uy
    near = np.hypot(a.xx - x1, a.yy - y1) <= w + 0.6
    paint(a, m & near & (d > w * 0.1 - 1.6), IV[2] if far else IV[3])
    paint(a, m & near & (d > w * 0.1 - 1.6) & ((a.yy - y1) * ux - (a.xx - x1) * uy > w * 0.3), IV[1])
    paint(a, m & near & (d > w * 0.5), INK)
    # 늘어진 주름
    for i in (0.35, 0.6):
        k = q[int(len(q) * i)]
        a.px([(k[0], k[1]), (k[0], k[1] + 1), (k[0] + 0.6, k[1] + 2)], c[0])


def pads(a: Big, *feet: Pt) -> None:
    for x, y in feet:
        a.limb([(x + 1, y), (x - 2.6, y + 0.3)], [1.8, 1.6], DARK, sep=INK, full=True, bias=0.1)


def weasel(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        tail(a, [(29, 36), (35, 35), (39, 28), (37, 20 + b), (41, 13 + b)], 3.6, WEA, (DARK, 0.76))
        pads(a, (22, 42.8), (29, 42.8))
        a.limb([(26, 36), (26, 28), (23, 19 + b), (20, 11 + b)], [4.6, 4.6, 4, 4], WEA, sep=INK, full=True)
        spoon(a, 11, 40, 146, 7)
        trail(a, [(20, 21 + b), (15, 29), (14.6, 37), (12, 40.4)], True)
        tunic(a, [(26, 38), (26, 30), (23.4, 21 + b)], [5.6, 5.2, 4.4])
        a.limb([(20.6, 33.4), (26, 34.4), (31.6, 33)], [0.9] * 3, RED[1:], sep=INK, full=True)
        a.poly([(18.6, 17 + b), (21, 21 + b), (24, 25 + b), (25.6, 20 + b), (26, 16.6 + b)], WEA[2])
        a.line([(18.8, 17.4 + b), (21, 22 + b), (24, 25.4 + b)], WHITE)
        a.line([(27, 17 + b), (26, 22 + b), (24, 25.4 + b)], IV[2])
        shoe(a, 41, 41)
        trail(a, [(27, 22 + b), (32, 30), (32, 37), (35, 40.6)])
        weasel_head(a, 20, 9 + b, WEA_BLINK if b else WEA_EYE)
    elif f == 2:
        # 소매 끝에서 손가락만 꼼지락거린다
        tail(a, [(32, 38), (39, 39), (43, 32), (39, 25), (43, 18)], 3.6, WEA, (DARK, 0.76))
        pads(a, (23, 42.8), (32, 42.8))
        a.limb([(30, 36), (30, 29), (26, 21), (21, 17)], [4.8, 4.8, 4.2, 4], WEA, sep=INK, full=True)
        tunic(a, [(30, 38), (30.4, 31), (27, 24)], [6, 5.6, 4.8])
        a.limb([(24.4, 34), (30, 35.4), (36, 34)], [0.9] * 3, RED[1:], sep=INK, full=True)
        weasel_head(a, 22, 13.4, WEA_SLY, 6)
        for q, far in (([(24, 27), (18, 31), (11, 26)], True), ([(29, 28), (24, 37), (12, 37)], False)):
            trail(a, q, far, (3, 3.8, 4.4))
            x, y = q[-1]
            for dx, dy, up in ((-3, -3, -2.6), (-5, -0.6, -2.4), (-4, 2.4, -1)):
                a.limb([(x - 1, y + dy * 0.7), (x - 1 + dx, y + dy), (x - 2.4 + dx, y + dy + up)], [1.2, 1.1, 0.8], WEA[1:], sep=INK, full=True)
    elif f == 3:
        # 길게 몸을 뻗으며 소매로 바닥을 훑는다
        tail(a, [(36, 34), (42, 36), (45, 30), (43, 23)], 3.4, WEA, (DARK, 0.76))
        pads(a, (30, 42.8), (42, 42.8))
        a.limb([(35, 35), (40, 38), (42.4, 40.6)], [3.8, 3, 2.4], GRN_FAR, sep=INK, full=True)
        trail(a, [(26, 24), (31, 15), (38, 12), (44, 7)], True)
        a.limb([(33, 36), (30, 29), (24, 23), (17, 19)], [5, 4.8, 4.2, 4], WEA, sep=INK, full=True)
        tunic(a, [(33, 37), (31, 30), (25.4, 24.4)], [5.8, 5.6, 4.6])
        a.limb([(28, 36), (33, 35), (38, 31)], [0.9] * 3, RED[1:], sep=INK, full=True)
        weasel_head(a, 17, 17, WEA_SLY, -4, 2.6)
        trail(a, [(26, 26), (21, 35), (12, 38.6), (5, 32)], r=(3, 3.6, 4.4, 5))
    else:
        # 제 소매에 칭칭 감겨 훔친 것을 쏟는다
        tail(a, [(33, 40), (40, 41), (44, 36), (41, 29)], 3.8, WEA, (DARK, 0.76), True)
        pads(a, (20, 42.8), (33, 42.8))
        a.limb([(27, 38), (28, 30), (25, 22), (25, 16)], [6.4, 5.8, 4.8, 4.2], WEA, sep=INK, full=True)
        tunic(a, [(27, 39), (28, 31), (26, 24)], [7, 6.4, 5])
        weasel_head(a, 25, 14.6, WEA_DIZZY, 12, 2.6)
        for q, far in (([(20, 24), (28, 29), (36, 28)], True), ([(35, 26), (28, 34), (18, 33), (19, 28)], False), ([(20, 38), (28, 41), (36, 36)], False)):
            a.limb(q, [2.8] * len(q), GRN_FAR if far else GRN, sep=INK, full=True)
        # 매듭 밖으로 빠져나온 소매 끝
        for q in ([(35, 28), (39, 25), (42, 20)], [(20, 28), (14, 26), (9, 27)]):
            trail(a, q, False, (2.6, 3, 3.6))
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(2, 11, 3, 14), (7, 10, 7, 13), (1, 25, 3, 27)])
    elif f == 3:
        dash(a, [(1, 40, 5, 43), (7, 44, 15, 44), (1, 21, 2, 26)])
    elif f == 4:
        over(a, lambda b: spoon(b, 12, 20, 128, 5))
        over(a, lambda b: shoe(b, 9, 36, -1, -24))
        over(a, lambda b: (b.ell(41, 12, 3.4, 3.4, GOLD[1:], bias=0.05), b.stamp(41, 12, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)))
        star(a, (1, 8))
    return a


# ---------------------------------------------------------------- 담비
SABLE = [HAIR[0], HAIR[1], HAIR[2], HAIR[3]]
SABLE_FAR = [HAIR[0], HAIR[1], HAIR[1]]
GLD = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
BRN = [DIRT[1], DIRT[2], DIRT[3], DIRT[4]]
LINEN = [IV[1], IV[2], IV[3]]

MAR_EYE = [
    ".kk...kk.",
    "kwwk.kwwk",
    "kkwk.kkwk",
    "kkwk.kkwk",
    ".kk...kk.",
]
MAR_BLINK = [
    ".ww...ww.",
    "w..w.w..w",
]
MAR_FLIP = [
    ".kk..kk.",
    "kwwkkwwk",
    "kkwkkkwk",
    "kwwkkwwk",
    ".kk..kk.",
]
MAR_MEAN = [
    "ww......ww",
    "kwww..wwwk",
    ".kkw..wkk.",
    ".wkw..wkw.",
]
MAR_DIZZY = [
    "ww.....ww",
    "..ww.ww..",
    "ww.....ww",
]


def marten_head(a: Big, x: float, y: float, eyes: Sequence[str], rot: float = 0, gape: float = 0) -> None:
    """검은 이마에 흰 턱, 노란 목. 볼에 광대의 연지를 찍었다"""
    a.pose(rot, (x, y))
    a.ell(x - 4.4, y - 6, 2.8, 2.9, SABLE_FAR, sep=INK, full=True)
    a.ell(x + 5.4, y - 6, 3.2, 3.3, SABLE, sep=INK, full=True)
    a.ell(x - 4.6, y - 5.4, 1.2, 1.3, [ROSE[0]])
    a.ell(x + 5.2, y - 5.2, 1.6, 1.7, [ROSE[0], ROSE[1]])
    skull = a.ell(x, y, 8.2, 6.8, SABLE, sep=INK, full=True, bias=0.04)
    a.ell(x + 0.6, y + 6, 8, 3.6, [IV[2], IV[3], WHITE], clip=skull, bias=0.3)
    if gape:
        a.ell(x - 4, y + 5.8, 2.8, gape, [RED[0]], sep=INK, full=True)
        a.ell(x - 4, y + 6 + gape * 0.5, 1.6, gape * 0.4, [ROSE[1]])
    a.limb([(x - 3.4, y + 2.8), (x - 7.6, y + 2.8)], [3, 2.4], [IV[2], IV[3], WHITE], sep=IV[0], full=True, bias=0.2)
    a.ell(x - 9, y + 1.6, 1.7, 1.4, [INK, HAIR[1]], sep=INK, full=True)
    if not gape:
        a.line([(x - 8, y + 4.4), (x - 5, y + 5), (x - 3, y + 3.8)], INK)
    a.ell(x + 3.6, y + 3.6, 1.5, 1.4, [RED[2]])
    face(a, x - 1.4, y - 1, eyes, LG)
    a.pose()


HALF = [
    ".kkkk.",
    "kJJjkk",
    "kJkkkj",
    "kjkkk.",
    "kjjkkk",
    ".kjjjk",
    "..kkk.",
]


def half_ring(a: Big, x: float, y: float) -> None:
    """반쪽만 남은 옥가락지"""
    stick(a, x - 3, y - 3, HALF, LG)


def dark_limb(a: Big, pts: Sequence[Pt], r: Sequence[float], far: bool = False) -> None:
    a.limb(pts, r, SABLE_FAR if far else SABLE, sep=INK, full=True, bias=0.06)


def gaiter(a: Big, hip: Pt, knee: Pt, foot: Pt, toe: Pt, far: bool = False) -> None:
    """무명 바지에 쪽빛 행전을 찬 다리. toe는 발끝"""
    c = LINEN[:2] if far else LINEN
    a.limb([foot, toe], [1.8, 1.5], SABLE_FAR if far else SABLE, sep=INK, full=True, bias=0.1)
    a.limb([knee, foot], [2.3, 2], [BLUE[1], BLUE[2], BLUE[3]], sep=INK, full=True)
    a.limb([hip, knee], [3.8, 3.4], c, sep=INK, full=True)


def marten_arm(a: Big, sh: Pt, el: Pt, hd: Pt, far: bool = False) -> None:
    """색동 소매와 검은 앞발"""
    dark_limb(a, [el, hd], [2, 2.1], far)
    m = a.limb([sh, el], [2.9, 2.7], [RED[0], RED[1]] if far else [RED[0], RED[1], RED[2]], sep=INK, full=True)
    n = math.hypot(el[0] - sh[0], el[1] - sh[1]) or 1
    t = ((a.xx - a.at(*sh)[0]) * (a.at(*el)[0] - a.at(*sh)[0]) + (a.yy - a.at(*sh)[1]) * (a.at(*el)[1] - a.at(*sh)[1])) / n**2
    for lo, hi, c in ((0.55, 0.78, BRASS[2]), (0.78, 1.02, BLUE[3]), (1.02, 1.6, WHITE)):
        paint(a, m & (t > lo) & (t <= hi), c)


def marten_torso(a: Big, hip: Pt, mid: Pt, neck: Pt) -> None:
    a.limb([hip, mid, neck], [4.6, 4.6, 4.4], BRN, sep=INK, full=True)
    a.limb([((mid[0] + neck[0]) / 2 - 1.4, (mid[1] + neck[1]) / 2 + 0.6), (neck[0] - 0.4, neck[1])], [3.6, 3.9], GLD, bias=0.05)


def vest(a: Big, hip: Pt, mid: Pt) -> None:
    """앞이 트인 붉은 조끼"""
    m = a.limb([mid, hip], [5.2, 5], [RED[0], RED[1], RED[2], RED[3]], sep=INK, full=True)
    (x0, y0), (x1, y1) = mid, hip
    n = math.hypot(x1 - x0, y1 - y0) or 1
    ux, uy = (x1 - x0) / n, (y1 - y0) / n
    a.limb([(x0 - ux * 4 - uy * 0, y0 - uy * 4), (x0 + ux * 2.6, y0 + uy * 2.6)], [3.2, 0.6], GLD, clip=m)
    a.line([(x0 + ux * 3, y0 + uy * 3), (x1 + ux * 5, y1 + uy * 5)], BRASS[3], m)


def marten(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        # 외줄 위에 선 듯 좌우로 기우뚱거린다
        s = -1 if f == 0 else 1
        a.pose(s * 3, (25, 43))
        w = s * 1.4
        tail(a, [(27, 33), (32, 40), (39, 41), (44, 36 + w), (42, 30 + w), (45, 27 + w)], 3, SABLE)
        gaiter(a, (24, 33), (24.6, 37), (24.6, 41), (22, 43.2))
        marten_arm(a, (20, 23), (13, 21.6 - w), (6, 18.6 - w * 1.6), True)
        marten_torso(a, (26, 31), (25, 25), (23, 19))
        vest(a, (26, 31), (25, 25))
        gaiter(a, (28, 33), (34, 34.6), (30.6, 38), (28, 39.4))
        a.ell(23.4, 21, 4.8, 4.6, GLD, sep=INK, full=True, bias=0.05)
        a.line([(19, 22), (21, 26), (23, 27), (26, 25.4), (28, 22)], INK)
        half_ring(a, 22, 29.4)
        marten_arm(a, (29, 24), (35.6, 22 + w), (42, 20 + w * 1.6))
        marten_head(a, 23, 12, MAR_BLINK if f else MAR_EYE)
        a.pose()
    elif f == 2:
        # 물구나무를 서서 다리를 벌린다
        tail(a, [(25, 15), (33, 16), (40, 21), (39, 28), (44, 32)], 3, SABLE)
        gaiter(a, (22, 14), (14, 12), (8, 8), (4.6, 8), True)
        marten_arm(a, (20, 25), (11, 32), (11, 42), True)
        marten_torso(a, (24, 15), (25, 22), (24, 28))
        vest(a, (24, 16), (25, 22))
        gaiter(a, (26, 14), (33, 9), (40, 9), (42, 5.6))
        marten_head(a, 22, 33, MAR_FLIP, 180)
        a.line([(27, 27), (30, 33)], INK)
        half_ring(a, 30, 36)
        marten_arm(a, (29, 25), (36, 32), (35, 42))
    elif f == 3:
        # 공중제비를 돌며 발로 찬다
        tail(a, [(31, 29), (35, 35), (41, 36), (43.4, 31), (42, 26)], 3.4, SABLE)
        marten_arm(a, (33, 18), (39, 14), (43, 8), True)
        gaiter(a, (28, 30), (24, 35), (30, 38), (33, 39.6), True)
        marten_torso(a, (28, 28), (31, 22), (31, 16))
        vest(a, (28, 27), (31, 21.6))
        gaiter(a, (25, 27), (17, 24.6), (8.4, 22.4), (4.6, 18.6))
        marten_arm(a, (33, 21), (39, 25), (44, 21))
        marten_head(a, 28, 10, MAR_MEAN, -4, 2.2)
    else:
        # 줄에서 떨어져 두 다리가 하늘로 솟는다
        tail(a, [(32, 40), (39, 42), (44, 38), (42, 31)], 3.4, SABLE, None, True)
        gaiter(a, (23, 37), (15, 34), (12, 27), (10, 24), True)
        marten_torso(a, (28, 38), (30, 33), (29, 27))
        vest(a, (28, 38), (30, 32.4))
        gaiter(a, (26, 40), (18, 39), (12, 36), (8.6, 34))
        marten_arm(a, (25, 29), (18, 25), (13.6, 17), True)
        marten_arm(a, (35, 30), (41, 27), (43, 20))
        marten_head(a, 31, 20, MAR_DIZZY, 10, 2.4)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(2, 3, 5, 3), (44, 13, 46, 15), (5, 43, 6, 41), (41, 43, 40, 41)])
    elif f == 3:
        q = [polar((22, 25), t, 18) for t in range(170, 252, 9)]
        a.limb(q, [0.5 + 0.09 * i for i in range(len(q))], [IV[3], WHITE], clip=~a._alpha())
        dash(a, [(1, 13, 3, 15), (6, 11, 7, 14)], BRASS[3])
    elif f == 4:
        over(a, lambda b: b.cv.grid(20, 4, HALF, LG))
        star(a, (36, 6), (4, 16))
    return a


# ---------------------------------------------------------------- 땃쥐
GREY = [ROCK[1], ROCK[3], ROCK[4], ROCK[5]]
GREY_FAR = [ROCK[1], ROCK[2], ROCK[3]]
CAP = [BRASS[1], BRASS[2], BRASS[3], FIRE[4]]
PINK = [ROSE[0], ROSE[1], ROSE[2]]

SHR_EYE = [
    ".kk....kkk",
    "kwwk..kwwk",
    "kkwk..kkwk",
    "kkkk..kkkk",
    ".kk....kk.",
]
SHR_BLINK = [
    ".kk....kk.",
    "k..k..k..k",
]
SHR_WILD = [
    "k........k",
    "kkk....kkk",
    "kkwk..kkwk",
    "kwwk..kwwk",
    ".kk....kk.",
]


def cap(a: Big, x: float, y: float, rot: float = 0) -> None:
    """챙이 짧은 노란 모자. (x, y)는 챙의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    a.ell(0.4, -6.4, 1.7, 1.5, CAP[1:3], sep=INK, full=True)
    m = a.puff(a.shape([(-7, 1.4), (-6.8, -3), (-3.6, -5.6), (2, -5.8), (6.4, -3.6), (7.6, 1.4)]), CAP, 5, sep=INK, full=True, bias=0.02)
    # 안전모로 보이지 않게 푸른 띠와 이름표를 달고 챙은 앞으로만 낸다
    a.limb([(-7, -0.6), (0, 0.6), (7.4, -0.6)], [1.3] * 3, BLUE[2:4], clip=m)
    a.stamp(3, -1, [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)], WHITE)
    a.limb([(-3, 1.6), (-8, 2), (-11, 3)], [1.3, 1.3, 0.8], CAP[1:], sep=INK, full=True)
    a.pose()


def shrew_snout(a: Big, pts: Sequence[Pt], gape: float = 0) -> None:
    r = [4, 2.7, 1.7, 1.3]
    if gape:
        (x, y), (u, v) = pts[0], pts[-1]
        jaw = [(x + 1, y + 3), ((x + u) / 2 + 1, (y + v) / 2 + gape), (u + 4, v + gape + 1)]
        a.limb(jaw, [3, 2, 1], GREY, sep=INK, full=True)
        g = a.poly([(x, y), (u + 1, v + 1), (u + 4, v + gape), (x + 1, y + 4)], RED[0], sep=INK, full=True)
        a.limb([(x, y + 3), (u + 6, v + gape - 0.6)], [1.4, 1], [ROSE[1], ROSE[2]], clip=g)
        for k in (0.1, 0.32, 0.55):
            a.stamp(u + 2 + (x - u) * k, v + 2 + (y - v) * k * 0.6, [(0, 0), (0, 1)] if k < 0.2 else [(0, 0)], WHITE)
    a.limb(pts, r[-len(pts):] if len(pts) < 4 else r, GREY, sep=GREY[0], full=True, bias=0.1)
    a.ell(*pts[-1], 1.9, 1.8, PINK, sep=INK, full=True, bias=0.2)


def shrew_ear(a: Big, x: float, y: float) -> None:
    a.ell(x, y, 2.9, 2.9, GREY, sep=INK, full=True)
    a.ell(x + 0.2, y + 0.4, 1.5, 1.6, PINK[:2])


def reach(a: Big, sh: Pt, hd: Pt, far: bool = False, up: float = 0) -> None:
    """앞의 꼬리를 잡으려고 뻗은 손"""
    x, y = hd
    for dx, dy in ((-2.6, -1.4 - up), (-3, 0.4 - up * 0.5), (-1.8, 1.8)):
        a.limb([(x, y), (x + dx, y + dy)], [1, 0.7], PINK[1:], sep=INK, full=True)
    a.limb([sh, hd], [2.1, 1.6], GREY_FAR if far else GREY, sep=INK, full=True)
    a.ell(x, y, 1.6, 1.5, PINK[1:], sep=INK, full=True)


def toes(a: Big, *feet: Pt) -> None:
    for x, y in feet:
        a.limb([(x + 1.4, y), (x - 2.4, y + 0.3)], [1.6, 1.4], PINK, sep=INK, full=True)


def satchel(a: Big, x: float, y: float, strap: Sequence[Pt]) -> None:
    """어깨에 비껴 멘 작은 가방"""
    a.limb(strap, [0.7] * len(strap), [RED[1], RED[2]], sep=INK, full=True)
    m = a.poly([(x - 3, y - 2), (x + 3, y - 2.4), (x + 3.4, y + 2.4), (x - 2.6, y + 2.8)], RED[2], sep=INK, full=True)
    a.line([(x - 3, y), (x + 3.4, y - 0.4)], RED[0], m)
    a.px([(x, y)], BRASS[3])


def shrew(f: int) -> Big:
    a = Big(48, 48)
    if f in (0, 1):
        b = f
        a.limb([(34, 40), (40, 41), (43, 37 - b), (46, 37 - b)], [1.7, 1.3, 1, 0.7], PINK, sep=INK, full=True)
        reach(a, (19, 37 + b), (9, 37 - b), True)
        toes(a, (22, 43), (31, 43))
        m = a.ell(27, 38 + b * 0.5, 8.6, 6, GREY, sep=INK, full=True)
        a.ell(23, 40, 5.4, 4.2, [ROCK[5], IV[2], IV[3]], clip=m)
        satchel(a, 33, 39 + b, [(23, 33 + b), (28, 36.4 + b), (33, 38 + b)])
        shrew_ear(a, 31.4, 29 + b)
        a.ell(23, 32 + b, 8.2, 6.2, GREY, sep=INK, full=True, bias=0.06)
        shrew_snout(a, [(18, 33.6 + b), (13, 32.8 + b), (8, 30.4 + b), (5.4, 28 + b)])
        face(a, 20, 31.6 + b, SHR_BLINK if b else SHR_EYE, LG)
        a.px([(21, 35 + b), (26, 35 + b), (27, 35 + b)], ROSE[2])
        cap(a, 25.4, 26 + b, 6)
        reach(a, (23, 39 + b), (12.4, 40 + b))
    elif f == 2:
        # 발끝으로 종종거리며 몸을 뒤로 당긴다
        a.limb([(38, 40), (42, 41), (44, 36), (42, 32)], [1.7, 1.3, 1, 0.7], PINK, sep=INK, full=True)
        reach(a, (25, 37), (15, 33), True, 1)
        toes(a, (27, 43), (36, 43))
        m = a.ell(32, 38, 9.4, 6.4, GREY, sep=INK, full=True)
        a.ell(27, 40, 5.4, 4.4, [ROCK[5], IV[2], IV[3]], clip=m)
        satchel(a, 38, 39, [(29, 34), (34, 36.6), (38, 38)])
        shrew_ear(a, 37, 30)
        a.ell(29, 32.6, 8.6, 6.4, GREY, sep=INK, full=True, bias=0.06)
        shrew_snout(a, [(24, 34.4), (19, 33), (15, 29.6), (14, 26)])
        face(a, 26, 32.4, SHR_WILD, LG)
        cap(a, 31.4, 28, 9)
        reach(a, (28, 39), (17, 38.6), False, 1)
    elif f == 3:
        # 몸을 던져 문다
        a.limb([(37, 32), (42, 31), (45, 27), (46, 22)], [1.7, 1.3, 1, 0.7], PINK, sep=INK, full=True)
        for x, y, u, v in ((33, 36, 40, 40), (36, 34, 43, 37)):
            a.limb([(x, y), (u, v)], [2, 1.5], PINK, sep=INK, full=True)
        reach(a, (22, 35), (10, 41), True)
        m = a.limb([(33, 32), (24, 29)], [7, 6.8], GREY, sep=INK, full=True)
        a.limb([(33, 36), (24, 34)], [3.6, 3], [ROCK[5], IV[2], IV[3]], clip=m)
        satchel(a, 38, 27, [(25, 24), (31, 25), (37, 27)])
        shrew_ear(a, 29, 20)
        a.ell(21, 24, 8.2, 6.8, GREY, sep=INK, full=True, bias=0.06)
        shrew_snout(a, [(17, 24), (11, 20), (6.4, 15.6), (5, 13.4)], 17)
        face(a, 19.4, 22.4, SHR_WILD, LG)
        cap(a, 25, 18.4, 12)
        reach(a, (27, 34), (19, 41))
    else:
        # 모자가 눈까지 내려오고 코가 꺾인다
        a.limb([(33, 41), (39, 42), (43, 39), (41, 35)], [1.7, 1.3, 1, 0.7], PINK, sep=INK, full=True)
        m = a.ell(29, 37, 8.6, 7, GREY, sep=INK, full=True)
        a.ell(25, 38.6, 5.4, 5, [ROCK[5], IV[2], IV[3]], clip=m)
        satchel(a, 35, 37, [(24, 32), (30, 35), (35, 36)])
        # 주저앉아 두 발바닥이 앞으로 들린다
        for x, y in ((14, 40.4), (22, 41.6)):
            a.limb([(x + 7, y), (x + 1, y + 0.6)], [2.4, 1.8], GREY, sep=INK, full=True)
            a.ell(x, y, 2.2, 3, PINK, sep=INK, full=True, bias=0.1)
            a.px([(x - 1, y)], WHITE)
        shrew_ear(a, 34, 27)
        a.ell(26, 29, 8, 7, GREY, sep=INK, full=True, bias=0.06)
        a.ell(20.6, 35.4, 2.6, 1.9, [RED[0]], sep=INK, full=True)
        a.limb([(21, 31), (15, 32), (12, 29), (15, 26), (12, 23)], [3.6, 2.4, 1.9, 1.6, 1.3], GREY, sep=INK, full=True, bias=0.1)
        a.ell(11.4, 22, 1.9, 1.8, PINK, sep=INK, full=True, bias=0.2)
        reach(a, (33, 34), (41, 28), False, 2)
        cap(a, 25, 28.6, 8)
        for x in (24.4, 30.4):
            a.px([(x, 32.4), (x - 1, 32.4), (x, 33.4)], INK)
    a = finish(a, FOOT)
    if f == 2:
        dash(a, [(9, 30, 11, 31), (9, 36, 11, 36)])
    elif f == 3:
        dash(a, [(40, 12, 46, 12), (36, 8, 42, 8), (1, 34, 3, 31)])
    elif f == 4:
        star(a, (4, 14), (36, 14))
    return a


MOBS: dict[str, Callable[[int], Big]] = {"badger": badger, "weasel": weasel, "marten": marten, "shrew": shrew}
AIR = {"marten": (0, 7), "shrew": (0, 5)}


def mob_rows() -> list[list[Cv]]:
    rows = []
    for name, draw in MOBS.items():
        row = [draw(f).cv for f in range(5)]
        check(name, sheet([row], 48, 48), air={3: AIR.get(name, (0, 0))})
        rows.append(row)
    return rows


# ================================================================ 족제비 대감
FW, FH, OX = 128, 112, 68
HEM = 102 # 옷 밑단. 그 아래로 신이 보인다
KFUR = [DIRT[1], BRASS[1], BRASS[2], FOX[3]]
KFUR_FAR = [DIRT[0], DIRT[1], BRASS[1]]
SILK = [PURPLE[0], PURPLE[1], PURPLE[2], PURPLE[3]]
SILK_FAR = [PURPLE[0], PURPLE[0], PURPLE[1], PURPLE[2]]
MASK = [HAIR[0], HAIR[1], HAIR[2]]
SHINE = [FIRE[3], BRASS[3], FIRE[4], WHITE]

KE = {**LG, "o": FIRE[3], "f": FIRE[4]}
E_SLY = [
    "kkkkkk...kkkkkkkk",
    ".kkkkk..kkkkkkkk.",
    "kwwwkk..kkwwwwwwk",
    "kkkwk...kwkkkwwk.",
    ".wkw.....wkkkww..",
    "..........www....",
]
E_SHUT = [
    ".................",
    "..ww.......www...",
    ".w..w.....w...ww.",
    "w....w...w......w",
]
E_GREED = [
    "kkkkkk...kkkkkkkk",
    "kwwwkk..kkwwwwwkk",
    "wyywwk..kwyyywwwk",
    "wykyww..wwykyywwk",
    "wyyyww..wwyyyywwk",
    ".wwww....wwwwwwk.",
]
E_MEAN = [
    "kkkk.........kkkk",
    ".kkkkk.....kkkkkk",
    "kwwkkkk..kkkkwwwk",
    "kwwkwkk..kkwwkkwk",
    "kwwkwk....kwwkkwk",
    ".kwww......wwwwk.",
]
E_OUCH = [
    "ww..........ww",
    "..ww......ww..",
    "....ww..ww....",
    "..ww......ww..",
    "ww..........ww",
]


def lay_eyes(a: Big, x: float, y: float, rows: Sequence[str]) -> None:
    """고개가 기울어도 눈 모양은 흐트러지지 않게 가운데만 옮겨 찍는다"""
    cx, cy = a.ip(x, y)
    a.cv.grid(cx - len(rows[0]) // 2, cy - len(rows) // 2, rows, KE)


def hairs(a: Big, m: np.ndarray, ramp: Ramp, seed: int, d: Pt, gap: int = 7) -> None:
    """고르게 흩은 짧은 털 결"""
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(m)
    for y in range(int(ys.min()), int(ys.max()), gap):
        for x in range(int(xs.min()), int(xs.max()), gap):
            px, py = x + rng.uniform(0, gap), y + rng.uniform(0, gap)
            keep = a.ang, a.piv, a.off
            a.pose()
            a.tone(a.wedge([(px, py), (px + d[0], py + d[1])], 0.5) & m, ramp, 1 if rng.random() < 0.6 else -1)
            a.ang, a.piv, a.off = keep


# ---------------------------------------------------------------- 걸친 물건들
def coins(a: Big, pts: Sequence[Pt], gap: float = 6.4) -> None:
    """붉은 끈에 꿴 엽전 꾸러미"""
    a.limb(pts, [1] * len(pts), RED[1:3], sep=INK, full=True)
    s = spline(pts, 40)
    acc = gap * 0.6
    for p, q in zip(s, s[1:]):
        acc += math.hypot(*(q - p))
        if acc >= gap:
            acc = 0
            a.ell(q[0], q[1], 3.3, 3.3, GOLD[1:], sep=INK, full=True, bias=0.05)
            a.stamp(q[0], q[1], [(0, 0), (1, 0), (0, 1), (1, 1)], INK)


def slipper(a: Big, x: float, y: float, rot: float = 0) -> None:
    """꽃신 한 짝"""
    a.pose(rot, (0, 0), (x, y))
    m = a.puff(a.shape([(-7, -4), (-2, -1.4), (4, -2), (8.6, -6), (9, -1), (6, 3.4), (-6, 3.6), (-8, 0)]), [RED[0], RED[1], RED[2], RED[3]], 4, sep=INK, full=True)
    a.line([(-7, 3), (6, 3)], WHITE, m)
    a.line([(-6, -2.6), (-2, -0.4), (3, -1)], IV[3], m)
    a.stamp(4, 0, [(0, -1), (-1, 0), (1, 0), (0, 1)], WHITE)
    a.stamp(4, 0, [(0, 0)], BRASS[3])
    a.pose()


def gourd(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, -7), (0.6, -10)], [1.2, 1], [DIRT[1], DIRT[2]], sep=INK, full=True)
    g = [FOX[0], FOX[1], FOX[2], FOX[3]]
    a.ell(0, -4, 3.2, 3.2, g, sep=INK, full=True, bias=0.05)
    a.ell(0, 3, 5, 5, g, sep=INK, full=True, bias=0.05)
    a.limb([(-2.6, -1), (2.8, -1)], [0.9, 0.9], RED[1:3], sep=INK, full=True)
    a.pose()


def jade(a: Big, x: float, y: float, r: float = 3.6) -> None:
    a.ell(x, y, r, r, TEAL, sep=INK, full=True, bias=0.1)
    a.ell(x, y, r - 2, r - 2, [INK])


def bigkey(a: Big, x: float, y: float, rot: float = 0) -> None:
    a.pose(rot, (0, 0), (x, y))
    a.limb([(0, 0), (0, 10)], [1.1, 1.1], IRON[1:], sep=INK, full=True)
    a.poly([(1, 7), (4, 7), (4, 10), (1, 10)], STEEL[2], sep=INK, full=True)
    a.ell(0, -1, 3, 2.8, IRON[1:], sep=INK, full=True)
    a.px([(0, -1)], INK)
    a.pose()


def ticket(a: Big, x: float, y: float, rot: float = 0) -> None:
    """물건마다 매단 전당표"""
    a.pose(rot, (0, 0), (x, y))
    m = a.poly([(-3, 0), (0, -2), (3, 0), (3, 8), (-3, 8)], PAPER[3], sep=INK, full=True)
    a.line([(3, 0), (3, 8)], PAPER[1], m)
    a.px([(0, 0)], INK)
    a.px([(-1, 2), (0, 2), (1, 2), (0, 3), (-1, 4), (1, 4)], INK)
    a.px([(0, 6), (1, 6), (0, 7), (1, 7)], RED[2])
    a.pose()


def weight(a: Big, x: float, y: float, k: float = 1) -> None:
    """쇠로 된 저울추"""
    a.ell(x, y - 5.6 * k, 2.2 * k, 2 * k, IRON[1:], sep=INK, full=True)
    a.px([(x, y - 5.6 * k)], INK)
    m = a.puff(a.shape([(x - 2.4 * k, y - 4 * k), (x + 2.4 * k, y - 4 * k), (x + 5 * k, y + 2 * k), (x + 3.4 * k, y + 5 * k), (x - 3.4 * k, y + 5 * k), (x - 5 * k, y + 2 * k)]), IRON, 5 * k, sep=INK, full=True, bias=0.05)
    a.line([(x - 4 * k, y + 1), (x + 4 * k, y + 1)], STEEL[0], m)


def pan(a: Big, p: Pt, x: float, y: float, coin: bool = True) -> None:
    """세 줄로 매단 놋접시. p는 매단 곳"""
    for dx in (-8, 0, 8):
        a.line([p, (x + dx, y)], PAPER[2] if dx else PAPER[1])
    if coin:
        for dx, dy in ((-3, -1.4), (2, -1), (0, -3.4)):
            a.ell(x + dx, y + dy, 2.6, 2, GOLD[2:], sep=INK, full=True)
    a.puff(a.shape([(x - 10, y), (x + 10, y), (x + 6, y + 4), (x, y + 5), (x - 6, y + 4)], False), GOLD, 4, sep=INK, full=True, bias=0.1)


def beam(a: Big, p: Pt, q: Pt) -> None:
    """눈금을 새긴 저울대"""
    m = a.limb([p, q], [1.7, 1.3], WOOD, sep=INK, full=True, bias=0.1)
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    for i in range(6, int(n) - 3, 4):
        t = i / n
        a.stamp(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, [(0, 0)], BRASS[3])
    for z in (p, q):
        a.ell(*z, 1.9, 1.9, GOLD[1:], sep=INK, full=True)


def tucked(a: Big, x: float, y: float) -> None:
    """허리 뒤에 꽂아 둔 저울"""
    beam(a, (x, y), (x + 26, y - 28))
    a.line([(x + 25, y - 26), (x + 27, y - 18)], PAPER[2])
    weight(a, x + 27, y - 11, 0.9)


def scroll(a: Big, p: Pt, q: Pt, r: float = 5.6) -> None:
    """빛나는 두루마리"""
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = (q[0] - p[0]) / n, (q[1] - p[1]) / n
    a.limb([(p[0] - ux * 5, p[1] - uy * 5), (q[0] + ux * 5, q[1] + uy * 5)], [2, 2], LACQ[1:4], sep=INK, full=True)
    for z, s in ((p, -1), (q, 1)):
        a.ell(z[0] + ux * 6 * s, z[1] + uy * 6 * s, 2.7, 2.7, GOLD[1:], sep=INK, full=True)
    m = a.limb([p, q], [r, r], SHINE, sep=INK, full=True, bias=0.16)
    cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
    a.limb([(cx - uy * r, cy + ux * r), (cx + uy * r, cy - ux * r)], [1.6, 1.6], RED[1:3], clip=m)
    a.line([(p[0] - uy * r * 0.5, p[1] + ux * r * 0.5), (q[0] - uy * r * 0.5, q[1] + ux * r * 0.5)], BRASS[2], m)


def twinkle(a: Big, *spots: tuple[int, int]) -> None:
    for x, y in spots:
        a.cv.grid(x, y, ["...k...", "..kfk..", ".kkfkk.", "kffwffk", ".kkfkk.", "..kfk..", "...k..."], KE)


# ---------------------------------------------------------------- 몸
def king_tail(a: Big, pts: Sequence[Pt], wild: bool = False) -> None:
    rr = np.interp(np.linspace(0, 1, len(pts)), [0, 0.4, 0.75, 1], [5, 7.4, 6.4, 0.8])
    m = a.limb(pts, list(rr), KFUR, sep=INK, full=True, tip=(MASK, 0.8), fur=(0.2, 18) if wild else (0.1, 11), clip=a.yy < GROUND)
    hairs(a, m, KFUR, 5, (2, 2))


def boots(a: Big, *feet: Pt) -> None:
    """코가 들린 태사혜"""
    for x, y in feet:
        m = a.puff(a.shape([(x + 8, y - 6), (x + 8, y + 3), (x - 6, y + 3), (x - 11, y - 2), (x - 9, y - 4), (x - 4, y - 2), (x, y - 6)]), MASK, 4, sep=INK, full=True, bias=0.05)
        a.line([(x - 7, y + 2), (x + 7, y + 2)], IV[2], m)
        a.px([(x - 7, y - 1), (x - 6, y - 1)], TEAL[2])


def robe(a: Big, sx: float, sy: float, hl: float, hr: float, flare: float = 0) -> np.ndarray:
    """자줏빛 비단옷. (sx, sy)는 두 어깨 사이, hl과 hr은 밑단의 두 끝"""
    mx, my = (sx * 1.1 + (hl + hr) / 2 * 0.9) / 2, (sy + HEM) / 2
    m = a.shape([
        (sx - 9, sy - 5), (sx + 6, sy - 7), (sx + 17, sy), (mx + 21, my), ((mx + 21 + hr) / 2 + 3, my + 14), (hr + flare, HEM), (hl, HEM + 1),
        ((mx - 19 + hl) / 2 + 1, my + 12), (mx - 18, my), (sx - 16, sy + 7),
    ])
    m &= a.yy < HEM
    a.puff(m, SILK, 13, sep=INK, full=True, bias=-0.08)
    for u, w in ((0.2, 1.3), (0.44, 1.5), (0.68, 1.4), (0.88, 1.2)):
        x1 = hl + (hr - hl) * u
        x0 = mx - 15 + 32 * u
        a.fold([(x0, my + 8), ((x0 + x1) / 2 + 1, my + 18), (x1, 108)], m, SILK, w)
    # 비단에 짠 둥근 무늬
    for i, (u, t) in enumerate(((0.3, 0.2), (0.66, 0.12), (0.16, 0.62), (0.52, 0.5), (0.86, 0.62), (0.34, 0.86), (0.72, 0.86), (0.98, 0.94), (0.06, 0.93))):
        cy = sy + (HEM - sy) * t
        cx = (sx - 14 + 30 * u) * (1 - t) + (hl + (hr - hl) * u) * t
        s = np.zeros_like(m)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (1, -1), (-1, 1), (0, 0)):
            px, py = math.floor(cx + dx + 0.5), math.floor(cy + dy + 0.5)
            if 0 <= px < a.w and 0 <= py < a.h:
                s[py, px] = True
        paint(a, s & m, PURPLE[3])
        a.px([(math.floor(cx + 0.5), math.floor(cy + 0.5))], PURPLE[1])
    # 금선을 두른 밑단
    paint(a, m & (a.yy == HEM - 4), BRASS[2])
    paint(a, m & (a.yy == HEM - 3), BRASS[1])
    return m


def collar(a: Big, sx: float, sy: float, bx: float, by: float) -> None:
    """겹친 깃. (bx, by)는 허리띠에서 만나는 자리"""
    a.limb([(sx + 9, sy - 5), (sx + 5, sy + 6), (bx, by)], [2, 2, 1.7], [IV[1], IV[2], IV[3]], sep=INK, full=True)
    a.limb([(sx - 10, sy - 3), (sx - 6, sy + 6), (bx, by)], [2, 2, 1.7], [IV[2], IV[3], WHITE], sep=INK, full=True)


def waist(a: Big, l: Pt, r: Pt) -> None:
    """금실을 섞어 꼰 허리끈"""
    pts = [l, ((l[0] + r[0]) / 2, (l[1] + r[1]) / 2 + 2), r]
    m = a.limb(pts, [2.2] * 3, RED, sep=INK, full=True)
    paint(a, m & ((a.xx + a.yy).astype(int) % 5 == 0), BRASS[3])


def neck(a: Big, sx: float, sy: float, hx: float, hy: float, bend: float = 4) -> None:
    """길게 휜 목. 앞은 털빛이 옅다"""
    pts = [(sx, sy + 4), (sx + bend, (sy + hy) / 2 + 3), (hx + 5, hy + 4)]
    m = a.limb(pts, [10, 8.8, 8.6], KFUR, sep=INK, full=True, bias=0.04)
    hairs(a, m, KFUR, 8, (1, 3), 6)


def khand(
    a: Big, x: float, y: float, fingers: Sequence[float], ln: float = 7, r: float = 4.2, far: bool = False, rings: bool = True, fr: Sequence[Pt] = ()
) -> None:
    """남의 가락지를 낀 앞발. fr은 소매에서 손까지 이어지는 팔뚝"""
    c = KFUR_FAR if far else KFUR
    if fr:
        a.limb([*fr, (x, y)], [3.4] * (len(fr) + 1), c, sep=INK, full=True)
    gems = (TEAL[3], RED[2], BLUE[3], BRASS[3])
    for i, d in enumerate(fingers):
        t = polar((x, y), d, ln + r * 0.6)
        a.limb([(x, y), polar((x, y), d, (ln + r) * 0.55), t], [2.1, 1.9, 1.1], c, sep=INK, full=True)
        a.px([t], INK)
        if rings and i % 2 == 0:
            g = polar((x, y), d, r + 1.6)
            a.stamp(g[0], g[1], [(0, 0), (1, 0), (0, 1), (1, 1)], gems[i % 4])
    a.ell(x, y, r, r * 0.94, c, sep=INK, full=True, bias=0.1)


def ksleeve(a: Big, sh: Pt, el: Pt, wr: Pt, hang: Pt = (2, 16), far: bool = False, r: float = 8) -> None:
    """배래가 넓은 비단 소매. hang은 소매 밑이 늘어지는 쪽"""
    dx, dy = wr[0] - el[0], wr[1] - el[1]
    n = math.hypot(dx, dy) or 1
    ux, uy = dx / n, dy / n
    nx, ny = (uy, -ux) if -ux * hang[1] + uy * hang[0] < 0 else (-uy, ux)
    ex, ey = el[0] - sh[0], el[1] - sh[1]
    k = math.hypot(ex, ey) or 1
    sxn, syn = (ey / k, -ex / k) if (ey / k) * nx + (-ex / k) * ny > 0 else (-ey / k, ex / k)
    c = SILK_FAR if far else SILK
    low = (wr[0] + hang[0], wr[1] + hang[1])
    m = a.shape([
        (sh[0] + sxn * r, sh[1] + syn * r), (el[0] + (nx + sxn) * r * 0.42, el[1] + (ny + syn) * r * 0.42), (wr[0] + nx * 5, wr[1] + ny * 5),
        low, ((el[0] + low[0]) / 2 + hang[0] * 0.3, (el[1] + low[1]) / 2 + hang[1] * 0.42), (el[0] - (nx + sxn) * r * 0.42 + hang[0] * 0.2, el[1] - (ny + syn) * r * 0.42 + hang[1] * 0.2),
        (sh[0] - sxn * r, sh[1] - syn * r),
    ])
    a.puff(m, c, 9, sep=INK, full=True, bias=-0.04)
    mid = ((el[0] + low[0]) / 2, (el[1] + low[1]) / 2)
    a.fold([(el[0], el[1]), mid, (low[0] - ux * 5, low[1] - uy * 5)], m, c, 1.3)
    a.fold([(el[0] - ux * 2, el[1] - uy * 2 + 2), (mid[0] - ux * 7, mid[1] + 3)], m, c, 1)
    top = (wr[0] + nx * 4.6, wr[1] + ny * 4.6)
    a.limb([top, low], [2.4, 2.4], [IV[1], IV[2], IV[3]] if far else [IV[2], IV[3], WHITE], sep=INK, full=True)


def crown(a: Big, x: float, y: float, rot: float = 0) -> None:
    """두 겹으로 솟은 정자관. (x, y)는 아래 테의 가운데"""
    a.pose(rot, (0, 0), (x, y))
    H = [HAIR[0], HAIR[0], HAIR[1], HAIR[2]]
    for pts, lit in (
        ([(-9, -5), (-13, -19), (-6, -16), (0, -24), (6, -16), (13, -19), (9, -5)], [(-13, -19), (-6, -16), (0, -24), (6, -16), (13, -19)]),
        ([(-12, 0), (-17, -11), (-9, -8.6), (0, -15), (9, -8.6), (17, -11), (12, 0)], [(-17, -11), (-9, -8.6), (0, -15), (9, -8.6), (17, -11)]),
    ):
        m = a.puff(a.shape(pts, False), H, 6, sep=INK, full=True, bias=0.02)
        # 말총을 성기게 짠 결
        paint(a, m & ((a.xx + a.yy) % 3 == 0) & ((a.xx - a.yy) % 3 == 0), HAIR[2])
        a.line(lit, HAIR[3], m)
        a.line([(p[0], p[1] + 1) for p in lit], HAIR[2], m)
    a.limb([(-12, -0.6), (12, -0.6)], [1.7, 1.7], [HAIR[0], HAIR[1], HAIR[2]], sep=INK, full=True)
    a.ell(-3, -3.4, 2.8, 2.8, GOLD[1:], sep=INK, full=True)
    a.stamp(-3, -3.4, [(0, 0), (1, 0), (0, 1), (1, 1)], RED[2])
    a.pose()


CURL = [IV[1], IV[3], WHITE]


def king_head(a: Big, x: float, y: float, rot: float, eyes: Sequence[str], mouth: str = "grin", hat: Pt | None = (1, -8.6), hat_rot: float = 0, perk: float = 0) -> None:
    """납작한 머리. perk는 수염 끝이 들리는 정도"""
    a.pose(rot, (x, y))
    a.ell(x - 7, y - 8, 4, 4, KFUR_FAR, sep=INK, full=True)
    fluff(a, [((x + 6, y + 3), (x + 19, y + 6), 5), ((x + 4, y + 6), (x + 14, y + 13), 4.6)], KFUR)
    skull = a.puff(a.shape([(x - 14, y - 2), (x - 9, y - 9), (x + 2, y - 11), (x + 13, y - 7), (x + 16, y + 2), (x + 11, y + 10), (x - 1, y + 12), (x - 12, y + 9)]), KFUR, 10, sep=INK, full=True, bias=0.08)
    hairs(a, skull, KFUR, 3, (2.4, 1.4), 6)
    pale = [IV[0], IV[1], IV[2], IV[3]]
    gape = {"bite": 13, "yelp": 9, "laugh": 7}.get(mouth, 0)
    if gape:
        low = (x - 19, y + 8 + gape)
        a.limb([(x + 1, y + 7), (x - 9, y + 9 + gape * 0.6), low], [5.6, 4.6, 3.2], pale, sep=INK, full=True)
        g = a.poly([(x - 23, y + 8), (x - 2, y + 6), (x + 3, y + 8), (x - 6, y + 9 + gape * 0.5), (low[0] + 2, low[1] - 1.6), (low[0] - 1.4, low[1] - 2)], RED[0], sep=INK, full=True)
        a.limb([(x - 4, y + 8 + gape * 0.36), (low[0] + 3, low[1] - 3)], [3, 2.4], ROSE, clip=g, bias=0.1)
    muz = a.limb([(x - 3, y + 2), (x - 12, y + 3.4), (x - 20, y + 3)], [7.6, 6.4, 4.8], KFUR, sep=DIRT[1], full=True, bias=0.1)
    head = skull | muz
    a.limb([(x - 7, y + 10), (x - 15, y + 9), (x - 24, y + 7)], [3, 4, 3], pale[1:], clip=head, bias=0.2)
    # 두 눈을 덮은 어두운 탈
    a.limb([(x - 17, y - 1), (x - 9, y - 3.4), (x + 1, y - 3), (x + 9, y + 0.6)], [1.6, 4, 4.8, 1.6], MASK, clip=head, bias=-0.02)
    a.ell(x - 24.6, y + 0.6, 3.4, 3, [INK, HAIR[0], HAIR[1]], sep=INK, full=True)
    a.stamp(x - 26, y - 1, [(0, 0), (1, 0)], STEEL[3])
    if gape:
        for t, h, c in ((0.04, 5, WHITE), (0.3, 3.4, BRASS[3]), (0.55, 3, WHITE)):
            bx, by = x - 21 + 17 * t, y + 7.6 - t * 1.4
            a.poly([(bx - 1.6, by), (bx + 1.6, by), (bx, by + h)], c)
        if mouth == "bite":
            for t, h in ((0.06, 5), (0.34, 3), (0.6, 2.4)):
                bx, by = low[0] + 1 + 15 * t, low[1] - 2 - gape * 0.42 * t
                a.poly([(bx - 1.4, by), (bx + 1.4, by), (bx, by - h)], WHITE)
    else:
        for d in (0, 0.8):
            a.line([(x - 22, y + 6.4 + d * 0.5), (x - 12, y + 7.6 + d), (x - 3, y + 5 + d), (x + 1, y + 1 + d)], INK)
        a.poly([(x - 9, y + 7.4), (x - 5.4, y + 6.4), (x - 7, y + 10.4)], BRASS[3], sep=INK, full=True)
    # 귀
    a.ell(x + 14, y - 3, 5, 5.2, KFUR, sep=INK, full=True, bias=0.05)
    a.ell(x + 14, y - 2.4, 2.4, 2.8, [ROSE[0], ROSE[1]])
    jade(a, x + 16, y + 5.6, 2.6)
    lay_eyes(a, x - 5.4, y - 2.4, eyes)
    # 끝을 꼬아 올린 수염
    p = perk
    a.limb([(x - 20, y + 5.4), (x - 26, y + 9 - p), (x - 32, y + 8 - p * 1.6), (x - 33, y + 3 - p * 2), (x - 29.6, y + 2.4 - p * 2)], [2, 1.9, 1.4, 1, 0.6], CURL, sep=INK, full=True)
    a.limb([(x - 16, y + 5.4), (x - 11.4, y + 10.6 - p * 0.6), (x - 3, y + 14 - p), (x + 7, y + 13.4 - p * 1.6), (x + 10.4, y + 8 - p * 1.6), (x + 6, y + 6 - p * 1.4), (x + 4.4, y + 9 - p * 1.4)], [2.3, 2.5, 2, 1.4, 1, 0.8, 0.6], CURL, sep=INK, full=True)
    if hat:
        hx, hy = a.at(x + hat[0], y + hat[1])
        a.pose()
        crown(a, hx, hy, rot + hat_rot)
    a.pose()


def hung(a: Big, x: float, y: float, sway: float = 0, skip: int = 0) -> None:
    """허리끈에 주렁주렁 매단 남의 물건. (x, y)는 끈의 왼쪽 끝"""
    items: list[tuple[float, float, Callable[[float, float], None]]] = [
        (2, 10, lambda u, v: jade(a, u, v + 1)),
        (22, 11, lambda u, v: bigkey(a, u, v, sway * 3)),
        (12, 8, lambda u, v: gourd(a, u, v + 6, sway * 4)),
        (31, 7, lambda u, v: slipper(a, u + 5, v + 3, 10 + sway * 3)),
    ]
    for dx, ln, draw in items[skip:]:
        u, v = x + dx + sway, y + ln
        a.limb([(x + dx, y), (u, v)], [0.8, 0.8], RED[1:3], sep=INK, full=True)
        draw(u, v)


def necklace(a: Big, sx: float, sy: float, sway: float = 0) -> None:
    coins(a, [(sx - 12, sy - 2), (sx - 11 + sway, sy + 10), (sx - 2 + sway, sy + 17), (sx + 8 + sway * 0.6, sy + 11), (sx + 12, sy - 2)])


def scales(a: Big, x: float, y: float, tilt: float = 0) -> None:
    """들어 올린 저울. (x, y)는 손에 쥔 끈"""
    l, r = (x - 14, y + 11 + tilt), (x + 20, y + 5 - tilt)
    a.limb([(x, y), (x - 1, y + 8)], [0.8, 0.8], RED[1:3], sep=INK, full=True)
    pan(a, l, l[0], l[1] + 18)
    beam(a, l, r)
    a.line([(x + 11, y + 7 - tilt * 0.4), (x + 11, y + 14)], PAPER[2])
    weight(a, x + 11, y + 20 - tilt * 0.3, 0.86)


def king(name: str) -> Big:
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        king_tail(a, [(88, 98), (106, 101), (118, 91), (114, 75), (117, 61 + b)])
        boots(a, (58, 105), (82, 105))
        ksleeve(a, (60, 62 + b), (48, 72 + b), (33, 62 + b), (4, 14), True)
        m = robe(a, 68, 60 + b, 46, 96)
        neck(a, 67, 58 + b, 48, 38 + b)
        collar(a, 68, 60 + b, 64, 84 + b)
        necklace(a, 68, 60 + b)
        waist(a, (51, 84 + b), (87, 84 + b))
        hung(a, 53, 85 + b, b * 0.6)
        khand(a, 25, 59 + b, (160, 200, 240), 3, 4, rings=False, fr=[(34, 62 + b)])
        scales(a, 24, 62 + b, b * 1.4)
        king_head(a, 47, 34 + b, 0, E_SHUT if b else E_SLY, perk=b)
        akimbo(a, 0, b)
    elif name == "ready":
        # 몸을 낮추고 두 손을 비빈다
        king_tail(a, [(90, 98), (107, 100), (117, 90), (113, 74), (118, 60)], True)
        boots(a, (54, 105), (82, 105))
        tucked(a, 84, 84)
        ksleeve(a, (56, 72), (44, 86), (32, 80), (5, 13), True)
        robe(a, 66, 68, 44, 98)
        neck(a, 65, 66, 44, 50, 6)
        collar(a, 66, 68, 61, 88)
        necklace(a, 66, 68, -2)
        waist(a, (49, 88), (86, 88))
        hung(a, 70, 89, -1, 2)
        king_head(a, 42, 45, 5, E_GREED, perk=2)
        khand(a, 24, 80, (120, 150, 180), 6, 4.4, True, fr=[(33, 80)])
        khand(a, 26, 74, (150, 178, 206, 234), 7, 4.6, fr=[(42, 78)])
        ksleeve(a, (80, 72), (72, 90), (46, 80), (8, 15))
    elif name == "strike":
        # 온몸을 던져 저울추를 내리찍는다
        king_tail(a, [(98, 96), (110, 94), (118, 82), (113, 68), (119, 54)], True)
        boots(a, (60, 105), (104, 104))
        ksleeve(a, (80, 60), (96, 48), (108, 42), (4, 14), True)
        khand(a, 113, 36, (110, 70, 30), 6, 4.2, True, fr=[(108, 41)])
        robe(a, 66, 63, 56, 114, 2)
        neck(a, 65, 62, 48, 46, 4)
        collar(a, 66, 63, 70, 86)
        necklace(a, 66, 63, 7)
        waist(a, (55, 86), (92, 84))
        hung(a, 62, 87, 5)
        king_head(a, 47, 40, -4, E_MEAN, "laugh", perk=4)
        q = [(17, 58), (9, 64), (7, 76), (11, 88)]
        a.limb(q, [0.8] * 4, [PAPER[1], PAPER[3]], sep=INK, full=True)
        beam(a, (17, 58), (45, 74))
        khand(a, 31, 67, (150, 200, 250), 4, 4.6, fr=[(44, 72)])
        ksleeve(a, (76, 68), (66, 82), (45, 73), (8, 16))
        weight(a, 13, 98, 1.5)
    elif name == "cast":
        # 소매에서 끝도 없이 뻗은 팔로 낚아챈다
        king_tail(a, [(92, 98), (107, 101), (118, 93), (115, 78), (121, 64)])
        boots(a, (62, 105), (90, 105))
        tucked(a, 90, 82)
        robe(a, 76, 61, 52, 104)
        neck(a, 75, 60, 62, 40, 4)
        collar(a, 76, 61, 72, 85)
        necklace(a, 76, 61)
        waist(a, (59, 85), (95, 85))
        hung(a, 61, 86, 1)
        king_head(a, 61, 36, 6, E_GREED, "laugh", perk=3)
        khand(a, 13, 73, (112, 146, 180, 214, 248), 8, 5.4, fr=[(62, 72), (50, 79), (36, 68), (24, 76)])
        ksleeve(a, (88, 66), (80, 84), (62, 72), (8, 17))
    else:
        # 관이 벗겨지고 걸친 것들이 쏟아진다
        king_tail(a, [(90, 98), (104, 101), (115, 95), (118, 80), (112, 66)], True)
        boots(a, (48, 101), (86, 105))
        ksleeve(a, (62, 64), (46, 60), (34, 48), (-3, 15), True)
        khand(a, 29, 42, (90, 130, 170), 6, 4.2, True, fr=[(34, 48)])
        robe(a, 78, 64, 50, 102)
        neck(a, 77, 62, 68, 42, 5)
        collar(a, 78, 64, 73, 87)
        necklace(a, 78, 64, 6)
        waist(a, (59, 87), (96, 86))
        hung(a, 62, 88, -4, 2)
        king_head(a, 67, 38, 14, E_OUCH, "yelp", (2, -13), 14, 3)
        khand(a, 113, 50, (30, 70, 110), 6, fr=[(106, 58)])
        ksleeve(a, (90, 68), (100, 74), (106, 60), (8, 13))
    a = finish(a, GROUND)
    flourish(a, name)
    return a


def akimbo(a: Big, dx: float, dy: float) -> None:
    """허리에 얹은 가까운 팔"""
    khand(a, 84 + dx, 83 + dy, (188, 214, 240), 5, fr=[(92 + dx, 82 + dy)])
    ksleeve(a, (82 + dx, 64 + dy), (102 + dx, 72 + dy), (92 + dx, 80 + dy), (7, 13), r=8.6)
    ticket(a, 106 + dx, 82 + dy, -8)


def streaks(a: Big, lines: Sequence[Sequence[Pt]], c: str = IV[3], w: float = 0.8) -> None:
    for q in lines:
        a.limb(q, [w] * len(q), [c], clip=~a._alpha())


def flourish(a: Big, name: str) -> None:
    """외곽선을 두른 뒤에 얹는 움직임과 튀는 물건"""
    if name == "ready":
        streaks(a, [[(9, 66), (12, 70)], [(17, 60), (18, 65)], [(7, 86), (11, 87)]])
        twinkle(a, (1, 70))
    elif name == "strike":
        streaks(a, [[(30, 88), (24, 84)], [(2, 86), (3, 78)], [(28, 100), (34, 99)]], BRASS[3])
        puff(a, [(27, 107, 4), (34, 108, 2.6), (4.4, 107.4, 2.4)], GROUND)
    elif name == "cast":
        streaks(a, [[(30, 60), (44, 63)], [(28, 86), (40, 90)], [(20, 92), (30, 95)], [(24, 52), (32, 54)]])
    elif name == "hurt":
        for x, y in ((22, 70), (12, 84), (118, 34)):
            over(a, lambda b: (b.ell(x, y, 3.6, 3.6, GOLD[1:], bias=0.05), b.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)))
        over(a, lambda b: jade(b, 34, 84))
        over(a, lambda b: slipper(b, 18, 100, -24))
        over(a, lambda b: ticket(b, 100, 26, 24))
        twinkle(a, (42, 14), (24, 24))


# ---------------------------------------------------------------- 두루마리를 품은 모습
def keeper(name: str) -> Big:
    a = Big(FW, FH)
    b = 1 if name == "breathe" else 0
    if name in ("idle", "breathe"):
        king_tail(a, [(88, 98), (106, 101), (118, 91), (114, 75), (117, 61 + b)])
        boots(a, (58, 105), (82, 105))
        tucked(a, 86, 84 + b)
        ksleeve(a, (58, 64 + b), (42, 76 + b), (50, 84 + b), (-9, 10), True)
        robe(a, 68, 61 + b, 46, 96)
        neck(a, 67, 59 + b, 50, 42 + b)
        collar(a, 68, 61 + b, 64, 85 + b)
        waist(a, (51, 87 + b), (87, 87 + b))
        hung(a, 53, 88 + b, b * 0.6, 1)
        khand(a, 48, 86 + b, (150, 185, 220), 5, far=True, fr=[(52, 85 + b)])
        scroll(a, (43, 83 + b), (70, 57 + b))
        king_head(a, 48, 38 + b, 4 if b else 8, E_SHUT if b else E_GREED, perk=1 + b)
        khand(a, 57, 73 + b, (120, 150, 180), 6, fr=[(68, 77 + b)])
        ksleeve(a, (83, 65 + b), (92, 82 + b), (68, 78 + b), (7, 15))
    elif name == "strike":
        # 두루마리는 등 뒤로 빼고 긴 목으로 덤벼 문다
        king_tail(a, [(98, 97), (110, 99), (118, 90), (114, 76), (119, 64)], True)
        boots(a, (58, 105), (100, 105))
        ksleeve(a, (84, 62), (98, 56), (106, 48), (3, 14), True)
        scroll(a, (96, 24), (118, 48))
        khand(a, 107, 41, (150, 200, 100), 5, 4.4, True, fr=[(106, 48)])
        robe(a, 74, 66, 56, 112, 2)
        m = a.limb([(74, 70), (66, 54), (54, 48), (44, 54)], [10, 8.6, 8, 8], KFUR, sep=INK, full=True, bias=0.04)
        hairs(a, m, KFUR, 8, (1, 3), 6)
        collar(a, 74, 66, 72, 88)
        necklace(a, 74, 68, 4)
        waist(a, (59, 88), (94, 87))
        hung(a, 64, 89, 5, 1)
        king_head(a, 38, 58, -6, E_MEAN, "bite", perk=4)
        khand(a, 42, 88, (150, 185, 220), 8, 4.8, fr=[(54, 86)])
        ksleeve(a, (84, 72), (76, 90), (56, 85), (7, 13))
    elif name == "cast":
        # 두루마리를 활짝 펼쳐 든다
        king_tail(a, [(92, 98), (107, 101), (118, 91), (114, 75), (119, 61)])
        boots(a, (62, 105), (88, 105))
        tucked(a, 90, 84)
        robe(a, 74, 60, 52, 102)
        neck(a, 73, 58, 62, 36, 4)
        collar(a, 74, 60, 70, 84)
        waist(a, (57, 86), (93, 86))
        hung(a, 77, 87, 0, 1)
        king_head(a, 62, 33, 4, E_GREED, "laugh", perk=3)
        ksleeve(a, (60, 62), (44, 62), (28, 58), (6, 15), True)
        a.limb([(30, 60), (14, 58)], [3.6, 3.4], KFUR_FAR, sep=INK, full=True)
        unrolled(a, 11, 57, 72, 92)
        khand(a, 12, 58, (130, 170, 210), 4, 4.6, rings=False)
        khand(a, 72, 60, (120, 160, 200), 5, 4.6, fr=[(80, 66)])
        ksleeve(a, (86, 62), (98, 78), (80, 68), (9, 15))
    else:
        # 두루마리를 놓칠세라 허둥지둥 받아 든다
        king_tail(a, [(90, 98), (104, 101), (115, 95), (118, 80), (112, 66)], True)
        boots(a, (48, 101), (86, 105))
        tucked(a, 92, 84)
        ksleeve(a, (62, 66), (48, 68), (36, 60), (0, 15), True)
        khand(a, 30, 56, (70, 100, 130, 160), 6, 4.2, True, fr=[(36, 60)])
        robe(a, 78, 64, 50, 102)
        neck(a, 77, 62, 72, 42, 5)
        collar(a, 78, 64, 73, 87)
        necklace(a, 78, 64, 4)
        waist(a, (59, 88), (96, 87))
        hung(a, 62, 89, -3, 1)
        king_head(a, 73, 37, 12, E_OUCH, "yelp", (2, -11), 10, 3)
        khand(a, 55, 72, (90, 120, 150, 180), 6, 4.6, fr=[(66, 76)])
        ksleeve(a, (90, 68), (92, 86), (66, 76), (7, 14))
    a = finish(a, GROUND)
    if name in ("idle", "breathe"):
        glow(a, 56, 71 + b, ((168, 26, 34), (192, 24, 31), (216, 26, 33), (240, 26, 31)) if b else ((156, 28, 35), (180, 25, 33), (204, 25, 33), (228, 26, 33)))
        twinkle(a, (26, 84 - b * 3))
    elif name == "strike":
        glow(a, 107, 36, ((60, 20, 27), (24, 16, 20), (100, 22, 28), (140, 24, 31)))
        streaks(a, [[(6, 34), (4, 44)], [(24, 100), (34, 98)], [(20, 92), (28, 91)], [(66, 30), (78, 34)], [(70, 22), (80, 26)]])
    elif name == "cast":
        glow(a, 40, 74, ((158, 38, 41), (202, 38, 41), (240, 24, 33), (270, 21, 32), (300, 24, 33)))
        twinkle(a, (22, 40), (34, 98), (2, 46))
    else:
        over(a, lambda c: scroll(c, (18, 34), (42, 20)))
        glow(a, 30, 27, ((60, 14, 20), (140, 14, 20), (200, 18, 24), (240, 14, 19), (320, 14, 19)))
        for x, y in ((14, 78), (24, 92)):
            over(a, lambda c: (c.ell(x, y, 3.6, 3.6, GOLD[1:], bias=0.05), c.stamp(x, y, [(0, 0), (1, 0), (0, 1), (1, 1)], INK)))
    return a


def unrolled(a: Big, x0: float, y0: float, x1: float, y1: float) -> None:
    """펼친 두루마리. 빛 속에 글줄이 떠 있다"""
    m = a.poly([(x0, y0 + 3), (x1, y0 + 3), (x1, y1 - 3), (x0, y1 - 3)], FIRE[4], sep=INK, full=True)
    paint(a, m & ((a.yy < y0 + 7) | (a.yy > y1 - 7)), FIRE[3])
    u = (a.xx - (x0 + x1) / 2) / (x1 - x0) * 2
    v = (a.yy - (y0 + y1) / 2) / (y1 - y0) * 2
    paint(a, m & (np.hypot(u, v * 1.2) < 0.72), WHITE)
    rng = np.random.default_rng(9)
    for i, x in enumerate(range(int(x1) - 11, int(x0) + 14, -7)):
        for y in range(int(y0) + 9, int(y1) - 10 - (i % 3) * 4, 5):
            k = int(rng.integers(0, 4))
            a.stamp(x, y, [[(0, 0), (1, 0), (2, 0), (1, 1), (0, 2), (2, 2)], [(0, 0), (2, 0), (0, 1), (1, 1), (2, 2)], [(1, 0), (0, 1), (1, 1), (2, 1), (1, 2)], [(0, 0), (1, 0), (0, 1), (2, 1), (1, 2), (2, 2)]][k], LACQ[2])
    a.stamp(x0 + 10, y1 - 14, [(i, j) for i in range(5) for j in range(5)], RED[2])
    a.stamp(x0 + 10, y1 - 14, [(1, 1), (3, 1), (2, 2), (1, 3), (3, 3)], FIRE[4])
    for x in (x0, x1):
        a.limb([(x, y0 - 3), (x, y1 + 3)], [1.6, 1.6], LACQ[1:4], sep=INK, full=True)
        a.limb([(x, y0 + 2), (x, y1 - 2)], [3.4, 3.4], SHINE, sep=INK, full=True, bias=0.05)
        for y in (y0 - 4, y1 + 4):
            a.ell(x, y, 2.4, 2.2, GOLD[1:], sep=INK, full=True)


def glow(a: Big, cx: float, cy: float, items: Sequence[tuple[float, float, float]]) -> None:
    """두루마리에서 뻗는 빛살. (각도, 안쪽, 바깥쪽)"""
    free = ~a._alpha()
    for deg, r0, r1 in items:
        a.limb([polar((cx, cy), deg, r0), polar((cx, cy), deg, r1)], [1.4, 0.6], [BRASS[3], FIRE[4]], clip=free)


COLS = (("idle", "breathe", "ready", "strike", "cast", "hurt"), ("idle", "breathe", "strike", "cast", "hurt"))


# ---------------------------------------------------------------- 노리개
def charm() -> Cv:
    """빚 문서. 접은 종이에 붉은 도장이 찍히고 붉은 매듭이 달렸다. 24x24"""
    a = Big(24, 24)
    for q in ([(12, 4), (9.4, 2.4), (11, 1.4), (12.4, 3.6)], [(12, 4), (15, 2.6), (13.8, 1.2), (12, 3.6)]):
        a.limb(q, [0.7] * 4, [RED[2], RED[3]], sep=INK, full=True)
    # 뒤로 접혀 넘어간 한 겹
    a.poly([(15, 5), (20, 7), (19.4, 20), (14, 21)], PAPER[1], sep=INK, full=True)
    a.line([(18, 8), (17.6, 19)], PAPER[0])
    m = a.poly([(3, 4), (15, 4), (15, 21), (3, 21)], PAPER[3], sep=INK, full=True)
    a.line([(3, 4), (15, 4)], WHITE, m)
    a.line([(15, 5), (15, 21)], PAPER[1], m)
    a.line([(3, 21), (15, 21)], PAPER[1], m)
    a.line([(3, 11), (15, 11)], PAPER[2], m)
    for x, y in ((12, 7), (12, 12), (12, 16), (8, 7)):
        a.stamp(x, y, [(0, 0), (1, 0), (2, 0), (1, 1), (0, 2), (2, 2)], HAIR[1])
    s = [(i, j) for i in range(6) for j in range(6)]
    a.stamp(5, 13, s, RED[2])
    a.stamp(5, 13, [(1, 1), (3, 1), (4, 1), (1, 2), (3, 3), (4, 3), (1, 4), (2, 4), (4, 4)], PAPER[3])
    return a.outline().cv


# ---------------------------------------------------------------- 저장
def show(out: Path, mobs: Image.Image, king: Image.Image) -> None:
    """풀밭과 굴 바탕에 4배와 1배로 모아 본다"""
    half = Image.new("RGBA", (FW * 3, FH * 4), (0, 0, 0, 0))
    for r in range(2):
        for h in range(2):
            half.alpha_composite(king.crop((h * FW * 3, r * FH, (h + 1) * FW * 3, (r + 1) * FH)), (0, (r * 2 + h) * FH))
    one = Image.new("RGBA", (mobs.width + 32 + half.width, half.height), (0, 0, 0, 0))
    one.alpha_composite(mobs, (0, 0))
    one.alpha_composite(charm().im, (mobs.width + 4, 4))
    one.alpha_composite(half, (mobs.width + 32, 0))
    for name, bg in (("field", "#606c3c"), ("cave", "#30281f")):
        preview(one, out / f"badgerden_{name}.png", 4, bg)
        preview(one, out / f"badgerden_{name}_1x.png", 1, bg)
    preview(charm().im, out / "charm.png", 12, "#30281f")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 2, "#ccc4b4")


def main() -> None:
    small = sheet(mob_rows(), 48, 48)
    kings = [[king(n) for n in COLS[0]], [keeper(n) for n in COLS[1]]]
    for i, row in enumerate(kings):
        check_king(f"weaselking {i}줄", row)
    big = sheet([[a.cv for a in row] for row in kings], FW, FH)
    assert not off_palette(big), off_palette(big)
    assert not off_palette(charm().im), off_palette(charm().im)
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())

    save(small, "mobs_badgerden.png", {"fw": 48, "fh": 48, "rows": list(MOBS)})
    save(big, "boss_weaselking.png", {
        "fw": FW, "fh": FH, "ox": OX, "oy": GROUND + 1, "tall": GROUND + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })
    if "--preview" in sys.argv:
        show(Path(sys.argv[sys.argv.index("--preview") + 1]), small, big)


if __name__ == "__main__":
    main()
