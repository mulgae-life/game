"""곁 사냥터 "떡고개 마루": 호랑나비, 가래떡, 동아줄, 모범생과 왕 떡 찾는 호랑이, 어둠 속 호랑이 눈 아이콘.

실행: python3 tools/art/den_ricepass.py [--preview 폴더]
결과: public/assets/mobs_ricepass.png(48x48, 다섯 칸씩 여섯 줄. 셋째 줄은 늘어난 가래떡, 다섯째 줄은 썩은 동아줄)
      public/assets/boss_tolltiger.png(176x160, 세 줄. 손을 내민 여섯 칸, 떡을 먹은 여섯 칸, 주저앉은 세 칸)
몹의 칸은 서기, 숨쉬기, 준비, 공격, 맞음. 모두 왼쪽을 본다. charm()은 기운의 아이콘 24x24를 돌려준다.
"""
from __future__ import annotations

import math
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Callable, Sequence

import numpy as np
from PIL import Image

from boss_kit import Big, finish, plug, polar
from den_tigeryard import Quick
from den_yarnyard import blob, drop, look, over, part, slab, star, streak
from mob_kit import WHITE, Pt, Ramp, paint, spline
from pix import INK, PAL, Cv, off_palette, preview, rgba, save, sheet
from tiger_clocktiger import Rig

P = PAL
IV, HAIR, DIRT, PAPER, LACQ, FOX = P["ivory"], P["hair"], P["dirt"], P["paper"], P["lacquer"], P["fox"]
RED, ROSE, BRASS, BLUE, HEAL = P["red"], P["rose"], P["brass"], P["blue"], P["heal"]
STEEL, NIGHT, FIRE, LEAF, ROCK = P["steel"], P["night"], P["fire"], P["leaf"], P["rock"]

FW = FH = 48
FOOT = 45  # 몹의 발바닥 외곽선이 놓이는 줄

LG = {
    "k": INK, "w": WHITE, "i": IV[2], "I": IV[3], "g": IV[1], "r": RED[2], "d": RED[0], "t": ROSE[2], "T": ROSE[1],
    "b": BLUE[4], "B": BLUE[3], "y": BRASS[3], "Y": BRASS[2], "n": LACQ[2], "a": FOX[1], "o": FOX[2], "O": FOX[3],
    "s": PAPER[2], "S": PAPER[1], "h": HAIR[2],
}
SAEK = [RED[2], BLUE[3], BRASS[3], HEAL[1], WHITE]
SAEK_DIM = [RED[1], BLUE[2], BRASS[1], HEAL[0], IV[2]]

Joint = tuple[float, float, float]


def grow(m: np.ndarray) -> np.ndarray:
    p = np.pad(m, 1)
    return (p | np.roll(p, 1, 0) | np.roll(p, -1, 0) | np.roll(p, 1, 1) | np.roll(p, -1, 1))[1:-1, 1:-1]


def specks(a: Big, pts: Sequence[tuple[int, int]], c: str) -> None:
    """외곽선 없이 날리는 가루. 그림 위에는 앉지 않는다"""
    solid = a._alpha()
    for x, y in pts:
        if 0 < x < a.w - 1 and 0 < y < a.h - 1 and not solid[y, x]:
            a.cv.px(x, y, c)


# ================================================================ 호랑나비
GOLD = [FOX[1], BRASS[2], BRASS[3], FIRE[4]]
GOLD_FAR = [LACQ[2], FOX[1], BRASS[2], BRASS[3]]
FUZZ = [IV[1], IV[2], IV[3], WHITE]
BFACE = {
    # 이마를 잔뜩 찡그렸지만 눈이 동그래서 무섭지 않다
    "scowl": ["kk......kk", ".kkk..kkk.", "wwkkw.wkkw", "wwkkw.wkkw", ".www...ww."],
    "blink": ["kkk....kkk", "..........", "OOOO..OOOO", "kOOk..kOOk", ".kk....kk."],
    "glare": ["kkk....kkk", ".kkkk.kkkk", "wwkkk.wkkk", ".wkkw..kkw"],
    "roar": ["kkk....kkk", "wkkkk.kkkk", "wwkkw.wkkw", ".www...ww."],
    "dizzy": [".kkk..kkk.", "kwkwkkwkwk", "kkwwkkkwwk", "kwkwkkwkwk", ".kkk..kkk."],
}


def wing(a: Rig, root: Pt, rot: float, kx: float, ky: float, far: bool) -> None:
    """앞날개와 꼬리 달린 뒷날개. kx가 음수면 왼쪽 날개다"""
    ramp = GOLD_FAR if far else GOLD
    t = math.radians(rot) * (1 if kx > 0 else -1)
    c, s = math.cos(t), math.sin(t)

    def h(p: Pt, k: float = 1) -> Pt:
        x, y = p[0] * kx * k, p[1] * ky * k
        return root[0] + x * c - y * s, root[1] + x * s + y * c

    hind = [(0, 1), (9, -1), (16, 2), (18, 7), (15, 11), (18, 17), (16, 20), (13, 17), (11, 12), (5, 10), (1, 6)]
    fore = [(0, 0), (5, -8), (12, -15), (20, -18), (23, -16), (22, -9), (18, -2), (11, 3), (2, 3)]
    for q, inner, lines in (
        (hind, [(0, 0), (9, -1), (15, 2), (16, 7), (13, 10), (10, 11), (5, 9), (1, 6)], (((5, -1), (7, 3), (7, 6)), ((11, -1), (11.6, 2), (11, 5)))),
        (fore, [(0, -1), (5, -8), (12, -15), (19, -17), (20.4, -14), (19, -8), (15.6, -2), (10, 2), (2, 3)], (((5, -9), (6.4, -4), (6, 1)), ((10.4, -14.6), (11.4, -8), (10, -1)), ((15.6, -18), (15.8, -11), (14, -5)))),
    ):
        m = slab(a, [h(p) for p in q], ramp, 5, False, 0.12)
        edge = m & ~a.shape([h(p) for p in inner], False)
        paint(a, edge, HAIR[0])
        for ln in lines:
            paint(a, a.wedge([h(p) for p in ln], 1.3, 0.6) & m, HAIR[0])
        if q is hind:
            # 뒷날개의 푸른 점과 붉은 점, 꼬리에 남은 노란 빛
            a.px([h((14.6, 8)), h((12, 9.6))], BLUE[4] if not far else BLUE[3])
            a.px([h((8.6, 8.4)), h((7.6, 8.4))], RED[2])
            # 꼬리 가운데를 노랗게 남겨야 어두운 굴에서 꼬리가 사라지지 않는다
            paint(a, a.wedge([h((14, 13)), h((15, 15)), h((16.4, 18))], 0.5, 0.8) & m, ramp[2])
        else:
            for p in ((21, -13.4), (20.2, -8.6), (17.4, -3.4)):
                a.px([h(p)], ramp[3])


def bfly_head(a: Rig, x: float, y: float, mood: str, rot: float = 0, back: float = 0) -> None:
    a.push(rot, (x, y))
    for u, v, s in ((-1.6, -5, -1), (1.6, -5, 1)):
        a.limb([(x + u, y + v), (x + u + s * 0.8 + back, y + v - 5), (x + u + s * 3 + back * 2, y + v - 7.4)], [0.7, 0.6, 0.6], [HAIR[0]], sep=INK)
        blob(a, x + u + s * 3.4 + back * 2, y + v - 7.6, 1.3, 1.3, [FOX[2], BRASS[3]], bias=0.2)
    # 범이라고 우기려고 만들어 붙인 동그란 귀
    for s in (-1, 1):
        blob(a, x + s * 6, y - 5.4, 2.7, 2.7, [FOX[0], FOX[1], FOX[2]], bias=0.05)
        a.px([(x + s * 6, y - 5.4), (x + s * 6, y - 4.6), (x + s * 5.2, y - 5)], ROSE[2])
    m = blob(a, x, y, 7.4, 6.4, [FOX[1], FOX[2], FOX[3], FIRE[4]], bias=0.06)
    # 이마의 줄 셋. 범 흉내다
    for u in (-3, 0, 3):
        a.line([(x + u, y - 7), (x + u * 0.8, y - 5)], INK, m)
    a.pop()
    look(a, x - 1, y - 0.6, BFACE[mood], LG)
    a.push(rot, (x, y))
    # 먹으로 그려 넣은 수염
    if mood != "dizzy":
        for s in (-1, 1):
            a.px([(x + s * 6 - 0.6, y + 2), (x + s * 5 - 0.6, y + 2), (x + s * 5 - 0.6, y + 4), (x + s * 4 - 0.6, y + 4)], INK)
    if mood == "roar":
        a.ell(x - 1, y + 4, 2.8, 2, [RED[0]], sep=INK, full=True)
        a.px([(x - 3, y + 3), (x + 1, y + 3)], WHITE)
        a.px([(x - 1, y + 5)], ROSE[2])
    elif mood == "dizzy":
        a.px([(x - 2, y + 4), (x - 1, y + 3), (x, y + 4), (x + 1, y + 3)], INK)
    else:
        a.line([(x - 3, y + 4), (x - 1, y + 3.4), (x + 1, y + 4)], INK)
        a.px([(x - 2, y + 5)], WHITE)
    a.pop()


def muff(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """복슬복슬한 털목도리"""
    a.push(rot, (x, y))
    for u, v, r in ((-6, 0, 3), (6, 0, 3), (-3, 1.6, 3.2), (3, 1.6, 3.2), (0, 2.2, 3.2)):
        blob(a, x + u, y + v, r, r * 0.86, FUZZ, bias=0.1, sep=IV[0])
    a.pop()


def swallowtail(f: int) -> Big:
    a = Rig(FW, FH)

    def tummy(pts: Sequence[Pt]) -> None:
        """통통하고 줄무늬가 진 배"""
        m = part(a, pts, [4.6, 5, 3.6, 1.4], GOLD, 0.05)
        s = spline([a.at(*p) for p in pts], 20)
        t = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]).argmin(-1) / (len(s) - 1)
        paint(a, m & (t > 0.18) & ((t * 5.4) % 1 < 0.42), HAIR[0])

    def mitt(x: float, y: float, x0: float, y0: float) -> None:
        a.limb([(x0, y0), ((x0 + x) / 2 - 0.6, (y0 + y) / 2 + 1), (x, y)], [1, 1, 1], [HAIR[1]], sep=INK, full=True)
        blob(a, x, y, 2.2, 2.1, [FOX[2], FOX[3]], bias=0.1)

    if f in (0, 1):
        b = f
        y = 20 + b * 1.4
        wing(a, (19, y - 1), 26 * b, -0.82, 0.92, True)
        wing(a, (25, y - 1), 26 * b, 0.94, 0.98, False)
        tummy([(22, y + 5), (23.6, y + 9), (24, y + 13), (21.4, y + 15.4)])
        mitt(13.6, y + 7 - b * 1.6, 19, y + 7)
        mitt(28.4, y + 8 - b * 1.6, 25, y + 7)
        muff(a, 21.4, y + 4.4)
        bfly_head(a, 20.4, y - 2, "blink" if b else "scowl")
    elif f == 2:
        # 날개를 등 뒤로 모아 접었다
        wing(a, (25, 22), -34, 0.5, 0.94, True)
        wing(a, (27, 23), -16, 0.62, 1.0, False)
        tummy([(24, 26), (27, 29.6), (29, 33), (26.6, 35.6)])
        mitt(16, 27, 21, 28)
        mitt(21, 31, 25, 29)
        muff(a, 22.4, 25.4, -8)
        # 더듬이는 날개와 겹치지 않게 앞으로 눕힌다
        bfly_head(a, 19.6, 19.6, "glare", -10, -2)
    elif f == 3:
        wing(a, (18, 19), 12, -0.8, 1.02, True)
        wing(a, (23, 19), 4, 1.0, 1.06, False)
        tummy([(21, 24), (25, 27), (29, 29), (31.6, 27.4)])
        mitt(6, 26, 15, 25)
        mitt(11.6, 31, 19, 26)
        muff(a, 19.4, 24.4, 8)
        bfly_head(a, 17.4, 18.6, "roar", -8, 0)
    else:
        # 뒤로 밀려나며 날개가 앞으로 쏠렸다
        a.push(20, (27, 22))
        wing(a, (24, 19), 34, -0.72, 0.8, True)
        wing(a, (30, 20), -34, 0.66, 0.84, False)
        tummy([(27, 26), (24, 30), (19, 32.6), (15.6, 30)])
        mitt(16, 24, 23, 27)
        mitt(35, 30, 30, 27)
        muff(a, 27, 25)
        a.pop()
        bfly_head(a, 28.6, 18.6, "dizzy", 18, -3)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 1:
        streak(b2, [[(3, 8), (6, 6)], [(41, 6), (44, 8)]])
    elif f == 2:
        streak(b2, [[(5, 11), (2, 9)], [(8, 18), (4, 17)], [(9, 25), (5, 26)]])
    elif f == 3:
        specks(b2, [(3, 33), (6, 36), (10, 38), (2, 38), (8, 42), (14, 40), (4, 42), (13, 36)], BRASS[3])
        specks(b2, [(5, 34), (8, 39), (3, 36), (11, 41), (6, 40), (16, 37), (1, 35)], INK)
    elif f == 4:
        streak(b2, [[(1, 14), (7, 15)], [(2, 21), (6, 21)], [(1, 28), (7, 27)]])
        star(b2, 13, 5)
        star(b2, 42, 8)
    return b2


# ================================================================ 가래떡
DOUGH = [IV[1], IV[2], IV[3], WHITE]
GIM = [NIGHT[0], LEAF[0], LEAF[1]]
RFACE = {
    "sleepy": ["kkkk...kkkk", ".kk.....kk.", "...........", "t...kk....t", "....kk....."],
    "nap": ["...........", "k..k...k..k", ".kk.....kk.", "t.........t", "....kkk....", "....kdk....", "....kkk...."],
    "strain": ["k..........k", ".kk......kk.", "kkk......kkk", ".....kk.....", "tt..kwwk..tt", "tt..kkkk..tt"],
    "whip": ["kk.....kk", ".kkk.kkk.", ".wk...wk.", ".kk...kk.", "...kkk...", "..kdddk..", "...ktk..."],
    "flat": ["kk......kk", "..kk..kk..", "..kk..kk..", "kk......kk", "...kkkk...", "..kdttdk..", "...kkkk..."],
    # 번쩍 뜬 눈
    # 흰 몸에 둥근 테를 두르면 안경으로 보인다. 까만 눈알에 빛을 찍고 사이를 띄운다
    "awake": [".kk.....kk.", "k.........k", ".kkk...kkk.", ".wkk...wkk.", ".kkk...kkk.", ".kkk...kkk.", "tt..kkk..tt", "....kdk...."],
    "blink": [".kk.....kk.", "k.........k", "...........", "...........", "kkkk...kkkk", "...........", "tt..kkk..tt", "....kdk...."],
    "aim": ["kk.......kk", ".kkk...kkk.", "..kkk.kkk..", ".wkk...kkw.", ".kkk...kkk.", "tt.......tt", "...kkkkk..."],
    "yell": ["kk......kk", "wkkk..kkkw", "wwkk..kkww", "...kkkk...", "t.kddddk.t", "t.kdttdk.t", "...kkkk..."],
    "swirl": ["k.k.....k.k", ".k.......k.", "k.k.....k.k", "tt..kkk..tt", "...kdddk...", "....ttt...."],
}


def flour(a: Rig, m: np.ndarray, pts: Sequence[Pt]) -> None:
    """묻은 떡가루. 흰 점 아래에 그늘을 한 점 붙여야 흰 몸에서도 보인다"""
    for x, y in pts:
        i, j = a.ip(x, y)
        for u, v, c in ((0, 0, WHITE), (1, 0, WHITE), (0, 1, IV[2]), (1, 1, IV[1])):
            if 0 <= j + v < a.h and 0 <= i + u < a.w and m[j + v, i + u]:
                a.cv.px(i + u, j + v, c)


def mat(a: Rig, m: np.ndarray, p: Pt, w: float, h: float, rot: float = 0, flap: float = 0) -> None:
    """허리에 두른 김발. 대살 끝이 들쭉날쭉하고 엮은 실은 대살을 하나 걸러 넘는다"""
    a.push(rot, p)
    ox, oy = a.at(*p)
    u = (a.xx - ox) * math.cos(a.ang) + (a.yy - oy) * math.sin(a.ang)
    v = -(a.xx - ox) * math.sin(a.ang) + (a.yy - oy) * math.cos(a.ang)
    a.pop()
    n = np.floor((u + 60) / 2).astype(int)
    # 여민 끝자락은 몸에서 떨어져 바깥으로 들린다
    lift = np.where(u > w - 1, (u - w + 1) * 0.5, 0)
    q = (np.abs(u - flap / 2) <= w + flap / 2) & (v >= -h - n % 2 * 0.9 + lift) & (v <= h + (n + 1) % 2 * 0.9 + lift)
    paint(a, grow(q) & ~q, INK)
    first = np.floor((u + 60) % 2) == 0
    lum = np.where(u < -w * 0.3, 1, np.where(u < w * 0.45, 0, -1))
    a._put(q, np.clip(np.where(first, 3, 2) + lum, 0, 4), [LEAF[2], LEAF[3], LEAF[4], PAPER[3], FIRE[4]])
    for g, k in ((-h * 0.5, 0), (h * 0.55, 1)):
        paint(a, q & (np.floor(v - g + 0.5) == 0) & (n % 2 == k), RED[1])


def laver(a: Rig, m: np.ndarray, p: Pt, q: Pt, tail: Sequence[Pt] = ()) -> None:
    """목에 두른 김 한 줄. 이마에 두르면 요리사 모자로 보인다. p, q는 띠의 가운데 선이다"""
    if tail:
        part(a, tail, [1.4] * len(tail), GIM, 0.1)
    n = math.hypot(q[0] - p[0], q[1] - p[1])
    ux, uy = -(q[1] - p[1]) / n * 1.7, (q[0] - p[0]) / n * 1.7
    b = a.shape([(p[0] - ux, p[1] - uy), (q[0] - ux, q[1] - uy), (q[0] + ux, q[1] + uy), (p[0] + ux, p[1] + uy)], False) & m
    paint(a, b, LEAF[0])
    lit = b & (np.abs((a.xx - p[0]) * ux + (a.yy - p[1]) * uy + 0.8) < 1)
    paint(a, lit & (np.hypot(a.xx - p[0], a.yy - p[1]) < n * 0.6), LEAF[2])


def steam(b: Big, x: int, y: int, k: int) -> None:
    """갓 뽑은 떡에서 오르는 김"""
    s = 1 if k % 2 else -1
    streak(b, [[(x, y), (x + s, y - 1), (x + s, y - 3), (x, y - 4), (x - s, y - 5), (x - s, y - 6)]])


def dough_arm(a: Rig, pts: Sequence[Pt], r: float = 2.3) -> None:
    part(a, pts, [r * 0.9] * (len(pts) - 1) + [r], DOUGH, 0.1)


def cut_end(a: Rig, x: float, y: float, rx: float = 7.4, rot: float = -12) -> None:
    """칼로 썬 자리. 떡국떡처럼 뽀얀 타원이 보여야 유령이나 초로 읽히지 않는다"""
    a.ell(x, y, rx, 3.2, [IV[2]], rot=rot)
    a.ell(x - 0.3, y - 0.4, rx - 1, 2.3, [WHITE], rot=rot)


def nubs(a: Rig, x: float, w: float) -> None:
    """눌려서 옆으로 삐져나온 밑동"""
    for s in (-1, 1):
        blob(a, x + s * w - 0.6, 43, 3.4, 2.6, DOUGH, bias=0.0)


def ricelog(f: int) -> Big:
    a = Rig(FW, FH)
    if f in (0, 1):
        b = f
        body = [(24.6, 39), (22.4 - b, 31 + b), (23 + b, 22 + b * 2), (25 + b * 3, 14.6 + b * 2.6)]
        hx, hy = body[-1]
        dough_arm(a, [(30, 26 + b * 2), (34, 29 + b * 2), (36 + b, 32 + b * 3)])
        # 위 끝은 칼로 썬 듯 비스듬히 납작하고 모서리만 둥글다
        flat = a.yy > hy - 6 - (a.xx - hx) * 0.2 + ((a.xx - hx) / 8) ** 2 * 1.6
        m = a.limb(body, [8.4, 8.4, 8.4, 8.6], DOUGH, sep=INK, full=True, bias=0.02, clip=flat)
        cut_end(a, hx + 0.2, hy - 5.2)
        laver(a, m, (12 + b, 26.4 + b * 2), (34 + b, 25 + b * 2), [(31 + b, 25.6 + b * 2), (35 + b, 24 + b * 3), (37 + b, 20.6 + b * 7)])
        mat(a, m, (23, 35.6 + b * 0.6), 8.2, 4, 0, 3)
        dough_arm(a, [(16.6, 26.6 + b * 2), (12.4, 29 + b * 2), (9.6 - b, 32 + b * 2)])
        flour(a, m, [(18, 30 + b), (hx + 5, hy + 5), (hx - 7, hy)])
        look(a, hx - 2, hy + 4.4, RFACE["nap" if b else "sleepy"], LG)
    elif f == 2:
        # 빨래를 짜듯 몸을 비튼다
        m = a.limb([(24, 39), (27, 31), (23, 24), (28, 16)], [8.4, 6.4, 7.4, 8.4], DOUGH, sep=INK, full=True, bias=0.02, clip=a.yy > 9.6 - (a.xx - 28) * 0.1 + ((a.xx - 28) / 8) ** 2 * 1.6)
        cut_end(a, 28.4, 10.6, 7.2, -6)
        for q in (((20, 28), (27, 26), (33, 28)), ((19, 32), (26, 30.6), (34, 32.4)), ((18, 24), (23, 22.4), (30, 23))):
            a.tone(a.wedge(q, 0.7, 0.6) & m, DOUGH, -1)
        laver(a, m, (14, 28), (36, 24.6), [(30, 26), (35, 27.4), (38, 30)])
        mat(a, m, (24.6, 36.6), 8.2, 3.6, 6, 3)
        dough_arm(a, [(30, 24), (36, 23), (38, 18.6)])
        dough_arm(a, [(17, 25), (13, 29), (17, 31)])
        flour(a, m, [(31, 26)])
        look(a, 27, 18.6, RFACE["strain"], LG)
    elif f == 3:
        # 고무줄처럼 휘어 이마로 친다
        m = part(a, [(35, 39), (37.6, 28), (31, 17), (19, 15.6), (11, 22)], [8, 6.6, 5.8, 6.8, 7.8], DOUGH, 0.02)
        paint(a, a.shape([(12, 12.6), (15, 11), (20.4, 23), (18, 25)], False) & m, LEAF[0])
        mat(a, m, (35, 36.4), 7.8, 3.6, -4, 2)
        dough_arm(a, [(26, 22), (24, 28), (19, 30)])
        dough_arm(a, [(23, 11), (22, 6), (17, 4)])
        flour(a, m, [(33, 14), (26, 11.4), (39, 26)])
        look(a, 9.8, 23, RFACE["whip"], LG)
    else:
        # 위에서 눌려 넓적하다
        nubs(a, 24, 9)
        m = slab(a, [(9, 43), (5, 38), (6, 33), (13, 30.6), (18, 27), (25, 25.6), (31, 27.6), (36, 31), (42.4, 33), (43, 39), (39, 43)], DOUGH, 8, True, 0.05)
        dough_arm(a, [(8, 34), (4.6, 29), (6, 23)])
        dough_arm(a, [(40, 34), (43.4, 29), (42, 23)])
        flour(a, m, [(10, 35), (36, 35), (20, 28), (31, 40)])
        look(a, 24, 35.4, RFACE["flat"], LG)
        # 튕겨 나간 김발과 김
        mat(a, m, (21, 15.6), 7, 2.8, -14)
        part(a, [(33, 20), (36, 17), (39, 18.6), (42, 15)], [1.4] * 4, GIM, 0.1)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 0:
        specks(b2, [(9, 42), (11, 44), (37, 43), (39, 41)], WHITE)
        steam(b2, 13, 16, 0)
        steam(b2, 39, 24, 1)
    elif f == 1:
        specks(b2, [(8, 43), (10, 41), (38, 43), (40, 42)], WHITE)
        steam(b2, 14, 11, 1)
        steam(b2, 40, 22, 0)
    elif f == 2:
        streak(b2, [[(12, 14), (10, 18), (11, 22)], [(42, 26), (43, 30), (41, 34)]])
        specks(b2, [(16, 8), (20, 5), (39, 40), (12, 42)], WHITE)
    elif f == 3:
        streak(b2, [[(44, 14), (40, 8), (33, 5)], [(45, 22), (45, 19)]])
        streak(b2, [[(2, 32), (4, 34)], [(8, 34), (8, 37)], [(14, 33), (16, 36)]], BRASS[3])
        specks(b2, [(5, 40), (11, 41), (20, 38)], WHITE)
    else:
        streak(b2, [[(13, 9), (11, 5)], [(24, 9), (24, 4)], [(35, 9), (37, 5)]])
        specks(b2, [(3, 41), (5, 43), (43, 42), (45, 40), (16, 23), (33, 22)], WHITE)
        star(b2, 5, 14)
        star(b2, 42, 14)
    return b2


def ricelog1(f: int) -> Big:
    """길게 늘어나 ㄱ자로 칸을 가로지른다. 밑동과 머리 쪽만 굵고 가운데는 가늘다. 끝은 썬 자리라 납작하다"""
    a = Rig(FW, FH)
    # (몸의 마디, 얼굴 자리, 표정, 목에 두른 김의 두 끝)
    pts, eye, mood, collar = (
        ([(38, 40, 7.4), (39.6, 31, 5), (38.6, 20, 3), (33, 13, 2.6), (25, 12.4, 4.6), (17, 13, 6.6), (9, 14, 7)], (13.4, 14.6), "awake", ((23.4, 4), (23.8, 22))),
        ([(38, 40, 7.4), (39.6, 32, 5), (38.8, 22, 3), (33.6, 15.4, 2.6), (25.6, 16, 4.6), (17.4, 18.6, 7), (9.4, 21, 7.2)], (13.6, 20.4), "blink", ((22, 8), (25.6, 25))),
        ([(32, 40, 7.6), (30, 31, 5), (21, 27, 3), (16.6, 20, 2.6), (21, 13.4, 4.6), (29, 11.4, 7), (37, 12, 7.2)], (31.6, 13), "aim", ((19, 5), (25, 21))),
        ([(39, 40, 7), (41, 32, 4), (37, 25.4, 2.6), (30, 26, 2.2), (24, 30, 4.6), (17, 33, 7), (9, 34.4, 7.2)], (13.6, 34.6), "yell", ((21, 22), (26, 38))),
        ([(38, 40, 7.4), (39.4, 30, 4.4), (35, 21, 3), (27, 18, 2.6), (22, 23, 4.4), (17, 30, 6.8), (12, 36, 7)], (15.4, 32.6), "swirl", ((13, 19), (30, 28))),
    )[f]
    p, r = [q[:2] for q in pts], [q[2] for q in pts]
    x, y = p[0]
    # 팔은 밑동에 남는다. 머리에 달면 다리 달린 다른 짐승으로 보인다
    if f != 4:
        dough_arm(a, [(x + 3, y - 10), (x + 6, y - 14), (x + 5 + f % 2, y - 18)] if f != 3 else [(x + 2, y - 8), (x + 5.4, y - 12), (x + 5.4, y - 16)], 1.9)
    hx, hy = p[-1]
    ln = math.hypot(hx - p[-2][0], hy - p[-2][1])
    ux, uy = (hx - p[-2][0]) / ln, (hy - p[-2][1]) / ln
    near_end = np.hypot(a.xx - hx, a.yy - hy) < 11
    # 모서리는 둥글게 남긴다. 반듯하게 자르면 종이 통으로 보인다
    bulge = 5.6 - (((a.xx - hx) * uy - (a.yy - hy) * ux) / 7) ** 2 * 2.4
    m = a.limb(p, r, DOUGH, sep=INK, full=True, bias=0.04, clip=~near_end | ((a.xx - hx) * ux + (a.yy - hy) * uy < bulge))
    a.ell(hx + ux * 3.4, hy + uy * 3.4, 6.4, 2.4, [IV[1]], rot=math.degrees(math.atan2(ux, -uy)), clip=m)
    a.ell(hx + ux * 3.8, hy + uy * 3.8, 5.6, 1.9, [WHITE], rot=math.degrees(math.atan2(ux, -uy)), clip=m)
    dough_arm(a, {0: [(x - 5, y - 9), (x - 10, y - 11), (x - 12, y - 15)], 1: [(x - 5, y - 8), (x - 10, y - 9), (x - 13, y - 12)], 2: [(x - 6, y - 4), (x - 11, y - 6), (x - 14, y - 2)], 3: [(x - 5, y - 7), (x - 9, y - 6), (x - 12, y - 1)], 4: [(x - 5, y - 8), (x - 9, y - 6), (x - 12, y - 1)]}[f], 1.9)
    mat(a, m, (x - 0.4, y - 3.4), 7.2 if f != 2 else 7.6, 3.4, 2, 1.6)
    cx, cy = (collar[0][0] + collar[1][0]) / 2, (collar[0][1] + collar[1][1]) / 2
    laver(a, m, *collar, [(cx, cy + 2), (cx + 1, cy + 7), (cx + 4 - f, cy + 10)] if f in (0, 1, 3) else [(cx, cy), (cx - 4, cy - 5), (cx - 8, cy - 5)])
    # 늘어난 자리에 남은 결
    q = p[1:-2]
    a.tone(a.wedge([(u + 0.6, v + 0.8) for u, v in q], 0.5, 0.5) & m, DOUGH, -1)
    flour(a, m, [(p[-2][0] + 1, p[-2][1] - 6), (p[2][0], p[2][1]), (x + 2, y - 9)])
    look(a, *eye, RFACE[mood], LG)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 0:
        streak(b2, [[(27, 16), (31, 17), (33, 20)], [(43, 12), (41, 8)]])
        specks(b2, [(22, 18), (18, 27), (27, 43), (24, 41)], WHITE)
    elif f == 1:
        streak(b2, [[(28, 19), (31, 20), (33, 23)], [(43, 15), (42, 11)]])
        specks(b2, [(22, 22), (20, 34), (27, 42), (23, 43)], WHITE)
    elif f == 2:
        streak(b2, [[(12, 26), (10, 20), (12, 13), (17, 8)], [(7, 24), (6, 18), (8, 11)]])
        specks(b2, [(18, 43), (43, 27), (21, 38)], WHITE)
    elif f == 3:
        streak(b2, [[(44, 22), (38, 16), (28, 14)], [(40, 12), (33, 9), (25, 9)]])
        streak(b2, [[(2, 22), (4, 25)], [(7, 20), (8, 23)]], BRASS[3])
        specks(b2, [(20, 42), (24, 40), (28, 43)], WHITE)
    else:
        star(b2, 6, 20)
        star(b2, 43, 16)
        streak(b2, [[(26, 15), (30, 13)], [(27, 28), (30, 30)]])
        specks(b2, [(25, 42), (28, 40), (3, 30)], WHITE)
    return b2


# ================================================================ 동아줄
HEMP = [DIRT[3], PAPER[2], PAPER[3], FIRE[4]]
ROT = [ROCK[0], ROCK[1], ROCK[2], ROCK[3]]
CLOUD = [BLUE[4], STEEL[4], WHITE]
SMOG = [ROCK[1], STEEL[1], STEEL[2]]
SFACE = {
    # 눈꺼풀이 반쯤 내려온 점잖은 눈
    "wise": [".kk......kk.", "k..........k", "............", "kkkk....kkkk", "wkkw....wkkw", "wkkw....wkkw", "............", "...k....k...", "....kkkk...."],
    "shut": [".kk......kk.", "k..........k", "............", "............", "k..k....k..k", ".kk......kk.", "............", "...k....k...", "....kkkk...."],
    "firm": ["kk........kk", ".kkk....kkk.", "wkkkk..kkkkw", "wkkw....wkkw", "wkkw....wkkw", "............", "...kkkkkk..."],
    "yah": ["kk........kk", ".kkk....kkk.", "wkkkk..kkkkw", "wkkw....wkkw", "............", "...kkkkkk...", "...kddddk...", "...kdttdk...", "....kkkk...."],
    "dizzy": ["k..k....k..k", ".kk......kk.", ".kk......kk.", "k..k....k..k", "............", "...kk..k....", "..k..kk....."],
    # 썩은 줄. 흔들리는 눈동자와 처진 눈썹
    "fret": ["...yy.yy...", ".yy.....yy.", "www.....www", "wwk.....wwk", "www.....www", "...........", "...yyyyy...", "..y.....y.."],
    "fret2": ["...yy.yy...", ".yy.....yy.", "www.....www", "kww.....kww", "www.....www", "...........", "...yyyyy...", "...y...y..."],
    "gulp": ["...yy.yy...", ".yy.....yy.", "www.....www", "wkw.....wkw", "www.....www", "...........", "...yyyyy..."],
    "wail": ["..yy...yy..", "yy.......yy", "www.....www", "wkw.....wkw", "...yyyyy...", "...ydddy...", "...yyyyy..."],
    "snap": ["w..w...w..w", ".ww.....ww.", ".ww.....ww.", "w..w...w..w", "...yyyyy...", "...ydddy...", "....yyy...."],
}
SG = {**LG, "y": PAPER[2]}


def cloudlet(a: Rig, x: float, rotten: bool) -> None:
    """줄이 내려온 구름 자락. 칸 위에서 줄이 뚝 잘려 보이지 않게 끝을 감춘다"""
    ramp = SMOG if rotten else CLOUD
    for u, v, r in ((-10, -0.8, 3), (10, -0.6, 3), (4.8, 0.4, 3.4), (-3.4, 0.4, 4)):
        blob(a, x + u, v, r, r, ramp, bias=0.25, sep=ramp[0])


def hemp(a: Rig, pts: Sequence[Pt], w: float, ramp: Ramp, pitch: float = 4) -> np.ndarray:
    """세 가닥을 꼰 줄. 골이 어둡고 가닥마다 배가 밝다"""
    m = part(a, pts, [w] * len(pts), ramp, 0.08)
    s = spline([a.at(*p) for p in pts], 30)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s, axis=0).T))])
    dx, dy = a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1]
    j = np.hypot(dx, dy).argmin(-1)
    g = np.gradient(s, axis=0)
    g /= np.maximum(np.hypot(g[:, 0], g[:, 1]), 1e-6)[:, None]
    side = np.take_along_axis(dx, j[..., None], -1)[..., 0] * g[j, 1] - np.take_along_axis(dy, j[..., None], -1)[..., 0] * g[j, 0]
    ph = (run[j] + side * 0.9) % pitch
    a.tone(m & (ph > 1) & (ph < 2.2), ramp, 1)
    # 골이 붉으면 고깃결로 보인다
    paint(a, m & (ph < 1), DIRT[2] if ramp is HEMP else ROCK[0])
    return m


def twist(a: Rig, pts: Sequence[Pt], w: float, rotten: bool, frayed: tuple[float, float] | None = None) -> np.ndarray:
    """굵게 꼰 줄. frayed는 해져서 몇 올만 남은 구간(0~1)"""
    ramp = ROT if rotten else HEMP
    if not frayed:
        return hemp(a, pts, w, ramp)
    s = spline([a.at(*p) for p in pts], 30)
    n = len(s) - 1
    i, j = int(frayed[0] * n), int(frayed[1] * n)
    mid = s[i : j + 1]
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    up, low = [tuple(p) for p in s[: i + 1 : max(1, i // 6)]], [tuple(p) for p in s[j :: max(1, (n - j) // 6)]]
    m = hemp(a, up, w, ramp) | hemp(a, low, w, ramp)
    # 남은 올 둘. 어두운 땅에서도 해진 것이 보이게 올만은 짚빛이다. 양 끝에서는 풀린 올이 뻗친다
    for k, c in ((-0.5, PAPER[1]), (0.4, PAPER[2])):
        lane = [(float(x + w * k * (1 - 0.5 * math.sin(math.pi * t))), float(y)) for t, (x, y) in zip(np.linspace(0, 1, 5), mid[np.linspace(0, len(mid) - 1, 5).astype(int)])]
        a.line(lane, c)
    for (x, y), d in ((s[i], 1), (s[j], -1)):
        for u in (-1, 1):
            a.limb([(x + u * w * 0.7, y), (x + u * (w + 0.8), y + d * 1.4), (x + u * (w + 2.4), y + d * 1.8)], [0.8, 0.7, 0.5], [ramp[2], ramp[3]], sep=INK, full=True)
    a.stack, a.ang = keep
    return m


def ribbons(a: Rig, x: float, y: float, sway: float, rotten: bool, rot: float = 0) -> None:
    """매듭 위에 묶은 오색 헝겊"""
    a.push(rot, (x, y))
    cs = SAEK if not rotten else [RED[0], BLUE[1], BRASS[0], LEAF[1], IV[1]]
    ds = SAEK_DIM if not rotten else [RED[0], BLUE[0], BRASS[0], LEAF[0], IV[0]]
    for i, (u, v) in enumerate(((-11, 6), (15, 1.4), (-11.6, 0.4), (10.6, -3.4), (14, 7))):
        k = sway * (1 if u > 0 else 0.7)
        part(a, [(x, y), (x + u * 0.6, y + v * 0.24 - 0.6), (x + u + k, y + v)], [1.4, 1.5, 1.3], [ds[i], cs[i]], 0.1)
    blob(a, x, y, 4, 2.4, [ds[0], cs[0]], bias=0.1)
    a.pop()


def rope_head(a: Rig, x: float, y: float, mood: str, rotten: bool, rot: float, sway: float, arms: tuple[Sequence[Pt], Sequence[Pt]]) -> None:
    """매듭진 머리. 풀린 올이 아래로는 수염, 옆으로는 손이 된다"""
    ramp = ROT if rotten else HEMP
    a.push(rot, (x, y))
    # 수염. 한 다발로 묶고 끝만 갈라져야 문어 다리로 보이지 않는다
    q = [(x + u + (0 if v < 9 else sway * (v - 6) / 9), y + v) for u, v in ((-6, 4), (-5, 9), (-6.4, 14), (-3.6, 12.4), (-2.6, 16.4), (-0.4, 13.6), (1.4, 17), (3, 13), (6, 14.6), (5, 9), (6, 4))]
    b = slab(a, q, ramp, 5, False, 0.05)
    for u in (-3.6, -1.2, 1.4, 3.8):
        a.line([(x + u * 0.7, y + 7), (x + u, y + 10), (x + u * 1.1 + sway * 0.7, y + 14)], DIRT[2] if not rotten else ROCK[0], b)
    for pts in arms:
        q = [(x + u, y + v) for u, v in pts]
        hemp(a, q, 1.5, ramp, 3)
        ex, ey = q[-1]
        dx, dy = ex - q[-2][0], ey - q[-2][1]
        n = math.hypot(dx, dy) or 1
        for t in (-0.7, 0, 0.7):
            vx, vy = dx / n - t * dy / n, dy / n + t * dx / n
            a.limb([(ex, ey), (ex + vx * 3, ey + vy * 3)], [0.8, 0.5], [ramp[2], ramp[3]], sep=INK)
    # 굵은 줄이 얼굴 둘레를 한 바퀴 돌아 엇걸린 매듭
    blob(a, x, y, 9.8, 7.8, ramp, bias=0.06)
    hemp(a, [(x - 6.4, y + 6), (x - 9, y + 1), (x - 7, y - 4.6), (x, y - 6.6), (x + 7, y - 4.6), (x + 9, y + 1), (x + 6.4, y + 6)], 2.5, ramp)
    hemp(a, [(x + 7, y + 5), (x + 2, y + 7.4), (x - 4, y + 7), (x - 8, y + 4)], 2, ramp)
    # 얼굴 자리는 꼰 결 없이 비워야 눈이 보인다
    a.ell(x, y + 0.6, 8, 5.8, ramp[1:3] if not rotten else ramp, sep=DIRT[2] if not rotten else ROCK[0], full=True, bias=0.3 if not rotten else 0.12)
    if rotten:
        # 이끼가 낀 자리
        for u, v in ((-7, -3), (-6, -4), (6, 4), (7, 3), (5, 5)):
            a.px([(x + u, y + v)], LEAF[2])
    a.pop()
    look(a, x, y + 0.6, SFACE[mood], SG if rotten else LG)


def rope_any(f: int, rotten: bool) -> Big:
    a = Rig(FW, FH)
    mood = (("fret", "fret2", "gulp", "wail", "snap") if rotten else ("wise", "shut", "firm", "yah", "dizzy"))[f]
    if f in (0, 1):
        s = f * 3
        x = 24 - s * 0.5
        twist(a, [(24, 0), (24.4 + s * 0.2, 8), (24 - s * 0.3, 15), (x, 22)], 3.8, rotten, (0.3, 0.66) if rotten else None)
        rope_head(a, x, 28, mood, rotten, s, -s, (((-8, 1), (-12, 4 - s * 0.4), (-14, 9 - s * 1.6)), ((8, 1), (12, 4), (13 + s * 0.3, 9 - s * 1.2))))
        ribbons(a, x, 19.6, s * 0.8, rotten)
        cloudlet(a, 24, rotten)
    elif f == 2:
        # 줄을 한 바퀴 감아 고리를 짓는다
        twist(a, [(24, 0), (27, 8), (36, 13), (39, 20), (33, 24.6), (27, 20), (29, 13.6), (24, 16), (20, 23)], 3 if not rotten else 2.6, rotten, (0.08, 0.2) if rotten else None)
        rope_head(a, 18.6, 29.6, mood, rotten, 10, -2, (((-8, 0), (-12, -3), (-12, -8)), ((8, 2), (13, 4), (17, 2))))
        ribbons(a, 21, 21.4, 1, rotten, 16)
        cloudlet(a, 24, rotten)
    elif f == 3:
        twist(a, [(24, 0), (30, 8), (33, 17), (28, 24), (20, 25)], 3.6, rotten, (0.2, 0.5) if rotten else None)
        ribbons(a, 22.4, 24, 2, rotten, 80)
        rope_head(a, 13.6, 27.6, mood, rotten, 50, 3, (((-6, 5), (-3, 11), (2, 15)), ((6, -4), (3, -11), (-3, -14))))
        cloudlet(a, 24, rotten)
    else:
        # 제풀에 배배 꼬였다
        twist(a, [(24, 0), (18, 6), (30, 11), (17, 15), (30, 19), (24, 24)], 2.8, rotten, (0.12, 0.3) if rotten else None)
        rope_head(a, 24, 30, mood, rotten, -14, 5, (((-8, 0), (-13, -4), (-10, -9)), ((8, -1), (13, 3), (17, -2))))
        ribbons(a, 25, 21.6, -3, rotten, -20)
        cloudlet(a, 24, rotten)
    plug(a, 3)
    # 구름은 칸 맨 위까지 닿아야 하늘에서 이어진 것으로 보인다
    b = finish(a, FOOT)
    if rotten:
        crumb = {0: [(16, 13), (34, 12), (9, 25), (36, 41), (12, 42)], 1: [(15, 12), (36, 14), (40, 26), (36, 43), (12, 44)], 2: [(12, 12), (15, 17), (40, 32), (38, 40)], 3: [(38, 12), (40, 20), (36, 30), (33, 38), (39, 36)], 4: [(11, 9), (36, 8), (8, 34), (41, 36), (38, 42)]}[f]
        for x, y in crumb:
            b.cv.grid(x, y, ["hs", ".h"], LG)
        if f == 0:
            drop(b, 7, 17)
        if f == 1:
            drop(b, 6, 20)
    if f == 1:
        streak(b, [[(9, 22), (8, 26), (9, 30)], [(39, 28), (40, 32)]] if not rotten else [[(9, 24), (8, 28)]])
    elif f == 2:
        streak(b, [[(43, 12), (45, 18), (44, 24)], [(13, 12), (9, 13)]])
    elif f == 3:
        streak(b, [[(41, 10), (43, 18), (40, 26)], [(37, 6), (38, 10)]])
        streak(b, [[(2, 18), (5, 20)], [(1, 28), (3, 28)], [(2, 38), (5, 36)]], BRASS[3])
    elif f == 4:
        star(b, 8, 16)
        star(b, 40, 14)
    return b


def skyrope(f: int) -> Big:
    return rope_any(f, False)


def skyrope1(f: int) -> Big:
    return rope_any(f, True)


# ================================================================ 모범생
NUT = [LACQ[2], FOX[1], FOX[2], FOX[3]]
ROBE = [BLUE[0], BLUE[1], BLUE[2], BLUE[3]]
CAP = [NIGHT[0], HAIR[0], HAIR[1], HAIR[2]]
# 동그란 안경. 알은 희고 테는 놋쇠빛이다
SPECS = {
    "neat": [".kkkk..kkkk.", "kwwwwkkwwwwk", "kwkkwkkwkkwk", "kwkkwkkwkkwk", "kbwwwkkbwwwk", ".kkkk..kkkk."],
    "calm": [".kkkk..kkkk.", "kwwwwkkwwwwk", "kwwwwkkwwwwk", "kkkkwkkkkkwk", "kbwwwkkbwwwk", ".kkkk..kkkk."],
    "flash": [".kkkk..kkkk.", "kBbwwkkBbwwk", "kbwwbkkbwwbk", "kwwbbkkwwbbk", "kwbbBkkwbbBk", ".kkkk..kkkk."],
    "keen": [".kkkk..kkkk.", "kkkwwkkwwkkk", "kwkkkkkkkkwk", "kwkkwkkwkkwk", "kbwwwkkbwwwk", ".kkkk..kkkk."],
    "askew": [".kkkk.......", "kwwwwk......", "kkwwkk.kkkk.", "kwkkwkkwwwwk", "kkwwkkkkwwkk", ".kkkk.kwkkwk", "......kkwwkk", ".......kkkk."],
}


def chalk(a: Rig, x: float, y: float, deg: float, ln: float = 7) -> None:
    q = polar((x, y), deg, ln)
    a.limb([(x, y), q], [1.3, 1.3], [IV[2], WHITE], sep=INK, full=True, bias=0.2)


def yugeon(a: Rig, x: float, y: float, rot: float = 0, flap: float = 0) -> None:
    """유건. 각이 지게 접어 세운 검은 베 두건이고 뒤로 자락이 늘어진다"""
    a.push(rot, (x, y))
    slab(a, [(x + 4, y - 3), (x + 9.6, y - 1), (x + 12 + flap, y + 7), (x + 8.6 + flap, y + 9), (x + 6, y + 3)], CAP, 3, False, -0.1)
    m = slab(a, [(x - 9.4, y + 0.6), (x - 8.6, y - 5), (x - 1.4, y - 11), (x + 7.6, y - 7), (x + 9.4, y + 0.6)], CAP, 4, False, 0.05)
    # 가운데 솔기와 접은 앞단
    a.line([(x - 1.4, y - 11), (x - 1, y - 2)], HAIR[2], m)
    a.line([(x - 9, y - 1.6), (x + 9, y - 1.6)], HAIR[2], m)
    a.pop()


def pupil_head(a: Rig, x: float, y: float, mood: str, rot: float = 0, cap: tuple[float, float, float] | None = (0, 0, 0), mouth: str = "teeth") -> None:
    a.push(rot, (x, y))
    # 볼주머니가 불룩한 얼굴
    m = blob(a, x, y + 0.6, 8.6, 6.8, NUT, bias=0.1)
    a.swap(m & (np.hypot((a.xx - a.at(x - 2, y + 5)[0]) / 4.8, (a.yy - a.at(x - 2, y + 5)[1]) / 3) < 1), NUT, [IV[2], IV[3], IV[3], WHITE])
    # 다람쥐의 볼 줄무늬
    for u0, v0, u1, v1 in ((5, 2.6, 9.4, 0.6), (5, 4.6, 9, 4)):
        a.line([(x + u0, y + v0), (x + u1, y + v1)], LACQ[1], m)
    # 두건 옆으로 삐져나온 둥근 귀. 두건보다 먼저 그려 절반을 가린다. 다 보이면 귀마개로 보인다
    for s in (-1, 1):
        blob(a, x + s * 9.6, y - 7.4, 3, 3.2, NUT, bias=0.1)
        a.ell(x + s * 10, y - 7, 1.4, 1.7, [LACQ[1]])
    if cap:
        yugeon(a, x + cap[0], y - 4.6 + cap[1], cap[2])
    a.pop()
    look(a, x - 1.6, y - 0.4, SPECS[mood], LG)
    a.push(rot, (x, y))
    a.px([(x - 3, y + 3), (x - 2, y + 3)], INK)
    if mouth == "teeth":
        # 양 입꼬리와 앞니 둘. 한 줄로 그으면 콧수염으로 보인다
        a.px([(x - 6, y + 4), (x - 5, y + 5), (x - 4, y + 5), (x - 1, y + 5), (x, y + 5), (x + 1, y + 4), (x - 4, y + 6), (x - 1, y + 6), (x - 3, y + 7), (x - 2, y + 7)], INK)
        a.px([(x - 3, y + 5), (x - 2, y + 5), (x - 3, y + 6), (x - 2, y + 6)], WHITE)
    elif mouth == "shout":
        a.ell(x - 2.4, y + 5.6, 2.4, 1.7, [RED[0]], sep=INK, full=True)
        a.px([(x - 3, y + 5), (x - 2, y + 5)], WHITE)
    else:
        a.px([(x - 5, y + 6), (x - 4, y + 5), (x - 3, y + 6), (x - 2, y + 5), (x - 1, y + 6)], INK)
    a.pop()


def bushy(a: Rig, pts: Sequence[Pt], rr: Sequence[float]) -> None:
    """등 뒤로 말아 올린 꼬리. 줄 두 가닥이 길이를 따라 간다"""
    m = a.limb(pts, rr, NUT, sep=INK, full=True, bias=0.04, fur=(0.12, 9))
    n = len(pts)
    # 줄이 둘이면 이 크기에서는 삼겹살로 보인다
    for k in (0.1,):
        lane = []
        for j in range(n):
            (x0, y0), (x1, y1) = pts[max(0, j - 1)], pts[min(n - 1, j + 1)]
            ln = math.hypot(x1 - x0, y1 - y0) or 1
            lane.append((pts[j][0] - (y1 - y0) / ln * rr[j] * k, pts[j][1] + (x1 - x0) / ln * rr[j] * k))
        a.tone(a.wedge(lane[:-1], 1.6, 1) & m, NUT, -1)
        paint(a, a.wedge(lane[:-1], 0.8, 0.5) & m, LACQ[1])


def bundle(a: Rig, x: float, y: float, rot: float = 0) -> None:
    """책 두 권을 묶은 보따리"""
    a.push(rot, (x, y))
    a.board([(x - 5, y - 4), (x + 5, y - 4), (x + 5, y + 4), (x - 5, y + 4)], [RED[0], RED[1], RED[2], RED[3]], 3, 0.1)
    a.board([(x - 4.4, y - 2.4), (x - 6.4, y - 2.4), (x - 6.4, y - 0.4), (x - 4.4, y - 0.4)], [IV[2], IV[3]], 2, 0.1)
    a.board([(x - 4.4, y + 0.8), (x - 6.4, y + 0.8), (x - 6.4, y + 2.8), (x - 4.4, y + 2.8)], [IV[2], IV[3]], 2, 0.1)
    a.line([(x - 4, y), (x + 5, y)], RED[0])
    a.line([(x, y - 4), (x, y + 4)], BRASS[3])
    blob(a, x, y - 4.6, 2, 1.4, [BRASS[2], BRASS[3]], bias=0.2)
    a.pop()


def scholar_robe(a: Rig, x: float, top: float, lean: float = 0, wide: float = 0) -> np.ndarray:
    """남색 도포. 흰 동정과 허리의 흰 띠"""
    m = slab(a, [(x - 5 + lean, top), (x + 5 + lean, top), (x + 8 + lean * 0.4, top + 7), (x + 9.4 + wide, 41.6), (x - 8.6 - wide, 41.6), (x - 7.4 + lean * 0.4, top + 7)], ROBE, 7, False, 0.12)
    for u in (-3.6, 1, 5):
        a.fold([(x + u * 0.6 + lean * 0.3, top + 11), (x + u + 0.4, 38), (x + u * 1.2 + 0.6, 45)], m, ROBE, 0.8)
    a.line([(x - 4 + lean, top), (x + lean, top + 5), (x + 0.4 + lean * 0.8, top + 9)], WHITE, m)
    a.line([(x + 3.6 + lean, top), (x + lean, top + 5)], IV[2], m)
    a.line([(x - 8, top + 9.6), (x + 9, top + 9.6)], IV[3], m)
    a.line([(x - 1.6 + lean * 0.4, top + 10), (x - 2, top + 15)], IV[3], m)
    return m


def pupil_arm(a: Rig, pts: Sequence[Pt], hand: Pt) -> None:
    part(a, pts, [2.6, 2.9, 3][: len(pts)], ROBE, 0.1)
    blob(a, *hand, 2, 2, NUT[1:], bias=0.15)


def topstudent(f: int) -> Big:
    a = Rig(FW, FH)

    def feet(x: float, s: float = 4) -> None:
        for u in (s + 1.4, -s):
            blob(a, x + u - 1, 43.4, 3.2, 2, [IV[1], IV[3], WHITE], bias=0.1)

    if f in (0, 1):
        b = f
        bushy(a, [(30, 41), (38, 40), (40.6, 32 + b), (37 + b * 2, 23 + b), (41 + b * 2, 17 + b * 2), (44 - b * 0.4, 21 + b * 2.4)], [3, 4.4, 4.8, 4.4, 3.4, 1.8])
        feet(22)
        scholar_robe(a, 22, 26 + b)
        bundle(a, 31, 34.6 + b * 0.6, -4)
        pupil_arm(a, [(27, 29 + b), (31, 33 + b), (30, 36.4 + b)], (27.4, 37 + b))
        chalk(a, 12.6, 33 + b * 0.6, 112 + b * 10, 9)
        pupil_arm(a, [(17.4, 29 + b), (14, 33.6 + b), (13.6, 34 + b)], (12.6, 33 + b * 0.6))
        pupil_head(a, 21, 19 + b, "calm" if b else "neat")
    elif f == 2:
        # 안경을 밀어 올리자 알이 번쩍인다
        bushy(a, [(30, 41), (38, 40), (41, 31), (38, 22), (39, 14), (43, 13)], [3, 4.4, 5, 4.8, 3.8, 1.8])
        feet(22)
        scholar_robe(a, 22, 27, 0.6)
        bundle(a, 31, 35, -4)
        pupil_arm(a, [(27, 30), (31, 33.6), (30, 37)], (27.4, 37.6))
        pupil_head(a, 22, 19.6, "flash", 4)
        chalk(a, 9.4, 27.6, 150, 6)
        pupil_arm(a, [(17.6, 31), (11.6, 33), (11.4, 27)], (12.6, 23.6))
        a.limb([(13, 22.4), (14.6, 20.6)], [0.9, 0.7], [NUT[2]], sep=INK)
    elif f == 3:
        bushy(a, [(33, 40), (40, 38), (43, 31), (40, 24), (42.6, 18), (45, 21)], [3, 4.2, 4.4, 4, 3, 1.6])
        for x, y in ((35, 43.4), (18, 43.4)):
            blob(a, x - 1, y, 3.4, 2, [IV[1], IV[3], WHITE], bias=0.1)
        scholar_robe(a, 26, 27, -4, 2)
        bundle(a, 35, 34, 10)
        pupil_arm(a, [(29, 30), (34, 33), (33, 36)], (30.6, 36.6))
        pupil_head(a, 20, 20.4, "keen", -8, (0, 0, -4), "shout")
        part(a, [(19, 32), (13, 32.6), (9.4, 31)], [2.8, 2.8, 2.8], ROBE, 0.1)
        blob(a, 7, 30.4, 2.1, 2, NUT[1:], bias=0.15)
    else:
        bushy(a, [(31, 41), (39, 40), (43, 33), (39, 27), (42, 22), (45, 26)], [3, 4.4, 5.4, 4.8, 3.6, 1.6])
        feet(24, 5)
        scholar_robe(a, 24, 27, 2)
        pupil_arm(a, [(30, 30), (36, 27), (36, 22)], (36, 19.6))
        pupil_arm(a, [(20, 31), (14, 31), (11, 27)], (10.4, 24.6))
        pupil_head(a, 25, 19.6, "askew", 12, (1, -1.6, 16), "wavy")
        # 떨어지는 책과 분필
        bundle(a, 11, 39, 24)
        chalk(a, 6, 14, 60, 6)
    plug(a, 3)
    b2 = finish(a, FOOT)
    if f == 1:
        streak(b2, [[(8, 20), (7, 23)], [(45, 9), (46, 12)]])
    elif f == 2:
        star(b2, 7, 13, WHITE, 2)
        streak(b2, [[(2, 19), (5, 20)], [(31, 5), (33, 3)]])
    elif f == 3:
        over(b2, lambda c: chalk(c, 7, 24, 172, 4))
        streak(b2, [[(10, 23), (14, 22)], [(2, 38), (6, 38)]])
    elif f == 4:
        star(b2, 14, 8)
        star(b2, 42, 12)
        specks(b2, [(3, 20), (8, 20), (4, 24)], WHITE)
    return b2


MOBS: dict[str, Callable[[int], Big]] = {
    "swallowtail": swallowtail, "ricelog": ricelog, "ricelog+1": ricelog1,
    "skyrope": skyrope, "skyrope+1": skyrope1, "topstudent": topstudent,
}


# ================================================================ 떡 찾는 호랑이
KW, KH, KFOOT, OX = 176, 160, 157, 88
FUR = [FOX[0], FOX[1], FOX[2], FOX[3]]
FUR_FAR = [LACQ[0], FOX[0], FOX[1], FOX[2]]
CREAM = [PAPER[1], PAPER[3], IV[3], WHITE]
CREAM_FAR = [PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
HOAR = [STEEL[2], STEEL[3], STEEL[4], WHITE]  # 허옇게 센 눈썹과 수염
CLOTH = [IV[1], IV[2], IV[3], WHITE]
STRAW = [DIRT[2], PAPER[0], PAPER[1], PAPER[2], PAPER[3]]
CANE = [DIRT[0], DIRT[1], DIRT[2], DIRT[3]]
BEAN = [LACQ[0], LACQ[1], LACQ[2]]
MARK = HAIR[0]

# (가까운 눈, 먼 눈). 먹이를 보듯 노란 눈인데 눈 밑이 처졌다
TEYE = {
    "hope": (["...kkkkkk..", ".kkwwwwwwk.", "kwyyyywwwwk", "kywkkyywwwk", "kykkkyywwwk", ".kyyyywwwk.", "..kkkkkkk..", "...aaaaa..."], ["..kkkkk..", ".kwwwwwk.", "kyyyywwwk", "kwkkywwwk", "kkkkywwwk", ".kyyywwk.", "..kkkkk..", "...aaa..."]),
    "sniff": (["...........", "...........", "kk.......kk", ".kkk...kkk.", "...kkkkk...", "...........", "...aaaaa..."], [".........", ".........", "kk.....kk", ".kkk.kkk.", "...kkk...", ".........", "...aaa..."]),
    "glare": (["kkk........", "kkkkkkk....", ".kyyykkkkk.", ".kykkkywwkk", ".kykwkywwk.", "..kyyywwk..", "...kkkkk..."], [".......kk", "....kkkkk", ".kkkkyyk.", "kwyykkyk.", "kwyykwyk.", ".kwyyyk..", "..kkkk..."]),
    "howl": (["...........", "...kkkkk...", ".kkk...kkk.", "kk.......kk", "..........."], [".........", "...kkk...", ".kkk.kkk.", "kk.....kk", "........."]),
    "bliss": (["...kkkkk...", ".kkk...kkk.", "kk.......kk", "...........", "...aaaaa..."], ["...kkk...", ".kkk.kkk.", "kk.....kk", ".........", "...aaa..."]),
    "wince": (["kkk.......", "..kkkk....", "....kkkkk.", "..kkkk....", "kkk......."], ["......kkk", "...kkkk..", ".kkkk....", "...kkkk..", "......kkk"]),
    "tired": (["...kkkkkk..", ".kkOOOOOOk.", "kOOooooooOk", "kkkkkkkkkkk", "kwyykkywwwk", ".kwyyyywwk.", "..kkkkkkk..", "..aa...aa.."], ["..kkkkk..", ".kOOOOOk.", "kOoooooOk", "kkkkkkkkk", "kyykkywwk", ".kyyyywk.", "..kkkkk..", "..a...a.."]),
}


class Fur(Quick, Rig):
    """자세를 겹쳐 쌓으면서 붓이 닿는 자리만 셈하는 큰 붓"""


@dataclass(frozen=True)
class Arm:
    pts: tuple[Joint, ...]  # 어깨에서 손목까지 (x, y, 굵기)
    hand: Pt
    kind: str = "grip"  # grip 쥔 손, beg 위로 편 손바닥, claw 발톱을 세운 앞발, pads 활짝 편 앞발, fist 주먹
    deg: float = 180


@dataclass(frozen=True)
class Stand:
    torso: tuple[Pt, ...]
    belly: tuple[Pt, ...]
    neck: Pt
    near: tuple[Joint, ...]  # 엉덩이에서 발목까지
    far: tuple[Joint, ...]
    nfoot: Pt
    ffoot: Pt
    head: Pt
    tail: tuple[Joint, ...]
    na: Arm
    fa: Arm
    staff: tuple[Pt, Pt] | None
    tilt: float = 0
    pitch: float = 0  # 양수면 위를 본다
    yaw: float = 0
    eyes: str = "hope"
    mouth: str = "beg"
    full: bool = False  # 떡을 받아먹었다
    cake: bool = False
    scarf: str = "on"
    swing: float = 0  # 수염과 수건 자락이 쏠리는 쪽
    cape: tuple[float, float] = (0, 0)  # 도롱이가 돌고 부푸는 정도
    toe: tuple[float, float] = (0, 0)  # 가까운 발과 먼 발이 돌아간 각도. 양수면 발끝이 들린다


def daub(a: Fur, pts: Sequence[Pt], w: float, m: np.ndarray, c: str = MARK) -> None:
    """가운데가 굵고 끝이 뾰족한 줄무늬"""
    n = len(pts)
    rr = [max(0.45, w * math.sin(math.pi * (0.24 + 0.72 * i / (n - 1)))) for i in range(n)]
    paint(a, a.trail(pts, rr, 0.6) & m, c)


def lock(a: Fur, pts: Sequence[Pt], w: float, ramp: Ramp, bias: float = 0.05, sep: str = INK) -> None:
    """뿌리가 굵고 끝이 뾰족한 털 뭉치"""
    n = len(pts)
    a.limb(pts, [w * (1 - 0.86 * (i / (n - 1)) ** 1.4) for i in range(n)], ramp, sep=sep, full=True, bias=bias)


def hoops(a: Fur, pts: Sequence[Joint], m: np.ndarray, spots: Sequence[tuple[float, int]], w: float, reach: float = 0.35) -> None:
    """다리와 팔을 감는 줄무늬. 옆선에서 시작해 가운데로 휜다. reach는 가운데를 넘어가는 길이"""
    s = spline([(*a.at(x, y), r) for x, y, r in pts], 20)
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    for q, side in spots:
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 4)]
        n = math.hypot(x2 - x, y2 - y) or 1
        tx, ty = (x2 - x) / n, (y2 - y) / n
        nx, ny = -ty * side, tx * side
        daub(a, [(x + nx * (r + 1.5), y + ny * (r + 1.5)), (x + nx * r * 0.4 + tx * 2, y + ny * r * 0.4 + ty * 2), (x - nx * r * reach + tx * 2.6, y - ny * r * reach + ty * 2.6)], w, m)
    a.stack, a.ang = keep


def hind_paw(a: Fur, x: float, y: float, far: bool, rot: float = 0) -> None:
    """땅을 딛는 두툼한 뒷발. y는 발바닥"""
    r, k = (FUR_FAR, 1.12) if far else (FUR, 1.26)
    white = CREAM_FAR if far else CREAM
    a.push(rot, (x, y))
    blob(a, x + 1.5, y - 5 * k, 10.4 * k, 6.2 * k, r, bias=0.08)
    for dx in (5, -1.8, -8.6):
        blob(a, x + dx * k, y - 2.9 * k, 4.2 * k, 3.9 * k, white, bias=0.1, sep=PAPER[0])
    for dx in (3, -3.8, -10.6):
        a.px([(x + dx * k, y - 1.6), (x + dx * k - 1, y - 1.6), (x + dx * k - 1, y - 0.6)], HAIR[1])
    a.pop()


def bandage(a: Fur, pts: Sequence[Joint], m: np.ndarray, t0: float, t1: float, far: bool, loose: float = 0) -> None:
    """무릎에 감은 무명 붕대. 어긋나게 감긴 겹과 풀린 끝이 보인다"""
    s = spline([(*a.at(x, y), r) for x, y, r in pts], 20)
    d = np.hypot(a.xx[..., None] - s[:, 0], a.yy[..., None] - s[:, 1])
    j = d.argmin(-1)
    t = j / (len(s) - 1)
    g = np.gradient(s[:, :2], axis=0)
    side = ((a.xx - s[j, 0]) * g[j, 1] - (a.yy - s[j, 1]) * g[j, 0]) / np.maximum(np.hypot(g[j, 0], g[j, 1]), 1e-6)
    q = m & (t + side * 0.004 > t0) & (t + side * 0.004 < t1)
    ramp = [IV[0], IV[1], IV[2], IV[3]] if far else CLOTH
    a.swap(q, FUR_FAR if far else FUR, ramp)
    paint(a, q & (np.array(a.cv.im)[:, :, :3] == rgba(MARK)[:3]).all(-1), ramp[2])
    paint(a, grow(q) & ~q & m, INK)
    run = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(s[:, :2], axis=0).T))])[j]
    for k, sl in ((0, 0.42), (1, -0.36)):
        a.tone(q & ((run + side * sl + k * 3) % 6.4 < 1), ramp, -1)
    if loose:
        i = int((t0 + t1) / 2 * (len(s) - 1))
        x, y, r = s[i]
        keep = a.stack, a.ang
        a.stack, a.ang = [], 0.0
        part(a, [(x + r - 2, y), (x + r + 4, y + 2), (x + r + 6 + loose, y + 8)], [2.2, 2.4, 2], ramp, 0.1)
        blob(a, x + r - 2, y, 3, 2.8, ramp, bias=0.1)
        a.stack, a.ang = keep


def king_leg(a: Fur, pts: Sequence[Joint], foot: Pt, far: bool, body: np.ndarray | None = None, rot: float = 0) -> None:
    was = np.array(a.cv.im)
    hind_paw(a, *foot, far, rot)
    m = a.limb([p[:2] for p in pts], [p[2] for p in pts], FUR_FAR if far else FUR, sep=INK, full=True, bias=0.0)
    hoops(a, pts, m, ((0.2, -1), (0.34, 1), (0.8, -1), (0.9, 1)), 1.9 if far else 2.3)
    bandage(a, pts, m, 0.44, 0.74, far, 0 if far else 1)
    if body is not None:
        # 배와 겹치는 허벅지 위쪽은 먹선을 지워 몸에 잇는다
        ring = grow(m) & ~m & body
        x, y, r = pts[0]
        px = np.array(a.cv.im)
        top = ring & (a.yy < a.at(x, y + r * 0.2)[1])
        px[top] = was[top]
        a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)


def king_tail(a: Fur, pts: Sequence[Joint]) -> None:
    m = a.limb([p[:2] for p in pts], [p[2] for p in pts], FUR, sep=INK, full=True, bias=0.02)
    s = spline([(*a.at(x, y), r) for x, y, r in pts], 20)
    for q in (0.2, 0.34, 0.48, 0.62, 0.75):
        i = int(q * (len(s) - 1))
        (x, y, r), (x2, y2, _) = s[i], s[min(len(s) - 1, i + 3)]
        n = math.hypot(x2 - x, y2 - y) or 1
        nx, ny = -(y2 - y) / n * (r + 1), (x2 - x) / n * (r + 1)
        paint(a, a.wedge([(x + nx, y + ny), (x + (x2 - x) / n * 1.6, y + (y2 - y) / n * 1.6), (x - nx, y - ny)], 1.7, 1.5) & m, MARK)
    i = int(0.86 * (len(s) - 1))
    tip = (np.hypot(a.xx[..., None] - s[i:, 0], a.yy[..., None] - s[i:, 1]) <= s[i:, 2] + 0.5).any(-1) & m
    a.swap(tip, FUR, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]])


# ---------------------------------------------------------------- 손과 떡
def rice_cake(a: Fur, x: float, y: float, rot: float = 0, k: float = 1) -> None:
    """팥시루떡 한 토막. 팥고물이 굵게 부서져 흘러야 크림 얹은 빵으로 읽히지 않는다"""
    a.push(rot, (x, y))
    y += 1.6
    w, h = 11.6 * k, 6 * k
    top = a.board([(x - w, y - h), (x - w + 6 * k, y - h - 5 * k), (x + w + 5 * k, y - h - 5 * k), (x + w, y - h)], BEAN, 3, 0.25)
    side = a.board([(x + w, y - h), (x + w + 5 * k, y - h - 5 * k), (x + w + 5 * k, y + h - 5 * k), (x + w, y + h)], CLOTH, 3, -0.35)
    m = a.board([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], CLOTH, 4, 0.12)
    ox, oy = a.at(x, y)
    v = -(a.xx - ox) * math.sin(a.ang) + (a.yy - oy) * math.cos(a.ang)
    u = (a.xx - ox) * math.cos(a.ang) + (a.yy - oy) * math.sin(a.ang)
    a.swap(m, CLOTH, [PAPER[2], PAPER[3], IV[3], WHITE])
    col = np.floor(u + 40).astype(int)
    fall = np.array([0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0, 1])[col % 12] * k  # 고물 켜의 들쭉날쭉한 아래 끝
    for mm, dv in ((m, 0), (side, (u - w) * -1.0)):
        t = v - dv
        g = mm & (((t > -h - 1) & (t < -h + 1.4 + fall)) | ((t > -0.6) & (t < 1.2 + fall)) | (t > h - 1.6))
        paint(a, g, BEAN[2])
    g = (m | side | top) & (np.array(a.cv.im)[:, :, :3] == rgba(BEAN[2])[:3]).all(-1) | top
    # 고물은 자줏빛이 도는 어두운 팥색이다. 주황빛을 섞으면 과자 가루로 보인다
    paint(a, g, LACQ[1])
    paint(a, g & ((a.xx * 3 + a.yy * 5).astype(int) % 7 < 2), BEAN[0])
    paint(a, g & ((a.xx * 5 + a.yy * 3).astype(int) % 9 < 2), ROSE[0])
    paint(a, top & ((a.xx * 5 + a.yy * 7).astype(int) % 13 < 1), ROSE[1])
    a.pop()


def beg_paw(a: Fur, x: float, y: float, far: bool, cake: bool, tip: float = 0) -> None:
    """손바닥을 위로 해 내민 앞발. 발가락이 앞쪽 가장자리에서 오목하게 말려 올라온다"""
    fur = FUR if not far else FUR_FAR
    a.push(tip, (x + 10, y))
    # 뒤쪽 발가락
    for u, v in ((3.6, -6.4), (-4, -6)):
        blob(a, x + u, y + v, 4.4, 4.6, fur, bias=0.12)
        a.ell(x + u, y + v + 0.4, 2.2, 2.4, ROSE[1:], bias=0.1)
    m = slab(a, [(x - 12, y - 4), (x - 4, y - 5.6), (x + 8, y - 5), (x + 14, y - 1), (x + 12, y + 6), (x + 2, y + 9.4), (x - 8, y + 7), (x - 13, y + 1)], fur, 7, True, 0.08)
    a.ell(x + 1.4, y - 1.4, 8, 3, [ROSE[0], ROSE[1], ROSE[2]], sep=ROSE[0], full=True, clip=m, bias=0.25)
    if cake:
        rice_cake(a, x - 0.6, y - 11, -4)
    # 앞쪽 발가락은 떡을 감싸 쥔다
    for u, v in ((-13, -3.6), (-7.6, 1), (0.6, 3)):
        blob(a, x + u, y + v, 4.6, 4.6, fur, bias=0.12)
        if not cake:
            a.ell(x + u + 0.4, y + v - 1.6, 2.4, 2, ROSE[1:], bias=0.15)
    a.pop()


def claw_paw(a: Fur, x: float, y: float, deg: float, far: bool, k: float = 1.4) -> None:
    """덮치는 앞발. 발바닥 살과 발톱이 다 보인다"""
    fur = FUR_FAR if far else FUR
    for t in (-54, -18, 18, 54):
        b = polar((x, y), deg + t, 10 * k)
        a.limb([b, polar(b, deg + t * 0.6, 4 * k), polar(b, deg + t * 0.3 - 10, 9 * k)], [2.4 * k, 1.8 * k, 0.6], CLOTH, sep=INK, full=True, bias=0.15)
    for t in (-54, -18, 18, 54):
        blob(a, *polar((x, y), deg + t, 8 * k), 4.6 * k, 4.6 * k, fur, bias=0.1)
    a.ell(x, y, 9 * k, 8.6 * k, fur, sep=INK, full=True, bias=0.06)
    for t in (-54, -18, 18, 54):
        c = polar((x, y), deg + t, 8.2 * k)
        a.ell(*c, 3.6 * k, 3.6 * k, fur, bias=0.12)
        a.ell(*polar((x, y), deg + t, 9 * k), 1.9 * k, 1.9 * k, ROSE[:2] if far else ROSE[1:], bias=0.1)
    a.ell(*polar((x, y), deg + 180, 1.4 * k), 5 * k, 4.2 * k, ROSE[:2] if far else ROSE, bias=0.08)


def fist(a: Fur, x: float, y: float, far: bool, rot: float = 0) -> None:
    fur = FUR_FAR if far else FUR
    a.push(rot, (x, y))
    blob(a, x, y, 9.4, 8.2, fur, bias=0.08)
    for v in (-4.6, 0, 4.6):
        blob(a, x - 5.6, y + v, 4.6, 3, fur, bias=0.15, sep=FOX[0])
    a.pop()


def king_arm(a: Fur, g: Arm, far: bool, cake: bool = False, staff: Callable[[], None] | None = None) -> None:
    pts = g.pts
    if g.kind == "grip" and staff:
        staff()
    m = a.limb([p[:2] for p in pts], [p[2] for p in pts], FUR_FAR if far else FUR, sep=INK, full=True, bias=0.0)
    # 굽은 안쪽에서 그으면 팔꿈치에서 별처럼 뭉친다. 굽이의 바깥쪽에서만 긋는다
    (x0, y0, _), (x1, y1, _), (x2, y2, _) = pts
    k = -1 if (x1 - x0) * (y2 - y1) - (y1 - y0) * (x2 - x1) > 0 else 1
    hoops(a, pts, m, ((0.24, k), (0.42, k), (0.6, k), (0.8, k)), 1.8 if far else 2.3, 0.1)
    x, y = g.hand
    if g.kind == "beg":
        beg_paw(a, x, y, False, cake, g.deg)
    elif g.kind in ("claw", "pads"):
        claw_paw(a, x, y, g.deg, far, 1.4 if g.kind == "claw" else 1.2)
    else:
        fist(a, x, y, far, g.deg - 180)


def cane(a: Fur, p: Pt, q: Pt) -> None:
    """옹이 진 나무 지팡이. p는 뿌리처럼 굽은 머리"""
    (x0, y0), (x1, y1) = p, q
    n = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / n, (y1 - y0) / n

    def at(t: float, s: float) -> Pt:
        return x0 + ux * t - uy * s, y0 + uy * t + ux * s

    part(a, [at(9, 1), at(2, 2.6), at(-2, 8), at(1.6, 12)], [3.4, 3.8, 3.6, 2.6], CANE, 0.1)
    m = part(a, [at(4, 0), at(n * 0.3, 0.8), at(n * 0.62, -0.8), at(n, 0)], [3.9, 3.5, 3.2, 2.8], CANE, 0.12)
    for t in (0.2, 0.44, 0.74):
        blob(a, *at(n * t, 1.6 if t != 0.44 else -1.8), 2.4, 2, CANE, bias=0.15, sep=CANE[0])
    for t in (0.1, 0.3, 0.56, 0.84):
        a.tone(a.wedge([at(n * t, -0.6), at(n * t + 8, 0.6)], 0.5, 0.5) & m, CANE, -1)


# ---------------------------------------------------------------- 도롱이
def thatch(a: Fur, c: Pt, kx: float, ky: float, t0: float, t1: float, r0: float, r1: float, seed: int, step: float = 5) -> np.ndarray:
    """목에서 퍼져 내리는 짚 한 켜. 각도는 오른쪽이 0, 아래가 90이다. 가닥마다 끝의 길이가 다르다"""
    rng = np.random.default_rng(seed)
    x0, y0 = a.at(*c)
    dx, dy = (a.xx - x0) / kx, (a.yy - y0) / ky
    th = (np.degrees(np.arctan2(dy, dx) - a.ang) + 180) % 360 - 180
    r = np.hypot(dx, dy)
    n = np.floor((th + 180) / step).astype(int)
    fr = (th + 180) / step - n
    jag, hue = rng.uniform(-3.4, 2.4, 128), rng.uniform(-0.5, 0.5, 128)
    end = r1 + jag[n] - 5.4 * np.abs(fr - 0.5)
    m = (th >= t0) & (th <= t1) & (r >= r0) & (r <= end)
    t = (r - r0) / (r1 - r0)
    lum = np.cos(np.radians(th + 128))
    idx = np.rint(2.7 + 0.8 * lum + hue[n] + np.where(t > 0.6, 0.6, 0) - np.where(t < 0.36, 1.2, 0) - np.where(fr < 0.2, 1, 0))
    a._sep(m, INK, True)
    a._put(m, np.clip(idx, 0, 4).astype(int), STRAW)
    return m


def cape_back(a: Fur, d: Stand) -> None:
    rot, sw = d.cape
    a.push(rot, d.neck)
    x, y = d.neck
    thatch(a, (x + 2, y - 22), 0.64 + sw, 1.0, 24, 116, 30, 90, 5, 3.4)
    a.pop()


def cape_front(a: Fur, d: Stand, tier: int) -> None:
    """앞은 트여 배가 보이고 어깨와 등만 덮는다"""
    rot, sw = d.cape
    x, y = d.neck
    a.push(rot, d.neck)
    c = (x + 2, y - 22)
    if tier == 0:
        thatch(a, (x - 14, y - 22), 0.68, 1.0, 104, 148, 20, 48, 8, 5)
    else:
        thatch(a, c, 0.6 + sw, 1.0, 22, 84, 24, 72, 6, 4)
        thatch(a, c, 0.64 + sw, 1.0, 20, 96, 14, 52, 7, 5)
    a.pop()


# ---------------------------------------------------------------- 머리
def scarf_on(a: Fur, at: Callable[[float, float], Pt], sw: float) -> None:
    """할머니의 흰 머릿수건. 정수리를 덮고 목덜미에서 묶었다"""
    # 묶고 남은 두 자락
    for (u, v), (u1, v1), (u2, v2) in (((29, 5), (39, 7), (45, 17)), ((28, 7), (34, 16), (35, 28))):
        part(a, [at(u, v), at(u1 + sw * 0.4, v1 - abs(sw) * 0.2), at(u2 + sw, v2 - abs(sw) * 0.5)], [2.6, 5.4, 4.2], CLOTH, 0.05)
    m = slab(a, [
        at(-28, -4), at(-28, -13), at(-20, -22), at(-7, -29), at(8, -30), at(21, -23), at(30, -11), at(33, 1), at(31, 9), at(26, 8), at(25, -4), at(17, -14), at(2, -18.6), at(-12, -17.6), at(-23, -10),
    ], CLOTH, 10, True, 0.08)
    for q in (((30, 3), (24, -8), (12, -17)), ((29, -3), (21, -15), (6, -23)), ((28, 6), (26, -1), (20, -7)), ((-24, -9), (-20, -15), (-13, -19)), ((-8, -26), (-10, -20), (-9, -15))):
        a.fold([at(*p) for p in q], m, CLOTH, 1.1)
    # 기운 자리
    p = a.shape([at(6, -25), at(13, -24), at(13, -18.4), at(6, -19.4)], False) & m
    paint(a, grow(p) & m & ~p & ((a.xx + a.yy).astype(int) % 2 == 0), BLUE[2])
    a.fill(p, BLUE[4])
    a.fill(p & ((a.xx.astype(int) + a.yy.astype(int)) % 3 == 0), WHITE)
    blob(a, *at(30, 6), 4.6, 4.4, CLOTH, bias=0.05)


def scarf_off(a: Fur, at: Callable[[float, float], Pt], sw: float) -> None:
    """뒤로 흘러내려 귀 하나와 어깨에 걸린 머릿수건"""
    m = slab(a, [at(17, -23), at(27, -18), at(33, -6), at(39, 10), at(46 + sw * 0.3, 30), at(38, 34), at(31, 27), at(24, 12), at(22, -4), at(15, -14)], CLOTH, 9, True, 0.05)
    for q in (((20, -19), (28, -6), (33, 12)), ((25, -2), (30, 14), (38, 30)), ((31, -8), (37, 10), (42, 28))):
        a.fold([at(*p) for p in q], m, CLOTH, 1.1)
    p = a.shape([at(29, 8), at(35, 8), at(37, 15), at(31, 16)], False) & m
    a.fill(p, BLUE[4])
    a.fill(p & ((a.xx.astype(int) + a.yy.astype(int)) % 3 == 0), WHITE)
    part(a, [at(40, 28), at(47 + sw * 0.4, 32), at(50 + sw, 42)], [3, 4.8, 3.8], CLOTH, 0.05)


def king_head(a: Fur, d: Stand) -> None:
    """머리. 이목구비는 yaw와 pitch만큼 옮겨 고개를 돌리고 든다"""
    x, y = d.head
    a.push(d.tilt, (x, y))

    def at(u: float, v: float) -> Pt:
        return x + u, y + v

    fx, fy = -7 + d.yaw, 2 - d.pitch
    open_, yelp, sigh = d.mouth == "roar", d.mouth == "yelp", d.mouth == "sigh"
    # ---- 귀
    for ex, ey, r in ((-22, -24, 8.4), (22, -26, 9.4)):
        blob(a, *at(ex, ey), r, r, [HAIR[0], HAIR[0], HAIR[1], HAIR[2]], bias=0.05)
        a.ell(*at(ex - 0.4, ey + 1.6), r * 0.74, r * 0.74, FUR, bias=0.05)
        a.ell(*at(ex - 0.6, ey + 2.4), r * 0.52, r * 0.56, [ROSE[0], ROSE[1], ROSE[2]])
    # ---- 볼의 긴 털
    for s, items in ((1, ((17, 2, 30, 4, 35, 10, 7), (17, 9, 29, 15, 32, 23, 7.4), (13, 16, 22, 25, 23, 33, 7.4))), (-1, ((19, 2, 28, 4, 32, 9, 6), (18, 9, 27, 15, 29, 22, 6.4), (13, 16, 20, 24, 20, 31, 6.4)))):
        for x0, y0, x1, y1, x2, y2, w in items:
            lock(a, [at(s * x0, y0), at(s * x1, y1), at(s * x2, y2)], w, CREAM)
    # ---- 머리통
    m = a.shape([at(-27, 2), at(-26, -12), at(-15, -23), at(2, -26), at(17, -22), at(26, -10), at(27, 4), at(22, 16), at(10, 24), at(-7, 25), at(-21, 16)], n=10)
    a.puff(m, FUR, 17, sep=INK, full=True, bias=0.06)
    # 눈두덩과 볼 아래의 흰 털
    a.swap(m & a.shape([at(-30, 9), at(-16, 6), at(0, 10), at(16, 6), at(30, 10), at(26, 28), at(-26, 28)], False), FUR, CREAM)
    # ---- 볼 줄무늬
    for s in (1, -1):
        e = 28 if s > 0 else 28
        for y0, y1, ln in ((0, 3, 12), (9, 12, 11)):
            daub(a, [at(s * e, y0), at(s * (e - ln * 0.5), y0 + 0.6), at(s * (e - ln * (1 if s > 0 else 0.7)), y1)], 2.5, m)
    # ---- 이마의 줄. 세로로 셋, 옆으로 하나씩
    cx = fx * 0.7 + 3
    if d.scarf == "on":
        for u, v0, v1 in ((0, -20, -7), (-6, -18, -8.6), (6, -18, -8.6)):
            daub(a, [at(cx + u, v0), at(cx + u * 0.86, (v0 + v1) / 2), at(cx + u * 0.6, v1)], 1.9, m)
    else:
        for u, v0, v1 in ((0, -27, -9), (-7, -24, -12), (7, -24, -12), (-15, -18, -11), (15, -19, -11)):
            daub(a, [at(cx + u, v0), at(cx + u * 0.86, (v0 + v1) / 2), at(cx + u * 0.6, v1)], 2.4, m)
    # ---- 턱수염. 턱을 빙 둘러 덥수룩하다. 고개가 기울어도 아래로 처진다
    sw = d.swing * 0.35
    drop_ = 14 if open_ else 7 if yelp else 2 if sigh else 0
    bx, by = a.at(*at(fx + 0.6, 15 + drop_))
    keep = a.stack, a.ang
    a.stack, a.ang = [], 0.0
    # 낱가닥으로 그리면 고드름으로 보인다. 한 덩이로 부풀리고 끝만 갈라 놓는다
    edge = [(-18, -5 - drop_ * 0.6), (-20.6, 4), (-22.4, 13), (-16, 11), (-15.4, 20), (-9.4, 17), (-5, 27), (-0.6, 20), (5, 27.6), (8.6, 17.6), (15, 20), (16.4, 11), (23, 12.6), (20.6, 4), (18, -5 - drop_ * 0.6)]
    b = slab(a, [(bx + u + sw * max(0, v) / 16, by + v) for u, v in edge], HOAR, 9, False, 0.16)
    for u, v0, v1 in ((-13, 2, 12), (-8, 5, 15), (-3, 7, 20), (2.4, 7, 21), (7.4, 5, 15), (12.6, 2, 12)):
        a.tone(a.wedge([(bx + u * 0.9, by + v0), (bx + u + sw * 0.3, by + (v0 + v1) / 2), (bx + u * 1.1 + sw * v1 / 16, by + v1)], 0.9, 0.5) & b, HOAR, -1)
    a.stack, a.ang = keep
    # ---- 떡으로 불룩한 볼
    if d.full:
        for s, r in ((-1, 11.6), (1, 14)):
            u = fx + s * (18 if s > 0 else 16)
            blob(a, *at(u, fy + 9), r, r * 0.86, CREAM, bias=0.12)
            a.ell(*at(u + s * 1.4, fy + 10), r * 0.44, r * 0.32, [ROSE[2]])
            a.line([at(u + s * r * 0.2, fy + 1.4), at(u + s * r * 0.62, fy + 3.6)], WHITE)
    # ---- 주둥이
    if open_:
        blob(a, *at(fx, fy + 25), 13, 10, CREAM, bias=0.05)
        c = a.shape([at(fx - 13, fy + 9), at(fx + 13, fy + 9), at(fx + 12, fy + 23), at(fx + 6, fy + 31), at(fx - 6, fy + 31), at(fx - 12, fy + 23)], n=8)
        a._sep(c, INK, True)
        paint(a, c, RED[0])
        a.ell(*at(fx, fy + 15), 10, 6, [INK], clip=c)
        t = a.ell(*at(fx, fy + 27), 7.6, 6.6, [ROSE[0], ROSE[1], ROSE[2]], clip=c, bias=0.1)
        a.line([at(fx, fy + 22), at(fx, fy + 29)], ROSE[0], t)
        for dx in (-8.4, 8.4):
            part(a, [at(fx + dx, fy + 29), at(fx + dx * 0.95, fy + 22)], [2.2, 0.7], [IV[2], WHITE])
        # 나이가 들어 아랫니 하나가 빠졌다
        a.ell(*at(fx - 3, fy + 30), 1.6, 1.8, [WHITE], clip=c)
    elif yelp or sigh:
        blob(a, *at(fx, fy + 20), 10, 7.4 if yelp else 6, CREAM, bias=0.05)
        c = blob(a, *at(fx, fy + (19.6 if yelp else 18)), 7 if yelp else 4, 6.6 if yelp else 4, [RED[0]])
        a.ell(*at(fx, fy + (24 if yelp else 20.6)), 5 if yelp else 3, 3.6 if yelp else 2, [ROSE[1], ROSE[2]], clip=c, bias=0.1)
    else:
        blob(a, *at(fx, fy + 18), 8, 5, CREAM, bias=0.05)
    # 콧등
    a.ell(*at(fx + 0.6, fy - 2), 5.8, 9, FUR[1:], clip=m, bias=0.3)
    for dx, rx in ((-7.4, 9), (7.8, 9.8)):
        blob(a, *at(fx + dx, fy + (9 if open_ else 10.6)), rx, 5.4 if open_ else 6.8, CREAM, bias=0.1)
    a.ell(*at(fx, fy + 8), 5, 5, [IV[3], WHITE], bias=0.2)
    if open_:
        for dx in (-8.6, 8.6):
            part(a, [at(fx + dx, fy + 13.4), at(fx + dx * 0.98, fy + 23)], [2.7, 0.7], [IV[2], WHITE])
    elif yelp:
        for dx in (-5, 5):
            part(a, [at(fx + dx, fy + 15), at(fx + dx, fy + 19.6)], [1.8, 0.7], [IV[2], WHITE])
    elif not sigh:
        a.line([at(fx, fy + 11), at(fx, fy + 14)], INK)
        for s in (-1, 1):
            a.line([at(fx, fy + 14), at(fx + s * 5, fy + 16.6), at(fx + s * 11, fy + 15), at(fx + s * 15, fy + 11 - (3 if d.full else 0))], INK)
        if d.full:
            # 입가에 붙은 팥고물
            a.px([at(fx - 9, fy + 18), at(fx - 6, fy + 19), at(fx + 6, fy + 19), at(fx + 11, fy + 17), at(fx + 12, fy + 18), at(fx - 10, fy + 18)], BEAN[2])
        else:
            for s in (-1, 1):
                part(a, [at(fx + s * 8.4, fy + 15.4), at(fx + s * 8, fy + 21)], [2, 0.7], [IV[2], WHITE])
            # 입꼬리에 맺힌 군침
            a.limb([at(fx - 12, fy + 16), at(fx - 12.4, fy + 22), at(fx - 12.4, fy + 26.6)], [0.9, 1.2, 2.7], [BLUE[2], BLUE[3], BLUE[4], WHITE], sep=INK, full=True, bias=-0.05)
    for s in (-1, 1):
        a.px([at(fx + s * 8, fy + 8), at(fx + s * 12, fy + 10), at(fx + s * 7, fy + 11.4)], DIRT[2])
    # 짧고 뻣뻣한 콧수염
    for s in (-1, 1):
        for v, e in ((7, 4), (10.6, 11)):
            q = [at(fx + s * 14, fy + v), at(fx + s * 22, fy + e + 0.6), at(fx + s * 30, fy + e + 1 + (2 if e > 5 else -1))]
            a.line(q, WHITE)
    # ---- 코
    nose = a.shape([at(fx - 7, fy + 1), at(fx, fy + 0.8), at(fx + 7, fy + 1), at(fx + 4, fy + 6.6), at(fx, fy + 8.6), at(fx - 4, fy + 6.6)], False)
    a._sep(nose, INK, True)
    paint(a, nose, ROSE[1])
    a.line([at(fx - 5, fy + 1.4), at(fx + 4, fy + 1.4)], ROSE[2], nose)
    a.px([at(fx - 3, fy + 4.6), at(fx + 3, fy + 4.6), at(fx - 2.4, fy + 5.4), at(fx + 2.4, fy + 5.4)], ROSE[0])
    # ---- 눈
    near, far = TEYE[d.eyes]
    p, q = a.at(*at(fx + 15, fy - 6)), a.at(*at(fx - 12.6, fy - 6.6))
    a.stack, a.ang = [], 0.0
    look(a, *p, near, LG)
    look(a, *q, far, LG)
    a.stack, a.ang = keep
    # 처진 눈썹
    lift = {"hope": 1, "sniff": 1.4, "glare": -2.6, "howl": 2, "bliss": 2.4, "wince": -0.6, "tired": 0}[d.eyes]
    for s, k in ((1, 1), (-1, 0.68)):
        inner = -13.6 if d.eyes != "glare" else -10.6
        for q2, w in (([(10, inner), (17, -14 - lift), (25, -10 - lift), (30, -3 - lift * 0.6)], 3), ([(9, inner + 0.6), (15, -11.4 - lift), (21, -9.6 - lift)], 2)):
            lock(a, [at(fx + s * u * k, fy + v) for u, v in q2], w, HOAR, 0.15, STEEL[0])
    if d.scarf == "on":
        scarf_on(a, at, d.swing)
    else:
        scarf_off(a, at, d.swing)
    a.pop()


# ---------------------------------------------------------------- 몸
def king_body(a: Fur, d: Stand) -> np.ndarray:
    m = a.shape(d.torso, n=10)
    a.puff(m, FUR, 26, sep=INK, full=True, bias=0.04)
    b = a.shape(d.belly, n=10) & m
    keep = np.array(a.cv.im)
    a.puff(b, CREAM, 22, bias=0.1)
    # 배의 털이 옆구리로 엇갈려 번진다
    zig = b & ~grow_in(b, 2) & ((a.xx + a.yy * 2).astype(int) % 6 < 3) & (a.xx > min(p[0] for p in d.belly) + 14)
    px = np.array(a.cv.im)
    px[zig] = keep[zig]
    a.cv.paste(Image.fromarray(px, "RGBA"), 0, 0)
    xs, ys = [p[0] for p in d.belly], [p[1] for p in d.belly]
    bx, by, r = (min(xs) + max(xs)) / 2 - 4, (min(ys) + max(ys)) / 2 + 9, max(xs)
    a.fill(b & (np.hypot((a.xx - bx) / 1.6, (a.yy - by) / 2.6) < 1), PAPER[0])
    a.line([(bx - 4, by + 4), (bx, by + 5), (bx + 4, by + 4)], PAPER[2], b)
    # 옆구리의 줄무늬
    for i, v in enumerate((0.36, 0.56, 0.76)):
        yy = min(ys) + (max(ys) - min(ys)) * v
        daub(a, [(r + 32, yy - 4), (r + 16, yy + 1), (r + 1 - i * 2, yy + 5)], 3, m & ~b)
    return m


def grow_in(m: np.ndarray, n: int) -> np.ndarray:
    for _ in range(n):
        m = ~grow(~m)
    return m


def tiger(d: Stand) -> Fur:
    a = Fur(KW, KH)

    def staff() -> None:
        if d.staff:
            cane(a, *d.staff)

    if d.na.kind != "grip":
        staff()
    king_tail(a, d.tail)
    cape_back(a, d)
    king_leg(a, d.far, d.ffoot, True, rot=d.toe[1])
    m = king_body(a, d)
    king_leg(a, d.near, d.nfoot, False, m, d.toe[0])
    if d.fa.kind != "beg":
        king_arm(a, d.fa, True, d.cake)
        cape_front(a, d, 0)
    if d.na.kind == "grip":
        king_arm(a, d.na, False, staff=staff)
        cape_front(a, d, 1)
    else:
        cape_front(a, d, 1)
        king_arm(a, d.na, False)
    if d.fa.kind == "beg":
        king_arm(a, d.fa, False, d.cake)
        cape_front(a, d, 0)
    king_head(a, d)
    plug(a, 10)
    return a


IDLE = Stand(
    torso=((64, 66), (54, 80), (47, 98), (46, 114), (54, 128), (72, 136), (98, 138), (120, 132), (131, 116), (131, 96), (124, 76), (112, 62), (88, 56)),
    belly=((62, 76), (52, 92), (48, 112), (56, 127), (76, 134), (94, 130), (104, 116), (103, 96), (92, 80), (76, 73)),
    neck=(94, 66),
    near=((112, 124, 17), (106, 138, 13), (109, 150, 10)), nfoot=(100, 157),
    far=((70, 126, 15), (64, 139, 11.6), (67, 150, 9)), ffoot=(57, 157),
    head=(76, 45),
    tail=((122, 130, 7.6), (140, 142, 7.6), (158, 142, 7), (166, 128, 6.6), (161, 114, 6)),
    na=Arm(((122, 86, 14), (138, 104, 11), (149, 94, 9)), (152, 87), "grip", 176),
    fa=Arm(((62, 84, 13), (44, 102, 11), (32, 97, 8.6)), (21, 91), "beg", 0),
    staff=((149, 40), (157, 155)),
)



def moved(d: Stand, dx: float, dy: float, **kw: object) -> Stand:
    """발은 두고 몸통, 머리, 팔을 함께 옮긴다"""
    def go(ps: Sequence[Sequence[float]]) -> tuple:
        return tuple((p[0] + dx, p[1] + dy, *p[2:]) for p in ps)

    def hip(ps: tuple[Joint, ...]) -> tuple[Joint, ...]:
        (x, y, r), (x1, y1, r1), z = ps
        return (x + dx, y + dy, r), (x1 + dx * 0.4, y1 + dy * 0.4, r1), z

    e = replace(
        d, torso=go(d.torso), belly=go(d.belly), neck=go([d.neck])[0], head=go([d.head])[0], near=hip(d.near), far=hip(d.far),
        na=replace(d.na, pts=go(d.na.pts), hand=go([d.na.hand])[0]), fa=replace(d.fa, pts=go(d.fa.pts), hand=go([d.fa.hand])[0]),
    )
    return replace(e, **kw)


CROUCH = Stand(
    torso=((62, 92), (52, 106), (48, 122), (54, 136), (76, 144), (104, 147), (132, 142), (145, 126), (145, 106), (134, 90), (112, 80), (86, 78)),
    belly=((62, 100), (52, 112), (50, 126), (58, 138), (80, 143), (98, 140), (108, 128), (106, 112), (94, 100), (76, 96)),
    neck=(98, 88),
    near=((124, 132, 17), (106, 138, 13), (116, 150, 10)), nfoot=(107, 157),
    far=((86, 134, 15), (72, 141, 11.6), (80, 150, 9)), ffoot=(70, 157),
    head=(64, 76), tilt=-5, eyes="glare", swing=-8,
    tail=((136, 134, 7.6), (154, 132, 7.6), (167, 120, 7), (164, 104, 6.6), (170, 92, 5.6)),
    na=Arm(((128, 104, 14), (144, 120, 11), (152, 110, 9)), (155, 103), "grip", 170),
    fa=Arm(((58, 106, 13), (40, 120, 11), (32, 131, 8.6)), (28, 138), "claw", 200),
    staff=((162, 54), (152, 155)),
)
POUNCE = Stand(
    torso=((60, 62), (56, 80), (62, 98), (76, 112), (96, 126), (120, 139), (142, 136), (149, 118), (141, 98), (126, 78), (106, 62), (82, 54)),
    belly=((60, 74), (60, 90), (72, 106), (90, 120), (108, 130), (120, 130), (124, 118), (114, 100), (98, 84), (78, 72)),
    neck=(96, 64),
    near=((130, 124, 17), (122, 139, 13), (139, 150, 10)), nfoot=(130, 157),
    far=((104, 124, 15), (92, 138, 11.6), (90, 150, 9)), ffoot=(80, 157),
    head=(62, 48), tilt=-7, eyes="glare", mouth="roar", swing=16,
    tail=((142, 126, 7.6), (157, 124, 7.6), (167, 112, 7), (163, 97, 6.6), (169, 84, 5.6)),
    na=Arm(((116, 84, 15), (86, 104, 12), (52, 112, 10)), (38, 116), "claw", 200),
    fa=Arm(((66, 72, 13), (38, 78, 11), (24, 66, 8.6)), (19, 55), "claw", 128),
    staff=((161, 58), (116, 12)),
    cape=(-8, 0.03),
)
LIMP = moved(
    IDLE, 0, 5, full=True, cake=True, eyes="hope",
    # 무릎이 안으로 모여 맞닿는다
    near=((112, 129, 17), (100, 139, 13), (114, 150, 10)), nfoot=(107, 157),
    far=((70, 131, 15), (78, 141, 11.6), (62, 150, 9)), ffoot=(53, 157),
    na=Arm(((122, 91, 14), (138, 109, 11), (149, 99, 9)), (152, 92), "grip", 176),
    fa=Arm(((62, 89, 13), (46, 108, 11), (36, 104, 8.6)), (26, 100), "beg", 0),
    staff=((146, 42), (160, 155)),
)
SIT = Stand(
    torso=((72, 90), (60, 106), (56, 126), (62, 146), (82, 157), (120, 158), (143, 151), (149, 132), (143, 110), (131, 94), (112, 82), (92, 78)),
    belly=((72, 96), (61, 112), (58, 132), (68, 150), (88, 156), (106, 150), (115, 136), (112, 114), (100, 100), (84, 94)),
    neck=(102, 86),
    near=((120, 141, 17), (90, 139, 14), (60, 147, 10.6)), nfoot=(39, 145),
    far=((82, 142, 14), (62, 133, 11.6), (38, 145, 9)), ffoot=(20, 145), toe=(76, 80),
    head=(84, 64), eyes="tired", mouth="sigh", scarf="off", tilt=3,
    tail=((134, 147, 7.6), (151, 150, 7.4), (165, 146, 7), (170, 133, 6.4), (166, 121, 5.6)),
    na=Arm(((134, 106, 14), (126, 124, 11), (106, 124, 9)), (98, 125), "fist", 196),
    fa=Arm(((66, 106, 13), (50, 114, 11), (56, 124, 8.6)), (63, 126), "fist", 340),
    staff=((146, 52), (168, 155)),
)

COLS: list[dict[str, Stand]] = [
    {
        "idle": IDLE,
        "breathe": moved(
            IDLE, 0, 1, head=(75, 44), pitch=3, eyes="sniff", swing=9,
            fa=Arm(((62, 85, 13), (44, 101, 11), (31, 94, 8.6)), (20, 87), "beg", 6),
            tail=((122, 130, 7.6), (140, 143, 7.6), (159, 145, 7), (169, 134, 6.6), (168, 119, 6)),
        ),
        "ready": CROUCH,
        "strike": POUNCE,
        "cast": replace(
            IDLE, head=(82, 45), tilt=17, pitch=4, eyes="howl", mouth="roar", swing=-10, cape=(0, 0.04),
            fa=Arm(((62, 82, 13), (42, 92, 11), (29, 80, 8.6)), (24, 70), "claw", 118),
            tail=((122, 130, 7.6), (140, 142, 7.6), (157, 138, 7), (161, 122, 6.6), (169, 108, 6)),
        ),
        # 한 발로 콩콩 뛰며 무릎을 감싸 쥔다
        "hurt": replace(
            IDLE, head=(86, 46), tilt=11, yaw=3, eyes="wince", mouth="yelp", swing=18, cape=(-6, 0.05),
            far=((70, 124, 15), (48, 130, 11.6), (43, 142, 9)), ffoot=(32, 146), toe=(0, 16),
            fa=Arm(((64, 84, 13), (44, 94, 11), (38, 112, 8.6)), (40, 121), "fist", 250),
            na=Arm(((122, 86, 14), (140, 98, 11), (152, 86, 9)), (155, 79), "grip", 170),
            staff=((158, 32), (151, 155)),
            tail=((122, 130, 7.6), (139, 143, 7.4), (158, 146, 6.8), (169, 134, 6.4), (163, 121, 5.6)),
        ),
    },
    {
        "idle": LIMP,
        "breathe": moved(
            LIMP, 1, 1.6, eyes="bliss", yaw=2, swing=8,
            fa=Arm(((62, 91, 13), (47, 110, 11), (37, 105, 8.6)), (27, 97), "beg", 4),
            na=Arm(((123, 93, 14), (139, 111, 11), (150, 101, 9)), (153, 94), "grip", 176),
            tail=((122, 133, 7.6), (140, 144, 7.6), (159, 145, 7), (169, 134, 6.6), (168, 119, 6)),
        ),
        "ready": replace(CROUCH, full=True, cake=True, fa=Arm(((58, 106, 13), (42, 128, 11), (34, 134, 8.6)), (23, 132), "beg", 4)),
        "strike": replace(POUNCE, full=True, cake=True, fa=Arm(((66, 72, 13), (38, 80, 11), (27, 64, 8.6)), (21, 50), "beg", 6)),
        "cast": replace(
            LIMP, head=(82, 50), tilt=17, pitch=4, eyes="howl", mouth="roar", swing=-10, cape=(0, 0.04),
            tail=((122, 133, 7.6), (140, 144, 7.6), (157, 138, 7), (161, 122, 6.6), (169, 108, 6)),
        ),
        "hurt": replace(
            LIMP, head=(86, 51), tilt=11, yaw=3, eyes="wince", mouth="yelp", swing=18, cake=False, cape=(-6, 0.05),
            fa=Arm(((62, 88, 13), (42, 94, 11), (30, 82, 8.6)), (26, 72), "pads", 120),
            staff=((154, 38), (150, 155)),
            tail=((122, 133, 7.6), (139, 145, 7.4), (158, 147, 6.8), (169, 135, 6.4), (163, 122, 5.6)),
        ),
    },
    {
        "idle": SIT,
        "breathe": replace(
            SIT, head=(84, 66), eyes="bliss", swing=7,
            na=Arm(((134, 107, 14), (128, 122, 11), (110, 114, 9)), (101, 110), "fist", 176),
            tail=((134, 147, 7.6), (151, 151, 7.4), (165, 149, 7), (171, 139, 6.4), (171, 127, 5.6)),
        ),
        "hurt": replace(
            SIT, head=(92, 65), tilt=13, yaw=3, eyes="wince", mouth="yelp", swing=16, toe=(66, 96),
            far=((82, 142, 14), (62, 130, 11.6), (42, 136, 9)), ffoot=(25, 134),
            fa=Arm(((66, 106, 13), (46, 106, 11), (34, 92, 8.6)), (29, 82), "pads", 124),
            na=Arm(((134, 106, 14), (152, 98, 11), (158, 84, 9)), (160, 73), "pads", 70),
            staff=((122, 40), (170, 155)),
            tail=((134, 147, 7.6), (151, 149, 7.4), (164, 142, 7), (161, 128, 6.4), (169, 117, 5.6)),
        ),
    },
]


def zigzag(a: Big, x: float, y: float, n: int = 3) -> None:
    """후들거리는 떨림"""
    streak(a, [[(x + (1 if i % 2 else -1) * 1.2, y + i * 3) for i in range(n + 1)]])


def flourish(a: Big, row: int, name: str) -> None:
    def rays(x: float, y: float, r0: float, r1: float, degs: Sequence[float], c: str = WHITE) -> None:
        streak(a, [[polar((x, y), t, r0), polar((x, y), t, r1)] for t in degs], c)

    if row < 2:
        if name == "idle" and row == 0:
            rays(20, 90, 21, 26, (118, 96, 74))
        elif name == "breathe" and row == 0:
            for y in (52, 60):
                streak(a, [[(38, y), (34, y - 2), (30, y), (26, y - 1)]])
        elif name == "ready":
            streak(a, [[(20, 60), (16, 66), (16, 73)], [(28, 52), (24, 56)], [(172, 78), (174, 86)]])
            rays(26, 146, 18, 23, (150, 170))
        elif name == "strike":
            streak(a, [[(8, 84), (5, 96), (8, 108)], [(14, 88), (11, 97), (13, 106)]])
            rays(38, 116, 25, 32, (190, 212, 234), BRASS[3])
            rays(20, 58, 24, 30, (90, 160) if row == 0 else (150, 175), BRASS[3])
            streak(a, [[(150, 34), (156, 28)], [(118, 40), (112, 34)]])
        elif name == "cast":
            for r in (34, 41, 48):
                streak(a, [[polar((66, 62), t, r) for t in np.linspace(130, 160, 7)]], BRASS[3] if r == 41 else WHITE)
        elif name == "hurt":
            star(a, 46, 22, n=2)
            star(a, 136, 18, n=2)
            if row == 0:
                rays(40, 128, 21, 26, (160, 180, 200))
        if row == 1:
            crumb: dict[str, tuple[Pt, ...]] = {
                "idle": ((44, 78), (38, 72)), "breathe": ((46, 80), (40, 86), (36, 74)), "ready": ((20, 100), (28, 96)), "strike": ((6, 38), (12, 32), (30, 30)),
                "cast": ((40, 52), (32, 46), (28, 58), (36, 66), (24, 50), (44, 40)), "hurt": ((14, 46), (34, 44), (8, 34), (40, 34)),
            }
            for x, y in crumb[name]:
                a.cv.grid(int(x), int(y), ["xx", ".x"], {"x": BEAN[2]})
            if name in ("idle", "breathe", "cast", "hurt"):
                k = 2 if name == "breathe" else 0
                for x, y in ((34 - k, 132), (41 + k, 128), (47 - k, 136), (133 + k, 146), (87, 146 + k)):
                    zigzag(a, x, y)
            if name == "hurt":
                over(a, lambda c: rice_cake(c, 24, 36, -24))
    elif name == "idle":
        rays(92, 122, 14, 19, (112, 88, 64))
    elif name == "breathe":
        for x, y, r in ((50, 86, 4.4), (41, 80, 3.2), (35, 74, 2)):
            over(a, lambda c, x=x, y=y, r=r: c.ell(x, y, r, r * 0.9, [IV[2], IV[3], WHITE], bias=0.1))
        streak(a, [[(98, 98), (99, 93)], [(106, 99), (109, 94)]])
    else:
        star(a, 52, 40, n=2)
        star(a, 140, 34, n=2)
        rays(24, 136, 19, 24, (150, 172))


def tolltiger(row: int, name: str) -> Big:
    a = finish(tiger(COLS[row][name]), KFOOT)
    flourish(a, row, name)
    return a


# ================================================================ 기운의 아이콘
def charm() -> Cv:
    """어둠 속에서 노랗게 빛나는 호랑이 눈 하나와 줄무늬. 24x24"""
    a = Rig(24, 24)
    m = a.ell(11.5, 11.5, 10.4, 10.4, [NIGHT[0]])
    paint(a, m & (np.hypot(a.xx - 11.5, (a.yy - 12.5) * 1.25) < 9.6), NIGHT[1])
    # 어둠에 비친 털. 눈을 감싸며 휘고 뿌리 쪽이 어둡다
    for q, w in (
        (((3, 8.4), (6.4, 4.6), (11, 3)), 1.3), (((9, 6.4), (13, 4.4), (18, 5)), 1.2), (((16, 8), (19, 8.4), (21, 11)), 1),
        (((3, 15.4), (6, 18.6), (10, 20.4)), 1.3), (((11, 18.4), (15, 18.8), (19, 16.4)), 1.2),
    ):
        g = a.wedge(q, w, 0.5) & m
        paint(a, g, FOX[1])
        paint(a, g & (np.hypot(a.xx - 11.5, a.yy - 12) < 8), FOX[2])
    eye = a.shape([(2.6, 13.4), (6, 9.6), (11, 8), (16, 9), (20.4, 11.4), (17, 15), (12, 17), (7, 16.4)], False)
    paint(a, grow(eye) & m, INK)
    paint(a, eye, BRASS[2])
    paint(a, eye & (np.hypot((a.xx - 11.5) / 5.6, (a.yy - 12.4) / 4.4) < 1), BRASS[3])
    paint(a, eye & (np.hypot((a.xx - 11) / 3.4, (a.yy - 12) / 3.4) < 1), FIRE[4])
    paint(a, eye & (np.abs(a.xx - 11.5) < 1.1 - 0.12 * np.abs(a.yy - 12.4)), INK)
    a.px([(9, 10), (9, 11), (10, 10)], WHITE)
    return a.outline().cv


# ================================================================ 검사와 저장
def inspect(name: str, cv: Cv, foot: int, hang: int = 0) -> None:
    """반투명, 가장자리 잘림, 발바닥 높이를 본다. hang은 떠 있어도 되는 높이"""
    px = np.array(cv.im)
    assert set(np.unique(px[:, :, 3])) <= {0, 255}, f"{name}: 반투명"
    edge = np.concatenate([px[0], px[-1], px[:, 0], px[:, -1]])
    assert not ((edge[:, 3] > 0) & (edge != rgba(INK)).any(-1)).any(), f"{name}: 가장자리 잘림"
    low = int(np.nonzero(px[:, :, 3])[0].max())
    assert foot - hang <= low <= foot, f"{name}: 발바닥 {low}, 기대 {foot}"


def gallery(out: Path, mobs: Image.Image, big: Image.Image, icon: Image.Image) -> None:
    """풀밭, 굴, 눈밭 바탕과 1배, 검은 윤곽. all.png는 모두를 한 장에 모은 것"""
    heroes = Image.open(Path(__file__).resolve().parents[2] / "public" / "assets" / "heroes_battle.png").convert("RGBA").crop((0, 0, 64, 256))
    one = Image.new("RGBA", (KW * 6, 300 + KH * 3), (0, 0, 0, 0))
    one.alpha_composite(mobs, (4, 4))
    one.alpha_composite(big.crop((0, 0, KW * 2, KH)), (330, 130))
    one.alpha_composite(icon, (340, 30))
    one.alpha_composite(heroes, (260, 20))
    one.alpha_composite(big, (0, 300))
    for tag, bg in (("field", "#606c3c"), ("cave", "#30281f"), ("snow", IV[2])):
        preview(mobs, out / f"mobs_{tag}.png", 5, bg)
        preview(big.crop((0, 0, KW * 3, KH * 3)), out / f"king_a_{tag}.png", 3, bg)
        preview(big.crop((KW * 3, 0, KW * 6, KH * 2)), out / f"king_b_{tag}.png", 3, bg)
        preview(one, out / f"one_{tag}.png", 1, bg)
        preview(icon, out / f"icon_{tag}.png", 10, bg)
    preview(one, out / "all.png", 2, "#606c3c")
    dark = np.array(one)
    dark[dark[:, :, 3] > 0] = rgba(INK)
    preview(Image.fromarray(dark, "RGBA"), out / "silhouette.png", 1, IV[2])


def main() -> None:
    rows = {name: [draw(f).cv for f in range(5)] for name, draw in MOBS.items()}
    kings = [[tolltiger(r, n) for n in cols] for r, cols in enumerate(COLS)]
    mobs = sheet(list(rows.values()), FW, FH)
    big = sheet([[a.cv for a in row] for row in kings], KW, KH)
    icon = charm()
    if "--preview" in sys.argv:
        gallery(Path(sys.argv[sys.argv.index("--preview") + 1]), mobs, big, icon.im)
    for name, row in rows.items():
        # 나비는 떠 있고 동아줄은 하늘에 매달려 있다
        hang = 14 if name == "swallowtail" else 4 if name.startswith("skyrope") else 0
        for f, cv in enumerate(row):
            inspect(f"{name} {f}", cv, FOOT, hang)
    for r, (row, cols) in enumerate(zip(kings, COLS)):
        for n, a in zip(cols, row):
            inspect(f"tolltiger {r} {n}", a.cv, KFOOT)
    for im in (mobs, big, icon.im):
        assert not off_palette(im), off_palette(im)
    save(mobs, "mobs_ricepass.png", {"fw": FW, "fh": FH, "rows": list(MOBS)})
    top = int(np.nonzero(np.array(kings[0][0].cv.im)[:, :, 3])[0].min())
    save(big, "boss_tolltiger.png", {
        "fw": KW, "fh": KH, "ox": OX, "oy": KFOOT + 1, "tall": KFOOT + 1 - top,
        "rows": [{c: i for i, c in enumerate(cols)} for cols in COLS],
    })


if __name__ == "__main__":
    main()
